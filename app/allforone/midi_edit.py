"""G2: notas que llegan de un teclado MIDI y cuantización. G7: notas de la IA escritas en la rejilla.

El motor graba (Tracktion, «All MIDI Ins»); aquí solo se pasan las notas a la lista `midi` de la pista
([inicio en negras, duración en negras, nota, velocidad]) y se alinean a la rejilla. Todo en negras
desde el principio del proyecto, igual que `set_synth_midi`.
"""
from __future__ import annotations

import random

from .engine_host import pattern_notes, transpose_of

# Rejillas de «Cuantizar» en negras (T = tresillo)
GRIDS = {"1/4": 1.0, "1/8": 0.5, "1/8T": 1 / 3, "1/16": 0.25, "1/16T": 1 / 6, "1/32": 0.125}
MIN_LEN = 1 / 64


def _note(start, length, note, vel) -> list:
    return [round(max(0.0, float(start)), 6), round(max(MIN_LEN, float(length)), 6),
            max(0, min(127, int(note))), max(1, min(127, int(vel)))]


def track_notes(track: dict) -> list[list]:
    """Notas de la pista tal como se guardan (sin la transposición de la pista): su MIDI o, si solo
    tiene la rejilla del piano roll, esa rejilla pasada a notas (una semicorchea, fuerza 100)."""
    if track.get("midi"):
        return [_note(*n[:4]) for n in track["midi"]]
    tr = transpose_of(track)
    return [_note(b, 0.25, n - tr, 100) for b, n in pattern_notes(track)]


def merge_take(track: dict, recorded) -> list[list]:
    """Suma lo grabado a las notas de la pista (grabar encima, como en un DAW). Lo grabado es lo que
    sonó; como al reproducir se suma la transposición de la pista, se guarda sin ella."""
    tr = transpose_of(track)
    out = track_notes(track) + [_note(s, l, n - tr, v) for s, l, n, v in recorded]
    out.sort(key=lambda n: (n[0], n[2]))
    return out


def ai_fill(track: dict, ai_notes, start: float, end: float, grid: str = "1/16") -> tuple[list[list], int]:
    """G7: escribe en la pista las notas que compuso la IA (en negras desde 0) entre `start` y `end`
    (negras del proyecto): cada inicio y cada duración caen en la rejilla del Piano roll, lo que pasa
    de `end` se corta y lo que la pista tenía en ese tramo se sustituye; fuera de él no se toca. Las
    notas se guardan sin la transposición de la pista, para que suenen a la altura que eligió la IA.
    Devuelve las notas de la pista y cuántas escribió la IA."""
    g = GRIDS.get(grid)
    if g is None:
        raise ValueError(f"Rejilla desconocida: {grid}")
    start, end = float(start), float(end)
    if end - start < g:
        raise ValueError("El tramo es más corto que la rejilla")
    tr = transpose_of(track)
    keep = [n for n in track_notes(track) if not (start - 1e-6 <= n[0] < end - 1e-6)]
    new, seen = [], set()
    for n in ai_notes:
        s = start + round(float(n[0]) / g) * g
        if s >= end - 1e-6 or s < start - 1e-6:
            continue
        key = (round(s, 6), int(n[2]))
        if key in seen:                                  # dos notas iguales en la misma línea: una
            continue
        seen.add(key)
        ln = min(max(g, round(float(n[1]) / g) * g), end - s)
        new.append(_note(s, ln, int(n[2]) - tr, n[3]))
    out = sorted(keep + new, key=lambda n: (n[0], n[2]))
    return out, len(new)


def quantize(notes, grid: str = "1/16", strength: float = 100.0, ends: bool = False) -> tuple[list[list], int]:
    """Lleva el inicio de cada nota hacia la línea más cercana de la rejilla (`strength` %: 100 = encima).
    Con `ends`, también el final (la nota nunca queda más corta que media rejilla).
    Devuelve las notas y cuántas se movieron."""
    g = GRIDS.get(grid)
    if g is None:
        raise ValueError(f"Rejilla desconocida: {grid}")
    k = max(0.0, min(100.0, float(strength))) / 100
    out, moved = [], 0
    for n in notes:
        s, ln, note, vel = float(n[0]), float(n[1]), n[2], n[3]
        e = s + ln
        s2 = s + (round(s / g) * g - s) * k
        e2 = e + (round(e / g) * g - e) * k if ends else s2 + ln
        q = _note(s2, max(e2 - s2, g / 2 if ends else MIN_LEN), note, vel)
        if abs(q[0] - s) > 1e-5 or abs(q[1] - ln) > 1e-5:
            moved += 1
        out.append(q)
    out.sort(key=lambda n: (n[0], n[2]))
    return out, moved


# --- AF-96 Pattern Generator: patrones por reglas, siempre dentro de la escala -----------------------
# Las mismas escalas, en el mismo orden, que el motor (AfoSynth.cpp, scaleNotes): 1 = mayor, 2 = menor…
SCALES = ((0, 2, 4, 5, 7, 9, 11), (0, 2, 3, 5, 7, 8, 10), (0, 2, 3, 5, 7, 8, 11), (0, 2, 3, 5, 7, 9, 10),
          (0, 1, 3, 5, 7, 8, 10), (0, 2, 4, 6, 7, 9, 11), (0, 2, 4, 5, 7, 9, 10), (0, 2, 4, 7, 9),
          (0, 3, 5, 7, 10), (0, 3, 5, 6, 7, 10))
