import QtQuick
import QtQuick.Controls.Basic as B
import "../theme"
import "../controls"

// Pista nueva (F5, FLUJO_PROFESIONAL §3; H2), un solo diálogo como en Logic. Dos filas de fichas con icono y color:
// tocar o grabar (Audio · Instrumento · Batería · Voz) e IA (Capas · Canción · Notas · Por piezas). Lo generado
// entra como pista y lo regenerado como toma nueva de esa pista. Se abre desde el menú Pista, «+ Pista» del
// Arreglo y el Navegador › Añadir.
B.Popup {
    id: root
    property var studio
    property string page: ""                   // "" (elegir) | layer | gen | interp | lab
    readonly property var seq: studio ? studio.seq : null
    readonly property var regen: seq && seq.genUid ? seq.trackOf(seq.genUid) : null
    readonly property var kinds: [              // id, nombre, ayuda, color, icono
        ["audio", "Audio", "Importa WAV, AIFF, FLAC, OGG o MP3", "audios", "audio"],
        ["inst", "Instrumento", "Notas con el sintetizador o un VST3", "inst", "inst"],
        ["drum", "Batería", "Pads y patrón de 16 pasos", "drums", "drum"],
        ["voz", "Voz", "Grabar voz (Cinta)", "cinta", "voz"],
        ["layer", "Capas", "Instrumentos en audio que la IA toca encima de tu canción, a su tempo y en su tono", "ia", "capas"],
        ["gen", "Canción", "Una canción o base entera con IA (ACE-Step, en tu equipo)", "ia", "cancion"],
        ["interp", "Notas", "La IA escribe notas (MIDI-LLM): pistas de instrumento editables", "ia", "notas"],
        ["lab", "Por piezas", "Base por familias con variantes; cada una es una pista y sus variantes, tomas", "ia", "piezas"]]
    function openFor(p) {
        page = p || ""
        if (page === "interp") seq.iaMode = "midi"
        if (page === "gen") seq.iaMode = "song"
        if (page === "lab" && studio.lab) { studio.lab.refresh(); studio.lab.listSessions() }
        if (page !== "gen" && page !== "layer") seq.genUid = ""
        if (page === "layer") seq.aiRefresh()
        open()
    }
    function pick(k) {
        if (k === "audio") { close(); studio.runAction("track.newAudio") }
        else if (k === "inst") { close(); studio.runAction("track.newInst") }
        else if (k === "drum") { close(); studio.runAction("track.newDrum") }
        else if (k === "voz") { close(); studio.runAction("track.newVoice") }
        else openFor(k)
    }
    onClosed: if (seq && !seq.generating) seq.genUid = ""

    modal: false
    focus: true
    readonly property real maxH: (parent ? parent.height : 800) - 130
    width: Math.min(page === "lab" ? 1220 : 660, (parent ? parent.width : 900) - 40)
    height: page === "" ? implicitHeight : page === "lab" ? (studio && studio.lab && studio.lab.state ? maxH : Math.min(maxH, 560)) : Math.min(maxH, col.implicitHeight + fl.contentHeight + 44)
    x: ((parent ? parent.width : 900) - width) / 2
    y: 84                                      // bajo la cabecera: no tapa el transporte
    padding: 14
    closePolicy: B.Popup.CloseOnEscape | B.Popup.CloseOnPressOutside
    background: Rectangle { color: Theme.s2; border.width: 1; border.color: Theme.line; radius: Theme.radius }

    contentItem: Item {
        implicitHeight: col.implicitHeight
        Column {
            id: col
            width: parent.width
            spacing: 10
            Row {
                width: parent.width; spacing: 8
                Text { text: root.regen ? "Regenerar · " + root.regen.name : "Pista nueva"; color: Theme.ink
                       font.family: Theme.font; font.pixelSize: 16; font.weight: 800; anchors.verticalCenter: parent.verticalCenter }
                Item { width: 1; height: 1 }
            }
            Repeater {
                model: [root.kinds.slice(0, 4), root.kinds.slice(4)]
                Row {
                    id: grp
                    required property var modelData
                    required property int index
                    width: col.width; spacing: 6
                    Item {
                        width: 30; height: 54
                        Icon { anchors.centerIn: parent; size: 22; name: grp.index ? "chispa" : "mas"; color: grp.index ? Theme.ai : Theme.inkDim }
                        HoverHandler { id: gh }
                        ToolTipLite { text: grp.index ? "Con IA, en tu equipo y sin internet" : "Tocar, programar o grabar"; show: gh.hovered }
                    }
                    Repeater {
                        model: grp.modelData
                        NeoButton {
                            id: kb
                            required property var modelData
                            objectName: "newTrack_" + modelData[0]
                            readonly property bool on: root.page === modelData[0]
                            readonly property color cc: Theme.pcOf(modelData[3])
                            text: modelData[1]; fontSize: 13; padX: 8; padY: 5; shadow: 0
                            width: Math.max(implicitWidth, Math.min(150, (col.width - 30 - 4 * 6) / 4)); height: 44
                            color: on ? cc : Theme.button; textColor: on ? Theme.inkOnColor : Theme.ink; pressedState: on
                            tip: modelData[2]
                            onClicked: root.pick(modelData[0])
                            Icon { name: kb.modelData[4]; size: 22; color: kb.on ? Theme.inkOnColor : Theme.ink }
                            Rectangle { parent: kb; x: 0; y: 0; width: 5; height: kb.height; radius: Theme.radius; color: kb.cc; visible: !kb.on }
                        }
                    }
                }
            }
        }
        Flickable {
            id: fl
            visible: root.page === "interp" || root.page === "gen" || root.page === "layer"
            interactive: false                 // REV-01: rueda y barra; arrastrar el fondo no mueve la vista
            PanWheel {}
            B.ScrollBar.vertical: ViewBar {}
            anchors { top: col.bottom; topMargin: 10; left: parent.left; right: parent.right; bottom: parent.bottom }
            clip: true
            contentHeight: root.page === "layer" ? layerBody.height : iaBody.height
            boundsBehavior: Flickable.StopAtBounds
            IaBody { id: iaBody; objectName: "newTrackIa"; visible: root.page !== "layer"; width: fl.width - 14; seq: root.seq; showModes: false }
            LayerBody { id: layerBody; objectName: "newTrackLayer"; visible: root.page === "layer"; width: fl.width - 14; studio: root.studio }
        }
        LabView {
            id: labView
            objectName: "labView"
            visible: root.page === "lab" && root.opened
            studio: root.studio
            anchors { top: col.bottom; topMargin: 10; left: parent.left; right: parent.right; bottom: parent.bottom }
        }
    }
}
