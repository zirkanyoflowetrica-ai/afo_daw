"""Creador nativo: propuestas musicales, secuencia editable y biblioteca local."""
import copy
import json
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QWidget,QVBoxLayout,QHBoxLayout,QComboBox,QSpinBox,
    QLineEdit,QTabWidget,QTableWidget,QTableWidgetItem,QHeaderView,QAbstractItemView,
    QSplitter,QFormLayout,QSizePolicy,QDialog,QToolButton,QMenu)
from .gui import NoteSpinBox,name
from .experience import label,action,SingingLane
from .exercises import SCALES,PRESETS,DURATIONS,default_definition,degree_offset,build_exercise,ExerciseLibrary

class ExerciseEditor(QWidget):
    def __init__(self,owner):
        super().__init__();self.owner=owner;self.library=ExerciseLibrary(owner.profile.db)
        self.identifier=None;self.sequence=[];self.undo=[];self.loading=False;self.exercise=None;self.saved_definition=None;self.saved_title=''
        v=QVBoxLayout(self);v.setContentsMargins(0,0,0,0);v.setSpacing(12)
        v.addWidget(label('Tu escala. Tu forma de practicar.','title'))
        v.addWidget(label('Elige una propuesta o compón tu propia frase. Escúchala antes de cantarla.','sub'))
        top=QHBoxLayout();self.scale=QComboBox();self.scale.addItems(SCALES);self.root=NoteSpinBox();self.root.setRange(24,96);self.octaves=QSpinBox();self.octaves.setRange(1,2);self.octaves.setSuffix(' octava(s)')
        self.field(top,'Escala',self.scale,2);self.field(top,'Nota de inicio',self.root,1);self.field(top,'Extensión',self.octaves,1);v.addLayout(top)
        self.scale_notes=label('','small');v.addWidget(self.scale_notes)
        saved=QHBoxLayout();saved.addWidget(label('Mis ejercicios','small'));self.saved=QComboBox();saved.addWidget(self.saved,1);self.load_button=action('Cargar',lambda:self.owner.safe(self.load_selected));saved.addWidget(self.load_button);saved.addWidget(action('Nuevo',self.new));v.addLayout(saved)
        split=QSplitter(Qt.Horizontal);v.addWidget(split,1)
        self.modes=QTabWidget();self.modes.setMinimumWidth(320);split.addWidget(self.modes)
        presets=QWidget();p=QVBoxLayout(presets);p.setSpacing(16);p.addWidget(label('Elige qué vas a trabajar','body'))
        self.preset=QComboBox();self.preset.addItems(PRESETS);p.addWidget(self.preset);self.description=label('','sub');p.addWidget(self.description);p.addStretch();p.addWidget(label('Cada patrón se construye con los grados de tu escala. La vista previa muestra sus notas reales.','small'));self.modes.addTab(presets,'Predeterminados')
        custom=QWidget();c=QVBoxLayout(custom);c.setContentsMargins(10,10,10,10);c.setSpacing(8)
        c.addWidget(label('Añade notas y decide cuánto duran','small'))
        notes=QHBoxLayout();self.note=QComboBox();notes.addWidget(self.note,1);notes.addWidget(action('Añadir',self.add_note));notes.addWidget(action('Silencio',lambda:self.add_note(rest=True)));c.addLayout(notes)
        self.table=QTableWidget(0,2);self.table.setHorizontalHeaderLabels(['Nota','Pulsos']);self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch);self.table.verticalHeader().setDefaultSectionSize(46);self.table.setSelectionBehavior(QAbstractItemView.SelectRows);self.table.setSelectionMode(QAbstractItemView.SingleSelection);self.table.setMinimumHeight(135);c.addWidget(self.table,1)
        edits=QHBoxLayout()
        for title,fn in [('Subir',lambda:self.move(-1)),('Bajar',lambda:self.move(1)),('Quitar',self.remove),('Deshacer',self.restore)]:
            b=action(title,fn);b.setMinimumHeight(36);b.setStyleSheet('padding:5px 8px;');edits.addWidget(b)
        c.addLayout(edits);self.modes.addTab(custom,'Personalizado')
        free=QWidget();f=QVBoxLayout(free);f.setSpacing(18);f.addWidget(label('Canta tu propia canción','title'));f.addWidget(label('Usa la escala como referencia mientras improvisas o ensayas. Verás en directo la nota que cantas y cómo se mueve tu voz.','sub'));f.addWidget(label('Las notas de la escala aparecen como guías. Puedes salir de ellas: este modo no pone una nota a tu interpretación.','small'));f.addStretch();self.modes.addTab(free,'Libre')
        right=QWidget();r=QVBoxLayout(right);r.setContentsMargins(12,0,0,0);r.setSpacing(12);split.addWidget(right)
        r.addWidget(label('VISTA PREVIA','eyebrow'));self.preview=SingingLane();self.preview.setMinimumSize(290,170);r.addWidget(self.preview,1)
        self.summary=label('','small');r.addWidget(self.summary)
        play=QHBoxLayout();self.listen_button=action('Escuchar',lambda:self.owner.safe(self.listen));play.addWidget(self.listen_button);play.addWidget(action('Detener',self.owner.stop_user));self.practice_button=action('Practicar',lambda:self.owner.safe(self.practice),True);play.addWidget(self.practice_button);r.addLayout(play)
        save=QHBoxLayout();self.title=QLineEdit();self.title.setMaxLength(80);self.title.setPlaceholderText('Nombre para guardar tu ejercicio');save.addWidget(self.title,1);self.save_button=action('Guardar',lambda:self.owner.safe(self.save));save.addWidget(self.save_button);r.addLayout(save)
        more=QToolButton();more.setText('⋯');more.setMinimumSize(40,44);more.setToolTip('Más opciones del ejercicio');more.setAccessibleName('Más opciones del ejercicio');menu=QMenu(more);self.midi_action=menu.addAction('Exportar melodía MIDI',lambda:self.owner.safe(self.export_midi));more.setMenu(menu);more.setPopupMode(QToolButton.InstantPopup);save.addWidget(more)
        self.save_status=label('Tus ejercicios se guardan solo en este equipo.','small');r.addWidget(self.save_status)
        settings=QHBoxLayout();self.tempo=QSpinBox();self.tempo.setRange(40,220);self.tempo.setSuffix(' BPM');self.repeats=QSpinBox();self.repeats.setRange(1,8);self.duration=QComboBox()
        for value in DURATIONS:self.duration.addItem(f'{value:g} pulso(s)',value)
        self.field(settings,'Velocidad',self.tempo);self.field(settings,'Repeticiones',self.repeats);self.field(settings,'Duración al añadir',self.duration);v.addLayout(settings)
        zone=QHBoxLayout();self.zone_label=label('','small');zone.addWidget(self.zone_label,1);zone.addWidget(action('Mi zona cómoda',self.edit_zone));v.addLayout(zone)
        self.error=label('','small');v.addWidget(self.error)
        for control in (self.scale,self.preset):control.currentTextChanged.connect(self.changed)
        for control in (self.root,self.octaves,self.tempo,self.repeats):control.valueChanged.connect(self.changed)
        self.duration.currentIndexChanged.connect(self.changed);self.modes.currentChanged.connect(self.changed)
        self.title.textEdited.connect(lambda _:self.save_status.setText('Cambios sin guardar'))
        self.reload_saved()
        try:definition=json.loads(owner.profile.get('exercise_draft','null'))
        except (ValueError,TypeError):definition=None
        self.set_definition(definition or default_definition(owner.root.value(),owner.low.value(),owner.high.value()))

    def field(self,layout,title,control,stretch=1):
        container=QWidget();v=QVBoxLayout(container);v.setContentsMargins(0,0,0,0);v.setSpacing(5);v.addWidget(label(title,'small'));v.addWidget(control);layout.addWidget(container,stretch)

    def definition(self):
        return dict(version=1,scale=self.scale.currentText(),root=self.root.value(),
                    low=self.owner.low.value(),high=self.owner.high.value(),octaves=self.octaves.value(),
                    mode=('preset','custom','free')[self.modes.currentIndex()],preset=self.preset.currentText(),
                    bpm=self.tempo.value(),repeats=self.repeats.value(),duration=self.duration.currentData(),
                    rest=2.,sequence=copy.deepcopy(self.sequence))

    def set_definition(self,d):
        # Validate persisted data before applying it to UI or interpreting it.
        try:build_exercise(d)
        except (ValueError,TypeError,KeyError):d=default_definition(self.owner.root.value(),self.owner.low.value(),self.owner.high.value())
        self.loading=True
        self.scale.setCurrentText(d['scale']);self.root.setValue(d['root']);self.octaves.setValue(d['octaves']);self.preset.setCurrentText(d['preset'])
        self.tempo.setValue(int(d['bpm']));self.repeats.setValue(d['repeats']);self.duration.setCurrentIndex(max(0,self.duration.findData(d['duration'])));self.modes.setCurrentIndex(('preset','custom','free').index(d['mode']))
        self.sequence=copy.deepcopy(d['sequence']);self.undo=[];self.loading=False;self.changed()

    def changed(self,*_):
        if self.loading:return
        if self.owner.mode=='listen':self.owner.stop()
        self.owner.profile.set('exercise_draft',json.dumps(self.definition(),ensure_ascii=False))
        self.description.setText(PRESETS[self.preset.currentText()]);self.save_status.setText('Guardado en Mis ejercicios' if self.definition()==self.saved_definition and self.title.text().strip()==self.saved_title else 'Cambios sin guardar')
        build_error=None
        try:self.exercise=build_exercise(self.definition())
        except (ValueError,TypeError) as e:self.exercise=None;build_error=e
        self.display_root=self.exercise['root'] if self.exercise else self.root.value()
        self.zone_label.setText(f'Zona cómoda confirmada · {name(self.owner.low.value())} – {name(self.owner.high.value())}')
        selected=self.note.currentIndex();self.note.clear()
        for degree in range(len(SCALES[self.scale.currentText()])*self.octaves.value()+1):
            midi=self.display_root+degree_offset(self.scale.currentText(),degree)
            self.note.addItem(f'{degree+1} · {name(midi)}',degree)
        self.note.setCurrentIndex(max(0,min(selected,self.note.count()-1)))
        self.scale_notes.setText('Notas de la escala  ·  '+'  '.join(name(self.display_root+degree_offset(self.scale.currentText(),i)) for i in range(len(SCALES[self.scale.currentText()])+1)))
        self.refresh_table()
        try:
            if build_error is not None:raise build_error
            ex=self.exercise
            self.preview.events=ex['events'];self.preview.frames=[];self.preview.bpm=ex['bpm'];self.preview.cursor=0;self.preview.scale_pitch_classes={(ex['root']+s)%12 for s in SCALES[ex['scale']]} if ex.get('free') else None
            self.preview.low=min((e['midi'] for e in ex['events']),default=self.owner.low.value())-3;self.preview.high=max((e['midi'] for e in ex['events']),default=self.owner.high.value())+3
            seconds=ex['beats']*60/ex['bpm'];shift=f' · Inicio ajustado a {name(ex["root"])} para respetar tu zona' if ex['root']!=ex['requested_root'] else ''
            self.summary.setText(f'Libre · {name(ex["root"])} · {ex["scale"]} · Sin melodía obligatoria' if ex.get('free') else f'{len(ex["events"])} notas · {seconds:.1f} s · {name(ex["root"])} · {ex["scale"]}'+shift)
            self.error.setText('Libre muestra tu voz sin una melodía obligatoria ni puntuación.' if ex.get('free') else 'Las notas se mantienen dentro de tu zona cómoda. Puedes cambiarla abajo.')
        except (ValueError,TypeError) as e:
            self.exercise=None;self.preview.events=[];self.summary.setText('Ajusta el ejercicio para escuchar su vista previa.');self.error.setText(str(e))
        for b in (self.listen_button,self.practice_button,self.save_button):b.setEnabled(self.exercise is not None)
        free=self.modes.currentIndex()==2;self.listen_button.setVisible(not free);self.practice_button.setText('Cantar libremente' if free else 'Practicar')
        self.midi_action.setEnabled(self.exercise is not None and not free)
        for control in (self.tempo,self.repeats,self.duration,self.octaves):control.setEnabled(not free)
        self.preview.update()

    def refresh_table(self):
        row=self.table.currentRow();self.table.setRowCount(len(self.sequence));limit=len(SCALES[self.scale.currentText()])*self.octaves.value()
        for i,item in enumerate(self.sequence):
            degree=item['degree']
            text='Silencio' if degree is None else name(self.display_root+degree_offset(self.scale.currentText(),degree)) if degree<=limit else 'Fuera de la extensión'
            cell=QTableWidgetItem(text);cell.setFlags(cell.flags() & ~Qt.ItemIsEditable);self.table.setItem(i,0,cell)
            combo=QComboBox()
            for length in DURATIONS:combo.addItem(f'{length:g}',length)
            combo.setCurrentIndex(max(0,combo.findData(item['duration'])));combo.currentIndexChanged.connect(lambda _,i=i,c=combo:self.set_duration(i,c.currentData()));self.table.setCellWidget(i,1,combo)
        if self.sequence:self.table.selectRow(max(0,min(row,len(self.sequence)-1)))

    def remember(self):self.undo.append(copy.deepcopy(self.sequence));self.undo=self.undo[-50:]
    def add_note(self,checked=False,rest=False):
        if len(self.sequence)>=128:self.error.setText('Máximo 128 notas o silencios.');return
        self.remember();self.sequence.append(dict(degree=None if rest else self.note.currentData(),duration=self.duration.currentData()));self.changed();self.table.selectRow(len(self.sequence)-1)
    def set_duration(self,row,value):
        self.remember();self.sequence[row]['duration']=value;self.changed()
    def move(self,offset):
        row=self.table.currentRow();other=row+offset
        if 0<=row<len(self.sequence) and 0<=other<len(self.sequence):
            self.remember();self.sequence[row],self.sequence[other]=self.sequence[other],self.sequence[row];self.changed();self.table.selectRow(other)
    def remove(self):
        row=self.table.currentRow()
        if 0<=row<len(self.sequence):self.remember();self.sequence.pop(row);self.changed()
    def restore(self):
        if self.undo:self.sequence=self.undo.pop();self.changed()
    def listen(self):
        self.owner.use_scale_exercise(self.exercise,self.title.text().strip() or self.exercise['variant'],preview=True);self.owner.listen()
    def practice(self):
        if self.exercise and self.exercise.get('free'):self.owner.start_free_session(self.exercise)
        else:self.owner.use_scale_exercise(self.exercise,self.title.text().strip() or self.exercise['variant'])
    def export_midi(self):
        self.owner.use_scale_exercise(self.exercise,self.title.text().strip() or self.exercise['variant'],preview=True);self.owner.export()
    def save(self):
        self.identifier=self.library.save(self.title.text(),self.definition(),self.identifier);self.saved_definition=copy.deepcopy(self.definition());self.saved_title=self.title.text().strip();self.reload_saved();self.save_status.setText('Guardado en Mis ejercicios');self.owner.notice('Ejercicio guardado. Puedes cargarlo y modificarlo cuando quieras.')
    def reload_saved(self):
        self.saved.clear()
        for identifier,title in self.library.entries():self.saved.addItem(title,identifier)
        if self.identifier:self.saved.setCurrentIndex(self.saved.findData(self.identifier))
        self.load_button.setEnabled(self.saved.count()>0)
        if not self.saved.count():self.saved.addItem('Aún no has guardado ejercicios',None)
    def load_selected(self):
        title,d=self.library.load(self.saved.currentData());self.identifier=self.saved.currentData();self.saved_definition=copy.deepcopy(d);self.saved_title=title;self.set_definition(d);self.title.setText(title);self.save_status.setText('Ejercicio cargado. Puedes editarlo y volver a guardarlo.')
    def new(self):
        self.identifier=None;self.saved_definition=None;self.title.clear();self.set_definition(default_definition(self.owner.root.value(),self.owner.low.value(),self.owner.high.value()));self.save_status.setText('Ejercicio nuevo · todavía sin guardar')
    def edit_zone(self):
        self.owner.stop();dialog=QDialog(self);dialog.setWindowTitle('Tu zona cómoda');v=QVBoxLayout(dialog);v.addWidget(label('Elige notas que puedas cantar con comodidad.','body'))
        form=QFormLayout();v.addLayout(form);low=NoteSpinBox();high=NoteSpinBox()
        for spin,value,title in [(low,self.owner.low.value(),'Nota grave'),(high,self.owner.high.value(),'Nota aguda')]:spin.setRange(24,96);spin.setValue(value);form.addRow(title,spin)
        error=label('','small');v.addWidget(error)
        def apply():
            if low.value()>=high.value():error.setText('La nota grave debe estar por debajo de la aguda.');return
            self.owner.low.setValue(low.value());self.owner.high.setValue(high.value());self.owner.profile.set('low',low.value());self.owner.profile.set('high',high.value());self.changed();dialog.accept()
        v.addWidget(action('Confirmar zona',apply,True));dialog.setStyleSheet(self.owner.styleSheet());dialog.exec()
