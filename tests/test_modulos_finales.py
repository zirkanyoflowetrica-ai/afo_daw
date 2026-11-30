"""Los 13 módulos que faltaban de la biblioteca nativa: Routing, Convolution, Creative Convolver, Match EQ y
Reference (native/src/fx/FxFiles.h); FM, Granular, Teclas y Modelo físico (AfoSynth); acorde, escala,
humanizar y Pattern Generator. Todo medido en el render real del motor; al final, dos canciones completas."""
import json

import numpy as np
import pytest
import soundfile as sf

from allforone import midi_edit, project
from allforone.engine_host import EngineHost, afo_audio, synth_settings

pytestmark = pytest.mark.skipif(afo_audio is None, reason="afo_audio no compilado")
SR = 48000


@pytest.fixture()
def host():
    h = EngineHost.create()
    assert h.ok, h.error
    d = h.engine.device_info()
    if d["sample_rate"] != SR:
        err = h.engine.set_audio_device(d["type"], d["output"], d["input"], float(SR), d["buffer_size"])
        if err:
            pytest.skip(f"el dispositivo de audio no abre a {SR} Hz: {err}")
    h.engine.set_tempo(120.0)
    yield h
    h.engine = None


def db(x):
    return 20 * np.log10(max(1e-9, float(x)))


def rms(x):
    return float(np.sqrt(np.mean(np.square(x))))


def tone(hz=440.0, amp=-12.0, sec=2.0):
    return 10 ** (amp / 20) * np.sin(2 * np.pi * hz * np.arange(int(sec * SR)) / SR)


def noise(amp=-24.0, sec=4.0, seed=1):
    return 10 ** (amp / 20) * np.random.default_rng(seed).standard_normal(int(sec * SR))


def wav(tmp, y, name):
    p = tmp / name
    sf.write(str(p), np.stack([y, y], 1) if y.ndim == 1 else y, SR, subtype="FLOAT")
    return str(p)


def render(eng, tmp, name="out.wav"):
    out = tmp / name
    assert eng.render_to_wav(str(out))
    y, sr = sf.read(str(out))
    assert sr == SR and np.all(np.isfinite(y))
    return y


def peak_hz(x, lo=30.0, hi=12000.0):
    n = 1 << 18
    m = np.abs(np.fft.rfft(x * np.hanning(len(x)), n))
    f = np.fft.rfftfreq(n, 1 / SR)
    m[(f < lo) | (f > hi)] = 0
    return float(f[int(np.argmax(m))])


def centroid_hz(x, hz):
    """Altura de un sonido de muchos granos: centro de la energía alrededor de `hz`."""
    n = 1 << 18
    m = np.abs(np.fft.rfft(x * np.hanning(len(x)), n)) ** 2
    f = np.fft.rfftfreq(n, 1 / SR)
    assert hz * 0.85 < f[int(np.argmax(m))] < hz * 1.15
    k = (f > hz * 0.85) & (f < hz * 1.15)
    return float((m[k] * f[k]).sum() / m[k].sum())


def level(x, hz):
    t = np.arange(len(x)) / SR
    w = np.hanning(len(x))
    return db(2 * abs(np.sum(x * w * np.exp(-2j * np.pi * hz * t))) / np.sum(w))


def fx(eng, tid, key, **params):
    e = eng.add_effect(tid, key)["id"]
    for k, v in params.items():
        assert eng.set_effect_param(e, k, float(v)), k
    return e


# --- efectos ------------------------------------------------------------------------------------

