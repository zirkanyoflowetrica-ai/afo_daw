"""ALFA-02 y ALFA-04: un Ctrl+Z para todo, guardar/abrir sin perder nada y recuperación tras una caída.
La ventana real, en otro proceso, con un proyecto completo (batería, bajo, acordes, stems cantados, bus y efectos)."""
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from allforone import history, recovery
from allforone.engine_host import afo_audio

ROOT = Path(__file__).resolve().parents[1]
motor = pytest.mark.skipif(afo_audio is None, reason="afo_audio no compilado")


def run(mode, folder, data):
    env = dict(os.environ, PYTHONPATH=str(ROOT / "app"), AFO_DATA_DIR=str(data), PYTHONIOENCODING="utf-8")
    r = subprocess.run([sys.executable, "-X", "utf8", str(ROOT / "tests" / "ventana_historial.py"), mode, str(folder)], env=env,
                       capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=420)
    f = folder / f"{mode}.json"
    return json.loads(f.read_text(encoding="utf-8")) if f.is_file() else {"rc": r.returncode, "salida": r.stdout[-1500:] + r.stderr[-3000:]}


@motor
def test_deshacer_una_operacion_de_cada_tipo_e_ida_y_vuelta(tmp_path):
    o = run("deshacer", tmp_path, tmp_path / "data")
    print(json.dumps(o, ensure_ascii=False, indent=1))
    assert o.get("mal") == [] and o["ops"] >= 35
    assert o["al principio"] == [] and o["al final"] == []
    assert o["ida y vuelta"] == []
    assert o["ms"] < 120


@motor
def test_se_recupera_la_cancion_si_el_programa_se_cae(tmp_path):
    a = run("caer", tmp_path, tmp_path / "data")
    o = run("recuperar", tmp_path, tmp_path / "data")
    print(json.dumps([a, o], ensure_ascii=False, indent=1))
    assert o["copias"] == 1 and o["barra"] and o["abierta"] and o["diferencias"] == []
    assert o["nombre"] == "Mi canción" and o["sucio"] and o["quedan"] == 0 and o["papelera"] == 1


@motor
def test_el_proyecto_viaja_con_todo_y_encuentra_lo_que_falta(tmp_path):
    a = run("viajar", tmp_path, tmp_path / "data")
    assert "rc" not in a, a
    o = run("llegar", tmp_path, tmp_path / "data2")
    print(json.dumps(o, ensure_ascii=False, indent=1))
    assert o["copia"]["ok"] and o["copia"]["missing"] == [] and o["copia"]["files"] >= 7
    assert not o["privado"] and o["faltan en la copia"] == 0 and o["copia igual"] == []
    assert o["faltan"] >= 7 and o["aviso"] and o["perdidas"] == o["siguen"] == 4
    assert o["nada"] is False and o["encontrados"] and o["quedan"] == 0 and o["cerrado"]
    assert o["original igual"] == []


def doc(*tracks, **g):
    return {"tracks": [{"uid": u, "name": u, "type": "audio", **x} for u, x in tracks], "bpm": 90, **g}


def test_historial_apunta_solo_cambios_y_comparte_pistas():
    h = history.History(limit=3)
    h.reset(doc(("a", {"vol": 70}), ("b", {"vol": 70})))
    assert not h.capture(doc(("a", {"vol": 70}), ("b", {"vol": 70})))
    assert h.capture(doc(("a", {"vol": 60}), ("b", {"vol": 70}))) and h.state()["undoLabel"] == "volumen de a"
    assert h.cur["tracks"][1] is h.undo_list[-1][1]["tracks"][1]
    s = h.step(True)
    assert s["plan"]["changed"] == {"a": ["vol"]} and h.state()["redo"] == 1
    h.capture(doc(("a", {"vol": 10}), ("b", {"vol": 70})))
    assert h.state()["redo"] == 0
    for i in range(9):
        h.capture(doc(("a", {"vol": i}), ("b", {"vol": 70})))
    assert h.state()["undo"] == 3


def test_el_estado_interno_de_un_vst_no_es_una_edicion_y_los_uid_se_siguen():
    def d(s):
        return doc(("a", {"fx": [{"key": "vst3", "state": s}]}), ("b", {"folder": "a"}), vcas=[{"members": ["a"]}])
    h = history.History()
    h.reset(d("1"))
    assert not h.capture(d("2"))
    h.remap({"a": "z"})
    assert [t["uid"] for t in h.cur["tracks"]] == ["z", "b"]
    assert h.cur["tracks"][1]["folder"] == "z" and h.cur["vcas"][0]["members"] == ["z"]


def test_copia_de_recuperacion(tmp_path, monkeypatch):
    monkeypatch.setattr(recovery, "ROOT", tmp_path)
    a = recovery.Autosave()
    d = {"format": recovery.project.FORMAT, "version": 1, "tracks": [{"uid": "a", "path": "C:/x.wav", "rel": "x.wav"}]}
    a.offer(d, "C:/c.afo", "Canción")
    a.flush()
    saved = json.loads(a.path.read_text(encoding="utf-8"))
    assert "rel" not in saved["tracks"][0] and recovery.pending() == []        # este proceso sigue vivo
    saved["recovery"]["pid"] = 0
    a.path.write_text(json.dumps(saved), encoding="utf-8")
    p = recovery.pending()
    assert len(p) == 1 and p[0]["name"] == "Canción" and p[0]["tracks"] == 1
    recovery.discard(p[0]["path"])
    assert recovery.pending() == [] and len(list((tmp_path / ".papelera").iterdir())) == 1
    with pytest.raises(ValueError):
        recovery.discard(str(tmp_path.parent / "otra.afo"))
    a.offer(d, "", "")
    a.clear()
    assert not a.path.exists()


@motor
def test_el_segundo_doble_clic_pasa_el_proyecto_a_la_ventana_abierta(tmp_path, monkeypatch):
    """Dos programas de verdad: el primero se queda abierto; el segundo entrega su .afo y termina solo."""
    import os
    import subprocess
    import sys
    import time
    from pathlib import Path

    f = tmp_path / "Mi canción.afo"
    f.write_text(json.dumps({"format": "allforone-project", "version": 1, "name": "Mi canción", "bpm": 123, "tracks": []}), encoding="utf-8")
    env = dict(os.environ, AFO_DATA_DIR=str(tmp_path / "data"), PYTHONPATH=str(Path(__file__).resolve().parents[1] / "app"))
    cmd = [sys.executable, "-X", "utf8", "-m", "allforone"]
    first = subprocess.Popen(cmd, env=env)
    try:
        time.sleep(12)
        assert first.poll() is None
        t = time.monotonic()
        assert subprocess.run([*cmd, str(f)], env=env, timeout=60).returncode == 0
        assert time.monotonic() - t < 30 and first.poll() is None
        time.sleep(4)
        recent = [p.read_text(encoding="utf-8", errors="replace") for p in (tmp_path / "data").rglob("*.json")]
        assert any("Mi canción" in x or "Mi canci\u00f3n" in x for x in recent), [len(x) for x in recent]
        assert first.poll() is None
    finally:
        first.kill()                        # el que abrió esta prueba, con sus propios datos
