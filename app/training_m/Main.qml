import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

ApplicationWindow {
    visible: true
    width: 1000; height: 680
    minimumWidth: 760; minimumHeight: 500
    title: "Training M · Primer recorrido"
    property var current: ({question: "", choices: [], audio: false})
    ColumnLayout {
        anchors.fill: parent; anchors.margins: 24; spacing: 16
        Label { text: "TRAINING M"; font.pixelSize: 28; font.bold: true }
        Label { text: "Contenido inicial · 9 áreas y 12 asociaciones nota-color. Academias completas en desarrollo."; wrapMode: Text.WordWrap; Layout.fillWidth: true }
        ComboBox {
            id: academy; Layout.fillWidth: true
            model: trainer.catalog()
            onCurrentIndexChanged: { current = trainer.exercise(currentIndex); feedback.text = "" }
            Component.onCompleted: current = trainer.exercise(currentIndex)
        }
        Label { text: current.question || ""; font.pixelSize: 22; wrapMode: Text.WordWrap; Layout.fillWidth: true }
        Button { text: "Escuchar nota"; visible: current.audio || false; onClicked: feedback.text = trainer.listen(academy.currentIndex) }
        GridLayout {
            Layout.fillWidth: true
            columns: (current.choices || []).length > 4 ? 3 : 1
            Repeater {
                model: current.choices || []
                Button {
                    required property string modelData
                    required property int index
                    Layout.fillWidth: true; implicitHeight: 36
                    text: modelData
                    onClicked: { feedback.text = trainer.answer(academy.currentIndex, index); progress.text = trainer.summary() }
                }
            }
        }
        Label { id: feedback; Layout.fillWidth: true; wrapMode: Text.WordWrap }
        Item { Layout.fillHeight: true }
        Label { id: progress; text: trainer.summary() }
    }
}
