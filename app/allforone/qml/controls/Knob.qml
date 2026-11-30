import QtQuick
import QtQuick.Shapes
import "../theme"

// .knob de la plantilla: 46 px, metal cónico, centro negro, indicador rojo; -135° a +135°.
// Arrastrar en vertical (0,8 por píxel) o flechas del teclado (±5).
Column {
    id: root
    property real value: 50                    // 0..100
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
        Keys.onUpPressed: root.setValue(root.value + 5)
        Keys.onRightPressed: root.setValue(root.value + 5)
        Keys.onDownPressed: root.setValue(root.value - 5)
        Keys.onLeftPressed: root.setValue(root.value - 5)
        Rectangle { x: 3; y: 3; width: 46; height: 46; radius: 23; color: Theme.shadowColor; visible: Theme.buttonShadow > 0 && (Theme.knobStyle !== "arc") }
        Shape {                                  // arco (temas tipo DAW): pista, valor y aguja
            visible: Theme.knobStyle === "arc"
            anchors.fill: parent
            preferredRendererType: Shape.CurveRenderer
            ShapePath { strokeColor: Theme.knobTrack; strokeWidth: 4; fillColor: "transparent"; capStyle: ShapePath.RoundCap
                        PathAngleArc { centerX: 23; centerY: 23; radiusX: 18; radiusY: 18; startAngle: 135; sweepAngle: 270 } }
            ShapePath { strokeColor: Theme.knobArc; strokeWidth: 4; fillColor: "transparent"; capStyle: ShapePath.RoundCap
                        PathAngleArc { centerX: 23; centerY: 23; radiusX: 18; radiusY: 18; startAngle: 135; sweepAngle: Math.max(0.5, root.value * 2.7) } }
        }
        Rectangle {
            visible: Theme.knobStyle === "arc"
            x: 22; y: 9; width: 2; height: 13; radius: 1; color: Theme.knobValue
            transform: Rotation { origin.x: 1; origin.y: 14; angle: -135 + root.value * 2.7 }
        }
        Item {
            visible: Theme.knobStyle !== "arc"
            anchors.fill: parent
            rotation: -135 + root.value * 2.7
            Shape {
                anchors.fill: parent
                preferredRendererType: Shape.CurveRenderer
                ShapePath {
                    strokeColor: Theme.line; strokeWidth: 3
                    fillGradient: ConicalGradient {
                        centerX: 23; centerY: 23; angle: 90
                        GradientStop { position: 0.0; color: Theme.metalDark }
                        GradientStop { position: 0.25; color: Theme.metalLight }
                        GradientStop { position: 0.5; color: Theme.metalDark }
                        GradientStop { position: 0.75; color: Theme.metalLight }
                        GradientStop { position: 1.0; color: Theme.metalDark }
                    }
                    PathAngleArc { centerX: 23; centerY: 23; radiusX: 21.5; radiusY: 21.5; startAngle: 0; sweepAngle: 360 }
                }
            }
            Rectangle { x: 12; y: 12; width: 22; height: 22; radius: 11; color: Theme.knobTrack; border.width: Theme.buttonBorder; border.color: Theme.line }
            Rectangle { x: 20.5; y: 5; width: 5; height: 13; radius: 2; color: Theme.accent; border.width: 1; border.color: Theme.line }
        }
        Rectangle { anchors.fill: parent; anchors.margins: -5; radius: 28; color: "transparent"
                    border.width: Theme.border; border.color: Theme.focus; visible: dial.activeFocus }
        MouseArea {
            id: drag
            anchors.fill: parent
            hoverEnabled: true
            cursorShape: Qt.SizeVerCursor
            property real y0
            property real v0
            onPressed: function (m) { y0 = mapToGlobal(m.x, m.y).y; v0 = root.value; dial.forceActiveFocus() }
            onPositionChanged: function (m) { if (pressed) root.setValue(v0 + (y0 - mapToGlobal(m.x, m.y).y) * 0.8) }
            onReleased: root.released()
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
