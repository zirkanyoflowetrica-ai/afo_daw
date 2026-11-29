import QtQuick
import QtQuick.Shapes
import "../theme"

// Iconos de línea en una cuadrícula de 24 (H2): un símbolo con su color en vez de una frase; la explicación
// va en la ayuda al pasar el ratón de quien lo usa. Vectoriales: nítidos a cualquier escala y tema.
Item {
    id: root
    property string name: ""
    property int size: 20
    property color color: Theme.ink
    property real weight: 1.9
    readonly property var paths: ({
        "audio": "M3 10v4M7 6v12M11 3v18M15 7v10M19 10v4",
        "inst": "M3 5h18v14H3zM9 5v8M15 5v8M9 13v6M15 13v6",
        "drum": "M4 9a8 3 0 1 0 16 0a8 3 0 1 0 -16 0M4 9v7c0 1.7 3.6 3 8 3s8 -1.3 8 -3V9M3 3l7 5M21 3l-7 5",
        "perc": "M6 4l5 11M18 4l-5 11M4 19h16M7 15h10l-1.5 4h-7z",
        "voz": "M9 5a3 3 0 0 1 6 0v6a3 3 0 0 1 -6 0zM5 11a7 7 0 0 0 14 0M12 18v3M8 21h8",
        "coros": "M5 8a3 3 0 1 0 6 0a3 3 0 1 0 -6 0M14 9a2.5 2.5 0 1 0 5 0a2.5 2.5 0 1 0 -5 0M2 20c0 -4 2.5 -6 6 -6s6 2 6 6M15.5 14.5c3.5 -0.5 6.5 1.5 6.5 5.5",
        "notas": "M9 18V5l11 -2v13M3 18a3 3 0 1 0 6 0a3 3 0 1 0 -6 0M14 16a3 3 0 1 0 6 0a3 3 0 1 0 -6 0",
        "capas": "M12 3l9 5l-9 5l-9 -5zM3 12.5l9 5l9 -5M3 17l9 5l9 -5",
        "cancion": "M3 12a9 9 0 1 0 18 0a9 9 0 1 0 -18 0M9.5 8v8l7 -4z",
        "piezas": "M3 3h8v8H3zM13 3h8v8h-8zM3 13h8v8H3zM13 13h8v8h-8z",
        "guitarra": "M20 3l-8 8M18 2l4 4M12 11c-2 -2 -4.5 -1.5 -5 0.5C6.5 13 5 12.5 4 14c-1.5 2 -1 4.5 1 6s4.5 1.5 6 0c1 -1.5 0.5 -2.5 2 -3c2 -0.5 2.5 -3 0.5 -5zM8.5 16h0.1",
        "piano": "M3 4h18v16H3zM8 4v9M12 4v9M16 4v9M8 13v7M12 13v7M16 13v7",
        "bajo": "M2 12c2.5 -9 5 -9 7.5 0s5 9 7.5 0s3 -7 5 -7",
        "cuerdas": "M4 3c6 5 6 13 0 18M4 3v18M9 12h12M18 9l3 3l-3 3",
        "sinte": "M2 12h4l3 -8l4 16l3 -8h6",
        "metales": "M2 10v4h9l7 5V5l-7 5zM21 9v6M5 14v4M8 14v4",
        "maderas": "M4 20L19 5M16 3l5 5M8 14l2 2M11 11l2 2M14 8l2 2",
        "fijo": "M3 12h18",
        "crece": "M3 19L21 5M14 5h7v7",
        "respira": "M2 12c3 -8 5 -8 7.5 0s5 8 7.5 0s3 -6 5 -6",
        "paneo": "M3 12h18M7 8l-4 4l4 4M17 8l4 4l-4 4",
        "abre": "M3 18h5c5 0 5 -11 13 -11M3 21h18",
        "todo": "M3 6h18v12H3z",
        "bucle": "M17 2l4 4l-4 4M21 6H8a5 5 0 0 0 -5 5M7 22l-4 -4l4 -4M3 18h13a5 5 0 0 0 5 -5",
        "seccion": "M4 3v18M20 3v18M4 8h16M4 16h16",
        "tiempo": "M3 12a9 9 0 1 0 18 0a9 9 0 1 0 -18 0M12 7v5l4 2",
        "tono": "M10 18V4c1 3 6 3 6 7M4 18a3 3 0 1 0 6 0a3 3 0 1 0 -6 0",
        "nivel": "M5 21V3M12 21V3M19 21V3M2.5 15h5M9.5 8h5M16.5 12h5",
        "plan": "M12 2l2.2 6.8L21 11l-6.8 2.2L12 20l-2.2 -6.8L3 11l6.8 -2.2zM19 17v5M16.5 19.5h5",
        "mas": "M12 4v16M4 12h16",
        "quitar": "M6 6l12 12M18 6L6 18",
        "rehacer": "M20 4v6h-6M20 10a8 8 0 1 0 1 6",
        "ajustes": "M4 7h16M4 17h16M7 7a2 2 0 1 0 4 0a2 2 0 1 0 -4 0M13 17a2 2 0 1 0 4 0a2 2 0 1 0 -4 0",
        "bajar": "M12 3v12M7 10l5 5l5 -5M4 20h16",
        "hecho": "M4 12.5l5 5L20 6.5",
        "aviso": "M12 3l10 18H2zM12 10v5M12 18v0.1",
        "info": "M3 12a9 9 0 1 0 18 0a9 9 0 1 0 -18 0M12 11v6M12 7.5v0.1",
        "metro": "M8 3h8l4 18H4zM12 16L18 6M5.5 16h13",
        "deshacer": "M4 9h10a6 6 0 0 1 0 12h-4M9 4L4 9l5 5",
        "rehacer2": "M20 9H10a6 6 0 0 0 0 12h4M15 4l5 5l-5 5",
        "ancho": "M3 5v14M21 5v14M7 12h10M10 9l-3 3l3 3M14 9l3 3l-3 3",
        "altavoz": "M4 9v6h4l5 4V5L8 9zM16 9a4 4 0 0 1 0 6M18.5 6.5a8 8 0 0 1 0 11",
        "bus": "M4 5h6v6H4zM14 13h6v6h-6zM7 11v5h7",
        "fadein": "M3 20L20 4V20z",
        "fadeout": "M4 4L21 20H4z",
        "sinfade": "M3 20L20 4V20zM4 4L20 20",
        "letra": "M4 6h16M4 12h16M4 18h9",
        "chispa": "M12 2l2.6 7.4L22 12l-7.4 2.6L12 22l-2.6 -7.4L2 12l7.4 -2.6z"
    })
    readonly property bool known: paths[name] !== undefined
    width: size; height: size
    Shape {
        width: 24; height: 24
        visible: root.known
        preferredRendererType: Shape.CurveRenderer
        transformOrigin: Item.TopLeft
        scale: root.size / 24
        ShapePath {
            strokeColor: root.color; strokeWidth: root.weight
            fillColor: "transparent"; capStyle: ShapePath.RoundCap; joinStyle: ShapePath.RoundJoin
            PathSvg { path: root.known ? root.paths[root.name] : "" }
        }
    }
}
