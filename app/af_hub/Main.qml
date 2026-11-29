import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
ApplicationWindow {
    visible: true; width: 820; height: 500
    minimumWidth: 640; minimumHeight: 400
    title: "AF Hub · Ecosistema musical"
    ColumnLayout {
        anchors.fill: parent; anchors.margins: 28; spacing: 20
        Label { text: "AF HUB"; font.pixelSize: 32; font.bold: true }
        Label { text: hub.status(); wrapMode: Text.WordWrap; Layout.fillWidth: true }
        Button { text: "Abrir AllForOne"; Layout.fillWidth: true; onClicked: status.text = hub.launch("allforone") }
        Button { text: "Abrir Training M"; Layout.fillWidth: true; onClicked: status.text = hub.launch("training_m") }
        Label { text: "Instalación local verificada: AFHub.bat install CARPETA\nActualización: update · Reparación desde el paquete original: repair\nDescargas, firmas e instaladores independientes: pendientes."; wrapMode: Text.WordWrap; Layout.fillWidth: true }
        Item { Layout.fillHeight: true }
        Label { id: status; Layout.fillWidth: true; wrapMode: Text.WordWrap }
    }
}
