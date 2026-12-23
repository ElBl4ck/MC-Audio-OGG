import os
from PIL import Image
import customtkinter as ctk

ICONS_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets", "icons")


def cargar_icono(nombre_archivo, size=(18, 18)):
    """Carga un PNG de assets/icons y devuelve un CTkImage listo para usar."""
    ruta = os.path.join(ICONS_DIR, nombre_archivo)
    if not os.path.exists(ruta):
        return None
    img = Image.open(ruta)
    return ctk.CTkImage(light_image=img, dark_image=img, size=size)