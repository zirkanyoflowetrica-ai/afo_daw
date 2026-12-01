"""Masters por destino: lo que cambia de una plataforma a otra (nivel, techo y qué lleva su rack).

Los de la mezcla automática (`mixer_engine.MASTERS`) siguen igual; aquí se añaden los de plataforma. Fuentes y
cuáles son oficiales: `Documentation/MEZCLA_IA.md`. Campos: lufs, tp (techo), ratio y max_gr (límite de limitación),
comp (compresión si la dinámica la pide), color (mezcla de saturación %), mono (graves en mono por debajo de Hz,
0 = no) y width (anchura %).
"""
from __future__ import annotations

BASE = dict(comp=True, color=2.5, mono=0, width=100)

PLATFORMS = {
    "Spotify (-14 LUFS)": dict(lufs=-14.0, tp=-1.0, ratio=1.3, max_gr=3.0),
    "Apple Music (-16 LUFS)": dict(lufs=-16.0, tp=-1.0, ratio=1.25, max_gr=2.0, comp=False, color=0),
    "YouTube (-14 LUFS)": dict(lufs=-14.0, tp=-1.0, ratio=1.35, max_gr=4.0, mono=100),
    "TIDAL (-14 LUFS)": dict(lufs=-14.0, tp=-1.0, ratio=1.25, max_gr=2.5, color=0),
    "Amazon Music (-14 LUFS, -2 dBTP)": dict(lufs=-14.0, tp=-2.0, ratio=1.3, max_gr=3.0),
    "Deezer (-15 LUFS)": dict(lufs=-15.0, tp=-1.0, ratio=1.3, max_gr=3.0),
    "Club / DJ (-8.5 LUFS)": dict(lufs=-8.5, tp=-0.8, ratio=1.9, max_gr=8.0, mono=120, color=4),
    "Descarga / CD (-10 LUFS)": dict(lufs=-10.0, tp=-1.0, ratio=1.6, max_gr=6.0, color=3, width=105),
}


def table(m) -> dict:
    return {k: {**BASE, **v} for k, v in {**m.eng.MASTERS, **PLATFORMS}.items()}


def get(m, preset: str) -> dict:
    return table(m)[preset]
