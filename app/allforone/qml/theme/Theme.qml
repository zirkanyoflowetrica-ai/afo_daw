pragma Singleton
import QtQuick
import "Harmony.js" as Harmony

// Tema de la interfaz. Los temas viven en la carpeta `templates/` del programa: cada carpeta con un
// `theme.json` es un tema (copiar la carpeta a otro AllForOne = compartirlo). `apply(json)` lo carga;
// lo que el tema no dice toma el valor de la familia (Oscuro). Un tema es solo color (ASP-01): la letra y la
// forma son siempre las mismas. `look` cambia el matiz (Harmony.js): el del fondo o un color y su complementario.
QtObject {
    id: th

    // Familia de temas (docs/FLUJO_PROFESIONAL.md §6): Oscuro (de fábrica), Grafito y Claro comparten
    // matiz, acento azul-violeta, colores con significado, colores de pista, letra y forma; un theme.json solo
    // cambia la luz (superficies, texto, acento). Lo que no diga sale de aquí (Oscuro).
    readonly property var base: ({
        name: "Oscuro", dark: true, font: "Space Grotesk",
        colors: {
            // superficies 0 (fondo) · 1 (zona) · 2 (tarjeta) · 3 (control), texto y acento
            s0: "#15161c", s1: "#1c1e24", s2: "#24262c", s3: "#2e3036",
            inkDim: "#a2a4ac", inkOnAccent: "#111111", inkOnColor: "#111111",
            bg: "#15161c", pn2: "#383a41", ink: "#e5e7ef", line: "#0b0c10", button: "#2e3036", header: "#1c1e24",
            input: "#15161c", dot: "#22242a", help: "#24262c", mdl: "#2e3036", grip: "#46484f", accent: "#9eaee8",
            focus: "#c0ccf6", pressedBg: "#9eaee8", pressedInk: "#111111",
            canvas: "#15161c", panelHead: "#1c1e24", panelHeadInk: "#e5e7ef", panelBorder: "#0b0c10", panelBody: "#1c1e24",
            chip: "#24262c", chipInk: "#a2a4ac", shadow: "#000000",
            device: "#24262c", deviceHead: "#2e3036", deviceInk: "#e5e7ef", deviceBorder: "#0b0c10",
            knobArc: "#9eaee8", knobTrack: "#15161c", knobValue: "#e5e7ef", chain: "#1c1e24",
            lcd: "#acbbef", lcdSoft: "#cdd6f6", lcdBg: "#121318",
            screen: "#121318", screenCard: "#24262c", screenHover: "#2e3036", screenLine: "#393b42",
            screenInk: "#e5e7ef", screenDim: "#a2a4ac",
            sidebar: "#1c1e24", tipBg: "#2e3036", tipInk: "#e5e7ef",
            // colores con significado: iguales en todos los temas
            rec: "#e6443d", recInk: "#ff8a80", ai: "#b699eb", meterOk: "#74c48a", meterWarn: "#d9c56a", meterPeak: "#ee5a58",
            ledOff: "#4a1d1a",
            // teclado (piano roll y afinador) y perillas metálicas (temas de usuario con knob: "metal")
            keyWhite: "#edeff8", keyWhite2: "#d3d5de", keyBlack: "#12141a", keyBlackDown: "#505259", keyLabel: "#505259",
            metalDark: "#5a5a5a", metalLight: "#e6e6e6"
        },
        // 12 colores de pista: OKLCH L 0,75 / 0,68 alternadas y C 0,085, de rojo a violeta sin naranjas
        tracks: ["#df9898", "#c183a0", "#9cb980", "#72a77c", "#76c0a4", "#53a9a0", "#68bdcc", "#61a1c5", "#8db0e4", "#9092cc", "#bba0d9", "#b685b1"],
        style: { frame: 0, border: 1, shadow: 0, buttonShadow: 0, buttonBorder: 1, radius: 3, headHeight: 32,
                 titleSize: 13, upperTitles: false, bodyTint: 0.0, canvas: "grid", knob: "arc", gridStep: 24, accentStripe: 3 },
        // Colores de las zonas y funciones: sacados de los colores de pista (la IA, del color «IA»)
        modules: {
            piano: "#89ade1", inst: "#db9595", drums: "#84ba8f", cinta: "#d495b2", ia: "#b699eb",
            pistas: "#98a8e1", mezcla: "#67bcb3", master: "#ca98c5",
            audios: "#74b4d9", afina: "#65bac8", mastia: "#b699eb", antes: "#b89dd6", fx: "#a2a5e0", fxm: "#a2a5e0"
        }
    })
    property var spec: base                    // tema cargado (con lo que falte tomado de `base`)
    property string name: spec.name
    property bool dark: !!spec.dark

    function merge(a, b) {
        var o = {}
        for (var k in a) o[k] = a[k]
        for (var j in b) o[j] = (b[j] && typeof b[j] === "object" && !Array.isArray(b[j]) && a[j] && typeof a[j] === "object") ? merge(a[j], b[j]) : b[j]
        return o
    }
    function apply(t, look) {
        var c = {}
        ;["name", "light", "dark", "description", "colors", "tracks", "modules"].forEach(function (k) { if (t && t[k] !== undefined) c[k] = t[k] })
        spec = Harmony.recolor(merge(base, c), look)
    }
    readonly property string light: spec.light || spec.name      // luz de la familia de la que sale

    readonly property var cl: spec.colors
    readonly property var st: spec.style

    readonly property string font: spec.font
    readonly property color bg: cl.bg
    readonly property color pn2: cl.pn2                 // botón con el ratón encima
    readonly property color ink: cl.ink                 // texto general
    readonly property color line: cl.line               // bordes
    readonly property color button: cl.button
    readonly property color header: cl.header
    readonly property color input: cl.input
    readonly property color dot: cl.dot
    readonly property color help: cl.help
    readonly property color mdl: cl.mdl
    readonly property color grip: cl.grip
    readonly property color accent: cl.accent
    readonly property color focus: cl.focus
    readonly property color pressedBg: cl.pressedBg     // botón pulsado de pestañas y A/B
    readonly property color pressedInk: cl.pressedInk
    readonly property color canvas: cl.canvas           // fondo de la ventana
    readonly property color shadowColor: cl.shadow
    readonly property color sidebar: cl.sidebar
    // módulos
    readonly property color panelHead: cl.panelHead
    readonly property color panelBorder: cl.panelBorder
    readonly property color chip: cl.chip
    readonly property color chipInk: cl.chipInk
    readonly property int frame: st.frame
    readonly property int border: st.border
    readonly property int panelShadowSize: st.shadow
    readonly property int buttonShadow: st.buttonShadow
    readonly property int buttonBorder: st.buttonBorder
    readonly property int radius: st.radius
    readonly property int headHeight: st.headHeight
    readonly property int titleSize: st.titleSize
    readonly property bool upperTitles: st.upperTitles
    readonly property string canvasStyle: st.canvas     // "dots" | "grid"
    readonly property string knobStyle: st.knob         // "metal" | "arc"
    readonly property int gridStep: st.gridStep
    readonly property int accentStripe: st.accentStripe      // franja del color del módulo (temas sin marco)
    // dispositivos del rack de efectos (como los de un DAW: cara clara, cabecera, perillas de arco)
    readonly property color device: cl.device
    readonly property color deviceHead: cl.deviceHead
    readonly property color deviceInk: cl.deviceInk
    readonly property color deviceBorder: cl.deviceBorder
    readonly property color knobArc: cl.knobArc
    readonly property color knobTrack: cl.knobTrack
    readonly property color knobValue: cl.knobValue
    readonly property color lcd: cl.lcd                 // cifras de la pantalla LCD, aguja del VU y lecturas
    readonly property color lcdSoft: cl.lcdSoft
    readonly property color chain: cl.chain
    // Pantallas oscuras (pads, rejilla de pasos, lista de audios, rejilla de notas): fondo, tarjeta,
    // tarjeta con el ratón encima, borde interior, texto y texto secundario
    readonly property color screen: cl.screen
    readonly property color screenCard: cl.screenCard
    readonly property color screenHover: cl.screenHover
    readonly property color screenLine: cl.screenLine
    readonly property color screenInk: cl.screenInk
    readonly property color screenDim: cl.screenDim
    // familia (§6): superficies, texto secundario, texto sobre acento / sobre color, significados
    readonly property color s0: cl.s0
    readonly property color s1: cl.s1
    readonly property color s2: cl.s2
    readonly property color s3: cl.s3
    readonly property color panelBody: cl.panelBody     // cuerpo de los paneles (Navegador, Inicio, laboratorio)
    readonly property color inkDim: cl.inkDim
    readonly property color inkOnAccent: cl.inkOnAccent
    readonly property color inkOnColor: cl.inkOnColor
    readonly property color rec: cl.rec
    readonly property color recInk: cl.recInk
    readonly property color ai: cl.ai
    readonly property color meterOk: cl.meterOk
    readonly property color meterWarn: cl.meterWarn
    readonly property color meterPeak: cl.meterPeak
    readonly property color ledOff: cl.ledOff
    readonly property color lcdBg: cl.lcdBg
    readonly property color tipBg: cl.tipBg
    readonly property color tipInk: cl.tipInk
    readonly property color keyWhite: cl.keyWhite
    readonly property color keyWhite2: cl.keyWhite2
    readonly property color keyBlack: cl.keyBlack
    readonly property color keyBlackDown: cl.keyBlackDown
    readonly property color keyLabel: cl.keyLabel
    readonly property color metalDark: cl.metalDark
    readonly property color metalLight: cl.metalLight
    readonly property var tracks: spec.tracks
    function trackColor(i) { var n = tracks.length; return tracks[((i % n) + n) % n] }
    // «rgba(r,g,b,a)» para los Canvas (fillStyle / strokeStyle)
    function rgba(c, a) { var k = Qt.color(c); return "rgba(" + Math.round(k.r * 255) + "," + Math.round(k.g * 255) + "," + Math.round(k.b * 255) + "," + a + ")" }

    // Colores de módulo
    readonly property var pc: spec.modules

    // Título de un módulo en su cabecera: el color del módulo, o el que diga el tema
    function headInk(c) { return cl.panelHeadInk ? cl.panelHeadInk : c }
    // Cuerpo de un módulo: el color del tema con un poco del color del módulo. El Piano roll es oscuro.
    function panelColor(id, c) {
        if (id === "piano") return cl.screen
        var k = Qt.color(c)
        return Qt.tint(cl.panelBody, Qt.rgba(k.r, k.g, k.b, st.bodyTint))
    }
    // F10: con un fondo puesto, las superficies de las zonas dejan ver (0–60 %, lo que permita el contraste) la imagen.
    // Los controles, clips, tiras y textos no usan esto: siguen opacos.
    property real surfaceAlpha: 1
    function veil(c) { var k = Qt.color(c); return surfaceAlpha >= 1 ? k : Qt.rgba(k.r, k.g, k.b, surfaceAlpha) }
    function tint(c) { var k = Qt.color(c); return Qt.tint(cl.button, Qt.rgba(k.r, k.g, k.b, dark ? 0.35 : 0.45)) }
    // Color del módulo a partir de su id (las instancias extra «fx~2» usan el de su tipo)
    function pcOf(id) { return pc[String(id).split("~")[0]] || cl.accent }
    function panelShadow(c) {
        return dark ? Qt.tint(cl.shadow, Qt.rgba(Qt.color(c).r, Qt.color(c).g, Qt.color(c).b, 0.55)) : cl.shadow
    }
}
