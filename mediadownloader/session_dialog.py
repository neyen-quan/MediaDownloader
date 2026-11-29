"""Manage the two local browser sessions."""
from dataclasses import replace
from functools import partial
from pathlib import Path
import shutil
import tempfile

from PySide6.QtWidgets import (QDialog, QFileDialog, QGridLayout, QLabel, QPushButton,
                               QVBoxLayout)

from . import engines
from .core import UserError, data_dir


class SessionDialog(QDialog):
    def __init__(self, window):
        super().__init__(window)
        self.window = window
        self.setWindowTitle("Sesión local")
        self.setStyleSheet("QDialog { background: #1a1621; }")
        self.resize(570, 240)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 16, 18, 16)
        layout.setSpacing(14)
        hint = QLabel("Importá un cookies.txt en formato Netscape por cuenta. "
                      "Los archivos quedan en esta PC. La sesión secundaria se usa solo en Instagram.")
        hint.setWordWrap(True)
        layout.addWidget(hint)

        grid = QGridLayout()
        grid.setHorizontalSpacing(8)
        grid.setVerticalSpacing(12)
        grid.setColumnStretch(0, 1)
        self.rows = {}
        for row, (slot, name) in enumerate((("primary", "Principal"), ("secondary", "Secundaria"))):
            title = QLabel(name)
            title.setObjectName("sectionTitle")
            state = QLabel()
            state.setObjectName("muted")
            label = QVBoxLayout()
            label.setSpacing(2)
            label.addWidget(title)
            label.addWidget(state)
            grid.addLayout(label, row, 0)
            use = QPushButton("Usar")
            load = QPushButton("Importar…")
            remove = QPushButton("Quitar")
            use.setAccessibleName(f"Usar sesión {name.lower()}")
            load.setAccessibleName(f"Importar cookies de la sesión {name.lower()}")
            remove.setAccessibleName(f"Quitar sesión {name.lower()}")
            use.clicked.connect(partial(self.activate, slot))
            load.clicked.connect(partial(self.import_file, slot))
            remove.clicked.connect(partial(self.remove_file, slot))
            for column, button in enumerate((use, load, remove), start=1):
                button.setAutoDefault(False)
                grid.addWidget(button, row, column)
            self.rows[slot] = state, use, load, remove
        layout.addLayout(grid)

        self.message = QLabel()
        self.message.setWordWrap(True)
        layout.addWidget(self.message)
        close = QPushButton("Cerrar")
        close.clicked.connect(self.accept)
        layout.addWidget(close)
        self.refresh()

    @staticmethod
    def cookie_field(slot):
        return "cookies" if slot == "primary" else "secondary_cookies"

    def refresh(self):
        settings = self.window.settings
        editable = self.window.preview_task is None
        for slot, (state, use, load, remove) in self.rows.items():
            path = getattr(settings, self.cookie_field(slot))
            available = bool(path and Path(path).is_file())
            active = settings.active_session == slot
            note = "Archivo cargado" if available else "Falta el archivo" if path else "Sin archivo"
            state.setText(f"En uso · {note}" if active else note)
            use.setEnabled(not active and (available or (slot == "primary" and not path)))
            load.setText("Reemplazar…" if available else "Importar…")
            load.setEnabled(editable)
            remove.setEnabled(editable and bool(path))

    def activate(self, slot):
        settings = replace(self.window.settings, active_session=slot)
        try:
            settings.save()
        except OSError:
            self.message.setText("No se pudo guardar la sesión elegida.")
            return
        self.window.settings = settings
        self.window.session_changed(instagram_only=True)
        self.message.setText("Para consultar el enlace con esta sesión, volvé a analizarlo.")
        self.refresh()

    def import_file(self, slot):
        chosen, _ = QFileDialog.getOpenFileName(self, "Importar sesión local", "", "Cookies (*.txt)")
        if not chosen:
            return
        try:
            self.update_file(slot, Path(chosen))
        except UserError as error:
            self.message.setText(str(error))
            return
        except OSError:
            self.message.setText("No se pudo guardar el archivo de sesión local.")
            return
        self.message.setText("Sesión guardada. Podés elegirla con Usar."
                             if self.window.settings.active_session != slot else "Sesión guardada.")
        self.refresh()

    def remove_file(self, slot):
        try:
            self.update_file(slot)
        except OSError:
            self.message.setText("No se pudo quitar la sesión local.")
            return
        self.message.setText("Sesión eliminada.")
        self.refresh()

    def update_file(self, slot, source=None):
        current = self.window.settings
        path = data_dir() / ("cookies.txt" if slot == "primary" else "cookies-secondary.txt")
        settings = replace(current, **{self.cookie_field(slot): str(path) if source else ""})
        if source is None and slot == "secondary" and current.active_session == slot:
            settings.active_session = "primary"

        with tempfile.TemporaryDirectory(prefix="session-", dir=path.parent) as temporary:
            backup = Path(temporary) / "previous.txt"
            staged = None
            if source is not None:
                staged = Path(temporary) / path.name
                shutil.copyfile(source, staged)
                jar = engines.validate_cookies(str(staged))
                if slot == "secondary":
                    if not engines.has_instagram_session(jar):
                        raise UserError("La sesión secundaria necesita cookies vigentes de Instagram.")
                    for domain in {cookie.domain for cookie in jar}:
                        host = domain.lstrip(".").lower()
                        if host != "instagram.com" and not host.endswith(".instagram.com"):
                            jar.clear(domain)
                    jar.save(staged, ignore_discard=True, ignore_expires=True)
                staged.chmod(0o600)
            if staged is not None and settings == current:
                staged.replace(path)
            else:
                if path.is_file():
                    path.replace(backup)
                self.save_change(settings, path, backup, staged)

        if slot == "primary" or current.active_session == slot:
            self.window.session_changed(instagram_only=(slot == "secondary"))

    def save_change(self, settings, path, backup, staged=None):
        installed = False
        try:
            if staged is not None:
                staged.replace(path)
                installed = True
            settings.save()
        except OSError:
            if backup.is_file():
                backup.replace(path)
            elif installed:
                path.unlink()
            raise
        self.window.settings = settings
