"""ASP-01: un tema es luz + color + fondo. La armonía se lee siempre, los colores salen de la imagen, los temas se
guardan y se comparten, y las perillas de cada efecto quedan en grupos (todas, una sola vez)."""
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

pytest.importorskip("PySide6")
from PySide6.QtGui import QGuiApplication, QImage
from PySide6.QtQml import QJSEngine

from allforone import backdrop, paths, themes

ROOT = Path(__file__).resolve().parents[1]
QML = ROOT / "app" / "allforone" / "qml"


@pytest.fixture(scope="module", autouse=True)
def qt():
    return QGuiApplication.instance() or QGuiApplication([])


@pytest.fixture(autouse=True)
def datos(tmp_path, monkeypatch):
    monkeypatch.setenv("AFO_DATA_DIR", str(tmp_path / "datos"))


def _js(*files):
    e = QJSEngine()
    for f in files:
        r = e.evaluate((QML / f).read_text(encoding="utf-8").replace(".pragma library", ""))
        assert not r.isError(), r.toString()

    def call(fn, *args):
        g = e.evaluate("(function(s) { return JSON.stringify(%s.apply(null, JSON.parse(s))) })" % fn)
        r = g.call([json.dumps(args)])
        assert not r.isError(), r.toString()
        return json.loads(r.toString())
    return e, call


