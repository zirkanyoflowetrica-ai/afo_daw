"""REV-04: recorrido de toda la interfaz como la vería una persona, con medidas.

Uso:  python tools/recorrido_interfaz.py [--out logs/recorrido] [--size 1280x720] [--tema Oscuro] [--solo home,ventanas]

Abre el programa real con datos de prueba (nunca los del usuario) y el proyecto de ejemplo, pasa por cada
vista (Inicio, Arreglo, Mezclador), cada página de los paneles (Navegador, Inspector, Detalle de cada tipo
de pista) y cada ventana, y en cada pantalla mide lo que se ve de verdad (docs/GUIA_DISENO_INTERFAZ.md):
  contraste   texto con su fondo real (el fondo sale de la captura) ≥ 4,5:1 (≥ 3:1 si es grande)
  tamaño      letra ≥ 11 px
  cortado     texto con «…» o que el borde de su panel corta
  encimado    dos textos uno encima del otro
  objetivo    lo que se pulsa mide ≥ 24 × 24 px (lo que se ve de él)
  ayuda       un botón solo con símbolo lleva ayuda al pasar el ratón
Deja por pantalla la captura, otra con los fallos marcados y numerados, y recorrido.json con todo.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "app"))

TEXTS = ("QQuickText", "QQuickTextInput", "QQuickTextEdit")
LETTER = re.compile(r"[A-Za-zÁÉÍÓÚÜÑáéíóúüñ0-9]")


def lum(c):
    def ch(v):
        v = v / 255.0
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    return 0.2126 * ch(c[0]) + 0.7152 * ch(c[1]) + 0.0722 * ch(c[2])


def ratio(a, b):
    la, lb = lum(a), lum(b)
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)


def plain(t):
    return re.sub(r"<[^>]+>", "", t or "").replace("&amp;", "&").replace("&lt;", "<").replace("&gt;", ">").strip()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(ROOT / "logs" / "recorrido"))
    ap.add_argument("--size", default="1280x720")
    ap.add_argument("--tema", default="")
    ap.add_argument("--solo", default="", help="home, arreglo, paneles, detalle, mezclador, teclado, ventanas (separados por coma)")
    args = ap.parse_args()
    out = Path(args.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    W, H = map(int, args.size.lower().split("x"))
    solo = {s for s in args.solo.split(",") if s}
    os.environ["AFO_DATA_DIR"] = tempfile.mkdtemp(prefix="afo_recorrido_")
    from allforone.main import _prepare_qt_environment, setup_logging
    setup_logging()
    _prepare_qt_environment()

    import numpy as np
    from PySide6.QtCore import QObject, QPointF, QRectF, Qt
    from PySide6.QtGui import QColor, QFont, QImage, QPainter, QPen
    from PySide6.QtQml import QQmlEngine, QQmlExpression
    from PySide6.QtQuick import QQuickItem
    from PySide6.QtWidgets import QApplication
    from shiboken6 import getCppPointer

    from allforone.engine_host import EngineHost
    from allforone.native_ui import build_native_window
    from allforone.selftest import _wait

    app = QApplication.instance() or QApplication(sys.argv[:1])
    host = EngineHost.create()
    engine, win, bridge = build_native_window(host)
    win.setWidth(W)
    win.setHeight(H)
    win.show()
    key = lambda o: getCppPointer(o)[0]
    screens = []

    def wait(s=0.3, cond=None):
        return _wait(app, cond or (lambda: False), s, host)

    def ev(expr):
        e = QQmlExpression(QQmlEngine.contextForObject(win), win, f"JSON.stringify(({expr}) ?? null)")
        v = e.evaluate()
        if e.hasError():
            raise RuntimeError(e.error().toString())
        return json.loads(v[0] if isinstance(v, tuple) else v)

    def obj(expr):
        e = QQmlExpression(QQmlEngine.contextForObject(win), win, expr)
        v = e.evaluate()
        return v[0] if isinstance(v, tuple) else v

    def qp(it, prop):
        """Una propiedad que PySide no sabe convertir (enumeraciones de Qt Quick), leída como número."""
        e = QQmlExpression(QQmlEngine.contextForObject(it) or QQmlEngine.contextForObject(win), it, f"Number({prop})")
        v = e.evaluate()
        return v[0] if isinstance(v, tuple) else v

    def ev_on(it, prop):
        """Una propiedad adjunta (Accessible.name) del elemento, como texto."""
        e = QQmlExpression(QQmlEngine.contextForObject(it) or QQmlEngine.contextForObject(win), it, f"String({prop} || '')")
        v = e.evaluate()
        return (v[0] if isinstance(v, tuple) else v) or ""

    def cls(it):
        return it.metaObject().className()

    def srect(it):
        return it.mapRectToScene(QRectF(0, 0, it.width(), it.height()))

    SCROLLERS = ("QQuickFlickable", "QQuickListView", "QQuickGridView")
    scrolled = {}

    def shown_rect(it):
        """Lo que se ve del elemento: su caja recortada por los padres que recortan y por la ventana.
        Si lo recorta una lista que se desplaza, asomar a medias es normal: se apunta en `scrolled`."""
        r = srect(it)
        p = it.parentItem()
        op = it.opacity()
        by_scroll = False
        while p is not None:
            op *= p.opacity()
            if p.clip():
                q = r.intersected(srect(p))
                if q != r and (base(p) in SCROLLERS or p.objectName() == "scrollClip"):
                    by_scroll = True
                r = q
            p = p.parentItem()
        scrolled[key(it)] = by_scroll
        return r.intersected(QRectF(0, 0, W, H)), op

    def ancestors(it):
        s, p = set(), it.parentItem()
        while p is not None:
            s.add(key(p))
            p = p.parentItem()
        return s

    def walk(root):
        stack = [root]
        while stack:
            it = stack.pop()
            if not it.isVisible():
                continue
            yield it
            stack.extend(it.childItems())

    def text_box(it, r):
        """Caja de lo pintado (no de todo el elemento) según la alineación."""
        cw = min(it.property("contentWidth") or it.width(), it.width()) if cls(it) == "QQuickText" else it.width()
        ch = min(it.property("contentHeight") or it.height(), it.height()) if cls(it) == "QQuickText" else it.height()
        full = srect(it)
        # con una escala (transform: Scale) lo pintado mide en la escena lo que dice srect, no width/height
        cw *= full.width() / it.width() if it.width() > 0 else 1
        ch *= full.height() / it.height() if it.height() > 0 else 1
        ha = int(qp(it, "horizontalAlignment") or 1)
        x = full.left() if ha & 1 or ha == 0 else (full.right() - cw if ha & 2 else full.center().x() - cw / 2)
        va = int(qp(it, "verticalAlignment") or 32)
        y = full.top() if va & 32 else (full.bottom() - ch if va & 64 else full.center().y() - ch / 2)
        return QRectF(x, y, cw, ch)

    NONVISUAL = {"QQuickItem", "QQuickMouseArea", "QQuickDropArea", "QQuickFlickable", "QQuickListView", "QQuickGridView",
                 "QQuickLoader", "QQuickPathView", "QQuickOverlay", "QQuickPopupItem", "QQuickRootItem", "QQuickRow",
                 "QQuickColumn", "QQuickGrid", "QQuickFlow", "QQuickFocusScope", "QQuickRepeater"}

    def base(it):
        mo = it.metaObject()
        while mo is not None and "_QML" in mo.className():
            mo = mo.superClass()
        return mo.className() if mo is not None else ""

    def visual(it):
        b = base(it)
        if b in NONVISUAL or b.startswith("QQuickPopup"):
            return False
        if b == "QQuickRectangle":
            col = it.property("color")
            return (QColor(col) if not isinstance(col, QColor) else col).alpha() > 10
        return True

    def pile(item, pt, out):
        """Lo que se pinta en ese punto, de arriba abajo (hijos encima del padre; z y orden deciden entre hermanos)."""
        kids = sorted(enumerate(item.childItems()), key=lambda kv: (kv[1].z(), kv[0]), reverse=True)
        for _, ch in kids:
            if not ch.isVisible() or ch.opacity() <= 0.02:
                continue
            if ch.clip() and not ch.contains(ch.mapFromScene(pt)):
                continue
            pile(ch, pt, out)
        if visual(item) and item.contains(item.mapFromScene(pt)):
            out.append(item)
        return out

    def on_top(it, r, anchor=None):
        """«arriba» si en algún punto visible nada opaco ajeno lo tapa; «texto:…» si encima solo hay otro texto; si no, «tapado»."""
        mine = {key(it)} | ({key(anchor)} if anchor is not None else set())
        mine_up = ancestors(it) | (ancestors(anchor) if anchor is not None else set())
        other = ""
        for fx_ in (0.5, 0.2, 0.8):
            pt = QPointF(r.left() + r.width() * fx_, r.center().y())
            texts_above = ""
            for t in pile(win.contentItem(), pt, []):
                up = ancestors(t) | {key(t)}
                if up & mine:                                  # él o algo suyo
                    return "texto:" + texts_above if texts_above else "arriba"
                if key(t) in mine_up:                          # su propio fondo: ya pasó por debajo de él
                    break
                if base(t) in TEXTS:
                    texts_above = texts_above or plain(t.property("text"))[:30]
                    continue
                break                                          # algo opaco ajeno encima: tapado en este punto
            other = other or ""
        return "tapado"

    def has_tip(it):
        """¿Se puede leer entero al pasar el ratón? (ElideTip dentro, o un aviso en él o en sus dos padres)."""
        p_ = it
        for _ in range(3):
            if p_ is None:
                return False
            for ch in p_.childItems():
                b_ = cls(ch)
                if ch.objectName() == "elideTip" or b_.startswith("ToolTipLite"):
                    return True
            if (p_.property("tip") or "") if p_ is not it else False:
                return True
            p_ = p_.parentItem()
        return False

    def audit(name, root=None, note=""):
        ev("(function () { toastTimer.stop(); toastBox.opacity = 0; return true })()")     # el aviso pasajero tapa a medias lo de debajo: se mide sin él
        wait(0.6)
        img = win.grabWindow().convertToFormat(QImage.Format_RGB32)
        a = np.frombuffer(img.constBits(), np.uint8).reshape(img.height(), img.bytesPerLine() // 4, 4)[:, :img.width(), :3][:, :, ::-1]
        a = a.astype(np.int32)
        sx, sy = img.width() / W, img.height() / H
        root = root or win.contentItem()
        issues, texts, disabled, elided_ok = [], [], [], []

        def add(kind, it, r, detail):
            issues.append({"tipo": kind, "caja": [round(r.x()), round(r.y()), round(r.width()), round(r.height())],
                           "elemento": (it.objectName() or cls(it).split("_QML")[0]), "detalle": detail})

        targets = []                                    # (elemento, caja) de todo lo que se pulsa y se ve
        for it in walk(root):
            c = cls(it)
            r, op = shown_rect(it)
            if r.width() < 2 or r.height() < 2 or op < 0.05:
                continue
            if c in TEXTS:
                t = plain(it.property("text"))
                if it.objectName() == "decor" or not t or not LETTER.search(t):   # «decor»: adorno que no se lee
                    continue
                tb = text_box(it, r)
                vis = tb.intersected(r)
                if vis.width() < 2 or vis.height() < 2:
                    continue
                state = on_top(it, vis)
                if state == "tapado":
                    continue                                  # otra cosa lo tapa: no se ve, no se mide
                x0, y0 = int(vis.left() * sx), int(vis.top() * sy)
                x1, y1 = max(x0 + 1, int(vis.right() * sx)), max(y0 + 1, int(vis.bottom() * sy))
                px = a[y0:y1, x0:x1].reshape(-1, 3)
                if not len(px):
                    continue
                packed = (px[:, 0] << 16) | (px[:, 1] << 8) | px[:, 2]
                vals, cnt = np.unique(packed, return_counts=True)
                bgv = int(vals[cnt.argmax()])
                bg = ((bgv >> 16) & 255, (bgv >> 8) & 255, bgv & 255)
                col = it.property("color")
                col = QColor(col) if not isinstance(col, QColor) else col
                al = col.alphaF() * op
                ink = tuple(bg[i] * (1 - al) + v * al for i, v in enumerate((col.red(), col.green(), col.blue())))
                f = it.property("font")
                size = f.pixelSize() if isinstance(f, QFont) and f.pixelSize() > 0 else (f.pointSizeF() * 96 / 72 if isinstance(f, QFont) else 0)
                bold = isinstance(f, QFont) and f.weight() >= 700
                need = 3.0 if (size >= 24 or (size >= 18.5 and bold)) else 4.5
                cr = ratio(ink, bg)
                texts.append((it, vis, t))
                if state.startswith("texto:"):
                    add("encimado", it, vis, {"textos": [t[:30], state[6:36]]})
                if cr < need:
                    if it.isEnabled():
                        add("contraste", it, vis, {"texto": t[:40], "razón": round(cr, 2), "pide": need,
                                                   "letra": "#%02x%02x%02x" % tuple(int(v) for v in ink), "fondo": "#%02x%02x%02x" % bg})
                    else:
                        disabled.append(t[:30])               # WCAG no lo pide a lo desactivado; se anota aparte
                if 0 < size < 11:
                    add("tamaño", it, vis, {"texto": t[:40], "px": round(size, 1)})
                if c == "QQuickText" and it.property("truncated"):
                    if has_tip(it):
                        elided_ok.append(t[:40])              # termina en «…» pero al pasar el ratón se lee entero
                    else:
                        add("cortado", it, vis, {"texto": t[:40], "como": "termina en …"})
                elif not scrolled.get(key(it)) and (tb.width() - vis.width() > 3 or (tb.height() - vis.height() > 4 and tb.height() < 60)):
                    add("cortado", it, vis, {"texto": t[:40], "como": "lo corta el borde",
                                             "se_ve": [round(vis.width()), round(vis.height())], "mide": [round(tb.width()), round(tb.height())]})
            elif c == "QQuickMouseArea":
                if it.isEnabled() and int(qp(it, "acceptedButtons") or 0) != 0 and on_top(it, r, it.parentItem()) != "tapado":
                    targets.append((it.parentItem() or it, r))
                    if scrolled.get(key(it)):
                        scrolled[key(it.parentItem() or it)] = True
            if c.startswith("NeoButton") or c.startswith("HelpButton"):
                t = plain(it.property("text") or "")
                if (not t or not LETTER.search(t)) and not (it.property("tip") or "") and on_top(it, r, it) != "tapado":
                    add("ayuda", it, r, {"texto": t, "falta": "ayuda al pasar el ratón"})
        for objn in root.findChildren(QObject):
            if objn.metaObject().className() == "QQuickTapHandler":
                p = objn.parent()
                if isinstance(p, QQuickItem) and p.isVisible() and objn.property("enabled"):
                    r, op = shown_rect(p)
                    if op > 0.05 and r.width() >= 2 and r.height() >= 2 and on_top(p, r, p) != "tapado":
                        targets.append((p, r))

        # WCAG 2.5.8: un objetivo de menos de 24 px vale si un cuadro de 24 px en su centro no toca a otro objetivo
        def sq(r):
            c_ = r.center()
            return QRectF(c_.x() - 12, c_.y() - 12, 24, 24)
        for it, r in targets:
            if min(r.width(), r.height()) >= 23.5 or scrolled.get(key(it)):
                continue
            near = [o for o, q in targets if not q.intersects(r)
                    and (q.intersects(sq(r)) or (min(q.width(), q.height()) < 23.5 and sq(q).intersects(sq(r))))]
            if near:
                add("objetivo", it, r, {"ve": [round(r.width()), round(r.height())],
                                        "junto_a": (near[0].objectName() or cls(near[0]).split("_QML")[0])})
        # textos encimados: lo pintado de uno pisa lo del otro
        for i in range(len(texts)):
            for j in range(i + 1, len(texts)):
                (ia, ra, ta), (ib, rb, tb_) = texts[i], texts[j]
                x = ra.intersected(rb)
                if x.width() < 3 or x.height() < 3:
                    continue
                if key(ia) in ancestors(ib) or key(ib) in ancestors(ia):
                    continue
                small = min(ra.width() * ra.height(), rb.width() * rb.height())
                if x.width() * x.height() > 0.25 * small:
                    add("encimado", ia, ra.united(rb), {"textos": [ta[:30], tb_[:30]]})
        # un mismo objetivo chico puede venir de un MouseArea y su padre: se cuenta una vez
        uniq, seen_k = [], set()
        for s in issues:
            k = (s["tipo"], tuple(s["caja"]))
            if k not in seen_k:
                seen_k.add(k)
                uniq.append(s)
        issues = uniq
        k = len(screens) + 1
        base = f"{k:02d}_{''.join(ch if ch.isalnum() else '_' for ch in name)[:40]}"
        img.save(str(out / f"{base}.png"))
        mark = img.convertToFormat(QImage.Format_ARGB32)
        p = QPainter(mark)
        colors = {"contraste": "#ff3b30", "tamaño": "#ff9500", "cortado": "#ffcc00", "encimado": "#af52de",
                  "objetivo": "#00c7be", "ayuda": "#5ac8fa"}
        f = QFont("Segoe UI", 9)
        f.setBold(True)
        p.setFont(f)
        for n, s in enumerate(issues, 1):
            x, y, w_, h_ = s["caja"]
            p.setPen(QPen(QColor(colors[s["tipo"]]), 2))
            p.drawRect(QRectF(x * sx, y * sy, max(w_, 3) * sx, max(h_, 3) * sy))
            p.fillRect(QRectF(x * sx, y * sy - 13, 22, 13), QColor(colors[s["tipo"]]))
            p.setPen(QColor("#000000"))
            p.drawText(QRectF(x * sx, y * sy - 13, 22, 13), Qt.AlignCenter, str(n))
        p.end()
        mark.save(str(out / f"{base}_marcas.png"))
        cnt = {}
        for s in issues:
            cnt[s["tipo"]] = cnt.get(s["tipo"], 0) + 1
        screens.append({"pantalla": name, "nota": note, "captura": f"{base}.png", "marcas": f"{base}_marcas.png",
                        "textos": len(texts), "fallos": cnt, "lista": issues, "desactivados_poco_contraste": disabled, "cortados_con_ayuda": elided_ok})
        print(f"{k:02d} {name}: {len(texts)} textos · " + (", ".join(f"{a_} {b}" for a_, b in cnt.items()) or "sin fallos"), flush=True)

    def want(part):
        return not solo or part in solo

    try:
        wait(1.5)
        if (win.width(), win.height()) != (W, H):
            # la pantalla no da para el tamaño pedido (marco de Windows): se mide con el que quedó de verdad
            print(f"   la ventana quedó en {win.width()}×{win.height()} (se pidió {W}×{H})", flush=True)
            W, H = win.width(), win.height()
        if args.tema:
            ev(f"setTheme({json.dumps(args.tema)})")
            wait(0.8)
        if want("home"):
            ev("view = 'home'")
            audit("Inicio sin proyecto")
        afo = ROOT / "ejemplos" / "Tu primera cancion" / "Tu primera cancion.afo"
        ev(f"openProject({json.dumps(str(afo))})")
        wait(10, lambda: len(ev("tracks") or []) > 0 and not ev("project.loading"))
        wait(1.0)
        if want("home"):
            ev("view = 'home'")
            audit("Inicio con proyecto")
        ev("view = 'arrange'")
        if want("arreglo"):
            audit("Arreglo")
        if want("paneles"):
            for zone, pages in (("navZ", ("add", "fxlist", "audios", "recent", "learn")), ("inspZ", ("pista", "master", "cinta"))):
                for pg in pages:
                    ev(f"(function () {{ {zone}.folded = false; {zone}.current = '{pg}'; return true }})()")
                    audit(f"Arreglo · {ev(f'titleOf({json.dumps(pg)})')} ({zone[:-1]})")
        if want("detalle"):
            tracks = ev("tracks.map(function (t, i) { return [i, t.type, t.name, t.id] })")
            done = set()
            for i, kind, tname, tid in tracks:
                if kind in done or tid is None or tid < 0:
                    continue
                done.add(kind)
                ev(f"(function () {{ selected = {i}; followSelection(tracks[{i}]); detZ.folded = false; return true }})()")
                wait(0.4)
                for mode in ev("detModes.map(function (m) { return m[0] })"):
                    ev(f"(function () {{ detZ.current = '{mode}'; return true }})()")
                    audit(f"Detalle {kind} · {ev(f'titleOf({json.dumps(mode)})')}", note=tname)
            ev("(function () { rackTrack = 0; goTo('fx'); return true })()")
            audit("Detalle master · Efectos")
        if want("mezclador"):
            ev("view = 'mixer'")
            audit("Mezclador")
            ev("view = 'arrange'")
        if want("teclado"):
            # REV-04: con «Tab recorre los controles» encendido, Tab de control en control como una persona
            # sin ratón: cada parada debe verse (marca de foco), estar a la vista y tener nombre; Tab no
            # puede quedarse quieto ni dar vueltas en un rincón.
            from PySide6.QtTest import QTest
            ev("(function () { tabFocus = true; detZ.folded = false; return true })()")
            for vista in ("arrange", "mixer"):
                ev(f"view = '{vista}'")
                ev("(function () { toastTimer.stop(); toastBox.opacity = 0; return true })()")
                wait(0.8)
                win.contentItem().forceActiveFocus()
                stops, issues, seen = [], [], {}
                prev = win.grabWindow().convertToFormat(QImage.Format_RGB32)
                for n in range(400):
                    QTest.keyClick(win, Qt.Key_Tab)
                    wait(0.12)
                    it = win.activeFocusItem()
                    if it is None:
                        issues.append({"tipo": "sin foco", "paso": n})
                        continue
                    k_ = key(it)
                    if k_ in seen:
                        break                                   # dio la vuelta entera
                    seen[k_] = n
                    r, op = shown_rect(it)
                    full = srect(it)
                    name_ = ev_on(it, "Accessible.name") or plain(it.property("text") or "")
                    cur = win.grabWindow().convertToFormat(QImage.Format_RGB32)
                    g = full.adjusted(-8, -8, 8, 8).intersected(QRectF(0, 0, W, H)).toRect()
                    changed = g.width() > 0 and g.height() > 0 and cur.copy(g) != prev.copy(g)
                    prev = cur
                    st = {"paso": n, "elemento": it.objectName() or cls(it).split("_QML")[0], "nombre": name_[:60],
                          "caja": [round(full.x()), round(full.y()), round(full.width()), round(full.height())]}
                    stops.append(st)
                    if r.width() < 2 or r.height() < 2 or op < 0.05:
                        issues.append(dict(st, tipo="fuera de vista"))
                    elif not changed:
                        issues.append(dict(st, tipo="sin marca de foco"))
                    if not name_:
                        issues.append(dict(st, tipo="sin nombre"))
                # Ctrl+Tab: de zona en zona; cada salto cae en una zona nueva, a la vista
                jumps = []
                for n in range(7):
                    QTest.keyClick(win, Qt.Key_Tab, Qt.ControlModifier)
                    wait(0.15)
                    it = win.activeFocusItem()
                    zona = ev("(function () { var zs = [menuBar, header, inspZ, mainArea, navZ, detZ, statusBar],"
                              " ns = ['menús', 'barra', 'Inspector', 'vista', 'Navegador', 'Editor', 'estado'];"
                              " for (var p = activeFocusItem; p; p = p.parent) { var i = zs.indexOf(p); if (i >= 0) return ns[i] }"
                              " return '' })()")
                    r, op = shown_rect(it) if it is not None else (QRectF(), 0)
                    jumps.append({"zona": zona, "nombre": (ev_on(it, "Accessible.name") if it is not None else "")[:40]})
                    if it is None or r.width() < 2 or r.height() < 2:
                        issues.append({"tipo": "Ctrl+Tab fuera de vista", "paso": n, "zona": zona})
                zs_ = [j["zona"] for j in jumps]
                if len(set(zs_)) < 5:
                    issues.append({"tipo": "Ctrl+Tab no recorre las zonas", "zonas": zs_})
                ev("(function () { toastTimer.stop(); toastBox.opacity = 0; return true })()")
                cnt = {}
                for i_ in issues:
                    cnt[i_["tipo"]] = cnt.get(i_["tipo"], 0) + 1
                titulo = f"Teclado · {'Arreglo' if vista == 'arrange' else 'Mezclador'}"
                screens.append({"pantalla": titulo, "paradas": len(stops), "fallos": cnt, "lista": issues, "orden": stops, "zonas": jumps})
                print(f"   {titulo}: {len(stops)} paradas · " + (", ".join(f"{a_} {b}" for a_, b in cnt.items()) or "sin fallos"), flush=True)
            ev("(function () { tabFocus = false; view = 'arrange'; return true })()")
        if want("ventanas"):
            first = ev("tracks.length ? tracks[0].uid || '' : ''")
            boxes = [("Audio", "audioSettings", "audioSettings.show()"),
                     ("Plantillas", "templateBox", "templateBox.show(false)"),
                     ("Tempo y tono", "tkBox", f"tkBox.openFor({json.dumps(first)})"),
                     ("Controles MIDI", "midiMapBox", "midiMapBox.open()"),
                     ("Atajos", "keysBox", "keysBox.open()"),
                     ("Archivos perdidos", "missBox", "missBox.open()"),
                     ("Nube", "cloudBox", "cloudBox.open()"),
                     ("Pista nueva", "newBox", "newBox.openFor('')"),
                     ("Mezcla automática", "mixBox", "mixBox.open()"),
                     ("Fondo", "backdropBox", "backdropBox.open()")]
            for title, bid, how in boxes:
                try:
                    ev(f"(function () {{ {how}; return true }})()")
                except RuntimeError as e:
                    print(f"   {title}: no abre ({e})", flush=True)
                    continue
                wait(0.8)
                box = obj(bid)
                ci = box.property("contentItem") if box is not None else None
                root = ci.parentItem() if isinstance(ci, QQuickItem) and ci.parentItem() is not None else ci
                if not ev(f"{bid}.opened === undefined ? {bid}.visible : {bid}.opened"):
                    print(f"   {title}: no quedó abierta", flush=True)
                    continue
                audit(f"Ventana · {title}", root if isinstance(root, QQuickItem) else None)
                ev(f"(function () {{ {bid}.close ? {bid}.close() : ({bid}.visible = false); return true }})()")
                wait(0.4)
    except Exception as e:  # noqa: BLE001 — se informa y se guarda lo hecho
        import traceback
        traceback.print_exc()
        screens.append({"pantalla": "el recorrido se detuvo", "error": repr(e)})
    finally:
        total = {}
        for s in screens:
            for k_, v in (s.get("fallos") or {}).items():
                total[k_] = total.get(k_, 0) + v
        (out / "recorrido.json").write_text(json.dumps({"tamaño": [W, H], "tema": args.tema or "de fábrica", "total": total,
                                                        "pantallas": screens}, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"FIN {len(screens)} pantallas · " + ", ".join(f"{a_} {b}" for a_, b in total.items()), flush=True)
        win.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
