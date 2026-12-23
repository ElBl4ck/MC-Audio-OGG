from datetime import datetime


class AppLogger:
    def __init__(self):
        self.logs = []
        self._listeners = []

    def registrar(self, mensaje, nivel="INFO"):
        hora = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        linea = f"[{hora}] {nivel:<5} {mensaje}"
        self.logs.append(linea)
        if len(self.logs) > 500:
            self.logs = self.logs[-500:]
        for cb in list(self._listeners):
            try:
                cb(linea)
            except Exception:
                pass

    def obtener_todo(self):
        return "\n".join(self.logs)

    def limpiar(self):
        self.logs.clear()

    def suscribir(self, callback):
        if callback not in self._listeners:
            self._listeners.append(callback)

    def desuscribir(self, callback):
        if callback in self._listeners:
            self._listeners.remove(callback)


logger = AppLogger()