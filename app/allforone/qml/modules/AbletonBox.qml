import QtQuick
import QtQuick.Controls.Basic as B
import "../theme"
import "../controls"

// Qué entró de un proyecto de Ableton Live (o qué salió hacia él): igual, parecido y lo que no tiene equivalente.
B.Popup {
    id: root
    property var studio
    property bool incoming: true
    property var rows: []                       // {head, text}

    readonly property var names: ({ Compressor2: "Compressor", GlueCompressor: "Glue Compressor", Eq8: "EQ Eight", FilterEQ3: "EQ Three",
        ChannelEq: "Channel EQ", StereoGain: "Utility", AutoFilter: "Auto Filter", Chorus2: "Chorus-Ensemble", PhaserNew: "Phaser-Flanger",
        AutoPan: "Auto Pan", Redux2: "Redux", DrumGroupDevice: "Drum Rack", OriginalSimpler: "Simpler", MultiSampler: "Sampler",
        UltraAnalog: "Analog", InstrumentVector: "Wavetable", LoungeLizard: "Electric", StringStudio: "Tension", InstrumentMeld: "Meld",
        InstrumentImpulse: "Impulse", MultibandDynamics: "Multiband Dynamics", FrequencyShifter: "Frequency Shifter",
        BeatRepeat: "Beat Repeat", GrainDelay: "Grain Delay", Vinyl: "Vinyl Distortion" })
    function list(box) {
        return Object.keys(box || {}).map(function (k) { return (names[k] || k) + (box[k] > 1 ? " ×" + box[k] : "") })
    }
    function show(r, inward) {
        incoming = inward
        var out = []
        function add(head, items) { items.forEach(function (t, i) { out.push({ head: i ? "" : head, text: t }) }) }
        add(inward ? "Igual" : "Editable", list(inward ? r.exact : r.devices))
        add(inward ? "Parecido" : "Grabado", list(inward ? r.close : r.printed))
        if (inward) add("No entra", list(r.lost))
        add("Falta", r.missing || [])
        add("Aviso", r.notes || [])
        rows = out
        if (out.length) open()
    }

    modal: true
    focus: true
    width: 520
    x: ((parent ? parent.width : 800) - width) / 2
    y: 110
    padding: 14
    closePolicy: B.Popup.CloseOnEscape
    background: Rectangle { color: Theme.s2; border.width: 1; border.color: Theme.line; radius: Theme.radius }

    contentItem: Column {
        spacing: 10
        Text {
            width: parent.width; elide: Text.ElideRight
            text: root.incoming ? "Proyecto de Ableton abierto" : "Proyecto de Ableton guardado"
            color: Theme.ink; font.family: Theme.font; font.pixelSize: 15; font.weight: 800
        }
        ListView {
            objectName: "alsList"
            width: parent.width; height: Math.min(contentHeight, 320); clip: true
            model: root.rows
            boundsBehavior: Flickable.StopAtBounds
            B.ScrollBar.vertical: B.ScrollBar {}
            delegate: Item {
                required property var modelData
                width: ListView.view.width; height: Math.max(24, body.implicitHeight + 6)
                Text { y: 3; width: 84; text: parent.modelData.head; color: Theme.ink; font.family: Theme.font; font.pixelSize: 13; font.weight: 700 }
                Text { id: body; x: 90; y: 3; width: parent.width - 102; wrapMode: Text.Wrap; text: parent.modelData.text
                       color: Theme.inkDim; font.family: Theme.font; font.pixelSize: 13 }
            }
        }
        Row {
            spacing: 6
            NeoButton { objectName: "alsClose"; text: "Entendido"; color: Theme.accent; textColor: Theme.inkOnAccent; onClicked: root.close() }
            NeoButton { visible: root.incoming; text: "Guardar como…"; tip: "Lo guarda como proyecto de AllForOne"
                        onClicked: { root.close(); root.studio.project.save(true) } }
        }
    }
}
