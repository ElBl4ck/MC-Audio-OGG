import json
import os
import sys

if getattr(sys, "frozen", False):
    BASE_DIR = os.path.dirname(sys.executable)
else:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CUSTOM_THEMES_FILE = os.path.join(BASE_DIR, "custom_themes.json")

SUCCESS = "#9ece6a"
WARNING = "#e0af68"
ERROR = "#f7768e"
GOLD = "#f5c542"

TEMAS = {
    "Tokyo Night": {
        "BG_MAIN": "#13111c",
        "BG_CARD": "#1b1826",
        "BG_INPUT": "#231f31",
        "BORDER_SUBTLE": "#2f2a42",
        "ACCENT": "#7aa2f7",
        "ACCENT_LIGHT": "#bb9af7",
        "ACCENT_HOVER": "#c8a9ff",
        "ACCENT_DARK": "#2d2542",
        "TEXT_PRIMARY": "#e2e8f0",
        "TEXT_MUTED": "#8b8ca3",
    },
    "Verde Esmeralda": {
        "BG_MAIN": "#111216",
        "BG_CARD": "#181a20",
        "BG_INPUT": "#22252e",
        "BORDER_SUBTLE": "#2e323d",
        "ACCENT": "#22c55e",
        "ACCENT_LIGHT": "#4ade80",
        "ACCENT_HOVER": "#86efac",
        "ACCENT_DARK": "#172e21",
        "TEXT_PRIMARY": "#e5e7eb",
        "TEXT_MUTED": "#8b92a1",
    },
    "Café Noir": {
        "BG_MAIN": "#151210",
        "BG_CARD": "#1e1a16",
        "BG_INPUT": "#29231e",
        "BORDER_SUBTLE": "#3d332a",
        "ACCENT": "#c08552",
        "ACCENT_LIGHT": "#d4a373",
        "ACCENT_HOVER": "#e6be98",
        "ACCENT_DARK": "#33261b",
        "TEXT_PRIMARY": "#f3eae0",
        "TEXT_MUTED": "#9c8c7c",
    },
    "Nórdico": {
        "BG_MAIN": "#1d222b",
        "BG_CARD": "#252b36",
        "BG_INPUT": "#2e3644",
        "BORDER_SUBTLE": "#3e4859",
        "ACCENT": "#5e81ac",
        "ACCENT_LIGHT": "#88c0d0",
        "ACCENT_HOVER": "#a3d1de",
        "ACCENT_DARK": "#293947",
        "TEXT_PRIMARY": "#eceff4",
        "TEXT_MUTED": "#94a0b2",
    },
    "Rubí": {
        "BG_MAIN": "#161012",
        "BG_CARD": "#1f1619",
        "BG_INPUT": "#2b1f23",
        "BORDER_SUBTLE": "#422e34",
        "ACCENT": "#be123c",
        "ACCENT_LIGHT": "#fb7185",
        "ACCENT_HOVER": "#fda4af",
        "ACCENT_DARK": "#381820",
        "TEXT_PRIMARY": "#ffe4e6",
        "TEXT_MUTED": "#9e8589",
    },
}


def cargar_temas_personalizados():
    if os.path.exists(CUSTOM_THEMES_FILE):
        try:
            with open(CUSTOM_THEMES_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, dict):
                    return data
        except (json.JSONDecodeError, OSError):
            pass
    return {}


def guardar_tema_personalizado(nombre, paleta):
    personalizados = cargar_temas_personalizados()
    personalizados[nombre] = paleta
    with open(CUSTOM_THEMES_FILE, "w", encoding="utf-8") as f:
        json.dump(personalizados, f, indent=2, ensure_ascii=False)


def obtener_todos_los_temas():
    todos = dict(TEMAS)
    todos.update(cargar_temas_personalizados())
    return todos


def obtener_tema(nombre):
    todos = obtener_todos_los_temas()
    return todos.get(nombre, TEMAS["Tokyo Night"]).copy()