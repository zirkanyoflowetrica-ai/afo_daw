import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

ColumnLayout {
    id: panel
    spacing: 16
    property var live: vocal.state
    property color accent: "#5ddac6"
    property color ink: "#eff4f8"
    property color muted: "#b0bfcd"
    property var names: ["Do","Do#","Re","Re#","Mi","Fa","Fa#","Sol","Sol#","La","La#","Si"]
    function noteName(midi) { return names[midi%12] + (Math.floor(midi/12)-1) }
    function selectExercise(index) { phrase.currentIndex = index; vocal.select(index, key.value) }
    function noteX(i) { return 22 + i * ((chart.width-44) / Math.max(1,live.notes.length)) }
    function noteY(midi) { return 34 + Math.max(0,Math.min(12, live.notes[0].midi+9-midi)) * (chart.height-72)/12 }
    component Caption: Label { color: panel.muted; font.pixelSize: 14; wrapMode: Text.WordWrap }
    component ControlButton: Button {
        id: button
        property bool primary: false
        implicitHeight: 42
        padding: 12
        contentItem: Text { text: button.text; color: button.primary ? "#10222a" : panel.ink; font: button.font; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter }
        background: Rectangle { radius: 8; color: button.primary ? panel.accent : "#263644"; opacity: button.enabled ? 1 : .45; border.color: button.activeFocus ? panel.accent : "transparent"; border.width: 2 }
    }

    RowLayout {
        Layout.fillWidth: true
        ComboBox {
            id: phrase
            Accessible.name: "Ejercicio vocal"
            model: vocal.phrases
            Layout.fillWidth: true
            implicitHeight: 42
            onActivated: vocal.select(currentIndex, key.value)
        }
        Caption { text: "Nota inicial" }
        SpinBox {
            id: key
            Accessible.name: "Nota inicial"
            from: 45; to: 72; value: 57
            textFromValue: (value, locale) => panel.noteName(value)
            onValueModified: vocal.select(phrase.currentIndex, value)
        }
    }
    Rectangle {
        id: chart
        Layout.fillWidth: true; implicitHeight: 260
        radius: 14; color: "#182a38"; clip: true
        Repeater {
            model: 13
            Rectangle {
                required property int index
                x: 20; y: 34 + index * (chart.height-72)/12
                width: chart.width-40; height: 1; color: "#344957"
            }
        }
        Repeater {
            model: panel.live.notes
            Rectangle {
                required property var modelData
                required property int index
                x: panel.noteX(index); y: panel.noteY(modelData.midi)-16
                width: (chart.width-44)/panel.live.notes.length - 10
                height: 32; radius: 8
                color: index < panel.live.index ? "#2b806d" : index === panel.live.index ? panel.accent : "#3a5166"
                Text {
                    anchors.centerIn: parent
                    text: (index < panel.live.index ? "✓  " : "") + modelData.label.replace("♯", "#")
                    color: index === panel.live.index ? "#10222a" : "#f4f8fb"
                    font.pixelSize: 15; font.bold: true
                }
            }
        }
        Rectangle {
            visible: panel.live.pitch >= 0 && panel.live.mode === "sing"
            property int slotIndex: Math.min(panel.live.index, panel.live.notes.length-1)
            x: panel.noteX(slotIndex)+4; y: panel.noteY(panel.live.pitch)-3
            width: (chart.width-44)/panel.live.notes.length - 18
            height: 6; radius: 3; color: "#ffd879"; border.color: "#473815"
        }
        Caption {
            anchors.bottom: parent.bottom; anchors.left: parent.left; anchors.margins: 14
            text: panel.live.index + " de " + panel.live.notes.length + " notas · línea amarilla: tu voz"
        }
    }
    RowLayout {
        Layout.fillWidth: true
        Caption {
            Layout.fillWidth: true
            text: panel.live.pitch >= 0 ? "Tu voz: " + panel.noteName(Math.round(panel.live.pitch)) +
                (panel.live.mode === "sing" ? "  ·  " + (Math.abs(panel.live.cents)<=50 ? "En afinación" :
                 panel.live.cents<0 ? "Sube un poco" : "Baja un poco") + "  (" + panel.live.cents + " cents)" : "")
                : panel.live.active ? "Esperando una nota sostenida…" : "Escucha la referencia antes de cantar."
        }
        Caption { text: "Sostén la nota" }
        ProgressBar { value: panel.live.hold; Layout.preferredWidth: 116 }
    }
    RowLayout {
        ControlButton { text: "Escuchar frase"; onClicked: vocal.listen() }
        ControlButton { text: "Cantar"; primary: true; enabled: !panel.live.active; onClicked: vocal.start(mic.currentIndex,false) }
        ControlButton { text: "Detener"; onClicked: vocal.stop() }
    }
    Caption { text: "Micrófono"; font.bold: true }
    RowLayout {
        Layout.fillWidth: true
        ComboBox {
            id: mic
            Accessible.name: "Micrófono de Training M"
            model: vocal.inputs
            displayText: count ? currentText : "Sin entradas de audio en Windows"
            Layout.fillWidth: true
            implicitHeight: 42
            onActivated: vocal.stop()
        }
        ControlButton { text: "Actualizar"; onClicked: vocal.refresh() }
        ControlButton { text: "Probar micrófono"; onClicked: vocal.start(mic.currentIndex,true) }
        ProgressBar { value: panel.live.level; Layout.preferredWidth: 95; Accessible.name: "Nivel del micrófono" }
    }
    RowLayout {
        Layout.fillWidth: true
        Caption { text: panel.live.status; Layout.fillWidth: true; color: panel.ink }
        ControlButton { text: "Sonido de Windows"; onClicked: Qt.openUrlExternally("ms-settings:sound") }
    }
}
