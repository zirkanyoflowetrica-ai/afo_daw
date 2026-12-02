import QtQuick
import QtQuick.Controls.Basic as B
import "../theme"
import "../controls"

// Envíos de una tira a los buses Aux (arrastrar = nivel, doble clic = apagado, PRE = antes del fader).
// En un bus Aux, cuántos envíos recibe.
Item {
    property var mix
    id: sd
    property int tid: -1
    property string name: ""
    property bool isAux: false
    width: parent ? parent.width : 100; height: sd.mix.sendsH
    Text { y: 0; text: sd.isAux ? "RETORNO" : "ENVÍOS"; color: Theme.ink
           font.family: Theme.font; font.pixelSize: 11; font.weight: 800 }
    Text { visible: sd.isAux; y: 18; width: parent.width; wrapMode: Text.Wrap
           text: { var n = sd.mix.sendsTo(sd.tid); return n ? "Recibe " + n + (n === 1 ? " envío" : " envíos") : "Sin envíos: súbelos en las otras tiras" }
           color: Theme.ink; font.family: Theme.font; font.pixelSize: 11; font.weight: 600 }
    Flickable {
        visible: !sd.isAux
        y: 18; width: parent.width; height: parent.height - 18
        contentHeight: sendCol.height; clip: true
        boundsBehavior: Flickable.StopAtBounds; flickableDirection: Flickable.VerticalFlick
        interactive: false
        PanWheel { next: sd.mix ? sd.mix.stripWheel : null }
        B.ScrollBar.vertical: ViewBar {}
        Column {
            id: sendCol
            width: parent.width; spacing: 4
            Repeater {
                model: KeyedModel { id: auxModel; rows: sd.mix.auxes }
                Item {
                    id: sr
                    required property string mkey
                    readonly property var modelData: auxModel.map[mkey]
                    readonly property var snd: sd.mix.sendOf(sd.tid, modelData.id)
                    readonly property real pos: snd ? sd.mix.sendPos(snd.db) : 0
                    readonly property bool pre: !!(snd && snd.pre)
                    width: sendCol.width; height: 24
                    Rectangle {                  // nivel del envío
                        width: parent.width - 36; height: 24; radius: 3
                        color: Theme.input; border.width: 1; border.color: Theme.line
                        Rectangle { x: 1; y: 1; height: parent.height - 2; radius: 2
                                    width: Math.max(0, (parent.width - 2) * sr.pos)
                                    color: Qt.tint(Theme.input, Qt.rgba(Qt.color(Theme.pc.fx).r, Qt.color(Theme.pc.fx).g, Qt.color(Theme.pc.fx).b, 0.55)) }
                        Text { x: 4; width: parent.width - 8 - sdb.width - 2; anchors.verticalCenter: parent.verticalCenter; elide: Text.ElideRight
                               text: sr.modelData.name; color: Theme.ink; font.family: Theme.font; font.pixelSize: 11; font.weight: 600 }
                        Text { id: sdb; anchors.right: parent.right; anchors.rightMargin: 4; anchors.verticalCenter: parent.verticalCenter
                               text: sr.snd ? (sr.snd.db > 0.05 ? "+" : "") + sr.snd.db.toFixed(0) : "−∞"
                               color: Theme.ink; font.family: Theme.font; font.pixelSize: 11; font.weight: 800 }
                        Reach {
                            readonly property real value: sr.pos
                            readonly property real minimumValue: 0
                            readonly property real maximumValue: 1
                            readonly property real stepSize: 0.05
                            name: "Envío de " + sd.name + " a " + sr.modelData.name + ", " + sdb.text + " dB"; role: Accessible.Slider
                            function nudge(d) { sd.mix.setSend(sd.tid, sr.modelData.id, sd.mix.sendDb(Math.max(0, Math.min(1, sr.pos + d))), sr.pre) }
                            Keys.onRightPressed: nudge(0.05)
                            Keys.onLeftPressed: nudge(-0.05)
                            Accessible.onIncreaseAction: nudge(0.05)
                            Accessible.onDecreaseAction: nudge(-0.05)
                        }
                        MouseArea {
                            id: sma
                            anchors.fill: parent; hoverEnabled: true; preventStealing: true
                            function at(mx) { sd.mix.setSend(sd.tid, sr.modelData.id, sd.mix.sendDb(Math.max(0, Math.min(1, mx / width))), sr.pre) }
                            onPressed: function (m) { at(m.x) }
                            onPositionChanged: function (m) { if (pressed) at(m.x) }
                            onDoubleClicked: sd.mix.setSend(sd.tid, sr.modelData.id, -100, sr.pre)
                        }
                        ToolTipLite { show: sma.containsMouse && !sma.pressed
                                      text: "Envío de " + sd.name + " al bus «" + sr.modelData.name + "» ("
                                            + (sr.pre ? "pre-fader: no sigue al volumen de la pista" : "post-fader: sigue al volumen de la pista")
                                            + "). Arrastra para el nivel; doble clic lo apaga." }
                    }
                    Rectangle {                  // pre / post fader
                        x: parent.width - 32; width: 32; height: 24; radius: 3
                        color: sr.pre ? Theme.pressedBg : Theme.button
                        border.width: 1; border.color: Theme.line
                        Text { anchors.centerIn: parent; text: "PRE"; color: sr.pre ? Theme.pressedInk : Theme.ink
                               font.family: Theme.font; font.pixelSize: 10; font.weight: 800 }
                        Reach { name: "Envío previo al fader hacia " + sr.modelData.name; role: Accessible.CheckBox; toggle: true; on: sr.pre
                                onAct: sd.mix.setSend(sd.tid, sr.modelData.id, sr.snd ? sr.snd.db : -12, !sr.pre) }
                        MouseArea { id: pma; anchors.fill: parent; hoverEnabled: true
                                    onClicked: sd.mix.setSend(sd.tid, sr.modelData.id, sr.snd ? sr.snd.db : -12, !sr.pre) }
                        ToolTipLite { show: pma.containsMouse
                                      text: sr.pre ? "Pre-fader (activo): el envío no depende del fader. Clic: post-fader"
                                                   : "Post-fader: el envío sigue al fader. Clic: pre-fader (para cascos o efectos que no deben bajar con la pista)" }
                    }
                }
            }
        }
    }
}
