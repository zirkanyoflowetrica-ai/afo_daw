"""ALFA-11: el compás del proyecto mueve la regla y el acento del clic, nunca el audio ni las notas."""
import numpy as np
import pytest
import soundfile as sf

import song_factory as F
from allforone.engine_host import EngineHost, afo_audio

pytestmark = pytest.mark.skipif(afo_audio is None, reason="afo_audio no compilado")


def test_cambiar_el_compas_no_mueve_la_musica(tmp_path):
    g = F.GENRES["balada"]
    host = EngineHost.create()
    eng = host.engine
    eng.set_tempo(g.bpm)
    melody = eng.add_synth_track("Piano", 0)["id"]
    eng.set_synth_settings(melody, mode=0, wave=0, vel=80, bri=50)
    host.set_midi(melody, [[b, 0.9, 60 + (b * 5) % 12, 90] for b in range(24)]) if hasattr(host, "set_midi") \
        else eng.set_synth_notes(melody, [(float(b), 60 + (b * 5) % 12) for b in range(24)], 24.0)
    eng.set_track_automation(melody, "volume", [(0.0, -12.0), (6.0, 0.0)])
    out = {}
    for n in (4, 3, 7, 4):
        eng.set_meter(n)
        assert eng.meter() == n
        p = tmp_path / f"{n}_{len(out)}.wav"
        assert eng.render_to_wav(str(p))
        out[f"{n}_{len(out)}"] = sf.read(p)[0]
    base = out["4_0"]
    assert np.max(np.abs(base)) > 0.01
    for k, x in out.items():
        assert len(x) == len(base) and np.max(np.abs(x - base)) < 1e-4, k
    eng.set_meter(99)
    assert eng.meter() == 7
