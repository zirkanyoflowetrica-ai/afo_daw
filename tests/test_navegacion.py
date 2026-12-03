"""REV-01: desplazarse como en cualquier programa de escritorio, con eventos de rueda reales.

Rueda → arriba/abajo; Mayús+rueda y panel táctil → a los lados; Ctrl+rueda → zoom; en el Mezclador la
rueda sola recorre las tiras (antes solo con Alt); arrastrar el fondo no mueve la vista (antes la movía
al revés de la mano); y las barras se ven cuando hay más contenido.
"""
import os
import re
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("QT_QUICK_CONTROLS_STYLE", "Basic")

from PySide6.QtCore import QPoint, QPointF, Qt, QUrl
from PySide6.QtGui import QGuiApplication, QMouseEvent, QWheelEvent
from PySide6.QtQml import QQmlApplicationEngine

ROOT = Path(__file__).resolve().parents[1]
QMLDIR = ROOT / "app/allforone/qml"
CONTROLS = (QMLDIR / "controls").as_posix()

QML = """
import QtQuick
import QtQuick.Window
import QtQuick.Controls.Basic as B
import "file:///CONTROLS"
Window {
    width: 600; height: 400; visible: true
    property int zooms: 0
    // Arreglo: mucho a lo ancho y a lo alto
    Flickable {
        id: arr; objectName: "arr"
        x: 0; y: 0; width: 300; height: 200; clip: true
        interactive: false; boundsBehavior: Flickable.StopAtBounds
        contentWidth: 3000; contentHeight: 1000
        Rectangle { width: 3000; height: 1000; color: "gray" }
        PanWheel { flick: arr; zoom: function (s) { zooms += s } }
        B.ScrollBar.horizontal: ViewBar { objectName: "hbar" }
        B.ScrollBar.vertical: ViewBar { objectName: "vbar" }
    }
    // Mezclador: página vertical con una fila de tiras que solo crece a lo ancho
    Flickable {
        id: page; objectName: "page"
        x: 300; y: 0; width: 300; height: 400; clip: true
        interactive: false; contentWidth: 300; contentHeight: 900
        PanWheel { id: pw }
        Flickable {
            id: strips; objectName: "strips"
            width: 300; height: 200; clip: true; interactive: false
            contentWidth: 2000; contentHeight: 200
            Rectangle { width: 2000; height: 200; color: "silver" }
            PanWheel { sideways: true; next: pw }
        }
    }
}
"""


def _wheel(win, x, y, angle=(0, 0), pixel=(0, 0), mods=Qt.NoModifier):
    p = QPointF(x, y)
    ev = QWheelEvent(p, win.mapToGlobal(p), QPoint(*pixel), QPoint(*angle), Qt.NoButton, mods,
                     Qt.NoScrollPhase, False)
    QGuiApplication.sendEvent(win, ev)
    QGuiApplication.processEvents()


def _drag(win, a, b):
    for kind, pos, btn in ((QMouseEvent.MouseButtonPress, a, Qt.LeftButton), (QMouseEvent.MouseMove, b, Qt.LeftButton),
                           (QMouseEvent.MouseButtonRelease, b, Qt.NoButton)):
        p = QPointF(*pos)
        QGuiApplication.sendEvent(win, QMouseEvent(kind, p, win.mapToGlobal(p), Qt.LeftButton, btn, Qt.NoModifier))
        QGuiApplication.processEvents()


def _scene():
    app = QGuiApplication.instance() or QGuiApplication([])
    eng = QQmlApplicationEngine()
    eng.loadData(QML.replace("CONTROLS", CONTROLS).encode(), QUrl.fromLocalFile(str(Path(__file__).with_name("nav.qml"))))
    assert eng.rootObjects(), "la escena de prueba no cargó"
    win = eng.rootObjects()[0]
    for _ in range(20):
        app.processEvents()
    find = lambda n: win.findChild(type(win.contentItem()), n) if False else _child(win, n)
    return app, eng, win, find


def _child(win, name):
    from PySide6.QtQuick import QQuickItem
    return win.findChild(QQuickItem, name)


def test_rueda_panel_tactil_y_zoom_en_el_arreglo():
    app, eng, win, find = _scene()
    arr = find("arr")
    _wheel(win, 100, 100, angle=(0, -120))                       # rueda hacia abajo
    assert arr.property("contentY") == 60 and arr.property("contentX") == 0
    _wheel(win, 100, 100, angle=(0, 120))                        # y hacia arriba vuelve
    assert arr.property("contentY") == 0
    _wheel(win, 100, 100, angle=(0, -120), mods=Qt.ShiftModifier)   # Mayús: a la derecha
    assert arr.property("contentX") == 60 and arr.property("contentY") == 0
    _wheel(win, 100, 100, pixel=(-40, 0))                        # panel táctil: dedos a la izquierda → avanza
    assert arr.property("contentX") == 100
    _wheel(win, 100, 100, angle=(-120, 0))                       # rueda lateral / panel táctil en Windows
    assert arr.property("contentX") == 160
    _wheel(win, 100, 100, angle=(120, 0))
    assert arr.property("contentX") == 100
    _wheel(win, 100, 100, angle=(0, 120), mods=Qt.ControlModifier)   # Ctrl+rueda arriba: acerca
    assert win.property("zooms") == 1 and arr.property("contentX") == 100
    _wheel(win, 100, 100, angle=(0, 120 * 5))                    # nunca pasa del borde
    assert arr.property("contentY") == 0


def test_arrastrar_el_fondo_no_mueve_la_vista_y_las_barras_se_ven():
    app, eng, win, find = _scene()
    arr = find("arr")
    _drag(win, (200, 150), (50, 40))
    assert arr.property("contentX") == 0 and arr.property("contentY") == 0
    for name in ("hbar", "vbar"):
        bar = find(name)
        assert bar.property("visible") and bar.property("size") < 1, name


def test_mezclador_se_recorre_con_la_rueda_sin_alt():
    app, eng, win, find = _scene()
    strips, page = find("strips"), find("page")
    _wheel(win, 400, 100, angle=(0, -120))                       # rueda sola sobre las tiras
    assert strips.property("contentX") == 60 and page.property("contentY") == 0
    _wheel(win, 400, 300, angle=(0, -120))                       # fuera de las tiras: la página baja
    assert page.property("contentY") == 60


def test_las_vistas_de_la_app_usan_la_rueda_comun():
    """Arreglo y Mezclador no vuelven al arrastre invertido ni a depender de Alt."""
    arrange = (QMLDIR / "modules/ArrangeView.qml").read_text(encoding="utf-8")
    mix = (QMLDIR / "modules/MixBody.qml").read_text(encoding="utf-8")
    main = (QMLDIR / "Main.qml").read_text(encoding="utf-8")
    assert "PanWheel" in arrange and "ViewBar" in arrange
    assert re.search(r"id: flick\b[\s\S]{0,300}interactive: false", arrange)
    assert "interactive: contentWidth > width" not in mix and "sideways: true" in mix
    assert re.search(r"id: mixFlick[\s\S]{0,400}PanWheel", main)
