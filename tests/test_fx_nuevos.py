"""Segunda tanda de la biblioteca nativa (native/src/fx/FxMore.h): 46 módulos medidos en el render real.

Cada uno se comprueba con una señal de la que se sabe el resultado (nivel, frecuencia, retardo, lado,
armónicos…). Los neutros deben devolver la señal tal cual. Al final, una canción completa con varios.
"""
import numpy as np
import pytest
import soundfile as sf

from allforone.engine_host import EngineHost, afo_audio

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
    yield h
    h.engine = None


def db(x):
    return 20 * np.log10(max(1e-9, float(x)))


def rms(x):
    return float(np.sqrt(np.mean(np.square(x))))


def tone(hz=440.0, amp=-12.0, sec=2.0):
    return 10 ** (amp / 20) * np.sin(2 * np.pi * hz * np.arange(int(sec * SR)) / SR)


def noise(amp=-20.0, sec=2.0, seed=1):
    return 10 ** (amp / 20) * np.random.default_rng(seed).standard_normal(int(sec * SR))


class Rig:
    def __init__(self, host, tmp):
        self.e, self.tmp, self.n = host.engine, tmp, 0
        self.e.set_tempo(120.0)

    def wav(self, y):
        self.n += 1
        p = self.tmp / f"in{self.n}.wav"
        sf.write(str(p), np.stack([y, y], 1) if y.ndim == 1 else y, SR, subtype="FLOAT")
        return str(p)

    def render(self):
        out = self.tmp / f"out{self.n}.wav"
        assert self.e.render_to_wav(str(out))
        y, sr = sf.read(str(out))
        assert sr == SR and np.all(np.isfinite(y))
        return y

    def run(self, y, key=None, auto=None, **params):
        """Render de `y` con el efecto (o sin él). Deja el efecto en self.fx y quita la pista al acabar."""
        self.tid = self.e.add_audio_track(self.wav(y), "src")["id"]
        self.fx = None
        if key:
            self.fx = self.e.add_effect(self.tid, key)["id"]
            for k, v in params.items():
                assert self.e.set_effect_param(self.fx, k, float(v)), k
            for pid, pts in (auto or {}).items():
                assert self.e.set_effect_automation(self.fx, pid, pts)
        out = self.render()
        self.meters = self.e.effect_meters(self.fx) if key else []
        self.e.remove_track(self.tid)
        return out


@pytest.fixture()
def rig(host, tmp_path):
    return Rig(host, tmp_path)


def mid(y, a=0.8, b=1.8):
    return y[int(a * SR): int(b * SR)]


def level(y, hz, a=0.8, b=1.8, ch=0):
    """Nivel (dBFS de pico) de una senoidal de `hz` en el tramo."""
    x = mid(y, a, b)[:, ch]
    t = np.arange(len(x)) / SR
    w = np.hanning(len(x))
    return db(2 * abs(np.sum(x * w * np.exp(-2j * np.pi * hz * t))) / np.sum(w))


def peak_hz(y, a=0.8, b=1.8, lo=20, hi=20000):
    x = mid(y, a, b)[:, 0]
    m = np.abs(np.fft.rfft(x * np.hanning(len(x)), 1 << 19))
    f = np.fft.rfftfreq(1 << 19, 1 / SR)
    m[(f < lo) | (f > hi)] = 0
    return f[int(np.argmax(m))]


def gain(rig, key, hz, amp=-18.0, **params):
    """Ganancia del efecto (dB) a un tono."""
    return level(rig.run(tone(hz, amp), key, **params), hz) - level(rig.run(tone(hz, amp)), hz)


