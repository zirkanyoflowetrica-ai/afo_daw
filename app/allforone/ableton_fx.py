"""Equivalencias entre los efectos de Ableton Live y los de AllForOne, en los dos sentidos.

Cada fila dice cómo se llama el parámetro en el XML de Live (`elemento`, con `/` si está dentro de otro), cómo se llama
en AFO y cómo se pasa de uno a otro. Solo está lo que se parece de verdad: lo demás se dice y no se inventa.
`exact` es falso cuando el efecto hace lo mismo pero su sonido (curva, ecos, color) no es el de Live.
"""
from __future__ import annotations

import math


def lin_db(x):
    return 20 * math.log10(max(float(x), 1e-5))


def db_lin(x):
    return 10 ** (float(x) / 20)


def _same(x):
    return float(x)


def _pct(x):
    return float(x) * 100


def _frac(x):
    return float(x) / 100


def _idx(table):
    """Lista de Live → posición en AFO (y al revés, la primera que coincida)."""
    return (lambda x: table[max(0, min(len(table) - 1, int(round(float(x)))))],
            lambda y: table.index(min(table, key=lambda t: abs(t - float(y)))))


_GLUE_ATT = _idx([0, 0, 1, 2, 3, 4, 5])
_GLUE_REL = _idx([0, 1, 2, 2, 3, 4, 2])
_SAT = _idx([0, 0, 1, 1, 2, 2, 1])
_midi_hz = (lambda m: 440 * 2 ** ((float(m) - 69) / 12), lambda f: 69 + 12 * math.log2(max(float(f), 1) / 440))
_unit = (_same, _same)
_db = (lin_db, db_lin)
_per = (_pct, _frac)
_sec = (lambda ms: float(ms) / 1000, lambda s: float(s) * 1000)
SIXT = [1, 2, 3, 4, 5, 6, 8, 16]                       # retardo de Live en semicorcheas
SYNC_BEATS = {1: 2.0, 2: 1.0, 3: .75, 4: .5, 5: .25, 6: 2 / 3}   # «sync» del Digital Delay en negras

