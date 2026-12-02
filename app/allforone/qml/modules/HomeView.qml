import QtQuick
import QtQuick.Controls.Basic as B
import "../theme"
import "../controls"

// Panel de inicio (X11), como el de un DAW: a la izquierda Artistas y sus Lanzamientos; a la derecha las
// canciones con su portada, para abrirlas o ver sus visuales y oír su master sin salir. «+ Nuevo» pide el nombre en el sitio (sin ventanas) y
// «Quitar» se confirma con un segundo clic (va a la papelera de la biblioteca, no se borra).
// Doble clic en una canción la abre; arriba, «Proyecto suelto» y «Abrir .afo…»; abajo, Recientes.
Rectangle {
    id: root
    property var studio
    // hay algo que retomar: un proyecto guardado o cambios hechos (la sesión del arranque, sin tocar, no cuenta)
    readonly property bool hasWork: !!studio && (!!studio.project.file || studio.dirty)
    readonly property var pj: studio ? studio.project : null
    color: Theme.surfaceAlpha >= 1 ? Theme.canvas : "transparent"   // con fondo, se ve entero entre las tarjetas

    property var tree: []
    property var recent: []
    property var lost: []                      // sesiones que no se guardaron (recovery.py)
    property string artistPath: ""
    property string releasePath: ""
    property string songPath: ""
    readonly property var artist: find(tree, artistPath)
    readonly property var release: artist ? find(artist.releases, releasePath) : null
    readonly property var song: release ? find(release.songs, songPath) : null

    function find(list, p) { for (var i = 0; i < (list || []).length; i++) if (list[i].path === p) return list[i]; return null }
    function reload() {
        if (!studio) return
        var r = studio.call("libraryTree"); tree = r.ok ? r.tree : []
        var q = studio.call("libraryRecent"); recent = q.ok ? q.recent : []
        var l = studio.call("recoveryList"); lost = l.ok ? l.items : []
        if (!artist && tree.length) artistPath = tree[0].path
        if (artist && !release) releasePath = artist.releases.length ? artist.releases[0].path : ""
    }
    // Crear: artista, lanzamiento o canción (en el sitio; extra = {type, year} para un lanzamiento)
    function create(kind, name, extra) {
        var parent = kind === "release" ? artistPath : kind === "song" ? releasePath : ""
        var r = studio.call("libraryCreate", kind, parent, name, JSON.stringify(extra || {}))
        if (!r.ok) { studio.toast(r.error); return null }
        reload()
        if (kind === "artist") { artistPath = r.item.path; releasePath = "" }
        else if (kind === "release") { artistPath = r.item.artist; releasePath = r.item.path }
        else songPath = r.item.path
        reload()
        return r.item
    }
    function removeItem(path) {
        var r = studio.call("libraryRemove", path)
        if (!r.ok) { studio.toast(r.error); return }
        if (path === artistPath) { artistPath = ""; releasePath = "" }
        if (path === releasePath) releasePath = ""
        studio.toast("Movido a la papelera de la biblioteca")
        reload()
    }
    function openSong(s) { if (s && pj.openSong(s)) studio.view = "arrange" }
    function play(s, what) { media.show(s[what], s.cover, s.name, what === "video") }
    onVisibleChanged: if (visible) reload(); else media.stop()
    Component.onCompleted: reload()

    component Cover: Rectangle {                   // portada de la canción (sin ella, su icono)
        property alias source: img.source
        color: Theme.screen; clip: true
        Icon { anchors.centerIn: parent; visible: img.status !== Image.Ready; name: "cancion"; size: Math.min(64, parent.width * 0.5); color: Theme.screenDim }
        Image { id: img; anchors.fill: parent; fillMode: Image.PreserveAspectCrop; asynchronous: true; sourceSize.width: 640; smooth: true; mipmap: true }
    }

    // ---------- una columna ----------
    component Col: Rectangle {
        id: col
        property string title
        property string kind
        property var items: []
        property string current: ""
        property string empty: ""
        property bool canAdd: true
        property string addTip: ""
        property bool cards: false                // canciones: tarjetas con portada
        property bool single: false               // lanzamiento: elegir Álbum / Single al crearlo
        // REV-04: la columna que toca llenar ahora lleva su «+ Nuevo» con el acento (la acción principal)
        readonly property bool lead: canAdd && !items.length && !adding && !root.hasWork
        signal picked(var it)
        signal opened(var it)
        color: Theme.veil(Theme.panelBody); radius: Theme.radius
        border.width: 1; border.color: Theme.line
        property bool adding: false
        property string relType: "album"
        property var guests: []                   // con quién: rutas de los artistas elegidos
        readonly property var others: !adding || kind === "artist" || !root.artist ? []
            : root.tree.filter(function (a) { return !a.members.length && a.path !== root.artistPath && root.artist.members.indexOf(a.path.split(/[\\/]/).pop()) < 0 })
        readonly property real addH: adding ? addCol.height + 8 : 0
        Column {
            x: 12; y: 10; width: parent.width - 24; spacing: 8
            Row {
                width: parent.width; height: 30
                Text { width: parent.width - addBtn.width; anchors.verticalCenter: parent.verticalCenter
                       text: col.title; color: Theme.ink; elide: Text.ElideRight
                       font.family: Theme.font; font.pixelSize: 15; font.weight: 700 }
                NeoButton { id: addBtn; text: "+ Nuevo"; fontSize: 12; padY: 3; padX: 8; enabled: col.canAdd; opacity: enabled ? 1 : 0.5
                            color: col.lead ? Theme.accent : Theme.button; textColor: col.lead ? Theme.inkOnAccent : Theme.ink
                            tip: col.addTip; onClicked: { col.adding = !col.adding; if (col.adding) nameIn.forceActiveFocus() } }
            }
            Column {                                // nombre en el sitio
                id: addCol
                visible: col.adding; width: parent.width; spacing: 6
                Rectangle {
                    width: parent.width; height: 32; color: Theme.input; border.width: 1; border.color: nameIn.activeFocus ? Theme.focus : Theme.line
                    TextInput {
                        id: nameIn
                        x: 8; width: parent.width - 16; anchors.verticalCenter: parent.verticalCenter
                        color: Theme.ink; font.family: Theme.font; font.pixelSize: 14; selectByMouse: true; clip: true
                        Keys.onEscapePressed: { text = ""; col.adding = false }
                        onAccepted: okBtn.go()
                        Text { visible: !parent.text && !parent.activeFocus; text: "Nombre…"; color: Theme.ink; opacity: 0.7
                               font: parent.font; anchors.verticalCenter: parent.verticalCenter }
                    }
                }
                Text { visible: col.others.length > 0; text: "Con (colaboración)"; color: Theme.ink; font.family: Theme.font; font.pixelSize: 12; font.weight: 600 }
                Flow {
                    objectName: col.kind + "Guests"
                    visible: col.others.length > 0; width: parent.width; spacing: 4
                    Repeater {
                        model: col.others
                        NeoButton {
                            required property var modelData
                            text: (pressedState ? "✓ " : "") + modelData.name; fontSize: 12; padY: 2; padX: 8
                            pressedState: col.guests.indexOf(modelData.path) >= 0
                            color: pressedState ? Theme.pressedBg : Theme.button; textColor: pressedState ? Theme.pressedInk : Theme.ink
                            tip: "Colabora: sale en su perfil, en el tuyo y en el de los dos"
                            onClicked: { var g = col.guests.slice(), i = g.indexOf(modelData.path); if (i < 0) g.push(modelData.path); else g.splice(i, 1); col.guests = g }
                        }
                    }
                }
                Row {
                    spacing: 6
                    NeoButton { visible: col.single; text: "Álbum"; fontSize: 12; padY: 3; pressedState: col.relType === "album"
                                color: pressedState ? Theme.pressedBg : Theme.button; textColor: pressedState ? Theme.pressedInk : Theme.ink
                                tip: "Varias canciones"; onClicked: col.relType = "album" }
                    NeoButton { visible: col.single; text: "Single"; fontSize: 12; padY: 3; pressedState: col.relType === "single"
                                color: pressedState ? Theme.pressedBg : Theme.button; textColor: pressedState ? Theme.pressedInk : Theme.ink
                                tip: "Una sola canción"; onClicked: col.relType = "single" }
                    NeoButton {
                        id: okBtn; text: "Crear"; fontSize: 12; padY: 3; color: Theme.accent; textColor: Theme.inkOnAccent
                        tip: "Crear (Intro); Esc cancela"
                        function go() {
                            if (!nameIn.text.trim()) return
                            if (root.create(col.kind, nameIn.text, { type: col.relType, with: col.guests })) { nameIn.text = ""; col.guests = []; col.adding = false }
                        }
                        onClicked: go()
                    }
                    NeoButton { text: "Cancelar"; fontSize: 12; padY: 3; onClicked: { nameIn.text = ""; col.adding = false } }
                }
            }
            Text { visible: !col.items.length; width: parent.width; wrapMode: Text.Wrap; text: col.empty
                   color: Theme.ink; opacity: 0.8; font.family: Theme.font; font.pixelSize: 13 }
        }
        GridView {
            id: grid
            visible: col.cards
            x: 12; y: 52 + col.addH; width: parent.width - 12; height: parent.height - y - 8
            clip: true
            readonly property int n: Math.max(1, Math.floor(width / 360))
            cellWidth: Math.floor(width / n); cellHeight: Math.round((cellWidth - 28) * 9 / 16) + 96
            model: col.cards ? col.items : []
            interactive: false                 // REV-01: rueda y barra; arrastrar el fondo no mueve la vista
            PanWheel {}
            B.ScrollBar.vertical: ViewBar {}
            delegate: Item {
                id: cell
                required property var modelData
                readonly property bool on: modelData.path === col.current
                width: grid.cellWidth; height: grid.cellHeight
                Rectangle {
                    width: parent.width - 12; height: parent.height - 12; radius: Theme.radius
                    color: ch.hovered ? Theme.pn2 : Theme.device
                    border.width: cell.on ? 2 : 1; border.color: cell.on ? Theme.accent : Theme.line
                    HoverHandler { id: ch }
                    Reach { name: cell.modelData.name; on: cell.on; role: Accessible.ListItem; onAct: cell.on ? col.opened(cell.modelData) : col.picked(cell.modelData) }
                    MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: col.picked(cell.modelData); onDoubleClicked: col.opened(cell.modelData) }
                    Cover { id: cv; x: 8; y: 8; width: parent.width - 16; height: Math.round(width * 9 / 16); source: cell.modelData.cover || "" }
                    Text { x: 10; y: cv.y + cv.height + 6; width: parent.width - 20; elide: Text.ElideRight; text: cell.modelData.name + (cell.modelData.with && cell.modelData.with.length ? " · con " + cell.modelData.with.join(", ") : "")
                           color: Theme.ink; font.family: Theme.font; font.pixelSize: 15; font.weight: 700 }
                    Row {
                        x: 8; anchors.bottom: parent.bottom; anchors.bottomMargin: 8; spacing: 6
                        NeoButton { text: "Abrir"; fontSize: 12; padY: 4; padX: 10; color: Theme.accent; textColor: Theme.inkOnAccent
                                    tip: cell.modelData.hasAfo ? "Abrir el proyecto · guardado " + cell.modelData.modified : "Sin proyecto todavía: ábrela para empezar"
                                    onClicked: { col.picked(cell.modelData); col.opened(cell.modelData) } }
                        NeoButton { objectName: "songVideo"; visible: !!cell.modelData.video; text: "▶ Visuales"; fontSize: 12; padY: 4; padX: 8
                                    tip: "Ver el vídeo de la canción aquí mismo"; onClicked: root.play(cell.modelData, "video") }
                        NeoButton { objectName: "songMaster"; visible: !!cell.modelData.master; text: "▶ Master"; fontSize: 12; padY: 4; padX: 8
                                    tip: "Oír el master exportado"; onClicked: root.play(cell.modelData, "master") }
                    }
                    NeoButton {
                        id: rm2
                        anchors.right: parent.right; anchors.rightMargin: 12; y: 12
                        visible: ch.hovered || arming
                        text: arming ? "¿Quitar?" : "✕"; confirm: "¿Quitar?"; fontSize: 11; padY: 2; padX: 6
                        tip: "Va a la papelera de la biblioteca (no se borra). Pulsa otra vez para confirmar"
                        onClicked: root.removeItem(cell.modelData.path)
                    }
                }
            }
        }
        ListView {
            id: list
            visible: !col.cards
            x: 6; y: 52 + col.addH + (!col.items.length ? 40 : 0)
            width: parent.width - 12; height: parent.height - y - 8
            clip: true; spacing: 2
            model: col.cards ? [] : col.items
            interactive: false                 // REV-01: rueda y barra; arrastrar el fondo no mueve la vista
            PanWheel {}
            B.ScrollBar.vertical: ViewBar {}
            delegate: Rectangle {
                id: row
                required property var modelData
                readonly property bool on: modelData.path === col.current
                width: list.width; height: 40; radius: Theme.radius
                color: on ? Theme.pressedBg : rh.hovered ? Theme.pn2 : "transparent"
                HoverHandler { id: rh }
                Column {
                    x: 10; width: parent.width - 20 - rmBtn.width; anchors.verticalCenter: parent.verticalCenter
                    Text { width: parent.width; elide: Text.ElideRight; text: row.modelData.name
                           color: row.on ? Theme.pressedInk : Theme.ink; font.family: Theme.font; font.pixelSize: 14; font.weight: 600 }
                    Text {
                        width: parent.width; elide: Text.ElideRight
                        text: row.modelData.kind === "release" ? (row.modelData.type === "single" ? "Single" : "Álbum") + " · " + row.modelData.year + " · " + row.modelData.songs.length + (row.modelData.songs.length === 1 ? " canción" : " canciones") + (row.modelData.shared && row.modelData.with.length ? " · con " + row.modelData.with.join(", ") : "")
                            : row.modelData.kind === "song" ? (row.modelData.hasAfo ? "Proyecto guardado · " + row.modelData.modified : "Sin proyecto todavía: ábrela para empezar")
                            : (row.modelData.members.length ? "Colaboración · " : "") + row.modelData.releases.length + (row.modelData.releases.length === 1 ? " lanzamiento" : " lanzamientos")
                        color: row.on ? Theme.pressedInk : Theme.ink; opacity: 0.85; font.family: Theme.font; font.pixelSize: 11 }
                }
                Reach { name: row.modelData.name; on: row.on; role: Accessible.ListItem; onAct: row.on ? col.opened(row.modelData) : col.picked(row.modelData) }
                MouseArea { anchors.fill: parent; onClicked: col.picked(row.modelData); onDoubleClicked: col.opened(row.modelData) }
                NeoButton {
                    id: rmBtn
                    anchors.right: parent.right; anchors.rightMargin: 6; anchors.verticalCenter: parent.verticalCenter
                    visible: !row.modelData.shared && (rh.hovered || row.on || arming)    // lo compartido se quita desde su perfil
                    text: arming ? "¿Quitar?" : "Quitar"; confirm: "¿Quitar?"; fontSize: 11; padY: 2; padX: 6
                    tip: "Va a la papelera de la biblioteca (no se borra). Pulsa otra vez para confirmar"
                    onClicked: root.removeItem(row.modelData.path)
                }
            }
        }
    }

    // ---------- distribución ----------
    Column {
        x: 16; y: 12; width: parent.width - 32; spacing: 12
        Rectangle {
            id: top
            width: parent.width; height: 40; radius: Theme.radius; color: Theme.veil(Theme.canvas)
            Text { anchors.verticalCenter: parent.verticalCenter; text: "Inicio"; color: Theme.ink; leftPadding: Theme.surfaceAlpha < 1 ? 12 : 0; font.family: Theme.font; font.pixelSize: 22; font.weight: 700 }
            Row {
                anchors.right: parent.right; anchors.rightMargin: Theme.surfaceAlpha < 1 ? 6 : 0; anchors.verticalCenter: parent.verticalCenter; spacing: 8
                NeoButton { visible: root.studio && root.studio.tracks.length > 0; text: "Volver al proyecto"; fontSize: 12; padY: 4
                            color: root.hasWork ? Theme.accent : Theme.button; textColor: root.hasWork ? Theme.inkOnAccent : Theme.ink
                            tip: "Seguir con el proyecto abierto (F5)"; onClicked: root.studio.view = "arrange" }
                NeoButton { objectName: "homeAudio"; text: "Audio"; Icon { name: "altavoz"; size: 16 } fontSize: 12; padY: 4
                            tip: "Tarjeta de sonido, frecuencia y búfer (Ctrl+,)"
                            onClicked: root.studio.openAudioSettings() }
                NeoButton { objectName: "homeCloud"; text: "Nube"; fontSize: 12; padY: 4
                            tip: "Proyectos compartidos en tu servicio de nube"; onClicked: root.studio.runAction("file.cloud") }
                NeoButton { objectName: "homeTutorial"; text: "Tutorial"; fontSize: 12; padY: 4
                            tip: "De cero a una canción con voz, mezclada y masterizada, paso a paso (F1)"
                            onClicked: root.studio.runAction("help.tutorial") }
                NeoButton { text: "Abrir…"; fontSize: 12; padY: 4; tip: "Abrir un proyecto de cualquier carpeta (Ctrl+O)"
                            onClicked: { if (root.pj.open("")) root.studio.view = "arrange" } }
                NeoButton { objectName: "homeTemplates"; text: "Plantillas"; fontSize: 12; padY: 4
                            tip: "Empezar con las pistas, efectos y mezcla de otro proyecto"
                            onClicked: root.studio.runAction("file.template") }
                NeoButton { text: "Proyecto suelto"; fontSize: 12; padY: 4
                            tip: "Empezar sin artista ni canción (se guarda donde elijas)"
                            onClicked: { root.pj.newLoose(); root.studio.view = "arrange" } }
            }
        }
        Rectangle {
            id: lostBar
            objectName: "recoverBar"
            visible: root.lost.length > 0
            width: parent.width; height: 48; color: Theme.veil(Theme.panelBody); radius: Theme.radius; border.width: 2; border.color: Theme.accent
            Row {
                x: 12; height: parent.height; spacing: 8
                readonly property var it: root.lost.length ? root.lost[0] : ({ name: "", tracks: 0, time: 0, path: "", file: "" })
                id: lostRow
                Text { anchors.verticalCenter: parent.verticalCenter; color: Theme.ink; font.family: Theme.font; font.pixelSize: 15; font.weight: 700
                       width: Math.min(implicitWidth, lostBar.width - 300); elide: Text.ElideRight
                       text: "Sin guardar: " + lostRow.it.name + " · " + lostRow.it.tracks + " pistas · "
                             + Qt.formatDateTime(new Date(lostRow.it.time * 1000), "d MMM HH:mm") + (root.lost.length > 1 ? " (y " + (root.lost.length - 1) + " más)" : "") }
                NeoButton { objectName: "recoverBtn"; anchors.verticalCenter: parent.verticalCenter; text: "Recuperar"; fontSize: 13; padY: 4
                            color: Theme.accent; textColor: Theme.inkOnAccent
                            tip: "Abre la canción como estaba al cerrarse" + (lostRow.it.file ? " (" + lostRow.it.file + ")" : "") + ". No cambia el archivo guardado"
                            onClicked: { if (root.pj.recover(lostRow.it.path)) root.studio.view = "arrange" } }
                NeoButton { objectName: "discardBtn"; anchors.verticalCenter: parent.verticalCenter; text: arming ? "¿Descartar?" : "Descartar"; confirm: "¿Descartar?"; fontSize: 13; padY: 4
                            tip: "Va a la papelera de recuperación (no se borra). Pulsa otra vez para confirmar"
                            onClicked: { var r = root.studio.call("recoveryDiscard", lostRow.it.path); if (r.ok) root.lost = r.items; else root.studio.toast(r.error) } }
            }
        }
        Row {
            id: cols
            width: parent.width; spacing: 12
            height: root.height - 12 - top.height - 12 - (lostBar.visible ? lostBar.height + 12 : 0) - (bottom.visible ? bottom.height + 12 : 0) - 14
            readonly property real side: Math.max(250, Math.min(330, width * 0.2))
            Column {
                width: cols.side; height: cols.height; spacing: 12
                Col {
                    width: parent.width; height: Math.round((cols.height - 12) * 0.4)
                    title: "Artistas"; kind: "artist"; items: root.tree; current: root.artistPath
                    empty: "+ Nuevo: tu primer artista"
                    addTip: "Crear un artista"
                    onPicked: function (it) { root.artistPath = it.path; root.releasePath = it.releases.length ? it.releases[0].path : ""; root.songPath = "" }
                }
                Col {
                    width: parent.width; height: cols.height - 12 - Math.round((cols.height - 12) * 0.4)
                    title: "Álbumes y singles"
                    kind: "release"; single: true; items: root.artist ? root.artist.releases : []; current: root.releasePath
                    canAdd: !!root.artist
                    empty: root.artist ? "+ Nuevo: álbum o single" : "Elige un artista"
                    addTip: "Crear un álbum o un single de este artista"
                    onPicked: function (it) { root.releasePath = it.path; root.songPath = "" }
                }
            }
            Col {
                objectName: "homeSongs"
                width: cols.width - cols.side - 12; height: cols.height
                title: root.release ? (root.artist.name + " · " + root.release.name) : "Canciones"
                kind: "song"; cards: true; items: root.release ? root.release.songs : []; current: root.songPath
                canAdd: !!root.release && !root.release.partial && !(root.release.type === "single" && root.release.songs.length >= 1)
                empty: root.release ? "+ Nuevo: canción (doble clic la abre)"
                     : root.tree.length ? "Elige un álbum o un single" : "Crea tu artista a la izquierda o toca ya con «Proyecto suelto»"
                addTip: root.release && root.release.type === "single" && root.release.songs.length ? "Un single tiene una sola canción" : "Crear una canción"
                onPicked: function (it) { root.songPath = it.path }
                onOpened: function (it) { root.openSong(it) }
            }
        }
        Rectangle {
            id: bottom
            visible: root.recent.length > 0
            width: parent.width; height: 72
            color: Theme.veil(Theme.panelBody); radius: Theme.radius; border.width: 1; border.color: Theme.line
            Row {
                x: 12; height: parent.height; spacing: 10; width: parent.width - 24; clip: true
                Text { text: "Recientes"; anchors.verticalCenter: parent.verticalCenter; color: Theme.ink
                       font.family: Theme.font; font.pixelSize: 14; font.weight: 700 }
                Repeater {
                    model: root.recent
                    Rectangle {
                        id: rc
                        required property var modelData
                        width: 220; height: 56; radius: Theme.radius; anchors.verticalCenter: parent.verticalCenter
                        color: rcM.containsMouse ? Theme.pn2 : Theme.device; border.width: 1; border.color: Theme.line
                        Cover { x: 4; y: 4; width: 48; height: 48; source: rc.modelData.cover || "" }
                        Column {
                            x: 60; width: parent.width - 66; anchors.verticalCenter: parent.verticalCenter
                            Text { width: parent.width; elide: Text.ElideRight; text: rc.modelData.name; color: Theme.ink; font.family: Theme.font; font.pixelSize: 13; font.weight: 700 }
                            Text { width: parent.width; elide: Text.ElideRight; text: rc.modelData.artist ? rc.modelData.artist + " · " + rc.modelData.release : rc.modelData.modified
                                   color: Theme.inkDim; font.family: Theme.font; font.pixelSize: 11 }
                        }
                        Reach { name: "Abrir " + rc.modelData.name; onAct: { if (root.pj.open(rc.modelData.path)) root.studio.view = "arrange" } }
                        MouseArea { id: rcM; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                                    onClicked: { if (root.pj.open(rc.modelData.path)) root.studio.view = "arrange" } }
                        ToolTipLite { text: rc.modelData.path + " · " + rc.modelData.modified; show: rcM.containsMouse }
                    }
                }
            }
        }
    }
    MediaBox { id: media; objectName: "mediaBox"; studio: root.studio; anchors.fill: parent; z: 5 }
}
