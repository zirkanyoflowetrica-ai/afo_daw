"""Rutas de recursos y datos de usuario. Nunca dependen de la ubicación del código fuente."""
from __future__ import annotations

import os
import sys
from pathlib import Path

APP_NAME = "AllForOne"


def package_dir() -> Path:
    """Carpeta del paquete allforone (funciona en desarrollo y en la distribución de Nuitka)."""
    return Path(__file__).resolve().parent


def is_frozen() -> bool:
    return bool(getattr(sys, "frozen", False) or "__compiled__" in globals())


def program() -> str:
    """El ejecutable que se vuelve a lanzar. En la distribución `sys.executable` es un python.exe que no existe."""
    if not is_frozen() or os.name != "nt":
        return sys.executable
    import ctypes

    buf = ctypes.create_unicode_buffer(32768)
    ctypes.windll.kernel32.GetModuleFileNameW(None, buf, len(buf))
    return buf.value


def app_root() -> Path:
    """Carpeta del programa: la del AllForOne.exe empaquetado, o la raíz del proyecto en desarrollo."""
    if is_frozen():
        return Path(sys.argv[0]).resolve().parent
    return package_dir().parents[1]


def user_data_dir() -> Path:
    """Todo lo que AllForOne escribe vive junto al programa (portátil, nada en %APPDATA%):
       EXE\\datos con el ejecutable, o data\\ en la carpeta del proyecto durante el desarrollo."""
    override = os.environ.get("AFO_DATA_DIR")
    base = Path(override) if override else app_root() / ("datos" if is_frozen() else "data")
    base.mkdir(parents=True, exist_ok=True)
    return base


def logs_dir() -> Path:
    p = user_data_dir() / "logs"
    p.mkdir(parents=True, exist_ok=True)
    return p


def library_dir() -> Path:
    """Biblioteca de proyectos (Artista → Lanzamiento → Canción): datos/biblioteca."""
    p = user_data_dir() / "biblioteca"
    p.mkdir(parents=True, exist_ok=True)
    return p


def media_dir() -> Path:
    p = user_data_dir() / "media"
    p.mkdir(parents=True, exist_ok=True)
    return p
