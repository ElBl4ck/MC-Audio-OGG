import json
import os
import sys

if getattr(sys, "frozen", False):
    BASE_DIR = os.path.dirname(sys.executable)
else:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CONFIG_FILE = os.path.join(BASE_DIR, "config_conversor.json")

CONFIG_DEFAULT = {
    "ultima_carpeta": "",
    "favoritas": [],
    "tema": "Tokyo Night",
    "auto_pegar_url": True,
    "sonidos_activos": True,
    "cuando_sonar": "Al terminar todo",
    "sonido_exito": "",
    "sonido_error": "",
    "volumen_sonidos": 70,
    "generar_sounds_json": False,
    "normalizar_volumen": False,
    "modo_cookies": "Archivo Manual",  # "No usar" o "Archivo Manual"
    "ruta_cookies": "",
}


def cargar_config():
    data = CONFIG_DEFAULT.copy()
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                guardado = json.load(f)
                if isinstance(guardado, dict):
                    data.update(guardado)
        except (json.JSONDecodeError, OSError):
            pass
    return data


def guardar_config(data):
    try:
        with open(CONFIG_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
    except OSError:
        pass