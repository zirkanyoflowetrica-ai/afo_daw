import QtQuick
import "mixdata.js" as MD
import "../theme"
import "layout.js" as L

// Pistas de Instrumento, Batería, Voz e IA de la plantilla (mk, addT, pick, basic, piano roll, patrón…).
// Instrumento y Batería suenan con el sintetizador del motor C++ (plugin de Tracktion que toca un
// clip MIDI): editar una nota solo rehace el clip, sin renderizar. Las de Voz graban con el motor
// (Tracktion escribe el WAV desde la entrada del dispositivo). Pistas con IA genera instrumentales
// reales con ACE-Step en el equipo (ai_music.py, en otro proceso): el WAV entra como pista de audio.
QtObject {
    id: sq
    property var studio
    property int uidN: 0
    property var act: ({ inst: "", drum: "", ia: "", voz: "" })   // pista activa de cada módulo (uid)
    property int oct: 4
    property bool sus: false
    property var draftIa: ({ prompt: "", style: "Trap", cre: 50, dur: 60, key: "Auto", inst: true, lyrics: "", bpmSync: true, part: "Guitarra", partPrompt: "", partLyrics: "" })
    // IA en dos modos: «song» = canción completa en audio (ACE-Step) · «midi» = solo las notas (MIDI-LLM)
    property string iaMode: "song"
    property var draftMidi: ({ prompt: "", len: 2046, cre: 60 })
    property var midiAi: ({ ok: false, engineOk: false, model: { done: false, have: 0, size: 0 }, compositions: [] })
    property bool composing: false
    property bool midiDownloading: false
    property real midiProgress: 0
    property string midiMsg: ""
    property real midiDlProgress: 0
    property string midiDlMsg: ""
    // IA local (ACE-Step): estado del motor y los modelos, avance de la generación y de la descarga
    property var ai: ({ ok: false, engineOk: false, installed: "", packs: [], generations: [], styles: [], keys: [] })
    property bool generating: false
    property bool downloading: false
    property real aiProgress: 0
    property string aiMsg: ""
    property real dlProgress: 0
    property string dlMsg: ""
    // Grabador de cintas: entrada del dispositivo, escucha por los altavoces y toma en curso
    property var inputs: []
    property string input: ""
    property bool monitor: false
    property bool recording: false
    property string armedUid: ""
    property string wantUid: ""                // la armada que espera a que el equipo tenga entradas
    // G3: más pistas de voz grabando en la misma pasada, punch con el tramo del bucle
    property var extraUids: []
    property bool punch: false
    // G2: teclado MIDI. Lo toca y lo graba el motor («All MIDI Ins» de Tracktion); aquí qué pista
    // está armada, si se graba, los teclados conectados y la rejilla de «Cuantizar».
    property string midiUid: ""
    property bool midiRec: false
    property var midiIns: []
    property string qGrid: "1/16"
    property bool qEnds: false
    readonly property var qGrids: [["1/4", "Negra"], ["1/8", "Corchea"], ["1/8T", "Corchea de tresillo"],
        ["1/16", "Semicorchea"], ["1/16T", "Semicorchea de tresillo"], ["1/32", "Fusa"]]

    readonly property var src: ({ inst: "inst", drum: "drums", ia: "ia", voz: "cinta", audio: "pistas" })
    readonly property var tn: ({ inst: "Instrumento", drum: "Batería", ia: "IA", voz: "Voz", audio: "Audio", aux: "Aux" })
    readonly property var insts: [["Piano de cola", "Teclas"], ["Bajo sintético", "Graves"], ["Batería acústica", "Percusión"],
        ["Guitarra eléctrica", "Cuerdas"], ["Pad ambiental", "Sintetizador"], ["Cuerdas de orquesta", "Cuerdas"],
        ["Voz coral", "Voces"], ["Campanas", "Percusión"], ["Bajo 808", "Graves"], ["Sinte analógico", "Sintetizador"],
        ["Sinte de tablas", "Sintetizador"], ["Sampler", "Tu sonido"],
        ["Sinte FM", "Sintetizador"], ["Granular", "Tu sonido"], ["Teclas", "Teclas"], ["Modelo físico", "Cuerdas"]]
    // Filas del Piano roll: C5..C4 en la octava 4; «Octava» las transpone (y lo que suena, X2)
    readonly property var notes: ["C5", "B4", "A#4", "A4", "G#4", "G4", "F#4", "F4", "E4", "D#4", "D4", "C#4", "C4"]
        .map(function (n) { return n.slice(0, -1) + (Number(n.slice(-1)) + oct - 4) })
    readonly property var base: [523.25, 493.88, 466.16, 440, 415.3, 392, 369.99, 349.23, 329.63, 311.13, 293.66, 277.18, 261.63]
        .map(function (f) { return f * Math.pow(2, oct - 4) })
    readonly property var dn: ["Bombo", "Caja", "Hi-hat", "Hi-hat abierto", "Palmas", "Tom", "Platillo", "Cencerro"]
    readonly property var styles: ["Lo-fi", "Funk", "Ambient", "Rock", "Electrónica"]


    // ---------------- acceso ----------------
    function indexOf(uid) { for (var i = 0; i < studio.tracks.length; i++) if (studio.tracks[i].uid === uid) return i; return -1 }
    function trackOf(uid) { var i = indexOf(uid); return i >= 0 ? studio.tracks[i] : null }
    function active(type) { return trackOf(act[type]) }
    function isSynth(t) { return t.type === "inst" || t.type === "drum" }
    function disconnected(t) { return t.type !== "audio" && !!studio.hidden[src[t.type]] }
    function cfgOf(type) { var t = active(type); return t ? t.cfg : (type === "ia" ? draftIa : {}) }
    function sub(t) {
        if (disconnected(t)) return "módulo desconectado"
        if (t.midi && t.midi.length) return "MIDI · " + t.midi.length + (t.midi.length === 1 ? " nota" : " notas") + (t.type === "inst" ? " · " + insts[t.cfg.v][0] : "")
        if (t.type === "inst") return "síntesis · " + insts[t.cfg.v][0]
        if (t.type === "drum") return "síntesis · 16 pasos"
        if (t.type === "voz") return t.len > 0 ? "toma " + L.fmt(t.len) + " · motor nativo" : "sin toma · graba en Grabador de cintas"
        if (t.type === "aux") return "bus Aux · recibe los envíos de la consola"
        return ""
    }
    function replace(uid, changes) {
        var i = indexOf(uid); if (i < 0) return null
        var t = studio.tracks.slice()
        t[i] = Object.assign({}, t[i], changes)
        studio.tracks = t
        return t[i]
    }

    // ---------------- crear, elegir, quitar ----------------
    function mk(type, name) {
        var t = { uid: "s" + (++uidN), id: -1, type: type, name: name, len: 0, peaks: [], note: "",
                  mute: false, solo: false, vol: 70, pan: 50, clips: [], cfg: {}, roll: {}, pat: {} }
        if (type === "inst") { t.cfg = { v: 0, vel: 70, bri: 50, rev: 30 }; t.clips = [[0, 50], [62.5, 37.5]] }
        if (type === "drum") { t.cfg = { vol: 80, tun: 50, sw: 20 }; t.clips = [[0, 100]] }
        if (type === "ia") t.cfg = Object.assign({}, draftIa)
        if (type === "voz") t.start = 0
        return t
    }
    function basic() {
        var p = {}
        ;[0, 4, 8, 12].forEach(function (s) { p["0-" + s] = 1 })
        ;[4, 12].forEach(function (s) { p["1-" + s] = 1 })
        ;[0, 2, 4, 6, 8, 10, 12, 14].forEach(function (s) { p["2-" + s] = 1 })
        p["3-14"] = 1
        return p
    }
    function push(t) {
        if (isSynth(t)) t.id = engineTrack(t)
        if (t.type === "voz") t.id = recTrack(t)
        if (t.type === "aux") t.id = auxTrack(t)
        var a = studio.tracks.slice(); a.push(t); studio.tracks = a
        var c = Object.assign({}, act); c[t.type] = t.uid; act = c
        studio.selected = a.length - 1
        studio.followSelection(t)                  // lo recién creado es lo elegido: el editor de abajo lo enseña
        if (isSynth(t)) update(t.uid)
        if (t.type === "voz") { armedUid = t.uid; arm() }
    }
    // Pista del motor con el sintetizador (−1 si el motor no está disponible)
    function engineTrack(t) {
        if (!studio.engineOk) return -1
        var r = studio.call("synthCreate", t.name, t.type === "drum" ? 1 : 0)
        if (!r.ok) { studio.toast(r.error); return -1 }
        return r.track.id
    }
    function recTrack(t) {
        if (!studio.engineOk) return -1
        var r = studio.call("recCreate", t.name)
        if (!r.ok) { studio.toast(r.error); return -1 }
        return r.track.id
    }
    function auxTrack(t) {
        if (!studio.engineOk) return -1
        var r = studio.call("auxCreate", t.name)
        if (!r.ok) { studio.toast(r.error); return -1 }
        return r.track.id
    }
    function addTrack(type) {
        if (type === "ia") {           // la IA no crea pistas vacías: «Pista nueva › Generar con IA» (F5)
            if (studio.hidden.ia) studio.setHidden("ia", false)
            studio.newTrack("gen"); aiRefresh()
            return null
        }
        var n = studio.tracks.filter(function (x) { return x.type === type }).length + 1
        var t = mk(type, tn[type] + " " + n)
        if (type === "drum") t.pat = basic()
        if (studio.hidden[src[type]]) studio.setHidden(src[type], false)
        push(t)
        return t
    }
    // Las 3 pistas con las que arranca la plantilla
    function createDefaults() {
        var a = mk("inst", "Acordes"), b = mk("inst", "Bajo"), d = mk("drum", "Batería 1")
        b.cfg.v = 1
        ;[[0, 0], [4, 4], [7, 5], [10, 6], [3, 8], [6, 10], [9, 12]].forEach(function (rc) { a.roll[rc[0] + "-" + rc[1]] = 1 })
        ;[[12, 0], [12, 6], [12, 8], [10, 12], [12, 14]].forEach(function (rc) { b.roll[rc[0] + "-" + rc[1]] = 1 })
        d.pat = basic()
        a.id = engineTrack(a); b.id = engineTrack(b); d.id = engineTrack(d)
        var t = studio.tracks.slice(); t.unshift(a, b, d); studio.tracks = t
        act = { inst: a.uid, drum: d.uid, ia: "", voz: "" }
        studio.selected = 0
        update(a.uid); update(b.uid); update(d.uid)
    }
    function pick(i) {
        var t = studio.tracks[i]; if (!t) return
        studio.selected = i
        studio.followSelection(t)
        if (act[t.type] !== undefined) { var c = Object.assign({}, act); c[t.type] = t.uid; act = c }
        var now = trackOf(armedUid)                // elegir otra voz la arma; una pista de audio armada no se suelta sola
        if (t.type === "voz" && !recording && (!now || now.type === "voz")) { armedUid = t.uid; arm() }
        if (t.type === "inst" && midiUid && midiUid !== t.uid && !midiRec) midiArm(true)   // G2: el teclado sigue a la pista elegida
    }
    function forget(t) {
        if (t.uid === armedUid) {
            if (recording) stopTake(false)
            studio.call("recArm", -1, "", false); armedUid = ""; extraUids = []
        }
        if (extraUids.indexOf(t.uid) >= 0) extraUids = extraUids.filter(function (x) { return x !== t.uid })   // G3
        if (t.uid === midiUid) { if (midiRec) { midiRec = false; studio.call("recStop", true) } studio.call("midiArm", -1); midiUid = "" }
        if ((isSynth(t) || t.type === "voz" || t.type === "aux") && t.id >= 0) studio.call("removeTrack", t.id)
        var c = Object.assign({}, act)
        for (var k in c) if (c[k] === t.uid) {
            var other = studio.tracks.filter(function (x) { return x.type === k && x.uid !== t.uid })[0]
            c[k] = other ? other.uid : ""
        }
        act = c
        if (t.type === "voz") Qt.callLater(arm)
    }

    // ---------------- Grabador de cintas (graba el motor) ----------------
    function refreshInputs() {
        var r = studio.engineOk ? studio.call("recInputs") : { ok: false }
        inputs = r.ok ? r.inputs : []
        if (inputs.indexOf(input) < 0) input = inputs.length ? inputs[0] : ""
    }
    // Arma la pista de voz activa en la entrada elegida; sin pista o con el módulo quitado, desarma
    function arm() {
        if (!studio.engineOk || recording || midiUid) return
        if (!armedUid && wantUid) armedUid = wantUid      // se enchufó una entrada: la voz que esperaba
        var t = trackOf(armedUid)
        if (!t || t.id < 0 || disconnected(t)) {          // con su módulo apagado, la pista no graba
            if (armedUid) studio.call("recArm", -1, "", false)
            armedUid = ""; return
        }
        refreshInputs()
        if (!inputs.length) { wantUid = armedUid; armedUid = ""; return }
        wantUid = ""
        var r = studio.call("recArm", t.id, input, monitor)
        armedUid = r.ok ? t.uid : ""
        if (!r.ok) { studio.toast(r.error); return }
        var keep = []                          // G3: las demás pistas armadas siguen armadas
        extraUids.forEach(function (u) {
            var x = trackOf(u)
            if (!x || x.uid === t.uid || x.id < 0) return
            var a = studio.call("recArmAdd", x.id, input, true)
            if (a.ok) keep.push(u); else studio.toast(a.error)
        })
        extraUids = keep
    }
    // G3: armar o soltar otra pista de voz para grabarla a la vez que la activa
    function armExtra(uid, on) {
        if (!studio.engineOk || recording) return false
        var t = trackOf(uid)
        if (!t || ["voz", "audio", "ia"].indexOf(t.type) < 0 || t.id < 0) return false
        if (uid === armedUid) {
            if (!on) studio.toast("«" + t.name + "» es la pista activa: elige otra en las pestañas para soltarla")
            return !!on
        }
        var r = studio.call("recArmAdd", t.id, input, !!on)
        if (!r.ok) { studio.toast(r.error); return false }
        var u = extraUids.filter(function (x) { return x !== uid })
        if (on) u.push(uid)
        extraUids = u
        return true
    }
    function isArmed(uid) { return uid === armedUid || extraUids.indexOf(uid) >= 0 }
    function toggleRecordArm(uid) {
        if (recording || midiRec) return false
        var t = trackOf(uid)
        if (!t || t.id < 0 || t.frozen) return false
        if (t.type === "inst") {
            var a = Object.assign({}, act); a.inst = uid; act = a
            return midiArm(midiUid !== uid)
        }
        if (["audio", "voz", "ia"].indexOf(t.type) < 0) return false
        if (isArmed(uid)) {
            if (uid !== armedUid) return armExtra(uid, false)
            var r = studio.call("recArm", -1, "", false)
            if (!r.ok) { studio.toast(r.error); return false }
            armedUid = ""; extraUids = []
            return true
        }
        if (midiUid) { studio.call("midiArm", -1); midiUid = "" }
        if (armedUid) return armExtra(uid, true)
        armedUid = uid; arm()
        return armedUid === uid
    }
    function toggleRecord() {
        if (recording) { stopTake(false); return }
        if (midiRec) { midiStop(); return }
        if (midiUid) { midiStart(); return }
        var s = studio.tracks[studio.selected]      // sin nada armado se graba en la pista elegida
        if (!armedUid && s && s.type === "inst") { if (toggleRecordArm(s.uid)) midiStart(); return }
        if (!armedUid && s && (s.type === "audio" || s.type === "voz")) armedUid = s.uid
        startTake()
    }
    function stopRecording() {
        if (recording) stopTake(false)
        if (midiRec) midiStop()
    }
    function setPunch(on) {
        if (!studio.engineOk) return false
        if (on && !studio.loopSet) { studio.toast("Marca primero el tramo arrastrando en la regla del Arreglo: el punch graba solo ahí"); return false }
        var r = studio.call("recPunch", !!on)
        if (!r.ok) { studio.toast(r.error); return false }
        punch = r.punch
        return true
    }
    // G3: lo grabado entra como tomas de la pista (F4): lo de antes queda como una toma más y suena la última pasada
    function applyTake(info) {
        var t = null
        for (var i = 0; i < studio.tracks.length; i++) if (studio.tracks[i].id === info.id) t = studio.tracks[i]
        if (!t) return null
        var tk = (t.takes || []).slice(), prev = info.previous || { source: "", clips: [] }
        if (!tk.length && prev.source) tk.push({ name: "Toma 1", source: prev.source, clips: prev.clips, ai: false })
        else if (tk.length) tk[t.take || 0] = Object.assign({}, tk[t.take || 0], { clips: prev.clips })
        var n = 1
        tk.forEach(function (k) { if (k.name.indexOf("Grabación") === 0) n++ })
        ;(info.takes || []).forEach(function (p) { tk.push({ name: "Grabación " + (n++), source: p, clips: info.clips || [], ai: false }) })
        var many = tk.length > 1
        replace(t.uid, { len: info.length_seconds, peaks: info.peaks, start: info.start_seconds || 0, aclips: info.clips || studio.clipsOf(t.id),
                         takes: many ? tk : [], take: many ? tk.length - 1 : 0 })
        studio.mixer.unlinkTrack(info.id)
        studio.mixer.linkTrack(info)
        return t
    }
    function setInput(v) { input = v; arm() }
    function setMonitor(b) { monitor = b; arm() }
    function startTake() {
        var t = trackOf(armedUid) || active("voz")
        if (!t) { studio.toast("Arma una pista de audio primero"); return }
        if (recording) return
        if (armedUid !== t.uid) { armedUid = t.uid; arm() }
        if (armedUid !== t.uid) {
            if (!inputs.length) studio.toast("El dispositivo de audio no tiene entradas: elige otro en «Audio» (p. ej. ASIO4ALL)")
            return
        }
        var r = studio.call("recStart")
        if (!r.ok) { studio.toast(r.error); return }
        recording = true
    }
    function stopTake(discard) {
        if (!recording) return
        recording = false
        var r = studio.call("recStop", !!discard)
        if (!r.ok) { studio.toast(r.error); return }
        if (discard) return
        var names = []
        ;(r.tracks || [r.track]).forEach(function (info) {    // G3: todas las pistas armadas
            if (!info.source_path) return
            var t = applyTake(info)
            if (t) names.push(t.name + ((info.takes || []).length > 1 ? " (" + info.takes.length + " pasadas)" : ""))
        })
        if (!names.length) { studio.toast(r.why || "La toma quedó vacía"); return }
        studio.markDirty()
        studio.toast("Toma guardada en " + names.join(", ") + " (" + L.fmt(r.track.length_seconds || 0) + ")")
    }
    function listenTake() {
        var t = active("voz")
        if (!t || t.id < 0) { studio.toast("Crea una pista de voz primero"); return }
        var r = studio.call("recListen", t.id)
        if (!r.ok) studio.toast(r.error)
    }

    // ---------------- G2: teclado MIDI ----------------
    // Arma la pista de instrumento activa: lo que se toque (teclado MIDI conectado, el de pantalla o
    // el del ordenador) suena con su instrumento. Volver a llamarlo la suelta.
    function midiArm(on) {
        if (!studio.engineOk) { studio.toast("Motor nativo no disponible"); return false }
        if (!on) {
            if (midiRec) midiStop()
            if (midiUid) studio.call("midiArm", -1)
            midiUid = ""; Qt.callLater(arm)       // la pista de voz vuelve a quedar armada
            return true
        }
        var t = active("inst")
        if (!t || t.id < 0) { studio.toast("Crea una pista de instrumento primero"); return false }
        if (recording) { studio.toast("Termina la toma de voz primero"); return false }
        var r = studio.call("midiArm", t.id)
        if (!r.ok) { studio.toast(r.error); midiUid = ""; return false }
        if (armedUid) wantUid = armedUid
        armedUid = ""
        midiUid = t.uid; midiIns = r.inputs
        studio.toast(midiIns.length ? "«" + t.name + "» suena con " + midiIns.join(", ") + " y con el teclado de pantalla"
                                    : "«" + t.name + "» suena con el teclado de pantalla o el del ordenador (A W S E D F T G Y H U J K)")
        return true
    }
    function midiKey(note, down) {
        if (!midiUid) return false
        var r = studio.call("midiNote", note, down ? 100 : 0)
        return r.ok
    }
    // Grabar: el motor arranca desde el cursor y guarda lo tocado; al parar se suma a las notas de la pista
    function midiStart() {
        if (!midiUid && !midiArm(true)) return false
        if (midiRec) return true
        var r = studio.call("recStart")
        if (!r.ok) { studio.toast(r.error); return false }
        midiRec = true
        return true
    }
    function midiStop() {
        if (!midiRec) return false
        midiRec = false
        var t = trackOf(midiUid)
        var r = studio.call("midiTake", JSON.stringify(t ? { type: t.type, cfg: t.cfg, clips: t.clips, roll: t.roll, midi: t.midi || null } : {}))
        if (!r.ok) { studio.toast(r.error); return false }
        if (!t || !r.added) { studio.toast("No se grabó ninguna nota"); return false }
        replace(t.uid, { midi: r.midi, midiSrc: t.midiSrc || "Teclado MIDI" }); update(t.uid); studio.markDirty()
        studio.toast(r.added + (r.added === 1 ? " nota grabada" : " notas grabadas") + " en «" + t.name + "»")
        return true
    }
    function quantize(grid, ends) {
        if (grid) qGrid = grid
        if (ends !== undefined) qEnds = ends
        var t = active("inst")
        if (!t) { studio.toast("Crea una pista de instrumento primero"); return false }
        var r = studio.call("midiQuantize", JSON.stringify({ type: t.type, cfg: t.cfg, clips: t.clips, roll: t.roll, midi: t.midi || null }),
                            qGrid, 100, qEnds)
        if (!r.ok) { studio.toast(r.error); return false }
        replace(t.uid, { midi: r.midi, midiSrc: t.midiSrc || "Cuantizado" }); update(t.uid); studio.markDirty()
        studio.toast(r.moved ? r.moved + (r.moved === 1 ? " nota alineada" : " notas alineadas") + " a " + qGrid : "Las notas ya estaban en la rejilla " + qGrid)
        return true
    }

    // ---------------- sintetizador del motor ----------------
    // Manda parámetros y patrón a la pista del motor (settingsOnly: solo parámetros, p. ej. al girar una perilla)
    function update(uid, settingsOnly) {
        var t = trackOf(uid)
        if (!t || !isSynth(t) || t.id < 0) return
        var r = studio.call("synthUpdate", t.id, JSON.stringify({
            type: t.type, cfg: t.cfg, clips: t.clips, roll: t.roll, pat: t.pat, midi: t.midi || null,
            sus: t.type === "inst" && sus, settingsOnly: !!settingsOnly }))
        if (!r.ok) studio.toast(r.error)
        else {
            if (r.warning) studio.toast(r.warning)
            if (r.length >= 0 && r.length !== t.len) replace(uid, { len: r.length })
        }
    }
    function rerenderAll(type) {
        studio.tracks.forEach(function (t) { if (isSynth(t) && (!type || t.type === type)) update(t.uid) })
    }
    function audition(data) {
        if (!studio.engineOk) return
        var r = studio.call("synthAudition", JSON.stringify(data))
        if (!r.ok && r.error) studio.toast(r.error)
    }
    function noteDur(d) { return sus ? 1.4 : (d || 0.4) }
    function previewNote(cfg, freq, d) {
        var note = Math.round(69 + 12 * Math.log(freq / 440) / Math.LN2)
        previewMidi(cfg, note, d)
    }
    function previewMidi(cfg, note, d) { var t = active("inst"); audition({ type: "inst", cfg: cfg, note: note, seconds: noteDur(d), id: t ? t.id : -1 }) }
    function previewDrum(cfg, i) { var t = active("drum"); audition({ type: "drum", cfg: cfg, lane: i, id: t ? t.id : -1 }) }
    // Sampler de los pads: una ruta por carril ("" = sonido sintetizado); `paths` sin un carril lo deja como está
    function setDrumSamples(paths, replaceAll) {
        var t = active("drum")
        if (!t) { studio.toast("Crea una pista de batería primero"); return false }
        var cur = (t.cfg.smp || []).slice()
        for (var i = 0; i < 8; i++) if (replaceAll || paths[i]) cur[i] = paths[i] || ""
        setCfg("drum", "smp", cur)
        return true
    }

    // ---------------- Instrumentos y Piano roll ----------------
    function setCfg(type, key, value) {
        var t = active(type)
        if (!t) { if (type === "ia") { var d = Object.assign({}, draftIa); d[key] = value; draftIa = d } return }
        var c = Object.assign({}, t.cfg); c[key] = value
        replace(t.uid, { cfg: c })
        // swing, octava, largo de los pads y variación mueven las notas; el resto son parámetros
        if (isSynth(t)) update(t.uid, ["sw", "oct", "len", "seed"].indexOf(key) < 0)
    }
    function setVoice(v) {
        var t = active("inst"); if (!t) return
        setCfg("inst", "v", ((v % insts.length) + insts.length) % insts.length)
    }
    // Una pista con MIDI (de la IA o importado) no se edita en la rejilla de 16 pasos
    function midiLocked(t) {
        if (!t || !t.midi || !t.midi.length) return false
        studio.toast("«" + t.name + "» toca un MIDI de " + t.midi.length + " notas: la rejilla no lo edita. «Pasar a rejilla» lo vacía.")
        return true
    }
    function dropMidi(type) {
        var t = active(type); if (!t || !t.midi) return
        replace(t.uid, { midi: null, midiSrc: "" }); update(t.uid); studio.markDirty()
    }
    function toggleRoll(r, c) {
        var t = active("inst"); if (!t || midiLocked(t)) return
        var roll = Object.assign({}, t.roll), k = r + "-" + c
        if (base[r] === undefined) return                  // fila fuera del teclado
        if (roll[k]) delete roll[k]; else { roll[k] = 1; previewNote(t.cfg, base[r]) }
        replace(t.uid, { roll: roll }); update(t.uid)
    }
    // Piano roll de las notas con duración propia (MidiRoll); sin notas, la pista vuelve a su rejilla de 16 pasos
    function setMidi(uid, list) {
        var t = trackOf(uid); if (!t) return
        replace(uid, { midi: list.length ? list : null, midiSrc: t.midiSrc || "Piano roll" }); update(uid); studio.markDirty()
    }
    function clearRoll() { var t = active("inst"); if (t) { replace(t.uid, { roll: {} }); update(t.uid) } }
    function setOct(d) {
        oct = Math.max(1, Math.min(7, oct + d))
        var t = active("inst")
        if (t && !midiLocked(t) && (t.cfg.oct || 4) !== oct) setCfg("inst", "oct", oct)   // transpone lo que suena
    }
    function toggleSus() { sus = !sus; rerenderAll("inst") }

    // ---------------- Batería ----------------
    function toggleStep(lane, s) {
        var t = active("drum"); if (!t || midiLocked(t)) return
        var p = Object.assign({}, t.pat), k = lane + "-" + s
        if (p[k]) delete p[k]; else { p[k] = 1; previewDrum(t.cfg, lane) }
        replace(t.uid, { pat: p }); update(t.uid)
    }
    // Step Sequencer: un paso encendido es 1 (fuerza 100, siempre, una vez) o [fuerza, probabilidad, repeticiones]
    readonly property var stepCycles: [[100, 127, 60], [100, 75, 50, 25], [1, 2, 3, 4]]
    function stepVal(t, lane, s) {
        var v = t && t.pat ? t.pat[lane + "-" + s] : 0
        if (!v) return null
        return v.length === 3 ? [v[0], v[1], v[2]] : [100, 100, 1]
    }
    function cycleStep(lane, s, field) {
        var t = active("drum"); if (!t || midiLocked(t)) return
        var v = stepVal(t, lane, s)
        if (!v) { toggleStep(lane, s); return }
        var cyc = stepCycles[field], i = cyc.indexOf(v[field])
        v[field] = cyc[(i + 1) % cyc.length]
        var p = Object.assign({}, t.pat)
        p[lane + "-" + s] = v[0] === 100 && v[1] === 100 && v[2] === 1 ? 1 : v
        replace(t.uid, { pat: p }); update(t.uid)
    }
    function clearPat() { var t = active("drum"); if (t) { replace(t.uid, { pat: {} }); update(t.uid) } }
    function basicPat() { var t = active("drum"); if (t) { replace(t.uid, { pat: basic() }); update(t.uid) } }

    // ---------------- Pistas con IA: ACE-Step local (ai_music.py) ----------------
    function aiRefresh() {
        if (!studio) return
        var r = studio.call("aiStatus")
        if (r.ok) { ai = r; generating = r.generating; downloading = r.downloading }
        else ai = { ok: false, error: r.error, engineOk: false, installed: "", packs: [], generations: [], styles: [], keys: [] }
    }
    function setHardwareProfile(name) {
        var r = studio.call("hardwareSetProfile", name)
        if (!r.ok) { studio.toast(r.error); return }
        aiRefresh()
        studio.toast("Perfil del equipo: " + r.profile.name)
    }
    // ---------------- Tomas y carpetas (F4, FLUJO_PROFESIONAL §3) ----------------
    // Lo que hace la IA sobre un clip entra en el flujo: «Rehacer» y «Alinear» dejan una toma nueva en la
    // misma pista (la anterior sigue ahí y se elige en la cabecera de la pista); «Versión» y «Separar»
    // dejan pistas en la carpeta de la original. Cada toma es un archivo con sus clips.
    // extra = { now: archivo nuevo, takes, take } para que Ctrl+Z y Ctrl+Y devuelvan también las tomas
    signal sourceReplaced(string uid, string previous, var clips, var extra)
    function takeState(t) { return { takes: t && t.takes ? t.takes : [], take: t && t.take ? t.take : 0 } }
    // Las variantes arrastradas del laboratorio usan las mismas tomas que Rehacer y Alinear.
    function useSourceTake(uid, path, label) {
        var t = trackOf(uid)
        if (!t || t.frozen) { studio.toast("Descongela la pista antes de cambiar su toma"); return false }
        var before = t.aclips || []
        var r = studio.call("trackSetSource", t.id, path)
        if (!r.ok) { studio.toast(r.error); return false }
        replace(uid, { aclips: r.clips, peaks: r.track.peaks || [], len: r.track.length_seconds || t.len })
        var st = addTake(uid, r.previous, before, label, path, r.clips)
        sourceReplaced(uid, r.previous, before, { now: path, takes: st.takes, take: st.take })
        studio.markDirty()
        studio.toast(t.name + ": " + label + " (toma nueva; Ctrl+Z para deshacer)")
        return true
    }
    // Añade la toma que acaba de entrar (la pista ya suena con ella); devuelve el estado de antes
    function addTake(uid, prevSource, prevClips, name, path, clips) {
        var t = trackOf(uid)
        if (!t) return null
        var before = takeState(t), tk = (t.takes || []).slice()
        if (!tk.length) tk.push({ name: "Toma 1", source: prevSource, clips: prevClips, ai: false })
        else tk[t.take || 0] = Object.assign({}, tk[t.take || 0], { clips: prevClips })
        tk.push({ name: name, source: path, clips: clips, ai: true })
        replace(uid, { takes: tk, take: tk.length - 1 })
        return before
    }
    function takeName(t, what) {
        var n = 1
        ;(t && t.takes || []).forEach(function (k) { if (k.name.indexOf(what) === 0) n++ })
        return what + " " + n
    }
    // Elegir otra toma: la pista suena con su archivo y sus clips (los de la toma que deja se guardan)
    // G5: consolidar los clips en un audio (lo de antes queda como toma) y congelar la pista
    function consolidate(uid) {
        var t = trackOf(uid)
        if (!t) return false
        var r = studio.call("trackConsolidate", t.id)
        if (!r.ok) { studio.toast(r.error); return false }
        var tk = (t.takes || []).slice(), prev = r.previous
        if (!tk.length) tk.push({ name: "Antes de consolidar", source: prev.source, clips: prev.clips, ai: false })
        else tk[t.take || 0] = Object.assign({}, tk[t.take || 0], { clips: prev.clips })
        tk.push({ name: "Consolidada", source: r.source, clips: r.clips, ai: false })
        replace(uid, { takes: tk, take: tk.length - 1, aclips: r.clips, peaks: r.peaks || t.peaks, len: r.length, start: r.start })
        studio.markDirty()
        studio.toast(t.name + ": " + prev.clips.length + " clips en un solo audio (lo de antes queda en sus tomas)")
        return true
    }
    function freeze(uid, on) {
        var t = trackOf(uid)
        if (!t) return false
        if (on && !recording && armedUid === uid) {     // una pista de voz se arma sola: se suelta para congelarla
            studio.call("recArm", -1, "", false); armedUid = ""; extraUids = []
        } else if (on && extraUids.indexOf(uid) >= 0) armExtra(uid, false)
        var r = studio.call("trackFreeze", t.id, !!on)
        if (!r.ok) { studio.toast(r.error); return false }
        replace(uid, { frozen: r.frozen })
        studio.markDirty()
        studio.toast(r.frozen ? t.name + " congelada: suena su audio con los efectos aplicados (no gastan CPU). Para editarla, descongélala"
                              : t.name + " descongelada: el instrumento y los efectos vuelven a procesarse en vivo")
        return true
    }
    function useTake(uid, i) {
        var t = trackOf(uid)
        if (!t || !t.takes || i < 0 || i >= t.takes.length || i === (t.take || 0)) return false
        if (t.lab && t.takes[i].vid && studio.lab) { studio.lab.choose(t.lab, t.takes[i].vid); return true }   // F5: variante del laboratorio
        var tk = t.takes.slice()
        tk[t.take || 0] = Object.assign({}, tk[t.take || 0], { clips: t.aclips || [] })
        var r = studio.call("clipEdit", t.id, JSON.stringify({ op: "set", source: tk[i].source, clips: tk[i].clips }))
        if (!r.ok) { studio.toast(r.error); return false }
        replace(uid, { takes: tk, take: i, aclips: r.clips, peaks: r.peaks || t.peaks })
        studio.markDirty()
        studio.toast(t.name + ": suena «" + tk[i].name + "»")
        return true
    }
    // Mete una pista en la carpeta de otra: justo debajo de ella y de las que ya tiene
    function intoFolder(parentUid, childUid) {
        var a = studio.tracks.slice(), ci = -1
        for (var i = 0; i < a.length; i++) if (a[i].uid === childUid) ci = i
        if (ci < 0 || parentUid === childUid) return
        var c = Object.assign({}, a[ci], { folder: parentUid })
        a.splice(ci, 1)
        var pi = -1
        for (var j = 0; j < a.length; j++) if (a[j].uid === parentUid) pi = j
        if (pi < 0) return
        var at = pi + 1
        while (at < a.length && a[at].folder === parentUid) at++
        a.splice(at, 0, c)
        studio.tracks = a
        studio.selected = at
    }
    function folderKids(uid) { return studio.tracks.filter(function (t) { return t.folder === uid }) }
    function toggleFold(uid) { var t = trackOf(uid); if (t) replace(uid, { fold: !t.fold }) }

    // ---------------- Rehacer con IA una zona de una pista de audio (ACE-Step «repaint») ----------------
    // La zona es el clip elegido (se acota con «Dividir»). El resultado es el archivo entero, igual fuera
    // de la zona: entra como toma nueva de la pista con los mismos clips; Ctrl+Z la quita.
    property string repaintUid: ""
    function repaintClip(uid, clip, prompt) {
        var t = trackOf(uid)
        if (!t || !clip) { studio.toast("Elige un clip de una pista de audio"); return false }
        if (generating) { studio.toast("Ya hay un trabajo de IA en marcha"); return false }
        var r = studio.call("aiRepaint", t.id, JSON.stringify({ start: clip.offset, end: clip.offset + clip.length,
                                                                prompt: prompt || "", bpm: studio.bpm, seed: -1 }))
        if (!r.ok) { studio.toast(r.error); return false }
        repaintUid = uid
        generating = true; aiProgress = 0.01; aiMsg = "Rehaciendo " + clip.length.toFixed(1) + " s de " + t.name
        studio.toast(aiMsg + " con la IA (en tu equipo)")
        return true
    }
    function applyRepaint(ev) {
        var uid = repaintUid; repaintUid = ""
        var t = trackOf(uid)
        if (!t || t.id !== ev.repaint.trackId) { studio.toast("La pista ya no está; el audio rehecho queda en " + ev.path); return }
        var before = t.aclips || []
        var r = studio.call("trackSetSource", t.id, ev.path)
        if (!r.ok) { studio.toast(r.error); return }
        replace(uid, { aclips: r.clips, peaks: r.track.peaks || [], len: r.track.length_seconds || t.len })
        var name = takeName(t, "Rehecha (IA)")
        var st = addTake(uid, r.previous, before, name, ev.path, r.clips)
        sourceReplaced(uid, r.previous, before, { now: ev.path, takes: st.takes, take: st.take })
        studio.markDirty()
        aiMsg = ev.message
        studio.toast("Zona " + ev.repaint.start.toFixed(1) + "–" + ev.repaint.end.toFixed(1) + " s rehecha: toma «" + name + "» en " + t.name
                     + " · la anterior sigue en sus tomas · Ctrl+Z la quita")
    }
    // ---------------- Vocal Align (AF-67): una toma se ajusta en el tiempo a una voz guía ----------------
    // El motor C++ escribe en otro hilo un archivo con la toma movida (sin cambiar el tono); al volver,
    // la pista lo usa con los mismos clips y «Deshacer» vuelve a la toma original.
    property string alignUid: ""
    property var alignOpts: ({ guide: "", strength: 100, maxShiftMs: 150 })
    property string alignMsg: ""
    function alignTrack(uid, guideUid) {
        var t = trackOf(uid), g = trackOf(guideUid)
        if (!t) { studio.toast("Elige un clip de la toma que quieres alinear"); return false }
        if (!g || g.uid === uid) { studio.toast("Elige en «Alinear con» la pista guía (otra pista de audio)"); return false }
        if (alignUid) { studio.toast("Ya se está alineando una pista"); return false }
        var r = studio.call("vocalAlign", t.id, g.id, JSON.stringify({ strength: alignOpts.strength, maxShiftMs: alignOpts.maxShiftMs }))
        if (!r.ok) { studio.toast(r.error); return false }
        alignUid = uid
        alignMsg = "Alineando " + t.name + " con " + g.name + "…"
        studio.toast(alignMsg)
        return true
    }
    function applyAlign(ev) {
        var uid = alignUid; alignUid = ""
        if (!ev.ok) { alignMsg = ev.error; studio.toast(ev.error); return }
        var t = trackOf(uid)
        if (!t || t.id !== ev.trackId) { studio.toast("La pista ya no está; el audio alineado queda en " + ev.path); return }
        var before = t.aclips || []
        replace(uid, { aclips: ev.clips, peaks: ev.track.peaks || [], len: ev.track.length_seconds || t.len })
        var st = addTake(uid, ev.previous, before, takeName(t, "Alineada"), ev.path, ev.clips)
        sourceReplaced(uid, ev.previous, before, { now: ev.path, takes: st.takes, take: st.take })
        studio.markDirty()
        alignMsg = t.name + " alineada: se movió " + ev.meanShiftMs + " ms de media (máx. " + ev.maxShiftMs + " ms)"
        studio.toast(alignMsg + " · toma nueva; la original sigue en sus tomas · Ctrl+Z la quita")
    }
    // ---------------- Pitch Editor (AF-64): las notas de una voz, movidas una a una ----------------
    // «Analizar» da las notas y el tono (motor C++, otro hilo); los cambios (semitonos, cents,
    // enderezar) se guardan aquí y «Aplicar» escribe una copia desde la toma analizada que la pista
    // usa con los mismos clips. Ctrl+Z vuelve al audio anterior.
    property var pitch: ({ trackId: -1, source: "", fileStart: 0, seconds: 0, hop: 0.01, curve: [], notes: [] })
    property string pitchBusy: ""             // "analyze" | "apply" | ""
    property string pitchMsg: ""
    function uidOfId(id) { for (var i = 0; i < studio.tracks.length; i++) if (studio.tracks[i].id === id) return studio.tracks[i].uid; return "" }
    function nameOfId(id) { var t = trackOf(uidOfId(id)); return t ? t.name : "" }
    function pitchAnalyze(trackId) {
        if (pitchBusy) { studio.toast("El editor de tono ya está trabajando"); return false }
        var r = studio.call("pitchAnalyze", trackId)
        if (!r.ok) { studio.toast(r.error); return false }
        pitchBusy = "analyze"
        pitchMsg = "Analizando las notas de " + nameOfId(trackId) + "…"
        return true
    }
    function pitchSetNotes(notes) { pitch = Object.assign({}, pitch, { notes: notes }) }
    function pitchApply() {
        if (pitchBusy) { studio.toast("El editor de tono ya está trabajando"); return false }
        if (!pitch.source) { studio.toast("Primero «Analizar notas»"); return false }
        var r = studio.call("pitchApply", pitch.trackId, JSON.stringify({ source: pitch.source, notes: pitch.notes }))
        if (!r.ok) { studio.toast(r.error); return false }
        pitchBusy = "apply"
        pitchMsg = r.edited ? "Aplicando " + r.edited + (r.edited === 1 ? " nota editada" : " notas editadas") + " en " + nameOfId(pitch.trackId) + "…"
                            : "Volviendo a la toma analizada…"
        return true
    }
    function applyPitch(ev) {
        pitchBusy = ""
        if (!ev.ok) { pitchMsg = ev.error; studio.toast(ev.error); return }
        if (ev.type === "pitchNotes") {
            pitch = { trackId: ev.trackId, source: ev.source, fileStart: ev.fileStart, seconds: ev.seconds,
                      hop: ev.hop, curve: ev.curve, notes: ev.notes }
            pitchMsg = ev.notes.length + " notas en " + nameOfId(ev.trackId)
            studio.toast(pitchMsg + ": elige una y muévela")
            return
        }
        var uid = uidOfId(ev.trackId), t = trackOf(uid)
        if (!t) { studio.toast("La pista ya no está; el audio editado queda en " + ev.path); return }
        var before = t.aclips || []
        replace(uid, { aclips: ev.clips, peaks: ev.track.peaks || [], len: ev.track.length_seconds || t.len })
        if (ev.previous !== ev.path) sourceReplaced(uid, ev.previous, before, { now: ev.path })
        studio.markDirty()
        pitchMsg = ev.edited ? t.name + ": " + ev.edited + (ev.edited === 1 ? " nota editada" : " notas editadas")
                             : t.name + ": de vuelta a la toma analizada"
        studio.toast(pitchMsg + " · Ctrl+Z vuelve al audio anterior")
    }
    // ---------------- Otra versión con IA de un clip (C13, ACE-Step «cover») ----------------
    // El trozo del clip elegido se vuelve a tocar: «Parecida» guarda melodía y timbre, «Libre» solo la
    // forma. El resultado va a una pista en la carpeta de la original, en el mismo sitio del clip; el
    // original no se toca.
    property string coverUid: ""
    property var coverOpts: ({ mode: "Parecida", likeness: 0.5, style: "Libre" })
    function coverClip(uid, clip) {
        var t = trackOf(uid)
        if (!t || !clip) { studio.toast("Elige un clip de una pista de audio"); return false }
        if (generating) { studio.toast("Ya hay un trabajo de IA en marcha"); return false }
        var o = coverOpts
        var r = studio.call("aiCover", t.id, JSON.stringify({ start: clip.offset, end: clip.offset + clip.length, at: clip.start,
                                                              mode: o.mode, likeness: o.likeness, style: o.style,
                                                              bpm: studio.bpm, seed: -1 }))
        if (!r.ok) { studio.toast(r.error); return false }
        coverUid = uid
        generating = true; aiProgress = 0.01; aiMsg = "Haciendo una versión " + o.mode.toLowerCase() + " de " + clip.length.toFixed(1) + " s de " + t.name
        studio.toast(aiMsg + " con la IA (en tu equipo)")
        return true
    }
    function applyCover(ev) {
        var parent = coverUid
        coverUid = ""
        if (!addGenerated(ev.path, ev.title)) return
        var nt = studio.tracks[studio.tracks.length - 1]
        if (trackOf(parent)) intoFolder(parent, nt.uid)
        nt = trackOf(nt.uid)
        var cl = studio.clipsOf(nt.id)
        if (cl.length && ev.cover.at > 0) {
            var ce = studio.call("clipEdit", nt.id, JSON.stringify({ op: "range", clip: cl[0].id, start: ev.cover.at,
                                                                     length: cl[0].length, offset: cl[0].offset }))
            if (ce.ok) replace(nt.uid, { aclips: ce.clips }); else studio.toast(ce.error)
        }
        aiMsg = ev.message
        studio.toast(ev.message + ": en la pista «" + nt.name + "», en la carpeta de la original")
    }
    // F5: lo generado recuerda cómo se hizo (gen) y «Regenerar» pone otra versión como toma de su pista
    property string genUid: ""          // pista que recibe la próxima generación como toma ("" = pista nueva)
    property string genKind: "song"     // song | part
    property var songCfg: ({})          // con qué ajustes se pidió la canción que se está generando
    // Estilo de la canción: el que oyó la mezcla automática, si está segura
    function songStyle() { var g = studio.mixer.genre; return g && g.sure && g.style ? g.style : "Libre" }
    function regenerate(uid) {
        var t = trackOf(uid)
        if (!t || !t.gen) { studio.toast("Esa pista no salió de «Generar con IA»"); return false }
        if (generating) { studio.toast("Ya hay un trabajo de IA en marcha"); return false }
        draftIa = Object.assign({}, draftIa, t.gen.cfg || {})
        genUid = uid
        if (t.gen.kind === "part") generatePart(-1, t.gen.cfg); else generate()
        if (!generating) { genUid = ""; return false }
        studio.toast("Regenerando " + t.name + ": entrará como toma nueva")
        return true
    }
    function applyGenerated(ev) {
        var kind = genKind, cfg = Object.assign({}, kind === "part" && genCfg ? genCfg : songCfg), t = trackOf(genUid)
        var fit = ev.meta && ev.meta.fit ? ev.meta.fit : null
        if (ev.meta && ev.meta.range) cfg.range = ev.meta.range
        genUid = ""
        aiMsg = ev.message
        if (!t) {
            if (!addGenerated(ev.path, ev.title, kind === "part" ? (cfg.label || cfg.part.replace(" / teclados", "")) + (cfg.spanName ? " · " + cfg.spanName : "") : "")) return
            var nt = studio.tracks[studio.tracks.length - 1]
            replace(nt.uid, { gen: { kind: kind, cfg: cfg, fit: fit } })
            if (kind === "part") {
                replace(nt.uid, { color: layerKind(cfg.part)[2] })
                nt = trackOf(nt.uid)
                var pc = partClip(ev, nt.len), pe = studio.call("clipEdit", nt.id, JSON.stringify({ op: "set", clips: treatClips(pc, cfg.treat) }))
                if (pe.ok) replace(nt.uid, { aclips: pe.clips }); else studio.toast(pe.error)
                if (fit && fit.gain) studio.setTrackMixUid(nt.uid, MD.dbToFader(fit.gain), 50)
                applyMotion(nt.uid, cfg.motion, pc.start, pc.start + pc.length)
                if (cfg.treat === "filtrado") applyMuffle(nt.uid)
                if (cfg.part === "Coros") studio.mixer.setTrackRole(nt.id, "B")   // acompañan: no son la voz principal
            }
            studio.toast("Pista nueva: " + nt.name)
            if (kind === "song" && producer && producer.step === "compose") producerMeasure(nt.uid, ev)
            return
        }
        var before = t.aclips || []
        var r = studio.call("trackSetSource", t.id, ev.path)
        if (!r.ok) { studio.toast(r.error); return }
        var at = before.length ? before[0].start : 0, len = r.track.length_seconds || t.len
        var ce = studio.call("clipEdit", t.id, JSON.stringify({ op: "set", clips: kind === "part" && ev.meta ? treatClips(partClip(ev, len), cfg.treat) : [{ start: at, length: len, offset: 0 }] }))
        var clips = ce.ok ? ce.clips : r.clips
        replace(t.uid, { aclips: clips, peaks: ce.peaks || r.track.peaks || [], len: len, gen: { kind: kind, cfg: cfg, fit: fit } })
        var name = takeName(t, "Generada")
        var st = addTake(t.uid, r.previous, before, name, ev.path, clips)
        sourceReplaced(t.uid, r.previous, before, { now: ev.path, takes: st.takes, take: st.take })
        studio.markDirty()
        studio.toast("Toma «" + name + "» en " + t.name + " · Ctrl+Z la quita")
    }
    function generate(over) {
        if (generating) return
        genKind = "song"
        var c = Object.assign({}, draftIa, over || {})
        songCfg = c
        var r = studio.call("aiGenerate", JSON.stringify({
            prompt: c.prompt, style: c.style, duration: c.dur, key: c.key, instrumental: c.inst, lyrics: c.lyrics,
            creativity: c.cre, bpm: c.bpm || (c.bpmSync ? studio.bpm : 0), seed: c.seed === undefined ? -1 : c.seed }))
        if (!r.ok) { studio.toast(r.error); aiMsg = r.error; return }
        generating = true; aiProgress = 0.01; aiMsg = "Preparando…"
    }
    // Parte nueva (guitarra, piano…) acorde al proyecto: tempo del proyecto y la tonalidad confirmada
    // en el Afinador / Mezcla automática si la hay; ACE-Step escucha lo que ya suena (aiPart en bridge.py)
    property var genCfg: null           // con qué ajustes se pidió lo que se está generando
    function generatePart(seed, cfg) {
        if (generating) return
        genKind = "part"
        var ex = trackOf(genUid)
        var c = cfg || draftIa, conf = studio.mixer ? studio.mixer.tune.confirmed : null
        if (!conf && studio.songKey.key) conf = studio.songKey           // la tonalidad del proyecto (cabecera)
        var key = conf ? conf.key + (conf.scale.indexOf("Menor") === 0 ? " minor" : " major") : (c.key || "Auto")
        var r = studio.call("aiPart", JSON.stringify({ part: c.part || "Guitarra", style: c.style, prompt: c.partPrompt || "", lyrics: c.partLyrics || "",
                                                         bpm: studio.bpm, key: key, seed: seed === undefined ? -1 : seed, range: c.range || null,
                                                         exclude: ex && !ex.mute ? ex.id : 0 }))
        if (!r.ok) { studio.toast(r.error); aiMsg = r.error; return }
        genCfg = Object.assign({}, c)
        generating = true; aiProgress = 0.01
        aiMsg = "Escuchando " + Math.round(r.seconds) + " s del proyecto…"
    }
    // ---------------- H2: capas con IA (instrumentos en audio encima de la canción) ----------------
    // Cada capa es una parte (aiPart) con su tramo y su movimiento; se hacen una tras otra y cada una escucha
    // las anteriores. Entran como pistas normales, con el color y el icono de su familia.
    readonly property var layerKinds: [
        ["Guitarra", "guitarra", "mezcla"], ["Piano / teclados", "piano", "piano"], ["Bajo", "bajo", "inst"], ["Cuerdas", "cuerdas", "fx"],
        ["Sintetizador", "sinte", "afina"], ["Metales", "metales", "pistas"], ["Maderas", "maderas", "antes"], ["Percusión", "perc", "drums"],
        ["Batería", "drum", "drums"], ["Coros", "coros", "master"], ["Voz cantada", "voz", "cinta"]]
    readonly property var motions: [
        ["fijo", "Fijo", "Sin movimiento"], ["crece", "Crece", "Sube de volumen hasta el final del tramo"],
        ["respira", "Respira", "Sube y baja una vez por compás"], ["paneo", "Paneo", "Se pasea de izquierda a derecha cada cuatro compases"],
        ["abre", "Abre", "El filtro se abre: de apagado a brillante"]]
    property var draftLayer: ({ part: "Guitarra", motion: "fijo", span: "todo", prompt: "", lyrics: "", style: "Libre" })
    property var layerQueue: []          // por hacer
    property var layerNow: null          // la que se está haciendo
    property var layerLog: []            // hechas o falladas en esta tanda: {part, span, state, text}
    readonly property bool layersBusy: !!layerNow || layerQueue.length > 0
    function setLayer(k, v) { var d = Object.assign({}, draftLayer); d[k] = v; if (k === "span") d.range = null; draftLayer = d }
    // Cada pista separada, con el color de su familia (como las capas)
    function stemColor(label) {
        return layerKind(({ "Bombo": "Batería", "Caja / Clap": "Batería", "Platos": "Batería", "Piano": "Piano / teclados", "Voz": "Voz cantada",
                            "Otros": "Sintetizador" })[label] || label)[2]
    }
    function layerKind(part) { for (var i = 0; i < layerKinds.length; i++) if (layerKinds[i][0] === part) return layerKinds[i]; return [part, "capas", "ia"] }
    // Los tramos que se pueden pedir: toda la canción, el bucle y cada sección → [id, nombre, icono, [inicio, fin] o null]
    function layerSpans() {
        var out = [["todo", "Todo", "todo", null]], L = studio.loop
        if (studio.loopSet) out.push(["bucle", "Bucle", "bucle", [L.start, L.end]])
        studio.markers.forEach(function (m, i) { out.push(["s" + i, m.label, "seccion", [m.start, m.end]]) })
        return out
    }
    function layerCfg(d) {
        var sp = layerSpans().filter(function (x) { return x[0] === d.span })[0]
        return { part: d.part, partPrompt: d.prompt || "", partLyrics: d.lyrics || "", style: d.style || "Libre", key: draftIa.key,
                 motion: d.motion || "fijo", label: d.label || "", treat: d.treat || "", range: d.range || (sp ? sp[3] : null), spanName: d.spanName || (sp && sp[3] ? sp[1] : ""),
                 seed: d.seed === undefined ? -1 : d.seed }
    }
    function addLayers(list) {
        if (!list.length) return false
        if (!layersBusy) layerLog = []
        layerQueue = layerQueue.concat(list.map(layerCfg))
        if (!generating) nextLayer()
        return true
    }
    function nextLayer() {
        if (layerNow || generating) return
        if (!layerQueue.length) return
        var q = layerQueue.slice(), c = q.shift()
        layerQueue = q; layerNow = c
        generatePart(c.seed === undefined ? -1 : c.seed, c)
        if (!generating) layerEnd("bad", aiMsg)
    }
    function layerEnd(state, text) {
        if (!layerNow) return
        var l = layerLog.slice(); l.push({ part: layerNow.part, label: layerNow.label, span: layerNow.spanName, state: state, text: text }); layerLog = l
        layerNow = null
        if (state === "stop") layerQueue = []
        Qt.callLater(nextLayer)
        if (producer && producer.step === "layers" && !layerQueue.length) producerStep(state === "stop" ? "stop" : "done")
    }
    function regenLayer() {              // la página «Capas» abierta desde una pista: otra versión con lo que diga ahora
        var uid = genUid, t = trackOf(uid)
        if (!t || generating) return false
        replace(uid, { gen: Object.assign({}, t.gen, { cfg: layerCfg(draftLayer) }) })
        return regenerate(uid)
    }
    // Plan creativo: qué capa y qué movimiento pide cada sección (reglas fijas; la IA toca, no decide el plan)
    function layerPlan() {
        var by = { "intro": [["Sintetizador", "abre"]], "estrofa": [["Guitarra", "paneo"]], "verso": [["Guitarra", "paneo"]],
                   "pre": [["Cuerdas", "crece"]], "estribillo": [["Cuerdas", "crece"], ["Percusión", "paneo"]], "coro": [["Cuerdas", "crece"], ["Percusión", "paneo"]],
                   "puente": [["Maderas", "respira"]], "solo": [["Guitarra", "fijo"]], "drop": [["Sintetizador", "respira"], ["Percusión", "paneo"]],
                   "final": [["Piano / teclados", "respira"]], "outro": [["Piano / teclados", "respira"]] }
        var cyc = [["Guitarra", "paneo"], ["Cuerdas", "crece"], ["Sintetizador", "abre"], ["Percusión", "paneo"]], out = [], n = 0
        studio.markers.forEach(function (m, i) {
            var k = Object.keys(by).filter(function (x) { return m.label.toLowerCase().indexOf(x) === 0 })[0]
            ;(k ? by[k] : [cyc[n++ % cyc.length]]).forEach(function (x) { out.push({ part: x[0], motion: x[1], span: "s" + i }) })
        })
        if (!out.length) out = [["Guitarra", "paneo"], ["Cuerdas", "crece"], ["Percusión", "paneo"]].map(function (x) { return { part: x[0], motion: x[1], span: "todo" } })
        return out.map(function (x) { return Object.assign(x, { style: draftLayer.style, prompt: "", lyrics: "" }) })
    }
    // La parte se coloca donde empieza su tramo, corregida lo que se midió, recortada a él y con fundidos cortos
    function partClip(ev, len) {
        var m = ev.meta || {}, rg = m.range || null, fit = m.fit || {}
        var at = (rg ? rg[0] : 0) + (fit.shift || 0), off = at < 0 ? -at : 0
        var ln = Math.min(len - off, rg ? rg[1] - rg[0] : len)
        return { start: Math.max(0, at), length: ln, offset: off, fade_in: rg && rg[0] > 0 ? 0.02 : 0, fade_out: rg ? Math.min(0.08, ln / 4) : 0 }
    }
    // Movimiento de la capa: automatización normal (se ve y se edita en sus carriles) sobre un Gain o un EQ suyos,
    // así el fader y el paneo quedan libres para la mezcla
    function applyMotion(uid, motion, a, b) {
        var t = trackOf(uid)
        if (!t || t.id < 0 || !motion || motion === "fijo" || b - a < 1) return false
        var bar = 240 / studio.bpm, pts = [], param = "output", key = "gain"
        if (motion === "crece") pts = [[a, -12], [a + (b - a) * 0.7, -2], [b, 0]]
        else if (motion === "respira") for (var i = 0; a + i * bar / 2 <= b + 0.01; i++) pts.push([a + i * bar / 2, i % 2 ? 0 : -8])
        else if (motion === "paneo") { param = "pan"; for (var j = 0; a + j * bar * 2 <= b + 0.01; j++) pts.push([a + j * bar * 2, j % 2 ? 55 : -55]) }
        else if (motion === "abre") { key = "eq"; param = "lpf"; pts = [[a, 1000], [a + (b - a) * 0.5, 3000], [b, 20000]] }
        if (pts.length < 2) pts.push([b, pts[0][1]])
        var f = studio.call("fxAdd", t.id, key, -1)
        if (!f.ok) { studio.toast(f.error); return false }
        var r = studio.call("fxSetAutomation", f.effect.id, param, JSON.stringify(pts))
        if (!r.ok) { studio.toast(r.error); return false }
        studio.autoRev++
        return true
    }
    // ---------------- PRO-01: productor. Un pedido → instrumental → medirla → pistas → arreglo → melodías por sección ----------------
    property var recipe: null            // lo entendido del pedido (producerPlan): {base, layers, style, bpm, key, asked…}
    property var producer: null          // {step, parent, sections, stems}; step: compose|measure|split|arrange|layers|done|bad|stop
    readonly property bool producing: !!producer && ["compose", "measure", "split", "arrange", "layers"].indexOf(producer.step) >= 0
    readonly property var producerSteps: [["compose", "cancion", "Componer"], ["measure", "metro", "Medir tempo, tono y secciones"], ["split", "capas", "Dividir en pistas"],
                                          ["arrange", "plan", "Arreglar: quién calla en cada sección"], ["layers", "notas", "Melodías por sección"]]
    readonly property var treats: [["", "Entero", "Suena tal cual", "fijo"], ["cortes", "Cortado", "Sample troceado en corcheas y reordenado", "piezas"],
                                   ["filtrado", "Filtrado", "Sin graves ni brillo, como de vinilo", "abre"], ["grave", "Octava −", "Una octava más grave", "bajo"]]
    readonly property var sectionNames: ["Intro", "Estrofa", "Pre", "Estribillo", "Puente", "Drop", "Final"]
    function readRecipe() {
        var r = studio.call("producerPlan", draftIa.prompt || "", draftIa.style || "")
        recipe = r.ok ? r : null
    }
    function readRecipeOnce() { if (!recipe) readRecipe() }
    function editRecipe(i, ch) {         // ch null = quitarla
        if (!recipe) return
        var l = recipe.layers.slice()
        if (ch === null) l.splice(i, 1); else l[i] = Object.assign({}, l[i], ch)
        recipe = Object.assign({}, recipe, { layers: l })
    }
    function instrumentLayer(label) { var r = studio.call("producerPlan", label + " en el coro", ""); return r.ok && r.layers.length ? r.layers[0] : null }
    function addRecipe(label) {
        var k = recipe && recipe.layers.length < 8 ? instrumentLayer(label) : null
        if (k) recipe = Object.assign({}, recipe, { layers: recipe.layers.concat([k]) })
    }
    function producerStep(step, text) {
        if (!producer) return
        producer = Object.assign({}, producer, { step: step, failed: step === "bad" || step === "stop" ? producer.step : "", text: text || "" })
        if (step === "bad") studio.toast(text)
        if (step === "done") {
            var ok = layerLog.filter(function (x) { return x.state === "ok" || x.state === "warn" }).length, bad = layerLog.filter(function (x) { return x.state !== "ok" }).length
            aiMsg = "Instrumental lista: " + producer.stems.length + " pistas y " + ok + " melodías" + (bad ? " · " + bad + " por revisar" : "")
            studio.toast(aiMsg)
        }
    }
    function producerStop() { layerQueue = []; if (splitting) studio.call("stemsCancel"); producerStep("stop", "Cancelado") }
    function projectHasSound() { return studio.tracks.some(function (t) { return t.id >= 0 && (isSynth(t) ? (t.midi || []).length || Object.keys(t.roll || {}).length || Object.keys(t.pat || {}).length : (t.aclips || []).length) }) }
    function produce(seed) {
        if (generating || producing || splitting) { studio.toast("Ya hay un trabajo de IA en marcha"); return false }
        readRecipeOnce()
        var p = recipe
        if (!p) return false
        var empty = !projectHasSound(), word = function (k, s) { return k + (s.indexOf("Menor") === 0 ? " minor" : " major") }
        if (empty && p.bpm) studio.applyTempo(p.bpm)
        var key = p.key ? word(p.key, p.scale) : !empty && studio.songKey.key ? word(studio.songKey.key, studio.songKey.scale) : draftIa.key
        layerLog = []
        producer = { step: "compose", parent: "", sections: [], stems: [], empty: empty, text: "", recipe: p }
        generate({ prompt: p.prompt, style: p.style || songStyle(), inst: true, lyrics: "", key: key, bpm: !empty ? studio.bpm : p.bpm || (draftIa.bpmSync ? studio.bpm : 0),
                   dur: p.seconds || draftIa.dur, seed: seed === undefined ? -1 : seed })
        if (!generating) { producerStep("bad", aiMsg); return false }
        return true
    }
    function producerMeasure(uid, ev) {
        var m = ev.meta && ev.meta.composed ? ev.meta.composed : {}
        producer = Object.assign({}, producer, { step: "measure", parent: uid })
        var r = studio.call("producerPrepare", ev.path, Number(m.bpm) || studio.bpm, m.keyscale || "")
        if (!r.ok) producerStep("bad", r.error)
    }
    function onProducer(ev) {
        if (!producing) return
        if (!ev.ok) { producerStep("bad", ev.error); return }
        if (ev.phase === "prepared") {
            var t = trackOf(producer.parent)
            if (!t) { producerStep("bad", "La pista de la instrumental ya no está"); return }
            var r = studio.call("trackSetSource", t.id, ev.path)
            if (!r.ok) { producerStep("bad", r.error); return }
            if (producer.empty) studio.applyTempo(ev.bpm)
            var ce0 = studio.call("clipEdit", t.id, JSON.stringify({ op: "set", clips: [{ start: 0, length: ev.seconds, offset: 0 }] }))
            replace(t.uid, { aclips: ce0.ok ? ce0.clips : studio.clipsOf(t.id), peaks: r.track.peaks || t.peaks, len: ev.seconds })
            if (producer.empty) {
                if (ev.key) studio.setSongKey(ev.key, ev.scale)
                studio.setSongInfo([], ev.sections, null)
            } else {
                if (!studio.markers.length) studio.setSongInfo(studio.chords, ev.sections, null)
                if (Math.abs(ev.bpm - studio.bpm) > 0.4) studio.toast("La instrumental va a " + ev.bpm + " BPM y el proyecto a " + studio.bpm)
            }
            producer = Object.assign({}, producer, { sections: ev.sections, seconds: ev.seconds, step: "split", path: ev.path })
            if (draftIa.split === false) { producerLayers(); return }
            splitStems(t.id)
            if (!splitting) producerStep("bad", "No se pudo dividir en pistas")
        } else if (ev.phase === "arranged") {
            (ev.silent || []).forEach(function (l) {       // sin sonido: no ocupa pista
                var s = producer.stems.filter(function (x) { return x.label === l })[0]
                if (s) studio.layoutCommand("dropTrack", s.uid, null)
            })
            producer.stems.forEach(function (s) {
                var k = ev.keep[s.label], st = trackOf(s.uid)
                if (!k || !st) return
                var ce = studio.call("clipEdit", s.id, JSON.stringify({ op: "set", clips: k.map(function (x) {
                    return { start: x[0], length: x[1] - x[0], offset: x[0], fade_in: x[0] > 0 ? 0.01 : 0, fade_out: 0.02 } }) }))
                if (ce.ok) replace(s.uid, { aclips: ce.clips }); else studio.toast(ce.error)
            })
            producerLayers()
        }
    }
    function producerArrange(stems) {
        producer = Object.assign({}, producer, { stems: stems, step: "arrange" })
        if (draftIa.arrange === false || !stems.length) { producerLayers(); return }
        var r = studio.call("producerArrange", JSON.stringify({ stems: stems, sections: producer.sections, seconds: producer.seconds }))
        if (!r.ok) producerStep("bad", r.error)
    }
    // Las secciones reales que tocan a lo pedido; si esa sección no existe, la más parecida
    function sectionsFor(name) {
        var m = studio.markers, same = function (n) { return m.filter(function (x) { return x.label.toLowerCase().indexOf(n.toLowerCase()) === 0 }) }
        var alt = ({ "Pre": ["Estrofa"], "Puente": ["Estrofa"], "Drop": ["Estribillo"], "Estribillo": ["Coro", "Drop"], "Estrofa": ["Verso", "Puente"], "Final": ["Outro"] })[name] || []
        var out = same(name)
        for (var i = 0; !out.length && i < alt.length; i++) { out = same(alt[i]); if (out.length > 1) out = [out[out.length - 1]] }
        if (!out.length && m.length) out = [name === "Intro" ? m[0] : name === "Final" ? m[m.length - 1] : m[Math.floor(m.length / 2)]]
        return out.slice(0, 2)
    }
    function recipeLayers(list, style) {
        var out = []
        list.forEach(function (x) {
            var secs = sectionsFor(x.section)
            ;(secs.length ? secs : [null]).forEach(function (s, i) {
                out.push({ part: x.part, label: x.label, prompt: x.prompt, motion: x.motion, treat: x.treat, style: style || "Libre", lyrics: "",
                           span: "todo", range: s ? [s.start, s.end] : null, spanName: s ? s.label + (secs.length > 1 ? " " + (i + 1) : "") : "" })
            })
        })
        return out.slice(0, 8)
    }
    function producerLayers() {
        var l = draftIa.melodies === false ? [] : recipeLayers(producer.recipe.layers, producer.recipe.style)
        producer = Object.assign({}, producer, { step: "layers" })
        if (!l.length) { producerStep("done"); return }
        if (!ai.partsReady) { producerStep("bad", "Faltan las melodías: descarga «Partes» en Capas"); return }
        addLayers(l)
    }
    // Capas › «Pídelo»: cada instrumento nombrado es una capa, en su sección si se dice
    function askLayers(text) {
        var r = studio.call("producerPlan", text, draftLayer.style || "")
        if (!r.ok) { studio.toast(r.error); return false }
        var out = r.asked ? recipeLayers(r.layers, draftLayer.style) : []
        r.base.forEach(function (n) {
            var k = instrumentLayer(n)
            if (k) out.push({ part: k.part, label: k.label, prompt: k.prompt, motion: draftLayer.motion || "fijo", treat: "", style: draftLayer.style, lyrics: "", span: draftLayer.span, range: null })
        })
        if (!out.length) { studio.toast("No reconozco ningún instrumento ahí"); return false }
        return addLayers(out.slice(0, 8))
    }
    function treatClips(c, treat) {
        if (treat === "cortes") { var r = studio.call("producerChops", c.start, c.length, c.offset, studio.bpm); if (r.ok && r.clips.length) return r.clips }
        if (treat === "grave") return [Object.assign({}, c, { semitones: -12, speed: 1 })]
        return [c]
    }
    function applyMuffle(uid) {
        var t = trackOf(uid), f = t ? studio.call("fxAdd", t.id, "eq", -1) : { ok: false }
        if (!f.ok) return false
        studio.call("fxParam", f.effect.id, "hpf", 250); studio.call("fxParam", f.effect.id, "lpf", 3200)
        studio.autoRev++
        return true
    }
    // ---------------- Dividir en pistas: separador Demucs local (stems.py) ----------------
    property bool splitting: false
    property real splitProgress: 0
    property string splitMsg: ""
    function splitStems(trackId) {
        if (splitting) return
        var st = studio.call("stemsStatus")
        if (!st.ok) { studio.toast(st.error); return }
        if (!st.engineOk) { studio.toast("Falta el separador (motores\\demucs junto a AllForOne.exe)"); return }
        if (!st.modelOk) {
            if (!st.downloading) studio.call("stemsDownload")
            studio.toast("Descargando el modelo del separador (55 MB); al terminar vuelve a pulsar «Dividir»")
            return
        }
        var r = studio.call("stemsSplit", trackId, true)
        if (!r.ok) { studio.toast(r.error); return }
        splitting = true; splitProgress = 0.01; splitMsg = "Preparando el audio"
        studio.toast("Dividiendo en pistas con Demucs (≈ 5 s por cada segundo de audio)…")
    }
    function cancelGenerate() { if (producing) producerStop(); studio.call("aiCancel"); aiMsg = generating ? "Cancelando…" : "Cancelado" }
    function download(pack) {
        var r = studio.call("aiDownload", pack)
        if (!r.ok) { studio.toast(r.error); return }
        downloading = true; dlMsg = "Conectando con Hugging Face…"
    }
    function cancelDownload() { studio.call("aiCancelDownload"); dlMsg = "Pausando…" }
    // Carga una generación guardada como pista de audio del motor (Pistas, mezclador y efectos)
    function addGenerated(path, title, name) {
        if (!studio.engineOk) { studio.toast("Motor nativo no disponible"); return false }
        var r = studio.call("addAudioPath", path, name || "IA · " + title)
        if (!r.ok) { studio.toast(r.error); return false }
        studio.addTrack(r.track, true)
        studio.markDirty()
        return true
    }
    // ---------------- Pistas con IA: composición MIDI local (midi_ai.py) ----------------
    function midiRefresh() {
        if (!studio) return
        var r = studio.call("midiStatus")
        if (r.ok) { midiAi = r; composing = r.generating; midiDownloading = r.downloading }
        else midiAi = { ok: false, error: r.error, engineOk: false, model: { done: false, have: 0, size: 0 }, compositions: [] }
    }
    function compose() {
        if (composing) return
        var c = draftMidi
        var r = studio.call("midiGenerate", JSON.stringify({ prompt: c.prompt, length: c.len, creativity: c.cre, bpm: studio.bpm, seed: -1 }))
        if (!r.ok) { studio.toast(r.error); midiMsg = r.error; return }
        composing = true; midiProgress = 0.01; midiMsg = "Preparando…"
    }
    function cancelCompose() { studio.call("midiCancel"); midiMsg = "Cancelando…" }
    function midiDownload() {
        var r = studio.call("midiDownload")
        if (!r.ok) { studio.toast(r.error); return }
        midiDownloading = true; midiDlMsg = "Conectando con Hugging Face…"
    }
    function cancelMidiDownload() { studio.call("midiCancelDownload"); midiDlMsg = "Pausando…" }
    function setMidiCfg(k, v) { var d = Object.assign({}, draftMidi); d[k] = v; draftMidi = d }
    // Cada instrumento de la composición entra como su propia pista de Instrumento o Batería
    function addMidiTracks(tracks, title, src) {
        if (!studio.engineOk) { studio.toast("Motor nativo no disponible"); return 0 }
        var n = 0
        tracks.forEach(function (tr) {
            var t = mk(tr.type, tr.name)
            t.midi = tr.midi; t.midiSrc = src || ""
            t.clips = [[0, 100]]
            if (tr.type === "inst") t.cfg.v = tr.voice
            if (studio.hidden[src_(tr.type)]) studio.setHidden(src_(tr.type), false)
            push(t); n++
        })
        if (n) studio.markDirty()
        return n
    }
    function src_(type) { return src[type] }
    // Patrón MIDI de una familia del Instrumental Lab (C14): estilo, tonalidad, tempo y compases de la
    // sesión; llega por aiMidi con `family` y entra como pista MIDI editable.
    property string patternFamily: ""
    function labPattern(family, ctx) {
        if (!ctx) return false
        if (composing) { studio.toast("Ya se está componiendo"); return false }
        if (!midiAi.engineOk || !midiAi.model || !midiAi.model.done) { studio.toast("Falta el modelo MIDI: descárgalo en Navegador › IA"); return false }
        var r = studio.call("midiGenerate", JSON.stringify({ family: family, prompt: ctx.prompt || "", style: ctx.style, key: ctx.key,
                                                             bpm: ctx.bpm, bars: ctx.bars, beats: ctx.beats, length: 900,
                                                             creativity: 60, seed: -1 }))
        if (!r.ok) { studio.toast(r.error); return false }
        patternFamily = family
        composing = true; midiProgress = 0.01; midiMsg = "Componiendo un patrón de " + family.toLowerCase()
        studio.toast(midiMsg + " con la IA (en tu equipo)")
        return true
    }
    // G7: la IA escribe notas en la pista de instrumento elegida, en la rejilla del Piano roll. El tramo
    // es el bucle (si está puesto) o 4 compases desde el compás del cursor; lo de antes se puede recuperar.
    property string aiFillUid: ""
    property var aiFillRange: null                        // [inicio, fin] en negras del proyecto
    // sonido del sintetizador (índice de insts) → familia que se le pide al modelo
    readonly property var voiceFamily: ["Piano / teclados", "Bajo", "Batería", "Guitarra", "Sintetizador", "Cuerdas",
        "Cuerdas", "Piano / teclados", "Bajo", "Sintetizador", "Sintetizador", "Piano / teclados",
        "Sintetizador", "Sintetizador", "Piano / teclados", "Guitarra"]
    function aiFillSpan() {
        var bps = studio.bpm / 60, L = studio.loop
        if (L.on && studio.loopSet) {
            var a = Math.floor(L.start * bps + 1e-6), b = Math.ceil(L.end * bps - 1e-6)
            if (b - a >= 1) return [a, b]
        }
        var m = studio.meter, bar = Math.floor(studio.posSec * bps / m + 1e-6) * m
        return [bar, bar + 4 * m]
    }
    function aiNotes(uid) {
        var t = trackOf(uid)
        if (!t || t.type !== "inst") { studio.toast("Elige una pista de instrumento"); return false }
        if (t.frozen) { studio.toast("La pista está congelada: descongélala para escribir notas"); return false }
        if (composing) { studio.toast("Ya se está componiendo"); return false }
        midiRefresh()
        if (!midiAi.engineOk || !midiAi.model || !midiAi.model.done) { studio.toast("Falta el modelo MIDI: descárgalo en Navegador › IA"); return false }
        var span = aiFillSpan(), fam = voiceFamily[(t.cfg || {}).v || 0] || "Piano / teclados"
        var k = studio.songKey.key ? studio.songKey.key + (studio.songKey.scale ? " " + studio.songKey.scale : "") : "Auto"
        var r = studio.call("midiGenerate", JSON.stringify({ family: fam, prompt: "", style: "Libre", key: k, bpm: studio.bpm,
                                                             bars: Math.max(1, Math.ceil((span[1] - span[0]) / 4)), beats: 4,
                                                             length: 900, creativity: 60, seed: -1, target: uid }))
        if (!r.ok) { studio.toast(r.error); return false }
        aiFillUid = uid; aiFillRange = span
        composing = true; midiProgress = 0.01; midiMsg = "Escribiendo notas de " + fam.toLowerCase() + " para «" + t.name + "»"
        studio.toast(midiMsg + " con la IA (en tu equipo), compases " + (span[0] / 4 + 1) + "–" + (span[1] / 4))
        return true
    }
    // Las notas de la IA entran en la pista que las pidió (no en pistas nuevas)
    function applyAiFill(ev) {
        var uid = aiFillUid, span = aiFillRange
        aiFillUid = ""; aiFillRange = null
        var t = trackOf(uid)
        if (!t) return
        var tr = (ev.tracks || []).filter(function (x) { return x.type === "inst" })[0]
        if (!tr) { studio.toast("La IA no compuso notas para «" + t.name + "»: prueba otra vez"); return }
        var r = studio.call("midiAiFill", JSON.stringify({ type: t.type, cfg: t.cfg, clips: t.clips, roll: t.roll, midi: t.midi || null }),
                            JSON.stringify(tr.midi), span[0], span[1], qGrid)
        if (!r.ok) { studio.toast(r.error); return }
        replace(uid, { midi: r.midi, midiSrc: "IA", aiPrev: { midi: t.midi || null, midiSrc: t.midiSrc || "" } }); update(uid)
        studio.markDirty()
        studio.toast(r.added + " notas de la IA en «" + t.name + "» (rejilla " + qGrid + "), editables en el Piano roll · «Notas de antes» las quita")
    }
    function aiNotesUndo(uid) {
        var t = trackOf(uid)
        if (!t || !t.aiPrev) return false
        replace(uid, { midi: t.aiPrev.midi, midiSrc: t.aiPrev.midiSrc, aiPrev: null }); update(uid)
        studio.markDirty()
        studio.toast("«" + t.name + "» vuelve a sus notas de antes")
        return true
    }
    // AF-96: patrón por reglas en la escala de la pista (o la del proyecto); cada vez, otra semilla
    property string patKind: "bass"
    property int patDensity: 50
    property int patSeed: 0
    readonly property var patKinds: [["bass", "Bajo"], ["arp", "Arpegio"], ["melody", "Melodía"], ["chords", "Acordes"], ["euclid", "Euclidiano"]]
    function patScale(t) {
        var c = t.cfg || {}, k = studio.songKey
        if (c.nScale > 0) return [c.nScale, c.nRoot || 0]
        if (k.key) return [String(k.scale).indexOf("Menor") === 0 ? 2 : 1, Math.max(0, studio.keyCodes.indexOf(k.key))]
        return [2, 0]
    }
    function makePattern(uid, seed) {
        var t = trackOf(uid)
        if (!t || t.type !== "inst") { studio.toast("Elige una pista de instrumento"); return false }
        if (t.frozen) { studio.toast("La pista está congelada: descongélala para escribir notas"); return false }
        var span = aiFillSpan(), sc = patScale(t)
        patSeed = seed !== undefined ? seed : patSeed + 1
        var r = studio.call("midiPattern", JSON.stringify({ type: t.type, cfg: t.cfg, clips: t.clips, roll: t.roll, midi: t.midi || null }),
                            JSON.stringify({ kind: patKind, scale: sc[0], root: sc[1], density: patDensity, seed: patSeed }), span[0], span[1], "1/16")
        if (!r.ok) { studio.toast(r.error); return false }
        replace(uid, { midi: r.midi, midiSrc: "Patrón", aiPrev: t.midiSrc === "Patrón" && t.aiPrev ? t.aiPrev : { midi: t.midi || null, midiSrc: t.midiSrc || "" } })
        update(uid); studio.markDirty()
        studio.toast(r.added + " notas en «" + t.name + "», compases " + (span[0] / 4 + 1) + "–" + (span[1] / 4))
        return true
    }
    function openMidi(path, title) {
        var r = studio.call("midiOpen", path || "", studio.bpm)
        if (!r.ok) { if (!r.cancelled) studio.toast(r.error); return }
        var n = addMidiTracks(r.tracks, title || r.title, r.path)
        studio.toast("«" + (title || r.title) + "»: " + r.notes + " notas en " + n + " pistas")
    }
    function onAiEvent(ev) {
        if (ev.type === "align") { applyAlign(ev); return }
        if (ev.type === "pitchNotes" || ev.type === "pitchEdit") { applyPitch(ev); return }
        if (ev.type === "stemsDownload") {
            if (ev.phase === "progress") splitMsg = ev.message
            else studio.toast(ev.ok || ev.cancelled ? ev.message : ev.error)
            return
        }
        if (ev.type === "stems") {
            if (ev.phase === "progress") { splitting = true; splitProgress = ev.progress; splitMsg = ev.message + " · " + Math.round(ev.progress * 100) + " %"; return }
            splitting = false; splitProgress = 0
            var pro = producing && producer.step === "split", made = []
            if (!ev.ok && pro) producerStep("bad", ev.error || ev.message)
            if (!ev.ok) { splitMsg = ev.cancelled ? ev.message : ev.error; if (!ev.cancelled) studio.toast(ev.error); return }
            var n = 0, parent = uidOfId(ev.trackId)
            ;(ev.stems || []).forEach(function (s) {       // en la carpeta de la original (Studio One)
                var r = studio.call("addAudioPath", s.path, pro ? s.label : ev.name + " · " + s.label)
                if (!r.ok) { studio.toast(r.error); return }
                studio.addTrack(r.track, true); n++
                replace("a" + r.track.id, { color: stemColor(s.label) })
                made.push({ label: s.label, path: s.path, uid: "a" + r.track.id, id: r.track.id })
                if (parent) intoFolder(parent, "a" + r.track.id)
            })
            var t = studio.tracks.slice()                  // la original queda silenciada (no se borra)
            for (var i = 0; i < t.length; i++) if (t[i].id === ev.trackId && !t[i].mute) {
                t[i] = Object.assign({}, t[i], { mute: true }); studio.tracks = t; studio.syncTrackStates(); break
            }
            studio.markDirty()
            splitMsg = ev.message
            studio.toast(ev.message + " · en la carpeta de la original, que queda silenciada")
            if (pro) producerArrange(made)
            return
        }
        if (ev.type === "producer") { onProducer(ev); return }
        if (ev.type === "aiMidiDownload") {
            if (ev.phase === "progress") { midiDownloading = true; midiDlProgress = ev.progress; midiDlMsg = ev.message + " · " + (ev.got / 1073741824).toFixed(2) + " de " + (ev.size / 1073741824).toFixed(2) + " GB" }
            else { midiDownloading = false; midiDlMsg = ev.ok || ev.cancelled ? ev.message : ev.error; if (!ev.ok && !ev.cancelled) studio.toast(ev.error); midiRefresh() }
            return
        }
        if (ev.type === "aiMidi") {
            if (ev.phase === "progress") { composing = true; midiProgress = ev.progress; midiMsg = ev.message }
            else {
                composing = false; midiProgress = 0; patternFamily = ""
                if (ev.ok && ev.target && ev.target === aiFillUid) { midiMsg = ev.message; applyAiFill(ev); midiRefresh(); return }
                if (!ev.ok) { aiFillUid = ""; aiFillRange = null }
                if (ev.ok) {
                    midiMsg = ev.message
                    var n = addMidiTracks(ev.tracks, ev.title, ev.path)
                    if (ev.family) studio.toast("Patrón de " + ev.family.toLowerCase() + ": " + ev.notes + " notas en " + n + " pista(s) MIDI nuevas, editables en Pistas")
                    else studio.toast("Composición MIDI: " + ev.message + " · " + n + " pistas nuevas en Pistas")
                } else { midiMsg = ev.cancelled ? ev.message : ev.error; if (!ev.cancelled) studio.toast(ev.error) }
                midiRefresh()
            }
            return
        }
        if (ev.type === "aiDownload") {
            if (ev.phase === "progress") { downloading = true; dlProgress = ev.progress; dlMsg = ev.message + " · " + (ev.got / 1073741824).toFixed(2) + " de " + (ev.size / 1073741824).toFixed(2) + " GB" }
            else { downloading = false; dlMsg = ev.ok || ev.cancelled ? ev.message : ev.error; if (!ev.ok && !ev.cancelled) studio.toast(ev.error); aiRefresh() }
        } else if (ev.type === "aiGenerate") {
            if (ev.phase === "progress") { generating = true; aiProgress = ev.progress; aiMsg = ev.message }
            else {
                generating = false; aiProgress = 0
                if (ev.ok && ev.repaint) applyRepaint(ev)
                else if (ev.ok && ev.cover) applyCover(ev)
                else if (ev.ok) applyGenerated(ev)
                else if (producing && producer.step === "compose") producerStep(ev.cancelled ? "stop" : "bad", ev.error || ev.message)
                if (!ev.ok) { repaintUid = ""; coverUid = ""; genUid = ""; aiMsg = ev.cancelled ? ev.message : ev.error; if (!ev.cancelled) studio.toast(ev.error) }
                aiRefresh()
                if (layerNow) {
                    var ft = ev.ok && ev.meta ? ev.meta.fit : null
                    layerEnd(!ev.ok ? (ev.cancelled ? "stop" : "bad") : ft && ft.bad ? "warn" : "ok", ev.ok ? ev.message : (ev.error || ev.message))
                }
            }
        }
    }
}
