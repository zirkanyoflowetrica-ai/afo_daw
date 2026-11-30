import QtQuick
import QtQuick.Controls.Basic as B
import "../theme"
import "../controls"

// Atajos de teclado (ALFA-13): cada orden y sus teclas. Clic en las teclas, se pulsan las nuevas y ya está.
B.Popup {
    id: root
    property var studio
    property string query: ""
    property string grabbing: ""               // orden que espera teclas
    property string clash: ""                  // de quién son ya las pulsadas
    readonly property var rows: {
        var all = studio ? studio.actionsReg : [], q = query.toLowerCase()
        // las del clip que repiten una de Editar (S, Ctrl+D, Supr) salen solo una vez
        return all.filter(function (a) { return a.id.indexOf("clip.") !== 0 || !a.keys || a.keys0 !== undefined || a.id === "clip.quantize" })
                  .filter(function (a) { return !q || (a.menu + " " + a.label + " " + a.keys).toLowerCase().indexOf(q) >= 0 })
    }

    modal: true
    focus: true
    width: 560; height: parent ? Math.min(parent.height - 60, 620) : 620
    x: parent ? (parent.width - width) / 2 : 0
    y: parent ? (parent.height - height) / 2 : 0
    padding: 14
    closePolicy: grabbing ? B.Popup.NoAutoClose : B.Popup.CloseOnEscape
    onOpened: { field.text = ""; grabbing = ""; clash = ""; field.forceActiveFocus() }
    onClosed: grabbing = ""
    background: Rectangle { color: Theme.s2; border.width: 1; border.color: Theme.line; radius: Theme.radius }

    function grab(id) { grabbing = id; clash = ""; trap.forceActiveFocus() }
    // Teclas que ya son de otra orden: no se aceptan (con dos dueños no harían ninguna)
    function owner(seq, id) {
        if (/^[1-9]$/.test(seq)) return "los pads"
        var show = studio.showKey(seq), mine = labelOf(id)
        var a = studio.actionsReg.filter(function (x) { return x.keys === show && x.id !== id && x.label !== mine })[0]
        return a ? a.label : ""
    }
    function labelOf(id) { var a = studio.actionsReg.filter(function (x) { return x.id === id })[0]; return a ? a.label : "" }
    function take(seq) {
        if (!grabbing || !seq) return
        clash = owner(seq, grabbing)
        if (clash) return
        studio.setKey(grabbing, seq)
        grabbing = ""
    }

    contentItem: Column {
        spacing: 10
        Item {
            width: parent.width; height: 26
            Text { anchors.verticalCenter: parent.verticalCenter; text: "Atajos de teclado"; color: Theme.ink
                   font.family: Theme.font; font.pixelSize: 15; font.weight: 800 }
            NeoButton { anchors.right: parent.right; padX: 7; padY: 3; text: "Listo"; onClicked: root.close() }
        }
        Rectangle {
            width: parent.width; height: 34; radius: Theme.radius; color: Theme.s0; border.width: 1; border.color: Theme.line
            TextInput {
                id: field
                x: 10; width: parent.width - 20; anchors.verticalCenter: parent.verticalCenter
                color: Theme.ink; font.family: Theme.font; font.pixelSize: 14; clip: true; selectByMouse: true
                onTextChanged: root.query = text
                Accessible.role: Accessible.EditableText
                Accessible.name: "Buscar una orden"
                Text { visible: !field.text; text: "Buscar una orden…"; color: Theme.inkDim; font: field.font; anchors.verticalCenter: parent.verticalCenter }
            }
        }
        Item {
            id: trap
            objectName: "keysTrap"
            width: parent.width; height: step.height
            Keys.onShortcutOverride: function (e) { if (root.grabbing) e.accepted = true }
            Keys.onPressed: function (e) {
                if (!root.grabbing) return
                e.accepted = true
                if (e.key === Qt.Key_Escape) { root.grabbing = ""; root.clash = ""; return }
                var r = root.studio.call("keyName", e.modifiers, e.key)
                if (r.ok) root.take(r.keys)
            }
            Hint {
                id: step
                width: parent.width
                icon: root.clash ? "aviso" : "info"
                text: root.clash ? "Ya es de «" + root.clash + "». Pulsa otra" : root.grabbing ? "Pulsa las teclas. Esc: dejarlo como estaba" : "Clic en unas teclas para cambiarlas"
            }
        }
        ListView {
            objectName: "keysList"
            width: parent.width; height: root.availableHeight - 26 - 34 - trap.height - 30; clip: true
            model: root.rows
            boundsBehavior: Flickable.StopAtBounds
            B.ScrollBar.vertical: B.ScrollBar {}
            delegate: Item {
                id: row
                required property var modelData
                readonly property bool own: modelData.keys0 !== undefined
                width: ListView.view.width; height: 32
                Text { anchors.verticalCenter: parent.verticalCenter; width: 92; elide: Text.ElideRight; text: row.modelData.menu
                       color: Theme.inkDim; font.family: Theme.font; font.pixelSize: 12 }
                Text { anchors.verticalCenter: parent.verticalCenter; x: 96; width: parent.width - x - 200; elide: Text.ElideRight
                       text: row.modelData.label; color: Theme.ink; font.family: Theme.font; font.pixelSize: 13; font.weight: 600 }
                NeoButton {
                    anchors.right: back.left; anchors.rightMargin: 6; anchors.verticalCenter: parent.verticalCenter
                    padX: 8; padY: 3; shadow: 0
                    text: root.grabbing === row.modelData.id ? "…" : row.modelData.keys || "—"
                    pressedState: root.grabbing === row.modelData.id
                    tip: "Cambiar las teclas de «" + row.modelData.label + "»"
                    onClicked: root.grab(row.modelData.id)
                }
                NeoButton { id: back; anchors.right: parent.right; anchors.rightMargin: 12; anchors.verticalCenter: parent.verticalCenter
                            width: 28; padX: 5; padY: 2; shadow: 0
                            visible: row.own || !!row.modelData.keys
                            tip: row.own ? "Volver a las de fábrica" : "Quitar las teclas"
                            onClicked: root.studio.setKey(row.modelData.id, row.own ? null : "")
                            Icon { name: row.own ? "deshacer" : "quitar" } }
            }
        }
    }
}
