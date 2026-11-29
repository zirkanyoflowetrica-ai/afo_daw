"""Acoplamiento de una parte hecha con IA (H2): compara el audio generado con lo que sonaba en el proyecto
(el contexto que escuchó la IA) y dice si entra a tiempo, en tono y a qué nivel. Análisis sin conexión, en el
hilo de la generación: el callback de audio no pasa por aquí.

`measure` devuelve tres marcas (time, key, level) con su estado ("ok", "warn", "bad" o "na") y un texto corto
para la ayuda, y lo que la interfaz aplica al colocar la parte: `shift` (segundos que hay que moverla) y
`gain` (dB de fader para que quede debajo de lo que ya suena)."""
from __future__ import annotations

import numpy as np

from .analysis import MAJ_STEPS, MIN_STEPS, NOTES, SR, detect_tempo, read_mono

HOP = 256
UNPITCHED = ("Percusión", "Batería")
SUNG = ("Voz cantada", "Coros")                # una voz adelanta o retrasa a propósito: no se mueve
# Cuánto debajo del conjunto va cada parte (dB de la parte sonando): la base para el fader
UNDER = {"Batería": 4, "Bajo": 6, "Guitarra": 8, "Piano / teclados": 8, "Cuerdas": 11, "Sintetizador": 10,
         "Metales": 9, "Maderas": 9, "Percusión": 12, "Coros": 10, "Voz cantada": 2}
KEY_OK, KEY_BAD = 0.80, 0.68
SILENT_DB, COPY = -45.0, 0.6


def _db(x: np.ndarray) -> float:
    return float(20 * np.log10(np.sqrt(np.mean(np.square(x, dtype=np.float64))) + 1e-12)) if x.size else -240.0


