"""Recorrido reproducible de Horizonte mediante las mismas órdenes QML de la interfaz.

No fabrica resultados: mezcla, master y exportación pasan por el motor real.
"""
import json
import os
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "app"))
OUT = ROOT / "data/tutorial/Horizonte"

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

    def shot(self, name):
        self.pump(0.25)
        assert self.window.grabWindow().save(str(OUT / (name + ".png")))

    def close(self):
        self.bridge._timer.stop(); self.bridge._mixer_timer.stop()
        self.window.close(); self.helper.deleteLater(); self.engine.deleteLater()
        self.pump(0.1)
        self.host.engine = None

def main():
    import numpy as np
    import soundfile as sf
    OUT.mkdir(parents=True, exist_ok=True)
    os.environ["AFO_DATA_DIR"] = str(OUT / "verificacion")
    ui = UiSession()
    report = {"checks": [], "kind": "Órdenes QML y motor real; no reemplaza la revisión visual"}
    def check(name, condition, details=None):
        report["checks"].append({"name": name, "ok": bool(condition), "details": details})
        (OUT / "verificacion.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
        print(("OK " if condition else "FAIL ") + name, flush=True)
        assert condition, (name, details)
    def save(name):
        path = str(OUT / name).replace("\\", "/")
        r = ui.js("studio.project.file = " + json.dumps(path) + "; studio.project.save(false)")
        check("Guardar " + name, r)
    try:
        ui.js('studio.project.newLoose(); studio.applyTempo(96); studio.setSongKey("A", "Menor natural"); studio.view = "arrange"; studio.setTheme("Oscuro")')
        stems = json.loads((OUT / "stems.json").read_text(encoding="utf-8"))["stems"]
        for s in stems:
            r = ui.js('var r = studio.call("addAudioPath", ' + json.dumps(s["path"]) + ', ' + json.dumps(s["label"]) + '); if(r.ok) studio.addTrack(r.track); r')
            check("Importar " + s["label"], r["ok"])
            if s["label"] == "Voz":
                ui.js(f'studio.mixer.setTrackRole({r["track"]["id"]}, "P")')
        ui.pump()
        check("Un canal por stem", ui.js("studio.tracks.length === studio.mixer.items.length && studio.tracks.length === 5"))
        ui.js('studio.selected = 3; studio.arrangeView.fitAll()')
        save("01_Horizonte_inicio.afo")
        ui.shot("01_arreglo")
        check("Audio inicial exportado", ui.host.engine.render_to_wav(str(OUT / "Horizonte_sin_mezcla.wav")))
        ui.js('studio.runAction("mix.auto")')
        ui.pump()
        ui.shot("02_mezcla_ajustes")
        ui.js('studio.layoutCommand("f6", "close"); studio.mixer.mix(false)')
        ui.wait("!studio.mixer.busy")
        check("Mezcla automática aplicada", ui.js("studio.mixer.runs === 1"), ui.js("studio.mixer.status"))
        check("Efectos reales en todos los canales", all(ui.host.engine.effects(t["id"]) for t in ui.js("studio.tracks.filter(function(t){return t.type === 'audio'})")))
        ui.js('studio.runAction("mix.abA")')
        check("A puentea los efectos automáticos", all(not f["enabled"] for t in ui.js("studio.tracks") for f in json.loads(ui.bridge.fxList(t["id"]))["chain"] if f["auto"]))
        ui.js('studio.runAction("mix.abB")')
        save("02_Horizonte_mezcla.afo")
        ui.shot("03_mezclador")
        ui.js('studio.mixer.masterSel = studio.mixer.masterNames.indexOf("Plataformas (-14 LUFS, -2 dBTP)"); studio.runAction("mix.master")')
        ui.wait("!studio.mixer.mastering")
        stats = ui.js("studio.mixer.masterStats")
        check("Master automático medido y limitado", stats and -40 < stats["lufs_i"] < -5 and stats["max_peak_db"] <= -1.9, stats)
        report["target_lufs_reached"] = abs(stats["lufs_i"] - stats["target_lufs"]) < 1
        ui.js('studio.runAction("mix.masterFx")')
        save("03_Horizonte_master.afo")
        ui.pump(0.5)  # Dejar que Tracktion reconstruya el grafo tras cambiar la cadena del master.
        final = OUT / "Horizonte_master.wav"
        check("Exportar master real", ui.host.engine.render_to_wav(str(final)))
        y, sr = sf.read(final)
        check("Audio finito, sin recorte, canción completa", np.isfinite(y).all() and np.max(np.abs(y)) < 1 and len(y)/sr >= 39, {"seconds": len(y)/sr, "peak_dbfs": float(20*np.log10(np.max(np.abs(y))+1e-12))})
        ui.shot("04_master")
        chain_counts = ui.js("studio.tracks.map(function(t){return studio.call('fxList',t.id).chain.length})")
        def engine_state():
            tracks = ui.js("studio.tracks")
            return {"tracks": [{"name": t["name"], "clips": list(ui.host.engine.clips(t["id"])),
                                "fx": list(ui.host.engine.effects(t["id"]))} for t in tracks],
                    "master": list(ui.host.engine.effects(0))}
        (OUT / "verificacion/estado_antes.json").write_text(json.dumps(engine_state(), indent=2), encoding="utf-8")
        check("Reabrir master", ui.js('studio.project.open(' + json.dumps(str(OUT / "03_Horizonte_master.afo")) + ')'))
        ui.pump()
        check("Cadenas restauradas", chain_counts == ui.js("studio.tracks.map(function(t){return studio.call('fxList',t.id).chain.length})"))
        (OUT / "verificacion/estado_despues.json").write_text(json.dumps(engine_state(), indent=2), encoding="utf-8")
        reopened = OUT / "verificacion/reabierto.wav"
        assert ui.host.engine.render_to_wav(str(reopened))
        z, reopened_sr = sf.read(reopened)
        check("El proyecto reabierto conserva formato y duración", sr == reopened_sr and y.shape == z.shape)
        # El interpolador Lagrange de Tracktion puede desplazar dos muestras al reconstruir el lector.
        # Se registra el desplazamiento y se limita a esas dos muestras (véase test_export_alineado.py).
        correlations = {}
        for lag in range(-2, 3):
            a = y[max(lag, 0):len(y) + min(lag, 0)]
            b = z[max(-lag, 0):len(z) - max(lag, 0)]
            correlations[lag] = float(np.corrcoef(a.ravel(), b.ravel())[0, 1])
        lag = max(correlations, key=correlations.get)
        check("El proyecto reabierto conserva el sonido", correlations[lag] > .995,
              {"correlation": correlations[lag], "unaligned_correlation": correlations[0], "lag_samples": lag})
        ui.js('studio.runAction("help.tutorial")')
        ui.shot("05_tutorial")
        check("Sin errores QML", not ui.engine._afo[2], ui.engine._afo[2])
    finally:
        ui.close()

if __name__ == "__main__":
    main()
