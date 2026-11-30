import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import QtQuick.Dialogs

ApplicationWindow {
    id: win
    visible: true; width: 1360; height: 860
    minimumWidth: 1000; minimumHeight: 700
    title: "Training M · Aprende, toca, crea"
    color: "#101823"
    property color accent: "#5ddac6"
    property color ink: "#eff4f8"
    property color muted: "#b0bfcd"
    property string page: "Aprender"
    property string route: "Piano"
    property int routeLevel: 0
    property int quizIndex: -1
    property int academyIndex: 0
    property var current: ({question:"", choices:[], audio:false, color:""})
    property var lessonData: trainer.lesson(0)
    property var performance: ({notes:[], elapsed:0, score:0, finished:true})
    property string status: "Elige una ruta para comenzar. Tu progreso se guarda en este equipo."
    property string stats: trainer.summary()
    property var rows: trainer.progressRows()
    property bool running: false
    property var noteNames: ["Do","Do#","Re","Re#","Mi","Fa","Fa#","Sol","Sol#","La","La#","Si"]
    property var academics: ["Vocal","Oído musical","Oído técnico","Teoría","Instrumentos","Composición","Producción","Mezcla y mastering","Herramientas"]
    property bool wasVocalPage: false
    onPageChanged: {
        if (wasVocalPage && page !== "Voz") { vocal.stop(); refreshStats() }
        wasVocalPage = page === "Voz"
    }
    function openVoice(index) { trainer.stop(); running = false; page = "Voz"; vocalPanel.selectExercise(index) }
    function refreshStats() { stats=trainer.summary(); rows=trainer.progressRows() }
    function beginQuiz() { running=false; trainer.stop(); quizIndex=-1; current=trainer.newPractice(kind.currentText, difficulty.currentIndex+1); answerText.text=""; page="Gimnasio"; status="Escucha primero; responde cuando estés listo." }
    function beginPlay(level) {
        routeLevel=level; page="Tocar"; performance=trainer.startPerformance(route,level)
        running=!!performance.ok
        status=running ? "Prepárate: toca cada nota al cruzar la línea. A S D F G H J K o teclado en pantalla." : performance.error
        playArea.forceActiveFocus()
    }
    component Action: Button {
        id: btn
        property bool primary: false
        implicitHeight: 44; implicitWidth: Math.max(120, contentItem.implicitWidth+32)
        font.family: "Space Grotesk"; font.pixelSize: 14
        contentItem: Text { text: btn.text; color: btn.primary ? "#10222a" : win.ink; font: btn.font; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter; elide: Text.ElideRight }
        background: Rectangle { radius: 8; color: btn.down ? "#4aa795" : btn.primary ? win.accent : btn.hovered ? "#344656" : "#263644"; border.color: btn.activeFocus ? win.accent : "transparent"; border.width: 2 }
    }
    component Copy: Label { color: win.muted; font.pixelSize: 14; wrapMode: Text.WordWrap }
    component Heading: Label { color: win.ink; font.pixelSize: 25; font.bold: true; wrapMode: Text.WordWrap }
    Rectangle {
        id: sidebar; width: 222; anchors.top: parent.top; anchors.bottom: parent.bottom; color: "#16222f"
        Column {
            anchors.fill: parent; anchors.margins: 22; spacing: 10
            Row { spacing: 8
                Rectangle { width:32; height:32; radius:10; color:win.accent; Text { anchors.centerIn:parent; text:"M"; font.bold:true; font.pixelSize:22; color:"#10222a" } }
                Label { text:"TRAINING M"; color:win.ink; font.pixelSize:18; font.bold:true; anchors.verticalCenter:parent.verticalCenter }
            }
            Item { width:1; height:32 }
            Copy { text:"TU ACADEMIA MUSICAL"; font.pixelSize:10; font.letterSpacing:1.2 }
            Repeater {
                model: ["Aprender","Voz","Academias","Gimnasio","Laboratorio","Herramientas","Mi progreso"]
                Action { required property string modelData; width:178; text:modelData; primary:win.page===modelData
                    onClicked: { if(win.running) { trainer.stop(); win.running=false }; win.page=modelData; if(modelData==="Gimnasio" && !current.choices.length) beginQuiz(); refreshStats() } }
            }
            Item { width:1; height:24 }
            Rectangle { width:178; height:1; color:"#354453" }
            Copy { width:178; text:"APRENDE A TU RITMO"; font.pixelSize:10; font.letterSpacing:1 }
            Copy { width:178; text:"Escucha, practica y lleva tus ideas al estudio AllForOne." }
        }
        Copy { anchors.bottom:parent.bottom; anchors.margins:22; anchors.left:parent.left; width:178; text:"Guardado local\n"+win.stats; font.pixelSize:12 }
    }
    Item {
        anchors.left:sidebar.right; anchors.right:parent.right; anchors.top:parent.top; anchors.bottom:footer.top
        ColumnLayout {
            anchors.fill:parent; anchors.margins:28; spacing:18
            RowLayout {
                Layout.fillWidth:true
                ColumnLayout { spacing:4
                    Copy { text:"TU ESPACIO PARA CRECER"; font.pixelSize:10; font.letterSpacing:1.4 }
                    Heading { text:win.page==="Tocar" ? "Toca y sigue el pulso" : win.page }
                }
                Item { Layout.fillWidth:true }
                Rectangle { implicitWidth:156; implicitHeight:34; radius:17; color:"#20362f"; Text { anchors.centerIn:parent; text:"●  Progreso en tu equipo"; color:win.accent; font.pixelSize:11 } }
            }
            ScrollView {
                Layout.fillWidth:true; Layout.fillHeight:true; clip:true
                contentWidth:availableWidth
                ColumnLayout {
                    width:parent.width; spacing:20
                    // Ruta instrumental: elección, lecciones y práctica tocada.
                    ColumnLayout {
                        visible:win.page==="Aprender"; Layout.fillWidth:true; spacing:20
                        RowLayout {
                            Repeater { model:["Piano","Guitarra","Bajo","Voz"]
                                Action { required property string modelData; text:modelData; primary:win.route===modelData; Layout.fillWidth:true; onClicked:win.route=modelData }
                            }
                        }
                        Rectangle {
                            Layout.fillWidth:true; implicitHeight:228; radius:18
                            gradient:Gradient { orientation:Gradient.Horizontal; GradientStop{position:0;color:"#254e53"} GradientStop{position:1;color:"#18313e"} }
                            Column { x:26; y:24; width:parent.width*.56; spacing:14
                                Copy { text:"TU RUTA · "+win.route.toUpperCase(); color:"#a9e4d8"; font.pixelSize:11; font.letterSpacing:1.2 }
                                Heading { text:win.route==="Voz" ? "Encuentra tu nota.\nHazla tuya." : "Una nota hoy.\nTu música mañana."; font.pixelSize:30 }
                                Copy { width:parent.width; text:win.route==="Voz" ? "Escucha una frase y cántala. Sigue tu afinación nota por nota." : "Escucha, reconoce y toca. Practica con notas en movimiento y respuesta inmediata."; color:"#d8e5eb" }
                                Action { text:win.route==="Voz" ? "Entrenar mi voz" : "Comenzar práctica"; primary:true; onClicked: { if(win.route==="Voz") win.openVoice(0); else beginPlay(0) } }
                            }
                            Item {
                                anchors.right:parent.right; anchors.rightMargin:24; anchors.verticalCenter:parent.verticalCenter; width:parent.width*.32; height:170
                                Rectangle { anchors.fill:parent; radius:18; color:"#1b4148"; rotation:-6; border.color:"#48746e" }
                                Text { anchors.top:parent.top; anchors.topMargin:15; anchors.horizontalCenter:parent.horizontalCenter; text:win.route==="Voz" ? "La  •  440 Hz" : win.route==="Piano" ? "Do   Re   Mi   Fa   Sol" : "Mi   La   Re   Sol"; color:win.accent; font.pixelSize:16; font.bold:true }
                                Piano { visible:win.route==="Piano"; anchors.left:parent.left; anchors.right:parent.right; anchors.margins:14; y:62; height:88; onPlayed:m=>win.status=trainer.playNote(m) }
                                Repeater { model:win.route==="Piano" ? 0 : win.route==="Bajo" ? 4 : 6
                                    Rectangle { required property int index; x:18; y:55+index*16; width:parent.width-36; height:2; color:index%2 ? "#acd1ca" : "#6faaa1" }
                                }
                                Repeater { model:win.route==="Piano" ? 0 : 4
                                    Rectangle { required property int index; x:55+index*(parent.width-80)/4; y:50; width:2; height:95; color:"#426f72" }
                                }
                            }
                        }
                        RowLayout { Heading { text:"Tu siguiente paso"; font.pixelSize:21 } Item{Layout.fillWidth:true} Copy{text:"Ruta inicial · 3 prácticas"} }
                        Repeater {
                            model:[{title:"01   Tus primeras notas",body:"Reconoce y toca un recorrido de ocho notas.",tag:"EMPEZAR"},{title:"02   Arpegios con intención",body:"Conecta las notas de un acorde manteniendo el pulso.",tag:"PRACTICAR"},{title:"03   Tu primera melodía",body:"Combina saltos y grados conjuntos en una frase.",tag:"TOCAR"}]
                            Rectangle {
                                required property var modelData; required property int index
                                Layout.fillWidth:true; implicitHeight:92; radius:12; color:"#1b2937"; border.color:"#2d4050"
                                Rectangle { x:16;y:20;width:48;height:48;radius:24;color:"#2c454b"; Text{anchors.centerIn:parent;text:String(index+1);color:win.accent;font.pixelSize:23;font.bold:true} }
                                Column { x:82;y:19;width:parent.width-260;spacing:7; Label{text:modelData.title;color:win.ink;font.pixelSize:16;font.bold:true} Copy{width:parent.width;text:modelData.body;font.pixelSize:12} }
                                Action { anchors.right:parent.right;anchors.rightMargin:16;anchors.verticalCenter:parent.verticalCenter;text:modelData.tag; onClicked: { if(win.route==="Voz") win.openVoice(index); else beginPlay(index) } }
                            }
                        }
                    }
                    VocalPractice { id: vocalPanel; visible: win.page === "Voz"; Layout.fillWidth: true }
                    // Biblioteca de academias: textos y actividades, sin estadísticas inventadas.
                    ColumnLayout { visible:win.page==="Academias"; Layout.fillWidth:true; spacing:16
                        Copy { text:"Construye tu base musical. Cada introducción conecta con una actividad práctica."; Layout.fillWidth:true }
                        GridLayout { columns:3; columnSpacing:14; rowSpacing:14; Layout.fillWidth:true
                            Repeater { model:win.academics
                                Rectangle { required property string modelData; required property int index
                                    Layout.fillWidth:true; implicitHeight:156; radius:12;color:"#1b2937";border.color:"#304251"
                                    Column { anchors.fill:parent; anchors.margins:18;spacing:12
                                        Label{text:String(index+1).padStart(2,"0");color:win.accent;font.pixelSize:24;font.bold:true}
                                        Label{text:modelData;color:win.ink;font.pixelSize:17;font.bold:true}
                                        Action {text:"Abrir lección";height:36;onClicked:{win.academyIndex=index;win.lessonData=trainer.lesson(index);win.page="Lección"}}
                                    }
                                }
                            }
                        }
                    }
                    ColumnLayout { visible:win.page==="Lección";Layout.fillWidth:true;spacing:20
                        Copy{text:win.lessonData.academy || ""}
                        Heading{text:win.lessonData.title || ""}
                        Copy{text:win.lessonData.body || "";font.pixelSize:17;lineHeight:1.4;Layout.fillWidth:true}
                        RowLayout {
                            Action {text:"Comprobar lo aprendido";primary:true;onClicked:{win.quizIndex=win.academyIndex;win.current=trainer.exercise(win.quizIndex);win.page="Gimnasio";answerText.text=""}}
                            Action {text:"Ir al laboratorio";onClicked:win.page="Laboratorio"}
                        }
                    }
                    // Gimnasio auditivo real, con A/B y generador de preguntas.
                    ColumnLayout { visible:win.page==="Gimnasio";Layout.fillWidth:true;spacing:20
                        RowLayout { Layout.fillWidth:true
                            ComboBox {id:kind;Layout.fillWidth:true;model:trainer.practiceKinds();implicitHeight:44;onActivated:beginQuiz()}
                            ComboBox {id:difficulty;model:(kind.currentText==="Intervalos" || kind.currentText==="Acordes") ? ["Inicial","Intermedio"] : ["Inicial"];implicitHeight:44;onActivated:beginQuiz()}
                            Action {text:"Nuevo ejercicio";primary:true;onClicked:beginQuiz()}
                        }
                        Rectangle {Layout.fillWidth:true;implicitHeight:150;radius:16;color:"#1c303d"
                            RowLayout{anchors.fill:parent;anchors.margins:24;spacing:24
                                Rectangle{width:76;height:76;radius:38;color:win.current.color || "#2d5359";border.color:"#88b7b0";Text{anchors.centerIn:parent;text:"♪";font.pixelSize:38;color:"#eef7f8"}}
                                ColumnLayout{Layout.fillWidth:true;Heading{text:win.current.question || "Elige una práctica";Layout.fillWidth:true;font.pixelSize:23}
                                    Copy{text:win.current.color ? "Ayuda nota-color activada · paleta personalizable en Herramientas" : "Escucha con atención. Puedes repetir antes de responder.";Layout.fillWidth:true}
                                }
                            }
                        }
                        RowLayout {
                            Action{text:"▶  Escuchar B";primary:true;enabled:!!win.current.audio;onClicked:win.status=trainer.listen(win.quizIndex)}
                            Action{text:"Referencia A";enabled:win.quizIndex===-1 && !!win.current.audio;onClicked:win.status=trainer.reference()}
                            Action{text:"Detener";onClicked:trainer.stop()}
                        }
                        GridLayout {columns:(win.current.choices || []).length>4 ? 4 : 2;Layout.fillWidth:true;rowSpacing:12;columnSpacing:12
                            Repeater {model:win.current.choices || []
                                Action {required property string modelData;required property int index;Layout.fillWidth:true;text:modelData;onClicked:{answerText.text=trainer.answer(win.quizIndex,index);refreshStats()}}
                            }
                        }
                        Copy{id:answerText;Layout.fillWidth:true;font.pixelSize:17;color:win.ink}
                    }
                    // Interpretación: las notas avanzan según un reloj real y solo puntúan entradas del alumno.
                    ColumnLayout { visible:win.page==="Tocar";Layout.fillWidth:true;spacing:14
                        RowLayout{Copy{text:win.route+" · 80 BPM · margen ±250 ms"} Item{Layout.fillWidth:true} Heading{text:win.performance.score+"%";color:win.accent} Action{text:"Repetir";onClicked:beginPlay(win.routeLevel)} Action{text:"Salir";onClicked:{trainer.stop();win.running=false;win.page="Aprender";refreshStats()}}}
                        Item {
                            id:playArea;Layout.fillWidth:true;implicitHeight:Math.max(180, Math.min(280, win.height-580));clip:true;focus:win.page==="Tocar"
                            Rectangle{anchors.fill:parent;color:"#172733";radius:12}
                            Repeater{model:8;Rectangle{required property int index;x:0;y:20+index*(playArea.height-40)/8;width:playArea.width;height:1;color:"#2b3e4b"}}
                            Rectangle{x:150;y:12;width:3;height:playArea.height-24;color:win.accent}
                            Copy{x:16;y:12;text:win.performance.elapsed<2 ? "PREPÁRATE" : "TOCA AQUÍ";font.pixelSize:11;color:win.accent}
                            Repeater{model:win.performance.notes || []
                                Rectangle{required property var modelData
                                    x:150+(modelData.time-win.performance.elapsed)*135;y:playArea.height-40-(modelData.midi-(win.route==="Bajo"?48:win.route==="Guitarra"?55:60))*(playArea.height-60)/12
                                    width:74;height:26;radius:7;color:modelData.state==="hit"?"#5ddac6":modelData.state==="miss"?"#eb8d82":"#88a9d4"
                                    Text{anchors.centerIn:parent;text:win.noteNames[modelData.midi%12];color:"#101823";font.bold:true;font.pixelSize:12}
                                }
                            }
                            Keys.onPressed:event=>{
                                var codes=[Qt.Key_A,Qt.Key_S,Qt.Key_D,Qt.Key_F,Qt.Key_G,Qt.Key_H,Qt.Key_J,Qt.Key_K]
                                var semitones=[0,2,4,5,7,9,11,12];var i=codes.indexOf(event.key)
                                if(i>=0 && !event.isAutoRepeat){var base=win.route==="Bajo"?48:win.route==="Guitarra"?55:60;win.status=trainer.playNote(base+semitones[i]);event.accepted=true}
                            }
                        }
                        Copy{text:win.running ? "A Do · S Re · D Mi · F Fa · G Sol · H La · J Si · K Do (ruta Piano). También puedes pulsar el teclado." : "Práctica finalizada · "+win.performance.score+"%. Pulsa Repetir para intentarlo de nuevo.";Layout.fillWidth:true}
                        Piano{visible:win.route==="Piano";Layout.fillWidth:true;implicitHeight:126;onPlayed:m=>{win.status=trainer.playNote(m);playArea.forceActiveFocus()}}
                        Fretboard{visible:win.route==="Guitarra" || win.route==="Bajo";bass:win.route==="Bajo";Layout.fillWidth:true;implicitHeight:156;onPlayed:m=>{win.status=trainer.playNote(m);playArea.forceActiveFocus()}}
                    }
                    ColumnLayout {visible:win.page==="Laboratorio";Layout.fillWidth:true;spacing:22
                        Heading{text:"De una idea a tu primera frase"}
                        Copy{text:"Toca libremente. Las teclas producen sonido con el sintetizador nativo compartido de AllForOne.";Layout.fillWidth:true}
                        Piano{Layout.fillWidth:true;implicitHeight:180;onPlayed:m=>win.status=trainer.playNote(m)}
                        Copy{text:"Motivo · notas MIDI separadas por comas"}
                        RowLayout{Layout.fillWidth:true;TextField{id:motif;text:"60,64,67,64,62,65,69,65";Layout.fillWidth:true;implicitHeight:44}SpinBox{id:tempo;from:40;to:220;value:96;editable:true}Action{text:"Escuchar motivo";primary:true;onClicked:win.status=trainer.compose(motif.text,tempo.value)}}
                        RowLayout{Action{text:"Guardar WAV + proyecto AFO";primary:true;onClicked:win.status=trainer.exportProject()}Action{text:"Detener";onClicked:trainer.stop()}}
                        Copy{text:"El proyecto contiene el audio renderizado. Puedes continuar su producción en AFO; el intercambio editable de instrumentos y efectos sigue en desarrollo.";Layout.fillWidth:true}
                    }
                    ColumnLayout {visible:win.page==="Herramientas";Layout.fillWidth:true;spacing:20
                        Heading{text:"Análisis de una toma"}
                        Copy{text:"Escucha una referencia cómoda. Analiza después una toma monofónica de hasta 60 segundos; la medición no diagnostica la salud vocal.";Layout.fillWidth:true}
                        RowLayout{Copy{text:"Nota objetivo MIDI"}SpinBox{id:targetNote;from:36;to:96;value:69;editable:true}Action{text:"Escuchar referencia";primary:true;onClicked:win.status=trainer.playNote(targetNote.value)}}
                        RowLayout{Action{text:"Elegir toma para analizar";onClicked:audioFile.open()}Action{text:"Ir al entrenador vocal";onClicked:win.openVoice(0)}}
                        Rectangle{Layout.fillWidth:true;height:1;color:"#344654"}
                        Heading{text:"Tu paleta nota-color";font.pixelSize:21}
                        Copy{text:"Los colores son una ayuda mnemotécnica. Puedes aprender sin ellos en «Notas sin color».";Layout.fillWidth:true}
                        GridLayout{columns:4;Layout.fillWidth:true;columnSpacing:10;rowSpacing:10
                            Repeater{model:trainer.palette()
                                RowLayout{required property string modelData;required property int index;Layout.fillWidth:true
                                    Rectangle{width:18;height:18;radius:9;color:colorEdit.text}
                                    Copy{text:win.noteNames[index];Layout.preferredWidth:28}
                                    TextField{id:colorEdit;text:modelData;Layout.fillWidth:true;maximumLength:7;onEditingFinished:win.status=trainer.setColor(index,text)}
                                }
                            }
                        }
                    }
                    ColumnLayout{visible:win.page==="Mi progreso";Layout.fillWidth:true;spacing:16
                        Heading{text:win.stats;color:win.accent}
                        Copy{text:"Resultados registrados por tus respuestas y notas tocadas. Una interpretación se supera desde el 80%.";Layout.fillWidth:true}
                        Repeater{model:win.rows
                            Rectangle{required property var modelData;Layout.fillWidth:true;implicitHeight:62;radius:9;color:"#1b2937"
                                RowLayout{anchors.fill:parent;anchors.margins:14;Copy{text:modelData.exercise;Layout.fillWidth:true}Copy{text:modelData.correct+" / "+modelData.attempts+" aciertos";color:win.ink}}
                            }
                        }
                        Action{text:"Exportar mi progreso";primary:true;onClicked:win.status=trainer.exportProgress()}
                    }
                }
            }
        }
    }
    Rectangle{id:footer;anchors.left:sidebar.right;anchors.right:parent.right;anchors.bottom:parent.bottom;height:64;color:"#16222f";border.color:"#2d4050"
        Copy{anchors.fill:parent;anchors.margins:16;text:win.status;verticalAlignment:Text.AlignVCenter;font.pixelSize:12}
    }
    FileDialog{id:audioFile;title:"Seleccionar toma monofónica";options:FileDialog.DontUseNativeDialog;nameFilters:["Audio (*.wav *.flac *.aiff *.ogg)"];onAccepted:win.status=trainer.analyze(String(selectedFile),targetNote.value)}
    Timer{interval:25;repeat:true;running:win.running;onTriggered:{win.performance=trainer.performanceState();if(win.performance.finished){win.running=false;win.status="Práctica finalizada · "+win.performance.score+"%. Tus resultados están guardados.";refreshStats()}}}
}
