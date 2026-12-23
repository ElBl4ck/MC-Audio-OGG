import customtkinter as ctk
from theme import ERROR, SUCCESS, WARNING


class AlertaModal(ctk.CTkToplevel):
    def __init__(self, parent, titulo, mensaje, tema, tipo="info"):
        super().__init__(parent)
        self.title(titulo)
        self.resizable(False, False)
        self.configure(fg_color=tema["BG_MAIN"])
        self.transient(parent)

        estilos = {"info": (SUCCESS, "✓"), "warning": (WARNING, "!"), "error": (ERROR, "✕")}
        color_acento, icono = estilos.get(tipo, estilos["info"])

        card = ctk.CTkFrame(
            self, fg_color=tema["BG_CARD"], corner_radius=12,
            border_width=1, border_color=tema["BORDER_SUBTLE"]
        )
        card.pack(fill="both", expand=True, padx=14, pady=14)

        top = ctk.CTkFrame(card, fg_color="transparent")
        top.pack(fill="x", padx=20, pady=(18, 10))

        ctk.CTkLabel(
            top, text=icono, width=34, height=34, corner_radius=17,
            fg_color=tema["BG_INPUT"], text_color=color_acento,
            font=ctk.CTkFont(family="Segoe UI", size=16, weight="bold"),
        ).pack(side="left", padx=(0, 12))

        ctk.CTkLabel(
            top, text=titulo,
            font=ctk.CTkFont(family="Segoe UI", size=15, weight="bold"),
            text_color=tema["TEXT_PRIMARY"],
        ).pack(side="left")

        ctk.CTkLabel(
            card, text=mensaje,
            font=ctk.CTkFont(family="Segoe UI", size=12),
            text_color=tema["TEXT_MUTED"],
            justify="left", wraplength=360,
        ).pack(fill="x", padx=20, pady=(0, 18))

        ctk.CTkButton(
            card, text="Aceptar", command=self.destroy,
            fg_color=tema["ACCENT"], hover_color=tema["ACCENT_LIGHT"],
            text_color="#ffffff",
            font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"),
            corner_radius=7, height=34, width=120,
        ).pack(side="right", padx=20, pady=(0, 16))

        self.update_idletasks()
        ancho = max(self.winfo_reqwidth(), 400)
        alto = self.winfo_reqheight()
        x = parent.winfo_x() + (parent.winfo_width() - ancho) // 2
        y = parent.winfo_y() + (parent.winfo_height() - alto) // 2
        self.geometry(f"{ancho}x{alto}+{x}+{y}")

        self.bind("<Return>", lambda e: self.destroy())
        self.bind("<Escape>", lambda e: self.destroy())
        self.grab_set()
        self.focus_force()