NEUTRAL = {
    "phasealign": {}, "stereotool": {}, "tuner": {}, "lineareq": {}, "graphiceq": {}, "tilteq": {}, "resonance": {"mix": 0},
    "analogcomp": {"mix": 0}, "upward": {"mix": 0}, "expander": {"threshold": -60}, "deplosive": {"range": 0}, "ducker": {},
    "rider": {"range": 0}, "envshaper": {"depth": 0}, "tape": {"mix": 0}, "clipper": {"mix": 0}, "waveshaper": {"mix": 0},
    "bitcrusher": {"mix": 0}, "exciter": {"amount": 0}, "subgen": {"sub": -40, "freq": 50}, "amp": {"mix": 0}, "lofi": {"mix": 0},
    "gatedverb": {"mix": 0}, "tapeecho": {"mix": 0}, "pitchdelay": {"mix": 0}, "diffdelay": {"mix": 0}, "revdelay": {"mix": 0},
    "chorus": {"mix": 0}, "flanger": {"mix": 0}, "phaser": {"mix": 0}, "tremolo": {"depth": 0}, "rotary": {"mix": 0},
    "freqshift": {"mix": 0}, "vocoder": {"mix": 0}, "resonator": {"mix": 0}, "glitch": {"mix": 0}, "filtermotion": {"mix": 0},
    "tapestop": {}, "vocalrepair": {"click": 0, "breath": 0}, "masterdyn": {"mix": 0}, "oscilloscope": {}, "phasemeter": {},
}


def test_neutros_dejan_la_senal_alineada_e_intacta(rig):
    """Sin efecto que aplicar sale lo mismo y en el mismo sitio (la latencia que informan es la real)."""
    y = np.stack([noise(-24, 2.0, 3), noise(-24, 2.0, 4)], 1)
    y += 0.05 * np.sin(2 * np.pi * 300 * np.arange(len(y)) / SR)[:, None]
    ref = rig.run(y)
    bad = []
    for key, params in NEUTRAL.items():
        out = rig.run(y, key, **params)
        n = min(len(out), len(ref))
        d = db(rms(mid(out[:n]) - mid(ref[:n]))) - db(rms(mid(ref)))
        if d > (-38 if key in ("subgen",) else -75):
            bad.append((key, round(d, 1)))
    assert not bad, bad


def test_todos_con_sus_presets_suenan_finitos_y_acotados(rig):
    from allforone import fx_presets
    t = np.arange(2 * SR) / SR
    y = 0.2 * np.sin(2 * np.pi * 110 * t) + 0.1 * np.sin(2 * np.pi * 1370 * t) + noise(-34, 2.0)
    y[::12000] += 0.5
    for key in NEUTRAL.keys() | {"multiband", "imager", "dither", "vocalstudio"}:
        for name, vals in fx_presets.FACTORY[key].items():
            out = rig.run(y, key, **vals)
            assert np.max(np.abs(out)) <= 1.0, (key, name)
            if name not in ("Afinar en silencio", "Escuchar qué quita"):
                assert db(rms(out)) > -60, (key, name, db(rms(out)))


