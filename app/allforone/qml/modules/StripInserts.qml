import QtQuick
import QtQuick.Controls.Basic as B
import "../theme"
import "../controls"

// Inserts de una tira en orden de la señal (● encendido, tachado = puenteado, ∿ = automatizado).
// Doble clic: abrirlo en Efectos; «+»: Efectos con la biblioteca para añadir uno.
Item {
    property var mix                            // el Mezclador (MixBody): lee y cambia el motor
    id: ins
    property int tid: -1
    property string name: ""
    readonly property var list: ins.mix.info(tid).inserts || []
    width: parent ? parent.width : 100; height: ins.mix.insertsH
    Row {
        id: insHead
        width: parent.width; height: 24; spacing: 4
        Text { width: parent.width - addIns.width - 4; anchors.verticalCenter: parent.verticalCenter
               text: "INSERTS" + (ins.list.length ? " · " + ins.list.length : ""); color: Theme.ink
               font.family: Theme.font; font.pixelSize: 11; font.weight: 800 }
        Chip { id: addIns; text: "+"; enabled: ins.enabled
               tip: "Añadir un efecto a " + ins.name + " (abre Efectos con la biblioteca)"
               onClicked: ins.mix.openInFx(ins.tid, true) }
    }
    Flickable {
        id: insF
        // si no caben, «↓ más» va debajo de la lista y la barra no tapa las marcas IA
        readonly property bool more: insCol.height > ins.height - insHead.height - 2 + 1
        y: insHead.height + 2; width: parent.width; height: ins.height - y - (more ? 15 : 0)
        contentHeight: insCol.height; clip: true
        boundsBehavior: Flickable.StopAtBounds; flickableDirection: Flickable.VerticalFlick
        interactive: false
        PanWheel { next: ins.mix ? ins.mix.stripWheel : null }
        B.ScrollBar.vertical: ViewBar {}
        Column {
            id: insCol
            width: insF.width - (insF.more ? 8 : 0); spacing: 2
            Repeater {
                model: ins.list
                Rectangle {
                    required property var modelData
                    width: insCol.width; height: 24; radius: 3
                    color: modelData.enabled ? Theme.button : Theme.input
                    border.width: 1; border.color: Theme.line
                    Rectangle { x: 5; anchors.verticalCenter: parent.verticalCenter; width: 8; height: 8; radius: 4
                                color: modelData.enabled ? Theme.meterOk : Theme.inkDim; border.width: 1; border.color: Theme.line }
                    Text { x: 17; width: parent.width - 21 - (aut.visible ? aut.width + 2 : 0) - (aim.visible ? aim.width + 3 : 0); anchors.verticalCenter: parent.verticalCenter
                           elide: Text.ElideRight; text: modelData.label; color: Theme.ink
                           font.family: Theme.font; font.pixelSize: 11; font.weight: 600
                           font.strikeout: !modelData.enabled }
                    Text { id: aut; visible: modelData.automated > 0; anchors.right: parent.right; anchors.rightMargin: 4
                           anchors.verticalCenter: parent.verticalCenter; text: "∿"; color: Theme.ink
                           font.pixelSize: 13; font.weight: 800 }
                    AiMark { id: aim; visible: !!modelData.auto; size: 11; tip: ""   // F6: lo puso la mezcla automática
                             anchors.right: aut.visible ? aut.left : parent.right; anchors.rightMargin: 3; anchors.verticalCenter: parent.verticalCenter }
                    Reach { name: "Efecto " + modelData.label + (modelData.enabled ? "" : ", puenteado"); onAct: ins.mix.openInFx(ins.tid, false) }
                    MouseArea { id: ima; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                                onDoubleClicked: ins.mix.openInFx(ins.tid, false) }
                    ToolTipLite { show: ima.containsMouse
                                  text: modelData.label + (modelData.enabled ? "" : " (puenteado)")
                                        + (modelData.automated ? " · " + modelData.automated + " parámetro(s) automatizado(s)" : "")
                                        + (modelData.auto ? " · IA: puesto por la mezcla automática (Ctrl+Z en el Mezclador lo quita)" : "") + ". Doble clic: abrirlo en Efectos" }
                }
            }
            Text { visible: ins.list.length === 0; width: insCol.width; wrapMode: Text.Wrap
                   text: "Sin inserts"; color: Theme.ink; opacity: 0.8
                   font.family: Theme.font; font.pixelSize: 11 }
        }
    }
    Text { visible: insF.more
           anchors.right: parent.right; anchors.bottom: parent.bottom
           text: "↓ más"; color: Theme.ink; font.family: Theme.font; font.pixelSize: 11; font.weight: 700
           Rectangle { anchors.fill: parent; anchors.margins: -2; z: -1; color: Theme.device } }
}
