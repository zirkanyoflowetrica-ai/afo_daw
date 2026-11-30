import QtQuick
import "midimap.js" as MM

// «Aprender control MIDI» (ALFA-13): una perilla, un fader o un pad del controlador mueve un control del programa.
// Se aprende moviendo primero el control en pantalla y luego el del controlador. Se guarda en el proyecto.
// Al mover el del controlador, el de pantalla espera a que pase por su valor: no hay saltos.
QtObject {
    id: mm
    property var studio
    readonly property var sq: studio ? studio.seq : null
    property bool learning: false
    property var touched: null                  // lo último movido en pantalla mientras se aprende
    property var map: []                        // [{ ch, cc, to: { kind, uid, index, key, param, act } }]
    property bool applying: false
    property var last: ({})                     // "ch:cc" → último valor recibido
    property var sent: ({})                     // "ch:cc" → posición 0..1 que se puso
    property var held: ({})                     // uid → hay que soltar la automatización
    property int devices: 0

    function open() {
        if (!studio.engineOk) return
        var r = studio.call("midiControls")
        devices = r.ok ? r.devices : 0
    }
    function start() { open(); touched = null; learning = true }
    function stop() { learning = false; touched = null }
    function set(list) { map = list || []; last = ({}); sent = ({}); if (map.length) open() }
    function remap(m) {                         // las pistas se rehicieron con otro uid
        if (map.some(function (x) { return x.to.uid && m[x.to.uid] }))
            map = map.map(function (x) { return x.to.uid && m[x.to.uid] ? Object.assign({}, x, { to: Object.assign({}, x.to, { uid: m[x.to.uid] }) }) : x })
    }
    function remove(i) { map = map.filter(function (x, n) { return n !== i }); studio.markDirty() }

    function touch(to) { if (learning && !applying && !studio.project.loading) touched = to }
    function name(to) {
        if (to.kind === "master") return "Volumen del master"
        if (to.kind === "act") { var a = studio.actionsReg.filter(function (x) { return x.id === to.act })[0]; return a ? a.label : to.act }
        var t = to.uid ? sq.trackOf(to.uid) : { name: "Master" }
        if (!t) return "Pista quitada"
        if (to.kind === "vol") return "Volumen de " + t.name
        if (to.kind === "pan") return "Paneo de " + t.name
        var d = studio.rackType(to.key), p = d ? d.params.filter(function (x) { return x.id === to.param })[0] : null
        return (d ? d.name.replace("AFO ", "") : to.key) + " · " + (p ? p.name : to.param) + " · " + t.name
    }

    // Lo que movió el controlador desde la última lectura: [[canal, control, valor], …]
    function feed(list) {
        list.forEach(function (e) {
            if (learning && touched) { learn(e[0], e[1]); last[e[0] + ":" + e[1]] = e[2]; return }
            map.forEach(function (x) { if (x.ch === e[0] && x.cc === e[1]) apply(x, e[2]) })
            last[e[0] + ":" + e[1]] = e[2]
        })
    }
    function learn(ch, cc) {
        var to = touched
        var rest = map.filter(function (x) { return !(x.ch === ch && x.cc === cc) && !MM.same(x.to, to) })
        map = rest.concat([{ ch: ch, cc: cc, to: to }])
        touched = null
        sent = ({})
        studio.markDirty()
        studio.toast("Control " + cc + " → " + name(to))
    }
    function apply(x, v) {
        var k = x.ch + ":" + x.cc, was = last[k]
        if (x.to.kind === "act") {
            if (v >= 64 && (was === undefined || was < 64)) studio.runAction(x.to.act)
            return
        }
        var tg = target(x.to)
        if (!tg) return
        var id = k + JSON.stringify(x.to)
        if (!MM.takes(tg.pos, v / 127, was === undefined ? -1 : was / 127, sent[id])) return
        applying = true
        try { tg.set(v / 127) } finally { applying = false }
        sent[id] = v / 127
        if (x.to.uid && x.to.kind !== "fx") { held[x.to.uid] = true; release.restart() }
    }
    // Dónde está un control (0..1) y cómo moverlo; null si ya no existe
    function target(to) {
        if (to.kind === "master") return { pos: studio.masterPos / 100, set: function (v) { studio.setMaster(Math.round(v * 100)) } }
        var t = to.uid ? sq.trackOf(to.uid) : null
        if (to.uid && !t) return null
        if (to.kind === "vol") return { pos: (t.vol === undefined ? 70 : t.vol) / 100, set: function (v) { studio.setTrackMixUid(to.uid, v * 100, t.pan === undefined ? 50 : t.pan) } }
        if (to.kind === "pan") return { pos: (t.pan === undefined ? 50 : t.pan) / 100, set: function (v) { studio.setTrackMixUid(to.uid, t.vol === undefined ? 70 : t.vol, Math.round(v * 100)) } }
        var tid = t ? t.id : 0
        var r = studio.call("fxList", tid)
        var e = r.ok ? r.chain[to.index] : null
        if (!e || e.key !== to.key) return null
        return studio.rackParam(tid, e, to.param)
    }
    property Timer release: Timer {             // fin del gesto: la automatización en Touch vuelve a su curva
        interval: 600
        onTriggered: { for (var u in mm.held) mm.studio.trackRelease(u); mm.held = ({}) }
    }
}
