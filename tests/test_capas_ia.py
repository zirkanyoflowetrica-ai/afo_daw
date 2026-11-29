"""H2: capas de instrumentos hechas con IA sobre CANCIONES COMPLETAS de varios géneros, como las añadiría un
productor: en su tramo, a tiempo y en tono, con movimiento (automatización), y después la mezcla y el master
automáticos. La generación es de verdad (ACE-Step en la gráfica); el corte del tramo se prueba sin ella."""
import json
import time
from pathlib import Path

import numpy as np
import pytest
import soundfile as sf

import song_factory as F
from allforone import ai_music, mixer_service
from allforone.engine_host import EngineHost, afo_audio

motor = pytest.mark.skipif(afo_audio is None, reason="afo_audio no compilado")
gpu = pytest.mark.skipif(ai_music.engine_dir() is None or not ai_music.pack_status("partes")["installed"],
                         reason="sin motor ACE-Step o sin el sintetizador base")
PLATAFORMAS = "Plataformas (-14 LUFS, -2 dBTP)"

# género: dos capas (instrumento, primer compás, compases, movimiento, descripción)
CAPAS = {
    "trap": [("Guitarra", 2, 4, "pan", "clean electric guitar, sparse plucks, dark"),
             ("Cuerdas", 4, 4, "crece", "staccato strings, tense")],
    "balada": [("Cuerdas", 2, 4, "crece", "lush string section, sustained"),
               ("Guitarra", 1, 4, "pan", "acoustic guitar, gentle arpeggio")],
    "house": [("Sintetizador", 4, 8, "abre", "bright synth pluck, rhythmic"),
              ("Percusión", 2, 8, "pan", "shaker and congas")],
}


@pytest.fixture(scope="module")
def qapp():
    from PySide6.QtCore import QCoreApplication
    return QCoreApplication.instance() or QCoreApplication([])


class Session:
    """La canción en el motor y el puente de la interfaz."""

    def __init__(self, genre, folder, qapp):
        from allforone.bridge import Bridge
        self.qapp = qapp
        self.song = F.write_song(genre, folder)
        self.g = self.song["genre"]
        self.h = EngineHost.create()
        assert self.h.ok, self.h.error
        self.b = Bridge(self.h)
        self.ai, self.mix = [], []
        self.b.aiEvent.connect(lambda s: self.ai.append(json.loads(s)))
        self.b.mixerEvent.connect(lambda s: self.mix.append(json.loads(s)))
        self.stems = []
        m = mixer_service.load()
        for p in self.song["paths"]:
            d = mixer_service.describe(m, p)
            d["trackId"] = self.h.add_audio(p)["id"]
            self.stems.append(d)

    def call(self, name, *a):
        r = json.loads(getattr(self.b, name)(*a))
        assert r["ok"], (name, r)
        return r

    def wait(self, events, cond, secs):
        t0 = time.monotonic()
        while not any(cond(e) for e in events) and time.monotonic() - t0 < secs:
            self.qapp.processEvents()
            self.h.pump()
            time.sleep(0.01)
        return next((e for e in events if cond(e)), None)

    def close(self):
        self.b._timer.stop()
        self.b._mixer_timer.stop()
        self.h.engine = None


