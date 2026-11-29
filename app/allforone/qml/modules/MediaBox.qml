import QtQuick
import "../theme"
import "../controls"

// Visuales y master de una canción, dentro del programa: el vídeo (o la portada con el audio) ocupa Inicio,
// con su barra de tiempo. Suena por la salida de Windows, fuera del motor: por eso para el transporte.
// Si falta el reproductor (QtMultimedia), se abre con el programa de Windows.
Rectangle {
    id: root
    property var studio
    property string title: ""
    property url cover
    property url source
    property bool isVideo: true
    readonly property var pl: loader.item
    visible: false
    color: Theme.screen
    function show(src, cov, name, video) {
        if (studio && studio.playing) studio.runAction("transport.play")
        title = name; cover = cov || ""; isVideo = video; source = src
        loader.active = true
        if (!loader.item) { Qt.openUrlExternally(src); return }
        loader.item.setSource(src); loader.item.play(); visible = true; forceActiveFocus()
    }
    function stop() { if (loader.item) { loader.item.stop(); loader.item.setSource("") } visible = false }
    function t(ms) { var s = Math.floor(ms / 1000); return Math.floor(s / 60) + ":" + ("0" + s % 60).slice(-2) }
    Keys.onEscapePressed: stop()
    Keys.onSpacePressed: if (pl) pl.toggle()
    MouseArea { anchors.fill: parent; hoverEnabled: true; onWheel: function (w) { w.accepted = true } onClicked: if (root.pl) root.pl.toggle() }
    Image { anchors { fill: parent; bottomMargin: 56; margins: 20 } visible: !root.isVideo; source: root.cover; fillMode: Image.PreserveAspectFit; asynchronous: true }
    Loader { id: loader; active: false; source: "MediaPlayerView.qml"; anchors { fill: parent; bottomMargin: 56 } }
    Rectangle {
        anchors { left: parent.left; right: parent.right; bottom: parent.bottom }
        height: 56; color: Theme.panelBody
        Rectangle { width: parent.width; height: 1; color: Theme.line }
        Row {
            id: bt
            x: 16; anchors.verticalCenter: parent.verticalCenter; spacing: 10
            NeoButton { objectName: "mediaPlay"; width: 44; text: root.pl && root.pl.playing ? "❚❚" : "▶"; fontSize: 14; padY: 6
                        tip: "Reproducir o pausar (Espacio)"; onClicked: if (root.pl) root.pl.toggle() }
            Text { anchors.verticalCenter: parent.verticalCenter; text: root.title + (root.isVideo ? " · visuales" : " · master"); color: Theme.ink
                   font.family: Theme.font; font.pixelSize: 14; font.weight: 700 }
        }
        Rectangle {
            id: bar
            x: bt.x + bt.width + 20; width: parent.width - x - right.width - 36; height: 12; anchors.verticalCenter: parent.verticalCenter
            color: Theme.input; border.width: 1; border.color: Theme.line
            readonly property real f: root.pl && root.pl.duration > 0 ? root.pl.position / root.pl.duration : 0
            Rectangle { x: 1; y: 1; height: parent.height - 2; width: (parent.width - 2) * bar.f; color: Theme.accent }
            MouseArea { anchors.fill: parent; anchors.margins: -8; cursorShape: Qt.PointingHandCursor
                        onPressed: function (m) { seek(m.x) } onPositionChanged: function (m) { seek(m.x) }
                        function seek(x) { if (root.pl) root.pl.seek(Math.max(0, Math.min(1, (x - 8) / bar.width)) * root.pl.duration) } }
        }
        Row {
            id: right
            anchors.right: parent.right; anchors.rightMargin: 16; anchors.verticalCenter: parent.verticalCenter; spacing: 10
            Text { anchors.verticalCenter: parent.verticalCenter; text: root.pl ? root.t(root.pl.position) + " / " + root.t(root.pl.duration) : ""
                   color: Theme.ink; font.family: Theme.font; font.pixelSize: 13; font.weight: 600 }
            NeoButton { objectName: "mediaClose"; text: "Cerrar"; fontSize: 13; padY: 6; tip: "Volver a Inicio (Esc)"; onClicked: root.stop() }
        }
    }
}
