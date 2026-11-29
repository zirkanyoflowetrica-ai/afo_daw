"""Experiencia de canto guiada. Reutiliza el motor y las operaciones verificadas."""
import math
import time
import json
from pathlib import Path
from PySide6.QtCore import Qt,QTimer,QRectF
from PySide6.QtGui import QPainter,QColor,QPen,QFont
from PySide6.QtWidgets import (QWidget,QLabel,QPushButton,QVBoxLayout,QHBoxLayout,
    QGridLayout,QStackedWidget,QFrame,QScrollArea,QDialog,QGroupBox,QSizePolicy)
from .gui import Window,Plot,name
from .academy import LESSONS

PALETTE=dict(bg='#101116',panel='#1b1d27',raised='#252835',text='#f5f3ee',muted='#b5b6c4',lime='#c5f779',lilac='#b5a5fc')
GROUPS=[('Prepara tu voz','Empieza suave y encuentra una zona cómoda.',[0,1,2,20]),
 ('Afina y escucha','Aprende a anticipar y encontrar cada nota.',[3,4,5,6,15,17]),
 ('Controla tu voz','Explora coordinación, movimiento y matices.',[7,8,9,10,11,12]),
 ('Dale intención','Trabaja claridad, fraseo y expresión.',[13,14,16,18,19]),
 ('Lleva tu voz a la música','Graba, practica canciones y explora estilos.',[21,22,23])]

def label(text,kind='body'):
    w=QLabel(text);w.setObjectName(kind);w.setWordWrap(True);return w

def action(text,fn,primary=False):
    b=QPushButton(text);b.setObjectName('primary' if primary else 'secondary');b.setMinimumHeight(44);b.clicked.connect(fn);return b

def column(parent=None,margins=0,spacing=16):
    w=QWidget(parent);v=QVBoxLayout(w);v.setContentsMargins(margins,margins,margins,margins);v.setSpacing(spacing);return w,v

class SingingLane(Plot):
    def paintEvent(self,event):
        p=QPainter(self);p.setRenderHint(QPainter.Antialiasing);p.fillRect(self.rect(),QColor('#141620'))
        left=58;top=28;width=max(1,self.width()-left-20);height=max(1,self.height()-70)
        begin=max(0,self.cursor-3);span=12
        def x(t):return left+(t-begin)/span*width
        def y(n):return top+(self.high-n)/max(1,self.high-self.low)*height
        step=max(2,math.ceil((self.high-self.low)*24/height))
        p.setFont(QFont('Segoe UI',11))
        for n in range(self.low,self.high+1):
            if n%step:continue
            p.setPen(QColor('#2b2e3d'));p.drawLine(left,int(y(n)),self.width()-20,int(y(n)))
            p.setPen(QColor('#b5b6c4'));p.drawText(10,int(y(n))+5,name(n))
        for e in self.events:
            start=e['beat']*60/self.bpm;end=start+e['duration']*60/self.bpm
            if end<begin or start>begin+span:continue
            a=max(left,x(start));b=min(self.width()-20,x(end)-4)
            if b<=a:continue
            p.setPen(Qt.NoPen);p.setBrush(QColor('#b5a5fc'));p.drawRoundedRect(QRectF(a,y(e['midi'])-13,b-a,26),8,8)
            if b-a>=30:
                p.setPen(QColor('#191326'));p.drawText(QRectF(a,y(e['midi'])-13,b-a,26),Qt.AlignCenter,name(e['midi']))
        previous=None
        for f in self.frames:
            t=f['time']-self.offset
            if f['midi']<=0 or not begin<=t<=begin+span:previous=None;continue
            point=(int(x(t)),int(y(f['midi'])))
            p.setPen(QPen(QColor('#c5f779'),3))
            if previous:p.drawLine(*previous,*point)
            else:p.drawPoint(*point)
            previous=point
        p.setPen(QPen(QColor('#f5f3ee'),1));p.drawLine(int(x(self.cursor)),18,int(x(self.cursor)),self.height()-34)
        p.setPen(QColor('#b5b6c4'));p.drawText(left,self.height()-12,'Notas a seguir · lila     Tu voz · lima' if self.events else 'La curva muestra la altura detectada en tu grabación')

