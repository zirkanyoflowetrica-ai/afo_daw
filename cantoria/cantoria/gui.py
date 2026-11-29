import csv
import json
import math
import os
from pathlib import Path
import re
import statistics
import sys
import threading
import time
from PySide6.QtCore import Qt, QTimer, QUrl, Signal, QObject
from PySide6.QtGui import QColor, QPainter, QPen, QFont, QShortcut, QKeySequence, QValidator
from PySide6.QtWidgets import (QApplication,QMainWindow,QWidget,QVBoxLayout,QHBoxLayout,QFormLayout,QLabel,QPushButton,QComboBox,QSpinBox,QDoubleSpinBox,QListWidget,QTabWidget,QTextBrowser,QFileDialog,QProgressBar,QSplitter)
from PySide6.QtMultimedia import QMediaPlayer,QAudioOutput
from .academy import LESSONS,Profile,generate,score,export_midi,import_midi,activity_regions
from . import cantoria_native as native, __version__

COLORS=dict(bg='#101823',panel='#1b2e3c',text='#eff4f8',muted='#b0bfcd',accent='#5ddac6',voice='#ffce73')
NAMES=['Do','Do♯','Re','Re♯','Mi','Fa','Fa♯','Sol','Sol♯','La','La♯','Si']
def name(n):return f'{NAMES[round(n)%12]}{round(n)//12-1}'

class NoteSpinBox(QSpinBox):
    def textFromValue(self,value):return name(value)
    def valueFromText(self,text):
        clean=text.removeprefix(self.prefix()).strip()
        return next((n for n in range(self.minimum(),self.maximum()+1) if name(n).casefold()==clean.casefold()),self.value())
    def validate(self,text,pos):
        clean=text.removeprefix(self.prefix()).strip()
        valid=any(name(n).casefold()==clean.casefold() for n in range(self.minimum(),self.maximum()+1))
        return (QValidator.Acceptable if valid else QValidator.Intermediate,text,pos)

class Plot(QWidget):
    def __init__(self):
        super().__init__();self.setMinimumHeight(160);self.events=[];self.frames=[];self.bpm=80;self.cursor=0;self.low=48;self.high=72;self.offset=0
        self.setAccessibleName('Notas objetivo y curva de voz observada')
    def paintEvent(self,_):
        p=QPainter(self);p.setRenderHint(QPainter.Antialiasing);p.fillRect(self.rect(),QColor(COLORS['bg']))
        left=58;width=max(1,self.width()-left-12);height=self.height()-36;span=12;begin=max(0,self.cursor-3)
        def x(t):return left+(t-begin)/span*width
        def y(n):return 12+(self.high-n)/max(1,self.high-self.low)*height
        for n in range(self.low,self.high+1):
            if n%max(2,math.ceil((self.high-self.low)*18/max(1,height))):continue
            p.setPen(QColor('#35505e'));p.drawLine(left,int(y(n)),self.width(),int(y(n)))
            p.setPen(QColor(COLORS['muted']));p.drawText(5,int(y(n))+4,name(n))
        for e in self.events:
            start=e['beat']*60/self.bpm;end=start+e['duration']*60/self.bpm
            if end<begin or start>begin+span:continue
            p.setPen(QPen(QColor(COLORS['accent']),8));p.drawLine(int(max(left,x(start))),int(y(e['midi'])),int(min(self.width(),x(end)-3)),int(y(e['midi'])))
        previous=None
        for f in self.frames:
            t=f['time']-self.offset
            if f['midi']<0 or not begin<=t<=begin+span:previous=None;continue
            point=(int(x(t)),int(y(f['midi'])))
            p.setPen(QPen(QColor(COLORS['voice']),2))
            if previous:p.drawLine(*previous,*point)
            previous=point
        p.setPen(QColor(COLORS['text']));p.drawLine(int(x(self.cursor)),0,int(x(self.cursor)),self.height())
        p.drawText(left,self.height()-5,('Objetivo: turquesa  ·  ' if self.events else '')+'Tu voz: ámbar  ·  Ventana: 12 s')

