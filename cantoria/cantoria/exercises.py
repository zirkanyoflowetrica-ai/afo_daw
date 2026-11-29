"""Ejercicios por grados: todas las notas pertenecen a la escala seleccionada."""
import json
import math
import uuid

SCALES = {
    'Mayor (jónico)': (0,2,4,5,7,9,11),
    'Menor natural (eólico)': (0,2,3,5,7,8,10),
    'Menor armónica': (0,2,3,5,7,8,11),
    'Menor melódica ascendente': (0,2,3,5,7,9,11),
    'Dórico': (0,2,3,5,7,9,10),
    'Frigio': (0,1,3,5,7,8,10),
    'Lidio': (0,2,4,6,7,9,11),
    'Mixolidio': (0,2,4,5,7,9,10),
    'Locrio': (0,1,3,5,6,8,10),
    'Pentatónica mayor': (0,2,4,7,9),
    'Pentatónica menor': (0,3,5,7,10),
    'Blues menor': (0,3,5,6,7,10),
    'Blues mayor': (0,2,3,4,7,9),
    'Cromática': tuple(range(12)),
    'Tonos enteros': (0,2,4,6,8,10),
}
PRESETS = {
    'Subir y bajar': 'Recorre la escala y vuelve a la nota de inicio.',
    'Escala ascendente': 'Sube paso a paso hasta completar la extensión elegida.',
    'Escala descendente': 'Comienza arriba y vuelve a la nota de inicio.',
    'Tres notas': 'Un recorrido corto: primero, segundo, tercer grado y vuelta.',
    'Cinco notas': 'Conecta cinco grados antes de volver suavemente al inicio.',
    'Grados alternos': 'Avanza saltando un grado entre notas; en las escalas de siete notas son terceras.',
    'Saltos 1–3–5': 'Salta entre los grados primero, tercero y quinto de esta escala.',
    'Escalera de agilidad': 'Desplaza un motivo de tres notas a lo largo de la escala.',
    'Nota sostenida': 'Sostén la nota de inicio durante cuatro pulsos.',
}
DURATIONS = (.25,.5,1.,2.,4.)

