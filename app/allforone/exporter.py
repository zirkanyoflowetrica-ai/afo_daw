"""ALFA-10: formatos de entrega. El motor escribe su WAV (24 bits) y aquí se pasa a lo que se pida, entero o un tramo:
WAV de 16, 24 o 32 bits, FLAC, MP3 (320 kb/s) y OGG. Al bajar a 16 bits se pone dither TPDF."""
from __future__ import annotations

from pathlib import Path

import numpy as np
import soundfile as sf

# filtro del cuadro de guardar → (extensión, formato, subtipo, frecuencia o 0 = la del proyecto)
FORMATS = {
    "WAV 24 bits (*.wav)": (".wav", "WAV", "PCM_24", 0),
    "WAV 32 bits flotante (*.wav)": (".wav", "WAV", "FLOAT", 0),
    "WAV 16 bits (*.wav)": (".wav", "WAV", "PCM_16", 0),
    "WAV 16 bits 44,1 kHz, CD (*.wav)": (".wav", "WAV", "PCM_16", 44100),
    "FLAC 24 bits (*.flac)": (".flac", "FLAC", "PCM_24", 0),
    "FLAC 16 bits (*.flac)": (".flac", "FLAC", "PCM_16", 0),
    "MP3 320 kb/s (*.mp3)": (".mp3", "MP3", "MPEG_LAYER_III", 0),
    "OGG Vorbis (*.ogg)": (".ogg", "OGG", "VORBIS", 0),
}
DEFAULT = "WAV 24 bits (*.wav)"
FADE = 0.004            # los bordes de un tramo: 4 ms, para que no suene un clic


def pick(path: str, chosen: str) -> tuple[str, tuple]:
    """La ruta con su extensión y el formato: manda el filtro elegido, salvo que se escriba otra extensión conocida."""
    f = FORMATS.get(chosen) or FORMATS[DEFAULT]
    ext = Path(path).suffix.lower()
    if ext != f[0]:
        by_ext = next((v for v in FORMATS.values() if v[0] == ext), None)
        if by_ext:
            f = by_ext
        else:
            path += f[0]
    return path, f


def convert(src: str | Path, dst: str | Path, fmt: tuple, span: tuple[float, float] | None = None) -> None:
    _, container, subtype, rate = fmt
    with sf.SoundFile(str(src)) as fh:
        sr, a, n = fh.samplerate, 0, len(fh)
        if span:
            a, b = max(0, round(span[0] * sr)), min(n, round(span[1] * sr))
            if b - a < sr // 20:
                raise ValueError("En ese tramo no hay nada que exportar")
            n = b - a
        fh.seek(a)
        x = fh.read(n, dtype="float64", always_2d=True)
    if span:
        k = min(len(x) // 2, int(FADE * sr))
        ramp = np.linspace(0.0, 1.0, k, endpoint=False)[:, None]
        if a > 0:
            x[:k] *= ramp
        x[len(x) - k:] *= ramp[::-1]
    if rate and rate != sr:
        import soxr
        x, sr = soxr.resample(x, sr, rate, quality="VHQ"), rate
    if subtype == "PCM_16":                             # dither TPDF de 1 LSB, siempre el mismo para el mismo audio
        rng = np.random.default_rng(16)
        q = 1.0 / 32768
        x = np.round((x + (rng.random(x.shape) - rng.random(x.shape)) * q) / q) * q
        x = np.clip(x, -1.0, 1.0 - q)
    elif subtype != "FLOAT":
        x = np.clip(x, -1.0, 1.0)
    kw = {"bitrate_mode": "CONSTANT", "compression_level": 0.0} if container == "MP3" else {}
    with sf.SoundFile(str(dst), "w", sr, x.shape[1], subtype=subtype, format=container, **kw) as out:
        for i in range(0, len(x), 65536):               # por trozos: el codificador de OGG no aguanta bloques enormes
            out.write(x[i:i + 65536])
