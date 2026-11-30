import QtQuick

// Modelo estable para Repeater: sigue a un array de JS por su clave. Con `model: array`, Qt rehace TODAS las filas cada
// vez que cambia algo; con esto cada fila vive mientras exista su clave y solo se actualizan sus datos.
// La fila pide `required property string mkey` y lee `modelo.map[mkey]`.
ListModel {
    id: km
    property var rows: []
    property string key: "uid"
    property var map: ({})
    property var keys: []
    onRowsChanged: sync()
    function sync() {
        var want = [], now = ({}), seen = ({}), i, k
        for (i = 0; i < rows.length; i++) {
            k = String(rows[i][key])
            if (seen[k]) k += "#" + i
            seen[k] = true; want.push(k); now[k] = rows[i]
        }
        for (k in map) if (now[k] === undefined && keys.indexOf(k) >= 0) now[k] = map[k]    // la fila que se va, hasta que se vaya
        map = now
        var cur = keys.slice()
        for (i = cur.length - 1; i >= 0; i--) if (!seen[cur[i]]) { km.remove(i); cur.splice(i, 1) }
        for (i = 0; i < want.length; i++) {
            if (cur[i] === want[i]) continue
            var at = cur.indexOf(want[i], i)
            if (at >= 0) { km.move(at, i, 1); cur.splice(i, 0, cur.splice(at, 1)[0]) }
            else { km.insert(i, { mkey: want[i] }); cur.splice(i, 0, want[i]) }
        }
        keys = cur
    }
}
