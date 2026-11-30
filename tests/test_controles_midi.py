"""ALFA-13 y ALFA-12: perillas del controlador y salida por pista. Ventana real con una canción completa."""
import json
from pathlib import Path

from test_historial import motor, run

JS = Path(__file__).resolve().parents[1] / "app/allforone/qml/state/midimap.js"


def test_el_control_espera_a_ser_alcanzado():
    from PySide6.QtCore import QCoreApplication
    from PySide6.QtQml import QJSEngine
    QCoreApplication.instance() or QCoreApplication([])
    e = QJSEngine()
    e.evaluate(JS.read_text(encoding="utf-8").replace(".pragma library", ""))

    def takes(*a):
        return e.evaluate("takes(" + ",".join("undefined" if x is None else str(x) for x in a) + ")").toBool()
    assert not takes(0.7, 0.1, -1, None)          # lejos: no salta
    assert not takes(0.7, 0.5, 0.1, None)         # se acerca: todavía no
    assert takes(0.7, 0.69, 0.5, None)            # lo alcanza
    assert takes(0.7, 0.9, 0.5, None)             # lo cruza
    assert takes(0.9, 0.2, 0.9, 0.9)              # ya lo lleva: sigue aunque vaya rápido
    assert not takes(0.3, 0.8, 0.9, 0.9)          # se movió en pantalla: hay que volver a alcanzarlo


@motor
def test_perillas_y_salidas(tmp_path):
    o = run("midi", tmp_path, tmp_path / "data")
    print(json.dumps(o, ensure_ascii=False, indent=1))
    assert o["paso 1"] and o["paso 2"].startswith("Volumen de")
    assert len(o["mapa"]) == 5 and o["aprender apagado"]
    assert o["antes de alcanzarlo"] == 40 and o["después"] == 71
    assert o["paneo"] == 100 and o["master"] == 100
    assert o["orden"] and o["orden otra vez"]
    assert abs(o["efecto"][0] - o["efecto"][2]) < 1e-3
    assert o["otro canal no mueve"] == 71
    assert o["guardado"] and o["proyecto nuevo sin controles"]
    assert o["abierto"][0] == len(o["abierto"][1]) == 5 and "Pista quitada" not in o["abierto"][1]
    assert abs(o["sigue moviendo"][1] - 47) <= 1
    assert o["salida que falta"] == ["", "Salida que no existe 7/8", []] and o["deshacer la salida"] == ""
    if o["otras salidas"]:
        assert o["por otra"][0] == o["por otra"][1] and o["por otra"][2] and o["de vuelta"] == []
