.pragma library

function same(a, b) { return a.kind === b.kind && a.uid === b.uid && a.index === b.index && a.param === b.param && a.act === b.act }

// ¿El controlador toma el control? pos = dónde está en pantalla; now/was = el controlador ahora y antes (was < 0: primera
// vez); sent = lo último que se puso desde el controlador. Sí si sigue donde lo dejó, si lo alcanza o si lo cruza.
function takes(pos, now, was, sent) {
    if (sent !== undefined && Math.abs(sent - pos) < 0.02) return true
    if (Math.abs(now - pos) < 0.03) return true
    return was >= 0 && (was - pos) * (now - pos) < 0
}
