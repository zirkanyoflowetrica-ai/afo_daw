import QtQuick
import "../theme"
import "../controls"
import "../state/mixdata.js" as MD

// Inspector › Pista (X17, DISENO_DAW §2): la tira de la pista elegida, entera y sin huecos. A la izquierda
// paneo, fader con su medidor, Solo y Mute; a la derecha rol, inserts y envíos (los mismos del Mezclador:
// StripInserts y StripSends). Llena el alto de la sección.
Column {
    id: root
    property var studio
    property var mixer
    property var mix                             // el Mezclador (MixBody): inserts y envíos del motor
    property real fitH: 400
    property bool shown: true
    width: parent ? parent.width : 280
    spacing: 8

    readonly property var track: studio && studio.selected >= 0 && studio.selected < studio.tracks.length ? studio.tracks[studio.selected] : null
    readonly property int tid: track ? track.id : -1
    readonly property bool live: tid > 0
    readonly property bool isAux: !!track && track.type === "aux"
    readonly property color cc: studio ? studio.trackColor(track) : Theme.pc.pistas
    readonly property real stripH: Math.max(280, fitH - head.height - 8 - (genRow.visible ? genRow.height + 8 : 0))
    readonly property real val: studio && live ? studio.stripValue(tid) : -100
    readonly property var lr: studio && live ? studio.trackLR(tid) : [-100, -100]
    Binding { target: root.mix; property: "watched"; value: root.shown; when: !!root.mix }
    onShownChanged: if (shown && mix) mix.refresh()
    onTidChanged: if (shown && mix) mix.refresh()

    Hint {
        visible: !root.track; width: root.width; color: Theme.ink
        icon: "ajustes"
        text: "Elige una pista"
        more: "Aquí salen su volumen, paneo, envíos y efectos."
    }

    // ---------------- cabecera de la pista ----------------
    Rectangle {
        id: head
        visible: !!root.track
        width: root.width; height: 32; radius: Theme.radius
        color: root.cc
        Icon { x: 8; anchors.verticalCenter: parent.verticalCenter; size: 18; color: Theme.inkOnColor
               name: root.studio && root.track ? root.studio.trackKind(root.track)[0] : "" }
        Text { x: 34; width: parent.width - 44; anchors.verticalCenter: parent.verticalCenter; elide: Text.ElideRight
               text: root.track ? root.track.name : ""; color: Theme.inkOnColor
               font.family: Theme.font; font.pixelSize: 15; font.weight: 700 }
    }
    // Lo hecho con IA: cómo encaja (H2), regenerar (entra como toma) y sus ajustes
    Row {
        id: genRow
        visible: !!root.track && !!root.track.gen
        spacing: 6
        FitMarks { objectName: "inspFit"; fit: root.track && root.track.gen ? root.track.gen.fit : null; anchors.verticalCenter: parent.verticalCenter }
        NeoButton { objectName: "inspRegen"; padX: 5; padY: 2; enabled: !!root.studio && !root.studio.seq.generating
                    tip: root.studio && root.studio.seq.generating ? "Trabajando…" : "Regenerar con IA: otra versión, como toma nueva"
                    onClicked: root.studio.seq.regenerate(root.track.uid)
                    Icon { name: "rehacer"; color: root.studio && root.studio.seq.generating ? Theme.inkDim : Theme.ai } }
        NeoButton { objectName: "inspGenCfg"; padX: 5; padY: 2; enabled: !!root.studio && !root.studio.seq.generating
                    tip: "Ajustes antes de regenerar: estilo, descripción…"
                    onClicked: root.studio.genSettings(root.track.uid)
                    Icon { name: "ajustes" } }
    }
    Hint {
        visible: !!root.track && !root.live; width: root.width; color: Theme.ink
        icon: "aviso"
        text: "Sin sonido todavía"
        more: "La pista aún no está en el motor: no se puede mezclar."
    }

    // ---------------- la tira ----------------
    Row {
        visible: root.live
        width: root.width; height: root.stripH; spacing: 10
        Rectangle {
            id: left
            width: 104; height: parent.height; radius: Theme.radius
            color: Theme.device; border.width: 1; border.color: Theme.line
            Column {
                x: 8; y: 8; width: parent.width - 16; spacing: 6
                PanBar { width: parent.width; value: root.track && root.track.pan !== undefined ? root.track.pan : 50
                         tip: "Paneo: izquierda ↔ derecha"
                         onMoved: function (v) { root.studio.setTrackMixUid(root.track.uid, root.track.vol, v) }
                         onReleased: root.studio.trackRelease(root.track.uid) }
                Text { width: parent.width; horizontalAlignment: Text.AlignHCenter
                       text: MD.faderDbText(root.track && root.track.vol !== undefined ? root.track.vol : 70); color: Theme.ink
                       font.family: Theme.font; font.pixelSize: 13; font.weight: 700 }
                Row {
                    anchors.horizontalCenter: parent.horizontalCenter; spacing: 8
                    Fader { id: inspFader; objectName: "inspVol"; height: Math.max(120, left.height - 16 - 24 - 18 - 16 - 26 - 4 * 6)
                            value: root.track && root.track.vol !== undefined ? root.track.vol : 70
                            tip: "Volumen de " + (root.track ? root.track.name : "")
                            onMoved: function (v) { root.studio.setTrackMixUid(root.track.uid, v, root.track.pan) }
                            onReleased: root.studio.trackRelease(root.track.uid) }
                    StereoMeter { height: inspFader.height; color2: root.cc
                                  l: root.studio && root.studio.playing ? MD.dbToPct(root.studio.meterMode === "dB" ? root.lr[0] : root.val) : 0
                                  r: root.studio && root.studio.playing ? MD.dbToPct(root.studio.meterMode === "dB" ? root.lr[1] : root.val) : 0 }
                }
                Text { width: parent.width; horizontalAlignment: Text.AlignHCenter
                       text: root.studio ? (root.studio.playing && root.val > -99 ? root.val.toFixed(1) : "—") + " " + root.studio.meterMode : ""
                       color: Theme.knobValue; font.family: Theme.font; font.pixelSize: 11; font.weight: 700 }
                Row {
                    spacing: 6
                    Repeater {
                        model: [["solo", "S", "Escuchar solo esta pista"], ["mute", "M", "Silenciar esta pista"]]
                        NeoButton {
                            required property var modelData
                            readonly property bool on: !!(root.track && root.track[modelData[0]])
                            width: 41; text: modelData[1]; fontSize: 12; padX: 4; padY: 3; shadow: 0
                            color: on ? Theme.pressedBg : Theme.button; textColor: on ? Theme.pressedInk : Theme.ink; pressedState: on
                            tip: modelData[2]; onClicked: root.studio.toggleTrackFlag(root.track.uid, modelData[0])
                        }
                    }
                }
            }
        }
        Column {
            id: right
            width: parent.width - left.width - 10; height: parent.height; spacing: 8
            Row {
                id: roleRow
                width: parent.width; height: 28; spacing: 6
                Text { width: 34; text: "Rol"; color: Theme.ink; anchors.verticalCenter: parent.verticalCenter
                       font.family: Theme.font; font.pixelSize: 12; font.weight: 600 }
                Select { width: parent.width - 40; fontSize: 12; padY: 4; options: MD.ROLES; current: root.mixer ? root.mixer.roleOfTrack(root.tid) : "—"; tip: MD.roleTip()
                         anchors.verticalCenter: parent.verticalCenter
                         onPicked: function (v) { root.mixer.setTrackRole(root.tid, v) } }
            }
            StripInserts {
                mix: root.mix; tid: root.tid; name: root.track ? root.track.name : ""
                width: parent.width
                height: right.height - roleRow.height - 8 - fxBtn.height - 8 - sendsBox.height - 8 - (outSel.visible ? outSel.height + 8 : 0)
            }
            NeoButton { id: fxBtn; width: parent.width; text: "Cadena de efectos"; fontSize: 12; padY: 4; shadow: 0
                        tip: "Abre la cadena de efectos de la pista en el editor"
                        onClicked: { root.studio.rackTrack = root.tid; root.studio.goTo("fx") } }
            Select {                             // ALFA-12: solo si el dispositivo tiene más salidas (o el proyecto pide una)
                id: outSel
                objectName: "inspOut"
                readonly property string cur: root.track && root.track.out || ""
                visible: !!root.studio && (root.studio.trackOuts.length > 0 || cur !== "")
                width: parent.width; fontSize: 12; padY: 4
                options: [["", "Salida: master"]].concat((root.studio ? root.studio.trackOuts : []).map(function (o) { return [o, o] }),
                         cur && root.studio.trackOuts.indexOf(cur) < 0 ? [[cur, "⚠ " + cur]] : [])
                current: cur
                tip: "Por dónde sale. Fuera del master no pasa por sus efectos ni se exporta en la mezcla"
                onPicked: function (v) { root.studio.setTrackOut(root.track.uid, v) }
            }
            Item {
                id: sendsBox
                width: parent.width; height: root.mix && root.mix.sendsH > 0 ? root.mix.sendsH : addAux.height
                StripSends { mix: root.mix; visible: !!root.mix && root.mix.sendsH > 0; tid: root.tid; name: root.track ? root.track.name : ""; isAux: root.isAux }
                NeoButton { id: addAux; visible: !root.mix || root.mix.sendsH === 0; width: parent.width; text: "+ Envío"; fontSize: 12; padY: 4; shadow: 0
                            tip: "Crea un bus Aux (reverb o eco compartidos) para mandarle señal"
                            onClicked: if (root.mix) root.mix.addAux() }
            }
        }
    }
}
