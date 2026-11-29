import QtQuick
import "../theme"
import "../controls"

// Afinador Pitch AT-60: interfaz del efecto nativo «tune» (AF-60, afinación en tiempo real en el motor).
// Pantalla con la nota que se canta, la aguja de desafinación y la corrección aplicada; gráfica de tono
// de los últimos segundos (detectado frente a destino); teclado con las notas de la escala.
// El Editor de tono (AF-64) ya no está aquí: es el modo «Tono» del editor de abajo (PitchEditor, F3).
// Abajo, cómo afina la mezcla automática al mezclar: Precisa (PSOLA, copia afinada) o En vivo (este AF-60).
Column {
    id: root
    property var mixer
    readonly property var studio: mixer ? mixer.studio : null
    readonly property var tn: mixer.tune
    width: parent ? parent.width : 620
    spacing: 8

    // --- pista y efecto ---
    property int trackId: -1
    property var fx: null                     // efecto «tune» de la pista (o null)
    property var desc: null                   // descripción del catálogo
    property var meters: []                   // [entrada, salida, nota, destino, corrección cents]
    property var hist: []                     // [[nota detectada, destino], …] de los últimos segundos
    readonly property int histLen: 240        // 8 s a 30 Hz
    readonly property var noteNames: ["Do", "Do#", "Re", "Re#", "Mi", "Fa", "Fa#", "Sol", "Sol#", "La", "La#", "Si"]
    readonly property var masks: [0xFFF, 0xAB5, 0x5AD, 0x9AD, 0x295, 0x4A9]
    readonly property var tracks: studio ? studio.tracks.filter(function (t) { return t.id >= 0 && t.type !== "aux" }) : []

    function pv(id) {
        if (!fx || !desc) return 0
        for (var i = 0; i < desc.params.length; i++) if (desc.params[i].id === id) return fx.values[i] !== undefined ? fx.values[i] : desc.params[i].def
        return 0
    }
    function pdesc(id) { if (desc) for (var i = 0; i < desc.params.length; i++) if (desc.params[i].id === id) return desc.params[i]; return null }
    function noteName(m) { if (m <= 0) return "—"; var n = Math.round(m); return noteNames[(n % 12 + 12) % 12] + (Math.floor(n / 12) - 1) }
    function inScale(pc) { var k = Math.round(pv("key")), s = Math.round(pv("scale")); return (masks[s] >> (((pc - k) % 12 + 12) % 12)) & 1 }
    function guessTrack() {
        var best = -1
        for (var i = 0; i < tracks.length && best < 0; i++) { var it = mixer.itemOfTrack(tracks[i].id); if (it && it.role === "P") best = tracks[i].id }
        for (var j = 0; j < tracks.length && best < 0; j++) if (/voz|vocal|voice/i.test(tracks[j].name)) best = tracks[j].id
        if (best < 0 && tracks.length) best = tracks[0].id
        return best
    }
    function load() {
        if (!studio || !studio.engineOk) { fx = null; return }
        if (!desc) { var c = studio.call("fxCatalog"); if (c.ok) desc = c.catalog.filter(function (d) { return d.key === "tune" })[0] || null }
        if (trackId < 0 || !tracks.some(function (t) { return t.id === trackId })) trackId = guessTrack()
        if (trackId < 0) { fx = null; return }
        var r = studio.call("fxList", trackId)
        fx = r.ok ? (r.chain.filter(function (e) { return e.key === "tune" })[0] || null) : null
    }
    function insert() {
        var r = studio.call("fxAdd", trackId, "tune", 0)           // primero de la cadena, como en un estudio
        if (!r.ok) { studio.toast(r.error); return }
        studio.fxCountChanged(); studio.dirty = true
        load()
        if (mixer.tune.confirmed) useAnalysis()
        studio.toast("Afinador insertado al principio de la cadena de «" + trackName() + "»")
    }
    function remove() {
        if (!fx) return
        var r = studio.call("fxRemove", fx.id, trackId)
        if (!r.ok) { studio.toast(r.error); return }
        studio.fxCountChanged(); studio.dirty = true; fx = null; hist = []
    }
    function setP(id, v) {
        if (!fx) return
        if (!studio.autoWrite("fx", fx.id, id, v)) studio.call("fxParam", fx.id, id, v)
        var vals = fx.values.slice()
        for (var i = 0; i < desc.params.length; i++) if (desc.params[i].id === id) vals[i] = v
        fx = Object.assign({}, fx, { values: vals }); studio.dirty = true
    }
    function releaseP(id) { if (fx) studio.autoRelease("fx", fx.id, id, pv(id)) }
    function trackName() { for (var i = 0; i < tracks.length; i++) if (tracks[i].id === trackId) return tracks[i].name; return "" }
    // Tonalidad del análisis de la mezcla automática (C… B, «Mayor»…) → parámetros del efecto
    function useAnalysis() {
        var src = mixer.tune.confirmed || mixer.tune
        var k = mixer.keys.indexOf(src.key)
        var sc = ({ "Cromatica": 0, "Mayor": 1, "Menor natural": 2, "Menor armonica": 3, "Pentatonica mayor": 4, "Pentatonica menor": 5 })[src.scale]
        if (k >= 0) setP("key", k)
        if (sc !== undefined) setP("scale", sc)
        studio.toast("Tonalidad aplicada al afinador: " + noteNames[Math.max(0, k)] + " " + (pdesc("scale") ? pdesc("scale").choices[sc || 0] : ""))
    }
    // Rango de 0..100 de la perilla ↔ valor con centro (como las perillas de Efectos)
    function toPos(p, v) {
        var x = (v - p.min) / Math.max(1e-9, p.max - p.min)
        if (p.centre > p.min && p.centre < p.max) x = Math.pow(Math.max(0, x), Math.log(0.5) / Math.log((p.centre - p.min) / (p.max - p.min)))
        return 100 * Math.max(0, Math.min(1, x))
    }
    function fromPos(p, pos) {
        var x = Math.max(0, Math.min(1, pos / 100))
        if (p.centre > p.min && p.centre < p.max) x = Math.pow(x, 1 / (Math.log(0.5) / Math.log((p.centre - p.min) / (p.max - p.min))))
        return p.min + x * (p.max - p.min)
    }

    onTrackIdChanged: { hist = []; load() }
    Component.onCompleted: load()
    Connections {
        target: root.studio
        function onFxRevChanged() { root.load() }
        function onTracksChanged() { Qt.callLater(root.load) }
        function onEngineOkChanged() { root.load() }
    }
    Timer {                                   // medidores del efecto: ~30 por segundo mientras suena
        interval: 33; repeat: true
        running: !!root.fx && !!root.studio && root.studio.playing && root.visible
        onTriggered: {
            var r = root.studio.call("fxMeters", root.fx.id)
            if (!r.ok) return
            root.meters = r.m
            var h = root.hist.slice(); h.push([r.m[2] || 0, r.m[3] || 0])
            if (h.length > root.histLen) h.splice(0, h.length - root.histLen)
            root.hist = h
        }
    }

    // ---------------- cabecera: pista ----------------
    Row {
        width: root.width; spacing: 8
        Text { anchors.verticalCenter: parent.verticalCenter; text: "Pista"; color: Theme.ink
               font.family: Theme.font; font.pixelSize: 13; font.weight: 700 }
        Select {
            width: 230
            options: root.tracks.map(function (t) { return t.name })
            current: root.trackName()
            onPicked: function (v) { for (var i = 0; i < root.tracks.length; i++) if (root.tracks[i].name === v) { root.trackId = root.tracks[i].id; break } }
        }
        NeoButton {
            visible: !root.fx && root.trackId >= 0
            text: "Insertar afinador"; color: Theme.accent; textColor: Theme.inkOnAccent
            tip: "Pone el afinador en tiempo real al principio de la cadena de esta pista"
            onClicked: root.insert()
        }
        NeoButton {
            visible: !!root.fx
            readonly property bool on: !!root.fx && root.fx.enabled
            text: on ? "Activo" : "Puenteado"; pressedState: on
            color: on ? Theme.accent : Theme.button; textColor: on ? Theme.inkOnAccent : Theme.ink
            tip: on ? "Clic: puentear (comparar con la voz sin afinar)" : "Clic: volver a afinar"
            onClicked: { root.studio.call("fxEnable", root.fx.id, !on); root.fx = Object.assign({}, root.fx, { enabled: !on }) }
        }
        NeoButton {
            visible: !!root.fx
            text: arming ? "¿Quitar?" : "Quitar"; confirm: "¿Quitar?"
            tip: "Quita el afinador de esta pista (segundo clic para confirmar)"
            onClicked: root.remove()
        }
    }

    Hint {
        visible: !root.studio || !root.studio.engineOk || root.trackId < 0 || !root.fx; width: root.width; color: Theme.ink
        icon: root.studio && root.studio.engineOk ? "tono" : "aviso"
        text: !root.studio || !root.studio.engineOk ? "Motor nativo no disponible" : root.trackId < 0 ? "Sin pistas" : "«" + root.trackName() + "» sin afinador"
        more: !root.studio || !root.studio.engineOk ? "El afinador corre en el motor." : root.trackId < 0 ? "Carga o graba una voz y elígela aquí." : "«Insertar afinador» lo pone al principio de su cadena; corrige mientras suena y al exportar."
    }

    Grid {
    id: two
    readonly property bool wide: root.width >= 1000
    readonly property real cw: wide ? Math.floor((root.width - 12) / 2) : root.width
    columns: wide ? 2 : 1; columnSpacing: 12; rowSpacing: root.spacing
    Column {
    width: two.cw; spacing: root.spacing
    // ---------------- pantalla ----------------
    Rectangle {
        id: screen
        width: two.cw; height: 168
        color: Theme.screen; border.width: Theme.border; border.color: Theme.line; radius: Theme.radius
        readonly property real det: root.meters.length > 2 ? root.meters[2] : 0
        readonly property real tgt: root.meters.length > 3 ? root.meters[3] : 0
        readonly property real corr: root.meters.length > 4 ? root.meters[4] : 0
        readonly property bool live: !!root.fx && root.studio && root.studio.playing && det > 0
        // nota cantada
        Column {
            x: 16; y: 12; width: 150
            Text { text: "NOTA"; color: Theme.lcdSoft; font.family: Theme.font; font.pixelSize: 11; font.weight: 700 }
            Text { text: screen.live ? root.noteName(screen.det) : "—"; color: Theme.lcd
                   font.family: Theme.font; font.pixelSize: 44; font.weight: 800 }
            Text { text: screen.live ? (((screen.det - Math.round(screen.det)) * 100 >= 0 ? "+" : "") + Math.round((screen.det - Math.round(screen.det)) * 100) + " cents") : (root.studio && root.studio.playing ? "sin voz" : "en pausa")
                   color: Theme.lcdSoft; font.family: Theme.font; font.pixelSize: 13; font.weight: 600 }
        }
        // aguja de desafinación: −50 … +50 cents respecto a la nota destino
        Item {
            id: needle
            x: 180; y: 16; width: parent.width - 180 - 160; height: 70
            readonly property real off: screen.live ? Math.max(-50, Math.min(50, (screen.det - screen.tgt) * 100)) : 0
            Repeater {
                model: 11
                Rectangle { required property int index
                            x: needle.width * index / 10 - 1; y: index === 5 ? 6 : 18; width: 2; height: index === 5 ? 40 : 18
                            color: index === 5 ? Theme.lcd : Qt.rgba(1, 1, 1, 0.35) }
            }
            Text { x: 0; y: 46; text: "−50"; color: Theme.lcdSoft; font.family: Theme.font; font.pixelSize: 11 }
            Text { anchors.horizontalCenter: parent.horizontalCenter; y: 46; text: "0"; color: Theme.lcdSoft; font.family: Theme.font; font.pixelSize: 11 }
            Text { anchors.right: parent.right; y: 46; text: "+50"; color: Theme.lcdSoft; font.family: Theme.font; font.pixelSize: 11 }
            Rectangle {
                width: 4; height: 44; y: 2; radius: 2; color: Theme.screenInk
                x: needle.width / 2 + needle.off / 50 * needle.width / 2 - 2
                visible: screen.live
                Behavior on x { NumberAnimation { duration: 60 } }
            }
        }
        // corrección aplicada
        Item {
            x: 180; y: 100; width: needle.width; height: 26
            Rectangle { y: 10; width: parent.width; height: 6; color: Qt.rgba(1, 1, 1, 0.12) }
            Rectangle {
                readonly property real c: Math.max(-100, Math.min(100, screen.corr)) / 100
                y: 10; height: 6; color: Theme.lcd
                x: parent.width / 2 + Math.min(0, c) * parent.width / 2; width: Math.abs(c) * parent.width / 2
            }
            Text { y: -8; text: "CORRECCIÓN"; color: Theme.lcdSoft; font.family: Theme.font; font.pixelSize: 11; font.weight: 700 }
        }
        Text { x: 180; y: 134; color: Theme.lcdSoft; font.family: Theme.font; font.pixelSize: 13; font.weight: 600
               text: (screen.corr >= 0 ? "+" : "") + Math.round(screen.corr) + " cents aplicados" }
        // nota destino
        Column {
            anchors.right: parent.right; anchors.rightMargin: 16; y: 12; width: 130
            Text { anchors.right: parent.right; text: "DESTINO"; color: Theme.lcdSoft; font.family: Theme.font; font.pixelSize: 11; font.weight: 700 }
            Text { anchors.right: parent.right; text: screen.live ? root.noteName(screen.tgt) : "—"; color: Theme.lcd
                   font.family: Theme.font; font.pixelSize: 44; font.weight: 800 }
            Text { anchors.right: parent.right; color: Theme.lcdSoft; font.family: Theme.font; font.pixelSize: 13; font.weight: 600
                   text: root.fx ? root.noteNames[Math.round(root.pv("key"))] + " " + (root.pdesc("scale") ? root.pdesc("scale").choices[Math.round(root.pv("scale"))] : "") : "" }
        }
    }

    // ---------------- gráfica de tono ----------------
    Rectangle {
        width: two.cw; height: 150
        color: Theme.screen; border.width: Theme.border; border.color: Theme.line; radius: Theme.radius
        Canvas {
            id: graph
            anchors.fill: parent; anchors.margins: 4
            property var h: root.hist
            property color k: Theme.lcd
            onHChanged: requestPaint(); onKChanged: requestPaint(); onWidthChanged: requestPaint()
            onPaint: {
                var ctx = getContext("2d"); ctx.reset()
                var pts = h.filter(function (q) { return q[0] > 0 })
                var lo = 1e9, hi = -1e9
                pts.forEach(function (q) { lo = Math.min(lo, q[0], q[1]); hi = Math.max(hi, q[0], q[1]) })
                if (!pts.length) { lo = 57; hi = 69 }
                var mid = Math.round((lo + hi) / 2), span = Math.max(12, Math.ceil(hi - lo) + 4)
                var top = mid + span / 2, bot = mid - span / 2
                var Y = function (m) { return height * (top - m) / (top - bot) }
                ctx.font = "11px sans-serif"
                for (var n = Math.ceil(bot); n <= Math.floor(top); n++) {      // filas de notas (las de la escala más claras)
                    var ins = root.fx ? root.inScale(n) : 1
                    ctx.fillStyle = ins ? "rgba(255,255,255,0.07)" : "rgba(0,0,0,0.0)"
                    ctx.fillRect(0, Y(n + 0.5), width, Y(n - 0.5) - Y(n + 0.5))
                    ctx.fillStyle = ins ? "rgba(255,255,255,0.55)" : "rgba(255,255,255,0.25)"
                    if ((n % 12 + 12) % 12 === 0 || (ins && Y(n - 1) - Y(n) >= 10)) ctx.fillText(root.noteName(n), 4, Y(n) + 4)
                }
                var dx = width / root.histLen, x0 = width - h.length * dx
                function line(idx, color, w) {
                    ctx.beginPath(); var pen = false
                    for (var i = 0; i < h.length; i++) {
                        var v = h[i][idx]
                        if (v <= 0) { pen = false; continue }
                        var x = x0 + i * dx, y = Y(v)
                        if (!pen) { ctx.moveTo(x, y); pen = true } else ctx.lineTo(x, y)
                    }
                    ctx.strokeStyle = color; ctx.lineWidth = w; ctx.stroke()
                }
                ctx.globalAlpha = 0.55; line(1, String(k), 5)     // destino (nota de la escala), banda ancha
                ctx.globalAlpha = 1.0; line(0, String(Theme.screenInk), 2)       // lo que se canta
            }
        }
        Text { anchors.right: parent.right; anchors.rightMargin: 8; y: 6
               text: "blanco: voz · color: escala"
               color: Theme.lcdSoft; font.family: Theme.font; font.pixelSize: 11 }
        Text { anchors.centerIn: parent; visible: !root.hist.some(function (q) { return q[0] > 0 })
               text: !root.fx ? "Sin afinador en la pista"
                     : root.hist.length && root.studio.playing ? "Sin voz en este tramo"
                     : "Pulsa Reproducir"
               color: Theme.lcdSoft; font.family: Theme.font; font.pixelSize: 13 }
    }

    }
    Column {
    width: two.cw; spacing: root.spacing
    // ---------------- teclado de la escala ----------------
    Row {
        id: keysRow
        width: two.cw; height: 44; spacing: 3
        Repeater {
            model: 12
            Rectangle {
                required property int index
                readonly property bool black: [1, 3, 6, 8, 10].indexOf(index) >= 0
                readonly property bool on: root.fx && root.inScale(index)
                readonly property bool now: root.meters.length > 3 && root.meters[3] > 0 && root.studio.playing && (Math.round(root.meters[3]) % 12) === index
                width: (keysRow.width - 33) / 12; height: 44; radius: 3
                color: now ? Theme.lcd : on ? (black ? Theme.keyBlackDown : Theme.keyWhite) : (black ? Theme.keyBlack : Theme.keyLabel)
                border.width: 1; border.color: Theme.line
                Text { anchors.centerIn: parent; text: root.noteNames[index]
                       color: parent.now ? Theme.inkOnAccent : parent.on && !parent.black ? Theme.inkOnColor : Theme.keyWhite
                       font.family: Theme.font; font.pixelSize: 13; font.weight: 700 }
                MouseArea { anchors.fill: parent; enabled: !!root.fx; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                            onClicked: root.setP("key", parent.index)
                            ToolTipLite { text: "Clic: tónica = " + root.noteNames[parent.parent.index]; show: parent.containsMouse } }
            }
        }
    }

    // ---------------- controles ----------------
    Row {
        width: two.cw; spacing: 10
        enabled: !!root.fx; opacity: root.fx ? 1 : 0.55
        Column {
            spacing: 4; width: 150
            Text { text: "Tónica"; color: Theme.ink; font.family: Theme.font; font.pixelSize: 13; font.weight: 600 }
            Select { width: parent.width; options: root.noteNames; current: root.noteNames[Math.round(root.pv("key"))]
                     onPicked: function (v) { root.setP("key", root.noteNames.indexOf(v)) } }
            Text { text: "Escala"; color: Theme.ink; font.family: Theme.font; font.pixelSize: 13; font.weight: 600 }
            Select { width: parent.width; options: root.pdesc("scale") ? root.pdesc("scale").choices : []
                     current: root.pdesc("scale") ? root.pdesc("scale").choices[Math.round(root.pv("scale"))] : ""
                     onPicked: function (v) { root.setP("scale", root.pdesc("scale").choices.indexOf(v)) } }
            Text { text: "Voz"; color: Theme.ink; font.family: Theme.font; font.pixelSize: 13; font.weight: 600 }
            Select { width: parent.width; options: root.pdesc("range") ? root.pdesc("range").choices : []
                     current: root.pdesc("range") ? root.pdesc("range").choices[Math.round(root.pv("range"))] : ""
                     onPicked: function (v) { root.setP("range", root.pdesc("range").choices.indexOf(v)) } }
        }
        Repeater {
            model: [["speed", "Velocidad"], ["humanize", "Naturalidad"], ["amount", "Intensidad"], ["mix", "Mezcla"]]
            Column {
                required property var modelData
                readonly property var pd: root.pdesc(modelData[0])
                readonly property real v: root.pv(modelData[0])
                spacing: 4; width: (two.cw - 150 - 50) / 4
                Knob {
                    anchors.horizontalCenter: parent.horizontalCenter
                    label: parent.modelData[1]
                    value: parent.pd ? root.toPos(parent.pd, parent.v) : 0
                    tip: parent.pd ? parent.pd.help : ""
                    onMoved: function (pos) { if (parent.pd) root.setP(parent.modelData[0], root.fromPos(parent.pd, pos)) }
                    onReleased: root.releaseP(parent.modelData[0])
                }
                Text { anchors.horizontalCenter: parent.horizontalCenter
                       text: parent.modelData[0] === "speed" ? (parent.v < 1 ? "robot" : Math.round(parent.v) + " ms") : Math.round(parent.v) + " %"
                       color: Theme.ink; font.family: Theme.font; font.pixelSize: 15; font.weight: 800 }
            }
        }
    }
    Row {
        spacing: 6
        enabled: !!root.fx; opacity: root.fx ? 1 : 0.55
        NeoButton { text: "Detectar tonalidad"; tip: "Analiza la música (instrumental) y propone tónica y escala"; onClicked: root.mixer.analyze() }
        NeoButton { readonly property var src: root.tn.confirmed || root.tn
                    text: "Usar " + (root.noteNames[root.mixer.keys.indexOf(src.key)] || src.key) + " " + src.scale
                    tip: "Pone en el afinador la tonalidad que dio el análisis"; onClicked: root.useAnalysis() }
        NeoButton { text: "Natural"; tip: "Velocidad 80 ms, naturalidad 40 %"; onClicked: { root.setP("speed", 80); root.setP("humanize", 40) } }
        NeoButton { text: "Robot"; tip: "Velocidad 0 ms: salta de nota en nota (efecto T-Pain)"; onClicked: { root.setP("speed", 0); root.setP("humanize", 0) } }
    }
    Note { width: two.cw; visible: !!root.tn.status; text: root.tn.status }

    // ---------------- afinación sin conexión de la mezcla automática ----------------
    Rectangle {
        width: two.cw; height: offCol.height + 16
        color: Theme.device; border.width: 1; border.color: Theme.deviceBorder; radius: Theme.radius
        Column {
            id: offCol
            x: 10; y: 8; width: parent.width - 20; spacing: 6
            Hint {
                width: parent.width; color: Theme.deviceInk; bold: true
                icon: root.tn.method !== "psola" ? "tiempo" : "hecho"
                text: root.tn.method !== "psola" ? "Mezcla automática: en vivo" : "Mezcla automática: precisa"
                more: root.tn.method !== "psola" ? "Pone este afinador (AF-60) en las voces marcadas con la tonalidad confirmada, la intensidad elegida, velocidad según el tempo y rango según la voz. No toca el audio." : "Afina las voces marcadas sin conexión (PSOLA, la más exacta en las pruebas) y pone en su pista una copia _afinada; el original queda intacto."
            }
            Row {                              // la mezcla automática solo afina con una tonalidad confirmada
                spacing: 8
                NeoButton {
                    readonly property bool ok: !!root.tn.confirmed
                    text: ok ? "✓ " + (root.noteNames[root.mixer.keys.indexOf(root.tn.confirmed.key)] || root.tn.confirmed.key) + " "
                               + root.tn.confirmed.scale + " · " + Math.round(root.tn.confirmed.bpm) + " BPM"
                             : "Confirmar " + (root.noteNames[root.mixer.keys.indexOf(root.tn.key)] || root.tn.key) + " " + root.tn.scale
                               + " · " + Math.round(root.tn.bpm) + " BPM"
                    pressedState: ok; color: ok ? Theme.pc.afina : Theme.button; textColor: ok ? Theme.inkOnColor : Theme.ink
                    tip: ok ? "Tonalidad confirmada: la mezcla automática puede afinar. Clic: volver a confirmar"
                            : "Autoriza a la mezcla automática a afinar en esta tonalidad (la del análisis; «Detectar tonalidad» la propone)"
                    onClicked: root.mixer.confirmTune()
                }
                NeoButton {
                    readonly property bool on: root.tn.method !== "psola"
                    text: "Efecto nativo (AF-60)"; fontSize: 12; padX: 8; padY: 3; pressedState: on
                    color: on ? Theme.pc.afina : Theme.button; textColor: on ? Theme.inkOnColor : Theme.ink
                    tip: "Por defecto: pone el afinador AF-60 en la cadena de la voz; no escribe audio y se retoca aquí"
                    onClicked: root.mixer.setTune({ method: "live" })
                }
                NeoButton {
                    readonly property bool on: root.tn.method === "psola"
                    text: "Copia precisa (PSOLA)"; fontSize: 12; padX: 8; padY: 3; pressedState: on
                    color: on ? Theme.pc.afina : Theme.button; textColor: on ? Theme.inkOnColor : Theme.ink
                    tip: "Afinación sin conexión (PSOLA de la mezcla automática): algo más exacta, escribe una copia afinada de la voz"
                    onClicked: root.mixer.setTune({ method: "psola" })
                }
            }
            Row {
                spacing: 6
                Repeater {
                    model: [["lead", "Principal"], ["l", "L"], ["r", "R"], ["b", "Dobles / coros"]]
                    NeoButton {
                        required property var modelData
                        readonly property bool on: !!root.tn.voices[modelData[0]]
                        text: modelData[1]; fontSize: 12; padX: 8; padY: 3
                        color: on ? Theme.pc.afina : Theme.button; textColor: on ? Theme.inkOnColor : Theme.ink; pressedState: on
                        onClicked: root.mixer.toggleVoice(modelData[0])
                    }
                }
                Text { anchors.verticalCenter: parent.verticalCenter; leftPadding: 10; text: "Intensidad"; color: Theme.deviceInk
                       font.family: Theme.font; font.pixelSize: 13; font.weight: 600 }
                Rectangle {
                    anchors.verticalCenter: parent.verticalCenter
                    width: 120; height: 24; color: Theme.input; border.width: 1; border.color: Theme.line
                    Rectangle { x: 1; y: 1; height: 22; width: (parent.width - 2) * root.mixer.tuneStrength / 100; color: Theme.pc.afina }
                    Text { anchors.centerIn: parent; text: Math.round(root.mixer.tuneStrength) + " %"; color: Theme.ink
                           font.family: Theme.font; font.pixelSize: 13; font.weight: 700 }
                    MouseArea { anchors.fill: parent; preventStealing: true
                                function at(x) { root.mixer.tuneStrength = Math.round(Math.max(0, Math.min(100, x / width * 100))) }
                                onPressed: function (m) { at(m.x) }
                                onPositionChanged: function (m) { if (pressed) at(m.x) } }
                }
            }
        }
    }
    }
    }
}
