"""ALFA-06: carga y cortes del motor, y latencia de ida y vuelta (la medición, sobre grabaciones sintéticas)."""
import numpy as np
import pytest

from allforone.engine_host import EngineHost, afo_audio

pytestmark = pytest.mark.skipif(afo_audio is None, reason="afo_audio no compilado")


@pytest.mark.parametrize("delay,gain,noise", [(0, 1.0, 0.0), (613, 0.5, 0.01), (4801, 0.05, 0.01), (20000, -0.3, 0.02)])
def test_la_latencia_se_mide_a_la_muestra(delay, gain, noise):
    """Con ruido de sala, invertida, floja o pasada por un altavoz (filtro y eco)."""
    b = np.array(afo_audio.Engine.latency_burst())
    assert np.max(np.abs(b)) <= 0.2501 and len(b) == 4800
    rng = np.random.default_rng(1)
    x = rng.standard_normal(48000 + len(b)) * noise
    x[delay:delay + len(b)] += gain * b
    x[delay + 900:delay + 900 + len(b)] += 0.3 * gain * b           # rebote de la sala
    at, conf = afo_audio.Engine.find_latency_burst([float(v) for v in x])
    assert at == delay and conf > 8


def test_sin_senal_no_se_inventa_latencia():
    rng = np.random.default_rng(2)
    for x in (np.zeros(48000), rng.standard_normal(48000) * 0.1, 0.2 * np.sin(np.arange(48000) * 0.05)):
        at, conf = afo_audio.Engine.find_latency_burst([float(v) for v in x])
        assert at == -1 and conf < 8


def test_carga_y_cortes_a_la_vista():
    h = EngineHost.create()
    assert h.ok
    p = h.performance()
    assert 0 <= p[0] < 100 and p[1] >= 0 and h.snapshot()["perf"][1] >= 0
    if not h.engine.device_info()["input_channels"]:
        assert "entrada" in h.engine.latency_start() or "dispositivo" in h.engine.latency_start()
    h.engine = None
