"""PAR-01: compresión paralela de la voz, la justa: ninguna si ya es estable, la mínima que llega al objetivo si no,
y el motor hace lo que se calculó."""
import numpy as np
import pytest
import soundfile as sf

from allforone import live_mix, mixer_service
from allforone.engine_host import EngineHost, afo_audio

SR = 48000


def voice(swing, seconds=24):
    """Sílabas de 0,22 s que alternan fuerte y flojo con `swing` dB entre ellas."""
    t = np.arange(seconds * SR) / SR
    y = sum(np.sin(2 * np.pi * 210 * k * t) / k for k in range(1, 7))
    n, amp = int(.22 * SR), np.zeros_like(t)
    rng = np.random.default_rng(3)
    for i in range(SR, len(t) - 2 * SR, n):
        amp[i:i + n] = 10 ** ((-14 - swing * rng.random()) / 20) * np.hanning(n) ** .15
    return np.stack([y * amp * .4] * 2)


def test_voz_estable_no_lleva():
    r = live_mix.parallel_dose(voice(2), SR, None, 7.0)
    assert r["mix"] == 0 and r["before"] <= 7.0


def test_voz_desigual_lleva_la_minima():
    x = voice(14)
    r = live_mix.parallel_dose(x, SR, None, 8.0)
    assert 0 < r["mix"] <= live_mix.PARALLEL_MAX and r["after"] < r["before"] - .5
    less = live_mix.parallel_dose(x, SR, None, 9.5)
    assert less["mix"] < r["mix"], "a menos exigencia, menos dosis"
    soft = (1 - r["mix"]) + r["mix"] * 10 ** (r["values"]["makeup"] / 20)
    assert 20 * np.log10(soft) <= live_mix.PARALLEL_LIFT + .3, "las respiraciones no suben de más"


def test_silencio_y_voz_corta():
    assert live_mix.parallel_dose(np.zeros((2, SR * 10), np.float32), SR, None, 7.0)["mix"] == 0
    assert live_mix.parallel_dose(voice(14)[:, :SR // 2], SR, None, 7.0)["mix"] == 0


@pytest.mark.skipif(afo_audio is None, reason="sin motor")
def test_el_motor_hace_lo_calculado(tmp_path):
    x = voice(14)
    r = live_mix.parallel_dose(x, SR, None, 8.0)
    p = tmp_path / "voz.wav"
    sf.write(p, x.T, SR, subtype="FLOAT")
    h = EngineHost.create()
    assert h.ok, h.error
    try:
        tid = h.engine.add_audio_track(str(p), "voz")["id"]
        live_mix.apply_chain(h.engine, tid, [live_mix._fx("compressor", "p", **r["values"])], [])
        out = tmp_path / "o.wav"
        assert h.engine.render_to_wav(str(out))
        z, sr = sf.read(out, always_2d=True)
        z = z.T[:, : x.shape[-1]]
        assert live_mix.parallel_dose(z, sr, None, 99)["before"] == pytest.approx(r["after"], abs=.6)
        a, b = (10 * np.log10(np.mean(s[:, SR:20 * SR] ** 2)) for s in (x, z))
        assert b - a == pytest.approx(r["level"], abs=.6), "el nivel cambia lo que se compensa en el fader"
    finally:
        h.engine = None


def test_objetivo_para_cada_genero():
    from allforone import genre
    assert set(genre.GENRES) <= set(live_mix.VOICE_SPREAD)
    mixer_service.load()
