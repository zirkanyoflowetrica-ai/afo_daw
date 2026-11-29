import QtQuick
import "../theme"

// Cómo encaja una capa hecha con IA (H2, ai_fit.py): reloj = a tiempo, nota = en tono, faders = nivel. Verde,
// ámbar o rojo con su forma (✓ ! ✕), gris si no se mide; el detalle, al pasar el ratón.
Row {
    id: root
    property var fit: null
    property int size: 16
    readonly property var rows: [["time", "tiempo", "Tiempo"], ["key", "tono", "Tono"], ["level", "nivel", "Nivel"]]
    readonly property bool any: !!fit && !!fit.marks && !!fit.marks.time
    spacing: 4
    visible: any
    Repeater {
        model: root.any ? root.rows : []
        Rectangle {
            id: mk
            required property var modelData
            readonly property var m: (root.any ? root.fit.marks[modelData[0]] : null) || { state: "na", text: "" }
            objectName: "fit_" + modelData[0]
            readonly property color tint: m.state === "ok" ? Theme.meterOk : m.state === "warn" ? Theme.meterWarn : m.state === "bad" ? Theme.meterPeak : Theme.screenDim
            width: cell.width + 8; height: Math.max(24, root.size + 8); radius: Theme.radius
            color: Theme.lcdBg; border.width: 1; border.color: tint
            Row {
                id: cell
                anchors.centerIn: parent; spacing: 3
                Icon { name: mk.modelData[1]; size: root.size; color: mk.tint; anchors.verticalCenter: parent.verticalCenter }
                Icon { name: mk.m.state === "ok" ? "hecho" : mk.m.state === "warn" ? "aviso" : mk.m.state === "bad" ? "quitar" : "fijo"
                       size: 10; weight: 3; color: mk.tint; anchors.verticalCenter: parent.verticalCenter }
            }
            HoverHandler { id: hv }
            ToolTipLite { text: mk.modelData[2] + ": " + mk.m.text; show: hv.hovered }
        }
    }
}
