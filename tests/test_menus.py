"""Los menús desplegables (Select) tienen que mostrar el texto de cada opción, no filas vacías."""
import json
import os
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("QT_QUICK_CONTROLS_STYLE", "Basic")

from PySide6.QtCore import QCoreApplication, QUrl
from PySide6.QtGui import QGuiApplication
from PySide6.QtQml import QQmlApplicationEngine

CONTROLS = (Path(__file__).resolve().parents[1] / "app/allforone/qml/controls").as_posix()

QML = """
import QtQuick
import QtQuick.Window
import "file:///CONTROLS"
Window {
    width: 300; height: 260; visible: true
    property string rows: ""
    Select { id: s; width: 200; options: ["Oscuro", "Grafito", "Claro"]; current: "Grafito" }
    Component.onCompleted: s.popup.open()
    Timer {
        interval: 200; running: true
        onTriggered: {
            var v = s.popup.contentItem, out = []
            for (var i = 0; i < v.count; ++i) {
                var r = v.itemAtIndex(i)
                if (r) out.push([String(r.modelData), r.contentItem.text, r.contentItem.height])
            }
            rows = JSON.stringify(out)
        }
    }
}
"""


def test_opciones_del_menu_tienen_texto_visible():
    app = QGuiApplication.instance() or QGuiApplication([])
    eng = QQmlApplicationEngine()
    eng.loadData(QML.replace("CONTROLS", CONTROLS).encode(), QUrl.fromLocalFile(str(Path(__file__).with_name("menu.qml"))))
    win = eng.rootObjects()[0]
    for _ in range(200):
        app.processEvents()
        if win.property("rows"):
            break
        QCoreApplication.processEvents()
        import time; time.sleep(0.01)
    rows = json.loads(win.property("rows") or "[]")
    assert sorted(r[0] for r in rows) == ["Claro", "Grafito", "Oscuro"]
    for value, text, height in rows:
        assert text == value
        assert height >= 12, f"La opción «{text}» queda sin altura"
