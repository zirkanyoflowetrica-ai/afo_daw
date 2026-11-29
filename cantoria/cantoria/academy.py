"""Currículo vocal, generación acotada y evaluación con evidencia observada."""
from dataclasses import dataclass
import math
import random
import sqlite3
import struct
import statistics
from pathlib import Path

@dataclass(frozen=True)
class Lesson:
    key: str
    title: str
    patterns: dict
    instruction: str
    assessment: str = "pitch"

LESSONS = [
 Lesson("range", "Exploración de tesitura", {"Notas cómodas": [0,2,4,2,0]}, "Canta en una zona cómoda. Repite en varios tonos sin buscar extremos. Guarda únicamente notas que tú confirmes cómodas; esto no clasifica tu tipo de voz."),
 Lesson("breath", "Respiración", {"Dosificación": [0,0,0,0]}, "Inspira con comodidad y exhala suavemente en s durante 4 pulsos. Descansa otros 4. Aumenta la duración solo si resulta fácil. El micrófono no mide expansión costal ni capacidad pulmonar.", "guided"),
 Lesson("warm", "Calentamiento", {"Humming": [0,2,4,2,0], "Trinos de labios y lengua": [0,2,4,5,4,2,0], "Pajilla y sirena": [0,4,7,12,7,4,0]}, "Empieza suave con humming, trinos o pajilla. Las notas son anclas para una sirena, no escalones obligatorios. Descansa si hay molestia."),
 Lesson("pitch", "Afinación", {"Tono sostenido": [0,0,0,0], "Aproximaciones": [0,1,0,-1,0], "Saltos": [0,4,0,7,0]}, "Escucha primero y canta después con auriculares. Mantén cada nota sin perseguir cada oscilación del indicador."),
 Lesson("scales", "Escalas y modos", {"Mayor": [0,2,4,5,7,9,11,12], "Menor natural": [0,2,3,5,7,8,10,12], "Menor armónica": [0,2,3,5,7,8,11,12], "Menor melódica": [0,2,3,5,7,9,11,12], "Cromática": list(range(13)), "Pentatónica": [0,2,4,7,9,12], "Blues": [0,3,5,6,7,10,12], "Dórico": [0,2,3,5,7,9,10,12], "Frigio": [0,1,3,5,7,8,10,12], "Lidio": [0,2,4,6,7,9,11,12], "Mixolidio": [0,2,4,5,7,9,10,12], "Locrio": [0,1,3,5,6,8,10,12]}, "Canta ascendiendo y descendiendo. Transporta toda la secuencia a una zona cómoda."),
 Lesson("intervals", "Intervalos", {f"{n} semitonos": [0,n,0] for n in range(1,25)}, "Escucha los dos sonidos, imagina el segundo y cántalo. No fuerces los intervalos compuestos."),
 Lesson("arps", "Arpegios", {"Mayor": [0,4,7,12], "Menor": [0,3,7,12], "Aumentado": [0,4,8,12], "Disminuido": [0,3,6,12], "Dominante 7": [0,4,7,10,12], "Mayor 7": [0,4,7,11,12], "Menor 7": [0,3,7,10,12], "Novena": [0,4,7,10,14]}, "Conecta las notas con un volumen cómodo; escucha la relación con la tónica."),
 Lesson("register", "Registros", {"Coordinación suave": [0,3,5,8,5,3,0]}, "Explora cambios suaves de color, pecho, cabeza y falsete sin aumentar presión. La app no identifica automáticamente registros ni certifica voz mixta.", "guided"),
 Lesson("transition", "Transiciones", {"Deslizamientos": [0,2,4,5,7,5,4,2,0]}, "Desliza entre anclas en una vocal cómoda. Reduce volumen al cruzar una transición. No se diagnostica passaggio.", "guided"),
 Lesson("resonance", "Resonancia", {"Vocales y humming": [0,2,0,4,0]}, "Alterna m, u, o, a sin elevar volumen. Observa el espectro como referencia acústica; no identifica tensión ni colocación anatómica.", "guided"),
 Lesson("agility", "Agilidad", {"Run": [0,2,4,2,0,4,7,4,0], "Melisma": [0,2,3,5,3,2,0]}, "Practica lentamente con articulación ligera antes de subir el tempo."),
 Lesson("vibrato", "Vibrato", {"Tono recto y libre": [0,0,0,0]}, "Sostén una nota cómoda y alterna tono recto con vibrato libre. La dispersión tonal mostrada no equivale a calidad de vibrato.", "guided"),
 Lesson("dynamic", "Dinámica", {"Messa di voce": [0,0,0,0,0,0]}, "Crece y decrece suavemente sin cambiar de nota. El RMS es nivel digital relativo al equipo y distancia, no potencia vocal.", "guided"),
 Lesson("diction", "Dicción", {"Ma-me-mi-mo-mu": [0,2,4,2,0], "Tres tristes tigres": [0,0,2,2,0]}, "Articula cada sílaba al pulso; repite el trabalenguas lentamente. Revisa tu grabación: no hay reconocimiento automático de pronunciación.", "guided"),
 Lesson("rhythm", "Ritmo", {"Pulso": [0,0,0,0], "Síncopa": [0,2,0,4]}, "Escucha el patrón y reproduce sus ataques. El resultado temporal compara la voz con el reloj de la secuencia; calibra latencia antes de interpretarlo."),
 Lesson("ear", "Oído para cantantes", {"Eco melódico": [0,4,2,7,0], "Intervalo aleatorio": [0,7,0]}, "Escucha sin cantar y responde después. Repite hasta poder anticipar mentalmente las notas."),
 Lesson("harmony", "Armonización", {"Tercera superior": [4,6,8,9,11], "Quinta": [7,9,11,12], "Coral": [0,4,7,4,0]}, "Exporta el ejercicio y canta una segunda voz sobre él. La medición de altura requiere voz aislada o auriculares."),
 Lesson("solfege", "Solfeo", {"Do re mi": [0,2,4,5,7,9,11,12], "Dictado": [0,4,2,5,0]}, "Lee las notas objetivo y canta sus nombres antes de escucharlas. El MIDI conserva el material para un editor de partituras."),
 Lesson("expression", "Interpretación", {"Fraseo": [0,2,4,7,5,2,0]}, "Repite una frase con dos intenciones; compara articulación, pausas y dinámica al escucharte. Evaluación por autoescucha.", "guided"),
 Lesson("improv", "Improvisación", {"Scat pentatónico": [0,2,4,7,9,7,4,2,0]}, "Usa el patrón como llamada y responde con una variación. La libertad musical no se puntúa como error de afinación.", "guided"),
 Lesson("endurance", "Resistencia", {"Frase y pausa": [0,2,4,5,4,2,0]}, "Trabaja frases cortas y descansa al menos el mismo tiempo. No entrenes hasta el agotamiento; la aplicación no mide fatiga fisiológica.", "guided"),
 Lesson("record", "Grabación", {"Dobles y consistencia": [0,4,7,4,0]}, "Graba dos tomas con distancia estable al micrófono. Compara duración, afinación y nivel en el laboratorio.", "guided"),
 Lesson("karaoke", "Canciones y karaoke", {"Melodía de práctica": [0,2,4,7,4,2,0]}, "Abre una base de audio y letras LRC propias. La base no contiene una melodía objetivo automáticamente; importa MIDI monofónico para evaluarla.", "guided"),
 Lesson("styles", "Géneros", {"Pop": [0,2,4,7,4,0], "Rock": [0,0,7,5,0], "Metal": [0,3,5,3,0], "Rap": [0,0,0,0], "Trap": [0,3,5,3,0], "R&B": [0,2,3,5,7,5,3,2,0], "Soul": [0,3,5,7,5,0], "Jazz": [0,4,7,9,10,9,7,0], "Blues": [0,3,5,6,7,10,7,0], "Ópera": [0,4,7,12,7,4,0], "Teatro musical": [0,2,4,7,9,7,0], "Reguetón": [0,0,3,5,3,0], "Gospel": [0,4,7,9,12,9,7,4,0], "Coral": [0,4,7,4,0]}, "Patrones introductorios para fraseo por estilo. Distorsión, guturales, fry y belting requieren acompañamiento cualificado; no se evalúan ni se certifican aquí.", "guided"),
]

