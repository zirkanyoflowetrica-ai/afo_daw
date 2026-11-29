"""H1: tutorial «Tu primera canción» y Mezcla automática con instrumentos y batería del motor."""
import json
import re
import time

import numpy as np
import pytest
import soundfile as sf

import song_factory as F
from allforone import ai_music, mixer_service, tutorial
from allforone.engine_host import EngineHost, afo_audio

motor = pytest.mark.skipif(afo_audio is None, reason="afo_audio no compilado")


@pytest.fixture(scope="module")
def qapp():
    from PySide6.QtCore import QCoreApplication
    return QCoreApplication.instance() or QCoreApplication([])


def test_la_cancion_del_tutorial_esta_en_su_tono_y_dentro_de_sus_compases():
    s = tutorial.song()
    json.dumps(s)
    end = s["bars"] * 4
    for k, t in s["tracks"].items():
        assert t["midi"], k
        for start, length, pitch, vel in t["midi"]:
            assert 0 <= start and length > 0 and start + length <= end + 1e-6 and 1 <= vel <= 127, (k, start, length, vel)
            if t["type"] == "inst":
                assert pitch % 12 in {9, 11, 0, 2, 4, 5, 7}, (k, pitch)      # La menor natural
    assert [x["name"] for x in s["sections"]] == ["Intro", "Estrofa", "Estribillo", "Final"]
    for tag in ("[verse]", "[chorus]"):
        assert tag in s["lyrics"]
    # capas con IA: varios instrumentos, en secciones que existen, con movimientos distintos
    parts = [x["part"] for x in s["layers"]]
    assert len(set(parts)) == len(parts) >= 4 and set(parts) <= set(ai_music.PARTS)
    assert {x["section"] for x in s["layers"]} <= {x["name"] for x in s["sections"]}
    assert len({x["motion"] for x in s["layers"]}) >= 3 and "fijo" not in {x["motion"] for x in s["layers"]}


def test_la_voz_cantada_pide_letra_y_las_demas_partes_no():
    with pytest.raises(ValueError, match="letra"):
        ai_music.build_part_request({"part": ai_music.SUNG, "lyrics": "  "})
    r = ai_music.build_part_request({"part": ai_music.SUNG, "lyrics": tutorial.LYRICS, "bpm": 92, "key": "A minor"})
    assert r["track"] == "vocals" and r["lyrics"] == tutorial.LYRICS.strip() and r["vocal_language"] == "es"
    g = ai_music.build_part_request({"part": "Guitarra", "lyrics": "no se canta"})
    assert g["lyrics"] == "[Instrumental]" and "vocal_language" not in g


def _db(x):
    return 20 * np.log10(np.sqrt(np.mean(np.square(x))) + 1e-12)


def _mix(b, h, qapp, events, stems):
    events.clear()
    r = json.loads(b.mixer("mix", json.dumps({"stems": stems, "space": 45, "tune": {}})))
    assert r["ok"], r
    t0 = time.monotonic()
    while not any(e["type"] in ("done", "error") for e in events) and time.monotonic() - t0 < 240:
        qapp.processEvents()
        h.pump()
        time.sleep(0.005)
    done = next((e for e in events if e["type"] in ("done", "error")), None)
    assert done and done["type"] == "done", done
    return done


