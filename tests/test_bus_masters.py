"""MAS-01: el bus de mezcla suena antes del rack de master y cada plataforma tiene su master."""
import json

import pytest

from allforone import masters, project
from allforone.engine_host import afo_audio
from test_live_mix import mixed, qapp  # noqa: F401  (los 3 stems de demostración ya mezclados)

pytestmark = pytest.mark.skipif(afo_audio is None, reason="afo_audio no compilado")


def clear_bus(b, e):
    for x in list(e.effects(project.BUS)):
        e.remove_effect(x["id"])


def test_bus_antes_del_master(mixed):  # noqa: F811
    b, h, stems, events = mixed
    e = h.engine
    clear_bus(b, e)
    e.set_master_processing(0.0, 50.0, False)
    m0 = e.measure_mix()
    assert m0["bus"]["lufs_i"] == pytest.approx(m0["master"]["lufs_i"], abs=.1)     # sin nada, la mezcla sale tal cual
    e.set_bus_gain_db(-6.0)
    m1 = e.measure_mix()
    assert m1["bus"]["lufs_i"] == pytest.approx(m0["bus"]["lufs_i"] - 6, abs=.15)
    assert m1["master"]["lufs_i"] == pytest.approx(m0["master"]["lufs_i"] - 6, abs=.15)
    e.set_bus_gain_db(0.0)
    # efecto del bus: cambia bus y salida; efecto del master: solo la salida, aunque se añada antes
    g0 = e.add_effect(0, "gain", -1)["id"]
    e.set_effect_param(g0, "output", -4.0)
    g1 = e.add_effect(project.BUS, "gain", -1)["id"]
    e.set_effect_param(g1, "output", -3.0)
    m2 = e.measure_mix()
    assert m2["bus"]["lufs_i"] == pytest.approx(m0["bus"]["lufs_i"] - 3, abs=.15)
    assert m2["master"]["lufs_i"] == pytest.approx(m0["master"]["lufs_i"] - 7, abs=.15)
    assert [x["id"] for x in e.effects(0)] == [g0] and [x["id"] for x in e.effects(project.BUS)] == [g1]
    # mover dentro de cada cadena no los cruza
    g2 = e.add_effect(project.BUS, "eq", 0)["id"]
    e.move_effect(g2, 1)
    assert [x["id"] for x in e.effects(project.BUS)] == [g1, g2] and [x["id"] for x in e.effects(0)] == [g0]
    assert e.measure_mix()["bus"]["lufs_i"] == pytest.approx(m0["bus"]["lufs_i"] - 3, abs=.4)


def test_pegamento_solo_si_hace_falta(mixed):  # noqa: F811
    b, h, stems, events = mixed
    e = h.engine
    from allforone import live_mix
    done = next(x for x in events if x["type"] == "done")
    assert "bus" in done["glue_note"], done
    clear_bus(b, e)
    ids, chain, note = live_mix.bus_glue(e, project.BUS)
    if ids:                                             # mezcla con picos: reduce poco
        e.effect_meters(ids[0])
        e.measure_mix()
        assert .3 < -e.effect_meters(ids[0])[2] < 3.2, note
        assert chain[0]["label"] == "Pegamento de la mezcla (auto)"
    else:
        assert "densa" in note or "demasiada" in note
    # una mezcla aplastada no lleva compresor
    live_mix.apply_chain(e, project.BUS, [], ids)
    t = stems[0]["trackId"]
    for s in stems[1:]:
        e.set_track_mute(s["trackId"], True)
    fx = e.add_effect(t, "limiter", -1)["id"]
    e.set_effect_param(fx, "input", 24.0)
    e.set_effect_param(fx, "ceiling", -6.0)
    m = e.measure_mix()["bus"]
    ids, chain, note = live_mix.bus_glue(e, project.BUS)
    assert bool(ids) == (m["max_peak_db"] - m["lufs_i"] >= live_mix.GLUE_FROM) or "demasiada" in note


@pytest.mark.parametrize("preset", list(masters.PLATFORMS))
def test_master_por_plataforma(mixed, preset):  # noqa: F811
    b, h, stems, events = mixed
    p = {**masters.BASE, **masters.PLATFORMS[preset]}
    r = json.loads(b.mixer("master", json.dumps({"preset": preset})))
    assert r["ok"], r
    s, keys = r["stats"], [e["key"] for e in h.engine.effects(0)]
    assert s["max_peak_db"] <= p["tp"] + .1 and s["ceiling_db"] == p["tp"]
    # llega a su nivel o se queda donde el presupuesto de limitación manda
    assert abs(s["lufs_i"] - p["lufs"]) < 1.0 or s["final_gain_db"] >= s["limit_budget_db"] - .05, s
    assert ("stereotool" in keys) == bool(p["mono"] or p["width"] != 100)
    assert ("saturator" in keys) == (p["color"] > 0)
    assert p["comp"] or "compressor" not in keys
    # con lo ya medido, el resultado es el mismo (lo usa «todas las plataformas»)
    again = json.loads(b.mixer("master", json.dumps({"preset": preset, "before": s["before"]})))["stats"]
    assert again["lufs_i"] == pytest.approx(s["lufs_i"], abs=.2)


def test_proyecto_guarda_el_bus(mixed):  # noqa: F811
    b, h, stems, events = mixed
    e = h.engine
    clear_bus(b, e)
    r = json.loads(b.fxRestore(project.BUS, json.dumps([{"key": "gain", "values": {"output": -2.0}, "label": "Mi bus"}])))
    assert r["ok"] and [x["key"] for x in r["chain"]] == ["gain"]
    doc = json.loads(json.dumps(project.collect({"tracks": []}, e, h.effect_catalog(), {}, b._fx_labels, b._auto)))
    assert doc["bus_fx"][0]["values"]["output"] == pytest.approx(-2.0) and doc["bus_fx"][0]["label"] == "Mi bus"
    b.fxRestore(project.BUS, "[]")
    assert e.effects(project.BUS) == []
