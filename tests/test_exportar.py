"""ALFA-10: formatos de entrega, entero y por tramos, sobre una canción sintética con todas sus pistas."""
import json
from pathlib import Path

import numpy as np
import pytest
import soundfile as sf

import song_factory as F
from allforone import exporter
from allforone.engine_host import EngineHost, afo_audio

motor = pytest.mark.skipif(afo_audio is None, reason="afo_audio no compilado")


@pytest.fixture(scope="module")
def mix(tmp_path_factory):
    d = tmp_path_factory.mktemp("cancion")
    song = F.write_song(sorted(F.GENRES)[0], d)
    xs = [sf.read(str(p), always_2d=True) for p in song["paths"]]
    n, sr = min(len(x) for x, _ in xs), xs[0][1]
    y = sum(np.repeat(x[:n], 2, axis=1)[:, :2] if x.shape[1] == 1 else x[:n, :2] for x, _ in xs)
    y *= 0.8 / np.max(np.abs(y))
    sf.write(str(d / "mezcla.wav"), y, sr, subtype="PCM_24")
    return d / "mezcla.wav", y, sr


def best(a, b, span=4096):
    """Desfase y diferencia (dB) entre lo escrito y lo que había que escribir."""
    n = min(len(a), len(b))
    f = np.fft.rfft(a[:n, 0], 2 * n) * np.conj(np.fft.rfft(b[:n, 0], 2 * n))
    c = np.fft.irfft(f)
    k = int(np.argmax(c))
    k = k - 2 * n if k > n else k
    a2, b2 = (a[k:n], b[:n - k]) if k >= 0 else (a[:n + k], b[-k:n])
    return k, 10 * np.log10(np.mean((a2 - b2) ** 2) / np.mean(b2 ** 2) + 1e-20)


@pytest.mark.parametrize("name", list(exporter.FORMATS))
def test_cada_formato_se_lee_y_suena_igual(mix, tmp_path, name):
    src, y, sr = mix
    path, fmt = exporter.pick(str(tmp_path / "salida"), name)
    assert path.endswith(fmt[0])
    exporter.convert(src, path, fmt)
    info = sf.info(path)
    assert info.channels == 2 and info.format.startswith(fmt[1]) and info.subtype == fmt[2] and info.samplerate == (fmt[3] or sr)
    z, r = sf.read(path, always_2d=True)
    assert abs(len(z) / r - len(y) / sr) < 0.1
    if fmt[3]:                                          # otra frecuencia: mismo nivel y duración
        assert abs(20 * np.log10(np.std(z) / np.std(y))) < 0.1
        return
    k, d = best(z, y)
    print(name, k, round(d, 1), round(Path(path).stat().st_size / Path(src).stat().st_size, 2))
    lossy = fmt[1] in ("MP3", "OGG")
    assert abs(k) <= (1200 if lossy else 0) and d < (-12 if lossy else -60)
    if fmt[1] == "MP3":
        assert Path(path).stat().st_size * 8 / info.duration > 250_000      # 320 kb/s de verdad


def test_el_dither_de_16_bits_no_distorsiona(tmp_path):
    """Un tono a −90 dBFS: sin dither se vuelve cuadrado (armónicos); con él queda ruido."""
    sr, n = 48000, 48000
    x = 10 ** (-90 / 20) * np.sin(2 * np.pi * 1000 * np.arange(n) / sr)
    sf.write(str(tmp_path / "t.wav"), np.column_stack([x, x]), sr, subtype="FLOAT")
    exporter.convert(tmp_path / "t.wav", tmp_path / "t16.wav", exporter.FORMATS["WAV 16 bits (*.wav)"])
    z = sf.read(str(tmp_path / "t16.wav"))[0][:, 0]
    s = np.abs(np.fft.rfft(z * np.hanning(n)))
    assert s[1000] > 8 * s[3000] and s[1000] > 8 * s[5000]


def test_un_tramo_sale_en_su_sitio_y_sin_clics(mix, tmp_path):
    src, y, sr = mix
    exporter.convert(src, tmp_path / "t.wav", exporter.FORMATS["WAV 32 bits flotante (*.wav)"], (3.0, 5.5))
    z = sf.read(str(tmp_path / "t.wav"), always_2d=True)[0]
    a, b = int(3.0 * sr), int(5.5 * sr)
    assert len(z) == b - a and np.allclose(z[400:-400], y[a + 400:b - 400], atol=1e-5)
    assert np.max(np.abs(z[0])) < 1e-3 and np.max(np.abs(z[-1])) < 0.02
    with pytest.raises(ValueError):
        exporter.convert(src, tmp_path / "n.wav", exporter.FORMATS[exporter.DEFAULT], (9999, 10001))


def test_la_extension_escrita_manda():
    assert exporter.pick("a.mp3", exporter.DEFAULT)[1][1] == "MP3"
    assert exporter.pick("a.flac", "FLAC 16 bits (*.flac)")[1][2] == "PCM_16"
    assert exporter.pick("mi.tema", "OGG Vorbis (*.ogg)")[0] == "mi.tema.ogg"


@motor
def test_exportar_desde_el_programa(tmp_path, monkeypatch):
    monkeypatch.setenv("AFO_DATA_DIR", str(tmp_path / "datos"))
    from PySide6.QtCore import QCoreApplication
    QCoreApplication.instance() or QCoreApplication([])
    from allforone.bridge import Bridge
    song = F.write_song("lofi", tmp_path / "stems")
    h = EngineHost.create()
    assert h.ok, h.error
    b = Bridge(h)
    try:
        for p in song["paths"]:
            h.add_audio(p)
        whole = json.loads(b.export_to(str(tmp_path / "a.wav")))
        assert whole["ok"], whole
        y, sr = sf.read(whole["path"], always_2d=True)
        assert sf.info(whole["path"]).subtype == "PCM_24"
        for name in ("FLAC 24 bits (*.flac)", "MP3 320 kb/s (*.mp3)"):
            r = json.loads(b.export_to(str(tmp_path / "b"), name, (2.0, 6.0)))
            assert r["ok"] and abs(sf.info(r["path"]).duration - 4.0) < 0.1 and r["measure"], r
        z = sf.read(str(tmp_path / "b.flac"), always_2d=True)[0]
        assert np.allclose(z[500:-500], y[2 * sr + 500:6 * sr - 500], atol=2e-6)
        assert not list(tmp_path.glob("*.afo-mezcla*"))
    finally:
        b._timer.stop()
        b._mixer_timer.stop()
        h.engine = None
