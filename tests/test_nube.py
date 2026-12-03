"""Nube: subir versiones completas de un proyecto a una carpeta sincronizada, verlas y abrirlas en otro equipo. Ninguna
versión se pisa, se avisa si otra persona subió algo y un paquete dañado o malicioso no entra."""
import json
import os
import subprocess
import sys
import zipfile
from pathlib import Path

import numpy as np
import pytest
import soundfile as sf

from allforone import cloud, project

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(autouse=True)
def datos(tmp_path, monkeypatch):
    monkeypatch.setattr(cloud.paths, "user_data_dir", lambda: tmp_path / "datos")


def song(folder, name="Cumbia", hz=220):
    folder.mkdir(parents=True, exist_ok=True)
    t = np.arange(44100) / 44100
    f = folder / "guitarra.wav"
    sf.write(str(f), .3 * np.sin(2 * np.pi * hz * t), 44100)
    return {"format": project.FORMAT, "version": project.VERSION, "bpm": 100, "meter": 4, "master_fx": [], "tracks": [
        {"uid": "a", "type": "audio", "name": "Guitarra", "path": str(f), "vol": 70, "pan": 50, "fx": []},
        {"uid": "b", "type": "inst", "name": "Bajo", "vol": 70, "pan": 50, "cfg": {"v": 1}, "midi": [[0, 1, 40, 100]], "fx": []}]}


def test_subir_ver_y_abrir_en_otro_equipo(tmp_path):
    nube = tmp_path / "OneDrive"
    nube.mkdir()
    r = cloud.publish(song(tmp_path / "pc1"), "Cumbia: ¿verano?", nube, "Ana", "Primera idea")
    assert r["n"] == 1 and r["missing"] == [] and r["newer"] == []
    raw = zipfile.ZipFile(r["path"])
    for n in raw.namelist():                                 # nada de tu equipo dentro
        assert b"pc1" not in raw.read(n) or n.endswith(".wav")
        assert str(tmp_path).encode() not in raw.read(n)
    assert not list(nube.rglob("*.subiendo"))
    (tmp_path / "pc1").rename(tmp_path / "apagado")           # otro equipo: los originales no están
    ps = cloud.versions(nube)
    assert len(ps) == 1 and ps[0]["name"] == "Cumbia: ¿verano?"
    v = ps[0]["versions"][0]
    assert (v["who"], v["note"], v["tracks"], v["bpm"]) == ("Ana", "Primera idea", 2, 100)
    o = cloud.fetch(v["path"], tmp_path / "pc2")
    d = project.load(o["afo"])
    assert d["missingFiles"] == [] and d["cloud"] == {"project": r["project"], "rev": r["rev"]}
    assert Path(d["tracks"][0]["path"]).is_file() and d["tracks"][1]["midi"] == [[0, 1, 40, 100]]
    again = cloud.fetch(v["path"], tmp_path / "pc2")          # abrirla dos veces no pisa la primera
    assert again["afo"] != o["afo"]


def test_dos_personas_a_la_vez_no_se_pisan(tmp_path):
    nube = tmp_path / "Drive"
    nube.mkdir()
    r1 = cloud.publish(song(tmp_path / "a"), "Rap", nube, "Ana")
    base = {"project": r1["project"], "rev": r1["rev"]}
    beto = project.load(cloud.fetch(r1["path"], tmp_path / "beto")["afo"])
    r2 = cloud.publish(beto, "Rap", nube, "Beto")
    assert r2["n"] == 2 and r2["newer"] == [] and r2["project"] == r1["project"]
    r3 = cloud.publish({**song(tmp_path / "a"), "cloud": base}, "Rap", nube, "Ana")     # no había visto la de Beto
    assert r3["n"] == 3 and [(x["n"], x["who"]) for x in r3["newer"]] == [(2, "Beto")]
    ps = cloud.versions(nube)
    assert len(ps) == 1 and [v["n"] for v in ps[0]["versions"]] == [3, 2, 1]
    assert [v["tip"] for v in ps[0]["versions"]] == [True, True, False]
    r4 = cloud.publish({**song(tmp_path / "a"), "cloud": {"project": r3["project"], "rev": r3["rev"]}}, "Rap", nube, "Ana")
    assert [x["n"] for x in r4["newer"]] == [2]
    otro = cloud.publish(song(tmp_path / "c"), "Rap", nube, "Cris")                     # mismo nombre, otro proyecto
    assert Path(otro["path"]).parent != Path(r1["path"]).parent and len(cloud.versions(nube)) == 2