class Signals(QObject):
    analyzed=Signal(object,str)

class Window(QMainWindow):
    def __init__(self,data):
        super().__init__();self.data=data;data.mkdir(parents=True,exist_ok=True);self.profile=Profile(data/'perfil.sqlite3')
        self.audio=native.Audio();self.mode='idle';self.frames=[];self.pending=[];self.samples=0;self.offset=0;self.take_path=None;self.devices=[];self.play_start=0;self.last_tone=-1;self.busy=False;self.lyrics=[];self.file_result=None;self.recording=False
        self.setWindowTitle('Cantoria · Academia de voz y canto');self.resize(1240,840);self.setMinimumSize(1000,720)
        self.setStyleSheet(f"QWidget{{background:{COLORS['bg']};color:{COLORS['text']};font:14px 'Segoe UI';}} QLabel{{background:transparent;}} QPushButton,QComboBox,QSpinBox,QDoubleSpinBox{{background:{COLORS['panel']};border:1px solid #55717d;border-radius:6px;padding:7px;min-height:26px;}} QPushButton:hover{{border-color:{COLORS['accent']};}} QPushButton:disabled{{color:#94a4b4;}} QListWidget,QTextBrowser{{background:{COLORS['panel']};border:0;padding:8px;}} QListWidget::item{{padding:9px;}} QListWidget::item:selected{{background:#35505e;}} QTabBar::tab{{padding:12px;}} QTabBar::tab:selected{{color:{COLORS['accent']};}}")
        central=QWidget();self.setCentralWidget(central);layout=QVBoxLayout(central)
        header=QHBoxLayout();title=QLabel('CANTORIA');title.setStyleSheet('font-size:28px;font-weight:700;color:#5ddac6;');header.addWidget(title);header.addWidget(QLabel('Tu voz. Tu ritmo. Tu camino.'));header.addStretch();header.addWidget(QLabel('Academia hermana de AllForOne · '+__version__));layout.addLayout(header)
        self.tabs=QTabWidget();layout.addWidget(self.tabs)
        practice=QWidget();self.tabs.addTab(practice,'Academia');body=QHBoxLayout(practice)
        self.modules=QListWidget();self.modules.setMaximumWidth(245)
        for lesson in LESSONS:self.modules.addItem(lesson.title)
        body.addWidget(self.modules);right=QVBoxLayout();body.addLayout(right,1)
        self.heading=QLabel();self.heading.setStyleSheet('font-size:22px;font-weight:600;');right.addWidget(self.heading)
        self.help=QTextBrowser();self.help.setMaximumHeight(108);right.addWidget(self.help)
        controls=QHBoxLayout();self.variant=QComboBox();controls.addWidget(self.variant,2)
        self.root=NoteSpinBox();self.root.setRange(24,96);self.root.setValue(57);self.root.setPrefix('Tónica ');controls.addWidget(self.root)
        self.bpm=QSpinBox();self.bpm.setRange(40,220);self.bpm.setValue(80);self.bpm.setSuffix(' BPM');controls.addWidget(self.bpm)
        self.repeats=QSpinBox();self.repeats.setRange(1,8);self.repeats.setPrefix('Vueltas ');controls.addWidget(self.repeats);right.addLayout(controls)
        range_row=QHBoxLayout();self.low=NoteSpinBox();self.high=NoteSpinBox()
        for w in (self.low,self.high):w.setRange(24,96)
        self.low.setValue(int(self.profile.get('low',48)));self.high.setValue(int(self.profile.get('high',72)))
        range_row.addWidget(QLabel('Tu zona cómoda'));range_row.addWidget(self.low);range_row.addWidget(self.high)
        self.add_button(range_row,'Guardar rango cómodo',self.save_range);self.add_button(range_row,'Generar variación',self.regenerate);right.addLayout(range_row)
        self.plot=Plot();right.addWidget(self.plot,1)
        self.metrics=QLabel('Sin medición · Abre una entrada en Audio para empezar.');self.metrics.setWordWrap(True);right.addWidget(self.metrics)
        self.level=QProgressBar();self.level.setRange(0,100);self.level.setFormat('Nivel de entrada %p%');right.addWidget(self.level)
        actions=QHBoxLayout();self.add_button(actions,'Escuchar',self.listen);self.add_button(actions,'Cantar',self.start_practice);self.add_button(actions,'Detener (Esc)',self.stop);self.add_button(actions,'Exportar MIDI',self.export);right.addLayout(actions)
        self.result=QLabel('Sin resultados. La afinación se puntúa solo con audio observado.');self.result.setWordWrap(True);right.addWidget(self.result)
        piano=QHBoxLayout()
        for n in range(60,73):
            button=QPushButton(name(n));button.setToolTip('Escuchar '+name(n));button.pressed.connect(lambda n=n:self.audio.tone(n));button.released.connect(lambda:self.audio.tone(-1));piano.addWidget(button)
        right.addLayout(piano)
        self.build_audio();self.build_lab();self.build_profile()
        self.statusBar().showMessage('Lista · No se ha medido el micrófono.');self.modules.currentRowChanged.connect(self.choose);self.modules.setCurrentRow(0)
        self.variant.currentIndexChanged.connect(lambda _:self.regenerate())
        for control in (self.root,self.bpm,self.repeats,self.low,self.high):control.editingFinished.connect(self.regenerate)
        self.timer=QTimer(self);self.timer.timeout.connect(self.tick);self.timer.start(40)
        self.signals=Signals();self.signals.analyzed.connect(self.file_done)
        self.player=QMediaPlayer(self);self.output=QAudioOutput(self);self.output.setVolume(.35);self.player.setAudioOutput(self.output);self.player.positionChanged.connect(self.update_lyrics)
        self.player.errorOccurred.connect(lambda *_:self.notice('No se pudo reproducir la base: '+self.player.errorString()))
        QShortcut(QKeySequence('Esc'),self,activated=self.stop)
    def add_button(self,layout,text,callback):
        b=QPushButton(text);b.clicked.connect(lambda:self.safe(callback));layout.addWidget(b);return b
    def safe(self,callback):
        try:callback()
        except Exception as e:self.notice(str(e))
    def notice(self,message):self.statusBar().showMessage(message);self.result.setText(message)
    def build_audio(self):
        tab=QWidget();self.tabs.addTab(tab,'Audio');v=QVBoxLayout(tab);form=QFormLayout();v.addLayout(form)
        self.driver=QComboBox();self.input=QComboBox();self.output_device=QComboBox();self.channel=QSpinBox();self.channel.setRange(1,64)
        self.channel.setValue(int(self.profile.get('audio_channel',1)))
        form.addRow('Controlador',self.driver);form.addRow('Entrada',self.input);form.addRow('Salida',self.output_device);form.addRow('Canal del micrófono',self.channel)
        self.latency=QDoubleSpinBox();self.latency.setRange(-500,1000);self.latency.setSuffix(' ms');self.latency.setValue(float(self.profile.get('latency',0)));form.addRow('Compensación temporal manual',self.latency)
        self.add_button(v,'Actualizar dispositivos',self.refresh);self.add_button(v,'Abrir dispositivo',self.open_audio);self.add_button(v,'Comprobar entrada / laboratorio en vivo',self.monitor)
        self.device_label=QLabel('Sin entrada abierta');self.device_label.setWordWrap(True);v.addWidget(self.device_label)
        info=QLabel('Usa auriculares. Escuchar y cantar son pasos separados para que la referencia no puntúe como tu voz.\nElige ASIO o Windows Audio si aparecen disponibles. La prueba física de latencia requiere tu equipo.\nLa compensación desplaza la ventana de evaluación; no modifica el audio.');info.setWordWrap(True);v.addWidget(info);v.addStretch()
        self.driver.currentIndexChanged.connect(self.driver_changed);self.refresh()
    def refresh(self):
        self.devices=self.audio.devices();self.driver.clear();self.driver.addItems([d['driver'] for d in self.devices])
        saved=self.driver.findText(self.profile.get('audio_driver','Windows Audio'))
        if saved>=0:self.driver.setCurrentIndex(saved)
        self.driver_changed()
    def driver_changed(self):
        index=self.driver.currentIndex();self.input.clear();self.output_device.clear()
        if 0<=index<len(self.devices):
            self.input.addItems(self.devices[index]['inputs']);self.output_device.addItems(self.devices[index]['outputs'])
            if self.driver.currentText()==self.profile.get('audio_driver',''):
                for control,key in [(self.input,'audio_input'),(self.output_device,'audio_output')]:
                    saved=control.findText(self.profile.get(key,''))
                    if saved>=0:control.setCurrentIndex(saved)
    def open_audio(self):
        self.stop();error=self.audio.open(self.driver.currentText(),self.input.currentText(),self.output_device.currentText(),self.channel.value()-1)
        if error:raise RuntimeError(error)
        info=self.audio.info();self.device_label.setText(str(info));self.profile.set('latency',self.latency.value())
        for key,value in [('audio_driver',self.driver.currentText()),('audio_input',self.input.currentText()),('audio_output',self.output_device.currentText()),('audio_channel',self.channel.value())]:self.profile.set(key,value)
        self.notice('Entrada abierta. Comprueba que el nivel responde a tu voz.' if info.get('inputs') else 'Salida abierta; no hay entrada de micrófono disponible.')
    def choose(self,index):
        self.stop();self.lesson=LESSONS[max(0,index)];self.heading.setText(self.lesson.title);self.help.setText(self.lesson.instruction)
        self.variant.blockSignals(True);self.variant.clear();self.variant.addItems(list(self.lesson.patterns));self.variant.blockSignals(False);self.regenerate()
    def regenerate(self):
        self.stop();self.imported_melody=False
        try:
            level=self.profile.level(self.lesson.key);self.exercise=generate(self.lesson,self.variant.currentText(),self.root.value(),self.low.value(),self.high.value(),self.bpm.value(),self.repeats.value(),level,seed=time.time_ns())
            self.plot.events=self.exercise['events'];self.plot.frames=[];self.plot.bpm=self.exercise['bpm'];self.plot.low=self.low.value()-2;self.plot.high=self.high.value()+2;self.plot.cursor=0;self.plot.offset=0;self.plot.update();self.notice(f'Ejercicio generado · nivel adaptativo {level} · {len(self.exercise["events"])} notas')
        except Exception as e:self.exercise=None;self.plot.events=[];self.plot.update();self.notice(str(e))
    def save_range(self):
        if self.low.value()>=self.high.value():raise ValueError('El límite grave debe ser menor que el agudo')
        self.profile.set('low',self.low.value());self.profile.set('high',self.high.value());self.regenerate()
    def require_exercise(self):
        if not self.exercise:raise ValueError('Genera primero un ejercicio válido')
        return self.exercise
    def listen(self):
        self.require_exercise();self.stop();self.mode='listen';self.play_start=time.monotonic();self.notice('Escuchando referencia · micrófono sin evaluación')
    def start_capture(self,mode):
        self.stop();info=self.audio.info()
        if not info.get('inputs'):raise ValueError('No hay entrada abierta. Selecciona y abre un micrófono en Audio.')
        if self.channel.value()>info['inputs']:raise ValueError('El canal seleccionado no está activo. Elige un canal entre 1 y '+str(info['inputs']))
        self.audio.poll();self.frames=[];self.pending=[];self.samples=0;self.rate=info['rate'];self.initial_lost=info['lost'];self.mode=mode;self.offset=2 if mode=='practice' else 0;self.audio.begin();self.recording=True;self.plot.frames=self.frames;self.plot.offset=self.offset;self.file_result=None;self.notice('Cuenta de entrada: 2 segundos' if mode=='practice' else 'Capturando entrada real · Detener guarda tu toma')
    def start_practice(self):self.require_exercise();self.start_capture('practice');self.tabs.setCurrentIndex(0)
    def monitor(self):self.start_capture('monitor')
    def tick(self):
        try:self.tick_inner()
        except Exception as e:self.stop();self.notice('Audio detenido: '+str(e))
    def tick_inner(self):
        if self.mode=='listen':
            elapsed=time.monotonic()-self.play_start;self.plot.cursor=elapsed
            note=-1
            for e in self.exercise['events']:
                start=e['beat']*60/self.exercise['bpm'];end=start+e['duration']*60/self.exercise['bpm']*.9
                if start<=elapsed<end:note=e['midi'];break
            if note!=self.last_tone:self.audio.tone(note);self.last_tone=note
            if elapsed>self.exercise['beats']*60/self.exercise['bpm']:self.stop()
            self.plot.update()
        samples=self.audio.poll()
        if self.mode not in ('practice','monitor'):return
        self.pending.extend(samples);window=int(self.rate*.08);hop=int(self.rate*.04)
        while len(self.pending)>=window:
            f=native.analyze(self.pending[:window],self.rate);f['time']=(self.samples+window/2)/self.rate;self.frames.append(f);self.pending=self.pending[hop:];self.samples+=hop
            midi=f['midi'];pitch=name(midi)+f' · {(midi-round(midi))*100:+.0f} ¢' if midi>0 else 'Sin altura periódica fiable'
            target=None;clock=f['time']-self.offset
            if self.mode=='practice':
                for e in self.exercise['events']:
                    start=e['beat']*60/self.exercise['bpm']
                    if start<=clock<start+e['duration']*60/self.exercise['bpm']:target=e['midi'];break
            delta=f' · objetivo {name(target)} · {(midi-target)*100:+.0f} ¢' if midi>0 and target is not None else ''
            self.metrics.setText(f'{pitch}{delta} · {f["db"]:.1f} dBFS · confianza {f["confidence"]:.0%}');self.level.setValue(min(100,round(f['rms']*400)))
            self.plot.cursor=max(0,clock);self.lab_live.setText(f'RMS: {f["rms"]:.5f} · Pico: {f["peak"]:.4f} · FFT: 64 bandas · {len(self.frames)} ventanas observadas')
            self.spectrum.setText('Espectro 0–'+str(round(self.rate/2))+' Hz (dB): '+', '.join(f'{v:.0f}' for v in f['spectrum']))
        self.plot.update()
        if self.mode=='practice' and self.samples/self.rate-self.offset>=self.exercise['beats']*60/self.exercise['bpm']+max(0,self.latency.value()/1000):self.finish_practice()
        elif self.samples/self.rate>=590:self.stop();self.notice('Toma guardada al alcanzar el límite de sesión')
        if self.audio.info()['lost']!=self.initial_lost:self.stop();self.notice('Se perdieron muestras. Toma guardada sin puntuación; prueba otro tamaño de búfer o controlador.')
    def finish_practice(self):
        frames=[dict(f,time=f['time']-self.offset) for f in self.frames]
        result=score(self.exercise['events'],frames,self.exercise['bpm'],self.latency.value()/1000)
        guided=self.lesson.assessment=='guided' and not getattr(self,'imported_melody',False);valid=self.audio.info()['lost']==self.initial_lost
        self.stop()
        if not valid:self.notice('Toma incompleta por pérdida de audio; no se guardó puntuación');return
        if not guided:self.profile.record(self.lesson.key,result,'microphone')
        else:self.profile.record_guided(self.lesson.key,len(self.frames)*.04)
        self.refresh_profile()
        text='Práctica guiada registrada sin calificación técnica automática.' if guided else f'Afinación y cobertura: {result["score"]}% · {result["measured_frames"]} ventanas · Sin calibración física de latencia'
        self.notice(text);self.report.setText(json.dumps(result,ensure_ascii=False,indent=2))
        if self.lesson.key=='range':self.suggest_range()
    def suggest_range(self):
        voiced=sorted(f['midi'] for f in self.frames if f['midi']>0 and f['confidence']>.9)
        if len(voiced)<25:self.notice('Pocas muestras fiables para explorar el rango. Repite con notas cómodas.');return
        lo=round(voiced[len(voiced)//10]);hi=round(voiced[len(voiced)*9//10]);self.notice(f'Zona central observada: {name(lo)}–{name(hi)}. Confirma comodidad y ajusta los límites manualmente; no es tu extensión total.')
    def stop(self):
        previous=self.mode;self.mode='idle';self.audio.tone(-1);self.last_tone=-1
        if self.recording:
            self.recording=False
            folder=self.data/'tomas';folder.mkdir(exist_ok=True);path=folder/f'toma-{time.time_ns()}.wav'
            try:self.audio.save(str(path));self.take_path=path;self.statusBar().showMessage('Toma guardada: '+str(path))
            except Exception as e:self.statusBar().showMessage('No se guardó la toma: '+str(e))
        if hasattr(self,'player'):self.player.stop()
        self.region_end=None
    def build_lab(self):
        tab=QWidget();self.tabs.addTab(tab,'Laboratorio y canciones');v=QVBoxLayout(tab)
        self.lab_live=QLabel('Sin audio observado');v.addWidget(self.lab_live);self.spectrum=QLabel('El espectro aparecerá al capturar audio.');self.spectrum.setWordWrap(True);v.addWidget(self.spectrum)
        row=QHBoxLayout();self.add_button(row,'Analizar archivo',self.analyze_file);self.add_button(row,'Escuchar última toma',self.play_take);self.add_button(row,'Importar melodía MIDI',self.load_midi);v.addLayout(row)
        row=QHBoxLayout();self.add_button(row,'Abrir base de karaoke',self.load_backing);self.add_button(row,'Abrir letras LRC',self.load_lyrics);self.add_button(row,'Reproducir base',lambda:self.player.play());self.add_button(row,'Detener',self.stop);v.addLayout(row)
        self.lyric=QLabel('Letras sincronizadas · Abre un archivo LRC');self.lyric.setWordWrap(True);self.lyric.setStyleSheet('font-size:24px;color:#ffce73;');v.addWidget(self.lyric)
        self.lab_plot=Plot();v.addWidget(self.lab_plot)
        self.report=QTextBrowser();v.addWidget(self.report,1)
        seek=QHBoxLayout();self.regions=QComboBox();self.regions.setMinimumWidth(260);seek.addWidget(self.regions)
        self.seek=QDoubleSpinBox();self.seek.setRange(0,600);self.seek.setDecimals(2);self.seek.setSuffix(' s');seek.addWidget(QLabel('Ver desde'));seek.addWidget(self.seek)
        self.seek.valueChanged.connect(self.seek_file);self.regions.activated.connect(self.select_region)
        self.add_button(seek,'Escuchar este tramo',self.play_region);self.add_button(seek,'Reabrir último archivo',lambda:self.load_file(self.profile.get('last_file','')));v.addLayout(seek)
        label=QLabel('Archivos: voz monofónica aislada para análisis. La base de karaoke se reproduce sin puntuación automática.\nLa FFT muestra energía espectral; pYIN, formantes LPC y medición dedicada de vibrato siguen pendientes.');label.setWordWrap(True);v.addWidget(label)
    def analyze_file(self):
        if self.busy:return
        path,_=QFileDialog.getOpenFileName(self,'Analizar voz aislada','','Audio (*.wav *.flac *.aiff *.mp3)')
        if not path:return
        self.load_file(path)
    def load_file(self,path):
        if self.busy:return
        if not Path(path).is_file():raise ValueError('No se encuentra el archivo de voz')
        self.stop();self.busy=True;self.notice('Analizando archivo local…')
        self.analysis_path=str(path);self.profile.set('last_file',path)
        def work():
            try:self.signals.analyzed.emit(native.analyze_file(path),'')
            except Exception as e:self.signals.analyzed.emit(None,str(e))
        threading.Thread(target=work,daemon=True).start()
    def file_done(self,result,error):
        self.busy=False
        if error:self.notice(error);return
        self.file_result=result;self.frames=result['frames'];self.plot.frames=self.frames;self.plot.offset=0;self.plot.cursor=0;self.plot.update()
        voiced=[f['midi'] for f in self.frames if f['midi']>0];summary=dict(seconds=result['seconds'],windows=len(self.frames),voiced=len(voiced),median_midi=statistics.median(voiced) if voiced else None,dispersion_cents=statistics.pstdev(voiced)*100 if len(voiced)>1 else None)
        regions=activity_regions(self.frames);self.regions.clear()
        def stamp(t):return f'{int(t//60):02d}:{t%60:05.2f}'
        for r in regions:self.regions.addItem(f'{stamp(r["start"])} – {stamp(r["end"])}',r)
        if voiced:
            ordered=sorted(voiced);self.plot.low=max(12,int(ordered[len(ordered)//20])-2);self.plot.high=min(120,int(ordered[len(ordered)*19//20])+2)
        self.lab_plot.frames=self.frames;self.lab_plot.low=self.plot.low;self.lab_plot.high=self.plot.high
        first=regions[0]['start'] if regions else 0;self.seek.setValue(first);self.seek_file(first)
        details='\n'.join(f'{stamp(r["start"])} – {stamp(r["end"])}' for r in regions)
        self.report.setPlainText(f'{Path(self.analysis_path).name}\nDuración: {stamp(result["seconds"])} · Ventanas con altura fiable: {len(voiced)} ({len(voiced)*.04:.1f} s aprox.)\n\nTramos de actividad vocal estimada:\n{details or "Sin señal suficiente"}\n\nActividad estimada por nivel; no transcribe palabras ni distingue cantantes.\nNo se guardó como progreso de micrófono.\n\n'+json.dumps(summary,ensure_ascii=False,indent=2))
        self.lab_live.setText(f'Archivo real analizado · {len(regions)} tramos de actividad · {len(voiced)} ventanas con altura')
        self.notice('Archivo recibido y analizado. Elige un tramo para ver su curva y escucharlo.')
    def seek_file(self,value):
        if not self.file_result:return
        for plot in (self.plot,self.lab_plot):plot.cursor=value+3;plot.offset=0;plot.update()
    def select_region(self,index):
        region=self.regions.itemData(index)
        if region:self.seek.setValue(region['start'])
    def play_region(self):
        if not self.file_result:raise ValueError('Analiza primero un archivo')
        self.stop();region=self.regions.currentData();self.region_end=region['end'] if region else None;self.player.setSource(QUrl.fromLocalFile(self.analysis_path));self.player.setPosition(round(self.seek.value()*1000));self.player.play()
    def play_take(self):
        if not self.take_path:raise ValueError('Aún no hay una toma grabada en esta sesión')
        self.stop();self.player.setSource(QUrl.fromLocalFile(str(self.take_path)));self.player.play()
    def load_backing(self):
        path,_=QFileDialog.getOpenFileName(self,'Base propia','','Audio (*.wav *.mp3 *.flac)')
        if path:self.stop();self.player.setSource(QUrl.fromLocalFile(path));self.notice('Base cargada: '+Path(path).name)
    def load_lyrics(self):
        path,_=QFileDialog.getOpenFileName(self,'Letras propias','','LRC (*.lrc)')
        if path:
            self.lyrics=[]
            for line in Path(path).read_text(encoding='utf-8-sig').splitlines():
                marks=re.findall(r'\[(\d+):(\d+(?:\.\d+)?)\]',line);text=re.sub(r'\[[^]]*\]','',line)
                for minute,second in marks:self.lyrics.append((int(minute)*60+float(second),text))
            self.lyrics.sort();self.notice(f'{len(self.lyrics)} líneas sincronizadas cargadas')
    def update_lyrics(self,position):
        if getattr(self,'region_end',None) is not None and position/1000>=self.region_end:self.player.stop();self.region_end=None
        lines=[text for t,text in self.lyrics if t<=position/1000];self.lyric.setText(lines[-1] if lines else '…')
    def load_midi(self):
        path,_=QFileDialog.getOpenFileName(self,'Melodía vocal monofónica','','MIDI (*.mid *.midi)')
        if path:
            exercise=import_midi(path);self.stop();self.modules.setCurrentRow(next(i for i,l in enumerate(LESSONS) if l.key=='karaoke'));self.imported_melody=True;self.exercise=exercise;self.plot.events=exercise['events'];self.plot.bpm=exercise['bpm'];self.plot.low=min(e['midi'] for e in exercise['events'])-2;self.plot.high=max(e['midi'] for e in exercise['events'])+2;self.plot.frames=[];self.plot.update();self.notice('Melodía MIDI cargada: '+exercise['variant'])
    def export(self):
        self.require_exercise();path,_=QFileDialog.getSaveFileName(self,'Exportar MIDI',str(self.data/'ejercicio.mid'),'MIDI (*.mid)')
        if path:export_midi(self.exercise,path);self.notice('MIDI exportado: '+path)
    def build_profile(self):
        tab=QWidget();self.tabs.addTab(tab,'Perfil y progreso');v=QVBoxLayout(tab);self.history=QTextBrowser();v.addWidget(self.history);self.add_button(v,'Exportar progreso CSV',self.export_progress);self.refresh_profile()
        info=QLabel('La adaptación usa tus tres últimos intentos medidos por módulo. Los ejercicios guiados requieren autoescucha.\nDatos anteriores de Training M conservados en E:/AFO/data; no se convierten respuestas de teoría en resultados vocales.');info.setWordWrap(True);v.addWidget(info)
    def refresh_profile(self):
        rows=self.profile.history();lines=[f'{next((l.title for l in LESSONS if l.key==key),key)} · {value}% · {count} intentos medidos' for key,value,count in rows]
        lines += [f'{next((l.title for l in LESSONS if l.key==key),key)} · {count} prácticas guiadas · {seconds:.0f} s · sin puntuación automática' for key,count,seconds in self.profile.guided_history()]
        self.history.setText('\n'.join(lines) or 'Aún no hay intentos vocales medidos. Abre una entrada de audio y completa una práctica.')
    def export_progress(self):
        path,_=QFileDialog.getSaveFileName(self,'Exportar progreso',str(self.data/'progreso.csv'),'CSV (*.csv)')
        if path:
            with open(path,'w',newline='',encoding='utf-8-sig') as f:
                writer=csv.writer(f);writer.writerow(['Módulo','Afinación y cobertura %','Intentos']);writer.writerows(self.profile.history())
            self.notice('Progreso exportado: '+path)
    def closeEvent(self,event):
        self.stop();self.timer.stop();self.profile.db.close();event.accept()

def main():
    app=QApplication.instance() or QApplication(sys.argv)
    data=Path(os.environ.get('CANTORIA_DATA',str(Path(os.environ.get('LOCALAPPDATA',Path.home()))/'Cantoria')))
    from .experience import ExperienceWindow
    window=ExperienceWindow(data);window.show()
    if '--open-audio' in sys.argv:QTimer.singleShot(0,lambda:window.safe(window.open_audio))
    if '--analyze-file' in sys.argv:
        index=sys.argv.index('--analyze-file')
        if index+1<len(sys.argv):
            path=sys.argv[index+1];window.tabs.setCurrentIndex(2);QTimer.singleShot(0,lambda:window.safe(lambda:window.load_file(path)))
    if '--smoke-test' in sys.argv:
        QTimer.singleShot(1500,lambda:window.grab().save(str(data/'smoke.png')))
        QTimer.singleShot(2200,window.close)
    return app.exec()
