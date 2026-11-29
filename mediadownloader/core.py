"""Local state and download primitives. No Qt dependency."""
from __future__ import annotations

import json
import os
import re
import tempfile
import zipfile
from contextlib import nullcontext
from dataclasses import dataclass, asdict
from pathlib import Path
from urllib.parse import parse_qs, urlencode, urlsplit, urlunsplit

APP_ID = "MediaDownloader"


class UserError(Exception):
    pass


class Cancelled(UserError):
    def __init__(self):
        super().__init__("Operación cancelada.")


def check_cancel(cancel):
    if cancel.is_set():
        raise Cancelled()


def public_url(value: str) -> tuple[str, str]:
    try:
        u = urlsplit(value.strip())
        host = (u.hostname or "").lower()
        if u.scheme != "https" or u.username or u.password or u.port not in (None, 443):
            raise ValueError()
    except ValueError:
        raise UserError("Pegá un enlace HTTPS público de Instagram, TikTok o YouTube.") from None
    path = u.path
    if host in {"instagram.com", "www.instagram.com", "m.instagram.com"}:
        post = re.fullmatch(r"/(?:[A-Za-z0-9_.]{1,30}/)?(p|reel|reels|tv)/([A-Za-z0-9_-]+)/?", path)
        if path.startswith('/stories/'):
            post = None  # /stories/p/123 is a story, never the post /p/123.
        story = re.fullmatch(r"/stories/([A-Za-z0-9_.]{1,30})(?:/[0-9]+)?/?", u.path)
        highlight = re.fullmatch(r"/stories/highlights/[0-9]+/?", u.path)
        if not post and not highlight and not (story and story[1].lower() not in {"me", "highlights"}):
            raise UserError("Usá el enlace de una publicación, reel, carrusel o historia de Instagram.")
        # Account-prefixed share URLs identify the same post by shortcode.
        # Remove that prefix and img_index so the engine enumerates the full set.
        if post:
            kind = 'reel' if post[1] == 'reels' else post[1]
            path = f'/{kind}/{post[2]}/'
        if post or story or highlight:
            host = "www.instagram.com"
        platform = "instagram"
    elif host in {"www.tiktok.com", "tiktok.com", "m.tiktok.com", "vm.tiktok.com", "vt.tiktok.com"}:
        if not u.path.strip("/"):
            raise UserError("El enlace de TikTok debe apuntar a un video.")
        platform = "tiktok"
    elif host in {"youtube.com", "www.youtube.com", "m.youtube.com", "music.youtube.com", "youtu.be", "www.youtu.be"}:
        if host in {"youtu.be", "www.youtu.be"}:
            match = re.fullmatch(r"/([A-Za-z0-9_-]{11})/?", path)
            video_id = match[1] if match else ""
        elif path in {"/watch", "/watch/"}:
            ids = parse_qs(u.query).get("v", [])
            video_id = ids[0] if len(ids) == 1 else ""
        else:
            match = re.fullmatch(r"/(?:shorts|live|embed)/([A-Za-z0-9_-]{11})/?", path)
            video_id = match[1] if match else ""
        if not re.fullmatch(r"[A-Za-z0-9_-]{11}", video_id):
            raise UserError("Usá el enlace de un video de YouTube o un Short; las listas y los canales no se descargan completos.")
        # v is the video identity, not tracking. Drop list/index/t/si so a shared
        # playlist link still downloads exactly this complete video once.
        return "youtube", "https://www.youtube.com/watch?" + urlencode({"v": video_id})
    else:
        raise UserError("Solo se admiten enlaces públicos de Instagram, TikTok y YouTube.")
    # Tracking query parameters are not needed by extractors (including share links).
    return platform, urlunsplit(("https", host, path, "", ""))


def data_dir() -> Path:
    base = Path(os.environ.get("LOCALAPPDATA", Path.home() / ".local" / "share"))
    path = base / APP_ID
    path.mkdir(parents=True, exist_ok=True)
    return path


