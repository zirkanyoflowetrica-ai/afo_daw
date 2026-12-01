"""GEN-01: el género sale de medir las pistas. Canciones sintéticas completas de géneros distintos."""
import sys
from pathlib import Path

import numpy as np
import pytest
import soundfile as sf

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))
from allforone import genre  # noqa: E402

SR = 44100
RNG = np.random.default_rng(7)


def put(x, y, t, g=1.0):
    i = int(t * SR)
    n = min(len(y), len(x) - i)
    if n > 0:
        x[i:i + n] += g * y[:n]


def env(n, d):
    return np.exp(-np.arange(n) / (d * SR))


def kick():
    n = int(.25 * SR)
    return np.sin(2 * np.pi * np.cumsum(50 + 100 * env(n, .02)) / SR) * env(n, .08)


def snare():
    n = int(.2 * SR)
    return (.6 * RNG.standard_normal(n) + .5 * np.sin(2 * np.pi * 190 * np.arange(n) / SR)) * env(n, .05)


def hat():
    n = int(.05 * SR)
    x = RNG.standard_normal(n)
    return np.diff(np.diff(x, prepend=0), prepend=0) * .25 * env(n, .012)


def drums(bpm, k, s, h, bars=16, rolls=False):
    """k, s, h: pasos de 16 por compás (listas para dos compases)."""
    step = 15.0 / bpm
    x = np.zeros(int(bars * 16 * step * SR) + SR)
    for b in range(bars):
        for p in k:
            if p // 16 == b % 2:
                put(x, kick(), (b * 16 + p % 16) * step)
        for p in s:
            if p // 16 == b % 2:
                put(x, snare(), (b * 16 + p % 16) * step, .8)
        for p in h:
            put(x, hat(), (b * 16 + p) * step, .5)
        if rolls:
            for i in range(8):
                put(x, hat(), (b * 16 + 12 + i / 2) * step, .4)
    return x * .5


def two(a):
    return list(a) + [p + 16 for p in a]


def tone(sec, f, kind="saw", a=.2):
    t = np.arange(int(sec * SR)) / SR
    if kind == "sine":
        return a * np.sin(2 * np.pi * f * t)
    return a * sum(np.sin(2 * np.pi * f * h * t) / h for h in range(1, 12))


def bass808(sec, bpm, f=46):
    x = np.zeros(int(sec * SR))
    beat = 60 / bpm
    n = int(beat * 3.6 * SR)
    y = np.sin(2 * np.pi * f * np.arange(n) / SR) * env(n, 1.2)
    t = 0.0
    while t < sec:
        put(x, y, t, .5)
        t += 4 * beat
    return x


def bass_line(sec, bpm, f=98):
    x = np.zeros(int(sec * SR))
    beat = 60 / bpm
    n = int(beat * .45 * SR)
    y = np.sin(2 * np.pi * f * np.arange(n) / SR) * env(n, .1)
    for i in range(int(sec / beat)):
        put(x, y, i * beat, .4)
    return x


def voice(sec, sung):
    """Cantada: notas firmes de 0,6 s. Hablada: sílabas de 0,16 s con el tono cayendo."""
    x = np.zeros(int(sec * SR))
    t, i = 1.0, 0
    while t < sec - 1:
        d = .6 if sung else .16
        n = int(d * SR)
        f = 220 * 2 ** ([0, 2, 4, 2][i % 4] / 12) * np.ones(n) if sung else np.linspace(190, 105, n) * (1 + .1 * (i % 3))
        ph = 2 * np.pi * np.cumsum(f) / SR
        w = np.hanning(n) ** .3
        put(x, .25 * w * sum(np.sin(ph * h) / h for h in range(1, 8)), t)
        t += d + (.05 if sung else .06)
        i += 1
    return x


def song(folder, parts):
    out = []
    for name, kind, x in parts:
        p = folder / f"{name}.wav"
        sf.write(p, x.astype(np.float32), SR)
        out.append({"path": str(p), "kind": kind})
    return out


