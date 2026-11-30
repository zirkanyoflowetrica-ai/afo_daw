import QtQuick
import "../theme"

// Paneo en una barra de 24 px: lo lleno va del centro hacia el lado; arrastrar, rueda o flechas; doble clic = centro.
Rectangle {
    id: root
    property real value: 50                    // 0 izquierda · 50 centro · 100 derecha
    property string tip: ""
    readonly property string text: Math.round(value) === 50 ? "C" : (value < 50 ? "I " : "D ") + Math.round(Math.abs(value - 50) * 2)
    signal moved(real value)
    signal released()
    function setValue(v) { v = Math.round(Math.max(0, Math.min(100, v))); if (v !== value) { value = v; moved(v) } }
    width: 100; height: 24; radius: 3
    color: Theme.input; border.width: 1; border.color: activeFocus ? Theme.focus : Theme.line
    activeFocusOnTab: true
    readonly property real minimumValue: 0
    readonly property real maximumValue: 100
    readonly property real stepSize: 2
    Accessible.role: Accessible.Slider
    Accessible.name: (tip || "Paneo") + ": " + text
    Accessible.onIncreaseAction: setValue(value + 2)
    Accessible.onDecreaseAction: setValue(value - 2)
    Keys.onLeftPressed: setValue(value - 2)
    Keys.onRightPressed: setValue(value + 2)
    readonly property real at: 1 + (width - 2) * value / 100
    Rectangle { x: Math.min(root.width / 2, root.at); width: Math.abs(root.width / 2 - root.at); y: 1; height: parent.height - 2; color: Theme.accent; opacity: 0.35 }
    Rectangle { x: parent.width / 2; y: 1; width: 1; height: parent.height - 2; color: Theme.inkDim }
    Rectangle { x: Math.max(1, Math.min(root.width - 4, root.at - 1)); y: 1; width: 3; height: parent.height - 2; color: Theme.accent }
    Text { x: root.value < 50 ? parent.width - width - 6 : 6; anchors.verticalCenter: parent.verticalCenter; text: root.text; color: Theme.ink
           font.family: Theme.font; font.pixelSize: 11; font.weight: 700 }
    MouseArea {
        id: ma
        anchors.fill: parent; hoverEnabled: true; preventStealing: true; cursorShape: Qt.SizeHorCursor
        property real x0
        property real v0
        onPressed: function (m) { root.forceActiveFocus(); x0 = m.x; v0 = root.value }
        onPositionChanged: function (m) { if (pressed) root.setValue(v0 + (m.x - x0) / width * 100) }
        onReleased: root.released()
        onDoubleClicked: { root.setValue(50); root.released() }
        onWheel: function (w) { root.setValue(root.value + (w.angleDelta.y > 0 ? 2 : -2)); w.accepted = true }
    }
    ToolTipLite { text: root.tip + " · doble clic: centro"; show: ma.containsMouse && !ma.pressed && root.tip.length > 0 }
}
