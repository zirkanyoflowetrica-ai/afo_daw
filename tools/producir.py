"""Produce una canción en la ventana de verdad, la mezcla, la masteriza, la guarda y la exporta (capturas incluidas).

  python tools/producir.py abrir proyecto.afo --out CARPETA --nombre N [--size 1920x1400]      (solo capturas)
  python tools/producir.py instrumental "pedido" --out CARPETA [--nombre N] [--semilla 7] [--ejemplo CARPETA]
      «Pista nueva › Canción»: el productor (PRO-01) genera la base, la divide, la arregla y añade melodías.
  python tools/producir.py mezclar "carpeta con los audios" --out CARPETA --nombre N [--roles roles.json]
      Importa una canción ya grabada (no toca los originales: usa copias en <out>/Audios).

Sin --out en la biblioteca, los datos van a una carpeta temporal: no toca los del usuario.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "app"), str(ROOT / "tools")]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("modo", choices=["instrumental", "mezclar", "abrir"])
    ap.add_argument("que")
    ap.add_argument("--out", required=True)
    ap.add_argument("--nombre", default="Instrumental del productor")
    ap.add_argument("--semilla", type=int, default=-1)
    ap.add_argument("--ejemplo", default="")
    ap.add_argument("--datos", default="", help="carpeta de datos (por defecto, una temporal)")
    ap.add_argument("--roles", default="", help="json {archivo: [nombre, tipo, rol, color], _secciones: [[nombre, compás, compás]]}")
    ap.add_argument("--capturas", default=str(ROOT / "logs" / "producir"))
    ap.add_argument("--pistas", default="", help="abrir: exporta cada pista a esa carpeta")
    ap.add_argument("--espacio", type=int, default=45)
    ap.add_argument("--master", default="Plataformas")
    ap.add_argument("--size", default="1600x900")
    args = ap.parse_args()
    out, shots = Path(args.out).resolve(), Path(args.capturas).resolve()
    out.mkdir(parents=True, exist_ok=True)
    shots.mkdir(parents=True, exist_ok=True)
    os.environ["AFO_DATA_DIR"] = args.datos or tempfile.mkdtemp(prefix="afo_producir_")
    from allforone.main import _prepare_qt_environment, setup_logging
    setup_logging()
    _prepare_qt_environment()
    from PySide6.QtCore import QPointF, Qt
    from PySide6.QtQml import QQmlEngine, QQmlExpression
    from PySide6.QtQuick import QQuickItem, QQuickWindow  # noqa: F401  (tipos de win y sus hijos)
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QApplication

    from allforone import bridge as bridge_mod
    from allforone.engine_host import EngineHost
    from allforone.native_ui import build_native_window
    from allforone.selftest import _wait

    app = QApplication.instance() or QApplication(sys.argv[:1])
    host = EngineHost.create()
    engine, win, bridge = build_native_window(host)
    w, h = map(int, args.size.lower().split("x"))
    win.setWidth(w)
    win.setHeight(h)
    win.show()
    afo, wav = out / f"{args.nombre}.afo", out / f"{args.nombre} (master).wav"
    bridge_mod.QFileDialog.getSaveFileName = staticmethod(lambda *a, **k: (str(wav if "Exportar" in str(a[1]) else afo), ""))
    report, n = {"pasos": []}, [0]
    slug = "".join(c if c.isalnum() else "_" for c in args.nombre)

    def wait(s=0.4, cond=None):
        return _wait(app, cond or (lambda: False), s, host)

    def ev(expr):
        e = QQmlExpression(QQmlEngine.contextForObject(win), win, f"JSON.stringify(({expr}) ?? null)")
        v = e.evaluate()
        if e.hasError():
            raise RuntimeError(e.error().toString())
        return json.loads(v[0] if isinstance(v, tuple) else v)

    def step(name, ok, detail=None, shot=True):
        n[0] += 1
        img = f"{slug}_{n[0]:02d}_{''.join(c if c.isalnum() else '_' for c in name)[:36]}.png"
        if shot:
            win.grabWindow().save(str(shots / img))
        report["pasos"].append({"paso": name, "ok": bool(ok), "detalle": detail, "captura": img if shot else ""})
        print(f"{'OK ' if ok else 'MAL'} {name}" + (f" · {detail}" if detail is not None else ""), flush=True)
        return bool(ok)

    def walk(it=None):
        for c in (it or win.contentItem()).childItems():
            if c.isVisible():
                yield c
                yield from walk(c)

    def click(name):
        it = next((i for i in walk() if i.objectName() == name), None)
        if it is None:
            return step(f"control a la vista: {name}", False)
        c = it.mapToScene(QPointF(it.width() / 2, it.height() / 2)).toPoint()
        QTest.mouseClick(win, Qt.LeftButton, Qt.NoModifier, c)
        wait()
        return True

    def until(expr, secs, every=2.0):
        t0, last = time.monotonic(), ""
        while time.monotonic() - t0 < secs:
            wait(every)
            if ev(expr):
                return True
            m = ev("[seq.producer ? seq.producer.step : '', seq.splitting ? seq.splitMsg : seq.aiMsg, mixer.status]")
            line = " | ".join(str(x) for x in m)[:150]
            if line != last:
                print(f"   {time.monotonic() - t0:6.0f} s  {line}", flush=True)
                last = line
        return False

    def finish():
        ev("(view = 'mixer', mixer.mix(false), true)")
        ok = until("!mixer.busy && mixer.runs > 0", 600)
        step("mezcla automática", ok, ev("mixer.status"))
        names = ev("mixer.masterNames")
        sel = next(i for i, x in enumerate(names) if args.master.lower() in x.lower())
        ev(f"(goTo('fxm'), mixer.masterAuto({sel}), true)")
        until("!mixer.mastering && !!mixer.masterStats", 400)
        st = ev("mixer.masterStats") or {}
        report["master"] = st
        step("master automático", -16 < st.get("lufs_i", 0) < -7 and st.get("max_peak_db", 1) <= 0, {k: st.get(k) for k in ("preset", "input_lufs", "lufs_i", "max_peak_db", "note")})
        ev(f"(project.save({'false' if ev('!!project.file') else 'true'}), true)")
        wait(1.5)
        step("proyecto guardado", afo.is_file(), str(afo), shot=False)
        ev("(runAction('file.export'), true)")
        wait(2.5)
        import numpy as np
        import pyloudnorm as pyln
        import soundfile as sf
        x, sr = sf.read(str(wav), always_2d=True)
        report["wav"] = {"LUFS": round(float(pyln.Meter(sr).integrated_loudness(x)), 2), "pico": round(float(20 * np.log10(np.abs(x).max())), 2), "segundos": round(len(x) / sr, 1)}
        step("WAV con el master", np.abs(x).max() < 1 and report["wav"]["LUFS"] > -18, report["wav"], shot=False)
        for v, name in (("mixer", "Mezclador"), ("arrange", "Arreglo")):
            win.setProperty("view", v)
            wait(0.8)
            if v == "arrange":
                ev("(arrangeView.fitAll(), true)")
                wait(0.6)
            step(f"terminada en el {name}", True)

    def instrumental():
        ev("(project.newLoose(), true)")
        wait(1)
        ev("(newTrack('gen'), seq.setCfg('ia', 'inst', true), true)")
        ev(f"(seq.setCfg('ia', 'prompt', {json.dumps(args.que)}), true)")
        wait(1.2)
        rc = ev("seq.recipe")
        step("el pedido, entendido", rc and rc["layers"], {"base": rc["base"], "melodías": [[x["label"], x["section"], x["motion"], x["treat"]] for x in rc["layers"]],
                                                            "estilo": rc["style"], "bpm": rc["bpm"], "tono": rc["key"], "segundos": rc["seconds"]})
        if args.semilla >= 0:
            ev(f"(seq.produce({args.semilla}), true)")
        else:
            click("songGen")
        wait(1)
        step("en marcha", ev("seq.producing"), ev("seq.aiMsg"))
        ok = until("seq.producer && ['done','bad','stop'].indexOf(seq.producer.step) >= 0", 3600)
        p = ev("({step: seq.producer.step, text: seq.producer.text, failed: seq.producer.failed, sections: seq.producer.sections, stems: seq.producer.stems})")
        step("instrumental producida", ok and p["step"] == "done", [p["step"], p["text"], ev("seq.aiMsg")])
        report["secciones"] = [[s["label"], s["start"], s["end"]] for s in p["sections"]]
        report["tempo"], report["tono"] = ev("bpm"), ev("songKey")
        report["melodias"] = ev("seq.layerLog")
        step("medida", len(p["sections"]) >= 2, {"bpm": report["tempo"], "tono": report["tono"], "secciones": report["secciones"]}, shot=False)
        step("pistas y melodías", len(p["stems"]) >= 4 and any(x["state"] == "ok" for x in report["melodias"]),
             {"pistas": [s["label"] for s in p["stems"]], "melodías": [[x["label"], x["span"], x["state"], x["text"]] for x in report["melodias"]]}, shot=False)
        ev("(newBox.close(), view = 'arrange', arrangeView.fitAll(), true)")
        wait(1)
        step("en el Arreglo", True)
        if p["step"] == "done":
            finish()

    def song():
        import numpy as np
        import soundfile as sf
        from allforone import ai_producer
        src = Path(args.que)
        files = sorted(src.glob("*.wav"))
        roles = json.loads(Path(args.roles).read_text(encoding="utf-8")) if args.roles else {}
        aud = out / "Audios"
        aud.mkdir(exist_ok=True)
        paths, mix = [], None
        for f in files:
            x, sr = sf.read(str(f), dtype="float32", always_2d=True)
            d = aud / (roles.get(f.name, [f.stem])[0] + ".wav")
            if not d.is_file():
                sf.write(str(d), x, sr, subtype="PCM_24")
            paths.append(str(d))
            mix = x.copy() if mix is None else (mix[:len(x)] + x[:len(mix)])
        ref = Path(tempfile.mkdtemp()) / "suma.wav"
        sf.write(str(ref), mix / max(1.0, float(np.abs(mix).max())), sr, subtype="PCM_24")
        y = ai_producer.read_mono(str(ref), 0.0, 0.0, 300.0)
        tempo, key = ai_producer.detect_tempo(y, 0.0), ai_producer.detect_key(y)
        report["tempo"], report["tono"] = tempo, {k: v for k, v in key.items() if k in ("key", "scale", "confidence")}
        step("tempo y tono medidos", bool(tempo["bpm"]), [report["tempo"], report["tono"]], shot=False)
        ev("(project.newLoose(), true)")
        wait(1)
        if tempo["bpm"]:
            ev(f"(applyTempo({tempo['bpm']}), true)")
            first = ai_producer.first_beat(y, tempo["bpm"])
            report["primer_pulso"] = first
            bar = 240 / tempo["bpm"]
            secs = [{"label": l, "start": a * bar, "end": b * bar} for l, a, b in roles.get("_secciones", [])] or ai_producer.sections(y, tempo["bpm"])
            report["secciones"] = [[s["label"], s["start"], s["end"]] for s in secs]
            ev(f"(setSongInfo([], {json.dumps(secs)}, null), true)")
        if key.get("key"):
            ev(f"(setSongKey({json.dumps(key['key'])}, {json.dumps(key['scale'])}), true)")
        ev(f"(mixer.importToTracks({json.dumps(paths)}), true)")
        until(f"tracks.filter(function (t) {{ return t.id >= 0 }}).length >= {len(paths)}", 120)
        wait(1)
        by = {v[0]: v for k, v in roles.items() if not k.startswith("_")}
        for i, it in enumerate(ev("mixer.items.map(function (x) { return [x.path, x.kind, x.role] })")):
            r = by.get(Path(it[0]).stem)
            if r and len(r) > 2:
                ev(f"(mixer.setItemKind({i}, {json.dumps(r[1])}), mixer.setItemRole({i}, {json.dumps(r[2])}), true)")
        for t in ev("tracks.map(function (t) { return [t.uid, t.name] })"):
            r = by.get(t[1].rsplit(".", 1)[0])
            if r and len(r) > 3:
                ev(f"(seq.replace({json.dumps(t[0])}, {{ color: {json.dumps(r[3])} }}), true)")
        report["tipos"] = ev("mixer.items.map(function (x) { return [x.name, x.kind, x.role] })")
        step("importada", len(ev("tracks")) >= len(paths), report["tipos"])
        ev(f"(mixer.spaceKnob = {args.espacio}, true)")
        finish()

    def show():
        step("inicio", True)
        ev(f"(project.open({json.dumps(str(Path(args.que).resolve()))}), true)")
        wait(2.5)
        ts = ev("tracks.filter(function (t) { return t.kind !== 'bus' }).map(function (t) { return [t.name, t.id, (t.aclips || []).length] })")
        step("abierto", bool(ts) and all(t[1] >= 0 for t in ts), ts, shot=False)
        for v, nm in (("mixer", "Mezclador"), ("arrange", "Arreglo")):
            win.setProperty("view", v)
            wait(0.8)
            if v == "arrange":
                ev("(arrangeView.fitAll(), true)")
                wait(0.6)
            step(f"abierto en el {nm}", True)
        if args.pistas:
            r = json.loads(bridge.exportStems(str(Path(args.pistas).resolve()), json.dumps([[t[1], t[0]] for t in ts if t[2]])))
            step("pistas exportadas", r["ok"], r, shot=False)

    bad = 1
    try:
        wait(1.5)
        {"instrumental": instrumental, "mezclar": song, "abrir": show}[args.modo]()
        errs = list(engine._afo[2])
        step("sin avisos de QML", not errs, errs[:5], shot=False)
        if args.ejemplo and afo.is_file():
            _example(afo, Path(args.ejemplo).resolve())
        bad = sum(1 for p in report["pasos"] if not p["ok"])
    except Exception:  # noqa: BLE001
        import traceback
        print(traceback.format_exc(), flush=True)
    (shots / f"{slug}.json").write_text(json.dumps(report, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    print(f"FIN producir: {len(report['pasos']) - bad} de {len(report['pasos'])} bien", flush=True)
    host.engine.stop()
    sys.stdout.flush()
    os._exit(1 if bad else 0)


def _example(afo: Path, dest: Path) -> None:
    """Copia que se lleva a otro equipo: audios en FLAC al lado y rutas relativas."""
    import soundfile as sf
    doc = json.loads(afo.read_text(encoding="utf-8"))
    dest.mkdir(parents=True, exist_ok=True)
    used, done = set(), {}
    for t in doc["tracks"]:
        for k in ("takes", "take"):
            t.pop(k, None)
        if not t.get("path"):
            continue
        if t["path"] not in done:
            base = "".join(ch for ch in t["name"].lower() if ch.isalnum() or ch == " ").strip().replace(" ", "_") or t["uid"]
            while base in used:
                base += "_2"
            used.add(base)
            x, sr = sf.read(t["path"], always_2d=True)
            sf.write(str(dest / f"{base}.flac"), x, sr, subtype="PCM_16")
            done[t["path"]] = f"{base}.flac"
        t["rel"], t["path"] = done[t["path"]], ""
    (dest / afo.name).write_text(json.dumps(doc, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    raise SystemExit(main())
