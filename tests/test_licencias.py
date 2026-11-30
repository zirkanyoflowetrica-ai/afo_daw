"""ALFA-08: el paquete lleva el texto de licencia de todo lo que contiene y dice dónde está su código."""
import importlib.metadata as meta
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import licencias                                                    # noqa: E402


@pytest.mark.skipif(not (ROOT / ".deps" / "juce-src").is_dir(), reason="sin las fuentes de JUCE y Tracktion")
def test_hay_texto_de_licencia_de_todo(tmp_path):
    assert licencias.write(tmp_path, "9.9.9") == []
    t = (tmp_path / "licencias" / "LEEME.md").read_text(encoding="utf-8")
    assert "AGPL" in t and "v9.9.9" in t and licencias.SOURCE in t and "Built with Llama" in t
    for name, _, files in licencias.collect()[0]:
        got = [p for p in (tmp_path / "licencias" / name).iterdir() if p.stat().st_size > 200 or p.name == "NOTICE"]
        assert len(got) >= 1 and len(list((tmp_path / "licencias" / name).iterdir())) == len(files), name
    assert str(ROOT) not in t and "Users" not in t


def test_lo_que_empaqueta_nuitka_esta_en_la_lista():
    """El último informe de empaquetado: ningún paquete de Python dentro del EXE sin su texto."""
    import glob
    import os
    import xml.etree.ElementTree as E
    reports = sorted(glob.glob(str(ROOT / "logs" / "nuitka_report_*.xml")), key=os.path.getmtime)
    if not reports:
        return
    inside = {d.get("name").lower() for d in E.parse(reports[-1]).getroot().iter("distribution")}
    known = {n.lower() for n in licencias.PYTHON} | {"shiboken6"} | {n for n in inside if n.startswith("pyside6")}
    assert inside <= known, inside - known
    assert all(meta.distribution(n) for n in licencias.PYTHON)


def test_el_paquete_no_lleva_chromium_ni_qt_solo_gpl():
    ps = (ROOT / "tools" / "package.ps1").read_text(encoding="utf-8-sig")
    for dll in ("qt6webengine*", "qt6charts*", "qt6datavisualization*", "qt6virtualkeyboard*", "qt6quick3d*"):
        assert f"--noinclude-dlls={dll}" in ps
    assert "licencias.py" in ps
