import math
import random
import pytest
from cantoria.academy import LESSONS,generate,score,Profile,export_midi,import_midi
from cantoria import cantoria_native as native

@pytest.mark.parametrize('rate',[44100,48000,96000])
@pytest.mark.parametrize('hz',[65.406,110,220,440,880,1046.502])
def test_yin_frequency(rate,hz):
    x=[.2*math.sin(2*math.pi*hz*i/rate) for i in range(round(rate*.08))]
    result=native.analyze(x,rate)
    assert abs(1200*math.log2(result['hz']/hz))<12
    assert result['confidence']>.85
    assert abs(result['rms']-.2/math.sqrt(2))<.01
    assert len(result['spectrum'])==64

def test_silence_noise_dc_invalid():
    rng=random.Random(42)
    for x in ([0.]*3840,[.4]*3840,[rng.uniform(-.1,.1) for _ in range(3840)]):
        assert native.analyze(x,48000)['midi']==-1
    with pytest.raises(ValueError):native.analyze([float('nan')]*3840,48000)
    with pytest.raises(ValueError):native.analyze([],48000)

def test_harmonics_and_detuning():
    rate=48000;hz=220*2**(.23/12)
    x=[.2*math.sin(2*math.pi*hz*i/rate)+.12*math.sin(4*math.pi*hz*i/rate)+.05 for i in range(3840)]
    assert abs(native.analyze(x,rate)['midi']-57.23)<.08

def test_curriculum_bounds():
    assert len(LESSONS)==24
    for lesson in LESSONS:
        for variant in lesson.patterns:
            ex=generate(lesson,variant,root=90,low=40,high=80,repeats=3,seed=1)
            assert all(40<=e['midi']<=80 for e in ex['events'])
            assert all(a['beat']<b['beat'] for a,b in zip(ex['events'],ex['events'][1:]))
    with pytest.raises(ValueError):generate(LESSONS[4],'Mayor',low=60,high=64)

def test_scoring_silence_wrong_note_timing():
    events=[dict(midi=69,beat=0,duration=1)]
    good=[dict(time=i*.04,midi=69,confidence=.99) for i in range(25)]
    assert score(events,good,60)['score']==100
    assert score(events,[],60)['score']==0
    assert score(events,[dict(f,midi=-1) for f in good],60)['score']==0
    assert score(events,[dict(f,midi=70) for f in good],60)['score']==0
    assert score(events,[dict(f,time=f['time']+2) for f in good],60)['score']==0

def test_midi_roundtrip_and_polyphony(tmp_path):
    ex=generate(LESSONS[4],'Mayor',bpm=90)
    path=tmp_path/'exercise.mid';export_midi(ex,path);read=import_midi(path)
    assert read['events']==ex['events'];assert abs(read['bpm']-90)<.001
    ex['events'][1]['beat']=0;export_midi(ex,path)
    with pytest.raises(ValueError):import_midi(path)

def test_profile_persistence_evidence_and_adaptation(tmp_path):
    path=tmp_path/'profile.sqlite3';p=Profile(path)
    with pytest.raises(ValueError):p.record('pitch',dict(score=100,measured_frames=0),'microphone')
    with pytest.raises(ValueError):p.record('pitch',dict(score=100,measured_frames=10),'synthetic')
    for _ in range(3):p.record('pitch',dict(score=90,measured_frames=50),'file')
    p.set('low',48);p.db.close();p=Profile(path)
    assert p.get('low',0)=='48';assert p.level('pitch')==5;assert p.history()[0][2]==3

def test_native_wav_pipeline(tmp_path):
    path=tmp_path/'synth.wav';native.render(str(path),[57,60,64],120)
    result=native.analyze_file(str(path));assert result['seconds']==1.5
    voiced=[f for f in result['frames'] if f['midi']>0];assert len(voiced)>20
    assert any(abs(f['midi']-57)<.1 for f in voiced)
    assert any(abs(f['midi']-64)<.1 for f in voiced)
    with pytest.raises(RuntimeError):native.render(str(path),[57],120)

def test_end_to_end_synthetic_sequence_scoring(tmp_path):
    path=tmp_path/'reference.wav';native.render(str(path),[57,60,64],120)
    result=native.analyze_file(str(path))
    events=[dict(midi=n,beat=i,duration=1) for i,n in enumerate([57,60,64])]
    evaluated=score(events,result['frames'],120)
    assert evaluated['score']>=90
    assert score([dict(e,midi=e['midi']+2) for e in events],result['frames'],120)['score']<10

def test_guided_activity_and_rest(tmp_path):
    p=Profile(tmp_path/'profile.sqlite3');p.record_guided('breath',12)
    assert p.history()==[]
    assert p.guided_history()==[('breath',1,12.)]
    ex=generate(LESSONS[1],'Dosificación',repeats=2)
    assert ex['events'][4]['beat']==8
    ex=generate(LESSONS[20],'Frase y pausa',repeats=2)
    assert ex['events'][7]['beat']==14

def test_real_format_float64_stereo_and_odd_chunk(tmp_path):
    import struct
    rate=48000;count=rate//2
    # The left channel is silent: the decoder must select the right one.
    data=b''.join(struct.pack('<dd',0.,.2*math.sin(2*math.pi*220*i/rate)) for i in range(count))
    fmt=struct.pack('<HHIIHH',3,2,rate,rate*16,16,64)
    payload=b'WAVEJUNK'+struct.pack('<I',1)+b'x\0'+b'fmt '+struct.pack('<I',16)+fmt+b'data'+struct.pack('<I',len(data))+data
    path=tmp_path/'voz con acentos á.wav';path.write_bytes(b'RIFF'+struct.pack('<I',len(payload))+payload)
    result=native.analyze_file(str(path))
    assert result['decoder']=='WAV IEEE float64'
    assert result['channels']==2
    assert result['seconds']==.5
    assert all(abs(f['midi']-57)<.1 for f in result['frames'])
    path.write_bytes(path.read_bytes()[:-1])
    with pytest.raises(RuntimeError):native.analyze_file(str(path))

def test_activity_regions_exclude_silence_and_group_short_pauses():
    from cantoria.academy import activity_regions
    frames=[dict(time=i*.04,rms=.02 if 25<=i<=50 or 60<=i<=75 or 120<=i<=130 else 0) for i in range(150)]
    regions=activity_regions(frames)
    assert len(regions)==2
    assert regions[0]['start']==1.
    assert regions[0]['end']==3.08