def generate(lesson, variant, root=57, low=48, high=72, bpm=80, repeats=1, level=1, seed=0):
    if not 0 <= low <= high <= 127 or not 40 <= bpm <= 220 or not 1 <= repeats <= 8 or not 1 <= level <= 5:
        raise ValueError("Parámetros fuera de rango")
    pattern = list(lesson.patterns[variant])
    if max(pattern)-min(pattern)>high-low:
        raise ValueError("Amplía tu rango cómodo o elige un patrón de menor extensión")
    root = max(low-min(pattern), min(high-max(pattern), root))
    if lesson.key == "ear":
        rng=random.Random(seed)
        pattern=[0]+[rng.choice(pattern) for _ in range(3+level)]+[0]
    if lesson.key in ("scales", "arps"):
        pattern += pattern[-2::-1]
    duration = .5 if lesson.key == "agility" and level>=3 else 1.
    # A repeated sustained target remains one event, so silence cannot earn a hold.
    events=[]; beat=0.
    for _ in range(repeats):
        for step in pattern:
            events.append(dict(midi=root+step, beat=beat, duration=duration));beat+=duration
        beat+=len(pattern)*duration if lesson.key in ('breath','endurance') else 2
    return dict(module=lesson.key, variant=variant, bpm=bpm, events=events, beats=beat)

