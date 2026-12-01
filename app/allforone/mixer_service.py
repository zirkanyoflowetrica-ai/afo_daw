"""Adaptador de la mezcla automática para los paneles de AllForOne.

Los algoritmos (mixer_engine, scale_tuner, vocal_dsp, vocal_space, mastering_tools,
mix_templates, music_analysis…) se usan SIN modificar desde allforone/mixer_v42.
Este módulo solo sustituye la interfaz Gradio original (app.py): reproduce su
orquestación de `process()` / `preview_hybrid()` / `confirm_hybrid()` y la expone a
los paneles Mezcla automática, Afinador, Master automático y Antes/Después.

Reglas:
  * El trabajo pesado corre en un hilo aparte: nunca en el hilo de la interfaz ni en el de audio.
  * Los originales del usuario no se modifican.
  * La mezcla y el master son EN VIVO (live_mix.py): la mezcla automática decide y sus decisiones se aplican
    como fader, paneo y cadenas de efectos reales del motor. No se renderizan WAVs.
"""
from __future__ import annotations

import logging
import math
import os
import re
import sys
import threading
import time
import traceback
from datetime import datetime
from pathlib import Path

from . import masters, paths

log = logging.getLogger("allforone.mixer")

MIXER_DIR = Path(__file__).resolve().parent / "mixer_v42"
VERSION = "4.2"
REF_LABEL = "Según referencia"
AUDIO_EXT = {".wav", ".aif", ".aiff", ".flac", ".ogg", ".mp3"}

_loaded = None
_load_error = None


def load():
    """Importa los módulos del mezclador (una vez). Devuelve un namespace o lanza el error."""
    global _loaded, _load_error
    if _loaded is not None:
        return _loaded
    data = paths.user_data_dir() / "mezclador"
    data.mkdir(parents=True, exist_ok=True)
    os.environ.setdefault("MEZCLADOR_DATA_DIR", str(data))
    if str(MIXER_DIR) not in sys.path:
        sys.path.insert(0, str(MIXER_DIR))
    try:
        import numpy as np
        import pyloudnorm as pyln
        import mixer_engine as eng
        import mix_templates as tpl
        import scale_tuner
        import track_tools
        import music_confirmation
        from . import genre
        genre.install(tpl.PROFILES, tpl.STYLE_ROLE_NOTES)
        _loaded = type("Mixer", (), dict(np=np, pyln=pyln, eng=eng, tpl=tpl, tuner=scale_tuner,
                                         tracks=track_tools, confirm=music_confirmation))
        return _loaded
    except Exception as exc:  # dependencias que falten se informan, no se simulan
        _load_error = f"{type(exc).__name__}: {exc}"
        log.exception("No se pudo cargar la mezcla automática")
        raise


def safe_name(name):
    return re.sub(r"[^a-zA-Z0-9_\-]", "_", Path(name).stem)[:55].strip("_") or "pista"


# ----------------------------------------------------------------------------------------
# Clasificación (lo mismo que hace el mezclador con el nombre) y correcciones del usuario
# ----------------------------------------------------------------------------------------
def predicted_role(m, filename: str, kind: str) -> str:
    eng = m.eng
    if eng.is_backing_voice(filename):
        pos = eng.backing_position(filename)
        return "B_L" if "Izq" in pos else "B_R" if "Der" in pos else "B"
    pan = eng.pan_from_filename(filename)
    if kind in eng.VOCALS or kind == "Voz lateral (_L/_R)":
        return "L" if pan == "Izquierda" else "R" if pan == "Derecha" else "P"
    return "—"


def describe(m, path: str) -> dict:
    eng = m.eng
    p = Path(path)
    kind = eng.guess_type(p.name)
    if eng.is_lateral_voice(p.name, kind) and kind != "Voz de apoyo (_B)":
        kind = "Voz lateral (_L/_R)"
    return {"path": str(p), "name": p.stem, "kind": kind, "role": predicted_role(m, p.name, kind),
            "auto_kind": kind, "auto_role": predicted_role(m, p.name, kind)}


