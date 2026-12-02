import QtQuick
import "../theme"
import "../controls"

// Piano roll de las notas con duración propia de la pista (MIDI grabado, importado o de la IA): clic en un
// hueco añade una nota, clic en una nota la borra, arrastrarla la mueve y su borde derecho la alarga. Todo
// va a la rejilla de «Cuantizar». Rueda: alturas; Mayús+rueda: tiempo; Ctrl+rueda: zoom.
Rectangle {
    id: root
    property var seq
    property var t
    readonly property var notes: t && t.midi ? t.midi : []
    readonly property real grid: { var g = seq.qGrid, tri = g.slice(-1) === "T"; return 4 / parseInt(g.split("/")[1]) * (tri ? 2 / 3 : 1) }
    readonly property int rowH: 14
    readonly property int keysW: 44
    property real beatW: 26
    readonly property real endBeat: { var e = 16; notes.forEach(function (n) { e = Math.max(e, n[0] + n[1]) }); return Math.ceil(e / meter + 2) * meter }
    readonly property int meter: seq && seq.studio ? seq.studio.meter : 4
    property string uid: t ? t.uid : ""
    readonly property var names: ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
    function nameOf(p) { return names[p % 12] + (Math.floor(p / 12) - 1) }
    function yOf(p) { return (127 - p) * rowH }
    function snap(b) { return Math.max(0, Math.round(b / grid) * grid) }
    function commit(list) {
        if (!t || t.frozen) { seq.studio.toast("La pista está congelada: descongélala para editar sus notas"); return false }
        seq.studio.history.flush()               // cada edición de notas, un paso del historial
        seq.setMidi(uid, list.slice().sort(function (a, b) { return a[0] - b[0] }))
        return true
    }
    function add(beat, p) {
        if (commit(notes.concat([[Math.floor(beat / grid + 1e-6) * grid, grid, p, 96]]))) seq.previewMidi(t.cfg, p, 0.4)
    }
    function removeAt(i) { commit(notes.filter(function (n, k) { return k !== i })) }
    function change(i, start, len, p) { commit(notes.map(function (n, k) { return k === i ? [start, len, p, n[3]] : n })) }
    function undo() { seq.studio.history.undo() }
    // deja a la vista las notas de la pista
    function center() {
        if (!notes.length) return
        var p = notes.map(function (n) { return n[2] }).sort(function (a, b) { return a - b })[Math.floor(notes.length / 2)]
        flick.contentY = Math.max(0, Math.min(flick.contentHeight - flick.height, yOf(p) - flick.height / 2))
        flick.contentX = Math.max(0, Math.min(flick.contentWidth - flick.width, (notes[0][0] - 1) * beatW))
    }
    onUidChanged: Qt.callLater(center)
    onVisibleChanged: if (visible) Qt.callLater(center)
    Component.onCompleted: Qt.callLater(center)

    color: Theme.screen; border.width: Theme.border; border.color: Theme.line
    clip: true
    Flickable {
        id: flick
        x: root.keysW; y: 1; width: parent.width - root.keysW - 1; height: parent.height - 2
        contentWidth: Math.max(width, root.endBeat * root.beatW); contentHeight: 128 * root.rowH
        clip: true; boundsBehavior: Flickable.StopAtBounds
        Canvas {                                // filas y rejilla: solo lo que se ve
            property var themeNow: Theme.spec; onThemeNowChanged: requestPaint()   // repintar al cambiar el color
            x: flick.contentX; y: flick.contentY; width: flick.width; height: flick.height
            property string k: [x, y, root.beatW, root.grid, root.meter, width, height].join()
            onKChanged: requestPaint()
            onPaint: {
                var c = getContext("2d"); c.reset()
                for (var r = Math.floor(y / root.rowH); r * root.rowH < y + height && r < 128; r++) {
                    var p = 127 - r
                    if (root.names[p % 12].length > 1) { c.fillStyle = "rgba(0,0,0,0.3)"; c.fillRect(0, r * root.rowH - y, width, root.rowH) }
                    if (p % 12 === 0) { c.fillStyle = "rgba(255,255,255,0.22)"; c.fillRect(0, (r + 1) * root.rowH - y - 1, width, 1) }
                }
                var g = root.grid * root.beatW >= 7 ? root.grid : 1
                for (var b = Math.floor(x / root.beatW / g); b * g * root.beatW < x + width; b++) {
                    var q = b * g, bar = Math.abs(q / root.meter - Math.round(q / root.meter)) < 1e-6, bt = Math.abs(q - Math.round(q)) < 1e-6
                    c.fillStyle = "rgba(255,255,255," + (bar ? 0.4 : bt ? 0.16 : 0.07) + ")"
                    c.fillRect(Math.round(q * root.beatW - x), 0, 1, height)
                }
            }
        }
        MouseArea {
            width: flick.contentWidth; height: flick.contentHeight
            onClicked: function (m) { root.add(m.x / root.beatW, 127 - Math.floor(m.y / root.rowH)) }
            onWheel: function (w) {
                var d = w.angleDelta.y || w.angleDelta.x
                if (w.modifiers & Qt.ControlModifier) {
                    var at = w.x / root.beatW, off = w.x - flick.contentX
                    root.beatW = Math.max(6, Math.min(120, root.beatW * (d > 0 ? 1.2 : 1 / 1.2)))
                    flick.contentX = Math.max(0, Math.min(flick.contentWidth - flick.width, at * root.beatW - off))
                } else if (w.modifiers & Qt.ShiftModifier)
                    flick.contentX = Math.max(0, Math.min(flick.contentWidth - flick.width, flick.contentX - d))
                else flick.contentY = Math.max(0, Math.min(flick.contentHeight - flick.height, flick.contentY - d / 2))
            }
        }
        Repeater {
            model: root.notes
            Rectangle {
                id: nt
                objectName: "midiNote_" + index
                required property var modelData
                required property int index
                property real dBeat: 0
                property real dLen: 0
                property int dPitch: 0
                x: (modelData[0] + dBeat) * root.beatW; y: root.yOf(modelData[2] + dPitch) + 1
                width: Math.max(5, (modelData[1] + dLen) * root.beatW - 1); height: root.rowH - 2
                radius: 2; color: Theme.accent; border.width: nm.containsMouse ? 2 : 1; border.color: nm.containsMouse ? Theme.ink : Theme.line
                opacity: 0.55 + 0.45 * modelData[3] / 127
                MouseArea {
                    id: nm
                    anchors.fill: parent; hoverEnabled: true; preventStealing: true
                    property point p0
                    property bool edge: false
                    property bool moved: false
                    cursorShape: edge || (containsMouse && width > 12 && mouseX > width - 6) ? Qt.SizeHorCursor : Qt.PointingHandCursor
                    onPressed: function (m) { p0 = mapToItem(root, m.x, m.y); edge = width > 12 && m.x > width - 6; moved = false }
                    onPositionChanged: function (m) {
                        if (!pressed) return
                        var q = mapToItem(root, m.x, m.y), dx = q.x - p0.x, dy = q.y - p0.y
                        if (!moved && Math.abs(dx) + Math.abs(dy) < 5) return
                        moved = true
                        var n = nt.modelData
                        if (edge) nt.dLen = Math.max(root.grid, root.snap(n[0] + n[1] + dx / root.beatW) - n[0]) - n[1]
                        else {
                            nt.dBeat = root.snap(n[0] + dx / root.beatW) - n[0]
                            nt.dPitch = Math.max(-n[2], Math.min(127 - n[2], -Math.round(dy / root.rowH)))
                        }
                    }
                    onReleased: {
                        var n = nt.modelData
                        if (!moved) root.removeAt(nt.index)
                        else if (nt.dBeat || nt.dLen || nt.dPitch) root.change(nt.index, n[0] + nt.dBeat, n[1] + nt.dLen, n[2] + nt.dPitch)
                    }
                }
            }
        }
        Rectangle {                             // cursor del transporte
            x: root.seq.studio.posSec * root.seq.studio.bpm / 60 * root.beatW; width: 2; height: flick.contentHeight
            color: Theme.accent; opacity: 0.8
        }
    }
    Item {                                      // teclas: los nombres de las alturas visibles
        objectName: "scrollClip"                // se desplaza con la rejilla: una fila a medias en el borde es normal
        x: 1; y: 1; width: root.keysW - 1; height: flick.height; clip: true
        Repeater {
            model: Math.ceil(flick.height / root.rowH) + 1
            Item {
                required property int index
                readonly property int p: 127 - Math.floor(flick.contentY / root.rowH) - index
                y: root.yOf(p) - flick.contentY; width: root.keysW; height: root.rowH; visible: p >= 0
                Text { x: 4; anchors.verticalCenter: parent.verticalCenter; text: parent.p >= 0 ? root.nameOf(parent.p) : ""
                       color: Theme.screenDim; font.family: Theme.font; font.pixelSize: 11; font.weight: parent.p % 12 === 0 ? 800 : 500 }
            }
        }
    }
    Rectangle { x: root.keysW; width: 1; height: parent.height; color: Theme.screenLine }
}
