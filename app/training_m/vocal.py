"""Entrenamiento vocal guiado con entrada de audio elegida en Windows."""
import math

import numpy as np
from PySide6.QtCore import QObject, Property, Signal, Slot
from PySide6.QtMultimedia import QAudio, QAudioFormat, QAudioSource, QMediaDevices

PHRASES = (
    ("Tres notas · subir y bajar", (0, 2, 4, 2, 0)),
    ("Arpegio · saltos de tercera", (0, 4, 7, 4, 0)),
    ("Frase cantada · seis notas", (0, 2, 4, 7, 4, 0)),
)
NAMES = ("Do", "Do♯", "Re", "Re♯", "Mi", "Fa", "Fa♯", "Sol", "Sol♯", "La", "La♯", "Si")


def detect_pitch(samples, rate):
    """Devuelve MIDI fraccionario y nivel RMS. Descarta silencio y ruido aperiódico."""
    samples = np.asarray(samples, dtype=np.float64)
    samples = samples - samples.mean()
    level = float(np.sqrt(np.mean(samples * samples)))
    if level < .002:
        return None, level
    size = len(samples)
    lag_min, lag_max = max(2, rate // 1050), min(size // 2, rate // 65)
    if lag_max <= lag_min + 2:
        return None, level
    bins = np.fft.rfft(samples, n=2 * size)
    corr = np.fft.irfft(abs(bins) ** 2)[:lag_max + 1]
    energy = np.r_[0, np.cumsum(samples * samples)]
    lags = np.arange(lag_max + 1)
    denominator = np.sqrt(energy[size - lags] * (energy[size] - energy[lags]))
    corr /= np.maximum(denominator, 1e-12)
    peaks = [i for i in range(lag_min, lag_max) if corr[i] >= corr[i-1] and corr[i] > corr[i+1]]
    best = max((corr[i] for i in peaks), default=0)
    if best < .75:
        return None, level
    lag = next(i for i in peaks if corr[i] >= max(.75, best * .92))
    left, middle, right = corr[lag-1:lag+2]
    offset = .5 * (left - right) / (left - 2 * middle + right)
    return 69 + 12 * math.log2(rate / (lag + offset) / 440), level


class VocalSession:
    def __init__(self, targets):
        self.targets = targets
        self.index = 0
        self.hold = 0.
        self.waiting = False

    def feed(self, pitch, seconds):
        if self.index == len(self.targets):
            return
        cents = None if pitch is None else (pitch - self.targets[self.index]) * 100
        if self.waiting:
            # En una repetición exige un nuevo ataque. En un salto se puede ligar.
            if cents is None or abs(cents) > 70:
                self.waiting = False
            else:
                return
        self.hold = self.hold + seconds if cents is not None and abs(cents) <= 50 else 0
        if self.hold >= .45:
            previous = self.targets[self.index]
            self.index += 1
            self.hold = 0
            self.waiting = self.index < len(self.targets) and previous == self.targets[self.index]


class VocalTrainer(QObject):
    changed = Signal()
    devicesChanged = Signal()

    def __init__(self, audio, progress, parent=None):
        super().__init__(parent)
        self.audio, self.progress = audio, progress
        self.media = QMediaDevices(self)
        self.media.audioInputsChanged.connect(self.refresh)
        self.devices = []
        self.source = self.stream = self.session = None
        self.buffer = b""
        self.phrase, self.root = 0, 57
        self.pitch, self.level = None, 0.
        self.status = "Escucha la frase y luego pulsa Cantar."
        self.mode = "idle"
        self.refresh()

    @Property("QStringList", notify=devicesChanged)
    def inputs(self):
        return [device.description() for device in self.devices]

    @Property("QStringList", constant=True)
    def phrases(self):
        return [phrase[0] for phrase in PHRASES]

    @Property("QVariantMap", notify=changed)
    def state(self):
        notes = self.targets()
        index = self.session.index if self.session else 0
        target = notes[min(index, len(notes)-1)]
        return dict(notes=[dict(midi=n, label=f"{NAMES[n%12]}{n//12-1}") for n in notes],
                    index=index, pitch=self.pitch if self.pitch is not None else -1,
                    cents=round(100*(self.pitch-target)) if self.pitch is not None else 0,
                    level=min(1., self.level*6), hold=self.session.hold/.45 if self.session else 0,
                    active=self.source is not None, mode=self.mode, status=self.status)

    def targets(self):
        return [self.root + step for step in PHRASES[self.phrase][1]]

    @Slot()
    def refresh(self):
        self.devices = [d for d in QMediaDevices.audioInputs() if not d.isNull()]
        if self.source is not None and not any(d.id() == self.device_id for d in self.devices):
            self.stop()
            self.mode = "idle"
            self.status = "Se desconectó el micrófono. Elige otra entrada."
        self.devicesChanged.emit()
        self.changed.emit()

    @Slot(int, int)
    def select(self, phrase, root):
        if not 0 <= phrase < len(PHRASES) or not 45 <= root <= 72:
            return
        self.stop()
        self.phrase, self.root = phrase, root
        self.session = None
        self.mode = "idle"
        self.status = "Escucha la frase y luego pulsa Cantar."
        self.changed.emit()

    @Slot()
    def listen(self):
        self.stop()
        try:
            notes = [(float(i), n) for i,n in enumerate(self.targets())]
            self.audio.prepare(notes, bpm=72, beats=len(notes)+1)
            self.audio.play()
            self.status = "Escucha la melodía. Al pulsar Cantar se apaga la referencia."
        except Exception as exc:
            self.status = f"No se pudo reproducir la frase: {exc}"
        self.changed.emit()

    @Slot(int, bool)
    def start(self, index, test):
        self.stop()
        self.audio.stop()
        self.mode = "test" if test else "sing"
        self.session = None if test else VocalSession(self.targets())
        if not 0 <= index < len(self.devices):
            self.mode = "idle"
            self.status = "Windows no ofrece ninguna entrada. Conecta el micrófono USB o la interfaz, verifica Entrada en Configuración de sonido y pulsa Actualizar."
            self.changed.emit()
            return
        try:
            device = self.devices[index]
            self.device_id = device.id()
            fmt = device.preferredFormat()
            self.rate, self.channels = fmt.sampleRate(), fmt.channelCount()
            self.dtype, self.scale, self.bias = {
                QAudioFormat.SampleFormat.Float: ("<f4", 1., 0.),
                QAudioFormat.SampleFormat.Int16: ("<i2", 32768., 0.),
                QAudioFormat.SampleFormat.Int32: ("<i4", 2147483648., 0.),
                QAudioFormat.SampleFormat.UInt8: ("u1", 128., 128.),
            }[fmt.sampleFormat()]
            self.buffer = b""
            self.source = QAudioSource(device, fmt, self)
            self.stream = self.source.start()
            if self.stream is None or self.source.error() != QAudio.Error.NoError:
                raise RuntimeError("Windows no abrió la entrada seleccionada. Revisa el permiso de micrófono para aplicaciones de escritorio.")
            self.stream.readyRead.connect(self.read)
            self.source.stateChanged.connect(self.audio_state)
            self.status = "Canta o habla para comprobar que llega señal." if test else "Canta la nota resaltada y sostenla hasta que avance."
        except Exception as exc:
            self.stop()
            self.mode = "idle"
            self.status = str(exc)
        self.changed.emit()

    def audio_state(self, state):
        if self.source is not None and state == QAudio.State.StoppedState and self.source.error() != QAudio.Error.NoError:
            self.stop()
            self.mode = "idle"
            self.status = "Se perdió la entrada de micrófono. Actualiza la lista e inténtalo de nuevo."
            self.changed.emit()

    def read(self):
        if self.stream is None:
            return
        self.buffer += bytes(self.stream.readAll())
        window = self.rate * 80 // 1000
        hop = self.rate * 40 // 1000
        stride = np.dtype(self.dtype).itemsize * self.channels
        while self.source is not None and len(self.buffer) >= window * stride:
            frames = np.frombuffer(self.buffer[:window*stride], dtype=self.dtype).reshape(-1, self.channels)
            self.buffer = self.buffer[hop*stride:]
            # Una interfaz estéreo puede llevar el micrófono únicamente por un canal.
            frames = (frames.astype(np.float64) - self.bias) / self.scale
            channel = int(np.argmax(np.var(frames, axis=0)))
            self.pitch, self.level = detect_pitch(frames[:, channel], self.rate)
            if self.session:
                self.session.feed(self.pitch, hop / self.rate)
                if self.session.index == len(self.session.targets):
                    self.stop()
                    self.mode = "done"
                    self.status = "Frase completada. Puedes repetirla, cambiar de tono o elegir otra."
                    try:
                        self.progress.record(f"vocal-frase-{self.phrase+1}", True)
                    except Exception:
                        self.status += " No se pudo guardar el resultado."
        self.changed.emit()

    @Slot()
    def stop(self):
        source, self.source = self.source, None
        self.stream = None
        if source is not None:
            source.stop()
            source.deleteLater()
        self.pitch, self.level = None, 0.
        self.audio.stop()
        if self.mode in ("sing", "test"):
            self.mode = "idle"
            self.status = "Micrófono detenido."
        self.changed.emit()