def score(events, frames, bpm, latency=0., tolerance=50):
    results=[]
    for event in events:
        start=event["beat"]*60/bpm+latency;end=start+event["duration"]*60/bpm
        data=[f for f in frames if start<=f["time"]<end]
        voiced=[f for f in data if f["midi"]>0 and f["confidence"]>=.85]
        hit=[f for f in voiced if abs(f["midi"]-event["midi"])*100<=tolerance]
        results.append(dict(target=event["midi"], coverage=len(voiced)/max(1,len(data)), accuracy=len(hit)/max(1,len(data)), cents=statistics.median([(f["midi"]-event["midi"])*100 for f in voiced]) if voiced else None,
                            onset_ms=(voiced[0]["time"]-start)*1000 if voiced else None))
    return dict(score=round(100*statistics.mean([r["accuracy"] for r in results]),1) if results else 0, notes=results, measured_frames=len(frames))

def activity_regions(frames,threshold=.003,gap=.6):
    """Group observed level activity; not transcription or speaker identity."""
    regions=[]
    for f in frames:
        if f['rms']<threshold:continue
        start=f['time'];end=start+.08
        if regions and start-regions[-1]['end']<=gap:regions[-1]['end']=end
        else:regions.append(dict(start=start,end=end))
    return [r for r in regions if r['end']-r['start']>=.25]

