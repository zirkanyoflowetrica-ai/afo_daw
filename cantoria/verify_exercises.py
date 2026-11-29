"""Verificación visual de ejercicios, guardado y entrada libre real si está disponible."""
import sys,time,json
from pathlib import Path
from PySide6.QtWidgets import QApplication
from cantoria.experience import ExperienceWindow
out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True)
data=Path(__file__).resolve().parents[1]/'logs/cantoria/exercise-visual-profile'
app=QApplication([]);w=ExperienceWindow(data);w.show();w.navigate(6);app.processEvents()
def snap(title):app.processEvents();w.grab().save(str(out/(title+'.png')))
w.creator.new();w.creator.scale.setCurrentText('Menor natural (eólico)');w.creator.preset.setCurrentText('Cinco notas');snap('01-predeterminados')
w.creator.modes.setCurrentIndex(1);w.creator.title.setText('Mi frase de canto');w.creator.add_note(rest=True);w.creator.save();snap('02-personalizado')
w.creator.practice();snap('03-practica-personalizada');assert w.exercise['scale_exercise']
w.navigate(6);w.creator.modes.setCurrentIndex(2);snap('04-libre-escala')
w.resize(1080,780);app.processEvents();snap('05-libre-minimo');w.creator.modes.setCurrentIndex(1);snap('06-editor-minimo')
w.resize(1320,880);w.creator.modes.setCurrentIndex(2)
report=dict(scales=w.creator.scale.count(),presets=w.creator.preset.count(),saved=bool(w.creator.identifier))
try:
    w.driver.setCurrentText('ASIO');w.input.setCurrentText('FL Studio ASIO');w.output_device.setCurrentText('FL Studio ASIO');w.open_audio()
    before=w.profile.history();w.creator.practice();until=time.monotonic()+2
    while time.monotonic()<until:app.processEvents();time.sleep(.02)
    assert w.mode=='monitor';assert not w.plot.events;assert w.phase=='free'
    report.update(audio=w.audio.info(),windows=len(w.frames),peak_rms=max((f['rms'] for f in w.frames),default=0),progress_unchanged=w.profile.history()==before)
    snap('07-libre-entrada-real');w.stop_user();assert w.profile.history()==before
    w.navigate(6);assert w.mode=='idle'
except Exception as e:report['input_check_error']=str(e)
w.close();app.processEvents();(out/'verificacion.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8');print(json.dumps(report,ensure_ascii=False))
