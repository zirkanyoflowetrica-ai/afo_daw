import QtQuick
import QtQuick.Shapes
import "../theme"

// Perilla de arco, igual en todo el programa: -135° a +135°. Arrastrar en vertical (0,8 por píxel; con Mayús, diez veces más
// fino), rueda del ratón o flechas (±5). Doble clic o Ctrl+clic: valor de fábrica. El arco sale de `origin`: del cero en los
// controles de más y menos (ganancia, paneo), del principio en los demás. (ASP-01)
Column {
    id: root
    property real value: 50                    // 0..100
    property real origin: 0                    // de dónde sale el arco
    property real factory: -1                  // valor de fábrica (-1: no hay)
    property string label: ""
    property string tip: ""
    property color labelColor: Theme.ink
    signal moved(real value)
    signal released()                          // fin del gesto (la automatización en Touch vuelve a su curva)
    spacing: 4
    width: Math.max(46, lbl.implicitWidth)

    function setValue(v) {
        v = Math.max(0, Math.min(100, v))
        if (v !== value) { value = v; moved(v) }
    }
    function reset() { if (factory >= 0) { setValue(factory); released() } }

    Item {
        id: dial
        width: 46; height: 46
        anchors.horizontalCenter: parent.horizontalCenter
        activeFocusOnTab: true
        property real value: root.value
        readonly property real minimumValue: 0
        readonly property real maximumValue: 100
        readonly property real stepSize: 5
        Accessible.role: Accessible.Dial
        Accessible.name: root.label || root.tip
        Accessible.description: root.label ? root.tip : ""
        Accessible.onIncreaseAction: root.setValue(root.value + 5)
        Accessible.onDecreaseAction: root.setValue(root.value - 5)
        Keys.onUpPressed: function (e) { root.setValue(root.value + (e.modifiers & Qt.ShiftModifier ? 0.5 : 5)) }
        Keys.onRightPressed: function (e) { root.setValue(root.value + (e.modifiers & Qt.ShiftModifier ? 0.5 : 5)) }
        Keys.onDownPressed: function (e) { root.setValue(root.value - (e.modifiers & Qt.ShiftModifier ? 0.5 : 5)) }
        Keys.onLeftPressed: function (e) { root.setValue(root.value - (e.modifiers & Qt.ShiftModifier ? 0.5 : 5)) }
        Keys.onDeletePressed: root.reset()
        Shape {
            anchors.fill: parent
            preferredRendererType: Shape.CurveRenderer
            ShapePath { strokeColor: Theme.knobTrack; strokeWidth: 4; fillColor: "transparent"; capStyle: ShapePath.RoundCap
                        PathAngleArc { centerX: 23; centerY: 23; radiusX: 18; radiusY: 18; startAngle: 135; sweepAngle: 270 } }
            ShapePath { strokeColor: Theme.knobArc; strokeWidth: 4; fillColor: "transparent"; capStyle: ShapePath.RoundCap
                        PathAngleArc { centerX: 23; centerY: 23; radiusX: 18; radiusY: 18
                                       startAngle: 135 + Math.min(root.value, root.origin) * 2.7
                                       sweepAngle: Math.max(0.5, Math.abs(root.value - root.origin) * 2.7) } }
        }
        Rectangle {                              // cara: se aclara con el ratón encima
            anchors.centerIn: parent; width: 28; height: 28; radius: 14
            color: drag.containsMouse || drag.pressed ? Theme.pn2 : Theme.s3
        }
        Rectangle {
            x: 22; y: 10; width: 2; height: 11; radius: 1; color: Theme.knobValue
            transform: Rotation { origin.x: 1; origin.y: 13; angle: -135 + root.value * 2.7 }
        }
        Rectangle {                              // marca del cero en los controles de más y menos
            visible: root.origin > 0
            x: 22; y: -1; width: 2; height: 4; color: Theme.inkDim
            transform: Rotation { origin.x: 1; origin.y: 24; angle: -135 + root.origin * 2.7 }
        }
        Rectangle { anchors.fill: parent; anchors.margins: -5; radius: 28; color: "transparent"
                    border.width: 2; border.color: Theme.focus; visible: dial.activeFocus }
        MouseArea {
            id: drag
            anchors.fill: parent
            hoverEnabled: true
            cursorShape: Qt.SizeVerCursor
            preventStealing: true
            property real last
            property real v
            onPressed: function (m) {
                if (m.modifiers & Qt.ControlModifier) { root.reset(); m.accepted = false; return }
                last = mapToGlobal(m.x, m.y).y; v = root.value; dial.forceActiveFocus()
            }
            onPositionChanged: function (m) {
                if (!pressed) return
                var y = mapToGlobal(m.x, m.y).y
                v = Math.max(0, Math.min(100, v + (last - y) * (m.modifiers & Qt.ShiftModifier ? 0.08 : 0.8))); last = y
                root.setValue(v)
            }
            onReleased: root.released()
            onDoubleClicked: root.reset()
            onWheel: function (w) {
                if (!dial.activeFocus) { w.accepted = false; return }    // sin foco, la rueda desplaza la página
                root.setValue(root.value + (w.angleDelta.y > 0 ? 1 : -1) * (w.modifiers & Qt.ShiftModifier ? 0.2 : 2)); root.released()
            }
        }
        ToolTipLite { text: root.tip; show: drag.containsMouse && !drag.pressed && root.tip.length > 0 }
    }
    Text {
        id: lbl
        anchors.horizontalCenter: parent.horizontalCenter
        text: root.label
        color: root.labelColor
        font.family: Theme.font; font.pixelSize: 11; font.weight: 600
    }
}