class Profile:
    def __init__(self,path):
        Path(path).parent.mkdir(parents=True,exist_ok=True)
        self.db=sqlite3.connect(path)
        self.db.executescript("CREATE TABLE IF NOT EXISTS attempts(id INTEGER PRIMARY KEY, module TEXT, score REAL, source TEXT, created TEXT DEFAULT CURRENT_TIMESTAMP); CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY,value TEXT); CREATE TABLE IF NOT EXISTS guided(id INTEGER PRIMARY KEY,module TEXT,seconds REAL,created TEXT DEFAULT CURRENT_TIMESTAMP);")
    def record(self,module,result,source):
        if source not in ("microphone","file") or result["measured_frames"]<1:
            raise ValueError("Se requiere evidencia de audio para guardar puntuación")
        with self.db:self.db.execute("INSERT INTO attempts(module,score,source) VALUES(?,?,?)",(module,result["score"],source))
    def history(self):return self.db.execute("SELECT module,round(avg(score),1),count(*) FROM attempts GROUP BY module").fetchall()
    def record_guided(self,module,seconds):
        if not math.isfinite(seconds) or seconds<=0:raise ValueError('Duración inválida')
        with self.db:self.db.execute('INSERT INTO guided(module,seconds) VALUES(?,?)',(module,seconds))
    def guided_history(self):return self.db.execute('SELECT module,count(*),sum(seconds) FROM guided GROUP BY module').fetchall()
    def level(self,module):
        values=[r[0] for r in self.db.execute("SELECT score FROM attempts WHERE module=? ORDER BY id DESC LIMIT 3",(module,))]
        return 1 if len(values)<3 else max(1,min(5,1+int(statistics.mean(values)//20)))
    def get(self,key,default):
        row=self.db.execute("SELECT value FROM settings WHERE key=?",(key,)).fetchone();return row[0] if row else default
    def set(self,key,value):
        with self.db:self.db.execute("INSERT OR REPLACE INTO settings VALUES(?,?)",(key,str(value)))

def export_midi(exercise,path):
    def vlq(value):
        data=[value&127];value>>=7
        while value:data.insert(0,(value&127)|128);value>>=7
        return bytes(data)
    tempo=round(60000000/exercise["bpm"]);messages=[(0,b'\xff\x51\x03'+tempo.to_bytes(3,'big'))]
    for e in exercise["events"]:
        messages += [(round(e["beat"]*480),bytes([0x90,e["midi"],80])),(round((e["beat"]+e["duration"])*480),bytes([0x80,e["midi"],0]))]
    track=b'';previous=0
    for t,msg in sorted(messages,key=lambda p:(p[0],p[1][0])):track+=vlq(t-previous)+msg;previous=t
    track+=b'\x00\xff\x2f\x00'
    Path(path).write_bytes(b'MThd'+struct.pack('>IHHH',6,0,1,480)+b'MTrk'+struct.pack('>I',len(track))+track)

def import_midi(path):
    """Read PPQ SMF 0/1; reject overlaps instead of guessing a vocal line."""
    data=Path(path).read_bytes()
    if data[:4]!=b'MThd' or len(data)<14:raise ValueError("MIDI inválido")
    size,fmt,tracks,ppq=struct.unpack('>IHHH',data[4:14])
    if fmt>1 or ppq&0x8000 or not ppq:raise ValueError("Usa MIDI 0/1 con resolución PPQ")
    pos=8+size;events=[];tempo=500000
    for _ in range(tracks):
        if data[pos:pos+4]!=b'MTrk':raise ValueError("Pista MIDI inválida")
        length=int.from_bytes(data[pos+4:pos+8],'big');p=pos+8;end=p+length;tick=0;running=None;active={}
        if end>len(data):raise ValueError("MIDI truncado")
        def variable():
            nonlocal p
            n=0
            for _ in range(4):
                if p>=end:raise ValueError("MIDI truncado")
                b=data[p];p+=1;n=(n<<7)|(b&127)
                if b<128:return n
            raise ValueError("Delta MIDI inválido")
        while p<end:
            tick+=variable();status=data[p]
            if status>=128:p+=1;running=status if status<240 else None
            elif running is not None:status=running
            else:raise ValueError("Estado MIDI inválido")
            if status==255:
                kind=data[p];p+=1;n=variable();payload=data[p:p+n];p+=n
                if kind==81:
                    value=int.from_bytes(payload,'big')
                    if tick!=0 or len(payload)!=3 or value<=0:raise ValueError("Usa MIDI con tempo constante")
                    tempo=value
            elif status in (240,247):
                n=variable();p+=n
            elif 128<=status<240:
                n=1 if status&240 in (192,208) else 2;payload=data[p:p+n];p+=n
                if len(payload)!=n:raise ValueError("MIDI truncado")
                key=(status&15,payload[0])
                if status&240==144 and payload[1]>0:
                    if key in active:raise ValueError("Notas superpuestas")
                    active[key]=tick
                elif status&240==128 or (status&240==144 and payload[1]==0):
                    if key in active:
                        start=active.pop(key)
                        if tick>start:events.append(dict(midi=key[1],beat=start/ppq,duration=(tick-start)/ppq))
            else:raise ValueError("Evento MIDI no admitido")
            if p>end:raise ValueError("MIDI truncado")
        if active:raise ValueError("MIDI con notas sin cierre")
        pos=end
    events.sort(key=lambda e:e['beat'])
    if not events or len(events)>4096:raise ValueError("MIDI vacío o demasiado largo")
    for a,b in zip(events,events[1:]):
        if a['beat']+a['duration']>b['beat']+1e-6:raise ValueError("Importa una melodía monofónica sin acordes")
    bpm=60000000/tempo
    if not 40<=bpm<=220:raise ValueError("Tempo fuera de 40–220 BPM")
    return dict(module='karaoke',variant=Path(path).stem,bpm=bpm,events=events,beats=max(e['beat']+e['duration'] for e in events))