# Live → (clave de AFO, exact, [(elemento de Live, parámetro de AFO, (a AFO, a Live))], valores fijos en AFO)
DEVICES = {
    "Compressor2": ("compressor", True, [
        ("Threshold", "threshold", _db), ("Ratio", "ratio", _unit), ("Attack", "attack", _unit), ("Release", "release", _unit),
        ("Knee", "knee", _unit), ("Gain", "makeup", _unit), ("DryWet", "mix", _per),
        ("Model", "detector", (lambda x: 1.0 if float(x) == 1 else 0.0, lambda y: int(y)))], {}),
    "GlueCompressor": ("glue", True, [
        ("Threshold", "threshold", _unit), ("Ratio", "ratio", _unit), ("Attack", "attack", _GLUE_ATT),
        ("Release", "release", _GLUE_REL), ("Makeup", "makeup", _unit), ("DryWet", "mix", _per)], {}),
    "Limiter": ("limiter", True, [("Gain", "input", _unit), ("Ceiling", "ceiling", _unit), ("Release", "release", _unit)], {}),
    "Gate": ("gate", True, [
        ("Threshold", "threshold", _db), ("Attack", "attack", _unit), ("Hold", "hold", _unit), ("Release", "release", _unit),
        ("Return", "hysteresis", _unit), ("Gain", "range", _unit)], {}),
    "Saturator": ("saturator", False, [
        ("PreDrive", "drive", _unit), ("Type", "character", _SAT), ("DryWet", "mix", _per), ("PostDrive", "output", _unit)], {}),
    "Reverb": ("space", False, [
        ("PreDelay", "predelay", _unit), ("DecayTime", "decay", _sec), ("DiffuseDelay", "diffusion", _per),
        ("ShelfHiFreq", "damping", _unit), ("RoomSize", "size", _unit), ("StereoSeparation", "width", _unit),
        ("MixDirect", "mix", _per)], {"mode": 1}),
    "AutoFilter": ("filtermotion", False, [
        ("Cutoff", "cutoff", _midi_hz),
        ("Resonance", "reso", (lambda x: float(x) / 1.25 * 100, lambda y: float(y) / 100 * 1.25))], {"lfo": 0, "env": 0, "mix": 100}),
    "Chorus2": ("chorus", False, [("Rate", "rate", _unit), ("Amount", "depth", _per), ("DryWet", "mix", _per)], {}),
    "Chorus": ("chorus", False, [("DryWet", "mix", _per)], {}),
    "PhaserNew": ("phaser", False, [("Modulation_Frequency", "rate", _unit), ("Feedback", "feedback", _per), ("DryWet", "mix", _per)], {}),
    "Phaser": ("phaser", False, [("DryWet", "mix", _per)], {}),
    "Flanger": ("flanger", False, [("DryWet", "mix", _per)], {}),
    "AutoPan": ("tremolo", False, [("Lfo/LfoAmount", "depth", _per), ("Lfo/Frequency", "rate", _unit)], {"mode": 1}),
    "Redux": ("bitcrusher", False, [("BitDepth", "bits", _unit)], {}),
    "Redux2": ("bitcrusher", False, [("BitDepth", "bits", _unit), ("SampleRate", "rate", _unit), ("DryWet", "mix", _per)], {}),
    "Overdrive": ("saturator", False, [("DryWet", "mix", _per)], {"drive": 12, "character": 0}),
    "Pedal": ("amp", False, [], {}),
    "Amp": ("amp", False, [], {}),
    "Tube": ("saturator", False, [("DryWet", "mix", _per)], {"character": 0}),
    "Echo": ("tapeecho", False, [("DryWet", "mix", _per), ("Feedback", "feedback", _per)], {}),
    "Vinyl": ("lofi", False, [], {}),
    "Spectrum": ("analyzer", True, [], {}),
    "SpectrumAnalyzer": ("analyzer", True, [], {}),
    "Tuner": ("tuner", True, [], {}),
    "MultibandDynamics": ("multiband", False, [
        ("SplitLowMid", "f1", _unit), ("SplitMidHigh", "f2", _unit), ("OutputGainLow", "gainL", _unit),
        ("OutputGainMid", "gainM", _unit), ("OutputGainHigh", "gainH", _unit)], {}),
    "FrequencyShifter": ("freqshift", False, [], {}),
    "Vocoder": ("vocoder", False, [], {}),
    "Resonator": ("resonator", False, [], {}),
    "Corpus": ("resonator", False, [], {}),
    "BeatRepeat": ("glitch", False, [], {}),
    "GrainDelay": ("granular", False, [], {}),
    "Cabinet": ("convolution", False, [], {"space": 6, "mix": 100}),
}
# Los que se escriben en un proyecto de Live (los demás se graban en audio con su sonido)
TO_LIVE = {"compressor": "Compressor2", "glue": "GlueCompressor", "limiter": "Limiter", "gate": "Gate", "saturator": "Saturator",
           "space": "Reverb", "eq": "Eq8", "lineareq": "Eq8", "gain": "StereoGain", "stereotool": "StereoGain", "delay": "Delay"}
SILENT = {"analyzer", "tuner", "oscilloscope", "phasemeter", "reference", "dither"}        # no cambian el sonido
EQ_SLOTS = {0: ("hpf",), 1: ("hpf",), 2: ("low",), 3: ("mid1", "mid2"), 4: ("mid1", "mid2"), 5: ("high",), 6: ("lpf",), 7: ("lpf",)}


# ---------------------------------------------------------------- Live → AFO
def node(dev, path):
    e = dev
    for p in path.split("/"):
        e = e.find(p) if e is not None else None
    return e


def value(dev, path, default=None):
    """Valor de un parámetro de Live: el de su `Manual`, o su propio `Value`."""
    e = node(dev, path)
    if e is None:
        return default
    m = e.find("Manual")
    v = (m if m is not None else e).get("Value")
    if v is None:
        return default
    if v in ("true", "false"):
        return v == "true"
    try:
        f = float(v)
        return f if math.isfinite(f) else default
    except ValueError:
        return v


