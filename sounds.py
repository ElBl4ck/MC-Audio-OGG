import os
import threading

try:
    import winsound
except ImportError:
    winsound = None


def reproducir_sonido(tipo="exito", ruta_personalizada="", volumen=70):
    """Reproduce un sonido de éxito o error en segundo plano."""
    def _play():
        if winsound is None:
            return
        if ruta_personalizada and os.path.exists(ruta_personalizada):
            try:
                winsound.PlaySound(ruta_personalizada, winsound.SND_FILENAME | winsound.SND_ASYNC)
                return
            except RuntimeError:
                pass
        # Fallback: sonidos predeterminados de Windows
        try:
            if tipo == "exito":
                winsound.MessageBeep(winsound.MB_OK)
            else:
                winsound.MessageBeep(winsound.MB_ICONHAND)
        except RuntimeError:
            pass

    threading.Thread(target=_play, daemon=True).start()