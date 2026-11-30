"""Regresión de conexiones entre vistas usando canciones completas y el motor real."""
import json
from pathlib import Path
import sys

import pytest
from PySide6.QtCore import QObject
import song_factory

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from verify_tutorial import UiSession


@pytest.fixture(scope="module")
def session(tmp_path_factory):
    from allforone.engine_host import afo_audio
    if afo_audio is None:
        pytest.skip("Motor nativo no compilado")
    folder = tmp_path_factory.mktemp("homologacion")
    import os
    previous = os.environ.get("AFO_DATA_DIR")
    os.environ["AFO_DATA_DIR"] = str(folder / "datos")
    song = song_factory.write_song("balada", folder / "stems")
    ui = UiSession()
    ui.js("studio.project.newLoose()")
    yield ui, song, folder
    ui.close()
    if previous is None:
        os.environ.pop("AFO_DATA_DIR", None)
    else:
        os.environ["AFO_DATA_DIR"] = previous


def import_track(ui, path, name):
    r = ui.js('var r = studio.call("addAudioPath", ' + json.dumps(str(path)) + ', ' + json.dumps(name) + '); if(r.ok) studio.addTrack(r.track); r')
    assert r["ok"], r
    ui.pump()
    return r["track"]["id"]


def test_mismo_archivo_dos_canales_y_fuente_vigente(session):
    ui, song, folder = session
    first = import_track(ui, song["paths"][0], "Primera")
    second = import_track(ui, song["paths"][0], "Segunda")
    items = ui.js("studio.mixer.items")
    assert len(items) == 2 and {i["trackId"] for i in items} == {first, second}
    other = song["paths"][1]
    uid = f"a{first}"
    before = list(ui.host.engine.clips(first))
    assert ui.js(f"studio.seq.useSourceTake({json.dumps(uid)}, {json.dumps(other)}, 'Alternativa')")
    assert len(ui.js(f"studio.seq.trackOf('{uid}').takes")) == 2
    assert ui.host.engine.clips(first)[0]["start"] == before[0]["start"]
    payload = ui.bridge._mx_current_sources(ui.js("studio.mixer.request()"))
    assert Path(next(s["path"] for s in payload["stems"] if s["trackId"] == first)).resolve() == Path(other).resolve()
    assert ui.js(f"studio.seq.useTake('{uid}', 0)")
    payload = ui.bridge._mx_current_sources(ui.js("studio.mixer.request()"))
    assert Path(next(s["path"] for s in payload["stems"] if s["trackId"] == first)).resolve() == Path(song["paths"][0]).resolve()


def test_envios_compartidos_inspector_consola_motor(session):
    ui, song, folder = session
    tid = ui.js("studio.tracks[0].id")
    aux = ui.js("studio.seq.addTrack('aux')")["id"]
    ui.js("studio.selected = 0; studio.view = 'mixer'")
    ui.pump()
    inspector = ui.window.findChild(QObject, "inspector")
    console = ui.window.findChild(QObject, "mixConsole")
    assert inspector and console
    ui.helper.setProperty("target", inspector)
    assert ui.js(f"target.setSend({aux}, -18, false)")
    ui.helper.setProperty("target", console)
    assert ui.js(f"target.sendOf({tid}, {aux}).db") == pytest.approx(-18, abs=.01)
    assert ui.js(f"target.setSend({tid}, {aux}, -9, true)")
    ui.helper.setProperty("target", inspector)
    state = ui.js(f"target.sendOf({aux})")
    assert state["db"] == pytest.approx(-9, abs=.01) and state["pre"]
    assert ui.host.engine.sends(tid)[0]["db"] == pytest.approx(-9, abs=.01)
    # Un efecto manual aparece en el Inspector, no solo los del mezclador automático.
    result = ui.js(f"studio.call('fxAdd', {tid}, 'eq', -1)")
    assert result["ok"], result
    ui.js("studio.refreshRacks()")
    assert ui.js("target.chain.length") == 1


def test_tomas_y_roles_sobreviven_guardado(session):
    ui, song, folder = session
    path = folder / "homologado.afo"
    ui.js("studio.mixer.setTrackRole(studio.tracks[0].id, 'P')")
    assert ui.js("studio.project.file = " + json.dumps(str(path)) + "; studio.project.save(false)")
    assert ui.js("studio.project.open(" + json.dumps(str(path)) + ")")
    ui.pump()
    assert ui.js("studio.mixer.items.length") == 2
    assert ui.js("studio.tracks[0].takes.length") == 2
    assert ui.js("studio.mixer.roleOfTrack(studio.tracks[0].id)") == "P"
    assert not ui.engine._afo[2], ui.engine._afo[2]


def test_armado_desde_audio_sin_panel_grabador(session):
    ui, song, folder = session
    ui.js("studio.seq.refreshInputs()")
    if not ui.js("studio.seq.inputs.length"):
        pytest.skip("No hay entrada física disponible; no simular armado")
    uid = ui.js("studio.tracks[0].uid")
    ui.js("studio.seq.monitor = false; studio.hidden = Object.assign({},studio.hidden,{cinta:true})")
    if ui.js("studio.seq.isArmed(" + json.dumps(uid) + ")"):
        ui.js("studio.seq.toggleRecordArm(" + json.dumps(uid) + ")")
    assert ui.js("studio.seq.toggleRecordArm(" + json.dumps(uid) + ")")
    assert ui.js("studio.seq.isArmed(" + json.dumps(uid) + ")")
    assert ui.host.engine.record_state()["armed_track"] == ui.js("studio.tracks[0].id")
    ui.js("studio.seq.pick(1)")
    assert ui.js("studio.seq.isArmed(" + json.dumps(uid) + ")")
    assert ui.js("studio.seq.toggleRecordArm(" + json.dumps(uid) + ")")
    assert not ui.js("studio.seq.isArmed(" + json.dumps(uid) + ")")
    assert not ui.engine._afo[2], ui.engine._afo[2]
