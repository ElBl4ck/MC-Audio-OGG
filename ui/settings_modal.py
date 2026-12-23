import json
import os
import webbrowser
from tkinter import colorchooser, filedialog
import customtkinter as ctk
from config import guardar_config
from logger import logger
from sounds import reproducir_sonido
import ctypes
from theme import (
    ERROR,
    SUCCESS,
    WARNING,
    guardar_tema_personalizado,
    obtener_tema,
    obtener_todos_los_temas,
)
from ui.modals import AlertaModal


class SettingsModal(ctk.CTkToplevel):
    def __init__(self, parent, config, al_aplicar_tema):
        super().__init__(parent)
        self.parent_app = parent
        self.config = config
        self.al_aplicar_tema = al_aplicar_tema
        self.tema = obtener_tema(self.config.get("tema", "Tokyo Night"))

        self.title("Ajustes")
        self.geometry("840x614")
        self.resizable(False, False)
        self.configure(fg_color=self.tema["BG_MAIN"])
        self.transient(parent)

        # Barra personalizada sin bordes nativos
        self.overrideredirect(True)
        self._drag_x = 0
        self._drag_y = 0
        self.after(10, self._redondear_esquinas)

        self.seccion_actual = "general"
        self.tema_seleccionado = self.config.get("tema", "Tokyo Night")
        self.paleta_borrador = obtener_tema(self.tema_seleccionado)

        self._construir_ui()
        self._mostrar_seccion("general")

        self.update_idletasks()
        x = parent.winfo_x() + (parent.winfo_width() - 840) // 2
        y = parent.winfo_y() + (parent.winfo_height() - 614) // 2
        self.geometry(f"840x614+{x}+{y}")

        self.bind("<Escape>", lambda e: self._cerrar())
        self.protocol("WM_DELETE_WINDOW", self._cerrar)
        self.grab_set()
        self.focus_force()

    def _redondear_esquinas(self):
        if os.name != "nt":
            return
        try:
            hwnd = ctypes.windll.user32.GetParent(self.winfo_id())
            DWMWA_WINDOW_CORNER_PREFERENCE = 33
            DWMWCP_ROUND = 2
            ctypes.windll.dwmapi.DwmSetWindowAttribute(
                hwnd,
                DWMWA_WINDOW_CORNER_PREFERENCE,
                ctypes.byref(ctypes.c_int(DWMWCP_ROUND)),
                ctypes.sizeof(ctypes.c_int),
            )
        except Exception:
            pass

    def _iniciar_arrastre(self, event):
        self._drag_x = event.x_root - self.winfo_x()
        self._drag_y = event.y_root - self.winfo_y()

    def _arrastrar_ventana(self, event):
        x = event.x_root - self._drag_x
        y = event.y_root - self._drag_y
        self.geometry(f"+{x}+{y}")

    def _construir_ui(self):

        titlebar = ctk.CTkFrame(
            self, fg_color=self.tema["BG_MAIN"], corner_radius=0, height=34
        )
        titlebar.pack(fill="x")
        titlebar.pack_propagate(False)
        titlebar.bind("<Button-1>", self._iniciar_arrastre)
        titlebar.bind("<B1-Motion>", self._arrastrar_ventana)

        lbl_titulo = ctk.CTkLabel(
            titlebar,
            text="Ajustes",
            font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"),
            text_color=self.tema.get("ACCENT_HOVER", "#d8c8ff"),
        )
        lbl_titulo.place(relx=0.5, rely=0.5, anchor="center")
        lbl_titulo.bind("<Button-1>", self._iniciar_arrastre)
        lbl_titulo.bind("<B1-Motion>", self._arrastrar_ventana)

        ctk.CTkButton(
            titlebar,
            text="✕",
            width=36,
            height=28,
            corner_radius=0,
            fg_color="transparent",
            hover_color=ERROR,
            text_color=self.tema["TEXT_MUTED"],
            font=ctk.CTkFont(family="Segoe UI", size=12),
            command=self._cerrar,
        ).pack(side="right", padx=(0, 4), pady=3)

        # Línea sutil separadora debajo de la barra
        ctk.CTkFrame(
            self, fg_color=self.tema["BORDER_SUBTLE"], height=1, corner_radius=0
        ).pack(fill="x")
        # Barra lateral izquierda

        self.sidebar = ctk.CTkFrame(
            self,
            fg_color=self.tema["BG_CARD"],
            width=180,
            corner_radius=0,
            border_width=1,
            border_color=self.tema["BORDER_SUBTLE"],
        )
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)

        ctk.CTkLabel(
            self.sidebar,
            text="Opciones",
            font=ctk.CTkFont(family="Segoe UI", size=14, weight="bold"),
            text_color=self.tema["TEXT_PRIMARY"],
        ).pack(pady=(20, 14), padx=16, anchor="w")

        self.nav_btns = {}
        opciones_nav = [
            ("general", "General"),
            ("apariencia", "Apariencia"),
            ("cookies", "Cookies"),
            ("consola", "Consola"),
        ]
        for clave, texto in opciones_nav:
            btn = ctk.CTkButton(
                self.sidebar,
                text=texto,
                anchor="w",
                command=lambda c=clave: self._mostrar_seccion(c),
                fg_color="transparent",
                hover_color=self.tema["BG_INPUT"],
                text_color=self.tema["TEXT_MUTED"],
                font=ctk.CTkFont(family="Segoe UI", size=12),
                corner_radius=7,
                height=34,
            )
            btn.pack(fill="x", padx=12, pady=3)
            self.nav_btns[clave] = btn

        # Panel derecho
        self.content = ctk.CTkFrame(self, fg_color="transparent")
        self.content.pack(side="right", fill="both", expand=True, padx=22, pady=18)

        self.paginas = {
            "general": self._crear_pagina_general(),
            "apariencia": self._crear_pagina_apariencia(),
            "cookies": self._crear_pagina_cookies(),
            "consola": self._crear_pagina_consola(),
        }

    def _mostrar_seccion(self, clave):
        self.seccion_actual = clave
        for k, pag in self.paginas.items():
            pag.pack_forget()
            btn = self.nav_btns[k]
            if k == clave:
                btn.configure(
                    fg_color=self.tema["ACCENT_DARK"],
                    text_color=self.tema["ACCENT_LIGHT"],
                    font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"),
                )
            else:
                btn.configure(
                    fg_color="transparent",
                    text_color=self.tema["TEXT_MUTED"],
                    font=ctk.CTkFont(family="Segoe UI", size=12),
                )
        self.paginas[clave].pack(fill="both", expand=True)
        if clave == "consola":
            self._refrescar_consola()

    # ==========================================================
    # PÁGINA GENERAL
    # ==========================================================
    def _crear_pagina_general(self):
        frame = ctk.CTkScrollableFrame(self.content, fg_color="transparent")

        ctk.CTkLabel(
            frame,
            text="Ajustes Generales",
            font=ctk.CTkFont(family="Segoe UI", size=18, weight="bold"),
            text_color=self.tema["ACCENT_LIGHT"],
        ).pack(anchor="w", pady=(0, 8))

        ctk.CTkFrame(frame, fg_color=self.tema["ACCENT"], height=2).pack(
            fill="x", pady=(0, 14)
        )

        row_auto = ctk.CTkFrame(frame, fg_color="transparent")
        row_auto.pack(fill="x", pady=6)
        info_auto = ctk.CTkFrame(row_auto, fg_color="transparent")
        info_auto.pack(side="left", fill="x", expand=True)
        ctk.CTkLabel(
            info_auto,
            text="Auto-pegar URL del portapapeles",
            font=ctk.CTkFont(family="Segoe UI", size=13, weight="bold"),
            text_color=self.tema["TEXT_PRIMARY"],
        ).pack(anchor="w")
        ctk.CTkLabel(
            info_auto,
            text="Al volver a la ventana en la pestaña Links, pega la URL copiada.",
            font=ctk.CTkFont(family="Segoe UI", size=11),
            text_color=self.tema["TEXT_MUTED"],
        ).pack(anchor="w")

        self.sw_auto = ctk.CTkSwitch(
            row_auto,
            text="",
            command=self._guardar_generales,
            progress_color=self.tema["ACCENT_LIGHT"],
        )
        self.sw_auto.pack(side="right")
        if self.config.get("auto_pegar_url", True):
            self.sw_auto.select()

        # Sección Sonidos
        ctk.CTkLabel(
            frame,
            text="Sonidos",
            font=ctk.CTkFont(family="Segoe UI", size=15, weight="bold"),
            text_color=self.tema["ACCENT_LIGHT"],
        ).pack(anchor="w", pady=(20, 8))

        row_snd = ctk.CTkFrame(frame, fg_color="transparent")
        row_snd.pack(fill="x", pady=6)
        ctk.CTkLabel(
            row_snd,
            text="Sonido al terminar un proceso",
            font=ctk.CTkFont(family="Segoe UI", size=13, weight="bold"),
            text_color=self.tema["TEXT_PRIMARY"],
        ).pack(side="left")
        self.sw_sonidos = ctk.CTkSwitch(
            row_snd,
            text="",
            command=self._guardar_generales,
            progress_color=self.tema["ACCENT_LIGHT"],
        )
        self.sw_sonidos.pack(side="right")
        if self.config.get("sonidos_activos", True):
            self.sw_sonidos.select()

        row_cuando = ctk.CTkFrame(frame, fg_color="transparent")
        row_cuando.pack(fill="x", pady=8)
        ctk.CTkLabel(
            row_cuando,
            text="Cuándo sonar",
            font=ctk.CTkFont(family="Segoe UI", size=12),
            text_color=self.tema["TEXT_PRIMARY"],
        ).pack(side="left")
        self.menu_cuando = ctk.CTkOptionMenu(
            row_cuando,
            values=["Al terminar todo", "Por cada archivo"],
            command=lambda _: self._guardar_generales(),
            fg_color=self.tema["BG_CARD"],
            button_color=self.tema["BG_INPUT"],
            dropdown_fg_color=self.tema["BG_CARD"],
            width=165,
        )
        self.menu_cuando.set(self.config.get("cuando_sonar", "Al terminar todo"))
        self.menu_cuando.pack(side="right")

        for clave, titulo in [
            ("sonido_exito", "Sonido de éxito"),
            ("sonido_error", "Sonido de error"),
        ]:
            row = ctk.CTkFrame(frame, fg_color="transparent")
            row.pack(fill="x", pady=6)
            ctk.CTkLabel(
                row,
                text=titulo,
                font=ctk.CTkFont(family="Segoe UI", size=12),
                text_color=self.tema["TEXT_PRIMARY"],
            ).pack(side="left")

            ctk.CTkButton(
                row,
                text="Restablecer",
                width=85,
                height=28,
                fg_color="transparent",
                border_width=1,
                border_color=self.tema["BORDER_SUBTLE"],
                text_color=self.tema["TEXT_MUTED"],
                command=lambda k=clave: self._restablecer_sonido(k),
            ).pack(side="right", padx=(6, 0))

            ctk.CTkButton(
                row,
                text="Elegir...",
                width=75,
                height=28,
                fg_color=self.tema["BG_CARD"],
                hover_color=self.tema["ACCENT_DARK"],
                command=lambda k=clave: self._elegir_sonido(k),
            ).pack(side="right", padx=(6, 0))

            ctk.CTkButton(
                row,
                text="Probar",
                width=68,
                height=28,
                fg_color=self.tema["BG_CARD"],
                hover_color=self.tema["ACCENT_DARK"],
                command=lambda k=clave: reproducir_sonido(
                    "exito" if k == "sonido_exito" else "error",
                    self.config.get(k, ""),
                    self.config.get("volumen_sonidos", 70),
                ),
            ).pack(side="right")

        row_vol = ctk.CTkFrame(frame, fg_color="transparent")
        row_vol.pack(fill="x", pady=(14, 6))
        ctk.CTkLabel(
            row_vol,
            text="Volumen",
            font=ctk.CTkFont(family="Segoe UI", size=12),
            text_color=self.tema["TEXT_PRIMARY"],
        ).pack(side="left")
        self.lbl_vol = ctk.CTkLabel(
            row_vol,
            text=f"{self.config.get('volumen_sonidos', 70)}%",
            font=ctk.CTkFont(family="Segoe UI", size=12),
            text_color=self.tema["TEXT_MUTED"],
            width=42,
        )
        self.lbl_vol.pack(side="right")
        self.slider_vol = ctk.CTkSlider(
            row_vol,
            from_=0,
            to=100,
            number_of_steps=20,
            progress_color=self.tema["ACCENT_LIGHT"],
            button_color=self.tema["ACCENT_LIGHT"],
            command=self._al_cambiar_volumen,
            width=180,
        )
        self.slider_vol.set(self.config.get("volumen_sonidos", 70))
        self.slider_vol.pack(side="right", padx=10)

        return frame

    # ==========================================================
    # PÁGINA APARIENCIA (Previsualizador + Cards + Editor)
    # ==========================================================
    def _crear_pagina_apariencia(self):
        root = ctk.CTkFrame(self.content, fg_color="transparent")

        # Título superior
        ctk.CTkLabel(
            root,
            text="Apariencia",
            font=ctk.CTkFont(family="Segoe UI", size=18, weight="bold"),
            text_color=self.tema["ACCENT_LIGHT"],
        ).pack(anchor="w", pady=(0, 8))
        ctk.CTkFrame(root, fg_color=self.tema["ACCENT"], height=2).pack(
            fill="x", pady=(0, 10)
        )

        # Área desplazable central
        scroll = ctk.CTkScrollableFrame(root, fg_color="transparent")
        scroll.pack(fill="both", expand=True)

        # --- Fila superior: Previsualizador (izq) + Cards de temas (der) ---
        top_row = ctk.CTkFrame(scroll, fg_color="transparent")
        top_row.pack(fill="x", pady=(0, 16))
        top_row.grid_columnconfigure(0, weight=1)
        top_row.grid_columnconfigure(1, weight=1)

        # 1) Previsualizador en vivo
        self.prev_card = ctk.CTkFrame(
            top_row,
            fg_color=self.paleta_borrador["BG_CARD"],
            corner_radius=12,
            border_width=1,
            border_color=self.paleta_borrador["BORDER_SUBTLE"],
            width=310,
            height=210,
        )
        self.prev_card.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        self.prev_card.pack_propagate(False)

        prev_inner = ctk.CTkFrame(self.prev_card, fg_color="transparent")
        prev_inner.pack(fill="both", expand=True, padx=12, pady=10)

        # Mini pestañas
        prev_tabs = ctk.CTkFrame(prev_inner, fg_color="transparent")
        prev_tabs.pack(fill="x", pady=(0, 8))
        self.prev_tab_activa = ctk.CTkLabel(
            prev_tabs,
            text="Pestaña",
            font=ctk.CTkFont(size=10, weight="bold"),
            text_color=self.paleta_borrador["TEXT_PRIMARY"],
        )
        self.prev_tab_activa.pack(side="left", padx=(0, 10))
        self.prev_tab_inactiva = ctk.CTkLabel(
            prev_tabs,
            text="Otra   Más",
            font=ctk.CTkFont(size=10),
            text_color=self.paleta_borrador["TEXT_MUTED"],
        )
        self.prev_tab_inactiva.pack(side="left")

        # Cuerpo dividido: controles a la izq + mini reproductor a la der
        prev_body = ctk.CTkFrame(prev_inner, fg_color="transparent")
        prev_body.pack(fill="both", expand=True)

        prev_left = ctk.CTkFrame(prev_body, fg_color="transparent")
        prev_left.pack(side="left", fill="both", expand=True, padx=(0, 8))

        r1 = ctk.CTkFrame(prev_left, fg_color="transparent")
        r1.pack(fill="x", pady=3)
        self.prev_input = ctk.CTkFrame(
            r1,
            fg_color=self.paleta_borrador["BG_INPUT"],
            corner_radius=6,
            border_width=1,
            border_color=self.paleta_borrador["BORDER_SUBTLE"],
            height=24,
        )
        self.prev_input.pack(side="left", fill="x", expand=True, padx=(0, 5))
        self.prev_btn_aplicar = ctk.CTkLabel(
            r1,
            text="Aplicar",
            width=48,
            height=24,
            corner_radius=6,
            fg_color=self.paleta_borrador["ACCENT_LIGHT"],
            text_color="#13111c",
            font=ctk.CTkFont(size=9, weight="bold"),
        )
        self.prev_btn_aplicar.pack(side="right")

        r2 = ctk.CTkFrame(prev_left, fg_color="transparent")
        r2.pack(fill="x", pady=3)
        self.prev_sel = ctk.CTkLabel(
            r2,
            text="Seleccionado",
            height=22,
            corner_radius=6,
            fg_color=self.paleta_borrador["ACCENT_DARK"],
            text_color=self.paleta_borrador["TEXT_PRIMARY"],
            font=ctk.CTkFont(size=9),
        )
        self.prev_sel.pack(side="left", fill="x", expand=True, padx=(0, 6))
        self.prev_muted = ctk.CTkLabel(
            r2,
            text="Secundario",
            text_color=self.paleta_borrador["TEXT_MUTED"],
            font=ctk.CTkFont(size=9),
        )
        self.prev_muted.pack(side="right")

        # Puntos de acento y estado
        r3 = ctk.CTkFrame(prev_left, fg_color="transparent")
        r3.pack(fill="x", pady=6)
        self.prev_dot_accent = ctk.CTkFrame(
            r3, width=10, height=10, corner_radius=5, fg_color=self.paleta_borrador["ACCENT"]
        )
        self.prev_dot_accent.pack(side="left", padx=(0, 4))
        self.prev_lbl_accent = ctk.CTkLabel(
            r3,
            text="Acento",
            font=ctk.CTkFont(size=9),
            text_color=self.paleta_borrador["TEXT_PRIMARY"],
        )
        self.prev_lbl_accent.pack(side="left", padx=(0, 10))
        for col in (SUCCESS, WARNING, ERROR, self.paleta_borrador["ACCENT_LIGHT"]):
            ctk.CTkFrame(r3, width=8, height=8, corner_radius=4, fg_color=col).pack(
                side="left", padx=2
            )

        self.prev_progress = ctk.CTkProgressBar(
            prev_left,
            height=5,
            fg_color=self.paleta_borrador["BG_INPUT"],
            progress_color=self.paleta_borrador["ACCENT_LIGHT"],
        )
        self.prev_progress.set(0.62)
        self.prev_progress.pack(fill="x", pady=6)

        self.prev_list_item = ctk.CTkLabel(
            prev_left,
            text="  Elemento de una lista",
            anchor="w",
            height=24,
            corner_radius=6,
            fg_color=self.paleta_borrador["BG_INPUT"],
            text_color=self.paleta_borrador["TEXT_PRIMARY"],
            font=ctk.CTkFont(size=9),
        )
        self.prev_list_item.pack(fill="x", pady=(4, 0))

        # Mini reproductor a la derecha
        self.prev_thumb = ctk.CTkFrame(
            prev_body,
            fg_color=self.paleta_borrador["BG_MAIN"],
            corner_radius=8,
            border_width=1,
            border_color=self.paleta_borrador["BORDER_SUBTLE"],
            width=76,
        )
        self.prev_thumb.pack(side="right", fill="y")
        self.prev_thumb.pack_propagate(False)
        ctk.CTkLabel(
            self.prev_thumb,
            text="▶",
            font=ctk.CTkFont(size=22),
            text_color=self.paleta_borrador["TEXT_PRIMARY"],
        ).place(relx=0.5, rely=0.4, anchor="center")

        # 2) Columna derecha: botones + cards de temas
        themes_col = ctk.CTkFrame(top_row, fg_color="transparent")
        themes_col.grid(row=0, column=1, sticky="nsew")

        themes_actions = ctk.CTkFrame(themes_col, fg_color="transparent")
        themes_actions.pack(fill="x", pady=(0, 8))

        ctk.CTkButton(
            themes_actions,
            text="Importar JSON",
            height=28,
            width=105,
            fg_color=self.tema["BG_CARD"],
            hover_color=self.tema["ACCENT_DARK"],
            border_width=1,
            border_color=self.tema["BORDER_SUBTLE"],
            font=ctk.CTkFont(size=11),
            command=self._importar_tema_json,
        ).pack(side="left", padx=(0, 6))

        ctk.CTkLabel(
            themes_col,
            text="Temas disponibles",
            font=ctk.CTkFont(family="Segoe UI", size=11, weight="bold"),
            text_color=self.tema["TEXT_MUTED"],
        ).pack(anchor="w", pady=(0, 6))

        self.grid_temas = ctk.CTkFrame(themes_col, fg_color="transparent")
        self.grid_temas.pack(fill="both", expand=True)
        self.theme_cards = {}
        self._renderizar_cards_temas()

        # --- Sección Colores (Editor para crear tu propio tema) ---
        ctk.CTkLabel(
            scroll,
            text="Colores (Personalizar tema)",
            font=ctk.CTkFont(family="Segoe UI", size=15, weight="bold"),
            text_color=self.tema["ACCENT_LIGHT"],
        ).pack(anchor="w", pady=(6, 4))
        ctk.CTkLabel(
            scroll,
            text="Haz clic en cualquier cuadro de color para editarlo y verlo al instante en el previsualizador.",
            font=ctk.CTkFont(size=11),
            text_color=self.tema["TEXT_MUTED"],
        ).pack(anchor="w", pady=(0, 10))

        grid_colores = ctk.CTkFrame(scroll, fg_color="transparent")
        grid_colores.pack(fill="x", pady=(0, 8))
        grid_colores.grid_columnconfigure(0, weight=1)
        grid_colores.grid_columnconfigure(1, weight=1)

        campos_color = [
            ("BG_MAIN", "Fondo principal"),
            ("TEXT_PRIMARY", "Texto principal"),
            ("BG_CARD", "Fondo tarjetas"),
            ("TEXT_MUTED", "Texto secundario"),
            ("BG_INPUT", "Fondo inputs"),
            ("ACCENT", "Acento"),
            ("BORDER_SUBTLE", "Bordes"),
            ("ACCENT_LIGHT", "Segundo acento"),
            ("ACCENT_DARK", "Selección / Hover"),
        ]

        self.color_swatches = {}
        for idx, (clave, etiqueta) in enumerate(campos_color):
            r, c = divmod(idx, 2)
            row = ctk.CTkFrame(grid_colores, fg_color="transparent")
            row.grid(row=r, column=c, sticky="ew", padx=(0 if c == 0 else 14, 0), pady=4)

            ctk.CTkLabel(
                row,
                text=etiqueta,
                font=ctk.CTkFont(size=12),
                text_color=self.tema["TEXT_PRIMARY"],
            ).pack(side="left")

            swatch = ctk.CTkButton(
                row,
                text="",
                width=36,
                height=22,
                corner_radius=5,
                fg_color=self.paleta_borrador[clave],
                hover_color=self.paleta_borrador[clave],
                border_width=1,
                border_color=self.tema["BORDER_SUBTLE"],
                command=lambda k=clave: self._elegir_color_campo(k),
            )
            swatch.pack(side="right")
            self.color_swatches[clave] = swatch

        # --- Barra inferior fija de botones ---
        bottom = ctk.CTkFrame(root, fg_color="transparent")
        bottom.pack(fill="x", pady=(10, 0))

        ctk.CTkButton(
            bottom,
            text="Guardar como...",
            width=115,
            height=34,
            fg_color=self.tema["BG_CARD"],
            hover_color=self.tema["ACCENT_DARK"],
            border_width=1,
            border_color=self.tema["BORDER_SUBTLE"],
            font=ctk.CTkFont(size=11),
            command=self._guardar_tema_como,
        ).pack(side="left", padx=(0, 6))

        ctk.CTkButton(
            bottom,
            text="Exportar",
            width=82,
            height=34,
            fg_color=self.tema["BG_CARD"],
            hover_color=self.tema["ACCENT_DARK"],
            border_width=1,
            border_color=self.tema["BORDER_SUBTLE"],
            font=ctk.CTkFont(size=11),
            command=self._exportar_tema_json,
        ).pack(side="left")

        ctk.CTkButton(
            bottom,
            text="Aplicar",
            width=110,
            height=34,
            fg_color=self.tema["ACCENT_LIGHT"],
            hover_color=self.tema["ACCENT_HOVER"],
            text_color="#13111c",
            font=ctk.CTkFont(size=12, weight="bold"),
            command=self._aplicar_tema,
        ).pack(side="right")

        ctk.CTkButton(
            bottom,
            text="Descartar",
            width=90,
            height=34,
            fg_color="transparent",
            border_width=1,
            border_color=self.tema["BORDER_SUBTLE"],
            text_color=self.tema["TEXT_MUTED"],
            font=ctk.CTkFont(size=11),
            command=self._descartar_cambios_tema,
        ).pack(side="right", padx=(0, 8))

        return root

    def _renderizar_cards_temas(self):
        for w in self.grid_temas.winfo_children():
            w.destroy()
        self.theme_cards.clear()

        todos = obtener_todos_los_temas()
        for idx, (nombre, pal) in enumerate(todos.items()):
            r, c = divmod(idx, 2)
            card = ctk.CTkFrame(
                self.grid_temas,
                fg_color=pal["BG_CARD"],
                corner_radius=10,
                border_width=2,
                border_color=self.tema["ACCENT_LIGHT"]
                if nombre == self.tema_seleccionado
                else pal["BORDER_SUBTLE"],
                width=126,
                height=68,
                cursor="hand2",
            )
            card.grid(row=r, column=c, padx=4, pady=4, sticky="nsew")
            card.pack_propagate(False)

            bar = ctk.CTkFrame(
                card,
                fg_color=pal["ACCENT"],
                height=10,
                corner_radius=4,
                cursor="hand2",
            )
            bar.pack(fill="x", padx=10, pady=(10, 4))

            dots = ctk.CTkFrame(card, fg_color="transparent", cursor="hand2")
            dots.pack(anchor="w", padx=10, pady=(0, 2))

            dot_widgets = []
            for col in (SUCCESS, WARNING, ERROR, pal["ACCENT_LIGHT"]):
                dot = ctk.CTkFrame(
                    dots, width=6, height=6, corner_radius=3, fg_color=col, cursor="hand2"
                )
                dot.pack(side="left", padx=2)
                dot_widgets.append(dot)

            lbl = ctk.CTkLabel(
                card,
                text=nombre,
                height=20,
                fg_color="transparent",
                text_color=pal["TEXT_PRIMARY"],
                font=ctk.CTkFont(family="Segoe UI", size=10, weight="bold"),
                cursor="hand2",
            )
            lbl.pack(fill="x", padx=6)

            # Vincula el clic a TODA la tarjeta y sus elementos internos
            def _bind_clic(widget, n=nombre):
                widget.bind("<Button-1>", lambda e, nom=n: self._seleccionar_tema_card(nom))

            for w in [card, bar, dots, lbl] + dot_widgets:
                _bind_clic(w)

            self.theme_cards[nombre] = card

    def _actualizar_previsualizador(self):
        p = self.paleta_borrador
        self.prev_card.configure(fg_color=p["BG_CARD"], border_color=p["BORDER_SUBTLE"])
        self.prev_tab_activa.configure(text_color=p["TEXT_PRIMARY"])
        self.prev_tab_inactiva.configure(text_color=p["TEXT_MUTED"])
        self.prev_input.configure(fg_color=p["BG_INPUT"], border_color=p["BORDER_SUBTLE"])
        self.prev_btn_aplicar.configure(fg_color=p["ACCENT_LIGHT"])
        self.prev_sel.configure(fg_color=p["ACCENT_DARK"], text_color=p["TEXT_PRIMARY"])
        self.prev_muted.configure(text_color=p["TEXT_MUTED"])
        self.prev_dot_accent.configure(fg_color=p["ACCENT"])
        self.prev_lbl_accent.configure(text_color=p["TEXT_PRIMARY"])
        self.prev_progress.configure(fg_color=p["BG_INPUT"], progress_color=p["ACCENT_LIGHT"])
        self.prev_list_item.configure(fg_color=p["BG_INPUT"], text_color=p["TEXT_PRIMARY"])
        self.prev_thumb.configure(fg_color=p["BG_MAIN"], border_color=p["BORDER_SUBTLE"])

        for k, sw in self.color_swatches.items():
            sw.configure(fg_color=p[k], hover_color=p[k])

    def _seleccionar_tema_card(self, nombre):
        self.tema_seleccionado = nombre
        self.paleta_borrador = obtener_tema(nombre)
        todos = obtener_todos_los_temas()
        for n, card in self.theme_cards.items():
            pal = todos[n]
            card.configure(
                border_color=self.tema["ACCENT_LIGHT"]
                if n == nombre
                else pal["BORDER_SUBTLE"]
            )
        self._actualizar_previsualizador()

    def _elegir_color_campo(self, clave):
        actual = self.paleta_borrador.get(clave, "#ffffff")
        color = colorchooser.askcolor(color=actual, title=f"Elegir color ({clave})", parent=self)
        if color and color[1]:
            self.paleta_borrador[clave] = color[1]
            self.tema_seleccionado = "Personalizado"
            self._actualizar_previsualizador()

    def _descartar_cambios_tema(self):
        self.tema_seleccionado = self.config.get("tema", "Tokyo Night")
        self.paleta_borrador = obtener_tema(self.tema_seleccionado)
        self._renderizar_cards_temas()
        self._actualizar_previsualizador()

    def _guardar_tema_como(self):
        dialog = ctk.CTkInputDialog(
            text="Escribe un nombre para tu tema:",
            title="Guardar tema",
        )
        nombre = dialog.get_input()
        if not nombre or not nombre.strip():
            return
        nombre = nombre.strip()
        guardar_tema_personalizado(nombre, dict(self.paleta_borrador))
        self.tema_seleccionado = nombre
        self._renderizar_cards_temas()
        logger.registrar(f"Tema personalizado guardado: {nombre}")

    def _exportar_tema_json(self):
        ruta = filedialog.asksaveasfilename(
            title="Exportar tema como JSON",
            defaultextension=".json",
            filetypes=[("Archivo de tema JSON", "*.json")],
            initialfile=f"{self.tema_seleccionado.lower().replace(' ', '_')}.json",
        )
        if not ruta:
            return
        try:
            with open(ruta, "w", encoding="utf-8") as f:
                json.dump(
                    {"nombre": self.tema_seleccionado, "paleta": self.paleta_borrador},
                    f,
                    indent=2,
                    ensure_ascii=False,
                )
            AlertaModal(self, "Exportado", "Tema guardado correctamente.", self.tema, tipo="info")
        except OSError as e:
            AlertaModal(self, "Error", f"No se pudo exportar:\n{e}", self.tema, tipo="error")

    def _importar_tema_json(self):
        ruta = filedialog.askopenfilename(
            title="Importar tema JSON",
            filetypes=[("Archivo de tema JSON", "*.json")],
        )
        if not ruta:
            return
        try:
            with open(ruta, "r", encoding="utf-8") as f:
                data = json.load(f)
            nombre = data.get("nombre", "Importado")
            paleta = data.get("paleta", data)
            guardar_tema_personalizado(nombre, paleta)
            self.tema_seleccionado = nombre
            self.paleta_borrador = obtener_tema(nombre)
            self._renderizar_cards_temas()
            self._actualizar_previsualizador()
            logger.registrar(f"Tema importado: {nombre}")
        except Exception as e:
            AlertaModal(self, "Error al importar", str(e), self.tema, tipo="error")

    def _aplicar_tema(self):
        if self.tema_seleccionado == "Personalizado":
            guardar_tema_personalizado("Personalizado", dict(self.paleta_borrador))
        self.config["tema"] = self.tema_seleccionado
        guardar_config(self.config)
        self.al_aplicar_tema(self.tema_seleccionado)
        self._cerrar()

    # ==========================================================
    # PÁGINA COOKIES
    # ==========================================================
    def _crear_pagina_cookies(self):
        frame = ctk.CTkFrame(self.content, fg_color="transparent")

        ctk.CTkLabel(
            frame,
            text="Gestión de Cookies",
            font=ctk.CTkFont(family="Segoe UI", size=18, weight="bold"),
            text_color=self.tema["ACCENT_LIGHT"],
        ).pack(anchor="w", pady=(0, 8))
        ctk.CTkFrame(frame, fg_color=self.tema["ACCENT"], height=2).pack(
            fill="x", pady=(0, 12)
        )

        ctk.CTkLabel(
            frame,
            text=(
                "Configura las cookies para acceder a contenido protegido por edad, "
                "videos privados o evitar el bloqueo de bot en YouTube."
            ),
            font=ctk.CTkFont(family="Segoe UI", size=12),
            text_color=self.tema["TEXT_MUTED"],
            justify="left",
            wraplength=560,
        ).pack(anchor="w", pady=(0, 14))

        ctk.CTkLabel(
            frame,
            text="Modo de Cookies:",
            font=ctk.CTkFont(family="Segoe UI", size=13, weight="bold"),
            text_color=self.tema["TEXT_PRIMARY"],
        ).pack(anchor="w", pady=(0, 6))

        row_modo = ctk.CTkFrame(frame, fg_color="transparent")
        row_modo.pack(fill="x", pady=(0, 10))

        self.menu_cookies = ctk.CTkOptionMenu(
            row_modo,
            values=["No usar", "Archivo Manual"],
            command=self._al_cambiar_modo_cookies,
            fg_color=self.tema["BG_CARD"],
            button_color=self.tema["BG_INPUT"],
            dropdown_fg_color=self.tema["BG_CARD"],
            width=210,
            height=34,
        )
        self.menu_cookies.set(self.config.get("modo_cookies", "Archivo Manual"))
        self.menu_cookies.pack(side="left", padx=(0, 10))

        self.btn_probar_cookies = ctk.CTkButton(
            row_modo,
            text="Probar Cookies",
            width=125,
            height=34,
            fg_color=self.tema["BG_CARD"],
            hover_color=self.tema["ACCENT_DARK"],
            border_width=1,
            border_color=self.tema["BORDER_SUBTLE"],
            text_color=self.tema["TEXT_PRIMARY"],
            command=self._probar_cookies,
        )
        self.btn_probar_cookies.pack(side="left")

        self.row_archivo_cookies = ctk.CTkFrame(frame, fg_color="transparent")
        self.row_archivo_cookies.pack(fill="x", pady=(2, 16))

        self.entry_ruta_cookies = ctk.CTkEntry(
            self.row_archivo_cookies,
            placeholder_text="Ningún archivo cookies.txt seleccionado",
            fg_color=self.tema["BG_INPUT"],
            border_color=self.tema["BORDER_SUBTLE"],
            text_color=self.tema["TEXT_PRIMARY"],
            height=34,
            state="readonly",
        )
        self.entry_ruta_cookies.pack(side="left", fill="x", expand=True, padx=(0, 8))

        ctk.CTkButton(
            self.row_archivo_cookies,
            text="Seleccionar...",
            width=110,
            height=34,
            fg_color=self.tema["ACCENT"],
            hover_color=self.tema["ACCENT_LIGHT"],
            text_color="#ffffff",
            font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"),
            command=self._elegir_archivo_cookies,
        ).pack(side="right")

        info_card = ctk.CTkFrame(
            frame,
            fg_color=self.tema["BG_CARD"],
            corner_radius=12,
            border_width=1,
            border_color=self.tema["BORDER_SUBTLE"],
        )
        info_card.pack(fill="x", pady=(8, 0))

        ctk.CTkLabel(
            info_card,
            text="¿Cómo obtener cookies locales de forma segura?",
            font=ctk.CTkFont(family="Segoe UI", size=13, weight="bold"),
            text_color=self.tema["TEXT_PRIMARY"],
        ).pack(anchor="w", padx=18, pady=(16, 6))

        ctk.CTkLabel(
            info_card,
            text=(
                "Se recomienda exportar tu sesión actual usando la extensión de navegador "
                "Get cookies.txt LOCALLY en formato Netscape y luego cargar ese archivo .txt "
                "usando la opción 'Archivo Manual'. Es el método más seguro y confiable."
            ),
            font=ctk.CTkFont(family="Segoe UI", size=11),
            text_color=self.tema["TEXT_MUTED"],
            justify="left",
            wraplength=520,
        ).pack(anchor="w", padx=18, pady=(0, 14))

        ctk.CTkButton(
            info_card,
            text="Descargar 'Get cookies.txt LOCALLY' (GitHub)",
            height=34,
            fg_color=self.tema["ACCENT_LIGHT"],
            hover_color=self.tema["ACCENT_HOVER"],
            text_color="#13111c",
            font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"),
            corner_radius=8,
            command=lambda: webbrowser.open(
                "https://github.com/kairi003/Get-cookies.txt-LOCALLY"
            ),
        ).pack(anchor="w", padx=18, pady=(0, 16))

        self._refrescar_estado_cookies_ui()
        return frame

    def _refrescar_estado_cookies_ui(self):
        modo = self.config.get("modo_cookies", "Archivo Manual")
        ruta = self.config.get("ruta_cookies", "")

        self.entry_ruta_cookies.configure(state="normal")
        self.entry_ruta_cookies.delete(0, "end")
        if ruta:
            self.entry_ruta_cookies.insert(0, ruta)
        self.entry_ruta_cookies.configure(state="readonly")

        if modo == "No usar":
            self.btn_probar_cookies.configure(state="disabled")
            self.row_archivo_cookies.pack_forget()
        else:
            self.btn_probar_cookies.configure(state="normal")
            self.row_archivo_cookies.pack(fill="x", pady=(2, 16))

    def _al_cambiar_modo_cookies(self, modo):
        self.config["modo_cookies"] = modo
        guardar_config(self.config)
        self._refrescar_estado_cookies_ui()
        logger.registrar(f"Modo de cookies cambiado a: {modo}")

    def _elegir_archivo_cookies(self):
        ruta = filedialog.askopenfilename(
            title="Selecciona tu archivo cookies.txt",
            filetypes=[("Archivo de cookies", "*.txt")],
        )
        if ruta:
            self.config["ruta_cookies"] = os.path.normpath(ruta)
            guardar_config(self.config)
            self._refrescar_estado_cookies_ui()
            logger.registrar(f"Archivo de cookies seleccionado: {ruta}")

    def _probar_cookies(self):
        ruta = self.config.get("ruta_cookies", "")
        if not ruta or not os.path.exists(ruta):
            AlertaModal(
                self,
                "Archivo no encontrado",
                "Primero selecciona un archivo cookies.txt válido con el botón 'Seleccionar...'.",
                self.tema,
                tipo="warning",
            )
            return
        try:
            with open(ruta, "r", encoding="utf-8", errors="ignore") as f:
                contenido = f.read()
            if "youtube.com" in contenido or "Netscape" in contenido:
                AlertaModal(
                    self,
                    "Cookies válidas",
                    "El archivo cookies.txt existe y parece tener el formato Netscape correcto.",
                    self.tema,
                    tipo="info",
                )
            else:
                AlertaModal(
                    self,
                    "Formato dudoso",
                    "El archivo existe, pero no contiene referencias a youtube.com ni cabecera Netscape.",
                    self.tema,
                    tipo="warning",
                )
        except OSError as e:
            AlertaModal(
                self,
                "Error al leer",
                f"No se pudo leer el archivo:\n{e}",
                self.tema,
                tipo="error",
            )

    # ==========================================================
    # PÁGINA CONSOLA
    # ==========================================================
    def _crear_pagina_consola(self):
        frame = ctk.CTkFrame(self.content, fg_color="transparent")

        top = ctk.CTkFrame(frame, fg_color="transparent")
        top.pack(fill="x", pady=(0, 8))

        ctk.CTkLabel(
            top,
            text="Consola",
            font=ctk.CTkFont(family="Segoe UI", size=18, weight="bold"),
            text_color=self.tema["ACCENT_LIGHT"],
        ).pack(side="left")

        ctk.CTkButton(
            top,
            text="Limpiar",
            width=75,
            height=28,
            fg_color="transparent",
            border_width=1,
            border_color=ERROR,
            text_color=ERROR,
            command=self._limpiar_consola,
        ).pack(side="right", padx=(6, 0))

        ctk.CTkButton(
            top,
            text="Copiar",
            width=75,
            height=28,
            fg_color=self.tema["ACCENT_LIGHT"],
            text_color="#13111c",
            font=ctk.CTkFont(size=11, weight="bold"),
            command=self._copiar_consola,
        ).pack(side="right")

        self.txt_consola = ctk.CTkTextbox(
            frame,
            fg_color="#0b0a10",
            text_color=self.tema["TEXT_PRIMARY"],
            font=ctk.CTkFont(family="Consolas", size=11),
            border_width=1,
            border_color=self.tema["BORDER_SUBTLE"],
            corner_radius=8,
            state="disabled",
        )
        self.txt_consola.pack(fill="both", expand=True, pady=(6, 0))
        logger.suscribir(self._on_nuevo_log)
        return frame

    # ==========================================================
    # HELPERS GENERALES
    # ==========================================================
    def _guardar_generales(self):
        self.config["auto_pegar_url"] = bool(self.sw_auto.get())
        self.config["sonidos_activos"] = bool(self.sw_sonidos.get())
        self.config["cuando_sonar"] = self.menu_cuando.get()
        guardar_config(self.config)

    def _al_cambiar_volumen(self, valor):
        v = int(valor)
        self.lbl_vol.configure(text=f"{v}%")
        self.config["volumen_sonidos"] = v
        guardar_config(self.config)

    def _elegir_sonido(self, clave):
        ruta = filedialog.askopenfilename(
            title="Selecciona un archivo WAV",
            filetypes=[("Audio WAV", "*.wav")],
        )
        if ruta:
            self.config[clave] = ruta
            guardar_config(self.config)

    def _restablecer_sonido(self, clave):
        self.config[clave] = ""
        guardar_config(self.config)

    def _refrescar_consola(self):
        self.txt_consola.configure(state="normal")
        self.txt_consola.delete("1.0", "end")
        self.txt_consola.insert("1.0", logger.obtener_todo() or "Sin registros aún.")
        self.txt_consola.see("end")
        self.txt_consola.configure(state="disabled")

    def _on_nuevo_log(self, linea):
        if self.winfo_exists() and self.seccion_actual == "consola":
            self.after(0, self._refrescar_consola)

    def _copiar_consola(self):
        self.clipboard_clear()
        self.clipboard_append(logger.obtener_todo())

    def _limpiar_consola(self):
        logger.limpiar()
        self._refrescar_consola()

    def _cerrar(self):
        logger.desuscribir(self._on_nuevo_log)
        self.destroy()