PATTERNS = ("bass", "arp", "melody", "chords", "euclid")
# Vueltas de cuatro acordes (grados de una escala de siete notas) que funcionan en mayor y en menor
PROGRESSIONS = ((0, 5, 3, 4), (0, 3, 5, 4), (0, 4, 5, 3), (0, 5, 2, 6), (0, 2, 3, 4), (0, 3, 4, 3))


def euclid(hits: int, steps: int) -> list[bool]:
    """Reparte `hits` golpes en `steps` pasos lo más parejo posible (ritmo euclidiano); el 1 siempre suena."""
    hits = max(0, min(steps, hits))
    return [(i * hits) % steps < hits for i in range(steps)]


def make_pattern(kind: str, root: int = 0, scale: int = 2, beats: float = 16.0, density: float = 50.0,
                 seed: int = 1) -> list[list]:
    """Notas [inicio, duración, nota, velocidad] en negras desde 0, en semicorcheas. La misma semilla da el
    mismo patrón. Los tres primeros tipos siguen una vuelta de acordes: un acorde por compás."""
    if kind not in PATTERNS:
        raise ValueError(f"Patrón desconocido: {kind}")
    sc = SCALES[max(1, min(len(SCALES), int(scale))) - 1]
    root, density = int(root) % 12, max(0.0, min(100.0, float(density))) / 100
    rng = random.Random(f"{kind}|{seed}")
    prog = rng.choice(PROGRESSIONS)

    def pitch(degree: int, base: int) -> int:           # grado de la escala (0 = tónica) desde la octava de `base`
        o, d = divmod(degree, len(sc))
        return base + root + sc[d] + 12 * o

    bars = max(1, int((beats + 3.999) // 4))
    out: list[list] = []

    def put(at: float, length: float, note: int, vel: float) -> None:
        if at < beats - 1e-9:
            out.append(_note(at, min(length, beats - at), note, vel))

    motif = [rng.random() for _ in range(16)]            # el mismo ritmo en cada compás; el último varía
    steps = [rng.randint(-2, 2) for _ in range(16)]
    last = 2
    for bar in range(bars):
        t0, deg = 4.0 * bar, prog[bar % 4]
        fill = bars > 1 and bar == bars - 1
        chord = [deg, deg + 2, deg + 4]
        if kind == "chords":
            hits = euclid(1 + round(density * 4), 8) if density > 0.3 else [True] + [False] * 7
            on = [i for i, h in enumerate(hits) if h]
            for j, i in enumerate(on):
                ln = ((on[j + 1] if j + 1 < len(on) else 8) - i) * 0.5
                for d in chord:
                    put(t0 + i * 0.5, ln * 0.9, pitch(d, 60), 96 if i == 0 else 84)
        elif kind == "arp":
            every = 1 if density > 0.6 else 2 if density > 0.3 else 4
            walk = chord + [deg + 7] if rng.random() < 0.5 else chord + [chord[1]]
            for j, i in enumerate(range(0, 16, every)):
                put(t0 + i * 0.25, every * 0.22, pitch(walk[j % len(walk)], 60), 100 if j % 4 == 0 else 82)
        elif kind == "bass":
            hits = euclid(2 + round(density * 7), 16)
            for i, h in enumerate(hits):
                if not h:
                    continue
                d = deg if i == 0 or motif[i] < 0.6 else deg + 4 if motif[i] < 0.8 else deg + 7
                if fill and i >= 12:
                    d = deg + (i % 3) * 2
                put(t0 + i * 0.25, 0.22 if density > 0.6 else 0.42, pitch(d, 36), 108 if i == 0 else 92)
        elif kind == "melody":
            hits = euclid(2 + round(density * 8), 16)
            on = [i for i, h in enumerate(hits) if h and (i == 0 or motif[i] < 0.85)]
            for j, i in enumerate(on):
                # En los tiempos fuertes, una nota del acorde; entre medias, por grados cercanos
                last = min(chord, key=lambda d: (abs(d - last), d)) if i % 8 == 0 else max(-2, min(9, last + steps[i]))
                ln = ((on[j + 1] if j + 1 < len(on) else 16) - i) * 0.25
                put(t0 + i * 0.25, ln * 0.92, pitch(last, 72), 102 if i % 8 == 0 else 86)
        else:                                            # tres voces euclidianas con distinto reparto
            for v, (hits, d, base) in enumerate(((2 + round(density * 4), 0, 48), (1 + round(density * 6), 4, 60), (2 + round(density * 8), 7, 60))):
                pat, rot = euclid(hits, 16), rng.randrange(16) if bar == 0 else None
                if rot is not None:
                    steps[v] = rot
                for i in range(16):
                    if pat[(i - steps[v]) % 16]:
                        put(t0 + i * 0.25, 0.2, pitch(deg + d, base), 104 if v == 0 else 80)
    return sorted(out, key=lambda n: (n[0], n[2]))
