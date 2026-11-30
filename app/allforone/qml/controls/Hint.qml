import QtQuick
import "../theme"

// Ayuda corta (H2): un icono, pocas palabras y la explicación completa al pasar el ratón. Sustituye a los
// párrafos fijos; si hay más que contar («more»), el icono lo avisa con el color del acento.
Item {
    id: root
    property string icon: "info"
    property string text: ""
    property string more: ""
    property color color: Theme.ink
    property int fontSize: 12
    property bool bold: false
    readonly property alias hovered: hv.hovered
    Accessible.role: Accessible.StaticText
    Accessible.name: text
    Accessible.description: more
    implicitWidth: ic.width + 6 + lb.implicitWidth
    implicitHeight: Math.max(24, lb.implicitHeight)
    height: visible ? implicitHeight : 0
    Icon { id: ic; name: root.icon; size: 18; color: root.color; y: Math.min(3, (root.height - 18) / 2) }
    Text {
        id: lb
        x: ic.width + 6; width: root.width > 0 ? Math.max(0, root.width - x) : implicitWidth
        y: Math.max(0, (Math.min(24, root.height) - Math.min(24, implicitHeight)) / 2)
        wrapMode: Text.Wrap
        text: root.text; color: root.color
        font.family: Theme.font; font.pixelSize: root.fontSize; font.weight: root.bold ? 700 : 500
    }
    HoverHandler { id: hv }
    ToolTipLite { text: root.more; show: hv.hovered && root.more.length > 0 }
}
