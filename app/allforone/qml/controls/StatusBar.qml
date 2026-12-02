import QtQuick
import "../theme"

// Barra de estado fija (docs/GUIA_DISENO_INTERFAZ.md §1): qué dispositivo suena y con qué latencia,
// qué proyecto está abierto y si tiene cambios sin guardar, una ayuda corta y el zoom.
// Sin salida de audio lo dice en rojo, con icono y texto (no solo color), y un clic abre «⚙ Audio».
Rectangle {
    id: root
    property var studio
    readonly property var dev: studio.deviceInfo || {}
    readonly property bool noAudio: studio.engineOk && !dev.open
    height: 28
    color: Theme.header
    Rectangle { width: parent.width; height: Math.max(1, Theme.border > 1 ? 2 : 1); color: Theme.line }

    Row {
        id: left
        x: 12; height: parent.height; spacing: 16
        Rectangle {                                  // dispositivo de audio
            id: devBox
            anchors.verticalCenter: parent.verticalCenter
            width: devRow.width + 16; height: 22; radius: Theme.radius
            color: root.noAudio ? Theme.rec : devMouse.containsMouse ? Theme.pn2 : "transparent"
            Row {
                id: devRow
                x: 8; anchors.verticalCenter: parent.verticalCenter; spacing: 6
                Rectangle { width: 9; height: 9; radius: 4.5; anchors.verticalCenter: parent.verticalCenter
                            color: root.noAudio ? Theme.inkOnColor : !root.studio.engineOk ? Theme.inkDim : Theme.meterOk
                            border.width: 1; border.color: root.noAudio ? Theme.inkOnColor : Theme.line }
                Text {
                    id: devText
                    anchors.verticalCenter: parent.verticalCenter
                    text: !root.studio.engineOk ? "Motor de audio no disponible"
                          : root.noAudio ? "⚠ Sin salida de audio: clic para elegir un dispositivo"
                          : root.dev.output + " · " + root.studio.latencyMs.toFixed(0) + " ms"
                    color: root.noAudio ? Theme.inkOnColor : Theme.ink
                    font.family: Theme.font; font.pixelSize: 12; font.weight: root.noAudio ? 700 : 600
                    elide: Text.ElideRight; width: Math.min(implicitWidth, root.width * 0.42)
                }
            }
            ToolTipLite { show: devMouse.containsMouse && root.studio.engineOk && !root.noAudio
                          text: show ? root.dev.type + " · " + (root.dev.sample_rate / 1000).toFixed(1) + " kHz · " + root.dev.buffer_size + " muestras. Clic: cambiar" : "" }
            Reach { name: "Audio: " + devText.text; onAct: root.studio.openAudioSettings() }
            MouseArea { id: devMouse; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                        onClicked: root.studio.openAudioSettings() }
        }
        Rectangle {                                  // carga del motor de audio y cortes
            id: perf
            objectName: "perfMeter"
            readonly property int cuts: Math.max(0, root.studio.xruns - root.studio.xrunsSeen)
            readonly property bool hot: shown >= 80
            // REV-02: la cifra se lee dos veces por segundo (antes cambiaba en cada cuadro y la barra titilaba)
            // y la caja no cambia de ancho con ella, así lo de su derecha no baila
            property real shown: 0
            Timer { interval: 500; running: perf.visible; repeat: true; triggeredOnStart: true
                    onTriggered: perf.shown = Math.round(root.studio.cpu) }
            TextMetrics { id: perfWide; font: perfText.font; text: "CPU 100 %" }
            anchors.verticalCenter: parent.verticalCenter
            visible: root.studio.engineOk && !root.noAudio
            width: Math.max(perfText.implicitWidth, perfWide.width) + 16; height: 22; radius: Theme.radius
            color: cuts || hot ? Theme.rec : perfMouse.containsMouse ? Theme.pn2 : "transparent"
            Text {
                id: perfText
                anchors.centerIn: parent
                text: "CPU " + perf.shown + " %" + (perf.cuts ? " · ⚠ " + perf.cuts + (perf.cuts === 1 ? " corte" : " cortes") : "")
                color: perf.cuts || perf.hot ? Theme.inkOnColor : Theme.ink
                font.family: Theme.font; font.pixelSize: 12; font.weight: 600
            }
            ToolTipLite { show: perfMouse.containsMouse
                          text: "Tiempo que usa el motor de cada búfer. Si hay cortes: sube el búfer en Audio o congela pistas. Clic: poner los cortes a 0" }
            Reach { name: perfText.text; role: Accessible.StaticText; onAct: root.studio.xrunsSeen = root.studio.xruns }
            // al arrancar y al abrir un proyecto el motor se acomoda: esos cortes no son de la música
            Timer { id: settle; interval: 2000; running: true; onTriggered: root.studio.xrunsSeen = root.studio.xruns }
            Connections {
                target: root.studio.project
                function onLoadingChanged() { if (!root.studio.project.loading) settle.restart(); else settle.stop() }
            }
            MouseArea { id: perfMouse; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                        onClicked: root.studio.xrunsSeen = root.studio.xruns }
        }
        Text {                                       // proyecto y cambios sin guardar
            anchors.verticalCenter: parent.verticalCenter
            // REV-04: un proyecto que nunca se guardó no dice «✓ guardado»
            text: (root.studio.project.name || "Sin título") + (root.studio.dirty ? "  ● cambios sin guardar (Ctrl+S)"
                  : root.studio.project.file ? "  ✓ guardado" : "  · sin guardar todavía")
            color: Theme.ink; font.family: Theme.font; font.pixelSize: 12; font.weight: 600
            visible: root.studio.engineOk
        }
        Text {                                       // IA local trabajando (generación o descarga de modelos)
            readonly property var sq: root.studio.seq
            anchors.verticalCenter: parent.verticalCenter
            visible: !!sq && (sq.generating || sq.downloading || sq.splitting)
            text: !sq ? "" : sq.splitting ? "● Dividiendo en pistas " + Math.round(sq.splitProgress * 100) + " %"
                 : sq.generating ? "● IA generando " + Math.round(sq.aiProgress * 100) + " %"
                                         : "● IA descargando modelos " + Math.round(sq.dlProgress * 100) + " %"
            color: Theme.ink; font.family: Theme.font; font.pixelSize: 12; font.weight: 700
        }
        Text {                                       // F7: análisis del proyecto en otro hilo
            anchors.verticalCenter: parent.verticalCenter
            visible: !!root.studio.songBusy
            text: visible ? "● Analizando tonalidad, acordes y secciones…" : ""
            color: Theme.ink; font.family: Theme.font; font.pixelSize: 12; font.weight: 700
        }
        Text {                                       // F8: un script del usuario corre en otro proceso
            anchors.verticalCenter: parent.verticalCenter
            visible: !!root.studio.scriptBusy
            text: visible ? "● Script «" + root.studio.scriptBusy + "» en marcha…" : ""
            color: Theme.ink; font.family: Theme.font; font.pixelSize: 12; font.weight: 700
        }
        Text {                                       // F6: mezcla automática o Master automático trabajando
            readonly property var mx: root.studio.mixer
            anchors.verticalCenter: parent.verticalCenter
            visible: !!mx && (mx.busy || mx.mastering)
            text: !visible ? "" : mx.mastering ? "● Master automático midiendo la mezcla…"
                                               : "● Mezcla automática " + Math.round(mx.progress) + " % · " + mx.status
            elide: Text.ElideRight; width: Math.min(implicitWidth, 460)
            color: Theme.ink; font.family: Theme.font; font.pixelSize: 12; font.weight: 700
        }
        Text {                                       // Vocal Align trabajando (motor C++ en otro hilo)
            anchors.verticalCenter: parent.verticalCenter
            visible: !!root.studio.seq && !!root.studio.seq.alignUid
            text: visible ? "● " + root.studio.seq.alignMsg : ""
            color: Theme.ink; font.family: Theme.font; font.pixelSize: 12; font.weight: 700
        }
        Text {                                       // Pitch Editor trabajando (motor C++ en otro hilo)
            anchors.verticalCenter: parent.verticalCenter
            visible: !!root.studio.seq && !!root.studio.seq.pitchBusy
            text: visible ? "● " + root.studio.seq.pitchMsg : ""
            color: Theme.ink; font.family: Theme.font; font.pixelSize: 12; font.weight: 700
        }
    }
    Text {                                           // ayuda corta de la vista
        anchors.verticalCenter: parent.verticalCenter
        x: left.x + left.width + 24; width: zoomText.x - x - 16
        horizontalAlignment: Text.AlignRight
        elide: Text.ElideRight
        visible: root.studio.view !== "home"
        text: root.studio.view === "arrange"
              ? "Tab: Mezclador · Ctrl+rueda: zoom"
              : "Tab: Arreglo · clic: efectos"
        color: Theme.ink; font.family: Theme.font; font.pixelSize: 12; font.weight: 500
    }
    Text {
        id: zoomText
        anchors.verticalCenter: parent.verticalCenter
        anchors.right: parent.right; anchors.rightMargin: 12
        visible: root.studio.view !== "home"
        text: root.studio.view === "arrange" ? root.studio.arrangeView.pps.toFixed(0) + " px/s" : "Mezclador"
        color: Theme.ink; font.family: Theme.font; font.pixelSize: 12; font.weight: 600
    }
}
