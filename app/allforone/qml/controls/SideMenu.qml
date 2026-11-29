import QtQuick
import "../theme"
import "../state/fxlibrary.js" as FL

// Navegador › Añadir (instrumentos: cada uno crea su pista) y Efectos (se agregan a la cadena de la
// pista elegida). Vive en la zona Navegador de la ventana (Main.qml), que pone sus propias pestañas.
Rectangle {
    id: root
    property var studio
    property int tab: 1                       // 1 instrumentos · 2 efectos
    property bool showTabs: true
    property string filter: ""
    readonly property var fxBody: studio.fxBody
    color: Theme.sidebar
    clip: true
    Rectangle { x: parent.width - 3; width: 3; height: parent.height; color: Theme.line; z: 3 }

    // pestañas
    Row {
        id: tabs
        x: 10; y: root.showTabs ? 10 : 0; spacing: 4
        visible: root.showTabs; height: root.showTabs ? 30 : 0
        Repeater {
            model: ["", "INSTRUMENTOS", "EFECTOS"]
            Rectangle {
                required property var modelData
                required property int index
                readonly property bool on: root.tab === index
                visible: index > 0
                width: (root.width - 20 - 3 - 4) / 2; height: 30
                color: on ? Theme.pressedBg : Theme.button
                border.width: Theme.buttonBorder; border.color: Theme.line
                Text { anchors.centerIn: parent; text: parent.modelData; color: parent.on ? Theme.pressedInk : Theme.ink
                       font.family: Theme.font; font.pixelSize: 10; font.weight: 700; font.letterSpacing: 0.4 }
                MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: root.tab = parent.index }
            }
        }
    }

    Flickable {
        id: flick
        x: 10; y: tabs.y + tabs.height + 10
        width: root.width - 20 - 3; height: root.height - y - 10
        contentHeight: content.height
        clip: true
        boundsBehavior: Flickable.StopAtBounds
        Column {
            id: content
            width: flick.width
            spacing: 6

            // ---------------- instrumentos ----------------
            Section { visible: root.tab === 1; text: "INSTRUMENTOS DEL MOTOR" }
            Repeater {
                model: root.tab === 1 ? root.studio.seq.insts : []
                Entry {
                    required property var modelData
                    required property int index
                    title: modelData[0]; sub: modelData[1] + " · nueva pista de instrumento"; color2: Theme.pc.inst
                    onClicked: root.studio.addInstrument(index)
                }
            }
            Section { visible: root.tab === 1; text: "BATERÍA" }
            Entry { visible: root.tab === 1; title: "Drum pad R-16"; sub: "8 pads tocables + secuenciador de 16 pasos"; color2: Theme.pc.drums
                    onClicked: root.studio.addMore("drums") }
            Section { visible: root.tab === 1; text: "VOZ Y AUDIO" }
            Entry { visible: root.tab === 1; title: "Grabar voz"; sub: "Pista de grabación (Cinta RX-2)"; color2: Theme.pc.cinta
                    onClicked: root.studio.addMore("cinta") }
            Entry { visible: root.tab === 1; title: "Importar audio…"; sub: "WAV, AIFF, FLAC, OGG, MP3"; color2: Theme.pc.audios
                    onClicked: root.studio.addMore("audios") }
            Entry { visible: root.tab === 1; title: "Capas con IA"; sub: "Instrumentos sobre tu canción"; color2: Theme.pc.ia
                    onClicked: root.studio.newTrack("layer") }
            Entry { visible: root.tab === 1; title: "Canción con IA"; sub: "Base o canción entera"; color2: Theme.pc.ia
                    onClicked: root.studio.newTrack("gen") }
            Entry { visible: root.tab === 1; title: "Notas con IA"; sub: "MIDI editable"; color2: Theme.pc.ia
                    onClicked: root.studio.newTrack("interp") }
            Entry { visible: root.tab === 1; title: "Por piezas"; sub: "Familias con variantes"; color2: Theme.pc.ia
                    onClicked: root.studio.newTrack("lab") }
            Section { visible: root.tab === 1; text: "PLUGINS VST3 (INSTRUMENTOS)" }
            Repeater {
                model: root.tab === 1 ? root.studio.plugins.filter(function (p) { return p.instrument }) : []
                Entry {
                    required property var modelData
                    title: modelData.name; sub: modelData.vendor + " · VST3"; color2: Theme.pc.inst
                    onClicked: root.studio.addPluginInstrument(modelData)
                }
            }
            PluginScan { visible: root.tab === 1 }
            Section { visible: root.tab === 1; text: "SINTES AFO (POR CONSTRUIR)" }
            Repeater {
                model: root.tab === 1 ? FL.FAMILIES[0].folders : []
                Text {
                    required property var modelData
                    width: content.width; wrapMode: Text.Wrap
                    text: modelData.name + ": " + modelData.items.map(function (i) { return i[1] }).join(", ")
                    color: Theme.ink; opacity: 0.55; font.family: Theme.font; font.pixelSize: 11; font.weight: 500
                }
            }

            // ---------------- efectos ----------------
            Rectangle {
                visible: root.tab === 2
                width: content.width; height: tgt.implicitHeight + 12
                color: Theme.lcdBg
                Text {
                    id: tgt; x: 8; y: 6; width: parent.width - 16; wrapMode: Text.Wrap
                    text: "Se agrega a: " + (root.fxBody ? root.fxBody.targetName : "—") + "  (elige el canal en Mezcla)"
                    color: Theme.accent; font.family: Theme.font; font.pixelSize: 12; font.weight: 700
                }
            }
            Rectangle {
                visible: root.tab === 2
                width: content.width; height: 30; color: Theme.input; border.width: Theme.buttonBorder; border.color: Theme.line
                TextInput {
                    id: search
                    x: 8; width: parent.width - 16; anchors.verticalCenter: parent.verticalCenter
                    color: Theme.ink; selectByMouse: true; clip: true
                    font.family: Theme.font; font.pixelSize: 13
                    onTextChanged: root.filter = text.toLowerCase()
                }
                Text { visible: !search.text; x: 8; anchors.verticalCenter: parent.verticalCenter; text: "Buscar efecto…"
                       color: Theme.ink; opacity: 0.45; font.family: Theme.font; font.pixelSize: 13 }
            }
            Repeater {
                model: root.tab === 2 ? FL.FAMILIES.slice(1) : []
                Column {
                    id: fam
                    required property var modelData
                    width: content.width; spacing: 4
                    Section { text: fam.modelData.name.toUpperCase() }
                    Repeater {
                        model: fam.modelData.folders
                        Column {
                            id: fold
                            required property var modelData
                            readonly property var items: modelData.items.filter(function (i) {
                                return !root.filter || (i[0] + " " + i[1]).toLowerCase().indexOf(root.filter) >= 0 })
                            visible: items.length > 0
                            width: content.width; spacing: 3
                            Text { text: fold.modelData.name; color: Theme.ink; opacity: 0.75; topPadding: 2
                                   font.family: Theme.font; font.pixelSize: 11; font.weight: 700 }
                            Repeater {
                                model: fold.items.filter(function (i) { return root.fxBody && root.fxBody.built[i[0]] })
                                Entry {
                                    required property var modelData
                                    readonly property var fx: root.fxBody.built[modelData[0]]
                                    compact: true
                                    title: modelData[1]; sub: modelData[0] + " · " + (fx.summary || "")
                                    color2: Theme.pc.fx
                                    onClicked: root.studio.addEffect(fx.key)
                                }
                            }
                            Text {           // lo que aún no existe: una línea, sin botones
                                readonly property var todo: fold.items.filter(function (i) { return !(root.fxBody && root.fxBody.built[i[0]]) })
                                visible: todo.length > 0
                                width: content.width; wrapMode: Text.Wrap
                                text: "Por construir: " + todo.map(function (i) { return i[1] }).join(", ")
                                color: Theme.ink; opacity: 0.5; font.family: Theme.font; font.pixelSize: 10; font.weight: 500
                            }
                        }
                    }
                }
            }
            Section { visible: root.tab === 2; text: "PLUGINS VST3 (EFECTOS)" }
            Repeater {
                model: root.tab === 2 ? root.studio.plugins.filter(function (p) {
                    return !p.instrument && (!root.filter || p.name.toLowerCase().indexOf(root.filter) >= 0) }) : []
                Entry {
                    required property var modelData
                    compact: true
                    title: modelData.name; sub: modelData.vendor + " · VST3"; color2: Theme.pc.fx
                    onClicked: root.studio.addPluginEffect(modelData)
                }
            }
            PluginScan { visible: root.tab === 2 }
        }
    }

    component Section: Text {
        width: content.width; topPadding: 8
        color: Theme.ink; font.family: Theme.font; font.pixelSize: 11; font.weight: 700; font.letterSpacing: 0.8
        Rectangle { y: parent.height + 2; width: parent.width; height: 2; color: Theme.line }
        bottomPadding: 4
    }
    component Entry: Item {
        id: en
        property string title
        property string sub
        property color color2: Theme.accent
        property bool compact: false
        signal clicked()
        width: content.width; height: compact ? 38 : 44
        opacity: enabled ? 1 : 0.5
        Rectangle { x: 2; y: 2; width: parent.width - 2; height: parent.height - 2; color: Theme.shadowColor; visible: Theme.buttonShadow > 0 && (en.enabled) }
        Rectangle {
            width: parent.width - 2; height: parent.height - 2
            color: em.containsMouse && en.enabled ? Theme.pn2 : Theme.button
            border.width: Theme.buttonBorder; border.color: Theme.line
            Rectangle { x: 2; y: 2; width: 6; height: parent.height - 4; color: en.color2 }
            Column {
                x: 14; anchors.verticalCenter: parent.verticalCenter; width: parent.width - 40
                Text { width: parent.width; elide: Text.ElideRight; text: en.title; color: Theme.ink
                       font.family: Theme.font; font.pixelSize: en.compact ? 12 : 13; font.weight: 700 }
                Text { width: parent.width; elide: Text.ElideRight; text: en.sub; color: Theme.ink; opacity: 0.65
                       font.family: Theme.font; font.pixelSize: 10; font.weight: 500; visible: text.length > 0 }
            }
            Text { visible: en.enabled; x: parent.width - 22; anchors.verticalCenter: parent.verticalCenter; text: "+"
                   color: Theme.ink; font.family: Theme.font; font.pixelSize: 18; font.weight: 700 }
        }
        MouseArea { id: em; anchors.fill: parent; hoverEnabled: true; enabled: en.enabled
                    cursorShape: Qt.PointingHandCursor; onClicked: en.clicked() }
    }
    component SmallBtn: Rectangle {
        id: sb
        property string glyph
        property string tip
        property bool accent: false
        signal clicked()
        width: 24; height: 24
        color: sbm.containsMouse ? Theme.accent : sb.accent ? Theme.pc.mezcla : Theme.button
        border.width: Theme.buttonBorder; border.color: Theme.line
        Text { anchors.centerIn: parent; text: sb.glyph; color: sb.accent ? Theme.inkOnAccent : Theme.ink
               font.family: "Segoe UI Symbol"; font.pixelSize: 14; font.weight: 700 }
        MouseArea { id: sbm; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: sb.clicked() }
        ToolTipLite { text: sb.tip; show: sbm.containsMouse }
    }
    component PluginScan: Column {
        width: content.width; spacing: 4
        Text {
            width: parent.width; wrapMode: Text.Wrap
            text: root.studio.pluginStatus
            color: Theme.ink; opacity: 0.7; font.family: Theme.font; font.pixelSize: 11; font.weight: 500
        }
        NeoButton {
            text: root.studio.pluginScanning ? "Buscando…" : "Buscar plugins VST3"
            fontSize: 12; padX: 8; padY: 3
            tip: "Busca .vst3 en las carpetas estándar de Windows (Common Files\\VST3) y en las que agregues"
            onClicked: root.studio.scanPlugins()
        }
    }
}
