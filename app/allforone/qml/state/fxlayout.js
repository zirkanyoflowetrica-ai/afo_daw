.pragma library
// Orden de las perillas de un efecto (ASP-01, GUIA_DISENO_INTERFAZ §12): por grupos, en el orden de la señal y siempre
// el mismo: lo propio del efecto, sus bandas, el tiempo, el filtro, el estéreo y la salida al final. Cada grupo se
// llena por columnas de dos: la frecuencia encima de su ganancia, el ataque encima de su liberación.
var OUT = ["Voz original", "Original", "Seco", "Compensación", "Mezcla", "Salida"]
var TIME = ["Ataque", "Mantener", "Cierre", "Liberación", "Sincronía"]
var FILTER = ["Paso alto", "Paso bajo", "Corte grave", "Corte agudo", "Amortiguar", "Amortiguación", "Filtro lateral"]
var WIDE = ["Anchura", "Apertura", "Pan"]
var EQ = ["eq", "lineareq", "strip", "multiband", "masterdyn"]

function bandOf(key, name) {
    var m
    if (key === "dyneq" || key === "harmonizer") { m = name.match(/ (\d)$/); return m ? (key === "dyneq" ? "Banda " : "Voz ") + m[1] : "" }
    if (key === "phasealign" || EQ.indexOf(key) < 0) return ""
    if (key === "eq") { m = name.match(/^(?:Medio|Q) (\d)/); if (m) return "Medio " + m[1] }
    m = name.match(/^(Grave|Medio|Agudo|Centro|Lados)( |$)/)
    return m ? (m[1] === "Grave" && key === "strip" ? "EQ" : key === "strip" ? "EQ" : m[1]) : ""
}
function nameIn(list, n) { return list.indexOf(n) >= 0 }

// [{title, params}] con las perillas de `desc` (las de elegir van aparte)
function groups(desc) {
    var knobs = (desc ? desc.params : []).filter(function (p) { return !p.choices.length })
    if (desc.key === "graphiceq") return [{ title: "Bandas", params: knobs.slice(0, -1) }, { title: "Salida", params: knobs.slice(-1) }]
    if (desc.key === "fxlab") return [{ title: "Macros", params: knobs.slice(0, 4) }, { title: "Ramas", params: knobs.slice(4, 9) }, { title: "Salida", params: knobs.slice(9) }]
    if (desc.key === "routing") return [{ title: "", params: knobs }]
    var main = [], bands = [], byBand = {}, time = [], filt = [], wide = [], out = []
    knobs.forEach(function (p) {
        var b = bandOf(desc.key, p.name)
        if (b) { if (!byBand[b]) { byBand[b] = { title: b, params: [] }; bands.push(byBand[b]) } byBand[b].params.push(p) }
        else if (nameIn(OUT, p.name)) out.push(p)
        else if (nameIn(TIME, p.name)) time.push(p)
        else if (nameIn(FILTER, p.name)) filt.push(p)
        else if (nameIn(WIDE, p.name)) wide.push(p)
        else main.push(p)
    })
    out.sort(function (a, b) { return OUT.indexOf(a.name) - OUT.indexOf(b.name) })
    time.sort(function (a, b) { return TIME.indexOf(a.name) - TIME.indexOf(b.name) })
    // el ecualizador empieza por sus filtros; los demás los llevan al final, antes de la salida
    var pre = EQ.indexOf(desc.key) >= 0
    if (!bands.length && main.length + time.length + filt.length + wide.length < 4) { main = knobs.filter(function (p) { return out.indexOf(p) < 0 }); time = []; filt = []; wide = [] }
    if (!main.length && !bands.length) { main = time; time = [] }
    var seq = [].concat(pre ? [{ title: "Filtros", params: filt }] : [], [{ title: main.length ? MAIN[desc.key] || "Ajustes" : "", params: main }], bands,
                        [{ title: "Tiempo", params: time }], pre ? [] : [{ title: "Filtro", params: filt }], [{ title: "Estéreo", params: wide }, { title: "Salida", params: out }])
    if (desc.key === "multiband") seq.splice(1, 1, { title: "Cruces", params: main })
    return seq.filter(function (g) { return g.params.length })
}
var MAIN = { saturator: "Carácter", tape: "Carácter", waveshaper: "Carácter", bitcrusher: "Carácter", lofi: "Carácter", exciter: "Carácter", amp: "Tono",
             compressor: "Compresión", glue: "Compresión", analogcomp: "Compresión", gate: "Puerta", expander: "Expansión", upward: "Compresión", limiter: "Límite",
             clipper: "Límite", delay: "Eco", multitap: "Ecos", tapeecho: "Eco", pitchdelay: "Eco", diffdelay: "Eco", revdelay: "Eco", space: "Espacio",
             shimmer: "Espacio", textureverb: "Espacio", infinity: "Espacio", gatedverb: "Espacio", convolution: "Espacio", creativeconv: "Espacio",
             tune: "Afinación", strip: "Dinámica", gain: "Nivel", deesser: "Eses", chorus: "Movimiento", flanger: "Movimiento", phaser: "Movimiento",
             tremolo: "Movimiento", rotary: "Movimiento", filtermotion: "Movimiento", trancegate: "Puerta", transient: "Transitorio", matcheq: "Ajuste",
             vocalstudio: "Voz", granular: "Granos", doubler: "Copias", resonance: "Resonancias", harmonizer: "Voces", masterdyn: "Dinámica", imager: "Bandas" }

// Columnas de dos perillas que ocupa cada grupo
function cols(g) { return Math.ceil(g.params.length / 2) }
// Ancho de cada perilla del grupo: la etiqueta más larga cabe entera
function knobW(g) { return g.params.reduce(function (w, p) { return Math.max(w, Math.ceil(p.name.length * 6.8)) }, 60) }
function width(gs) { return gs.length ? gs.reduce(function (w, g) { return w + cols(g) * (knobW(g) + 4) }, 0) + (gs.length - 1) * 11 + 4 : 0 }
function columns(gs) { return gs.reduce(function (n, g) { return n + cols(g) }, 0) }
