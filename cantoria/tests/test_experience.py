"""Pruebas de recorridos, sin fabricar resultados de micrófono."""
from pathlib import Path
from PySide6.QtWidgets import QApplication,QLabel
from PySide6.QtCore import QTimer
from cantoria.experience import ExperienceWindow,GROUPS

def test_guided_experience_and_silent_recovery(tmp_path):
    app=QApplication.instance() or QApplication([])
    w=ExperienceWindow(tmp_path);w.show();app.processEvents()
    assert w.deck.currentIndex()==0
    assert w.deck.widget(0).findChild(QLabel,'hero').font().pixelSize()==38
    assert sorted(i for _,_,indices in GROUPS for i in indices)==list(range(24))
    w.open_lesson(3);assert w.deck.currentIndex()==2
    assert w.main_action.text()=='Escuchar la frase'
    w.listen();assert w.mode=='listen';assert not w.main_action.isEnabled()
    # Advance only the reference clock; no synthetic microphone frames.
    w.play_start-=100;w.tick_inner()
    assert w.main_action.text()=='Cantar ahora';assert w.main_action.isEnabled()
    before=w.profile.history();w.frames=[];w.finish_practice()
    assert w.coach.text()=='No pudimos oír tu voz.';assert w.profile.history()==before
    w.navigate(0);assert w.mode=='idle'
    for i in range(24):w.open_lesson(i);assert w.exercise is not None
    w.settings();app.processEvents();assert w.audio_panel.isHidden()
    w.settings_dialog.hide()
    QTimer.singleShot(50,lambda:next(d for d in w.findChildren(__import__('PySide6.QtWidgets',fromlist=['QDialog']).QDialog) if d.windowTitle()=='Personaliza tu práctica').accept())
    w.customize();assert w.root.parentWidget()==w.legacy
    w.open_lesson(3);assert w.main_action.isEnabled()
    w.close();app.processEvents()
