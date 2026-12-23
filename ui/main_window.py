import ctypes
import os
import tempfile
import threading
import tkinter as tk
from tkinter import filedialog
from PIL import Image
import customtkinter as ctk

import sys

def resource_path(relative_path):
    """Devuelve la ruta correcta tanto en Python normal como en --onefile."""
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    return os.path.join(base, relative_path)

from config import cargar_config, guardar_config
from converter import (
    actualizar_sounds_json,
    convertir_con_ffmpeg,
    descargar_audio_url,
    extraer_url_soportada,
    limpiar_nombre,
)
from logger import logger
from sounds import reproducir_sonido
from theme import ERROR, GOLD, SUCCESS, WARNING, obtener_tema
from ui.modals import AlertaModal
from ui.settings_modal import SettingsModal

OPCION_EXPLORAR = "+ Explorar otra carpeta..."
ICONS_DIR = resource_path(os.path.join("assets", "icons"))

ctk.set_appearance_mode("dark")


def cargar_icono(nombre_archivo, size=(18, 18)):
    """Carga un PNG de assets/icons y devuelve un CTkImage, o None si no existe."""
    ruta = os.path.join(ICONS_DIR, nombre_archivo)
    if not os.path.exists(ruta):
        return None
    try:
        img = Image.open(ruta)
        return ctk.CTkImage(light_image=img, dark_image=img, size=size)
    except Exception:
        return None


class ConversorMCApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.config = cargar_config()
        self.tema = obtener_tema(self.config.get("tema", "Tokyo Night"))

        self.title("MC Audio")
        self.geometry("820x592")
        self.resizable(False, False)
        self.configure(fg_color=self.tema["BG_MAIN"])

        # Oculta la barra nativa de Windows para usar nuestra barra centrada
        self.overrideredirect(True)
        self._activar_icono_barra_tareas()

        # Variables para arrastrar la ventana desde la barra de título
        self._drag_x = 0
        self._drag_y = 0

        self.favoritas = [
            os.path.normpath(p)
            for p in self.config.get("favoritas", [])
            if isinstance(p, str) and os.path.isdir(p)
        ]
        ultima = self.config.get("ultima_carpeta", "")
        self.carpeta_salida = (
            os.path.normpath(ultima) if (ultima and os.path.isdir(ultima)) else ""
        )
        self.mapa_rutas_combo = {}

        # Referencias a iconos
        self.ico_logo = cargar_icono("logo.png", size=(20, 20))
        self.ico_settings = cargar_icono("settings.png", size=(20, 20))
        self.ico_download = cargar_icono("download.png", size=(18, 18))
        self.ico_add = cargar_icono("add.png", size=(15, 15))
        self.ico_trash = cargar_icono("trash.png", size=(15, 15))
        self.ico_star_empty = cargar_icono("star_empty.png", size=(18, 18))
        self.ico_star_filled = cargar_icono("star_filled.png", size=(18, 18))

        self.archivos = []
        self.tab_actual = "links"
        self.modo_var = ctk.StringVar(value="mono")
        self.calidad_var = ctk.StringVar(value="5 (Recomendada)")
        self.normalizar_var = ctk.BooleanVar(
            value=self.config.get("normalizar_volumen", False)
        )
        self.generar_json_var = ctk.BooleanVar(
            value=self.config.get("generar_sounds_json", False)
        )

        self._construir_ui()
        self._refrescar_combo_carpetas()
        self.bind("<FocusIn>", self._al_enfocar_ventana)
        logger.registrar("Aplicación iniciada correctamente.")

    def _activar_icono_barra_tareas(self):
        """Permite que la ventana sin bordes siga apareciendo en la barra de tareas de Windows."""
        if os.name != "nt":
            return
        self.after(10, self._aplicar_estilo_appwindow)

    def _aplicar_estilo_appwindow(self):
        try:
            GWL_EXSTYLE = -20
            WS_EX_APPWINDOW = 0x00040000
            WS_EX_TOOLWINDOW = 0x00000080
            hwnd = ctypes.windll.user32.GetParent(self.winfo_id())
            style = ctypes.windll.user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
            style = (style & ~WS_EX_TOOLWINDOW) | WS_EX_APPWINDOW
            ctypes.windll.user32.SetWindowLongW(hwnd, GWL_EXSTYLE, style)

            # Redondear esquinas de la ventana (Windows 11)
            DWMWA_WINDOW_CORNER_PREFERENCE = 33
            DWMWCP_ROUND = 2
            ctypes.windll.dwmapi.DwmSetWindowAttribute(
                hwnd,
                DWMWA_WINDOW_CORNER_PREFERENCE,
                ctypes.byref(ctypes.c_int(DWMWCP_ROUND)),
                ctypes.sizeof(ctypes.c_int),
            )

            self.withdraw()
            self.after(10, self.deiconify)
        except Exception:
            pass

    def _iniciar_arrastre(self, event):
        self._drag_x = event.x_root - self.winfo_x()
        self._drag_y = event.y_root - self.winfo_y()

    def _arrastrar_ventana(self, event):
        x = event.x_root - self._drag_x
        y = event.y_root - self._drag_y
        self.geometry(f"+{x}+{y}")

    def _minimizar_ventana(self):
        self.update_idletasks()
        self.overrideredirect(False)
        self.state("iconic")
        self.bind("", self._restaurar_sin_bordes)

    def _restaurar_sin_bordes(self, event):
        if self.state() == "normal":
            self.overrideredirect(True)
            self.unbind("")
            self._activar_icono_barra_tareas()

    def _reconstruir_por_tema(self, nombre_tema):
        self.tema = obtener_tema(nombre_tema)
        self.configure(fg_color=self.tema["BG_MAIN"])
        for w in self.winfo_children():
            w.destroy()
        self._construir_ui()
        self._refrescar_combo_carpetas()
        self.actualizar_textbox()

    def _construir_ui(self):
        t = self.tema

        # --- Barra de título personalizada con logo a la izquierda y título centrado ---
        titlebar = ctk.CTkFrame(self, fg_color=t["BG_MAIN"], corner_radius=0, height=34)
        titlebar.pack(fill="x")
        titlebar.pack_propagate(False)

        titlebar.bind("<Button-1>", self._iniciar_arrastre)
        titlebar.bind("<B1-Motion>", self._arrastrar_ventana)

        # Logo a la izquierda
        if self.ico_logo:
            lbl_logo = ctk.CTkLabel(
                titlebar,
                text="",
                image=self.ico_logo,
            )
            lbl_logo.pack(side="left", padx=(12, 0), pady=7)
            lbl_logo.bind("<Button-1>", self._iniciar_arrastre)
            lbl_logo.bind("<B1-Motion>", self._arrastrar_ventana)

        # Título centrado
        lbl_titulo = ctk.CTkLabel(
            titlebar,
            text="MC Audio",
            font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"),
            text_color=t["TEXT_PRIMARY"],
        )
        lbl_titulo.place(relx=0.5, rely=0.5, anchor="center")
        lbl_titulo.bind("<Button-1>", self._iniciar_arrastre)
        lbl_titulo.bind("<B1-Motion>", self._arrastrar_ventana)

        # Controles de ventana (Cerrar y Minimizar) a la derecha
        ctk.CTkButton(
            titlebar,
            text="✕",
            width=36,
            height=28,
            corner_radius=0,
            fg_color="transparent",
            hover_color=ERROR,
            text_color=t["TEXT_MUTED"],
            font=ctk.CTkFont(family="Segoe UI", size=12),
            command=self.destroy,
        ).pack(side="right", padx=(0, 2), pady=3)

        ctk.CTkButton(
            titlebar,
            text="—",
            width=36,
            height=28,
            corner_radius=0,
            fg_color="transparent",
            hover_color=t["BG_CARD"],
            text_color=t["TEXT_MUTED"],
            font=ctk.CTkFont(family="Segoe UI", size=11),
            command=self._minimizar_ventana,
        ).pack(side="right", pady=3)

        # --- Header superior (pestañas) ---
        header = ctk.CTkFrame(self, fg_color=t["BG_CARD"], corner_radius=0, height=54)
        header.pack(fill="x")
        header.pack_propagate(False)

        tabs = ctk.CTkFrame(header, fg_color="transparent")
        tabs.pack(side="left", fill="y", padx=16)

        self.tab_btn_links = ctk.CTkButton(
            tabs,
            text="Modo Rápido (Links)",
            corner_radius=0,
            height=54,
            width=165,
            command=lambda: self._cambiar_tab("links"),
            fg_color=t["ACCENT_DARK"] if self.tab_actual == "links" else "transparent",
            hover_color=t["ACCENT_DARK"],
            text_color=t["ACCENT_LIGHT"] if self.tab_actual == "links" else t["TEXT_MUTED"],
            font=ctk.CTkFont(
                family="Segoe UI",
                size=12,
                weight="bold" if self.tab_actual == "links" else "normal",
            ),
        )
        self.tab_btn_links.pack(side="left")

        self.tab_btn_locales = ctk.CTkButton(
            tabs,
            text="Archivos Locales",
            corner_radius=0,
            height=54,
            width=145,
            command=lambda: self._cambiar_tab("locales"),
            fg_color=t["ACCENT_DARK"] if self.tab_actual == "locales" else "transparent",
            hover_color=t["ACCENT_DARK"],
            text_color=t["ACCENT_LIGHT"] if self.tab_actual == "locales" else t["TEXT_MUTED"],
            font=ctk.CTkFont(
                family="Segoe UI",
                size=12,
                weight="bold" if self.tab_actual == "locales" else "normal",
            ),
        )
        self.tab_btn_locales.pack(side="left")

        # Botón engrane de Ajustes a la derecha
        ctk.CTkButton(
            header,
            text="" if self.ico_settings else "⚙",
            image=self.ico_settings,
            width=38,
            height=34,
            corner_radius=8,
            fg_color="transparent",
            hover_color=t["BG_INPUT"],
            text_color=t["TEXT_PRIMARY"],
            font=ctk.CTkFont(family="Segoe UI", size=18),
            command=lambda: SettingsModal(self, self.config, self._reconstruir_por_tema),
        ).pack(side="right", padx=16)

        ctk.CTkFrame(self, fg_color=t["ACCENT"], height=2, corner_radius=0).pack(fill="x")

        # --- Contenedor principal ---
        main = ctk.CTkFrame(self, fg_color="transparent")
        main.pack(fill="both", expand=True, padx=20, pady=14)

        # Barra compacta superior (estilo Modo Rápido)
        self.barra_accion = ctk.CTkFrame(main, fg_color="transparent")
        self.barra_accion.pack(fill="x", pady=(0, 8))

        self.entry_url = ctk.CTkEntry(
            self.barra_accion,
            placeholder_text="Pega una URL de YouTube o SoundCloud...",
            fg_color=t["BG_INPUT"],
            border_color=t["BORDER_SUBTLE"],
            text_color=t["TEXT_PRIMARY"],
            placeholder_text_color=t["TEXT_MUTED"],
            height=38,
            corner_radius=8,
        )
        self.entry_url.pack(side="left", fill="x", expand=True, padx=(0, 8))

        self.btn_agregar_url = ctk.CTkButton(
            self.barra_accion,
            text="Agregar" if self.ico_add else "+ Agregar",
            image=self.ico_add,
            compound="left",
            width=96,
            height=38,
            fg_color=t["BG_CARD"],
            hover_color=t["ACCENT_DARK"],
            border_width=1,
            border_color=t["BORDER_SUBTLE"],
            command=self._agregar_url_a_cola,
        )
        self.btn_agregar_url.pack(side="left", padx=(0, 8))

        self.menu_modo = ctk.CTkOptionMenu(
            self.barra_accion,
            values=["Mono (3D)", "Estéreo (Música)"],
            command=lambda v: self.modo_var.set("mono" if "Mono" in v else "stereo"),
            fg_color=t["BG_CARD"],
            button_color=t["BG_INPUT"],
            dropdown_fg_color=t["BG_CARD"],
            height=38,
            width=140,
        )
        self.menu_modo.set(
            "Mono (3D)" if self.modo_var.get() == "mono" else "Estéreo (Música)"
        )
        self.menu_modo.pack(side="left", padx=(0, 8))

        self.btn_convertir = ctk.CTkButton(
            self.barra_accion,
            text="" if self.ico_download else "⬇",
            image=self.ico_download,
            width=44,
            height=38,
            fg_color=t["ACCENT_LIGHT"],
            hover_color=t["ACCENT_HOVER"],
            text_color="#13111c",
            font=ctk.CTkFont(size=16, weight="bold"),
            corner_radius=8,
            command=self.iniciar_proceso,
        )
        self.btn_convertir.pack(side="right")

        # Fila de opciones rápidas
        opts = ctk.CTkFrame(
            main,
            fg_color=t["BG_CARD"],
            corner_radius=8,
            border_width=1,
            border_color=t["BORDER_SUBTLE"],
        )
        opts.pack(fill="x", pady=(0, 12))

        ctk.CTkCheckBox(
            opts,
            text="Generar sounds.json",
            variable=self.generar_json_var,
            fg_color=t["ACCENT"],
            hover_color=t["ACCENT_LIGHT"],
            text_color=t["TEXT_PRIMARY"],
            checkbox_width=16,
            checkbox_height=16,
            command=self._guardar_checks,
        ).pack(side="left", padx=14, pady=8)

        ctk.CTkCheckBox(
            opts,
            text="Normalizar volumen",
            variable=self.normalizar_var,
            fg_color=t["ACCENT"],
            hover_color=t["ACCENT_LIGHT"],
            text_color=t["TEXT_PRIMARY"],
            checkbox_width=16,
            checkbox_height=16,
            command=self._guardar_checks,
        ).pack(side="left", padx=14, pady=8)

        ctk.CTkOptionMenu(
            opts,
            variable=self.calidad_var,
            values=[
                "3 (Baja)",
                "4 (Media)",
                "5 (Recomendada)",
                "6 (Alta)",
                "7 (Muy alta)",
                "8 (Máxima)",
            ],
            fg_color=t["BG_INPUT"],
            button_color=t["BG_INPUT"],
            dropdown_fg_color=t["BG_CARD"],
            width=145,
            height=26,
        ).pack(side="right", padx=12, pady=6)

        # Lista central (Descargas / Archivos)
        lista_card = ctk.CTkFrame(
            main,
            fg_color=t["BG_CARD"],
            corner_radius=12,
            border_width=1,
            border_color=t["BORDER_SUBTLE"],
        )
        lista_card.pack(fill="both", expand=True)

        lista_top = ctk.CTkFrame(lista_card, fg_color="transparent")
        lista_top.pack(fill="x", padx=14, pady=(10, 6))

        self.label_contador = ctk.CTkLabel(
            lista_top,
            text="Lista de descargas (0)",
            font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"),
            text_color=t["TEXT_MUTED"],
        )
        self.label_contador.pack(side="left")

        ctk.CTkButton(
            lista_top,
            text="Limpiar",
            image=self.ico_trash,
            compound="left",
            width=88,
            height=26,
            fg_color="transparent",
            border_width=1,
            border_color=t["BORDER_SUBTLE"],
            text_color=t["TEXT_MUTED"],
            command=self.limpiar_lista,
        ).pack(side="right")

        self.btn_subir_locales = ctk.CTkButton(
            lista_top,
            text="Agregar audios" if self.ico_add else "+ Agregar audios",
            image=self.ico_add,
            compound="left",
            width=130,
            height=26,
            fg_color=t["ACCENT_LIGHT"],
            hover_color=t["ACCENT_HOVER"],
            text_color="#13111c",
            font=ctk.CTkFont(size=11, weight="bold"),
            command=self.agregar_archivos,
        )

        self.textbox_lista = ctk.CTkTextbox(
            lista_card,
            fg_color=t["BG_INPUT"],
            border_width=1,
            border_color=t["BORDER_SUBTLE"],
            text_color=t["TEXT_PRIMARY"],
            font=ctk.CTkFont(family="Consolas", size=12),
            corner_radius=8,
            state="disabled",
        )
        self.textbox_lista.pack(fill="both", expand=True, padx=14, pady=(0, 12))

        # --- Footer "Opciones de salida" ---
        footer = ctk.CTkFrame(
            self,
            fg_color=t["BG_CARD"],
            corner_radius=0,
            border_width=1,
            border_color=t["BORDER_SUBTLE"],
        )
        footer.pack(fill="x", side="bottom")

        ctk.CTkLabel(
            footer,
            text="Opciones de salida",
            font=ctk.CTkFont(family="Segoe UI", size=11, weight="bold"),
            text_color=t["TEXT_PRIMARY"],
        ).pack(pady=(6, 0))

        inner = ctk.CTkFrame(footer, fg_color="transparent")
        inner.pack(fill="x", padx=20, pady=(6, 6))

        self.btn_favorito = ctk.CTkButton(
            inner,
            text="" if self.ico_star_empty else "☆",
            image=self.ico_star_empty,
            command=self._toggle_favorito,
            fg_color=t["BG_INPUT"],
            hover_color=t["ACCENT_DARK"],
            border_width=1,
            border_color=t["BORDER_SUBTLE"],
            text_color=t["TEXT_MUTED"],
            font=ctk.CTkFont(size=16),
            corner_radius=7,
            width=36,
            height=34,
        )
        self.btn_favorito.pack(side="left", padx=(0, 8))

        self.combo_salida = ctk.CTkOptionMenu(
            inner,
            values=[OPCION_EXPLORAR],
            command=self._al_seleccionar_opcion_salida,
            fg_color=t["BG_INPUT"],
            button_color=t["BG_CARD"],
            dropdown_fg_color=t["BG_CARD"],
            text_color=t["TEXT_PRIMARY"],
            corner_radius=7,
            height=34,
            anchor="w",
        )
        self.combo_salida.pack(side="left", fill="x", expand=True)

        self.progress = ctk.CTkProgressBar(
            footer,
            height=3,
            fg_color=t["BG_INPUT"],
            progress_color=t["ACCENT_LIGHT"],
            corner_radius=0,
        )
        self.progress.pack(fill="x", padx=20, pady=(2, 4))
        self.progress.set(0)

        self.label_estado = ctk.CTkLabel(
            footer,
            text="En espera",
            font=ctk.CTkFont(family="Segoe UI", size=11),
            text_color=t["TEXT_MUTED"],
        )
        self.label_estado.pack(pady=(0, 6))

        self._cambiar_tab(self.tab_actual)

    def _guardar_checks(self):
        self.config["generar_sounds_json"] = self.generar_json_var.get()
        self.config["normalizar_volumen"] = self.normalizar_var.get()
        guardar_config(self.config)

    def _cambiar_tab(self, tab):
        t = self.tema
        self.tab_actual = tab
        if tab == "links":
            self.tab_btn_links.configure(
                fg_color=t["ACCENT_DARK"],
                text_color=t["ACCENT_LIGHT"],
                font=ctk.CTkFont(size=12, weight="bold"),
            )
            self.tab_btn_locales.configure(
                fg_color="transparent",
                text_color=t["TEXT_MUTED"],
                font=ctk.CTkFont(size=12),
            )
            self.entry_url.configure(state="normal")
            self.btn_agregar_url.configure(state="normal")
            self.btn_subir_locales.pack_forget()
        else:
            self.tab_btn_locales.configure(
                fg_color=t["ACCENT_DARK"],
                text_color=t["ACCENT_LIGHT"],
                font=ctk.CTkFont(size=12, weight="bold"),
            )
            self.tab_btn_links.configure(
                fg_color="transparent",
                text_color=t["TEXT_MUTED"],
                font=ctk.CTkFont(size=12),
            )
            self.entry_url.configure(state="disabled")
            self.btn_agregar_url.configure(state="disabled")
            self.btn_subir_locales.pack(side="right", padx=(0, 8))
        self.actualizar_textbox()

    def _al_enfocar_ventana(self, event):
        if (
            event.widget == self
            and self.tab_actual == "links"
            and self.config.get("auto_pegar_url", True)
        ):
            try:
                contenido = self.clipboard_get()
            except tk.TclError:
                return
            url = extraer_url_soportada(contenido)
            if url and self.entry_url.get().strip() != url:
                self.entry_url.delete(0, "end")
                self.entry_url.insert(0, url)
                self.label_estado.configure(
                    text="URL auto-pegada desde el portapapeles",
                    text_color=self.tema["ACCENT_LIGHT"],
                )

    def _agregar_url_a_cola(self):
        url = extraer_url_soportada(self.entry_url.get())
        if not url:
            AlertaModal(
                self,
                "URL inválida",
                "Pega un link válido de YouTube o SoundCloud.",
                self.tema,
                tipo="warning",
            )
            return
        if url not in self.archivos:
            self.archivos.append(url)
        self.entry_url.delete(0, "end")
        self.actualizar_textbox()

    def agregar_archivos(self):
        nuevos = filedialog.askopenfilenames(
            title="Selecciona archivos MP3 o WAV",
            filetypes=[("Archivos de audio", "*.mp3 *.wav")],
        )
        for ruta in nuevos:
            if ruta not in self.archivos:
                self.archivos.append(ruta)
        self.actualizar_textbox()

    def limpiar_lista(self):
        self.archivos.clear()
        self.progress.set(0)
        self.label_estado.configure(text="En espera", text_color=self.tema["TEXT_MUTED"])
        self.actualizar_textbox()

    def actualizar_textbox(self):
        self.label_contador.configure(text=f"Lista de cola ({len(self.archivos)})")
        self.textbox_lista.configure(state="normal")
        self.textbox_lista.delete("1.0", "end")
        if not self.archivos:
            self.textbox_lista.insert("end", "\n  Aquí aparecerán tus descargas / archivos.")
        else:
            for item in self.archivos:
                if item.startswith("http"):
                    self.textbox_lista.insert("end", f"  🔗  {item}\n")
                else:
                    nombre = os.path.basename(item)
                    self.textbox_lista.insert(
                        "end", f"  🎵  {nombre}   →   {limpiar_nombre(nombre)}.ogg\n"
                    )
        self.textbox_lista.configure(state="disabled")

    # --- ComboBox de salida y Favoritos ---
    def _acortar_ruta(self, ruta, max_len=48):
        return ruta if len(ruta) <= max_len else "..." + ruta[-(max_len - 3) :]

    def _refrescar_combo_carpetas(self):
        self.mapa_rutas_combo = {}
        opciones = []
        for fav in self.favoritas:
            etiqueta = f"★  {self._acortar_ruta(fav)}"
            self.mapa_rutas_combo[etiqueta] = fav
            opciones.append(etiqueta)
        if self.carpeta_salida and self.carpeta_salida not in self.favoritas:
            etiqueta = f"🕒  {self._acortar_ruta(self.carpeta_salida)}"
            self.mapa_rutas_combo[etiqueta] = self.carpeta_salida
            opciones.append(etiqueta)
        opciones.append(OPCION_EXPLORAR)

        self.combo_salida.configure(values=opciones)
        if self.carpeta_salida:
            etiqueta_actual = next(
                (k for k, v in self.mapa_rutas_combo.items() if v == self.carpeta_salida),
                opciones[0],
            )
            self.combo_salida.set(etiqueta_actual)
        else:
            self.combo_salida.set("Carpeta por defecto (origen / Descargas)")
        self._actualizar_estrella()

    def _actualizar_estrella(self):
        es_fav = bool(self.carpeta_salida and self.carpeta_salida in self.favoritas)
        if es_fav:
            self.btn_favorito.configure(
                image=self.ico_star_filled,
                text="" if self.ico_star_filled else "★",
                text_color=GOLD,
                border_color=GOLD,
            )
        else:
            self.btn_favorito.configure(
                image=self.ico_star_empty,
                text="" if self.ico_star_empty else "☆",
                text_color=self.tema["TEXT_MUTED"],
                border_color=self.tema["BORDER_SUBTLE"],
            )

    def _toggle_favorito(self):
        if not self.carpeta_salida:
            AlertaModal(
                self,
                "Sin carpeta",
                "Elige una carpeta primero desde el menú desplegable.",
                self.tema,
                tipo="warning",
            )
            return
        if self.carpeta_salida in self.favoritas:
            self.favoritas.remove(self.carpeta_salida)
        else:
            self.favoritas.append(self.carpeta_salida)
        self.config["favoritas"] = self.favoritas
        guardar_config(self.config)
        self._refrescar_combo_carpetas()

    def _al_seleccionar_opcion_salida(self, opcion):
        if opcion == OPCION_EXPLORAR:
            carpeta = filedialog.askdirectory(
                title="Selecciona la carpeta de salida",
                initialdir=self.carpeta_salida
                if self.carpeta_salida
                else os.path.expanduser("~"),
            )
            if carpeta:
                self.carpeta_salida = os.path.normpath(carpeta)
                self.config["ultima_carpeta"] = self.carpeta_salida
                guardar_config(self.config)
            self._refrescar_combo_carpetas()
        elif opcion in self.mapa_rutas_combo:
            self.carpeta_salida = self.mapa_rutas_combo[opcion]
            self.config["ultima_carpeta"] = self.carpeta_salida
            guardar_config(self.config)
            self._actualizar_estrella()

    # --- Procesamiento ---
    def iniciar_proceso(self):
        if self.tab_actual == "links":
            url_directa = extraer_url_soportada(self.entry_url.get())
            if url_directa and url_directa not in self.archivos:
                self.archivos.append(url_directa)
                self.entry_url.delete(0, "end")
                self.actualizar_textbox()

        if not self.archivos:
            AlertaModal(
                self,
                "Cola vacía",
                "Agrega al menos un archivo o una URL.",
                self.tema,
                tipo="warning",
            )
            return

        self.btn_convertir.configure(state="disabled")
        self.progress.set(0)
        threading.Thread(target=self._procesar_cola, daemon=True).start()

    def _procesar_cola(self):
        items = list(self.archivos)
        total = len(items)
        es_mono = self.modo_var.get() == "mono"
        calidad = self.calidad_var.get().split()[0]
        normalizar = self.normalizar_var.get()
        generar_json = self.generar_json_var.get()
        carpeta_base = (
            self.carpeta_salida
            if self.carpeta_salida
            else os.path.join(os.path.expanduser("~"), "Downloads")
        )
        os.makedirs(carpeta_base, exist_ok=True)

        # Lógica de Cookies desde Ajustes
        modo_cookies = self.config.get("modo_cookies", "Archivo Manual")
        ruta_config = self.config.get("ruta_cookies", "")
        if modo_cookies == "Archivo Manual" and ruta_config and os.path.exists(ruta_config):
            ruta_cookies = ruta_config
        elif modo_cookies == "Archivo Manual":
            base_app = (
                os.path.dirname(sys.executable)
                if getattr(sys, "frozen", False)
                else os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            )
            ruta_cookies = os.path.join(base_app, "cookies.txt")
        else:
            ruta_cookies = ""  # "No usar"

        exitosos = 0
        errores = []
        generados = {}

        for idx, item in enumerate(items, start=1):
            try:
                if item.startswith("http"):
                    self.after(
                        0,
                        lambda i=idx: self.label_estado.configure(
                            text=f"Descargando ({i}/{total})...",
                            text_color=self.tema["ACCENT_LIGHT"],
                        ),
                    )
                    with tempfile.TemporaryDirectory() as tmpdir:
                        titulo, archivo_tmp = descargar_audio_url(
                            item, tmpdir, ruta_cookies
                        )
                        nombre_limpio = limpiar_nombre(titulo)
                        ruta_salida = os.path.join(carpeta_base, f"{nombre_limpio}.ogg")
                        self.after(
                            0,
                            lambda t=titulo, i=idx: self.label_estado.configure(
                                text=f"Convirtiendo ({i}/{total}): {t}",
                                text_color=self.tema["ACCENT_LIGHT"],
                            ),
                        )
                        convertir_con_ffmpeg(
                            archivo_tmp, ruta_salida, es_mono, calidad, normalizar
                        )
                        generados.setdefault(carpeta_base, []).append(nombre_limpio)
                else:
                    nombre = os.path.basename(item)
                    nombre_limpio = limpiar_nombre(nombre)
                    destino = (
                        self.carpeta_salida
                        if self.carpeta_salida
                        else os.path.dirname(item)
                    )
                    ruta_salida = os.path.join(destino, f"{nombre_limpio}.ogg")
                    self.after(
                        0,
                        lambda n=nombre, i=idx: self.label_estado.configure(
                            text=f"Convirtiendo ({i}/{total}): {n}",
                            text_color=self.tema["ACCENT_LIGHT"],
                        ),
                    )
                    convertir_con_ffmpeg(
                        item, ruta_salida, es_mono, calidad, normalizar
                    )
                    generados.setdefault(destino, []).append(nombre_limpio)

                exitosos += 1
                if (
                    self.config.get("sonidos_activos", True)
                    and self.config.get("cuando_sonar") == "Por cada archivo"
                ):
                    reproducir_sonido(
                        "exito",
                        self.config.get("sonido_exito", ""),
                        self.config.get("volumen_sonidos", 70),
                    )
            except Exception as e:
                errores.append(f"{item}: {str(e)[:120]}")
                logger.registrar(f"Error en {item}: {e}", nivel="ERROR")
                if (
                    self.config.get("sonidos_activos", True)
                    and self.config.get("cuando_sonar") == "Por cada archivo"
                ):
                    reproducir_sonido(
                        "error",
                        self.config.get("sonido_error", ""),
                        self.config.get("volumen_sonidos", 70),
                    )

            self.after(0, lambda v=idx / total: self.progress.set(v))

        if generar_json and generados:
            for carpeta, nombres in generados.items():
                try:
                    actualizar_sounds_json(carpeta, nombres, es_stereo=not es_mono)
                except OSError as e:
                    errores.append(f"sounds.json: {e}")

        self.after(0, lambda: self._finalizar(exitosos, total, errores))

    def _finalizar(self, exitosos, total, errores):
        self.btn_convertir.configure(state="normal")
        self.label_estado.configure(
            text=f"Completado: {exitosos}/{total} archivos",
            text_color=SUCCESS if not errores else WARNING,
        )

        if (
            self.config.get("sonidos_activos", True)
            and self.config.get("cuando_sonar", "Al terminar todo") == "Al terminar todo"
        ):
            tipo_snd = "error" if errores else "exito"
            clave_snd = "sonido_error" if errores else "sonido_exito"
            reproducir_sonido(
                tipo_snd,
                self.config.get(clave_snd, ""),
                self.config.get("volumen_sonidos", 70),
            )

        if errores:
            AlertaModal(
                self,
                "Completado con errores",
                f"Se procesaron {exitosos} de {total}.\n\n" + "\n".join(errores),
                self.tema,
                tipo="warning",
            )
        else:
            extra = " + sounds.json" if self.generar_json_var.get() else ""
            AlertaModal(
                self,
                "Listo",
                f"Se convirtieron {exitosos} archivos .ogg para Minecraft{extra}.",
                self.tema,
                tipo="info",
            )