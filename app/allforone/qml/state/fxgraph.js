.pragma library

// Colores de las lecturas (los pone el tema: Theme.lcd / Theme.lcdSoft antes de dibujar)
var pal = { lcd: "", soft: "", bg: "", curve: "", dim: "", peak: "" }
// «#rrggbb» + transparencia → «rgba(…)» (para rellenos del color de la curva)
function alpha(c, a) {
    var h = String(c).replace("#", "")
    if (h.length === 8) h = h.slice(2)
    return "rgba(" + parseInt(h.slice(0, 2), 16) + "," + parseInt(h.slice(2, 4), 16) + "," + parseInt(h.slice(4, 6), 16) + "," + a + ")"
}
function setPalette(lcd, soft, bg, curve, dim, peak) {
    pal = { lcd: String(lcd), soft: String(soft), bg: String(bg || ""), curve: String(curve || lcd),
            dim: String(dim || soft), peak: String(peak || lcd) }
}
// Mini gráficas de las tarjetas del rack: se calculan con los MISMOS valores y fórmulas que usa el
// motor (biquads RBJ de native/src/fx/FxDsp.h, curvas del Saturator, ley del compresor). No miden
// audio: muestran lo que el efecto hará con esos parámetros.

var SR = 48000

function v(fx, desc, id) {
    for (var i = 0; i < desc.params.length; i++) if (desc.params[i].id === id) return fx.values[i] !== undefined ? fx.values[i] : desc.params[i].def
    return 0
}

// Respuesta compleja [re, im] de un paso banda / bajo / alto RBJ (para el Dynamic EQ: x + (g − 1)·banda)
function biquadC(type, freq, q) {
    freq = Math.min(Math.max(freq, 5), SR * 0.49); q = Math.max(0.025, q)
    var w = 2 * Math.PI * freq / SR, c = Math.cos(w), s = Math.sin(w), al = s / (2 * q)
    var n0, n1, n2, d0 = 1 + al, d1 = -2 * c, d2 = 1 - al
    if (type === "lp") { n0 = (1 - c) / 2; n1 = 1 - c; n2 = n0 }
    else if (type === "hp") { n0 = (1 + c) / 2; n1 = -(1 + c); n2 = n0 }
    else { n0 = al; n1 = 0; n2 = -al }
    return function (f) {
        var ww = 2 * Math.PI * f / SR, c1 = Math.cos(ww), s1 = Math.sin(ww), c2 = Math.cos(2 * ww), s2 = Math.sin(2 * ww)
        var nr = n0 + n1 * c1 + n2 * c2, ni = -(n1 * s1 + n2 * s2), dr = d0 + d1 * c1 + d2 * c2, di = -(d1 * s1 + d2 * s2)
        var den = dr * dr + di * di
        return [(nr * dr + ni * di) / den, (ni * dr - nr * di) / den]
    }
}

// Curva del Dynamic EQ con la ganancia g (dB) de cada banda
function dynEqCurve(fx, d, gains) {
    var kinds = ["", "bp", "lp", "hp"], parts = []
    for (var b = 1; b <= 3; b++) {
        var t = Math.round(v(fx, d, "type" + b))
        if (t > 0) parts.push([biquadC(kinds[t], v(fx, d, "freq" + b), t === 1 ? v(fx, d, "q" + b) : 0.7071), Math.pow(10, gains[b - 1] / 20) - 1])
    }
    return function (f) {
        var re = 1, im = 0
        for (var i = 0; i < parts.length; i++) { var h = parts[i][0](f); re += parts[i][1] * h[0]; im += parts[i][1] * h[1] }
        return 10 * Math.log(re * re + im * im) / Math.LN10
    }
}

// Coeficientes RBJ como FxDsp.h → magnitud en dB a la frecuencia f
function biquad(type, freq, q, gainDb) {
    freq = Math.min(Math.max(freq, 5), SR * 0.49); q = Math.max(0.025, q)
    var A = Math.pow(10, gainDb / 40), w = 2 * Math.PI * freq / SR, c = Math.cos(w), s = Math.sin(w), al = s / (2 * q)
    var n0, n1, n2, d0, d1, d2, sq
    if (type === "lp") { n0 = (1 - c) / 2; n1 = 1 - c; n2 = n0; d0 = 1 + al; d1 = -2 * c; d2 = 1 - al }
    else if (type === "hp") { n0 = (1 + c) / 2; n1 = -(1 + c); n2 = n0; d0 = 1 + al; d1 = -2 * c; d2 = 1 - al }
    else if (type === "bp") { n0 = al; n1 = 0; n2 = -al; d0 = 1 + al; d1 = -2 * c; d2 = 1 - al }
    else if (type === "bell") { n0 = 1 + al * A; n1 = -2 * c; n2 = 1 - al * A; d0 = 1 + al / A; d1 = -2 * c; d2 = 1 - al / A }
    else if (type === "ls") {
        sq = 2 * Math.sqrt(A) * al
        n0 = A * ((A + 1) - (A - 1) * c + sq); n1 = 2 * A * ((A - 1) - (A + 1) * c); n2 = A * ((A + 1) - (A - 1) * c - sq)
        d0 = (A + 1) + (A - 1) * c + sq; d1 = -2 * ((A - 1) + (A + 1) * c); d2 = (A + 1) + (A - 1) * c - sq
    } else {
        sq = 2 * Math.sqrt(A) * al
        n0 = A * ((A + 1) + (A - 1) * c + sq); n1 = -2 * A * ((A - 1) + (A + 1) * c); n2 = A * ((A + 1) + (A - 1) * c - sq)
        d0 = (A + 1) - (A - 1) * c + sq; d1 = 2 * ((A - 1) - (A + 1) * c); d2 = (A + 1) - (A - 1) * c - sq
    }
    return function (f) {
        var ww = 2 * Math.PI * f / SR, c1 = Math.cos(ww), s1 = Math.sin(ww), c2 = Math.cos(2 * ww), s2 = Math.sin(2 * ww)
        var nr = n0 + n1 * c1 + n2 * c2, ni = -(n1 * s1 + n2 * s2), dr = d0 + d1 * c1 + d2 * c2, di = -(d1 * s1 + d2 * s2)
        return 10 * Math.log((nr * nr + ni * ni) / (dr * dr + di * di)) / Math.LN10
    }
}

