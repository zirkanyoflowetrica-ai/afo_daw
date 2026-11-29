import QtQuick
import "../theme"
import "../controls"
import "../state/mixdata.js" as MD

// Inspector › Master: VU, sonoridad en vivo (LUFS, RMS, pico), fader master con medidores L/R del
// motor, saturación, tono y limitador. Master automático es un dispositivo del master en Efectos y su A/B está
// en la tira MASTER (F6); cada master se guarda como versión, debajo, donde se elige y se exporta.
Column {
    id: root
    property var mixer
    property var studio
    readonly property var st: mixer.masterStats
    readonly property var ml: studio.masterLoud            // [pico, RMS, LUFS M, LUFS S, LUFS I]
    width: parent ? parent.width : 400
    spacing: 0

    function f(v) { return v > -99 ? v.toFixed(1) : "—" }

    Row {                                       // aguja VU y las tres medidas, juntas
        width: root.width; spacing: 8; bottomPadding: 8
        VuMeter { id: vum; width: Math.min(150, root.width * 0.52); vu: root.studio.vu }
        Column {
            width: root.width - vum.width - 8; spacing: 4
            Repeater {
                model: [["LUFS", 3, "Corto plazo (3 s)"], ["RMS", 1, "300 ms"], ["PICO", 0, "dBFS"]]
                Row {
                    id: rd
                    required property var modelData
                    spacing: 6
                    Text { width: 38; anchors.verticalCenter: parent.verticalCenter; text: rd.modelData[0]; color: Theme.ink; font.family: Theme.font; font.pixelSize: 11; font.weight: 700
                           HoverHandler { id: rh }
                           ToolTipLite { text: rd.modelData[2]; show: rh.hovered } }
                    Lcd { text: root.f(root.ml[rd.modelData[1]]); fontSize: 13; width: root.width - vum.width - 8 - 44 }
                }
            }
        }
    }
    Text {
        width: root.width; bottomPadding: 10; elide: Text.ElideRight
        text: "Integrada " + root.f(root.ml[4]) + " · momentánea " + root.f(root.ml[2]) + " LUFS"
        color: Theme.ink; font.family: Theme.font; font.pixelSize: 11; font.weight: 600
    }

    Row {                                       // fader master, medidores y sección master del motor
        spacing: 12; bottomPadding: 10
        Row {
            spacing: 5
            Fader { height: 190; value: root.studio.masterPos; tip: "Volumen master (70 = 0 dB)"
                    onMoved: function (v) { root.studio.setMaster(v) } }
            Meter { width: 16; height: 190; level: root.studio.playing ? MD.dbToPct(root.studio.masterDb[0]) : 0 }
            Meter { width: 16; height: 190; level: root.studio.playing ? MD.dbToPct(root.studio.masterDb[1]) : 0 }
        }
        Column {
            spacing: 10
            Lcd { text: MD.faderDbText(root.studio.masterPos); fontSize: 15; width: root.width - 92 }
            Row {
                spacing: 16
                Knob { label: "Saturación"; value: root.studio.masterDrive; tip: "Saturación suave del master (tanh)"
                       onMoved: function (v) { root.studio.setMasterProcessing(v, root.studio.masterTone, root.studio.limiter) } }
                Knob { label: "Tono"; value: root.studio.masterTone; tip: "EQ inclinada: 50 = plano; ±6 dB en graves y agudos"
                       onMoved: function (v) { root.studio.setMasterProcessing(root.studio.masterDrive, v, root.studio.limiter) } }
            }
            NeoButton {
                text: root.studio.limiter ? "● Limitador" : "○ Limitador"; width: root.width - 92
                pressedState: root.studio.limiter; color: root.studio.limiter ? Theme.pressedBg : Theme.button; textColor: root.studio.limiter ? Theme.pressedInk : Theme.ink
                tip: "Limitador de seguridad del master: techo −1 dBFS, o el del master automático (también al exportar)"
                onClicked: root.studio.setMasterProcessing(root.studio.masterDrive, root.studio.masterTone, !root.studio.limiter)
            }
        }
    }

    Flow {
        width: root.width; spacing: 6; bottomPadding: 8
        NeoButton { text: "Guardar versión"
                    tip: "Guarda el master tal como suena ahora (efectos, fader, saturación, tono, limitador) como versión manual"
                    onClicked: root.mixer.saveVersion("", "manual", null) }
        NeoButton { text: "Master automático…"; tip: "Abre el dispositivo Master automático del master en Efectos"
                    onClicked: root.studio.goTo("mastia") }
    }
    Hint {
        width: root.width
        icon: root.st ? "hecho" : "info"
        text: root.st ? root.st.input_lufs.toFixed(1) + " → " + root.st.lufs_i.toFixed(1) + " LUFS · pico " + root.st.max_peak_db.toFixed(1) + " dB"
                      : "Sin master automático todavía"
        more: root.st ? "Techo " + root.st.ceiling_db.toFixed(1) + " dB" + (root.st.compressed ? ", con compresión de master" : "") + ". " + root.st.note
                      : "Los efectos están en Efectos, canal Master. Cada master queda como versión, aquí debajo, para elegirlo y exportarlo."
    }
}
