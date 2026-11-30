import QtQuick
Item {
    id: neck
    property bool bass: false
    property int frets: bass ? 17 : 13
    property var tuning: bass ? [43,38,33,28] : [64,59,55,50,45,40]
    property var names: ["Do","Do#","Re","Re#","Mi","Fa","Fa#","Sol","Sol#","La","La#","Si"]
    signal played(int midi)
    Rectangle { anchors.fill:parent; radius:10; color:"#283944"; border.color:"#566878" }
    Repeater { model:neck.tuning
        Item { required property int modelData; required property int index
            property int openNote:modelData
            x:0; y:index*neck.height/neck.tuning.length; width:neck.width; height:neck.height/neck.tuning.length
            Rectangle { x:0;y:parent.height/2;width:parent.width;height:1+index*.25;color:"#9facae" }
            Repeater {model:neck.frets
                Item {required property int index
                    x:index*parent.width/neck.frets;width:parent.width/neck.frets;height:parent.height
                    Rectangle{x:width-1;width:1;height:parent.height;color:"#687a80"}
                    Rectangle{anchors.centerIn:parent;width:Math.min(30,parent.width-6);height:26;radius:13;color:area.pressed?"#5ddac6":"#152934";border.color:"#4f6e76"
                        Text{anchors.centerIn:parent;text:neck.names[(parent.parent.parent.openNote+index)%12];color:area.pressed?"#101823":"#e7eff3";font.pixelSize:10}
                    }
                    MouseArea{id:area;anchors.fill:parent;onPressed:neck.played(parent.parent.openNote+index)}
                    Accessible.role:Accessible.Button
                    Accessible.name:"Cuerda " + (parent.index+1) + ", traste " + index + ", " + neck.names[(parent.openNote+index)%12]
                }
            }
        }
    }
}
