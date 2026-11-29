import QtQuick
import "../theme"

// Medidor estéreo del color del canal (dos barras, -60..0 dBFS; la zona alta en ámbar y rojo)
Rectangle {
    id: sm
    property real l: 0
    property real r: 0
    property color color2: Theme.pc.mezcla
    width: 22; height: 150
    color: Theme.lcdBg; border.width: Theme.buttonBorder; border.color: Theme.line
    Repeater {
        model: [sm.l, sm.r]
        Rectangle {
            required property real modelData
            required property int index
            x: 3 + index * 9; width: 7
            height: (sm.height - 6) * Math.max(0, Math.min(100, modelData)) / 100
            y: sm.height - 3 - height
            gradient: Gradient {
                GradientStop { position: 0.0; color: modelData > 95 ? Theme.meterPeak : sm.color2 }
                GradientStop { position: 0.12; color: sm.color2 }
                GradientStop { position: 1.0; color: sm.color2 }
            }
        }
    }
}
