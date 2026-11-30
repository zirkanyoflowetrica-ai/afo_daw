import QtQuick

// Tutorial de todo (Navegador › Tutorial, allforone/lecciones.py): capítulos de módulos, instrumentos y efectos.
// Se prueba sobre el proyecto abierto y, al quitar la prueba, vuelve como estaba.
QtObject {
    id: les
    property var studio
    property var tut
    readonly property var sq: studio ? studio.seq : null
    property var chapters: []
    property var verdicts: ({})                 // id → { ok, note, when }
    property string chapter: ""                 // "" = «Tu primera canción»
    property var trying: null                   // lo que suena ahora: { id, kind, track, fx, uid, on, loop, solo }
    readonly property var current: { for (var i = 0; i < chapters.length; i++) if (chapters[i].id === chapter) return chapters[i]; return null }
    readonly property int total: chapters.reduce(function (n, c) { return n + c.lessons.length }, 0)
    readonly property int heard: chapters.reduce(function (n, c) { return n + heardIn(c) }, 0)
    function heardIn(c) { return c.lessons.filter(function (x) { return !!verdicts[x.id] }).length }

    function load() {
        if (chapters.length) return true
        var r = studio.call("lessons", JSON.stringify(sq.insts))
        if (!r.ok) { studio.toast(r.error); return false }
        chapters = r.chapters; verdicts = r.verdicts
        return true
    }
    function judge(id, ok, note) {              // ok: 1 bien, 0 falla, -1 sin responder
        var r = studio.call("lessonVerdict", id, ok, note || "")
        if (r.ok) verdicts = r.verdicts; else studio.toast(r.error)
        return r.ok
    }
    function report() {
        var r = studio.call("lessonReport", JSON.stringify(sq.insts), "")
        if (r.ok && r.path) studio.toast("Lista guardada"); else if (!r.ok) studio.toast(r.error)
        return r.ok
    }

    // La pista donde se oye: la del proyecto y, si no está, la del tutorial
    function source(src) {
        if (src === "master") return { id: 0, uid: "" }
        var t = studio.tracks.filter(function (x) {
            if (src === "voz") return (x.type === "voz" && x.len > 0) || (!!x.gen && x.gen.kind === "part" && (x.gen.cfg || {}).part === tut.sung)
            if (src === "drums") return x.type === "drum" && tut.notes(x) > 0
            return x.type === "inst" && x.name === tut.song.tracks[src].name && tut.notes(x) > 0
        })[0]
        if (!t && src !== "voz") { tut.add([src]); t = studio.tracks[studio.tracks.length - 1] }
        return t ? { id: t.id, uid: t.uid } : null
    }
    function span(src) {                        // dónde suena esa pista en la canción del tutorial (compases)
        return src === "lead" ? [0, 4] : src === "voz" ? [4, 12] : [12, 16]
    }
    function solo(uid, on) {
        var t = sq.trackOf(uid)
        if (t && !!t.solo !== on) studio.toggleTrackFlag(uid, "solo")
    }
    function tryIt(l) {
        if (!load() || !tut.load()) return false
        if (!studio.engineOk) { studio.toast("Motor nativo no disponible"); return false }
        if (tut.busy || sq.recording) { studio.toast("Espera a que acabe lo que está en marcha"); return false }
        stopTry(false)
        var lp = studio.loop, s = { id: l.id, kind: l.kind, on: true, fx: -1, track: -1, uid: "", made: false, solo: false,
                                    loop: { on: lp.on, start: lp.start, end: lp.end } }
        if (!studio.tracks.length) studio.applyTempo(tut.song.bpm)
        if (l.kind === "inst") {
            var p = tut.song.tracks[l.phrase]
            sq.addMidiTracks([{ type: "inst", name: l.title, midi: p.midi, voice: l.voice }], "", "Tutorial")
            var t = studio.tracks[studio.tracks.length - 1]
            s.uid = t.uid; s.track = t.id; s.made = true
            studio.goTo("inst")
        } else {
            if (l.src === "master" && !studio.tracks.length) ["drums", "bass", "chords", "pad"].forEach(function (k) { les.source(k) })
            var src = source(l.src)
            if (!src) { studio.toast("Falta una voz: grábala o abre la canción terminada"); return false }
            var r = studio.call("fxAdd", src.id, l.key, -1)
            if (!r.ok) { studio.toast(r.error); return false }
            s.fx = r.effect.id; s.track = src.id; s.uid = src.uid
            if (l.preset) { var pr = studio.call("fxApplyPreset", s.fx, l.preset); if (!pr.ok) studio.toast(pr.error) }
            if (l.side) { var k = source(l.side); if (k) studio.call("fxSidechain", s.fx, k.id) }
            studio.rackTrack = src.id
            studio.goTo("fx"); studio.refreshRacks()
            if (studio.fxBody) studio.fxBody.sel = s.fx
        }
        if (s.uid && !l.side) { s.solo = !sq.trackOf(s.uid).solo; solo(s.uid, true) }
        var bar = 240 / studio.bpm, b = span(l.kind === "inst" ? l.phrase : l.src)
        studio.setLoop(true, b[0] * bar, b[1] * bar, true)
        studio.call("seek", b[0] * bar)
        if (!studio.playing) studio.call("togglePlay")
        trying = s
        return true
    }
    function toggle() {                         // con y sin el efecto, sin parar
        if (!trying || trying.fx < 0) return
        var r = studio.call("fxEnable", trying.fx, !trying.on)
        if (!r.ok) { studio.toast(r.error); return }
        trying = Object.assign({}, trying, { on: !trying.on })
        studio.refreshRacks()
    }
    // Se acaba la prueba. keep: el efecto o el instrumento se queda en tu proyecto
    function stopTry(keep) {
        var s = trying
        if (!s) return
        trying = null
        if (studio.playing) studio.call("togglePlay")
        if (s.solo) solo(s.uid, false)
        studio.setLoop(s.loop.on, s.loop.start, s.loop.end, true)
        if (keep) { if (s.fx >= 0 && !s.on) studio.call("fxEnable", s.fx, true) }
        else if (s.made) { var i = sq.indexOf(s.uid); if (i >= 0) studio.removeTrackAt(i) }
        else if (s.fx >= 0) studio.call("fxRemove", s.fx, s.track)
        studio.refreshRacks()
    }
    function showIt(l) {
        if (!load()) return
        if (l.go.indexOf("orden:") === 0) studio.runAction(l.go.slice(6))
        else { if (studio.view === "home") studio.view = "arrange"; studio.goTo(l.go) }
        if (l.show) { tut.pointLater.name = l.show; tut.pointLater.restart() }
    }
    property Connections watch: Connections {   // otro proyecto: la prueba ya no existe
        target: les.studio ? les.studio.project : null
        function onLoadingChanged() { if (les.studio.project.loading) les.trying = null }
    }
}
