.pragma library
// Armonía de color del tema (ASP-01). Un tema es solo color: se parte de una luz de la familia (Oscuro, Grafito o
// Claro) y se cambia el matiz conservando la claridad OKLCH de cada color, así el contraste no se pierde.
// Con fondo, los matices salen de la imagen (backdrop.py); sin él, de un color y su complementario.
// Grabar y los medidores no se tocan: rojo, amarillo y verde significan lo mismo en cualquier tema.

function rgb(hex) {
    var s = String(hex).replace("#", ""); if (s.length === 8) s = s.slice(2)
    return [0, 2, 4].map(function (i) { return parseInt(s.substr(i, 2), 16) / 255 })
}
function lin(x) { return x <= 0.04045 ? x / 12.92 : Math.pow((x + 0.055) / 1.055, 2.4) }
function unlin(x) { return x <= 0.0031308 ? 12.92 * x : 1.055 * Math.pow(x, 1 / 2.4) - 0.055 }
function hex3(c) {
    return "#" + c.map(function (x) { var n = Math.round(Math.max(0, Math.min(1, x)) * 255); return (n < 16 ? "0" : "") + n.toString(16) }).join("")
}
function lch(hex) {
    var c = rgb(hex).map(lin)
    var l = Math.cbrt(0.4122214708 * c[0] + 0.5363325363 * c[1] + 0.0514459929 * c[2])
    var m = Math.cbrt(0.2119034982 * c[0] + 0.6806995451 * c[1] + 0.1073969566 * c[2])
    var s = Math.cbrt(0.0883024619 * c[0] + 0.2817188376 * c[1] + 0.6299787005 * c[2])
    var a = 1.9779984951 * l - 2.4285922050 * m + 0.4505937099 * s
    var b = 0.0259040371 * l + 0.7827717662 * m - 0.8086757660 * s
    return [0.2104542553 * l + 0.7936177850 * m - 0.0040720468 * s, Math.sqrt(a * a + b * b), (Math.atan2(b, a) * 180 / Math.PI + 360) % 360]
}
function raw(L, C, h) {
    var a = C * Math.cos(h * Math.PI / 180), b = C * Math.sin(h * Math.PI / 180)
    var l = Math.pow(L + 0.3963377774 * a + 0.2158037573 * b, 3)
    var m = Math.pow(L - 0.1055613458 * a - 0.0638541728 * b, 3)
    var s = Math.pow(L - 0.0894841775 * a - 1.2914855480 * b, 3)
    return [4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s, -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s,
            -0.0041960863 * l - 0.7034186147 * m + 1.7076147010 * s]
}
function hex(L, C, h) {                          // fuera de gama: se baja el croma, nunca el matiz ni la claridad
    for (var k = 0; k < 40; k++) {
        var c = raw(L, C, h)
        if (c.every(function (x) { return x >= -0.0005 && x <= 1.0005 })) break
        C *= 0.93
    }
    return hex3(c.map(function (x) { return unlin(Math.max(0, x)) }))
}
function lum(h) { var c = rgb(h).map(lin); return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2] }
function ratio(a, b) { var x = lum(a), y = lum(b); return (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05) }
// El mismo color, más claro o más oscuro, hasta que se lea sobre todos esos fondos
function readable(c, bgs, min) {
    var v = lch(c), up = lum(c) > lum(bgs[0])
    for (var k = 0; k < 60; k++) {
        var h = hex(v[0], v[1], v[2])
        if (bgs.every(function (b) { return ratio(h, b) >= min })) return h
        v[0] += up ? 0.008 : -0.008
        if (v[0] > 1 || v[0] < 0) break
    }
    return up ? "#ffffff" : "#000000"
}
function dist(a, b) { var d = Math.abs(a - b) % 360; return d > 180 ? 360 - d : d }

// Colores que significan lo mismo siempre y teclas del piano
var FIXED = ["rec", "recInk", "meterOk", "meterWarn", "meterPeak", "ledOff", "keyWhite", "keyWhite2", "keyBlack", "keyBlackDown",
             "keyLabel", "metalDark", "metalLight", "shadow", "ai"]