# ----------------------------------------------------------------------------------------
TUNE_SCALES = {"Cromatica": 0, "Mayor": 1, "Menor natural": 2, "Menor armonica": 3, "Pentatonica mayor": 4, "Pentatonica menor": 5}
RANGES = ["aguda", "media", "grave"]


def voice_range(path: str) -> int:
    """Rango del AF-63 (0 aguda, 1 media, 2 grave) según las notas graves y agudas de la voz (YIN, 20 s)."""
    import numpy as np
    try:
        import librosa
        import soundfile as sf
        info = sf.info(path)
        y, sr = sf.read(path, frames=int(min(info.frames, 20 * info.samplerate)), always_2d=True, dtype="float32")
        y = librosa.resample(y.mean(axis=1), orig_sr=sr, target_sr=16000)
        f0 = librosa.yin(y, fmin=60, fmax=1100, sr=16000, frame_length=1024)
        rms = librosa.feature.rms(y=y, frame_length=1024, hop_length=256)[0][: len(f0)]
        f = f0[: len(rms)][rms > 0.3 * rms.max()]
        lo, hi = (float(v) for v in np.percentile(f, [10, 90])) if len(f) > 20 else (110.0, 330.0)
    except Exception:
        return 1
    # Rangos del AF-63: aguda 140–1100 Hz, media 85–700, grave 60–420. Si la voz pasa de ~C5 va en aguda; se elige el que cubre la voz con margen.
    return 0 if hi > 500 else 2 if hi < 340 and lo < 120 else 1


# Cuánto afina la IA según el estilo: en el rap hablado no se toca la voz; en el trap la afinación es el sonido
AI_STRENGTH = {"boom_bap": 0.0, "rap_moderno": 0.0, "drill": 0.0, "trap_melodico": 100.0, "trap_oscuro": 95.0,
               "rage_hypertrap": 100.0, "guitar_trap": 85.0, "trap_latino": 85.0, "minimal_trap": 85.0,
               "pop": 85.0, "rnb": 85.0, "reggaeton": 90.0, "electronica": 90.0, "rock": 40.0, "balada": 60.0}
NOTE_ES = dict(zip(("C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"),
                   ("Do", "Do#", "Re", "Re#", "Mi", "Fa", "Fa#", "Sol", "Sol#", "La", "La#", "Si")))
SCALE_ES = {"Cromatica": "cromática", "Mayor": "mayor", "Menor natural": "menor", "Menor armonica": "menor armónica",
            "Pentatonica mayor": "pentatónica mayor", "Pentatonica menor": "pentatónica menor"}


def key_es(choice: dict) -> str:
    return f"{NOTE_ES.get(choice['key'], choice['key'])} {SCALE_ES.get(choice['scale'], choice['scale'])}"


def tune_fx(t: dict, tuning: dict, bpm: float) -> dict:
    """Efecto AF-63 para una voz: tonalidad confirmada, velocidad según tempo (balada natural, trap
    rápido), dobles y coros algo más suaves que la principal."""
    import numpy as np
    from . import live_mix
    from .music_ai import NOTES
    lead = t["kind"] == "Voz principal"
    speed = float(np.clip(6000.0 / max(bpm, 50.0) - 30.0, 10.0, 90.0)) + (0.0 if lead else 20.0)
    amount = float(tuning["strength"]) * (1.0 if lead else 0.85)
    values = {"key": NOTES.index(tuning["key"]), "scale": TUNE_SCALES.get(tuning["scale"], 0), "speed": speed,
              "humanize": 35.0 if bpm < 90 else 25.0, "amount": amount, "range": voice_range(t["path"]), "mix": 100.0}
    return {"key": "tune", "label": "Afinador",
            "values": {k: float(v) for k, v in values.items()}}


