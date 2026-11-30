"""Panel nativo inicial; la instalación de paquetes se ejecuta por CLI."""
import subprocess
import sys
from pathlib import Path
from PySide6.QtCore import QObject, QUrl, Slot, Signal
from PySide6.QtGui import QGuiApplication
from PySide6.QtQml import QQmlApplicationEngine
from .packages import PackageStore
from afcore.runtime import ecosystem_root, data_root
import threading

class Hub(QObject):
    message = Signal(str)
    updated = Signal()
    def __init__(self):
        super().__init__()
        self.root = ecosystem_root()
        self.store = PackageStore(data_root() / "af_hub")
        self.busy = False

    @Slot(str, result=str)
    def launch(self, app):
        if app not in ("allforone", "training_m", "cantoria"):
            return "Aplicación desconocida"
        try:
            executable = self.root / ("Cantoria.exe" if app in ("training_m", "cantoria") else "EXE/AllForOne.exe")
            if executable.is_file():
                subprocess.Popen([str(executable)], cwd=self.root)
            elif Path(sys.executable).name.lower() in ("python.exe", "pythonw.exe"):
                subprocess.Popen([sys.executable, "-m", app], cwd=self.root / "app")
            else:
                return "No se encuentra el ejecutable instalado. Repara la instalación."
            return "Aplicación iniciada."
        except OSError as exc:
            return str(exc)

    @Slot(result=str)
    def status(self):
        return f"AllForOne · Estudio de producción\nCantoria · Academia de voz y canto\nPaquetes compartidos registrados: {len(self.store.registry())}\nTus proyectos y modelos existentes se conservan en sus carpetas."

    @Slot(result="QVariantList")
    def packages(self):
        return [dict(id=k, version=v["version"]) for k,v in self.store.registry().items()]

    @Slot(str, result=str)
    def installFolder(self, url):
        if self.busy:
            return "Ya hay una operación en curso."
        source = QUrl(url).toLocalFile() if url.startswith("file:") else url
        self.busy = True
        def work():
            try:
                self.store.install(source)
                self.message.emit("Paquete verificado y activado. La versión anterior se conserva.")
                self.updated.emit()
            except Exception as exc:
                self.message.emit(f"No se instaló el paquete: {exc}")
            finally:
                self.busy = False
        threading.Thread(target=work, daemon=True).start()
        return "Verificando y copiando el paquete…"

    @Slot(str, result=str)
    def verify(self, package):
        try:
            broken = self.store.verify(package)
            return "Integridad correcta." if not broken else "Reparación necesaria: " + ", ".join(broken)
        except Exception as exc:
            return str(exc)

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

