"""Revisión de la interfaz como la usaría una persona (REV-01, REV-02, REV-04).

Uso:  python tools/revisar_interfaz.py [--out logs/revision] [--size 1280x760] [--solo nav|fx]

Abre el programa real con datos de prueba (nunca los del usuario) y el proyecto de ejemplo, y con eventos
de ratón y rueda de verdad comprueba:
  nav  · Arreglo: rueda = pistas arriba/abajo, Mayús+rueda y panel táctil = a lo largo, Ctrl+rueda = zoom,
         arrastrar el fondo no mueve la vista; Mezclador: la rueda sola recorre las tiras (sin Alt).
  fx   · Efectos: capturas seguidas sin tocar nada y al pasar el ratón; si algo cambia sin motivo, titila.
Cada paso deja captura y una línea en revision.json; lo que falla se dice.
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
    ap.add_argument("--out", default=str(ROOT / "logs" / "revision"))
    ap.add_argument("--size", default="1280x760")
    ap.add_argument("--solo", default="", help="nav, fx, vistas o plantillas")
    args = ap.parse_args()
    out = Path(args.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    w, h = map(int, args.size.lower().split("x"))
    os.environ["AFO_DATA_DIR"] = tempfile.mkdtemp(prefix="afo_revision_")
    from allforone.main import _prepare_qt_environment, setup_logging
    setup_logging()
    _prepare_qt_environment()

    import numpy as np
    from PySide6.QtCore import QPoint, QPointF, Qt
    from PySide6.QtGui import QGuiApplication, QImage, QWheelEvent
    from PySide6.QtQml import QQmlEngine, QQmlExpression
    from PySide6.QtQuick import QQuickItem
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QApplication

    from allforone.engine_host import EngineHost
    from allforone.native_ui import build_native_window
    from allforone.selftest import _wait

    app = QApplication.instance() or QApplication(sys.argv[:1])
    host = EngineHost.create()
    engine, win, bridge = build_native_window(host)
    win.setWidth(w)
    win.setHeight(h)
    win.show()
    report, n = [], [0]

    def wait(s=0.3, cond=None):
        return _wait(app, cond or (lambda: False), s, host)

    def shot(name):
        n[0] += 1
        img = f"{n[0]:02d}_{''.join(c if c.isalnum() else '_' for c in name)[:40]}.png"
        win.grabWindow().save(str(out / img))
        return img

    def step(name, ok, detail=None, img=True):
        report.append({"paso": name, "ok": bool(ok), "detalle": detail, "captura": shot(name) if img else ""})
        print(f"{'OK ' if ok else 'MAL'} {name}" + (f" · {detail}" if detail is not None else ""), flush=True)
        return bool(ok)

    def ev(expr):
        e = QQmlExpression(QQmlEngine.contextForObject(win), win, f"JSON.stringify(({expr}) ?? null)")
        v = e.evaluate()
        if e.hasError():
            raise RuntimeError(e.error().toString())
        return json.loads(v[0] if isinstance(v, tuple) else v)

    def find(name):
        return win.findChild(QQuickItem, name)

    def wheel(pt, angle=(0, 0), pixel=(0, 0), mods=Qt.NoModifier):
        p = QPointF(pt)
        QGuiApplication.sendEvent(win, QWheelEvent(p, win.mapToGlobal(p), QPoint(*pixel), QPoint(*angle),
                                                   Qt.NoButton, mods, Qt.NoScrollPhase, False))
        wait(0.15)

    def frame():
        im = win.grabWindow().convertToFormat(QImage.Format_RGB32)
        a = np.frombuffer(im.constBits(), np.uint8).reshape(im.height(), im.bytesPerLine() // 4, 4)[:, :im.width(), :3]
        return a.astype(np.int16)

    def changes(frames):
        """Zonas que cambian entre capturas seguidas: [x, y, ancho, alto, píxeles]"""
        found = []
        for a, b in zip(frames, frames[1:]):
            d = np.abs(a - b).max(axis=2) > 24
            d[-30:, :] = False                   # la barra de estado (CPU) cambia con razón: no cuenta aquí
            if d.sum() > 30:
                ys, xs = np.nonzero(d)
                found.append([int(xs.min()), int(ys.min()), int(xs.max() - xs.min() + 1), int(ys.max() - ys.min() + 1), int(d.sum())])
        return found

    try:
        wait(1.5)
        afo = ROOT / "ejemplos" / "Tu primera cancion" / "Tu primera cancion.afo"
        ev(f"openProject({json.dumps(str(afo))})")
        wait(8, lambda: len(ev("tracks") or []) > 0 and not ev("project.loading"))
        ev("goTo('arrange')") if False else ev("view = 'arrange'")
        wait(1.0)
        step("Proyecto de ejemplo abierto en el Arreglo", ev("view") == "arrange" and len(ev("tracks")) > 0, len(ev("tracks")))

        if args.solo in ("", "nav"):
            fl = find("arrangeFlick")
            head = 260
            lane = fl.mapToScene(QPointF(head + 220, 40)).toPoint()
            cx = lambda: round(fl.property("contentX"), 1)
            cy = lambda: round(fl.property("contentY"), 1)
            for _ in range(6):
                wheel(lane, angle=(0, 120), mods=Qt.ControlModifier)      # acercar para que haya recorrido
            step("Ctrl+rueda acerca (la canción ya no cabe a lo ancho)", fl.property("contentWidth") > fl.property("width") * 1.5,
                 [round(fl.property("contentWidth")), round(fl.property("width"))])
            x0, y0 = cx(), cy()
            wheel(lane, angle=(0, -120))
            step("Rueda abajo: las pistas suben, la vista no se va de lado", (cy() > y0 or fl.property("contentHeight") <= fl.property("height")) and cx() == x0,
                 {"y": [y0, cy()], "x": [x0, cx()], "alto": [round(fl.property("contentHeight")), round(fl.property("height"))]})
            x0 = cx()
            wheel(lane, angle=(0, -120), mods=Qt.ShiftModifier)
            step("Mayús+rueda abajo: avanza en la canción", cx() > x0, [x0, cx()])
            x0 = cx()
            wheel(lane, angle=(-120, 0))                      # Windows manda el panel táctil y la rueda lateral así
            step("Panel táctil o rueda lateral hacia la derecha: avanza", cx() > x0, [x0, cx()])
            x0 = cx()
            wheel(lane, angle=(120, 0))
            step("Panel táctil o rueda lateral hacia la izquierda: retrocede", cx() < x0, [x0, cx()])
            x0, y0 = cx(), cy()
            a = fl.mapToScene(QPointF(head + 500, fl.property("height") - 30)).toPoint()
            QTest.mousePress(win, Qt.LeftButton, Qt.NoModifier, a)
            for k in range(1, 9):
                QTest.mouseMove(win, a + QPoint(k * 25, 0))
                wait(0.02)
            QTest.mouseRelease(win, Qt.LeftButton, Qt.NoModifier, a + QPoint(200, 0))
            wait(0.2)
            step("Arrastrar el fondo de las pistas no mueve la vista", cx() == x0 and cy() == y0, [x0, cx(), y0, cy()])
            hb = find("arrangeHBar")
            step("La barra de abajo se ve y dice dónde estás", bool(hb and hb.isVisible() and hb.property("size") < 1),
                 hb and [round(hb.property("position"), 3), round(hb.property("size"), 3)])

            ev("view = 'mixer'")
            wait(1.0)
            sb = find("mixHBar")
            strips = sb.parentItem() if sb else None
            if strips is None or strips.property("contentWidth") <= strips.property("width"):
                step("Mezclador: hay más tiras que ancho (si no, no hay nada que desplazar)", False,
                     strips and [strips.property("contentWidth"), strips.property("width")])
            else:
                p = strips.mapToScene(QPointF(strips.property("width") / 2, 60)).toPoint()
                x0 = strips.property("contentX")
                wheel(p, angle=(0, -120))
                step("Mezclador: la rueda sola recorre las tiras, sin Alt", strips.property("contentX") > x0, [x0, strips.property("contentX")])
                x0 = strips.property("contentX")
                wheel(p, angle=(0, 120))
                step("Mezclador: rueda arriba vuelve", strips.property("contentX") < x0, [x0, strips.property("contentX")])

        if args.solo in ("", "fx"):
            ev("goTo('fx')")
            wait(1.5)
            step("Efectos de la pista elegida", True, ev("rackTrack"))
            fr = []
            for _ in range(25):
                fr.append(frame())
                wait(0.06)
            ch = changes(fr)
            step("Efectos quietos: nada cambia sin tocar nada", not ch, ch[:6])
            # pasar el ratón por la cadena de efectos, de izquierda a derecha
            fr = []
            y = int(h * 0.62)
            for k in range(25):
                QTest.mouseMove(win, QPoint(int(w * 0.08 + k * w * 0.035), y))
                wait(0.06)
                fr.append(frame())
            ch = changes(fr)
            for k, f in enumerate(fr[::4]):
                QImage(np.ascontiguousarray(f.astype(np.uint8)).data, f.shape[1], f.shape[0], f.shape[1] * 3,
                       QImage.Format_RGB888).save(str(out / f"raton_{k}.png"))
            QTest.mouseMove(win, QPoint(w - 5, 5))
            wait(0.3)
            big = [c for c in ch if c[2] * c[3] > 40000]
            step("Efectos al pasar el ratón: solo cambia lo que está debajo", not big, big[:6])
            # cambiar de pista: el panel se rehace de golpe, sin pasar por estados vacíos
            ids = [t["id"] for t in ev("tracks") if t.get("id", -1) >= 0][:4]
            for tid in ids:
                ev(f"rackTrack = {tid}")
                seq = []
                for _ in range(8):
                    seq.append(frame())
                    wait(0.03)
                ch = changes(seq[1:])
                if ch:                                   # se guardan los cuadros para ver qué pasa entre uno y otro
                    for k, f in enumerate(seq):
                        QImage(np.ascontiguousarray(f.astype(np.uint8)).data, f.shape[1], f.shape[0], f.shape[1] * 3,
                               QImage.Format_RGB888).save(str(out / f"parpadeo_pista{tid}_{k}.png"))
                step(f"Efectos de la pista {tid}: aparece sin parpadear", not ch, ch[:4])
            # al reproducir, la automatización mueve perillas: deben moverse sin rehacer las tarjetas
            auto = [t["id"] for t in ev("tracks") if t.get("id", -1) >= 0 and "Piano" in t.get("name", "")]
            if auto:
                ev(f"rackTrack = {auto[0]}")
                wait(1.0)
                dc = find("deviceChain")
                rk = dc.property("rk")
                made, sets = dc.property("cardsMade"), rk.property("chainSets")
                ev("call('togglePlay')")
                wait(4.0)
                playing = ev("playing")
                ev("call('togglePlay')")
                wait(0.5)
                moved = rk.property("chainSets") - sets
                step("Al reproducir, las perillas automatizadas se mueven sin rehacer la cadena (sin titilar)",
                     playing and moved > 0 and dc.property("cardsMade") == made,
                     {"sonando": playing, "valores_movidos": moved, "tarjetas_creadas": [made, dc.property("cardsMade")]})
        if args.solo in ("", "vistas"):
            # Todas las vistas con la rueda común (PanWheel): la rueda sobre ellas las mueve, sin Alt ni arrastre
            def wheels():
                todos = win.findChildren(QQuickItem)
                out_ = [i for i in todos if "PanWheel" in i.metaObject().className() and i.isVisible()]
                print(f"   {len(todos)} elementos, {len(out_)} con la rueda común", flush=True)
                return out_
            seen, tested = set(), []

            def hit(item, pt):
                """Lo de más arriba en ese punto que se ve o atiende algo; un Item vacío que cubre todo no cuenta."""
                kids = sorted(enumerate(item.childItems()), key=lambda kv: (kv[1].z(), kv[0]), reverse=True)
                for _, c in kids:
                    if not c.isVisible() or c.opacity() <= 0:
                        continue
                    lp = c.mapFromScene(pt)
                    if c.clip() or c.childItems() == []:
                        if not c.contains(lp):
                            continue
                    got = hit(c, pt)
                    if got is not None:
                        return got
                cls = item.metaObject().className()
                # contenedores y áreas que no se ven ni toman la rueda (soltar archivos, clics) no tapan
                if cls not in ("QQuickItem", "QQuickDropArea", "QQuickMouseArea") and item.contains(item.mapFromScene(pt)):
                    return item
                return None
            from shiboken6 import getCppPointer
            key = lambda o: getCppPointer(o)[0]   # el envoltorio de Python cambia en cada acceso; el objeto no
            for view in (os.environ.get("AFO_VISTAS") or "home,arrange,mixer,fx").split(","):
                ev(f"goTo('{view}')") if view == "fx" else ev(f"view = '{view}'")
                wait(1.2)
                wheels_now = wheels()
                for pw in wheels_now:
                    f = pw.property("flick")
                    if f is None or not f.isVisible() or key(f) in seen:
                        continue
                    chain, q = [], f
                    while q is not None and len(chain) < 5:
                        chain.append(q.objectName() or q.metaObject().className().split("_QML")[0])
                        q = q.parentItem()
                    name = " < ".join(chain)
                    room_y = f.property("contentHeight") - f.property("height")
                    room_x = f.property("contentWidth") - f.property("width")
                    if f.property("width") < 40 or f.property("height") < 40 or (room_y < 2 and room_x < 2):
                        continue
                    seen.add(key(f))
                    side = pw.property("sideways") and room_x >= 2
                    r = f.mapRectToScene(f.boundingRect())
                    if r.width() < 40 or not r.intersects(win.contentItem().boundingRect()):
                        continue
                    # un punto donde lo de más arriba sea esta vista (no otra que la tapa ni otra rueda dentro)
                    flicks = {key(w.property("flick")) for w in wheels_now if w.property("flick") is not None}
                    p0 = None
                    for fx_ in (0.15, 0.5, 0.85):
                        for fy_ in (0.15, 0.5, 0.85):
                            pt = QPointF(r.left() + r.width() * fx_, r.top() + r.height() * fy_)
                            it = hit(win.contentItem(), pt) or win.contentItem()
                            owner = it
                            while owner is not None and key(owner) not in flicks:
                                owner = owner.parentItem()
                            if owner is not None and key(owner) == key(f):
                                p0 = pt.toPoint()
                                break
                        if p0 is not None:
                            break
                    if p0 is None:
                        top, q = [], it
                        while q is not None and len(top) < 8:
                            top.append(q.objectName() or q.metaObject().className().split("_QML")[0])
                            q = q.parentItem()
                        print(f"   tapada: {name} · arriba está {' < '.join(top)}", flush=True)
                        continue                       # tapada por otra vista: no se ve, no se prueba
                    before = (f.property("contentX"), f.property("contentY"))
                    wheel(p0, angle=(0, -120))
                    after = (f.property("contentX"), f.property("contentY"))
                    moved = after[0] > before[0] if side else after[1] > before[1]
                    if room_y >= 2 or side:
                        tested.append(name)
                        step(f"{view}: la rueda mueve {name}", moved, {"antes": before, "después": after, "punto": [p0.x(), p0.y()],
                                                                       "caja": [round(r.x()), round(r.y()), round(r.width()), round(r.height())],
                                                                       "sobra": [round(room_x), round(room_y)]})
                    f.setProperty("contentX", before[0]); f.setProperty("contentY", before[1])
                    if f.property("interactive"):
                        step(f"{view}: {name} no se arrastra con el fondo", False, "interactive true")
            step("Se probaron las vistas con algo que desplazar", len(tested) >= 4, len(tested), img=False)
        if args.solo in ("", "plantillas"):
            # REV-03: con cada proyecto completo de ejemplo, guardar su plantilla y empezar uno nuevo con ella
            from allforone import plantillas
            tdir = Path(tempfile.mkdtemp(prefix="afo_plantillas_"))
            plantillas.folder = lambda: tdir           # nunca la carpeta templates de verdad
            ejemplos = [("balada", afo),
                        ("boom bap", ROOT / "ejemplos" / "Boom bap del productor (DEMO IA)" / "Boom bap del productor.afo")]
            for label, path in ejemplos:
                ev(f"project.open({json.dumps(str(path))})")
                wait(8, lambda: not ev("project.loading"))
                wait(1.0)
                src = ev("tracks.map(function (t) { return [t.type, t.name, t.id] })")
                fx_src = [len(ev(f"call('fxList', {t[2]}).chain || []") or []) if t[2] >= 0 else 0 for t in src]
                ev("view = 'home'"); wait(0.5)
                QTest.mouseClick(win, Qt.LeftButton, Qt.NoModifier, find("homeTemplates").mapToScene(QPointF(10, 10)).toPoint())
                wait(0.8)
                step(f"{label}: «Plantillas» de Inicio abre la ventana", ev("templateBox.opened") is True, None)
                nm = "Plantilla " + label
                r = ev(f"project.saveTemplate({json.dumps(nm)}, false, 'prueba')")
                ev("templateBox.refresh()"); wait(0.3)
                listed = [t["name"] for t in ev("templateBox.items")]
                step(f"{label}: se guarda y aparece en la lista", bool(r) and nm in listed, {"pistas": r and r.get("tracks"), "lista": listed})
                ev(f"templateBox.use(templateBox.items.filter(function (t) {{ return t.name === {json.dumps(nm)} }})[0])")
                wait(6, lambda: not ev("project.loading"))
                wait(1.0)
                got = ev("tracks.map(function (t) { return [t.type, t.name, t.id] })")
                fx_got = [len(ev(f"call('fxList', {t[2]}).chain || []") or []) if t[2] >= 0 else 0 for t in got]
                want = [["voz" if t[0] in ("audio", "voz") else t[0], t[1]] for t in src if t[0] != "ia"]
                step(f"{label}: el proyecto nuevo tiene las mismas pistas (audio → voz vacía)",
                     [[t[0], t[1]] for t in got] == want, {"antes": len(src), "ahora": len(got)})
                step(f"{label}: cada pista trae su cadena de efectos", fx_got == [f for f, t in zip(fx_src, src) if t[0] != "ia"],
                     {"antes": fx_src, "ahora": fx_got})
                empty = ev("tracks.filter(function (t) { return (t.type === 'voz' && t.len > 0) || (t.type === 'inst' && Object.keys(t.roll || {}).length) }).length")
                step(f"{label}: sin lo grabado ni las notas", empty == 0, empty)
                step(f"{label}: es un proyecto nuevo, sin archivo", ev("project.file") == "" and not ev("dirty"),
                     {"file": ev("project.file"), "dirty": ev("dirty")})
                step(f"{label}: queda en el Arreglo", ev("view") == "arrange", ev("view"))
            # Canción nueva de la biblioteca, aún vacía: la plantilla entra en ella y se guarda en su carpeta
            song = tdir / "Artista" / "Disco" / "Cancion X" / "Cancion X.afo"
            song.parent.mkdir(parents=True)
            ev(f"(function () {{ project.newLoose(); project.songTarget = {json.dumps(str(song))}; project.name = 'Cancion X'; "
               f"project.where = {{ artist: 'Artista', release: 'Disco', song: 'Cancion X' }}; return true }})()")
            wait(0.5)
            ev("project.newFromTemplate('Plantilla balada')")
            wait(6, lambda: not ev("project.loading"))
            wait(0.5)
            kept = ev("[project.songTarget, project.name, project.where.song]")
            saved = ev("project.save(false)")
            step("Canción nueva + plantilla: queda en la canción y se guarda en su carpeta",
                 kept == [str(song), "Cancion X", "Cancion X"] and saved and song.is_file(), {"canción": kept, "guardada": song.is_file()})
    except Exception as e:  # noqa: BLE001 — se informa y se guarda lo hecho
        step("la revisión se detuvo", False, repr(e))
    finally:
        (out / "revision.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
        bad = [r["paso"] for r in report if not r["ok"]]
        print(f"FIN {len(report) - len(bad)}/{len(report)} bien" + (f" · mal: {bad}" if bad else ""), flush=True)
        win.close()
        host.shutdown() if hasattr(host, "shutdown") else None
    return 1 if any(not r["ok"] for r in report) else 0


if __name__ == "__main__":
    sys.exit(main())
