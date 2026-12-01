import QtQuick
import "../theme"
import "mixdata.js" as MD

// Estado de la mezcla automática en la interfaz nativa.
// Un audio = una ficha (`items`) = una pista del motor = una tira de la consola.
// La mezcla y el master son EN VIVO: la mezcla automática decide y sus decisiones quedan como fader, paneo y
// cadenas de efectos reales del motor (racks de Efectos: cada pista y el master). No se generan WAVs.
QtObject {
    id: mx
    property var studio                        // la ventana (pistas, avisos, motor)
    property var data: MD.D
    property bool ready: false
    property var items: []                      // {uid, path, name, kind, role, auto_kind, auto_role, trackId, note}
    property int uid: 0
    property var reference: null
    property string profile: "auto"           // "auto" = la IA escucha el género y elige el estilo
    property var genre: null                    // {key, name, confidence, sure, style, why}: lo último que oyó
    property string mode: MD.D.modes[0]
    property real stepKnob: 40                  // 5..10 dB → 0..100 (7 dB = 40)
    property real spaceKnob: 45
    property bool busy: false
    property real progress: 0
    property string status: "Carga audios en el módulo «Audios»: cada uno crea su pista y su tira."
    property int runs: 0                        // mezclas en vivo aplicadas
    property bool lastTuned: false
    property var live: ({})                     // por id de pista del motor: decisiones reales del mezclador
    // Una sola lectura del motor para consola e inspector, también al editar manualmente.
    property var lanes: ({})
    readonly property bool hasMasterAuto: lane(0).inserts.some(function (f) { return f.auto })
    readonly property bool hasMixAuto: Object.keys(lanes).some(function (id) {
        return id !== "0" && lanes[id].inserts.some(function (f) { return f.auto })
    })
    function refreshLanes() {
        if (!studio || !studio.engineOk || studio.project.loading) return
        var ids = studio.tracks.filter(function (t) { return t.id >= 0 }).map(function (t) { return t.id })
        ids.push(0); ids.push(busId)
        var r = studio.call("dawLanes", JSON.stringify(ids))
        if (!r.ok) return
        var j = JSON.stringify(r.tracks)
        if (j === lastLanes) return             // igual que estaba: no se rehace ninguna tira
        lastLanes = j
        lanes = r.tracks
    }
    property string lastLanes: ""
    onLanesChanged: if (versionSel < 0 && lane(0).inserts.length && !mastering && !switching && !studio.history.applying)
                        Qt.callLater(adopt)     // el master no suena sin elegirlo: un efecto puesto ahí abre su master
    function lane(id) { return lanes[String(id)] || { inserts: [], sends: [], lanes: [] } }
    function setSend(tid, auxId, db, pre) {
        var r = studio.call("sendSet", tid, auxId, db, pre)
        if (!r.ok) { studio.toast(r.error); return false }
        var next = Object.assign({}, lanes)
        next[String(tid)] = Object.assign({}, lane(tid), { sends: r.sends })
        lanes = next
        studio.markDirty()
        return true
    }
    function sendDb(pos) { return pos <= 0.02 ? -100 : -48 + 54 * pos }
    function sendPos(db) { return db <= -99 ? 0 : Math.max(0.03, Math.min(1, (db + 48) / 54)) }
    property var laneConnections: Connections {
        target: mx.studio
        function onFxRevChanged() { mx.refreshLanes() }
        function onTracksChanged() { Qt.callLater(mx.refreshLanes) }
        function onEngineOkChanged() { mx.refreshLanes() }
    }
    property Connections loadConnections: Connections {
        target: mx.studio ? mx.studio.project : null
        function onLoadingChanged() { if (!mx.studio.project.loading) { mx.touch(); mx.refreshLanes() } }
    }
    property int workingTrack: -1
    // Afinación de la mezcla automática: con la tonalidad del proyecto o, si no la hay, la que escucha la IA cuando
    // está segura; method "live" (el Afinador AF-63 en la cadena, editable) o "psola" (copia afinada sin conexión)
    property var tune: ({ mode: "Automático", key: "F", scale: "Menor natural", bpm: 91, prefer: true, method: "live",
                          voices: { lead: true, l: true, r: true, b: true }, analysis: null, confirmed: null, status: "" })
    property bool tuneBusy: false               // la IA está ajustando un Afinador
    property real tuneStrength: -1              // intensidad 0..100 (0 = sin afinación; -1 = la IA decide por el estilo)
    property var keys: ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
    property var scales: ["Cromatica", "Mayor", "Menor natural", "Menor armonica", "Pentatonica mayor", "Pentatonica menor"]
    // Master automático en vivo
    property int masterSel: 3
    property var masterStats: null              // lo que midió el motor al masterizar
    property bool mastering: false
    property string abState: "B"                // B = con efectos automáticos, A = puenteados
    property string masterAb: "B"               // A/B del Master automático (tira MASTER y su dispositivo)
    readonly property string mixLabel: "mezcla automática"
    property var undoSnap: null                 // F6: cómo estaban las tiras antes de la última mezcla automática
    readonly property var masterNames: data.masters.concat(["Según referencia"])
    // Masters: cada uno es un canal con su rack. Solo suena el elegido; sin ninguno (-1), la mezcla sale tal cual.
    // La cadena del que suena está en el motor (master_fx); las de los demás, aquí.
    readonly property int busId: 900000         // cadena del bus de mezcla, antes del master (project.BUS)
    property var versions: []                   // {name, kind, preset, chain, ceiling, pos, drive, tone, limiter, lufs, peak, at}
    property int versionSel: -1
    property var bare: ({ pos: 70, drive: 0, tone: 50, limiter: true })   // salida sin master
    property bool switching: false
    readonly property string masterName: versionSel >= 0 && versions[versionSel] ? versions[versionSel].name : "Sin master"

    function stepDb() { return 5 + stepKnob / 20 }
    function call(cmd, data) {
        try { return JSON.parse(afo.mixer(cmd, JSON.stringify(data || {}))) } catch (e) { return { ok: false, error: String(e) } }
    }
    function fail(r) { if (r && !r.ok && !r.cancelled) studio.toast(r.error); return r }
    function connect() {
        var info = call("info")
        if (info.ok) {
            data = { profiles: info.profiles.map(function (p) { return [p[0], p[1]] }), modes: info.modes, masters: info.masters,
                     platforms: info.platforms, types: info.types }
            mode = data.modes[0]
            keys = info.keys; scales = info.scales
            ready = true
        } else { status = info.error; ready = false }
    }

    // ---------------- fichas ----------------
    // Al abrir un proyecto se avisa una vez, al acabar: avisar por ficha rehace la lista tantas veces como pistas.
    function touch() { if (!studio.project.loading) items = items.slice() }
    function addItems(list) {
        var known = items.map(function (i) { return i.path }), out = items.slice(), fresh = []
        for (var i = 0; i < (list || []).length; i++) {
            var s = list[i]
            if (!s || known.indexOf(s.path) >= 0) continue
            known.push(s.path); fresh.push(s)
            out.push({ uid: ++uid, path: s.path, name: s.name, kind: s.kind, role: s.role,
                       auto_kind: s.auto_kind, auto_role: s.auto_role, trackId: -1, note: "" })
        }
        items = out
        unconfirm()
        return fresh
    }
    function itemOfTrack(id) {
        for (var i = 0; i < items.length; i++) if (items[i].trackId === id) return items[i]
        return null
    }
    function roleOfTrack(id) { var it = itemOfTrack(id); return it ? it.role : "—" }
    function kindOfTrack(id) { var it = itemOfTrack(id); return it ? it.kind : "" }
    // Un audio que acaba de entrar al motor se enlaza con su ficha (o se crea, clasificada por su nombre)
    function linkTrack(info) {
        var path = info.originalPath || info.source_path || ""
        var it = itemOfTrack(info.id)
        if (it) { it.path = path; it.name = info.name || it.name; touch(); return }
        for (var i = 0; i < items.length; i++) if (items[i].path === path && items[i].trackId < 0) { it = items[i]; break }
        if (!it && path) {
            var r = call("describe", { paths: [path] })
            var s = r.ok && r.stems && r.stems.length ? r.stems[0]
                  : { path: path, name: info.name, kind: "Otro", role: "—", auto_kind: "Otro", auto_role: "—" }
            // Dos pistas pueden usar el mismo WAV: la identidad es la pista, no el archivo.
            it = { uid: ++uid, path: path, name: info.name || s.name, kind: s.kind, role: s.role,
                   auto_kind: s.auto_kind, auto_role: s.auto_role, trackId: info.id, note: "" }
            items.push(it)
        }
        if (!it) return
        it.trackId = info.id; it.note = info.note || ""
        touch()
    }
    // Las fichas son metadatos de pistas, no una segunda sesión de audios huérfanos.
    function unlinkTrack(id) {
        var it = itemOfTrack(id)
        if (it) { items.splice(items.indexOf(it), 1); touch() }
        var l = Object.assign({}, live); delete l[id]; live = l
    }
    function setItemKind(i, kind) { items[i].kind = kind; touch() }
    function setItemRole(i, role) {
        var it = items[i]
        it.role = role
        if (MD.KIND_FOR_ROLE[role] && MD.VOCAL_KINDS.indexOf(it.kind) >= 0) it.kind = MD.KIND_FOR_ROLE[role]
        touch()
        unconfirm()
    }
    function setTrackRole(id, role) {
        for (var i = 0; i < items.length; i++) if (items[i].trackId === id) { setItemRole(i, role); return }
    }
    function setTrackKind(id, kind) {
        for (var i = 0; i < items.length; i++) if (items[i].trackId === id) { setItemKind(i, kind); studio.markDirty(); return }
    }
    function resetSession() {
        clear(); lanes = {}; lastLanes = ""; reference = null; runs = 0; lastTuned = false
        masterStats = null; versions = []; versionSel = -1; undoSnap = null; genre = null
        bare = { pos: 70, drive: 0, tone: 50, limiter: true }
        abState = "B"; masterAb = "B"
    }
    function removeItem(i) { var out = items.slice(); out.splice(i, 1); items = out; unconfirm() }
    function clear() { items = []; live = {}; status = "Lista vacía."; progress = 0; unconfirm() }

    // ---------------- importar ----------------
    function importToTracks(paths) {
        if (!paths || !paths.length) return
        var info = call("describe", { paths: paths })
        if (info.ok) addItems(info.stems)
        if (!studio.engineOk) { studio.toast("Motor no disponible: los audios quedan en la lista, sin pista"); return }
        var r = studio.call("importPaths", JSON.stringify(paths))
        if (!r.ok) { studio.toast(r.error); return }
        r.tracks.forEach(studio.addTrack)
        ;(r.errors || []).forEach(studio.toast)
        var n = (r.converting || []).length
        if (n) { status = "Convirtiendo " + n + " archivo(s) que el motor no lee tal cual…"; progress = 5 }
        studio.toast(r.tracks.length + " pista(s) creadas" + (n ? " · " + n + " en conversión" : ""))
    }
    function addFromDialog() { var r = fail(call("add")); if (r.ok) importToTracks(r.stems.map(function (s) { return s.path })) }
    function makeMissing() { importToTracks(items.filter(function (i) { return i.trackId < 0 }).map(function (i) { return i.path })) }
    function pickReference() { var r = fail(call("ref")); if (r.ok) reference = r.reference }

    // ---------------- mezcla ----------------
    // Pistas de instrumento y batería con algo que tocar: entran en la mezcla automática con su sonido
    // renderizado por el motor (el puente lo escribe al mezclar; la pista sigue siendo MIDI)
    readonly property var kindOfVoice: ["Piano", "Bajo", "Drums", "Guitarra ritmica", "Pad / Cuerdas", "Pad / Cuerdas", "Coros",
                                        "Teclados / Synth", "Bajo", "Teclados / Synth", "Teclados / Synth", "Teclados / Synth"]
    function some(o) { return !!o && (o.length !== undefined ? o.length > 0 : Object.keys(o).length > 0) }
    readonly property var synthStems: !studio ? [] : studio.tracks.filter(function (t) {
        return (t.type === "inst" || t.type === "drum") && t.id >= 0 && !t.mute && !t.frozen
               && (some(t.midi) || some(t.roll) || some(t.pat)) })
        .map(function (t) { return { path: "", name: t.name, synth: true, trackId: t.id, role: "—",
                                     kind: t.type === "drum" ? "Drums" : kindOfVoice[(t.cfg || {}).v || 0] || "Teclados / Synth" } })
    readonly property bool mixable: synthStems.length > 0 || items.some(function (i) { return i.trackId >= 0 })
    function request(audioOnly) {
        var p = data.profiles.filter(function (x) { return x[0] === profile })[0]
        return {
            stems: items.map(function (s) { return { path: s.path, name: s.name, kind: s.kind, role: s.role, auto_kind: s.auto_kind,
                                                     auto_role: s.auto_role, trackId: s.trackId } }).concat(audioOnly ? [] : synthStems),
            reference: reference, profile: profile, mode: mode, profile_name: p ? p[1] : "",
            step_db: stepDb(), space: spaceKnob, bpm: studio.bpm, made_as: madeAs(),
            tune: { mode: tune.mode, key: tune.key, scale: tune.scale, bpm: tune.bpm, prefer: tune.prefer,
                    strength: tuneStrength, voices: tune.voices, method: tune.method || "live", song: songTone() }
        }
    }
    // Estilo con que se creó la base con IA, si se dijo (manda sobre lo que se oye)
    function madeAs() {
        var t = studio.tracks.filter(function (x) { return x.gen && (x.gen.cfg || {}).style && x.gen.cfg.style !== "Libre" })[0]
        return t ? t.gen.cfg.style : ""
    }
    readonly property string genreText: genre ? (genre.sure ? "Oigo: " : "Creo que es: ") + genre.name.split(" · ")[0] + " (" + Math.round(100 * genre.confidence) + " %)" : ""
    // Tonalidad con la que afinar: la del proyecto (cabecera) o la confirmada en un proyecto antiguo
    function songTone() {
        if (studio.songKey.key) return { key: studio.songKey.key, scale: studio.songKey.scale, bpm: studio.bpm }
        return tune.confirmed || null
    }
    // Botón «IA» del Afinador: escucha la canción y la voz y ajusta ese efecto
    function tuneAi(effectId, trackId, quiet) {
        if (tuneBusy) return
        var it = itemOfTrack(trackId), d = request(true)
        d.effect = effectId; d.trackId = trackId; d.kind = it ? it.kind : ""; d.bpm = studio.bpm
        var r = call("tuneai", d)
        if (r.ok) tuneBusy = true
        else if (!quiet) studio.toast(r.error)
    }
    function mix(remix) {
        if (!mixable) { studio.toast("No hay nada que mezclar: añade pistas con audio, notas o un patrón"); return }
        if (abState === "A") bypass("B")
        studio.history.flush()
        var snap = call("snapshot"), before = { live: live, runs: runs }
        var r = fail(call("mix", request()))
        if (r.ok) {
            undoSnap = snap.ok ? { engine: snap.tracks, live: before.live, runs: before.runs,
                                   vols: studio.tracks.filter(function (t) { return t.id >= 0 && t.vol !== undefined })
                                                      .map(function (t) { return { id: t.id, vol: t.vol, pan: t.pan } }) } : null
            live = {}; busy = true; progress = 1; status = remix ? "Remezclando en vivo…" : "Mezclando en vivo…"
        }
    }
    // F6: Ctrl+Z en el Mezclador deshace la última mezcla automática: fader, paneo, envíos, efectos y audio
    function undoMix() {
        var s = undoSnap
        if (!s || busy) return false
        var r = fail(call("restore", { tracks: s.engine }))
        if (!r.ok) return false
        // los buses Aux que creó la mezcla se van con ella
        for (var i = studio.tracks.length - 1; i >= 0; i--) {
            var t = studio.tracks[i]
            if (t.type === "aux" && !s.engine[String(t.id)] && / \(IA\)$/.test(t.name)) studio.removeTrackAt(i)
        }
        s.vols.forEach(function (v) { studio.setTrackMix(v.id, v.vol, v.pan) })
        undoSnap = null
        live = s.live; runs = s.runs; abState = "B"
        studio.refreshRacks()
        status = "Mezcla automática deshecha: las tiras vuelven a como estaban" + (r.warnings && r.warnings.length ? " (" + r.warnings.join("; ") + ")" : "") + "."
        studio.toast(status)
        return true
    }
    function bypassMaster(which) {
        var r = fail(call("bypass", { bypass: which === "A", track: 0 }))
        if (r.ok) { masterAb = which; studio.refreshRacks() }
    }
    // Master automático: la mezcla automática decide la cadena del master midiendo la sesión en el motor (sin archivos)
    // Cada destino tiene su canal: si ya existe, se rehace en él; si no, se crea. El que sonaba queda guardado.
    function masterAuto(sel, before, then) {
        masterSel = sel
        studio.history.flush()
        mastering = true
        var preset = masterNames[sel], was = versionSel
        store()
        var at = versions.map(function (v) { return v.kind === "auto" ? v.preset || "" : "" }).indexOf(preset)
        if (at >= 0) loadVersion(at); else emptyMaster()
        status = "Masterizando en vivo: " + masterNames[sel] + " (midiendo la sesión en el motor)…"
        // la saturación final va detrás del limitador: con ella el nivel no llega a su objetivo (la cadena lleva su color)
        if (studio.masterDrive > 0) { studio.setMasterProcessing(0, studio.masterTone, studio.limiter); studio.toast("Saturación del master a 0: el Master automático pone su propio color") }
        Qt.callLater(function () {
            var r = fail(call("master", { preset: preset, before: before || null }))
            if (!r.ok) {
                status = "Master: " + (r.error || "sin cambios")
                if (at < 0) selectMaster(was)
                mastering = false
                return
            }
            masterStats = r.stats
            masterAb = "B"
            if (at >= 0) { versionSel = at; store(r.stats) }
            else saveVersion(preset.split(" (")[0], "auto", r.stats, preset)
            mastering = false
            studio.refreshRacks()
            studio.markDirty()
            if (then) Qt.callLater(then, r.stats.before)
            status = "Master en vivo · " + masterNames[sel] + ": " + r.stats.lufs_i.toFixed(1) + " LUFS · pico " + r.stats.max_peak_db.toFixed(1) + " dB · " + r.stats.note
        })
    }
    // Un master por plataforma, uno tras otro (la mezcla se mide una sola vez)
    function masterAll(list, before) {
        var todo = list || data.platforms.slice()
        if (!todo.length) { studio.toast("Masters listos: " + data.platforms.length + ". Elige cuál suena en el Mezclador"); return }
        masterAuto(masterNames.indexOf(todo[0]), before, function (b) { masterAll(todo.slice(1), b) })
    }
    function unmaster() {
        if (versionSel >= 0 && versions[versionSel].kind === "auto") { removeVersion(versionSel); status = "Master quitado: la mezcla sale sin master."; return }
        var r = fail(call("unmaster"))
        if (r.ok) { masterStats = null; masterAb = "B"; studio.refreshRacks(); status = "Master automático quitado: el master vuelve a su cadena manual." }
    }
    // ---------------- masters (canales) ----------------
    function emptyMaster() {
        switching = true
        studio.call("fxRestore", 0, "[]"); studio.call("setMasterCeiling", -1)
        versionSel = -1; masterStats = null; masterAb = "B"
        studio.setMaster(bare.pos); studio.setMasterProcessing(bare.drive, bare.tone, bare.limiter)
        switching = false
    }
    // Guarda en su canal lo que suena ahora (o en «Sin master», su fader)
    function store(stats) {
        if (versionSel < 0) { bare = { pos: studio.masterPos, drive: studio.masterDrive, tone: studio.masterTone, limiter: studio.limiter }; return }
        var r = studio.call("masterSnapshot", false), out = versions.slice(), v = Object.assign({}, out[versionSel])
        if (!r.ok) return
        Object.assign(v, { chain: r.chain, ceiling: r.ceiling, pos: studio.masterPos, drive: studio.masterDrive, tone: studio.masterTone, limiter: studio.limiter })
        if (stats) Object.assign(v, { lufs: stats.lufs_i, peak: stats.max_peak_db, stats: stats })
        out[versionSel] = v; versions = out
    }
    // Clic en un master: suena ese. Otro clic en el que suena: sin master
    function selectMaster(i) {
        if (busy || mastering && i >= 0 && i === versionSel) return false
        if (i >= 0 && i !== versionSel) return loadVersion(i)
        store()
        emptyMaster()
        studio.refreshRacks()
        studio.markDirty()
        return true
    }
    function adopt() {                          // efecto puesto en el master sin ninguno elegido
        if (versionSel < 0 && lane(0).inserts.length && !mastering) saveVersion("", "manual", null, "", true)
    }
    function newMaster() { store(); emptyMaster(); saveVersion("", "manual", null, "", true); studio.refreshRacks(); studio.markDirty() }
    // stats: lo que midió Master automático; sin stats, el motor mide la sesión (en memoria) para mostrar LUFS y pico
    function saveVersion(name, kind, stats, preset, quick) {
        if (versionSel >= 0) store()
        var r = studio.call("masterSnapshot", !stats && !quick)
        if (!r.ok) { studio.toast(r.error); return -1 }
        var n = 1
        while (versions.some(function (v) { return v.name === "Master " + n })) n++
        var v = { name: name || "Master " + n, kind: kind, preset: preset || "", chain: r.chain, ceiling: r.ceiling,
                  pos: studio.masterPos, drive: studio.masterDrive, tone: studio.masterTone, limiter: studio.limiter,
                  lufs: stats ? stats.lufs_i : (r.lufs === undefined ? null : r.lufs),
                  peak: stats ? stats.max_peak_db : (r.peak === undefined ? null : r.peak),
                  stats: stats || null, at: Qt.formatTime(new Date(), "hh:mm") }
        versions = versions.concat([v]); versionSel = versions.length - 1
        studio.toast("Master: " + v.name)
        return versionSel
    }
    function loadVersion(i) {
        var v = versions[i]
        if (!v) return false
        if (i === versionSel) return true
        store()
        switching = true
        var r = fail(studio.call("masterLoad", JSON.stringify(v)))
        if (!r.ok) { switching = false; return false }
        studio.setMaster(v.pos)
        studio.setMasterProcessing(v.drive, v.tone, v.limiter)
        versionSel = i
        masterStats = v.stats || null
        masterAb = "B"
        switching = false
        studio.refreshRacks()
        studio.markDirty()
        return true
    }
    function removeVersion(i) {
        var on = versionSel === i, out = versions.slice()
        if (on) emptyMaster()
        out.splice(i, 1); versions = out
        if (!on && versionSel > i) versionSel--
        studio.refreshRacks()
        studio.markDirty()
    }
    function renameVersion(i, name) { var out = versions.slice(); out[i] = Object.assign({}, out[i], { name: name }); versions = out }
    // Un WAV por master en una carpeta; al acabar vuelve a sonar el que sonaba
    function exportAll(dir) {
        var r = studio.call("exportMaster", dir || "", "")
        if (!r.ok) { if (!r.cancelled) studio.toast(r.error); return false }
        var was = versionSel, n = 0, base = studio.project.name || "AllForOne"
        for (var i = 0; i < versions.length; i++) {
            if (!loadVersion(i)) continue
            var e = studio.call("exportMaster", r.folder, base + " · " + versions[i].name)
            if (e.ok) n++; else { studio.toast(e.error); break }
        }
        if (was < 0) selectMaster(-1); else loadVersion(was)
        studio.toast(n + " masters exportados en " + r.folder)
        return n
    }
    function exportVersion(i) { if (i === versionSel || loadVersion(i)) studio.exportMix() }

    // A/B de escucha: puentea (A) o activa (B) todos los efectos que puso la mezcla automática
    function bypass(ab) {
        var r = fail(call("bypass", { bypass: ab === "A" }))
        if (r.ok) { abState = ab; studio.refreshRacks() }
    }

    // Resumen de las automatizaciones que escribió la mezcla (live_mix.automate)
    function autoText(a) {
        if (a.note) return "Automatización: " + a.note + "."
        var p = []
        if (a.ride_points) p.push("ride de la voz")
        if (a.delay_throws) p.push(a.delay_throws + " eco(s) lanzado(s)")
        if (a.reverb_throws) p.push(a.reverb_throws + " reverb(s) lanzada(s)")
        if (a.ducked) p.push("ducking en " + a.ducked + " pista(s) de música")
        if (a.sweeps) p.push(a.sweeps + " barrido(s) de filtro")
        return p.length ? "Automatización (∿, se mueve al reproducir): " + p.join(", ") + "." : ""
    }

    function onEvent(ev) {
        if (ev.type === "strip") {
            var id = ev.trackId !== undefined ? ev.trackId : -1, it = itemOfTrack(id)
            if (ev.phase === "work") { workingTrack = id; return }
            workingTrack = -1
            if (id < 0 || ev.skip) return
            var l = Object.assign({}, live)
            l[id] = { gain_db: ev.gain_db, pan: ev.pan, position: ev.position, note: ev.note, kind: ev.kind, chain: ev.chain || [], automated: ev.automated || [], tuned: !!ev.tuned }
            live = l
            if (ev.kind && it) { it.kind = ev.kind; touch() }
            // Las decisiones reales se llevan a la consola: fader (nivel) y perilla (paneo)
            studio.setTrackMix(id, MD.dbToFader(ev.gain_db), 50 + 50 * (+ev.pan || 0))
        } else if (ev.type === "progress") {
            if (ev.panel === "afina") setTune({ status: ev.desc })
            else { status = ev.desc || "Trabajando…"; if (ev.p !== undefined) progress = ev.p }
        } else if (ev.type === "tune") {           // la IA ajustó un Afinador
            tuneBusy = false
            if (ev.error) { studio.toast(ev.error); return }
            studio.refreshRacks()
            studio.markDirty()
            studio.history.flush("Afinador: la IA lo ajusta")
            studio.toast(ev.text)
        } else if (ev.type === "analysis") {
            var t = { analysis: ev, status: ev.summary }
            if (ev.key && tune.mode !== "Manual") { t.key = ev.key; t.scale = ev.scale || tune.scale }
            if (ev.bpm && tune.mode !== "Manual") t.bpm = Math.round(ev.bpm * 10) / 10
            setTune(t)
        } else if (ev.type === "genre") {          // la IA oyó el género de la canción
            genre = { key: ev.key, name: ev.name, confidence: ev.confidence, sure: ev.sure, style: ev.style, why: ev.why, ranked: ev.ranked }
            if (!ev.sure) studio.toast("Género poco claro: si no es " + ev.name.split(" · ")[0] + ", elige el estilo")
        } else if (ev.type === "bus") {            // bus Aux de reverb compartida creado por la mezcla
            if (!studio.tracks.some(function (x) { return x.id === ev.track.id })) {
                var b = studio.seq.mk("aux", ev.track.name)
                b.id = ev.track.id
                var a = studio.tracks.slice(); a.push(b); studio.tracks = a
            }
        } else if (ev.type === "done") {
            runs++
            busy = false; workingTrack = -1; progress = 100
            lastTuned = Object.keys(live).some(function (k) { return live[k].tuned })
            studio.refreshRacks()
            status = "Mezcla en vivo #" + runs + " (" + ev.profile + ") aplicada a " + ev.applied + " pistas en " + ev.seconds + " s" +
                     (lastTuned ? " · voces afinadas" : ev.tune_note ? " · " + ev.tune_note : "") + (ev.glue_note ? " · " + ev.glue_note : "") + ". " + autoText(ev.automation || {}) +
                     " No se reproduce en vivo: " + ev.skipped.join(", ") + "." +
                     (ev.template_note ? " " + ev.template_note + "." : "")
            studio.markDirty()
            studio.history.flush(mixLabel)
            studio.toast("Mezcla automática aplicada: faders, paneo, efectos y automatizaciones que se mueven al reproducir")
        } else if (ev.type === "error") {
            busy = false; workingTrack = -1; status = "Error: " + ev.error
            if (ev.panel === "analysis") setTune({ status: "Error: " + ev.error })
            studio.toast(ev.error)
        } else if (ev.type === "idle") {
            if (busy) { busy = false; workingTrack = -1 }
        }
    }

    // ---------------- Afinador ----------------
    function setTune(changes) { tune = Object.assign({}, tune, changes) }
    function unconfirm() { if (tune.confirmed) setTune({ confirmed: null }) }
    function setTuneParam(k, v) { var c = {}; c[k] = v; c.confirmed = null; setTune(c) }
    function toggleVoice(k) { var v = Object.assign({}, tune.voices); v[k] = !v[k]; setTune({ voices: v }) }
    function analyze() {
        var r = fail(call("analyze", request(true)))
        if (r.ok) setTune({ status: "Analizando instrumentos…" })
    }
    function confirmTune() {
        var r = call("confirm", request(true))
        if (r.ok) setTune({ confirmed: r.confirmed, status: r.status })
        else setTune({ confirmed: null, status: r.error || "Sin confirmar" })
    }
    // Tiras que el Afinador va a tocar: pistas con el rol de las voces marcadas
    function tunedStrips() {
        var V = tune.voices, want = []
        if (V.lead) want.push("P")
        if (V.l) want.push("L", "B_L")
        if (V.r) want.push("R", "B_R")
        if (V.b) want.push("B", "B_L", "B_R")
        var out = [], tr = studio.tracks
        for (var i = 0; i < tr.length; i++) {
            var it = itemOfTrack(tr[i].id)
            if (it && it.role !== "—" && want.indexOf(it.role) >= 0) out.push({ i: i, role: it.role, name: tr[i].name })
        }
        return out
    }
}