function eqFilters(fx, d) {
    var f = [], hp = v(fx, d, "hpf"), lp = v(fx, d, "lpf")
    if (hp > 20.5) { f.push(biquad("hp", hp, 0.7071, 0)); if (v(fx, d, "hpfSlope") > 0.5) f.push(biquad("hp", hp, 0.7071, 0)) }
    f.push(biquad("ls", v(fx, d, "lowFreq"), 0.7071, v(fx, d, "lowGain")))
    f.push(biquad("bell", v(fx, d, "mid1Freq"), v(fx, d, "mid1Q"), v(fx, d, "mid1Gain")))
    f.push(biquad("bell", v(fx, d, "mid2Freq"), v(fx, d, "mid2Q"), v(fx, d, "mid2Gain")))
    f.push(biquad("hs", v(fx, d, "highFreq"), 0.7071, v(fx, d, "highGain")))
    if (lp < 19900) f.push(biquad("lp", lp, 0.7071, 0))
    return f
}

function stripFilters(fx, d) {
    var f = []
    if (v(fx, d, "hpf") > 20.5) f.push(biquad("hp", v(fx, d, "hpf"), 0.7071, 0))
    f.push(biquad("ls", 100, 0.7071, v(fx, d, "lowGain")))
    f.push(biquad("bell", v(fx, d, "midFreq"), 1, v(fx, d, "midGain")))
    f.push(biquad("hs", 8000, 0.7071, v(fx, d, "highGain")))
    return f
}

// Fondo con rejilla; devuelve los colores
function frame(ctx, w, h, vlines, hlines) {
    ctx.reset()
    ctx.fillStyle = pal.bg; ctx.fillRect(0, 0, w, h)
    ctx.strokeStyle = "rgba(255,255,255,0.09)"; ctx.lineWidth = 1
    for (var i = 0; i < vlines.length; i++) { ctx.beginPath(); ctx.moveTo(vlines[i], 0); ctx.lineTo(vlines[i], h); ctx.stroke() }
    for (var j = 0; j < hlines.length; j++) { ctx.beginPath(); ctx.moveTo(0, hlines[j]); ctx.lineTo(w, hlines[j]); ctx.stroke() }
}

function logX(f, w) { return w * Math.log(f / 20) / Math.log(1000) }

function response(ctx, w, h, filters, range, color) {
    frame(ctx, w, h, [100, 1000, 10000].map(function (f) { return logX(f, w) }), [h / 2])
    ctx.beginPath()
    for (var x = 0; x <= w; x += 2) {
        var f = 20 * Math.pow(1000, x / w), db = 0
        for (var i = 0; i < filters.length; i++) db += filters[i](f)
        var y = h / 2 - (h / 2 - 3) * Math.max(-1, Math.min(1, db / range))
        if (x) ctx.lineTo(x, y); else ctx.moveTo(x, y)
    }
    ctx.strokeStyle = color; ctx.lineWidth = 2; ctx.stroke()
}

// Curva de transferencia entrada → salida (dB, de −60 a 0)
function transfer(ctx, w, h, fn, color) {
    var lines = [], k
    for (k = 1; k < 4; k++) lines.push(w * k / 4)
    frame(ctx, w, h, lines, lines.map(function (x) { return h * x / w }))
    ctx.strokeStyle = "rgba(255,255,255,0.18)"; ctx.beginPath(); ctx.moveTo(0, h); ctx.lineTo(w, 0); ctx.stroke()
    ctx.beginPath()
    for (var x = 0; x <= w; x += 2) {
        var inDb = -60 + 60 * x / w, out = fn(inDb)
        var y = h - h * Math.max(0, Math.min(1, (out + 60) / 60))
        if (x) ctx.lineTo(x, y); else ctx.moveTo(x, y)
    }
    ctx.strokeStyle = color; ctx.lineWidth = 2; ctx.stroke()
}

function compCurve(thr, ratio, knee, makeup) {
    return function (x) {
        var over = x - thr, y
        if (knee > 0 && Math.abs(over) <= knee / 2) y = x + (1 / ratio - 1) * Math.pow(over + knee / 2, 2) / (2 * knee)
        else y = over > 0 ? thr + over / ratio : x
        return y + makeup
    }
}

var NOTES = ["Do", "Do#", "Re", "Re#", "Mi", "Fa", "Fa#", "Sol", "Sol#", "La", "La#", "Si"]
var MASKS = [0xFFF, 0xAB5, 0x5AD, 0x9AD, 0x295, 0x4A9]          // escalas del AF-63 (los mismos 12 bits que el motor)
function noteName(m) { if (!(m > 0)) return "—"; var n = Math.round(m); return NOTES[((n % 12) + 12) % 12] + (Math.floor(n / 12) - 1) }

// Afinador (AF-63): nota cantada → destino, desafinación, línea de tono y teclado de la escala
function drawTune(ctx, w, h, fx, d, live) {
    var det = live && live[2] > 0 ? live[2] : 0, tgt = live && live[3] > 0 ? live[3] : 0, corr = live && live[4] ? live[4] : 0
    var hist = live && live[5] ? live[5] : [], on = !!(live && live[6]) && det > 0
    var key = Math.round(v(fx, d, "key")), mask = MASKS[Math.round(v(fx, d, "scale"))] || 0xFFF
    function inScale(pc) { return (mask >> ((((pc - key) % 12) + 12) % 12)) & 1 }
    frame(ctx, w, h, [], [])
    var kh = 18, side = 64, top = 4, gh = h - kh - 4                // alto del teclado, ancho de las notas
    // teclado: las 12 notas; las de la escala, encendidas
    var cw = w / 12
    for (var i = 0; i < 12; i++) {
        var sung = on && ((Math.round(det) % 12) + 12) % 12 === i, want = on && ((Math.round(tgt) % 12) + 12) % 12 === i
        ctx.fillStyle = want ? pal.curve : sung ? pal.peak : inScale(i) ? alpha(pal.lcd, 0.28) : "rgba(255,255,255,0.05)"
        ctx.fillRect(i * cw + 1, h - kh, cw - 2, kh - 1)
        if (inScale(i) || sung) {
            ctx.fillStyle = want || sung ? pal.bg : pal.lcd
            ctx.font = (i === key ? "bold " : "") + "11px sans-serif"; ctx.textAlign = "center"
            ctx.fillText(NOTES[i], i * cw + cw / 2, h - 5)
        }
    }
    // izquierda: lo que se canta; derecha: a dónde va
    function note(x, title, big, small, color) {
        ctx.textAlign = "center"; ctx.fillStyle = pal.soft; ctx.font = "11px sans-serif"
        ctx.fillText(title, x, top + 11)
        ctx.fillStyle = color; ctx.font = "bold 22px sans-serif"
        ctx.fillText(big, x, top + 35)
        ctx.fillStyle = pal.soft; ctx.font = "11px sans-serif"
        ctx.fillText(small, x, top + 51)
    }
    var off = on ? Math.round((det - tgt) * 100) : 0
    note(side / 2, "Nota", on ? noteName(det) : "—", on ? (off > 0 ? "+" : "") + off + " c" : "", on ? (Math.abs(off) > 25 ? pal.peak : pal.lcd) : pal.soft)
    note(w - side / 2, "Destino", on ? noteName(tgt) : "—", on ? (corr > 0 ? "+" : "") + Math.round(corr) + " c" : "", on ? pal.curve : pal.soft)
    // centro: línea de tono (lo cantado y el destino) sobre las notas de la escala
    var x0 = side, x1 = w - side, gw = x1 - x0, g0 = top, g1 = gh
    var lo = 1e9, hi = -1e9, k
    for (k = 0; k < hist.length; k++) if (hist[k][0] > 0) {
        lo = Math.min(lo, hist[k][0], hist[k][1] || hist[k][0]); hi = Math.max(hi, hist[k][0], hist[k][1] || 0)
    }
    if (hi < 0) { lo = 60 + key - 4; hi = 60 + key + 4 }
    var mid = Math.round((lo + hi) / 2), span = Math.max(8, Math.ceil(hi - lo) + 2), t1 = mid + span / 2
    function Y(m) { return g0 + (g1 - g0) * (t1 - m) / span }
    for (var n = Math.ceil(t1 - span); n <= t1; n++) if (inScale(((n % 12) + 12) % 12)) {
        ctx.fillStyle = "rgba(255,255,255,0.10)"; ctx.fillRect(x0, Y(n) - 0.5, gw, 1)
    }
    function line(idx, color, lw) {
        ctx.beginPath(); var pen = false
        for (var q = 0; q < hist.length; q++) {
            var val = hist[q][idx]
            if (!(val > 0)) { pen = false; continue }
            var px = x1 - (hist.length - 1 - q) * gw / 79, py = Y(val)
            if (pen) ctx.lineTo(px, py); else ctx.moveTo(px, py)
            pen = true
        }
        ctx.strokeStyle = color; ctx.lineWidth = lw; ctx.stroke()
    }
    line(1, pal.curve, 3)
    line(0, pal.lcd, 1.5)
    if (!hist.length) {
        ctx.textAlign = "center"; ctx.fillStyle = pal.soft; ctx.font = "12px sans-serif"
        ctx.fillText("Dale a reproducir", x0 + gw / 2, (g0 + g1) / 2 + 4)
    }
    ctx.textAlign = "left"
}