@dataclass
class Settings:
    destination: str = ""
    cookies: str = ""
    update_channel: str = "https://github.com/neyen-quan/MediaDownloader/releases/latest/download/latest.json"
    secondary_cookies: str = ""
    active_session: str = "primary"

    def cookies_for(self, source: str) -> str:
        if self.active_session == "secondary" and source.startswith("https://www.instagram.com/"):
            return self.secondary_cookies
        return self.cookies

    @classmethod
    def load(cls, path=None):
        path = path or data_dir() / "settings.json"
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
            settings = cls(**{key: value for key, value in raw.items()
                              if key in cls.__dataclass_fields__ and isinstance(value, str)})
            if settings.active_session != "secondary" or not settings.secondary_cookies:
                settings.active_session = "primary"
            return settings
        except (OSError, ValueError, TypeError, AttributeError):
            return cls()

    def save(self, path=None):
        path = path or data_dir() / "settings.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        fd, temporary = tempfile.mkstemp(prefix="settings-", dir=path.parent)
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                json.dump(asdict(self), f, ensure_ascii=False)
            os.replace(temporary, path)
        finally:
            Path(temporary).unlink(missing_ok=True)


@dataclass
class Media:
    index: int
    kind: str
    url: str
    ext: str
    engine: str
    source: str
    thumbnail: str = ""
    title: str = ""
    selector: str = ""
    manifest: str = ""

    @property
    def filename(self):
        ext = self.ext.lower().lstrip(".")
        if not re.fullmatch(r"[a-z0-9]{1,8}", ext):
            ext = "mp4" if self.kind == "video" else "jpg"
        return f"{self.index:03d}_{self.kind}.{ext}"


def unique_path(folder: Path, name: str):
    target = folder / name
    stem, suffix = target.stem, target.suffix
    i = 1
    while target.exists():
        target = folder / f"{stem} ({i}){suffix}"
        i += 1
    return target


def publish_file(source: Path, folder: Path, name: str):
    """Reserve the destination exclusively, so existing downloads are never replaced."""
    folder.mkdir(parents=True, exist_ok=True)
    while True:
        target = unique_path(folder, name)
        try:
            fd = os.open(target, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
            os.close(fd)
            break
        except FileExistsError:
            continue
    try:
        os.replace(source, target)
    except BaseException:
        target.unlink(missing_ok=True)
        raise
    return target


def copy_stream(source, target, size, cancel, progress):
    """Copy in bounded chunks, reporting only changed percentages to the UI."""
    copied = 0
    last_percent = -1
    while True:
        check_cancel(cancel)
        block = source.read(1024 * 1024)
        if not block:
            break
        target.write(block)
        copied += len(block)
        percent = min(100, int(copied * 100 / max(1, size)))
        if percent != last_percent:
            progress(percent)
            last_percent = percent


def _archive_file(archive, path, name, cancel, progress):
    """ZipInfo carries the real size, allowing ZIP64 for large originals."""
    info = zipfile.ZipInfo.from_file(path, name)
    with path.open("rb") as source, archive.open(info, "w") as target:
        copy_stream(source, target, info.file_size, cancel, progress)


def save_selection(items, folder, as_zip, fetch, cancel, progress):
    """fetch(item, working_directory, cancel, progress) -> complete local file."""
    items = sorted(items, key=lambda m: m.index)
    if not items:
        raise UserError("Seleccioná al menos un elemento.")
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    completed = []
    # Same filesystem for atomic final moves.
    with tempfile.TemporaryDirectory(prefix=".MediaDownloader-", dir=folder) as temp:
        temp = Path(temp)
        archive_path = temp / "selected.zip"
        # Store each finished original immediately, then release its temporary
        # copy. A batch no longer needs disk space for every original plus ZIP.
        with zipfile.ZipFile(archive_path, "w", zipfile.ZIP_STORED) if as_zip else nullcontext() as archive:
            for position, item in enumerate(items):
                check_cancel(cancel)
                def report(percent, message):
                    progress(min(99, int((position + percent / 100) * 100 / len(items))), message)
                def downloaded(percent, message):
                    report(percent * 0.9 if as_zip else percent, message)
                path = fetch(item, temp / str(item.index), cancel, downloaded)
                check_cancel(cancel)
                # A remux changes the container, not its media quality. Keep
                # its actual extension when saving a cached or downloaded file.
                extension = path.suffix.lower().lstrip(".")
                name = item.filename
                if re.fullmatch(r"[a-z0-9]{1,8}", extension):
                    name = str(Path(name).with_suffix("." + extension))
                if archive is not None:
                    _archive_file(archive, path, name, cancel,
                                  lambda percent: report(90 + percent / 10,
                                      f"Preparando ZIP: {position + 1} de {len(items)}…"))
                    path.unlink()
                else:
                    completed.append(publish_file(path, folder, name))
        if as_zip:
            check_cancel(cancel)
            completed.append(publish_file(archive_path, folder, "MediaDownloader.zip"))
    progress(100, f"Guardados {len(items)} elemento(s).")
    return completed

