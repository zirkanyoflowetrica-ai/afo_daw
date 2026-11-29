import QtQuick

// Tutorial «Tu primera canción» (Navegador › Tutorial, docs/TUTORIAL.md): se hace en la ventana de
// verdad, no en una copia. Cada paso sabe si está hecho mirando el proyecto, «Muéstrame» lleva al control
// que lo hace y «Hazlo por mí» usa la misma función que ese control.
QtObject {
    id: tut
    property var studio
    readonly property var sq: studio ? studio.seq : null
    readonly property var mx: studio ? studio.mixer : null
    property var song: null                     // allforone/tutorial.py (notas, secciones y letra)
    property string example: ""                 // la canción terminada que viene con el programa, si está
    property bool played: false                 // ya se escuchó (paso «Escúchala»)
    readonly property string sung: "Voz cantada"

    function load() {
        if (song) return true
        var r = studio.call("tutorialSong")
        if (!r.ok) { studio.toast(r.error); return false }
        song = r.song; example = r.example
        return true
    }
    function notes(t) { return (t.midi && t.midi.length) || Object.keys(t.roll || {}).length || Object.keys(t.pat || {}).length }
    function has(f) { return !!studio && studio.tracks.some(f) }
    function inst(list) { return has(function (t) { return t.type === "inst" && notes(t) > 0 && list.indexOf((t.cfg || {}).v || 0) >= 0 }) }

    readonly property var steps: [
        { id: "nuevo", icon: "tiempo", title: "Proyecto, tempo y tono", show: "songKey", doText: "Empezar proyecto vacío",
          confirm: "¿Vaciar el proyecto?",
          text: "Escribe 92 en Tempo y elige La menor en Tono.", more: "El metrónomo, la rejilla y la IA usan el tempo y el tono. En Inicio (F4), «Proyecto suelto» abre uno vacío." },
        { id: "bateria", icon: "drum", title: "Batería", show: "arrNewTrack", doText: "Poner la batería",
          text: "+ Pista › Batería. Cada casilla es un golpe.", more: "La del tutorial entra en la estrofa y crece en el estribillo." },
        { id: "bajo", icon: "bajo", title: "Bajo", show: "arrNewTrack", doText: "Poner el bajo",
          text: "+ Pista › Instrumento › Bajo sintético.", more: "Las notas se escriben en el Piano roll: La, Fa, Do y Sol, una por compás." },
        { id: "acordes", icon: "piano", title: "Piano y melodía", show: "arrNewTrack", doText: "Poner piano, pad y campanas",
          text: "Piano para los acordes, pad y campanas.", more: "El pad llena el estribillo; las campanas tocan donde no canta nadie." },
        { id: "secciones", icon: "seccion", title: "Secciones", show: "arrRuler", doText: "Marcar las secciones",
          text: "Intro, Estrofa, Estribillo y Final en la regla.", more: "Sirven para saltar (coma y punto), repetir un trozo (Ctrl+L) y decirle a la IA dónde tocar. Editar › Analizar el proyecto las busca." },
        { id: "voz", icon: "voz", title: "Voz cantada", show: "partGen", doText: "Cantar la letra con IA",
          text: "+ Pista › Capas › Voz cantada, con su letra.", more: "La IA escucha tu canción y la canta encima, en tu equipo. ¿Prefieres tu voz? + Pista › Voz y graba." },
        { id: "capas", icon: "capas", title: "Capas con IA", show: "layerPlan", doText: "Tocar las capas",
          text: "+ Pista › Capas › Plan: una capa por sección.", more: "Sintetizador, guitarra, cuerdas, percusión y maderas en audio: cada una escucha las anteriores, entra en su sección y se mueve (filtro, paneo, volumen). En el Inspector: a tiempo, en tono y nivel." },
        { id: "escucha", icon: "cancion", title: "Escúchala", show: "playBtn", doText: "Reproducir",
          text: "Espacio suena y pausa · L repite · S y M por pista.", more: "Clic en la regla mueve el cursor. S deja sola la pista y M la silencia." },
        { id: "mezcla", icon: "nivel", title: "Mezcla automática", show: "mixAutoBtn", doText: "Mezclar",
          text: "Mezclador (F6) › Mezcla automática…", more: "Pone fader, paneo y efectos en cada tira. Se cambia a mano; A/B compara y Ctrl+Z la deshace." },
        { id: "master", icon: "sinte", title: "Master automático", show: "masterIaRun", doText: "Masterizar",
          text: "Master › Efectos › Master automático.", more: "Mide la canción y pone su cadena hasta la sonoridad del objetivo. Cada intento queda como versión en Inspector › Master." },
        { id: "guardar", icon: "bajar", title: "Guarda y exporta", show: "menu_Archivo", doText: "Guardar proyecto…",
          text: "Ctrl+S guarda · Archivo › Exportar mezcla…", more: "El proyecto (.afo) se sigue otro día; el WAV sale con el master, listo para compartir." }
    ]
    // Cada paso, hecho o no: sale del proyecto, no de haber pulsado aquí
    readonly property var done: !studio || !sq || !mx ? ({}) : ({
        nuevo: studio.bpm === 92 && studio.songKey.key === "A" && String(studio.songKey.scale).indexOf("Menor") === 0,
        bateria: has(function (t) { return t.type === "drum" && notes(t) > 0 }),
        bajo: inst([1, 8]),
        acordes: inst([0, 4, 5, 7]),
        secciones: studio.markers.length >= 3,
        voz: has(function (t) { return (t.type === "voz" && t.len > 0) || (!!t.gen && t.gen.kind === "part" && (t.gen.cfg || {}).part === sung) }),
        capas: !sq.layersBusy && studio.tracks.filter(function (t) { return !!t.gen && t.gen.kind === "part" && (t.gen.cfg || {}).part !== sung }).length >= 3,
        escucha: played,
        mezcla: mx.runs > 0,
        master: !!mx.masterStats || mx.versions.some(function (v) { return v.kind === "auto" }),
        guardar: !!studio.project.file && !studio.dirty && studio.tracks.length > 0
    })
    readonly property int count: steps.filter(function (s) { return !!done[s.id] }).length
    readonly property string next: { for (var i = 0; i < steps.length; i++) if (!done[steps[i].id]) return steps[i].id; return "" }
    readonly property bool busy: !!sq && !!mx && (sq.generating || sq.layersBusy || mx.busy || mx.mastering)

    function add(keys) {
        sq.addMidiTracks(keys.map(function (k) { var t = song.tracks[k]; return { type: t.type, name: t.name, midi: t.midi, voice: t.v } }), "", "Tutorial")
        studio.arrangeView.fitAll()
    }
    function sections() {
        var bar = 240 / song.bpm, s = song.sections, out = []
        for (var i = 0; i < s.length; i++)
            out.push({ start: s[i].bar * bar, end: (i + 1 < s.length ? s[i + 1].bar : song.bars) * bar, label: s[i].name })
        studio.arrangeView.pushSong()
        studio.setSongInfo(studio.chords, out, null)
    }
    function voice() { return { part: sung, lyrics: song.lyrics, prompt: song.voicePrompt, style: "Libre", motion: "fijo", span: "todo", seed: 1 } }
    function layers() {
        var bar = 240 / studio.bpm, s = song.sections
        return song.layers.map(function (l) {
            var i = s.findIndex(function (x) { return x.name === l.section })
            var rg = [s[i].bar * bar, (i + 1 < s.length ? s[i + 1].bar : song.bars) * bar]
            return { part: l.part, motion: l.motion, prompt: l.prompt, lyrics: "", style: "Libre", seed: l.seed, range: rg, spanName: l.section }
        })
    }
    function doStep(id) {
        if (!load() || busy) return false
        if (!studio.engineOk) { studio.toast("Motor nativo no disponible"); return false }
        if (id === "nuevo") {
            studio.project.newLoose()
            studio.applyTempo(song.bpm); studio.setSongKey("A", "Menor natural"); studio.setSongInfo([], [], null)
            mx.runs = 0; mx.masterStats = null; mx.versions = []; mx.versionSel = -1
            played = false; studio.view = "arrange"
        }
        else if (id === "bateria") { studio.view = "arrange"; add(["drums"]) }
        else if (id === "bajo") { studio.view = "arrange"; add(["bass"]) }
        else if (id === "acordes") { studio.view = "arrange"; add(["chords", "pad", "lead"]) }
        else if (id === "secciones") { studio.view = "arrange"; sections() }
        else if (id === "voz") { sq.genUid = ""; sq.addLayers([voice()]) }
        else if (id === "capas") { sq.genUid = ""; studio.view = "arrange"; sq.addLayers(layers()) }
        else if (id === "escucha") { if (!studio.playing) studio.call("togglePlay") }
        else if (id === "mezcla") { studio.view = "mixer"; mx.mix(false) }
        else if (id === "master") { studio.goTo("fxm"); mx.masterAuto(mx.masterSel) }
        else if (id === "guardar") studio.project.save(false)
        else return false
        return true
    }
    // «Muéstrame»: abre donde se hace y señala el control
    function showStep(id) {
        if (!load()) return
        var s = steps.filter(function (x) { return x.id === id })[0]
        if (["nuevo", "bateria", "bajo", "acordes", "secciones"].indexOf(id) >= 0) studio.view = "arrange"
        if (id === "voz" || id === "capas") { if (id === "voz") { var v = voice(); delete v.seed; sq.draftLayer = v }; sq.genUid = ""; studio.newTrack("layer") }
        if (id === "mezcla") studio.view = "mixer"
        if (id === "master") studio.goTo("fxm")
        pointLater.name = s.show; pointLater.restart()
    }
    // La canción terminada se abre como copia: guardar pide un sitio y la del programa no se toca
    function openExample() {
        if (!load() || !example) return false
        if (!studio.project.open(example)) return false
        studio.project.file = ""; studio.project.name = "Tu primera canción (ejemplo)"; studio.project.where = ({})
        studio.view = "arrange"
        return true
    }
    property Timer pointLater: Timer {           // el sitio recién abierto tarda un fotograma en colocarse
        property string name: ""
        interval: 250
        onTriggered: tut.studio.pointAt(name)
    }
    property Connections watch: Connections {
        target: tut.studio
        function onPlayingChanged() { if (tut.studio.playing && tut.studio.tracks.length) tut.played = true }
    }
}
