"""Recorrido real de ventanas; nunca genera muestras de micrófono."""
import json
import sys
from pathlib import Path
from PySide6.QtWidgets import QApplication
from cantoria.gui import Window,COLORS
from cantoria.academy import LESSONS

out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True)
app=QApplication([]);w=Window(out/'profile');w.show();app.processEvents()
report=dict(devices=w.audio.devices(),audio=w.audio.info(),modules=[],contrast={})
def luminance(hex):
    c=[int(hex[i:i+2],16)/255 for i in (1,3,5)]
    c=[x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4 for x in c]
    return sum(a*b for a,b in zip(c,[.2126,.7152,.0722]))
for foreground in ('text','muted','accent','voice'):
    for background in ('bg','panel'):
        a,b=sorted([luminance(COLORS[foreground]),luminance(COLORS[background])])
        ratio=(b+.05)/(a+.05);report['contrast'][foreground+'/'+background]=ratio;assert ratio>=4.5
for index,lesson in enumerate(LESSONS):
    w.modules.setCurrentRow(index);app.processEvents();assert w.exercise
    assert w.lesson.key==lesson.key
    report['modules'].append(lesson.key)
w.modules.setCurrentRow(3);app.processEvents();w.grab().save(str(out/'academia.png'))
w.resize(1000,720);app.processEvents();w.grab().save(str(out/'academia-minima.png'))
for index,name in [(1,'audio'),(2,'laboratorio'),(3,'perfil')]:
    w.tabs.setCurrentIndex(index);app.processEvents();w.grab().save(str(out/(name+'.png')))
w.close();app.processEvents();(out/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(report,ensure_ascii=False))
