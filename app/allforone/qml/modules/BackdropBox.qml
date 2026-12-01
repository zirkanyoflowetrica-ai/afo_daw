import QtQuick
import QtQuick.Controls.Basic as B
import "../theme"
import "../controls"
import "../theme/Harmony.js" as Harmony

// Ver › Aspecto… (ASP-01): un tema es luz + color + fondo. Con una imagen, los colores salen de ella; con una escena o sin
// fondo, se elige uno y el otro es su complementario. Los clips, el editor, las tiras y los textos siguen sobre su
// superficie: el contraste no depende de la imagen (el selftest lo mide con el fondo puesto).
B.Popup {
    id: root
    property var studio
    readonly property var bd: studio ? studio.backdrop : ({})
    readonly property var look: studio ? studio.look : ({ hue: -1, auto: true })
    readonly property var imageHues: studio ? studio.imageHues : []

    modal: false
    focus: true
    width: Math.min(600, (parent ? parent.width : 900) - 40)
    x: (parent ? parent.width : 900) - width - 20
    y: 56
    padding: 16
    closePolicy: B.Popup.CloseOnEscape | B.Popup.CloseOnPressOutside
    background: Rectangle { color: Theme.s2; border.width: 1; border.color: Theme.line; radius: Theme.radius }
    onAboutToShow: studio.loadThemes()

    function pickMode(m) {
        if (m === "none" || m === "image" || m === "parallax") studio.chooseBackdrop(m)
        else studio.useScene(m)
    }
    readonly property string current: bd.mode === "none" ? "none" : bd.scene ? bd.scene : bd.mode
    // Matices que se ofrecen: los de la imagen, o doce repartidos por el círculo
    readonly property var hues: imageHues.length ? imageHues : [20, 50, 80, 110, 140, 170, 200, 230, 260, 290, 320, 350]
    function pair(h) { return Harmony.harmony({ hue: h, hues: imageHues }) }

    component Title: Text {
        width: 64; height: 30; verticalAlignment: Text.AlignVCenter
        color: Theme.inkDim; font.family: Theme.font; font.pixelSize: 12; font.weight: 700
    }
    component Swatch: Item {                         // color y su pareja, con marca de elegido
        id: sw
        property real h: 0
        property bool on: false
        property string tip: ""
        signal picked()
        readonly property var hm: root.pair(h)
        width: 34; height: 30
        Rectangle { anchors.fill: parent; radius: 4; color: "transparent"; border.width: sw.on || sm.containsMouse ? 2 : 1
                    border.color: sw.on ? Theme.ink : sm.containsMouse ? Theme.focus : Theme.line }
        Rectangle { x: 4; y: 4; width: 17; height: 22; color: Harmony.hex(0.74, 0.11, sw.hm.h) }
        Rectangle { x: 21; y: 4; width: 9; height: 22; color: Harmony.hex(0.74, 0.11, sw.hm.second) }
        Accessible.role: Accessible.RadioButton
        Accessible.name: tip; Accessible.checkable: true; Accessible.checked: on
        Accessible.onPressAction: picked()
        activeFocusOnTab: true
        Keys.onReturnPressed: picked()
        Keys.onSpacePressed: picked()
        Rectangle { anchors.fill: parent; anchors.margins: -3; radius: 6; color: "transparent"; border.width: 2; border.color: Theme.focus; visible: sw.activeFocus }
        MouseArea { id: sm; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: sw.picked() }
        ToolTipLite { text: sw.tip; show: sm.containsMouse }
    }

    contentItem: Column {
        spacing: 14
        Row {
            spacing: 10
            Text { text: "Aspecto"; color: Theme.ink; font.family: Theme.font; font.pixelSize: 16; font.weight: 800 }
            Text { anchors.baseline: parent.children[0].baseline; text: Theme.name; color: Theme.inkDim; font.family: Theme.font; font.pixelSize: 12 }
        }
        Row {
            Title { text: "Luz" }
            Row {
                spacing: 6
                Repeater {
                    model: ["Oscuro", "Grafito", "Claro"]
                    NeoButton { required property string modelData
                                text: modelData; fontSize: 12; pressedState: Theme.light === modelData; tip: "Luz del tema: " + modelData
                                onClicked: root.studio.setTheme(modelData) }
                }
            }
        }
        Row {
            Title { text: "Fondo" }
            Flow {
                width: root.availableWidth - 64; spacing: 6
                Repeater {
                    model: [["none", "Solo color", "Sin fondo: el color del tema y su complementario"],
                            ["montanas", "Montañas", "Escena dibujada con el color del tema"],
                            ["ciudad", "Ciudad", "Escena dibujada con el color del tema"],
                            ["ondas", "Ondas", "Escena dibujada con el color del tema"],
                            ["image", "Imagen…", "Una imagen tuya: el tema toma sus colores"],
                            ["parallax", "Parallax…", "Carpeta con capas PNG: 1.png el fondo … n.png la de delante"]]
                    NeoButton {
                        required property var modelData
                        objectName: "backdropMode_" + modelData[0]
                        text: modelData[1]; tip: modelData[2]; fontSize: 12; padX: 8
                        pressedState: root.current === modelData[0]
                        onClicked: root.pickMode(modelData[0])
                    }
                }
            }
        }
        Row {
            Title { text: "Color" }
            Flow {
                width: root.availableWidth - 64; spacing: 6
                NeoButton { text: "De fábrica"; fontSize: 12; tip: "Azul-violeta, los colores originales"
                            pressedState: root.look.hue < 0 && !(root.look.auto && root.imageHues.length)
                            onClicked: root.studio.setLook({ hue: -1, auto: false }) }
                NeoButton { visible: root.imageHues.length > 0; text: "Del fondo"; fontSize: 12; tip: "El color que más pesa en la imagen"
                            pressedState: !!root.look.auto; onClicked: root.studio.setLook({ hue: -1, auto: true }) }
                Repeater {
                    model: root.hues
                    Swatch {
                        required property var modelData
                        h: modelData; on: root.look.hue === modelData
                        tip: root.imageHues.length ? "Color de la imagen y su pareja" : "Color y su complementario"
                        onPicked: root.studio.setLook({ hue: modelData, auto: false })
                    }
                }
            }
        }
        Row {
            visible: root.bd.mode !== "none"
            Title { text: "Ajuste"; height: 66 }
            Row {
                spacing: 20
                Repeater {
                    model: [["Movimiento", "intensity", 1, 50, "Cuánto se desplazan las capas con el scroll del Arreglo (0 = quieto)"],
                            ["Atenuar", "atten", 0.8, 50, "Mezcla la imagen con el fondo del tema (0–80 %)"],
                            ["Zonas", "zoneAlpha", 0.6, 8, "Transparencia de las zonas (0–60 %); se limita para que se lea"]]
                    Column {
                        required property var modelData
                        spacing: 2
                        Knob { objectName: modelData[1] === "intensity" ? "backdropIntensity" : ""
                               label: modelData[0]; value: root.bd[modelData[1]] / modelData[2]; factory: modelData[3] / modelData[2]; tip: modelData[4]
                               onMoved: function (v) { var c = {}; c[modelData[1]] = Math.round(v * modelData[2]); root.studio.setBackdrop(c) } }
                        Text { anchors.horizontalCenter: parent.horizontalCenter
                               text: modelData[1] === "zoneAlpha" ? root.studio.backdropZoneAlpha + " %" : root.bd[modelData[1]] + (modelData[1] === "atten" ? " %" : "")
                               color: Theme.ink; font.family: Theme.font; font.pixelSize: 11; font.weight: 700 }
                    }
                }
                Column {
                    anchors.verticalCenter: parent.verticalCenter; spacing: 6
                    NeoButton { text: "Reducir movimiento"; fontSize: 12; pressedState: !!root.bd.reduce; tip: "Las capas se quedan quietas"
                                onClicked: root.studio.setBackdrop({ reduce: !root.bd.reduce }) }
                    Text { width: 200; elide: Text.ElideRight; text: root.bd.name || ""; color: Theme.inkDim; font.family: Theme.font; font.pixelSize: 11 }
                }
            }
        }
        Row {
            Title { text: "Tema" }
            Row {
                spacing: 6
                B.TextField {
                    id: nameF
                    width: 180; height: 30
                    placeholderText: "Nombre"; placeholderTextColor: Theme.inkDim
                    color: Theme.ink; font.family: Theme.font; font.pixelSize: 12
                    background: Rectangle { color: Theme.input; border.width: 1; border.color: nameF.activeFocus ? Theme.focus : Theme.line; radius: Theme.radius }
                    Accessible.name: "Nombre del tema"
                    onAccepted: saveB.clicked()
                }
                NeoButton { id: saveB; text: "Guardar tema"; fontSize: 12; tip: "Guarda luz, color y fondo como un tema en templates"
                            onClicked: if (root.studio.saveTheme(nameF.text)) nameF.text = "" }
                NeoButton { text: "Carpeta"; fontSize: 12; tip: "Abre templates: copiar la carpeta de un tema es compartirlo"
                            onClicked: root.studio.call("themeFolder") }
            }
        }
    }
}
