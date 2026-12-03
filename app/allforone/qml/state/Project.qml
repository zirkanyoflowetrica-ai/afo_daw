import QtQuick

// Proyecto (.afo): guardar la sesión y recuperarla. La interfaz aporta pistas, notas, patrones,
// tempo y master; Python añade del motor las cadenas de efectos (valores, puenteo, automatización)
// y las rutas de los audios (ver allforone/project.py). Abrir borra la sesión y la reconstruye.
QtObject {
    id: pj
    property var studio
    property string file: ""                    // ruta del proyecto abierto o guardado
    property string name: ""
    property bool loading: false
    // Biblioteca (X11): dónde vive el proyecto ({artist, release, song}; vacío = proyecto suelto) y, para
    // una canción que aún no tiene .afo, el archivo donde se guardará la primera vez
    property var where: ({})
    property string songTarget: ""
    property var missingFiles: []               // lo que no apareció al abrir: {path, name, size}
    property var lost: []                       // pistas cuyo audio falta: se guardan tal cual hasta que aparezca
    property var opened: null                   // documento abierto al que le faltan archivos
    property bool packing: false
    property var cloud: null                    // versión de la nube de la que viene: {project, rev}
    readonly property string title: where.artist ? where.artist + " · " + where.release + " · " + where.song
                                                 : (name ? name : "Proyecto suelto")

    // Abrir una canción de la biblioteca: su .afo, o un proyecto vacío que se guardará en su carpeta
    function openSong(s) {
        if (s.hasAfo) return open(s.afo)
        if (!studio.engineOk) { studio.toast("Motor no disponible: no se puede abrir un proyecto"); return false }
        clear(); fresh()
        file = ""; songTarget = s.afo; name = s.name
        var parts = String(s.path).replace(/\\/g, "/").split("/")
        where = { artist: parts[parts.length - 3], release: parts[parts.length - 2], song: parts[parts.length - 1] }
        studio.dirty = false
        studio.history.reset()
        studio.toast("Canción nueva «" + s.name + "»: se guardará en su carpeta de la biblioteca")
        return true
    }
    // Proyecto suelto: sesión vacía, sin artista ni canción
    function newLoose() {
        if (studio.engineOk) { clear(); fresh() }
        file = ""; songTarget = ""; name = ""; where = ({})
        studio.dirty = false
        studio.history.reset()
    }

    // REV-03: proyecto nuevo con la forma de una plantilla. Si hay una canción nueva de la biblioteca aún vacía,
    // la plantilla entra en esa canción (se guardará en su carpeta); si no, es un proyecto suelto
    function newFromTemplate(tname) {
        if (!studio.engineOk) { studio.toast("Motor no disponible: no se puede abrir un proyecto"); return false }
        var r = studio.call("templateLoad", tname)
        if (!r.ok) { studio.toast(r.error); return false }
        var song = !file && !!songTarget && studio.tracks.length === 0
        var keep = { target: songTarget, name: name, where: where }
        studio.history.flush()                 // lo que no estaba guardado queda en la copia de recuperación
        load(r.doc)
        file = ""
        songTarget = song ? keep.target : ""; name = song ? keep.name : ""; where = song ? keep.where : ({})
        studio.dirty = false
        studio.history.reset()
        Qt.callLater(function () { studio.arrangeView.refresh(); studio.arrangeView.fitAll() })
        studio.toast("Proyecto nuevo con la plantilla «" + tname + "»" + (song ? " en «" + keep.name + "»" : ""))
        askMissing(r.doc)
        return true
    }
    function saveTemplate(tname, notes, description) {
        if (!studio.engineOk) { studio.toast("Motor no disponible: no se puede guardar la plantilla"); return null }
        var r = studio.call("templateSave", JSON.stringify(snapshot()), tname, !!notes, description || "")
        if (!r.ok) { studio.toast(r.error); return null }
        studio.toast("Plantilla «" + r.name + "» guardada: " + r.tracks + " pistas" + (r.plugins.length ? " · necesita: " + r.plugins.join(", ") : ""))
        return r
    }

    function snapshot() {
        var s = studio, sq = s.seq, mx = s.mixer
        return {
            bpm: s.bpm, meter: s.meter, click: { on: s.clickOn, vol: s.clickVol }, loop: s.loop, songKey: s.songKey, chords: s.chords, markers: s.markers, midiMap: s.midiMap.map, sus: sq.sus, oct: sq.oct, hidden: s.hidden,
            master: { pos: s.masterPos, drive: s.masterDrive, tone: s.masterTone, limiter: s.limiter },
            masterVersions: mx.versions, versionSel: mx.versionSel, masterStats: mx.masterStats, masterBare: mx.bare, busPos: s.busPos,
            // G6: grupos VCA con sus miembros por uid
            cloud: cloud || undefined,
            vcas: s.vcas.map(function (v) {
                return { name: v.name, pos: v.pos, members: s.tracks.filter(function (t) { return v.members.indexOf(t.id) >= 0 })
                                                                .map(function (t) { return t.uid }) } }),
            // Ajustes de la mezcla automática y del Afinador (la tonalidad confirmada vuelve confirmada)
            ai: { profile: mx.profile, genre: mx.genre, mode: mx.mode, stepKnob: mx.stepKnob, space: mx.spaceKnob, masterSel: mx.masterSel,
                  tuneStrength: mx.tuneStrength, runs: mx.runs, abState: mx.abState, masterAb: mx.masterAb,
                  tune: { mode: mx.tune.mode, key: mx.tune.key, scale: mx.tune.scale, bpm: mx.tune.bpm, method: mx.tune.method,
                          voices: mx.tune.voices, confirmed: mx.tune.confirmed, status: mx.tune.status } },
            tracks: withLost(s.tracks.map(function (t) {
                var it = t.id >= 0 ? mx.itemOfTrack(t.id) : null
                return { uid: t.uid, id: t.id, type: t.type, name: t.name, vol: t.vol, pan: t.pan, mute: t.mute, solo: t.solo,
                         cfg: t.cfg || {}, roll: t.roll || {}, pat: t.pat || {}, clips: t.clips || [], start: t.start || 0,
                         midi: t.midi || undefined, midiSrc: t.midiSrc || undefined,
                         takes: t.takes && t.takes.length ? t.takes : undefined, take: t.takes ? t.take || 0 : undefined,
                         folder: t.folder || undefined, fold: t.fold || undefined, gen: t.gen || undefined, color: t.color || undefined,
                         frozen: t.frozen || undefined, out: t.out || undefined,
                         stem: !!it, mix: it ? { kind: it.kind, role: it.role } : null }
            }))
        }
    }

    // Las pistas cuyo audio falta, en su sitio
    function withLost(list) {
        var out = list.slice()
        lost.forEach(function (l) { out.splice(Math.min(l.at, out.length), 0, l.doc) })
        return out
    }
    // saveAs: elegir archivo aunque ya tenga uno
    function save(saveAs) {
        if (!studio.engineOk) { studio.toast("Motor no disponible: no se puede guardar el proyecto"); return false }
        var r = studio.call("projectSave", JSON.stringify(snapshot()), saveAs ? "" : (file || songTarget))
        if (!r.ok) { if (!r.cancelled) studio.toast(r.error); return false }
        file = r.path; name = r.name; where = r.where || ({}); songTarget = ""
        studio.dirty = false
        studio.toast("Proyecto guardado: " + r.path)
        return true
    }

    function open(path) {
        if (!studio.engineOk) { studio.toast("Motor no disponible: no se puede abrir un proyecto"); return false }
        var r = studio.call("projectOpen", path || "")
        if (!r.ok) { if (!r.cancelled) studio.toast(r.error); return false }
        load(r.doc)
        file = r.path; name = r.name; where = r.where || ({}); songTarget = ""
        studio.dirty = !!r.report              // un proyecto de Ableton entra sin guardar
        studio.history.reset()
        studio.arrangeView.fitAll()            // el proyecto abierto se ve entero
        Qt.callLater(function () { studio.arrangeView.refresh(); studio.arrangeView.fitAll() })
        studio.toast("Proyecto abierto: " + r.name)
        if (r.report) studio.abletonBox.show(r.report, true)
        askMissing(r.doc)
        return true
    }
    // Proyecto de Ableton Live con sus audios
    function exportAls(dest) {
        if (!studio.engineOk) { studio.toast("Motor no disponible: no se puede exportar"); return false }
        if (packing) { studio.toast("Espera a que acabe la copia"); return false }
        var d = JSON.stringify(snapshot()), n = name || "Proyecto"
        var r = dest ? studio.call("exportAlsTo", d, n, dest) : studio.call("exportAls", d, n)
        if (!r.ok) { if (!r.cancelled) studio.toast(r.error); return false }
        packing = true
        studio.toast("Escribiendo el proyecto de Ableton…")
        return true
    }
    property var lastAls: null
    function onAls(ev) {
        packing = false; lastAls = ev
        if (!ev.ok) { studio.toast(ev.error); return }
        studio.toast("Proyecto de Ableton: " + ev.path)
        studio.abletonBox.show(ev, false)
    }
    // Faltan archivos: se enseñan y se ofrece buscarlos
    function askMissing(doc) {
        opened = missingFiles.length ? doc : null
        if (missingFiles.length) studio.missingBox.open(); else studio.missingBox.close()
    }
    function find(folder) {
        if (!opened) return false
        var r = studio.call("projectFind", JSON.stringify(opened), file, folder || "")
        if (!r.ok) { if (!r.cancelled) studio.toast(r.error); return false }
        if (!r.found) { studio.toast("En esa carpeta no está ninguno"); return false }
        load(r.doc)
        studio.history.reset()
        studio.dirty = true
        Qt.callLater(function () { studio.arrangeView.refresh(); studio.arrangeView.fitAll() })
        studio.toast("Encontrados: " + r.found + (missingFiles.length ? " · faltan " + missingFiles.length : ""))
        askMissing(r.doc)
        return true
    }
    // Copia completa en otra carpeta: el proyecto y todos sus archivos
    function pack(dest) {
        if (!studio.engineOk) { studio.toast("Motor no disponible: no se puede guardar el proyecto"); return false }
        if (packing) { studio.toast("Ya se está haciendo una copia"); return false }
        var d = JSON.stringify(snapshot()), n = name || "Proyecto"
        var r = dest ? studio.call("projectPackTo", d, n, dest) : studio.call("projectPack", d, n)
        if (!r.ok) { if (!r.cancelled) studio.toast(r.error); return false }
        packing = true
        studio.toast("Copiando el proyecto con todo…")
        return true
    }
    property var lastPack: null
    function onPack(ev) {
        packing = false; lastPack = ev
        if (!ev.ok) { studio.toast(ev.error); return }
        studio.toast("Copia completa: " + ev.files + " archivos, " + Math.max(1, Math.round(ev.size / 1048576)) + " MB"
                     + (ev.missing.length ? " · no estaban " + ev.missing.length : "")
                     + (ev.plugins.length ? " · el otro equipo necesita: " + ev.plugins.join(", ") : "") + " · " + ev.path)
    }

    // Copia de recuperación: se carga como el proyecto que era, con los cambios sin guardar
    function recover(path) {
        if (!studio.engineOk) { studio.toast("Motor no disponible: no se puede abrir un proyecto"); return false }
        var r = studio.call("recoveryOpen", path)
        if (!r.ok) { studio.toast(r.error); return false }
        load(r.doc)
        file = r.file; name = r.name; where = r.where || ({}); songTarget = ""
        studio.history.reset()
        var w = studio.call("recoverySave", JSON.stringify(snapshot()), file, name)
        if (w.ok) studio.call("recoveryDiscard", path)
        studio.dirty = true
        Qt.callLater(function () { studio.arrangeView.refresh(); studio.arrangeView.fitAll() })
        studio.toast("Recuperado: " + (name || "sin título"))
        askMissing(r.doc)
        return true
    }

    // Proyecto nuevo: sin bucle, secciones, acordes ni tonalidad del anterior, y el master a 0 dB
    function fresh() {
        studio.setLoop(false, 0, 0, true); studio.setMeter(4)
        studio.chords = []; studio.markers = []
        studio.setSongKey("", "", true)
        studio.setMaster(70); studio.setBus(70); studio.call("setMasterCeiling", -1)
    }
    // Vacía la sesión: pistas (y sus efectos) y la cadena del master
    function clear() {
        var s = studio, was = loading
        loading = true
        if (s.seq.recording) s.seq.stopTake(true)
        s.call("stop")
        s.vcas.forEach(function (v) { s.call("vcaRemove", v.id) })      // G6
        s.vcas = []
        s.midiMap.set([])
        lost = []; missingFiles = []; opened = null; cloud = null
        s.rackTrack = -1                            // si no, los paneles del canal se rehacen con cada pista que se quita
        for (var i = s.tracks.length - 1; i >= 0; i--) s.removeTrackAt(i)
        s.call("fxRestore", 0, "[]")
        s.call("fxRestore", s.mixer.busId, "[]")
        s.mixer.resetSession()
        loading = was
    }

    // Una pista guardada, con su audio, sonido, efectos y automatización; devuelve sus ids nuevos
    function loadTrack(d) {
        var s = studio, sq = s.seq, mx = s.mixer
        var id = -1, uid = ""
        if (d.type === "audio") {
            if (!d.path) return { id: -1, uid: "" }
            var r = s.call("addAudioPath", d.path, d.name)
            if (!r.ok) { s.toast(r.error); return { id: -1, uid: "" } }
            s.addTrack(r.track, d.stem !== false)
            id = r.track.id; uid = "a" + id
        } else if (d.type === "ia") {
            return { id: -1, uid: "" }                 // pistas de la antigua demostración: no tenían audio
        } else {
            var t = sq.mk(d.type, d.name)
            ;["cfg", "roll", "pat", "clips", "midi", "midiSrc"].forEach(function (f) { if (d[f] !== undefined) t[f] = d[f] })
            t.mute = !!d.mute; t.solo = !!d.solo
            sq.push(t)
            id = t.id; uid = t.uid
            if (d.type === "voz" && d.path && id >= 0) {
                var v = s.call("setTrackAudio", id, d.path, d.start || 0)
                if (v.ok) {
                    sq.replace(uid, { len: v.track.length_seconds, peaks: v.track.peaks, start: v.track.start_seconds || 0,
                                      aclips: s.clipsOf(id) })
                    mx.unlinkTrack(id); mx.linkTrack(v.track)
                } else s.toast(v.error)
            }
        }
        if (d.type === "audio") sq.replace(uid, { mute: !!d.mute, solo: !!d.solo })
        if (d.aclips && id >= 0 && (d.type === "audio" || (d.type === "voz" && d.path))) {   // cortes (o todo borrado), volumen y fundidos
            var ce = s.call("clipEdit", id, JSON.stringify({ op: "set", clips: d.aclips }))
            if (ce.ok) sq.replace(uid, { aclips: ce.clips }); else s.toast(ce.error)
        }
        s.setTrackMixUid(uid, d.vol === undefined ? 70 : d.vol, d.pan === undefined ? 50 : d.pan)
        var it = id >= 0 ? mx.itemOfTrack(id) : null
        if (it && d.mix) { it.kind = d.mix.kind; it.role = d.mix.role; mx.touch() }
        if (id >= 0 && d.fx && d.fx.length) {
            var f = s.call("fxRestore", id, JSON.stringify(d.fx))
            if (!f.ok) s.toast(f.error)
        }
        if (uid && d.color) sq.replace(uid, { color: d.color })       // F8: color de pista
        if (uid && (d.takes || d.folder || d.fold || d.gen))   // F4: tomas y carpeta; F5: cómo se generó
            sq.replace(uid, { takes: d.takes || [], take: d.take || 0, folder: d.folder || "", fold: !!d.fold, gen: d.gen || null })
        if (d.out && uid) s.setTrackOut(uid, d.out, true)
        if (id >= 0) {                                   // automatización del fader / paneo y modo
            for (var p in (d.trackAuto || {})) s.call("trackAutoSet", id, p, JSON.stringify(d.trackAuto[p]))
            if (d.autoMode) s.call("autoMode", id, d.autoMode)
        }
        return { id: id, uid: uid }
    }
    function loadVcas(list, id) {                           // G6: grupos VCA
        ;(list || []).forEach(function (v) {
            var g = studio.addVca(v.name)
            if (!g) return
            var ids = (v.members || []).map(id).filter(function (i) { return i !== undefined })
            if (ids.length) studio.setVcaMembers(g.id, ids)
            studio.setVcaPos(g.id, v.pos === undefined ? 70 : v.pos)
        })
    }
    function loadAi(ai) {
        var mx = studio.mixer
        if (ai) {
            mx.runs = ai.runs || 0
            mx.abState = ai.abState || "B"
            mx.masterAb = ai.masterAb || "B"
            if (ai.profile) mx.profile = ai.profile
            mx.genre = ai.genre || null
            if (ai.mode) mx.mode = ai.mode
            if (ai.stepKnob !== undefined) mx.stepKnob = ai.stepKnob
            if (ai.space !== undefined) mx.spaceKnob = ai.space
            if (ai.masterSel !== undefined) mx.masterSel = ai.masterSel
            mx.tuneStrength = ai.tuneStrength === undefined ? -1 : ai.tuneStrength
            if (ai.tune) {
                var c = ai.tune.confirmed
                mx.setTune(ai.tune)
                // La confirmación también vive en Python (mixsvc.approval): se repite con esa tonalidad
                if (c) {
                    mx.setTune({ mode: "Manual", key: c.key, scale: c.scale, bpm: c.bpm, confirmed: null })
                    Qt.callLater(mx.confirmTune)
                }
            }
        }
    }

    function load(doc) {
        var s = studio, sq = s.seq, mx = s.mixer
        loading = true
        clear()
        s.applyTempo(doc.bpm || 96)
        s.setMeter(doc.meter || 4)
        var ck = doc.click || {}, lp = doc.loop || {}                    // G1
        s.setClick(!!ck.on, ck.vol === undefined ? 60 : ck.vol)
        s.setLoop(!!lp.on, lp.start || 0, lp.end || 0, true)
        s.setSongKey((doc.songKey || {}).key || "", (doc.songKey || {}).scale || "", true)
        s.chords = doc.chords || []; s.markers = doc.markers || []     // F7: pista de acordes y secciones
        var m = doc.master || {}
        s.setMaster(m.pos === undefined ? 70 : m.pos)
        s.setMasterProcessing(m.drive === undefined ? 0 : m.drive, m.tone === undefined ? 50 : m.tone, m.limiter !== false)
        sq.sus = !!doc.sus
        if (doc.oct) sq.oct = doc.oct
        var h = doc.hidden || {}
        for (var k in h) if (["inst", "drums", "ia", "cinta"].indexOf(k) >= 0) s.setHidden(k, !!h[k])
        var idOf = {}                                      // uid guardado → id nuevo del motor (envíos a buses Aux)
        var uidOf = {}                                     // uid guardado → uid nuevo (carpetas, F4)
        missingFiles = doc.missingFiles || []
        cloud = doc.cloud || null
        ;(doc.tracks || []).forEach(function (d) {
            if (d.lost) return
            var t = loadTrack(d)
            if (t.id >= 0 && d.uid) idOf[d.uid] = t.id
            if (t.uid && d.uid) uidOf[d.uid] = t.uid
        })
        s.tracks = s.tracks.map(function (t) {              // la carpeta apunta al uid nuevo de su pista
            return t.folder ? Object.assign({}, t, { folder: uidOf[t.folder] || "" }) : t })
        var gone = []
        ;(doc.tracks || []).forEach(function (d, i) {       // pistas sin su audio: se guardan como estaban, apuntando a los uid nuevos
            if (!d.lost) return
            gone.push({ at: i, doc: Object.assign({}, d, { id: -1, uid: "perdida" + Date.now() + i, folder: uidOf[d.folder] || undefined,
                sends: (d.sends || []).map(function (e) { return Object.assign({}, e, { to: uidOf[e.to] || "" }) }).filter(function (e) { return e.to }),
                fx: (d.fx || []).map(function (f) { return f.keyFrom ? Object.assign({}, f, { keyFrom: uidOf[f.keyFrom] || "" }) : f }) }) })
        })
        lost = gone
        ;(doc.tracks || []).forEach(function (d) {          // envíos: cuando ya existen todos los buses
            ;(d.sends || []).forEach(function (e) {
                if (idOf[d.uid] === undefined || idOf[e.to] === undefined) return
                var r = s.call("sendSet", idOf[d.uid], idOf[e.to], e.db, !!e.pre)
                if (!r.ok) s.toast(r.error)
            })
        })
        var mf = s.call("fxRestore", 0, JSON.stringify(doc.master_fx || []))
        if (!mf.ok) s.toast(mf.error)
        var bf = s.call("fxRestore", mx.busId, JSON.stringify(doc.bus_fx || []))
        if (!bf.ok) s.toast(bf.error)
        s.setBus(doc.busPos === undefined ? 70 : doc.busPos)
        // G4: cadena lateral (el compresor del bajo escucha el bombo), cuando ya existen todas las pistas
        ;(doc.tracks || []).map(function (d) { return [idOf[d.uid], d.fx || []] }).concat([[0, doc.master_fx || []], [mx.busId, doc.bus_fx || []]]).forEach(function (tf) {
            if (tf[0] === undefined) return
            tf[1].forEach(function (fx, i) {
                if (!fx.keyFrom || idOf[fx.keyFrom] === undefined) return
                var k = s.call("fxSidechainRestore", tf[0], i, idOf[fx.keyFrom])
                if (!k.ok) s.toast(k.error)
            })
        })
        s.midiMap.set(doc.midiMap); s.midiMap.remap(uidOf)
        loadVcas(doc.vcas, function (u) { return idOf[u] })
        ;(doc.tracks || []).forEach(function (d) {          // G5: congelar al final, con efectos y envíos ya puestos
            if (!d.frozen || idOf[d.uid] === undefined || !uidOf[d.uid]) return
            var z = s.call("trackFreeze", idOf[d.uid], true)
            if (z.ok) sq.replace(uidOf[d.uid], { frozen: true }); else s.toast(z.error)
        })
        s.call("setMasterCeiling", doc.master_ceiling === undefined ? -1 : doc.master_ceiling)
        mx.masterStats = doc.masterStats || null
        loadAi(doc.ai)
        mx.versions = doc.masterVersions || []
        mx.versionSel = doc.versionSel === undefined || doc.versionSel >= mx.versions.length ? -1 : doc.versionSel
        if (doc.masterBare) mx.bare = doc.masterBare
        var m0 = doc.master || {}                  // proyectos de antes: lo que sonaba en el master es su primer canal
        if (mx.versionSel < 0 && (doc.master_fx || []).length) {
            mx.versions = mx.versions.concat([{ name: "Master " + (mx.versions.length + 1), kind: "manual", preset: "", chain: doc.master_fx,
                ceiling: doc.master_ceiling === undefined ? -1 : doc.master_ceiling, pos: m0.pos === undefined ? 70 : m0.pos, drive: m0.drive || 0,
                tone: m0.tone === undefined ? 50 : m0.tone, limiter: m0.limiter !== false, lufs: null, peak: null, stats: null, at: "" }])
            mx.versionSel = mx.versions.length - 1
        }
        s.syncTrackStates()
        s.refreshRacks()
        s.fxCountChanged()
        loading = false
        s.followSelection(s.tracks[s.selected])
    }
}
