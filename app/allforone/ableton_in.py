"""Lee un proyecto de Ableton Live (.als: XML comprimido con gzip) y lo convierte en un proyecto de AllForOne.

Entran pistas, clips (warp, bucles, fundidos, tono y nivel), notas MIDI, mezclador, envíos, retornos, grupos, secciones,
automatización y los efectos con equivalente (ver `ableton_fx`); los plugins VST3 instalados, con su ajuste. El archivo
original no se toca. Una pista con varios audios se junta en uno solo («bobina») que sus clips recortan. Lo que no tiene
equivalente se dice en `report`.
"""
from __future__ import annotations

import gzip
import hashlib
import math
import os
import struct
import xml.etree.ElementTree as ET
from pathlib import Path

from . import ableton_fx as fxm
from . import project

MAX_XML = 1 << 30                                    # un .als descomprimido mayor no es un proyecto razonable
DB_OFF = -69.0                                       # envío de Live «apagado» (−70 dB)
# Instrumentos de Live → sonido de AFO que más se le parece (posición en `Sequencer.insts`)
INSTR = {"UltraAnalog": 9, "Drift": 9, "Operator": 12, "InstrumentVector": 10, "LoungeLizard": 14, "StringStudio": 15,
         "Collision": 15, "InstrumentMeld": 10, "InstrumentImpulse": 2}
SAMPLERS = ("OriginalSimpler", "MultiSampler")


def read(path: str | Path) -> ET.Element:
    """Raíz del XML. Vale el .als normal (gzip) y el XML ya descomprimido; sin entidades externas."""
    raw = Path(path).read_bytes()
    if raw[:2] == b"\x1f\x8b":
        import io
        with gzip.GzipFile(fileobj=io.BytesIO(raw)) as g:
            raw = g.read(MAX_XML + 1)
    if len(raw) > MAX_XML:
        raise ValueError("El proyecto de Ableton es demasiado grande")
    if b"<!DOCTYPE" in raw[:4096] or b"<!ENTITY" in raw[:4096]:
        raise ValueError("No es un proyecto de Ableton Live")
    try:
        root = ET.fromstring(raw)
    except ET.ParseError as exc:
        raise ValueError(f"No es un proyecto de Ableton Live ({exc})") from exc
    if root.tag != "Ableton" or root.find("LiveSet") is None:
        raise ValueError("No es un proyecto de Ableton Live")
    return root


def _v(e, path, default=None):
    return fxm.value(e, path, default) if e is not None else default


def _f(e, path, default=0.0):
    v = _v(e, path, default)
    return float(v) if isinstance(v, (int, float)) else default


def _name(t):
    n = t.find("Name")
    if n is None:
        return ""
    for k in ("EffectiveName", "UserName"):
        x = n.find(k)
        if x is not None and x.get("Value"):
            return x.get("Value")
    return n.get("Value") or ""


def _pos(db):
    return round(min(100.0, 70 * 10 ** (db / 40)), 3) if db > -90 else 0