def _lum(h):
    c = [int(h[k:k + 2], 16) / 255 for k in (1, 3, 5)]
    c = [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


def _ratio(a, b):
    x, y = _lum(a), _lum(b)
    return (max(x, y) + 0.05) / (min(x, y) + 0.05)


PAIRS = [p.split("/") for p in (
    "ink/bg ink/header ink/input ink/button ink/sidebar ink/panelBody ink/pn2 pressedInk/pressedBg inkOnAccent/accent chipInk/chip "
    "deviceInk/device deviceInk/deviceHead inkDim/device screenInk/screen screenInk/screenCard screenDim/screenCard screenInk/screenHover "
    "inkDim/s1 inkDim/s2 inkDim/s3 tipInk/tipBg lcd/lcdBg lcdSoft/lcdBg inkOnColor/rec recInk/s1 inkOnColor/ai inkOnColor/meterOk "
    "panelHeadInk/panelHead").split()]


def test_armonia_se_lee_con_cualquier_color():
    e, call = _js("theme/Harmony.js")
    src = (QML / "theme" / "Theme.qml").read_text(encoding="utf-8")
    i = src.index("readonly property var base: (") + len("readonly property var base: ")
    base = json.loads(e.evaluate("JSON.stringify(" + src[i:src.index("})", i) + 2] + ")").toString())
    looks = [{"hue": h} for h in range(0, 360, 10)] + [{"hue": h, "hues": [h, (h + k) % 360, (h + 2 * k) % 360]}
                                                       for h in range(0, 360, 45) for k in (30, 70, 110)]
    for light in themes.FAMILY:
        t = themes.load(light)
        spec = {**base, **t, "colors": {**base["colors"], **t.get("colors", {})}}
        assert call("recolor", spec, {"hue": -1}) == spec              # de fábrica: ni un color cambia
        for look in looks:
            o = call("recolor", spec, look)
            c = o["colors"]
            low = [(a, b, round(_ratio(c[a], c[b]), 2)) for a, b in PAIRS if _ratio(c[a], c[b]) < 4.5]
            low += [("pista", x) for x in o["tracks"] if _ratio(c["inkOnColor"], x) < 4.5]
            low += [(k, x) for k, x in o["modules"].items() if _ratio(c["inkOnColor"], x) < 4.5]
            assert not low, (light, look, low)
            for k in ("rec", "meterOk", "meterWarn", "meterPeak", "ledOff", "keyWhite"):
                assert c[k] == spec["colors"][k], k                    # lo que tiene significado no cambia
            assert o["style"] == spec["style"] and o["font"] == spec["font"]
            assert len(set(o["tracks"])) == 12, (light, look, o["tracks"])


def test_pareja_complementaria_o_de_la_imagen():
    _, call = _js("theme/Harmony.js")
    assert call("harmony", {"hue": 30})["second"] == 210               # sin imagen: el complementario
    assert call("harmony", {"hue": 30, "hues": [30, 140]})["second"] == 140
    assert call("harmony", {"hue": 30, "hues": [30, 60]})["second"] == 210     # colores parecidos: el complementario
    assert call("harmony", {"hue": -1}) is None


def _png(path, blocks, w=600, h=300):
    a = np.zeros((h, w, 4), np.uint8)
    a[..., 3] = 255
    x = 0
    for share, rgb in blocks:
        n = round(share * w)
        a[:, x:x + n, :3] = rgb
        x += n
    QImage(a.tobytes(), w, h, 4 * w, QImage.Format.Format_RGBA8888).copy().save(str(path))
    return str(path)


def _near(a, b):
    return min(abs(a - b), 360 - abs(a - b)) < 15


def test_matices_de_la_imagen(tmp_path):
    _, call = _js("theme/Harmony.js")
    naranja, turquesa = (190, 70, 30), (20, 130, 140)
    r = backdrop.prepare("image", _png(tmp_path / "a.png", [(0.7, naranja), (0.3, turquesa)]))
    want = [call("lch", "#%02x%02x%02x" % c)[2] for c in (naranja, turquesa)]
    assert len(r["hues"]) == 2 and _near(r["hues"][0], want[0]) and _near(r["hues"][1], want[1]), (r["hues"], want)
    assert backdrop.prepare("image", _png(tmp_path / "g.png", [(0.5, (60, 60, 60)), (0.5, (200, 200, 200))]))["hues"] == []
    again = backdrop.hues_of_files(r["layers"])                        # un fondo guardado antes de medir matices
    assert again and _near(again[0], r["hues"][0])


@pytest.mark.parametrize("kind", list(backdrop.SCENES))
def test_escenas(kind):
    r = backdrop.paint(kind, 150, "Oscuro")
    assert r["ok"] and r["mode"] == "parallax" and r["scene"] == kind and len(r["layers"]) == 4
    back, front = QImage(r["layers"][0]), QImage(r["layers"][3])
    assert back.width() == backdrop.W and back.pixelColor(10, 10).alpha() == 255
    assert front.pixelColor(10, 10).alpha() == 0                        # delante solo la silueta: se ve lo de atrás
    m = [Path(p).stat().st_mtime_ns for p in r["layers"]]
    assert backdrop.paint(kind, 150, "Oscuro")["layers"] == r["layers"] and m == [Path(p).stat().st_mtime_ns for p in r["layers"]]
    assert backdrop.paint(kind, 30, "Oscuro")["dir"] != r["dir"]
    assert not backdrop.paint("mar", 30, "Oscuro")["ok"]


def test_guardar_y_compartir_tema(tmp_path, monkeypatch):
    for n in themes.FAMILY:
        shutil.copytree(ROOT / "templates" / n, tmp_path / "templates" / n)
    monkeypatch.setattr(paths, "app_root", lambda: tmp_path)
    b = backdrop.prepare("image", _png(tmp_path / "a.png", [(1, (190, 70, 30))]))
    r = themes.save("Mi  tema: 1", "Claro", {"hue": 30, "auto": False}, {**b, "atten": 20, "intensity": 70, "zoneAlpha": 10})
    assert r["ok"] and Path(r["folder"]).name == "Mi tema 1"
    t = themes.load(r["name"])
    assert t["light"] == "Claro" and not t["dark"] and t["look"]["hue"] == 30 and t["colors"]["ink"] == themes.load("Claro")["colors"]["ink"]
    assert Path(t["backdrop"]["layers"][0]).parent == Path(r["folder"]) and t["backdrop"]["atten"] == 20
    assert "style" not in t and "font" not in t
    assert not themes.save("mi tema: 1", "Claro", {}, {})["ok"]         # no pisa otro
    assert not themes.save("Oscuro", "Claro", {}, {})["ok"] and not themes.save("  ", "Claro", {}, {})["ok"]
    shutil.move(r["folder"], tmp_path / "templates" / "De un amigo")    # compartir = copiar la carpeta
    assert Path(themes.load(r["name"])["backdrop"]["layers"][0]).is_file()
    f = tmp_path / "templates" / "De un amigo" / "theme.json"           # un tema no puede señalar archivos de fuera
    d = json.loads(f.read_text(encoding="utf-8"))
    d["backdrop"]["layers"] = ["../../a.png"]
    f.write_text(json.dumps(d), encoding="utf-8")
    assert themes.load(r["name"])["backdrop"] == {"mode": "none"}


@pytest.mark.motor
def test_perillas_de_cada_efecto_en_grupos():
    from allforone.engine_host import EngineHost
    cat = EngineHost.create().effect_catalog()
    cat = list(cat.values()) if isinstance(cat, dict) else cat
    _, call = _js("state/fxlayout.js")
    assert len(cat) >= 60
    for d in cat:
        d = json.loads(json.dumps(d))
        gs = call("groups", d)
        ids = [p["id"] for g in gs for p in g["params"]]
        assert sorted(ids) == sorted(p["id"] for p in d["params"] if not p["choices"]), d["key"]
        assert len(ids) == len(set(ids)), d["key"]
        titles = [g["title"] for g in gs]
        assert "Salida" not in titles[:-1], d["key"]                    # la salida, siempre lo último
        assert len(titles) == len(set(titles)) and all(len(t) <= 14 for t in titles), (d["key"], titles)
        assert all(call("knobW", g) >= 60 for g in gs)


@pytest.mark.motor
def test_ventana_completa(tmp_path):
    """La ventana real con un proyecto completo: 3 luces × 3 colores, 3 escenas, imagen, tema guardado y cargado."""
    env = {**os.environ, "AFO_DATA_DIR": str(tmp_path / "datos"), "PYTHONPATH": str(ROOT / "app")}
    r = subprocess.run([sys.executable, "-X", "utf8", str(ROOT / "tests" / "ventana_historial.py"), "aspecto", str(tmp_path)], env=env,
                       capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=400)
    f = tmp_path / "aspecto.json"
    assert f.is_file(), r.stdout[-2000:] + r.stderr[-2000:]
    o = json.loads(f.read_text(encoding="utf-8"))["r"]
    assert not any(o["low"].values()), o["low"]
    assert all(n == 4 and vis and low == [] for n, vis, _, low in o["scenes"].values()), o["scenes"]
    hues, look, accent, factory, low = o["image"]
    assert len(hues) == 2 and look["hue"] == hues[0] and accent != factory and not low
    assert o["repaint"] and o["saved"] and not o["again"] and o["factory"]
    same, folder, light, name = o["loaded"]
    assert same and Path(folder).name == "Atardecer" and light == "Claro" and name == "Atardecer"
    assert o["themes"] == ["Oscuro", "Grafito", "Claro", "Atardecer"]
