"""ALFA-13: atajos de teclado. Lo que el menú anuncia existe, y cada cual pone los suyos."""
import json

from test_historial import motor, run


@motor
def test_atajos(tmp_path):
    o = run("atajos", tmp_path, tmp_path / "data")
    print(json.dumps(o, ensure_ascii=False, indent=1))
    assert o["anunciadas sin tecla"] == []
    assert o["C de fábrica"] and o["choque"]
    assert o["cogidas"] == ["", "Ctrl+Mayús+M"]
    assert o["C ya no"] and o["las nuevas sí"] and o["guardadas"] == {"transport.metronome": "Ctrl+Shift+M"}
    assert o["de fábrica otra vez"] and o["F5"] == "arrange"
