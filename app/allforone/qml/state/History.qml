import QtQuick

// Historial único (history.py): un Ctrl+Z para todo el proyecto. Cada cambio marca el proyecto; al parar un
// momento (o antes de la orden siguiente) se apunta el estado. Deshacer aplica solo lo que cambió.
QtObject {
    id: hs
    property var studio
    readonly property var sq: studio.seq
    readonly property var pj: studio.project
    property int rev: 0                        // cambios hechos
    property int seen: 0                       // cambios ya apuntados
    property bool applying: false
    property int undoCount: 0
    property int redoCount: 0
    property string undoLabel: ""
    property string redoLabel: ""
    readonly property bool pending: rev !== seen
    readonly property bool canUndo: undoCount > 0 || pending
    function blocked() { return applying || pj.loading || !studio.engineOk || sq.recording || studio.mixer.busy }

    property Timer wait: Timer { interval: 350; onTriggered: hs.flush() }
    function touch() { if (applying) return; rev++; wait.restart() }
    function take(r) {
        undoCount = r.undo; redoCount = r.redo; undoLabel = r.undoLabel; redoLabel = r.redoLabel
    }
    function doc() {                           // lo que se guarda, sin los borradores del laboratorio
        var d = pj.snapshot()
        d.tracks = d.tracks.filter(function (t) { var x = sq.trackOf(t.uid); return !t.lost && (!x || !x.lab) })
        return d
    }
    function reset() {
        wait.stop()
        seen = rev
        if (!studio.engineOk) return
        var r = studio.call("historyReset", JSON.stringify(doc()))
        if (r.ok) take(r)
    }
    // Apunta lo que haya cambiado; devuelve si era una edición
    function flush(label) {
        if (!pending) return false
        if (blocked()) { wait.restart(); return false }
        wait.stop()
        seen = rev
        var r = studio.call("historyCapture", JSON.stringify(doc()), label || "", pj.file || pj.songTarget, pj.name)
        if (!r.ok) { studio.toast(r.error); return false }
        take(r)
        return r.changed
    }
    function undo() { return go(true) }
    function redo() { return go(false) }
    function go(back) {
        flush()
        if (blocked()) return false
        if (back && undoLabel === studio.mixer.mixLabel && studio.mixer.undoSnap) return undoMix()
        var r = studio.call("historyStep", back)
        if (!r.ok) { studio.toast(r.error); return false }
        if (!r.step) return false
        applying = true
        var map = ({})
        try { map = apply(r.step.doc, r.step.plan) }
        catch (e) { studio.toast("Deshacer: " + e) }
        settle(map)
        studio.toast((back ? "Deshecho: " : "Rehecho: ") + r.step.label)
        return true
    }
    // La mezcla automática se deshace como un bloque (A/B y reglajes incluidos)
    function undoMix() {
        applying = true
        var ok = studio.mixer.undoMix()
        if (ok) studio.call("historyStep", true)
        settle({})
        return ok
    }
    function settle(map) {
        applying = false
        studio.midiMap.remap(map)
        seen = rev
        wait.stop()
        var s = studio.call("historySettle", JSON.stringify(doc()), JSON.stringify(map), pj.file || pj.songTarget, pj.name)
        if (s.ok) take(s); else studio.toast(s.error)
        studio.dirty = true
    }

    function apply(d, plan) {
        var s = studio, map = ({}), byUid = ({})
        d.tracks.forEach(function (t) { byUid[t.uid] = t })
        var sel = s.tracks[s.selected] ? s.tracks[s.selected].uid : ""
        function id(u) { var t = sq.trackOf(map[u] || u); return t ? t.id : undefined }
        function touched(u, k) { return plan.add.indexOf(u) >= 0 || (plan.changed[u] || []).indexOf(k) >= 0 }
        var tempo = plan.globals.indexOf("bpm") >= 0
        if (tempo) {                           // el tempo arrastra curvas y clips: se vuelven a poner
            global("bpm", d, id)
            d.tracks.forEach(function (t) {
                if (plan.add.indexOf(t.uid) >= 0) return
                var f = ["trackAuto", "aclips"].filter(function (k) { return t[k] })
                if ((t.fx || []).length) f.push("fx")
                if (f.length) plan.changed[t.uid] = (plan.changed[t.uid] || []).concat(f)
            })
            ;["bus_fx", "master_fx"].forEach(function (k) { if (plan.globals.indexOf(k) < 0) plan.globals.push(k) })
        }
        plan.remove.forEach(function (u) { var i = sq.indexOf(u); if (i >= 0) s.removeTrackAt(i) })
        plan.add.forEach(function (u) { var r = pj.loadTrack(byUid[u]); if (r.uid) map[u] = r.uid })
        for (var c in plan.changed) change(c, byUid[c], plan.changed[c])
        // lo que apunta a otras pistas, con todas puestas
        plan.add.concat(Object.keys(plan.changed)).forEach(function (u) {
            var t = byUid[u], here = map[u] || u
            if (touched(u, "sends")) sends(id(u), t.sends || [], id)
            if (touched(u, "folder")) sq.replace(here, { folder: t.folder ? map[t.folder] || t.folder : "" })
            if (touched(u, "fx")) keys(id(u), t.fx || [], id)
        })
        plan.globals.forEach(function (k) { if (k !== "bpm") global(k, d, id) })
        if (plan.globals.indexOf("master_fx") >= 0) keys(0, d.master_fx || [], id)
        if (plan.globals.indexOf("bus_fx") >= 0) keys(s.mixer.busId, d.bus_fx || [], id)
        // las demás pistas vuelven a apuntar a lo que regresó (cadena lateral, carpeta)
        if (plan.add.length) d.tracks.forEach(function (t) {
            if (plan.add.indexOf(t.uid) >= 0) return
            if (t.folder && map[t.folder]) sq.replace(t.uid, { folder: map[t.folder] })
            if ((t.fx || []).some(function (f) { return f.keyFrom && map[f.keyFrom] })) {
                var f = s.call("fxApply", id(t.uid), JSON.stringify(t.fx))
                if (f.ok) keys(id(t.uid), t.fx, id)
            }
        })
        plan.add.concat(Object.keys(plan.changed)).forEach(function (u) { if (byUid[u].frozen && id(u) >= 0) freeze(map[u] || u, true) })
        var pos = ({})
        plan.order.forEach(function (u, i) { pos[map[u] || u] = i })
        s.tracks = s.tracks.slice().sort(function (a, b) {
            return (pos[a.uid] === undefined ? 1e6 : pos[a.uid]) - (pos[b.uid] === undefined ? 1e6 : pos[b.uid]) })
        var si = sq.indexOf(sel)
        s.selected = si >= 0 ? si : Math.min(s.selected, s.tracks.length - 1)
        s.arrangeView.clipSel = 0
        s.syncTrackStates()
        s.refreshRacks()
        s.fxCountChanged()
        return map
    }
    function freeze(uid, on) {
        var t = sq.trackOf(uid); if (!t) return
        var z = studio.call("trackFreeze", t.id, on)
        if (z.ok) sq.replace(uid, { frozen: on }); else studio.toast(z.error)
    }
    function change(uid, d, fields) {
        var s = studio, t = sq.trackOf(uid)
        if (!t) return
        var has = function (k) { return fields.indexOf(k) >= 0 }
        if (t.frozen) freeze(uid, false)
        var ch = ({}), def = { name: d.name, mute: false, solo: false, color: "", takes: [], take: 0, fold: false, gen: null,
                               cfg: ({}), roll: ({}), pat: ({}), clips: [], midi: null, midiSrc: "" }
        for (var k in def) if (has(k)) ch[k] = d[k] === undefined ? def[k] : d[k]
        if (Object.keys(ch).length) sq.replace(uid, ch)
        if (sq.isSynth(t) && ["cfg", "roll", "pat", "clips", "midi"].some(has)) sq.update(uid)
        if (has("vol") || has("pan")) s.setTrackMixUid(uid, d.vol === undefined ? 70 : d.vol, d.pan === undefined ? 50 : d.pan)
        if (t.id < 0) return
        if (has("path") || has("aclips") || has("start")) {
            var r = { ok: true }
            if (d.path && t.type === "voz" && !t.len) {
                r = s.call("setTrackAudio", t.id, d.path, d.start || 0)
                if (r.ok) {
                    sq.replace(uid, { len: r.track.length_seconds, peaks: r.track.peaks })
                    s.mixer.unlinkTrack(t.id); s.mixer.linkTrack(r.track)
                }
            }
            if (r.ok && (t.type === "audio" || t.type === "voz"))
                r = s.call("clipEdit", t.id, JSON.stringify({ op: "set", clips: d.aclips || [], source: has("path") ? d.path || "" : "" }))
            if (!r.ok) s.toast(r.error)
            else if (r.clips) {
                var a = { aclips: r.clips }
                if (has("start")) a.start = d.start || 0
                if (r.peaks) a.peaks = r.peaks
                sq.replace(uid, a)
            }
        }
        if (has("fx")) { var f = s.call("fxApply", t.id, JSON.stringify(d.fx || [])); if (!f.ok) s.toast(f.error) }
        if (has("trackAuto")) ["volume", "pan"].forEach(function (p) { s.call("trackAutoSet", t.id, p, JSON.stringify((d.trackAuto || {})[p] || [])) })
        if (has("out")) s.setTrackOut(uid, d.out || "", true)
        if (has("autoMode")) s.call("autoMode", t.id, d.autoMode || "read")
        if (has("mix")) { var it = s.mixer.itemOfTrack(t.id); if (it && d.mix) { it.kind = d.mix.kind; it.role = d.mix.role; s.mixer.touch() } }
    }
    function sends(tid, list, id) {
        if (tid === undefined || tid < 0) return
        var now = studio.call("sendList", tid), keep = ({})
        list.forEach(function (e) {
            var to = id(e.to); if (to === undefined) return
            keep[to] = true
            studio.call("sendSet", tid, to, e.db, !!e.pre)
        })
        if (now.ok) now.sends.forEach(function (e) { if (!keep[e.aux]) studio.call("sendSet", tid, e.aux, -100, false) })
    }
    function keys(tid, chain, id) {            // cadena lateral de cada efecto (0 = su propia señal)
        if (tid === undefined || tid < 0) return
        var now = studio.call("fxList", tid)
        chain.forEach(function (fx, i) {
            var want = fx.keyFrom ? id(fx.keyFrom) : 0, e = now.ok ? now.chain[i] : null
            if (want === undefined || (e && (e.sidechain || 0) === want) || (!e && !want)) return
            var k = studio.call("fxSidechainRestore", tid, i, want)
            if (!k.ok && want) studio.toast(k.error)
        })
    }
    function global(k, d, id) {
        var s = studio, m = d.master || {}
        if (k === "bpm") s.applyTempo(d.bpm || 96)
        else if (k === "click") s.setClick(!!d.click.on, d.click.vol)
        else if (k === "loop") s.setLoop(!!d.loop.on, d.loop.start || 0, d.loop.end || 0, true)
        else if (k === "songKey") s.setSongKey(d.songKey.key || "", d.songKey.scale || "", true)
        else if (k === "chords") s.chords = d.chords || []
        else if (k === "meter") s.setMeter(d.meter || 4)
        else if (k === "midiMap") s.midiMap.set(d.midiMap)
        else if (k === "markers") s.markers = d.markers || []
        else if (k === "sus") sq.sus = !!d.sus
        else if (k === "hidden") { for (var h in d.hidden) s.setHidden(h, !!d.hidden[h]) }
        else if (k === "master") { s.setMaster(m.pos); s.setMasterProcessing(m.drive, m.tone, m.limiter) }
        else if (k === "master_ceiling") s.call("setMasterCeiling", d.master_ceiling)
        else if (k === "master_fx") { var f = s.call("fxApply", 0, JSON.stringify(d.master_fx || [])); if (!f.ok) s.toast(f.error) }
        else if (k === "bus_fx") { var bf = s.call("fxApply", s.mixer.busId, JSON.stringify(d.bus_fx || [])); if (!bf.ok) s.toast(bf.error) }
        else if (k === "busPos") s.setBus(d.busPos === undefined ? 70 : d.busPos)
        else if (k === "masterVersions") s.mixer.versions = d.masterVersions || []
        else if (k === "versionSel") { s.mixer.versionSel = d.versionSel === undefined ? -1 : d.versionSel
                                       s.mixer.masterStats = d.versionSel >= 0 && d.masterVersions[d.versionSel] ? d.masterVersions[d.versionSel].stats : null }
        else if (k === "vcas") {
            s.vcas.forEach(function (v) { s.call("vcaRemove", v.id) }); s.vcas = []
            pj.loadVcas(d.vcas, id)
        }
        else if (k === "ai") pj.loadAi(d.ai)
    }
}
