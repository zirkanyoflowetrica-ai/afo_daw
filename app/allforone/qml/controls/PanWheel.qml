import QtQuick

// Rueda y panel táctil como en cualquier programa de escritorio (REV-01):
//   rueda → arriba/abajo · Mayús+rueda → a los lados · deslizar a los lados en el panel táctil → a los lados
//   Ctrl+rueda → zoom, si la vista lo tiene (`zoom`).
// `sideways`: en una vista que solo crece a lo ancho (el Mezclador) la rueda sola la recorre de lado a lado.
// Si esta vista ya no puede moverse en ese sentido, lo que sobra pasa a `next` (el PanWheel de la vista
// que la contiene), como en un navegador.
// La vista que lo usa va con `interactive: false`: arrastrar el fondo no la mueve (solo la barra y la rueda).
// Es una capa por DEBAJO de todo lo que contiene (z: -1): perillas y faders con su propia rueda van primero.
Item {
    id: pw
    anchors.fill: parent
    z: -1
    // Dentro de un Flickable, QML cuelga sus hijos de su contentItem: la vista es el padre de ese
    property var flick: parent && parent.contentY !== undefined ? parent
                        : parent && parent.parent && parent.parent.contentY !== undefined ? parent.parent : null
    property var next: null
    property bool sideways: false
    property var zoom: null                 // function (pasos) — pasos > 0 acerca
    property real step: 60                  // píxeles por muesca de la rueda

    function room(f, horizontal) {
        return f ? (horizontal ? f.contentWidth - f.width : f.contentHeight - f.height) > 0.5 : false
    }
    // Mueve f lo que pueda y devuelve lo que sobró
    function push(f, horizontal, d) {
        if (!f || d === 0) return d
        var max = Math.max(0, horizontal ? f.contentWidth - f.width : f.contentHeight - f.height)
        var from = horizontal ? f.contentX : f.contentY
        var to = Math.max(0, Math.min(max, from + d))
        if (horizontal) f.contentX = to; else f.contentY = to
        return d - (to - from)
    }
    function scroll(dx, dy, mods) {
        // dx, dy en píxeles de contenido: positivo = la vista avanza (derecha / abajo)
        if (mods & Qt.ControlModifier) {
            if (zoom) zoom((dy || dx) < 0 ? 1 : -1)      // rueda hacia arriba (dy < 0 aquí) acerca
            return
        }
        if (mods & Qt.ShiftModifier && dx === 0) { dx = dy; dy = 0 }
        if (sideways && dx === 0 && room(flick, true)) { dx = dy; dy = 0 }
        var restY = push(flick, false, dy), restX = push(flick, true, dx)
        if (next && (Math.abs(restX) > 0.5 || Math.abs(restY) > 0.5)) next.scroll(restX, restY, mods & ~Qt.ShiftModifier)
    }
    // Cada evento lo atiende uno solo de los dos manejadores: el vertical si trae algo en vertical
    function vertical(e) { return e.angleDelta.y !== 0 || e.pixelDelta.y !== 0 }
    function take(e) {
        var px = e.pixelDelta, dx, dy
        if (px.x !== 0 || px.y !== 0) { dx = -px.x; dy = -px.y }                       // panel táctil: píxel a píxel
        else { dx = -e.angleDelta.x / 120 * step; dy = -e.angleDelta.y / 120 * step }   // rueda: por muescas
        scroll(dx, dy, e.modifiers)
    }
    // Un WheelHandler solo atiende un eje (por defecto el vertical): sin el segundo, la rueda lateral y el
    // deslizar a los lados del panel táctil no hacían nada
    WheelHandler {
        target: null; orientation: Qt.Vertical
        acceptedDevices: PointerDevice.Mouse | PointerDevice.TouchPad
        acceptedModifiers: Qt.KeyboardModifierMask
        onWheel: function (e) { if (pw.vertical(e)) pw.take(e) }
    }
    WheelHandler {
        target: null; orientation: Qt.Horizontal
        acceptedDevices: PointerDevice.Mouse | PointerDevice.TouchPad
        acceptedModifiers: Qt.KeyboardModifierMask
        onWheel: function (e) { if (!pw.vertical(e)) pw.take(e) }
    }
}
