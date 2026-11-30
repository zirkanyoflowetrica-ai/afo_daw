"""Regresión de conexiones entre vistas usando canciones completas y el motor real."""
import json
from pathlib import Path
import time

import pytest
from PySide6.QtCore import QObject
import song_factory


class UiSession:
    def __init__(self):
        from PySide6.QtWidgets import QApplication
        from PySide6.QtCore import QUrl
        from PySide6.QtQml import QQmlComponent
        from PySide6.QtQuick import QQuickWindow  # registra el tipo para rootObjects()
        from allforone.engine_host import EngineHost
        from allforone.native_ui import build_native_window
        self.app = QApplication.instance() or QApplication([])
        self.host = EngineHost.create()
        assert self.host.ok, self.host.error
        self.engine, self.window, self.bridge = build_native_window(self.host)
        self.component = QQmlComponent(self.engine)
        self.component.setData(b'import QtQuick\nQtObject { property var studio; property var target; function run(code) { return eval(code) } }', QUrl())
        self.helper = self.component.create()
        assert self.helper, [e.toString() for e in self.component.errors()]
        self.helper.setProperty("studio", self.window)
        self.pump(0.6)

    def pump(self, seconds=0.1):
        end = time.monotonic() + seconds
        while time.monotonic() < end:
            self.app.processEvents(); self.host.pump(); time.sleep(0.005)

    def js(self, code):
        from PySide6.QtCore import QMetaObject, Q_ARG, Q_RETURN_ARG
        v = QMetaObject.invokeMethod(self.helper, "run", Q_RETURN_ARG("QVariant"), Q_ARG("QVariant", code))
        if hasattr(v, "isError") and v.isError():
            raise RuntimeError(v.toString())
        return v.toVariant() if hasattr(v, "toVariant") else v

    def wait(self, expression, timeout=240):
        end = time.monotonic() + timeout
        while not self.js(expression):
            if time.monotonic() > end:
                raise TimeoutError(expression)
            self.pump(0.1)

    def close(self):
        self.bridge._timer.stop(); self.bridge._mixer_timer.stop()
        self.window.close(); self.helper.deleteLater(); self.engine.deleteLater()
        self.pump(0.1)
        self.host.engine = None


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
    assert ui.js(f"studio.mixer.setSend({tid}, {aux}, -18, false)")        # lo que usan las tiras del Inspector
    ui.helper.setProperty("target", console)
    assert ui.js(f"target.sendOf({tid}, {aux}).db") == pytest.approx(-18, abs=.01)
    assert ui.js(f"target.setSend({tid}, {aux}, -9, true)")
    state = ui.js(f"studio.mixer.lane({tid}).sends.filter(function (s) {{ return s.aux === {aux} }})[0]")
    assert state["db"] == pytest.approx(-9, abs=.01) and state["pre"]
    assert ui.host.engine.sends(tid)[0]["db"] == pytest.approx(-9, abs=.01)
    # Un efecto manual aparece en el Inspector, no solo los del mezclador automático.
    result = ui.js(f"studio.call('fxAdd', {tid}, 'eq', -1)")
    assert result["ok"], result
    ui.js("studio.refreshRacks()")
    assert ui.js(f"studio.mixer.lane({tid}).inserts.length") == 1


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


def test_abrir_no_rehace_las_fichas_por_pista(session):
    """Abrir avisa de las fichas una vez y no por pista: con 64 pistas tardaba 14 s y crecía 1 GB."""
    ui, song, folder = session
    for i in range(6):
        import_track(ui, song["paths"][0], f"Igual {i}")
    path = folder / "muchas.afo"
    assert ui.js("studio.project.file = " + json.dumps(str(path)) + "; studio.project.save(false)")
    tracks = ui.js("studio.mixer.items.length")
    assert tracks >= 6                                        # el mismo WAV en varias pistas: una ficha por pista
    n = ui.js("(function () { var n = 0, f = function () { n++ }; studio.mixer.itemsChanged.connect(f); "
              "var ok = studio.project.open(" + json.dumps(str(path)) + "); studio.mixer.itemsChanged.disconnect(f); return ok ? n : -1 })()")
    ui.pump()
    assert 0 < n <= 3, n
    assert ui.js("studio.mixer.items.length") == tracks
    assert not ui.engine._afo[2], ui.engine._afo[2]