def target(dev, path):
    """Id con el que la automatización de Live señala ese parámetro."""
    e = node(dev, path)
    t = e.find("AutomationTarget") if e is not None else None
    return int(t.get("Id")) if t is not None and t.get("Id") else 0


def _fx(key, values, auto=None, exact=True):
    return {"key": key, "values": values, "auto": auto or {}, "exact": exact}


def eq8(dev):
    """Eq Eight: ocho bandas repartidas en los EQ de AFO que hagan falta."""
    out = []

    def slot(names):
        for e in out:
            for n in names:
                if n not in e["used"]:
                    return e, n
        out.append({**_fx("eq", {}), "used": set()})
        return out[-1], names[0]

    exact = value(dev, "Mode", 0) in (0, False)                   # M/S o izquierda/derecha no se puede llevar
    for i in range(8):
        b = f"Bands.{i}/ParameterA"
        if not value(dev, b + "/IsOn", False):
            continue
        mode = int(value(dev, b + "/Mode", 3))
        f, g, q = value(dev, b + "/Freq", 1000.0), value(dev, b + "/Gain", 0.0), value(dev, b + "/Q", .71)
        e, n = slot(EQ_SLOTS.get(mode, ("mid1", "mid2")))
        e["used"].add(n)
        v, a = e["values"], e["auto"]
        tf = target(dev, b + "/Freq")
        if n in ("hpf", "lpf"):
            v[n] = f
            a[tf] = (n, _same)
            if n == "hpf":
                v["hpfSlope"] = 1 if mode == 0 else 0
            e["exact"] = e["exact"] and mode in (1, 6)
            continue
        v[n + "Freq"], v[n + "Gain"] = f, -18.0 if mode == 4 else g
        a[tf] = (n + "Freq", _same)
        if mode != 4:
            a[target(dev, b + "/Gain")] = (n + "Gain", _same)
        if n.startswith("mid"):
            v[n + "Q"] = q
            a[target(dev, b + "/Q")] = (n + "Q", _same)
        e["exact"] = e["exact"] and mode != 4 and (n.startswith("mid") or abs(q - .71) < .15)
    out = out or [_fx("eq", {})]
    out[-1]["values"]["output"] = value(dev, "GlobalGain", 0.0)
    for e in out:
        e.pop("used", None)
        e["exact"] = e["exact"] and exact
    return out


def utility(dev):
    """Utility: nivel, paneo, polaridad y mono en AFO Gain; anchura y graves en mono en Stereo Tool."""
    inv = [bool(value(dev, "PhaseInvertL", False)), bool(value(dev, "PhaseInvertR", False))]
    width, mono = value(dev, "StereoWidth", 1.0), bool(value(dev, "Mono", False))
    bass = value(dev, "BassMonoFrequency", 120.0) if value(dev, "BassMono", False) else 20.0
    gain = -100.0 if value(dev, "Mute", False) else value(dev, "Gain", 0.0)
    out = [_fx("gain", {"input": gain, "pan": value(dev, "Balance", 0.0) * 100, "polarity": 1 if all(inv) else 0, "mono": int(mono)},
               {target(dev, "Gain"): ("input", _same), target(dev, "Balance"): ("pan", _pct)}, gain >= -36)]
    if abs(width - 1) > 1e-3 or bass > 20 or inv[0] != inv[1]:
        out.append(_fx("stereotool", {"width": min(width, 2) * 100, "mono": bass},
                       {target(dev, "StereoWidth"): ("width", _pct)}, width <= 2 and inv[0] == inv[1]))
    return out


