"""ALFA-16: informe de fallo y aviso de versión nueva. Nada sale del equipo por su cuenta: el informe es un ZIP que se
guarda donde se elija (sin rutas, sin nombres de archivos ni de persona) y la versión solo se mira al pedirlo."""
from __future__ import annotations

import getpass
import json
import os
import platform
import re
import socket
import urllib.error
import urllib.request
import zipfile
from datetime import datetime
from pathlib import Path

from . import __version__, paths

REPO = "zirkanyoflowetrica-ai/afo_daw"
API = f"https://api.github.com/repos/{REPO}/releases/latest"
PAGE = f"https://github.com/{REPO}/releases"
ISSUES = f"https://github.com/{REPO}/issues/new"
TAIL = 400_000                                  # lo último de cada registro
_CH = r"""[^\r\n"'<>|*?:;,)\]}]"""
_WIN = re.compile(r"(?:file:/{2,3})?(?:[A-Za-z]:[\\/]|\\\\)(?:" + _CH + r"*?\.\w{1,5}(?=$|[\s\"',;:)\]}])|" + _CH + "*)", re.M)
_QUOTED = re.compile(r"«[^»\r\n]*»")
_MEDIA = re.compile(r"""[^\s"'\\/]+(?:[ ][^\s"'\\/]+){0,6}\.(?:wav|mp3|flac|ogg|aif|aiff|m4a|afo|mid|midi)\b""", re.I)
_MAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")


def clean(text: str) -> str:
    """Quita rutas (deja la extensión y, si es código del programa, su nombre), correos, nombres y archivos de música."""
    def path(m):
        p = m.group(0).rstrip()
        tail = re.split(r"[\\/]", p)[-1]
        ext = re.search(r"\.(\w{1,5})$", tail)
        keep = ext and ext.group(1).lower() in ("py", "qml", "js", "dll", "pyd", "exe", "cpp", "h")
        return tail if keep else "<ruta" + (" " + ext.group(1) if ext else "") + ">"
    text = _WIN.sub(path, text)
    text = _MEDIA.sub("<archivo>", text)
    text = re.sub(r"[^\s\"]*\\[^\s\"]+", "<ruta>", text)     # lo que quede de una ruta con puntos y espacios
    text = _MAIL.sub("<correo>", text)
    text = _QUOTED.sub("«…»", text)
    for word in {getpass.getuser(), socket.gethostname(), Path.home().name}:
        if len(word) > 2:
            text = re.sub(re.escape(word), "<usuario>", text, flags=re.I)
    return text


def report(path: str, info: dict) -> str:
    """El ZIP del informe: versión, equipo y los registros limpios."""
    if not path.lower().endswith(".zip"):
        path += ".zip"
    head = {"programa": __version__, "fecha": datetime.now().strftime("%Y-%m-%d %H:%M"), "windows": platform.platform(),
            "procesador": platform.processor(), "hilos": os.cpu_count(), **info}
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("equipo.json", clean(json.dumps(head, ensure_ascii=False, indent=1)))
        for f in sorted(paths.logs_dir().glob("*.log*")):
            data = f.read_bytes()[-TAIL:]
            z.writestr(f"registros/{f.name}", clean(data.decode("utf-8", "replace")))
        z.writestr("LEEME.txt", "Informe de fallo de AllForOne. Lo has guardado tú: ábrelo y mira lo que lleva antes de enviarlo.\n"
                                "No lleva canciones, audio, rutas ni nombres de archivos.\n"
                                f"Para enviarlo, adjúntalo aquí: {ISSUES}\n")
    return path


def number(v: str) -> tuple[int, ...]:
    return tuple(int(x) for x in re.findall(r"\d+", v)[:3])


def check(url: str = API, timeout: float = 8.0) -> dict:
    """La última versión publicada. Solo pide esa dirección: no manda nada del usuario ni del proyecto."""
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "AllForOne", "Accept": "application/vnd.github+json"})
        with urllib.request.urlopen(req, timeout=timeout) as r:     # noqa: S310
            d = json.loads(r.read(200_000))
    except urllib.error.HTTPError as exc:
        if exc.code == 404:
            return {"ok": True, "new": False, "version": "", "text": "Todavía no hay versiones publicadas"}
        return {"ok": False, "error": f"GitHub respondió {exc.code}"}
    except (OSError, ValueError):
        return {"ok": False, "error": "No se pudo mirar: sin conexión"}
    tag = str(d.get("tag_name", ""))
    new = number(tag) > number(__version__)
    return {"ok": True, "new": new, "version": tag, "page": PAGE,
            "text": f"Hay una versión nueva: {tag}" if new else f"Tienes la última versión ({__version__})"}