function draw(ctx, w, h, fx, d, live) {
    var key = fx.key
    if (key === "tune") return drawTune(ctx, w, h, fx, d, live)
    if (key === "eq") return response(ctx, w, h, eqFilters(fx, d), 18, pal.soft)
    if (key === "strip") return response(ctx, w, h, stripFilters(fx, d), 18, pal.soft)
    if (key === "deesser") {
        var depth = v(fx, d, "range"), bp = biquad("bp", v(fx, d, "freq"), v(fx, d, "q"), 0)
        // Banda vigilada y la reducción máxima que puede aplicar (range) sobre ella
        return response(ctx, w, h, [function (f) { var g = Math.pow(10, bp(f) / 20); return 20 * Math.log(1 + (Math.pow(10, depth / 20) - 1) * g) / Math.LN10 }], 18, pal.soft)
    }
    if (key === "compressor")
        return transfer(ctx, w, h, compCurve(v(fx, d, "threshold"), v(fx, d, "ratio"), v(fx, d, "knee"), v(fx, d, "makeup")), pal.curve)
    if (key === "gate") {
        var thr = v(fx, d, "threshold"), range = v(fx, d, "range")
        return transfer(ctx, w, h, function (x) { return x < thr ? x + range : x }, pal.curve)
    }
    if (key === "saturator") {
        var c = Math.round(v(fx, d, "character")), g = Math.pow(10, v(fx, d, "drive") / 20), mix = v(fx, d, "mix") / 100
        frame(ctx, w, h, [w / 2], [h / 2])
        ctx.beginPath()
        for (var x = 0; x <= w; x += 2) {
            var t = -1.5 + 3 * x / w, s = g * t
            var y0 = c === 0 ? Math.tanh(s) : c === 1 ? s / Math.sqrt(1 + s * s) : Math.max(-1, Math.min(1, s))
            var y = (1 - mix) * Math.max(-1, Math.min(1, t)) + mix * y0
            if (x) ctx.lineTo(x, h / 2 - (h / 2 - 3) * y); else ctx.moveTo(x, h / 2 - (h / 2 - 3) * y)
        }
        ctx.strokeStyle = pal.soft; ctx.lineWidth = 2; ctx.stroke()
        return
    }
    if (key === "delay") {
        // Repeticiones en 2 s: el tiempo real lo informa el motor (medidor «tiempo ms», sigue al tempo)
        var ms = live && live.length > 2 && live[2] > 0 ? live[2] : v(fx, d, "time"), fb = v(fx, d, "feedback") / 100, wet = v(fx, d, "mix") / 100
        frame(ctx, w, h, [], [h - 2])
        var a = wet, n = 0
        for (var tt = ms; tt < 2000 && a > 0.01 && n < 40; tt += ms, n++) {
            var bx = w * tt / 2000, bh = (h - 6) * a
            ctx.fillStyle = v(fx, d, "pingpong") > 0.5 && n % 2 ? pal.soft : pal.lcd
            ctx.fillRect(bx - 2, h - 2 - bh, 4, bh)
            a *= fb
        }
        ctx.fillStyle = pal.curve; ctx.fillRect(0, 2, 4, h - 4)
        return
    }
    if (key === "multitap") {
        // Los ecos en 2 s con el nivel de la forma elegida; los de la derecha en el otro tono
        var gap = live && live.length > 2 && live[2] > 0 ? live[2] : v(fx, d, "time"), taps = Math.round(v(fx, d, "taps")) + 1
        var shape = Math.round(v(fx, d, "shape")), dec = v(fx, d, "decay") / 100, wetM = v(fx, d, "mix") / 100, spr = v(fx, d, "spread")
        frame(ctx, w, h, [], [h - 2])
        for (var k = 0; k < taps; k++) {
            var e = shape === 0 ? k : shape === 1 ? taps - 1 - k : 0, gx = w * gap * (k + 1) / 2000
            if (gx > w) break
            var gh = (h - 6) * wetM * Math.pow(dec, e)
            ctx.fillStyle = spr > 0 && k % 2 ? pal.soft : pal.lcd
            ctx.fillRect(gx - 2, h - 2 - gh, 4, gh)
        }
        ctx.fillStyle = pal.curve; ctx.fillRect(0, 2, 4, h - 4)
        return
    }
    if (key === "trancegate") {
        // Los 16 pasos del patrón: la parte abierta de cada uno y, al sonar, el paso actual (lo dice el motor)
        var pats = ["1111111111111111", "1010101010101010", "1000100010001000", "1011011010110110",
                    "1011101110111011", "0010001000100010", "1001001010010010", "0110011001100110"]
        var pat = pats[Math.max(0, Math.min(7, Math.round(v(fx, d, "pattern"))))], len = v(fx, d, "length") / 100
        var depthT = v(fx, d, "depth") / 100, alt = v(fx, d, "stereo") > 0.5, cur = live && live.length > 2 ? live[2] - 1 : -1
        var sw = w / 16
        frame(ctx, w, h, [w / 4, w / 2, w * 3 / 4], [])
        for (var s = 0; s < 16; s++) {
            if (s === cur) { ctx.fillStyle = alpha(pal.curve, 0.25); ctx.fillRect(s * sw, 0, sw, h) }
            var floorH = (h - 4) * (1 - depthT)
            ctx.fillStyle = pal.soft; ctx.fillRect(s * sw + 1, h - 2 - floorH, sw - 2, floorH)
            if (pat[s] !== "1") continue
            ctx.fillStyle = alt && s % 2 ? pal.soft : pal.lcd
            ctx.fillRect(s * sw + 1, 3, Math.max(2, (sw - 2) * len), h - 5)
        }
        return
    }
    if (key === "granular") {
        // De dónde salen los granos (2 s hacia atrás desde «ahora», a la izquierda): la franja
        // distancia…distancia+dispersión, y la forma de un grano (Hann) de su tamaño; la parte
        // que suena al revés en el otro tono. Con el motor sonando, cuántos granos hay a la vez
        var dist = v(fx, d, "distance"), spray = v(fx, d, "spray"), size = v(fx, d, "size"), rev = v(fx, d, "reverse") / 100
        frame(ctx, w, h, [w * 0.25, w * 0.5, w * 0.75], [h - 2])
        var x0 = w * Math.min(1, dist / 2000), x1 = w * Math.min(1, (dist + spray + size) / 2000)
        ctx.fillStyle = alpha(pal.curve, 0.25); ctx.fillRect(x0, 2, Math.max(2, x1 - x0), h - 4)
        var gw = Math.max(4, w * size / 2000), live2 = live && live.length > 2 ? live[2] : 0
        ctx.beginPath()
        for (var gi = 0; gi <= 40; gi++) {
            var gs = Math.sin(Math.PI * gi / 40)
            var gpx = x0 + gw * gi / 40, gpy = h - 2 - (h - 8) * gs * gs
            if (gi) ctx.lineTo(gpx, gpy); else ctx.moveTo(gpx, gpy)
        }
        ctx.strokeStyle = pal.lcd; ctx.lineWidth = 2; ctx.stroke()
        if (rev > 0) { ctx.fillStyle = pal.soft; ctx.fillRect(x0, h - 6, gw * rev, 4) }
        if (v(fx, d, "freeze") > 0.5) { ctx.fillStyle = pal.curve; ctx.fillRect(0, 2, 4, h - 4) }
        if (live2 > 0) { ctx.fillStyle = pal.lcd; for (var gk = 0; gk < live2; gk++) ctx.fillRect(w - 6 - gk * 5, 4, 3, 8) }
        return
    }
    if (key === "spectral") {
        // Lo que hace el modo sobre un ejemplo (armónicos de 220 Hz, -6 dB por armónico) en escala
        // logarítmica; Puerta dibuja su umbral y Desplazar mueve todas las rayas los mismos Hz
        var mode = Math.round(v(fx, d, "mode")), amt = v(fx, d, "amount") / 100, sh = v(fx, d, "shift"), thrS = v(fx, d, "threshold")
        frame(ctx, w, h, [100, 1000, 10000].map(function (f) { return logX(f, w) }), [])
        for (var hk = 1; hk <= 40; hk++) {
            var f0 = mode === 1 ? 93.75 * Math.round(220 * hk / 93.75) : 220 * hk
            var fs = f0 + sh
            if (fs < 20 || fs > 20000) continue
            var lvl = -6 * Math.log(hk) / Math.LN2 - 6, sx = logX(fs, w)
            if (mode === 3 && lvl < thrS) continue
            var bh2 = (h - 4) * Math.max(0, 1 + lvl / 90), bwid = mode === 0 ? 2 + 6 * amt : 2
            ctx.fillStyle = mode === 2 ? pal.soft : pal.lcd
            ctx.fillRect(sx - bwid / 2, h - 2 - bh2, bwid, bh2)
        }
        if (mode === 3) { ctx.fillStyle = pal.curve; ctx.fillRect(0, h - 2 - (h - 4) * (1 + thrS / 90), w, 2) }
        if (mode === 4) { ctx.fillStyle = pal.curve; ctx.fillRect(0, 2, 4, h - 4) }
        return
    }
    if (key === "space" || key === "shimmer" || key === "textureverb" || key === "infinity") {
        // Curva de caída (RT60). Infinity congelada no cae: línea plana
        var pre = v(fx, d, "predelay"), dec = key === "infinity" && v(fx, d, "freeze") > 0.5 ? 1e6 : Math.max(0.1, v(fx, d, "decay")), wetS = v(fx, d, "mix") / 100, span = Math.max(1, dec * 1.3)
        frame(ctx, w, h, [w * 0.25, w * 0.5, w * 0.75], [])
        ctx.beginPath(); ctx.moveTo(0, h)
        for (var x2 = 0; x2 <= w; x2 += 2) {
            var ts = span * x2 / w, env = ts < pre / 1000 ? 0 : Math.pow(10, -3 * (ts - pre / 1000) / dec)
            ctx.lineTo(x2, h - (h - 4) * env * Math.max(0.15, wetS))
        }
        ctx.lineTo(w, h); ctx.closePath()
        ctx.fillStyle = alpha(pal.curve, 0.35); ctx.fill()
        ctx.strokeStyle = pal.curve; ctx.lineWidth = 2; ctx.stroke()
        return
    }
    if (key === "dyneq") {
        // Claro: la curva con cada banda en su rango (lo más que hará); fuerte: lo que hace ahora (lecturas del motor)
        var full = [v(fx, d, "range1"), v(fx, d, "range2"), v(fx, d, "range3")]
        var now = live && live.length > 4 ? [live[2], live[3], live[4]] : [0, 0, 0]
        frame(ctx, w, h, [100, 1000, 10000].map(function (f) { return logX(f, w) }), [h / 2])
        var curves = [[dynEqCurve(fx, d, full), pal.soft], [dynEqCurve(fx, d, now), pal.lcd]]
        for (var ci = 0; ci < 2; ci++) {
            ctx.beginPath()
            for (var ex = 0; ex <= w; ex += 2) {
                var ey = h / 2 - (h / 2 - 3) * Math.max(-1, Math.min(1, curves[ci][0](20 * Math.pow(1000, ex / w)) / 24))
                if (ex) ctx.lineTo(ex, ey); else ctx.moveTo(ex, ey)
            }
            ctx.strokeStyle = curves[ci][1]; ctx.lineWidth = 2; ctx.stroke()
        }
        return
    }
    if (key === "denoise") {
        // Ganancia frente al nivel sobre el suelo de ruido: por debajo de la sensibilidad baja hasta la reducción
        var red = v(fx, d, "reduction"), sens = v(fx, d, "sensitivity"), kk = Math.pow(10, sens / 10), gmin = Math.pow(10, -red / 20)
        frame(ctx, w, h, [w / 2], [h / 2])
        ctx.beginPath()
        for (var nx = 0; nx <= w; nx += 2) {
            var over = -10 + 50 * nx / w, gg = Math.max(gmin, 1 - kk / Math.pow(10, over / 10))
            var ny = h - 2 - (h - 4) * (1 + Math.max(-40, 20 * Math.log(gg) / Math.LN10) / 40)
            if (nx) ctx.lineTo(nx, ny); else ctx.moveTo(nx, ny)
        }
        ctx.strokeStyle = pal.lcd; ctx.lineWidth = 2; ctx.stroke()
        if (live && live.length > 3) { ctx.fillStyle = pal.soft; ctx.fillRect(0, h - 6, w * Math.min(1, -live[3] / 40), 4) }
        return
    }
    if (key === "harmonizer") {
        // Dónde suena cada voz respecto a la nota cantada (raya central), ±12 semitonos. En la escala, con
        // la voz sonando, usa la nota real que elige el motor; si no, el intervalo nominal (3ª = 4 st)
        var semis = [0, 4, -4, 5, -5, 7, -7, 9, -9, 12, -12]
        frame(ctx, w, h, [], [h / 2])
        var det = live && live.length > 4 ? live[2] : 0
        ctx.font = "11px sans-serif"
        for (var hv = 0; hv < 2; hv++) {
            var ivx = Math.round(v(fx, d, hv ? "voice2" : "voice1"))
            if (!ivx) continue
            var tg = live && live.length > 4 ? live[3 + hv] : 0
            var st = det > 0 && tg > 0 ? tg - det : semis[ivx]
            var hy = h / 2 - (h / 2 - 6) * Math.max(-1, Math.min(1, st / 12))
            var lvlH = Math.pow(10, v(fx, d, hv ? "level2" : "level1") / 20)
            var hx = w / 2 + (w / 2 - 30) * v(fx, d, hv ? "pan2" : "pan1") / 100
            ctx.fillStyle = hv ? pal.soft : pal.lcd
            ctx.fillRect(hx - 14, hy - 3, 28 * Math.min(1.5, lvlH) + 2, 6)
            ctx.fillText(String(hv + 1), hx - 24, hy + 4)
        }
        ctx.fillStyle = pal.lcd; ctx.globalAlpha = v(fx, d, "dry") / 100 * 0.8 + 0.2
        ctx.fillRect(w / 2 - 14, h / 2 - 1, 28, 3); ctx.globalAlpha = 1
        return
    }
    if (key === "doubler") {
        // Retardo de cada copia (0–120 ms) con el margen que recorre por la variación; a la altura de su lado
        var nvD = Math.round(v(fx, d, "voices")), sep = v(fx, d, "separation"), varD = v(fx, d, "variation") / 100
        var spr = v(fx, d, "spread") / 100
        frame(ctx, w, h, [w * 25 / 120, w * 50 / 120, w * 75 / 120, w * 100 / 120], [h / 2])
        ctx.fillStyle = pal.lcd; ctx.fillRect(0, h / 2 - 2, 3, 4)
        for (var dk = 0; dk < nvD; dk++) {
            var base = sep * (1 + 0.45 * dk), span2 = (base - 10) * 0.35 * varD
            var side = (dk % 2 ? 1 : -1) * (1 - 0.35 * Math.floor(dk / 2)) * spr
            var dy = h / 2 + side * (h / 2 - 8)
            ctx.fillStyle = pal.soft; ctx.fillRect(w * (base - span2) / 120, dy - 3, Math.max(2, w * 2 * span2 / 120), 6)
            ctx.fillStyle = pal.lcd; ctx.fillRect(w * base / 120 - 1, dy - 5, 3, 10)
        }
        return
    }
    if (key === "fxlab") {
        // Cuánto suena cada rama (cruce A↔B por igual potencia, nivel) y el seco, en barras
        var c = v(fx, d, "cross") / 100
        var gA = Math.min(1, Math.SQRT2 * Math.cos(c * Math.PI / 2)) * Math.pow(10, v(fx, d, "levelA") / 20)
        var gB = Math.min(1, Math.SQRT2 * Math.sin(c * Math.PI / 2)) * Math.pow(10, v(fx, d, "levelB") / 20)
        var bars = [["A", gA], ["B", gB], ["seco", v(fx, d, "dry") / 100]]
        frame(ctx, w, h, [], [h / 2])
        ctx.font = "11px sans-serif"
        for (var bi = 0; bi < 3; bi++) {
            var bw = (w - 16) / 3, bx = 4 + bi * (bw + 4), bhh = (h - 18) * Math.min(2, bars[bi][1]) / 2
            ctx.fillStyle = bi === 2 ? pal.soft : pal.lcd
            ctx.fillRect(bx, h - 14 - Math.min(h - 18, bhh), bw, Math.min(h - 18, bhh))
            ctx.fillStyle = pal.lcd; ctx.fillText(bars[bi][0], bx + 2, h - 3)
        }
        return
    }
    if (key === "fxlab_b" || key === "fxlab_end") {         // separadores del FX Lab: sin pantalla propia
        frame(ctx, w, h, [], [])
        ctx.fillStyle = pal.lcd; ctx.font = "11px sans-serif"
        ctx.fillText(key === "fxlab_b" ? "← rama A · rama B →" : "mezcla A + B + seco", 6, h / 2 + 4)
        return
    }
    if (key === "analyzer" && live && live.length > 1) {
        frame(ctx, w, h, [100, 1000, 10000].map(function (f) { return logX(f, w) }), [])
        ctx.beginPath()
        for (var i = 0; i < live.length; i++) {
            var lx = w * i / (live.length - 1), ly = h * Math.min(1, Math.max(0, -live[i] / 90))
            if (i) ctx.lineTo(lx, ly); else ctx.moveTo(lx, ly)
        }
        ctx.strokeStyle = pal.curve; ctx.lineWidth = 2; ctx.stroke()
        return
    }
    if (key === "matcheq") {                                // la corrección que aplica el motor (48 puntos de 20 Hz a 20 kHz)
        var mc = (live || []).slice(4)
        return response(ctx, w, h, mc.length < 2 ? [] : [function (f) {
            var x = Math.max(0, Math.min(mc.length - 1, mc.length * Math.log(f / 20) / Math.log(1000) - 0.5)), i = Math.floor(x)
            return mc[i] + (x - i) * ((i + 1 < mc.length ? mc[i + 1] : mc[i]) - mc[i])
        }], 18, pal.soft)
    }
    if (key === "lineareq") {
        var lf = []
        if (v(fx, d, "hpf") > 21) lf.push(biquad("hp", v(fx, d, "hpf"), 0.7071, 0))
        lf.push(biquad("ls", v(fx, d, "lowFreq"), 0.7071, v(fx, d, "lowGain")), biquad("bell", v(fx, d, "midFreq"), v(fx, d, "midQ"), v(fx, d, "midGain")), biquad("hs", v(fx, d, "highFreq"), 0.7071, v(fx, d, "highGain")))
        return response(ctx, w, h, lf, 18, pal.soft)
    }
    if (key === "graphiceq")
        return response(ctx, w, h, [31.25, 62.5, 125, 250, 500, 1000, 2000, 4000, 8000, 16000].map(function (f, i) { return biquad("bell", f, 1.41, v(fx, d, "b" + i)) }), 18, pal.soft)
    if (key === "tilteq")
        return response(ctx, w, h, [biquad("ls", v(fx, d, "pivot"), 0.5, -v(fx, d, "tilt")), biquad("hs", v(fx, d, "pivot"), 0.5, v(fx, d, "tilt"))], 18, pal.soft)
    if (["resonance", "imager", "multiband", "deplosive", "exciter", "subgen"].indexOf(key) >= 0) {
        // Zonas del espectro: ancho = de qué frecuencia a cuál; alto = cuánto hace cada una; desde arriba, lo que mide el motor
        var zones = [], f1z = v(fx, d, "f1"), f2z = v(fx, d, "f2"), lv = live || []
        if (key === "resonance") zones = [[v(fx, d, "low"), v(fx, d, "high"), v(fx, d, "depth") / 100, lv.length > 2 ? -lv[2] / 30 : 0]]
        else if (key === "imager") zones = [[20, f1z, v(fx, d, "low") / 200, 0], [f1z, f2z, v(fx, d, "mid") / 200, 0], [f2z, 20000, v(fx, d, "high") / 200, 0]]
        else if (key === "multiband") zones = [["L", 20, f1z], ["M", f1z, f2z], ["H", f2z, 20000]].map(function (z, i) { return [z[1], z[2], (60 + v(fx, d, "thr" + z[0])) / 60, lv.length > 4 ? -lv[2 + i] / 24 : 0] })
        else if (key === "deplosive") zones = [[20, v(fx, d, "freq"), -v(fx, d, "range") / 36, lv.length > 2 ? -lv[2] / 36 : 0]]
        else if (key === "exciter") zones = [[v(fx, d, "freq"), 20000, v(fx, d, "amount") / 100, 0]]
        else zones = [[20, v(fx, d, "freq"), (v(fx, d, "sub") + 40) / 52, 0]]
        frame(ctx, w, h, [100, 1000, 10000].map(function (f) { return logX(f, w) }), [])
        for (var zi = 0; zi < zones.length; zi++) {
            var za = logX(zones[zi][0], w), zb = logX(zones[zi][1], w), zh = (h - 4) * Math.max(0, Math.min(1, zones[zi][2]))
            ctx.fillStyle = alpha(zi % 2 ? pal.soft : pal.curve, 0.35); ctx.fillRect(za + 1, h - zh, zb - za - 2, zh)
            ctx.fillStyle = pal.lcd; ctx.fillRect(za + 1, h - zh, zb - za - 2, 2)
            var zl = (h - 4) * Math.max(0, Math.min(1, zones[zi][3]))
            if (zl > 1) { ctx.fillStyle = alpha(pal.peak, 0.6); ctx.fillRect(za + 1, 0, zb - za - 2, zl) }
        }
        return
    }
    if (key === "limiter" || key === "clipper") {
        var inL = key === "limiter" ? v(fx, d, "input") : v(fx, d, "drive"), cl = v(fx, d, "ceiling")
        return transfer(ctx, w, h, function (x) { return Math.min(cl, x + inL) }, pal.curve)
    }
    if (key === "analogcomp") {
        var ty = Math.max(0, Math.min(2, Math.round(v(fx, d, "type"))))
        return transfer(ctx, w, h, compCurve(-8 - 0.36 * v(fx, d, "amount"), [4, 10, 6][ty], [12, 3, 30][ty], v(fx, d, "makeup")), pal.curve)
    }
    if (key === "masterdyn")
        return transfer(ctx, w, h, compCurve(v(fx, d, "thrM"), v(fx, d, "ratioM"), 6, v(fx, d, "gainM")), pal.curve)
    if (key === "upward") {
        var ut = v(fx, d, "threshold"), us = 1 - 1 / v(fx, d, "ratio"), ur = v(fx, d, "range"), uf = v(fx, d, "floor")
        return transfer(ctx, w, h, function (x) { var g = Math.max(0, Math.min(ur, (ut - x) * us)); if (x < uf) g = Math.max(0, g - 2 * (uf - x)); return x + g }, pal.curve)
    }
    if (key === "expander") {
        var et = v(fx, d, "threshold"), ek = v(fx, d, "ratio") - 1, er = v(fx, d, "range")
        return transfer(ctx, w, h, function (x) { return x + Math.max(er, Math.min(0, (x - et) * ek)) }, pal.curve)
    }
    if (key === "envshaper" || key === "tremolo") {
        // Dos vueltas del dibujo del volumen; en AutoPan, el otro lado en el segundo tono
        var es = Math.round(v(fx, d, "shape")), ed = v(fx, d, "depth") / 100, ep = key === "envshaper" ? v(fx, d, "phase") / 100 : 0
        var shapeAt = function (q) {
            q -= Math.floor(q)
            if (key === "tremolo") { var t = es === 0 ? Math.cos(2 * Math.PI * q) : es === 1 ? 4 * Math.abs(q - 0.5) - 1 : (q < 0.5 ? 1 : -1); return 1 - ed * 0.5 * (1 - t) }
            var k2 = 1 - Math.min(1, q * 1.6), s2 = es === 0 ? 1 - k2 * k2 : es === 1 ? 1 - q : es === 2 ? q : es === 3 ? 1 - Math.abs(2 * q - 1) : (q < 0.5 ? 1 : 0)
            return 1 - ed * (1 - s2)
        }
        frame(ctx, w, h, [w / 2], [])
        for (var eo = key === "tremolo" && v(fx, d, "mode") > 0.5 ? 1 : 0; eo >= 0; eo--) {
            ctx.beginPath()
            for (var ex2 = 0; ex2 <= w; ex2 += 2) {
                var ey2 = h - 3 - (h - 6) * shapeAt(2 * ex2 / w + ep + 0.5 * eo)
                if (ex2) ctx.lineTo(ex2, ey2); else ctx.moveTo(ex2, ey2)
            }
            ctx.strokeStyle = eo ? pal.soft : pal.curve; ctx.lineWidth = 2; ctx.stroke()
        }
        return
    }
    if (["waveshaper", "tape", "amp", "bitcrusher", "lofi"].indexOf(key) >= 0) {
        // Entrada → salida de la curva (la misma fórmula del motor)
        var wc = Math.round(v(fx, d, "curve")), wg = Math.pow(10, (key === "amp" ? v(fx, d, "gain") : v(fx, d, "drive")) / 20)
        var wq = Math.pow(2, v(fx, d, "bits") - 1), wm = v(fx, d, "mix") / 100, wb = 0.4 * v(fx, d, "bias") / 100
        var wf = function (t) {
            var x = wg * t
            if (key === "bitcrusher" || key === "lofi") return Math.round(t * wq) / wq
            if (key === "tape") return (Math.tanh(x + wb) - Math.tanh(wb))
            if (key === "amp") return Math.tanh(1.6 * (Math.tanh(x + 0.15) - 0.1489))
            if (wc === 0) { var y = 0.25 * x + 0.25; return 1 - 4 * Math.abs(y - Math.floor(y) - 0.5) }
            if (wc === 1) return Math.sin(Math.PI / 2 * x)
            if (wc === 2) return x > 0 ? Math.tanh(x) : 1.2 * Math.tanh(0.4 * x)
            if (wc === 3) return Math.tanh(1.2 * Math.abs(x))
            var z = Math.tanh(4 * x); return Math.max(-0.9, Math.min(0.9, 1.4 * z + 0.15 * z * z))
        }
        frame(ctx, w, h, [w / 2], [h / 2])
        ctx.beginPath()
        for (var wx = 0; wx <= w; wx += 1) {
            var wt = -1 + 2 * wx / w, wy = h / 2 - (h / 2 - 3) * Math.max(-1, Math.min(1, (1 - wm) * wt + wm * wf(wt)))
            if (wx) ctx.lineTo(wx, wy); else ctx.moveTo(wx, wy)
        }
        ctx.strokeStyle = pal.soft; ctx.lineWidth = 2; ctx.stroke()
        return
    }
    if (["tapeecho", "pitchdelay", "diffdelay", "revdelay"].indexOf(key) >= 0) {
        // Repeticiones en 2 s: suben o bajan con el tono, se ensanchan con la difusión, crecen al revés
        var rms2 = key === "tapeecho" && live && live.length > 2 && live[2] > 0 ? live[2] : v(fx, d, "time")
        var rfb = Math.min(0.98, v(fx, d, "feedback") / 100), ra = Math.max(0.15, v(fx, d, "mix") / 100), rn = 0
        frame(ctx, w, h, [], [h - 2])
        for (var rt = rms2; rt < 2000 && ra > 0.01 && rn < 40; rt += rms2, rn++) {
            var rx = w * rt / 2000, rh = (h - 6) * ra, rw = key === "diffdelay" ? 4 + w * 0.04 * (rn + 1) * v(fx, d, "diffusion") / 100 : 4
            var rise = key === "pitchdelay" ? Math.max(0, Math.min(h - 6 - rh, (rn + 1) * v(fx, d, "pitch") * 1.2)) : 0
            ctx.fillStyle = rn % 2 ? pal.soft : pal.lcd
            if (key === "revdelay") {
                ctx.beginPath(); ctx.moveTo(rx - w * rms2 / 2000, h - 2); ctx.lineTo(rx, h - 2 - rh); ctx.lineTo(rx, h - 2); ctx.closePath(); ctx.fill()
            } else { ctx.globalAlpha = 4 / Math.max(4, rw) * 0.6 + 0.4; ctx.fillRect(rx - rw / 2, h - 2 - rh - rise, rw, rh); ctx.globalAlpha = 1 }
            ra *= rfb
        }
        ctx.fillStyle = pal.curve; ctx.fillRect(0, 2, 4, h - 4)
        return
    }
    if (key === "gatedverb") {
        var gt = v(fx, d, "time") / 1500 * w, gr2 = v(fx, d, "mode") > 0.5, gw2 = (h - 4) * Math.max(0.15, v(fx, d, "mix") / 100)
        frame(ctx, w, h, [w / 3, w * 2 / 3], [])
        ctx.beginPath(); ctx.moveTo(0, h)
        if (gr2) ctx.lineTo(gt, h - gw2)
        else { ctx.lineTo(0, h - gw2); ctx.lineTo(gt, h - gw2 * 0.6) }
        ctx.lineTo(gt, h); ctx.closePath()
        ctx.fillStyle = alpha(pal.curve, 0.35); ctx.fill(); ctx.strokeStyle = pal.curve; ctx.lineWidth = 2; ctx.stroke()
        return
    }
    if (key === "resonator" || key === "freqshift") {
        // Dónde caen las frecuencias: las cuerdas del acorde, o los armónicos de un La2 ya desplazados
        var lines2 = [], bf = 440 * Math.pow(2, (v(fx, d, "note") - 69) / 12)
        if (key === "resonator") {
            var ivs = [[0, 12], [0, 7, 12, 19], [0, 4, 7, 12], [0, 3, 7, 12], [0, 4, 7, 10]][Math.round(v(fx, d, "chord"))] || [0]
            for (var ic = 0; ic < ivs.length; ic++) for (var ih = 1; ih < 8; ih++) lines2.push([bf * Math.pow(2, ivs[ic] / 12) * ih, 1 / ih])
        } else for (var ik = 1; ik < 24; ik++) lines2.push([Math.abs(220 * ik + v(fx, d, "freq")), 1 / ik])
        frame(ctx, w, h, [100, 1000, 10000].map(function (f) { return logX(f, w) }), [])
        for (var il = 0; il < lines2.length; il++) {
            if (lines2[il][0] < 20 || lines2[il][0] > 20000) continue
            var lh2 = (h - 4) * (0.25 + 0.75 * lines2[il][1])
            ctx.fillStyle = il % 2 ? pal.soft : pal.lcd; ctx.fillRect(logX(lines2[il][0], w) - 1, h - lh2, 2, lh2)
        }
        return
    }
    if (key === "flanger" || key === "phaser" || key === "filtermotion") {
        // Respuesta en el centro del movimiento (fuerte) y en los extremos (suave)
        frame(ctx, w, h, [100, 1000, 10000].map(function (f) { return logX(f, w) }), [h / 2])
        var curveAt = function (pos, f) {
            var mx = v(fx, d, "mix") / 100
            if (key === "filtermotion") {
                var cut = live && live.length > 2 && live[2] > 20 && pos === 0 ? live[2] : v(fx, d, "cutoff") * Math.pow(2, 4 * v(fx, d, "lfo") / 100 * pos)
                return biquad(["lp", "bp", "hp"][Math.round(v(fx, d, "type"))] || "lp", cut, 0.707 + 11 * Math.pow(v(fx, d, "reso") / 100, 2), 0)(f)
            }
            var ph, fb2
            if (key === "flanger") {
                ph = -2 * Math.PI * f * v(fx, d, "delay") / 1000 * (1 + 0.95 * v(fx, d, "depth") / 100 * pos); fb2 = v(fx, d, "feedback") / 100
            } else {
                var st2 = [4, 6, 8, 12][Math.round(v(fx, d, "stages"))] || 6
                ph = -2 * st2 * Math.atan(f / (v(fx, d, "centre") * Math.pow(2, 2 * v(fx, d, "depth") / 100 * pos))); fb2 = v(fx, d, "feedback") / 100 * 0.95
            }
            var cr = Math.cos(ph), ci = Math.sin(ph), dr = 1 - fb2 * cr, di = -fb2 * ci, dn = dr * dr + di * di
            var ar = 1 - mx + mx * (cr * dr + ci * di) / dn, ai = mx * (ci * dr - cr * di) / dn
            return 10 * Math.log(ar * ar + ai * ai + 1e-6) / Math.LN10
        }
        var poss = [[-1, pal.dim], [1, pal.dim], [0, pal.curve]]
        for (var pi2 = 0; pi2 < 3; pi2++) {
            ctx.beginPath()
            for (var fx2 = 0; fx2 <= w; fx2 += 2) {
                var fy = h / 2 - (h / 2 - 3) * Math.max(-1, Math.min(1, curveAt(poss[pi2][0], 20 * Math.pow(1000, fx2 / w)) / 24))
                if (fx2) ctx.lineTo(fx2, fy); else ctx.moveTo(fx2, fy)
            }
            ctx.strokeStyle = poss[pi2][1]; ctx.lineWidth = pi2 === 2 ? 2 : 1; ctx.stroke()
        }
        return
    }
    if (key === "oscilloscope") {                           // onda real que pasa (96 puntos del motor)
        frame(ctx, w, h, [w / 4, w / 2, w * 3 / 4], [h / 2])
        if (!live || live.length < 10) return
        ctx.beginPath()
        for (var oi = 2; oi < live.length; oi++) {
            var ox = w * (oi - 2) / (live.length - 3), oy = h / 2 - (h / 2 - 3) * live[oi]
            if (oi > 2) ctx.lineTo(ox, oy); else ctx.moveTo(ox, oy)
        }
        ctx.strokeStyle = pal.curve; ctx.lineWidth = 2; ctx.stroke()
        return
    }
    if (key === "tuner") {
        frame(ctx, w, h, [w / 4, w / 2, w * 3 / 4], [])
        var tn = live && live.length > 4 ? live[2] : 0
        ctx.fillStyle = pal.lcd; ctx.font = "20px sans-serif"
        if (tn <= 0) { ctx.fillText("—", w / 2 - 8, h / 2 + 7); return }
        ctx.fillText(["Do", "Do#", "Re", "Re#", "Mi", "Fa", "Fa#", "Sol", "Sol#", "La", "La#", "Si"][((Math.round(tn) % 12) + 12) % 12] + (Math.floor(tn / 12) - 1), 8, 24)
        ctx.font = "12px sans-serif"; ctx.fillText((live[3] >= 0 ? "+" : "") + live[3].toFixed(0) + " cents · " + live[4].toFixed(1) + " Hz", 8, h - 8)
        ctx.fillStyle = Math.abs(live[3]) < 5 ? pal.curve : pal.peak
        ctx.fillRect(w / 2 + (w / 2 - 4) * Math.max(-1, Math.min(1, live[3] / 50)) - 2, 2, 4, h - 4)
        return
    }
    if (key === "phasemeter" || key === "stereotool" || key === "phasealign") {   // correlación −1 … +1 (motor)
        frame(ctx, w, h, [w / 4, w / 2, w * 3 / 4], [])
        var co = live && live.length > 2 ? Math.max(-1, Math.min(1, live[2])) : 0
        ctx.fillStyle = co < 0 ? pal.peak : pal.curve
        ctx.fillRect(Math.min(w / 2, w / 2 + (w / 2 - 2) * co), h / 2 - 8, Math.abs((w / 2 - 2) * co), 16)
        ctx.fillStyle = pal.lcd; ctx.font = "11px sans-serif"
        ctx.fillText("−1", 4, h - 4); ctx.fillText("0", w / 2 - 3, h - 4); ctx.fillText("+1", w - 18, h - 4)
        ctx.fillText(co.toFixed(2), w / 2 - 12, 14)
        return
    }
    if (key !== "gain") {                                   // los demás: niveles de entrada y salida medidos ahora
        frame(ctx, w, h, [w / 4, w / 2, w * 3 / 4], [])
        var lm = live && live.length > 1 ? [live[0], live[1]] : [-100, -100]
        ctx.font = "11px sans-serif"
        for (var li = 0; li < 2; li++) {
            var lw2 = (w - 34) * Math.max(0, Math.min(1, (lm[li] + 60) / 60)), ly2 = h / 4 - 6 + li * h / 2
            ctx.fillStyle = "rgba(255,255,255,0.09)"; ctx.fillRect(30, ly2, w - 34, 12)
            ctx.fillStyle = li ? pal.curve : pal.lcd; ctx.fillRect(30, ly2, lw2, 12)
            ctx.fillStyle = pal.lcd; ctx.fillText(li ? "sal" : "ent", 4, ly2 + 10)
        }
        return
    }
    // Ganancia
    var total = v(fx, d, "input") + v(fx, d, "output")
    frame(ctx, w, h, [w / 2], [])
    ctx.fillStyle = pal.lcd
    ctx.fillRect(w / 2, h / 2 - 5, (w / 2 - 2) * Math.max(-1, Math.min(1, total / 24)), 10)
}

// Espectro de las pantallas Antes / Después (bandas en dBFS)
function spectrum(ctx, w, h, bands, color, fill, lo) {
    lo = lo || -90
    frame(ctx, w, h, [100, 1000, 10000].map(function (f) { return logX(f, w) }), [h / 3, 2 * h / 3])
    if (!bands || bands.length < 2) return
    ctx.beginPath(); ctx.moveTo(0, h)
    for (var i = 0; i < bands.length; i++) {
        var x = w * i / (bands.length - 1), y = h * Math.min(1, Math.max(0, bands[i] / lo))
        ctx.lineTo(x, y)
    }
    ctx.lineTo(w, h); ctx.closePath()
    ctx.fillStyle = fill; ctx.fill()
    ctx.strokeStyle = color; ctx.lineWidth = 2; ctx.stroke()
}
