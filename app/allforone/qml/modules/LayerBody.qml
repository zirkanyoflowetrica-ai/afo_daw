import QtQuick
import "../theme"
import "../controls"

// Pista nueva › Capas con IA (H2): instrumentos en audio que la IA toca encima de lo que ya suena, al tempo y en
// el tono del proyecto. Se elige qué (icono y color de su familia), dónde (toda la canción, el bucle o una sección)
// y cómo se mueve; «Plan» propone una capa por sección. Se hacen una tras otra y cada una escucha las anteriores.
Column {
    id: root
    property var studio
    readonly property var seq: studio ? studio.seq : null
    readonly property var d: seq ? seq.draftLayer : ({})
    readonly property var ai: seq ? seq.ai : ({})
    readonly property bool ready: !!ai.engineOk && !!ai.partsReady
    readonly property bool sung: d.part === "Voz cantada"
    readonly property bool empty: !(studio && studio.tracks || []).length
    readonly property bool regen: !!seq && !!seq.genUid && !!seq.trackOf(seq.genUid)
    readonly property bool needLyrics: sung && !(d.lyrics || "").trim().length
    spacing: 12

    // ---------------- pídelo con palabras (PRO-01) ----------------
    Row {
        id: askRow
        visible: !root.regen && root.ready
        width: parent.width; spacing: 8
        Box { id: ask; objectName: "layerAsk"; width: parent.width - askBtn.width - 8; lines: 1
              placeholder: "flauta en el coro que crece, guitarra cortada en la intro"
              tip: "Cada instrumento que nombres es una capa; di su sección y cómo se mueve" }
        NeoButton {
            id: askBtn
            objectName: "layerAskGo"
            text: "Pedir"; padX: 12; padY: 7
            enabled: ask.text.trim().length > 0 && !root.empty && !(root.seq.generating && !root.seq.layersBusy); opacity: enabled ? 1 : 0.55
            tip: root.empty ? "Añade antes alguna pista: la IA toca sobre lo que ya suena" : "Genera esas capas en sus secciones"
            onClicked: if (root.seq.askLayers(ask.text)) ask.text = ""
            Icon { name: "chispa"; size: 18 }
        }
    }
    // ---------------- qué ----------------
    Grid {
        id: tiles
        width: parent.width; spacing: 6
        columns: Math.max(4, Math.floor(width / 100))
        Repeater {
            model: root.seq ? root.seq.layerKinds : []
            Rectangle {
                id: tile
                required property var modelData
                readonly property bool on: root.d.part === modelData[0]
                readonly property color cc: Theme.pcOf(modelData[2])
                objectName: "layer_" + modelData[0]
                width: (tiles.width - (tiles.columns - 1) * tiles.spacing) / tiles.columns; height: 64; radius: Theme.radius
                color: on ? cc : tm.containsMouse ? Theme.pn2 : Theme.s3
                border.width: on ? 2 : 1; border.color: on ? Theme.focus : Theme.line
                Rectangle { visible: !tile.on; width: parent.width; height: 4; radius: Theme.radius; color: tile.cc }
                Column {
                    anchors.centerIn: parent; spacing: 4
                    Icon { anchors.horizontalCenter: parent.horizontalCenter; size: 26; name: tile.modelData[1]; color: tile.on ? Theme.inkOnColor : Theme.ink }
                    Text { anchors.horizontalCenter: parent.horizontalCenter; text: tile.modelData[0].replace(" / teclados", ""); color: tile.on ? Theme.inkOnColor : Theme.ink
                           font.family: Theme.font; font.pixelSize: 12; font.weight: 600 }
                }
                Reach { name: tile.modelData[0]; on: tile.on; role: Accessible.RadioButton; onAct: root.seq.setLayer("part", tile.modelData[0]) }
                MouseArea { id: tm; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: root.seq.setLayer("part", tile.modelData[0]) }
            }
        }
    }
    // ---------------- la letra, si canta ----------------
    Box {
        objectName: "partLyrics"
        visible: root.sung; width: parent.width; lines: 5
        text: root.d.lyrics || ""
        placeholder: "[verse]\nTu letra aquí…"
        tip: "[verse] estrofa · [chorus] estribillo. La IA puede comerse palabras: escucha el resultado"
        onEdited: function (v) { root.seq.setLayer("lyrics", v) }
    }
    // ---------------- dónde ----------------
    Row {
        width: parent.width; spacing: 8
        Icon { id: whereIc; name: "tiempo"; color: Theme.inkDim; anchors.verticalCenter: parent.verticalCenter
               HoverHandler { id: h1 }
               ToolTipLite { text: "Dónde suena la capa"; show: h1.hovered } }
        Flow {
            width: parent.width - whereIc.width - 8; spacing: 6
            Repeater {
                model: root.regen && root.d.range ? [["fijo", root.d.spanName || "Su tramo", "seccion", root.d.range]] : root.seq ? (root.studio.markers, root.studio.loop, root.seq.layerSpans()) : []
                Chip {
                    required property var modelData
                    objectName: "span_" + modelData[0]
                    icon: modelData[2]; label: modelData[1]
                    on: root.d.range ? true : root.d.span === modelData[0]
                    tip: modelData[3] ? modelData[1] + ": " + root.clock(modelData[3][0]) + " – " + root.clock(modelData[3][1]) : "Toda la canción"
                    onClicked: if (!root.regen) root.seq.setLayer("span", modelData[0])
                }
            }
        }
    }
    // ---------------- cómo se mueve ----------------
    Row {
        visible: !root.regen
        width: parent.width; spacing: 8
        Icon { id: movIc; name: "sinte"; color: Theme.inkDim; anchors.verticalCenter: parent.verticalCenter
               HoverHandler { id: h2 }
               ToolTipLite { text: "Movimiento: automatización que se ve y se edita en el Arreglo"; show: h2.hovered } }
        Flow {
            width: parent.width - movIc.width - 8; spacing: 6
            Repeater {
                model: root.seq ? root.seq.motions : []
                Chip {
                    required property var modelData
                    objectName: "motion_" + modelData[0]
                    icon: modelData[0]; label: modelData[1]; tip: modelData[2]
                    on: (root.d.motion || "fijo") === modelData[0]
                    onClicked: root.seq.setLayer("motion", modelData[0])
                }
            }
        }
    }
    // ---------------- estilo y descripción ----------------
    Row {
        width: parent.width; spacing: 8
        Select { id: sty; objectName: "layerStyle"; width: 150; options: root.ai.styles && root.ai.styles.length ? root.ai.styles : ["Libre"]
                 current: root.d.style || "Libre"; tip: "Estilo"
                 onPicked: function (v) { root.seq.setLayer("style", v) } }
        Box {
            objectName: "layerPrompt"
            width: parent.width - sty.width - 8; lines: 1
            text: root.d.prompt || ""
            placeholder: "Cómo suena (en inglés): warm, muted…"
            tip: "Opcional. Con pocas palabras basta"
            onEdited: function (v) { root.seq.setLayer("prompt", v) }
        }
    }
    // ---------------- órdenes ----------------
    Row {
        width: parent.width; spacing: 8
        NeoButton {
            objectName: "partGen"
            visible: root.ready
            text: root.regen ? "Regenerar" : root.seq && root.seq.layersBusy ? "Añadir" : "Generar"
            color: Theme.pcOf("ia"); textColor: Theme.inkOnColor; padX: 14; padY: 7
            enabled: !root.empty && !root.needLyrics && !(root.regen && root.seq.generating) && !(root.seq.generating && !root.seq.layersBusy)
            opacity: enabled ? 1 : 0.55
            tip: root.needLyrics ? "Escribe antes la letra" : root.empty ? "Añade antes alguna pista: la IA toca sobre lo que ya suena"
                 : root.regen ? "Otra versión, como toma nueva" : "La IA escucha la canción y toca encima (en tu equipo)"
            onClicked: if (root.regen) root.seq.regenLayer(); else root.seq.addLayers([root.d])
            Icon { name: "chispa"; size: 18; color: Theme.inkOnColor }
        }
        NeoButton {
            objectName: "layerPlan"
            visible: root.ready && !root.regen
            text: "Plan"; padX: 12; padY: 7
            enabled: !root.empty && !(root.seq.generating && !root.seq.layersBusy); opacity: enabled ? 1 : 0.55
            tip: "Una capa con movimiento por sección: " + (root.seq ? root.seq.layerPlan().map(function (x) { return x.part }).join(", ") : "")
            onClicked: root.seq.addLayers(root.seq.layerPlan())
            Icon { name: "plan"; size: 18 }
        }
        NeoButton {
            visible: !!root.ai.engineOk && !root.ai.partsReady
            enabled: !root.seq.downloading; opacity: enabled ? 1 : 0.5
            text: "2,5 GB"; padX: 12; padY: 7
            tip: "Descargar el sintetizador base de ACE-Step (hace falta para las capas)"
            onClicked: root.seq.download("partes")
            Icon { name: "bajar"; size: 18 }
        }
        NeoButton {
            visible: !!root.seq && root.seq.generating
            padX: 8; padY: 7; tip: "Cancelar lo que falta"
            onClicked: { root.seq.layerQueue = []; root.seq.cancelGenerate() }
            Icon { name: "quitar"; size: 18 }
        }
        Text { visible: !root.ai.engineOk; text: "Falta el motor de IA"; color: Theme.ink; anchors.verticalCenter: parent.verticalCenter
               font.family: Theme.font; font.pixelSize: 13; font.weight: 600 }
    }
    // ---------------- cola ----------------
    Column {
        visible: !!root.seq && (root.seq.layersBusy || root.seq.generating || root.seq.layerLog.length > 0)
        width: parent.width; spacing: 6
        Rectangle {
            visible: !!root.seq && root.seq.generating
            width: parent.width; height: 8; radius: Theme.radius; color: Theme.lcdBg
            Rectangle { height: parent.height; radius: Theme.radius; color: Theme.ai
                        width: parent.width * Math.min(1, root.seq ? root.seq.aiProgress : 0) }
        }
        Flow {
            width: parent.width; spacing: 6
            Repeater {
                model: !root.seq ? [] : root.seq.layerLog.map(function (x) { return [x.part, x.span, x.state, x.text, x.label] })
                       .concat(root.seq.layerNow ? [[root.seq.layerNow.part, root.seq.layerNow.spanName, "now", root.seq.aiMsg, root.seq.layerNow.label]] : [])
                       .concat(root.seq.layerQueue.map(function (x) { return [x.part, x.spanName, "wait", "En espera", x.label] }))
                Rectangle {
                    id: job
                    required property var modelData
                    readonly property string st: modelData[2]
                    objectName: "layerJob"
                    width: jr.width + 14; height: 28; radius: 14; color: Theme.s3
                    border.width: st === "now" ? 2 : 1; border.color: st === "now" ? Theme.ai : st === "bad" ? Theme.meterPeak : Theme.line
                    opacity: st === "wait" ? 0.75 : 1
                    Row {
                        id: jr
                        anchors.centerIn: parent; spacing: 5
                        Rectangle { width: 22; height: 22; radius: 11; color: Theme.pcOf(root.seq.layerKind(job.modelData[0])[2]); anchors.verticalCenter: parent.verticalCenter
                                    Icon { anchors.centerIn: parent; size: 15; name: root.seq.layerKind(job.modelData[0])[1]; color: Theme.inkOnColor } }
                        Text { text: (job.modelData[4] || job.modelData[0].replace(" / teclados", "")) + (job.modelData[1] ? " · " + job.modelData[1] : ""); color: Theme.ink; anchors.verticalCenter: parent.verticalCenter
                               font.family: Theme.font; font.pixelSize: 12; font.weight: 600 }
                        Icon { visible: job.st !== "wait" && job.st !== "now"; size: 14; weight: 2.6; anchors.verticalCenter: parent.verticalCenter
                               name: job.st === "ok" ? "hecho" : job.st === "warn" ? "aviso" : "quitar"
                               color: Theme.ink }
                    }
                    HoverHandler { id: jh }
                    ToolTipLite { text: job.modelData[3]; show: jh.hovered }
                }
            }
        }
    }

    function clock(s) { return Math.floor(s / 60) + ":" + ("0" + Math.floor(s % 60)).slice(-2) }

    component Chip: NeoButton {
        id: chip
        property string icon: ""
        property string label: ""
        property bool on: false
        text: label; fontSize: 12; padX: 8; padY: 3; shadow: 0
        color: on ? Theme.pressedBg : Theme.button; textColor: on ? Theme.pressedInk : Theme.ink; pressedState: on
        Icon { name: chip.icon; size: 16; color: chip.on ? Theme.pressedInk : Theme.ink }
    }
    component Box: Rectangle {
        id: bx
        property alias text: te.text
        property string placeholder: ""
        property string tip: ""
        property int lines: 1
        signal edited(string v)
        height: lines * 19 + 14
        color: Theme.input; border.width: Theme.border; border.color: te.activeFocus ? Theme.focus : Theme.line; radius: Theme.radius
        TextEdit {
            id: te
            x: 8; y: 7; width: parent.width - 16; height: parent.height - 14
            wrapMode: TextEdit.Wrap; selectByMouse: true; clip: true
            color: Theme.ink; font.family: Theme.font; font.pixelSize: 14
            onTextChanged: if (activeFocus) bx.edited(text)
            Text { visible: !te.text.length; text: bx.placeholder; color: Theme.inkDim; font: te.font; width: te.width; elide: Text.ElideRight }
        }
        HoverHandler { id: bh }
        ToolTipLite { text: bx.tip; show: bh.hovered && bx.tip.length > 0 && !te.activeFocus }
    }
}
