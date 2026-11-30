"""Recorrido funcional y visual de Training M, con reloj y motor reales."""
import json
import os
import sys
import time
from pathlib import Path
from PySide6.QtCore import QUrl,QTimer
from PySide6.QtGui import QGuiApplication
from PySide6.QtQuick import QQuickWindow
from PySide6.QtQml import QQmlApplicationEngine
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'app'))
from afcore.qt import configure_fonts
from training_m.__main__ import Trainer
from training_m.vocal import VocalTrainer
OUT=ROOT/'logs/ecosystem/revision2/functional'
OUT.mkdir(parents=True,exist_ok=True)
app=QGuiApplication([])
configure_fonts(app)
trainer=Trainer(OUT/'data')
engine=QQmlApplicationEngine()
engine.rootContext().setContextProperty('trainer',trainer)
vocal = VocalTrainer(trainer.audio, trainer.progress, trainer)
engine.rootContext().setContextProperty('vocal', vocal)
engine.load(QUrl.fromLocalFile(str(ROOT/'app/training_m/Main.qml')))
assert engine.rootObjects()
window=engine.rootObjects()[0]
checks=[]
def check(name, condition, detail=''):
 checks.append(dict(name=name,passed=bool(condition),detail=detail))
 if not condition: raise AssertionError(name+': '+str(detail))
def capture(name):
 app.processEvents()
 check('captura '+name,window.grabWindow().save(str(OUT/(name+'.png'))))
def finish():
 code=0
 try:
  state=trainer.performanceState()
  check('interpretación con reloj real',state['finished'] and state['score']>=90,state)
  check('progreso interpretación guardado',any(r['exercise']=='interpretacion-Piano-0' and r['correct']>=1 for r in trainer.progress.summary()))
  trainer.audio.close()
  reloaded=Trainer(OUT/'data')
  check('progreso tras reapertura',reloaded.progress.summary()==trainer.progress.summary())
  (OUT/'report.json').write_text(json.dumps(dict(passed=True,checks=checks),ensure_ascii=False,indent=2),encoding='utf-8')
  print(json.dumps(dict(passed=True,checks=len(checks)),ensure_ascii=False),flush=True)
 except Exception as exc:
  code=1
  (OUT/'report.json').write_text(json.dumps(dict(passed=False,error=str(exc),checks=checks),ensure_ascii=False,indent=2),encoding='utf-8')
  print(str(exc),flush=True)
 finally:app.exit(code)
def begin():
 try:
  for page in ('Aprender','Voz','Academias','Lección','Gimnasio','Laboratorio','Herramientas','Mi progreso'):
   if page=='Gimnasio':window.setProperty('current',trainer.newPractice('Nota-color',1))
   window.setProperty('page',page)
   app.processEvents()
   capture(page)
  check('pregunta correcta', 'Correcto' in trainer.answer(-1,trainer.current.answer))
  check('sin doble conteo','ya guardada' in trainer.answer(-1,trainer.current.answer))
  check('composición','Motivo reproduciéndose' in trainer.compose('60,64,67,64',100))
  check('exportar proyecto','Exportado' in trainer.exportProject())
  voice=trainer.recordVoice(True)
  if voice.startswith('Grabando'):
   QTimer.singleShot(1000,lambda:trainer.recordVoice(False))
  checks.append(dict(name='micrófono',passed=None,detail=voice))
  trainer.audio.stop()
  window.setProperty('page','Tocar')
  state=trainer.startPerformance('Piano',0)
  check('inicio interpretación',state.get('ok'),state)
  window.setProperty('performance',state)
  for n in state['notes']:
   QTimer.singleShot(round(n['time']*1000),lambda midi=n['midi']:trainer.playNote(midi))
  QTimer.singleShot(8300,finish)
 except Exception as exc:
  print('ERROR '+str(exc),flush=True);app.exit(1)
QTimer.singleShot(500,begin)
raise SystemExit(app.exec())
