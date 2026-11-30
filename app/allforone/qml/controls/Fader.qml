import QtQuick
import "../theme"

// input[type=range] vertical de la plantilla (.fad): riel negro de 8 px y tirador 30×18 con raya.
Item {
    id: root
    property real value: 70                    // 0..100 (70 = 0 dB)
    property string tip: ""
    signal moved(real value)
    signal released()                          // fin del gesto (la automatización en Touch vuelve a su curva)
    width: 32
    height: 150

    readonly property real travel: height - 18
    function setValue(v) {
        v = Math.round(Math.max(0, Math.min(100, v)))
        if (v !== value) { value = v; moved(v) }
    }

    // riel: negro en los temas claros; en los oscuros, un gris del texto del tema (≥ 3:1 con el fondo)
    Rectangle { x: 12; width: 8; height: parent.height
                color: Theme.dark ? Qt.tint(Theme.device, Qt.rgba(Qt.color(Theme.ink).r, Qt.color(Theme.ink).g, Qt.color(Theme.ink).b, 0.55)) : Theme.line }
    Item {
        id: thumb
        x: 1; width: 30; height: 18
        y: root.travel * (1 - root.value / 100)
        Rectangle { x: 3; y: 3; width: 30; height: 18; color: Theme.shadowColor; visible: Theme.buttonShadow > 0 }
        Rectangle {
            width: 30; height: 18; color: Theme.knobValue; border.width: Theme.border; border.color: Theme.line
            Rectangle { x: 3; y: 7.5; width: 24; height: 3; color: Theme.line }
        }
    }
    MouseArea {
        id: ma
        anchors.fill: parent
        hoverEnabled: true
        cursorShape: pressed ? Qt.ClosedHandCursor : Qt.OpenHandCursor
        function at(y) { return 100 * (1 - (y - 9) / root.travel) }
        onPressed: function (m) { root.forceActiveFocus(); root.setValue(at(m.y)) }
        onPositionChanged: function (m) { if (pressed) root.setValue(at(m.y)) }
        onReleased: root.released()
        onWheel: function (w) { root.setValue(root.value + (w.angleDelta.y > 0 ? 1 : -1)); w.accepted = true }
    }
    activeFocusOnTab: true
    readonly property real minimumValue: 0     // los que lee el lector de pantalla
    readonly property real maximumValue: 100
    readonly property real stepSize: 1
    Accessible.role: Accessible.Slider
    Accessible.name: tip || "Volumen"
    Accessible.onIncreaseAction: setValue(value + 1)
    Accessible.onDecreaseAction: setValue(value - 1)
    Rectangle { anchors.fill: parent; anchors.margins: -2; color: "transparent"; border.width: 1; border.color: Theme.focus; visible: root.activeFocus }
    Keys.onUpPressed: setValue(value + 1)
    Keys.onDownPressed: setValue(value - 1)
    ToolTipLite { text: root.tip; show: ma.containsMouse && !ma.pressed && root.tip.length > 0 }
}
