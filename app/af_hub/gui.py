"""Panel nativo inicial; la instalación de paquetes se ejecuta por CLI."""
import subprocess
import sys
from pathlib import Path
from PySide6.QtCore import QObject, QUrl, Slot
from PySide6.QtGui import QGuiApplication
from PySide6.QtQml import QQmlApplicationEngine
from .packages import PackageStore

class Hub(QObject):
    def __init__(self):
        super().__init__()
        self.root = Path(__file__).resolve().parents[2]
        self.store = PackageStore(self.root / "data" / "af_hub")

    @Slot(str, result=str)
    def launch(self, app):
        if app not in ("allforone", "training_m"):
            return "Aplicación desconocida"
        try:
            subprocess.Popen([sys.executable, "-m", app], cwd=self.root / "app")
            return "Inicio solicitado. La aplicación informa cualquier error en su ventana o registro."
        except OSError as exc:
            return str(exc)

    @Slot(result=str)
    def status(self):
        return f"AFO: código existente conservado · Training M: recorrido inicial\nPaquetes locales registrados: {len(self.store.registry())}\nRecursos existentes de AFO: EXE/modelos, data y templates; no se trasladan."

def main():
    app = QGuiApplication(sys.argv)
    from afcore.qt import configure_fonts
    configure_fonts(app)
    hub = Hub()
    engine = QQmlApplicationEngine()
    engine.rootContext().setContextProperty("hub", hub)
    engine.load(QUrl.fromLocalFile(str(Path(__file__).with_name("Main.qml"))))
    return app.exec() if engine.rootObjects() else 1

if __name__ == "__main__":
    raise SystemExit(main())
