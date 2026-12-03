import QtQuick
import QtQuick.Controls.Basic as B
import "../theme"

// Barra de desplazamiento visible y fácil de agarrar (REV-01): se ve siempre que haya algo más que ver,
// se arrastra, y un clic en el carril salta una página. Se engancha con `B.ScrollBar.horizontal: ViewBar {}`.
B.ScrollBar {
    id: bar
    policy: size < 0.999 ? B.ScrollBar.AlwaysOn : B.ScrollBar.AlwaysOff
    minimumSize: 0.06
    padding: 2
    contentItem: Rectangle {
        implicitWidth: 10; implicitHeight: 10; radius: 5
        color: bar.pressed ? Theme.accent : Theme.inkDim
        opacity: bar.pressed || bar.hovered ? 1 : 0.75
    }
    background: Rectangle { implicitWidth: 14; implicitHeight: 14; color: Theme.input; opacity: 0.7 }
}
