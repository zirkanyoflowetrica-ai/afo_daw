import QtQuick
import "../theme"
import "../controls"
import "../state/fxlibrary.js" as FL
import "../state/fxgraph.js" as FG

// Rack de efectos (Rack FX-96 del canal y Rack FX-M del master): la Biblioteca nativa AFO dentro del
// motor. Cada efecto es un plugin de Tracktion escrito en C++ (native/src/fx): procesa en el hilo de
// audio, se guarda en la sesión, es automatizable e informa su latencia. Como en un DAW, la cadena es
// una fila de dispositivos en orden de señal (activar, mover, quitar, «+» para agregar sin límite),
// cada uno con su pantalla (calculada con las fórmulas del motor) y sus perillas. Debajo, el detalle
// del efecto elegido: medidores del motor, presets propios y automatización.
// El rack del canal sigue a la tira elegida en Mezcla; el del master siempre muestra el master.
Column {
    id: root
    property var studio
    property bool shown: true                   // la página está a la vista (si no, no se consulta el motor)
    property var mixer
    property real fitH: 0                       // alto de la página: la cadena lo llena
    property bool master: false                 // Rack FX-M: siempre la pista 0
    property bool libOpen: false                // biblioteca abierta con «+ Agregar efecto»
    property int menuFor: -1                    // efecto con el menú ⋮ abierto
    property var presetCache: ({})              // key → [{name, factory}]
    property var cardLive: ({})                 // id → medidores (delay: tiempo real; analizador: espectro)
    property var folded: ({})                   // id → true: dispositivo plegado (doble clic en su nombre, como en Ableton)
    function toggleFold(id) { var f = Object.assign({}, folded); if (f[id]) delete f[id]; else f[id] = true; folded = f }
    property var catalog: []
    property int target: 0                      // pista del motor (0 = master)
    property var chain: []
    property int chainSets: 0                   // autoprueba (REV-02): cuántas veces se rehízo la lista
    onChainChanged: chainSets++
    property int cardNeed: 0                    // alto que piden las tarjetas (perillas en dos filas)
    property int sel: -1                        // id del efecto abierto en el editor
    property int family: 1                      // «Efectos de audio»
    property var meters: []
    property var spectrum: []
    property var presets: []                    // [{name, factory}] del efecto abierto
    property string presetName: ""
    property string autoParam: ""               // parámetro de la línea de automatización
    property var autoPts: []                    // [[segundos, valor], …] de ese parámetro
    width: parent ? parent.width : 700
    spacing: 0

    readonly property var built: {
        var m = {}
        for (var i = 0; i < catalog.length; i++) if (!isLabPart(catalog[i].key)) m[catalog[i].af] = catalog[i]
        if (catalog.length) for (var k in FL.PLACES) m[k] = { key: "", place: FL.PLACES[k][0], summary: FL.PLACES[k][1] }
        return m
    }
    // la tira elegida en el Mezclador (0 = el master); sin ninguna, la primera pista
    readonly property int follow: master ? 0 : studio.rackTrack >= 0 ? studio.rackTrack : targets.length > 2 ? Number(targets[2][0]) : 0
    onFollowChanged: if (follow >= 0 && follow !== target) pickTarget(follow)
    readonly property string targetName: (targets.filter(function (o) { return o[0] === String(target) })[0] || ["", "Master"])[1]
    readonly property var targets: {
        var out = [["0", mixer ? "Master · " + mixer.masterName : "Master"], ["900000", "Mezcla"]]
        var t = studio.tracks
        for (var i = 0; i < t.length; i++) if (t[i].id >= 0) out.push([String(t[i].id), t[i].name])
        return out
    }
    onTargetsChanged: if (!master && targets.map(function (o) { return o[0] }).indexOf(String(target)) < 0) pickTarget(0)
    readonly property var cur: { for (var i = 0; i < chain.length; i++) if (chain[i].id === sel) return chain[i]; return null }
    readonly property var type: cur ? typeOf(cur.key) : null
    readonly property string curKey: cur ? cur.key : ""
    readonly property int curId: cur ? cur.id : -1
    onCurKeyChanged: loadPresets()
    onCurIdChanged: { presetName = ""; autoParam = type && type.params.length ? pickAutoParam() : ""; loadAuto(); loadLab() }
    onAutoParamChanged: loadAuto()
    readonly property var autoDesc: { if (!type) return null; for (var i = 0; i < type.params.length; i++) if (type.params[i].id === autoParam) return type.params[i]; return null }
    readonly property real span: studio.bar16                   // la línea abarca los 16 compases del Arreglo

    // Índice de un parámetro por su id (el modelData de un Repeater es una copia: indexOf no lo encuentra)
    function paramIndex(desc, id) { if (desc) for (var i = 0; i < desc.params.length; i++) if (desc.params[i].id === id) return i; return -1 }
    function isLabPart(key) { return key === "fxlab_b" || key === "fxlab_end" }
    function typeOf(key) { for (var i = 0; i < catalog.length; i++) if (catalog[i].key === key) return catalog[i]; return null }
    function setChain(c) {
        chain = c || []
        // REV-02: al abrir los efectos de una pista se ve el principio de la cadena (antes saltaba al último a los 80 ms)
        if (!cur) sel = chain.length ? chain[0].id : -1
        var c = Object.assign({}, presetCache), fresh = false
        for (var i = 0; i < chain.length; i++) if (c[chain[i].key] === undefined && chain[i].key !== "vst3") {
            var r = studio.call("fxPresets", chain[i].key); c[chain[i].key] = r.ok ? r.presets : []; fresh = true
        }
        if (fresh) presetCache = c
        studio.fxCountChanged()
        loadLab()
    }
    function nameOf(e) { return e.label || (typeOf(e.key) || { name: e.key }).name.replace("AFO ", "") }
    function reload() {
        if (!studio.engineOk) return
        var r = studio.call("fxList", target)
        if (r.ok) setChain(r.chain)
    }
    function pickTarget(id, byUser) {
        target = id; sel = -1; menuFor = -1; reload()
        if (byUser && !master && studio.rackTrack !== id) studio.rackTrack = id   // el Mezclador marca esa tira (0 = master)
    }
    function add(key) {
        var r = studio.call("fxAdd", target, key, key === "tune" ? 0 : -1)     // el Afinador, el primero: oye la voz limpia
        if (!r.ok) { studio.toast(r.error); return }
        sel = r.effect.id
        setChain(r.chain)
        libOpen = false
        if (key === "tune" && target > 0 && target !== 900000) tuneAi(r.effect.id, true)
    }
    // Afinador (AF-63): la IA escucha la canción y la voz y pone tónica, escala, voz y velocidad
    readonly property bool tuneBusy: !!mixer && mixer.tuneBusy
    function tuneAi(id, quiet) { if (mixer) mixer.tuneAi(id, target, !!quiet) }
    property var tuneHist: ({})                 // id → [[nota, destino], …] de los últimos segundos
    // Plugin VST3 externo al final de la cadena
    function addPlugin(pluginId) {
        var r = studio.call("fxAddPlugin", target, pluginId, -1)
        if (!r.ok) { studio.toast(r.error); return }
        sel = r.effect.id
        setChain(r.chain)
        studio.toast(r.effect.name + " (VST3) en " + targetName + " · ábrelo con «Abrir plugin»")
    }
    function remove(id) { var r = studio.call("fxRemove", id, target); if (r.ok) setChain(r.chain) }
    function move(id, idx) { var r = studio.call("fxMove", id, idx, target); if (r.ok) setChain(r.chain) }
    function enable(id, b) {
        var r = studio.call("fxEnable", id, b)
        if (r.ok) setChain(chain.map(function (e) { return e.id === id ? Object.assign({}, e, { enabled: b }) : e }))
    }
    function patch(e) { chain = chain.map(function (x) { return x.id === e.id ? Object.assign({}, x, e) : x }) }
    // G4: cadena lateral: el compresor o la puerta escuchan otra pista (0 = su propia señal)
    property real keyDb: -100
    readonly property var keySources: [["0", "Su propia señal"]].concat(targets.filter(function (o) { return o[0] !== "0" && o[0] !== "900000" && o[0] !== String(target) }))
    function setKey(id, src) {
        var r = studio.call("fxSidechain", id, src)
        if (!r.ok) { studio.toast(r.error); return false }
        setChain(r.chain)
        keyDb = -100
        var n = (keySources.filter(function (o) { return o[0] === String(src) })[0] || ["", ""])[1]
        studio.toast(src ? nameOf(cur || { key: "" }) + " de " + targetName + " escucha «" + n + "»" : nameOf(cur || { key: "" }) + " escucha su propia señal")
        studio.markDirty()
        return true
    }
    function isAuto(pid) { return !!cur && (cur.automated || []).indexOf(pid) >= 0 }
    function pickAutoParam() {                  // el primero ya automatizado, o la salida/mezcla, o el primero
        var a = cur.automated || []
        if (a.length) return a[0]
        for (var i = 0; i < type.params.length; i++) if (type.params[i].id === "output" || type.params[i].id === "mix") return type.params[i].id
        return type.params[0].id
    }

    // ---------------- FX Lab (AF-62): ramas y macros ----------------
    property var labInfo: null                  // {linked, branch_a, branch_b, latency_a, latency_b}
    property var labMacros: []                  // [{macro, effect_id, param, amount, fx, name}]
    property int macroPick: 1
    property int macroFx: -1
    property string macroParam: ""
    property real macroAmount: 0.5
    readonly property var labTargets: chain.filter(function (e) {        // efectos de la pista con parámetros
        var d = typeOf(e.key); return e.key !== "fxlab" && !isLabPart(e.key) && e.key !== "vst3" && !!d && d.params.length > 0 })
    readonly property var macroFxDesc: { for (var i = 0; i < chain.length; i++) if (chain[i].id === macroFx) return typeOf(chain[i].key); return null }
    function loadLab() {
        if (!cur || cur.key !== "fxlab" || !studio.engineOk) { labInfo = null; labMacros = []; return }
        var r = studio.call("fxLab", cur.id)
        if (r.ok) { labInfo = r.lab; labMacros = r.macros } else { labInfo = null; labMacros = [] }
    }
    function setMacro(macro, fxId, param, amount) {
        var r = studio.call("fxMacroSet", cur.id, macro, fxId, param, amount, target)
        if (!r.ok) { studio.toast(r.error); return }
        labInfo = r.lab; labMacros = r.macros; studio.markDirty()
    }
    function labBranchText() {
        if (!labInfo) return ""
        if (!labInfo.linked) return "⚠ Sin enlazar: FX Lab → A → «Rama B» → B → «Fin»"
        function names(ids) {
            var out = ids.map(function (id) { for (var i = 0; i < chain.length; i++) if (chain[i].id === id) return nameOf(chain[i]); return "" })
            return out.length ? out.join(" → ") : "vacía (señal limpia)"
        }
        return "Rama A: " + names(labInfo.branch_a) + "   ·   Rama B: " + names(labInfo.branch_b)
             + "   ·   compensación " + (1000 * (labInfo.latency_a + labInfo.latency_b)).toFixed(1) + " ms"
    }

    // ---------------- presets ----------------
    function loadPresets() {
        if (!curKey) { presets = []; return }
        var r = studio.call("fxPresets", curKey)
        presets = r.ok ? r.presets : []
    }
    function applyPreset(name) {
        var r = studio.call("fxApplyPreset", cur.id, name)
        if (!r.ok) { studio.toast(r.error); return }
        patch(r.effect); presetName = name
    }
    function savePreset(name) {
        var r = studio.call("fxSavePreset", cur.id, name)
        if (!r.ok) { studio.toast(r.error); return }
        presets = r.presets; presetName = name.trim()
        var c = Object.assign({}, presetCache); c[curKey] = r.presets; presetCache = c
        studio.toast("Preset «" + presetName + "» guardado")
    }
    function deletePreset() {
        var r = studio.call("fxDeletePreset", curKey, presetName)
        if (!r.ok) { studio.toast(r.error); return }
        presets = r.presets; presetName = ""
        var c = Object.assign({}, presetCache); c[curKey] = r.presets; presetCache = c
    }

    // ---------------- automatización ----------------
    function loadAuto() {
        if (!cur || !autoParam || !studio.engineOk) { autoPts = []; return }
        var r = studio.call("fxAutomation", cur.id, autoParam)
        autoPts = r.ok ? r.points : []
    }
    function setAuto(pts) {
        pts = pts.slice().sort(function (a, b) { return a[0] - b[0] })
        var r = studio.call("fxSetAutomation", cur.id, autoParam, JSON.stringify(pts))
        if (!r.ok) { studio.toast(r.error); return }
        autoPts = pts
        patch(r.effect)
    }
    function learnParam(e, p) {
        var t = target ? studio.tracks.filter(function (x) { return x.id === root.target })[0] : null
        var at = chain.map(function (x) { return x.id }).indexOf(e.id)
        if (at >= 0) studio.midiMap.touch({ kind: "fx", uid: t ? t.uid : "", index: at, key: e.key, param: p.id })
    }
    function setParam(i, v) { setParamOf(cur, i, v) }
    function setParamOf(e, i, v) {
        var p = typeOf(e.key).params[i]
        if (studio.midiMap.learning) learnParam(e, p)
        if (!studio.autoWrite("fx", e.id, p.id, v)) studio.call("fxParam", e.id, p.id, v)
        var vals = e.values.slice(); vals[i] = v
        var id = e.id
        chain = chain.map(function (x) { return x.id === id ? Object.assign({}, x, { values: vals }) : x })
    }
    // A/B de un dispositivo: la primera vez guarda los valores como A (lo que se cambie después es B);
    // luego alterna: aplica en el motor los valores del otro lado y guarda los actuales.
    property var ab: ({})                       // id → {side: "A"|"B", other: [valores del otro lado]}
    function abToggle(e) {
        var d = typeOf(e.key); if (!d) return
        var now = d.params.map(function (p, i) { return e.values[i] !== undefined ? e.values[i] : p.def })
        var s = ab[e.id], m = Object.assign({}, ab)
        if (!s) { m[e.id] = { side: "B", other: now }; ab = m; studio.toast("A guardado. Lo que cambies ahora es B; pulsa A/B para comparar"); return }
        for (var i = 0; i < d.params.length; i++)
            if (s.other[i] !== now[i]) studio.call("fxParam", e.id, d.params[i].id, s.other[i])
        var id = e.id, vals = s.other.slice()
        chain = chain.map(function (x) { return x.id === id ? Object.assign({}, x, { values: vals }) : x })
        m[e.id] = { side: s.side === "A" ? "B" : "A", other: now }; ab = m
        studio.markDirty()
        studio.toast("Escuchas " + m[e.id].side + " en «" + nameOf(e) + "»")
    }
    // Audio de un efecto (respuesta al impulso, sonido o canción de referencia)
    function pickFile(id) { fileDone(studio.call("fxPickFile", id)) }
    function setFile(id, path) { return fileDone(studio.call("fxSetFile", id, path)) }
    function fileDone(r) {
        if (r.ok) { chain = r.chain; studio.markDirty() }
        else if (!r.cancelled && r.error) studio.toast(r.error)
        return r.ok
    }
    function dropAt(id, x) { return chainView.dropAt(id, x) }
    function helpTexts() { return chainView.helpTexts() }
    function applyPresetTo(e, name) {
        var r = studio.call("fxApplyPreset", e.id, name)
        if (!r.ok) { studio.toast(r.error); return }
        patch(r.effect)
        if (e.id === sel) presetName = name
    }

    // Rango con centro (como juce::NormalisableRange::setSkewForCentre): 0..100 ↔ valor del parámetro
    function skew(p) { return p.centre > p.min && p.centre < p.max ? Math.log(0.5) / Math.log((p.centre - p.min) / (p.max - p.min)) : 1 }
    function toPos(p, v) { return 100 * Math.pow(Math.max(0, Math.min(1, (v - p.min) / (p.max - p.min))), skew(p)) }
    function fromPos(p, pos) { return p.min + (p.max - p.min) * Math.pow(pos / 100, 1 / skew(p)) }
    function fmtVal(p, v) {
        if (p.choices.length) return p.choices[Math.round(v)] || ""
        var a = Math.abs(v), s = a >= 1000 ? (v / 1000).toFixed(a >= 10000 ? 1 : 2) + " k" : a >= 100 ? v.toFixed(0) + " " : a >= 10 ? v.toFixed(1) + " " : v.toFixed(2) + " "
        return (s + p.unit).trim()
    }
    // «2,5k», «-3 dB», «300» → el valor, dentro de los límites; null si no es un número
    function parseVal(p, t) {
        var m = String(t).trim().replace(",", ".").match(/^([-+−]?\d*\.?\d+)\s*(k)?/i)
        if (!m) return null
        var x = Number(m[1].replace("−", "-")) * (m[2] ? 1000 : 1)
        return isNaN(x) ? null : Math.max(p.min, Math.min(p.max, x))
    }
    function db(v) { return v <= -99 ? "−∞" : v.toFixed(1) }

    // Los que se dibujan solo con sus valores (curvas): no hace falta leer el motor
    readonly property var staticKeys: ["analyzer", "gain", "eq", "strip", "compressor", "gate", "saturator", "lineareq", "graphiceq", "tilteq", "space", "waveshaper", "tape", "bitcrusher", "fxlab", "fxlab_b", "fxlab_end"]

    Timer {                                     // medidores y automatización del rack (~12 por segundo)
        interval: 80; repeat: true
        running: root.shown && root.studio.engineOk && root.chain.length > 0
        onTriggered: {
            var cur = root.cur
            if (cur) {
                var r = root.studio.call("fxMeters", cur.id)
                if (r.ok) root.meters = r.m; else { root.reload(); return }
                if (cur.key === "analyzer") { var s = root.studio.call("fxSpectrum", cur.id, 96); if (s.ok) root.spectrum = s.bands }
                if (cur.sidechain > 0) { var kp = root.studio.call("fxKeyPeak", cur.id); if (kp.ok) root.keyDb = kp.db }
            }
            var live = {}, moved = {}, any = false, hist = {}
            for (var i = 0; i < root.chain.length; i++) {
                var e = root.chain[i]
                if (e.key === "analyzer" && root.studio.playing) { var sp = root.studio.call("fxSpectrum", e.id, 48); if (sp.ok) live[e.id] = sp.bands }
                else if (root.staticKeys.indexOf(e.key) < 0) {
                    if (cur && e.id === cur.id) live[e.id] = root.meters
                    else {              // REV-04h: tras abrir otro proyecto la cadena puede ser vieja: se relee, sin insistir con ids que ya no están
                        var mr = root.studio.call("fxMeters", e.id)
                        if (!mr.ok) { root.reload(); return }
                        live[e.id] = mr.m || []
                    }
                }
                if (e.key === "tune") {
                    var h = root.tuneHist[e.id] || []
                    if (root.studio.playing) h = h.concat([[live[e.id][2] || 0, live[e.id][3] || 0]]).slice(-80)
                    hist[e.id] = h
                    live[e.id] = live[e.id].slice(0, 5).concat([h, root.studio.playing])   // la pantalla dibuja también la línea de tono
                }
                // Las perillas de TODOS los efectos automatizados siguen su curva al reproducir
                // (rides, lanzamientos, ducking y barridos de la mezcla automática se ven moverse)
                if (root.studio.playing && (e.automated || []).length) {
                    var f = root.studio.call("fxInfo", e.id)
                    if (f.ok) { moved[e.id] = f.effect.values; any = true }
                }
            }
            root.cardLive = live
            root.tuneHist = hist
            if (any) root.chain = root.chain.map(function (x) { return moved[x.id] ? Object.assign({}, x, { values: moved[x.id] }) : x })
        }
    }

    // ---------------- cadena de dispositivos (como un DAW: en fila, en orden de señal) ----------------
    // y a su lado Antes / Después: las dos pantallas de esa misma cadena (debajo si no cabe)
    Item {
        readonly property bool wide: root.width >= 1150
        width: root.width
        height: wide ? chainView.height : chainView.height + 8 + review.height
        DeviceChain { id: chainView; rk: root; width: parent.wide ? root.width - 338 : root.width }
        ReviewBody {
            id: review
            objectName: "review"
            x: parent.wide ? root.width - 330 : 0; y: parent.wide ? 0 : chainView.height + 8
            width: parent.wide ? 330 : root.width
            mixer: root.mixer; studio: root.studio; shown: root.shown
            beside: true; boxH: parent.wide ? chainView.height : 160
            src: root.target === 0 ? "master" : "rack"
        }
    }
    Item { width: 1; height: 8 }

    // ---------------- editor del efecto abierto ----------------
    Rectangle {
        visible: !!root.type
        width: root.width; height: visible ? ed.height + 20 : 0
        color: Theme.device; radius: Theme.radius; border.width: 1; border.color: Theme.deviceBorder
        Column {
            id: ed
            x: 10; y: 10; width: parent.width - 20
            spacing: 8
            Row {
                width: ed.width; spacing: 10
                Lcd { text: root.type ? root.type.af : ""; fontSize: 14 }
                Column {
                    width: ed.width - 260; anchors.verticalCenter: parent.verticalCenter
                    Text { width: parent.width; elide: Text.ElideRight; text: root.type ? root.type.name : ""
                           color: Theme.deviceInk; font.family: Theme.font; font.pixelSize: 15; font.weight: 700 }
                    Text { width: parent.width; wrapMode: Text.Wrap; text: root.type ? root.type.summary : ""
                           color: Theme.deviceInk; font.family: Theme.font; font.pixelSize: 11; font.weight: 500 }
                }
                Column {                        // entrada / salida medidas en el motor
                    width: 160; spacing: 3; anchors.verticalCenter: parent.verticalCenter
                    Repeater {
                        model: [["Entrada", 0], ["Salida", 1]]
                        Row {
                            required property var modelData
                            spacing: 6
                            Text { width: 48; text: modelData[0]; color: Theme.deviceInk; font.family: Theme.font; font.pixelSize: 11; font.weight: 600 }
                            Rectangle {
                                width: 70; height: 9; color: Theme.lcdBg; border.width: 1; border.color: Theme.line
                                anchors.verticalCenter: parent.verticalCenter
                                Rectangle { x: 1; y: 1; height: 7; color: (root.meters[modelData[1]] || -100) > -1 ? Theme.meterPeak : Theme.meterOk
                                            width: 68 * Math.max(0, Math.min(1, ((root.meters[modelData[1]] === undefined ? -100 : root.meters[modelData[1]]) + 60) / 60)) }
                            }
                            Text { text: root.db(root.meters[modelData[1]] === undefined ? -100 : root.meters[modelData[1]]) + " dB"
                                   color: Theme.lcd; font.family: Theme.font; font.pixelSize: 11; font.weight: 700 }
                        }
                    }
                    Text {
                        readonly property var extra: root.type && root.type.meters.length && root.type.key !== "eq" ? root.type.meters : []
                        visible: extra.length > 0
                        text: extra.map(function (n, i) { var v = root.meters[2 + i]; return n + ": " + (v === undefined ? "—" : root.curKey === "tune" && i < 2 ? FG.noteName(v) : v.toFixed(1)) }).join(" · ")
                        color: Theme.lcd; font.family: Theme.font; font.pixelSize: 11; font.weight: 700
                    }
                    Text { text: "Latencia: " + (root.cur ? (root.cur.latency_seconds * 1000).toFixed(2) : "0") + " ms (compensada)"
                           color: Theme.deviceInk; font.family: Theme.font; font.pixelSize: 11; font.weight: 600 }
                }
            }
            Column {                            // FX Lab: ramas y macros
                visible: root.curKey === "fxlab"
                width: ed.width; spacing: 6
                Text { width: parent.width; wrapMode: Text.Wrap; text: root.labBranchText()
                       color: Theme.deviceInk
                       font.family: Theme.font; font.pixelSize: 12; font.weight: 700 }
                Row {
                    spacing: 8
                    Text { anchors.verticalCenter: parent.verticalCenter; text: "Macros"
                           color: Theme.deviceInk; font.family: Theme.font; font.pixelSize: 13; font.weight: 700 }
                    HelpButton {
                        anchors.verticalCenter: parent.verticalCenter
                        title: "FX Lab: ramas y macros"
                        text: "Arrastra efectos entre «FX Lab» y «Rama B» (rama A) o entre «Rama B» y «Fin» (rama B). Las dos ramas suenan a la vez, alineadas aunque tengan latencias distintas.<br><br>Una macro mueve uno o varios parámetros de los efectos de esta pista: al girarla, al reproducir su automatización y al exportar."
                    }
                }
                Text { visible: root.labMacros.length === 0; text: "Sin macros asignadas"
                       color: Theme.deviceInk; font.family: Theme.font; font.pixelSize: 12; font.weight: 500 }
                Repeater {
                    model: root.labMacros
                    Row {
                        required property var modelData
                        spacing: 8
                        Text { height: 26; verticalAlignment: Text.AlignVCenter; color: Theme.deviceInk
                               text: "Macro " + modelData.macro + " → " + modelData.fx + " · " + modelData.name
                                     + "  " + (modelData.amount > 0 ? "+" : "−") + Math.round(Math.abs(modelData.amount) * 100) + " % del recorrido"
                               font.family: Theme.font; font.pixelSize: 12; font.weight: 600 }
                        NeoButton { text: "Quitar"; fontSize: 11; padX: 6; padY: 1; shadow: 2
                                    tip: "Quitar esta asignación (el parámetro vuelve a su valor de la perilla)"
                                    onClicked: root.setMacro(modelData.macro, modelData.effect_id, modelData.param, 0) }
                    }
                }
                Flow {
                    width: parent.width; spacing: 8
                    Select { width: 100; fontSize: 11; padY: 3
                             options: [["1", "Macro 1"], ["2", "Macro 2"], ["3", "Macro 3"], ["4", "Macro 4"]]
                             current: String(root.macroPick); tip: "La macro que se asigna"
                             onPicked: function (v) { root.macroPick = Number(v) } }
                    Select { width: 170; fontSize: 11; padY: 3
                             options: [["-1", root.labTargets.length ? "— efecto —" : "— añade un efecto —"]].concat(root.labTargets.map(function (e) { return [String(e.id), root.nameOf(e)] }))
                             current: String(root.macroFx); tip: "Efecto de esta pista cuyo parámetro moverá la macro"
                             onPicked: function (v) { root.macroFx = Number(v); root.macroParam = "" } }
                    Select { width: 150; fontSize: 11; padY: 3
                             options: [["", "— parámetro —"]].concat(root.macroFxDesc ? root.macroFxDesc.params.map(function (p) { return [p.id, p.name] }) : [])
                             current: root.macroParam; tip: "Parámetro que se mueve"
                             onPicked: function (v) { root.macroParam = v } }
                    Select { width: 120; fontSize: 11; padY: 3
                             options: [["1", "+100 %"], ["0.75", "+75 %"], ["0.5", "+50 %"], ["0.25", "+25 %"], ["-0.25", "−25 %"], ["-0.5", "−50 %"], ["-0.75", "−75 %"], ["-1", "−100 %"]]
                             current: String(root.macroAmount)
                             tip: "Cuánto del recorrido del parámetro mueve la macro de 0 a 100 % (negativo: al revés)"
                             onPicked: function (v) { root.macroAmount = Number(v) } }
                    NeoButton { text: "Asignar"; fontSize: 12; padX: 8; padY: 2; shadow: 2
                                tip: "Asignar la macro a ese parámetro (si ya tenía una, la sustituye)"
                                onClicked: { if (root.macroFx < 0 || !root.macroParam) root.studio.toast("Elige el efecto y el parámetro")
                                             else root.setMacro(root.macroPick, root.macroFx, root.macroParam, root.macroAmount) } }
                }
            }
            Flow {                              // G4: cadena lateral
                objectName: "keyRow"
                visible: !!root.cur && !!root.cur.can_sidechain
                width: ed.width; spacing: 8
                Text { text: "Escucha"; height: 28; verticalAlignment: Text.AlignVCenter; color: Theme.deviceInk
                       font.family: Theme.font; font.pixelSize: 13; font.weight: 700 }
                Select {
                    objectName: "keySel"
                    width: Math.min(230, ed.width * 0.35); fontSize: 12; padY: 4
                    options: root.keySources
                    current: String(root.cur ? root.cur.sidechain || 0 : 0)
                    tip: "Cadena lateral: el detector escucha otra pista y suena esta. El bombo en el compresor del bajo lo hace «respirar» con cada golpe; en la puerta, la abre al ritmo de la otra pista"
                    onPicked: function (v) { if (root.cur) root.setKey(root.cur.id, Number(v)) }
                }
                Text {
                    visible: !!root.cur && root.cur.sidechain > 0
                    height: 28; verticalAlignment: Text.AlignVCenter
                    text: "Lo que oye: " + root.db(root.keyDb) + " dB"
                    color: Theme.lcd; font.family: Theme.font; font.pixelSize: 12; font.weight: 700
                }
            }
            Flow {                              // efectos que usan un audio: respuesta al impulso, sonido o referencia
                objectName: "fxFileRow"
                visible: !!root.cur && !!root.cur.wants_file
                width: ed.width; spacing: 8
                NeoButton {
                    objectName: "fxFileBtn"
                    text: root.cur && root.cur.file ? "Cambiar audio…" : "Cargar audio…"; fontSize: 12; padX: 8; padY: 3; shadow: 2
                    tip: "WAV, AIFF, FLAC, OGG o MP3. Se guarda su ruta con el proyecto"
                    onClicked: root.pickFile(root.cur.id)
                }
                Text { height: 28; verticalAlignment: Text.AlignVCenter; elide: Text.ElideMiddle
                       width: Math.min(implicitWidth, Math.max(120, ed.width - 260))
                       text: root.cur && root.cur.file ? root.cur.file.split(/[\\/]/).pop() : "Sin audio"
                       color: Theme.lcd; font.family: Theme.font; font.pixelSize: 12; font.weight: 700 }
                NeoButton { visible: !!root.cur && !!root.cur.file; text: "Quitar"; fontSize: 12; padX: 8; padY: 3; shadow: 2
                            tip: "Dejar el efecto sin audio"; onClicked: root.setFile(root.cur.id, "") }
            }
            Row {                               // presets
                visible: !!root.type && root.type.params.length > 0
                width: ed.width; spacing: 8
                Text { text: "Preset"; height: 28; verticalAlignment: Text.AlignVCenter; color: Theme.deviceInk
                       font.family: Theme.font; font.pixelSize: 13; font.weight: 700 }
                Select {
                    width: Math.min(230, ed.width * 0.35); fontSize: 12; padY: 4
                    options: [["", "— elegir —"]].concat(root.presets.map(function (p) { return [p.name, p.name + (p.factory ? "" : " ★")] }))
                    current: root.presetName
                    tip: "Presets de fábrica y los tuyos (★). Los parámetros que no nombra vuelven a su valor por defecto."
                    onPicked: function (v) { if (v) root.applyPreset(v) }
                }
                Rectangle {
                    width: 150; height: 28; color: Theme.input; border.width: Theme.buttonBorder; border.color: Theme.line
                    TextInput {
                        id: presetIn
                        x: 6; width: parent.width - 12; anchors.verticalCenter: parent.verticalCenter
                        color: Theme.ink; font.family: Theme.font; font.pixelSize: 13; selectByMouse: true; clip: true
                        onAccepted: if (text.trim()) { root.savePreset(text); text = "" }
                        Text { visible: !presetIn.text && !presetIn.activeFocus; text: "nombre del preset"; color: Theme.ink
                               font: presetIn.font; anchors.verticalCenter: parent.verticalCenter }
                    }
                }
                NeoButton { text: "Guardar"; fontSize: 12; padX: 8; padY: 2; shadow: 2; tip: "Guardar los valores actuales como preset tuyo"
                            onClicked: { if (presetIn.text.trim()) { root.savePreset(presetIn.text); presetIn.text = "" } else root.studio.toast("Escribe un nombre para el preset") } }
                NeoButton { text: "Borrar"; fontSize: 12; padX: 8; padY: 2; shadow: 2
                            visible: root.presets.some(function (p) { return p.name === root.presetName && !p.factory })
                            tip: "Borrar este preset tuyo"; onClicked: root.deletePreset() }
            }
            Column {                            // línea de automatización del parámetro elegido
                visible: !!root.type && root.type.params.length > 0
                width: ed.width; spacing: 4
                Row {
                    spacing: 8
                    Text { text: "Automatización"; height: 26; verticalAlignment: Text.AlignVCenter; color: Theme.deviceInk
                           font.family: Theme.font; font.pixelSize: 13; font.weight: 700 }
                    Select {
                        width: 170; fontSize: 11; padY: 3
                        options: root.type ? root.type.params.map(function (p) { return [p.id, p.name + (root.isAuto(p.id) ? " ∿" : "")] }) : []
                        current: root.autoParam
                        onPicked: function (v) { root.autoParam = v }
                    }
                    Hint {
                        color: Theme.deviceInk
                        icon: "abre"
                        text: root.autoPts.length ? root.autoPts.length + " puntos" : "Clic en la línea: punto"
                        more: root.autoPts.length ? "El parámetro sigue la curva al reproducir y al exportar" : "Sin curva todavía: un clic en la línea añade el primer punto"
                    }
                    NeoButton { text: "Quitar curva"; fontSize: 11; padX: 6; padY: 1; shadow: 2; visible: root.autoPts.length > 0
                                tip: "El parámetro vuelve a su valor fijo"; onClicked: root.setAuto([]) }
                }
                Canvas {
                    property var themeNow: Theme.spec; onThemeNowChanged: requestPaint()   // repintar al cambiar el color
                    id: lane
                    width: ed.width; height: 84
                    property int drag: -1
                    property var pts: root.autoPts
                    readonly property real playX: root.studio.step < 0 ? -1 : width * (root.studio.step % 256) / 256
                    onPtsChanged: requestPaint()
                    onPlayXChanged: requestPaint()
                    onWidthChanged: requestPaint()
                    function xOf(t) { return width * t / root.span }
                    function yOf(v) { var d = root.autoDesc; return d ? height - 6 - (height - 12) * root.toPos(d, v) / 100 : height / 2 }
                    function tOf(x) { return Math.max(0, Math.min(root.span, x / width * root.span)) }
                    function vOf(y) { return root.fromPos(root.autoDesc, Math.max(0, Math.min(100, 100 * (height - 6 - y) / (height - 12)))) }
                    function hit(x, y) { for (var i = 0; i < pts.length; i++) if (Math.abs(xOf(pts[i][0]) - x) < 7 && Math.abs(yOf(pts[i][1]) - y) < 7) return i; return -1 }
                    onPaint: {
                        var ctx = getContext("2d"); ctx.reset()
                        ctx.fillStyle = String(Theme.screen); ctx.fillRect(0, 0, width, height)
                        ctx.strokeStyle = "rgba(255,255,255,0.10)"; ctx.lineWidth = 1
                        for (var b = 0; b <= 16; b++) { var gx = width * b / 16; ctx.beginPath(); ctx.moveTo(gx, 0); ctx.lineTo(gx, height); ctx.stroke() }
                        var p = pts || []
                        if (p.length) {
                            ctx.beginPath(); ctx.moveTo(0, yOf(p[0][1]))
                            for (var i = 0; i < p.length; i++) ctx.lineTo(xOf(p[i][0]), yOf(p[i][1]))
                            ctx.lineTo(width, yOf(p[p.length - 1][1]))
                            ctx.strokeStyle = String(Theme.lcdSoft); ctx.lineWidth = 2; ctx.stroke()
                            ctx.fillStyle = String(Theme.lcd)
                            for (var j = 0; j < p.length; j++) ctx.fillRect(xOf(p[j][0]) - 4, yOf(p[j][1]) - 4, 8, 8)
                        }
                        if (playX >= 0) { ctx.strokeStyle = String(Theme.meterPeak); ctx.beginPath(); ctx.moveTo(playX, 0); ctx.lineTo(playX, height); ctx.stroke() }
                        ctx.fillStyle = String(Theme.screenDim); ctx.font = "11px '" + Theme.font + "'"
                        ctx.fillText("16 compases · clic: añadir · arrastrar: mover · clic derecho: borrar", 6, 12)
                    }
                    MouseArea {
                        anchors.fill: parent
                        enabled: !!root.autoDesc
                        acceptedButtons: Qt.LeftButton | Qt.RightButton
                        onPressed: function (m) {
                            var i = lane.hit(m.x, m.y), p = lane.pts.slice()
                            if (m.button === Qt.RightButton) { if (i >= 0) { p.splice(i, 1); root.setAuto(p) } return }
                            if (i < 0) {
                                p.push([lane.tOf(m.x), lane.vOf(m.y)]); p.sort(function (a, b) { return a[0] - b[0] })
                                root.autoPts = p; i = lane.hit(m.x, m.y)
                            }
                            lane.drag = i
                        }
                        onPositionChanged: function (m) {
                            if (lane.drag < 0) return
                            var p = root.autoPts.slice(); p[lane.drag] = [lane.tOf(m.x), lane.vOf(m.y)]; root.autoPts = p
                        }
                        onReleased: { if (lane.drag >= 0) { lane.drag = -1; root.setAuto(root.autoPts) } }
                    }
                }
            }
            Canvas {                            // curva real del EQ o espectro del Analizador
                property var themeNow: Theme.spec; onThemeNowChanged: requestPaint()   // repintar al cambiar el color
                id: plot
                readonly property bool eq: !!root.cur && (root.cur.key === "eq")
                readonly property bool an: !!root.cur && root.cur.key === "analyzer"
                visible: eq || an
                width: ed.width; height: visible ? 120 : 0
                property var bands: eq ? root.meters.slice(2) : root.spectrum
                onBandsChanged: requestPaint()
                onPaint: {
                    var ctx = getContext("2d"); ctx.reset()
                    ctx.fillStyle = String(Theme.screen); ctx.fillRect(0, 0, width, height)
                    ctx.strokeStyle = "rgba(255,255,255,0.10)"; ctx.lineWidth = 1
                    var lo = eq ? -24 : -90, hi = eq ? 24 : 0
                    ;[20, 50, 100, 200, 500, 1000, 2000, 5000, 10000, 20000].forEach(function (f) {
                        var x = width * Math.log(f / 20) / Math.log(1000); ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, height); ctx.stroke()
                    })
                    for (var g = lo; g <= hi; g += eq ? 6 : 15) {
                        var gy = height * (hi - g) / (hi - lo); ctx.beginPath(); ctx.moveTo(0, gy); ctx.lineTo(width, gy); ctx.stroke()
                    }
                    var d = bands || []; if (d.length < 2) return
                    ctx.beginPath()
                    for (var i = 0; i < d.length; i++) {
                        var x2 = width * i / (d.length - 1), y2 = height * (hi - Math.max(lo, Math.min(hi, d[i]))) / (hi - lo)
                        if (i) ctx.lineTo(x2, y2); else ctx.moveTo(x2, y2)
                    }
                    ctx.strokeStyle = eq ? String(Theme.lcdSoft) : String(Theme.meterOk); ctx.lineWidth = 2; ctx.stroke()
                    ctx.fillStyle = String(Theme.screenDim); ctx.font = "11px '" + Theme.font + "'"
                    ctx.fillText(eq ? "respuesta real del EQ (±24 dB)" : "espectro (dBFS, 20 Hz – 20 kHz)", 6, 12)
                }
            }
        }
    }
    Item { width: 1; height: 10 }

    // ---------------- biblioteca (6 secciones, 20 carpetas, 96 módulos) ----------------
    Flow {
        visible: root.libOpen; height: visible ? implicitHeight : 0
        width: root.width; spacing: 6; bottomPadding: 8
        Repeater {
            model: FL.FAMILIES
            NeoButton {
                required property var modelData
                required property int index
                readonly property bool on: root.family === index
                text: modelData.name; fontSize: 12; padX: 8; padY: 2
                color: on ? Theme.pressedBg : Theme.button; textColor: on ? Theme.pressedInk : Theme.ink; pressedState: on
                onClicked: root.family = index
            }
        }
    }
    Column {
        visible: root.libOpen; height: visible ? implicitHeight : 0
        width: root.width; spacing: 6
        Repeater {
            model: FL.FAMILIES[root.family].folders
            Column {
                id: folder
                required property var modelData
                width: root.width; spacing: 4
                Text { text: folder.modelData.name; color: Theme.ink; font.family: Theme.font; font.pixelSize: 13; font.weight: 700 }
                Flow {
                    width: root.width; spacing: 5
                    Repeater {
                        model: folder.modelData.items
                        Item {
                            id: it
                            required property var modelData
                            readonly property var fx: root.built[modelData[0]] || null
                            width: fx ? addBtn.width : todo.width + 12; height: 26
                            NeoButton {
                                id: addBtn
                                visible: !!it.fx
                                text: "+ " + it.modelData[0] + " " + it.modelData[1]; fontSize: 11; padX: 6; padY: 1; shadow: 2
                                color: Theme.lcdSoft; textColor: Theme.inkOnColor
                                tip: it.fx ? it.fx.summary : ""
                                onClicked: if (it.fx.key) root.add(it.fx.key); else root.studio.openModule(it.fx.place, it.fx.summary)
                            }
                            Rectangle {
                                visible: !it.fx
                                width: parent.width; height: 24; color: "transparent"
                                border.width: 1; border.color: Theme.ink; opacity: 0.45
                                Text { id: todo; x: 6; anchors.verticalCenter: parent.verticalCenter
                                       text: it.modelData[0] + " " + it.modelData[1] + " · por construir"
                                       color: Theme.ink; font.family: Theme.font; font.pixelSize: 11; font.weight: 500 }
                            }
                        }
                    }
                }
            }
        }
    }
    Hint {
        visible: root.libOpen; width: root.width; color: Theme.ink
        icon: "info"
        text: Object.keys(root.built).length + " de 96 disponibles"
        more: "Suenan en el motor C++, tienen presets y automatización, se guardan en el proyecto y su latencia se compensa."
    }

    Component.onCompleted: {
        var r = studio.call("fxCatalog")
        catalog = r.ok ? r.catalog : []
        if (!master) { studio.fxBody = root; if (follow >= 0) target = follow }
        reload()
    }

}
