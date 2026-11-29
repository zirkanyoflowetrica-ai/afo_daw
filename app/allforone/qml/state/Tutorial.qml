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
        { id: "nuevo", title: "Proyecto, tempo y tono", show: "songKey", doText: "Empezar proyecto vacío",
          confirm: "¿Vaciar el proyecto?",
          text: "Una canción empieza por su tempo y su tonalidad: el metrónomo, la rejilla y la IA los usan. En Inicio (F4), «Proyecto suelto» abre uno vacío; arriba, en el centro, escribe 92 en Tempo y elige La menor en Tono." },
        { id: "bateria", title: "Batería", show: "arrNewTrack", doText: "Poner la batería",
          text: "«+ Pista» › Batería crea la pista; abajo, en el editor, cada casilla encendida es un golpe. La del tutorial entra en la estrofa y crece en el estribillo." },
        { id: "bajo", title: "Bajo", show: "arrNewTrack", doText: "Poner el bajo",
          text: "«+ Pista» › Instrumento y, abajo en Instrumento, «Bajo sintético». Las notas se escriben en el Piano roll: las raíces de La menor, Fa, Do y Sol, una por compás." },
        { id: "acordes", title: "Piano y melodía", show: "arrNewTrack", doText: "Poner piano, pad y campanas",
          text: "Otra pista de instrumento, con piano, para los acordes. El pad llena el estribillo y las campanas tocan la melodía donde no canta nadie." },
        { id: "secciones", title: "Secciones", show: "arrRuler", doText: "Marcar las secciones",
          text: "Intro, Estrofa, Estribillo y Final sobre la regla del Arreglo: sirven para saltar (coma y punto) y para repetir un trozo (Ctrl+L). Editar › Analizar el proyecto las busca en cualquier audio." },
        { id: "voz", title: "Voz cantada", show: "partGen", doText: "Cantar la letra con IA",
          text: "«+ Pista» › Generar con IA › Parte para el proyecto › Voz cantada: escribe la letra y la IA escucha tu canción y la canta encima, en tu equipo. ¿Prefieres tu voz? «+ Pista» › Voz y graba." },
        { id: "escucha", title: "Escúchala", show: "playBtn", doText: "Reproducir",
          text: "Espacio reproduce y pausa; clic en la regla mueve el cursor; L repite un tramo. En la cabecera de cada pista, S la deja sola y M la silencia." },
        { id: "mezcla", title: "Mezcla automática", show: "mixAutoBtn", doText: "Mezclar",
          text: "En el Mezclador (F6), «Mezcla automática…»: pone fader, paneo y efectos en cada tira, también en instrumentos y batería. Todo queda a la vista y se cambia a mano; A/B compara y Ctrl+Z la deshace." },
        { id: "master", title: "Master automático", show: "masterIaRun", doText: "Masterizar",
          text: "El master es un canal más. En sus Efectos, «Master automático» mide la canción y pone su cadena hasta la sonoridad del objetivo. Cada intento queda como versión en Inspector › Master." },
        { id: "guardar", title: "Guarda y exporta", show: "menu_Archivo", doText: "Guardar proyecto…",
          text: "Ctrl+S guarda el proyecto (.afo) para seguir otro día. Archivo › Exportar mezcla… escribe el WAV con el master, listo para compartir." }
    ]
    // Cada paso, hecho o no: sale del proyecto, no de haber pulsado aquí
    readonly property var done: !studio || !sq || !mx ? ({}) : ({
        nuevo: studio.bpm === 92 && studio.songKey.key === "A" && String(studio.songKey.scale).indexOf("Menor") === 0,
        bateria: has(function (t) { return t.type === "drum" && notes(t) > 0 }),
        bajo: inst([1, 8]),
        acordes: inst([0, 4, 5, 7]),
        secciones: studio.markers.length >= 3,
        voz: has(function (t) { return (t.type === "voz" && t.len > 0) || (!!t.gen && t.gen.kind === "part" && (t.gen.cfg || {}).part === sung) }),
        escucha: played,
        mezcla: mx.runs > 0,
        master: !!mx.masterStats || mx.versions.some(function (v) { return v.kind === "auto" }),
        guardar: !!studio.project.file && !studio.dirty && studio.tracks.length > 0
    })
    readonly property int count: steps.filter(function (s) { return !!done[s.id] }).length
    readonly property string next: { for (var i = 0; i < steps.length; i++) if (!done[steps[i].id]) return steps[i].id; return "" }
    readonly property bool busy: !!sq && !!mx && (sq.generating || mx.busy || mx.mastering)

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
    function draftVoice() {
        sq.draftIa = Object.assign({}, sq.draftIa, { part: sung, partLyrics: song.lyrics, partPrompt: song.voicePrompt, style: "Libre" })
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
        else if (id === "voz") { draftVoice(); sq.genUid = ""; sq.generatePart(1) }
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
        if (id === "voz") { draftVoice(); studio.newTrack("gen") }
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