// look: {hue, hues: [matices de la imagen], chroma}. hue < 0 = los colores de fábrica
function harmony(look) {
    if (!look || !(look.hue >= 0)) return null
    var h = look.hue % 360, hs = (look.hues || []).slice(), second = (h + 180) % 360
    if (hs.length > 1) {                        // el segundo color es el de la imagen más lejano; si todo se parece, el complementario
        var far = hs.reduce(function (a, b) { return dist(b, h) > dist(a, h) ? b : a })
        if (dist(far, h) >= 60) second = far
    }
    var set = hs.length ? hs.filter(function (x) { return dist(x, h) > 20 && dist(x, second) > 20 }) : []
    return { h: h, second: second, centers: [h, second].concat(set).slice(0, 4) }
}
// Doce tonos de las familias de la armonía: vecinos de familias distintas
function wheel(H) {
    var n = H.centers.length, per = Math.ceil(12 / n), width = n === 2 ? 100 : 60, out = []
    for (var i = 0; i < 12; i++) {
        var f = i % n, k = Math.floor(i / n)
        var h = (H.centers[f] + (per === 1 ? 0 : -width / 2 + width * k / (per - 1)) + 720) % 360
        for (var t = 0; t < 40 && out.some(function (o) { return dist(o, h) < 8 }); t++) h = (h + 9) % 360   // ninguno repetido
        out.push(h)
    }
    return out
}
var COLD = { mezcla: 1, master: 1, drums: 1, afina: 1, cinta: 1, ia: 1, mastia: 1, antes: 1 }   // módulos del segundo color

function recolor(spec, look) {
    var H = harmony(look)
    if (!H) return spec
    var o = {}, cl = {}, src = spec.colors, k, v
    for (k in spec) o[k] = spec[k]
    var tint = spec.dark ? 0.021 : 0.014
    for (k in src) {
        if (FIXED.indexOf(k) >= 0) { cl[k] = src[k]; continue }
        v = lch(src[k])
        if (v[1] < 0.035) cl[k] = v[0] > 0.995 || v[0] < 0.22 && k.indexOf("ink") === 0 ? src[k] : hex(v[0], k.indexOf("nk") >= 0 ? Math.min(v[1], 0.012) : tint, H.h)
        else cl[k] = hex(v[0], Math.max(0.085, Math.min(0.13, look.chroma || v[1] * 1.1)), H.h)
    }
    v = lch(src.ai)
    cl.ai = hex(v[0], v[1], H.second)
    var surf = [cl.s0, cl.s1, cl.s2, cl.s3, cl.device, cl.deviceHead, cl.panelHead, cl.panelBody, cl.header, cl.chip, cl.tipBg === cl.s3 ? cl.tipBg : cl.s3]
    ;["ink", "inkDim", "chipInk", "deviceInk", "panelHeadInk", "knobValue"].forEach(function (n) { if (cl[n]) cl[n] = readable(cl[n], surf, n === "inkDim" || n === "chipInk" ? 4.6 : 7) })
    ;["screenInk", "screenDim", "lcd"].forEach(function (n) { cl[n] = readable(cl[n], [cl.screen, cl.screenCard], 4.6) })
    cl.accent = readable(cl.accent, [cl.inkOnAccent], 4.8)
    cl.pressedBg = readable(cl.pressedBg, [cl.pressedInk], 4.8)
    cl.focus = readable(cl.focus, [cl.s0, cl.s1, cl.s2], 3.2)
    o.colors = cl
    var w = wheel(H)
    o.tracks = spec.tracks.map(function (c, i) { v = lch(c); return readable(hex(v[0], v[1], w[i % 12]), [cl.inkOnColor], 4.55) })
    o.modules = {}
    var i = 0, j = 0
    for (k in spec.modules) {
        v = lch(spec.modules[k])
        o.modules[k] = hex(v[0], v[1], COLD[k] ? (H.second + [0, 24, -24, 12, -12, 36, -36, 48][j++ % 8] + 360) % 360
                                               : (H.h + [0, 24, -24, 12, -12, 36, -36, 48][i++ % 8] + 360) % 360)
    }
    for (k in o.modules) o.modules[k] = readable(o.modules[k], [cl.inkOnColor], 4.55)
    o.modules.ia = o.modules.mastia = cl.ai
    return o
}
