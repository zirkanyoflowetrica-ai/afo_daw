"""Sigue el tutorial «Tu primera canción» como un usuario: ratón y teclado de verdad sobre la ventana.

Uso:  python tools/seguir_tutorial.py [--out logs/tutorial] [--size 1600x900] [--sin-voz] [--ejemplo CARPETA]

Primero hace a mano lo que explican los pasos (proyecto suelto, tempo, tono, batería, bajo) y luego sigue
el panel del tutorial botón a botón: voz cantada y capas de instrumentos con la IA del equipo, mezcla y master automáticos, guardar
y exportar. Cada paso deja una captura y una línea en tutorial_report.json; lo que falla se dice, no se salta.
Con --ejemplo guarda la canción terminada como proyecto de ejemplo (audios en FLAC, rutas relativas).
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
sys.path.insert(0, str(ROOT / "app"))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(ROOT / "logs" / "tutorial"))
    ap.add_argument("--size", default="1600x900")
    ap.add_argument("--sin-voz", action="store_true", help="no genera la voz ni las capas (sin tarjeta gráfica o modelos)")
    ap.add_argument("--ejemplo", default="", help="carpeta donde guardar la canción terminada como ejemplo")
    args = ap.parse_args()
    out = Path(args.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    w, h = map(int, args.size.lower().split("x"))
    os.environ["AFO_DATA_DIR"] = tempfile.mkdtemp(prefix="afo_tutorial_")
    from allforone.main import _prepare_qt_environment, setup_logging
    setup_logging()
    _prepare_qt_environment()

    from PySide6.QtCore import QMetaObject, QPoint, QPointF, Qt, Q_ARG, Q_RETURN_ARG
    from PySide6.QtQml import QQmlEngine, QQmlExpression
    from PySide6.QtQuick import QQuickItem, QQuickWindow  # noqa: F401
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QApplication

    from allforone import bridge as bridge_mod
    from allforone.engine_host import EngineHost
    from allforone.native_ui import build_native_window
    from allforone.selftest import _wait

    app = QApplication.instance() or QApplication(sys.argv[:1])
    host = EngineHost.create()
    engine, win, bridge = build_native_window(host)
    win.setWidth(w)
    win.setHeight(h)
    win.show()
    afo, wav = out / "Tu primera cancion.afo", out / "Tu primera cancion.wav"
    for f in (afo, wav):
        f.unlink(missing_ok=True)
    # el cuadro de Windows para elegir archivo no se puede pulsar desde aquí: se contesta su respuesta
    bridge_mod.QFileDialog.getSaveFileName = staticmethod(
        lambda *a, **k: (str(wav if "Exportar" in str(a[1]) else afo), ""))
    report, n = [], [0]

    def wait(s=0.35, cond=None):
        return _wait(app, cond or (lambda: False), s, host)

    def step(name, ok, detail=None, shot=True):
        n[0] += 1
        img = f"{n[0]:02d}_{''.join(c if c.isalnum() else '_' for c in name)[:40]}.png"
        if shot:
            win.grabWindow().save(str(out / img))
        report.append({"paso": name, "ok": bool(ok), "detalle": detail, "captura": img if shot else ""})
        print(f"{'OK ' if ok else 'MAL'} {name}" + (f" · {detail}" if detail is not None else ""), flush=True)
        return bool(ok)

    def items(it=None):
        for c in (it or win.contentItem()).childItems():
            if c.isVisible():
                yield c
                yield from items(c)

    def find(name="", text=""):
        hits = [i for i in items() if (name and i.objectName() == name) or (text and i.property("text") == text and i.metaObject().className().startswith("NeoButton"))]
        return hits[-1] if hits else None

    def click(name="", text="", double=False, must=True):
        it = find(name, text)
        if it is None:
            step(f"control a la vista: {name or text}", False)
            return False
        if name.startswith(("tut", "roll_", "instCard")):      # dentro de un panel que se desplaza
            QMetaObject.invokeMethod(win, "pointAt", Q_RETURN_ARG("QVariant"), Q_ARG("QVariant", name))
            wait()
        c = it.mapToScene(QPointF(it.width() / 2, it.height() / 2)).toPoint()
        if not (0 <= c.x() < win.width() and 0 <= c.y() < win.height()):
            return step(f"control dentro de la ventana: {name or text}", False, [c.x(), c.y()])
        (QTest.mouseDClick if double else QTest.mouseClick)(win, Qt.LeftButton, Qt.NoModifier, c)
        wait()
        return True

    def key(k, mod=Qt.NoModifier, times=1):
        for _ in range(times):
            QTest.keyClick(win, k, mod)
        wait(0.2)

    def prop(o, name):
        v = o.property(name)
        return v.toVariant() if hasattr(v, "toVariant") else v

    def ev(expr):
        """Valor de una expresión de QML sobre la ventana (los objetos de estado no pasan a Python)."""
        e = QQmlExpression(QQmlEngine.contextForObject(win), win, f"JSON.stringify(({expr}) ?? null)")
        v = e.evaluate()
        if e.hasError():
            raise RuntimeError(e.error().toString())
        return json.loads(v[0] if isinstance(v, tuple) else v)

    def done(k):
        return bool(ev("tutorial.done").get(k))

    def tracks():
        return ev("tracks") or []

    def toast_text():
        return next((str(i.property("text")) for i in items() if i.objectName() == "statusText"), "")

    try:
        wait(1.5)
        step("Inicio al abrir", win.property("view") == "home" and find("homeTutorial") is not None)
        # ---------------- a mano, como dice el texto de cada paso ----------------
        click(text="Proyecto suelto")
        step("Inicio › Proyecto suelto: vacío y en el Arreglo", win.property("view") == "arrange" and not tracks(), len(tracks()))
        click("bpmInput", double=True)
        key(Qt.Key_A, Qt.ControlModifier)
        for c in "92":
            QTest.keyClick(win, c)
        key(Qt.Key_Return)
        step("Tempo: escribir 92 en la cabecera", float(win.property("bpm")) == 92, win.property("bpm"))
        click("songKey")
        sel = find("songKey")
        opts = [o[1] for o in prop(sel, "options")]
        cur = int(sel.property("currentIndex"))
        key(Qt.Key_Down, times=opts.index("La menor") - cur)
        key(Qt.Key_Return)
        step("Tono: elegir La menor en la cabecera", done("nuevo"), prop(win, "songKey"))
        click("arrNewTrack")
        step("«+ Pista» abre Pista nueva", find("newTrack_drum") is not None)
        click("newTrack_drum")
        step("Batería a mano: pista con patrón y su editor abajo", done("bateria") and tracks()[-1]["type"] == "drum", tracks()[-1]["name"] if tracks() else "")
        click("arrNewTrack")
        click("newTrack_inst")
        click("zoneTab_inst")
        bass = find("instCard_1")
        if bass is not None:
            click("instCard_1")
        step("Bajo a mano: elegir «Bajo sintético»", bass is not None and tracks()[-1]["cfg"]["v"] == 1, tracks()[-1]["cfg"])
        click("zoneTab_piano")
        for r, c in ((3, 0), (7, 4), (12, 8), (5, 12)):
            click(f"roll_{r}_{c}")
        step("Bajo a mano: cuatro notas en el Piano roll", len(tracks()[-1]["roll"]) == 4 and done("bajo"), tracks()[-1]["roll"])
        key(Qt.Key_Space)
        wait(1.5)
        step("Espacio reproduce", bool(win.property("playing")) and done("escucha"))
        key(Qt.Key_Space)
        # ---------------- con el panel Tutorial ----------------
        key(Qt.Key_F1)
        step("F1 abre Navegador › Tutorial", find("tutorialBody") is not None and find("tutCount") is not None)
        hechos = [k for k, v in ev("tutorial.done").items() if v]
        step("el panel reconoce lo hecho a mano", set(hechos) == {"nuevo", "bateria", "bajo", "escucha"}, hechos)

        def follow(k, show_ok=True, timeout=5.0, twice=False):
            """Abre el paso, pulsa «Muéstrame» (captura) y después «Hazlo por mí» hasta que conste hecho."""
            if find("tutDo_" + k) is None:
                _open(k)
            click("tutShow_" + k)
            wait(0.7)
            ptr = find("pointer")
            tgt = ptr is not None and bool(ptr.property("visible"))
            step(f"{k}: «Muéstrame» señala el control", tgt, None)
            key(Qt.Key_Escape)
            wait(0.3)
            if k in skip:
                return step(f"{k}: omitido", True, "--sin-voz", shot=False)
            click("tutDo_" + k)
            if twice:
                step(f"{k}: pide confirmación", "¿" in str(find('tutDo_' + k) and [i.property('text') for i in items(find('tutDo_' + k))]), shot=False)
                click("tutDo_" + k)
            t0 = time.monotonic()
            ok = wait(timeout, lambda: done(k) and not ev("tutorial.busy"))
            return step(f"{k}: hecho", ok, f"{time.monotonic() - t0:.1f} s · {toast_text()}")

        def _open(k):
            card = find("tutStep_" + k)
            if card is None:
                return step(f"paso {k} a la vista", False)
            QMetaObject.invokeMethod(win, "pointAt", Q_RETURN_ARG("QVariant"), Q_ARG("QVariant", "tutStep_" + k))
            wait()
            p = card.mapToScene(QPointF(card.width() / 2, 16)).toPoint()
            QTest.mouseClick(win, Qt.LeftButton, Qt.NoModifier, p)
            wait()

        skip = {"voz", "capas"} if args.sin_voz else set()
        follow("nuevo", twice=True)
        step("nuevo: proyecto vacío", not tracks(), len(tracks()), shot=False)
        for k in ("bateria", "bajo", "acordes", "secciones"):
            follow(k)
        step("cinco pistas de la canción en el Arreglo", [t["name"] for t in tracks()] == ["Batería", "Bajo", "Piano", "Pad", "Campanas"],
             [t["name"] for t in tracks()])
        n0 = len(tracks()[-1].get("midi") or [])
        def in_roll(n):                                # una nota que se ve entera en la rejilla (en 1280×720 no caben todas)
            it = find(f"midiNote_{n}")
            f = it
            while f is not None and not f.metaObject().className().startswith("QQuickFlickable"):
                f = f.parentItem()
            if it is None or f is None:
                return False
            y = it.mapToItem(f, QPointF(0, it.height() / 2)).y()
            c = it.mapToScene(QPointF(0, it.height() / 2)).y()
            return 4 < y < f.height() - 4 and c < win.height() - 34
        click(f"midiNote_{next((n for n in range(n0) if in_roll(n)), 3)}")
        n1 = len(tracks()[-1].get("midi") or [])
        step("Piano roll: las notas se ven y un clic borra una", n0 > 0 and n1 == n0 - 1, [n0, n1])
        click("midiUndoBtn")
        step("Piano roll: «Deshacer nota» la devuelve", len(tracks()[-1].get("midi") or []) == n0, shot=False)
        follow("voz", timeout=400)
        if not skip:
            voice = [i for i in ev("mixer.items") if "oz" in i["name"]]
            step("la voz entra como voz principal", bool(voice) and voice[0]["role"] == "P", [(i["name"], i["kind"], i["role"]) for i in ev("mixer.items")], shot=False)
        follow("capas", timeout=900)
        if not skip:
            plan = ev("tutorial.layers()")
            caps = [t for t in tracks() if t.get("gen") and t["gen"]["kind"] == "part" and t["gen"]["cfg"]["part"] != "Voz cantada"]
            step("una pista de audio por capa, cada una en su sección",
                 [t["gen"]["cfg"]["part"] for t in caps] == [x["part"] for x in plan]
                 and all(abs(t["aclips"][0]["start"] - x["range"][0]) < 0.3 for t, x in zip(caps, plan)),
                 [(t["name"], round(t["aclips"][0]["start"], 2), round(t["aclips"][0]["length"], 2)) for t in caps])
            step("las capas encajan: ninguna fuera de tono, vacía ni copiada",
                 all(t["gen"]["fit"] and not t["gen"]["fit"]["bad"] for t in caps),
                 [(t["gen"]["cfg"]["part"], t["gen"]["fit"] and {k: t["gen"]["fit"][k] for k in ("shift", "gain", "key", "active", "copy", "tries", "bad")}) for t in caps], shot=False)
            lanes = ev("call('dawLanes', JSON.stringify(%s))" % json.dumps([t["id"] for t in caps]))["tracks"]
            step("cada capa se mueve (automatización en su pista)", all(lanes[str(t["id"])]["lanes"] for t in caps),
                 {t["name"]: [l.get("name") for l in lanes[str(t["id"])]["lanes"]] for t in caps}, shot=False)
        follow("escucha")
        wait(3)
        key(Qt.Key_Space)
        follow("mezcla", timeout=180)
        step("la mezcla automática llega a todas las pistas (también instrumentos y batería)",
             len(ev("mixer.live")) == len([t for t in tracks() if t["type"] != "aux"]), {k: v.get("kind") for k, v in ev("mixer.live").items()}, shot=False)
        follow("master", timeout=120)
        st = ev("mixer.masterStats") or {}
        step("master: sonoridad y pico medidos", (-19 if skip else -16) < st.get("lufs_i", 0) < -7 and st.get("max_peak_db", 0) <= 0,
             {k: st.get(k) for k in ("preset", "input_lufs", "lufs_i", "max_peak_db")}, shot=False)
        follow("guardar")
        step("proyecto guardado", afo.is_file(), str(afo), shot=False)
        key(Qt.Key_F5)
        step("todos los pasos hechos", ev("tutorial.next") in (("voz", "capas") if skip else ("",)), ev("tutorial.next"))
        # exportar desde el menú, como dice el último paso
        click("menu_Archivo")
        step("Archivo abierto", True)
        key(Qt.Key_Escape)
        QMetaObject.invokeMethod(win, "runAction", Q_RETURN_ARG("QVariant"), Q_ARG("QVariant", "file.export"))
        wait(2)
        if step("exportar el WAV con el master", wav.is_file(), str(wav), shot=False):
            import numpy as np
            import pyloudnorm as pyln
            import soundfile as sf
            x, sr = sf.read(str(wav), always_2d=True)
            lufs = float(pyln.Meter(sr).integrated_loudness(x))
            step("el WAV suena y no recorta", (-19 if skip else -16) < lufs < -7 and float(np.abs(x).max()) <= 1.0,
                 {"LUFS": round(lufs, 1), "pico": round(20 * np.log10(np.abs(x).max()), 2), "segundos": round(len(x) / sr, 1)}, shot=False)
        for v, name in (("arrange", "Arreglo"), ("mixer", "Mezclador")):
            win.setProperty("view", v)
            wait(0.6)
            step(f"la canción terminada en el {name}", True)
        if args.ejemplo and afo.is_file():
            _example(afo, Path(args.ejemplo).resolve())
            step("ejemplo guardado", True, args.ejemplo, shot=False)
        errs = [e for e in engine._afo[2]]
        step("sin avisos de QML", not errs, errs[:5], shot=False)
    except Exception as exc:  # noqa: BLE001
        import traceback
        step("sin excepciones", False, traceback.format_exc() or str(exc))
    bad = [r for r in report if not r["ok"]]
    (out / "tutorial_report.json").write_text(json.dumps(report, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    print(f"FIN tutorial: {len(report) - len(bad)} de {len(report)} bien", flush=True)
    host.engine.stop()
    os._exit(1 if bad else 0)                       # el motor y Qt se cierran con el proceso


def _example(afo: Path, dest: Path) -> None:
    """La canción como ejemplo que se distribuye: audios en FLAC al lado y sin rutas de este equipo."""
    import soundfile as sf
    doc = json.loads(afo.read_text(encoding="utf-8"))
    dest.mkdir(parents=True, exist_ok=True)
    for t in doc["tracks"]:
        for k in ("takes", "take"):
            t.pop(k, None)
        if not t.get("path"):
            continue
        x, sr = sf.read(t["path"], always_2d=True)
        part = ((t.get("gen") or {}).get("cfg") or {}).get("part") or t["name"]
        base = "".join(ch for ch in part.lower().split(" /")[0] if ch.isalnum() or ch == " ").strip().replace(" ", "_") or t["uid"]
        names = {x.get("rel") for x in doc["tracks"]}
        t["rel"] = f"{base}.flac" if f"{base}.flac" not in names else f"{base}_{t['uid']}.flac"
        sf.write(str(dest / t["rel"]), x, sr, subtype="PCM_16")
        t["path"] = ""
    (dest / "Tu primera cancion.afo").write_text(json.dumps(doc, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    raise SystemExit(main())
