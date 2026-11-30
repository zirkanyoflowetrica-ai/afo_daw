import QtQuick
import "../theme"
import "../controls"

// Medios de las pistas del proyecto, no otra sesión ni otra lista de mezcla.
Column {
    id: root
    property var mixer
    property var studio
    width: parent ? parent.width : 300
    spacing: 12
    readonly property var media: studio ? studio.tracks.filter(function(t) {
        return t.type === "audio" || t.type === "voz"
    }) : []
    Flow {
        width: parent.width; spacing: 8
        NeoButton { text: "Importar audio…"; fontSize: 12; tip: "Añade archivos al proyecto desde Archivo > Importar audio"
                    onClicked: root.studio.importAudio() }
        NeoButton { text: "Referencia…"; fontSize: 12; tip: "Elige la canción de referencia de la mezcla"
                    onClicked: root.mixer.pickReference() }
    }
    Text {
        width: parent.width; wrapMode: Text.Wrap; color: Theme.inkDim; font.family: Theme.font; font.pixelSize: 12
        text: root.media.length ? "MEDIOS DEL PROYECTO · " + root.media.length : "Importa un audio o genera una pista. Aparecerá aquí y en el Arreglo."
    }
    Text {
        visible: !!root.mixer.reference; width: parent.width; wrapMode: Text.Wrap
        text: root.mixer.reference ? "Referencia: " + root.mixer.reference.name : ""
        color: Theme.ink; font.family: Theme.font; font.pixelSize: 12
    }
    Repeater {
        model: root.media
        Rectangle {
            id: card
            required property var modelData
            readonly property bool selected: root.studio.selTrackObj && root.studio.selTrackObj.uid === modelData.uid
            width: root.width; height: 58; radius: Theme.radius
            color: selected ? Theme.s3 : Theme.s2
            border.color: selected ? Theme.focus : Theme.line
            Column {
                x: 12; y: 8; width: parent.width - 24; spacing: 4
                Text { width: parent.width; elide: Text.ElideRight; text: card.modelData.name
                       color: Theme.ink; font.family: Theme.font; font.pixelSize: 13; font.bold: true }
                Text { width: parent.width; elide: Text.ElideRight
                       text: (card.modelData.takes && card.modelData.takes.length ? card.modelData.takes.length + " tomas · " : "") + "Seleccionar pista y efectos"
                       color: Theme.inkDim; font.family: Theme.font; font.pixelSize: 11 }
            }
            MouseArea {
                anchors.fill: parent; cursorShape: Qt.PointingHandCursor
                onClicked: {
                    root.studio.selected = root.studio.tracks.findIndex(function(t) { return t.uid === card.modelData.uid })
                    root.studio.rackTrack = card.modelData.id
                    root.studio.goTo("pista")
                }
            }
        }
    }
}
