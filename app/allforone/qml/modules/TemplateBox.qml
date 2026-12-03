import QtQuick
import QtQuick.Controls.Basic as B
import "../theme"
import "../controls"

// Plantillas de proyecto (REV-03): empezar con la forma de otra sesión, o guardar la abierta como plantilla.
// Viven en templates/ junto a los temas (plantillas.py); copiar su carpeta es compartirla.
B.Popup {
    id: root
    property var studio
    readonly property var pj: studio ? studio.project : null
    property var items: []
    property string where: ""
    property bool notes: false
    property bool saving: false                   // se abrió para guardar: el nombre ya tiene el foco
    readonly property bool canSave: !!studio && studio.engineOk && studio.tracks.length > 0 && nameIn.text.trim().length > 0

    modal: true
    focus: true
    width: Math.min(680, (parent ? parent.width : 800) - 40)
    x: ((parent ? parent.width : 800) - width) / 2
    y: 80
    padding: 16
    closePolicy: B.Popup.CloseOnEscape
    background: Rectangle { color: Theme.s2; border.width: 1; border.color: Theme.line; radius: Theme.radius }
    onOpened: { refresh(); if (saving) nameIn.focusIn() }

    function show(save) { saving = !!save; open() }
    function refresh() {
        var r = studio.call("templateList")
        if (!r.ok) { studio.toast(r.error); return }
        items = r.templates; where = r.folder
    }
    function use(t) {
        if (!pj.newFromTemplate(t.name)) return false
        close()
        studio.view = "arrange"
        return true
    }
    function save() {
        if (!canSave) return null
        var r = pj.saveTemplate(nameIn.text.trim(), notes, descIn.text.trim())
        if (r) { nameIn.text = ""; descIn.text = ""; refresh() }
        return r
    }
    // Qué pistas trae, en palabras: «Voz ×2 · Instrumento · Batería»
    function kinds(t) {
        var names = { voz: "Voz", inst: "Instrumento", drum: "Batería", aux: "Bus Aux" }
        return (t.types || []).map(function (k) { return names[k] || k }).join(" · ")
    }

    component Field: Rectangle {
        property alias text: ti.text
        property string hint: ""
        function focusIn() { ti.forceActiveFocus() }
        signal accepted()
        height: 32; color: Theme.input; radius: Theme.radius; border.width: 1; border.color: ti.activeFocus ? Theme.focus : Theme.line
        TextInput { id: ti; x: 8; width: parent.width - 16; anchors.verticalCenter: parent.verticalCenter; clip: true; selectByMouse: true; maximumLength: 60
                    color: Theme.ink; font.family: Theme.font; font.pixelSize: 14; Accessible.name: parent.hint
                    onAccepted: parent.accepted()
                    Text { visible: !ti.text && !ti.activeFocus; text: parent.parent.hint; color: Theme.inkDim; font: ti.font } }
    }

    contentItem: Column {
        spacing: 12
        Item {
            width: parent.width; height: 26
            Text { anchors.verticalCenter: parent.verticalCenter; text: "Plantillas"; color: Theme.ink; font.family: Theme.font; font.pixelSize: 18; font.weight: 800 }
            Row {
                anchors.right: parent.right; spacing: 6
                NeoButton { text: "Carpeta"; fontSize: 12; padY: 3; tip: "Para compartir una plantilla, copia su carpeta en otro AllForOne"
                            onClicked: root.studio.call("themeFolder") }
                NeoButton { text: "Cerrar"; fontSize: 12; padY: 3; onClicked: root.close() }
            }
        }
        Text { width: parent.width; wrapMode: Text.Wrap; color: Theme.inkDim; font.family: Theme.font; font.pixelSize: 13
               text: "Pistas, instrumentos, efectos, mezcla y masters, sin lo grabado." }

        // 1 · Empezar con una
        Text { text: "Empezar un proyecto"; color: Theme.ink; font.family: Theme.font; font.pixelSize: 15; font.weight: 700 }
        Text { visible: !root.items.length; width: parent.width; wrapMode: Text.Wrap; color: Theme.ink; font.family: Theme.font; font.pixelSize: 13
               text: "Aún no hay plantillas. Guarda abajo el proyecto abierto." }
        ListView {
            id: list
            objectName: "templateList"
            visible: root.items.length > 0
            width: parent.width; height: Math.min(contentHeight, Math.max(120, (root.parent ? root.parent.height : 700) - 420)); clip: true
            model: root.items; spacing: 4
            boundsBehavior: Flickable.StopAtBounds
            interactive: false                     // REV-01: rueda y barra
            PanWheel {}
            B.ScrollBar.vertical: ViewBar {}
            delegate: Rectangle {
                id: row
                required property var modelData
                width: ListView.view.width - 16; height: 50; radius: Theme.radius
                color: hh.hovered ? Theme.pn2 : Theme.device
                HoverHandler { id: hh }
                TapHandler { onDoubleTapped: root.use(row.modelData) }
                Column {
                    x: 10; anchors.verticalCenter: parent.verticalCenter; width: parent.width - useB.width - 30
                    Text { width: parent.width; elide: Text.ElideRight; color: Theme.ink; font.family: Theme.font; font.pixelSize: 14; font.weight: 700
                           text: row.modelData.name }
                    Text { width: parent.width; elide: Text.ElideRight; color: Theme.inkDim; font.family: Theme.font; font.pixelSize: 12
                           text: row.modelData.tracks + (row.modelData.tracks === 1 ? " pista" : " pistas")
                                 + (root.kinds(row.modelData) ? " · " + root.kinds(row.modelData) : "")
                                 + (row.modelData.notes ? " · con notas" : "")
                                 + (row.modelData.description ? " · " + row.modelData.description : "") }
                }
                NeoButton { id: useB; objectName: "templateUse"; anchors.right: parent.right; anchors.rightMargin: 10; anchors.verticalCenter: parent.verticalCenter
                            text: "Usar"; fontSize: 13; padY: 4; color: Theme.accent; textColor: Theme.inkOnAccent
                            tip: "Proyecto nuevo con esta plantilla; lo no guardado queda en la copia de recuperación"
                            onClicked: root.use(row.modelData) }
            }
        }

        Rectangle { width: parent.width; height: 1; color: Theme.line }

        // 2 · Guardar la abierta
        Text { text: "Guardar el proyecto abierto como plantilla"; color: Theme.ink; font.family: Theme.font; font.pixelSize: 15; font.weight: 700 }
        Row {
            width: parent.width; spacing: 6
            Field { id: nameIn; objectName: "templateName"; width: 200; hint: "Nombre"; onAccepted: root.save() }
            Field { id: descIn; width: parent.width - nameIn.width - notesB.width - saveB.width - 18; hint: "Para qué sirve (opcional)"; onAccepted: root.save() }
            NeoButton { id: notesB; objectName: "templateNotes"; text: root.notes ? "✓ Con notas" : "Con notas"; fontSize: 13; padY: 5
                        pressedState: root.notes; color: pressedState ? Theme.pressedBg : Theme.button; textColor: pressedState ? Theme.pressedInk : Theme.ink
                        tip: "También guarda las notas, los ritmos, los acordes y las secciones"; onClicked: root.notes = !root.notes }
            NeoButton { id: saveB; objectName: "templateSave"; text: "Guardar"; fontSize: 13; padY: 5; enabled: root.canSave; opacity: enabled ? 1 : 0.5
                        color: Theme.accent; textColor: Theme.inkOnAccent
                        tip: root.studio && root.studio.tracks.length ? "Guarda la forma del proyecto en la carpeta templates" : "El proyecto abierto no tiene pistas"
                        onClicked: root.save() }
        }
        Text { width: parent.width; wrapMode: Text.Wrap; color: Theme.inkDim; font.family: Theme.font; font.pixelSize: 12
               text: "Las pistas de audio quedan vacías, listas para grabar." }
    }
}
