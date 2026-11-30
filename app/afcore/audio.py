"""Adaptador del motor nativo existente. Siempre invocado en el hilo principal Qt."""
from pathlib import Path
import statistics
from .music import frequency

class NativeAudio:
    def __init__(self):
        self.host = None
        self.track = None
        self.record_track = None
        self.effects = []

    @property
    def engine(self):
        if self.host is None:
            from allforone.engine_host import EngineHost
            self.host = EngineHost.create()
        if not self.host.ok:
            raise RuntimeError(self.host.error)
        return self.host.engine

    def prepare(self, notes, bpm=120, beats=8, wave=4, pan=0, effects=()):
        eng = self.engine
        eng.stop()
        if self.track is None:
            self.track = eng.add_synth_track("Training M", 0)["id"]
        for fx in self.effects:
            eng.remove_effect(fx)
        self.effects.clear()
        for beat, midi in notes:
            frequency(midi)
            if not 0 <= beat <= 256:
                raise ValueError("Posición fuera de rango")
        eng.set_tempo(max(40, min(220, bpm)))
        eng.set_synth_settings(self.track, mode=0, wave=wave, vel=65, bri=85)
        eng.set_track_mute(self.track, False)
        eng.set_track_gain_db(self.track, -9)
        eng.set_track_pan(self.track, max(-1, min(1, pan)))
        eng.set_synth_notes(self.track, notes, beats)
        for key, parameters in effects:
            fx = eng.add_effect(self.track, key)["id"]
            self.effects.append(fx)
            for name, value in parameters.items():
                eng.set_effect_param(fx, name, float(value))
        eng.set_position_seconds(0)

    def play(self):
        self.engine.set_position_seconds(0)
        self.engine.play()

    def stop(self):
        if self.host and self.host.ok:
            self.host.engine.stop()

    def render(self, path):
        self.stop()
        if not self.engine.render_to_wav(str(path)):
            raise RuntimeError("El motor no pudo exportar audio")
        return Path(path)

    def device(self):
        info = self.engine.device_info()
        return f"{info.get('output', 'Sin salida')} · {info.get('sample_rate', 0):g} Hz · búfer {info.get('buffer_size', 0)}"

    def record(self):
        eng = self.engine
        eng.stop()
        if not eng.record_inputs():
            raise RuntimeError("No hay entrada de audio disponible. Conecta o configura un micrófono; puedes analizar un archivo mientras tanto.")
        if self.track is not None:
            eng.set_track_mute(self.track, True)
        if self.record_track is None:
            self.record_track = eng.add_record_track("Práctica vocal")["id"]
        error = eng.arm_track(self.record_track, "", False)
        if error:
            raise RuntimeError(error)
        eng.set_position_seconds(0)
        error = eng.start_recording()
        if error:
            raise RuntimeError(error)

    def finish_record(self):
        result = self.engine.stop_recording(False)
        self.engine.disarm()
        if self.track is not None:
            self.engine.set_track_mute(self.track, False)
        if not result.get("path"):
            raise RuntimeError(result.get("error") or "La grabación no produjo un archivo")
        return result["path"]

    def analyze_pitch(self, path, target=69):
        frequency(target)
        from allforone.engine_host import afo_audio
        if afo_audio is None:
            raise RuntimeError("Motor de análisis nativo no disponible")
        result = afo_audio.pitch_analyze(str(path))
        if not result["ok"]:
            raise ValueError(result["error"])
        voiced = [x for x in result["curve"] if 20 < x < 110]
        if not voiced:
            raise ValueError("No se detectó una altura estable. Usa una voz monofónica sin acompañamiento.")
        midi = statistics.median(voiced)
        cents = (midi - target) * 100
        return dict(midi=midi, cents=cents, seconds=result["seconds"], voiced=len(voiced),
                    coverage=len(voiced) / max(1, len(result["curve"])))

    def close(self):
        self.stop()
        if self.host:
            self.host.engine = None
        self.host = None
        self.track = None
        self.effects.clear()
