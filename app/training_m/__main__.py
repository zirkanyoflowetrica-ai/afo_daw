"""Academia nativa: rutas, escucha A/B, interpretación y herramientas reales."""
import csv
import json
import os
import re
import sys
from pathlib import Path
from PySide6.QtCore import QObject, Slot, QUrl, QTimer
from PySide6.QtGui import QGuiApplication
from PySide6.QtQml import QQmlApplicationEngine
from afcore.audio import NativeAudio
from afcore.music import COLORS, NOTES, frequency
from afcore.progress import Progress
from afcore.runtime import data_root
from .curriculum import EXERCISES, PRACTICES, color_exercise, grade, practice
from .lessons import LESSONS
from .performance import Performance

class Trainer(QObject):
    def __init__(self, root):
        super().__init__()
        self.root = Path(root) / "training_m"
        self.root.mkdir(parents=True, exist_ok=True)
        self.items = (*EXERCISES, *(color_exercise(n) for n in range(60, 72)))
        self.progress = Progress(self.root / "progress.sqlite3")
        self.audio = NativeAudio()
        self.current, self.answered = self.items[0], False
        self.performance, self.performance_saved = None, False
        self.route, self.route_level = "Piano", 0
        self.palette_file = self.root / "palette.json"
        self.colors = list(COLORS)
        if self.palette_file.exists():
            try:
                colors = json.loads(self.palette_file.read_text("utf-8"))
                if len(colors) == 12 and all(re.fullmatch(r"#[0-9a-fA-F]{6}", c) for c in colors):
                    self.colors = colors
            except (ValueError, TypeError):
                pass

    @property
    def host(self):
        return self.audio.host

    @Slot(result="QVariantList")
    def catalog(self):
        return [f"{e.academy} — {e.id}" for e in self.items]

    @Slot(result="QVariantList")
    def practiceKinds(self):
        return list(PRACTICES)

    def view(self, e):
        return dict(question=e.question, choices=list(e.choices), audio=bool(e.notes or e.midi is not None), color=e.color, academy=e.academy)

    @Slot(int, result="QVariantMap")
    def exercise(self, index):
        if not 0 <= index < len(self.items):
            return {}
        self.current, self.answered = self.items[index], False
        return self.view(self.current)

    @Slot(str, int, result="QVariantMap")
    def newPractice(self, kind, level):
        self.audio.stop()
        self.current = practice(kind, level, palette=self.colors)
        self.answered = False
        return self.view(self.current)

    @Slot(int, int, result=str)
    def answer(self, index, choice):
        try:
            e = self.current if index == -1 else self.items[index]
            if self.answered:
                return "Respuesta ya guardada. Escucha de nuevo o pasa al siguiente ejercicio."
            ok = grade(e, choice)
            self.progress.record(e.id, ok)
            self.answered = True
            return ("Correcto. " if ok else "Sigue practicando. ") + e.explanation
        except Exception as exc:
            return f"No se pudo guardar la respuesta: {exc}"

    @Slot(result=str)
    def summary(self):
        rows = self.progress.summary()
        return f"{sum(r['attempts'] for r in rows)} intentos · {sum(r['correct'] for r in rows)} aciertos"

    @Slot(result="QVariantList")
    def progressRows(self):
        return self.progress.summary()

    @Slot(int, result="QVariantMap")
    def lesson(self, index):
        e = EXERCISES[max(0, min(index, len(EXERCISES)-1))]
        title, text = LESSONS[e.id.split("-")[0]]
        return dict(title=title, body=text, academy=e.academy)

    @Slot(int, result=str)
    def listen(self, index):
        try:
            e = self.current if index == -1 else self.items[index]
            notes = e.notes or (((0., e.midi),) if e.midi is not None else ())
            if not notes:
                return "Esta lección es conceptual. Practica su sonido en el gimnasio."
            self.audio.prepare(list(notes), e.bpm, beats=max(4, max(n[0] for n in notes)+2), wave=e.wave, pan=e.pan, effects=e.effects)
            self.audio.play()
            return "Reproduciendo · " + self.audio.device()
        except Exception as exc:
            return f"No se pudo reproducir: {exc}"

    @Slot(result=str)
    def reference(self):
        try:
            e = self.current
            if not e.notes:
                return "Genera primero un ejercicio auditivo."
            self.audio.prepare(list(e.notes), e.bpm, beats=8, wave=e.wave)
            self.audio.play()
            return "Referencia A · mismo material, sin procesamiento"
        except Exception as exc:
            return str(exc)

    @Slot()
    def stop(self):
        self.audio.stop()
        self.performance = None

    @Slot(int, result=str)
    def playNote(self, midi):
        try:
            frequency(midi)
            eng = self.audio.engine
            if self.audio.track is None:
                self.audio.prepare([], beats=16)
            if not eng.midi_armed():
                error = eng.arm_midi(self.audio.track)
                if error:
                    return error
            eng.midi_note(midi, 90)
            QTimer.singleShot(230, lambda: eng.midi_note(midi, 0))
            if self.performance and not self.performance.finished:
                return self.performance.hit(midi)
            return NOTES[midi % 12]
        except Exception as exc:
            return f"Audio: {exc}"

    @Slot(str, int, result="QVariantMap")
    def startPerformance(self, route, level):
        try:
            self.stop()
            self.route, self.route_level = route, max(0, min(2, level))
            root = 48 if route == "Bajo" else (55 if route == "Guitarra" else 60)
            patterns = ((0,2,4,5,7,5,4,2), (0,4,7,4,2,5,9,5), (0,2,4,7,9,7,4,0))
            notes = [(float(i), root+n) for i,n in enumerate(patterns[self.route_level])]
            self.audio.prepare([], bpm=80, beats=32)
            self.performance = Performance(notes, bpm=80)
            self.performance_saved = False
            return dict(ok=True, **self.performance.snapshot())
        except Exception as exc:
            return dict(ok=False, error=str(exc))

    @Slot(result="QVariantMap")
    def performanceState(self):
        if not self.performance:
            return dict(elapsed=0, notes=[], finished=True, score=0)
        state = self.performance.snapshot()
        if state["finished"] and not self.performance_saved:
            self.progress.record(f"interpretacion-{self.route}-{self.route_level}", state["score"] >= 80)
            self.performance_saved = True
        return state

    @Slot(int, str, result=str)
    def setColor(self, note, color):
        if not 0 <= note < 12 or not re.fullmatch(r"#[0-9a-fA-F]{6}", color):
            return "Escribe un color hexadecimal de seis cifras, por ejemplo #3BBFA0."
        self.colors[note] = color
        temporary = self.palette_file.with_suffix(".tmp")
        temporary.write_text(json.dumps(self.colors), "utf-8")
        os.replace(temporary, self.palette_file)
        return "Color guardado para el siguiente ejercicio."

    @Slot(result="QVariantList")
    def palette(self):
        return self.colors

    @Slot(str, int, result=str)
    def analyze(self, url, target):
        try:
            path = QUrl(url).toLocalFile() if url.startswith("file:") else url
            if not Path(path).is_file():
                return "Selecciona un archivo de audio existente."
            import soundfile as sf
            if sf.info(path).duration > 60:
                return "Elige una toma de hasta 60 segundos."
            result = self.audio.analyze_pitch(path, target)
            return f"Altura estimada MIDI {result['midi']:.2f} · {result['cents']:+.0f} cents respecto a {NOTES[target % 12]} · señal tonal {100*result['coverage']:.0f}%"
        except Exception as exc:
            return f"No se pudo analizar: {exc}"

    @Slot(bool, result=str)
    def recordVoice(self, start):
        try:
            if start:
                self.audio.record()
                return "Grabando micrófono · pulsa Detener toma para guardar."
            return "Toma guardada: " + self.audio.finish_record()
        except Exception as exc:
            return str(exc)

    @Slot(str, int, result=str)
    def compose(self, text, bpm):
        try:
            notes = [int(x.strip()) for x in text.split(",")]
            if not 1 <= len(notes) <= 32:
                raise ValueError("Escribe entre 1 y 32 notas MIDI separadas por comas")
            for n in notes:
                frequency(n)
            self.audio.prepare([(float(i), n) for i,n in enumerate(notes)], bpm, beats=len(notes)+1, wave=0)
            self.audio.play()
            return "Motivo reproduciéndose · listo para exportar"
        except Exception as exc:
            return f"Revisa el motivo: {exc}"

    @Slot(result=str)
    def exportProject(self):
        try:
            import uuid
            from allforone import project
            folder = self.root / "proyectos" / uuid.uuid4().hex[:10]
            folder.mkdir(parents=True)
            wav = self.audio.render(folder / "Practica.wav")
            doc = dict(format=project.FORMAT, version=project.VERSION, bpm=self.audio.engine.tempo(),
                       tracks=[dict(uid="tm1", id=1, type="audio", name="Práctica Training M", path=str(wav), vol=70, pan=0, mute=False, solo=False, cfg={}, clips=[], fx=[])], master_fx=[])
            return "Exportado WAV y proyecto AFO: " + str(project.save(folder / "Practica.afo", doc))
        except Exception as exc:
            return f"No se pudo exportar: {exc}"

    @Slot(result=str)
    def exportProgress(self):
        path = self.root / "progreso.csv"
        with path.open("w", newline="", encoding="utf-8-sig") as out:
            writer = csv.writer(out)
            writer.writerow(["Ejercicio", "Intentos", "Aciertos"])
            for row in self.progress.summary():
                writer.writerow([row["exercise"],row["attempts"],row["correct"]])
        return "Progreso exportado: " + str(path)

def legacy_main():
    app = QGuiApplication(sys.argv)
    from afcore.qt import configure_fonts
    configure_fonts(app)
    trainer = Trainer(data_root())
    engine = QQmlApplicationEngine()
    from .vocal import VocalTrainer
    vocal = VocalTrainer(trainer.audio, trainer.progress, trainer)
    app.aboutToQuit.connect(vocal.stop)
    engine.rootContext().setContextProperty("vocal", vocal)
    engine.rootContext().setContextProperty("trainer", trainer)
    engine.load(QUrl.fromLocalFile(str(Path(__file__).with_name("Main.qml"))))
    if not engine.rootObjects():
        return 1
    app.aboutToQuit.connect(trainer.audio.close)
    return app.exec()

def main():
    """Training M se fusionó en Cantoria; conservar los datos previos."""
    import subprocess
    from afcore.runtime import ecosystem_root
    executable = ecosystem_root() / 'Cantoria.exe'
    if not executable.is_file():
        raise RuntimeError('Instala Cantoria: la academia unificada de voz y canto.')
    subprocess.Popen([str(executable)], cwd=ecosystem_root())
    return 0

if __name__ == "__main__":
    sys.exit(main())