SONGS = {
    "trap": (140, two([0, 6, 10]), two([8]), range(0, 16, 2), True, "808", "synth", True, {"trap_oscuro", "trap_melodico", "minimal_trap"}),
    "guitar_trap": (140, two([0, 6, 10]), two([8]), range(0, 16, 2), True, "808", "guitar", True, {"guitar_trap"}),
    "drill": (142, [0, 6, 19], [8, 28], [0, 3, 6, 8, 11, 14], False, "808", "piano", False, {"drill"}),
    "boom_bap": (90, two([0, 7, 10]), two([4, 12]), range(0, 16, 2), False, "line", "piano", False, {"boom_bap", "rap_moderno"}),
    "reggaeton": (95, two([0, 4, 8, 12]), two([3, 6, 11, 14]), range(0, 16, 2), False, "line", "synth", True, {"reggaeton"}),
    "electronica": (126, two([0, 4, 8, 12]), two([4, 12]), [2, 6, 10, 14], False, "line", "synth", False, {"electronica"}),
    "rock": (120, two([0, 8, 10]), two([4, 12]), range(0, 16, 2), False, "line", "guitar", True, {"rock"}),
}


def build(folder, name):
    bpm, k, s, h, rolls, low, lead, sung, _ = SONGS[name]
    d = drums(bpm, k, s, h, rolls=rolls)
    sec = len(d) / SR
    kind = {"synth": "Teclados / Synth", "guitar": "Guitarra ritmica", "piano": "Piano"}[lead]
    parts = [("drums", "Drums", d), ("bajo", "Bajo", bass808(sec, bpm) if low == "808" else bass_line(sec, bpm)),
             ("musica", kind, tone(sec, 220, a=.12)), ("capa", kind, tone(sec, 330, a=.06)), ("voz", "Voz principal", voice(sec, sung))]
    if name == "electronica":
        parts.pop()
    return song(folder, parts), bpm


@pytest.mark.parametrize("name", list(SONGS))
def test_genero_por_medidas(tmp_path, name):
    stems, bpm = build(tmp_path, name)
    r = genre.identify(stems, bpm)
    assert r["key"] in SONGS[name][-1], r
    assert r["ranked"] and 0 < r["confidence"] <= 1


def test_balada_sin_bateria(tmp_path):
    sec = 40
    r = genre.identify(song(tmp_path, [("piano", "Piano", tone(sec, 262, a=.1)), ("voz", "Voz principal", voice(sec, True))]), 72)
    assert r["key"] == "balada", r


def test_tempo_escrito_al_doble_o_a_la_mitad(tmp_path):
    """Un trap a 140 escrito a 70 sigue siendo trap."""
    stems, bpm = build(tmp_path, "trap")
    assert genre.identify(stems, bpm / 2)["key"] in SONGS["trap"][-1]


def test_lo_que_dijo_la_persona_manda(tmp_path):
    stems, bpm = build(tmp_path, "rock")
    r = genre.identify(stems, bpm, "Reguetón")
    assert r["key"] == "reggaeton" and r["confidence"] >= .9 and "Reguetón" in r["why"]


def test_sin_nada_no_inventa():
    assert genre.identify([])["key"] == ""


def test_voz_cantada_y_hablada():
    from scipy.signal import resample_poly
    a, b = (resample_poly(voice(20, s), 1, 2) for s in (True, False))
    assert genre.voice_features(a)["sung"] > .7 > .35 > genre.voice_features(b)["sung"]


def test_estilos_nuevos_en_la_mezcla():
    from allforone import mixer_service
    info = mixer_service.MixerService(lambda e: None).info()
    keys = {p[0] for p in info["profiles"]}
    assert set(genre.EXTRA) <= keys and set(genre.GENRES) <= keys | {"auto"}
    assert set(genre.GENRES) <= set(mixer_service.AI_STRENGTH)
