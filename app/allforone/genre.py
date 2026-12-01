"""Género de la canción, por medidas propias de sus pistas (GEN-01). Sin modelos ni descargas: los de género que
existen (Essentia, MERT) no permiten uso comercial, y aquí se tienen las pistas separadas, que dicen más.

Se miden el dibujo de bombo y caja en dos compases, los platos (cuántos y con redobles), el tempo con su mitad y
su doble, cuánto suena y cuánto dura el grave, qué instrumentos llevan la música y si la voz canta o habla. Cada
género dice qué espera de cada medida; gana el que más se cumple. Si la persona ya dijo el estilo al crear la
base, manda. La confianza baja cuando faltan datos o dos géneros empatan: entonces se dice.
"""
from __future__ import annotations

import math

import numpy as np

from .analysis import HOP, SR, detect_tempo, read_mono

DRUMS = {"Drums", "Kick", "Snare", "Hi-hat", "Overheads / Platillos", "Toms", "Percusion"}
VOICES = {"Voz principal", "Voz doble", "Coros", "Voz de apoyo (_B)", "Voz lateral (_L/_R)"}
GUITARS = {"Guitarra acustica", "Guitarra lead / solo", "Guitarra ritmica"}
SURE = 0.55                                  # por debajo, la confianza no basta para decidir sin avisar

# Estilos que no son rap o trap: mismo formato que las plantillas de la mezcla (que se usan sin modificar)
EXTRA = {
    "pop": {"name": "Pop · claro y cercano", "tag": "voz al frente · estribillo ancho", "intent": "La voz manda y el estribillo se abre.",
            "voice": "Voz muy presente y estable; dobles anchos en el estribillo.", "low": "Bombo y bajo definidos, sin exceso de subgrave.",
            "melody": "Un gancho por sección; el resto acompaña.", "space": "Reverb corta en la estrofa y más larga en el estribillo.",
            "checks": ["Letra clara a volumen bajo", "El estribillo crece sin subir el master"],
            "bias": {"Voz principal": .50, "Kick": .15, "Snare": .15, "Pad / Cuerdas": -.25}},
    "rnb": {"name": "R&B · suave y cálido", "tag": "voz íntima · graves redondos", "intent": "Calor y detalle; nada áspero.",
            "voice": "Voz cercana con armonías por detrás.", "low": "Bajo redondo y continuo.", "melody": "Teclados cálidos y guitarras limpias.",
            "space": "Salas oscuras y ecos cortos.", "checks": ["Sibilancia suave", "Armonías detrás de la principal"],
            "bias": {"Voz principal": .40, "Bajo": .20, "Piano": .10, "Hi-hat": -.25}},
    "reggaeton": {"name": "Reguetón · dembow", "tag": "dembow · bajo corto · voz clara", "intent": "El dembow y la voz mandan.",
                  "voice": "Voz seca y clara con ecos al final de frase.", "low": "Bombo firme y bajo que no lo pise.",
                  "melody": "Melodía sencilla que deja hueco a la caja.", "space": "Ecos a tempo; poca reverb.",
                  "checks": ["El dembow se oye en el móvil", "Voz por delante de la caja"],
                  "bias": {"Kick": .35, "Snare": .30, "Voz principal": .35, "Percusion": .15, "Pad / Cuerdas": -.35}},
    "electronica": {"name": "Electrónica · pista de baile", "tag": "bombo a negras · energía", "intent": "Bombo y bajo empujan; el resto respira con ellos.",
                    "voice": "Voz como un instrumento más, clara en las subidas.", "low": "Bombo delante del bajo y graves en mono.",
                    "melody": "Sintetizadores anchos que dejan el centro libre.", "space": "Reverbs largas en subidas y cortas en el golpe.",
                    "checks": ["Graves en mono", "El golpe llega con fuerza tras la subida"],
                    "bias": {"Kick": .50, "Bajo": .20, "Teclados / Synth": .20}},
    "rock": {"name": "Rock · banda", "tag": "guitarras · batería viva", "intent": "Banda en directo: pegada y guitarras anchas.",
             "voice": "Voz dentro de la banda, no flotando encima.", "low": "Bajo con cuerpo que pega guitarra y bombo.",
             "melody": "Guitarras a los lados, solo al centro.", "space": "La sala de la batería manda.",
             "checks": ["La batería conserva su pegada", "Las guitarras no tapan la voz"],
             "bias": {"Guitarra ritmica": .30, "Snare": .30, "Kick": .15, "Voz principal": .10}},
    "balada": {"name": "Balada · acústica", "tag": "voz y acompañamiento · dinámica", "intent": "Emoción y dinámica; poca compresión.",
               "voice": "Voz natural con respiraciones.", "low": "Grave discreto.", "melody": "Piano o guitarra sostienen la voz.",
               "space": "Sala natural y larga.", "checks": ["La dinámica se conserva", "Nada brilla de más"],
               "bias": {"Voz principal": .45, "Piano": .15, "Guitarra acustica": .15, "Pad / Cuerdas": -.10}},
}

