"""ALFA-03: tutorial de todo. Cada módulo, efecto e instrumento tiene su lección, y la lista de escucha se guarda."""
import json
import re
from pathlib import Path

import pytest

from allforone import lecciones
from allforone.actions import actions
from allforone.engine_host import EngineHost, afo_audio
from allforone.fx_presets import FACTORY
from test_historial import run

QML = Path(__file__).resolve().parents[1] / "app" / "allforone" / "qml"
motor = pytest.mark.skipif(afo_audio is None, reason="afo_audio no compilado")


def insts():
    s = (QML / "state" / "Sequencer.qml").read_text(encoding="utf-8")
    return re.findall(r'\["([^"]+)", "([^"]+)"\]', s[s.index("property var insts"):s.index("// Filas del Piano roll")])


@motor
def test_hay_una_leccion_de_cada_cosa():
    cat = EngineHost.effect_catalog()
    chs = lecciones.chapters(cat, insts())
    alls = [x for c in chs for x in c["lessons"]]
    ids = [x["id"] for x in alls]
    assert len(set(ids)) == len(ids) >= 148
    assert {x["key"] for x in alls if x["kind"] == "fx"} == {d["key"] for d in cat} - set(lecciones._FX_PARTS) == set(lecciones.FX)
    assert len(lecciones.INST) == len(insts()) == sum(x["kind"] == "inst" for x in alls) == 16
    acts = {a["id"] for a in actions()}
    names = set(re.findall(r'objectName: "([^"]+)"', "".join(p.read_text(encoding="utf-8") for p in QML.rglob("*.qml"))))
    for x in alls:
        assert x["text"] and x["hear"] and len(x["text"]) <= lecciones.LINE and len(x["hear"]) <= lecciones.LINE, x
        if x["kind"] == "fx":
            assert x["preset"] in FACTORY[x["key"]], x
        if x["go"].startswith("orden:"):
            assert x["go"][6:] in acts, x
        if x["kind"] == "flow" and x["show"]:
            assert x["show"] in names or any(n.endswith("_") and x["show"].startswith(n) for n in names), x


def test_la_lista_de_escucha_se_guarda_y_se_lee(tmp_path, monkeypatch):
    monkeypatch.setenv("AFO_DATA_DIR", str(tmp_path))
    assert lecciones.verdicts() == {}
    lecciones.set_verdict("fx.eq", True)
    lecciones.set_verdict("fx.space", False, "  metálica  ")
    d = lecciones.set_verdict("inst.0", True, "muy bien")
    assert d["fx.space"]["note"] == "metálica" and lecciones.verdicts() == d
    assert "inst.0" not in lecciones.set_verdict("inst.0", None)
    (tmp_path / "escucha.json").write_text("roto{", encoding="utf-8")
    assert lecciones.verdicts() == {}                  # un archivo dañado no impide abrir el tutorial
    lecciones.set_verdict("fx.space", False, "metálica")
    chs = [{"title": "Reverb", "lessons": [{"id": "fx.space", "title": "Space", "hear": "sala"}, {"id": "fx.x", "title": "X", "hear": "eco"}]}]
    t = lecciones.report(chs, "1.0")
    assert "0 bien · 1 con fallo · 1 por escuchar" in t and "**Space** (Reverb): metálica" in t and "- X (Reverb): eco" in t


@motor
def test_cada_leccion_se_prueba_y_el_proyecto_vuelve_a_como_estaba(tmp_path):
    o = run("lecciones", tmp_path, tmp_path / "data")
    print(json.dumps(o, ensure_ascii=False, indent=1))
    assert o["lecciones"] >= 148 and o["mal"] == [], o
    quiet = {"inst.11", "inst.13", "fx.denoise"}       # los que piden un sonido tuyo, y el que solo deja oír el soplido
    assert {m.split()[0] for m in o["mudos"]} <= quiet, o["mudos"]
    assert "1 bien · 1 con fallo" in o["lista"]
