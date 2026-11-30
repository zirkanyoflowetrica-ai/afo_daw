import QtQuick
import QtQuick.Controls.Basic as B
import "../theme"
import "../controls"

// Archivos que faltan al abrir un proyecto: se buscan en una carpeta (y sus subcarpetas) por nombre y tamaño.
// Abrir sin ellos no pierde nada: las pistas vuelven cuando aparezca su audio.
B.Popup {
    id: root
    property var studio
    readonly property var files: studio ? studio.project.missingFiles : []

    modal: true
    focus: true
    width: 460
    x: ((parent ? parent.width : 800) - width) / 2
    y: 110
    padding: 14
    closePolicy: B.Popup.CloseOnEscape
    background: Rectangle { color: Theme.s2; border.width: 1; border.color: Theme.line; radius: Theme.radius }

    contentItem: Column {
        spacing: 10
        Text {
            width: parent.width; elide: Text.ElideRight
            text: root.files.length === 1 ? "Falta 1 archivo" : "Faltan " + root.files.length + " archivos"
            color: Theme.ink; font.family: Theme.font; font.pixelSize: 15; font.weight: 800
        }
        ListView {
            objectName: "missingList"
            width: parent.width; height: Math.min(contentHeight, 240); clip: true
            model: root.files
            boundsBehavior: Flickable.StopAtBounds
            B.ScrollBar.vertical: B.ScrollBar {}
            delegate: Item {
                required property var modelData
                width: ListView.view.width; height: 24
                Text { anchors.verticalCenter: parent.verticalCenter; width: parent.width - 12; elide: Text.ElideMiddle; text: parent.modelData.name
                       color: Theme.inkDim; font.family: Theme.font; font.pixelSize: 13 }
                HoverHandler { id: mh }
                ToolTipLite { text: "Estaba en " + parent.modelData.path; show: mh.hovered }
            }
        }
        Row {
            spacing: 6
            NeoButton { objectName: "missingFind"; text: "Buscar en una carpeta…"; color: Theme.accent; textColor: Theme.inkOnAccent
                        tip: "Mira en la carpeta y en todas las que tiene dentro"
                        onClicked: root.studio.project.find("") }
            NeoButton { objectName: "missingSkip"; text: "Seguir sin ellos"
                        tip: "Sus pistas no se pierden: se guardan y vuelven cuando aparezca el audio"
                        onClicked: root.close() }
        }
    }
}
