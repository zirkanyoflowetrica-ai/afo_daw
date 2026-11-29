"""Interfaz nativa inicial; los ejercicios auditivos usan el motor C++ existente."""
import os
import sys
from pathlib import Path
from PySide6.QtCore import QObject, Slot, QUrl
from PySide6.QtGui import QGuiApplication
from PySide6.QtQml import QQmlApplicationEngine
from afcore.progress import Progress
from .curriculum import EXERCISES, color_exercise, grade

class Trainer(QObject):
    def __init__(self, root):
        super().__init__()
        self.items = (*EXERCISES, *(color_exercise(n) for n in range(60, 72)))
        self.progress = Progress(root / "training_m" / "progress.sqlite3")
        self.host = None
        self.track = None

    @Slot(result="QVariantList")
    def catalog(self):
        return [f"{e.academy} — {e.id}" for e in self.items]

    @Slot(int, result="QVariantMap")
    def exercise(self, index):
        if not 0 <= index < len(self.items):
            return {}
        e = self.items[index]
        return dict(question=e.question, choices=list(e.choices), audio=e.midi is not None)

    @Slot(int, int, result=str)
    def answer(self, index, choice):
        try:
            if not 0 <= index < len(self.items):
                raise ValueError("Ejercicio inválido")
            e = self.items[index]
            ok = grade(e, choice)
            self.progress.record(e.id, ok)
            return ("Correcto. " if ok else "Sigue practicando. ") + e.explanation
        except Exception as exc:
            return f"No se pudo guardar la respuesta: {exc}"

    @Slot(result=str)
    def summary(self):
        rows = self.progress.summary()
        return f"Intentos: {sum(r['attempts'] for r in rows)} · Aciertos: {sum(r['correct'] for r in rows)}"

    @Slot(int, result=str)
    def listen(self, index):
        try:
            if not 0 <= index < len(self.items):
                raise ValueError("Ejercicio inválido")
            midi = self.items[index].midi
            if midi is None:
                return "Este ejercicio es conceptual, sin audio."
            from allforone.engine_host import EngineHost
            if self.host is None:
                self.host = EngineHost.create()
            if not self.host.ok:
                return f"Motor no disponible: {self.host.error}"
            eng = self.host.engine
            eng.stop()
            if self.track is None:
                self.track = eng.add_synth_track("Training M", 0)["id"]
                eng.set_synth_settings(self.track, mode=0, wave=4, vel=70, bri=100)
            eng.set_tempo(120)
            eng.set_synth_notes(self.track, [(0.0, midi)], 2.0)
            eng.set_position_seconds(0.0)
            eng.play()
            return "Reproduciendo con el sintetizador nativo de AFO."
        except Exception as exc:
            return f"No se pudo reproducir: {exc}"

def main():
    app = QGuiApplication(sys.argv)
    from afcore.qt import configure_fonts
    configure_fonts(app)
    root = Path(os.environ.get("AF_DATA_DIR", str(Path(__file__).resolve().parents[2] / "data")))
    trainer = Trainer(root)
    engine = QQmlApplicationEngine()
    engine.rootContext().setContextProperty("trainer", trainer)
    engine.load(QUrl.fromLocalFile(str(Path(__file__).with_name("Main.qml"))))
    if not engine.rootObjects():
        return 1
    return app.exec()

if __name__ == "__main__":
    sys.exit(main())