# Estilo con que se creó la base (compositor) → género
FROM_STYLE = {"Trap": "trap_melodico", "Reguetón": "reggaeton", "Hip hop": "boom_bap", "Lo-fi": "boom_bap", "Pop": "pop", "R&B": "rnb",
              "Rock": "rock", "Electrónica": "electronica", "House": "electronica", "Funk": "rnb", "Jazz": "balada",
              "Ambient": "balada", "Cinemático": "balada"}
# …y al revés: el estilo que el compositor propone para una canción de ese género
TO_STYLE = {"pop": "Pop", "rnb": "R&B", "reggaeton": "Reguetón", "electronica": "Electrónica", "rock": "Rock", "boom_bap": "Hip hop",
            "rap_moderno": "Hip hop", "balada": "Libre"}


def to_style(key: str) -> str:
    return TO_STYLE.get(key, "Trap" if key else "")


def install(profiles: dict, notes: dict) -> None:
    """Añade los estilos de arriba a las plantillas cargadas (mixer_v42 no se modifica)."""
    for k, v in EXTRA.items():
        profiles.setdefault(k, v)
        notes.setdefault(k, {})


# ---------------------------------------------------------------------------------------------- dibujos (2 compases)
def _steps(kick: dict, snare: dict):
    def arr(d):
        a = np.zeros(32)
        for s, v in d.items():
            a[s] = v
            if s < 16 and s + 16 not in d:
                a[s + 16] = v
        return a
    return arr(kick), arr(snare)


PATTERNS = {
    "negras": _steps({0: 1, 4: 1, 8: 1, 12: 1}, {4: 1, 12: 1}),
    "backbeat": _steps({0: 1, 8: .8, 10: .5}, {4: 1, 12: 1}),
    "boombap": _steps({0: 1, 7: .5, 10: .9}, {4: 1, 12: 1}),
    "medio": _steps({0: 1, 6: .4, 10: .5, 3: .3}, {8: 1}),
    "drill": (_steps({0: 1, 6: .5}, {})[0] + np.eye(32)[19] * .6, np.eye(32)[8] + np.eye(32)[28]),
    "dembow": _steps({0: 1, 4: .8, 8: 1, 12: .8}, {3: 1, 6: 1, 11: 1, 14: 1}),
}