def delay(dev, bpm):
    sync = value(dev, "DelayLine_SyncL", True)
    sixt = SIXT[max(0, min(7, int(value(dev, "DelayLine_SyncedSixteenthL", 2))))]
    ms = sixt * 15000.0 / bpm if sync else value(dev, "DelayLine_TimeL", .375) * 1000
    on = value(dev, "Filter_On", False)
    f, bw = value(dev, "Filter_Frequency", 1000.0), value(dev, "Filter_Bandwidth", 8.0)
    beats = sixt / 4
    k = next((i for i, b in SYNC_BEATS.items() if sync and abs(b - beats) < 1e-3), 0)
    same = value(dev, "DelayLine_Link", True) or value(dev, "DelayLine_SyncedSixteenthR", 2) == value(dev, "DelayLine_SyncedSixteenthL", 2)
    return [_fx("delay", {"time": ms, "sync": k, "feedback": value(dev, "Feedback", .5) * 100,
                          "pingpong": int(bool(value(dev, "DelayLine_PingPong", False))), "ducking": 0,
                          "hp": f * 2 ** (-bw / 2) if on else 20.0, "lp": f * 2 ** (bw / 2) if on else 20000.0,
                          "mix": value(dev, "DryWet", .5) * 100},
                {target(dev, "Feedback"): ("feedback", _pct), target(dev, "DryWet"): ("mix", _pct)},
                bool(same) and not value(dev, "Modulation_AmountTime", 0.0))]


def eq3(dev):
    g = {k: max(-18.0, lin_db(value(dev, n, 1.0))) if value(dev, on, True) else -18.0
         for k, n, on in (("lowGain", "GainLo", "LowOn"), ("mid1Gain", "GainMid", "MidOn"), ("highGain", "GainHi", "HighOn"))}
    lo, hi = value(dev, "FreqLo", 250.0), value(dev, "FreqHi", 2500.0)
    return [_fx("eq", {**g, "lowFreq": lo, "highFreq": hi, "mid1Freq": math.sqrt(lo * hi), "mid1Q": .6}, exact=False)]


def channel_eq(dev):
    return [_fx("eq", {"hpf": 80.0 if value(dev, "HighpassOn", False) else 20.0, "lowFreq": 100.0,
                       "lowGain": lin_db(value(dev, "LowShelfGain", 1.0)), "mid1Freq": value(dev, "MidFrequency", 1500.0),
                       "mid1Gain": lin_db(value(dev, "MidGain", 1.0)), "mid1Q": .6, "highFreq": 5000.0,
                       "highGain": lin_db(value(dev, "HighShelfGain", 1.0)), "output": lin_db(value(dev, "Gain", 1.0))}, exact=False)]


SPECIAL = {"Eq8": eq8, "StereoGain": utility, "FilterEQ3": eq3, "ChannelEq": channel_eq}


def to_afo(dev, bpm: float, catalog: dict):
    """Efectos de AFO que hacen lo que ese dispositivo de Live, o None si no lo hay.
    Cada uno: key, values, auto {id de automatización: (parámetro, conversión)}, exact."""
    if dev.tag == "Delay":
        out = delay(dev, bpm)
    elif dev.tag in SPECIAL:
        out = SPECIAL[dev.tag](dev)
    elif dev.tag in DEVICES:
        key, exact, rows, fixed = DEVICES[dev.tag]
        vals, auto = dict(fixed), {}
        for live, afo, (to, _) in rows:
            v = value(dev, live)
            if isinstance(v, bool):
                v = float(v)
            if isinstance(v, float):
                vals[afo] = to(v)
            auto[target(dev, live)] = (afo, to)
        out = [_fx(key, vals, auto, exact)]
        if dev.tag == "Compressor2" and value(dev, "Model", 0) == 2:
            out[0]["exact"] = False                              # «Expand» no existe en el compresor de AFO
        if dev.tag == "AutoFilter":
            t = int(value(dev, "LegacyFilterType", value(dev, "FilterType", 0)) or 0)
            out[0]["values"]["type"] = {0: 0, 1: 2, 2: 1}.get(t, 1)
    else:
        return None
    for e in out:
        ps = {p["id"]: p for p in catalog[e["key"]]["params"]}
        full = {p["id"]: p["def"] for p in ps.values()}
        for k, v in e["values"].items():
            lo, hi = ps[k]["min"], ps[k]["max"]
            if v < lo - 1e-4 or v > hi + 1e-4:
                e["exact"] = False
            full[k] = min(max(float(v), lo), hi)
        e["values"] = full
        e["auto"] = {t: x for t, x in e["auto"].items() if t}
        e["ranges"] = {k: (p["min"], p["max"]) for k, p in ps.items()}
    return out