def test_paquetes_danados_o_maliciosos_no_entran(tmp_path):
    nube = tmp_path / "n"
    nube.mkdir()
    r = cloud.publish(song(tmp_path / "a"), "X", nube)
    good = Path(r["path"])
    data = good.read_bytes()

    def remake(change, extra=None):
        out = tmp_path / "malo.afoz"
        with zipfile.ZipFile(good) as z, zipfile.ZipFile(out, "w") as w:
            m = json.loads(z.read(cloud.MANIFEST))
            change(m)
            for n in z.namelist():
                if n != cloud.MANIFEST:
                    w.writestr(n, z.read(n))
            for n, b in (extra or {}).items():
                w.writestr(n, b)
            w.writestr(cloud.MANIFEST, json.dumps(m))
        return out

    def evil(name):
        def c(m):
            m["files"][name] = {"size": 3, "sha256": "0"}
        return remake(c, {name: b"abc"})
    for n in ("../fuera.wav", "Audios/../../fuera.wav", "C:/x.wav", "Audios/x.exe", "Audios/x.afo", "/x.wav", "Audios\\x.wav", "Audios/con.wav",
              "Audios/a:b.wav", "run.bat", "Audios/x.wav."):
        with pytest.raises(cloud.CloudError):
            cloud.fetch(evil(n), tmp_path / "d")
    (tmp_path / "cortado.afoz").write_bytes(data[:len(data) // 2])
    roto = bytearray(data)
    roto[200] ^= 255
    (tmp_path / "roto.afoz").write_bytes(roto)

    def size(m):
        m["files"]["Audios/guitarra.wav"]["size"] = 10
    for bad in (tmp_path / "cortado.afoz", tmp_path / "roto.afoz", remake(size), remake(lambda m: m.update(version=99)),
                remake(lambda m: m.update(format="zip")), remake(lambda m: m["files"].pop(m["afo"])), tmp_path / "no.afoz"):
        with pytest.raises(cloud.CloudError):
            cloud.fetch(bad, tmp_path / "d")
    assert not (tmp_path / "d").exists() or not [p for p in (tmp_path / "d").iterdir()]   # no deja restos
    assert not (tmp_path / "fuera.wav").exists()
    (good.parent / "medio.afoz").write_bytes(b"PK")           # a medio sincronizar: la lista sigue
    assert len(cloud.versions(nube)) == 1


def test_lugares(tmp_path, monkeypatch):
    od, extra = tmp_path / "OneDrive", tmp_path / "Servidor"
    od.mkdir(), extra.mkdir()
    (tmp_path / "appdata" / "Dropbox").mkdir(parents=True)
    (tmp_path / "Mi Dropbox").mkdir()
    (tmp_path / "appdata" / "Dropbox" / "info.json").write_text(json.dumps({"personal": {"path": str(tmp_path / "Mi Dropbox")}}))
    for k in ("OneDriveConsumer", "OneDriveCommercial"):
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setenv("OneDrive", str(od))
    monkeypatch.setenv("APPDATA", str(tmp_path / "appdata"))
    monkeypatch.setattr(cloud.Path, "home", lambda: tmp_path / "nadie")
    monkeypatch.setattr(cloud, "_drive_letters", lambda: iter(()))
    assert [p["name"] for p in cloud.places()] == ["OneDrive", "Dropbox"]
    cloud.add_place(str(extra))
    assert [p["name"] for p in cloud.places()][-1] == "Servidor" and cloud.settings()["place"] == str(extra.resolve())
    with pytest.raises(cloud.CloudError):
        cloud.add_place(str(tmp_path / "nada"))
    with pytest.raises(cloud.CloudError):
        cloud.publish(song(tmp_path / "a"), "X", tmp_path / "nada")


@pytest.mark.motor
def test_cancion_completa_sube_y_se_abre_igual(tmp_path):
    """La ventana real: canción entera (instrumentos, voces, bus, efectos) a la nube y abierta desde ella."""
    env = dict(os.environ, PYTHONPATH=str(ROOT / "app"), AFO_DATA_DIR=str(tmp_path / "data"), PYTHONIOENCODING="utf-8", AFO_GENERO="1")
    r = subprocess.run([sys.executable, "-X", "utf8", str(ROOT / "tests" / "ventana_historial.py"), "nube", str(tmp_path)], env=env,
                       capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=420)
    f = tmp_path / "nube.json"
    assert f.is_file(), r.stdout[-1500:] + r.stderr[-3000:]
    o = json.loads(f.read_text(encoding="utf-8"))
    assert o["subida"]["n"] == 1 and o["subida"]["missing"] == []
    assert o["igual"] == [] and o["segunda"] == 2 and o["lista"] == [2, 1]
    assert abs(o["nivel"][0][0] - o["nivel"][1][0]) < .1
