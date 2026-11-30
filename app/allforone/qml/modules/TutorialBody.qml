import QtQuick
import QtQuick.Controls.Basic as B
import "../theme"
import "../controls"

// Navegador › Tutorial: «Tu primera canción», paso a paso sobre el proyecto de verdad (state/Tutorial.qml), y
// el tutorial de todo: módulos, instrumentos y efectos por capítulos (state/Lessons.qml), con tu lista de escucha.
// Solo se despliega un paso a la vez: el siguiente por hacer o el que elijas.
Column {
    id: root
    property var studio
    property var tut
    property string picked: ""
    property var les
    readonly property bool song: !les || les.chapter === ""
    readonly property string open: picked || (song ? tut.next : nextLesson)
    readonly property string nextLesson: {
        var c = les ? les.current : null
        if (c) for (var i = 0; i < c.lessons.length; i++) if (!les.verdicts[c.lessons[i].id]) return c.lessons[i].id
        return ""
    }
    width: parent ? parent.width : 246
    spacing: 6
    onVisibleChanged: if (visible) { tut.load(); if (les) les.load(); Qt.callLater(reveal) }
    onOpenChanged: Qt.callLater(reveal)
    // el paso abierto, siempre entero a la vista
    function reveal() {
        var list = song ? cards : lessons
        for (var i = 0; i < list.count; i++) {
            var it = list.itemAt(i)
            if (!it || !it.on) continue
            for (var p = root.parent; p; p = p.parent) if (p.contentY !== undefined) {
                var y = it.mapToItem(p.contentItem, 0, 0).y
                p.contentY = Math.max(0, Math.min(p.contentHeight - p.height, y - 36))
                return
            }
        }
    }

    Select {                                     // capítulo
        objectName: "tutChapter"
        width: parent.width; fontWeight: 700
        tip: "Capítulo del tutorial"
        options: [["", "Tu primera canción"]].concat((root.les ? root.les.chapters : []).map(function (c) {
            return [c.id, c.title + " · " + root.les.heardIn(c) + "/" + c.lessons.length] }))
        current: root.les ? root.les.chapter : ""
        onPicked: function (v) { root.les.stopTry(false); root.picked = ""; root.les.chapter = v }
    }
    Text { objectName: "tutCount"; width: parent.width; wrapMode: Text.Wrap; color: Theme.ink; font.family: Theme.font; font.pixelSize: 12; font.weight: 700
           text: !root.song ? root.les.heard + " / " + root.les.total + " respondidas"
               : root.tut.next ? root.tut.count + " / " + root.tut.steps.length : "¡Canción terminada!" }

    Repeater {
        id: cards
        model: root.song ? root.tut.steps : []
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
            ToolTipLite { text: card.modelData.more; show: cm.containsMouse }
            Reach { height: 28; anchors.bottom: undefined; name: card.modelData.title; hint: card.modelData.text; on: card.on; onAct: root.picked = card.on ? "" : card.modelData.id }
            MouseArea { id: cm; hoverEnabled: true; width: parent.width; height: 32; cursorShape: Qt.PointingHandCursor
                        onClicked: root.picked = card.on ? "" : card.modelData.id }
            Column {
                id: inner
                x: 8; y: card.on ? 8 : 5; width: parent.width - 16; spacing: 6
                Row {
                    width: parent.width; spacing: 6
                    Icon { name: card.ok ? "hecho" : card.modelData.icon; size: 16; color: Theme.ink; weight: card.ok ? 2.8 : 1.9 }
                    Text { width: parent.width - 22; elide: Text.ElideRight
                           text: (card.index + 1) + ". " + card.modelData.title
                           color: Theme.ink; font.family: Theme.font; font.pixelSize: 13; font.weight: card.on ? 700 : 600 }
                }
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
                    text: card.modelData.id === "voz" || card.modelData.id === "capas" ? (root.tut.sq.generating ? root.tut.sq.aiMsg : "")
                        : card.modelData.id === "mezcla" && root.tut.mx.busy ? root.tut.mx.status
                        : card.modelData.id === "master" && root.tut.mx.mastering ? root.tut.mx.status : ""
                    color: Theme.ink; font.family: Theme.font; font.pixelSize: 12; font.weight: 600
                }
            }
        }
    }
    Repeater {                                   // lecciones del capítulo
        id: lessons
        model: root.song || !root.les.current ? [] : root.les.current.lessons
        Rectangle {
            id: lc
            required property var modelData
            required property int index
            readonly property bool on: root.open === modelData.id
            readonly property var verdict: root.les.verdicts[modelData.id] || null
            readonly property bool sounding: !!root.les.trying && root.les.trying.id === modelData.id
            objectName: "les_" + modelData.id
            width: root.width; height: on ? lin.height + 16 : 28
            clip: true
            color: on ? Theme.s2 : "transparent"; radius: Theme.radius
            border.width: 1; border.color: on ? Theme.focus : Theme.line
            ToolTipLite { text: lc.modelData.more; show: lm.containsMouse }
            Reach { height: 28; anchors.bottom: undefined; name: lc.modelData.title; hint: lc.modelData.text; on: lc.on; onAct: root.picked = lc.on ? "" : lc.modelData.id }
            MouseArea { id: lm; hoverEnabled: true; width: parent.width; height: 32; cursorShape: Qt.PointingHandCursor
                        onClicked: root.picked = lc.on ? "" : lc.modelData.id }
            Column {
                id: lin
                x: 8; y: lc.on ? 8 : 5; width: parent.width - 16; spacing: 6
                Row {
                    width: parent.width; spacing: 6
                    Icon { name: lc.verdict ? (lc.verdict.ok ? "hecho" : "aviso") : lc.modelData.icon; size: 16
                           color: lc.verdict && !lc.verdict.ok ? Theme.rec : Theme.ink; weight: lc.verdict ? 2.8 : 1.9 }
                    Text { width: parent.width - 22; elide: Text.ElideRight; text: lc.modelData.title
                           color: Theme.ink; font.family: Theme.font; font.pixelSize: 13; font.weight: lc.on ? 700 : 600 }
                }
                Text { visible: lc.on; width: parent.width; wrapMode: Text.Wrap; text: lc.modelData.text
                       color: Theme.ink; font.family: Theme.font; font.pixelSize: 12; lineHeight: 1.15 }
                Row {                            // lo que se tiene que oír
                    visible: lc.on; width: parent.width; spacing: 6
                    Icon { name: "altavoz"; size: 16; color: Theme.inkDim }
                    Text { width: parent.width - 22; wrapMode: Text.Wrap; text: lc.modelData.hear
                           color: Theme.inkDim; font.family: Theme.font; font.pixelSize: 12; lineHeight: 1.15 }
                }
                Flow {
                    visible: lc.on; width: parent.width; spacing: 6
                    NeoButton {
                        objectName: "lesTry_" + lc.modelData.id
                        visible: lc.modelData.kind !== "flow"
                        text: lc.sounding ? "Parar y quitar" : "Escuchar"; fontSize: 12; padX: 8; padY: 4; shadow: 0
                        color: Theme.accent; textColor: Theme.inkOnAccent
                        enabled: root.studio.engineOk && !root.tut.busy; opacity: enabled ? 1 : 0.55
                        tip: lc.sounding ? "Tu proyecto vuelve a como estaba" : "Suena en bucle sobre la canción"
                        onClicked: lc.sounding ? root.les.stopTry(false) : root.les.tryIt(lc.modelData)
                    }
                    NeoButton {
                        objectName: "lesAb_" + lc.modelData.id
                        visible: lc.sounding && root.les.trying.fx >= 0
                        text: root.les.trying && root.les.trying.on ? "Con efecto" : "Sin efecto"; fontSize: 12; padX: 8; padY: 4; shadow: 0
                        tip: "Cambia sin parar: con y sin él"
                        onClicked: root.les.toggle()
                    }
                    NeoButton {
                        visible: lc.sounding
                        text: "Dejarlo"; fontSize: 12; padX: 8; padY: 4; shadow: 0
                        tip: "Se queda en tu proyecto"
                        onClicked: root.les.stopTry(true)
                    }
                    NeoButton {
                        objectName: "lesShow_" + lc.modelData.id
                        visible: !lc.sounding
                        text: "Muéstrame"; fontSize: 12; padX: 8; padY: 4; shadow: 0
                        tip: "Lleva al sitio donde se hace y lo señala"
                        onClicked: root.les.showIt(lc.modelData)
                    }
                }
                Row {                            // tu respuesta: lista de escucha
                    visible: lc.on; spacing: 6
                    NeoButton {
                        objectName: "lesOk_" + lc.modelData.id
                        text: "Bien"; fontSize: 12; padX: 8; padY: 4; shadow: 0
                        pressedState: !!lc.verdict && lc.verdict.ok
                        tip: "Pasa como se describe"
                        onClicked: if (root.les.judge(lc.modelData.id, lc.verdict && lc.verdict.ok ? -1 : 1, note.text)) root.picked = ""
                    }
                    NeoButton {
                        objectName: "lesBad_" + lc.modelData.id
                        text: "Algo falla"; fontSize: 12; padX: 8; padY: 4; shadow: 0
                        pressedState: !!lc.verdict && !lc.verdict.ok
                        tip: "Queda en la lista de escucha, con tu nota"
                        onClicked: root.les.judge(lc.modelData.id, lc.verdict && !lc.verdict.ok ? -1 : 0, note.text)
                    }
                }
                B.TextField {
                    id: note
                    objectName: "lesNote_" + lc.modelData.id
                    visible: lc.on
                    width: parent.width; padding: 6
                    text: lc.verdict ? lc.verdict.note : ""
                    placeholderText: "Nota (opcional)"; placeholderTextColor: Theme.inkDim
                    color: Theme.ink; font.family: Theme.font; font.pixelSize: 12
                    background: Rectangle { color: Theme.input; border.width: 1; border.color: note.activeFocus ? Theme.focus : Theme.line; radius: Theme.radius }
                    onEditingFinished: if (lc.verdict && text !== lc.verdict.note) root.les.judge(lc.modelData.id, lc.verdict.ok ? 1 : 0, text)
                }
            }
        }
    }
    Rectangle { width: parent.width; height: 1; color: Theme.line }
    NeoButton {
        objectName: "lesReport"
        visible: !root.song
        text: "Guardar lista de escucha…"; fontSize: 12; padX: 8; padY: 4; shadow: 0
        tip: "Un texto con lo que suena bien, lo que falla y lo que falta. No sale de tu equipo"
        onClicked: root.les.report()
    }
    NeoButton {
        objectName: "tutExample"
        visible: root.tut.example.length > 0
        text: "Canción terminada"; fontSize: 12; padX: 8; padY: 4; shadow: 0
        confirm: root.studio.dirty && root.studio.tracks.length ? "¿Cerrar sin guardar?" : ""
        tip: "Abre una copia del ejemplo con sus pistas, su voz, su mezcla y su master"
        onClicked: root.tut.openExample()
    }
}