def _frames_db(y: np.ndarray, n: int = SR // 4) -> np.ndarray:
    k = y.size // n
    return 10 * np.log10(np.mean(np.square(y[:k * n].reshape(k, n), dtype=np.float64), axis=1) + 1e-24) if k else np.zeros(0)


def active(y: np.ndarray) -> tuple[float, float]:
    """(parte del tiempo que suena, dB de los trozos que suenan): un trozo suena a menos de 25 dB del más alto."""
    d = _frames_db(y)
    if not d.size or d.max() < -60:
        return 0.0, -240.0
    on = d > max(-60.0, d.max() - 25)
    return float(on.mean()), float(10 * np.log10(np.mean(10 ** (d[on] / 10))))


def key_fit(y: np.ndarray, key: str) -> float | None:
    """Parte de la energía armónica que cae en la escala («A minor», «C major»); None sin tonalidad."""
    import librosa
    words = str(key or "").split()
    if len(words) != 2 or words[0] not in NOTES or y.size < SR:
        return None
    harm = librosa.effects.harmonic(y, margin=2.0)
    if _db(harm) < -60:
        return None
    tun = librosa.estimate_tuning(y=harm, sr=SR)
    c = librosa.feature.chroma_cqt(y=harm, sr=SR, hop_length=512, tuning=tun, threshold=0.0, norm=None)
    e = c.sum(axis=0)
    c = c[:, e > np.percentile(e, 20)] ** 2
    # solo las notas (máximos): el vibrato y los ataques manchan los semitonos de al lado y no son otra nota
    c = np.where((c >= np.roll(c, 1, axis=0)) & (c >= np.roll(c, -1, axis=0)), c, 0.0)
    v = (c / (c.sum(axis=0, keepdims=True) + 1e-12)).mean(axis=1)
    steps = MIN_STEPS if words[1].startswith("min") else MAJ_STEPS
    root = NOTES.index(words[0])
    return float(sum(v[(root + s) % 12] for s in steps) / (v.sum() + 1e-12))


def lag(part: np.ndarray, ctx: np.ndarray, bpm: float) -> tuple[float, float]:
    """(segundos que la parte llega tarde, confianza 0–1) por correlación de los ataques, hasta ±120 ms y
    nunca más de media semicorchea (más allá no se distingue de otro ritmo)."""
    import librosa
    n = min(part.size, ctx.size)
    if n < SR * 2:
        return 0.0, 0.0
    a = librosa.onset.onset_strength(y=part[:n], sr=SR, hop_length=HOP).astype(np.float64)
    b = librosa.onset.onset_strength(y=ctx[:n], sr=SR, hop_length=HOP).astype(np.float64)
    a -= a.mean()
    b -= b.mean()
    den = np.sqrt((a @ a) * (b @ b))
    if den < 1e-9:
        return 0.0, 0.0
    top = min(0.120, 0.45 * 15.0 / max(40.0, bpm or 120.0))
    k = int(top * SR / HOP) + 1
    cc = np.array([(a[max(0, d):len(a) + min(0, d)] @ b[max(0, -d):len(b) - max(0, d)]) for d in range(-k, k + 1)]) / den
    i = int(np.argmax(cc))
    off = 0.0
    if 0 < i < 2 * k:
        p, q, r = cc[i - 1], cc[i], cc[i + 1]
        off = 0.5 * (p - r) / (p - 2 * q + r) if abs(p - 2 * q + r) > 1e-12 else 0.0
    if i in (0, 2 * k):                         # sin pico dentro de la ventana: no se sabe
        return 0.0, 0.0
    gain = cc[i] - cc[k]                         # lo que mejora frente a dejarla donde está
    conf = float(np.clip(cc[i] / 0.5, 0, 1) * np.clip(gain / 0.15, 0, 1))   # con poco parecido no se mueve
    return float((i - k + off) * HOP / SR), conf


def measure(part_path: str, ctx_path: str, part: str, bpm: float = 0.0, key: str = "", start: float = 0.0,
            length: float = 0.0) -> dict:
    """Mide la parte (archivo entero o sus `length` primeros segundos) contra [start, start + length) del contexto."""
    y = read_mono(part_path, 0.0, length, 300.0)
    c = read_mono(ctx_path, start, length or (y.size / SR), 300.0)
    n = min(y.size, c.size)
    frac, lev = active(y)
    _, clev = active(c)
    out = {"part": part, "active": round(frac, 2), "shift": 0.0, "gain": 0.0, "copy": 0.0, "key": None, "marks": {}}
    if lev < SILENT_DB or frac < 0.05:
        out["marks"] = {m: {"state": "bad", "text": "No suena"} for m in ("time", "key", "level")}
        return {**out, "bad": True, "score": 0.0}
    if n > SR and _db(c) > -60:
        out["copy"] = round(float(abs(np.corrcoef(y[:n], c[:n])[0, 1])), 2)
    # --- a tiempo ---
    d, conf = lag(y, c, bpm)
    ms = round(d * 1000)
    tempo = detect_tempo(y, bpm) if bpm else {"bpm": 0.0, "confidence": 0.0}
    off = min((abs(tempo["bpm"] * k / bpm - 1) for k in (0.5, 2 / 3, 1, 1.5, 2)), default=0.0) if bpm and tempo["bpm"] else 0.0
    if tempo["confidence"] >= 0.5 and off > 0.06:
        t = {"state": "bad", "text": f"Va a {tempo['bpm']:.0f} BPM y el proyecto a {bpm:.0f}"}
    elif part not in SUNG and conf >= 0.5 and abs(d) >= 0.025:
        out["shift"] = round(-d, 4)
        t = {"state": "ok", "text": f"Corregida {abs(ms)} ms: llegaba {'tarde' if d > 0 else 'pronto'}"}
    elif abs(d) >= 0.050 and conf >= 0.25 and part not in SUNG:
        t = {"state": "warn", "text": f"Puede llegar {abs(ms)} ms {'tarde' if d > 0 else 'pronto'}"}
    else:
        t = {"state": "ok", "text": "A tiempo con la canción"}
    # --- en tono ---
    fit = None if part in UNPITCHED else key_fit(y, key)
    out["key"] = None if fit is None else round(fit, 2)
    if part in UNPITCHED:
        k = {"state": "na", "text": "Percusión: sin tono"}
    elif fit is None:
        k = {"state": "na", "text": "El proyecto no tiene tono elegido"}
    else:
        k = {"state": "ok" if fit >= KEY_OK else "warn" if fit >= KEY_BAD else "bad",
             "text": f"{round(fit * 100)} % de sus notas en el tono"}
    # --- nivel ---
    out["gain"] = round(float(np.clip(clev - UNDER.get(part, 9) - lev, -24, 9)), 1) if clev > -60 else 0.0
    lv = {"state": "ok", "text": f"Fader a {out['gain']:+.1f} dB: queda debajo de lo que ya suena"}
    if out["copy"] >= COPY:
        lv = {"state": "bad", "text": "Copia lo que ya sonaba"}
    elif frac < 0.25:
        lv = {"state": "warn", "text": f"Suena el {round(frac * 100)} % del tramo"}
    out["marks"] = {"time": t, "key": k, "level": lv}
    val = {"ok": 1.0, "na": 1.0, "warn": 0.6, "bad": 0.1}
    score = val[t["state"]] * val[k["state"]] * val[lv["state"]] * (1.0 if fit is None else 0.5 + fit / 2)
    return {**out, "score": round(score, 3), "bad": any(m["state"] == "bad" for m in (t, k, lv))}
