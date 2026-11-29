import copy
import json
import math
import pytest
from cantoria.exercises import SCALES,PRESETS,default_definition,build_exercise,ExerciseLibrary
from cantoria.academy import Profile,export_midi,import_midi

@pytest.mark.parametrize('scale',SCALES)
@pytest.mark.parametrize('preset',PRESETS)
def test_presets_respect_scale_and_range(scale,preset):
    d=default_definition(root=60,low=36,high=84);d.update(scale=scale,preset=preset,octaves=2)
    ex=build_exercise(d)
    assert all((e['midi']-ex['root'])%12 in SCALES[scale] for e in ex['events'])
    assert all(36<=e['midi']<=84 for e in ex['events'])
    assert ex['root']%12==60%12
    assert all(a['beat']+a['duration']<=b['beat'] for a,b in zip(ex['events'],ex['events'][1:]))

def test_custom_rhythm_rests_and_midi_roundtrip(tmp_path):
    d=default_definition();d.update(mode='custom',sequence=[dict(degree=0,duration=.5),dict(degree=None,duration=1),dict(degree=2,duration=2)],repeats=2)
    ex=build_exercise(d)
    assert [e['beat'] for e in ex['events']]==[0.,1.5,5.5,7.]
    assert [e['duration'] for e in ex['events']]==[.5,2.,.5,2.]
    path=tmp_path/'custom.mid';export_midi(ex,path);loaded=import_midi(path)
    assert loaded['events']==ex['events']

def test_library_save_update_reopen_and_no_fake_progress(tmp_path):
    p=Profile(tmp_path/'profile.sqlite3');lib=ExerciseLibrary(p.db);d=default_definition()
    identifier=lib.save('Mi frase',d);d['scale']='Pentatónica menor';lib.save('Mi frase revisada',d,identifier)
    assert len(lib.entries())==1;p.db.close()
    p=Profile(tmp_path/'profile.sqlite3');lib=ExerciseLibrary(p.db);title,read=lib.load(identifier)
    assert title=='Mi frase revisada';assert read==d;assert not p.history()
    copy_id=lib.save('Otra frase',read);assert copy_id!=identifier
    with pytest.raises(ValueError):lib.save('',read)

@pytest.mark.parametrize('change',[
    dict(mode='custom',sequence=[]),dict(mode='custom',sequence=[dict(degree=None,duration=1)]),
    dict(mode='custom',sequence=[dict(degree=99,duration=1)]),
    dict(mode='custom',sequence=[dict(degree=0,duration=float('nan'))]),
    dict(root=True),dict(bpm=0),dict(scale='Desconocida'),dict(version=2),
    dict(low=60,high=64),dict(duration=4,bpm=40,repeats=8,preset='Escalera de agilidad',octaves=2,low=24,high=96),
])
def test_invalid_input_never_becomes_exercise(change):
    d=default_definition();d.update(change)
    with pytest.raises(ValueError):build_exercise(d)

def test_editor_roundtrip_and_practice(tmp_path):
    from PySide6.QtWidgets import QApplication
    from cantoria.experience import ExperienceWindow
    app=QApplication.instance() or QApplication([]);w=ExperienceWindow(tmp_path);w.show();app.processEvents();w.navigate(6)
    editor=w.creator;editor.scale.setCurrentText('Pentatónica menor');editor.modes.setCurrentIndex(1)
    duration=editor.table.cellWidget(0,1);duration.setCurrentIndex(duration.findData(.5));app.processEvents();assert editor.sequence[0]['duration']==.5
    editor.add_note(rest=True);assert editor.sequence[-1]['degree'] is None
    editor.restore();assert editor.sequence[-1]['degree'] is not None
    editor.title.setText('Frase de prueba');editor.save();identifier=editor.identifier
    editor.new();editor.saved.setCurrentIndex(editor.saved.findData(identifier));editor.load_selected()
    assert editor.scale.currentText()=='Pentatónica menor';assert editor.modes.currentIndex()==1
    assert editor.sequence[0]['duration']==.5
    w.steps.setText('LIBRE · TU ESCALA COMO REFERENCIA')
    editor.practice();assert w.deck.currentIndex()==2;assert w.exercise['scale_exercise'];assert w.lesson.assessment=='pitch';assert 'ESCUCHA' in w.steps.text()
    w.customize();assert w.deck.currentIndex()==6
    editor.root.setValue(85);assert editor.display_root==editor.exercise['root']
    assert editor.table.item(0,0).text()==__import__('cantoria.gui',fromlist=['name']).name(editor.exercise['events'][0]['midi'])
    free=editor.definition();free['mode']='free';w.exercise=build_exercise(free);w.free_definition=free
    w.open_lesson(4);assert w.exercise['events'];assert w.free_definition is None;assert w.listen_again.isVisible()
    assert not w.profile.history();w.close();app.processEvents()

@pytest.mark.parametrize('scale',SCALES)
def test_free_mode_has_scale_guides_without_target_or_duration(scale):
    from cantoria.exercises import locate_in_scale
    d=default_definition();d.update(mode='free',scale=scale,sequence=[])
    ex=build_exercise(d);assert ex['free'];assert ex['events']==[];assert ex['beats']==0
    for step in SCALES[scale]:
        located=locate_in_scale(57+step+.12,57,scale)
        assert located['in_scale'];assert located['cents']==12

def test_free_pitch_outside_scale_is_described_not_scored(tmp_path):
    from cantoria.exercises import locate_in_scale
    located=locate_in_scale(58.1,57,'Mayor (jónico)')
    assert not located['in_scale'];assert located['note']==58;assert located['nearest']==59
    p=Profile(tmp_path/'free.sqlite3');lib=ExerciseLibrary(p.db);d=default_definition();d['mode']='free'
    identifier=lib.save('Mi canción libre',d);assert lib.load(identifier)[1]['mode']=='free';assert not p.history()
