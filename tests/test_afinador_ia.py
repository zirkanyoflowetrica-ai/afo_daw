"""AFI-01: el Afinador (AF-63) como un efecto más y la IA que lo ajusta (canción completa, varias voces)."""
import json
import time

import numpy as np
import pytest

import song_factory as F
from allforone import mixer_service
from allforone.engine_host import EngineHost, afo_audio

pytestmark = pytest.mark.skipif(afo_audio is None, reason="afo_audio no compilado")


@pytest.fixture(scope="module")
def qapp():
    from PySide6.QtCore import QCoreApplication
    return QCoreApplication.instance() or QCoreApplication([])


def _wait(qapp, h, events, kinds, limit=240):
    t0 = time.monotonic()
    while not any(e["type"] in kinds for e in events) and time.monotonic() - t0 < limit:
        qapp.processEvents()
        h.pump()
        time.sleep(0.005)
    return next((e for e in events if e["type"] in kinds), None)


def _song(genre, tmp_path, monkeypatch):
    monkeypatch.setenv("AFO_DATA_DIR", str(tmp_path / "datos"))
    from allforone.bridge import Bridge
    song = F.write_song(genre, tmp_path / "stems")
    h = EngineHost.create()
    assert h.ok, h.error
    b = Bridge(h)
    events = []
    b.mixerEvent.connect(lambda s: events.append(json.loads(s)))
    m = mixer_service.load()
    stems = []
    for p in song["paths"]:
        d = mixer_service.describe(m, p)
        d["trackId"] = h.add_audio(p)["id"]
        stems.append(d)
    return song["genre"], h, b, events, stems


@pytest.mark.parametrize("genre,voice", [("balada", 0), ("trap", 2)])
def test_boton_ia_y_mezcla(genre, voice, qapp, tmp_path, monkeypatch):
    g, h, b, events, stems = _song(genre, tmp_path, monkeypatch)
    try:
        lead = next(s for s in stems if s["kind"] == "Voz principal")
        tid = lead["trackId"]
        fx = json.loads(b.fxAdd(tid, "tune", 0))["effect"]["id"]
        # 1. La tonalidad del proyecto manda, y el rango sale de escuchar la voz
        song = {"key": g.key, "scale": g.scale, "bpm": g.bpm}
        pay = {"stems": stems, "effect": fx, "trackId": tid, "kind": lead["kind"], "bpm": g.bpm, "profile": "trap_melodico",
               "tune": {"song": song}}
        r = json.loads(b.mixer("tuneai", json.dumps(pay)))
        assert r["ok"], r
        ev = _wait(qapp, h, events, ("tune",))
        assert ev and not ev.get("error"), ev
        e = json.loads(b.fxList(tid))["chain"][0]
        v = e["values"]
        assert e["label"] == "Afinador (IA)" and round(v[0]) == F.NOTES.index(g.key)
        assert round(v[1]) == mixer_service.TUNE_SCALES[g.scale] and round(v[5]) == voice and v[4] == 100.0, v
        # 2. Sin tonalidad en el proyecto, la escucha en los instrumentos (y la dice)
        while b.mixsvc.busy:
            qapp.processEvents(); time.sleep(0.01)
        events.clear()
        r = json.loads(b.mixer("tuneai", json.dumps({**pay, "tune": {"song": None}})))
        assert r["ok"], r
        ev = _wait(qapp, h, events, ("tune",))
        assert ev and not ev.get("error") and ev["text"].startswith("IA: "), ev
        rel = F.NOTES[(F.NOTES.index(g.key) + (3 if g.minor else -3)) % 12]
        k = F.NOTES[round(json.loads(b.fxList(tid))["chain"][0]["values"][0])]
        assert k in (g.key, rel), (k, g.key)
        while b.mixsvc.busy:
            qapp.processEvents(); time.sleep(0.01)
        # 3. La mezcla no afina dos veces: respeta el Afinador que ya hay; las demás voces, con el suyo
        events.clear()
        voices = {"lead": True, "l": True, "r": True, "b": True}
        mix = {"stems": stems, "space": 45, "profile": "trap_melodico",
               "tune": {"strength": -1, "voices": voices, "method": "live", "song": song}}
        assert json.loads(b.mixer("mix", json.dumps(mix)))["ok"]
        done = _wait(qapp, h, events, ("done", "error"))
        assert done and done["type"] == "done", done
        keys = [x["key"] for x in json.loads(b.fxList(tid))["chain"]]
        assert keys.count("tune") == 1 and keys[0] == "tune", keys
        # 4. Sin el suyo, la mezcla pone el Afinador sola y sin preguntar, el primero
        b.fxRemove(fx, tid)
        while b.mixsvc.busy:
            qapp.processEvents(); time.sleep(0.01)
        events.clear()
        assert json.loads(b.mixer("mix", json.dumps(mix)))["ok"]
        done = _wait(qapp, h, events, ("done", "error"))
        assert done and done["type"] == "done" and done["tune_note"] == "", done
        ch = json.loads(b.fxList(tid))["chain"]
        assert ch[0]["key"] == "tune" and ch[0]["auto"] and ch[0]["label"] == "Afinador", [c["key"] for c in ch]
        assert round(ch[0]["values"][0]) == F.NOTES.index(g.key) and ch[0]["values"][4] == 100.0
        # 5. En un estilo de rap hablado la IA no toca la voz
        while b.mixsvc.busy:
            qapp.processEvents(); time.sleep(0.01)
        events.clear()
        assert json.loads(b.mixer("mix", json.dumps({**mix, "profile": "boom_bap"})))["ok"]
        done = _wait(qapp, h, events, ("done", "error"))
        assert done and "rap" in done["tune_note"], done
        assert "tune" not in [c["key"] for c in json.loads(b.fxList(tid))["chain"]]
    finally:
        b._timer.stop()
        b._mixer_timer.stop()
        h.engine = None


def test_ia_sin_audio_ni_tonalidad(qapp, tmp_path, monkeypatch):
    """Nada inventado: sin audio en la pista lo dice; sin tonalidad segura la mezcla deja la voz como está."""
    monkeypatch.setenv("AFO_DATA_DIR", str(tmp_path / "datos"))
    svc = mixer_service.MixerService(lambda e: None)
    svc.approval = {"key": "C", "scale": "Mayor", "bpm": 90}
    assert svc.song_tone({"stems": [], "tune": {}}, sure=True)["key"] == "C"
    assert svc.song_tone({"stems": [], "tune": {"song": None}}, sure=True) is None      # una confirmación de otro proyecto no vale
    monkeypatch.setattr(mixer_service.load().confirm, "signature", lambda *a, **k: "x")      # hay instrumentos que escuchar
    svc._analyze = lambda p, panel="": setattr(svc, "analysis", {"key": "A", "scale": "Menor natural", "key_confidence": 0.4, "source_signature": "x"})
    assert svc.song_tone({"stems": [], "tune": {"song": None}}, sure=True) is None
    t = svc.song_tone({"stems": [], "tune": {"song": None}}, sure=False)
    assert t["key"] == "A" and not t["sure"]
