import QtQuick
import QtQuick.Controls.Basic as B
import "../theme"
import "../controls"

// Nube: versiones completas del proyecto en la carpeta que sincroniza tu servicio (cloud.py). Subir, ver y abrir.
B.Popup {
    id: root
    property var studio
    readonly property var pj: studio ? studio.project : null
    property var places: []
    property string place: ""
    property string who: ""
    property var projects: []                    // {name, versions: […]}
    property string open_: ""                    // proyecto desplegado
    property string format: "afo"
    property string busy: ""
    property bool listing: false
    readonly property bool canPush: !!studio && studio.engineOk && studio.tracks.length > 0 && !!place && !busy

    modal: true
    focus: true
    width: Math.min(680, (parent ? parent.width : 800) - 40)
    x: ((parent ? parent.width : 800) - width) / 2
    y: 80
    padding: 16
    closePolicy: B.Popup.CloseOnEscape
    background: Rectangle { color: Theme.s2; border.width: 1; border.color: Theme.line; radius: Theme.radius }
    onOpened: refresh()

    function refresh() {
        var r = studio.call("cloudInfo")
        if (!r.ok) { studio.toast(r.error); return }
        places = r.places; who = r.who; place = r.place
        reload()
    }
    function reload() {
        projects = []
        if (!place) return
        listing = true
        studio.call("cloudList", place)
    }
    function pick(p) { place = p; studio.call("cloudSet", JSON.stringify({ place: p })); reload() }
    function addFolder() {
        var r = studio.call("cloudAddPlace", "")
        if (r.ok) refresh(); else if (!r.cancelled) studio.toast(r.error)
    }
    function push(note) {
        if (!canPush) return false
        if (format === "als") return pj.exportAls(place + "/AllForOne/Ableton")
        studio.call("cloudSet", JSON.stringify({ who: whoIn.text }))
        var r = studio.call("cloudPublish", JSON.stringify(pj.snapshot()), pj.name || "Proyecto", place, whoIn.text, note || "")
        if (!r.ok) { studio.toast(r.error); return false }
        busy = "Subiendo…"
        return true
    }
    function get(path) {
        if (busy) return false
        var r = studio.call("cloudFetch", path)
        if (!r.ok) { studio.toast(r.error); return false }
        busy = "Abriendo…"
        return true
    }
    property var last: null
    function onEvent(ev) {
        last = ev
        if (ev.type === "cloudList") {
            if (ev.place !== place) return
            listing = false
            projects = ev.ok ? ev.projects : []
            if (!ev.ok) studio.toast(ev.error)
            if (!open_ && projects.length) open_ = pj.cloud && projects.some(function (p) { return p.project === pj.cloud.project }) ? pj.cloud.project : projects[0].project
            return
        }
        busy = ""
        if (!ev.ok) { studio.toast(ev.error); return }
        if (ev.type === "cloudPush") {
            pj.cloud = { project: ev.project, rev: ev.rev }; studio.markDirty()
            noteIn.text = ""; open_ = ev.project
            studio.toast("Versión " + ev.n + " en la nube" + (ev.missing.length ? " · faltaban " + ev.missing.length + " archivos" : "")
                         + (ev.newer.length ? " · " + (ev.newer[0].who || "Otra persona") + " había subido la " + ev.newer[0].n + ": quedan las dos" : ""))
            reload()
        } else if (ev.type === "cloudFetched") {
            close()
            studio.openFromOutside(ev.afo)
        }
    }
    function mb(n) { return n > 1073741824 ? (n / 1073741824).toFixed(1) + " GB" : Math.max(1, Math.round(n / 1048576)) + " MB" }

    component Field: Rectangle {
        property alias text: ti.text
        property string hint: ""
        height: 30; color: Theme.input; border.width: 1; border.color: ti.activeFocus ? Theme.focus : Theme.line
        TextInput { id: ti; x: 8; width: parent.width - 16; anchors.verticalCenter: parent.verticalCenter; clip: true; selectByMouse: true; maximumLength: 120
                    color: Theme.ink; font.family: Theme.font; font.pixelSize: 13; Accessible.name: parent.hint
                    Text { visible: !ti.text && !ti.activeFocus; text: parent.parent.hint; color: Theme.inkDim; font: ti.font } }
    }

    contentItem: Column {
        spacing: 12
        Item {
            width: parent.width; height: 26
            Text { anchors.verticalCenter: parent.verticalCenter; text: "Nube"; color: Theme.ink; font.family: Theme.font; font.pixelSize: 18; font.weight: 800 }
            Text { anchors.right: closeB.left; anchors.rightMargin: 10; anchors.verticalCenter: parent.verticalCenter; text: root.busy; color: Theme.ink; font.family: Theme.font; font.pixelSize: 13 }
            NeoButton { id: closeB; anchors.right: parent.right; text: "Cerrar"; fontSize: 12; padY: 3; onClicked: root.close() }
        }
        Flow {
            width: parent.width; spacing: 6
            Repeater {
                model: root.places
                NeoButton { required property var modelData
                            objectName: "cloudPlace"
                            text: modelData.name; fontSize: 13; padY: 4; pressedState: modelData.path === root.place
                            color: pressedState ? Theme.pressedBg : Theme.button; textColor: pressedState ? Theme.pressedInk : Theme.ink
                            tip: modelData.path; onClicked: root.pick(modelData.path) }
            }
            NeoButton { text: "+ Carpeta…"; fontSize: 13; padY: 4; tip: "Cualquier carpeta que se sincronice o se comparta en red"; onClicked: root.addFolder() }
        }
        Text { visible: !root.places.length; width: parent.width; wrapMode: Text.Wrap; color: Theme.ink; font.family: Theme.font; font.pixelSize: 13
               text: "Elige la carpeta de tu servicio de nube" }
        Rectangle { width: parent.width; height: 1; color: Theme.line }
        Row {
            width: parent.width; spacing: 6
            Field { id: whoIn; width: 150; hint: "Tu nombre"; text: root.who }
            Field { id: noteIn; width: parent.width - whoIn.width - fmt.width - up.width - 18; hint: "Qué cambia"; visible: root.format === "afo" }
            Item { visible: root.format !== "afo"; width: parent.width - whoIn.width - fmt.width - up.width - 18; height: 1 }
            Select { id: fmt; width: 130; height: 30; options: [["afo", "AllForOne"], ["als", "Ableton"]]; current: root.format; tip: "Formato"
                     onPicked: function (v) { root.format = v } }
            NeoButton { id: up; objectName: "cloudPush"; text: "Subir"; fontSize: 13; padY: 5; enabled: root.canPush; opacity: enabled ? 1 : 0.5
                        color: Theme.accent; textColor: Theme.inkOnAccent
                        tip: "Sube una versión nueva con todos sus audios; no pisa ninguna"; onClicked: root.push(noteIn.text) }
        }
        Text { visible: !!root.place && !root.projects.length; color: Theme.inkDim; font.family: Theme.font; font.pixelSize: 13
               text: root.listing ? "Mirando…" : "Todavía no hay proyectos aquí" }
        ListView {
            objectName: "cloudList"
            width: parent.width; height: Math.min(contentHeight, Math.max(160, (root.parent ? root.parent.height : 700) - 330)); clip: true
            model: root.projects; spacing: 4
            boundsBehavior: Flickable.StopAtBounds
            B.ScrollBar.vertical: B.ScrollBar {}
            delegate: Column {
                id: pr
                required property var modelData
                readonly property bool on: root.open_ === modelData.project
                width: ListView.view.width - 10
                Rectangle {
                    width: parent.width; height: 34; color: hh.hovered ? Theme.pn2 : Theme.device; radius: Theme.radius
                    HoverHandler { id: hh }
                    Reach { name: pr.modelData.name; on: pr.on; onAct: root.open_ = pr.on ? "" : pr.modelData.project }
                    TapHandler { onTapped: root.open_ = pr.on ? "" : pr.modelData.project }
                    Text { x: 10; anchors.verticalCenter: parent.verticalCenter; width: parent.width - 170; elide: Text.ElideRight
                           text: (pr.on ? "▾ " : "▸ ") + pr.modelData.name; color: Theme.ink; font.family: Theme.font; font.pixelSize: 14; font.weight: 700 }
                    Text { anchors.right: parent.right; anchors.rightMargin: 10; anchors.verticalCenter: parent.verticalCenter; color: Theme.inkDim
                           text: pr.modelData.versions.length === 1 ? "1 versión" : pr.modelData.versions.length + " versiones"; font.family: Theme.font; font.pixelSize: 13 }
                }
                Repeater {
                    model: pr.on ? pr.modelData.versions : []
                    Item {
                        id: vr
                        required property var modelData
                        readonly property bool mine: !!root.pj && !!root.pj.cloud && root.pj.cloud.rev === modelData.rev
                        width: pr.width; height: 46
                        Column {
                            x: 22; anchors.verticalCenter: parent.verticalCenter; width: parent.width - 210
                            Text { width: parent.width; elide: Text.ElideRight; color: Theme.ink; font.family: Theme.font; font.pixelSize: 13; font.weight: 600
                                   text: "Versión " + vr.modelData.n + (vr.modelData.who ? " · " + vr.modelData.who : "") + (vr.mine ? " · abierta" : "")
                                         + (vr.modelData.tip ? " · rama" : "") }
                            Text { width: parent.width; elide: Text.ElideRight; color: Theme.inkDim; font.family: Theme.font; font.pixelSize: 12
                                   text: vr.modelData.at.replace("T", " ").slice(0, 16) + " · " + root.mb(vr.modelData.size) + (vr.modelData.note ? " · " + vr.modelData.note : "") }
                        }
                        Row {
                            anchors.right: parent.right; anchors.verticalCenter: parent.verticalCenter; spacing: 6
                            NeoButton { text: "Carpeta"; fontSize: 12; padY: 3; tip: "Ábrela y compártela con el menú de tu servicio"
                                        onClicked: root.studio.call("cloudFolder", vr.modelData.path) }
                            NeoButton { objectName: "cloudOpen"; text: "Abrir"; fontSize: 12; padY: 3; enabled: !root.busy
                                        color: Theme.accent; textColor: Theme.inkOnAccent
                                        tip: vr.modelData.plugins.length ? "Necesita: " + vr.modelData.plugins.join(", ") : "Abre una copia en este equipo"
                                        onClicked: root.get(vr.modelData.path) }
                        }
                    }
                }
            }
        }
    }
}
