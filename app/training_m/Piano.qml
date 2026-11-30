import QtQuick

Item {
    id: piano
    signal played(int midi)
    property int first: 48
    property int activeNote: -1
    property var whites: [0,2,4,5,7,9,11,12,14,16,17,19,21,23,24]
    property var blacks: [{n:1,p:0.68},{n:3,p:1.68},{n:6,p:3.68},{n:8,p:4.68},{n:10,p:5.68},{n:13,p:7.68},{n:15,p:8.68},{n:18,p:10.68},{n:20,p:11.68},{n:22,p:12.68}]
    property var names: ["Do","Do#","Re","Re#","Mi","Fa","Fa#","Sol","Sol#","La","La#","Si"]
    Repeater {
        model: piano.whites
        Rectangle {
            required property int modelData
            required property int index
            x: index * piano.width / 15; width: piano.width / 15 - 2; height: piano.height
            radius: 5; color: mouse.pressed || piano.activeNote === piano.first+modelData ? "#55d8c4" : "#e8edf2"
            Text { anchors.bottom: parent.bottom; anchors.bottomMargin: 12; anchors.horizontalCenter: parent.horizontalCenter; text: piano.names[modelData%12]; color: "#243440"; font.pixelSize: 12 }
            MouseArea { id: mouse; anchors.fill: parent; onPressed: piano.played(piano.first+modelData) }
            Accessible.role: Accessible.Button
            Accessible.name: "Tocar " + piano.names[modelData%12] + " MIDI " + (piano.first+modelData)
        }
    }
    Repeater {
        model: piano.blacks
        Rectangle {
            required property var modelData
            x: modelData.p * piano.width / 15; width: piano.width / 15 * .62; height: piano.height * .61
            radius: 4; color: blackMouse.pressed || piano.activeNote === piano.first+modelData.n ? "#55d8c4" : "#192330"
            border.color: "#0a1017"
            MouseArea { id: blackMouse; anchors.fill: parent; onPressed: piano.played(piano.first+modelData.n) }
            Accessible.role: Accessible.Button
            Accessible.name: "Tocar " + piano.names[modelData.n%12] + " MIDI " + (piano.first+modelData.n)
        }
    }
}
