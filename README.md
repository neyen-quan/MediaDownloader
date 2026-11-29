# MediaDownloader

Aplicación portable Windows 10/11 x64, en español, para fotos, carruseles, reels e historias de Instagram y videos de TikTok y YouTube. Python 3.12 + PySide6/Qt; motores locales gallery-dl y yt-dlp, FFmpeg/FFprobe incluidos. No usa sitios de descarga intermediarios ni depende técnicamente de PhotoBatch.

## Instalar y actualizar

Instalación nueva: descargar el archivo `MediaDownloader-VERSION-Windows-x64.zip` de [Releases](https://github.com/neyen-quan/MediaDownloader/releases/latest), extraerlo completo y abrir MediaDownloader.exe. No se necesita Python.

Desde 1.0.8: **Actualizar programa → Buscar actualizaciones → Descargar e instalar**. La pantalla muestra versión instalada/disponible, permite guardar una URL de canal GitHub y ofrece **Instalar ZIP local**. El canal predeterminado es:

`https://github.com/neyen-quan/MediaDownloader/releases/latest/download/latest.json`

Transición desde 1.0.7: descargar el parche `MediaDownloader-1.0.8-from-1.0.7-patch.zip` e instalarlo con el botón Actualizar programa existente, sin extraer el ZIP. Desde ahí se usa la actualización online. Si la versión instalada es anterior, instalar primero 1.0.7 o el paquete completo compatible.

Los parches identifican la versión base. Si no hay un parche directo, el programa lo informa; nunca descarga el paquete completo de forma silenciosa. Paquetes completos y parches se publican por separado. Una modificación de dependencias puede aumentar el tamaño del parche.

## Uso y datos

La versión 1.1.0 renueva la interfaz violeta: enlace arriba, biblioteca y visor en el centro, y carpeta de destino junto a las acciones de descarga. El diseño se adapta a notebooks y mantiene visibles las acciones principales. Se conservan los enlaces arrastrables, el zoom, la reproducción, los cuatro modos de guardado, las preferencias y el actualizador del programa.

También reduce el uso temporal de disco al crear ZIPs, permite cancelar mientras copia archivos grandes y libera las previsualizaciones del enlace anterior. Las descargas directas se publican solo cuando terminan correctamente; un corte de conexión no reemplaza un archivo completo por uno parcial. Las exportaciones conservan la extensión real del contenedor, incluido MKV.

Pegar enlace público → Analizar → elegir elementos → guardar visible/selección/todos/ZIP. Previsualizaciones automáticas, miniaturas compactas, visor vertical y zoom para fotos. Los originales se guardan sin recomprimir; FFmpeg combina audio/video sin recodificar y puede producir MKV.

Desde 1.0.19 también se puede arrastrar un enlace desde el navegador al campo Enlace o a la ventana: comienza el análisis automáticamente. Admite un enlace por vez de Instagram, TikTok o YouTube. Pegar y presionar Enter o Analizar sigue disponible.

YouTube: videos individuales con `/watch?v=ID`, enlaces cortos `youtu.be/ID`, Shorts y directos ya finalizados. Se conserva el ID y se elimina seguimiento, marcas de tiempo y referencias a listas; un video compartido desde una lista descarga únicamente ese video completo. No descarga canales ni listas completas, ni graba emisiones en curso o programadas. Selecciona la mejor calidad disponible y su audio, combinándolos en MKV sin recomprimir. El portable incluye Deno y los scripts EJS compatibles con yt-dlp: no requiere instalar herramientas aparte ni descargar scripts al usarlo. Las restricciones de acceso o sesión de YouTube siguen vigentes.

Desde 1.0.17 también se aceptan enlaces de Instagram con el usuario antes de la publicación (`/USUARIO/p/CODIGO/`, y equivalentes para reels y videos). Se convierten al enlace canónico conservando el código exacto; `img_index` no limita el análisis a una sola foto, sino que se carga el carrusel completo para seleccionar qué guardar. Desde 1.0.18 las rutas de historias tienen prioridad explícita, evitando confundir `/stories/p/ID/` con una publicación.

Configuración, canal y sesión opcional viven en `%LOCALAPPDATA%/MediaDownloader`; las descargas quedan en la carpeta elegida. La sesión se importa desde un cookies.txt Netscape local. Nunca subir ese archivo al repositorio ni compartirlo. Las plataformas pueden exigir sesión, limitar consultas o cambiar sus motores.

En **Sesión local** podés guardar una cuenta **Principal** y otra **Secundaria** para Instagram. La sesión que ya tenías queda como principal. Importá el archivo de la otra cuenta en la fila secundaria, pulsá **Usar** y volvé a **Analizar** el enlace. Para volver a tu cuenta habitual, pulsá **Usar** en la fila principal. Se recuerda la elección al cerrar el programa. TikTok y YouTube siguen usando la sesión principal.

Historias desde 1.0.12: pegar `https://www.instagram.com/stories/USUARIO/ID/` para una historia puntual, o `https://www.instagram.com/stories/USUARIO/` para sus historias activas. Destacadas desde 1.0.13: `https://www.instagram.com/stories/highlights/ID/` carga las fotos y videos del conjunto para elegir qué guardar. Requieren una sesión vigente importada desde **Sesión local**, de una cuenta que pueda ver el contenido. Se usa la misma lista, previsualización automática, selección y descarga individual o ZIP. Los enlaces compartidos conservan el ID y eliminan el seguimiento. Las destacadas pueden contener historias antiguas: se descargan mientras sigan disponibles en Instagram. No se recupera contenido eliminado ni historias vencidas que no estén guardadas en destacadas, ni se evitan restricciones de acceso. Los enlaces abreviados `/s/` no se incluyen en esta entrega. La descarga real con Instagram debe comprobarse con contenido disponible y la sesión local del usuario; las pruebas automáticas no usan cuentas personales.

## Integridad y recuperación

El canal solo admite HTTPS de GitHub y redirecciones a sus hosts de archivos; no recibe cookies de Instagram/TikTok. Se comprueban producto, versiones, tamaño y SHA-256 externo del ZIP, inventario interno, hashes, rutas permitidas y base instalada exacta. Se pide confirmación antes de instalar.

Se reutiliza un único actualizador: prepara una instalación en staging con los archivos locales sin cambios y el payload incremental, verifica el resultado y realiza un intercambio transaccional. Conserva una copia `.previous`, prueba el arranque y revierte si falla. **Recuperar versión anterior**, o `Recuperar version anterior.cmd` si la interfaz no abre. No mover carpetas durante el proceso. Se requiere espacio local para temporales y respaldo aunque el ZIP descargado sea pequeño.

Desde 1.0.14, una instalación que pasó la prueba de arranque queda confirmada antes de limpiar respaldos antiguos. Si Windows bloquea esa limpieza, se reintenta y queda pendiente sin informar que falló la instalación ni revertir la versión nueva. Los fallos reales generan un registro local `NOMBRE.update-error.txt`, junto a la carpeta del programa, con etapa, resultado y detalle técnico. Si solo falla la apertura automática después de instalar, el mensaje lo distingue y permite abrir el EXE manualmente.

Se conservan configuración, sesión, descargas, nombre/ruta del ejecutable, icono y AppUserModelID de Windows. Los accesos y anclados existentes siguen apuntando a la misma ubicación. Las pruebas automáticas de Shell no sustituyen la comprobación del anclado en la PC del usuario.

SHA-256 verifica integridad, no una firma del editor; no hay Authenticode. Usar un canal confiable.

Desde 1.0.15 se ejecuta el actualizador de destino verificado cuando viene en el parche, de modo que las correcciones del instalador sirven para esa misma transición. Las versiones anteriores que fallen antes de instalar necesitan una sola vez el asset `MediaDownloader-Repararactualizador.exe` de la release actual: cerrar el programa, abrir ese reparador y elegir el EXE instalado. El reparador consulta el canal oficial, descarga el parche exacto y lo verifica; no hay que descargar un ZIP manualmente. Pide confirmación antes de aplicar y muestra progreso. No reinstala ni cambia la carpeta elegida. Si Windows sigue bloqueando un archivo, el aviso identifica etapa, detalle y ruta del registro local; no compartir cookies ni preferencias.

Desde 1.0.16, una carpeta `.older` antigua bloqueada no es un requisito para instalar: el respaldo `.previous` se aparta usando un nombre de retiro nuevo cuando es necesario. El registro valida ese nombre y conserva la recuperación en cada frontera del intercambio. Solo después de un arranque válido se intenta limpiar los respaldos identificados; si Windows no lo permite, quedan pendientes sin impedir otra actualización. Para reparar una 1.0.13 bloqueada se publica `MediaDownloader-Repararactualizador-1.0.16.exe`, que descarga el parche directo desde esa base exacta. Una carpeta ajena al producto no se borra.

## Desarrollo y compilación

Ver [BUILD.md](BUILD.md), [ACTUALIZACIONES.md](ACTUALIZACIONES.md) y [VERIFICACION.md](VERIFICACION.md). Código, pruebas y recursos están en main. Logo vectorial en mediadownloader/appearance.py; tools/make_icon.py genera el ICO multirresolución usado por el EXE y la barra de tareas.

Un commit en **main** con versión nueva publica automáticamente tag, release, portable completo, parche y latest.json después de pruebas Windows. Un commit con el mismo número ya etiquetado no genera otra release. La recuperación usa **Actions → Publicar MediaDownloader → Run workflow → release_tag**, desde main, para ejecutar las herramientas actuales sobre el código del tag. No crear releases manuales para el flujo normal.

## Licencia

Código propio: GPL-3.0-or-later, copyright 2026 neyen-quan. Ver LICENSE. Componentes y licencias en THIRD_PARTY.md; el portable incluye sus avisos en licenses/. Las licencias de terceros se conservan.