@motor
@pytest.mark.parametrize("genre", ["lofi", "balada"])
def test_mezcla_automatica_con_instrumentos_en_una_cancion_completa(genre, qapp, tmp_path, monkeypatch):
    """Canción entera (audios y voces) más una batería y un bajo del motor: todos entran en la mezcla, siguen
    siendo notas, y Ctrl+Z los devuelve a como estaban."""
    monkeypatch.setenv("AFO_DATA_DIR", str(tmp_path / "datos"))
    from allforone.bridge import Bridge
    song = F.write_song(genre, tmp_path / "stems")
    h = EngineHost.create()
    assert h.ok, h.error
    b = Bridge(h)
    events = []
    b.mixerEvent.connect(lambda s: events.append(json.loads(s)))
    try:
        eng, m = h.engine, mixer_service.load()
        stems = []
        for p in song["paths"]:
            d = mixer_service.describe(m, p)
            d["trackId"] = h.add_audio(p)["id"]
            stems.append(d)
        data = tutorial.song()["tracks"]

        def synth_track(name, mode, payload=None):
            r = json.loads(b.synthCreate(name, mode))
            assert r["ok"], r
            tid = r["track"]["id"] if "track" in r else r["id"]
            if payload:
                u = json.loads(b.synthUpdate(tid, json.dumps(payload)))
                assert u["ok"], u
            return tid

        synth = []
        for key, kind in (("drums", "Drums"), ("bass", "Bajo")):
            d = data[key]
            tid = synth_track(d["name"], 1 if key == "drums" else 0,
                              {"type": d["type"], "cfg": {"v": d["v"]}, "clips": [], "midi": d["midi"]})
            synth.append({"path": "", "name": d["name"], "synth": True, "trackId": tid, "role": "—", "kind": kind})

        # export_frozen: el audio de la pista, legible y con sonido; sin congelar no hay nada que copiar
        tid = synth[1]["trackId"]
        assert eng.freeze_track(tid, True) == ""
        out = tmp_path / "bajo.wav"
        assert eng.export_frozen(tid, str(out))
        y, _ = sf.read(str(out))
        assert np.isfinite(y).all() and _db(y) > -60
        assert eng.freeze_track(tid, False) == "" and not eng.export_frozen(tid, str(tmp_path / "no.wav"))

        before = {s["trackId"]: [e["key"] for e in eng.effects(s["trackId"])] for s in synth}
        snap = json.loads(b.mixer("snapshot", "{}"))
        assert snap["ok"], snap
        # una pista de instrumento vacía no entra ni impide mezclar
        empty = {"path": "", "name": "Vacía", "synth": True, "trackId": synth_track("Vacía", 0), "role": "—", "kind": "Piano"}
        done = _mix(b, h, qapp, events, stems + synth + [empty])
        assert done["applied"] == len(stems) + len(synth), done
        for s in synth:
            assert eng.effects(s["trackId"]) and not eng.track_frozen(s["trackId"]), s["name"]
        lv = eng.measure_mix()["tracks"]
        print(genre, {s["name"]: round(lv[s["trackId"]]["lufs_i"], 1) for s in stems + synth})
        lead = next(s for s in stems if s["kind"] == "Voz principal")
        assert lv[lead["trackId"]]["lufs_i"] > lv[synth[1]["trackId"]]["lufs_i"] - 3, lv

        # otra vez: los efectos de la mezcla anterior no se apilan
        n1 = {s["trackId"]: len(eng.effects(s["trackId"])) for s in synth}
        _mix(b, h, qapp, events, stems + synth)
        assert all(abs(len(eng.effects(t)) - n) <= 1 for t, n in n1.items()), n1

        # Ctrl+Z: los instrumentos vuelven a su cadena
        rr = json.loads(b.mixer("restore", json.dumps({"tracks": snap["tracks"]})))
        assert rr["ok"], rr
        assert {s["trackId"]: [e["key"] for e in eng.effects(s["trackId"])] for s in synth} == before
    finally:
        b._timer.stop()
        b._mixer_timer.stop()
        h.engine = None


def test_la_cancion_de_ejemplo_viene_completa():
    """El ejemplo que se distribuye: su voz al lado, con sonido, y sin rutas del equipo que lo hizo."""
    f = tutorial.example_file()
    if not f.is_file():
        pytest.skip("sin ejemplos/ en esta copia")
    text = f.read_text(encoding="utf-8")
    assert "Users" not in text and not re.search(r"[A-Z]:[\\/]", text)
    doc = json.loads(text)
    names = [t["name"] for t in doc["tracks"]]
    assert {"Batería", "Bajo", "Piano", "Pad", "Campanas"} <= set(names), names
    audio = [t for t in doc["tracks"] if t.get("rel")]
    assert audio, names
    for t in audio:
        y, sr = sf.read(str(f.parent / t["rel"]))
        assert len(y) > 5 * sr and _db(y) > -50, t["name"]
    capas = [t for t in audio if (t.get("gen") or {}).get("kind") == "part" and t["gen"]["cfg"]["part"] != ai_music.SUNG]
    assert len(capas) >= 4, names                      # la canción trae instrumentos hechos con IA, no solo notas
    assert not [t["name"] for t in capas if t["gen"]["fit"]["bad"]]
    assert all(t["aclips"][0]["length"] > 4 for t in capas)
