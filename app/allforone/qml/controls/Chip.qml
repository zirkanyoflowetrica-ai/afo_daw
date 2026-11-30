import QtQuick
import "../theme"


Rectangle {
    id: ch
    property string text
    property string tip
    property color fill: Theme.button
    property color ink: Theme.ink
    opacity: enabled ? 1 : 0.45
    signal clicked()
    activeFocusOnTab: true
    Keys.onReturnPressed: clicked()
    Accessible.role: Accessible.Button
    Accessible.name: tip || text
    Accessible.onPressAction: clicked()
    width: Math.max(26, ct.implicitWidth + 16); height: 24
    color: fill; border.width: Theme.buttonBorder; border.color: activeFocus ? Theme.focus : Theme.line
    Text { id: ct; anchors.centerIn: parent; text: ch.text; color: ch.ink
           font.family: Theme.font; font.pixelSize: 11; font.weight: 700 }
    MouseArea { id: chm; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: ch.clicked() }
    ToolTipLite { text: ch.tip; show: chm.containsMouse && ch.tip.length > 0 }
}