def degree_offset(scale,degree):
    if scale not in SCALES or type(degree) is not int or degree<0:
        raise ValueError('Grado o escala inválidos')
    notes=SCALES[scale];return 12*(degree//len(notes))+notes[degree%len(notes)]

def default_definition(root=57,low=48,high=72):
    return dict(version=1,scale=next(iter(SCALES)),root=root,low=low,high=high,
                octaves=1,mode='preset',preset=next(iter(PRESETS)),bpm=80,repeats=1,
                duration=1.,rest=2.,sequence=[dict(degree=d,duration=1.) for d in (0,1,2,1,0)])

def _number(value,low,high,title,integer=False):
    if isinstance(value,bool) or not isinstance(value,(int,float)) or not math.isfinite(value) or not low<=value<=high or integer and int(value)!=value:
        raise ValueError(f'{title} fuera de rango')
    return value

def build_exercise(definition):
    d=dict(definition)
    if d.get('version')!=1:raise ValueError('Versión de ejercicio no compatible')
    scale=d.get('scale')
    if scale not in SCALES:raise ValueError('Elige una escala válida')
    root=int(_number(d.get('root'),0,127,'Nota de inicio',True))
    low=int(_number(d.get('low'),0,127,'Nota grave',True));high=int(_number(d.get('high'),low,127,'Nota aguda',True))
    octaves=int(_number(d.get('octaves'),1,2,'Extensión',True));limit=len(SCALES[scale])*octaves
    bpm=_number(d.get('bpm'),40,220,'Velocidad');repeats=int(_number(d.get('repeats'),1,8,'Repeticiones',True))
    duration=_number(d.get('duration'),.25,4,'Duración');rest=_number(d.get('rest'),0,8,'Descanso')
    if d.get('mode')=='free':
        return dict(module='scales',variant='Libre',bpm=bpm,events=[],beats=0.,
                    scale_exercise=True,free=True,scale=scale,requested_root=root,root=root,definition=d)
    if d.get('mode')=='preset':
        preset=d.get('preset')
        if preset not in PRESETS:raise ValueError('Elige un ejercicio predeterminado')
        up=list(range(limit+1))
        patterns={
            'Subir y bajar':up+up[-2::-1], 'Escala ascendente':up,
            'Escala descendente':up[::-1], 'Tres notas':[0,1,2,1,0],
            'Cinco notas':list(range(5))+list(range(3,-1,-1)),
            'Grados alternos':[n for i in range(limit-1) for n in (i,i+2)]+[limit],
            'Saltos 1–3–5':[0,2,4,limit,4,2,0],
            'Escalera de agilidad':[n for i in range(limit-1) for n in (i,i+1,i+2,i+1,i)],
            'Nota sostenida':[0],
        }
        sequence=[dict(degree=g,duration=4. if preset=='Nota sostenida' else duration) for g in patterns[preset]]
    elif d.get('mode')=='custom':
        sequence=d.get('sequence')
        if not isinstance(sequence,list) or not 1<=len(sequence)<=128:raise ValueError('Añade entre 1 y 128 notas o silencios')
    else:raise ValueError('Elige Predeterminados, Personalizado o Libre')
    validated=[]
    for item in sequence:
        if not isinstance(item,dict):raise ValueError('Nota inválida')
        degree=item.get('degree');length=_number(item.get('duration'),.25,4,'Duración de nota')
        if degree is not None:_number(degree,0,limit,'Grado de la escala',True)
        validated.append((None if degree is None else degree_offset(scale,int(degree)),float(length)))
    pitches=[n for n,_ in validated if n is not None]
    if not pitches:raise ValueError('El ejercicio necesita al menos una nota; solo hay silencios')
    # Adjust by octaves only: never silently change the chosen key.
    candidates=[n for n in range(0,128) if (n-root)%12==0 and low<=n+min(pitches) and n+max(pitches)<=high]
    if not candidates:raise ValueError('Este patrón no cabe en tu zona cómoda. Reduce la extensión o revisa sus límites.')
    actual=min(candidates,key=lambda n:(abs(n-root),n))
    events=[];beat=0.
    for _ in range(repeats):
        for offset,length in validated:
            if offset is not None:events.append(dict(midi=actual+offset,beat=beat,duration=length))
            beat+=length
        beat+=rest
    if beat*60/bpm>570:raise ValueError('La práctica supera 9 minutos y medio. Reduce notas o repeticiones.')
    return dict(module='scales',variant=d.get('preset') if d['mode']=='preset' else 'Personalizado',
                bpm=bpm,events=events,beats=beat,scale_exercise=True,scale=scale,
                requested_root=root,root=actual,definition=d)

def locate_in_scale(midi,root,scale):
    """Describe a measured fractional MIDI pitch without scoring improvisation."""
    _number(midi,0,127,'Altura detectada');_number(root,0,127,'Tónica',True)
    if scale not in SCALES:raise ValueError('Escala inválida')
    note=round(midi);classes={(root+s)%12 for s in SCALES[scale]}
    nearest=min((n for n in range(128) if n%12 in classes),key=lambda n:abs(n-midi))
    return dict(note=note,cents=round((midi-note)*100),in_scale=note%12 in classes,
                nearest=nearest,scale_cents=round((midi-nearest)*100))

class ExerciseLibrary:
    def __init__(self,connection):
        self.db=connection
        self.db.execute('CREATE TABLE IF NOT EXISTS vocal_exercises(id TEXT PRIMARY KEY,title TEXT NOT NULL,definition TEXT NOT NULL,updated TEXT DEFAULT CURRENT_TIMESTAMP)')
        self.db.commit()
    def save(self,title,definition,identifier=None):
        if not isinstance(title,str) or not 1<=len(title.strip())<=80 or '\0' in title:raise ValueError('Pon un nombre de entre 1 y 80 caracteres')
        build_exercise(definition)
        if identifier is not None and not self.db.execute('SELECT 1 FROM vocal_exercises WHERE id=?',(identifier,)).fetchone():raise ValueError('No se encuentra el ejercicio que intentas actualizar')
        identifier=identifier or uuid.uuid4().hex
        with self.db:self.db.execute('INSERT INTO vocal_exercises VALUES(?,?,?,CURRENT_TIMESTAMP) ON CONFLICT(id) DO UPDATE SET title=excluded.title,definition=excluded.definition,updated=CURRENT_TIMESTAMP',(identifier,title.strip(),json.dumps(definition,ensure_ascii=False,allow_nan=False)))
        return identifier
    def entries(self):return self.db.execute('SELECT id,title FROM vocal_exercises ORDER BY updated DESC,rowid DESC').fetchall()
    def load(self,identifier):
        row=self.db.execute('SELECT title,definition FROM vocal_exercises WHERE id=?',(identifier,)).fetchone()
        if not row:raise ValueError('Ejercicio no encontrado')
        definition=json.loads(row[1]);build_exercise(definition);return row[0],definition