# Género: (tempos, dibujos, {medida: (valor esperado, tolerancia, peso)})
GENRES = {
    "trap_oscuro":   ((125, 150), ("medio",), {"sub": (.75, .25, 1), "sustain": (.7, .3, 1), "rolls": (.25, .2, 1), "hats": (2.6, 1.2, .6), "synth": (.6, .4, .4), "guitar": (0, .4, 1.4), "sung": (.45, .3, .4), "bright": (.05, .05, .7)}),
    "trap_melodico": ((125, 165), ("medio",), {"sub": (.7, .25, 1), "sustain": (.7, .3, .8), "rolls": (.2, .2, .8), "hats": (2.4, 1.2, .6), "guitar": (.1, .4, 1.2), "sung": (.75, .25, 1), "bright": (.12, .07, .6)}),
    "trap_latino":   ((80, 100), ("medio", "dembow"), {"sub": (.7, .25, 1), "sustain": (.65, .3, .7), "perc": (.2, .2, .8), "hats": (2.6, 1.2, .5), "sung": (.6, .3, .5)}),
    "rage_hypertrap": ((145, 180), ("medio",), {"sub": (.7, .3, .6), "sustain": (.7, .3, .6), "rolls": (.2, .2, .6), "synth": (.85, .3, 1), "dense": (7.5, 2.5, 1.2), "bright": (.2, .1, .8)}),
    "drill":         ((136, 150), ("drill",), {"sub": (.75, .25, .9), "sustain": (.65, .3, .6), "hats": (1.6, .8, .6), "sung": (.15, .25, .7)}),
    "rap_moderno":   ((75, 105), ("backbeat", "boombap"), {"sub": (.55, .25, .7), "sustain": (.5, .3, .5), "sung": (.1, .2, 1.2), "words": (4.5, 1.5, .6), "synth": (.5, .4, .4)}),
    "boom_bap":      ((78, 98), ("boombap", "backbeat"), {"sub": (.3, .25, .9), "sustain": (.35, .25, .7), "rolls": (0, .15, .7), "sung": (.1, .3, .6), "words": (4.5, 1.8, .6), "keys": (.35, .35, .5), "bright": (.06, .06, .5)}),
    "guitar_trap":   ((120, 165), ("medio",), {"sub": (.7, .25, .9), "sustain": (.65, .3, .7), "guitar": (.7, .35, 2.4), "rolls": (.2, .2, .6), "sung": (.65, .3, .6)}),
    "minimal_trap":  ((125, 150), ("medio",), {"sub": (.8, .2, 1), "sustain": (.5, .3, .6), "layers": (1, .9, 1.4), "guitar": (0, .35, .8), "hats": (2, 1, .5)}),
    "pop":           ((95, 130), ("backbeat", "negras"), {"sub": (.3, .25, .7), "sustain": (.5, .3, .4), "rolls": (0, .15, .6), "sung": (.85, .25, 1), "words": (3, 1.8, .4), "bright": (.16, .08, .6), "guitar": (.2, .4, .8), "layers": (6, 3, .4)}),
    "rnb":           ((60, 95), ("backbeat", "medio"), {"sub": (.5, .25, .6), "sustain": (.55, .3, .5), "sung": (.85, .25, 1), "keys": (.4, .35, .6), "words": (2.5, 1.5, .8), "guitar": (.15, .4, .8), "bright": (.06, .05, .6), "rolls": (.05, .15, .4)}),
    "reggaeton":     ((85, 105), ("dembow",), {"sub": (.5, .3, .5), "sustain": (.4, .3, .5), "sung": (.55, .35, .4), "perc": (.2, .25, .3)}),
    "electronica":   ((116, 150), ("negras",), {"sub": (.4, .3, .4), "synth": (.75, .35, .8), "guitar": (0, .35, .8), "sustain": (.6, .4, .3), "dense": (9, 3, .4)}),
    "rock":          ((90, 180), ("backbeat",), {"sub": (.15, .2, .9), "guitar": (.7, .3, 1.6), "rolls": (0, .15, .5), "dense": (10, 3, .3), "sung": (.6, .35, .3)}),
    "balada":        ((50, 110), (), {"drums": (0, .25, 1.6), "sung": (.85, .25, .8), "keys": (.5, .4, .5), "sub": (.12, .2, .6), "layers": (2, 2, .4)}),
}