def test_routing_elige_canal_y_suma_otra_pista(host, tmp_path):
    eng = host.engine
    st = np.stack([tone(300), tone(1000)], 1)
    tid = eng.add_audio_track(wav(tmp_path, st, "st.wav"), "st")["id"]
    ref = render(eng, tmp_path)
    e = fx(eng, tid, "routing")
    assert np.allclose(render(eng, tmp_path), ref, atol=1e-4)                 # neutro: no cambia nada
    for k, v in {"left": 1, "right": 0}.items():                             # lados cambiados
        eng.set_effect_param(e, k, v)
    y = render(eng, tmp_path)
    seg = slice(SR // 2, SR * 3 // 2)
    assert level(y[seg, 0], 1000) == pytest.approx(level(ref[seg, 1], 1000), abs=0.1)
    assert level(y[seg, 0], 300) < -80 and level(y[seg, 1], 1000) < -80
    for k, v in {"left": 5, "right": 5, "keyAdd": 1}.items():                 # silencio + otra pista
        eng.set_effect_param(e, k, v)
    other = eng.add_audio_track(wav(tmp_path, tone(2000), "o.wav"), "otra")["id"]
    assert not eng.set_sidechain(e, other)
    eng.set_track_gain_db(other, -100.0)                                       # la otra no se oye por su canal
    y = render(eng, tmp_path)
    assert level(y[seg, 0], 300) < -80 and level(y[seg, 1], 1000) < -80


def test_convolution_con_espacios_y_archivo(host, tmp_path):
    eng = host.engine
    click = np.zeros(2 * SR)
    click[SR // 2] = 0.5
    tid = eng.add_audio_track(wav(tmp_path, click, "c.wav"), "c")["id"]
    e = fx(eng, tid, "convolution", mix=0)
    y = render(eng, tmp_path)
    assert int(np.argmax(np.abs(y[:, 0]))) == pytest.approx(SR // 2, abs=2)   # la latencia se compensa
    eng.set_effect_param(e, "mix", 100)
    tails = {}
    for s in (1, 2, 4):
        eng.set_effect_param(e, "space", s)
        y = render(eng, tmp_path)
        tails[s] = db(rms(y[SR: int(1.4 * SR)]))
    assert tails[1] < tails[2] < tails[4]                                     # sala < escenario < catedral
    # Archivo propio: un eco a 250 ms; sin archivo pasa la señal tal cual
    eng.set_effect_param(e, "space", 0)
    y = render(eng, tmp_path)
    assert int(np.argmax(np.abs(y[:, 0]))) == pytest.approx(SR // 2, abs=2)
    ir = np.zeros(SR // 2)
    ir[SR // 4] = 1.0
    eng.set_effect_param(e, "lowcut", 20)
    eng.set_effect_param(e, "highcut", 20000)
    eng.set_effect_file(e, wav(tmp_path, ir, "ir.wav"))
    info = eng.effect_info(e)
    assert info["wants_file"] and info["file"].endswith("ir.wav")
    y = render(eng, tmp_path)
    assert int(np.argmax(np.abs(y[:, 0]))) == pytest.approx(SR // 2 + SR // 4, abs=8)
    with pytest.raises(Exception):
        eng.set_effect_file(e, str(tmp_path / "no_existe.wav"))
    with pytest.raises(Exception):
        eng.set_effect_file(fx(eng, tid, "gain"), str(tmp_path / "ir.wav"))


def test_creative_convolver_modos_distintos(host, tmp_path):
    eng = host.engine
    click = np.zeros(4 * SR)
    click[SR // 2] = 0.5
    tid = eng.add_audio_track(wav(tmp_path, click, "c.wav"), "c")["id"]
    e = fx(eng, tid, "creativeconv", mix=100)
    out = {}
    for m in (0, 1, 2):
        eng.set_effect_param(e, "mode", m)
        y = render(eng, tmp_path)
        assert rms(y) > 1e-4, m
        out[m] = y
    a, b = slice(SR // 2, SR), slice(int(2.2 * SR), int(2.9 * SR))
    assert rms(out[0][a]) > 3 * rms(out[0][b])                                # normal: cae
    assert rms(out[1][b]) > 1.5 * rms(out[1][a])                              # al revés: crece
    for s in (1, 2, 3, 4):
        eng.set_effect_param(e, "mode", 0)
        eng.set_effect_param(e, "source", s)
        out[s] = render(eng, tmp_path)
    assert all(not np.allclose(out[i], out[j], atol=1e-3) for i in (1, 2, 3) for j in (4,))


def test_match_eq_aprende_y_acerca(host, tmp_path):
    from scipy.signal import butter, lfilter
    eng = host.engine
    dark = lfilter(*butter(1, 1500 / (SR / 2)), noise(-14, 6))                # tu mezcla: oscura
    bright = noise(-24, 6, 2)                                                 # referencia: blanca
    tid = eng.add_audio_track(wav(tmp_path, dark, "d.wav"), "d")["id"]
    base = render(eng, tmp_path)
    e = fx(eng, tid, "matcheq", learn=1, amount=100, limit=18, smooth=0.3)
    eng.set_effect_file(e, wav(tmp_path, bright, "b.wav"))
    y = render(eng, tmp_path)
    n = min(len(y), len(base))
    assert np.allclose(y[SR: n - SR], base[SR: n - SR], atol=2e-3)            # escuchando no corrige
    m = eng.effect_meters(e)
    assert m[2] > 3.0 and len(m) == 2 + 2 + 48                                # segundos escuchados y curva
    eng.set_effect_param(e, "learn", 0)
    y = render(eng, tmp_path)

    def tilt(x):
        s = np.abs(np.fft.rfft(x[SR: 5 * SR, 0])) ** 2
        f = np.fft.rfftfreq(4 * SR, 1 / SR)
        return 10 * np.log10(s[(f > 5000) & (f < 7000)].mean() / s[(f > 400) & (f < 700)].mean())
    assert tilt(base) < -9
    assert abs(tilt(y)) < 1.5                                                 # ya es tan plana como la referencia
    # Lo aprendido se guarda con el proyecto y vuelve aunque falte el archivo
    cat = afo_audio.effect_catalog()
    chain = project.chain_of(eng, cat, tid)
    it = next(c for c in chain if c["key"] == "matcheq")
    assert it["file"].endswith("b.wav") and len(it["learned"]) == 194
    it["file"] = str(tmp_path / "borrado.wav")
    warn = project.restore_chain(eng, cat, tid, json.loads(json.dumps(chain)))
    assert len(warn) == 1 and "borrado.wav" in warn[0]
    assert np.allclose(render(eng, tmp_path)[SR: n - SR], y[SR: n - SR], atol=0.02)


def test_reference_no_se_exporta(host, tmp_path):
    eng = host.engine
    tid = eng.add_audio_track(wav(tmp_path, tone(440), "a.wav"), "a")["id"]
    ref = render(eng, tmp_path)
    e = fx(eng, tid, "reference", listen=1)
    eng.set_effect_file(e, wav(tmp_path, tone(1500, -6, 3), "r.wav"))
    assert np.allclose(render(eng, tmp_path), ref, atol=1e-4)


# --- instrumentos -----------------------------------------------------------------------------------

def play(eng, tmp, cfg, notes, smp=None, tid=None):
    """Render de una pista de instrumento con su cfg de la interfaz."""
    own = tid is None
    if own:
        tid = eng.add_synth_track("i", 0)["id"]
    if smp:
        eng.set_instrument_sample(tid, smp)
    eng.set_synth_settings(tid, **synth_settings({"type": "inst", "cfg": {"rev": 0, "vel": 90, "bri": 100, **cfg}}))
    eng.set_synth_midi(tid, notes, 0.0)
    y = render(eng, tmp)
    if own:
        eng.remove_track(tid)
    return y


SOUNDS = [("fm", {"v": 12, "fmAlg": a}) for a in range(4)] + [("keys", {"v": 14, "kyType": k}) for k in range(4)] \
    + [("phys", {"v": 15, "pmType": k}) for k in range(4)]


@pytest.mark.parametrize("name,cfg", SOUNDS, ids=[f"{n}-{i % 4}" for i, (n, _) in enumerate(SOUNDS)])
def test_instrumentos_afinados_y_sin_picos(name, cfg, host, tmp_path):
    eng = host.engine
    for note in (45, 57, 69):
        y = play(eng, tmp_path, cfg, [(0.0, 3.0, note, 100)])[:, 0]
        seg = y[int(0.1 * SR): int(1.05 * SR)]
        hz = 440 * 2 ** ((note - 69) / 12)
        assert 0.005 < rms(seg) and np.abs(y).max() < 1.0, (note, rms(seg), np.abs(y).max())
        # La altura: algún parcial fuerte está donde toca (fundamental, o su octava de abajo/arriba)
        near = max(level(seg, hz * 2 ** (c / 1200)) for c in range(-12, 13, 3))
        assert near > db(rms(seg)) - 22, (note, near, db(rms(seg)))
        # y no está corrida: el pico más cercano a la fundamental cae a menos de 15 cents
        pk = peak_hz(seg, hz * 0.97, hz * 1.03)
        assert abs(1200 * np.log2(pk / hz)) < 15, (note, pk, hz)
        tail = y[int(3.0 * SR):] if len(y) > 3.2 * SR else y[-10:]
        assert np.abs(tail).max() < 0.2


def test_parametros_cambian_el_sonido(host, tmp_path):
    eng = host.engine

    def centroid(cfg):
        y = play(eng, tmp_path, cfg, [(0.0, 2.0, 57, 100)])[: SR, 0]
        m = np.abs(np.fft.rfft(y * np.hanning(len(y))))
        return float((m * np.fft.rfftfreq(len(y), 1 / SR)).sum() / m.sum())
    assert centroid({"v": 12, "fmIndex": 80}) > 1.5 * centroid({"v": 12, "fmIndex": 5})
    assert centroid({"v": 14, "kyTone": 95}) > 1.1 * centroid({"v": 14, "kyTone": 5})
    assert centroid({"v": 15, "pmBright": 95}) > 1.2 * centroid({"v": 15, "pmBright": 5})

    def late(cfg):
        return rms(play(eng, tmp_path, cfg, [(0.0, 4.0, 57, 100)])[int(1.2 * SR): int(1.8 * SR)])
    assert late({"v": 15, "pmDecay": 90}) > 3 * late({"v": 15, "pmDecay": 5})


def test_granular_congela_y_afina(host, tmp_path):
    eng = host.engine
    f = wav(tmp_path, np.concatenate([tone(261.63, -9, 1.0), tone(523.25, -9, 1.0)]), "g.wav")
    cfg = {"v": 13, "grPos": 25, "grSpray": 0, "grRoot": 60, "grMove": 0, "grSize": 60}
    y = play(eng, tmp_path, cfg, [(0.0, 4.0, 60, 100)], f)[:, 0]
    assert centroid_hz(y[SR // 2: SR * 3 // 2], 261.63) == pytest.approx(261.63, rel=0.01)
    y = play(eng, tmp_path, cfg, [(0.0, 4.0, 67, 100)], f)[:, 0]
    assert centroid_hz(y[SR // 2: SR * 3 // 2], 392.0) == pytest.approx(392.0, rel=0.012)
    y = play(eng, tmp_path, {**cfg, "grPos": 75}, [(0.0, 4.0, 60, 100)], f)[:, 0]     # otro punto del sonido
    assert centroid_hz(y[SR // 2: SR * 3 // 2], 523.25) == pytest.approx(523.25, rel=0.01)
    y = play(eng, tmp_path, cfg, [(0.0, 4.0, 60, 100)])                                # sin sonido: silencio
    assert np.abs(y).max() < 1e-4


# --- notas en tiempo real ----------------------------------------------------------------------------

def chroma(x, notes):
    return {n: level(x, 440 * 2 ** ((n - 69) / 12)) for n in notes}


def test_escala_y_acorde(host, tmp_path):
    eng = host.engine
    cfg = {"v": 12, "fmIndex": 0}                                             # FM sin modular: seno
    y = play(eng, tmp_path, {**cfg, "nScale": 2, "nRoot": 0}, [(0.0, 2.0, 64, 100)])[:, 0]   # mi en do menor → mi♭
    c = chroma(y[SR // 8: SR * 3 // 4], (63, 64))
    assert c[63] > c[64] + 20
    y = play(eng, tmp_path, {**cfg, "nChord": 3}, [(0.0, 2.0, 60, 100)])[:, 0]               # menor: do mi♭ sol
    c = chroma(y[SR // 8: SR * 3 // 4], (60, 63, 64, 67))
    assert min(c[60], c[63], c[67]) > c[64] + 20
    y = play(eng, tmp_path, {**cfg, "nChord": 1, "nScale": 1, "nRoot": 0}, [(0.0, 2.0, 62, 100)])[:, 0]   # re en do mayor: re fa la
    c = chroma(y[SR // 8: SR * 3 // 4], (62, 65, 66, 69))
    assert min(c[62], c[65], c[69]) > c[66] + 20
    y = play(eng, tmp_path, {**cfg, "nChord": 2, "nInv": 1}, [(0.0, 2.0, 60, 100)])[:, 0]    # 1.ª inversión: mi sol do'
    c = chroma(y[SR // 8: SR * 3 // 4], (60, 64, 67, 72))
    assert min(c[64], c[67], c[72]) > c[60] + 15
    # Al soltar la tecla se apagan todas las notas del acorde
    y = play(eng, tmp_path, {**cfg, "nChord": 4, "fmRel": 5}, [(0.0, 1.0, 60, 100), (4.0, 0.5, 60, 100)])[:, 0]
    assert np.abs(y[int(1.0 * SR): int(1.9 * SR)]).max() < 1e-3


def onset(y, a, b):
    s = np.abs(y[int(a * SR): int(b * SR)])
    return a + int(np.argmax(s > 0.005)) / SR


def test_rasgueo_y_humanizar_repetibles(host, tmp_path):
    eng = host.engine
    cfg = {"v": 12, "fmIndex": 0, "fmAtk": 0, "fmRel": 0}
    notes = [(2.0 * k, 0.5, 69, 100) for k in range(6)]
    plain = play(eng, tmp_path, cfg, notes)[:, 0]
    at0 = [onset(plain, k - 0.05, k + 0.3) for k in range(1, 6)]
    hum = {**cfg, "nTime": 100, "nVel": 100, "nSeed": 3}
    a = play(eng, tmp_path, hum, notes)[:, 0]
    b = play(eng, tmp_path, hum, notes)[:, 0]
    assert np.array_equal(a, b)                                               # la misma nota se mueve siempre igual
    d = np.array([onset(a, k - 0.05, k + 0.3) for k in range(1, 6)]) - np.array(at0)
    assert d.min() > -0.002 and d.max() < 0.043 and d.max() - d.min() > 0.005
    lv = [rms(a[int((k + 0.06) * SR): int((k + 0.2) * SR)]) for k in range(1, 6)]
    assert max(lv) / min(lv) > 1.08
    y = play(eng, tmp_path, {**cfg, "nChord": 2, "nStrum": 100}, [(2.0, 2.0, 60, 100)])[:, 0]
    seg = y[int(1.005 * SR): int(1.055 * SR)]                                 # aún solo la primera nota
    assert level(seg, 261.63) > level(seg, 392.0) + 8
    seg = y[int(1.3 * SR): int(1.9 * SR)]
    assert abs(level(seg, 261.63) - level(seg, 392.0)) < 3


@pytest.mark.parametrize("kind", midi_edit.PATTERNS)
def test_generador_de_patrones(kind):
    for scale in range(1, 11):
        for seed in (1, 2, 9):
            p = midi_edit.make_pattern(kind, root=9, scale=scale, beats=16, density=60, seed=seed)
            assert p == midi_edit.make_pattern(kind, root=9, scale=scale, beats=16, density=60, seed=seed)
            ok = {(9 + s) % 12 for s in midi_edit.SCALES[scale - 1]}
            assert all(n[2] % 12 in ok for n in p), (scale, seed)             # siempre en la escala
            assert all(0 <= n[0] < 16 and n[0] + n[1] <= 16 + 1e-6 and 1 <= n[3] <= 127 for n in p)
            assert p[0][0] < 4
            assert {int(n[0] // 4) for n in p} == {0, 1, 2, 3}                # suena en los cuatro compases
    few = midi_edit.make_pattern(kind, density=20, seed=4)
    many = midi_edit.make_pattern(kind, density=85, seed=4)
    assert len(many) > len(few)
    assert any(midi_edit.make_pattern(kind, seed=s) != midi_edit.make_pattern(kind, seed=1) for s in range(2, 8))
    track = {"type": "inst", "cfg": {"v": 12}, "clips": [], "roll": {}, "midi": [[0.0, 1.0, 40, 90], [40.0, 1.0, 41, 90]]}
    out, added = midi_edit.ai_fill(track, midi_edit.make_pattern(kind, beats=8, seed=2), 16, 24)
    assert added > 0 and [0.0, 1.0, 40, 90] in out and [40.0, 1.0, 41, 90] in out


# --- canciones completas -------------------------------------------------------------------------------

@pytest.mark.parametrize("name,bpm,root,scale,tracks", [
    ("synthwave", 104, 9, 2, [("bass", {"v": 12, "fmIndex": 55, "fmRatio": 1}, 70), ("chords", {"v": 14, "kyType": 1, "kyTrem": 40, "nTime": 20}, 40),
                              ("arp", {"v": 12, "fmAlg": 2, "fmIndex": 30}, 80), ("melody", {"v": 15, "pmType": 3}, 45)]),
    ("folk", 92, 7, 1, [("bass", {"v": 15, "pmType": 0, "pmBright": 25}, 30), ("chords", {"v": 15, "pmType": 0, "nStrum": 40, "nTime": 30, "nVel": 30}, 50),
                        ("melody", {"v": 15, "pmType": 1}, 60), ("euclid", {"v": 14, "kyType": 2, "kyTone": 20}, 40)])])
def test_cancion_completa(name, bpm, root, scale, tracks, host, tmp_path):
    eng = host.engine
    eng.set_tempo(float(bpm))
    beats = 32.0
    for i, (kind, cfg, dens) in enumerate(tracks):
        tid = eng.add_synth_track(f"{name} {kind}", 0)["id"]
        eng.set_synth_settings(tid, **synth_settings({"type": "inst", "cfg": {"rev": 10, "vel": 80, **cfg, "nScale": scale, "nRoot": root}}))
        eng.set_synth_midi(tid, [tuple(n) for n in midi_edit.make_pattern(kind, root, scale, beats, dens, 5 + i)], 0.0)
        if kind == "chords":
            fx(eng, tid, "convolution", space=3, mix=20)
        if kind == "melody":
            fx(eng, tid, "creativeconv", source=2, mix=20, duck=50)
    drums = eng.add_synth_track("batería", 1)["id"]
    eng.set_synth_settings(drums, mode=1, vol=75, tun=50)
    eng.set_synth_notes(drums, [(b, 36) for b in range(0, 32, 2)] + [(b + 1.0, 37) for b in range(0, 32, 2)] + [(b / 2, 38) for b in range(64)], beats)
    fx(eng, 0, "matcheq", goal=1, amount=30)
    y = render(eng, tmp_path, f"{name}.wav")
    sec = beats * 60 / bpm
    assert len(y) / SR >= sec - 0.1
    assert np.abs(y).max() <= 1.0
    assert min(rms(y[int(k * sec / 8 * SR): int((k + 1) * sec / 8 * SR)]) for k in range(8)) > 0.01   # nunca se queda en silencio
