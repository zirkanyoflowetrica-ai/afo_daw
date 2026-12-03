"""Objeto que la interfaz nativa (QML) ve como `afo`: sus métodos son slots de Qt.

QML dibuja; Python coordina; C++ procesa el audio. Por aquí solo viajan comandos, estados y
datos visuales compactos (picos de forma de onda, medidores), nunca bloques de audio.
Todas las respuestas son JSON: {"ok": bool, ...}.
"""
from __future__ import annotations

import functools
import json
import logging
import math
import os
import queue
import threading
from datetime import datetime
from pathlib import Path

from PySide6.QtCore import QCoreApplication, QObject, QTimer, Signal, Slot
from PySide6.QtWidgets import QFileDialog, QWidget

from . import actions, audio_import, cloud, fx_presets, library, midi_edit, paths, plantillas, project, recovery, themes
from .engine_host import EngineHost, fader_to_db
from .history import History
from .mixer_service import AUDIO_EXT, REF_LABEL, MixerService

log = logging.getLogger("allforone.bridge")
AUDIO_FILTER = "Audio (*.wav *.aif *.aiff *.flac *.ogg *.mp3);;Todos (*.*)"


def _clean(v):
    """JSON válido para JavaScript: sin NaN/Infinito ni tipos de NumPy."""
    if isinstance(v, dict):
        return {str(k): _clean(x) for k, x in v.items()}
    if isinstance(v, (list, tuple)):
        return [_clean(x) for x in v]
    if hasattr(v, "item") and not isinstance(v, (str, bytes)):
        try:
            v = v.item()
        except Exception:
            return str(v)
    if isinstance(v, float) and not math.isfinite(v):
        return None
    return v


def _json(obj) -> str:
    return json.dumps(_clean(obj), ensure_ascii=False)


def _ok(**kw) -> str:
    return _json({"ok": True, **kw})


def _err(msg: str, **kw) -> str:
    log.warning(msg)
    return _json({"ok": False, "error": msg, **kw})


def _safe(fn):
    """Un error de Python dentro de un slot vuelve a QML como {"ok": false} (con su traza en el
    registro) en vez de `undefined`, que rompía la interfaz al leer `r.ok`."""
    @functools.wraps(fn)
    def wrapper(*a, **kw):
        try:
            return fn(*a, **kw)
        except Exception as exc:
            log.exception("Error en %s", fn.__name__)
            return _json({"ok": False, "error": f"Error interno en {fn.__name__}: {exc}"})
    return wrapper


def audio_files(items) -> list[str]:
    """Archivos de audio de una lista de rutas (las carpetas se exploran)."""
    out = []
    for it in items:
        p = Path(it)
        if p.is_dir():
            out += sorted(str(f) for f in p.rglob("*") if f.suffix.lower() in AUDIO_EXT)
        elif p.suffix.lower() in AUDIO_EXT and p.is_file():
            out.append(str(p))
    return out


