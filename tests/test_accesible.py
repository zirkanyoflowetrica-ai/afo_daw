"""ALFA-14: la interfaz se puede leer con un lector de pantalla y usar con el teclado. Ventana real, canción completa."""
import json

from test_historial import motor, run


@motor
def test_lector_de_pantalla_y_teclado(tmp_path):
    o = run("accesible", tmp_path, tmp_path / "data")
    print(json.dumps(o, ensure_ascii=False, indent=1))
    assert o.get("sin nombre") == []
    v = o["vistas"]
    assert v["Mezclador"]["deslizador"] >= 5 and v["Mezclador"]["botón"] >= 20
    assert all(sum(k.values()) >= 25 for k in v.values()), {n: sum(k.values()) for n, k in v.items()}
    assert o["pulsa"] and o["deslizador"][2] == 100
    assert o["tab de fábrica"] and o["misma vista"]
    got = [n for n in o["tab"] if n]
    assert len(got) >= 50 and len(set(got)) >= 25
    assert o["menú"] and o["menú abajo"] and o["menú"] != o["menú abajo"]
