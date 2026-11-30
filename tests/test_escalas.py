"""ALFA-19: la ventana a 100, 125, 150 y 200 % de escala, del tamaño útil de pantallas reales (sin la barra de tareas)."""
import json

import pytest

from test_historial import motor, run

# pantalla de 1920×1080 a cada escala; a 200 %, la de 3840×2160 no cabe en este monitor: se prueba la de 2560×1440
CASOS = {"1": "1920x1032,1366x720", "1.25": "1536x816,1280x720", "1.5": "1280x672", "2": "960x560"}


@motor
@pytest.mark.parametrize("factor", CASOS)
def test_cabe_todo(factor, tmp_path, monkeypatch):
    monkeypatch.setenv("QT_SCALE_FACTOR", factor)
    monkeypatch.setenv("AFO_TAMANOS", CASOS[factor])
    o = run("escala", tmp_path, tmp_path / "data")
    print(json.dumps(o, ensure_ascii=False, indent=1))
    assert o.get("mal") == {} and len(o["medidos"]) == 3 * len(CASOS[factor].split(","))
    assert abs(o["escala"] - float(factor)) < 0.01 or o["escala"] >= float(factor)