@motor
@pytest.mark.parametrize("genre", ["rock", "lofi"])
def test_el_tramo_que_escucha_la_ia_es_el_pedido(genre, qapp, tmp_path, monkeypatch):
    """Sin IA: el contexto que recibe el generador empieza en el compás pedido, dura segundos enteros, y al
    regenerar una pista no se la oye a ella misma."""
    monkeypatch.setenv("AFO_DATA_DIR", str(tmp_path / "datos"))
    s = Session(genre, tmp_path / "stems", qapp)
    try:
        bar = 240 / s.g.bpm
        full = tmp_path / "toda.wav"
        assert s.h.engine.render_to_wav(str(full))
        x, sr = sf.read(str(full), always_2d=True)
        got = {}

        def stub(opts, src):
            got.update(opts=dict(opts), y=sf.read(str(src), always_2d=True)[0], sr=sf.info(str(src)).samplerate)
            return {"started": True}
        monkeypatch.setattr(s.b.ai, "generate_part", stub)
        a, b = 2 * bar, 4 * bar
        s.call("aiPart", json.dumps({"part": "Guitarra", "bpm": s.g.bpm, "range": [a, b]}))
        y = got["y"]
        assert got["sr"] == sr and len(y) % sr == 0 and len(y) >= 10 * sr and len(y) >= (b - a) * sr
        assert got["opts"]["range"] == pytest.approx([a, b]) and got["opts"]["duration"] == len(y) / sr
        lead = got["opts"]["lead"]
        assert 0 <= lead <= a and abs(lead / bar - round(lead / bar)) < 1e-6, "el contexto empieza en un compás"
        assert len(y) >= min(24, int(len(x) / sr)) * sr, "oye la canción, no solo el tramo"
        i = int(round((a - lead) * sr))
        n = min(len(y), len(x) - i)
        assert np.abs(y[:n] - x[i:i + n]).max() < 2e-3, "es el trozo exacto de la canción"
        # un tramo vacío o sin sonido se rechaza con su motivo
        r = json.loads(s.b.aiPart(json.dumps({"part": "Guitarra", "bpm": s.g.bpm, "range": [len(x) / sr + 5, len(x) / sr + 20]})))
        assert not r["ok"] and "tramo" in r["error"]
        # regenerar: la pista excluida no suena en el contexto y vuelve a sonar después
        tid = s.stems[0]["trackId"]
        s.call("aiPart", json.dumps({"part": "Batería", "bpm": s.g.bpm, "range": [a, b], "exclude": tid}))
        diff = got["y"][:n] - y[:n]
        assert got["opts"]["lead"] == pytest.approx(lead)
        assert np.sqrt(np.mean(diff ** 2)) > 1e-3
        again = tmp_path / "otra.wav"
        assert s.h.engine.render_to_wav(str(again))
        z, _ = sf.read(str(again), always_2d=True)
        m = min(len(z), len(x))
        assert np.abs(z[:m] - x[:m]).max() < 2e-3, "la pista excluida queda como estaba"
    finally:
        s.close()


def _motion(s, tid, kind, a, b, bar):
    """Lo mismo que state/Sequencer.qml · applyMotion: automatización sobre un Gain o un EQ de la capa."""
    key, param = ("eq", "lpf") if kind == "abre" else ("gain", "pan" if kind == "pan" else "output")
    pts = {"crece": [[a, -12], [a + (b - a) * 0.7, -2], [b, 0]], "abre": [[a, 1000], [a + (b - a) / 2, 3000], [b, 20000]],
           "pan": [[a + i * 2 * bar, 55 if i % 2 else -55] for i in range(int((b - a) / (2 * bar)) + 1)]}[kind]
    if len(pts) < 2:
        pts.append([b, pts[0][1]])
    fx = s.call("fxAdd", tid, key, -1)["effect"]
    s.call("fxSetAutomation", fx["id"], param, json.dumps(pts))
    return fx["id"], param