class ExperienceWindow(Window):
    def __init__(self,data):
        self.phase='intro';self.testing_input=False
        super().__init__(data)
        # Retain the old coordinator's widgets and signals, reorganize only presentation.
        self.legacy=self.takeCentralWidget();self.legacy.hide()
        self.setWindowTitle('Cantoria · Encuentra tu voz');self.resize(1320,880);self.setMinimumSize(1080,780)
        self.setStyleSheet('''
          QWidget{background:#101116;color:#f5f3ee;font:15px 'Segoe UI';}
          QLabel{background:transparent;} QLabel#eyebrow{color:#c5f779;font-size:12px;font-weight:600;}
          QLabel#hero{font-size:38px;font-weight:700;} QLabel#title{font-size:27px;font-weight:600;}
          QLabel#sub{color:#b5b6c4;font-size:15px;} QLabel#small{color:#b5b6c4;font-size:13px;}
          QLabel#coach{font-size:25px;font-weight:600;}
          QFrame#card{background:#1b1d27;border-radius:18px;} QFrame#card QLabel{background:transparent;}
          QPushButton{border:1px solid #555a70;border-radius:10px;background:#252835;padding:9px 17px;min-height:24px;}
          QPushButton:hover{border-color:#c5f779;} QPushButton:focus{border:2px solid #c5f779;}
          QPushButton#primary{background:#c5f779;color:#172007;border:0;font-weight:700;}
          QPushButton#nav{background:transparent;border:0;text-align:left;padding:13px 18px;color:#b5b6c4;}
          QPushButton#nav:checked{background:#252835;color:#f5f3ee;}
          QScrollArea{border:0;} QComboBox,QSpinBox,QDoubleSpinBox{background:#252835;border:1px solid #555a70;border-radius:7px;padding:8px;min-height:26px;}
          QTextBrowser{background:#1b1d27;border:0;padding:12px;} QProgressBar{background:#252835;border:0;border-radius:4px;max-height:8px;}
          QProgressBar::chunk{background:#c5f779;border-radius:4px;} QDialog,QGroupBox{background:#101116;}
        ''')
        root=QWidget();self.setCentralWidget(root);h=QHBoxLayout(root);h.setContentsMargins(0,0,0,0);h.setSpacing(0)
        sidebar,nav=column(margins=24,spacing=10);sidebar.setFixedWidth(220)
        brand=label('cantoria','title');brand.setStyleSheet('color:#c5f779;font-size:29px;font-weight:700;');nav.addWidget(brand);nav.addWidget(label('ENCUENTRA TU VOZ','small'));nav.addSpacing(32)
        self.nav_buttons=[]
        for title,index in [('Inicio',0),('Aprender',1),('Canciones',4),('Mi voz',3),('Progreso',5)]:
            b=action(title,lambda _,i=index:self.navigate(i));b.setObjectName('nav');b.setCheckable(True);nav.addWidget(b);self.nav_buttons.append((b,index))
        nav.addStretch();nav.addWidget(action('Configuración',lambda:self.settings()));nav.addWidget(label('Tu academia de canto\nHermana de AllForOne','small'));h.addWidget(sidebar)
        content,v=column(margins=28,spacing=18);h.addWidget(content,1)
        header=QHBoxLayout();self.page_title=label('Inicio','small');header.addWidget(self.page_title);header.addStretch();self.input_status=label('Entrada sin comprobar','small');header.addWidget(self.input_status);header.addWidget(action('Probar mi voz',lambda:self.safe(self.test_voice)));v.addLayout(header)
        self.deck=QStackedWidget();v.addWidget(self.deck,1)
        self.toast=label('Elige una práctica para empezar.','small');v.addWidget(self.toast)
        self.build_home();self.build_library();self.build_practice();self.build_voice();self.build_songs();self.build_progress()
        self.settings_dialog=None;self.navigate(0)
        # Reparented Qt widgets retain their old style cache until repolished.
        self.setStyleSheet(self.styleSheet());self.statusBar().hide()

    def card(self):
        w=QFrame();w.setObjectName('card');v=QVBoxLayout(w);v.setContentsMargins(24,24,24,24);v.setSpacing(16);return w,v

    def build_home(self):
        page,v=column(spacing=22);v.addWidget(label('UN ESPACIO PARA APRENDER A CANTAR','eyebrow'));v.addWidget(label('Dale espacio a tu voz.','hero'));v.addWidget(label('Una frase a la vez. Escucha, canta y descubre cómo mejorar.','sub'))
        card,c=self.card();c.addWidget(label('Empieza con una frase sencilla','title'));c.addWidget(label('Primero la escuchas. Después la cantas siguiendo las notas.\nCantoria te muestra lo que ha podido escuchar.','sub'));c.addSpacing(12)
        row=QHBoxLayout();row.addWidget(action('Empezar a cantar  →',lambda:self.open_lesson(3),True));row.addStretch();c.addLayout(row);v.addWidget(card,1)
        row=QHBoxLayout()
        for title,detail,fn in [('Calienta tu voz','Comienza con un humming suave.',lambda:self.open_lesson(2)),('Encuentra cada nota','Practica afinación paso a paso.',lambda:self.open_lesson(3)),('Escucha tu grabación','Abre un audio y explora tu voz.',lambda:self.navigate(3))]:
            tile,t=self.card();t.addWidget(label(title,'body'));t.addWidget(label(detail,'sub'));t.addWidget(action('Explorar  →',fn));row.addWidget(tile)
        v.addLayout(row);v.addWidget(label('La sesión se adapta a la zona que tú confirmes cómoda.','small'));self.deck.addWidget(page)

    def build_library(self):
        scroll=QScrollArea();scroll.setWidgetResizable(True);page,v=column(spacing=24);v.addWidget(label('¿Qué quieres trabajar hoy?','title'));v.addWidget(label('Elige un objetivo. La práctica te guía desde la primera nota.','sub'))
        for title,description,indices in GROUPS:
            v.addWidget(label(title,'title'));v.addWidget(label(description,'sub'));grid=QGridLayout();grid.setSpacing(12)
            for k,index in enumerate(indices):
                b=action(LESSONS[index].title+'  →',lambda _,i=index:self.open_lesson(i));b.setMinimumHeight(58);grid.addWidget(b,k//2,k%2)
            v.addLayout(grid)
        v.addStretch();scroll.setWidget(page);self.deck.addWidget(scroll)

    def build_practice(self):
        page,v=column(spacing=14)
        row=QHBoxLayout();row.addWidget(self.heading);row.addStretch();row.addWidget(action('Personalizar práctica',lambda:self.customize()));v.addLayout(row)
        self.steps=label('01  ESCUCHA     →     02  CANTA     →     03  REVISA','eyebrow');v.addWidget(self.steps)
        self.coach=label('Empieza escuchando la frase.','coach');v.addWidget(self.coach)
        self.instruction=label('Sigue las notas con la mirada. Después será tu turno.','sub');v.addWidget(self.instruction)
        old=self.plot;self.plot=SingingLane();self.plot.setMinimumHeight(235);self.plot.events=old.events;self.plot.bpm=old.bpm;self.plot.low=old.low;self.plot.high=old.high
        v.addWidget(self.plot,1)
        self.feedback=label('Tu voz aparecerá aquí cuando empieces a cantar.','sub');v.addWidget(self.feedback)
        self.level.setTextVisible(False);v.addWidget(self.level)
        actions=QHBoxLayout();self.main_action=action('Escuchar la frase',lambda:self.safe(self.advance),True);actions.addWidget(self.main_action)
        actions.addWidget(action('Volver a escuchar',lambda:self.safe(self.listen)));actions.addWidget(action('Detener',lambda:self.stop_user()));actions.addStretch();v.addLayout(actions)
        self.take_action=action('Escuchar mi toma',lambda:self.safe(self.play_take));self.take_action.setVisible(False);v.addWidget(self.take_action)
        self.result.setVisible(False);self.help.setParent(self.legacy);self.metrics.setParent(self.legacy)
        self.deck.addWidget(page)

    def build_voice(self):
        page,v=column(spacing=14);v.addWidget(label('Escúchate. Descubre tu voz.','title'));v.addWidget(label('Abre una grabación, elige un tramo y sigue la curva de tu voz.','sub'))
        row=QHBoxLayout();row.addWidget(action('Abrir una grabación',lambda:self.safe(self.analyze_file),True));self.record_action=action('Grabar mi voz',lambda:self.safe(self.toggle_recording));row.addWidget(self.record_action);row.addWidget(action('Abrir la última',lambda:self.safe(lambda:self.load_file(self.profile.get('last_file','')))));row.addStretch();v.addLayout(row)
        self.file_title=label('Todavía no has abierto una grabación.','sub');v.addWidget(self.file_title)
        # Keep the actual file curve, not an illustrative waveform.
        old=self.lab_plot;self.lab_plot=SingingLane();self.lab_plot.frames=old.frames;self.lab_plot.setMinimumHeight(230);v.addWidget(self.lab_plot,1)
        row=QHBoxLayout();row.addWidget(self.regions,1);row.addWidget(action('Escuchar este tramo',lambda:self.safe(self.play_region),True));row.addWidget(action('Detener',lambda:self.stop_user()));v.addLayout(row)
        row=QHBoxLayout();row.addWidget(label('Ver desde','small'));row.addWidget(self.seek);row.addStretch();v.addLayout(row)
        detail=action('Ver detalles del análisis',lambda:self.report.setVisible(not self.report.isVisible()));v.addWidget(detail);v.addWidget(self.report);self.report.setMaximumHeight(150);self.report.hide();self.deck.addWidget(page)

    def build_songs(self):
        page,v=column();v.addWidget(label('Lleva tu voz a una canción.','title'));v.addWidget(label('Practica con tu propia base y letras sincronizadas. Usa auriculares.','sub'))
        card,c=self.card();c.addWidget(label('Prepara tu canción','title'));c.addWidget(action('Elegir base de audio',lambda:self.safe(self.load_backing),True));c.addWidget(action('Añadir letras sincronizadas',lambda:self.safe(self.load_lyrics)));c.addWidget(action('Añadir melodía de práctica',lambda:self.safe(self.load_midi)));c.addWidget(label('La base se escucha sin puntuación. Una melodía permite practicar las notas por separado.','small'));v.addWidget(card)
        v.addWidget(self.lyric,1);row=QHBoxLayout();row.addWidget(action('Reproducir',lambda:self.player.play(),True));row.addWidget(action('Detener',lambda:self.stop_user()));row.addStretch();v.addLayout(row);self.deck.addWidget(page)

    def build_progress(self):
        page,v=column();v.addWidget(label('Tu camino, a tu ritmo.','title'));v.addWidget(label('Aquí aparecen tus prácticas registradas y los resultados que hemos podido medir.','sub'));v.addWidget(self.history,1);row=QHBoxLayout();row.addWidget(action('Guardar mi progreso',lambda:self.safe(self.export_progress)));row.addStretch();v.addLayout(row);self.deck.addWidget(page)

    def navigate(self,index):
        self.stop();self.deck.setCurrentIndex(index)
        self.page_title.setText({0:'TU ESPACIO',1:'APRENDER',2:'TU PRÁCTICA',3:'MI VOZ',4:'CANCIONES',5:'PROGRESO'}[index])
        for b,i in self.nav_buttons:b.setChecked(i==index or index==2 and i==1)
        if index==5:self.refresh_profile()

    def open_lesson(self,index):
        self.modules.setCurrentRow(index)
        if self.lesson!=LESSONS[index]:self.choose(index)
        self.navigate(2);self.phase='intro';self.main_action.setText('Escuchar la frase');self.main_action.setEnabled(True);self.coach.setText('Empieza escuchando la frase.');self.instruction.setText(LESSONS[index].instruction.split('. ')[0]+'.');self.feedback.setText('Primero escucha. Después canta siguiendo las notas.');self.take_action.hide()
        if self.exercise:
            targets=[e['midi'] for e in self.exercise['events']];self.plot.low=min(targets)-4;self.plot.high=max(targets)+4;self.plot.update()

    def advance(self):
        if self.mode in ('listen','practice'):return
        if self.phase in ('intro','result'):self.listen()
        else:
            if not self.audio.info().get('inputs'):self.open_audio()
            self.start_practice();self.phase='sing';self.coach.setText('Prepárate… en dos segundos entras tú.');self.main_action.setText('Cantando…');self.main_action.setEnabled(False)

    def listen(self):
        super().listen()
        if hasattr(self,'coach'):
            self.phase='listen';self.coach.setText('Escucha cómo suena la frase.');self.main_action.setText('Escuchando…');self.main_action.setEnabled(False)

    def tick_inner(self):
        previous=self.mode;super().tick_inner()
        if not hasattr(self,'coach'):return
        if self.mode=='monitor' and self.frames and self.deck.currentIndex()==3:
            self.lab_plot.frames=self.frames;self.lab_plot.cursor=self.frames[-1]['time'];self.lab_plot.update()
        if previous=='listen' and self.mode=='idle':
            self.phase='ready';self.coach.setText('Ahora te toca a ti.');self.feedback.setText('Canta las notas que acabas de escuchar.');self.main_action.setText('Cantar ahora');self.main_action.setEnabled(True)
        if self.mode=='practice' and self.frames:
            f=self.frames[-1];clock=f['time']-self.offset
            self.coach.setText('Prepárate…' if clock<0 else 'Sigue las notas con tu voz.')
            if f['rms']<.002:self.feedback.setText('Todavía no oímos tu voz. Acércate al micrófono y canta suavemente.')
            elif f['midi']<=0:self.feedback.setText('Llega sonido. Prueba a sostener una vocal cómoda.')
            else:
                target=next((e['midi'] for e in self.exercise['events'] if e['beat']*60/self.exercise['bpm']<=clock<(e['beat']+e['duration'])*60/self.exercise['bpm']),None)
                delta=(f['midi']-target)*100 if target is not None else None
                self.feedback.setText('Descansa y prepara la siguiente nota.' if delta is None else 'Mantén esa nota.' if abs(delta)<=50 else 'Busca una nota un poco más grave.' if delta>0 else 'Busca una nota un poco más aguda.')

    def finish_practice(self):
        if not any(f['rms']>.002 for f in self.frames):
            self.stop();self.phase='ready';self.coach.setText('No pudimos oír tu voz.');self.feedback.setText('Prueba la entrada antes de repetir. Esta práctica no se guarda con puntuación.');self.main_action.setText('Cantar de nuevo');self.main_action.setEnabled(True);self.input_status.setText('Entrada en silencio');return
        super().finish_practice();self.phase='result';self.coach.setText('Tu toma ya está guardada.')
        guided=self.lesson.assessment=='guided' and not getattr(self,'imported_melody',False)
        observed=json.loads(self.report.toPlainText()) if self.report.toPlainText().startswith('{') else {}
        value=observed.get('score',0)
        self.feedback.setText('Escucha tu toma y compara cómo te resultó. Esta técnica se practica sin nota automática.' if guided else f'Seguiste las notas durante el {value:.0f}% de la frase. '+('Prueba a sostener cada nota un poco más.' if value<75 else 'Puedes repetirla o elegir otra práctica.'))
        self.main_action.setText('Repetir la frase');self.main_action.setEnabled(True);self.take_action.setVisible(self.take_path is not None)

    def stop_user(self):
        self.stop();self.phase='intro';self.main_action.setText('Escuchar la frase');self.main_action.setEnabled(True);self.coach.setText('Puedes volver a intentarlo cuando quieras.');self.notice('Sesión detenida. Tu toma se conserva si se capturó audio.')

    def stop(self):
        super().stop()
        if hasattr(self,'record_action'):self.record_action.setText('Grabar mi voz')

    def toggle_recording(self):
        if self.testing_input:raise ValueError('Espera a que termine la prueba de entrada.')
        if self.mode=='monitor':
            self.stop()
            if self.take_path:self.load_file(str(self.take_path))
        else:
            if not self.audio.info().get('inputs'):self.open_audio()
            self.monitor();self.lab_plot.frames=self.frames;self.lab_plot.cursor=0;self.lab_plot.update();self.record_action.setText('Detener y guardar');self.file_title.setText('Grabando tu entrada. Pulsa Detener y guardar cuando termines.')

    def notice(self,message):
        super().notice(message)
        if hasattr(self,'toast'):self.toast.setText('Lista para practicar. Escucha la frase cuando quieras.' if message.startswith('Ejercicio generado') else message)

    def customize(self):
        self.stop();dialog=QDialog(self);dialog.setWindowTitle('Personaliza tu práctica');v=QVBoxLayout(dialog)
        v.addWidget(label('Ajusta la frase a tu voz','title'));v.addWidget(label('Elige una zona cómoda. Puedes volver a cambiarla en cualquier momento.','sub'))
        from PySide6.QtWidgets import QFormLayout
        form=QFormLayout();v.addLayout(form)
        for title,w in [('Ejercicio',self.variant),('Nota de inicio',self.root),('Velocidad',self.bpm),('Repeticiones',self.repeats),('Nota grave cómoda',self.low),('Nota aguda cómoda',self.high)]:form.addRow(title,w)
        v.addWidget(action('Aplicar y volver',lambda:(self.safe(self.save_range),dialog.accept()),True));v.addWidget(action('Escuchar una nota de referencia',lambda:self.piano()));v.addWidget(action('Guardar melodía MIDI',lambda:self.safe(self.export)));dialog.exec()
        # The coordinator owns these widgets beyond the dialog lifetime.
        for w in (self.variant,self.root,self.bpm,self.repeats,self.low,self.high):w.setParent(self.legacy)
        self.phase='intro';self.main_action.setText('Escuchar la frase');self.main_action.setEnabled(True)

    def piano(self):
        dialog=QDialog(self);dialog.setWindowTitle('Notas de referencia');v=QVBoxLayout(dialog);v.addWidget(label('Escucha una nota y cántala con comodidad.','title'));grid=QGridLayout();v.addLayout(grid)
        for i,n in enumerate(range(60,73)):
            b=QPushButton(name(n));b.setMinimumSize(100,50);b.pressed.connect(lambda n=n:self.audio.tone(n));b.released.connect(lambda:self.audio.tone(-1));grid.addWidget(b,i//4,i%4)
        dialog.finished.connect(lambda _:self.audio.tone(-1));dialog.setStyleSheet(self.styleSheet());dialog.exec()

    def settings(self):
        if self.settings_dialog is None:
            self.settings_dialog=QDialog(self);self.settings_dialog.setWindowTitle('Tu micrófono');self.settings_dialog.resize(620,630);v=QVBoxLayout(self.settings_dialog)
            v.addWidget(label('Vamos a escuchar tu voz.','title'));v.addWidget(label('Abre la entrada guardada y habla o canta una vocal durante unos segundos.','sub'))
            v.addWidget(action('Probar mi voz',lambda:self.safe(self.test_voice),True));v.addWidget(label('El resultado aparecerá en la barra superior de Cantoria.','small'))
            advanced=action('Mostrar opciones avanzadas',lambda:self.audio_panel.setVisible(not self.audio_panel.isVisible()));v.addWidget(advanced)
            self.audio_panel=self.tabs.widget(1);self.tabs.removeTab(1);v.addWidget(self.audio_panel);self.audio_panel.hide();v.addWidget(action('Volver',self.settings_dialog.hide))
        self.settings_dialog.setStyleSheet(self.styleSheet());self.settings_dialog.show()

    def test_voice(self):
        if self.testing_input:return
        if not self.audio.info().get('inputs'):self.open_audio()
        self.monitor();self.testing_input=True;self.input_status.setText('Habla o canta ahora…');self.notice('Probando tu entrada durante tres segundos.');QTimer.singleShot(3000,self.finish_input_test)

    def finish_input_test(self):
        if not self.testing_input:return
        self.testing_input=False;frames=list(self.frames);self.stop()
        signal=any(f['rms']>.002 for f in frames)
        self.input_status.setText('Llega sonido a tu entrada' if signal else 'Entrada en silencio')
        self.notice('Llega sonido. Ya puedes probar una frase.' if signal else 'La entrada está abierta, pero llega silencio. Revisa la conexión del micrófono o elige otra entrada en Configuración.')

    def load_file(self,path):
        if hasattr(self,'deck'):self.navigate(3);self.file_title.setText('Escuchando tu archivo…')
        super().load_file(path)

    def file_done(self,result,error):
        super().file_done(result,error)
        if hasattr(self,'file_title'):
            self.file_title.setText('No se pudo abrir la grabación: '+error if error else f'{Path(self.analysis_path).name} · {self.regions.count()} tramos para explorar')

    def load_midi(self):
        super().load_midi()
        if getattr(self,'imported_melody',False):self.navigate(2);self.phase='intro';self.main_action.setText('Escuchar la frase')