class Bridge(QObject):
    stateChanged = Signal(str)
    pluginScanEvent = Signal(str)   # búsqueda de VST3 en otro proceso: avance y resultado
    mixerEvent = Signal(str)   # progreso y resultados de la mezcla automática (desde su hilo de trabajo)
    aiEvent = Signal(str)      # IA local: avance de descargas de modelos y de generaciones

    def __init__(self, host: EngineHost, parent_widget: QWidget | None = None):
        super().__init__()
        self.host = host
        self.parent_widget = parent_widget
        self.hello_count = 0
        self.last_error: str | None = None
        self._timer = QTimer(self)
        self._timer.setInterval(33)  # ~30 Hz para cursor y medidores
        self._timer.timeout.connect(self._tick)
        if host.ok:
            self._timer.start()
        # El mezclador trabaja en otro hilo: sus eventos se encolan y se emiten desde el hilo
        # principal (las señales que ve QML deben salir de su hilo).
        self._scanner = None
        self._mixer_events: queue.SimpleQueue = queue.SimpleQueue()
        self.mixsvc = MixerService(self._mixer_events.put)
        from .ai_music import AiMusic
        self.ai = AiMusic(self._mixer_events.put)
        from .stems import StemSeparator
        self.stems = StemSeparator(self._mixer_events.put)
        from .lab import Lab
        self.lab = Lab(self._mixer_events.put, lambda: self.ai.generating or self.stems.busy or self._midi_busy())
        self._lab_tracks: dict[str, dict] = {}     # familia → pista borrador del laboratorio {tid, vid, folder}
        from .script_host import ScriptRunner
        self.scripts = ScriptRunner(self._mixer_events.put)   # F8: scripts del usuario en un proceso aparte
        self.history = History()                   # deshacer: un solo historial para todo el proyecto
        self.autosave = recovery.Autosave()
        app = QCoreApplication.instance()
        if app is not None:
            app.aboutToQuit.connect(self.autosave.flush)   # cerrar sin guardar: la copia se ofrece al volver
            app.aboutToQuit.connect(self.ai.shutdown)   # no dejar procesos del motor de IA huérfanos
            app.aboutToQuit.connect(self.stems.shutdown)
            app.aboutToQuit.connect(self.lab.shutdown)
            app.aboutToQuit.connect(self._midi_shutdown)
        self._midi = None
        self._mixer_timer = QTimer(self)
        self._mixer_timer.setInterval(50)
        self._mixer_timer.timeout.connect(self._drain_mixer_events)
        self._mixer_timer.start()
        self._auto: dict[int, list[int]] = {}   # pista (0 = master) -> efectos que puso la mezcla automática
        self._restored_fx: dict[int, list] = {}         # G4: id nuevo de cada efecto guardado, por pista
        self._fx_labels: dict[int, str] = {}     # efecto -> nombre que le dio la mezcla automática
        self._live_plan: dict | None = None      # última decisión de la mezcla en vivo (bandas para el master)
        self._to_convert: list[str] = []    # audios que el motor no lee y hay que convertir
        self._converting: str | None = None
        self._aligning: dict | None = None   # Vocal Align en marcha (su hilo escribe el archivo)
        self._pitching: dict | None = None   # Pitch Editor en marcha (análisis o edición en su hilo)
        from .automation_write import AutoWriter
        self._writer = AutoWriter(host.engine) if host.ok else None   # Read / Touch / Latch / Write

    def _drain_mixer_events(self) -> None:
        for _ in range(200):
            try:
                ev = self._mixer_events.get_nowait()
            except queue.Empty:
                return
            if ev.get("type") == "_converted":      # interno: la conversión terminó en su hilo
                self._finish_import(ev)
                continue
            if ev.get("type") == "_aligned":        # interno: Vocal Align terminó en su hilo
                self._finish_align(ev)
                continue
            if ev.get("type") == "_pitched":        # interno: Pitch Editor terminó en su hilo
                self._finish_pitch(ev)
                continue
            if str(ev.get("type", "")).startswith(("ai", "stems", "lab", "script", "producer")):   # IA local y scripts (F8)
                self.aiEvent.emit(_json(ev))
                continue
            if ev.get("type") == "_tune":           # interno: la IA del Afinador decidió sus valores
                self._apply_tune(ev)
                continue
            if ev.get("type") == "_plan":           # interno: la mezcla decidida se aplica en el motor aquí
                self._apply_plan(ev["plan"])
                continue
            self.mixerEvent.emit(_json(ev))

    def _tick(self) -> None:
        try:
            self.host.pump()
            self.stateChanged.emit(json.dumps(self.host.snapshot()))
        except Exception as exc:  # no detener la interfaz por un fallo de lectura
            self.last_error = str(exc)
            log.exception("Error leyendo el estado del motor")

    def _guard(self):
        if not self.host.ok:
            return _err(self.host.error or "Motor nativo no disponible")
        return None

    # --- conexión -------------------------------------------------------------
    @Slot(result=str)
    @_safe
    def hello(self) -> str:
        self.hello_count += 1
        return json.dumps(self.host.info())

    @Slot(str)
    def log(self, message: str) -> None:
        log.info("[JS] %s", message)

    @Slot(result=str)
    @_safe
    def tutorialSong(self) -> str:
        """Canción del tutorial (tutorial.py) y la ruta del ejemplo terminado, si viene con el programa."""
        from . import tutorial
        ex = tutorial.example_file()
        return _ok(song=tutorial.song(), example=str(ex) if ex.is_file() else "")

    @Slot(result=str)
    @_safe
    def supportReport(self) -> str:
        """Ayuda › Guardar informe de fallo…: un ZIP sin nada privado, donde se elija."""
        from . import support
        default = Path.home() / f"AllForOne_informe_{datetime.now():%Y%m%d_%H%M}.zip"
        path, _ = QFileDialog.getSaveFileName(self.parent_widget, "Guardar informe de fallo", str(default), "ZIP (*.zip)")
        if not path:
            return json.dumps({"ok": False, "cancelled": True})
        dev = self.host.engine.current_device() if self.host.engine is not None else {}
        return _ok(path=support.report(path, {"audio": dev}))

    @Slot(result=str)
    @_safe
    def supportCheck(self) -> str:
        """Ayuda › Buscar versión nueva: solo al pedirlo; contesta por aiEvent."""
        from . import support
        threading.Thread(target=lambda: self._mixer_events.put({"type": "aiUpdate", **support.check()}), name="afo-version", daemon=True).start()
        return _ok()

    @Slot(str, result=str)
    @_safe
    def supportPage(self, what: str) -> str:
        from . import support
        os.startfile(support.PAGE if what == "releases" else support.ISSUES)  # noqa: S606
        return _ok()

    @Slot(result=str)
    @_safe
    def openLicenses(self) -> str:
        """Abre los avisos legales: licencias/LEEME.md del programa o, en desarrollo, THIRD_PARTY_NOTICES.md."""
        root = paths.app_root()
        f = next((p for p in (root / "licencias" / "LEEME.md", root / "THIRD_PARTY_NOTICES.md") if p.is_file()), None)
        if f is None:
            return _err("No están los avisos de licencia junto al programa")
        os.startfile(str(f))  # noqa: S606
        return _ok(path=str(f))

    def _lessons(self, insts_json: str) -> list[dict]:
        from . import lecciones
        return lecciones.chapters(self.host.effect_catalog(), json.loads(insts_json))

    @Slot(str, result=str)
    @_safe
    def lessons(self, insts_json: str) -> str:
        """Tutorial de todo: capítulos y lo que ya se respondió (lecciones.py)."""
        from . import lecciones
        return _ok(chapters=self._lessons(insts_json), verdicts=lecciones.verdicts())

    @Slot(str, int, str, result=str)
    @_safe
    def lessonVerdict(self, lid: str, ok: int, note: str) -> str:
        from . import lecciones
        return _ok(verdicts=lecciones.set_verdict(lid, None if ok < 0 else bool(ok), note))

    @Slot(str, str, result=str)
    @_safe
    def lessonReport(self, insts_json: str, path: str) -> str:
        """Guarda la lista de escucha donde se elija (`path` vacío = preguntar)."""
        from . import __version__, lecciones
        if not path:
            path, _ = QFileDialog.getSaveFileName(self.parent_widget, "Guardar lista de escucha",
                                                  str(Path.home() / "Lista de escucha.md"), "Texto (*.md *.txt)")
        if not path:
            return _ok(path="")
        Path(path).write_text(lecciones.report(self._lessons(insts_json), __version__), encoding="utf-8")
        return _ok(path=path)

    # --- transporte -------------------------------------------------------------
    @Slot(result=str)
    @_safe
    def togglePlay(self) -> str:
        if (g := self._guard()):
            return g
        eng = self.host.engine
        if eng.is_playing():
            if self._writer:
                self._writer.finish(eng.position_seconds())   # cierra las pasadas de Latch / Write aquí
            eng.pause()
            return _ok(playing=False)
        dev = eng.device_info()
        if not dev.get("open"):
            return _err("No hay dispositivo de salida de audio abierto: el motor no puede reproducir. Revisa tu interfaz de audio.")
        eng.play()
        return _ok(playing=True)

    @Slot(result=str)
    @_safe
    def stop(self) -> str:
        if (g := self._guard()):
            return g
        eng = self.host.engine
        if self._writer and eng.is_playing():
            self._writer.finish(eng.position_seconds())       # antes de parar: stop lleva el cursor a 0
        eng.stop()
        return _ok()

    @Slot(float, result=str)
    @_safe
    def seek(self, seconds: float) -> str:
        """Lleva el cursor de reproducción a ese segundo (clic en la regla o en un carril de Pistas)."""
        if (g := self._guard()):
            return g
        self.host.engine.set_position_seconds(max(0.0, float(seconds)))
        return _ok()

    @Slot(float, result=str)
    @_safe
    def setTempo(self, bpm: float) -> str:
        if (g := self._guard()):
            return g
        self.host.engine.set_tempo(float(bpm))
        return _ok(bpm=self.host.engine.tempo())

    @Slot(int, int, result=str)
    @_safe
    def keyName(self, modifiers: int, key: int) -> str:
        """Nombre de una combinación de teclas («Ctrl+Shift+P»); vacío si solo hay modificadores."""
        from PySide6.QtCore import QKeyCombination, Qt
        from PySide6.QtGui import QKeySequence
        if key in [int(k) for k in (Qt.Key_Control, Qt.Key_Shift, Qt.Key_Alt, Qt.Key_AltGr, Qt.Key_Meta)] + [0]:
            return _ok(keys="")
        if key == int(Qt.Key_Backtab):
            key = int(Qt.Key_Tab)
        mods = Qt.KeyboardModifiers(modifiers) & ~Qt.KeypadModifier
        return _ok(keys=QKeySequence(QKeyCombination(mods, Qt.Key(key))).toString(QKeySequence.PortableText))

    @Slot(int, result=str)
    @_safe
    def setMeter(self, beats: int) -> str:
        """Compás del proyecto: negras por compás, 2..7."""
        if (g := self._guard()):
            return g
        self.host.engine.set_meter(int(beats))
        return _ok(meter=self.host.engine.meter())

    # G1: metrónomo y bucle (los hace Tracktion: el clic va al dispositivo y nunca a la exportación)
    @Slot(bool, float, result=str)
    @_safe
    def setClick(self, on: bool, volume: float) -> str:
        """Metrónomo encendido o apagado; volumen 0..100 % (Tracktion admite de 20 a 100 %)."""
        if (g := self._guard()):
            return g
        eng = self.host.engine
        eng.set_click_volume(max(0.2, min(1.0, float(volume) / 100)))
        eng.set_click(bool(on))
        return _ok(on=eng.click_enabled(), volume=round(eng.click_volume() * 100))

    @Slot(bool, float, float, result=str)
    @_safe
    def setLoop(self, on: bool, start: float, end: float) -> str:
        """Bucle del transporte entre dos segundos (el orden da igual; menos de 50 ms no cambia el rango)."""
        if (g := self._guard()):
            return g
        self.host.engine.set_loop(bool(on), float(start), float(end))
        return _ok(**self.host.engine.loop())

    # --- mezcla ------------------------------------------------------------------
    @Slot(float, result=str)
    @_safe
    def setMasterVolume(self, pos: float) -> str:
        if (g := self._guard()):
            return g
        db = fader_to_db(pos)
        self.host.engine.set_master_gain_db(db)
        return _ok(db=db)

    @Slot(float, result=str)
    @_safe
    def setBusVolume(self, pos: float) -> str:
        """Fader del bus de mezcla (antes del rack de master)."""
        if (g := self._guard()):
            return g
        db = fader_to_db(pos)
        self.host.engine.set_bus_gain_db(db)
        return _ok(db=db)

    @Slot(float, float, bool, result=str)
    @_safe
    def setMasterProcessing(self, drive: float, tone: float, limiter: bool) -> str:
        """Saturación, Tono y Limitador de «Mezcla final» (sección master del motor)."""
        if (g := self._guard()):
            return g
        self.host.engine.set_master_processing(float(drive), float(tone), bool(limiter))
        return _ok()

    @Slot(int, float, result=str)
    @_safe
    def setTrackVolume(self, track_id: int, pos: float) -> str:
        if (g := self._guard()):
            return g
        db = fader_to_db(pos)
        self.host.engine.set_track_gain_db(int(track_id), db)
        return _ok(db=db)

    @Slot(int, float, result=str)
    @_safe
    def setTrackPan(self, track_id: int, pan: float) -> str:
        if (g := self._guard()):
            return g
        self.host.engine.set_track_pan(int(track_id), float(pan))
        return _ok()

    @Slot(str, result=str)
    @_safe
    def setTrackStates(self, payload: str) -> str:
        if (g := self._guard()):
            return g
        for tid, mute, solo in json.loads(payload):
            self.host.engine.set_track_mute(int(tid), bool(mute))
            self.host.engine.set_track_solo(int(tid), bool(solo))
        return _ok()

    # --- tomas del grabador --------------------------------------------------------
    # --- configuración de audio (driver, dispositivo, frecuencia, búfer) ---------------------
    @Slot(str, result=str)
    @_safe
    def audioOptions(self, type_name: str) -> str:
        if (g := self._guard()):
            return g
        try:
            return _ok(**self.host.audio_options(type_name))
        except Exception as exc:
            return _err(f"No se pudo leer el dispositivo: {exc}")

    @Slot(str, result=str)
    @_safe
    def setAudioDevice(self, payload: str) -> str:
        if (g := self._guard()):
            return g
        want = json.loads(payload)
        info = self.host.engine.device_info()
        if not info.get("open"):
            self.host.save_pending_device(want)
            log.info("Sin dispositivo abierto: %s queda para el próximo arranque", want)
            return _ok(pending=True, device=info)
        try:
            err = self.host.set_audio_device(want)
        except Exception as exc:
            return _err(f"No se pudo cambiar el dispositivo: {exc}")
        info = self.host.engine.device_info()
        log.info("Dispositivo de audio: %s", info)
        if err:
            return _err(err, device=info)
        return _ok(device=info)

    @Slot(result=str)
    @_safe
    def deviceStatus(self) -> str:
        """Lo que muestra la barra de estado: dispositivo y latencia de salida."""
        if not self.host.ok:
            return _err("Motor nativo no disponible")
        info = self.host.engine.device_info()
        lat = 0.0
        if info.get("open"):
            o = self.host.audio_options("")
            lat = float(o.get("output_latency_ms") or 0) + 1000.0 * info["buffer_size"] / max(1.0, info["sample_rate"])
        return _ok(device=info, latency_ms=lat)

    @Slot(result=str)
    @_safe
    def restartApp(self) -> str:
        """Cierra y vuelve a abrir AllForOne (para aplicar un dispositivo de audio pendiente)."""
        from PySide6.QtCore import QCoreApplication, QProcess
        import sys
        args = sys.argv[1:] if paths.is_frozen() else ["-m", "allforone", *sys.argv[1:]]
        if not QProcess.startDetached(paths.program(), args, str(Path.cwd())):
            return _err("No se pudo volver a abrir AllForOne: ábrelo tú")
        QTimer.singleShot(200, QCoreApplication.quit)
        return _ok()

    @Slot(result=str)
    @_safe
    def audioControlPanel(self) -> str:
        if (g := self._guard()):
            return g
        if not self.host.engine.show_audio_control_panel():
            return _err("Este driver no tiene panel propio (solo los ASIO, como ASIO4ALL)")
        return _ok(device=self.host.engine.device_info())

    # --- grabador de cintas: graba el motor (Tracktion), no la interfaz ---------------------
    @Slot(result=str)
    @_safe
    def recInputs(self) -> str:
        if (g := self._guard()):
            return g
        return _ok(inputs=self.host.engine.record_inputs())

    @Slot(str, result=str)
    @_safe
    def recCreate(self, name: str) -> str:
        if (g := self._guard()):
            return g
        try:
            return _ok(track=self.host.add_record_track(name or "Voz"))
        except Exception as exc:
            return _err(f"No se pudo crear la pista de voz: {exc}")

    # --- buses Aux y envíos (como en una consola: una reverb compartida por envío) -------------
    @Slot(str, result=str)
    @_safe
    def auxCreate(self, name: str) -> str:
        if (g := self._guard()):
            return g
        try:
            return _ok(track=self.host.add_aux(name or "Aux"))
        except Exception as exc:
            return _err(f"No se pudo crear el bus Aux: {exc}")

    @Slot(int, int, float, bool, result=str)
    @_safe
    def sendSet(self, track_id: int, aux_id: int, db: float, pre: bool) -> str:
        """Nivel del envío de una pista a un bus Aux (db <= -100 lo quita); pre = antes del fader."""
        if (g := self._guard()):
            return g
        self.host.engine.set_send(int(track_id), int(aux_id), float(db), bool(pre))
        return _ok(sends=self.host.engine.sends(int(track_id)))

    @Slot(int, result=str)
    @_safe
    def sendList(self, track_id: int) -> str:
        if (g := self._guard()):
            return g
        return _ok(sends=self.host.engine.sends(int(track_id)))

    @Slot(int, str, bool, result=str)
    @_safe
    def recArm(self, track_id: int, input_name: str, monitor: bool) -> str:
        if (g := self._guard()):
            return g
        if track_id < 0:
            self.host.engine.disarm()
            return _ok()
        err = self.host.engine.arm_track(track_id, input_name, monitor)
        return _err(err) if err else _ok(state=self.host._rec_state())

    @Slot(int, str, bool, result=str)
    @_safe
    def recArmAdd(self, track_id: int, input_name: str, on: bool) -> str:
        """G3: arma (o desarma) una pista más para grabar en la misma pasada que las otras."""
        if (g := self._guard()):
            return g
        eng = self.host.engine
        if not on:
            eng.unarm_track(int(track_id))
            return _ok(armed=list(eng.armed_tracks()))
        err = eng.arm_track(int(track_id), input_name, eng.record_state()["monitor"], True)
        return _err(err) if err else _ok(armed=list(eng.armed_tracks()))

    @Slot(bool, result=str)
    @_safe
    def recPunch(self, on: bool) -> str:
        """G3: grabar solo dentro del tramo del bucle (punch in/out)."""
        if (g := self._guard()):
            return g
        self.host.engine.set_punch(bool(on))
        return _ok(punch=self.host.engine.punch())

    @Slot(result=str)
    @_safe
    def recStart(self) -> str:
        if (g := self._guard()):
            return g
        err = self.host.engine.start_recording()
        return _err(err) if err else _ok()

    @Slot(bool, result=str)
    @_safe
    def recStop(self, discard: bool) -> str:
        if (g := self._guard()):
            return g
        try:
            primary = self.host.engine.record_state()["armed_track"]
            infos = self.host.finish_takes(discard)
        except Exception as exc:
            return _err(f"No se pudo cerrar la toma: {exc}")
        for i in infos:
            if i["source_path"]:
                log.info("Toma grabada por el motor: %s (%.1f s)", i["source_path"], i["length_seconds"])
        info = next((i for i in infos if i["id"] == primary), infos[0] if infos else {"id": primary, "source_path": ""})
        return _ok(track=info, tracks=infos, why="" if discard else self._empty_take_reason(infos))

    def _empty_take_reason(self, infos: list) -> str:
        """REV-10: sin toma, el driver no entregó audio de la entrada (p. ej. ASIO4ALL con un mando como entrada)."""
        if any(i.get("takes") for i in infos):
            return ""
        d = self.host.engine.device_info()
        name = str(d.get("input") or d.get("output") or d.get("type") or "la entrada")[:20]
        return f"Sin audio de {name}: revisa la entrada en Audio"

    @Slot(int, result=str)
    @_safe
    def recListen(self, track_id: int) -> str:
        """Escuchar la toma de una pista de voz (o pararla si ya suena)."""
        if (g := self._guard()):
            return g
        eng = self.host.engine
        path = (self.host.tracks.get(track_id) or {}).get("source_path", "")
        if eng.preview_playing() and eng.preview_path() == path:
            eng.preview_stop()
            return _ok(playing=False)
        if not path:
            return _err("Esta pista no tiene audio grabado")
        if not eng.preview_play(path, 0.0):
            return _err("No se pudo abrir la toma")
        return _ok(playing=True)

    # --- G2: teclado MIDI (lo toca y lo graba el motor; aquí solo las notas resultantes) -------
    @Slot(result=str)
    @_safe
    def midiInputs(self) -> str:
        """Teclados MIDI conectados y si hay una pista armada para tocar con ellos."""
        if (g := self._guard()):
            return g
        eng = self.host.engine
        return _ok(inputs=eng.midi_inputs(), armed=eng.midi_armed())

    @Slot(result=str)
    @_safe
    def midiControls(self) -> str:
        """ALFA-13: escucha las perillas y faders de los controladores conectados (lo movido llega en stateChanged)."""
        if (g := self._guard()):
            return g
        return _ok(devices=self.host.engine.open_midi_inputs())

    @Slot(result=str)
    @_safe
    def trackOutputs(self) -> str:
        """ALFA-12: otras salidas del dispositivo (aparte de la del master)."""
        if (g := self._guard()):
            return g
        return _ok(outs=self.host.engine.wave_outputs())

    @Slot(int, str, result=str)
    @_safe
    def setTrackOutput(self, track_id: int, output: str) -> str:
        """"" = master. here=False: esa salida no está en este dispositivo y la pista suena por el master."""
        if (g := self._guard()):
            return g
        return _ok(here=self.host.engine.set_track_output(int(track_id), output))

    @Slot(int, result=str)
    @_safe
    def midiArm(self, track_id: int) -> str:
        """Dirige el teclado MIDI a una pista de instrumento (track_id < 0: lo suelta)."""
        if (g := self._guard()):
            return g
        eng = self.host.engine
        if track_id < 0:
            if eng.midi_armed():
                eng.disarm()
            return _ok()
        err = eng.arm_midi(int(track_id))
        return _err(err) if err else _ok(inputs=eng.midi_inputs())

    @Slot(int, int, result=str)
    @_safe
    def midiNote(self, note: int, velocity: int) -> str:
        """Nota del teclado de pantalla o del ordenador (velocidad 0 = soltar)."""
        if (g := self._guard()):
            return g
        return _ok() if self.host.engine.midi_note(int(note), int(velocity)) else _err("Arma la pista con «Teclado MIDI» primero")

    @Slot(str, result=str)
    @_safe
    def midiTake(self, payload: str) -> str:
        """Para la grabación y suma lo tocado a las notas de la pista ({type, cfg, midi, roll, clips})."""
        if (g := self._guard()):
            return g
        eng = self.host.engine
        if eng.record_state()["recording"]:
            eng.stop_recording(False)
        rec = eng.take_recorded_midi()
        track = json.loads(payload)
        if not rec:
            return _ok(midi=track.get("midi") or None, added=0)
        return _ok(midi=midi_edit.merge_take(track, rec), added=len(rec))

    @Slot(str, str, float, float, str, result=str)
    @_safe
    def midiPattern(self, payload: str, spec_json: str, start: float, end: float, grid: str) -> str:
        """AF-96: patrón por reglas ({kind, scale, root, density, seed}) en el tramo [start, end) de la pista."""
        spec = json.loads(spec_json or "{}")
        notes = midi_edit.make_pattern(str(spec.get("kind", "bass")), int(spec.get("root", 0)), int(spec.get("scale", 1)),
                                       float(end) - float(start), float(spec.get("density", 50)), int(spec.get("seed", 1)))
        out, added = midi_edit.ai_fill(json.loads(payload), notes, start, end, grid)
        return _ok(midi=out, added=added) if added else _err("El patrón salió sin notas: sube la densidad")

    @Slot(str, str, float, float, str, result=str)
    @_safe
    def midiAiFill(self, payload: str, notes_json: str, start: float, end: float, grid: str) -> str:
        """G7: las notas de la IA (negras desde 0) a la rejilla, en el tramo [start, end) de la pista."""
        out, added = midi_edit.ai_fill(json.loads(payload), json.loads(notes_json or "[]"), start, end, grid)
        if not added:
            return _err("La IA no dejó notas dentro del tramo: prueba otra vez")
        return _ok(midi=out, added=added)

    @Slot(str, str, float, bool, result=str)
    @_safe
    def midiQuantize(self, payload: str, grid: str, strength: float, ends: bool) -> str:
        """Cuantiza las notas de la pista: inicios (y finales con `ends`) a la rejilla."""
        notes = midi_edit.track_notes(json.loads(payload))
        if not notes:
            return _err("La pista no tiene notas que cuantizar")
        out, moved = midi_edit.quantize(notes, grid, strength, ends)
        return _ok(midi=out, moved=moved)

    # --- efectos nativos (biblioteca AFO, Hito 1) -----------------------------------------
    @Slot(result=str)
    @_safe
    def fxCatalog(self) -> str:
        return _ok(catalog=self.host.effect_catalog())

    @Slot(int, str, int, result=str)
    @_safe
    def fxAdd(self, track_id: int, key: str, index: int) -> str:
        if (g := self._guard()):
            return g
        if key in project.LAB_PARTS[1:]:
            return _err("«Rama B» y «Fin» llegan con el FX Lab: añade el FX Lab")
        try:
            eng = self.host.engine
            fx = eng.add_effect(track_id, key, index)
            if key == "fxlab":                   # FX Lab: inicio, «Rama B» y «Fin» juntos; los efectos se arrastran dentro
                at = -1 if index < 0 else index + 1
                eng.add_effect(track_id, "fxlab_b", at)
                eng.add_effect(track_id, "fxlab_end", -1 if index < 0 else index + 2)
            return _ok(effect=fx, chain=self._chain(track_id))
        except Exception as exc:
            return _err(f"No se pudo insertar el efecto: {exc}")

    def _chain(self, track_id: int) -> list[dict]:
        auto = set(self._auto.get(track_id, []))
        eng = self.host.engine
        out = []
        for e in eng.effects(track_id):
            e = dict(e)
            e["label"] = self._fx_labels.get(e["id"], "") or e.get("name", "")
            e["auto"] = e["id"] in auto
            out.append(e)
        # FX Lab: a qué parte pertenece cada efecto (inicio, rama A, «Rama B», rama B, «Fin»)
        by_id = {e["id"]: e for e in out}
        for e in out:
            if e["key"] != "fxlab":
                continue
            info = eng.fx_lab_info(e["id"])
            e["lab"] = {"role": "start", "lab": e["id"], "linked": bool(info["linked"]),
                        "latency_ms": round(1000 * (info["latency_a"] + info["latency_b"]), 2)}
            for role, ids in (("A", info["branch_a"]), ("B", info["branch_b"]),
                              ("split", [info["split_id"]]), ("end", [info["end_id"]])):
                for i in ids:
                    if i in by_id and "lab" not in by_id[i]:
                        by_id[i]["lab"] = {"role": role, "lab": e["id"], "linked": bool(info["linked"])}
        return out

    def _lab_trio(self, track_id: int, effect_id: int) -> list[int]:
        """Las tres piezas del FX Lab al que pertenece una pieza (o [] si no es una)."""
        for e in self._chain(track_id):
            lab = e.get("lab")
            if e["id"] == effect_id and e["key"] in project.LAB_PARTS:
                if lab is None:
                    return [effect_id]           # pieza suelta (sin su FX Lab): se quita sola
                info = self.host.engine.fx_lab_info(lab["lab"])
                return [i for i in (lab["lab"], info["split_id"], info["end_id"]) if i > 0]
        return []

    @Slot(int, result=str)
    @_safe
    def fxLab(self, lab_id: int) -> str:
        """FX Lab: ramas, latencia compensada y macros asignadas (con el nombre del efecto y del parámetro)."""
        if (g := self._guard()):
            return g
        try:
            eng = self.host.engine
            info = dict(eng.fx_lab_info(lab_id))
            cat = {d["key"]: d for d in self.host.effect_catalog()}
            macros = []
            for m in eng.effect_macros(lab_id):
                fx = eng.effect_info(m["effect_id"])
                p = next((q for q in cat.get(fx["key"], {}).get("params", []) if q["id"] == m["param"]), {})
                macros.append({**m, "fx": self._fx_labels.get(fx["id"], "") or fx.get("name", ""),
                               "name": p.get("name", m["param"])})
            return _ok(lab=info, macros=macros)
        except Exception as exc:
            return _err(str(exc))

    @Slot(int, int, int, str, float, int, result=str)
    @_safe
    def fxMacroSet(self, lab_id: int, macro: int, effect_id: int, param: str, amount: float, track_id: int) -> str:
        """Asigna (amount −1..1) o quita (amount 0) la macro 1..4 del FX Lab a un parámetro de un efecto de la pista."""
        if (g := self._guard()):
            return g
        if not self.host.engine.set_effect_macro(lab_id, macro, effect_id, param, max(-1.0, min(1.0, amount))):
            return _err("Esa macro no se puede asignar: el efecto debe estar en la misma pista que el FX Lab")
        return self.fxLab(lab_id)

    @Slot(int, result=str)
    @_safe
    def fxList(self, track_id: int) -> str:
        if (g := self._guard()):
            return g
        try:
            return _ok(chain=self._chain(track_id))
        except Exception as exc:
            return _err(str(exc))

    @Slot(int, int, result=str)
    @_safe
    def fxRemove(self, effect_id: int, track_id: int) -> str:
        if (g := self._guard()):
            return g
        # Una pieza del FX Lab se lleva las otras dos; los efectos de sus ramas se quedan, en serie
        for eid in self._lab_trio(track_id, effect_id) or [effect_id]:
            self.host.engine.remove_effect(eid)
            self._fx_labels.pop(eid, None)
        return _ok(chain=self._chain(track_id))

    @Slot(int, int, int, result=str)
    @_safe
    def fxMove(self, effect_id: int, index: int, track_id: int) -> str:
        if (g := self._guard()):
            return g
        self.host.engine.move_effect(effect_id, index)
        return _ok(chain=self._chain(track_id))

    @Slot(int, str, float, result=str)
    @_safe
    def fxParam(self, effect_id: int, param: str, value: float) -> str:
        if (g := self._guard()):
            return g
        try:
            return _ok() if self.host.engine.set_effect_param(effect_id, param, value) else _err(f"Parámetro desconocido: {param}")
        except Exception as exc:
            return _err(str(exc))

    @Slot(int, bool, result=str)
    @_safe
    def fxEnable(self, effect_id: int, enabled: bool) -> str:
        if (g := self._guard()):
            return g
        self.host.engine.set_effect_enabled(effect_id, enabled)
        return _ok()

    @Slot(int, result=str)
    @_safe
    def fxMeters(self, effect_id: int) -> str:
        if (g := self._guard()):
            return g
        try:
            return _ok(m=[round(v, 1) for v in self.host.engine.effect_meters(effect_id)])
        except Exception as exc:
            return _err(str(exc))

    @Slot(float, result=str)
    @_safe
    def setMasterCeiling(self, db: float) -> str:
        """Techo del limitador del master (−6..0 dBFS); Master automático lo fija según el preset."""
        if (g := self._guard()):
            return g
        self.host.engine.set_master_ceiling(db)
        return _ok(ceiling=self.host.engine.master_ceiling())

    @Slot(int, int, result=str)
    @_safe
    def chainScope(self, track_id: int, bands: int) -> str:
        """Antes / después de la cadena de una pista (0 = master): espectro y nivel a la entrada del
        primer efecto activo y a la salida del último. Sin archivos: tomas del audio en curso."""
        if (g := self._guard()):
            return g
        try:
            d = dict(self.host.engine.chain_scope(track_id, max(8, min(256, bands))))
            d["pre"] = [round(v, 1) for v in d["pre"]]
            d["post"] = [round(v, 1) for v in d["post"]]
            return _ok(**d)
        except Exception as exc:
            return _err(str(exc))

    @Slot(int, int, result=str)
    @_safe
    def fxSpectrum(self, effect_id: int, bands: int) -> str:
        """Espectro del Analizador (AF-76): dB por banda logarítmica de 20 Hz a 20 kHz."""
        if (g := self._guard()):
            return g
        try:
            return _ok(bands=[round(v, 1) for v in self.host.engine.effect_spectrum(effect_id, max(8, min(256, bands)))])
        except Exception as exc:
            return _err(str(exc))

    # --- presets y automatización de efectos --------------------------------------
    def _fx_desc(self, key: str) -> dict:
        for d in self.host.effect_catalog():
            if d["key"] == key:
                return d
        raise KeyError(f"Efecto desconocido: {key}")

    @Slot(str, result=str)
    @_safe
    def fxPresets(self, key: str) -> str:
        try:
            return _ok(presets=fx_presets.listing(key))
        except Exception as exc:
            return _err(str(exc))

    @Slot(int, str, result=str)
    @_safe
    def fxApplyPreset(self, effect_id: int, name: str) -> str:
        """Pone todos los parámetros del efecto con los valores del preset (los que no nombra, por defecto)."""
        if (g := self._guard()):
            return g
        try:
            eng = self.host.engine
            key = eng.effect_info(effect_id)["key"]
            for pid, v in fx_presets.resolve(key, name, self._fx_desc(key)).items():
                eng.set_effect_param(effect_id, pid, v)
            return _ok(effect=eng.effect_info(effect_id))
        except Exception as exc:
            return _err(f"No se pudo aplicar el preset: {exc}")

    @Slot(int, str, result=str)
    @_safe
    def fxSavePreset(self, effect_id: int, name: str) -> str:
        if (g := self._guard()):
            return g
        try:
            info = self.host.engine.effect_info(effect_id)
            desc = self._fx_desc(info["key"])
            fx_presets.save(info["key"], name, {p["id"]: v for p, v in zip(desc["params"], info["values"])})
            return _ok(presets=fx_presets.listing(info["key"]))
        except Exception as exc:
            return _err(str(exc))

    @Slot(str, str, result=str)
    @_safe
    def fxDeletePreset(self, key: str, name: str) -> str:
        try:
            if not fx_presets.delete(key, name):
                return _err(f"«{name}» no es un preset del usuario")
            return _ok(presets=fx_presets.listing(key))
        except Exception as exc:
            return _err(str(exc))

    @Slot(int, str, result=str)
    @_safe
    def fxAutomation(self, effect_id: int, param: str) -> str:
        if (g := self._guard()):
            return g
        try:
            return _ok(points=[[round(t, 4), v] for t, v in self.host.engine.effect_automation(effect_id, param)])
        except Exception as exc:
            return _err(str(exc))

    @Slot(int, str, str, result=str)
    @_safe
    def fxSetAutomation(self, effect_id: int, param: str, points_json: str) -> str:
        """Puntos [[segundos, valor], …] de la automatización de un parámetro; [] la quita."""
        if (g := self._guard()):
            return g
        try:
            pts = sorted((max(0.0, float(t)), float(v)) for t, v in json.loads(points_json or "[]"))
            if not self.host.engine.set_effect_automation(effect_id, param, pts):
                return _err(f"Parámetro desconocido: {param}")
            return _ok(effect=self.host.engine.effect_info(effect_id))
        except Exception as exc:
            return _err(f"No se pudo guardar la automatización: {exc}")

    # --- escritura de automatización en vivo (automation_write.py) -------------------------
    @Slot(int, str, result=str)
    @_safe
    def autoMode(self, track_id: int, mode: str) -> str:
        """Modo de automatización de la pista: read | touch | latch | write."""
        if (g := self._guard()):
            return g
        try:
            return _ok(mode=self._writer.set_mode(int(track_id), mode))
        except ValueError as exc:
            return _err(str(exc))

    @Slot(result=str)
    @_safe
    def autoModes(self) -> str:
        if (g := self._guard()):
            return g
        return _ok(modes={str(k): v for k, v in self._writer.modes.items()})

    @Slot(str, int, str, float, str, result=str)
    @_safe
    def autoTouch(self, kind: str, target_id: int, param: str, value: float, phase: str) -> str:
        """Un control se mueve (phase start | move | end). kind "fx" (perilla de un efecto) o "track"
        (param volume en dB, pan -1..1). writing=False: la interfaz aplica el valor fijo como siempre."""
        if (g := self._guard()):
            return g
        if kind not in ("fx", "track"):
            return _err(f"Destino desconocido: {kind}")
        return _ok(writing=self._writer.touch((kind, int(target_id), param), float(value), phase))

    @Slot(int, str, str, result=str)
    @_safe
    def trackAutoSet(self, track_id: int, param: str, points_json: str) -> str:
        """Curva del fader ("volume", dB) o del paneo ("pan") de una pista; [] la quita."""
        if (g := self._guard()):
            return g
        pts = sorted((max(0.0, float(t)), float(v)) for t, v in json.loads(points_json or "[]"))
        if not self.host.engine.set_track_automation(int(track_id), param, pts):
            return _err(f"Parámetro de pista desconocido: {param}")
        return _ok(points=[[round(t, 4), v] for t, v in self.host.engine.track_automation(int(track_id), param)])

    @Slot(int, int, result=str)
    @_safe
    def fxSidechain(self, effect_id: int, source_track_id: int) -> str:
        """G4: el compresor o la puerta escuchan otra pista (bombo → bajo); 0 = su propia señal."""
        if (g := self._guard()):
            return g
        eng = self.host.engine
        err = eng.set_sidechain(int(effect_id), int(source_track_id))
        if err:
            return _err(err)
        tid = int(eng.effect_info(int(effect_id))["track_id"])
        return _ok(chain=self._chain(tid))

    @Slot(int, result=str)
    @_safe
    def fxPickFile(self, effect_id: int) -> str:
        """Elegir el audio que usa un efecto (respuesta al impulso, sonido o canción de referencia)."""
        if (g := self._guard()):
            return g
        f, _ = QFileDialog.getOpenFileName(self.parent_widget, "Audio para el efecto", str(Path.home()), AUDIO_FILTER)
        return self.fxSetFile(effect_id, f) if f else json.dumps({"ok": False, "cancelled": True})

    @Slot(int, str, result=str)
    @_safe
    def fxSetFile(self, effect_id: int, path: str) -> str:
        """Pone (o quita, con "") el archivo de un efecto. Lo que el motor no lee se convierte antes."""
        if (g := self._guard()):
            return g
        eng = self.host.engine
        try:
            try:
                eng.set_effect_file(int(effect_id), path)
            except RuntimeError:
                if not path:
                    raise
                eng.set_effect_file(int(effect_id), str(audio_import.to_engine_wav(path)[0]))
        except Exception as exc:
            return _err(f"No se pudo leer «{Path(path).name}»: {exc}")
        return _ok(chain=self._chain(int(eng.effect_info(int(effect_id))["track_id"])))

    @Slot(int, int, int, result=str)
    @_safe
    def fxSidechainRestore(self, track_id: int, index: int, source_track_id: int) -> str:
        """G4: al abrir un proyecto, cuando ya están todas las pistas: el efecto `index` de la cadena
        guardada de la pista vuelve a escuchar su fuente."""
        if (g := self._guard()):
            return g
        ids = self._restored_fx.get(int(track_id)) or []
        eid = ids[index] if 0 <= index < len(ids) else None
        if eid is None:
            return _err("La cadena lateral apuntaba a un efecto que no se pudo recuperar")
        err = self.host.engine.set_sidechain(int(eid), int(source_track_id))
        return _err(err) if err else _ok()

    @Slot(int, result=str)
    @_safe
    def fxKeyPeak(self, effect_id: int) -> str:
        """G4: pico de lo que escucha la cadena lateral desde la última lectura (dBFS)."""
        if (g := self._guard()):
            return g
        return _ok(db=round(float(self.host.engine.sidechain_peak_db(int(effect_id))), 1))

    @Slot(int, result=str)
    @_safe
    def fxInfo(self, effect_id: int) -> str:
        if (g := self._guard()):
            return g
        try:
            return _ok(effect=self.host.engine.effect_info(effect_id))
        except Exception as exc:
            return _err(str(exc))

    @Slot(str, result=str)
    @_safe
    def dawLanes(self, ids_json: str) -> str:
        """Vista Arreglo: por pista (0 = master) su cadena de inserts y las curvas de automatización
        de cada parámetro automatizado, con nombre, unidad y rango del catálogo. Una llamada por refresco."""
        if (g := self._guard()):
            return g
        eng = self.host.engine
        cat = {c["key"]: c for c in self.host.effect_catalog()}
        out = {}
        for tid in [int(i) for i in json.loads(ids_json or "[]")]:
            try:
                chain = self._chain(tid)
            except Exception:
                continue
            inserts, lanes = [], []
            for e in chain:
                desc = cat.get(e["key"], {})
                params = desc.get("params", [])
                autom = list(e.get("automated", []))
                label = e["label"] or desc.get("name") or e["key"]          # añadido a mano: nombre del catálogo
                inserts.append({"id": e["id"], "key": e["key"], "label": label, "enabled": bool(e["enabled"]),
                                "auto": e["auto"], "automated": len(autom)})
                for pid in autom:
                    pts = eng.effect_automation(e["id"], pid)
                    if not pts:
                        continue
                    p = next((q for q in params if q["id"] == pid), {})
                    lanes.append({"effect": e["id"], "fx": label, "param": pid, "name": p.get("name", pid),
                                  "unit": p.get("unit", ""), "min": p.get("min", 0.0), "max": p.get("max", 1.0), "centre": p.get("centre"),
                                  "points": [[round(t, 3), round(v, 4)] for t, v in pts]})
            try:
                sends = eng.sends(tid) if tid > 0 else []
            except Exception:
                sends = []
            mode = self._writer.mode(tid) if self._writer and tid > 0 else "read"
            if tid > 0:
                for pid, nm, unit, lo, hi, ctr in (("pan", "Paneo", "", -1.0, 1.0, 0.0), ("volume", "Volumen", "dB", -60.0, 12.0, None)):
                    try:
                        pts = eng.track_automation(tid, pid)
                    except Exception:
                        pts = []
                    if pts or (pid == "volume" and mode != "read"):     # fuera de Read: carril de volumen listo
                        lanes.insert(0, {"effect": 0, "track": tid, "fx": "Pista", "param": pid, "name": nm, "unit": unit,
                                         "min": lo, "max": hi, "centre": ctr,
                                         "points": [[round(t, 3), round(v, 4)] for t, v in pts]})
            out[str(tid)] = {"inserts": inserts, "lanes": lanes, "sends": sends, "mode": mode}
        return _ok(tracks=out)

    @Slot(int, str, result=str)
    @_safe
    def fxRestore(self, track_id: int, chain_json: str) -> str:
        """Sustituye la cadena de efectos de una pista por una guardada (al abrir un proyecto)."""
        if (g := self._guard()):
            return g
        try:
            for old in self._auto.pop(track_id, []):
                self._fx_labels.pop(old, None)

            def added(eid, fx):
                if fx.get("label"):
                    self._fx_labels[eid] = fx["label"]
                if fx.get("auto"):
                    self._auto.setdefault(track_id, []).append(eid)
            ids: list = []
            warn = project.restore_chain(self.host.engine, self.host.effect_catalog(), track_id, json.loads(chain_json or "[]"),
                                         added, ids)
            self._restored_fx[int(track_id)] = ids
            return _ok(chain=self._chain(track_id), warnings=warn)
        except Exception as exc:
            return _err(f"No se pudo recuperar la cadena de efectos: {exc}")

    # --- temas (carpeta templates/ del programa) ----------------------------------------
    @Slot(result=str)
    @_safe
    def themeList(self) -> str:
        """Temas: cada carpeta de templates/ con un theme.json (copiar la carpeta = compartir el tema)."""
        return _ok(themes=themes.list_themes(), folder=str(themes.folder()))

    @Slot(str, result=str)
    @_safe
    def themeLoad(self, name: str) -> str:
        try:
            return _ok(theme=themes.load(name))
        except Exception as exc:
            return _err(f"No se pudo cargar el tema «{name}»: {exc}")

    @Slot(result=str)
    @_safe
    def themeFolder(self) -> str:
        from PySide6.QtCore import QUrl
        from PySide6.QtGui import QDesktopServices
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(themes.folder())))
        return _ok(folder=str(themes.folder()))

    # --- plantillas de proyecto (REV-03, plantillas.py): templates/<nombre>/ con plantilla.json ----
    @Slot(result=str)
    @_safe
    def templateList(self) -> str:
        return _ok(templates=plantillas.list_templates(), folder=str(plantillas.folder()))

    @Slot(str, str, bool, str, result=str)
    @_safe
    def templateSave(self, doc_json: str, name: str, notes: bool, description: str) -> str:
        """Guarda la forma del proyecto abierto como plantilla (sin lo grabado ni la automatización)."""
        if (g := self._guard()):
            return g
        try:
            return _ok(**plantillas.save(name, self._collect(doc_json), bool(notes), description))
        except Exception as exc:
            return _err(f"No se pudo guardar la plantilla: {exc}")

    @Slot(str, result=str)
    @_safe
    def templateLoad(self, name: str) -> str:
        try:
            return _ok(doc=plantillas.load(name))
        except Exception as exc:
            return _err(f"No se pudo abrir la plantilla: {exc}")

    # --- órdenes (F1: menús, clic derecho y paleta Ctrl+K salen de actions.py) ----------
    @Slot(result=str)
    @_safe
    def actionList(self) -> str:
        return _ok(actions=actions.actions(), menus=list(actions.MENUS))

    # --- versiones de master (Rebobinado) ----------------------------------------------
    @Slot(bool, result=str)
    @_safe
    def masterSnapshot(self, measure: bool) -> str:
        """Cadena del master tal como suena ahora (valores, plugins, automatización) y su techo; con
        `measure`, también su sonoridad procesando la sesión en memoria."""
        if (g := self._guard()):
            return g
        try:
            eng = self.host.engine
            chain = project.chain_of(eng, self.host.effect_catalog(), project.MASTER, self._fx_labels, self._auto.get(project.MASTER, ()))
            out = {"chain": chain, "ceiling": round(eng.master_ceiling(), 2)}
            if measure:
                if eng.is_playing():
                    eng.pause()
                m = eng.measure_mix()
                if m["ok"]:
                    out["lufs"] = round(m["master"]["lufs_i"], 1)
                    out["peak"] = round(m["master"]["max_peak_db"], 1)
            return _ok(**out)
        except Exception as exc:
            return _err(f"No se pudo leer el master: {exc}")

    @Slot(str, result=str)
    @_safe
    def masterLoad(self, version_json: str) -> str:
        """Pone en el master una versión guardada (su cadena y su techo)."""
        if (g := self._guard()):
            return g
        try:
            v = json.loads(version_json)
            r = json.loads(self.fxRestore(project.MASTER, json.dumps(v.get("chain") or [])))
            if r.get("ok") and v.get("ceiling") is not None:
                self.host.engine.set_master_ceiling(float(v["ceiling"]))
            return json.dumps(r)
        except Exception as exc:
            return _err(f"No se pudo cargar la versión: {exc}")

    # --- proyecto -----------------------------------------------------------------
    def _project_dir(self) -> str:
        p = paths.user_data_dir() / "proyectos"
        p.mkdir(parents=True, exist_ok=True)
        return str(p)

    # --- edición de clips de audio (Pistas) -------------------------------------------
    @Slot(int, result=str)
    @_safe
    def clipList(self, track_id: int) -> str:
        if (g := self._guard()):
            return g
        try:
            return _ok(clips=self.host.engine.clips(int(track_id)))
        except Exception as exc:
            return _err(f"No se pudieron leer los clips: {exc}")

    @Slot(int, str, result=str)
    @_safe
    def aiRepaint(self, track_id: int, payload: str) -> str:
        """Rehace con IA una zona de una pista de audio: {start, end} en segundos DEL ARCHIVO (la
        interfaz los saca del clip elegido), prompt y estilo opcionales. Llega por `aiEvent`."""
        if (g := self._guard()):
            return g
        t = self.host.tracks.get(int(track_id)) or {}
        src = t.get("originalPath") or t.get("source_path") or ""
        if not src or not Path(src).is_file():
            return _err("Elige un clip de una pista de audio")
        if self.lab.busy or self.stems.busy or self._midi_busy():
            return _err("Otro trabajo de IA está en marcha: espera a que termine.")
        opts = {**json.loads(payload or "{}"), "trackId": int(track_id)}
        try:
            import soundfile as sf
            return _ok(**self.ai.repaint(opts, Path(src), float(sf.info(src).duration)))
        except Exception as exc:
            return _err(str(exc))

    @Slot(int, str, result=str)
    @_safe
    def aiCover(self, track_id: int, payload: str) -> str:
        """Otra versión con IA (C13) de un trozo de una pista de audio: {start, end} en segundos DEL
        ARCHIVO, `at` (segundo del proyecto donde poner el resultado), mode Parecida / Libre,
        likeness 0–1, estilo y prompt opcionales. Llega por `aiEvent` con `cover` y va a una pista nueva."""
        if (g := self._guard()):
            return g
        t = self.host.tracks.get(int(track_id)) or {}
        src = t.get("originalPath") or t.get("source_path") or ""
        if not src or not Path(src).is_file():
            return _err("Elige un clip de una pista de audio")
        if self.lab.busy or self.stems.busy or self._midi_busy():
            return _err("Otro trabajo de IA está en marcha: espera a que termine.")
        opts = {**json.loads(payload or "{}"), "trackId": int(track_id)}
        try:
            return _ok(**self.ai.cover(opts, Path(src), float(opts.get("start", 0)), float(opts.get("end", 0))))
        except Exception as exc:
            return _err(str(exc))

    def _set_source(self, track_id: int, path: str) -> dict:
        """Cambia el archivo de una pista conservando sus clips (posición, recorte, ganancia, fundidos)."""
        eng = self.host.engine
        clips = eng.clips(track_id)
        info = dict(eng.set_track_audio(track_id, path, 0.0))
        eng.set_clips(track_id, clips)
        info = next((x for x in eng.tracks() if x["id"] == track_id), info)
        info = dict(info)
        info["peaks"] = [round(v, 4) for v in eng.track_peaks(track_id, 600)]
        self.host.tracks[track_id] = {**self.host.tracks.get(track_id, {}), **info, "originalPath": path}
        return info

    def _playing_path(self, track_id: int) -> str:
        """Archivo que el motor reproduce en la pista: el convertido si el original no lo lee
        (64 bits, MP3…); los procesos sin conexión (alinear, editar el tono) parten de este."""
        t = self.host.tracks.get(int(track_id)) or {}
        for p in (t.get("source_path"), t.get("originalPath")):
            if p and Path(p).is_file():
                return str(p)
        return ""

    # --- Tempo y tonalidad de un clip (F11): análisis en otro hilo, el motor estira y transpone ------
    @Slot(int, float, float, result=str)
    @_safe
    def clipAnalyze(self, track_id: int, clip_id: float, near_bpm: float) -> str:
        """Tempo y tonalidad del trozo de archivo que suena en el clip; llega por `aiEvent` («aiTempoKey»)."""
        if (g := self._guard()):
            return g
        src = self._playing_path(track_id)
        if not src:
            return _err("La pista no tiene audio que analizar")
        c = next((c for c in self.host.engine.clips(int(track_id)) if c["id"] == int(clip_id)), None)
        if c is None:
            return _err("El clip ya no existe")
        sp = float(c.get("speed", 1.0)) or 1.0
        job = {"type": "aiTempoKey", "trackId": int(track_id), "clip": int(clip_id),
               "speed": sp, "semitones": float(c.get("semitones", 0.0))}
        start, length = c["offset"] * sp, c["length"] * sp        # en segundos del archivo

        def work():
            from . import analysis
            try:
                r = analysis.analyze_file(src, start, length, near_bpm)
                out = {**job, "ok": True, **r}
            except Exception as exc:
                out = {**job, "ok": False, "error": f"No se pudo analizar: {exc}"}
            self._mixer_events.put(out)

        threading.Thread(target=work, name="afo-tempokey", daemon=True).start()
        return _ok(started=True, **job)

    @Slot(str, str, str, str, result=int)
    def keyShift(self, from_key: str, from_scale: str, to_key: str, to_scale: str) -> int:
        """Semitonos (−6…+5) para llevar lo que está en una tonalidad a otra (relativos iguales)."""
        from . import analysis
        try:
            return analysis.semitones_between(from_key, from_scale, to_key, to_scale)
        except Exception:
            return 0

    # --- Análisis del proyecto (F7): tempo, tonalidad, acordes y secciones, en otro hilo ----------
    @Slot(str, float, result=str)
    @_safe
    def projectAnalyze(self, ids_json: str, near_bpm: float) -> str:
        """Suma en mono el audio de las pistas que suenan (sus clips en su sitio, sin efectos) y lo
        analiza en otro hilo; llega por `aiEvent` («aiSongAnalysis»)."""
        if (g := self._guard()):
            return g
        parts = []
        for tid in json.loads(ids_json or "[]"):
            src = self._playing_path(int(tid))
            if not src:
                continue
            for c in self.host.engine.clips(int(tid)):
                sp = float(c.get("speed", 1.0)) or 1.0
                parts.append((src, float(c["start"]), float(c["offset"]) * sp, float(c["length"]) * sp,
                              float(c["length"]), float(c.get("gain_db", 0.0))))
        if not parts:
            return _err("No hay audio que analizar: importa audio o quita el Mute de alguna pista de audio")

        def work():
            from . import analysis
            try:
                r = analysis.analyze_mix(analysis.mix_clips(parts), near_bpm)
                out = {"type": "aiSongAnalysis", "ok": True, "clips": len(parts), **r}
            except Exception as exc:
                log.exception("Análisis del proyecto")
                out = {"type": "aiSongAnalysis", "ok": False, "error": f"No se pudo analizar el proyecto: {exc}"}
            self._mixer_events.put(out)

        threading.Thread(target=work, name="afo-analisis", daemon=True).start()
        return _ok(started=True, clips=len(parts))

    # --- F10: fondo opcional (imagen o parallax), preparado una vez en backdrop.py ------------
    @Slot(str, result=str)
    @_safe
    def backdropPick(self, mode: str) -> str:
        """Ver › Fondo…: elige una imagen (o una carpeta de capas) y la deja preparada en datos/fondos."""
        from . import backdrop
        if mode == "parallax":
            src = QFileDialog.getExistingDirectory(self.parent_widget, "Carpeta con las capas del parallax (1.png … n.png)", str(Path.home()))
        else:
            src, _ = QFileDialog.getOpenFileName(self.parent_widget, "Imagen de fondo", str(Path.home()),
                                                 "Imágenes (*.png *.jpg *.jpeg *.webp *.bmp)")
        if not src:
            return json.dumps({"ok": False, "cancelled": True})
        return _json(backdrop.prepare(mode, src))

    @Slot(str, str, result=str)
    @_safe
    def backdropUse(self, mode: str, src: str) -> str:
        """Lo mismo sin diálogo (autoprueba y proyectos de prueba)."""
        from . import backdrop
        return _json(backdrop.prepare(mode, src))

    @Slot(str, float, str, result=str)
    @_safe
    def backdropScene(self, kind: str, hue: float, light: str) -> str:
        """Pinta una escena con el color del tema (Montañas, Ciudad, Ondas)."""
        from . import backdrop
        return _json(backdrop.paint(kind, hue, light))

    @Slot(str, result=str)
    @_safe
    def backdropHues(self, layers_json: str) -> str:
        """Matices de un fondo guardado antes de que se midieran."""
        from . import backdrop
        return _ok(hues=backdrop.hues_of_files(json.loads(layers_json or "[]")))

    @Slot(str, str, str, str, result=str)
    @_safe
    def themeSave(self, name: str, light: str, look_json: str, backdrop_json: str) -> str:
        """Guarda luz, color y fondo como un tema de templates/ (copiar su carpeta = compartirlo)."""
        return _json(themes.save(name, light, json.loads(look_json or "{}"), json.loads(backdrop_json or "{}")))

    @Slot(str, result=str)
    @_safe
    def backdropCheck(self, layers_json: str) -> str:
        """Al arrancar: ¿siguen ahí las capas del fondo guardado?"""
        missing = [p for p in json.loads(layers_json or "[]") if not Path(p).is_file()]
        return _ok(missing=missing)

    # --- F8: scripts del usuario (scripts/*.py con la API afo, en un proceso aparte) -------------
    @Slot(result=str)
    @_safe
    def scriptList(self) -> str:
        from . import script_host
        return _ok(scripts=script_host.list_scripts(), folder=str(script_host.scripts_dir()), busy=self.scripts.busy)

    @Slot(str, str, result=str)
    @_safe
    def scriptRun(self, file: str, snapshot_json: str) -> str:
        """Lanza `scripts/<file>` sobre la copia del proyecto que manda la interfaz (pistas, clips,
        canción); aquí se añade el archivo que suena en cada pista y los efectos que hay. Las órdenes
        vuelven por `aiEvent` («scriptDone») y la interfaz las aplica como un solo paso de deshacer."""
        snap = json.loads(snapshot_json or "{}")
        for t in snap.get("tracks", []):
            tid = int(t.get("id", -1))
            t["path"] = self._playing_path(tid) if tid >= 0 and self.host.ok else ""
            if tid >= 0 and self.host.ok:
                t["clips"] = [dict(c) for c in self.host.engine.clips(tid)]
        snap["effects"] = [c["key"] for c in self.host.effect_catalog() if not str(c["key"]).startswith("fxlab")] if self.host.ok else []
        return _json(self.scripts.run(file, snap))

    @Slot(result=str)
    @_safe
    def scriptsFolder(self) -> str:
        from PySide6.QtCore import QUrl
        from PySide6.QtGui import QDesktopServices
        from . import script_host
        d = script_host.scripts_dir()
        d.mkdir(parents=True, exist_ok=True)
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(d)))
        return _ok(folder=str(d))

    @Slot(str, str, result=str)
    @_safe
    def exportStems(self, folder: str, tracks_json: str) -> str:
        """Un WAV por pista (con sus efectos y el master): cada pista sola en el motor, una tras otra.
        `tracks_json` = [[id, nombre], …]. Mute y solo los devuelve la interfaz al terminar."""
        if (g := self._guard()):
            return g
        out = Path(folder) if folder else paths.media_dir() / f"stems_{datetime.now():%Y%m%d_%H%M%S}"
        out.mkdir(parents=True, exist_ok=True)
        eng, written = self.host.engine, []
        items = [(int(i), str(n)) for i, n in json.loads(tracks_json or "[]")]
        ids = [i for i, _ in items]
        for tid, name in items:
            for other in ids:
                eng.set_track_mute(other, False)
                eng.set_track_solo(other, other == tid)
            safe = "".join(ch if ch.isalnum() or ch in " -_" else "_" for ch in name).strip() or f"pista_{tid}"
            p = out / f"{len(written) + 1:02d} {safe}.wav"
            if eng.render_to_wav(str(p)):
                written.append(str(p))
        return _ok(folder=str(out), files=written)

    # --- Vocal Align (AF-67): la toma se ajusta en el tiempo a una voz guía ----------------
    def _file_start(self, track_id: int) -> float:
        """Segundo del proyecto en que cae el principio del archivo de la pista (por su primer clip)."""
        clips = self.host.engine.clips(int(track_id))
        if not clips:
            raise ValueError("la pista no tiene clips")
        c = min(clips, key=lambda x: x["start"])
        return float(c["start"]) - float(c["offset"])

    @Slot(int, int, str, result=str)
    @_safe
    def vocalAlign(self, track_id: int, guide_id: int, payload: str) -> str:
        """Ajusta en el tiempo la pista `track_id` (doblaje, coro) a la voz de `guide_id`: fuerza
        0–100 % y desplazamiento máximo en ms. El motor C++ escribe un archivo nuevo en otro hilo; al
        terminar la pista pasa a usarlo con los mismos clips (`aiEvent` type «align»; Ctrl+Z vuelve)."""
        if (g := self._guard()):
            return g
        if int(track_id) == int(guide_id):
            return _err("Elige como guía otra pista")
        if self._aligning:
            return _err("Ya se está alineando una pista: espera a que termine")
        src, guide = self._playing_path(track_id), self._playing_path(guide_id)
        if not src or not Path(src).is_file():
            return _err("La pista a alinear no tiene audio")
        if not guide or not Path(guide).is_file():
            return _err("La pista guía no tiene audio")
        opts = json.loads(payload or "{}")
        strength = max(0.0, min(100.0, float(opts.get("strength", 100)))) / 100.0
        max_ms = max(10.0, min(500.0, float(opts.get("maxShiftMs", 150))))
        try:
            d_start, g_start = self._file_start(track_id), self._file_start(guide_id)
        except ValueError as exc:
            return _err(f"No se puede alinear: {exc}")
        folder = paths.user_data_dir() / "alineadas"
        folder.mkdir(parents=True, exist_ok=True)
        stem = Path(src).stem.split("__alineada")[0]
        out = folder / f"{stem}__alineada_{datetime.now():%Y%m%d_%H%M%S_%f}.wav"
        job = {"trackId": int(track_id), "guideId": int(guide_id), "out": str(out), "previous": src}
        self._aligning = job

        from .engine_host import afo_audio

        def work():
            try:
                r = dict(afo_audio.align_voice(guide, g_start, src, d_start, str(out), strength, max_ms))
            except Exception as exc:
                r = {"ok": False, "error": str(exc)}
            self._mixer_events.put({"type": "_aligned", **job, **r})

        threading.Thread(target=work, name="afo-align", daemon=True).start()
        return _ok(**job)

    def _finish_align(self, ev: dict) -> None:
        """Hilo principal: la pista pasa al archivo alineado conservando sus clips."""
        self._aligning = None
        out = {"type": "align", "trackId": ev["trackId"], "guideId": ev["guideId"], "ok": False}
        if not ev.get("ok"):
            out["error"] = f"No se pudo alinear: {ev.get('error') or 'error desconocido'}"
        else:
            try:
                info = self._set_source(int(ev["trackId"]), ev["out"])
                out.update(ok=True, path=ev["out"], previous=ev["previous"], track=info,
                           clips=self.host.engine.clips(int(ev["trackId"])),
                           meanShiftMs=round(float(ev["mean_shift_ms"]), 1), maxShiftMs=round(float(ev["max_shift_ms"]), 1))
            except Exception as exc:
                out["error"] = f"No se pudo poner el audio alineado: {exc}"
        self.aiEvent.emit(_json(out))

    # --- Pitch Editor (AF-64): ver las notas de una voz y moverlas una a una -----------------
    @Slot(int, result=str)
    @_safe
    def pitchAnalyze(self, track_id: int) -> str:
        """Notas y tono (cada 10 ms) del audio de la pista, en otro hilo (`aiEvent` type «pitchNotes»).
        Los tiempos son del archivo; `fileStart` dice dónde cae su principio en el proyecto."""
        if (g := self._guard()):
            return g
        if self._pitching:
            return _err("El editor de tono ya está trabajando: espera a que termine")
        src = self._playing_path(track_id)
        if not src:
            return _err("La pista no tiene audio que analizar")
        try:
            start = self._file_start(track_id)
        except ValueError as exc:
            return _err(f"No se puede analizar: {exc}")
        job = {"mode": "analyze", "trackId": int(track_id), "source": src, "fileStart": start}
        self._pitching = job

        from .engine_host import afo_audio

        def work():
            try:
                r = dict(afo_audio.pitch_analyze(src))
            except Exception as exc:
                r = {"ok": False, "error": str(exc)}
            self._mixer_events.put({"type": "_pitched", **job, **r})

        threading.Thread(target=work, name="afo-pitch", daemon=True).start()
        return _ok(**job)

    @Slot(int, str, result=str)
    @_safe
    def pitchApply(self, track_id: int, payload: str) -> str:
        """Escribe una copia de `source` (la toma analizada) con cada nota movida `shift` semitonos y
        enderezada `flatten` (0–1); la pista pasa a usarla con los mismos clips (`aiEvent` type
        «pitchEdit»; Ctrl+Z vuelve). Siempre parte de la toma analizada: aplicar varias veces no
        acumula pérdidas. Sin cambios, la pista vuelve a esa toma."""
        if (g := self._guard()):
            return g
        if self._pitching:
            return _err("El editor de tono ya está trabajando: espera a que termine")
        opts = json.loads(payload or "{}")
        src = str(opts.get("source") or "")
        if not src or not Path(src).is_file():
            return _err("No se encuentra la toma analizada: vuelve a «Analizar notas»")
        notes = []
        for n in opts.get("notes") or []:
            notes.append({"start": float(n["start"]), "end": float(n["end"]), "midi": float(n["midi"]),
                          "shift": max(-24.0, min(24.0, float(n.get("shift", 0)))),
                          "flatten": max(0.0, min(1.0, float(n.get("flatten", 0))))})
        edited = sum(1 for n in notes if abs(n["shift"]) > 1e-4 or n["flatten"] > 0)
        prev = self._playing_path(track_id)         # lo que suena ahora: «Deshacer» vuelve a esto
        job = {"mode": "apply", "trackId": int(track_id), "source": src, "previous": prev, "edited": edited}
        if not edited:
            self._mixer_events.put({"type": "_pitched", **job, "ok": True, "error": "", "out": src})
            return _ok(**job)
        folder = paths.user_data_dir() / "afinadas"
        folder.mkdir(parents=True, exist_ok=True)
        stem = Path(src).stem.split("__afinada")[0]
        out = folder / f"{stem}__afinada_{datetime.now():%Y%m%d_%H%M%S_%f}.wav"
        job["out"] = str(out)
        self._pitching = job

        from .engine_host import afo_audio

        def work():
            try:
                err = afo_audio.pitch_edit(src, str(out), notes)
                r = {"ok": not err, "error": err}
            except Exception as exc:
                r = {"ok": False, "error": str(exc)}
            self._mixer_events.put({"type": "_pitched", **job, **r})

        threading.Thread(target=work, name="afo-pitch", daemon=True).start()
        return _ok(**job)

    def _finish_pitch(self, ev: dict) -> None:
        """Hilo principal: entrega las notas o pone en la pista la copia editada."""
        self._pitching = None
        tid = int(ev["trackId"])
        if ev["mode"] == "analyze":
            out = {"type": "pitchNotes", "trackId": tid, "ok": bool(ev.get("ok")), "source": ev["source"],
                   "fileStart": ev["fileStart"]}
            if not ev.get("ok"):
                out["error"] = f"No se pudo analizar: {ev.get('error') or 'error desconocido'}"
            else:
                out.update(hop=ev["hop"], seconds=ev["seconds"], curve=[round(float(v), 2) for v in ev["curve"]],
                           notes=[{k: round(float(n[k]), 3) for k in ("start", "end", "midi", "shift", "flatten")}
                                  for n in ev["notes"]])
            self.aiEvent.emit(_json(out))
            return
        out = {"type": "pitchEdit", "trackId": tid, "ok": False, "edited": ev["edited"]}
        if not ev.get("ok"):
            out["error"] = f"No se pudo editar el tono: {ev.get('error') or 'error desconocido'}"
        else:
            try:
                info = self._set_source(tid, ev["out"])
                out.update(ok=True, path=ev["out"], previous=ev["previous"], track=info,
                           clips=self.host.engine.clips(tid))
            except Exception as exc:
                out["error"] = f"No se pudo poner el audio editado: {exc}"
        self.aiEvent.emit(_json(out))

    @Slot(int, str, result=str)
    @_safe
    def trackSetSource(self, track_id: int, path: str) -> str:
        """Pone otro archivo en la pista sin tocar sus clips (rehacer con IA y su deshacer)."""
        if (g := self._guard()):
            return g
        if not Path(path).is_file():
            return _err(f"No se encuentra {Path(path).name}")
        prev = (self.host.tracks.get(int(track_id)) or {}).get("originalPath", "")
        try:
            info = self._set_source(int(track_id), path)
        except Exception as exc:
            return _err(f"No se pudo cambiar el audio de la pista: {exc}")
        return _ok(track=info, clips=self.host.engine.clips(int(track_id)), previous=prev)

    # --- G5: consolidar y congelar ------------------------------------------------------------------
    @Slot(int, result=str)
    @_safe
    def trackConsolidate(self, track_id: int) -> str:
        """Los clips de la pista (ganancia, fundidos, estiramiento) en un solo archivo, junto al suyo; los
        efectos siguen en la cadena. Devuelve lo de antes para guardarlo como toma (se puede volver)."""
        if (g := self._guard()):
            return g
        eng, tid = self.host.engine, int(track_id)
        src = self._playing_path(tid)
        if not src:
            return _err("La pista no tiene audio que consolidar")
        before = {"source": src, "clips": eng.clips(tid)}
        stem, folder = Path(src).stem, Path(src).parent
        out, n = folder / f"{stem}_consolidado.wav", 2
        while out.exists():
            out, n = folder / f"{stem}_consolidado{n}.wav", n + 1
        info = dict(eng.consolidate_track(tid, str(out)))
        info["peaks"] = [round(v, 4) for v in eng.track_peaks(tid, 600)]
        self.host.tracks[tid] = {**self.host.tracks.get(tid, {}), **info, "originalPath": str(out)}
        return _ok(source=str(out), clips=eng.clips(tid), previous=before, peaks=info["peaks"],
                   start=info["start_seconds"], length=info["length_seconds"])

    # --- G6: grupos VCA -----------------------------------------------------------------------------
    @Slot(str, result=str)
    @_safe
    def vcaAdd(self, name: str) -> str:
        """Nuevo grupo VCA: un fader que desplaza el de sus pistas (sin sumar su audio en un bus)."""
        if (g := self._guard()):
            return g
        return _ok(vca=dict(self.host.engine.add_vca(str(name))))

    @Slot(int, result=str)
    @_safe
    def vcaRemove(self, vca_id: int) -> str:
        if (g := self._guard()):
            return g
        return _ok(removed=bool(self.host.engine.remove_vca(int(vca_id))))

    @Slot(int, str, result=str)
    @_safe
    def vcaMembers(self, vca_id: int, ids_json: str) -> str:
        """Pistas del grupo (lista de ids del motor); una pista sale de su grupo anterior."""
        if (g := self._guard()):
            return g
        err = self.host.engine.set_vca_members(int(vca_id), [int(i) for i in json.loads(ids_json or "[]")])
        if err:
            return _err(err)
        return _ok(vcas=[dict(v) for v in self.host.engine.vcas()])

    @Slot(int, float, result=str)
    @_safe
    def vcaGain(self, vca_id: int, pos: float) -> str:
        """Fader del grupo (0..100, 70 = 0 dB, como el de una pista)."""
        if (g := self._guard()):
            return g
        db = fader_to_db(pos)
        self.host.engine.set_vca_gain_db(int(vca_id), db)
        return _ok(db=db)

    @Slot(result=str)
    @_safe
    def vcaList(self) -> str:
        if (g := self._guard()):
            return g
        return _ok(vcas=[dict(v) for v in self.host.engine.vcas()])

    @Slot(int, bool, result=str)
    @_safe
    def trackFreeze(self, track_id: int, on: bool) -> str:
        """Congela (suena su audio con instrumento y efectos; no gastan CPU) o descongela la pista."""
        if (g := self._guard()):
            return g
        err = self.host.engine.freeze_track(int(track_id), bool(on))
        if err:
            return _err(err)
        return _ok(frozen=bool(self.host.engine.track_frozen(int(track_id))))

    @Slot(int, str, result=str)
    @_safe
    def clipEdit(self, track_id: int, op_json: str) -> str:
        """Una edición de clip: range (mover/recortar), split, dup, remove, gain, fades, normalize, stretch o set
        (sustituir todos: deshacer y abrir proyecto). Devuelve los clips de la pista y su duración."""
        if (g := self._guard()):
            return g
        eng = self.host.engine
        try:
            op = json.loads(op_json)
            kind = op.get("op")
            cid = int(op.get("clip", 0))
            if kind == "range":
                eng.set_clip_range(cid, float(op["start"]), float(op["length"]), float(op["offset"]))
            elif kind == "split":
                eng.split_clip(cid, float(op["at"]))
            elif kind == "dup":
                eng.duplicate_clip(cid)
            elif kind == "remove":
                eng.remove_clip(cid)
            elif kind == "gain":
                eng.set_clip_gain(cid, float(op["db"]))
            elif kind == "fades":
                eng.set_clip_fades(cid, float(op["in"]), float(op["out"]))
            elif kind == "normalize":           # pico del trozo a op["target"] dBFS (−1 por defecto)
                peak = eng.clip_peak_db(cid)
                if peak <= -99:
                    return _err("El clip está en silencio: no se puede normalizar")
                eng.set_clip_gain(cid, float(op.get("target", -1.0)) - peak)
            elif kind == "stretch":             # F11: velocidad y semitonos (SoundTouch en el motor)
                eng.set_clip_stretch(cid, float(op.get("speed", 1.0)), float(op.get("semitones", 0.0)))
            elif kind == "set":
                src = op.get("source") or ""           # deshacer un «Rehacer con IA»: vuelve el archivo anterior
                if src and src != (self.host.tracks.get(int(track_id)) or {}).get("originalPath"):
                    if not Path(src).is_file():
                        return _err(f"No se encuentra {Path(src).name}")
                    self._set_source(int(track_id), src)
                eng.set_clips(int(track_id), op["clips"])
            else:
                return _err(f"Edición desconocida: {kind}")
            info = next((t for t in eng.tracks() if t["id"] == int(track_id)), {})
            extra = {}
            if kind == "set" and op.get("source"):
                extra = {"peaks": self.host.tracks[int(track_id)].get("peaks", []),
                         "source": self.host.tracks[int(track_id)].get("originalPath", "")}
            return _ok(clips=eng.clips(int(track_id)), start=info.get("start_seconds", 0.0),
                       length=info.get("length_seconds", 0.0), **extra)
        except Exception as exc:
            return _err(f"No se pudo editar el clip: {exc}")

    @Slot(str, str, result=str)
    @_safe
    def projectSave(self, doc_json: str, path: str) -> str:
        """Guarda la sesión. `path` vacío = elegir archivo; la interfaz recuerda el último."""
        if (g := self._guard()):
            return g
        if not path:
            path, _ = QFileDialog.getSaveFileName(self.parent_widget, "Guardar proyecto",
                                                  str(Path(self._project_dir()) / "Proyecto.afo"),
                                                  "Proyecto AllForOne (*.afo)")
            if not path:
                return _err("", cancelled=True)
        try:
            out = project.save(path, self._collect(doc_json))
            library.touch(str(out))
            self.autosave.clear()
            return _ok(path=str(out), name=out.stem, where=library.where(str(out)))
        except Exception as exc:
            return _err(f"No se pudo guardar el proyecto: {exc}")

    @Slot(str, result=str)
    @_safe
    def projectOpen(self, path: str) -> str:
        """Lee un proyecto; la interfaz recrea la sesión con él (ver qml/state/Project.qml)."""
        if not path:
            path, _ = QFileDialog.getOpenFileName(self.parent_widget, "Abrir proyecto", self._project_dir(),
                                                  "Proyectos (*.afo *.afoz *.als);;AllForOne (*.afo *.afoz);;Ableton Live (*.als)")
            if not path:
                return _err("", cancelled=True)
        if path.lower().endswith(".als"):
            return self._open_als(path)
        try:
            if path.lower().endswith(".afoz"):           # compartido: se abre una copia en este equipo
                path = cloud.fetch(path, self._cloud_dir())["afo"]
            doc = project.load(path)
            library.touch(path)
            return _ok(doc=doc, path=doc["file"], name=Path(path).stem, where=library.where(path))
        except Exception as exc:
            return _err(f"No se pudo abrir el proyecto: {exc}")

    # --- nube: paquetes .afoz en una carpeta sincronizada (cloud.py) ----------------------
    def _cloud_dir(self) -> Path:
        return Path(self._project_dir()) / "nube"

    @Slot(result=str)
    @_safe
    def cloudInfo(self) -> str:
        ps, s = cloud.places(), cloud.settings()
        place = s.get("place") if any(p["path"] == s.get("place") for p in ps) else (ps[0]["path"] if ps else "")
        return _ok(places=ps, place=place, who=str(s.get("who") or ""))

    @Slot(str, result=str)
    @_safe
    def cloudSet(self, data: str) -> str:
        d = json.loads(data)
        cloud.set_settings(**{k: str(d[k])[:400] for k in ("place", "who") if k in d})
        return _ok()

    @Slot(str, result=str)
    @_safe
    def cloudAddPlace(self, folder: str) -> str:
        if not folder:
            folder = QFileDialog.getExistingDirectory(self.parent_widget, "Carpeta de la nube", str(Path.home()))
            if not folder:
                return _err("", cancelled=True)
        return _ok(**cloud.add_place(folder))

    def _cloud_work(self, kind: str, fn, **extra) -> str:
        """Fuera del hilo de la interfaz: leer o escribir en la nube puede esperar a la red."""
        def work():
            try:
                self.aiEvent.emit(_ok(type=kind, **extra, **fn()))
            except Exception as exc:
                log.exception("nube")
                self.aiEvent.emit(_err(str(exc) if isinstance(exc, cloud.CloudError) else f"La nube no responde: {exc}", type=kind, **extra))
        threading.Thread(target=work, daemon=True).start()
        return _ok()

    @Slot(str, result=str)
    @_safe
    def cloudList(self, place: str) -> str:
        return self._cloud_work("cloudList", lambda: {"projects": cloud.versions(place)}, place=place)

    @Slot(str, str, str, str, str, result=str)
    @_safe
    def cloudPublish(self, doc_json: str, name: str, place: str, who: str, note: str) -> str:
        if (g := self._guard()):
            return g
        doc = self._collect(doc_json)
        return self._cloud_work("cloudPush", lambda: cloud.publish(doc, name, place, who.strip(), note.strip()))

    @Slot(str, result=str)
    @_safe
    def cloudFetch(self, path: str) -> str:
        return self._cloud_work("cloudFetched", lambda: cloud.fetch(path, self._cloud_dir()))

    @Slot(str, result=str)
    @_safe
    def cloudFolder(self, path: str) -> str:
        from PySide6.QtCore import QUrl
        from PySide6.QtGui import QDesktopServices
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(Path(path).parent)))
        return _ok()

    def _open_als(self, path: str) -> str:
        """Proyecto de Ableton Live: entra como uno nuevo sin guardar; el .als no se toca."""
        if (g := self._guard()):
            return g
        from . import ableton_in
        try:
            doc = ableton_in.load(path, self.host.effect_catalog(), paths.media_dir() / "ableton", self.host.engine.known_plugins())
        except Exception as exc:
            log.exception("abrir %s", path)
            return _err(f"No se pudo leer el proyecto de Ableton: {exc}")
        return _ok(doc=doc, path="", name=Path(path).stem, where={}, report=doc.pop("report"))

    @Slot(str, str, result=str)
    @_safe
    def exportAls(self, doc_json: str, name: str) -> str:
        """Proyecto de Ableton Live con sus audios, en la carpeta que se elija; avisa con el evento `alsDone`."""
        if (g := self._guard()):
            return g
        dest = QFileDialog.getExistingDirectory(self.parent_widget, "Dónde guardar el proyecto de Ableton", self._project_dir())
        if not dest:
            return _err("", cancelled=True)
        return self.exportAlsTo(doc_json, name, dest)

    @Slot(str, str, str, result=str)
    @_safe
    def exportAlsTo(self, doc_json: str, name: str, dest: str) -> str:
        if (g := self._guard()):
            return g
        from . import ableton_out
        from .engine_host import afo_audio, step_pattern
        doc = self._collect(doc_json)
        folder = paths.media_dir() / "ableton" / "salida"
        folder.mkdir(parents=True, exist_ok=True)
        ids = {t["uid"]: int(t.get("id", -1)) for t in doc["tracks"]}
        printed, bad = {}, []
        for uid, mode in ableton_out.plan(doc).items():
            out = folder / f"pista_{ids[uid]}.wav"
            why = self._print_track(ids[uid], out, mode == "dry")
            if why:
                bad.append(f"«{next(t['name'] for t in doc['tracks'] if t['uid'] == uid)}»: no se pudo grabar ({why})")
            else:
                printed[uid] = str(out)

        def work():
            try:
                r = ableton_out.write(doc, dest, name, printed, lambda t: [list(n) for n in afo_audio.expand_steps(**step_pattern(t))],
                                      {d["key"]: d["name"] for d in self.host.effect_catalog()})
                r["notes"] = bad + r["notes"]
                self.aiEvent.emit(_ok(type="alsDone", **r))
            except Exception as exc:
                log.exception("exportar para Ableton")
                self.aiEvent.emit(_err(f"No se pudo exportar para Ableton: {exc}", type="alsDone"))
        threading.Thread(target=work, daemon=True).start()
        return _ok()

    def _print_track(self, tid: int, out: Path, dry: bool) -> str:
        """Escribe el audio de una pista antes del fader, con sus efectos o (`dry`) sin ellos. Devuelve el error, o "" si fue bien."""
        eng = self.host.engine
        if tid not in self.host.tracks:
            return "no está en el motor"
        was = eng.track_frozen(tid)
        off = [e["id"] for e in eng.effects(tid) if e["enabled"]] if dry and not was else []
        for e in off:
            eng.set_effect_enabled(e, False)
        try:
            err = "" if was else eng.freeze_track(tid, True)
            return err or ("" if eng.export_frozen(tid, str(out)) else "no se pudo leer su audio")
        finally:
            if not was and eng.track_frozen(tid):
                eng.freeze_track(tid, False)
            for e in off:
                eng.set_effect_enabled(e, True)

    @Slot(str, str, result=str)
    @_safe
    def projectPack(self, doc_json: str, name: str) -> str:
        """Copia completa (proyecto y todos sus archivos) en la carpeta que se elija; avisa con el evento `packDone`."""
        if (g := self._guard()):
            return g
        dest = QFileDialog.getExistingDirectory(self.parent_widget, "Dónde guardar la copia completa", self._project_dir())
        if not dest:
            return _err("", cancelled=True)
        return self.projectPackTo(doc_json, name, dest)

    @Slot(str, str, str, result=str)
    @_safe
    def projectPackTo(self, doc_json: str, name: str, dest: str) -> str:
        doc = self._collect(doc_json)

        def work():
            try:
                self.aiEvent.emit(_ok(type="packDone", **project.pack(dest, name, doc)))
            except Exception as exc:
                log.exception("copia completa")
                self.aiEvent.emit(_err(f"No se pudo hacer la copia: {exc}", type="packDone"))
        threading.Thread(target=work, daemon=True).start()
        return _ok()

    @Slot(str, str, str, result=str)
    @_safe
    def projectFind(self, doc_json: str, path: str, folder: str) -> str:
        """Busca los archivos que faltan en una carpeta y devuelve el documento con los que aparecieron."""
        if not folder:
            folder = QFileDialog.getExistingDirectory(self.parent_widget, "Carpeta donde buscar los archivos", str(Path.home()))
            if not folder:
                return _err("", cancelled=True)
        doc = json.loads(doc_json)
        found = project.find_media(doc.get("missingFiles") or [], folder)
        if found:
            for t in doc.get("tracks", []):
                t.pop("lost", None)
                t.pop("rel", None)
            media = doc.get("media") or {}
            doc["media"] = {found.get(k, k): {"size": v.get("size", 0)} if k in found else v for k, v in media.items()}
            doc = project.locate(project.swap_media(doc, found), path or str(Path(folder) / "x.afo"))
        return _ok(doc=doc, found=len(found))

    # --- latencia de ida y vuelta ------------------------------------------------------
    @Slot(result=str)
    @_safe
    def latencyStart(self) -> str:
        if (g := self._guard()):
            return g
        err = self.host.engine.latency_start()
        return _err(err) if err else _ok()

    @Slot(result=str)
    @_safe
    def latencyResult(self) -> str:
        if (g := self._guard()):
            return g
        return _ok(result=self.host.engine.latency_result())

    @Slot(float, result=str)
    @_safe
    def latencyApply(self, ms: float) -> str:
        """Corrección al grabar, además de lo que dice el driver (0 = ninguna). Se recuerda con el dispositivo."""
        if (g := self._guard()):
            return g
        self.host.engine.set_record_adjust_ms(float(ms))
        return _ok(adjust=self.host.engine.record_adjust_ms())

    # --- historial único (deshacer todo) y autoguardado -------------------------------
    def _collect(self, doc_json: str) -> dict:
        eng = self.host.engine
        sources = {t["id"]: t.get("source_path", "") for t in eng.tracks()}
        sources.update({tid: info.get("originalPath") or sources.get(tid, "") for tid, info in self.host.tracks.items()})
        return project.collect(json.loads(doc_json), eng, self.host.effect_catalog(), sources, self._fx_labels, self._auto,
                               self._writer.modes if self._writer else None)

    @Slot(str, result=str)
    @_safe
    def historyReset(self, doc_json: str) -> str:
        """Proyecto nuevo, abierto o vacío: el historial empieza aquí y las copias, aparte."""
        if (g := self._guard()):
            return g
        self.history.reset(self._collect(doc_json))
        self.autosave.rotate()
        return _ok(**self.history.state())

    @Slot(str, str, str, str, result=str)
    @_safe
    def historyCapture(self, doc_json: str, label: str, file: str, name: str) -> str:
        """Apunta lo que cambió desde el último paso (nada si no cambió) y deja la copia de recuperación."""
        if (g := self._guard()):
            return g
        new = self.history.capture(self._collect(doc_json), label)
        if new:
            self.autosave.offer(self.history.cur, file, name)
        return _ok(changed=new, **self.history.state())

    @Slot(bool, result=str)
    @_safe
    def historyStep(self, back: bool) -> str:
        if (g := self._guard()):
            return g
        step = self.history.step(bool(back))
        return _ok(step=step, **self.history.state())

    @Slot(str, str, str, str, result=str)
    @_safe
    def historySettle(self, doc_json: str, remap_json: str, file: str, name: str) -> str:
        """Tras aplicar un paso: uid nuevos de las pistas que volvieron y el estado real como actual."""
        if (g := self._guard()):
            return g
        self.history.remap(json.loads(remap_json or "{}"))
        self.history.settle(self._collect(doc_json))
        self.autosave.offer(self.history.cur, file, name)
        return _ok(**self.history.state())

    @Slot(int, str, result=str)
    @_safe
    def fxApply(self, track_id: int, chain_json: str) -> str:
        """Deja la cadena como `chain` tocando lo mínimo; si cambiaron los efectos, la rehace."""
        if (g := self._guard()):
            return g
        chain = json.loads(chain_json or "[]")
        if project.update_chain(self.host.engine, self.host.effect_catalog(), int(track_id), chain):
            live = [e["id"] for e in self.host.engine.effects(int(track_id))]
            self._restored_fx[int(track_id)] = live
            return _ok(chain=self._chain(int(track_id)), warnings=[], rebuilt=False)
        r = json.loads(self.fxRestore(int(track_id), chain_json))
        return json.dumps({**r, "rebuilt": True}, ensure_ascii=False)

    @Slot(result=str)
    @_safe
    def recoveryList(self) -> str:
        return _ok(items=recovery.pending())

    @Slot(str, result=str)
    @_safe
    def recoveryDiscard(self, path: str) -> str:
        recovery.discard(path)
        return _ok(items=recovery.pending())

    @Slot(str, result=str)
    @_safe
    def recoveryOpen(self, path: str) -> str:
        """Lee una copia; la interfaz la carga como el proyecto que era, con cambios sin guardar."""
        doc = project.load(path)
        r = doc.get("recovery") or {}
        src = str(r.get("file") or "")
        return _ok(doc=doc, file=src, name=r.get("name") or "", where=library.where(src) if src else {})

    @Slot(str, str, str, result=str)
    @_safe
    def recoverySave(self, doc_json: str, file: str, name: str) -> str:
        """Escribe ya la copia de la sesión (recién recuperada: antes de retirar la copia vieja)."""
        if (g := self._guard()):
            return g
        self.autosave.offer(self._collect(doc_json), file, name)
        self.autosave.flush()
        return _ok(path=str(self.autosave.path))

    # --- biblioteca (Artista → Lanzamiento → Canción) ---------------------------------
    @Slot(result=str)
    @_safe
    def libraryTree(self) -> str:
        return _ok(tree=library.tree(), root=str(library.root()))

    @Slot(str, str, str, str, result=str)
    @_safe
    def libraryCreate(self, kind: str, parent_path: str, name: str, extra_json: str) -> str:
        try:
            return _ok(item=library.create(kind, parent_path, name, json.loads(extra_json or "{}")))
        except ValueError as exc:
            return _err(str(exc))

    @Slot(str, str, result=str)
    @_safe
    def libraryRename(self, path: str, name: str) -> str:
        try:
            return _ok(item=library.rename(path, name))
        except ValueError as exc:
            return _err(str(exc))

    @Slot(str, result=str)
    @_safe
    def libraryRemove(self, path: str) -> str:
        try:
            return _ok(**library.remove(path))
        except ValueError as exc:
            return _err(str(exc))

    @Slot(result=str)
    @_safe
    def libraryRecent(self) -> str:
        return _ok(recent=library.recent())

    @Slot(str, str, result=str)
    @_safe
    def addAudioPath(self, path: str, name: str) -> str:
        """Pista de audio desde una ruta conocida (al abrir un proyecto), sin diálogo."""
        if (g := self._guard()):
            return g
        try:
            return _ok(track=self.host.add_audio(path, name))
        except Exception as exc:
            return _err(f"No se pudo cargar {Path(path).name}: {exc}")

    @Slot(int, str, float, result=str)
    @_safe
    def setTrackAudio(self, track_id: int, path: str, start: float) -> str:
        """Pone una toma guardada en una pista de voz."""
        if (g := self._guard()):
            return g
        try:
            info = dict(self.host.engine.set_track_audio(track_id, path, start))
            info["peaks"] = [round(v, 4) for v in self.host.engine.track_peaks(track_id, 600)]
            self.host.tracks[track_id] = {**info, "originalPath": path, "note": ""}
            return _ok(track=info)
        except Exception as exc:
            return _err(f"No se pudo cargar la toma {Path(path).name}: {exc}")

    # --- pistas -------------------------------------------------------------------
    @Slot(result=str)
    @_safe
    def importAudio(self) -> str:
        if (g := self._guard()):
            return g
        files, _ = QFileDialog.getOpenFileNames(self.parent_widget, "Importar audio", str(Path.home()), AUDIO_FILTER)
        if not files:
            return json.dumps({"ok": False, "cancelled": True})
        return self.import_paths(files)

    @Slot(str, result=str)
    @_safe
    def importPaths(self, payload: str) -> str:
        """Importa a Pistas archivos soltados desde el Explorador."""
        if (g := self._guard()):
            return g
        files = audio_files(json.loads(payload))
        if not files:
            return _err("Ningún archivo de audio compatible (WAV, AIFF, FLAC, OGG, MP3).")
        return self.import_paths(files)

    def import_paths(self, files: list[str]) -> str:
        """Importa en varios pasos para no congelar la ventana.

        Lo que el motor lee directamente entra al momento. Lo que no (p. ej. WAV en coma
        flotante de 64 bits, de cientos de MB) se convierte en un hilo aparte y la pista se
        crea al volver al hilo principal. Cada archivo avisa por `mixerEvent`.
        """
        added, errors, pending = [], [], []
        for f in files:
            try:
                added.append(self.host.add_audio(f, convert=False))
            except Exception as exc:
                pending.append((f, str(exc)))
        for f, _why in pending:
            self._to_convert.append(f)
        self._pump_convert()
        if not added and not pending:
            return _err("; ".join(errors) or "Ningún archivo importado")
        return _ok(tracks=added, errors=errors, converting=[Path(f).name for f, _ in pending])

    # --- conversión de formatos que el motor no lee (en segundo plano) -----------------
    def _pump_convert(self) -> None:
        if self._converting or not self._to_convert:
            return
        src = self._converting = self._to_convert.pop(0)
        self._mixer_events.put({"type": "import", "phase": "convert", "name": Path(src).name,
                                "left": len(self._to_convert),
                                "desc": f"Convirtiendo {Path(src).name} para el motor…"})

        def work():
            try:
                readable, note = audio_import.to_engine_wav(src)
                self._mixer_events.put({"type": "_converted", "src": src, "use": str(readable), "note": note})
            except Exception as exc:
                self._mixer_events.put({"type": "_converted", "src": src, "error": str(exc)})

        threading.Thread(target=work, name="afo-convert", daemon=True).start()

    def _finish_import(self, ev: dict) -> None:
        """Hilo principal: ya hay un archivo legible, se crea la pista."""
        self._converting = None
        src = ev["src"]
        if ev.get("error"):
            self._mixer_events.put({"type": "import", "phase": "error", "name": Path(src).name,
                                    "error": f"{Path(src).name}: {ev['error']}"})
        else:
            try:
                info = self.host.add_prepared(src, ev["use"], ev.get("note", ""))
                self._mixer_events.put({"type": "import", "phase": "track", "track": _clean(info)})
            except Exception as exc:
                self._mixer_events.put({"type": "import", "phase": "error", "name": Path(src).name,
                                        "error": f"{Path(src).name}: {exc}"})
        self._pump_convert()

    # --- Instrumento y Batería: sintetizador del motor (clip MIDI + plugin) --------------
    @Slot(str, int, result=str)
    @_safe
    def synthCreate(self, name: str, mode: int) -> str:
        """Pista nueva con el sintetizador del motor (mode 0 = instrumento, 1 = batería)."""
        if (g := self._guard()):
            return g
        return _ok(track=self.host.add_synth(name, int(mode)))

    @Slot(int, str, result=str)
    @_safe
    def synthUpdate(self, track_id: int, payload: str) -> str:
        """Parámetros y patrón de la pista: {type, cfg, clips, roll | pat, sus}. Inmediato (sin renderizar)."""
        if (g := self._guard()):
            return g
        try:
            data = json.loads(payload)
            cfg = data.get("cfg") or {}
            if data.get("type") == "inst":      # instrumento VST3 elegido para la pista (o el del motor)
                want = cfg.get("plugin") or ""
                if self.host.engine.track_instrument(int(track_id)) != want:
                    self.host.engine.set_track_instrument(int(track_id), want, cfg.get("pluginState") or "")
            length = self.host.update_synth(int(track_id), data)
            missing = self.host.drum_samples(int(track_id), data) if data.get("type") == "drum" else []
            if missing:
                return _ok(length=length, warning=f"No se encuentra {Path(missing[0]).name}: ese pad vuelve al sonido sintetizado")
            return _ok(length=length)
        except Exception as exc:
            return _err(f"Sintetizador: {exc}")

    # --- IA local: instrumentales con ACE-Step (ai_music.py) ------------------------
    @Slot(result=str)
    @_safe
    def aiStatus(self) -> str:
        """Motor, modelos instalados, tarjeta gráfica y generaciones guardadas."""
        from .ai_music import list_generations
        return _ok(**self.ai.status(), generations=list_generations())

    @Slot(result=str)
    @_safe
    def hardwareStatus(self) -> str:
        """Equipo detectado (gráfica, RAM, hilos) y perfil de IA en uso (hardware.py)."""
        from . import hardware
        return _ok(**hardware.status())

    @Slot(str, result=str)
    @_safe
    def hardwareSetProfile(self, name: str) -> str:
        """Fija el perfil («auto», «alto», «medio», «bajo», «cpu»); se guarda en equipo.json."""
        from . import hardware
        if self.ai.generating or self.lab.busy or self.stems.busy:
            return _err("Espera a que termine el trabajo de IA para cambiar el perfil")
        hardware.set_override(name)
        return _ok(**hardware.status())

    @Slot(str, result=str)
    @_safe
    def aiDownload(self, pack: str) -> str:
        """Descarga (o reanuda) los modelos de un paquete; el avance llega por `aiEvent`."""
        try:
            self.ai.download(pack)
        except Exception as exc:
            return _err(str(exc))
        return _ok(started=True)

    @Slot(result=str)
    @_safe
    def aiCancelDownload(self) -> str:
        self.ai.cancel_download()
        return _ok()

    @Slot(str, result=str)
    @_safe
    def aiGenerate(self, payload: str) -> str:
        """Genera una instrumental en otro proceso; el WAV llega por `aiEvent` y se carga con addAudioPath."""
        if self.lab.busy:
            return _err("El laboratorio está generando: espera a que termine.")
        try:
            return _ok(**self.ai.generate(json.loads(payload or "{}")))
        except Exception as exc:
            return _err(str(exc))

    @Slot(str, result=str)
    @_safe
    def aiPart(self, payload: str) -> str:
        """Genera una parte (guitarra, piano…) acorde al proyecto: renderiza lo que suena ahora a un
        WAV y ACE-Step (modelo base, tarea «lego») escribe la parte nueva encima, con tempo y tono."""
        from .ai_music import output_dir
        opts = json.loads(payload or "{}")
        if self.ai.generating:
            return _err("Ya se está generando una pista.")
        if self.lab.busy:
            return _err("El laboratorio está generando: espera a que termine.")
        eng = self.host.engine
        if eng is None:
            return _err("Motor de audio no disponible")
        if not [t for t in self.host.tracks if t != 0]:
            return _err("El proyecto está vacío: la parte se genera sobre lo que ya suena.")
        src = output_dir() / ".contexto_parte.wav"
        src.parent.mkdir(parents=True, exist_ok=True)
        mute = int(opts.pop("exclude", 0) or 0)     # al regenerar no se escucha a sí misma
        if mute in self.host.tracks and len([t for t in self.host.tracks if t != 0]) > 1:
            eng.set_track_mute(mute, True)
        else:
            mute = 0
        try:
            heard = eng.render_to_wav(str(src))
        finally:
            if mute:
                eng.set_track_mute(mute, False)
        if not heard:
            return _err("No se pudo escuchar el proyecto (render)")
        import soundfile as sf
        from .ai_music import max_seconds
        secs = sf.info(str(src)).duration
        rng = opts.get("range")                     # H2: solo un tramo (una sección o el bucle), en segundos
        if rng:
            a, b = max(0.0, float(rng[0])), min(secs, float(rng[1]))
            if b - a < 2.0:
                return _err("En ese tramo no suena nada todavía: la parte se genera sobre lo que ya suena")
            if b - a > max_seconds():
                return _err(f"El tramo dura {b - a:.0f} s y tu equipo genera hasta {max_seconds():.0f} s: elige uno más corto")
            # La IA oye unos compases antes y lo que sigue (hasta 24 s si la canción los tiene): con poco contexto
            # se va de tono. Dura segundos enteros (así los pide el motor); del resultado se guarda desde `a`.
            import math
            import numpy as np
            bar = 240.0 / float(opts.get("bpm") or 120.0)
            top = max_seconds()
            want = min(top, max(24.0, b - a), max(b - a, secs))
            back = min(a, max(min(8.0, want - (b - a)), a + want - secs))
            lead = math.floor(back / bar + 1e-6) * bar if math.ceil(b - a + back) <= top else 0.0
            x, sr = sf.read(str(src), start=int(round((a - lead) * sf.info(str(src)).samplerate)), dtype="float32", always_2d=True)
            n = int(min(top, max(10, math.ceil(want), math.ceil(lead + b - a)))) * sr
            x = x[:n] if len(x) >= n else np.concatenate([x, np.zeros((n - len(x), x.shape[1]), np.float32)])
            sf.write(str(src), x, sr, subtype="PCM_16")
            opts["range"], opts["lead"], secs = [a, b], lead, n / sr
        opts["duration"] = min(240.0, max(5.0, secs))
        try:
            return _ok(**self.ai.generate_part(opts, src), seconds=round(secs, 1))
        except Exception as exc:
            return _err(str(exc))

    # --- PRO-01: productor (ai_producer.py): entiende el pedido, mide la base y decide el arreglo ---
    @Slot(str, str, result=str)
    @_safe
    def producerPlan(self, text: str, style: str) -> str:
        from . import ai_producer
        return _ok(**ai_producer.plan(text, style), parts={r[0]: r[1] for r in ai_producer.INSTRUMENTS})

    @Slot(str, float, str, result=str)
    @_safe
    def producerPrepare(self, path: str, bpm: float, key: str) -> str:
        """Mide la instrumental y guarda la copia alineada; llega por `aiEvent` (type «producer», phase «prepared»)."""
        if not Path(path).is_file():
            return _err("No se encuentra la instrumental")

        def work():
            from . import ai_producer
            try:
                r = ai_producer.prepare(path, str(Path(path).with_name(Path(path).stem + "_alineada.wav")), float(bpm), key)
                out = {"type": "producer", "phase": "prepared", "ok": True, **r}
            except Exception as exc:
                log.exception("Productor: medir la instrumental")
                out = {"type": "producer", "phase": "prepared", "ok": False, "error": str(exc)}
            self._mixer_events.put(out)
        threading.Thread(target=work, name="afo-productor", daemon=True).start()
        return _ok(started=True)

    @Slot(str, result=str)
    @_safe
    def producerArrange(self, payload: str) -> str:
        """{stems: [{label, path}], sections, seconds} → tramos en que suena cada pista (phase «arranged»)."""
        d = json.loads(payload or "{}")

        def work():
            from . import ai_producer
            try:
                out = {"type": "producer", "phase": "arranged", "ok": True,
                       **ai_producer.arrange(d["stems"], d["sections"], float(d["seconds"]))}
            except Exception as exc:
                log.exception("Productor: arreglo")
                out = {"type": "producer", "phase": "arranged", "ok": False, "error": str(exc)}
            self._mixer_events.put(out)
        threading.Thread(target=work, name="afo-productor", daemon=True).start()
        return _ok(started=True)

    @Slot(float, float, float, float, result=str)
    @_safe
    def producerChops(self, start: float, length: float, offset: float, bpm: float) -> str:
        from . import ai_producer
        return _ok(clips=ai_producer.chops(start, length, offset, bpm))

    @Slot(result=str)
    @_safe
    def aiCancel(self) -> str:
        self.ai.cancel()
        return _ok()

    # --- IA local: separador de stems con Demucs (stems.py) ------------------------------
    @Slot(result=str)
    @_safe
    def stemsStatus(self) -> str:
        return _ok(**self.stems.status())

    @Slot(result=str)
    @_safe
    def stemsDownload(self) -> str:
        """Descarga (o reanuda) el modelo de Demucs (55 MB); el avance llega por `aiEvent`."""
        self.stems.download()
        return _ok(started=True)

    @Slot(int, bool, result=str)
    @_safe
    def stemsSplit(self, track_id: int, drums: bool) -> str:
        """Separa el audio de una pista en Batería, Bajo, Voz, Guitarra, Piano y Otros (y la batería
        en Bombo, Caja / Clap y Platos si `drums`). Las pistas llegan por `aiEvent` (type "stems")."""
        t = self.host.tracks.get(track_id)
        if not t:
            return _err("Elige una pista de audio")
        if self.lab.busy:
            return _err("El laboratorio está generando: espera a que termine.")
        try:
            return _ok(**self.stems.split(t.get("source_path") or "", t.get("name") or "Pista", track_id, drums))
        except Exception as exc:
            return _err(str(exc))

    @Slot(result=str)
    @_safe
    def stemsCancel(self) -> str:
        self.stems.cancel()
        return _ok()

    # --- Instrumental Lab (lab.py, docs/INSTRUMENTAL_LAB.md) -----------------------------
    # El estado completo llega también por `aiEvent` (type "labState"); el avance, con type "labJob".
    def _lab(self, fn, *args) -> str:
        try:
            r = fn(*args)
        except Exception as exc:
            return _err(str(exc))
        return _ok(state=self.lab.public(), **(r if isinstance(r, dict) and "families" not in r else {}))

    @Slot(result=str)
    @_safe
    def labStatus(self) -> str:
        return _ok(**self.lab.status(), state=self.lab.public())

    @Slot(result=str)
    @_safe
    def labSessions(self) -> str:
        return _ok(sessions=self.lab.sessions(), favorites=self.lab.favorites())

    @Slot(str, result=str)
    @_safe
    def labNew(self, payload: str) -> str:
        """Sesión nueva: {prompt, style, bpm, key, beats, bars, variants, families, name}."""
        return self._lab(self.lab.new, json.loads(payload or "{}"))

    @Slot(str, result=str)
    @_safe
    def labOpen(self, folder: str) -> str:
        return self._lab(self.lab.open, folder)

    @Slot(result=str)
    @_safe
    def labGuideText(self) -> str:
        """Guía compuesta por ACE-Step con el contexto; Demucs la separa en las V1."""
        return self._lab(self.lab.guide_text)

    @Slot(result=str)
    @_safe
    def labGuideProject(self) -> str:
        """Guía = lo que suena ahora en el proyecto (render); Demucs la separa en las V1."""
        eng = self.host.engine
        if eng is None:
            return _err("Motor de audio no disponible")
        if self.lab.folder is None:
            return _err("Abre o crea una sesión del laboratorio")
        if not [t for t in self.host.tracks if t != 0]:
            return _err("El proyecto está vacío")
        src = self.lab.folder / "proyecto.wav"
        if not eng.render_to_wav(str(src)):
            return _err("No se pudo escuchar el proyecto (render)")
        return self._lab(self.lab.guide_audio, str(src))

    @Slot(str, result=str)
    @_safe
    def labGuideFile(self, path: str) -> str:
        return self._lab(self.lab.guide_audio, path)

    @Slot(str, int, result=str)
    @_safe
    def labGenerate(self, family: str, n: int) -> str:
        """`n` variantes nuevas de una familia (0 = hasta completar las del contexto)."""
        return self._lab(self.lab.generate, family, n)

    @Slot(str, result=str)
    @_safe
    def labRegenerate(self, family: str) -> str:
        return self._lab(self.lab.regenerate, family)

    @Slot(str, str, float, result=str)
    @_safe
    def labSimilar(self, family: str, vid: str, strength: float) -> str:
        return self._lab(self.lab.similar, family, vid, strength)

    @Slot(str, str, str, bool, result=str)
    @_safe
    def labSet(self, family: str, vid: str, field: str, value: bool) -> str:
        """Elegir, bloquear o marcar como favorita una variante (field: chosen, locked, favorite)."""
        return self._lab(self.lab.set_flag, family, vid, field, value)

    @Slot(str, bool, result=str)
    @_safe
    def labReference(self, family: str, value: bool) -> str:
        return self._lab(self.lab.set_reference, family, value)

    @Slot(str, result=str)
    @_safe
    def labAddFamily(self, family: str) -> str:
        return self._lab(self.lab.add_family, family)

    @Slot(str, str, result=str)
    @_safe
    def labRemove(self, family: str, vid: str) -> str:
        return self._lab(self.lab.remove, family, vid)

    # Preescucha con pistas reales (C9): una pista «Lab (borrador)» por familia con su variante elegida,
    # desde el compás 1. Cambiar de variante cambia el audio de la misma pista (no se crea otra).
    def _drafts(self) -> dict[str, dict]:
        folder = str(self.lab.folder or "")
        live = {f: d for f, d in self._lab_tracks.items() if d["tid"] in self.host.tracks and d["folder"] == folder}
        stale = [d["tid"] for f, d in self._lab_tracks.items() if f not in live and d["tid"] in self.host.tracks]
        self._lab_tracks = live
        return {"live": live, "stale": stale}

    @Slot(result=str)
    @_safe
    def labPreview(self) -> str:
        """Crea o actualiza las pistas borrador. Devuelve qué pistas se crearon (la interfaz las añade),
        cuáles cambiaron de audio y cuáles sobran (`stale`: de otra sesión o de una familia vacía)."""
        if (g := self._guard()):
            return g
        d = self._drafts()
        live, out = d["live"], []
        want = {c["family"]: c for c in self.lab.chosen()}
        stale = d["stale"] + [x["tid"] for f, x in live.items() if f not in want]
        for f in [f for f in live if f not in want]:
            self._lab_tracks.pop(f)
        try:
            for fam, c in want.items():
                cur = self._lab_tracks.get(fam)
                if cur and cur["vid"] == c["id"]:
                    out.append({"family": fam, "id": cur["tid"], "vid": c["id"], "change": "same"})
                    continue
                if cur:
                    info = dict(self.host.engine.set_track_audio(cur["tid"], c["path"], 0.0))
                    info["peaks"] = [round(v, 4) for v in self.host.engine.track_peaks(cur["tid"], 600)]
                    self.host.tracks[cur["tid"]] = {**info, "originalPath": c["path"], "note": ""}
                    cur["vid"] = c["id"]
                    out.append({"family": fam, "id": cur["tid"], "vid": c["id"], "change": "audio", "track": info})
                else:
                    info = self.host.add_audio(c["path"], f"{fam} · Lab (borrador)")
                    self._lab_tracks[fam] = {"tid": info["id"], "vid": c["id"], "folder": str(self.lab.folder)}
                    out.append({"family": fam, "id": info["id"], "vid": c["id"], "change": "new", "track": info})
        except Exception as exc:
            return _err(f"No se pudo preparar la preescucha: {exc}")
        return _ok(tracks=out, stale=stale, bpm=(self.lab.state or {}).get("context", {}).get("bpm"))

    @Slot(result=str)
    @_safe
    def labSend(self) -> str:
        """Las pistas borrador pasan al proyecto: su audio se copia a `enviadas/` (así no depende de
        regenerar o tirar variantes) y dejan de ser borrador. La interfaz les quita la marca."""
        if (g := self._guard()):
            return g
        live, out = self._drafts()["live"], []
        try:
            for fam, d in live.items():
                path = str(self.lab.send_copy(fam, d["vid"]))
                info = dict(self.host.engine.set_track_audio(d["tid"], path, 0.0))
                info["peaks"] = [round(v, 4) for v in self.host.engine.track_peaks(d["tid"], 600)]
                self.host.tracks[d["tid"]] = {**info, "originalPath": path, "note": ""}
                out.append({"family": fam, "id": d["tid"], "track": info, "name": f"{fam} (Lab)"})
        except Exception as exc:
            return _err(f"No se pudo enviar al proyecto: {exc}")
        self._lab_tracks = {}
        return _ok(tracks=out)

    @Slot(result=str)
    @_safe
    def labDiscard(self) -> str:
        """Ids de las pistas borrador para que la interfaz las quite (con su canal)."""
        d = self._drafts()
        ids = [x["tid"] for x in d["live"].values()] + d["stale"]
        self._lab_tracks = {}
        return _ok(ids=ids)

    @Slot(result=str)
    @_safe
    def labHitLanes(self) -> str:
        """Rutas de los golpes sueltos por carril de la Batería (para el sampler de los pads)."""
        lanes = self.lab.hit_lanes()
        if not any(lanes):
            return _err("Primero corta los golpes sueltos de la batería elegida en el laboratorio")
        return _ok(lanes=lanes)

    @Slot(str, result=str)
    @_safe
    def labOneShots(self, family: str) -> str:
        """Golpes sueltos de la batería elegida (WAV en `golpes/` de la sesión)."""
        return self._lab(self.lab.one_shots, family or "Batería")

    @Slot(result=str)
    @_safe
    def labCancel(self) -> str:
        self.lab.cancel()
        return _ok()

    # --- IA local: composición MIDI con MIDI-LLM (midi_ai.py) --------------------------
    @property
    def midi(self):
        if self._midi is None:
            from .midi_ai import MidiAi
            self._midi = MidiAi(self._mixer_events.put)
        return self._midi

    def _midi_busy(self) -> bool:
        return self._midi is not None and self._midi.generating

    def _midi_shutdown(self) -> None:
        if self._midi is not None:
            self._midi.shutdown()           # cierra llama-server

    @Slot(result=str)
    @_safe
    def midiStatus(self) -> str:
        """Motor llama-server, modelo MIDI y composiciones guardadas."""
        return _ok(**self.midi.status())

    @Slot(result=str)
    @_safe
    def midiDownload(self) -> str:
        try:
            self.midi.download()
        except Exception as exc:
            return _err(str(exc))
        return _ok(started=True)

    @Slot(result=str)
    @_safe
    def midiCancelDownload(self) -> str:
        self.midi.cancel_download()
        return _ok()

    @Slot(str, result=str)
    @_safe
    def midiGenerate(self, payload: str) -> str:
        """Compone en otro proceso; las pistas (notas por instrumento) llegan por `aiEvent` (aiMidi)."""
        if self.ai.generating or self.lab.busy or self.stems.busy:     # una sola carga en la gráfica
            return _err("Otro trabajo de IA está en marcha: espera a que termine.")
        try:
            return _ok(**self.midi.generate(json.loads(payload or "{}")))
        except Exception as exc:
            return _err(str(exc))

    @Slot(result=str)
    @_safe
    def midiCancel(self) -> str:
        self.midi.cancel()
        return _ok()

    @Slot(str, float, result=str)
    @_safe
    def midiOpen(self, path: str, bpm: float) -> str:
        """Lee un .mid (una composición guardada o, con ruta vacía, uno que elige el usuario) y lo
        devuelve como pistas de Instrumento y Batería."""
        from .midi_ai import read_mid, split_tracks
        if not path:
            path, _ = QFileDialog.getOpenFileName(self.parent_widget, "Importar MIDI", str(Path.home()),
                                                  "MIDI (*.mid *.midi)")
            if not path:
                return _err("", cancelled=True)
        try:
            notes = read_mid(Path(path[8:] if path.startswith("file:///") else path))
        except Exception as exc:
            return _err(f"No se pudo leer el MIDI: {exc}")
        if not notes:
            return _err("El archivo MIDI no tiene notas.")
        return _ok(tracks=split_tracks(notes, bpm, "MIDI"), notes=len(notes), path=str(path), title=Path(path[8:] if path.startswith("file:///") else path).stem)

    # --- plugins VST3 externos ------------------------------------------------------
    @Slot(result=str)
    @_safe
    def pluginScan(self) -> str:
        """Busca VST3 en las carpetas estándar de Windows en otro proceso (un plugin que se cuelga no
        cierra AllForOne). Responde enseguida; el avance llega por `pluginScanEvent`."""
        if (g := self._guard()):
            return g
        if self._scanner is None:
            from .plugin_scan import PluginScanner, list_file
            self._scanner = PluginScanner(list_file(paths.user_data_dir() / "motor"), self)
            self._scanner.event.connect(self._scan_event)
        if not self._scanner.start():
            return _err("Ya se están buscando plugins.")
        return _ok(started=True)

    def _scan_event(self, ev: dict) -> None:
        if ev.get("phase") == "done":
            try:
                self.host.engine.reload_plugins()
                ev["plugins"] = self.host.engine.known_plugins()
            except Exception as exc:
                ev.update(ok=False, error=f"No se pudo leer la lista de plugins: {exc}", plugins=[])
        self.pluginScanEvent.emit(json.dumps(_clean(ev), ensure_ascii=False))

    @Slot(result=str)
    @_safe
    def pluginList(self) -> str:
        if (g := self._guard()):
            return g
        try:
            return _ok(plugins=self.host.engine.known_plugins())
        except Exception as exc:
            return _err(f"No se pudo leer la lista de plugins: {exc}")

    @Slot(int, str, int, result=str)
    @_safe
    def fxAddPlugin(self, track_id: int, plugin_id: str, index: int) -> str:
        if (g := self._guard()):
            return g
        try:
            e = self.host.engine.add_plugin_effect(int(track_id), plugin_id, int(index), "")
            self._fx_labels[e["id"]] = e["name"]
            return _ok(effect=e, chain=self._chain(track_id))
        except Exception as exc:
            return _err(f"No se pudo cargar el plugin: {exc}")

    @Slot(int, result=str)
    @_safe
    def fxPluginEditor(self, effect_id: int) -> str:
        if (g := self._guard()):
            return g
        try:
            return _ok(shown=self.host.engine.show_effect_editor(int(effect_id)))
        except Exception as exc:
            return _err(f"No se pudo abrir el plugin: {exc}")

    @Slot(int, result=str)
    @_safe
    def instPluginEditor(self, track_id: int) -> str:
        if (g := self._guard()):
            return g
        try:
            return _ok(shown=self.host.engine.show_instrument_editor(int(track_id)))
        except Exception as exc:
            return _err(f"No se pudo abrir el instrumento: {exc}")

    @Slot(str, result=str)
    @_safe
    def synthAudition(self, payload: str) -> str:
        """Escuchar una nota ({type, cfg, note, seconds}) o un golpe ({type: drum, cfg, lane}) al pulsar."""
        if (g := self._guard()):
            return g
        if not self.host.engine.device_info().get("open"):
            return _err("No hay dispositivo de salida de audio abierto.")
        return _ok(playing=self.host.audition(json.loads(payload)))

    @Slot(result=str)
    @_safe
    def pickSamplerFile(self) -> str:
        """Sampler del Instrumento: elegir el sonido que tocará la pista (hasta 30 s; se lee en mono)."""
        f, _ = QFileDialog.getOpenFileName(self.parent_widget, "Sonido para el Sampler", str(Path.home()), AUDIO_FILTER)
        if not f:
            return json.dumps({"ok": False, "cancelled": True})
        return _ok(path=f, name=Path(f).name)

    @Slot(int, result=str)
    @_safe
    def pickPadSample(self, lane: int) -> str:
        """Drum Rack: elegir el golpe grabado de un pad (hasta 10 s; se lee en mono)."""
        f, _ = QFileDialog.getOpenFileName(self.parent_widget, f"Golpe para el pad {lane + 1}", str(Path.home()), AUDIO_FILTER)
        if not f:
            return json.dumps({"ok": False, "cancelled": True})
        return _ok(path=f, name=Path(f).name)

    @Slot(result=str)
    @_safe
    def addTestTone(self) -> str:
        if (g := self._guard()):
            return g
        try:
            return _ok(track=self.host.add_test_tone())
        except Exception as exc:
            return _err(f"Tono de prueba: {exc}")

    @Slot(int, result=str)
    @_safe
    def removeTrack(self, track_id: int) -> str:
        if (g := self._guard()):
            return g
        if self._writer:
            self._writer.forget_track(int(track_id))
        for e in self._auto.pop(int(track_id), []):      # la mezcla automática ya no tiene nada ahí (A/B, Ctrl+Z)
            self._fx_labels.pop(e, None)
        return _ok(removed=self.host.remove(int(track_id)))

    # --- exportación ------------------------------------------------------------------
    @Slot(result=str)
    @_safe
    def exportMix(self) -> str:
        if (g := self._guard()):
            return g
        if self.host.engine.length_seconds() <= 0:
            return _err("No hay audio en el motor para exportar (importa audio o añade el tono de prueba).")
        return self._export_dialog("Exportar mezcla", None)

    @Slot(float, float, result=str)
    @_safe
    def exportSpan(self, start: float, end: float) -> str:
        """Exporta solo un tramo (el bucle), en segundos."""
        if (g := self._guard()):
            return g
        if end - start < 0.05:
            return _err("Marca antes un tramo en la regla")
        return self._export_dialog("Exportar el tramo del bucle", (start, end))

    @Slot(str, str, result=str)
    @_safe
    def exportMaster(self, folder: str, name: str) -> str:
        """El master que suena, como WAV en una carpeta. Sin carpeta la pregunta; sin nombre solo la devuelve."""
        if (g := self._guard()):
            return g
        if self.host.engine.length_seconds() <= 0:
            return _err("No hay audio en el motor para exportar")
        if not folder:
            folder = QFileDialog.getExistingDirectory(self.parent_widget, "Carpeta para los masters", str(Path.home()))
            if not folder:
                return json.dumps({"ok": False, "cancelled": True})
        if not name:
            return _ok(folder=folder)
        safe = "".join(c for c in name if c not in '<>:"/|?*' and c != chr(92)).strip(" .") or "Master"
        out, n = Path(folder) / f"{safe}.wav", 2
        while out.exists():
            out, n = Path(folder) / f"{safe} {n}.wav", n + 1
        return self.export_to(str(out))

    def _export_dialog(self, title: str, span) -> str:
        from . import exporter
        default = Path.home() / f"AllForOne_mezcla_{datetime.now():%Y%m%d_%H%M%S}.wav"
        path, chosen = QFileDialog.getSaveFileName(self.parent_widget, title, str(default), ";;".join(exporter.FORMATS))
        if not path:
            return json.dumps({"ok": False, "cancelled": True})
        return self.export_to(path, chosen, span)

    def export_to(self, path: str, chosen: str = "", span=None) -> str:
        from . import exporter
        from ._native import afo_audio
        path, fmt = exporter.pick(path, chosen)
        plain = fmt == exporter.FORMATS[exporter.DEFAULT] and not span
        raw = path if plain else str(Path(path).with_name(Path(path).name + ".afo-mezcla.wav"))
        if not self.host.engine.render_to_wav(raw):
            return _err("No se exportó nada: no hay pistas audibles en el motor (revisa mute/solo).")
        if plain:
            return _ok(path=path, measure=afo_audio.measure_file(path))
        try:
            measure = afo_audio.measure_file(raw)
            exporter.convert(raw, path, fmt, span)
        except (ValueError, RuntimeError, OSError) as exc:
            return _err(f"No se pudo escribir el archivo: {exc}")
        finally:
            Path(raw).unlink(missing_ok=True)
        return _ok(path=path, measure=measure)

    # --- mezcla automática (paneles Mezcla automática, Afinador, Master automático, Antes/Después) ---------------
    @Slot(str, str, result=str)
    @_safe
    def mixer(self, cmd: str, payload: str) -> str:
        try:
            data = json.loads(payload or "{}")
            fn = getattr(self, "_mx_" + cmd, None)
            if fn is None:
                return _err(f"Comando del mezclador desconocido: {cmd}")
            return _json(fn(data))
        except Exception as exc:
            log.exception("mixer %s", cmd)
            return _err(f"{type(exc).__name__}: {exc}")

    def _mx_info(self, d):
        return self.mixsvc.info()

    def _mx_describe(self, d):
        return {"ok": True, "stems": self.mixsvc.describe_paths(audio_files(d.get("paths", [])))}

    def _mx_add(self, d):
        files, _ = QFileDialog.getOpenFileNames(self.parent_widget, "Stems para la mezcla automática", str(Path.home()), AUDIO_FILTER)
        if not files:
            return {"ok": False, "cancelled": True}
        return {"ok": True, "stems": self.mixsvc.describe_paths(files)}

    def _mx_ref(self, d):
        f, _ = QFileDialog.getOpenFileName(self.parent_widget, "Canción de referencia para el mastering", str(Path.home()), AUDIO_FILTER)
        if not f:
            return {"ok": False, "cancelled": True}
        return {"ok": True, "reference": {"path": f, "name": Path(f).stem}}

    def _mx_fromtracks(self, d):
        if not self.host.ok:
            return {"ok": False, "error": self.host.error}
        files = [t["source_path"] for t in self.host.engine.tracks() if t["source_path"]]
        if not files:
            return {"ok": False, "error": "No hay pistas de audio en el motor. Importa audio en Pistas o arrastra archivos aquí."}
        return {"ok": True, "stems": self.mixsvc.describe_paths(files)}

    def _mx_current_sources(self, d):
        """Las fichas de mezcla describen pistas; el motor decide qué toma suena.

        Cambiar una toma no debe analizar ni mezclar el archivo anterior. Nunca deduplicar
        por ruta: dos pistas con el mismo WAV pueden tener roles y efectos distintos.
        """
        stems, seen = [], set()
        for item in d.get("stems", []):
            tid = int(item.get("trackId", -1))
            if tid < 0 or item.get("synth"):            # sin pista, o instrumento: su audio lo escribe el motor
                stems.append(item)
                continue
            if tid in seen or tid not in self.host.tracks:
                continue
            path = self._playing_path(tid)
            if path:
                stems.append({**item, "path": path})
                seen.add(tid)
        return {**d, "stems": stems}

    def _mx_analyze(self, d):
        return self.mixsvc.analyze_async(self._mx_current_sources(d))

    def _mx_confirm(self, d):
        return self.mixsvc.confirm(self._mx_current_sources(d))

    def _mx_mix(self, d):
        if self.mixsvc.busy:
            return self.mixsvc.mix_async(d)           # el servicio dice qué está haciendo
        d = self._mx_current_sources(d)
        d = dict(d, stems=[s for s in d.get("stems", []) if not s.get("synth") or self._synth_stem(s)])
        return self.mixsvc.mix_async(d)

    def _mx_tuneai(self, d):
        """Botón «IA» del Afinador: la canción y la voz de esa pista, al servicio."""
        if not self.host.ok:
            return {"ok": False, "error": self.host.error}
        tid = int(d.get("trackId", -1))
        path = self._playing_path(tid) if tid in self.host.tracks else ""
        if not path:
            return {"ok": False, "error": "La IA necesita una pista con audio"}
        return self.mixsvc.tune_async(dict(self._mx_current_sources(d), path=path))

    def _apply_tune(self, ev: dict) -> None:
        """Hilo principal: los valores que decidió la IA pasan al Afinador (si sigue en la pista)."""
        if not ev.get("error"):
            eid, tid = int(ev["effect"]), int(ev["trackId"])
            if not any(e["id"] == eid and e["key"] == "tune" for e in self.host.engine.effects(tid)):
                ev = {"error": "El Afinador ya no está en la pista"}
            else:
                for k, v in ev["values"].items():
                    self.host.engine.set_effect_param(eid, k, float(v))
                if eid not in self._auto.get(tid, []):
                    self._fx_labels[eid] = "Afinador (IA)"
        self._mixer_events.put({**ev, "type": "tune"})

    def _synth_stem(self, s: dict) -> bool:
        """Instrumento o batería para la mezcla automática: el motor escribe su audio (instrumento y efectos
        del usuario, sin los de la mezcla anterior, antes del fader) y la pista sigue siendo MIDI."""
        if not self.host.ok:
            return False
        eng, tid = self.host.engine, int(s.get("trackId", -1))
        if tid not in self.host.tracks or eng.track_frozen(tid):
            return False
        mine = set(self._auto.get(tid, []))
        auto = [e["id"] for e in eng.effects(tid) if e["id"] in mine and e["enabled"]]
        for e in auto:
            eng.set_effect_enabled(e, False)
        try:
            err = eng.freeze_track(tid, True)
            if err:
                log.warning("Mezcla automática: «%s» no entra (%s)", s.get("name"), err)
                return False
            folder = paths.media_dir() / "mezcla"
            folder.mkdir(parents=True, exist_ok=True)
            out = folder / f"pista_{tid}.wav"
            if not eng.export_frozen(tid, str(out)):
                log.warning("Mezcla automática: no se pudo leer el audio de «%s»", s.get("name"))
                return False
        finally:
            if eng.track_frozen(tid):
                eng.freeze_track(tid, False)
            for e in auto:
                eng.set_effect_enabled(e, True)
        s["path"] = str(out)
        return True

    def _mx_snapshot(self, d):
        """F6: cómo están las pistas antes de la mezcla automática (cadenas, envíos y audio), para Ctrl+Z."""
        if not self.host.ok:
            return {"ok": False, "error": self.host.error}
        eng, cat = self.host.engine, self.host.effect_catalog()
        src = {t["id"]: t.get("source_path", "") for t in eng.tracks()}
        out = {}
        for tid in [*self.host.tracks, project.BUS]:
            e = {"chain": project.chain_of(eng, cat, tid, self._fx_labels, self._auto.get(tid, ())), "source": src.get(tid, "")}
            if tid == project.BUS:
                out[str(tid)] = e
                continue
            try:
                e["sends"] = [{"aux": int(s["aux"]), "db": float(s["db"]), "pre": bool(s["pre"])} for s in eng.sends(tid)]
            except Exception:                    # motor sin buses Aux
                e["sends"] = []
            out[str(tid)] = e
        return {"ok": True, "tracks": out}

    def _mx_restore(self, d):
        """F6: deshace la mezcla automática: cada pista vuelve a su cadena, sus envíos y su audio de antes
        (fader y paneo los devuelve la interfaz, que los guardó)."""
        if not self.host.ok:
            return {"ok": False, "error": self.host.error}
        if self.mixsvc.busy:
            return {"ok": False, "error": "El mezclador está trabajando; espera a que termine."}
        eng, cat = self.host.engine, self.host.effect_catalog()
        src = {t["id"]: t.get("source_path", "") for t in eng.tracks()}
        warn: list[str] = []
        for key, e in (d.get("tracks") or {}).items():
            tid = int(key)
            if tid not in self.host.tracks and tid != project.BUS:
                continue
            if e.get("source") and src.get(tid) and e["source"] != src[tid]:   # la mezcla afinó una copia
                start = float(self.host.tracks[tid].get("start_seconds", 0.0) or 0.0)
                self.host.tracks[tid] = {**self.host.tracks[tid], **dict(eng.set_track_audio(tid, e["source"], start))}
            for old in self._auto.pop(tid, []):
                self._fx_labels.pop(old, None)

            def added(eid, fx, tid=tid):
                if fx.get("label"):
                    self._fx_labels[eid] = fx["label"]
                if fx.get("auto"):
                    self._auto.setdefault(tid, []).append(eid)
            warn += project.restore_chain(eng, cat, tid, e.get("chain") or [], added)
            if tid == project.BUS:
                continue
            try:
                keep = {int(s["aux"]) for s in e.get("sends") or []}
                for s in eng.sends(tid):
                    if int(s["aux"]) not in keep:
                        eng.set_send(tid, int(s["aux"]), -100.0, False)
                for s in e.get("sends") or []:
                    eng.set_send(tid, int(s["aux"]), float(s["db"]), bool(s["pre"]))
            except Exception:                    # motor sin buses Aux
                pass
        return {"ok": True, "warnings": warn}

    def _mix_buses(self, buses: dict) -> dict:
        """Buses Aux de la mezcla automática: se reutilizan por nombre (también los de un proyecto abierto),
        se crean si faltan y llevan su reverb como efecto automático. Devuelve {clave: id de la pista}."""
        from . import live_mix
        eng, ids = self.host.engine, {}
        for key, (name, _prefix) in live_mix.BUSES.items():
            aux = next((k for k, v in self.host.tracks.items() if v.get("name") == name), None)
            if key not in buses:
                if aux is not None:
                    ids[key] = aux                    # sin uso en esta mezcla: sus envíos se quitan
                continue
            if aux is None:
                info = self.host.add_aux(name)
                aux = info["id"]
                self._mixer_events.put({"type": "bus", "track": info})
            chain = buses[key]["chain"]
            new = live_mix.apply_chain(eng, aux, chain, self._auto.get(aux, []))
            for old in self._auto.get(aux, []):
                self._fx_labels.pop(old, None)
            for eid, fx in zip(new, chain):
                self._fx_labels[eid] = fx["label"]
            self._auto[aux] = new
            ids[key] = aux
        return ids

    def _apply_plan(self, plan: dict) -> None:
        """Hilo principal: las decisiones de la mezcla automática pasan a la consola y a las cadenas del motor."""
        from . import live_mix
        eng = self.host.engine
        applied = 0
        bus_ids = self._mix_buses(plan.get("buses") or {})
        for i, t in enumerate(plan["tracks"]):
            tid = t.get("trackId", -1)
            if tid not in self.host.tracks:
                continue
            if t.get("skip"):
                self._mixer_events.put({"type": "strip", "i": i, "phase": "done", "trackId": tid, "skip": t["skip"]})
                continue
            try:
                if t.get("tuned_path"):
                    start = float(self.host.tracks[tid].get("start_seconds", 0.0))
                    info = dict(eng.set_track_audio(tid, t["tuned_path"], start))
                    self.host.tracks[tid] = {**self.host.tracks[tid], **info}
                mine = self._auto.get(tid, [])
                if t["chain"] and t["chain"][0]["key"] == "tune" and any(
                        e["key"] == "tune" and e["id"] not in mine for e in eng.effects(tid)):
                    t["chain"] = t["chain"][1:]      # ya tiene un Afinador suyo: ese manda, no se afina dos veces
                ids = live_mix.apply_chain(eng, tid, t["chain"], mine,
                                           start=float(self.host.tracks[tid].get("start_seconds", 0.0) or 0.0))
                for old in self._auto.get(tid, []):
                    self._fx_labels.pop(old, None)
                for eid, fx in zip(ids, t["chain"]):
                    self._fx_labels[eid] = fx["label"]
                self._auto[tid] = ids
                eng.set_track_gain_db(tid, t["gain_db"])
                eng.set_track_pan(tid, t["pan"])
                for key, aux in bus_ids.items():      # envío a la reverb compartida (o se quita)
                    eng.set_send(tid, aux, float((t.get("sends") or {}).get(key, -100.0)), False)
                applied += 1
            except Exception as exc:
                log.exception("Mezcla en vivo: %s", t.get("name"))
                t["notes"].append(f"no se aplicó: {exc}")
            self._mixer_events.put({"type": "strip", "i": i, "phase": "done", "trackId": tid, "name": t["name"],
                                    "kind": t["kind"], "position": t["position"], "pan": t["pan"], "gain_db": t["gain_db"],
                                    "tuned": bool(t.get("tuned")),
                                    "chain": [fx["label"] for fx in t["chain"]], "note": "; ".join(t["notes"]),
                                    "automated": [fx["label"] for fx in t["chain"] if fx.get("auto")]})
        plan["glue_note"] = self._mix_glue()
        self._live_plan = plan
        self._mixer_events.put({"type": "done", "live": True, "applied": applied, "seconds": plan["seconds"],
                                "profile": plan.get("profile_name", ""), "skipped": plan["skipped"],
                                "reference_lufs": plan.get("reference_lufs"), "master": plan.get("master"),
                                "automation": plan.get("automation") or {}, "template_note": plan.get("template_note", ""),
                                "tune_note": plan.get("tune_note", ""), "glue_note": plan["glue_note"]})

    def _mix_glue(self) -> str:
        """Compresor del bus de mezcla, solo si la mezcla lo pide; devuelve qué hizo."""
        from . import live_mix
        eng, old = self.host.engine, self._auto.pop(project.BUS, [])
        for e in old:
            self._fx_labels.pop(e, None)
        try:
            ids, chain, note = live_mix.bus_glue(eng, project.BUS, (self.mixsvc.genre or {}).get("style") or "", old)
        except Exception as exc:
            log.info("Bus de mezcla sin compresor: %s", exc)
            return ""
        for eid, fx in zip(ids, chain):
            self._fx_labels[eid] = fx["label"]
        self._auto[project.BUS] = ids
        return note

    def _master_target(self, preset: str):
        """El preset elegido; «Según referencia» = Comercial con el objetivo de la referencia (como la mezcla automática)."""
        if preset != REF_LABEL:
            return preset, None
        ref = (self._live_plan or {}).get("reference_lufs")
        if ref is None:
            raise ValueError("Elige una canción de referencia en la mezcla automática y vuelve a mezclar.")
        return "Comercial (-11 LUFS)", max(-16.0, min(-9.0, float(ref)))

    def _mx_master(self, d):
        """Mastering automático en vivo: la cadena del master se decide midiendo la sesión en el motor."""
        if not self.host.ok:
            return {"ok": False, "error": self.host.error}
        from . import live_mix
        from .mixer_service import load
        if self.mixsvc.busy:
            return {"ok": False, "error": "El mezclador está trabajando; espera a que termine."}
        preset, target = self._master_target(d.get("preset") or "")
        bands = (self._live_plan or {}).get("mix_bands") or {}
        eng = self.host.engine
        if eng.is_playing():
            eng.pause()                              # medir es procesar la sesión entera en memoria
        old = self._auto.get(0, [])
        ids, stats, chain = live_mix.apply_master(eng, load(), preset, bands, old, target_lufs=target, before=d.get("before"))
        for e in old:
            self._fx_labels.pop(e, None)
        for eid, fx in zip(ids, chain):
            self._fx_labels[eid] = fx["label"]
        self._auto[0] = ids
        stats["preset"] = d.get("preset")
        return {"ok": True, "stats": stats, "chain": self._chain(0)}

    def _mx_unmaster(self, d):
        """Quita la cadena del master automático (el limitador del master vuelve a su techo)."""
        from . import live_mix
        old = self._auto.pop(0, [])
        live_mix.apply_chain(self.host.engine, 0, [], old)
        for e in old:
            self._fx_labels.pop(e, None)
        self.host.engine.set_master_ceiling(-1.0)
        return {"ok": True, "chain": self._chain(0)}

    def _mx_measure(self, d):
        """Sonoridad de toda la sesión (master y pistas) procesada en memoria, sin archivos."""
        if not self.host.ok:
            return {"ok": False, "error": self.host.error}
        r = dict(self.host.engine.measure_mix())
        r["tracks"] = {str(k): v for k, v in r["tracks"].items()}
        return r

    def _mx_bypass(self, d):
        """A/B de escucha: activa o puentea los efectos de la mezcla automática (pista o master)."""
        on = not bool(d.get("bypass"))
        tid = d.get("track")
        # Sin pista: las pistas de la mezcla, no el master (tiene su propio A/B en Master automático)
        targets = [int(tid)] if tid is not None else [t for t in self._auto if t != project.MASTER]
        eng = self.host.engine
        for t in targets:
            there = {e["id"] for e in eng.effects(t)} if self._auto.get(t) else set()   # el usuario pudo quitar alguno
            for e in self._auto.get(t, []):
                if e in there:
                    eng.set_effect_enabled(e, on)
        return {"ok": True, "bypass": not on}
