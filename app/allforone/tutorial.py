"""Canción del tutorial «Tu primera canción» (docs/TUTORIAL.md): notas, secciones y letra, escritas aquí
desde cero para AllForOne. No trae ningún audio: los instrumentos los toca el sintetizador del motor, la
voz la canta ACE-Step en el equipo con la letra de abajo y la mezcla y el master son los automáticos.

Las notas van como en el Piano roll: [inicio, duración, nota MIDI, velocidad], en negras desde 0."""
from __future__ import annotations

from pathlib import Path

from . import paths

BPM, KEY, SCALE, BARS = 92.0, "A", "minor", 24
SECTIONS = [("Intro", 0, 4), ("Estrofa", 4, 12), ("Estribillo", 12, 20), ("Final", 20, 24)]   # compases [a, b)

LYRICS = """[verse]
Enciendo la luz, empieza el día
un ritmo pequeño y una melodía
la noche se va, la voz se queda
la canción que busco ya rueda

[chorus]
Y suena, suena mi canción
la hice yo, con el corazón
y suena, suena mi canción
todo en uno, una sola voz
"""
VOICE_PROMPT = "warm female lead vocal, pop, clear spanish lyrics, intimate, dry studio recording"

# Capas de instrumentos con IA: qué, en qué sección y cómo se mueve (state/Sequencer.qml, motions)
LAYERS = [("Sintetizador", "Intro", "abre", "warm analog synth texture, slow evolving pad"),
          ("Guitarra", "Estrofa", "paneo", "clean electric guitar, muted arpeggio, soft"),
          ("Cuerdas", "Estribillo", "crece", "lush string section, sustained, emotional"),
          ("Percusión", "Estribillo", "paneo", "shaker and congas, light groove"),
          ("Maderas", "Final", "respira", "soft flute melody, airy")]

_CHORDS = [(57, 60, 64), (53, 57, 60), (48, 52, 55), (55, 59, 62)]                 # Am F C G, uno por compás
_ROOTS = [33, 29, 36, 31]
_LEAD = [(0, 1, 76), (1, 0.5, 74), (1.5, 1.5, 72), (3, 1, 69)], [(0, 1.5, 72), (1.5, 0.5, 69), (2, 2, 65)], \
        [(0, 1, 67), (1, 1, 72), (2, 2, 76)], [(0, 1.5, 74), (1.5, 0.5, 71), (2, 2, 67)]


def _bars(name: str) -> range:
    a, b = next((a, b) for n, a, b in SECTIONS if n == name)
    return range(a, b)


def chords() -> list[list]:
    out = []
    for bar in range(BARS):
        hits = [(0.0, 1.9), (2.0, 1.4), (3.5, 0.5)] if bar in _bars("Estribillo") else [(0.0, 3.8)]
        for at, ln in hits:
            out += [[bar * 4 + at, ln, n, 84 if at == 0 else 72] for n in _CHORDS[bar % 4]]
    return out


def bass() -> list[list]:
    out = []
    for bar in range(4, BARS):
        r, b = _ROOTS[bar % 4], bar * 4
        if bar in _bars("Final"):
            out.append([b, 3.8, r, 92])
            continue
        out += [[b, 1.4, r, 104], [b + 1.5, 0.5, r, 88], [b + 2.5, 0.5, r, 92], [b + 3, 0.9, r + 7, 88]]
    return out


def pad() -> list[list]:
    return [[bar * 4.0, 4.0, n + 12, 62] for bar in _bars("Estribillo") for n in _CHORDS[bar % 4]]


def lead() -> list[list]:
    """Melodía de campanas en la introducción y el final: deja sitio a la voz en medio."""
    return [[bar * 4.0 + at, ln, n, 82] for s in ("Intro", "Final") for bar in _bars(s) for at, ln, n in _LEAD[bar % 4]]


def drums() -> list[list]:
    """Batería: nota 36 + carril (0 bombo, 1 caja, 2 hi-hat, 3 hi-hat abierto, 4 palmas; Sequencer.dn)."""
    out = []
    for bar in range(4, 20):
        b, big = bar * 4.0, bar in _bars("Estribillo")
        out += [[b + t, 0.25, 36, 112] for t in ((0, 1.5, 2, 3.5) if big else (0, 2.5))]
        out += [[b + t, 0.25, 37, 106] for t in (1, 3)]
        out += [[b + i * 0.5, 0.2, 38, 84 if i % 2 == 0 else 62] for i in range(8)]
        if big:
            out += [[b + t, 0.25, 40, 88] for t in (1, 3)]
            out.append([b + 3.5, 0.3, 39, 78])
    return sorted(out)


def example_file() -> Path:
    """La canción ya terminada (proyecto .afo con su voz al lado), junto al programa."""
    return paths.app_root() / "ejemplos" / "Tu primera cancion" / "Tu primera cancion.afo"


def song() -> dict:
    """Lo que la interfaz usa en «Hazlo por mí»: cada pista con su sonido (índice de Sequencer.insts)."""
    return {"bpm": BPM, "key": KEY, "scale": SCALE, "bars": BARS, "lyrics": LYRICS, "voicePrompt": VOICE_PROMPT,
            "layers": [{"part": p, "section": s, "motion": m, "prompt": t, "seed": 11 + i} for i, (p, s, m, t) in enumerate(LAYERS)],
            "sections": [{"name": n, "bar": a} for n, a, _ in SECTIONS],
            "tracks": {"drums": {"type": "drum", "name": "Batería", "v": 0, "midi": drums()},
                       "bass": {"type": "inst", "name": "Bajo", "v": 1, "midi": bass()},
                       "chords": {"type": "inst", "name": "Piano", "v": 0, "midi": chords()},
                       "pad": {"type": "inst", "name": "Pad", "v": 4, "midi": pad()},
                       "lead": {"type": "inst", "name": "Campanas", "v": 7, "midi": lead()}}}