class Importer:
    def __init__(self, path, catalog, media: Path, plugins=()):
        self.path = Path(path)
        self.root = read(path)
        self.set = self.root.find("LiveSet")
        self.catalog = {d["key"]: d for d in catalog}
        self.media = Path(media)
        self.plugins = list(plugins)
        self.exact, self.close, self.lost, self.notes = {}, {}, {}, []
        self.missing: list[str] = []
        self._index = None
        m = self.set.find("MasterTrack")
        self.master = m if m is not None else self.set.find("MainTrack")
        mix = fxm.node(self.master, "DeviceChain/Mixer") if self.master is not None else None
        self.bpm = min(max(_f(mix, "Tempo", 120.0), 20.0), 999.0)
        if mix is not None and len(self.envelope(self.master, fxm.target(mix, "Tempo"), raw=True)) > 1:
            self.notes.append("El tempo cambia durante la canción: se usa el del principio")
        self.spb = 60.0 / self.bpm

    # ------------------------------------------------------------ utilidades
    def envelope(self, track, tid, raw=False):
        """Puntos [(negra, valor)] de la automatización que señala a `tid`."""
        out = []
        if track is None or not tid:
            return out
        for e in track.findall("AutomationEnvelopes/Envelopes/AutomationEnvelope"):
            if int(_f(e, "EnvelopeTarget/PointeeId", 0)) != tid:
                continue
            for p in e.findall("Automation/Events/*"):
                v = p.get("Value")
                if v in ("true", "false"):
                    v = 1.0 if v == "true" else 0.0
                try:
                    out.append((float(p.get("Time", 0)), float(v)))
                except (TypeError, ValueError):
                    pass
        if raw:
            return out
        if len(out) < 2 and not any(t >= 0 for t, _ in out):
            return []                                # solo el valor inicial: no es automatización
        pts = sorted(out, key=lambda p: p[0])
        return [(max(0.0, t), v) for t, v in pts]

    def curve(self, track, tid, conv, lo, hi):
        pts = [[round(t * self.spb, 4), round(min(max(conv(v), lo), hi), 4)] for t, v in self.envelope(track, tid)]
        out = []
        for p in pts:                                # dos en el mismo sitio son un salto: el motor los quiere separados
            if out and p[0] <= out[-1][0]:
                p[0] = round(out[-1][0] + .001, 4)
            out.append(p)
        return out

    def count(self, box, name):
        box[name] = box.get(name, 0) + 1

    # ------------------------------------------------------------ archivos
    def find_file(self, sample_ref) -> str:
        """Ruta del audio de un clip: la guardada, junto al proyecto o por su nombre en la carpeta del proyecto."""
        ref = sample_ref.find("FileRef") if sample_ref is not None else None
        if ref is None:
            return ""
        base, cands = self.path.parent, []
        absolute = ref.find("Path")
        absolute = absolute.get("Value") if absolute is not None else ""
        rel = ref.find("RelativePath")
        name = ""
        if rel is not None and rel.get("Value"):
            cands.append(base / rel.get("Value"))
            name = rel.get("Value").replace("\\", "/").rsplit("/", 1)[-1]
        elif rel is not None:                        # Live 10 y anteriores: una carpeta por elemento
            n = ref.find("Name")
            name = n.get("Value") if n is not None else ""
            dirs = [d.get("Dir") or ".." for d in rel.findall("RelativePathElement")]
            if name:
                cands.append(base.joinpath(*dirs, name))
        if absolute:
            cands.insert(0, Path(absolute))
            name = name or absolute.replace("\\", "/").rsplit("/", 1)[-1]
        for c in cands:
            try:
                if c.is_file():
                    return str(c.resolve())
            except OSError:
                pass
        if not name:
            return ""
        if self._index is None:
            self._index = {}
            for d, _, files in os.walk(base):
                for f in files:
                    self._index.setdefault(f.lower(), os.path.join(d, f))
        hit = self._index.get(name.lower())
        if hit:
            return str(Path(hit).resolve())
        p = absolute or str(cands[0]) if cands else name
        self.missing.append(name)
        return str(p)

    def reel(self, uid, files):
        """Varios audios en uno, uno tras otro (la pista de AFO tiene un archivo): ruta y segundo en que empieza cada uno."""
        import numpy as np
        import soundfile as sf
        infos = [(f, sf.info(f)) for f in files]
        sr = max(i.samplerate for _, i in infos)
        ch = max(min(i.channels, 2) for _, i in infos)
        key = hashlib.sha1("|".join(f"{f}:{os.path.getsize(f)}:{os.path.getmtime(f)}" for f in files).encode()).hexdigest()[:12]
        self.media.mkdir(parents=True, exist_ok=True)
        out = self.media / f"{uid}_{key}.wav"
        starts, at = {}, 0
        lens = []
        for f, i in infos:
            starts[f] = at / sr
            n = int(math.ceil(i.frames * sr / i.samplerate))
            lens.append(n)
            at += n + sr // 10
        if out.is_file():
            return str(out), starts
        tmp = out.with_suffix(".tmp.wav")
        with sf.SoundFile(tmp, "w", sr, ch, subtype="FLOAT") as w:
            for (f, i), n in zip(infos, lens):
                x, r = sf.read(f, dtype="float32", always_2d=True)
                if r != sr:
                    from scipy.signal import resample_poly
                    g = math.gcd(sr, r)
                    x = resample_poly(x, sr // g, r // g, axis=0).astype(np.float32)
                x = x[:, :ch] if x.shape[1] >= ch else np.repeat(x[:, :1], ch, axis=1)
                x = x[:n]
                w.write(np.vstack([x, np.zeros((n - len(x) + sr // 10, ch), np.float32)]))
        os.replace(tmp, out)
        return str(out), starts

    # ------------------------------------------------------------ clips
    @staticmethod
    def arrangement(track, tag):
        out = []
        for p in (f"DeviceChain/MainSequencer/Sample/ArrangerAutomation/Events/{tag}",
                  f"DeviceChain/MainSequencer/ClipTimeable/ArrangerAutomation/Events/{tag}"):
            out += track.findall(p)
        return out

    def clips_of(self, track, tag):
        """[(clip, inicio en negras, final)]: los del Arreglo, o los de la vista Sesión puestos escena tras escena."""
        if not self.session:
            return [(c, _f(c, "CurrentStart", float(c.get("Time", 0))), _f(c, "CurrentEnd")) for c in self.arrangement(track, tag)]
        out = []
        for i, s in enumerate(track.findall("DeviceChain/MainSequencer/ClipSlotList/ClipSlot")):
            if i >= len(self.session):
                break
            c = s.find(f"ClipSlot/Value/{tag}")
            a, n = self.session[i]
            if c is not None and n > 0:
                full = n if _v(c, "Loop/LoopOn", False) else min(n, self.clip_len(c))
                out.append((c, a, a + full))
        return out

    def clip_len(self, c):
        n = _f(c, "Loop/LoopEnd") - _f(c, "Loop/LoopStart")
        if c.tag == "AudioClip" and not _v(c, "IsWarped", True):
            n /= self.spb
        return max(0.0, n)

    def scenes(self):
        """Sin nada en el Arreglo: cada escena dura lo que su clip más largo (redondeado a compases) y van seguidas."""
        ts = self.set.findall("Tracks/*")
        if any(self.arrangement(t, g) for t in ts for g in ("AudioClip", "MidiClip")):
            return []
        out, at = [], 0.0
        n = max([len(t.findall("DeviceChain/MainSequencer/ClipSlotList/ClipSlot")) for t in ts] or [0])
        for i in range(n):
            longest = 0.0
            for t in ts:
                s = t.findall("DeviceChain/MainSequencer/ClipSlotList/ClipSlot")
                c = s[i].find("ClipSlot/Value/*") if i < len(s) else None
                if c is not None and c.tag in ("AudioClip", "MidiClip"):
                    longest = max(longest, self.clip_len(c))
            longest = math.ceil(longest / self.meter - 1e-6) * self.meter
            out.append((at, longest))
            at += longest
        if at:
            self.notes.append("El proyecto estaba en la vista Sesión: las escenas van una tras otra")
        return out

    def pieces(self, c, start, end):
        """Trozos que suenan de un clip: [(negra de inicio, negra final, posición en el clip)], con sus bucles."""
        ls, le = _f(c, "Loop/LoopStart"), _f(c, "Loop/LoopEnd")
        rel = _f(c, "Loop/StartRelative")
        unit = 1.0
        if c.tag == "AudioClip" and not _v(c, "IsWarped", True):
            unit = 1 / self.spb                      # sin warp, el bucle está en segundos
        ls, le, rel = ls * unit, le * unit, rel * unit
        if end <= start:
            return []
        if not _v(c, "Loop/LoopOn", False):
            return [(start, end, ls + rel)]
        if le - ls < 1 / 64:
            return [(start, end, ls)]
        out, t, p = [], start, ls + rel
        while t < end - 1e-6 and len(out) < 4096:
            n = min(end - t, le - p) if p < le - 1e-9 else 0
            if n <= 0:
                p = ls
                continue
            out.append((t, t + n, p))
            t, p = t + n, ls
        return out

    def audio_clips(self, track):
        """Clips de AFO de una pista: {file, start, length, at (segundo del archivo), speed, semitones, gain_db, fade_*}."""
        out = []
        for c, a, b in self.clips_of(track, "AudioClip"):
            if _v(c, "Disabled", False):
                continue
            ref = c.find("SampleRef")
            f = self.find_file(ref)
            if not f:
                continue
            warped = bool(_v(c, "IsWarped", True))
            marks = sorted({(float(m.get("BeatTime", 0)), float(m.get("SecTime", 0))) for m in c.findall("WarpMarkers/WarpMarker")})
            marks = [m for i, m in enumerate(marks) if i == 0 or m[0] - marks[i - 1][0] > 1e-6]
            semis = _f(c, "PitchCoarse") + _f(c, "PitchFine") / 100
            gain = fxm.lin_db(_f(c, "SampleVolume", 1.0))
            repitch = int(_f(c, "WarpMode")) == 3
            ps = self.pieces(c, a, b)
            first = len(out)
            for t0, t1, p in ps:
                if not warped:
                    k = 2 ** (semis / 12)            # sin warp, el tono cambia con la velocidad
                    out.append(dict(file=f, start=t0 * self.spb, length=(t1 - t0) * self.spb, at=p * self.spb, speed=k,
                                    semitones=semis, gain_db=gain))
                    continue
                for q0, q1, sec, rate in self.segments(marks, p, p + t1 - t0):
                    speed = rate / self.spb          # segundos del archivo por segundo del proyecto
                    st = 12 * math.log2(max(speed, 1e-3)) if repitch else semis
                    out.append(dict(file=f, start=(t0 + q0 - p) * self.spb, length=(q1 - q0) * self.spb, at=sec, speed=speed,
                                    semitones=st, gain_db=gain))
            new = out[first:]
            for x in new:
                x.update(fade_in=0.0, fade_out=0.0)
                if x["at"] < -1e-6:                  # el clip empieza antes que el audio: silencio
                    cut = min(x["length"], -x["at"] / max(x["speed"], 1e-3))
                    x["start"], x["length"], x["at"] = x["start"] + cut, x["length"] - cut, 0.0
            if new and _v(c, "Fade", True):
                new[0]["fade_in"] = _f(c, "Fades/FadeInLength") * self.spb
                new[-1]["fade_out"] = _f(c, "Fades/FadeOutLength") * self.spb
        return [x for x in out if x["length"] > .005 and x["start"] >= 0]

    @staticmethod
    def segments(marks, a, b):
        """Tramos de velocidad constante de [a, b] (negras del clip): [(a, b, segundo del archivo, segundos por negra)]."""
        if len(marks) < 2:
            b0, s0 = marks[0] if marks else (0.0, 0.0)
            return [(a, b, s0 + (a - b0) * .5, .5)]
        rates = [(marks[i + 1][1] - marks[i][1]) / (marks[i + 1][0] - marks[i][0]) for i in range(len(marks) - 1)]
        # tramos seguidos con (casi) la misma velocidad son uno
        seg = []
        for (m, n, r) in zip(marks, marks[1:], rates):
            if seg and abs(r / max(seg[-1][3], 1e-9) - 1) < 1e-4:
                seg[-1][1] = n[0]
            else:
                seg.append([m[0], n[0], m[1], r])
        seg[0][2] -= (seg[0][0] + 1e9) * seg[0][3]   # el primero y el último siguen hasta el infinito
        seg[0][0] = -1e9
        seg[-1][1] = 1e9
        out = []
        for x0, x1, s, r in seg:
            lo, hi = max(a, x0), min(b, x1)
            if hi - lo > 1e-6 and r > 0:
                out.append((lo, hi, s + (lo - x0) * r, r))
        return out

    def midi_notes(self, track):
        out = []
        for c, a, b in self.clips_of(track, "MidiClip"):
            if _v(c, "Disabled", False):
                continue
            notes = []
            for k in c.findall("Notes/KeyTracks/KeyTrack"):
                key = int(_f(k, "MidiKey", 60))
                for n in k.findall("Notes/MidiNoteEvent"):
                    if n.get("IsEnabled", "true") != "false":
                        notes.append((float(n.get("Time", 0)), float(n.get("Duration", .25)), key, float(n.get("Velocity", 100))))
            for t0, t1, p in self.pieces(c, a, b):
                for s, d, key, vel in notes:
                    if p - 1e-6 <= s < p + (t1 - t0) - 1e-6:
                        at = t0 + s - p
                        out.append([round(at, 6), round(max(1 / 64, min(d, t1 - at)), 6), key, max(1, min(127, round(vel)))])
        return sorted(out, key=lambda n: (n[0], n[2]))

    # ------------------------------------------------------------ dispositivos
    def devices(self, track):
        """Dispositivos de la pista en orden; los racks de una cadena se abren."""
        e = fxm.node(track, "DeviceChain/DeviceChain/Devices")
        return self._flat(list(e) if e is not None else [], _name(track))

    def _flat(self, devs, where):
        out = []
        for d in devs:
            if d.tag not in ("AudioEffectGroupDevice", "InstrumentGroupDevice", "MidiEffectGroupDevice"):
                out.append(d)
                continue
            branches = d.findall("Branches/*")
            if len(branches) > 1:
                self.notes.append(f"{where}: un rack tenía {len(branches)} cadenas en paralelo; entra la primera")
            if branches:
                inner = []
                for x in branches[0].findall("DeviceChain/*/Devices/*"):
                    if not _v(d, "On", True):
                        on = x.find("On/Manual")
                        if on is not None:
                            on.set("Value", "false")
                    inner.append(x)
                out += self._flat(inner, where)
        return out

    def chain(self, track, devs, auto=True):
        fx = []
        for d in devs:
            on = bool(_v(d, "On", True))
            if d.tag in ("PluginDevice", "Vst3PluginDevice", "AuPluginDevice"):
                p = self.plugin(d)
                if p:
                    fx.append({**p, "enabled": on})
                continue
            out = fxm.to_afo(d, self.bpm, self.catalog) if not d.tag.startswith("Midi") else None
            label = d.tag
            if out is None:
                self.count(self.lost, label)
                continue
            self.count(self.exact if all(e["exact"] for e in out) else self.close, label)
            for e in out:
                a = {}
                for tid, (pid, conv) in e["auto"].items():
                    pts = self.curve(track, tid, conv, *e["ranges"][pid]) if auto else []
                    if pts:
                        a[pid] = pts
                item = {"key": e["key"], "enabled": on, "values": e["values"], "automation": a}
                side = d.find("SideChain/RoutedInput/Routable/Target")
                if side is not None and _v(d, "SideChain/OnOff", False) and "Track." in (side.get("Value") or ""):
                    item["keyFrom"] = "als" + side.get("Value").split("Track.")[1].split("/")[0]
                fx.append(item)
        return fx

    def plugin(self, d, kind="vst3"):
        """Plugin VST3 instalado, con el ajuste que guardó Live; None (y dicho en el informe) si no está."""
        info = d.find("PluginDesc/Vst3PluginInfo")
        other = d.find("PluginDesc/VstPluginInfo")
        name = ""
        for i, k in ((info, "Name"), (other, "PlugName")):
            x = i.find(k) if i is not None else None
            if x is not None and not name:
                name = x.get("Value") or ""
        hit = next((p for p in self.plugins if str(p.get("name", "")).lower() == name.lower()), None) if name else None
        if hit is None:
            self.count(self.lost, f"Plugin {name or d.tag}")
            return None
        state = ""
        pre = info.find("Preset/Vst3Preset") if info is not None else None
        if pre is not None:
            proc, ctl = (_hex(pre.find(k)) for k in ("ProcessorState", "ControllerState"))
            if proc:
                state = juce_state(proc, ctl)
        self.count(self.exact if state else self.close, name)
        return {"key": "vst3", "plugin": hit["id"], "name": hit["name"], "state": state}

    def instrument(self, devs):
        """(tipo de pista, cfg, notas que cambian de número) del primer instrumento de la pista."""
        cfg = {"v": 0, "vel": 70, "bri": 50, "rev": 0}
        for d in devs:
            if d.tag in SAMPLERS:
                part = next(d.iter("MultiSamplePart"), None)
                f = self.find_file(part.find("SampleRef")) if part is not None else ""
                if f:
                    self.count(self.close, d.tag)
                    return "inst", {**cfg, "v": 11, "smpFile": f, "smRoot": int(_f(part, "RootKey", 60))}, None
                self.count(self.lost, d.tag)
                return "inst", {**cfg, "v": 11}, None
            if d.tag == "DrumGroupDevice":
                return self.drum_rack(d)
            if d.tag in INSTR:
                self.count(self.close, d.tag)
                return ("drum", {"vol": 80, "tun": 50, "sw": 0}, None) if INSTR[d.tag] == 2 else ("inst", {**cfg, "v": INSTR[d.tag]}, None)
            if d.tag in ("PluginDevice", "Vst3PluginDevice") and (d.find("PluginDesc/Vst3PluginInfo") is not None or d.find("PluginDesc/VstPluginInfo") is not None):
                p = self.plugin(d)
                if p:
                    return "inst", {**cfg, "plugin": p["plugin"], "pluginName": p["name"], "pluginState": p["state"]}, None
                return "inst", cfg, None
        return "inst", cfg, None

    def drum_rack(self, d):
        pads = {}
        for b in d.findall("Branches/DrumBranch"):
            note = 128 - int(_f(b, "BranchInfo/ReceivingNote", 92))
            part = next(b.iter("MultiSamplePart"), None)
            f = self.find_file(part.find("SampleRef")) if part is not None else ""
            if f:
                pads[note] = f
        order = sorted(pads)[:8]
        if len(pads) > 8:
            self.notes.append(f"Un Drum Rack tenía {len(pads)} sonidos: entran los 8 primeros")
        self.count(self.close, "DrumGroupDevice")
        smp = [pads[n] for n in order] + [""] * (8 - len(order))
        return "drum", {"vol": 80, "tun": 50, "sw": 0, "smp": smp}, {n: 36 + i for i, n in enumerate(order)}

    # ------------------------------------------------------------ pistas
    def mixer(self, t):
        m = fxm.node(t, "DeviceChain/Mixer")
        vol, pan = _f(m, "Volume", 1.0), _f(m, "Pan", 0.0)
        out = {"vol": _pos(fxm.lin_db(vol)), "pan": round(50 + pan * 50, 2), "mute": not _v(m, "Speaker", True)}
        ta = {"volume": self.curve(t, fxm.target(m, "Volume"), fxm.lin_db, -100, 6.2) if m is not None else [],
              "pan": self.curve(t, fxm.target(m, "Pan"), float, -1, 1) if m is not None else []}
        ta = {k: v for k, v in ta.items() if v}
        if ta:
            out["trackAuto"] = ta
        sends = []
        for i, h in enumerate(m.findall("Sends/TrackSendHolder") if m is not None else []):
            db = fxm.lin_db(_f(h, "Send", 0.0))
            if db > DB_OFF and i < len(self.returns):
                pre = i < len(self.pre) and self.pre[i]
                sends.append({"to": self.returns[i], "db": round(min(db, 6.0), 2), "pre": pre})
        if sends:
            out["sends"] = sends
        return out

    def convert(self) -> dict:
        tracks = list(self.set.findall("Tracks/*"))
        ts = self.envelope(self.master, fxm.target(fxm.node(self.master, "DeviceChain/Mixer"), "TimeSignature"), raw=True) \
            if self.master is not None else []
        code = int(ts[0][1]) if ts else int(_f(fxm.node(self.master, "DeviceChain/Mixer") if self.master is not None else None, "TimeSignature", 201))
        num, den = code % 99 + 1, 2 ** (code // 99)
        self.meter = num if 2 <= num <= 12 else 4
        if den != 4 or len(ts) > 1:
            self.notes.append(f"Compás {num}/{den}" + (" y otros después" if len(ts) > 1 else "") + f": se usa {self.meter}/4")
        self.returns = ["als" + t.get("Id", "") for t in tracks if t.tag == "ReturnTrack"]
        self.pre = [p.get("Value") == "true" for p in self.set.findall("SendsPre/SendPreBool")]
        self.session = self.scenes()
        groups = {t.get("Id"): t for t in tracks if t.tag == "GroupTrack"}
        kids: dict[str, list] = {}
        out = []
        for t in tracks:
            if t.tag not in ("AudioTrack", "MidiTrack", "ReturnTrack"):
                continue
            uid = "als" + t.get("Id", str(len(out)))
            d = {"uid": uid, "id": -1, "name": _name(t) or t.tag, "solo": False, "cfg": {}, "roll": {}, "pat": {}, "clips": [], **self.mixer(t)}
            devs = self.devices(t)
            if t.tag == "ReturnTrack":
                d.update(type="aux", fx=self.chain(t, devs))
                d.pop("sends", None)
            elif t.tag == "MidiTrack":
                kind, cfg, remap = self.instrument(devs)
                notes = self.midi_notes(t)
                if remap:
                    notes = [[s, n, remap[k], v] for s, n, k, v in notes if k in remap]
                d.update(type=kind, cfg=cfg, midi=notes, midiSrc=self.path.name)
                audio_fx, seen = [], False
                for x in devs:                       # los efectos van después del instrumento
                    if self.is_instrument(x):
                        seen = True
                    elif x.tag.startswith("Midi"):
                        self.count(self.lost, x.tag)
                    elif seen or x.tag in fxm.DEVICES or x.tag in fxm.SPECIAL:
                        audio_fx.append(x)
                d["fx"] = self.chain(t, audio_fx)
                if not notes:
                    self.notes.append(f"«{d['name']}» no tiene notas")
            else:
                clips = self.audio_clips(t)
                if not clips:
                    self.notes.append(f"«{d['name']}» no tiene audio: no entra")
                    continue
                d.update(type="audio", fx=self.chain(t, devs))
                self.put_audio(d, clips)
            gid, depth = str(int(_f(t, "TrackGroupId", -1))), 0
            while gid in groups and depth < 8:       # los grupos: sus efectos en cada hija, su fader en un VCA
                g = groups[gid]
                gdevs = self.devices(g)
                if gdevs:
                    d["fx"] = d["fx"] + self.chain(g, gdevs)
                kids.setdefault(gid, []).append(uid)
                if not _v(fxm.node(g, "DeviceChain/Mixer"), "Speaker", True):
                    d["mute"] = True
                gid, depth = str(int(_f(g, "TrackGroupId", -1))), depth + 1
            out.append(d)
        for gid, members in kids.items():
            if len(self.devices(groups[gid])) and len(members) > 1:
                self.notes.append(f"Los efectos del grupo «{_name(groups[gid])}» van en cada una de sus pistas")
        vcas = [{"name": _name(groups[g]) or "Grupo", "pos": _pos(fxm.lin_db(_f(fxm.node(groups[g], "DeviceChain/Mixer"), "Volume", 1.0))),
                 "members": m} for g, m in kids.items()]
        uids = {d["uid"] for d in out}
        for d in out:
            for f in d["fx"]:
                if f.get("keyFrom") and f["keyFrom"] not in uids:
                    f.pop("keyFrom")
            d["sends"] = [s for s in d.get("sends", []) if s["to"] in uids]
        end = 0.0
        for d in out:
            end = max([end] + [c["start"] + c["length"] for c in d.get("aclips", [])] + [(n[0] + n[1]) * self.spb for n in d.get("midi", [])])
        tr = self.set.find("Transport")
        ls, ln = _f(tr, "LoopStart") * self.spb, _f(tr, "LoopLength", 16) * self.spb
        marks = sorted((_f(x, "Time") * self.spb, (x.find("Name").get("Value") if x.find("Name") is not None else "") or "Sección")
                       for x in self.set.findall("Locators/Locators/Locator"))
        markers = [{"start": round(a, 4), "end": round(b, 4), "label": n}
                   for (a, n), b in zip(marks, [m[0] for m in marks[1:]] + [max(end, marks[-1][0] + 1) if marks else 0])]
        mm = self.mixer(self.master) if self.master is not None else {"vol": 70}
        doc = {"format": project.FORMAT, "version": project.VERSION, "bpm": round(self.bpm, 2), "meter": self.meter,
               "loop": {"on": bool(_v(tr, "LoopOn", False)), "start": round(ls, 4), "end": round(ls + ln, 4)},
               "markers": markers, "chords": [], "vcas": vcas, "tracks": out,
               "master": {"pos": mm["vol"], "drive": 0, "tone": 50, "limiter": False},
               "master_fx": self.chain(self.master, self.devices(self.master)) if self.master is not None else [],
               "bus_fx": [], "master_ceiling": -0.1}
        for f in doc["master_fx"]:
            f.pop("keyFrom", None)
        doc = project.locate(doc, self.path)
        doc["report"] = self.report(doc)
        return doc

    @staticmethod
    def is_instrument(x):
        return x.tag in INSTR or x.tag in SAMPLERS or x.tag in ("DrumGroupDevice", "InstrumentGroupDevice")

    def put_audio(self, d, clips):
        files = list(dict.fromkeys(c["file"] for c in clips))
        there = [f for f in files if Path(f).is_file()]
        starts = {f: 0.0 for f in files}
        if len(files) == 1:
            d["path"] = files[0]
        elif not there:
            d["path"] = files[0]
            clips = [c for c in clips if c["file"] == files[0]]
        else:
            try:
                d["path"], starts = self.reel(d["uid"], there) if len(there) > 1 else (there[0], starts)
            except Exception as exc:
                self.notes.append(f"«{d['name']}»: no se pudieron juntar sus audios ({exc})")
                d["path"], starts = there[0], {there[0]: 0.0}
                there = there[:1]
            clips = [c for c in clips if c["file"] in there]
        ac = []
        for c in clips:
            sp = min(max(c["speed"], .25), 4.0)
            if abs(sp - c["speed"]) > 1e-3:
                self.notes.append(f"«{d['name']}»: un clip iba a {c['speed']:.2f}× y se queda en {sp:g}×")
            ln = c["length"]
            fi = min(c["fade_in"], ln)
            ac.append({"start": round(c["start"], 6), "length": round(ln, 6), "offset": round((c["at"] + starts.get(c["file"], 0.0)) / sp, 6),
                       "gain_db": round(min(max(c["gain_db"], -60), 24), 3), "fade_in": round(fi, 6),
                       "fade_out": round(min(c["fade_out"], ln - fi), 6),
                       "speed": round(sp, 6) if abs(sp - 1) > 1e-4 else 1.0, "semitones": round(min(max(c["semitones"], -24), 24), 3)})
        d["aclips"] = sorted(ac, key=lambda c: c["start"])
        d["stem"] = True

    def report(self, doc):
        n = {k: sum(1 for d in doc["tracks"] if d["type"] == k) for k in ("audio", "inst", "drum", "aux")}
        return {"creator": self.root.get("Creator", ""), "bpm": doc["bpm"], "tracks": len(doc["tracks"]), "kinds": n,
                "exact": self.exact, "close": self.close, "lost": self.lost, "notes": list(dict.fromkeys(self.notes)),
                "missing": sorted(set(self.missing))}


def load(path, catalog, media, plugins=()) -> dict:
    return Importer(path, catalog, media, plugins).convert()


# ------------------------------------------------------------------ estado de un VST3
def _hex(e):
    try:
        return bytes.fromhex("".join((e.text or "").split())) if e is not None else b""
    except ValueError:
        return b""


_B64 = ".ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+"


def juce_b64(data: bytes) -> str:
    """El base64 propio de JUCE (`MemoryBlock::toBase64Encoding`): «tamaño.» y 6 bits por letra, el bajo primero."""
    n, acc, bits, out = len(data), 0, 0, []
    for b in data:
        acc |= b << bits
        bits += 8
        while bits >= 6:
            out.append(_B64[acc & 63])
            acc >>= 6
            bits -= 6
    if bits:
        out.append(_B64[acc & 63])
    return f"{n}." + "".join(out)


def juce_unb64(text: str) -> bytes:
    size, _, body = text.partition(".")
    acc, bits, out = 0, 0, bytearray()
    for ch in body:
        acc |= _B64.index(ch) << bits
        bits += 6
        if bits >= 8:
            out.append(acc & 255)
            acc >>= 8
            bits -= 8
    n = int(size)
    return bytes(out[:n]).ljust(n, b"\0")


def juce_state(component: bytes, controller: bytes = b"") -> str:
    """Estado de un VST3 tal como lo guarda el motor (JUCE): XML con las dos partes, en binario y en base64."""
    xml = "<?xml version=\"1.0\" encoding=\"UTF-8\"?> <VST3PluginState><IComponent>" + juce_b64(component) + "</IComponent>"
    if controller:
        xml += "<IEditController>" + juce_b64(controller) + "</IEditController>"
    xml = (xml + "</VST3PluginState>").encode()
    return juce_b64(struct.pack("<II", 0x21324356, len(xml)) + xml + b"\0")