@motor
@gpu
@pytest.mark.parametrize("genre", list(CAPAS))
def test_capas_de_ia_en_una_cancion_completa(genre, qapp, tmp_path, monkeypatch):
    monkeypatch.setenv("AFO_DATA_DIR", str(tmp_path / "datos"))
    s = Session(genre, tmp_path / "stems", qapp)
    try:
        bar, key = 240 / s.g.bpm, s.g.key + (" minor" if s.g.minor else " major")
        layers = []
        for n, (part, at, bars, motion, prompt) in enumerate(CAPAS[genre]):
            a, b = at * bar, min((at + bars) * bar, s.g.seconds)
            for again in range(2):               # marca roja: se pide otra versión (↻), como haría quien produce
                s.ai.clear()
                s.call("aiPart", json.dumps({"part": part, "prompt": prompt, "bpm": s.g.bpm, "key": key,
                                             "seed": 21 + n + 100 * again, "range": [a, b]}))
                done = s.wait(s.ai, lambda e: e.get("phase") == "done", 900)
                assert done and done["ok"], done
                fit, rng = done["meta"]["fit"], done["meta"]["range"]
                print(genre, part, {k: fit[k] for k in ("shift", "gain", "key", "active", "copy", "tries", "bad")}, done["meta"]["seconds"], "s")
                if not fit["bad"]:
                    break
            assert rng == pytest.approx([a, b], abs=1e-3)
            assert not fit["bad"], (genre, part, fit)
            assert sf.info(done["path"]).duration >= b - a - 0.1
            tid = s.h.add_audio(done["path"])["id"]
            s.call("clipEdit", tid, json.dumps({"op": "set", "clips": [
                {"start": max(0, a + fit["shift"]), "length": b - a, "offset": 0, "fade_in": 0.02, "fade_out": 0.08}]}))
            s.h.engine.set_track_gain_db(tid, fit["gain"])
            fx = _motion(s, tid, motion, a, b, bar)
            layers.append({"path": done["path"], "tid": tid, "fx": fx, "range": (a, b), "part": part, "motion": motion, "gain": fit["gain"]})
        assert len({Path(x["path"]).name for x in layers}) == len(layers)
        # dos instrumentos distintos, no el mismo audio
        u, v = (sf.read(x["path"])[0].mean(axis=1) for x in layers[:2])
        k = min(len(u), len(v))
        assert abs(np.corrcoef(u[:k], v[:k])[0, 1]) < 0.6

        def alone(tid, name):
            p = tmp_path / name
            s.h.engine.set_track_solo(tid, True)
            assert s.h.engine.render_to_wav(str(p))
            s.h.engine.set_track_solo(tid, False)
            return sf.read(str(p), always_2d=True)

        for x in layers:                        # suena en su tramo y en ningún otro; y se mueve
            y, sr = alone(x["tid"], f"sola_{x['part'].split()[0]}.wav")
            a, b = (int(t * sr) for t in x["range"])
            db = lambda z: 20 * np.log10(np.sqrt(np.mean(z ** 2)) + 1e-9) if len(z) else -180  # noqa: E731
            assert db(y[a:b]) > -50, (x["part"], db(y[a:b]))
            assert db(y[:max(0, a - sr // 4)]) < -70 and db(y[b + sr:]) < -60, x["part"]
            if x["motion"] == "pan":
                e = [np.sqrt((y[i:i + sr] ** 2).mean(axis=0)) for i in range(a, b - sr, sr // 2)]
                side = [20 * np.log10((l + 1e-7) / (r + 1e-7)) for l, r in e if max(l, r) > 1e-4]
                assert max(side) - min(side) > 3, (x["part"], side)

        # mezcla automática con todo, capas incluidas: el movimiento sigue y la voz manda
        stems = list(s.stems)
        m = mixer_service.load()
        for x in layers:
            d = mixer_service.describe(m, x["path"])
            d["trackId"] = x["tid"]
            d["name"] = f"{x['part']} (IA)"
            stems.append(d)
        s.mix.clear()
        s.call("mixer", "mix", json.dumps({"stems": stems, "space": 45, "tune": {}}))
        done = s.wait(s.mix, lambda e: e["type"] in ("done", "error"), 300)
        assert done and done["type"] == "done" and done["applied"] == len(stems), done
        for x in layers:
            chain = s.h.engine.effects(x["tid"])
            assert any(e["id"] == x["fx"][0] and e["enabled"] for e in chain), (x["part"], chain)
        lanes = s.call("dawLanes", json.dumps([x["tid"] for x in layers]))["tracks"]
        assert all(any(l["effect"] == x["fx"][0] for l in lanes[str(x["tid"])]["lanes"]) for x in layers), lanes
        lv = s.h.engine.measure_mix()["tracks"]
        print(genre, {d["name"]: round(lv[d["trackId"]]["lufs_i"], 1) for d in stems})
        lead = next(d for d in stems if d["kind"] == "Voz principal")
        for x in layers:
            assert lv[lead["trackId"]]["lufs_i"] > lv[x["tid"]]["lufs_i"] + 1, (x["part"], lv)

        st = s.call("mixer", "master", json.dumps({"preset": PLATAFORMAS}))["stats"]
        assert abs(st["lufs_i"] + 14) < 1.0 and st["max_peak_db"] <= -1.9, st
        out = tmp_path / "final.wav"
        assert s.h.engine.render_to_wav(str(out))
        y, _ = sf.read(str(out))
        assert np.isfinite(y).all() and np.abs(y).max() <= 1.0
    finally:
        s.close()
