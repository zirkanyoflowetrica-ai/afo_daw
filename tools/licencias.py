"""Avisos legales de una distribución (ALFA-08): los textos de licencia de lo que va dentro, en `licencias/`.

  python tools/licencias.py CARPETA_DEL_PROGRAMA     # escribe licencias/ y comprueba que no falte ninguna
  python tools/licencias.py --comprobar              # solo mira si hay texto de todo

Los textos salen de los propios paquetes instalados y de las dependencias compiladas: no se descarga nada."""
from __future__ import annotations

import argparse
import importlib.metadata as meta
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = "https://github.com/zirkanyoflowetrica-ai/afo_daw"
# Paquetes de Python que van dentro del ejecutable (los de compilar y probar no se distribuyen)
PYTHON = ["certifi", "cffi", "charset-normalizer", "cloudpickle", "colorama", "decorator", "idna", "joblib", "lazy-loader", "librosa", "llvmlite", "msgpack",
          "Nuitka", "numba", "numpy", "packaging", "pedalboard", "platformdirs", "pooch", "praat-parselmouth", "pybind11",
          "Pygments", "pycparser", "pyloudnorm", "requests", "scikit-learn", "scipy", "soundfile", "soxr", "threadpoolctl",
          "typing_extensions", "urllib3", "narwhals"]
SITE = Path(meta.distribution("numpy").locate_file("")).resolve()
# (nombre en licencias/, archivos, qué es y bajo qué licencia)
NATIVE = [
    ("JUCE", [ROOT / ".deps/juce-src/LICENSE.md"], "JUCE 8, bajo AGPLv3"),
    ("Tracktion Engine", [ROOT / ".deps/tracktion-src/LICENSE.md"], "Tracktion Engine 3.2.0, bajo GPLv3"),
    ("ASIO SDK", [ROOT / ".deps/asiosdk-src/LICENSE.txt"], "Steinberg ASIO SDK 2.3.4, bajo GPLv3. ASIO es una marca de Steinberg"),
    ("Qt y PySide6", [SITE / "cmake/data/share/cmake-3.31/Licenses/LGPLv3.txt", SITE / "pedalboard-0.9.26.dist-info/licenses/LICENSE"],
     "Qt 6.12 y PySide6, bajo LGPLv3; van como DLL sueltas que se pueden cambiar"),
    ("libsndfile", [SITE / "_soundfile_data/COPYING"], "libsndfile, bajo LGPL-2.1"),
    ("Python", [Path(sys.base_prefix) / "LICENSE.txt"], "Python 3.12, bajo PSF"),
    ("acestep.cpp", [ROOT / ".cache/acestep.cpp/LICENSE"], "Motor de ACE-Step, bajo MIT"),
    ("llama.cpp", [ROOT / ".cache/llama.cpp/LICENSE"], "Motor de composición MIDI, bajo MIT"),
    ("demucs.cpp", [ROOT / ".cache/demucs.cpp/LICENSE"], "Separador de pistas, bajo MIT"),
    ("Space Grotesk", [ROOT / "app/allforone/qml/assets/fonts/OFL-SpaceGrotesk.txt"], "Tipografía, bajo SIL OFL 1.1"),
]
FFMPEG = ("FFmpeg (avcodec, avformat, avutil, swresample y swscale) viene con Qt Multimedia, bajo LGPL-2.1 o posterior: son DLL "
          "sueltas que se pueden cambiar por otras compatibles. Código: https://ffmpeg.org y https://code.qt.io")
# No se distribuyen: los baja el usuario desde el programa, con su permiso
MODELS = [("ACE-Step 1.5 (GGUF)", "MIT", "https://huggingface.co/Serveurperso/ACE-Step-1.5-GGUF"),
          ("Qwen3-Embedding (dentro de ACE-Step)", "Apache-2.0", "https://huggingface.co/Qwen/Qwen3-Embedding-0.6B"),
          ("MIDI-LLM · Built with Llama", "Llama 3.2 Community License", "https://huggingface.co/mradermacher/MIDI-LLM_Llama-3.2-1B-GGUF"),
          ("Demucs v4 (ggml)", "MIT", "https://huggingface.co/datasets/Retrobear/demucs.cpp")]


def texts(name: str) -> list[Path]:
    d = meta.distribution(name)
    return [Path(d.locate_file(f)) for f in d.files or [] if ".dist-info" in str(f)
            and any(k in Path(str(f)).name.upper() for k in ("LICEN", "COPYING", "NOTICE"))]


def collect() -> tuple[list[tuple[str, str, list[Path]]], list[str]]:
    out, missing = [], []
    for name, files, what in NATIVE:
        missing += [f"{name}: {f}" for f in files if not f.is_file()]
        out.append((name, what, [f for f in files if f.is_file()]))
    for name in PYTHON:
        try:
            fs, d = texts(name), meta.distribution(name)
        except meta.PackageNotFoundError:
            missing.append(f"{name}: no está instalado")
            continue
        if not fs:
            missing.append(f"{name}: sin texto de licencia")
        out.append((name, f"{d.metadata['Name']} {d.version}", fs))
    return out, missing


def write(dist: Path, version: str) -> list[str]:
    rows, missing = collect()
    folder = dist / "licencias"
    folder.mkdir(parents=True, exist_ok=True)
    md = ["# Licencias de lo que lleva AllForOne", "", f"AllForOne {version} es software libre bajo la **GNU AGPL v3** (`LICENSE`).",
          "", f"**Código fuente de esta versión:** {SOURCE}, etiqueta `v{version}`.", "",
          "| Componente | Qué es | Textos |", "|---|---|---|"]
    for name, what, files in rows:
        sub = folder / name
        sub.mkdir(exist_ok=True)
        done = []
        for f in files:
            to = sub / f.name
            n = 2
            while to.name in done:
                to = sub / f"{f.stem}-{n}{f.suffix}"
                n += 1
            shutil.copyfile(f, to)
            done.append(to.name)
        md.append(f"| {name} | {what} | " + ", ".join(f"`{name}/{x}`" for x in done) + " |")
    md += ["", FFMPEG, "", "## Modelos de IA", "", "No van en el programa: se descargan desde él, y cada uno conserva su licencia.", "",
           "| Modelo | Licencia | Dónde |", "|---|---|---|"] + [f"| {n} | {lic} | {u} |" for n, lic, u in MODELS]
    md += ["", "## Sonidos y canciones", "", "Los sonidos de fábrica los calcula el motor: no hay samples de terceros. La canción de ejemplo se hizo",
           "con AllForOne y sus modelos locales. No se distribuyen plugins VST de terceros ni drivers ASIO.", ""]
    (folder / "LEEME.md").write_text("\n".join(md), encoding="utf-8")
    return missing


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("carpeta", nargs="?")
    ap.add_argument("--comprobar", action="store_true")
    a = ap.parse_args()
    sys.path.insert(0, str(ROOT / "app"))
    from allforone import __version__
    miss = write(Path(a.carpeta), __version__) if a.carpeta and not a.comprobar else collect()[1]
    for m in miss:
        print("FALTA", m)
    print("licencias:", "faltan " + str(len(miss)) if miss else "completas")
    sys.exit(1 if miss else 0)
