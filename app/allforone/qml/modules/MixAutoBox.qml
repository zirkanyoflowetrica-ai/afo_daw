import QtQuick
import QtQuick.Controls.Basic as B
import "../theme"
import "../controls"

// Mezcla automática (F6, FLUJO_PROFESIONAL §3.1): una orden del Mezclador, como «Normalizar» o
// «Exportar». Se abre desde la barra del Mezclador o el menú Mezcla; aquí solo van sus ajustes. Lo que
// hace se ve en las tiras (fader, paneo y efectos con la marca «IA»), el progreso en la barra de estado,
// el A/B en la barra del Mezclador y Ctrl+Z (en el Mezclador) la deshace. Mezcla automática por debajo.
B.Popup {
    id: root
    property var studio
    property var mixer
    readonly property bool can: !!mixer && mixer.mixable && !mixer.busy

    modal: false
    focus: true
    width: Math.min(560, (parent ? parent.width : 900) - 40)
    x: ((parent ? parent.width : 900) - width) / 2
    y: 80
    padding: 14
    closePolicy: B.Popup.CloseOnEscape | B.Popup.CloseOnPressOutside
    background: Rectangle { color: Theme.s2; border.width: 1; border.color: Theme.line; radius: Theme.radius }

    function run(remix) {
        if (!root.can) return
        root.mixer.mix(remix)
        if (root.mixer.busy) close()
    }

    contentItem: Column {
        spacing: 10
        Row {
            spacing: 8
            Text { text: "Mezcla automática"; color: Theme.ink; font.family: Theme.font; font.pixelSize: 16; font.weight: 800
                   anchors.verticalCenter: parent.verticalCenter }
            AiMark { anchors.verticalCenter: parent.verticalCenter }
        }
        Hint {
            width: root.availableWidth; color: Theme.inkDim
            icon: "nivel"
            text: "Fader, paneo y efectos en cada tira"
            more: "Los efectos llevan la marca «IA». No masteriza ni crea archivos; Ctrl+Z la deshace y «A/B» compara con y sin ella."
        }
        Row {
            width: root.availableWidth; spacing: 8
            Column {
                width: (parent.width - 8) / 2; spacing: 4
                Text { text: "Estilo"; color: Theme.ink; font.family: Theme.font; font.pixelSize: 13; font.weight: 600 }
                Select { objectName: "mixAutoProfile"; width: parent.width; options: root.mixer.data.profiles; current: root.mixer.profile
                         tip: "Plantilla artística de la mezcla"
                         onPicked: function (v) { root.mixer.profile = v } }
                Hint { objectName: "mixAutoGenre"; width: parent.width; visible: root.mixer.profile === "auto" && !!root.mixer.genre
                       icon: "nivel"; color: Theme.inkDim; text: root.mixer.genreText
                       more: root.mixer.genre ? "Por " + (root.mixer.genre.why || "el conjunto") + ". Otras: "
                             + (root.mixer.genre.ranked || []).slice(1, 3).map(function (x) { return x[1].split(" · ")[0] + " " + Math.round(100 * x[2]) + " %" }).join(", ") : "" }
            }
            Column {
                width: (parent.width - 8) / 2; spacing: 4
                Text { text: "Uso en el motor"; color: Theme.ink; font.family: Theme.font; font.pixelSize: 13; font.weight: 600 }
                Select { width: parent.width; options: root.mixer.data.modes; current: root.mixer.mode
                         tip: "Cuántos efectos del motor puede usar la mezcla"
                         onPicked: function (v) { root.mixer.mode = v } }
            }
        }
        Row {                                     // los dos ajustes de la orden
            spacing: 24
            Knob { objectName: "mixAutoStep"; label: "Escalón L/R"; value: root.mixer.stepKnob
                   tip: "Cuánto bajan las voces de los lados bajo la voz principal (5 a 10 dB)"
                   onMoved: function (v) { root.mixer.stepKnob = v } }
            Knob { label: "Espacio vocal"; value: root.mixer.spaceKnob
                   tip: "Profundidad de la reverb y el eco compartidos de las voces"
                   onMoved: function (v) { root.mixer.spaceKnob = v } }
            Text {
                anchors.verticalCenter: parent.verticalCenter; textFormat: Text.StyledText
                text: "<b>" + root.mixer.stepDb().toFixed(1) + " dB</b> bajo la voz principal<br>profundidad <b>" + Math.round(root.mixer.spaceKnob) + "</b>"
                color: Theme.ink; font.family: Theme.font; font.pixelSize: 12
            }
        }
        Row {                                     // afinación de las voces (el Afinador AF-63 en su cadena)
            id: tuneRow
            width: root.availableWidth; spacing: 8
            readonly property real cw: (width - 16) / 3
            Column {
                width: tuneRow.cw; spacing: 4
                Text { text: "Afinar voces"; color: Theme.ink; font.family: Theme.font; font.pixelSize: 13; font.weight: 600 }
                Select {
                    objectName: "mixAutoTune"; width: parent.width
                    readonly property var base: [["-1", "La IA decide"], ["0", "No afinar"], ["50", "Suave"], ["85", "Natural"], ["100", "Fuerte"]]
                    readonly property string now: String(Math.round(root.mixer.tuneStrength))
                    options: base.some(function (o) { return o[0] === now }) ? base : base.concat([[now, now + " %"]])
                    current: now
                    tip: "Cuánto afina las voces. «La IA decide»: según el estilo, y solo si está segura de la tonalidad"
                    onPicked: function (v) { root.mixer.tuneStrength = Number(v) }
                }
            }
            Column {
                width: tuneRow.cw; spacing: 4
                Text { text: "Voces"; color: Theme.ink; font.family: Theme.font; font.pixelSize: 13; font.weight: 600 }
                Select {
                    width: parent.width; enabled: root.mixer.tuneStrength !== 0
                    options: [["all", "Todas"], ["lead", "Solo la principal"]]
                    current: root.mixer.tune.voices.l || root.mixer.tune.voices.r || root.mixer.tune.voices.b ? "all" : "lead"
                    tip: "Qué voces se afinan"
                    onPicked: function (v) { root.mixer.setTune({ voices: { lead: true, l: v === "all", r: v === "all", b: v === "all" } }) }
                }
            }
            Column {
                width: tuneRow.cw; spacing: 4
                Text { text: "Cómo"; color: Theme.ink; font.family: Theme.font; font.pixelSize: 13; font.weight: 600 }
                Select {
                    width: parent.width; enabled: root.mixer.tuneStrength !== 0
                    options: [["live", "Afinador en la cadena"], ["psola", "Copia precisa"]]
                    current: root.mixer.tune.method || "live"
                    tip: "Afinador: efecto que puedes retocar. Copia precisa: escribe un audio afinado"
                    onPicked: function (v) { root.mixer.setTune({ method: v }) }
                }
            }
        }
        Text {
            visible: !root.mixer.mixable
            width: root.availableWidth; wrapMode: Text.Wrap
            text: "No hay nada que mezclar: añade pistas con audio, notas o un patrón de batería y vuelve aquí."
            color: Theme.ink; font.family: Theme.font; font.pixelSize: 12; font.weight: 600
        }
        Row {
            spacing: 8
            NeoButton { objectName: "mixAutoRun"; text: root.mixer.busy ? "Mezclando…" : "Mezclar"; enabled: root.can
                        tip: "Mezcla automática de todas las pistas: audio, instrumentos y baterías"
                        onClicked: root.run(false) }
            NeoButton { text: "Volver a mezclar"; enabled: root.can && root.mixer.runs > 0
                        tip: "Repite la mezcla automática con los ajustes de ahora"
                        onClicked: root.run(true) }
            NeoButton { text: "Cerrar"; tip: "Esc"; onClicked: root.close() }
        }
    }
}
