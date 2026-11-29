import QtQuick
import "../theme"
import "../controls"

// Navegador › Tutorial: «Tu primera canción», paso a paso sobre el proyecto de verdad (state/Tutorial.qml).
// Solo se despliega un paso a la vez: el siguiente por hacer o el que elijas.
Column {
    id: root
    property var studio
    property var tut
    property string picked: ""
    readonly property string open: picked || tut.next
    width: parent ? parent.width : 246
    spacing: 6
    onVisibleChanged: if (visible) { tut.load(); Qt.callLater(reveal) }
    onOpenChanged: Qt.callLater(reveal)
    // el paso abierto, siempre entero a la vista
    function reveal() {
        for (var i = 0; i < cards.count; i++) {
            var it = cards.itemAt(i)
            if (!it || !it.on) continue
            for (var p = root.parent; p; p = p.parent) if (p.contentY !== undefined) {
                var y = it.mapToItem(p.contentItem, 0, 0).y
                p.contentY = Math.max(0, Math.min(p.contentHeight - p.height, y - 36))
                return
            }
        }
    }

    Text { width: parent.width; wrapMode: Text.Wrap; text: "Tu primera canción"; color: Theme.ink
           font.family: Theme.font; font.pixelSize: 16; font.weight: 800 }
    Text { visible: root.tut.count === 0; width: parent.width; wrapMode: Text.Wrap; color: Theme.ink; font.family: Theme.font; font.pixelSize: 12
           text: "De cero a una canción con voz, mezclada y masterizada. Hazlo tú («Muéstrame» señala dónde) o deja que el programa dé el paso." }
    Text { objectName: "tutCount"; width: parent.width; wrapMode: Text.Wrap; color: Theme.ink; font.family: Theme.font; font.pixelSize: 12; font.weight: 700
           text: root.tut.next ? root.tut.count + " de " + root.tut.steps.length + " pasos hechos" : "¡Canción terminada! Los " + root.tut.steps.length + " pasos hechos" }

    Repeater {
        id: cards
        model: root.tut.steps
        Rectangle {
            id: card
            required property var modelData
            required property int index
            readonly property bool on: root.open === modelData.id
            readonly property bool ok: !!root.tut.done[modelData.id]
            objectName: "tutStep_" + modelData.id
            width: root.width; height: on ? inner.height + 16 : 28       // solo el abierto ocupa sitio
            clip: true
            color: on ? Theme.s2 : "transparent"; radius: Theme.radius
            border.width: 1; border.color: on ? Theme.focus : Theme.line
            MouseArea { width: parent.width; height: 32; cursorShape: Qt.PointingHandCursor
                        onClicked: root.picked = card.on ? "" : card.modelData.id }
            Column {
                id: inner
                x: 8; y: card.on ? 8 : 5; width: parent.width - 16; spacing: 6
                Text { width: parent.width; elide: Text.ElideRight
                       text: (card.ok ? "✓ " : (card.index + 1) + ". ") + card.modelData.title
                       color: Theme.ink; font.family: Theme.font; font.pixelSize: 13; font.weight: card.on ? 700 : 600 }
                Text { visible: card.on; width: parent.width; wrapMode: Text.Wrap; text: card.modelData.text
                       color: Theme.ink; font.family: Theme.font; font.pixelSize: 12; lineHeight: 1.15 }
                Flow {
                    visible: card.on; width: parent.width; spacing: 6
                    NeoButton {
                        objectName: "tutDo_" + card.modelData.id
                        text: root.tut.busy ? "Trabajando…" : card.modelData.doText; fontSize: 12; padX: 8; padY: 4; shadow: 0
                        color: Theme.accent; textColor: Theme.inkOnAccent
                        enabled: !root.tut.busy && root.studio.engineOk; opacity: enabled ? 1 : 0.55
                        confirm: card.modelData.confirm && root.studio.tracks.length ? card.modelData.confirm : ""
                        tip: "Hazlo por mí: da este paso con las mismas funciones que los botones"
                        onClicked: { root.tut.doStep(card.modelData.id); root.picked = "" }
                    }
                    NeoButton {
                        objectName: "tutShow_" + card.modelData.id
                        text: "Muéstrame"; fontSize: 12; padX: 8; padY: 4; shadow: 0
                        tip: "Lleva al sitio donde se hace y lo señala"
                        onClicked: root.tut.showStep(card.modelData.id)
                    }
                }
                Text {
                    visible: card.on && text.length > 0
                    width: parent.width; wrapMode: Text.Wrap
                    text: card.modelData.id === "voz" ? root.tut.sq.aiMsg
                        : card.modelData.id === "mezcla" && root.tut.mx.busy ? root.tut.mx.status
                        : card.modelData.id === "master" && root.tut.mx.mastering ? root.tut.mx.status : ""
                    color: Theme.ink; font.family: Theme.font; font.pixelSize: 12; font.weight: 600
                }
            }
        }
    }
    Rectangle { width: parent.width; height: 1; color: Theme.line }
    Text { width: parent.width; wrapMode: Text.Wrap; color: Theme.ink; font.family: Theme.font; font.pixelSize: 12
           text: root.tut.example ? "La misma canción, ya terminada, para ver cómo queda (se abre como copia):"
                                  : "La canción terminada no viene en esta instalación: hazla con los pasos de arriba." }
    NeoButton {
        objectName: "tutExample"
        visible: root.tut.example.length > 0
        text: "Abrir la canción terminada"; fontSize: 12; padX: 8; padY: 4; shadow: 0
        confirm: root.studio.dirty && root.studio.tracks.length ? "¿Cerrar sin guardar?" : ""
        tip: "Abre el ejemplo con sus pistas, su voz, su mezcla y su master"
        onClicked: root.tut.openExample()
    }
}
