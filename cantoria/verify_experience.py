"""Capturas de la app real y prueba de importación, sin resultados ficticios."""
import sys,time,json
from pathlib import Path
from PySide6.QtWidgets import QApplication
from cantoria.experience import ExperienceWindow,PALETTE
out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True)
profile_path=Path(__file__).resolve().parents[1]/'logs/cantoria/ux-visual-profile'
app=QApplication([]);w=ExperienceWindow(profile_path);w.show();app.processEvents()
def luminance(value):
    rgb=[int(value[i:i+2],16)/255 for i in (1,3,5)]
    rgb=[v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4 for v in rgb]
    return sum(a*b for a,b in zip(rgb,[.2126,.7152,.0722]))
contrast={}
for fg in ('text','muted','lime','lilac'):
    for bg in ('bg','panel','raised'):
        a,b=sorted([luminance(PALETTE[fg]),luminance(PALETTE[bg])]);contrast[fg+'/'+bg]=(b+.05)/(a+.05);assert contrast[fg+'/'+bg]>=4.5
(out/'contraste.json').write_text(json.dumps(contrast,indent=2))
def capture(name):
    app.processEvents();w.grab().save(str(out/(name+'.png')))
capture('02-inicio-aplicado');w.open_lesson(3);capture('03-practica-aplicada')
w.navigate(1);capture('04-aprender');w.resize(1080,780);w.navigate(0);capture('05-inicio-minimo');w.open_lesson(3);capture('06-practica-minima')
w.navigate(4);capture('09-canciones');w.navigate(5);capture('10-progreso');w.open_lesson(3)
before=w.profile.history();w.frames=[];w.finish_practice();capture('07-sin-senal');assert before==w.profile.history()
w.resize(1320,880)
if len(sys.argv)>2:
    w.load_file(sys.argv[2]);deadline=time.monotonic()+30
    while w.busy and time.monotonic()<deadline:app.processEvents();time.sleep(.02)
    assert w.file_result and w.regions.count()==3
    capture('08-mi-voz-real')
w.close();app.processEvents();print('Recorrido y capturas correctos. Progreso sin cambios por pruebas sin señal.')
