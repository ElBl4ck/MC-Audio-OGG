# MC Audio — Conversor de Audio a OGG para Minecraft

Aplicación de escritorio en Python (`customtkinter`) diseñada para descargar audio desde **YouTube / SoundCloud** o convertir archivos locales (`.mp3`, `.wav`) directamente a formato **`.ogg` (Vorbis)** listo para resource packs de Minecraft.

---

## Características principales

* **Modo Rápido (Links):** Descarga y convierte audio desde YouTube y SoundCloud con auto-pegado de URL desde el portapapeles.
* **Archivos Locales:** Convierte lotes de archivos `.mp3` y `.wav` en un solo clic.
* **Optimizado para Minecraft:**
  * Selector **Mono (3D)** o **Estéreo (Música)**.
  * Control de calidad Vorbis (`3` a `8`, recomendada `5`).
  * Normalización de volumen opcional (`loudnorm`).
  * Generación/actualización automática de **`sounds.json`**.
  * Limpieza automática de nombres (minúsculas, guiones bajos, sin caracteres especiales).
* **Carpetas favoritas:** Guarda rutas frecuentes con estrella (`★`) para cambiar rápido de destino.
* **Ajustes avanzados:**
  * **General:** Auto-pegado de URL y sonidos personalizados de éxito/error con control de volumen.
  * **Apariencia:** Temas predefinidos (*Tokyo Night*, *DowP*, *Café Noir*, *Nórdico*, *Rubí*), previsualizador en vivo, editor de colores personalizado e importación/exportación en `.json`.
  * **Cookies:** Gestión de `cookies.txt` (formato Netscape) para evitar bloqueos de YouTube o acceder a contenido restringido.
  * **Consola:** Registro de logs en tiempo real con botones para copiar y limpiar.
* **Interfaz moderna:** Ventana sin bordes con barra de título personalizada y esquinas redondeadas nativas en Windows 11.

---

## Descarga (Ejecutable para Windows)

1. Ve a la sección de [**Releases**](https://github.com/ElBl4ck/MC-Audio-OGG/releases/latest).
2. Descarga el archivo **`MC-Audio-v1.0-Windows.zip`**.
3. Descomprímelo en la carpeta que prefieras y ejecuta **`MC Audio.exe`**.

> **Requisito:** Necesitas tener **FFmpeg** instalado y agregado al `PATH` de Windows (o colocar `ffmpeg.exe` dentro de la misma carpeta del programa).

---

## Cómo usar desde el código fuente

### 1. Clona el repositorio
```bash
git clone [https://github.com/ElBl4ck/MC-Audio-OGG.git](https://github.com/ElBl4ck/MC-Audio-OGG.git)
cd MC-Audio-OGG
```

### 2. Instala las dependencias
```bash
pip install customtkinter yt-dlp pillow
```

### 3. Ejecuta la aplicación
```bash
python main.py
```

---

## Estructura del proyecto

```text
OGG converter/
├── main.py                  # Punto de entrada
├── config.py                # Carga/guardado de config_conversor.json
├── theme.py                 # Paletas de colores y temas personalizados
├── sounds.py                # Sonidos de notificación (éxito/error)
├── logger.py                # Sistema de logs en memoria
├── converter.py             # Lógica de FFmpeg, yt-dlp y sounds.json
├── ui/
│   ├── main_window.py       # Ventana principal
│   ├── settings_modal.py    # Ventana de Ajustes
│   └── modals.py            # Ventanas emergentes
└── assets/
    └── icons/               # Iconos PNG y logo de la app
```

---

## Empaquetar con PyInstaller

```bash
pip install pyinstaller
pyinstaller --noconfirm --onedir --windowed --name "MC Audio" --icon "assets/icons/logo.ico" --add-data "assets;assets" --collect-all customtkinter --collect-all yt_dlp --collect-all yt_dlp_ejs main.py
```

El ejecutable se generará en `dist/MC Audio/MC Audio.exe`.

---

## Configuración de Cookies (opcional)

Si YouTube te pide verificación o el audio tiene restricción de edad:
1. Exporta tus cookies usando la extensión [**Get cookies.txt LOCALLY**](https://github.com/kairi003/Get-cookies.txt-LOCALLY) en formato Netscape.
2. En la app, abre **Ajustes → Cookies**, cambia el modo a **Archivo Manual** y selecciona tu archivo `.txt`.

## Créditos e inspiración

El diseño de la interfaz y el sistema de personalización de temas están inspirados en **DowP**.