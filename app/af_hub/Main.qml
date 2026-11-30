import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import QtQuick.Dialogs
ApplicationWindow {
 id:win;visible:true;width:1020;height:690;minimumWidth:850;minimumHeight:590;title:"AF Hub · Tu ecosistema musical";color:"#101823"
 property var packages:hub.packages()
 component Action:Button {id:b;implicitHeight:44;implicitWidth:190;contentItem:Text{text:b.text;color:"#10222a";font.pixelSize:14;horizontalAlignment:Text.AlignHCenter;verticalAlignment:Text.AlignVCenter}background:Rectangle{radius:8;color:b.down?"#43ac99":"#5ddac6"}}
 ColumnLayout {anchors.fill:parent;anchors.margins:32;spacing:22
  RowLayout{Label{text:"AF HUB";font.pixelSize:30;font.bold:true;color:"#eff4f8"}Item{Layout.fillWidth:true}Label{text:"APRENDE · CREA · COMPARTE";font.pixelSize:11;color:"#aebdcc"}}
  Label{text:"Todo tu espacio musical, en un lugar.";color:"#eff4f8";font.pixelSize:22}
  RowLayout{spacing:18;Layout.fillWidth:true
   Repeater{model:[{name:"Cantoria",tag:"Tu academia de voz y canto",detail:"Entrena afinación, técnica vocal y canciones con tu voz.",app:"cantoria"},{name:"AllForOne",tag:"Tu estudio de producción",detail:"Transforma tus ideas en canciones, mezclas y masters.",app:"allforone"}]
    Rectangle{required property var modelData;Layout.fillWidth:true;implicitHeight:220;radius:16;color:"#1b2e3c";border.color:"#35505e"
     ColumnLayout{anchors.fill:parent;anchors.margins:24;spacing:12
      Label{text:modelData.name;color:"#eff4f8";font.pixelSize:26;font.bold:true}
      Label{text:modelData.tag;color:"#5ddac6";font.pixelSize:14}
      Label{text:modelData.detail;color:"#b0bfcd";wrapMode:Text.WordWrap;Layout.fillWidth:true}
      Item{Layout.fillHeight:true}
      Action{text:"Abrir "+modelData.name;Layout.fillWidth:true;onClicked:status.text=hub.launch(modelData.app)}
     }
    }
   }
  }
  Label{text:"Biblioteca compartida";color:"#eff4f8";font.pixelSize:21;font.bold:true}
  Label{text:"Instala un paquete local de confianza. Actualizar o reparar crea una revisión nueva y conserva la anterior.";color:"#b0bfcd";wrapMode:Text.WordWrap;Layout.fillWidth:true}
  RowLayout{Action{text:"Instalar / actualizar";onClicked:packageFolder.open()}Action{text:"Reparar desde paquete";onClicked:packageFolder.open()}Label{text:win.packages.length+" paquetes registrados";color:"#b0bfcd"}}
  RowLayout{Layout.fillWidth:true;TextField{id:packagePath;Layout.fillWidth:true;implicitHeight:44;placeholderText:"O pega aquí la carpeta del paquete local"}Action{text:"Instalar esta carpeta";enabled:packagePath.text.length>0;onClicked:status.text=hub.installFolder(packagePath.text)}}
  ScrollView{Layout.fillWidth:true;Layout.fillHeight:true;contentWidth:availableWidth
   ColumnLayout{width:parent.width
    Repeater{model:win.packages
     RowLayout{required property var modelData;Layout.fillWidth:true;Label{text:modelData.id+" · "+modelData.version;color:"#eff4f8";Layout.fillWidth:true}Action{text:"Comprobar integridad";onClicked:status.text=hub.verify(modelData.id)}}
    }
   }
  }
  Label{id:status;text:"Tus modelos y proyectos existentes se conservan. La descarga de paquetes remotos aún no está habilitada.";color:"#b0bfcd";wrapMode:Text.WordWrap;Layout.fillWidth:true}
 }
 FolderDialog{id:packageFolder;title:"Seleccionar paquete local con package.json";options:FolderDialog.DontUseNativeDialog;onAccepted:status.text=hub.installFolder(String(selectedFolder))}
 Connections{target:hub;function onMessage(text){status.text=text}function onUpdated(){win.packages=hub.packages()}}
}