def _flux(y: np.ndarray, bands) -> list[np.ndarray]:
    """Ataques por banda: cuánto sube el nivel (en log) de un cuadro al siguiente."""
    import librosa
    S = np.abs(librosa.stft(y, n_fft=1024, hop_length=HOP // 2)) ** 2
    f = librosa.fft_frequencies(sr=SR, n_fft=1024)
    out = []
    for lo, hi in bands:
        e = np.sqrt(S[(f >= lo) & (f < hi)].sum(axis=0))
        e = e / (np.percentile(e, 99) + 1e-9)
        out.append(np.maximum(np.diff(e, prepend=e[:1]), 0.0))
    return out


FR = SR / (HOP // 2)


def _hits(flux: np.ndarray, gap: float = 0.04) -> np.ndarray:
    """Segundos de los ataques claros."""
    from scipy.signal import find_peaks
    if flux.size < 8 or flux.max() <= 0:
        return np.zeros(0)
    top = np.percentile(flux[flux > 0], 98)
    p, _ = find_peaks(flux, height=.22 * top, distance=max(1, int(gap * FR)))
    return p / FR


def _bars(hits: np.ndarray, weights: np.ndarray, bpm: float, offset: float) -> np.ndarray:
    step = 15.0 / bpm
    pos = (hits - offset) / step
    k = np.round(pos)
    keep = np.abs(pos - k) < .35
    out = np.zeros(32)
    np.add.at(out, k[keep].astype(int) % 32, weights[keep])
    return out


def _corr(a, b) -> float:
    n = math.sqrt(float((a * a).sum() * (b * b).sum()))
    return float((a * b).sum() / n) if n > 0 else 0.0


def pattern_scores(kick: np.ndarray, snare: np.ndarray, bpm: float) -> dict[str, float]:
    """Parecido (0–1) de los golpes con cada dibujo, en la mejor colocación del compás."""
    if bpm <= 0 or len(kick) + len(snare) < 8:
        return {}
    step = 15.0 / bpm
    allh = np.concatenate([kick, snare])
    phases = np.linspace(0, step, 12, endpoint=False)
    off = max(phases, key=lambda p: float(np.cos(2 * np.pi * (allh - p) / step).sum()))
    k, s = (_bars(h, np.ones(len(h)), bpm, off) for h in (kick, snare))
    out = {}
    for name, (tk, ts) in PATTERNS.items():
        out[name] = max(.4 * _corr(np.roll(k, r), tk) + .6 * _corr(np.roll(s, r), ts) for r in range(32))
    return out


def voice_features(y: np.ndarray) -> dict:
    """`sung`: cuánto de la voz son notas sostenidas (cantada ≈ 1, hablada ≈ 0); `words`: sílabas por segundo."""
    import librosa
    y = y[: SR * 60]
    if y.size < SR * 3 or np.abs(y).max() < 1e-3:
        return {}
    hop = 256
    f0 = librosa.yin(y, fmin=70, fmax=900, sr=SR, frame_length=1024, hop_length=hop)
    rms = librosa.feature.rms(y=y, frame_length=1024, hop_length=hop)[0][: len(f0)]
    on = rms > .12 * np.percentile(rms, 98)
    if on.sum() < 60:
        return {}
    st = 12 * np.log2(np.maximum(f0, 1.0) / 55.0)
    # firme: el tono se mueve menos de 0,8 semitonos en un cuarto de segundo (el vibrato cabe; el habla, que cae, no)
    w = max(3, int(.25 * SR / hop))
    steady = np.zeros(len(st), bool)
    for i in range(0, len(st) - w, 2):
        seg = st[i:i + w]
        if on[i:i + w].all() and np.percentile(seg, 90) - np.percentile(seg, 10) < .8:
            steady[i:i + w] = True
    sung = float(steady[on].mean())
    env = librosa.onset.onset_strength(y=y, sr=SR, hop_length=hop)
    n = len(librosa.onset.onset_detect(onset_envelope=env, sr=SR, hop_length=hop))
    return {"sung": min(1.0, sung / .55), "words": float(n / max(on.sum() * hop / SR, 1e-6))}


def features(stems: list[dict], bpm: float = 0.0) -> dict:
    """Medidas de la canción. `stems`: [{path, kind}]. `bpm`: el del proyecto (0 = se detecta)."""
    f: dict = {}
    sums: dict[str, np.ndarray | None] = {"drums": None, "bass": None, "music": None}
    power: dict[str, float] = {}
    voice, layers = None, 0
    lead = [s for s in stems if s.get("kind") == "Voz principal"] or [s for s in stems if s.get("kind") == "Voz doble"]
    for s in stems:
        kind = s.get("kind") or "Otro"
        if kind in VOICES:
            continue
        try:
            y = read_mono(s["path"], max_seconds=90)
        except Exception:
            continue
        p = float(np.mean(y ** 2)) if y.size else 0.0
        if p < 1e-9:
            continue
        power[kind] = power.get(kind, 0.0) + p
        group = "drums" if kind in DRUMS else "bass" if kind == "Bajo" else "music"
        layers += group == "music"
        a = sums[group]
        if a is None:
            sums[group] = y
        else:
            n = max(a.size, y.size)
            sums[group] = np.pad(a, (0, n - a.size)) + np.pad(y, (0, n - y.size))
    for s in lead[:3]:                       # la primera que canta de verdad
        try:
            v = voice_features(read_mono(s["path"], max_seconds=90))
        except Exception:
            v = {}
        if v:
            voice = v
            break
    f.update(voice or {})
    parts = [a for a in sums.values() if a is not None]
    if not parts:
        return f
    n = max(a.size for a in parts)
    mix = sum(np.pad(a, (0, n - a.size)) for a in parts)
    total = sum(power.values())
    known = sum(v for k, v in power.items() if k not in ("Otro", "FX"))
    music = sum(v for k, v in power.items() if k not in DRUMS and k not in ("Bajo", "FX")) or 1e-12
    if known > .6 * total:
        f["drums"] = min(1.0, sum(power.get(k, 0.0) for k in DRUMS) / total * 3)
        f["perc"] = min(1.0, power.get("Percusion", 0.0) / total * 10)
        f["guitar"] = sum(power.get(k, 0.0) for k in GUITARS) / music
        f["keys"] = power.get("Piano", 0.0) / music
        f["synth"] = (power.get("Teclados / Synth", 0.0) + power.get("Pad / Cuerdas", 0.0)) / music
        f["layers"] = float(layers)
    # tempo: el del proyecto o el que se oye, siempre con su mitad y su doble
    drums = sums["drums"] if sums["drums"] is not None else mix
    found = detect_tempo(drums)
    base = float(bpm) if 40 <= (bpm or 0) <= 260 else found["bpm"]
    f["bpm"] = base
    f["tempos"] = [b for b in (base / 2, base, base * 2) if 55 <= b <= 190]
    kick, snare, hat = _flux(drums, ((35, 115), (1500, 4500), (7000, 11000)))
    kh, sh, hh = _hits(kick, .09), _hits(snare, .09), _hits(hat)
    # El plato también pega en la banda de la caja: cuenta como caja lo que además trae cuerpo
    if sums["drums"] is not None:
        strong = snare[np.minimum((sh * FR).astype(int), len(snare) - 1)] if len(sh) else np.zeros(0)
        sh = sh[strong > .5 * np.percentile(strong, 90)] if len(sh) else sh
        f["patterns"] = {b: pattern_scores(kh, sh, b) for b in f["tempos"]}
        secs = max(drums.size / SR, 1e-6)
        if len(hh) > 8:
            f["hat_rate"] = len(hh) / secs
            d = np.diff(hh)
            f["rolls"] = float((d < .085).mean())
    # grave: subgrave frente al resto del grave, y cuánto tiempo suena
    from scipy.signal import butter, sosfiltfilt
    low = sums["bass"] if sums["bass"] is not None else mix
    sub = sosfiltfilt(butter(4, [25, 62], "bandpass", fs=SR, output="sos"), low)
    body = sosfiltfilt(butter(4, [62, 250], "bandpass", fs=SR, output="sos"), low)
    ps, pb = float(np.mean(sub ** 2)), float(np.mean(body ** 2))
    if ps + pb > 1e-9:
        f["sub"] = ps / (ps + pb)
        k = int(.05 * SR)
        e = np.sqrt(np.mean(low[: low.size // k * k].reshape(-1, k) ** 2, axis=1))
        f["sustain"] = float((e > .12 * np.percentile(e, 98)).mean())
    if sums["music"] is not None:
        m = sums["music"]
        S = np.abs(np.fft.rfft(m[: SR * 60])) ** 2
        fr = np.fft.rfftfreq(min(m.size, SR * 60), 1 / SR)
        f["bright"] = float(S[fr > 4000].sum() / (S[fr > 150].sum() + 1e-12))
        k = int(.4 * SR)
        fr_ = m[: m.size // k * k].reshape(-1, k) if m.size >= k else m[None]
        r, p = np.sqrt(np.mean(fr_ ** 2, axis=1)), np.abs(fr_).max(axis=1)
        ok = r > .1 * r.max() if r.max() > 0 else np.zeros(len(r), bool)
        if ok.any():
            f["dense"] = float(np.median(20 * np.log10(p[ok] / r[ok])))
    return f


def _tempo_fit(bpm: float, lo: float, hi: float) -> float:
    d = max(lo - bpm, bpm - hi, 0.0) / bpm
    return math.exp(-(d / .06) ** 2)


def rank(f: dict, style: str = "") -> dict:
    """{key, name, confidence, ranked: [[género, %]…], why}. `style`: el que se dijo al crear la base."""
    scores: dict[str, float] = {}
    why: dict[str, list] = {}
    for g, (tempo, pats, want) in GENRES.items():
        num = den = 0.0
        why[g] = []
        if f.get("tempos"):
            best_t, best_p, got = 0.0, None, None
            for b in f["tempos"]:
                t = _tempo_fit(b, *tempo)
                ps = (f.get("patterns") or {}).get(b) or {}
                p = max((ps.get(x, 0.0) for x in pats), default=None) if pats and ps else None
                v = t * (1.0 if p is None else .3 + .7 * p)
                if got is None or v > got:
                    got, best_t, best_p = v, t, p
            num, den = num + 1.2 * best_t, den + 1.2
            if best_p is not None:
                # los dibujos se parecen entre sí (0,5 de base): lo que cuenta es lo que pasa de ahí
                num, den = num + 2.5 * best_t * min(1.0, max(0.0, (best_p - .45) / .4)), den + 2.5
                if best_p > .7:
                    why[g].append("el dibujo de bombo y caja")
            elif pats and f.get("drums", 1) < .05:
                den += 1.5                   # género con batería, canción sin ella
        for k, (mu, tol, w) in want.items():
            x = f["hat_rate"] * 60.0 / max(f.get("bpm", 120.0), 1.0) if k == "hats" and "hat_rate" in f else f.get(k)
            if x is None:
                continue
            m = math.exp(-((x - mu) / max(tol, 1e-6)) ** 2)
            num, den = num + w * m, den + w
            if m > .8 and w >= .9:
                why[g].append({"sub": "el subgrave", "sustain": "el grave sostenido", "rolls": "los redobles", "guitar": "las guitarras",
                               "sung": "la voz", "synth": "los sintetizadores", "dense": "la densidad", "layers": "las capas",
                               "drums": "la batería"}.get(k, k))
        scores[g] = num / den if den else 0.0
    if not any(scores.values()):
        return {"key": "", "name": "", "confidence": 0.0, "ranked": [], "why": ""}
    v = np.array(list(scores.values()))
    p = np.exp((v - v.max()) / .05)
    p /= p.sum()
    evidence = (.45 if f.get("patterns") and any(f["patterns"].values()) else 0.0) + (.2 if "sung" in f else 0.0) \
        + (.2 if "sub" in f else 0.0) + (.15 if f.get("layers") else 0.0)
    order = sorted(zip(scores, p), key=lambda t: -t[1])
    key, conf = order[0][0], float(order[0][1] * min(1.0, .35 + evidence) * min(1.0, v.max() / .6))
    told = FROM_STYLE.get(style or "")
    if told:
        # La persona dijo el estilo: solo se afina dentro de su familia (trap y hip hop tienen varias)
        family = {"trap_melodico": [g for g in GENRES if "trap" in g or g == "drill"], "boom_bap": ["boom_bap", "rap_moderno"]}.get(told, [told])
        key = max(family, key=lambda g: scores[g]) if len(family) > 1 else told
        conf = max(conf if key == order[0][0] else 0.0, .9)
        why[key].insert(0, f"lo creaste como «{style}»")
    name = (EXTRA.get(key) or {}).get("name", key)
    return {"key": key, "name": name, "confidence": round(conf, 2), "ranked": [[g, round(float(x), 3)] for g, x in order[:4]],
            "why": ", ".join(dict.fromkeys(why[key]))}


def identify(stems: list[dict], bpm: float = 0.0, style: str = "") -> dict:
    f = features(stems, bpm)
    r = rank(f, style)
    r["features"] = {k: (round(v, 3) if isinstance(v, float) else v) for k, v in f.items() if k != "patterns"}
    return r
