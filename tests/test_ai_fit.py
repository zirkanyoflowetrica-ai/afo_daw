"""H2: cómo se mide si una capa de IA encaja (ai_fit.py), sobre canciones enteras de todos los géneros: lo que está
bien pasa, y lo desplazado, lo de otro tono, lo mudo y lo copiado se descubre."""
from pathlib import Path

import numpy as np
import pytest
import soundfile as sf

import song_factory as F
from allforone import ai_fit

TONAL = ("Bajo", "808", "Piano", "Pad", "Guitarra", "Sinte", "Synth", "gtr")


@pytest.fixture(scope="module", params=sorted(F.TODOS))
def song(request, tmp_path_factory):
    folder = tmp_path_factory.mktemp(request.param)
    s = F.write_song(request.param, folder)
    g = s["genre"]
    audio = {p: sf.read(p)[0].mean(axis=1) for p in s["paths"]}
    inst = next(p for p in s["paths"] if any(k.lower() in Path(p).name.lower() for k in ("pad", "piano", "synth", "sint", "gtr", "guitar")))
    rest = folder / "resto.wav"
    sf.write(str(rest), sum(v for k, v in audio.items() if k != inst) * 0.5, F.SR)
    return {"g": g, "inst": inst, "rest": str(rest), "audio": audio, "folder": folder,
            "key": g.key + (" minor" if g.minor else " major")}


def _m(song, path, part="Piano / teclados"):
    return ai_fit.measure(str(path), song["rest"], part, song["g"].bpm, song["key"])


def test_una_parte_de_la_cancion_encaja(song):
    f = _m(song, song["inst"])
    print(song["key"], f["key"], f["shift"], f["copy"], f["marks"])
    assert not f["bad"] and f["marks"]["key"]["state"] == "ok" and f["copy"] < ai_fit.COPY
    assert abs(f["shift"]) <= 0.12 and -24 <= f["gain"] <= 9
    assert all(m["text"] for m in f["marks"].values())


def test_fuera_de_tono_se_descubre(song):
    import librosa
    y = librosa.effects.pitch_shift(song["audio"][song["inst"]].astype(np.float32), sr=F.SR, n_steps=1)
    p = song["folder"] / "subida.wav"
    sf.write(str(p), y, F.SR)
    f = _m(song, p)
    assert f["bad"] and f["marks"]["key"]["state"] == "bad", f


def test_muda_y_copiada_se_descubren(song):
    p = song["folder"] / "muda.wav"
    sf.write(str(p), np.zeros(F.SR * 12), F.SR)
    assert _m(song, p)["bad"]
    f = _m(song, song["rest"])
    assert f["bad"] and f["copy"] >= 0.95 and f["marks"]["level"]["state"] == "bad", f


def test_una_percusion_no_se_juzga_por_el_tono(song):
    f = _m(song, song["inst"], "Percusión")
    assert f["marks"]["key"]["state"] == "na" and f["key"] is None


def test_llegar_tarde_se_corrige(tmp_path):
    """El mismo ritmo 45 ms tarde: se mide y se corrige en casi todos los géneros, y una voz nunca se mueve."""
    found = {}
    for name in sorted(F.TODOS):
        s = F.write_song(name, tmp_path / name)
        g = s["genre"]
        rhythm = [p for p in s["paths"] if any(k in Path(p).name.lower() for k in ("drum", "kick", "snare", "clap", "hats"))]
        x = sum(sf.read(p)[0].mean(axis=1) for p in rhythm) * 0.5
        base, late = tmp_path / f"{name}_a.wav", tmp_path / f"{name}_b.wav"
        sf.write(str(base), x, F.SR)
        d = int(0.045 * F.SR)
        sf.write(str(late), np.concatenate([np.zeros(d), x[:-d]]), F.SR)
        key = g.key + (" minor" if g.minor else " major")
        f = ai_fit.measure(str(late), str(base), "Percusión", g.bpm, key)
        found[name] = f["shift"]
        assert ai_fit.measure(str(late), str(base), "Coros", g.bpm, key)["shift"] == 0.0
        if f["shift"]:
            assert abs(f["shift"] + 0.045) < 0.012, (name, f)
        assert ai_fit.measure(str(base), str(base), "Percusión", g.bpm, key)["shift"] == 0.0
    print(found)
    assert sum(1 for v in found.values() if v) >= len(found) - 1, found


def test_un_tramo_se_mide_contra_su_trozo(song):
    """Lo generado para una sección se compara con esa sección, no con el principio de la canción."""
    sec = 60 / song["g"].bpm * 8
    y = song["audio"][song["inst"]]
    a = int(sec * F.SR)
    p = song["folder"] / "tramo.wav"
    sf.write(str(p), y[a:a * 2], F.SR)
    f = ai_fit.measure(str(p), song["rest"], "Piano / teclados", song["g"].bpm, song["key"], sec, sec)
    assert f["marks"]["key"]["state"] in ("ok", "warn") and f["active"] > 0.3, f
