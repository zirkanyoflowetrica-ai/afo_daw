import QtQuick
import QtQuick.Controls.Basic as B
import "../theme"
import "../controls"
import "../state/fxgraph.js" as FG
import "../state/fxlayout.js" as FX

// Cadena de dispositivos del panel de detalle (DISENO_DAW §2): los efectos de la pista elegida en fila,
// en orden de señal, todos con el mismo marco: encendido, nombre (arrastrar para reordenar, doble clic
// para plegar), ◀ ▶, A/B, ≡ y ✕; dentro, preset, pantalla y perillas. «+» al final abre la biblioteca.
// La lógica (motor, presets, A/B) es del rack: `rk` (FxBody).
Rectangle {
    id: chainBox
    objectName: "deviceChain"
    property var rk                            // el rack (FxBody): cadena, catálogo y acciones
    property real dropX: -1                    // dónde caerá el dispositivo que se arrastra
    property int dragId: -1
    property int cardsMade: 0                  // autoprueba (REV-02): tarjetas creadas; al reproducir no debe crecer
    // Posición final de un dispositivo soltado en x (coordenadas de la fila): los demás cuyo centro queda a la izquierda
    function dropIndex(id, x) {
        var n = 0
        for (var i = 0; i < devRow.children.length; i++) {
            var c = devRow.children[i]
            if (c.modelData === undefined || !c.modelData || c.modelData.id === id) continue
            if (c.x + c.width / 2 < x) n++
        }
        return n
    }
    function dropAt(id, x) {
        var from = -1
        for (var i = 0; i < rk.chain.length; i++) if (rk.chain[i].id === id) from = i
        var to = dropIndex(id, x)
        if (from >= 0 && to !== from) rk.move(id, to)
        return to
    }
    width: rk.width; height: Math.max(212, rk.cardNeed + 12, rk.fitH)
    color: Theme.chain; radius: Theme.radius
    border.width: 1; border.color: Theme.line
    Flickable {
        id: chainFlick
        x: 6; y: 6; width: parent.width - 12; height: parent.height - 12
        contentWidth: devRow.width; contentHeight: height
        clip: true; boundsBehavior: Flickable.StopAtBounds
        flickableDirection: Flickable.HorizontalFlick
        interactive: false                     // REV-01: la rueda sola recorre la cadena y la barra se arrastra
        PanWheel { sideways: true }
        B.ScrollBar.horizontal: ViewBar { objectName: "chainHBar" }
        // El dispositivo elegido (o el recién añadido) siempre entero a la vista
        function showPicked() {
            for (var i = 0; i < cardRep.count; i++) {
                var c = cardRep.itemAt(i)
                if (!c || !c.picked) continue
                if (c.x + c.width > contentX + width) contentX = Math.min(c.x, c.x + c.width - width)
                else if (c.x < contentX) contentX = c.x
                return
            }
        }
        Connections {
            target: chainBox.rk
            function onSelChanged() { showSoon.restart() }
            function onTargetChanged() { chainFlick.contentX = 0 }   // otra pista: su cadena desde el principio
        }
        Timer { id: showSoon; interval: 80; onTriggered: chainFlick.showPicked() }   // con las tarjetas ya colocadas
        Rectangle {                              // dónde caerá al soltar
            visible: chainBox.dragId >= 0 && chainBox.dropX >= 0; z: 3
            x: chainBox.dropX - 2; width: 4; height: devRow.height; radius: 2; color: Theme.accent
        }
        Row {
            id: devRow
            height: chainFlick.height; spacing: 6
            Repeater {
                id: cardRep
                // REV-02: con `model: rk.chain` cada valor que cambiaba (una perilla, la automatización al
                // reproducir) rehacía TODAS las tarjetas y el panel titilaba; así cada tarjeta vive mientras exista
                model: KeyedModel { id: chainModel; rows: rk.chain; key: "id" }
                Rectangle {
                    id: card
                    readonly property var help: [hbtn.title, hbtn.text]
                    required property string mkey
                    readonly property var modelData: chainModel.map[mkey] || ({ id: -1, key: "", values: [] })
                    required property int index
                    Component.onCompleted: chainBox.cardsMade++
                    readonly property var desc: rk.typeOf(modelData.key)
                    readonly property bool picked: modelData.id === rk.sel
                    readonly property var groups: desc ? FX.groups(desc) : []       // perillas por grupos, en el orden de la señal
                    readonly property var picks: desc ? desc.params.filter(function (p) { return p.choices.length > 0 }) : []
                    readonly property int cols: FX.columns(groups)
                    readonly property int knobsW: FX.width(groups)
                    readonly property bool isFolded: !!rk.folded[modelData.id]
                    readonly property bool labPart: rk.isLabPart(modelData.key)
                    readonly property bool isTune: modelData.key === "tune"   // Afinador: pantalla ancha y botón «IA»
                    readonly property int bodyW: isTune ? 320 : 154
                    readonly property var lab: modelData.lab || null   // FX Lab: start | A | split | B | end
                    width: isFolded ? 36 : labPart ? 150 : modelData.key === "vst3" ? 200 : bodyW + 16 + 16 + knobsW
                    readonly property int needH: isFolded ? 0 : devHead.height + 6 + Math.max(26 + 56 + (pickFlow.implicitHeight > 0 ? pickFlow.implicitHeight + 6 : 0), knobGrid.implicitHeight) + 10
                    onNeedHChanged: if (needH > rk.cardNeed) rk.cardNeed = needH
                    clip: true
                    height: devRow.height
                    color: Theme.device; radius: Theme.radius
                    border.width: picked ? 2 : 1; border.color: picked ? Theme.knobArc : Theme.deviceBorder
                    MouseArea { anchors.fill: parent; onClicked: rk.sel = card.modelData.id }
                    HoverHandler { id: cardHover }   // ◀ ▶ ≡ solo al pasar o con la tarjeta elegida: el nombre cabe
                    readonly property bool tools: cardHover.hovered || picked
                    Rectangle {                      // cabecera: activar · nombre · ◀ ▶ ≡ ✕
                        id: devHead
                        visible: !card.isFolded
                        x: 1; y: 1; width: parent.width - 2; height: 28
                        color: Theme.deviceHead; radius: Theme.radius
                        Rectangle {
                            x: 8; anchors.verticalCenter: parent.verticalCenter
                            width: 14; height: 14; radius: 7
                            color: card.modelData.enabled ? Theme.knobArc : Theme.knobTrack
                            border.width: 1; border.color: Theme.deviceBorder
                            Reach { name: rk.nameOf(card.modelData) + " activo"; role: Accessible.CheckBox; toggle: true; on: card.modelData.enabled
                                    onAct: rk.enable(card.modelData.id, !card.modelData.enabled) }
                            MouseArea { id: bypassMouse; hoverEnabled: true; anchors.fill: parent; anchors.margins: -5; cursorShape: Qt.PointingHandCursor
                                        onClicked: rk.enable(card.modelData.id, !card.modelData.enabled) }
                            ToolTipLite { text: card.modelData.enabled ? "Activo: clic para puentear" : "Puenteado: clic para activar"; show: bypassMouse.containsMouse }
                        }
                        Text {
                            id: devName
                            x: 30; width: parent.width - 30 - devBtns.width - 8; anchors.verticalCenter: parent.verticalCenter
                            elide: Text.ElideRight
                            text: rk.nameOf(card.modelData) + ((card.modelData.automated || []).length ? " ∿" : "")
                            color: Theme.deviceInk; font.strikeout: !card.modelData.enabled
                            font.family: Theme.font; font.pixelSize: 13; font.weight: 700
                            MouseArea {
                                id: foldMouse; hoverEnabled: true; anchors.fill: parent
                                cursorShape: chainBox.dragId === card.modelData.id ? Qt.ClosedHandCursor : Qt.OpenHandCursor
                                preventStealing: true
                                property real px: 0
                                onPressed: function (m) { px = m.x }
                                onPositionChanged: function (m) {
                                    if (!pressed) return
                                    if (chainBox.dragId < 0 && Math.abs(m.x - px) > 8) chainBox.dragId = card.modelData.id
                                    if (chainBox.dragId === card.modelData.id) chainBox.dropX = mapToItem(devRow, m.x, m.y).x
                                }
                                onReleased: function (m) {
                                    if (chainBox.dragId === card.modelData.id) chainBox.dropAt(card.modelData.id, mapToItem(devRow, m.x, m.y).x)
                                    chainBox.dragId = -1; chainBox.dropX = -1
                                }
                                onCanceled: { chainBox.dragId = -1; chainBox.dropX = -1 }
                                onClicked: rk.sel = card.modelData.id
                                onDoubleClicked: rk.toggleFold(card.modelData.id)
                            }
                            ToolTipLite { text: "Arrastra para cambiar el orden · doble clic: plegar"; show: foldMouse.containsMouse && chainBox.dragId < 0 }
                        }
                        Row {
                            id: devBtns
                            anchors.right: parent.right; anchors.rightMargin: 4; anchors.verticalCenter: parent.verticalCenter
                            spacing: 0
                            AiMark {                 // F6: lo puso la IA (mezcla automática o Master automático)
                                visible: !!card.modelData.auto
                                anchors.verticalCenter: parent.verticalCenter
                                tip: "Lo puso la IA (mezcla automática o Master automático); puedes cambiarlo"
                            }
                            HelpButton {
                                id: hbtn
                                objectName: "fxHelp"
                                anchors.verticalCenter: parent.verticalCenter
                                readonly property var d: rk.typeOf(card.modelData.key)
                                title: rk.nameOf(card.modelData)
                                text: d && d.summary ? d.summary
                                      : card.modelData.key === "vst3" ? "Plugin VST3 externo: se ajusta en su propia ventana (≡ o doble clic)."
                                      : ""
                                visible: text.length > 0
                            }
                            DevBtn { glyph: "◀"; tip: "Mover antes"; visible: card.tools && card.index > 0; onClicked: rk.move(card.modelData.id, card.index - 1) }
                            DevBtn { glyph: "▶"; tip: "Mover después"; visible: card.tools && card.index < rk.chain.length - 1; onClicked: rk.move(card.modelData.id, card.index + 1) }
                            DevBtn {
                                readonly property var st: rk.ab[card.modelData.id]
                                visible: card.tools && card.modelData.key !== "vst3" && !card.labPart; width: 30
                                glyph: st ? st.side : "A/B"; on: !!st && st.side === "B"
                                tip: st ? "Escuchas " + st.side + ". Pulsa para pasar a " + (st.side === "A" ? "B" : "A") + " (los ajustes de cada uno se guardan aparte)"
                                        : "Comparar A/B: guarda los ajustes actuales como A; lo que cambies después es B"
                                onClicked: rk.abToggle(card.modelData)
                            }
                            DevBtn { glyph: "≡"; tip: "Detalle: medidores, presets propios y automatización"; visible: card.tools; onClicked: rk.sel = card.modelData.id }
                            DevBtn { glyph: "✕"
                                     tip: card.labPart || card.modelData.key === "fxlab" ? "Quitar el FX Lab (sus tres piezas; los efectos de sus ramas se quedan, en serie)" : "Quitar de la cadena"
                                     onClicked: rk.remove(card.modelData.id) }
                        }
                    }
                    Column {                         // plegado: activador y nombre en vertical
                        visible: card.isFolded
                        anchors.fill: parent; anchors.topMargin: 8; spacing: 10
                        Rectangle {
                            anchors.horizontalCenter: parent.horizontalCenter
                            width: 14; height: 14; radius: 7
                            color: card.modelData.enabled ? Theme.knobArc : Theme.knobTrack
                            border.width: 1; border.color: Theme.deviceBorder
                            MouseArea { anchors.fill: parent; anchors.margins: -5; cursorShape: Qt.PointingHandCursor
                                        onClicked: rk.enable(card.modelData.id, !card.modelData.enabled) }
                        }
                        Item {
                            width: parent.width; height: parent.height - 40
                            Text {
                                anchors.centerIn: parent; rotation: -90
                                width: parent.height; horizontalAlignment: Text.AlignHCenter; elide: Text.ElideRight
                                text: rk.nameOf(card.modelData)
                                color: Theme.deviceInk; font.family: Theme.font; font.pixelSize: 13; font.weight: 700
                            }
                            MouseArea { anchors.fill: parent; onDoubleClicked: rk.toggleFold(card.modelData.id)
                                        onClicked: rk.sel = card.modelData.id }
                        }
                    }
                    Column {
                        id: cardBody
                        visible: !card.isFolded
                        x: 8; y: devHead.height + 6; width: card.cols ? card.bodyW : parent.width - 16; spacing: 6
                        opacity: card.modelData.enabled ? 1 : 0.55
                        Rectangle {                  // FX Lab: a qué rama pertenece este efecto
                            visible: !!card.lab && (card.lab.role === "A" || card.lab.role === "B")
                            width: parent.width; height: visible ? 20 : 0; radius: 2
                            color: Theme.chip; border.width: 1; border.color: Theme.line
                            Text { anchors.centerIn: parent; text: card.lab ? "FX LAB · RAMA " + card.lab.role : ""
                                   color: Theme.chipInk; font.family: Theme.font; font.pixelSize: 11; font.weight: 700 }
                        }
                        Hint {
                            visible: card.labPart; width: parent.width; color: Theme.deviceInk
                            icon: card.lab && card.lab.linked ? "info" : "aviso"
                            text: !card.lab ? "Sin FX Lab delante" : !card.lab.linked ? "Sin enlazar" : card.modelData.key === "fxlab_b" ? "A ▸ | ▸ B" : "A + B + seco"
                            more: !card.lab ? "No hace nada: ponla después de un FX Lab o quítala." : !card.lab.linked ? "Revisa el orden: FX Lab → A → Rama B → B → Fin." : card.modelData.key === "fxlab_b" ? "Antes: rama A. Después: rama B. Las dos reciben la misma señal." : "Aquí se mezclan la rama A, la B y el seco, con los ajustes del FX Lab."
                        }
                        Column {                     // plugin VST3: su propia ventana
                            visible: card.modelData.key === "vst3"
                            width: parent.width; spacing: 8
                            NeoButton { text: "Abrir plugin"; width: parent.width; fontSize: 12; padY: 6
                                        tip: "VST3 externo: abre su ventana (controles y presets). Su estado se guarda con el proyecto"
                                        onClicked: { var r = rk.studio.call("fxPluginEditor", card.modelData.id); if (!r.ok) rk.studio.toast(r.error) } }
                        }
                        Row {
                            visible: card.modelData.key !== "vst3" && !card.labPart
                            width: parent.width; spacing: 6
                        NeoButton {
                            id: aiBtn
                            objectName: "tuneAi"
                            visible: card.isTune
                            text: rk.tuneBusy ? "IA: escuchando…" : "IA: afinar"; enabled: !rk.tuneBusy
                            fontSize: 11; padX: 8; padY: 2; shadow: 2
                            color: Theme.accent; textColor: Theme.inkOnAccent
                            tip: "La IA escucha la canción y esta voz, y pone tónica, escala, voz y velocidad"
                            onClicked: rk.tuneAi(card.modelData.id)
                        }
                        Select {
                            width: parent.width - (aiBtn.visible ? aiBtn.width + 6 : 0); fontSize: card.isTune ? 11 : 10; padX: 4; padY: 2
                            fill: Theme.deviceHead; ink: Theme.deviceInk
                            options: [["", "Preset…"]].concat((rk.presetCache[card.modelData.key] || []).map(function (p) { return [p.name, p.name + (p.factory ? "" : " ★")] }))
                            current: ""
                            tip: "Presets de fábrica y los tuyos (★)"
                            onPicked: function (v) { if (v) rk.applyPresetTo(card.modelData, v) }
                        }
                        }
                        Canvas {                     // pantalla del dispositivo: lo que hará con estos valores
                            property var themeNow: Theme.spec; onThemeNowChanged: requestPaint()   // repintar al cambiar el color
                            visible: !!card.desc
                            width: parent.width
                            height: visible ? Math.max(56, card.height - devHead.height - 16 - 26 - (pickFlow.implicitHeight > 0 ? pickFlow.implicitHeight + 6 : 0) - (card.lab && (card.lab.role === "A" || card.lab.role === "B") ? 26 : 0)) : 0
                            onHeightChanged: requestPaint()
                            property var fx: card.modelData
                            property var live: rk.cardLive[card.modelData.id]
                            onFxChanged: requestPaint()
                            onLiveChanged: requestPaint()
                            onWidthChanged: requestPaint()
                            onPaint: { FG.setPalette(Theme.lcd, Theme.lcdSoft, Theme.screen, Theme.meterOk, Theme.screenDim, Theme.meterPeak); if (card.desc) FG.draw(getContext("2d"), width, height, fx, card.desc, live) }
                        }
                        Flow {
                            id: pickFlow             // parámetros de elegir (modo, tipo…)
                            width: parent.width; spacing: 6
                            Repeater {
                                model: card.picks
                                Column {
                                    id: pcol
                                    required property var modelData
                                    readonly property int pi: rk.paramIndex(card.desc, modelData.id)
                                    readonly property real v: card.modelData.values[pi] !== undefined ? card.modelData.values[pi] : modelData.def
                                    spacing: 1
                                    Text { text: pcol.modelData.name; color: Theme.deviceInk; font.family: Theme.font; font.pixelSize: 11; font.weight: 600 }
                                    Select {
                                        width: ({ key: 70, scale: 134, range: 104 })[card.isTune ? pcol.modelData.id : ""] || 74
                                        fontSize: card.isTune ? 12 : 10; padY: 2; padX: 4
                                        fill: Theme.deviceHead; ink: Theme.deviceInk
                                        options: pcol.modelData.choices.map(function (c, i) { return [String(i), c] })
                                        current: String(Math.round(pcol.v))
                                        tip: pcol.modelData.help
                                        onPicked: function (val) { rk.setParamOf(card.modelData, pcol.pi, Number(val)) }
                                    }
                                }
                            }
                            Column {                  // audio del efecto (respuesta, objetivo o referencia)
                                visible: !!card.modelData.wants_file
                                spacing: 1
                                Text { text: "Audio"; color: Theme.deviceInk; font.family: Theme.font; font.pixelSize: 11; font.weight: 600 }
                                NeoButton {
                                    objectName: "devFileBtn"
                                    width: 74; fontSize: 10; padY: 3; padX: 4
                                    readonly property string name: (card.modelData.file || "").split(/[\/]/).pop()
                                    text: !name ? "Cargar…" : name.length > 11 ? name.slice(0, 10) + "…" : name
                                    tip: (card.modelData.file ? card.modelData.file + " · " : "") + "Clic: elegir WAV, AIFF, FLAC, OGG o MP3"
                                    onClicked: rk.pickFile(card.modelData.id)
                                }
                            }
                        }
                    }
                    Row {                        // perillas por grupos, a la derecha de la pantalla
                        id: knobGrid
                        objectName: "knobGroups"
                        visible: !card.isFolded
                        x: 8 + card.bodyW + 8; y: devHead.height + 6; opacity: card.modelData.enabled ? 1 : 0.55
                        spacing: 0
                        Repeater {
                            model: card.groups
                            Row {
                                id: kg
                                required property var modelData
                                required property int index
                                Item {               // separador fino entre grupos
                                    visible: kg.index > 0
                                    width: 11; height: kgc.height
                                    Rectangle { x: 5; y: 18; width: 1; height: parent.height - 22; color: Theme.deviceBorder }
                                }
                                Column {
                                    id: kgc
                                    spacing: 2
                                    Text {
                                        x: 2; width: Math.max(60, kgg.width - 4); height: 16; elide: Text.ElideRight
                                        text: kg.modelData.title; color: Theme.inkDim
                                        font.family: Theme.font; font.pixelSize: 11; font.weight: 700
                                    }
                                    Grid {
                                        id: kgg
                                        rows: 2; flow: Grid.TopToBottom
                                        columns: FX.cols(kg.modelData); columnSpacing: 4; rowSpacing: 2
                                        Repeater {
                                            model: kg.modelData.params
                                            Column {
                                                id: kc
                                                required property var modelData
                                                readonly property int pi: rk.paramIndex(card.desc, modelData.id)
                                                readonly property real v: card.modelData.values[pi] !== undefined ? card.modelData.values[pi] : modelData.def
                                                readonly property bool auto: (card.modelData.automated || []).indexOf(modelData.id) >= 0
                                                width: FX.knobW(kg.modelData); spacing: 0
                                                Knob {
                                                    anchors.horizontalCenter: parent.horizontalCenter
                                                    value: rk.toPos(kc.modelData, kc.v)
                                                    origin: kc.modelData.min < 0 && kc.modelData.max > 0 ? rk.toPos(kc.modelData, 0) : 0
                                                    factory: rk.toPos(kc.modelData, kc.modelData.def)
                                                    label: kc.modelData.name + (kc.auto ? " ∿" : "")
                                                    labelColor: kc.auto ? Theme.knobArc : Theme.deviceInk
                                                    tip: kc.modelData.help
                                                    onMoved: function (pos) { rk.setParamOf(card.modelData, kc.pi, rk.fromPos(kc.modelData, pos)) }
                                                    onReleased: rk.studio.autoRelease("fx", card.modelData.id, kc.modelData.id, kc.v)
                                                }
                                                Item {           // valor: doble clic para escribirlo
                                                    anchors.horizontalCenter: parent.horizontalCenter
                                                    width: 60; height: 14
                                                    Text { anchors.centerIn: parent; visible: !typed.visible
                                                           text: rk.fmtVal(kc.modelData, kc.v); color: Theme.deviceInk
                                                           font.family: Theme.font; font.pixelSize: 11; font.weight: 700 }
                                                    MouseArea { id: valM; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.IBeamCursor
                                                                onDoubleClicked: { typed.text = String(Math.round(kc.v * 100) / 100); typed.visible = true; typed.forceActiveFocus(); typed.selectAll() } }
                                                    ToolTipLite { text: "Doble clic: escribir el valor"; show: valM.containsMouse && !typed.visible }
                                                    Rectangle { anchors.fill: typed; visible: typed.visible; color: Theme.input; border.width: 1; border.color: Theme.focus }
                                                    TextInput {
                                                        id: typed
                                                        visible: false; anchors.fill: parent
                                                        horizontalAlignment: TextInput.AlignHCenter; selectByMouse: true; clip: true
                                                        color: Theme.ink; font.family: Theme.font; font.pixelSize: 11; font.weight: 700
                                                        Accessible.name: kc.modelData.name
                                                        onAccepted: {
                                                            var x = rk.parseVal(kc.modelData, text)
                                                            visible = false
                                                            if (x !== null) { rk.setParamOf(card.modelData, kc.pi, x); rk.studio.autoRelease("fx", card.modelData.id, kc.modelData.id, x) }
                                                        }
                                                        onActiveFocusChanged: if (!activeFocus) visible = false
                                                        Keys.onEscapePressed: visible = false
                                                    }
                                                }
                                            }
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            }
            Rectangle {                              // hueco final: agregar efecto
                width: 110; height: devRow.height
                color: "transparent"; radius: Theme.radius
                border.width: 1; border.color: Theme.deviceBorder
                Column {
                    anchors.centerIn: parent; spacing: 6; width: parent.width - 20
                    Text { width: parent.width; horizontalAlignment: Text.AlignHCenter; text: rk.libOpen ? "×" : "+"
                           color: Theme.ink; font.family: Theme.font; font.pixelSize: 30; font.weight: 300 }
                    Text { width: parent.width; horizontalAlignment: Text.AlignHCenter; wrapMode: Text.Wrap
                           text: rk.libOpen ? "Cerrar biblioteca" : (rk.chain.length ? "Agregar efecto" : "Sin efectos en " + rk.targetName + ". Agrega uno" + (rk.master ? " o pulsa MASTERIZAR abajo" : "") + ".")
                           color: Theme.ink; font.family: Theme.font; font.pixelSize: 13; font.weight: 600 }
                }
                Reach { name: rk.libOpen ? "Cerrar biblioteca" : "Agregar efecto a " + rk.targetName; onAct: rk.libOpen = !rk.libOpen }
                MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: rk.libOpen = !rk.libOpen }
            }
        }
    }
    Rectangle {                                      // barra de desplazamiento horizontal
        visible: chainFlick.contentWidth > chainFlick.width + 1
        y: parent.height - 5; height: 3; radius: 1.5
        x: chainFlick.x + chainFlick.visibleArea.xPosition * chainFlick.width
        width: Math.max(24, chainFlick.visibleArea.widthRatio * chainFlick.width)
        color: Theme.ink; opacity: 0.35
    }

    // Botón de la cabecera de un dispositivo (solo el símbolo)
    // F13: título y explicación del «?» de cada tarjeta (la autoprueba los lee)
    function helpTexts() {
        var out = []
        for (var i = 0; i < cardRep.count; i++) { var c = cardRep.itemAt(i); if (c) out.push(c.help) }
        return out
    }
    component DevBtn: Rectangle {
        id: db
        property string glyph
        property string tip
        property bool on: false
        signal clicked()
        width: 24; height: 24; radius: 2              // objetivo mínimo de 24 px (WCAG 2.5.8)
        color: dbm.containsMouse || on ? Theme.knobArc : "transparent"
        Text { anchors.centerIn: parent; text: db.glyph; color: dbm.containsMouse || db.on ? Theme.inkOnAccent : Theme.deviceInk
               font.family: db.glyph.length > 1 ? Theme.font : "Segoe UI Symbol"; font.pixelSize: db.glyph.length > 1 ? 10 : 12; font.weight: 700 }
        Reach { name: db.tip || db.glyph; on: db.on; onAct: db.clicked() }
        MouseArea { id: dbm; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: db.clicked() }
        ToolTipLite { text: db.tip; show: dbm.containsMouse }
    }
}
