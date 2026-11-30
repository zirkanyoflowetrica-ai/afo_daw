import json
import random
from pathlib import Path
import numpy as np
import pytest
import soundfile as sf
from afcore.audio import NativeAudio
from afcore.music import frequency
from training_m.curriculum import PRACTICES, practice
from training_m.performance import Performance
from training_m.__main__ import Trainer

@pytest.fixture
def audio():
 a=NativeAudio()
 yield a
 a.close()

def peak(x, rate):
 x=x[int(rate*.05):int(rate*.25)]
 return np.fft.rfftfreq(len(x),1/rate)[np.abs(np.fft.rfft(x*np.hanning(len(x)))).argmax()]

@pytest.mark.parametrize('midi', range(60,72))
def test_all_twelve_notes_render_at_correct_frequency(audio,tmp_path,midi):
 audio.prepare([(0.,midi)],beats=2)
 wav=audio.render(tmp_path/f'{midi}.wav')
 y,sr=sf.read(wav,always_2d=True)
 assert np.max(np.abs(y))>.005
 assert peak(y[:,0],sr)==pytest.approx(frequency(midi),abs=6)

@pytest.mark.parametrize('kind',PRACTICES)
def test_each_auditory_practice_really_renders(audio,tmp_path,kind):
 e=practice(kind,2,random.Random(4))
 assert e.notes and len(e.choices)>1 and e.choices[e.answer]
 audio.prepare(list(e.notes),e.bpm,beats=8,wave=e.wave,pan=e.pan,effects=e.effects)
 y,sr=sf.read(audio.render(tmp_path/'exercise.wav'),always_2d=True)
 assert np.sqrt(np.mean(y*y))>.0001
 assert y.shape[0]/sr>=2

def test_ab_gain_and_pan_are_measurable(audio,tmp_path):
 audio.prepare([(0.,69),(1.,72)],beats=4)
 a,sr=sf.read(audio.render(tmp_path/'A.wav'),always_2d=True)
 audio.prepare([(0.,69),(1.,72)],beats=4,effects=[('gain',{'output':-12})])
 b,_=sf.read(audio.render(tmp_path/'B.wav'),always_2d=True)
 ratio=np.sqrt(np.mean(b*b))/np.sqrt(np.mean(a*a))
 assert 20*np.log10(ratio)==pytest.approx(-12,abs=.7)
 audio.prepare([(0.,69)],beats=2,pan=-.9)
 left,_=sf.read(audio.render(tmp_path/'left.wav'),always_2d=True)
 assert np.sum(left[:,0]**2)>10*np.sum(left[:,1]**2)

def test_eq_changes_audio_without_changing_note_sequence(audio,tmp_path):
 notes=[(float(i),n) for i,n in enumerate((48,60,67,72))]
 audio.prepare(notes,beats=6,wave=0)
 a,sr=sf.read(audio.render(tmp_path/'plain.wav'),always_2d=True)
 audio.prepare(notes,beats=6,wave=0,effects=[('eq',{'hpf':900})])
 b,_=sf.read(audio.render(tmp_path/'filtered.wav'),always_2d=True)
 assert a.shape==b.shape
 assert np.sqrt(np.mean(b[:sr//3]**2))<.35*np.sqrt(np.mean(a[:sr//3]**2))

def test_performance_does_not_award_points_for_animation():
 now=[0.]
 p=Performance([(0.,60),(1.,62)],clock=lambda:now[0])
 now[0]=10
 assert p.snapshot()['finished'] and p.score()==0
 assert [n['state'] for n in p.notes]==['miss','miss']

def test_pitch_and_timing_are_both_required_and_spam_is_penalized():
 now=[0.]
 p=Performance([(0.,60),(1.,62)],clock=lambda:now[0])
 now[0]=2
 assert 'Otra nota' in p.hit(61)
 assert 'Bien' in p.hit(60)
 now[0]=2.75
 assert 'Bien' in p.hit(62)
 assert p.score()==67
 assert 'Fuera' in p.hit(62)
 assert p.score()==50

def test_progress_palette_and_no_duplicate_answer(tmp_path):
 t=Trainer(tmp_path)
 t.newPractice('Intervalos',1)
 assert 'Correcto' in t.answer(-1,t.current.answer)
 assert 'ya guardada' in t.answer(-1,t.current.answer)
 assert sum(r['attempts'] for r in t.progress.summary())==1
 assert 'guardado' in t.setColor(0,'#123456')
 assert Trainer(tmp_path).colors[0]=='#123456'
 assert 'hexadecimal' in t.setColor(0,'bad')
 assert sum(r['correct'] for r in Trainer(tmp_path).progress.summary())==1

def test_pitch_analysis_and_portable_afo_project(audio,tmp_path):
 audio.prepare([(float(i),69) for i in range(4)],beats=6)
 path=audio.render(tmp_path/'A4.wav')
 result=audio.analyze_pitch(path,69)
 assert abs(result['cents'])<20 and result['coverage']>.05
 t=Trainer(tmp_path)
 assert 'Motivo reproduciéndose' in t.compose('60,64,67,64',96)
 assert 'Exportado' in t.exportProject()
 docs=list((t.root/'proyectos').glob('*/*.afo'))
 assert len(docs)==1
 from allforone import project
 doc=project.load(docs[0])
 assert not doc['missing']
 y,sr=sf.read(doc['tracks'][0]['path'])
 assert np.max(np.abs(y))>.001
 assert 'Revisa' in t.compose('999',96)
 t.audio.close()
