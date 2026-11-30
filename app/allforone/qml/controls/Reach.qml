import QtQuick
import "../theme"

// Hace alcanzable con el teclado y legible por un lector de pantalla a su padre (una fila, un clip, una pestaña):
// recibe el foco con Tab, se activa con Intro y no tapa el ratón. (ALFA-14)
Item {
    id: root
    property string name: ""
    property string hint: ""
    property int role: Accessible.Button
    property bool on: false
    property bool toggle: false
    signal act()
    anchors.fill: parent
    activeFocusOnTab: visible && enabled
    Keys.onReturnPressed: act()
    Keys.onEnterPressed: act()
    Accessible.role: role
    Accessible.name: name
    Accessible.description: hint
    Accessible.checkable: toggle
    Accessible.checked: on
    Accessible.selected: on
    Accessible.focusable: true
    Accessible.onPressAction: act()
    Accessible.onToggleAction: act()
    Rectangle { anchors.fill: parent; anchors.margins: -1; color: "transparent"; radius: Theme.radius
                border.width: 2; border.color: Theme.focus; visible: root.activeFocus }
}
