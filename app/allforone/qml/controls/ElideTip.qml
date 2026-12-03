import QtQuick

// Dentro de un Text con elide: si no cabe y termina en «…», al pasar el ratón se lee entero.
// No toma clics: lo de debajo sigue funcionando igual.
Item {
    id: root
    objectName: "elideTip"
    anchors.fill: parent
    readonly property Item label: parent
    HoverHandler { id: h }
    ToolTipLite { text: root.label ? root.label.text : ""; show: h.hovered && !!root.label && root.label.truncated }
}
