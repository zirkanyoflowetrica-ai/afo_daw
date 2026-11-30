import QtQuick
import QtQuick.Controls.Basic as B
import "../theme"
import "../controls"

// Guía sobre las órdenes existentes: no contiene otro mezclador ni otro generador.
B.Popup {
    id: root
    property var studio
    property int step: 0
    readonly property var steps: [
        ["01 · Del silencio a la canción", "Horizonte se creó desde una letra original con ACE-Step local, incluyendo la voz en español. Después se separó con Demucs. Abre el proyecto inicial para trabajar con esos audios. Guarda cualquier trabajo actual antes de abrirlo.", "Abrir proyecto inicial", "initial"],
        ["02 · Escucha y organiza", "Pulsa Espacio para escuchar. Selecciona Voz y usa Solo. F5 abre el Arreglo; F6, el Mezclador. El Inspector, la tira y los efectos corresponden a la misma pista. No necesitas importar el audio otra vez.", "Ir al Arreglo", "view.arrange"],
        ["03 · Explora alternativas", "F8 abre Explorar sonidos: contexto a la izquierda, variantes por instrumento en el centro y destino a la derecha. Elegir una variante cambia la toma del borrador. Arrastrarla a una pista conserva la anterior como toma; Ctrl+Z revierte el cambio. Cierra con Esc para continuar.", "Explorar sonidos", "view.lab"],
        ["04 · Mezcla en la misma consola", "Abre Mezcla automática, revisa roles y pulsa Mezclar. Sus decisiones aparecen en los mismos faders, envíos e inserts. Puedes retocarlos a mano, comparar A/B y deshacer la mezcla desde el Mezclador. La voz del tutorial ya tiene el rol Voz principal.", "Abrir mezcla automática", "mix.auto"],
        ["05 · Un único master", "Master automático mide lo que suena y añade efectos editables a la salida MASTER. Después abre su cadena en el Mezclador. A/B permite comparar; las versiones conservan los ajustes. Espera a que termine la medición antes de continuar.", "Masterizar", "mix.master"],
        ["06 · Guarda y exporta", "Guarda una copia con Archivo > Guardar como. Exporta desde Archivo > Exportar. El ejemplo incluye versiones inicial, mezclada y masterizada y un WAV final; son etapas de una misma sesión, no motores distintos. Puedes abrir el resultado para comparar después de guardar tu trabajo.", "Abrir resultado", "final"]
    ]
    function act() {
        var id = steps[step][3]
        if (id === "initial" || id === "final") {
            if (studio.dirty) { studio.toast("Guarda los cambios del proyecto actual antes de abrir el tutorial"); return }
            if (studio.project.open(tutorialFolder + (id === "initial" ? "/01_Horizonte_inicio.afo" : "/03_Horizonte_master.afo"))) studio.view = "arrange"
        } else studio.runAction(id)
        close()
    }
    width: Math.min(560, parent.width - 40)
    height: Math.min(420, parent.height - 100)
    x: parent.width - width - 20; y: 76
    padding: 20; modal: false; focus: true
    closePolicy: B.Popup.CloseOnEscape
    background: Rectangle { color: Theme.s1; radius: Theme.radius; border.color: Theme.focus }
    contentItem: Column {
        spacing: 16
        Row {
            width: parent.width; spacing: 8
            Text { width: parent.width - 80; text: "ALLFORONE · HORIZONTE"; color: Theme.accent; font.family: Theme.font; font.pixelSize: 16; font.bold: true }
            NeoButton { text: "Cerrar"; fontSize: 12; tip: "Cierra la guía (Esc). F1 vuelve al mismo paso."; onClicked: root.close() }
        }
        Text { width: parent.width; text: root.steps[root.step][0]; color: Theme.ink; font.family: Theme.font; font.pixelSize: 20; font.bold: true; wrapMode: Text.Wrap }
        Text { width: parent.width; text: root.steps[root.step][1]; color: Theme.ink; font.family: Theme.font; font.pixelSize: 14; wrapMode: Text.Wrap }
        NeoButton { text: root.steps[root.step][2]; color: Theme.accent; textColor: Theme.inkOnAccent; fontSize: 13; tip: "Ejecuta la orden del programa; la guía se cierra para dejarte trabajar"; onClicked: root.act() }
        Row {
            spacing: 12
            NeoButton { text: "Anterior"; enabled: root.step > 0; tip: "Paso anterior"; onClicked: root.step-- }
            Text { text: (root.step + 1) + " / " + root.steps.length; color: Theme.inkDim; font.family: Theme.font; font.pixelSize: 13; height: 28; verticalAlignment: Text.AlignVCenter }
            NeoButton { text: "Siguiente"; enabled: root.step < root.steps.length - 1; tip: "Paso siguiente (no ejecuta acciones)"; onClicked: root.step++ }
        }
        Text { text: "F1 · Retomar el tutorial en cualquier momento"; color: Theme.inkDim; font.family: Theme.font; font.pixelSize: 12 }
    }
}
