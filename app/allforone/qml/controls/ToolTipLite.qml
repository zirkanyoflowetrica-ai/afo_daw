import QtQuick
import QtQuick.Window
import "../theme"

// Equivalente al atributo title del HTML: aparece tras una pausa con el ratón encima.
Item {
    id: root
    property string text: ""
    property bool show: false
    anchors.fill: parent
    z: 1000
    // el cuadro se crea al enseñarlo: hay miles de avisos y casi ninguno se ve
    readonly property var tip: ld.item
    function hide() { ld.active = false }
    Timer { id: delay; interval: 700; onTriggered: { ld.active = true; if (ld.item) { ld.item.place(); ld.item.visible = true } } }
    onVisibleChanged: if (!visible) hide()
    Component.onDestruction: hide()
    onShowChanged: { if (show) delay.restart(); else { delay.stop(); hide() } }
    Loader {
        id: ld
        active: false
        sourceComponent: Rectangle {
            visible: false
            // en la capa de la ventana (ninguna zona lo recorta) y sin salirse de ella
            function place() {
                var w = root.Window.window
                if (!w) return
                parent = w.contentItem; z = 1500000
                var q = root.mapToItem(w.contentItem, 0, 0)
                x = Math.max(4, Math.min(w.width - width - 4, q.x))
                y = q.y + root.height + 6 + height > w.height - 2 ? q.y - height - 6 : q.y + root.height + 6
            }
            width: Math.min(360, t.implicitWidth + 12); height: t.implicitHeight + 8
            color: Theme.tipBg; border.color: Theme.line; border.width: 1
            Text {
                id: t; objectName: "tipText"; x: 6; y: 4; width: Math.min(348, implicitWidth)
                text: root.text; wrapMode: Text.Wrap
                font.family: Theme.font; font.pixelSize: 12; color: Theme.tipInk
            }
        }
    }
}
