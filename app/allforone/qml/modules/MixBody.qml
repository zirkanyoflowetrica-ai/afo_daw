import QtQuick
import QtQuick.Controls.Basic as B
import "../theme"
import "../controls"
import "../state/mixdata.js" as MD

// Vista Mezclador, la única consola: CANALES / MIXER con una tira por pista (cabecera de su color, rol
// de voz, inserts en orden de la señal, envíos a los buses Aux, paneo, fader con medidor estéreo del
// motor en dB de pico, LUFS o RMS, Solo y Mute) y la tira del master con sus inserts. Clic en el nombre
// de una tira = su rack en Efectos (el master es un canal más); doble clic en un insert lo abre ahí.
// Inserts y envíos se leen del motor (puente: dawLanes). La mezcla automática es una orden de su barra (F6).
Column {
    id: root
    property var studio
    property var mixer
    property var outerWheel: null                // rueda de la página que contiene la consola (REV-01)
    readonly property var stripWheel: sw         // listas de las tiras: lo que sobra de su rueda va a las tiras
    width: parent ? parent.width : 700
    spacing: 0

    // ---------------- inserts y envíos (del motor) ----------------
    readonly property var lanes: mixer ? mixer.lanes : ({})                    // id de pista (0 = master) → {inserts, sends}
    function barTexts() {                       // autoprueba (F6): lo que hay en la barra del Mezclador
        var o = []
        for (var i = 0; i < barRow.children.length; i++) { var c = barRow.children[i]; if (c.visible && c.text !== undefined) o.push(String(c.text)) }
        return o
    }
    // F6: Ctrl+Z en el Mezclador deshace la mezcla automática
    readonly property var sends: { var s = {}; for (var k in lanes) s[k] = lanes[k].sends || []; return s }                    // id de pista → [{aux, db, pre}]
    // lo que se dibuja: mientras se abre o se vacía un proyecto no se rehace nada, solo al acabar
    property var shown: []
    function follow() { if (studio && !studio.project.loading) shown = studio.tracks }
    Connections { target: root.studio; function onTracksChanged() { root.follow() } }
    Connections { target: root.studio ? root.studio.project : null; function onLoadingChanged() { root.follow() } }
    onStudioChanged: follow()
    readonly property var auxes: shown.filter(function (t) { return t.type === "aux" && t.id >= 0 })
    readonly property int sendRows: Math.min(4, auxes.length)
    readonly property int sendsH: auxes.length ? 20 + sendRows * 28 : 0
    readonly property int sendCount: { var n = 0; for (var k in sends) n += (sends[k] || []).length; return n }
    readonly property int insertCount: { var n = 0; for (var k in lanes) n += (lanes[k].inserts || []).length; return n }
    // los inserts ocupan lo que piden (hasta 8) si la vista es alta; el resto del alto es para los faders
    readonly property int insertNeed: { var n = 1; for (var k in lanes) n = Math.max(n, (lanes[k].inserts || []).length); return 28 + Math.min(8, n) * 26 }
    readonly property int fixedH: 38 + 18 + 24 + 18 + 16 + 24 + 7 * 5 + 8 + sendsH
    readonly property real room: (fitHeight > 0 ? fitHeight - 50 : 520) - fixedH
    readonly property int insertsH: Math.round(Math.max(80, Math.min(insertNeed, room - 150)))
    readonly property real faderH: Math.max(90, Math.floor(room - insertsH))
    function refresh() {
        if (mixer) mixer.refreshLanes()
    }
    function info(id) { return lanes[String(id)] || { inserts: [], sends: [] } }
    // Envío de una pista a un bus: −∞ (db <= −100) lo quita
    function sendOf(tid, auxId) {
        var a = sends[String(tid)] || []
        for (var i = 0; i < a.length; i++) if (a[i].aux === auxId) return a[i]
        return null
    }
    function setSend(tid, auxId, db, pre) {
        return mixer.setSend(tid, auxId, db, pre)
    }
    // Posición 0..1 del nivel de envío ↔ dB (0 = apagado; resto de −48 a +6 dB)
    function sendDb(pos) { return mixer.sendDb(pos) }
    function sendPos(db) { return mixer.sendPos(db) }
    function sendsTo(auxId) {
        var n = 0
        for (var k in sends) (sends[k] || []).forEach(function (e) { if (e.aux === auxId) n++ })
        return n
    }
    function addAux() {
        var t = studio.seq.addTrack("aux")
        if (t && t.id >= 0)
            studio.toast("Bus «" + t.name + "» creado: ponle una reverb o un eco (clic en el nombre de su tira) y súbele los envíos en las otras tiras")
        Qt.callLater(refresh)
        return t
    }
    function openInFx(id, library) {            // 0 = el master: en Efectos es un canal más
        studio.rackTrack = id
        studio.goTo("fx")
        if (library && studio.fxBody) studio.fxBody.libOpen = true
    }
    onVisibleChanged: if (visible) refresh()
    Component.onCompleted: refresh()
    Connections {
        target: root.studio
        function onTracksChanged() { Qt.callLater(root.refresh); Qt.callLater(root.studio.refreshVcas) }   // G6: miembros del motor
    }
    property bool watched: false                // el Inspector también lee de aquí
    Timer { interval: 2000; repeat: true; running: (root.visible || root.watched) && !!root.studio && root.studio.engineOk; onTriggered: root.refresh() }

    // ---------------- consola: CANALES / MIXER ----------------
    Rectangle {
        width: root.width
        height: console_.height + 6
        color: Theme.panelBody
        border.width: Theme.border; border.color: Theme.line
        Column {
            id: console_
            x: 3; y: 3; width: parent.width - 6
            Rectangle {                              // cabecera: título, canal en el rack y medidores
                width: parent.width; height: 34
                color: Theme.panelBody
                Row {
                    id: barRow
                    x: 6; y: 5
                    spacing: 6
                    Chip {                           // F6: la mezcla automática es una orden del Mezclador
                        objectName: "mixAutoBtn"
                        text: root.mixer.busy ? "Mezclando…" : "Mezcla automática…"
                        tip: "La IA pone fader, paneo y efectos en las tiras (marca «IA»). Ctrl+Z la deshace · menú Mezcla"
                        onClicked: root.studio.runAction("mix.auto")
                    }
                    Chip {
                        objectName: "mixAbBtn"
                        readonly property bool off: root.mixer.abState === "A"
                        visible: root.mixer.hasMixAuto
                        text: "A/B"
                        fill: off ? Theme.pressedBg : Theme.pc.mezcla; ink: off ? Theme.pressedInk : Theme.inkOnColor
                        tip: (off ? "Suena sin mezcla automática. " : "Suena con mezcla automática. ") + "Escuchar con o sin los efectos de la mezcla automática (faders y paneo se quedan)"
                        onClicked: root.mixer.bypass(off ? "B" : "A")
                    }
                    BarSep {}
                    Chip {
                        objectName: "mixAddAux"
                        text: "+ AUX"; tip: "Nuevo bus Aux (reverb o eco compartidos): las pistas le mandan señal con sus envíos"
                        onClicked: if (root.studio.engineOk) root.addAux(); else root.studio.toast("Motor nativo no disponible")
                    }
                    Chip {
                        objectName: "mixAddVca"
                        text: "+ VCA"; tip: "Nuevo grupo VCA: un fader que sube o baja varias pistas a la vez sin juntar su audio en un bus (cada pista conserva sus efectos y envíos)"
                        onClicked: { var v = root.studio.addVca(""); if (v) root.studio.toast("Grupo «" + v.name + "» creado: añádele pistas en su tira (junto al master)") }
                    }
                    BarSep {}
                    Repeater {
                        model: [["dB", "Pico de muestra (dBFS)"], ["LUFS", "Sonoridad BS.1770 a corto plazo (3 s)"], ["RMS", "RMS de 300 ms (dBFS)"]]
                        Chip {
                            required property var modelData
                            text: modelData[0]; tip: "Medidores: " + modelData[1]
                            fill: root.studio.meterMode === modelData[0] ? Theme.pc.mezcla : Theme.button; ink: root.studio.meterMode === modelData[0] ? Theme.inkOnColor : Theme.ink
                            onClicked: root.studio.meterMode = modelData[0]
                        }
                    }
                }
                Rectangle { y: parent.height - 1; width: parent.width; height: 1; color: Theme.line }
            }
            Item {
                width: parent.width
                height: root.stripH + 10
            Flickable {                              // tiras (desplazamiento horizontal)
                width: parent.width - outs.width - 16; height: parent.height
                contentWidth: strips.width + 12; contentHeight: height
                flickableDirection: Flickable.HorizontalFlick
                boundsBehavior: Flickable.StopAtBounds
                interactive: false                   // la rueda sola recorre las tiras; antes hacía falta Alt (REV-01)
                clip: true
                PanWheel { id: sw; objectName: "mixWheel"; sideways: true; next: root.outerWheel }
                B.ScrollBar.horizontal: ViewBar { objectName: "mixHBar" }
                onContentXChanged: root.studio.stripScroll = contentX     // los cables del Afinador siguen a las tiras
                Row {
                    id: strips
                    x: 6; y: 5
                    spacing: root.gapX
                    Repeater {
                        model: KeyedModel { id: stripModel; rows: root.shown }
                        Strip {
                            required property string mkey
                            track: stripModel.map[mkey]
                        }
                    }
                    Repeater {                       // G6: grupos VCA, delante del master
                        model: root.studio.vcas
                        VcaStrip { required property var modelData; vca: modelData }
                    }
                }
            }
                Row {                            // mezcla → master → masters: fijas a la derecha
                id: outs
                x: parent.width - width - 6; y: 5
                spacing: root.gapX
                BusStrip {}
                Item {
                    id: ms
                objectName: "masterStrip"
                    readonly property bool racked: root.studio.rackTrack === 0
                    width: Math.max(112, Math.min(132, root.stripW)); height: stripH
                    Rectangle {
                        anchors.fill: parent
                        color: ms.racked ? Theme.pn2 : Theme.device
                        border.width: ms.racked ? 3 : Theme.buttonBorder; border.color: Theme.line
                        Rectangle {
                            x: 2; y: 2; width: parent.width - 4; height: 30; color: Theme.pc.mezcla
                            Text { x: masterAbVis ? 6 : (parent.width - width) / 2; anchors.verticalCenter: parent.verticalCenter
                                   readonly property bool masterAbVis: root.mixer.hasMasterAuto
                                   text: "MASTER"; color: Theme.inkOnColor
                                   font.family: Theme.font; font.pixelSize: 13; font.weight: 700 }
                            Rectangle { y: parent.height; width: parent.width; height: 2; color: Theme.line }
                            Reach { name: "Master"; on: ms.racked; onAct: root.studio.rackTrack = 0 }
                            MouseArea { id: msMouse; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                                        onClicked: root.studio.rackTrack = 0 }
                            ToolTipLite { text: "Clic: ver el rack del master en Efectos"; show: msMouse.containsMouse }
                            Chip {                   // F6: A/B del Master automático en la tira MASTER
                                objectName: "masterAbBtn"
                                readonly property bool off: root.mixer.masterAb === "A"
                                visible: root.mixer.hasMasterAuto
                                x: parent.width - width - 3; y: 3
                                text: "A/B"; fill: off ? Theme.pressedBg : Theme.button; ink: off ? Theme.pressedInk : Theme.ink
                                tip: off ? "Sonando sin Master automático (A). Clic: con Master automático (B)" : "Sonando con Master automático (B). Clic: sin Master automático (A)"
                                onClicked: root.mixer.bypassMaster(off ? "B" : "A")
                            }
                        }
                        Column {
                            x: 6; y: 38; width: parent.width - 12; spacing: 5
                            StripInserts { mix: root; height: root.insertsH + 18 + 5; tid: 0; name: "Master" }
                            Item { width: 1; height: root.sendsH + 24 + (root.sendsH > 0 ? 5 : 0) }
                            Text { width: parent.width; horizontalAlignment: Text.AlignHCenter
                                   text: MD.faderDbText(root.studio.masterPos); color: Theme.ink
                                   font.family: Theme.font; font.pixelSize: 13; font.weight: 700 }
                            Row {
                                spacing: 5; anchors.horizontalCenter: parent.horizontalCenter
                                Fader { height: root.faderH; value: root.studio.masterPos; tip: "Volumen master (70 = 0 dB)"
                                        onMoved: function (v) { root.studio.setMaster(v) } }
                                StereoMeter { height: root.faderH; color2: Theme.pc.mezcla
                                              l: root.studio.playing ? MD.dbToPct(root.studio.masterDb[0]) : 0
                                              r: root.studio.playing ? MD.dbToPct(root.studio.masterDb[1]) : 0 }
                            }
                            Text { width: parent.width; horizontalAlignment: Text.AlignHCenter
                                   readonly property real val: root.studio.meterMode === "dB" ? Math.max(root.studio.masterDb[0], root.studio.masterDb[1])
                                                               : root.studio.meterMode === "RMS" ? root.studio.masterLoud[1] : root.studio.masterLoud[3]
                                   text: (root.studio.playing && val > -99 ? val.toFixed(1) : "—") + " " + root.studio.meterMode
                                   color: Theme.knobValue; font.family: Theme.font; font.pixelSize: 11; font.weight: 700 }
                        }
                    }
                }
                MasterList {}
                }
            }
        }
    }
    DashedBox { visible: root.studio.tracks.length === 0; width: root.width; height: visible ? implicitHeight : 0; text: "Sin pistas." }

    // F12: las tiras llenan el alto de la vista; lo que sobra alarga los faders
    property real fitHeight: 0
    // las tiras se reparten el ancho (112-150 px); si no caben, se desplazan
    readonly property int gapX: 6
    readonly property int stripN: Math.max(1, shown.length + studio.vcas.length)
    readonly property int stripW: Math.max(112, Math.min(150, Math.floor((width - 420 - stripN * gapX) / stripN)))
    readonly property real stripH: fixedH + insertsH + faderH
    readonly property string rackName: {
        if (root.studio.rackTrack === 0) return "Master"
        if (root.studio.rackTrack === root.mixer.busId) return "Mezcla"
        var t = root.studio.tracks
        for (var i = 0; i < t.length; i++) if (t[i].id === root.studio.rackTrack) return t[i].name
        return ""
    }

    // Tira de canal: cabecera de su color (clic = su rack en Efectos), rol, paneo, dB del fader,
    // fader con medidor estéreo de su color y Solo / Mute. La tira del rack se resalta.
    component Strip: Item {
        id: strip
        property var track
        readonly property int tid: track.id
        readonly property var item: { root.mixer.items; return root.mixer.itemOfTrack(tid) }
        readonly property var live: root.mixer.live[tid]
        readonly property bool working: root.mixer.workingTrack === tid
        readonly property bool racked: root.studio.rackTrack === tid && tid > 0
        readonly property bool isAux: track.type === "aux"
        readonly property color cc: root.studio.trackColor(track)
        readonly property var lr: root.studio.trackLR(tid)
        readonly property var vca: { root.studio.vcas; return root.studio.vcaOf(tid) }
        width: root.stripW; height: root.stripH
        Rectangle {                              // brillo de «trabajando» (mezcla automática)
            visible: strip.working
            anchors.fill: parent; anchors.margins: -5
            color: "transparent"; border.width: Theme.border; border.color: Theme.lcdSoft
            SequentialAnimation on opacity { running: strip.working; loops: Animation.Infinite
                NumberAnimation { from: 1; to: 0.45; duration: 700 } NumberAnimation { from: 0.45; to: 1; duration: 700 } }
        }
        Rectangle {
            anchors.fill: parent
            color: strip.racked ? Theme.pn2 : Theme.device
            border.width: strip.racked ? 3 : 2; border.color: Theme.line
            Rectangle {                          // cabecera con el nombre
                x: 2; y: 2; width: parent.width - 4; height: 30; color: strip.cc
                Icon { id: kindIc; x: 5; anchors.verticalCenter: parent.verticalCenter; size: 16; name: root.studio.trackKind(strip.track)[0]; color: Theme.inkOnColor }
                Text { x: 25; width: parent.width - 29; anchors.verticalCenter: parent.verticalCenter
                       elide: Text.ElideRight
                       text: strip.track.name; color: Theme.inkOnColor
                       font.family: Theme.font; font.pixelSize: 11; font.weight: 700; ElideTip {} }
                Rectangle { y: parent.height; width: parent.width; height: 2; color: Theme.line }
                Reach { name: "Pista " + strip.track.name; on: strip.racked; enabled: strip.tid > 0; onAct: root.studio.rackTrack = strip.tid }
                MouseArea { id: rackMouse; anchors.fill: parent; hoverEnabled: true; enabled: strip.tid > 0; cursorShape: Qt.PointingHandCursor
                            onClicked: root.studio.rackTrack = strip.tid }
                ToolTipLite { text: "Clic: ver el rack de " + strip.track.name + " en Efectos"; show: rackMouse.containsMouse }
            }
            Column {
                x: 6; y: 38; width: parent.width - 12
                spacing: 5
                Item {                           // rol de voz (o DEMO para IA)
                    width: parent.width; height: 18
                    Rectangle {
                        visible: strip.track.type === "ia" && !(strip.track.aclips || []).length && !(strip.track.len > 0)
                        anchors.fill: parent; color: Theme.lcdBg
                        Text { anchors.centerIn: parent; text: "DEMO · sin audio"; color: Theme.lcd
                               font.family: Theme.font; font.pixelSize: 11; font.weight: 700 }
                    }
                    Row {
                        visible: !!strip.item && strip.track.type !== "ia"
                        spacing: 3
                        Rectangle {
                            width: parent.parent.width - 44 - 3; height: 18
                            color: MD.kindColor(strip.item ? strip.item.kind : "", Theme.tracks); border.width: Theme.buttonBorder; border.color: Theme.line
                            Text { x: 3; width: parent.width - 6; anchors.verticalCenter: parent.verticalCenter; elide: Text.ElideRight
                                   text: MD.kindShort(strip.item ? strip.item.kind : ""); color: Theme.inkOnColor
                                   font.family: Theme.font; font.pixelSize: 11; font.weight: 700 }
                            HoverHandler { id: kindHover }      // el nombre corto se corta en tiras estrechas: entero al pasar
                            ToolTipLite { show: kindHover.hovered; text: "Tipo: " + (strip.item ? strip.item.kind : "") }
                        }
                        Select {
                            width: 44; options: MD.ROLES; current: strip.item ? strip.item.role : "—"
                            fontSize: 11; fontWeight: 700; padX: 2; padY: 0; centered: true
                            fill: Theme.input; ink: Theme.ink; tip: MD.roleTip()
                            onPicked: function (v) { root.mixer.setTrackRole(strip.tid, v) }
                        }
                    }
                }
                StripInserts { mix: root; height: root.insertsH; tid: strip.tid; name: strip.track.name; enabled: strip.tid >= 0 }
                StripSends { mix: root; height: root.sendsH; tid: strip.tid; name: strip.track.name; isAux: strip.isAux; visible: root.sendsH > 0 }
                PanBar { width: parent.width; value: strip.track.pan
                         tip: "Paneo " + strip.track.name
                         onMoved: function (v) { root.studio.setTrackMixUid(strip.track.uid, strip.track.vol, v) }
                         onReleased: root.studio.trackRelease(strip.track.uid) }
                Text { width: parent.width; horizontalAlignment: Text.AlignHCenter
                       text: MD.faderDbText(strip.track.vol) + (strip.vca ? " ·V" : ""); color: Theme.ink
                       font.family: Theme.font; font.pixelSize: 13; font.weight: 700 }
                Row {
                    spacing: 5; anchors.horizontalCenter: parent.horizontalCenter
                    Fader { height: root.faderH; value: strip.track.vol
                            tip: "Volumen " + strip.track.name + (strip.vca ? " · en el grupo VCA «" + strip.vca.name + "»: el fader del grupo desplaza este" : "")
                            onMoved: function (v) { root.studio.setTrackMixUid(strip.track.uid, v, strip.track.pan) }
                            onReleased: root.studio.trackRelease(strip.track.uid) }
                    StereoMeter { height: root.faderH; color2: strip.cc
                                  l: root.studio.playing ? MD.dbToPct(root.studio.meterMode === "dB" ? strip.lr[0] : root.studio.stripValue(strip.tid)) : 0
                                  r: root.studio.playing ? MD.dbToPct(root.studio.meterMode === "dB" ? strip.lr[1] : root.studio.stripValue(strip.tid)) : 0 }
                }
                Text { width: parent.width; horizontalAlignment: Text.AlignHCenter
                       readonly property real val: root.studio.stripValue(strip.tid)
                       text: (root.studio.playing && val > -99 ? val.toFixed(1) : "—") + " " + root.studio.meterMode
                              + (strip.live ? " · " + (strip.live.chain || []).length + " FX" + ((strip.live.automated || []).length ? " ∿" : "") : "")
                       color: Theme.knobValue; font.family: Theme.font; font.pixelSize: 11; font.weight: 700
                       HoverHandler { id: lh }
                       ToolTipLite { text: strip.live ? ((strip.live.chain || []).join(" → ") + "\n" + (strip.live.note || "")
                                                          + ((strip.live.automated || []).length ? "\n∿ Automatizado: " + strip.live.automated.join(", ") : "")).trim() : ""
                                     show: lh.hovered && text.length > 0 } }
                Row {
                    spacing: 6; anchors.horizontalCenter: parent.horizontalCenter
                    Chip { text: "S"; fill: strip.track.solo ? Theme.pc.mezcla : Theme.button; ink: strip.track.solo ? Theme.inkOnColor : Theme.ink; tip: "Solo"
                           onClicked: root.studio.toggleTrackFlag(strip.track.uid, "solo") }
                    Chip { text: "M"; fill: strip.track.mute ? Theme.pc.inst : Theme.button; ink: strip.track.mute ? Theme.inkOnColor : Theme.ink; tip: "Silenciar"
                           onClicked: root.studio.toggleTrackFlag(strip.track.uid, "mute") }
                }
            }
        }
    }
    // G6: tira de un grupo VCA: sus pistas (× = sacarla), «+ pista…» para meter otra, su fader (desplaza
    // el de cada miembro, como en una consola) y quitar el grupo (las pistas quedan sueltas).
    component VcaStrip: Item {
        id: vs
        property var vca
        readonly property var members: root.studio.tracks.filter(function (t) { return t.id >= 0 && vs.vca.members.indexOf(t.id) >= 0 })
        readonly property var candidates: root.studio.tracks.filter(function (t) { return t.id >= 0 && t.type !== "aux" && vs.vca.members.indexOf(t.id) < 0 })
        objectName: "vcaStrip"
        width: root.stripW; height: root.stripH
        Rectangle {
            anchors.fill: parent
            color: Theme.device; border.width: 2; border.color: Theme.line
            Rectangle {
                x: 2; y: 2; width: parent.width - 4; height: 30; color: Theme.pc.mezcla
                Text { x: 4; width: parent.width - 8; anchors.verticalCenter: parent.verticalCenter
                       horizontalAlignment: Text.AlignHCenter; elide: Text.ElideRight
                       text: "VCA · " + vs.vca.name.toUpperCase(); color: Theme.inkOnColor
                       font.family: Theme.font; font.pixelSize: 11; font.weight: 700; ElideTip {} }
                Rectangle { y: parent.height; width: parent.width; height: 2; color: Theme.line }
            }
            Column {
                x: 6; y: 38; width: parent.width - 12; spacing: 5
                Item {
                    width: parent.width; height: root.insertsH + root.sendsH + 18 + 24 + 10 + (root.sendsH > 0 ? 5 : 0)
                    Text { id: vh; text: "PISTAS" + (vs.members.length ? " · " + vs.members.length : ""); color: Theme.ink
                           font.family: Theme.font; font.pixelSize: 11; font.weight: 800 }
                    Flickable {
                        y: vh.height + 4; width: parent.width; height: parent.height - y - addSel.height - 4
                        contentHeight: memCol.height; clip: true
                        boundsBehavior: Flickable.StopAtBounds; flickableDirection: Flickable.VerticalFlick
                        interactive: false
                        PanWheel { next: root.stripWheel }
                        B.ScrollBar.vertical: ViewBar {}
                        Column {
                            id: memCol
                            width: parent.width; spacing: 2
                            Repeater {
                                model: vs.members
                                Rectangle {
                                    required property var modelData
                                    width: memCol.width; height: 24; radius: 3
                                    color: Theme.button; border.width: 1; border.color: Theme.line
                                    Text { x: 5; width: parent.width - 34; anchors.verticalCenter: parent.verticalCenter
                                           elide: Text.ElideRight; text: modelData.name; color: Theme.ink
                                           font.family: Theme.font; font.pixelSize: 11; font.weight: 600; ElideTip {} }
                                    Chip { objectName: "vcaOut"; x: parent.width - width; text: "×"
                                           tip: "Sacar " + modelData.name + " del grupo (su fader vuelve a mandar solo)"
                                           onClicked: root.studio.setVcaMembers(vs.vca.id, vs.vca.members.filter(function (i) { return i !== modelData.id })) }
                                }
                            }
                            Text { visible: vs.members.length === 0; width: memCol.width; wrapMode: Text.Wrap
                                   text: "Sin pistas: añade alguna abajo"; color: Theme.ink; opacity: 0.8
                                   font.family: Theme.font; font.pixelSize: 11 }
                        }
                    }
                    Select {
                        id: addSel
                        objectName: "vcaAddSel"
                        y: parent.height - height; width: parent.width
                        enabled: vs.candidates.length > 0
                        options: [["", "+ pista…"]].concat(vs.candidates.map(function (t) { return [String(t.id), t.name] }))
                        current: ""; fontSize: 11; fontWeight: 700; padX: 4; padY: 2
                        tip: "Meter una pista en el grupo (si estaba en otro grupo, sale de él)"
                        onPicked: function (v) {
                            if (v !== "") root.studio.setVcaMembers(vs.vca.id, vs.vca.members.concat([parseInt(v)]))
                            currentIndex = 0
                        }
                    }
                }
                Text { width: parent.width; horizontalAlignment: Text.AlignHCenter
                       text: MD.faderDbText(vs.vca.pos); color: Theme.ink
                       font.family: Theme.font; font.pixelSize: 13; font.weight: 700 }
                Fader { anchors.horizontalCenter: parent.horizontalCenter
                        height: root.faderH; value: vs.vca.pos
                        tip: "Grupo VCA «" + vs.vca.name + "» (70 = 0 dB): sube o baja todas sus pistas a la vez sin mover sus faders"
                        onMoved: function (v) { root.studio.setVcaPos(vs.vca.id, Math.round(v)) } }
                NeoButton { objectName: "vcaRemove"; anchors.horizontalCenter: parent.horizontalCenter
                            text: "Quitar grupo"; fontSize: 11; padX: 6; padY: 3; shadow: 2; confirm: "¿Quitar?"
                            tip: "Quita el grupo VCA; sus pistas quedan sueltas con su fader tal cual"
                            onClicked: root.studio.removeVca(vs.vca.id) }
            }
        }
    }
    // Bus de mezcla: todo se junta aquí antes del master
    component BusStrip: Item {
        id: bs
        objectName: "busStrip"
        readonly property int tid: root.mixer.busId
        readonly property bool racked: root.studio.rackTrack === tid
        width: Math.max(112, Math.min(132, root.stripW)); height: root.stripH
        Rectangle {
            anchors.fill: parent
            color: bs.racked ? Theme.pn2 : Theme.device
            border.width: bs.racked ? 3 : Theme.buttonBorder; border.color: Theme.line
            Rectangle {
                x: 2; y: 2; width: parent.width - 4; height: 30; color: Theme.pc.mezcla
                Text { anchors.centerIn: parent; text: "MEZCLA"; color: Theme.inkOnColor; font.family: Theme.font; font.pixelSize: 13; font.weight: 700 }
                Rectangle { y: parent.height; width: parent.width; height: 2; color: Theme.line }
                Reach { name: "Mezcla"; on: bs.racked; onAct: root.studio.rackTrack = bs.tid }
                MouseArea { id: bsMouse; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                            onClicked: root.studio.rackTrack = bs.tid }
                ToolTipLite { text: "Todo se junta aquí antes del master. Clic: ver su rack en Efectos"; show: bsMouse.containsMouse }
            }
            Column {
                x: 6; y: 38; width: parent.width - 12; spacing: 5
                StripInserts { mix: root; height: root.insertsH + 18 + 5; tid: bs.tid; name: "Mezcla" }
                Item { width: 1; height: root.sendsH + 24 + (root.sendsH > 0 ? 5 : 0) }
                Text { width: parent.width; horizontalAlignment: Text.AlignHCenter
                       text: MD.faderDbText(root.studio.busPos); color: Theme.ink
                       font.family: Theme.font; font.pixelSize: 13; font.weight: 700 }
                Row {
                    spacing: 5; anchors.horizontalCenter: parent.horizontalCenter
                    Fader { height: root.faderH; value: root.studio.busPos; tip: "Volumen de la mezcla, antes del master (70 = 0 dB)"
                            onMoved: function (v) { root.studio.setBus(v) } }
                    StereoMeter { height: root.faderH; color2: Theme.pc.mezcla
                                  l: root.studio.playing ? MD.dbToPct(root.studio.busLoud[0]) : 0
                                  r: root.studio.playing ? MD.dbToPct(root.studio.busLoud[0]) : 0 }
                }
                Text { width: parent.width; horizontalAlignment: Text.AlignHCenter
                       readonly property real val: root.studio.meterMode === "dB" ? root.studio.busLoud[0]
                                                   : root.studio.meterMode === "RMS" ? root.studio.busLoud[1] : root.studio.busLoud[3]
                       text: (root.studio.playing && val > -99 ? val.toFixed(1) : "—") + " " + root.studio.meterMode
                       color: Theme.knobValue; font.family: Theme.font; font.pixelSize: 11; font.weight: 700 }
            }
        }
    }
    // Canales de master: suena el encendido; ninguno encendido = la mezcla sale tal cual
    component MasterList: Rectangle {
        id: ml
        objectName: "masterList"
        width: 132; height: root.stripH
        color: Theme.device; border.width: Theme.buttonBorder; border.color: Theme.line
        Text { x: 8; y: 9; text: "MASTERS"; color: Theme.ink; font.family: Theme.font; font.pixelSize: 12; font.weight: 700 }
        Chip { objectName: "masterAdd"; x: parent.width - width - 6; y: 5; text: "+"; tip: "Nuevo master vacío, con su propio rack"
               onClicked: root.mixer.newMaster() }
        Flickable {
            id: mlFlick
            x: 6; y: 36; width: parent.width - 12; height: parent.height - y - mlFoot.height - 12
            contentHeight: mlCol.height; clip: true
            boundsBehavior: Flickable.StopAtBounds; flickableDirection: Flickable.VerticalFlick
            interactive: false
            PanWheel { next: root.outerWheel }
            B.ScrollBar.vertical: ViewBar {}
            Column {
                id: mlCol
                width: parent.width; spacing: 4
                Repeater {
                    model: [{ name: "Sin master", lufs: null, i: -1 }].concat(root.mixer.versions.map(function (v, i) { return { name: v.name, lufs: v.lufs, i: i } }))
                    Rectangle {
                        id: mr
                        required property var modelData
                        readonly property bool on: root.mixer.versionSel === modelData.i
                        width: mlCol.width; height: 34; radius: Theme.radius
                        color: on ? Theme.pressedBg : Theme.button
                        border.width: 1; border.color: Theme.line
                        Rectangle { x: 6; anchors.verticalCenter: parent.verticalCenter; width: 10; height: 10; radius: 5
                                    border.width: 1; border.color: Theme.line; color: mr.on ? Theme.rec : Theme.ledOff }
                        Column {
                            x: 22; width: parent.width - 26; anchors.verticalCenter: parent.verticalCenter
                            Text { width: parent.width; elide: Text.ElideRight; text: mr.modelData.name; color: mr.on ? Theme.pressedInk : Theme.ink
                                   font.family: Theme.font; font.pixelSize: 12; font.weight: 700; ElideTip {} }
                            Text { width: parent.width; elide: Text.ElideRight; visible: text !== ""
                                   text: mr.modelData.lufs === null || mr.modelData.lufs === undefined ? "" : (+mr.modelData.lufs).toFixed(1) + " LUFS"
                                   color: mr.on ? Theme.pressedInk : Theme.ink; font.family: Theme.font; font.pixelSize: 11 }
                        }
                        Reach { name: mr.modelData.name; on: mr.on; onAct: root.mixer.selectMaster(mr.modelData.i) }
                        MouseArea { id: mrMouse; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                                    onClicked: { root.mixer.selectMaster(mr.modelData.i); root.studio.rackTrack = 0 } }
                        ToolTipLite { show: mrMouse.containsMouse
                                      text: mr.modelData.i < 0 ? "La mezcla sale sin master" : mr.on ? "Suena este. Clic: sin master" : "Clic: escuchar este master" }
                    }
                }
            }
        }
        Column {
            id: mlFoot
            x: 6; y: parent.height - height - 6; width: parent.width - 12; spacing: 4
            Chip { width: parent.width; text: root.mixer.mastering ? "Masterizando…" : "Masterizar…"; tip: "Un master por destino, o todos a la vez"
                   onClicked: root.studio.goTo("mastia") }
        }
    }
    component BarSep: Rectangle { width: 1; height: 24; color: Theme.line; anchors.verticalCenter: parent ? parent.verticalCenter : undefined }
}