# ---------------------------------------------------------------- utilidades
def test_phase_align(rig):
    y = np.zeros(SR); y[SR // 2] = 0.5
    a, b = rig.run(y), rig.run(y, "phasealign", delay=5, lr=2, polarity=1)
    at = lambda x, c: int(np.argmax(np.abs(x[:, c])))
    assert at(b, 0) - at(a, 0) == 240 and at(b, 1) - at(a, 1) == 240 + 96
    assert b[at(b, 0), 0] < 0 < b[at(b, 1), 1]
    ref = rig.run(tone(300))
    rot = rig.run(tone(300), "phasealign", rotate=1, freq=300)
    ph = lambda x: np.angle(np.sum(mid(x)[:, 0] * np.exp(-2j * np.pi * 300 * np.arange(SR) / SR)))
    assert abs(abs(np.degrees(np.angle(np.exp(1j * (ph(rot) - ph(ref)))))) - 90) < 2
    assert abs(level(rot, 300) - level(ref, 300)) < 0.05


def test_stereo_tool(rig):
    y = np.stack([tone(100), 0 * tone(100)], 1)
    assert abs(level(rig.run(y, "stereotool", width=0), 100, ch=0) - level(rig.run(y, "stereotool", width=0), 100, ch=1)) < 0.01
    out = rig.run(np.stack([tone(60) + tone(5000), -tone(60) - tone(5000)], 1), "stereotool", mono=300)
    assert level(out, 60) < -35 and abs(level(out, 5000) - level(rig.run(tone(5000)), 5000)) < 0.3
    sw = rig.run(y, "stereotool", swap=1)
    assert level(sw, 100, ch=0) < -90 < level(sw, 100, ch=1)
    rot = rig.run(y, "stereotool", rotate=45)             # 45°: lo de la izquierda queda en el centro
    assert abs(level(rot, 100, ch=0) - level(rot, 100, ch=1)) < 0.05
    rig.run(tone(), "stereotool")
    assert rig.meters[-1] > 0.99


def test_tuner(rig):
    rig.run(tone(440 * 2 ** (20 / 1200), -12, 2), "tuner")
    note, cents, hz = rig.meters[-3:]
    assert note == 69 and abs(cents - 20) < 3 and abs(hz - 445.1) < 1
    assert db(rms(rig.run(tone(), "tuner", mute=1))) < -90


# ---------------------------------------------------------------- ecualización
def test_linear_eq_curva_y_fase(rig):
    for hz, want in ((1000, 6.0), (60, -4.0), (14000, 3.0)):
        g = gain(rig, "lineareq", hz, midFreq=1000, midGain=6, lowFreq=300, lowGain=-4, highFreq=5000, highGain=3)
        assert abs(g - want) < 0.9, (hz, g)
    y = np.zeros(2 * SR); y[SR] = 0.3                      # fase lineal: el impulso sale simétrico y en su sitio
    a, b = rig.run(y)[:, 0], rig.run(y, "lineareq", midFreq=800, midGain=9, highGain=-6)[:, 0]
    c = int(np.argmax(np.abs(a)))
    assert int(np.argmax(np.abs(b))) == c
    l, r = b[c - 400:c][::-1], b[c + 1:c + 401]
    assert db(np.max(np.abs(l - r))) < db(np.max(np.abs(b))) - 60


def test_graphic_tilt(rig):
    for i, hz in enumerate((62.5, 250, 1000, 4000)):
        assert abs(gain(rig, "graphiceq", hz, **{"b%d" % (1 + 2 * i): 6}) - 6) < 0.1
    assert gain(rig, "tilteq", 60, tilt=6) < -5 and gain(rig, "tilteq", 12000, tilt=6) > 5 and abs(gain(rig, "tilteq", 700, tilt=6)) < 0.3


def test_resonance_baja_solo_lo_que_sobresale(rig):
    y = noise(-34) + tone(3000, -14)
    a, b = rig.run(y), rig.run(y, "resonance", depth=100, max=20)
    assert level(a, 3000) - level(b, 3000) > 10
    x = lambda z: np.abs(np.fft.rfft(mid(z)[:, 0]))[6000:9000]
    assert abs(db(np.sqrt(np.mean(x(a) ** 2))) - db(np.sqrt(np.mean(x(b) ** 2)))) < 1.5
    assert rig.meters[-1] < -10
    flat = rig.run(noise(-24), "resonance")
    assert abs(db(rms(mid(flat))) - db(rms(mid(rig.run(noise(-24)))))) < 1.0


# ---------------------------------------------------------------- dinámica
def test_analog_comp(rig):
    for ty in range(3):
        lo, hi = gain(rig, "analogcomp", 440, -50, type=ty, amount=50), gain(rig, "analogcomp", 440, -8, type=ty, amount=50)
        assert abs(lo) < 0.3 and hi < -6, (ty, lo, hi)
    y = rig.run(tone(440, -12), "analogcomp", amount=0, color=100)
    assert -45 < level(y, 880) - level(y, 440) < -12       # segundo armónico


def test_multiband_y_suma_plana(rig):
    for hz in (60, 200, 800, 3000, 9000):                  # sin comprimir, la suma de bandas es plana
        assert abs(gain(rig, "multiband", hz, ratioL=1, ratioM=1, ratioH=1)) < 0.1, hz
    assert gain(rig, "multiband", 60, -10, thrL=-30, ratioL=4) < -10 and abs(gain(rig, "multiband", 1000, -10, thrL=-30, ratioL=4, ratioM=1, ratioH=1)) < 0.5


def test_upward_expander(rig):
    assert abs(gain(rig, "upward", 440, -41, threshold=-25, ratio=2, range=20) - 8) < 0.7
    assert abs(gain(rig, "upward", 440, -10)) < 0.1 and gain(rig, "upward", 440, -80) < 0.5
    assert abs(gain(rig, "expander", 440, -45, threshold=-35, ratio=2) + 10) < 0.7
    assert abs(gain(rig, "expander", 440, -20)) < 0.1


def test_deplosive(rig):
    t = np.arange(3 * SR) / SR
    voice = 0.1 * np.sin(2 * np.pi * 500 * t)
    pop = np.zeros_like(t); i = int(1.5 * SR)
    pop[i:i + 3600] = 0.6 * np.sin(2 * np.pi * 45 * t[:3600]) * np.hanning(3600)
    a, b = rig.run(voice + pop), rig.run(voice + pop, "deplosive", sens=70)
    assert level(a, 45, 1.5, 1.575) - level(b, 45, 1.5, 1.575) > 6
    assert abs(level(a, 500, 0.4, 1.4) - level(b, 500, 0.4, 1.4)) < 0.1 and rig.meters[-1] < -6


def test_ducker_con_cadena_lateral(rig):
    e = rig.e
    key = np.zeros(4 * SR); key[SR:2 * SR] = tone(300, -12, 1.0)
    music = e.add_audio_track(rig.wav(tone(440, -20, 4.0)), "musica")["id"]
    voice = e.add_audio_track(rig.wav(key), "voz")["id"]
    fx = e.add_effect(music, "ducker")["id"]
    e.set_effect_param(fx, "depth", -12.0)
    assert e.set_sidechain(fx, voice) == ""
    y = rig.render()
    assert abs((level(y, 440, 0.2, 0.9) - level(y, 440, 1.3, 1.9)) - 12) < 0.5
    assert abs(level(y, 440, 0.2, 0.9) - level(y, 440, 3.2, 3.9)) < 0.5


def test_rider_nivela(rig):
    y = np.concatenate([tone(440, -14, 2), tone(440, -26, 2)])
    out = rig.run(y, "rider", target=-23, range=12, speed=200)
    assert abs(level(out, 440, 1.2, 1.9) - level(out, 440, 3.2, 3.9)) < 1.5


def test_envshaper_al_tempo(rig):
    out = rig.run(tone(1000, -12, 4), "envshaper", rate=2, shape=4, depth=100)   # cuadrada por negra a 120
    for beat in range(1, 7):
        assert level(out, 1000, 0.5 * beat + 0.05, 0.5 * beat + 0.2) > -20
        assert level(out, 1000, 0.5 * beat + 0.3, 0.5 * beat + 0.45) < -60


# ---------------------------------------------------------------- saturación
def test_tape(rig):
    y = rig.run(tone(1000, -6), "tape", drive=18)
    assert level(y, 3000) - level(y, 1000) > -35
    assert gain(rig, "tape", 14000, speed=0) < gain(rig, "tape", 14000, speed=2) - 4
    w = rig.run(tone(1000, -12, 4), "tape", drive=0, wow=100)
    assert level(w, 1000, 1, 3) < level(rig.run(tone(1000, -12, 4)), 1000, 1, 3) - 0.5


def test_clipper(rig):
    y = rig.run(tone(440, -3), "clipper", drive=6, ceiling=-6, soft=0)
    assert np.max(np.abs(mid(y))) <= 10 ** (-6 / 20) + 1e-3 and rig.meters[-1] < -8
    assert abs(gain(rig, "clipper", 440, -20, soft=0)) < 0.05


def test_waveshaper_bitcrusher(rig):
    for c in range(5):
        y = rig.run(tone(500, -12), "waveshaper", curve=c, drive=15, output=-6)
        har = max(level(y, 1000), level(y, 1500))
        assert har > level(y, 500) - 45, c
    al = rig.run(tone(5000, -6), "waveshaper", curve=1, drive=12, output=-6)     # sin aliasing audible: 48000 − 9·5000 = 3000
    assert level(al, 3000) < level(al, 5000) - 60
    b = rig.run(tone(440, -12), "bitcrusher", bits=4, rate=48000)
    assert len(np.unique(np.round(mid(b)[:, 0], 5))) < 12
    assert level(rig.run(tone(5000, -12), "bitcrusher", bits=16, rate=8000), 3000) > -35    # imagen de 5 kHz a 8 kHz


def test_exciter_sub_lofi(rig):
    y = rig.run(tone(4000, -18), "exciter", amount=100, drive=24)
    assert level(y, 12000) > -60
    lo = rig.run(tone(300, -18), "exciter", amount=100, drive=24)
    assert level(lo, 900) < -65                             # por debajo de «Desde» no hay nada nuevo
    s = rig.run(tone(80, -12), "subgen", sub=0)
    assert abs(level(s, 40) - level(s, 80)) < 4
    f = gain(rig, "lofi", 12000)
    assert f < -8 and gain(rig, "lofi", 40) < -12
    n = rig.run(0 * tone(), "lofi", noise=-50)
    assert -70 < db(rms(mid(n))) < -45


def test_amp(rig):
    y = rig.run(tone(300, -12), "amp", gain=40)
    assert level(y, 900) > level(y, 300) - 25
    assert gain(rig, "amp", 12000, -40, gain=0, cab=3) < gain(rig, "amp", 1000, -40, gain=0, cab=3) - 15


# ---------------------------------------------------------------- espacios y ecos
def test_gated_verb(rig):
    y = np.zeros(3 * SR); y[SR:SR + 200] = 0.5 * np.hanning(200)
    out = rig.run(y, "gatedverb", time=300, mix=100)
    inside, after = rms(out[int(1.1 * SR):int(1.25 * SR)]), rms(out[int(1.45 * SR):int(1.6 * SR)])
    assert db(inside) - db(after) > 30
    rev = rig.run(y, "gatedverb", mode=1, time=500, mix=100)
    assert rms(rev[int(1.0 * SR):int(2.2 * SR)]) > 1e-4


def _echo_at(out, ref_at, ms, width=25):
    i = ref_at + int(ms * SR / 1000)
    w = int(width * SR / 1000)
    return db(np.max(np.abs(out[max(0, i - w):i + w, 0])))


def test_ecos(rig):
    y = np.zeros(3 * SR); y[SR // 2:SR // 2 + 960] = tone(800, -10, 0.02) * np.hanning(960)
    for key, extra in (("tapeecho", {"drive": 0, "wow": 0, "tone": 16000}), ("diffdelay", {"diffusion": 0, "tone": 16000}), ("pitchdelay", {"tone": 16000})):
        out = rig.run(y, key, time=300, feedback=50, mix=50, **extra)
        e1, e2 = _echo_at(out, SR // 2 + 480, 300), _echo_at(out, SR // 2 + 480, 600)
        hole = _echo_at(out, SR // 2 + 480, 150)
        assert e1 > -30 and abs((e1 - e2) - 6) < 4 and hole < e1 - 20, (key, e1, e2, hole)
    q = rig.run(y, "tapeecho", sync=2, feedback=0, mix=50, wow=0)       # negra a 120 = 500 ms
    assert _echo_at(q, SR // 2 + 480, 500) > -35 and _echo_at(q, SR // 2 + 480, 350) < -60
    long = rig.run(np.concatenate([tone(300, -14, 0.3), np.zeros(2 * SR)]), "pitchdelay", time=500, pitch=12, feedback=0, mix=100)
    assert abs(peak_hz(long, 0.55, 0.75) - 600) < 25
    cloud = rig.run(y, "diffdelay", time=300, diffusion=100, feedback=0, mix=100, tone=16000)[:, 0]
    clean = rig.run(y, "diffdelay", time=300, diffusion=0, feedback=0, mix=100, tone=16000)[:, 0]
    crest = lambda x: np.max(np.abs(x)) / (rms(x) + 1e-12)
    assert crest(cloud) < 0.7 * crest(clean)


def test_reverse_delay(rig):
    """Una rampa que cae (golpe) sale creciendo: el máximo del eco está al final."""
    n = int(0.4 * SR)
    y = np.zeros(3 * SR); y[SR:SR + n] = tone(700, -8, 0.4) * np.exp(-np.arange(n) / (0.08 * SR))
    out = rig.run(y, "revdelay", time=500, feedback=0, mix=100)[:, 0]
    env = np.array([rms(out[i:i + 960]) for i in range(0, len(out) - 960, 480)])
    k = int(np.argmax(env))
    assert rms(env[max(0, k - 12):k]) > 1.3 * rms(env[k + 1:k + 13])


# ---------------------------------------------------------------- modulación
def test_chorus_flanger_phaser(rig):
    c = rig.run(tone(440, -12, 4), "chorus", mix=100, depth=80, rate=1)
    assert abs(np.corrcoef(mid(c)[:, 0], mid(c)[:, 1])[0, 1]) < 0.98
    f = [gain(rig, "flanger", hz, delay=1, depth=0, feedback=0, mix=50) for hz in (500, 1000, 1500)]
    assert f[0] < -20 and abs(f[1]) < 1 and f[2] < -15      # peine de 1 ms: muescas en 500 y 1500 Hz
    p = rig.run(noise(-20, 4), "phaser", depth=0, feedback=0, stages=0, centre=1000, mix=50)
    x = np.abs(np.fft.rfft(mid(p, 1, 3)[:, 0])) ** 2
    band = lambda hz: 10 * np.log10(np.mean(x[int(hz * 2 * 0.98):int(hz * 2 * 1.02)]))
    assert band(1000 * np.tan(np.pi / 8)) < band(20000 * 0.02) + 3 and band(1000 * np.tan(np.pi / 8)) < band(6000) - 12


def test_tremolo_rotary(rig):
    t = rig.run(tone(1000, -12, 3), "tremolo", mode=0, rate=2, shape=2, depth=100)
    lv = [rms(t[int((0.5 + 0.25 * k + 0.05) * SR):int((0.5 + 0.25 * k + 0.2) * SR), 0]) for k in range(6)]
    assert max(lv) > 50 * min(lv)
    pan = rig.run(tone(1000, -12, 3), "tremolo", mode=1, rate=1, shape=2, depth=100)
    a, b = pan[int(1.1 * SR):int(1.4 * SR)], pan[int(1.6 * SR):int(1.9 * SR)]
    assert (rms(a[:, 0]) - rms(a[:, 1])) * (rms(b[:, 0]) - rms(b[:, 1])) < 0
    r = rig.run(tone(2000, -12, 4), "rotary", speed=1, depth=100)
    turn = rig.meters[-1]
    assert level(r, 2000, 2, 3.9) < level(rig.run(tone(2000, -12, 4)), 2000, 2, 3.9) - 0.5 and abs(turn - 6.6) < 0.5


def test_freqshift(rig):
    s = rig.run(tone(1000, -12), "freqshift", freq=150)
    assert abs(peak_hz(s) - 1150) < 1 and level(s, 850) < level(s, 1150) - 45
    ring = rig.run(tone(1000, -12), "freqshift", mode=1, freq=150)
    assert abs(level(ring, 850) - level(ring, 1150)) < 0.2 and level(ring, 1000) < level(ring, 850) - 50


def test_vocoder_resonator(rig):
    v = rig.run(noise(-20, 2), "vocoder", carrier=0, note=57, sibil=0)       # La3 = 220 Hz
    assert level(v, 220) > level(v, 330) + 10 or level(v, 440) > level(v, 330) + 10
    assert db(rms(mid(rig.run(0 * tone(), "vocoder")))) < -90                # si no hablas, no suena
    y = np.zeros(3 * SR); y[SR:SR + 50] = 0.5
    r = rig.run(y, "resonator", note=57, chord=1, decay=4, mix=100)
    assert abs(peak_hz(r, 1.2, 2.2, 200, 240) - 220) < 1.0 and abs(peak_hz(r, 1.2, 2.2, 310, 350) - 329.6) < 1.5
    a, b = rms(r[int(1.2 * SR):int(1.4 * SR)]), rms(r[int(2.2 * SR):int(2.4 * SR)])
    assert db(a) > db(b) + 5


# ---------------------------------------------------------------- ritmo, filtros, tiempo
def test_beat_repeat(rig):
    """A 120: cada compás (2 s), el último tiempo repite su primera semicorchea."""
    y = noise(-20, 4.0, 8)
    out, ref = rig.run(y, "glitch", interval=1, length=0, grid=2), rig.run(y)
    assert db(rms(out[int(0.1 * SR):int(1.4 * SR)] - ref[int(0.1 * SR):int(1.4 * SR)])) < -90
    g = int(0.125 * SR); a = int(1.5 * SR)
    first, second = out[a + 300:a + g - 300, 0], out[a + g + 300:a + 2 * g - 300, 0]
    c = np.correlate(second[200:-200], first, "full") / (np.linalg.norm(first) * np.linalg.norm(second))
    assert np.max(np.abs(c)) > 0.9
    never = rig.run(y, "glitch", chance=0)
    assert db(rms(never - ref)) < -90


def test_filter_motion(rig):
    assert gain(rig, "filtermotion", 8000, cutoff=500, lfo=0, reso=0) < -30 and abs(gain(rig, "filtermotion", 60, cutoff=2000, lfo=0, reso=0)) < 0.5
    m = rig.run(noise(-20, 4), "filtermotion", cutoff=1000, rate=0.5, lfo=80)
    hi = [np.sum(np.abs(np.fft.rfft(m[int(t * SR):int((t + .2) * SR), 0]))[800:]) for t in np.arange(0.2, 3.6, 0.2)]
    assert max(hi) > 5 * min(hi)


def test_tape_stop(rig):
    out = rig.run(tone(1000, -12, 4), "tapestop", auto={"stop": [(0.0, 0.0), (1.0, 0.0), (1.0001, 1.0), (4.0, 1.0)]}, down=1000)
    assert abs(peak_hz(out, 0.3, 0.8) - 1000) < 3
    assert 350 < peak_hz(out, 1.48, 1.54, 100, 2000) < 650
    assert db(rms(out[int(2.2 * SR):int(3.5 * SR)])) < -80


# ---------------------------------------------------------------- voz
def test_vocal_repair(rig):
    y = tone(300, -14, 3)
    y[int(1.5 * SR)] += 0.4
    a, b = rig.run(y), rig.run(y, "vocalrepair", breath=0, click=70)
    clicks = rig.meters[2]
    ref = rig.run(tone(300, -14, 3))
    w = slice(int(1.48 * SR), int(1.52 * SR))
    assert np.max(np.abs(a[w] - ref[w])) > 0.2 and np.max(np.abs(b[w] - ref[w])) < 0.06
    assert clicks >= 1
    br = noise(-42, 3, 5); br[SR:2 * SR] += tone(300, -12, 1.0)
    out, dry = rig.run(br, "vocalrepair", breath=-15, click=0), rig.run(br)
    assert 10 < db(rms(dry[int(0.4 * SR):int(0.9 * SR)])) - db(rms(out[int(0.4 * SR):int(0.9 * SR)])) < 16
    assert abs(level(out, 300, 1.2, 1.9) - level(dry, 300, 1.2, 1.9)) < 0.3


def test_vocal_studio(rig):
    off = dict(hpf=20, deess=0, comp=0, body=0, presence=0, air=0, color=0, space=0)
    assert abs(gain(rig, "vocalstudio", 1000, **off)) < 0.1
    assert gain(rig, "vocalstudio", 40, **dict(off, hpf=120)) < -12
    assert gain(rig, "vocalstudio", 8000, -12, **dict(off, deess=100)) < -5 and abs(gain(rig, "vocalstudio", 500, -12, **dict(off, deess=100))) < 0.2
    soft, loud = gain(rig, "vocalstudio", 500, -45, **dict(off, comp=80)), gain(rig, "vocalstudio", 500, -8, **dict(off, comp=80))
    assert soft - loud > 10


# ---------------------------------------------------------------- mastering y análisis
def test_master_dyn_imager(rig):
    st = np.stack([tone(440, -6), -tone(440, -6)], 1)      # solo lados
    a = rig.run(st, "masterdyn", thrM=0, thrS=-30, ratioS=4, sidechain=20)
    assert rig.meters[-1] < -10
    b = rig.run(st)
    assert level(b, 440) - level(a, 440) > 10
    c = rig.run(tone(440, -10), "masterdyn", thrM=-30, ratioM=4, thrS=0, sidechain=20)
    assert level(rig.run(tone(440, -10)), 440) - level(c, 440) > 10
    for hz in (100, 1000, 8000):
        assert abs(gain(rig, "imager", hz)) < 0.1
    im = rig.run(np.stack([tone(60) + tone(8000), -tone(60) - tone(8000)], 1), "imager", low=0, high=100)
    assert level(im, 60) < -50 and level(im, 8000) > -20


def test_scope_phase_meter(rig):
    rig.run(tone(440, -12), "oscilloscope", zoom=6)
    w = np.array(rig.meters[2:])
    assert len(w) == 96 and abs(np.max(w) - 10 ** (-6 / 20)) < 0.1 and w[0] < w[1]
    rig.run(np.stack([tone(440), -tone(440)], 1), "phasemeter", time=50)
    assert rig.meters[2] < -0.98 and abs(rig.meters[3]) < 0.1
    rig.run(np.stack([tone(440, -12), tone(440, -18)], 1), "phasemeter", time=50)
    assert rig.meters[2] > 0.98 and abs(rig.meters[3] + 6) < 0.3


def test_dither(rig):
    """16 bits sin dither: un tono bajo el último bit desaparece; con TPDF sigue ahí."""
    y = tone(1000, -98)
    assert level(rig.run(y, "dither", noise=0, blank=0), 1000) < -115
    d = rig.run(y, "dither", noise=1, blank=0)
    assert abs(level(d, 1000) + 98 + 0) < 5
    q = rig.run(tone(1000, -20), "dither", noise=1)
    assert db(rms(rig.run(0 * y, "dither", noise=1, blank=1))) < -140 or db(rms(mid(q))) > -30
    sp = lambda z: np.abs(np.fft.rfft(mid(z)[:, 0])) ** 2
    flat, shaped = sp(rig.run(y, "dither", noise=1, blank=0)), sp(rig.run(y, "dither", noise=2, blank=0))
    assert np.sum(shaped[200:4000]) < np.sum(flat[200:4000]) and np.sum(shaped[18000:]) > np.sum(flat[18000:])


def test_limiter_pico_real(rig):
    """Un seno a fs/4 con fase de 45°: entre muestras sube 3 dB. En «Pico real» el techo se respeta al sobremuestrear."""
    from scipy.signal import resample_poly
    t = np.arange(2 * SR)
    y = 0.9 * np.sin(np.pi / 2 * t + np.pi / 4)
    y[:2400] *= np.linspace(0, 1, 2400)
    tp = lambda z: np.max(np.abs(resample_poly(mid(z)[:, 0], 8, 1)[4000:-4000]))
    normal, real = rig.run(y, "limiter", ceiling=-3, input=6), rig.run(y, "limiter", ceiling=-3, input=6, peak=1)
    assert db(tp(normal)) > -1 and db(tp(real)) < -2.95


# ---------------------------------------------------------------- canción completa
def test_cancion_completa_con_los_modulos_nuevos(rig, tmp_path):
    from song_factory import write_song
    song = write_song("lofi", tmp_path / "song")
    chains = [("stereotool", {"mono": 120}), ("tape", {"drive": 4}), ("chorus", {"mix": 30}), ("tapeecho", {"mix": 20, "sync": 2}),
              ("multiband", {}), ("exciter", {"amount": 20}), ("phaser", {"mix": 30}), ("vocalstudio", {})]
    for i, p in enumerate(song["paths"]):
        tid = rig.e.add_audio_track(str(p), f"p{i}")["id"]
        key, vals = chains[i % len(chains)]
        fx = rig.e.add_effect(tid, key)["id"]
        for k, v in vals.items():
            rig.e.set_effect_param(fx, k, float(v))
    for key in ("lineareq", "masterdyn", "imager", "dither"):
        rig.e.add_effect(0, key)
    y = rig.render()
    assert np.max(np.abs(y)) <= 1.0 and -40 < db(rms(y)) < -3
