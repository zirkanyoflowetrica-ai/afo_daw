import QtQuick
import QtQuick.Controls.Basic as B
import "../theme"
import "../controls"

// Controles MIDI aprendidos, y aprender uno nuevo. No tapa el programa: hay que poder mover sus controles.
B.Popup {
    id: root
    property var studio
    readonly property var mm: studio ? studio.midiMap : null

    modal: false
    focus: false
    width: 380
    x: parent ? parent.width - width - 24 : 0
    y: 70
    padding: 14
    closePolicy: B.Popup.NoAutoClose
    onOpened: mm.start()
    onClosed: mm.stop()
    background: Rectangle { color: Theme.s2; border.width: 1; border.color: Theme.line; radius: Theme.radius }

    contentItem: Column {
        spacing: 10
        Item {
            width: parent.width; height: 26
            Text { anchors.verticalCenter: parent.verticalCenter; text: "Controles MIDI"; color: Theme.ink
                   font.family: Theme.font; font.pixelSize: 15; font.weight: 800 }
            NeoButton { objectName: "midiMapClose"; anchors.right: parent.right; padX: 7; padY: 3; text: "Listo"; onClicked: root.close() }
        }
        Hint {
            visible: root.mm && root.mm.devices === 0
            width: parent.width; color: Theme.ink
            icon: "aviso"; text: "No hay ningún controlador conectado"
            more: "Conéctalo por USB y vuelve a abrir esta ventana."
        }
        Hint {
            objectName: "midiMapStep"
            visible: root.mm && root.mm.learning
            width: parent.width; color: Theme.ink
            icon: "inst"
            text: !root.mm ? "" : root.mm.touched ? "Ahora mueve tu perilla o pulsa tu pad" : "Mueve un control del programa"
            more: !root.mm ? "" : root.mm.touched ? root.mm.name(root.mm.touched)
                 : "Un volumen, un paneo, una perilla de efecto o una orden (reproducir, grabar…)."
        }
        Text {
            visible: root.mm && !!root.mm.touched
            width: parent.width; elide: Text.ElideRight
            text: visible ? root.mm.name(root.mm.touched) : ""
            color: Theme.knobValue; font.family: Theme.font; font.pixelSize: 14; font.weight: 700
        }
        ListView {
            objectName: "midiMapList"
            width: parent.width; height: Math.min(contentHeight, 260); clip: true
            model: root.mm ? root.mm.map : []
            boundsBehavior: Flickable.StopAtBounds
            B.ScrollBar.vertical: B.ScrollBar {}
            delegate: Item {
                id: row
                required property var modelData
                required property int index
                width: ListView.view.width; height: 30
                Text { id: cc; anchors.verticalCenter: parent.verticalCenter; width: 92; elide: Text.ElideRight
                       text: "Control " + row.modelData.cc + (row.modelData.ch > 1 ? " · " + row.modelData.ch : "")
                       color: Theme.inkDim; font.family: Theme.font; font.pixelSize: 12 }
                Text { anchors.verticalCenter: parent.verticalCenter; x: cc.width + 4; width: parent.width - x - 40; elide: Text.ElideRight
                       text: root.mm.name(row.modelData.to); color: Theme.ink; font.family: Theme.font; font.pixelSize: 13; font.weight: 600 }
                NeoButton { anchors.right: parent.right; anchors.rightMargin: 10; anchors.verticalCenter: parent.verticalCenter; padX: 5; padY: 2; shadow: 0
                            tip: "Olvidar este control"; onClicked: root.mm.remove(row.index); Icon { name: "quitar" } }
            }
        }
    }
}