# ---------------------------------------------------------------- AFO → Live
def eq_bands(key, v):
    """Bandas de Eq Eight de un EQ de AFO; `src` dice qué parámetro de AFO mueve cada valor."""
    out = []

    def add(mode, f, g=0.0, q=.7071, **src):
        out.append({"mode": mode, "Freq": f, "Gain": g, "Q": q, "src": src})
    if v.get("hpf", 20) > 20.5:
        add(1, v["hpf"], Freq="hpf")
        if v.get("hpfSlope", 0) >= .5:
            add(1, v["hpf"], Freq="hpf")
    add(2, v["lowFreq"], v["lowGain"], Freq="lowFreq", Gain="lowGain")
    for n in (("mid",) if key == "lineareq" else ("mid1", "mid2")):
        add(3, v[n + "Freq"], v[n + "Gain"], v[n + "Q"], Freq=n + "Freq", Gain=n + "Gain", Q=n + "Q")
    add(5, v["highFreq"], v["highGain"], Freq="highFreq", Gain="highGain")
    if v.get("lpf", 20000) < 19900:
        add(6, v["lpf"], Freq="lpf")
    return out


def to_live(fx: dict, bpm: float):
    """Dispositivo de Live para un efecto de AFO: (nombre, [(elemento, valor, parámetro de AFO, conversión)]) o None.
    Para Eq8, la lista son las bandas de `eq_bands`."""
    key, v = fx["key"], fx.get("values") or {}
    tag = TO_LIVE.get(key)
    if tag is None or fx.get("keyFrom"):
        return None
    if key in ("compressor", "glue", "limiter", "gate", "saturator", "space"):
        return tag, [(live, conv(v[afo]), afo, conv) for live, afo, (_, conv) in DEVICES[tag][2] if afo in v]
    if key in ("eq", "lineareq"):
        return tag, eq_bands(key, v)
    if key == "gain":
        pol, o = v.get("polarity", 0) >= .5, v.get("output", 0)
        return tag, [("Gain", v.get("input", 0) + o, "input", lambda x: float(x) + o), ("Balance", v.get("pan", 0) / 100, "pan", _frac),
                     ("PhaseInvertL", pol, "", None), ("PhaseInvertR", pol, "", None), ("Mono", v.get("mono", 0) >= .5, "", None)]
    if key == "stereotool":
        if v.get("rotate") or v.get("swap") or v.get("mid") or v.get("side"):
            return None
        return tag, [("StereoWidth", v.get("width", 100) / 100, "width", _frac), ("BassMono", v.get("mono", 20) > 20.5, "", None),
                     ("BassMonoFrequency", min(max(v.get("mono", 120), 50), 500), "", None)]
    if key == "delay":
        if v.get("ducking", 0) > 0:
            return None
        beats = SYNC_BEATS.get(int(round(v.get("sync", 0))))
        sixt = round(beats * 4) if beats and abs(beats * 4 - round(beats * 4)) < 1e-6 else 0
        ok = sixt in SIXT
        ms = beats * 60000 / bpm if beats else v["time"]
        hp, lp = max(v.get("hp", 20), 20), v.get("lp", 20000)
        lp = max(lp, hp * 1.5)
        n = SIXT.index(sixt) if ok else 3
        sec = min(max(ms / 1000, .001), 5)
        return tag, [("DelayLine_Link", True, "", None), ("DelayLine_PingPong", v.get("pingpong", 0) >= .5, "", None),
                     ("DelayLine_SyncL", ok, "", None), ("DelayLine_SyncR", ok, "", None),
                     ("DelayLine_TimeL", sec, "", None), ("DelayLine_TimeR", sec, "", None),
                     ("DelayLine_SyncedSixteenthL", n, "", None), ("DelayLine_SyncedSixteenthR", n, "", None),
                     ("Feedback", v.get("feedback", 35) / 100, "feedback", _frac), ("Filter_On", hp > 25 or lp < 19000, "", None),
                     ("Filter_Frequency", min(max(math.sqrt(hp * lp), 50), 18000), "", None),
                     ("Filter_Bandwidth", min(max(math.log2(lp / hp), .5), 9), "", None),
                     ("DryWet", v.get("mix", 30) / 100, "mix", _frac)]
    return None
