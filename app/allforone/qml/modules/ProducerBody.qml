import QtQuick
import "../theme"
import "../controls"

// PRO-01: lo que el productor ha entendido del pedido, antes de generar. Instrumentos de la base, qué se hace con
// ella (pistas, arreglo, melodías) y las melodías por sección, editables. Debajo, por dónde va.
Column {
    id: root
    property var seq
    readonly property var c: seq.draftIa
    readonly property var r: seq.recipe
    readonly property var pr: seq.producer
    readonly property bool busy: seq.producing
    readonly property bool active: c.split !== false || c.melodies !== false
    readonly property string asked: (c.prompt || "") + "|" + c.style
    spacing: 8
    Component.onCompleted: seq.readRecipe()
    onAskedChanged: wait.restart()
    Timer { id: wait; interval: 350; onTriggered: root.seq.readRecipe() }

    function next(list, v) { return list[(list.indexOf(v) + 1) % list.length] }
    function treat(id) { for (var i = 0; i < seq.treats.length; i++) if (seq.treats[i][0] === id) return seq.treats[i]; return seq.treats[0] }

    // ---------------- lo entendido ----------------
    Flow {
        visible: !!root.r
        width: root.width; spacing: 5
        Repeater {
            model: !root.r ? [] : (root.r.style && root.r.style !== "Libre" ? [["cancion", root.r.style, "Estilo"]] : [])
                   .concat(root.r.bpm ? [["metro", root.r.bpm + " BPM", "Tempo"]] : [])
                   .concat(root.r.key ? [["tono", root.r.key + (root.r.scale.indexOf("Menor") === 0 ? "m" : ""), "Tono"]] : [])
                   .concat(root.r.seconds ? [["tiempo", Math.floor(root.r.seconds / 60) + ":" + ("0" + Math.round(root.r.seconds % 60)).slice(-2), "Duración"]] : [])
            Tag { required property var modelData; icon: modelData[0]; label: modelData[1]; tip: modelData[2]; cc: Theme.line }
        }
        Repeater {
            model: root.r ? root.r.base : []
            Tag { required property var modelData; objectName: "base_" + modelData; label: modelData; icon: root.seq.layerKind(root.r.parts[modelData] || "")[1]
                  cc: Theme.pcOf(root.seq.layerKind(root.r.parts[modelData] || "")[2]); tip: "En la base" }
        }
    }
    // ---------------- qué hace con ella ----------------
    Row {
        spacing: 6
        Repeater {
            model: [["split", "capas", "Pistas", "Divide la base en pistas: bombo, caja, platos, bajo, piano…"],
                    ["arrange", "plan", "Arreglo", "Quita bombo, caja o bajo donde la sección respira"],
                    ["melodies", "notas", "Melodías", "Añade melodías generadas en sus secciones"]]
            NeoButton {
                id: tg
                required property var modelData
                readonly property bool can: modelData[0] !== "arrange" || root.c.split !== false
                readonly property bool on: can && root.c[modelData[0]] !== false
                objectName: "pro_" + modelData[0]
                text: modelData[2]; padX: 10; padY: 5; shadow: 0; tip: modelData[3]
                enabled: !root.busy && can; opacity: enabled ? 1 : 0.55
                color: on ? Theme.pressedBg : Theme.button; textColor: on ? Theme.pressedInk : Theme.ink; pressedState: on
                onClicked: root.seq.setCfg("ia", modelData[0], root.c[modelData[0]] === false)
                Icon { name: tg.modelData[1]; size: 18; color: tg.on ? Theme.pressedInk : Theme.ink }
            }
        }
    }
    // ---------------- melodías por sección ----------------
    Flow {
        visible: root.c.melodies !== false && !!root.r
        width: root.width; spacing: 6
        Repeater {
            model: root.r ? root.r.layers : []
            Rectangle {
                id: mel
                required property var modelData
                required property int index
                readonly property var k: root.seq.layerKind(modelData.part)
                objectName: "melody_" + index
                width: mr.width + 8; height: 30; radius: 15; color: Theme.s3; border.width: 1; border.color: Theme.line
                Row {
                    id: mr
                    x: 4; spacing: 4; anchors.verticalCenter: parent.verticalCenter
                    Rectangle { width: 24; height: 24; radius: 12; color: Theme.pcOf(mel.k[2])
                                Icon { anchors.centerIn: parent; size: 16; name: mel.k[1]; color: Theme.inkOnColor } }
                    Text { text: mel.modelData.label; color: Theme.ink; anchors.verticalCenter: parent.verticalCenter; font.family: Theme.font; font.pixelSize: 12; font.weight: 700 }
                    Mini { objectName: "melSec_" + mel.index; text: mel.modelData.section; tip: "Sección · pulsa para cambiarla"
                           onClicked: root.seq.editRecipe(mel.index, { section: root.next(root.seq.sectionNames, mel.modelData.section) }) }
                    Mini { objectName: "melMov_" + mel.index; tip: "Movimiento: " + (root.seq.motions.filter(function (x) { return x[0] === mel.modelData.motion })[0] || ["", "", "—"])[2]
                           onClicked: root.seq.editRecipe(mel.index, { motion: root.next(root.seq.motions.map(function (x) { return x[0] }), mel.modelData.motion) })
                           Icon { name: mel.modelData.motion; size: 15 } }
                    Mini { objectName: "melTreat_" + mel.index; tip: "Sample: " + root.treat(mel.modelData.treat)[1] + " · " + root.treat(mel.modelData.treat)[2]
                           onClicked: root.seq.editRecipe(mel.index, { treat: root.next(root.seq.treats.map(function (x) { return x[0] }), mel.modelData.treat) })
                           Icon { name: root.treat(mel.modelData.treat)[3]; size: 15 } }
                    Mini { objectName: "melDel_" + mel.index; tip: "Quitar " + mel.modelData.label; onClicked: root.seq.editRecipe(mel.index, null); Icon { name: "quitar"; size: 14 } }
                }
            }
        }
        Select {
            objectName: "melodyAdd"
            visible: !!root.r && root.r.layers.length < 8
            width: 150; padY: 4; fontSize: 12
            options: [["", "+ Melodía"]].concat(root.r ? Object.keys(root.r.parts) : [])
            current: ""; tip: "Añadir otro instrumento"
            onPicked: function (v) { if (v) root.seq.addRecipe(v); currentIndex = 0 }
        }
    }
    // ---------------- por dónde va ----------------
    Row {
        visible: !!root.pr
        width: root.width; spacing: 4
        Repeater {
            model: root.seq.producerSteps
            Rectangle {
                id: st
                required property var modelData
                required property int index
                readonly property string cur: root.pr ? (root.pr.failed || root.pr.step) : ""
                readonly property int at: cur === "done" ? 9 : root.seq.producerSteps.map(function (x) { return x[0] }).indexOf(cur)
                readonly property bool done: index < at
                readonly property bool now: index === at && root.busy
                readonly property bool bad: index === at && !root.busy
                objectName: "proStep_" + modelData[0]
                width: (root.width - 16) / 5; height: 34; radius: Theme.radius
                color: done ? Theme.ai : Theme.s3; border.width: now || bad ? 2 : 1; border.color: bad ? Theme.meterPeak : now ? Theme.ai : Theme.line
                Row {
                    anchors.centerIn: parent; spacing: 4
                    Icon { name: st.modelData[1]; size: 18; color: st.done ? Theme.inkOnColor : Theme.ink }
                    Icon { visible: st.done || st.bad; name: st.bad ? "quitar" : "hecho"; size: 14; weight: 2.6; color: st.done ? Theme.inkOnColor : Theme.ink }
                }
                HoverHandler { id: sh }
                ToolTipLite { text: st.modelData[2] + (st.bad && root.pr.text ? ": " + root.pr.text : ""); show: sh.hovered }
            }
        }
    }

    component Tag: Rectangle {
        id: tag
        property string icon: ""
        property string label: ""
        property string tip: ""
        property color cc: Theme.line
        width: tr.width + 16; height: 26; radius: 13; color: Theme.s3; border.width: 2; border.color: cc
        Row {
            id: tr
            anchors.centerIn: parent; spacing: 4
            Icon { name: tag.icon; size: 16; anchors.verticalCenter: parent.verticalCenter }
            Text { text: tag.label; color: Theme.ink; anchors.verticalCenter: parent.verticalCenter; font.family: Theme.font; font.pixelSize: 12; font.weight: 600 }
        }
        HoverHandler { id: th }
        ToolTipLite { text: tag.tip; show: th.hovered }
    }
    component Mini: NeoButton { fontSize: 12; padX: 5; padY: 2; shadow: 0; height: 24; anchors.verticalCenter: parent ? parent.verticalCenter : undefined; enabled: !root.busy }
}
