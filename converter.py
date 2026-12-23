import json
import os
import re
import subprocess
import tempfile
from logger import logger


def limpiar_nombre(nombre):
    base = os.path.splitext(nombre)[0].lower()
    base = base.replace(" ", "_")
    base = re.sub(r"[^a-z0-9_-]", "", base)
    return base if base else "audio_convertido"


def extraer_url_soportada(texto):
    patron = r"https?://(?:www\.|m\.|music\.)?(?:youtube\.com|youtu\.be|soundcloud\.com|on\.soundcloud\.com)/[^\s]+"
    match = re.search(patron, texto, re.IGNORECASE)
    return match.group(0).strip() if match else None


def actualizar_sounds_json(carpeta_destino, nombres_limpios, es_stereo):
    ruta_json = os.path.join(carpeta_destino, "sounds.json")
    data = {}
    if os.path.exists(ruta_json):
        try:
            with open(ruta_json, "r", encoding="utf-8") as f:
                contenido = json.load(f)
                if isinstance(contenido, dict):
                    data = contenido
        except (json.JSONDecodeError, OSError):
            data = {}

    for nombre in nombres_limpios:
        entrada = {"name": nombre}
        if es_stereo:
            entrada["stream"] = True
        data[nombre] = {"sounds": [entrada]}

    with open(ruta_json, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    logger.registrar(f"sounds.json actualizado en {carpeta_destino}")


def convertir_con_ffmpeg(ruta_entrada, ruta_salida, es_mono, calidad, normalizar):
    comando = [
        "ffmpeg",
        "-y",
        "-i", ruta_entrada,
        "-c:a", "libvorbis",
        "-q:a", calidad,
        "-ar", "44100",
    ]
    if es_mono:
        comando.extend(["-ac", "1"])
    if normalizar:
        comando.extend(["-af", "loudnorm"])
    comando.append(ruta_salida)

    subprocess.run(
        comando,
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
        creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0,
    )
    logger.registrar(f"Convertido: {os.path.basename(ruta_salida)}")


def descargar_audio_url(url, tmpdir, ruta_cookies_txt):
    import yt_dlp

    intentos = []
    if os.path.exists(ruta_cookies_txt):
        intentos.append({"cookiefile": ruta_cookies_txt, "js_runtimes": {"node": {}}})
        intentos.append({"cookiefile": ruta_cookies_txt})
    intentos.append({"extractor_args": {"youtube": {"player_client": ["android", "ios"]}}})
    intentos.append({})

    ultimo_error = None
    for idx, extra_opt in enumerate(intentos, start=1):
        ydl_opts = {
            "format": "bestaudio/best",
            "outtmpl": os.path.join(tmpdir, "%(title)s.%(ext)s"),
            "noplaylist": True,
            "quiet": True,
            "no_warnings": True,
            "remote_components": ["ejs:github"],
            **extra_opt,
        }
        try:
            logger.registrar(f"Descargando (intento {idx}): {url}")
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(url, download=True)
                archivo = ydl.prepare_filename(info)
            return info.get("title", "audio"), archivo
        except Exception as e:
            ultimo_error = e
            logger.registrar(f"Fallo intento {idx}: {str(e)[:100]}", nivel="WARN")

    raise ultimo_error