class MixerService:
    """Una instancia por aplicación. `emit(dict)` envía eventos al panel (hilo cualquiera)."""

    def __init__(self, emit):
        self.emit = emit
        self.analysis: dict | None = None
        self.analysis_signature: str | None = None
        self.approval: dict | None = None
        self.genre: dict = {}                    # el último género que se oyó (lo usan mezcla, Afinador y master)
        self.busy = False
        self._lock = threading.Lock()

    # --- información para los paneles -----------------------------------------------
    def info(self) -> dict:
        try:
            m = load()
        except Exception:
            return {"ok": False, "error": f"La mezcla automática no está disponible: {_load_error}"}
        return {"ok": True, "version": VERSION,
                "profiles": [["auto", "La IA decide (escucha el género)", ""]]
                + [[k, v["name"], v.get("tag", "")] for k, v in m.tpl.PROFILES.items()],
                "modes": list(m.tpl.GUIDE_MODES), "keys": list(m.tuner.KEYS), "scales": list(m.tuner.SCALES),
                "masters": list(masters.table(m)), "platforms": list(masters.PLATFORMS), "types": list(m.eng.TYPES), "max_tracks": m.eng.MAX_TRACKS,
                "step_default": m.eng.BACKING_STEP_DEFAULT_DB}

    def describe_paths(self, files: list[str]) -> list[dict]:
        m = load()
        return [describe(m, f) for f in files if Path(f).suffix.lower() in AUDIO_EXT and Path(f).is_file()]

    # --- análisis musical (Afinador) -------------------------------------------------
    def _music_paths(self, payload):
        return [s["path"] for s in payload.get("stems", []) if not s.get("synth")]

    def analyze_async(self, payload: dict) -> dict:
        if not payload.get("stems"):
            return {"ok": False, "error": "Carga stems instrumentales en la mezcla automática antes de analizar."}
        return self._start("analysis", self._analyze, payload)

    def _analyze(self, payload, panel="afina"):
        m = load()
        from music_analysis import analyze_music
        paths_ = self._music_paths(payload)
        flags = {"essentia": False, "beat_this": True}
        self.emit({"type": "progress", "panel": panel, "p": 2, "desc": "Analizando instrumentos (las voces no participan)…"})
        result = analyze_music(paths_, use_essentia=False, use_beat_this=True)
        data = result.as_dict()
        summary = result.summary()
        # Segunda opinión (music_ai): resuelve tonalidades relativas por el bajo y el tempo sincopado
        self.emit({"type": "progress", "panel": panel, "p": 4, "desc": "Segunda opinión: bajo y ataques…"})
        try:
            from . import music_ai
            data = music_ai.combine(data, music_ai.analyze(paths_))
            if data.get("ai_notes"):
                notes = "".join("\n • " + n for n in data["ai_notes"])
                summary += "\nSegunda opinión (AllForOne):" + notes
        except Exception:                      # el análisis de la mezcla automática sigue valiendo por sí solo
            log.exception("music_ai")
        data["source_signature"] = m.confirm.signature(paths_, None, flags)
        self.analysis = data
        self.approval = None
        self.emit({"type": "analysis", "summary": summary, "key": data.get("key"), "scale": data.get("scale"),
                   "bpm": data.get("bpm"), "key_confidence": data.get("key_confidence"), "bpm_confidence": data.get("bpm_confidence")})

    def confirm(self, payload: dict) -> dict:
        """Igual que confirm_hybrid() del original: autoriza una combinación concreta."""
        m = load()
        t = payload.get("tune", {})
        mode = t.get("mode", "Automático")
        paths_ = self._music_paths(payload)
        try:
            if mode != "Manual":
                expected = m.confirm.signature(paths_, None, {"essentia": False, "beat_this": True})
                if not self.analysis or self.analysis.get("source_signature") != expected:
                    raise ValueError("Primero analiza la música de estos stems.")
            choice = m.confirm.resolve_choice(self.analysis or {}, mode, t.get("key", "F"), t.get("scale", "Menor natural"),
                                              float(t.get("bpm", 91)), bool(t.get("prefer", False)))
            choice["signature"] = m.confirm.signature(paths_, None, {"mode": mode, "key": t.get("key"), "scale": t.get("scale"),
                                                                     "bpm": float(t.get("bpm", 91))})
            choice["confirmed"] = True
            self.approval = choice
            msg = (f'CONFIRMADO: {choice["key"]} {choice["scale"]}, {choice["bpm"]:.1f} BPM')
            return {"ok": True, "confirmed": {"key": choice["key"], "scale": choice["scale"], "bpm": choice["bpm"]}, "status": msg}
        except (ValueError, OSError) as exc:
            self.approval = None
            return {"ok": False, "error": f"Sin confirmar: {exc}"}

    # --- afinación: la tonalidad de la canción -------------------------------------------
    def song_tone(self, payload: dict, sure: bool) -> dict | None:
        """{key, scale, bpm, sure} con que afinar: la del proyecto (o la confirmada) y, si no hay, la que se
        escucha en los instrumentos. `sure`: solo vale si el análisis está seguro (la mezcla no pregunta)."""
        tune = payload.get("tune", {})
        song = tune.get("song") if "song" in tune else self.approval
        bpm = float(payload.get("bpm") or 0)
        if song and song.get("key"):
            return {"key": song["key"], "scale": song.get("scale") or "Cromatica", "bpm": float(song.get("bpm") or bpm or 0), "sure": True}
        m = load()
        paths_ = self._music_paths(payload)
        a = None
        try:
            sig = m.confirm.signature(paths_, None, {"essentia": False, "beat_this": True})
            if not self.analysis or self.analysis.get("source_signature") != sig:
                self._analyze(payload, "mezcla")
            a = self.analysis
        except Exception as exc:                 # sin instrumentos que escuchar
            log.info("Afinador: sin análisis de la música: %s", exc)
        if a and a.get("key"):
            ok = float(a.get("key_confidence") or 0) >= 0.60
            if ok or not sure:
                return {"key": a["key"], "scale": a.get("scale") or "Cromatica", "bpm": float(a.get("bpm") or bpm or 0), "sure": ok}
        return None

    def resolve_profile(self, payload: dict, stems: list[dict]) -> str:
        """El estilo elegido o, con «La IA decide», el género que se oye. Lo dice con su confianza."""
        m = load()
        profile = payload.get("profile") or "auto"
        if profile != "auto":
            return profile if profile in m.tpl.PROFILES else m.tpl.DEFAULT_TEMPLATE
        from . import genre
        self.emit({"type": "progress", "panel": "mezcla", "p": 2, "desc": "Escuchando el género…"})
        try:
            r = genre.identify(stems, float(payload.get("bpm") or 0), str(payload.get("made_as") or ""))
        except Exception:
            log.exception("género")
            r = {"key": "", "confidence": 0.0}
        if not r["key"]:
            return m.tpl.DEFAULT_TEMPLATE
        r["name"] = m.tpl.PROFILES[r["key"]]["name"]
        r["sure"] = r["confidence"] >= genre.SURE
        r["style"] = genre.to_style(r["key"])
        r["ranked"] = [[k, m.tpl.PROFILES[k]["name"], c] for k, c in r["ranked"]]
        self.genre = r
        self.emit({"type": "genre", **{k: r[k] for k in ("key", "name", "confidence", "sure", "style", "ranked", "why")}})
        return r["key"]

    def tune_async(self, payload: dict) -> dict:
        """Botón «IA» del Afinador: decide los valores en un hilo; el puente los pone en el efecto."""
        return self._start("tune", self._tune, payload)

    def _tune(self, payload):
        ev = {"type": "_tune", "effect": payload["effect"], "trackId": payload["trackId"]}
        try:
            path = payload["path"]
            tone = self.song_tone(payload, sure=False)
            if tone is None:                     # solo está la voz: su propia tonalidad, dicha como dudosa
                from . import music_ai
                key, scale, _c, _d = music_ai.key_vote([(music_ai._load(path), 1.0)], [])
                tone = {"key": key, "scale": scale, "bpm": float(payload.get("bpm") or 0), "sure": False} if key else None
            if tone is None:
                raise ValueError("no oigo la tonalidad; elígela en la cabecera (Tono)")
            profile = payload.get("profile")
            if profile in ("auto", None):
                profile = self.genre.get("key")
            strength = AI_STRENGTH.get(profile, 85.0) or 60.0
            fx = tune_fx({"kind": payload.get("kind") or "Voz principal", "path": path},
                         {"key": tone["key"], "scale": tone["scale"], "strength": strength}, tone["bpm"] or 100.0)
            ev["values"] = fx["values"]
            ev["text"] = f"IA: {key_es(tone)}, voz {RANGES[int(fx['values']['range'])]}, {fx['values']['speed']:.0f} ms"
            if not tone["sure"]:
                ev["text"] += " · no es seguro: revisa la tónica"
        except Exception as exc:
            log.exception("Afinador IA")
            ev["error"] = f"IA del Afinador: {exc}"
        self.emit(ev)

    # --- mezcla en vivo ------------------------------------------------------------------
    def mix_async(self, payload: dict) -> dict:
        stems = [s for s in payload.get("stems", []) if int(s.get("trackId", -1)) >= 0]
        if not stems:
            return {"ok": False, "error": "No hay nada que mezclar: añade pistas con audio, notas o un patrón."}
        return self._start("mix", self._live, dict(payload, stems=stems))

    def _start(self, kind, fn, payload):
        with self._lock:
            if self.busy:
                return {"ok": False, "error": "El mezclador ya está trabajando; espera a que termine."}
            self.busy = True
        # Se cargan aquí, en el hilo principal: importar en otro hilo mientras Python limpia objetos de Qt cerraba el proceso
        from . import genre, live_mix  # noqa: F401

        def run():
            try:
                fn(payload)
            except MemoryError:
                self.emit({"type": "error", "panel": kind, "error": "Falta memoria: prueba menos stems o una sección más corta."})
            except Exception as exc:
                log.exception("Fallo en %s", kind)
                self.emit({"type": "error", "panel": kind, "error": f"{exc}", "trace": traceback.format_exc()[-1500:]})
            finally:
                self.busy = False
                self.emit({"type": "idle"})

        threading.Thread(target=run, name=f"afo-mixer-{kind}", daemon=True).start()
        return {"ok": True, "started": kind}

    def _live(self, payload):
        """Decide la mezcla en este hilo; el puente la aplica en el motor desde el hilo principal.

        No se renderiza nada: solo se escribe audio con la afinación precisa (PSOLA, una copia afinada
        por voz elegida); la afinación en vivo es un efecto del motor (AF-63).
        """
        from . import live_mix
        m = load()
        eng, tpl = m.eng, m.tpl
        t0 = time.monotonic()
        stems = payload["stems"][: eng.MAX_TRACKS]
        tune = payload.get("tune", {})
        strength = float(tune.get("strength", 0))
        profile = self.resolve_profile(payload, stems)
        by_ai = strength < 0                     # «La IA decide»: según el estilo
        if by_ai:
            strength = AI_STRENGTH.get(profile, 85.0)
        voices_here = any(s.get("kind") in eng.VOCALS or s.get("kind") == "Voz lateral (_L/_R)" for s in stems)
        tone = self.song_tone(payload, sure=True) if strength > 0 and voices_here else None
        tune_note = ("" if tone or not voices_here else "voces sin afinar (rap)" if by_ai and strength == 0 else
                     "" if strength == 0 else "voces sin afinar: elige la tonalidad en la cabecera")
        bpm = float((tone or self.approval or {}).get("bpm") or 0.0)
        opts = {"profile": profile, "template_mode": payload.get("mode") or tpl.GUIDE_ONLY,
                "step_db": float(payload.get("step_db", eng.BACKING_STEP_DEFAULT_DB)), "space": float(payload.get("space", 45.0)),
                "bpm": bpm}

        def progress(i, n, stem):
            self.emit({"type": "progress", "panel": "mezcla", "p": round(5 + 80 * i / max(1, n), 1),
                       "desc": f"Decidiendo {Path(stem['path']).name}…"})
            self.emit({"type": "strip", "i": stems.index(stem), "phase": "work",
                       "trackId": int(stem["trackId"])})

        result = live_mix.plan(m, stems, opts, progress)
        for stem, t in zip(stems, result["tracks"]):
            t["trackId"] = int(stem["trackId"])
        if tone:
            voices = tune.get("voices", {})
            tuning = dict(key=tone["key"], scale=tone["scale"], strength=strength,
                          tune_lead=bool(voices.get("lead", True)), tune_left=bool(voices.get("l", False)),
                          tune_right=bool(voices.get("r", False)), tune_center_backings=bool(voices.get("b", False)))
            # "live" (por defecto): el afinador nativo AF-63 del motor en la cadena (no escribe audio;
            # al remezclar con 0 % desaparece), velocidad según el tempo y rango según la voz.
            # "psola": copia afinada sin conexión con el PSOLA de la mezcla automática (algo más exacta, escribe audio).
            live = tune.get("method", "live") != "psola"
            dest = paths.user_data_dir() / "afinadas"
            for t in result["tracks"]:
                if t.get("skip") or not eng._should_tune_vocal(tuning, t["kind"], t["kind"] == "Voz lateral (_L/_R)", t["position"]):
                    continue
                self.emit({"type": "progress", "panel": "mezcla", "p": 88, "desc": f"Afinando {t['name']}…"})
                if not live:
                    from scale_tuner import tune_to_scale
                    x, note = tune_to_scale(eng.load_stem(t["path"]), eng.SR, tuning["key"], tuning["scale"], strength)
                    dest.mkdir(parents=True, exist_ok=True)
                    t["tuned_path"] = eng.save_wav(dest / f"{safe_name(t['path'])}_afinada_{datetime.now():%H%M%S}.wav", x, subtype="FLOAT")
                    t["tuned"] = True
                    t["notes"].append(f"afinada en {tuning['key']} {tuning['scale']} al {strength:.0f} %: {note}")
                    continue
                fx = tune_fx(t, tuning, bpm or 100.0)
                t["chain"].insert(0, fx)
                t["tuned"] = True
                t["notes"].append(f"Afinador en {key_es(tuning)} al {strength:.0f} %, "
                                  f"{fx['values']['speed']:.0f} ms, voz {RANGES[int(fx['values']['range'])]}")
        reference = (payload.get("reference") or {}).get("path")
        if reference:
            x = eng.load_stem(reference)
            lufs = eng._lufs(eng.stereo(x, "Original / centro"), m.pyln.Meter(eng.SR))
            result["reference_lufs"] = lufs if math.isfinite(lufs) else None
        result["seconds"] = round(time.monotonic() - t0, 2)
        result["profile_name"] = tpl.PROFILES[opts["profile"]]["name"]
        # La plantilla en «Solo guía» no cambia el audio: se dice y se da su guía de escucha
        prof = tpl.PROFILES[opts["profile"]]
        trims = sum(1 for t in result["tracks"] if any(n.startswith("guía de estilo") for n in t.get("notes", [])))
        result["template_note"] = (f"Plantilla «{prof['name']}» solo como guía (no cambia el sonido): {prof['voice'].rstrip('.')}"
                                   if opts["template_mode"] == tpl.GUIDE_ONLY else
                                   f"Plantilla «{prof['name']}»: ajuste sutil de volumen en {trims} pista(s)")
        result["master"] = payload.get("master")
        result["tune_note"] = tune_note
        for t in result["tracks"]:
            for k in ("power", "bands"):
                t.pop(k, None)
        self.emit({"type": "_plan", "plan": result})

