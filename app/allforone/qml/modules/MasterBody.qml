import QtQuick
import "../theme"
import "../controls"

// Los masters: cada uno con su rack (automático por destino o hecho a mano). Clic: suena ese; otro clic: sin
// master. Exportar saca el WAV del que suena, o uno por master.
Column {
    id: root
    property var studio
    property var mixer
    readonly property var vs: mixer.versions
    readonly property var cur: mixer.versionSel >= 0 ? vs[mixer.versionSel] : null
    width: parent ? parent.width : 400
    spacing: 8

    function f(v) { return v === null || v === undefined || v <= -99 ? "—" : (+v).toFixed(1) }

    Text { text: "MASTERS (" + root.vs.length + ")"; color: Theme.ink
           font.family: Theme.font; font.pixelSize: 12; font.weight: 700; font.letterSpacing: 0.5 }

    DashedBox {
        visible: root.vs.length === 0; width: root.width; height: visible ? implicitHeight : 0
        text: "Sin masters: «Masterizar» crea el primero"
    }

    Repeater {
        model: root.vs
        Rectangle {
            id: row
            required property var modelData
            required property int index
            readonly property bool on: root.mixer.versionSel === index
            width: root.width; height: 50
            color: on ? Theme.accent : Theme.button
            border.width: Theme.buttonBorder; border.color: Theme.line
            MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor
                        onClicked: root.mixer.selectMaster(row.index) }
            Rectangle {                            // piloto
                x: 10; anchors.verticalCenter: parent.verticalCenter
                width: 12; height: 12; radius: 6; border.width: Theme.buttonBorder; border.color: Theme.line
                color: row.on ? Theme.rec : Theme.ledOff
            }
            Column {
                x: 32; anchors.verticalCenter: parent.verticalCenter
                width: parent.width - 32 - tag.width - del.width - 30
                Text { id: nm; width: parent.width; elide: Text.ElideRight; text: row.modelData.name; visible: !ed.visible
                       color: Theme.ink; font.family: Theme.font; font.pixelSize: 13; font.weight: 700
                       MouseArea { anchors.fill: parent; onClicked: root.mixer.selectMaster(row.index)
                                   onDoubleClicked: { ed.text = row.modelData.name; ed.visible = true; ed.forceActiveFocus(); ed.selectAll() } } }
                TextInput { id: ed; visible: false; width: parent.width; selectByMouse: true; color: Theme.ink
                            font.family: Theme.font; font.pixelSize: 13; font.weight: 700
                            onAccepted: { visible = false; if (text.trim().length) root.mixer.renameVersion(row.index, text.trim()) }
                            onActiveFocusChanged: if (!activeFocus && visible) accepted() }
                Text { width: parent.width; elide: Text.ElideRight
                       text: root.f(row.modelData.lufs) + " LUFS · pico " + root.f(row.modelData.peak) + " dB · " + row.modelData.chain.length + " efecto(s) · " + row.modelData.at
                       color: Theme.ink; opacity: 0.75; font.family: Theme.font; font.pixelSize: 11; font.weight: 500; ElideTip {} }
            }
            Rectangle {
                id: tag
                anchors.right: del.left; anchors.rightMargin: 8; anchors.verticalCenter: parent.verticalCenter
                width: tagText.implicitWidth + 12; height: 20
                color: row.modelData.kind === "auto" ? Theme.ai : Theme.trackColor(7); border.width: Theme.buttonBorder; border.color: Theme.line
                Text { id: tagText; anchors.centerIn: parent; text: row.modelData.kind === "auto" ? "AUTO" : "MANUAL"; color: Theme.inkOnColor
                       font.family: Theme.font; font.pixelSize: 11; font.weight: 700 }
            }
            NeoButton { id: del; anchors.right: parent.right; anchors.rightMargin: 8; anchors.verticalCenter: parent.verticalCenter
                        text: "✕"; fontSize: 11; padX: 6; padY: 1; shadow: 2; tip: "Borrar este master"; confirm: "¿Borrar?"
                        onClicked: root.mixer.removeVersion(row.index) }
        }
    }

    NeoButton {
        width: root.width; text: root.cur ? "EXPORTAR «" + root.cur.name + "»" : "EXPORTAR (master tal como está)"
        fontSize: 14; fontWeight: 700; padY: 9; shadow: 4; color: Theme.accent; textColor: Theme.inkOnAccent
        tip: "WAV de toda la sesión con el master que suena"
        onClicked: root.mixer.versionSel >= 0 ? root.mixer.exportVersion(root.mixer.versionSel) : root.studio.exportMix()
    }
    NeoButton {
        objectName: "exportMasters"
        visible: root.vs.length > 1; height: visible ? implicitHeight : 0
        width: root.width; text: "Exportar los " + root.vs.length + " masters"
        tip: "Un WAV por master en la carpeta que elijas"
        onClicked: root.mixer.exportAll()
    }
}
