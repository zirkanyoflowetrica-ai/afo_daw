"""Nube: versiones de un proyecto, enteras, en una carpeta que ya sincroniza tu servicio (OneDrive, Google Drive, Dropbox,
iCloud, Nextcloud…) o en cualquier otra, como la de un servidor de casa.

AFO no tiene servidor ni cuentas: escribe un archivo .afoz (zip con el proyecto y cada audio) y el servicio lo sube y lo
comparte con quien tú elijas. Cada subida es una versión nueva; nunca se pisa otra. El .afoz no lleva rutas de tu equipo.

    <lugar>/AllForOne/<proyecto>/<proyecto> · v003 · <fecha>.afoz
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import tempfile
import uuid
import zipfile
from datetime import datetime
from pathlib import Path

from . import paths, project

EXT = ".afoz"
FOLDER = "AllForOne"
MANIFEST = "afoz.json"
FORMAT = "afoz"
VERSION = 1
MAX_FILES, MAX_BYTES = 20000, 200 << 30            # un paquete mayor no es de fiar
MAX_MANIFEST = 8 << 20


class CloudError(ValueError):
    pass


def safe(name: str) -> str:
    s = "".join(c for c in str(name) if c not in '<>:"/\\|?*' and ord(c) >= 32).strip(" .")[:80]
    return s or "Proyecto"


# ------------------------------------------------------------------ lugares
def _config() -> Path:
    return paths.user_data_dir() / "nube.json"


def settings() -> dict:
    try:
        d = json.loads(_config().read_text(encoding="utf-8"))
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def set_settings(**kw) -> dict:
    d = {**settings(), **kw}
    f = _config()
    f.parent.mkdir(parents=True, exist_ok=True)
    tmp = f.with_suffix(".tmp")
    tmp.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(tmp, f)
    return d


def _drive_letters():
    """Google Drive para ordenador es una unidad propia con «Mi unidad» (en el idioma del usuario)."""
    if os.name != "nt":
        return
    for c in "GHIJKLMNOPQRSTUVWXYZDEF":
        for n in ("Mi unidad", "My Drive", "Il mio Drive", "Mon Drive", "Meine Ablage", "Meu Drive", "O meu disco"):
            try:
                if (p := Path(f"{c}:\\{n}")).is_dir():
                    yield p
            except OSError:
                pass


def places() -> list[dict]:
    """Carpetas sincronizadas de este equipo y la elegida a mano: {name, path}."""
    out: list[dict] = []

    def add(name, p):
        try:
            p = Path(p)
            if p.is_dir() and not any(Path(x["path"]) == p for x in out):
                out.append({"name": name, "path": str(p)})
        except OSError:
            pass
    home = Path.home()
    for env, name in (("OneDriveConsumer", "OneDrive"), ("OneDrive", "OneDrive"), ("OneDriveCommercial", "OneDrive (trabajo)")):
        if os.environ.get(env):
            add(name, os.environ[env])
    for base in (os.environ.get("APPDATA"), os.environ.get("LOCALAPPDATA")):
        try:
            info = json.loads((Path(base) / "Dropbox" / "info.json").read_text(encoding="utf-8")) if base else {}
            for v in info.values():
                add("Dropbox", v.get("path", ""))
        except (OSError, ValueError, AttributeError):
            pass
    for p in _drive_letters():
        add("Google Drive", p)
    for d, name in (("Dropbox", "Dropbox"), ("Google Drive", "Google Drive"), ("My Drive", "Google Drive"), ("iCloudDrive", "iCloud"),
                    ("Nextcloud", "Nextcloud"), ("MEGA", "MEGA"), ("pCloudDrive", "pCloud"), ("Proton Drive", "Proton Drive")):
        add(name, home / d)
    for p in settings().get("folders") or []:
        add(Path(p).name or str(p), p)
    return out


def add_place(folder: str) -> dict:
    p = str(Path(folder).resolve())
    if not Path(p).is_dir():
        raise CloudError("Esa carpeta no existe")
    lst = [x for x in settings().get("folders") or [] if x != p]
    set_settings(folders=[p, *lst][:12], place=p)
    return {"name": Path(p).name or p, "path": p}


# ------------------------------------------------------------------ leer un paquete
def manifest(path: str | Path) -> dict:
    """Lo que dice un .afoz de sí mismo, sin extraer nada."""
    try:
        with zipfile.ZipFile(path) as z:
            if z.getinfo(MANIFEST).file_size > MAX_MANIFEST:
                raise CloudError("No es un proyecto compartido de AllForOne")
            m = json.loads(z.read(MANIFEST).decode("utf-8"))
    except (OSError, KeyError, ValueError, zipfile.BadZipFile) as exc:
        if isinstance(exc, CloudError):
            raise
        raise CloudError("No es un proyecto compartido de AllForOne, o no ha terminado de bajarse") from exc
    if not isinstance(m, dict) or m.get("format") != FORMAT or not isinstance(m.get("files"), dict):
        raise CloudError("No es un proyecto compartido de AllForOne")
    if int(m.get("version", 0)) > VERSION:
        raise CloudError("Está hecho con una versión más nueva de AllForOne")
    return m


def versions(place: str | Path) -> list[dict]:
    """Proyectos de un lugar, el más reciente primero, con sus versiones (la última, la primera)."""
    root = Path(place) / FOLDER
    by: dict[str, dict] = {}
    files = sorted(root.glob(f"*/*{EXT}")) if root.is_dir() else []
    for f in files:
        try:
            m = manifest(f)
        except CloudError:
            continue                                 # a medio sincronizar, u otro archivo
        p = by.setdefault(str(m.get("project")), {"project": str(m.get("project")), "name": "", "versions": []})
        p["versions"].append({"path": str(f), "rev": str(m.get("rev", "")), "parent": str(m.get("parent", "")), "n": int(m.get("n", 0)),
                              "name": str(m.get("name", "")), "who": str(m.get("who", "")), "note": str(m.get("note", "")),
                              "at": str(m.get("at", "")), "size": f.stat().st_size, "tracks": int(m.get("tracks", 0)),
                              "bpm": m.get("bpm", 0), "plugins": [str(x) for x in m.get("plugins") or []]})
    for p in by.values():
        p["versions"].sort(key=lambda v: (v["n"], v["at"]), reverse=True)
        seen = {v["parent"] for v in p["versions"]}
        tips = [v for v in p["versions"] if v["rev"] not in seen]
        for v in p["versions"]:
            v["tip"] = len(tips) > 1 and v in tips      # dos personas partieron de la misma versión
        p["name"] = p["versions"][0]["name"]
    return sorted(by.values(), key=lambda p: p["versions"][0]["at"], reverse=True)


# ------------------------------------------------------------------ subir
def publish(doc: dict, name: str, place: str | Path, who: str = "", note: str = "", progress=None) -> dict:
    """Versión nueva de `doc` en `place`. Devuelve {path, n, rev, project, size, missing, plugins, newer}: `newer` son las
    versiones de otros que no conocías al subir (no se pisan: quedan las dos)."""
    place = Path(place)
    if not place.is_dir():
        raise CloudError("La carpeta de la nube no está disponible")
    mine = doc.get("cloud") or {}
    pid = str(mine.get("project") or uuid.uuid4().hex)
    known = next((p["versions"] for p in versions(place) if p["project"] == pid), [])
    parent = str(mine.get("rev") or "")
    chain, at = set(), parent
    table = {v["rev"]: v for v in known}
    while at in table and at not in chain:
        chain.add(at)
        at = table[at]["parent"]
    newer = [v for v in known if v["rev"] not in chain] if parent else []
    n = max([v["n"] for v in known], default=0) + 1
    rev = uuid.uuid4().hex
    nm = safe(name)
    folder = Path(known[0]["path"]).parent if known else _folder(place / FOLDER, nm, pid)
    folder.mkdir(parents=True, exist_ok=True)
    now = datetime.now()
    out = folder / f"{nm} · v{n:03d} · {now:%Y-%m-%d %H%M}{EXT}"
    while out.exists():
        out = out.with_name(f"{out.stem} {rev[:4]}{EXT}")
    need = sum(os.path.getsize(p) for p in project.media_paths(doc) if os.path.isfile(p))
    if shutil.disk_usage(place).free < need + (64 << 20):
        raise CloudError(f"No hay sitio: hacen falta {max(1, need >> 20)} MB")
    body = {k: v for k, v in doc.items() if k not in ("cloud", "recovery", "missingFiles", "missing", "file")}
    body["cloud"] = {"project": pid, "rev": rev}
    with tempfile.TemporaryDirectory(dir=_tmp(), prefix="nube_") as td:
        r = project.pack(td, nm, body, progress)
        base = Path(r["path"]).parent
        files = {}
        tmp = Path(td) / "sube.zip"
        with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED, compresslevel=3, allowZip64=True) as z:
            for f in sorted(p for p in base.rglob("*") if p.is_file()):
                rel = f.relative_to(base).as_posix()
                files[rel] = {"size": f.stat().st_size, "sha256": _hash(f)}
                z.write(f, rel)
            m = {"format": FORMAT, "version": VERSION, "project": pid, "rev": rev, "parent": parent, "n": n, "name": name or nm, "who": who[:60],
                 "note": note[:200], "at": now.isoformat(timespec="seconds"), "afo": Path(r["path"]).name, "files": files,
                 "tracks": len(doc.get("tracks") or []), "bpm": doc.get("bpm", 0), "plugins": r["plugins"]}
            z.writestr(MANIFEST, json.dumps(m, ensure_ascii=False))
        part = out.with_name(out.name + ".subiendo")   # el servicio nunca ve un .afoz a medias
        try:
            shutil.copyfile(tmp, part)
            os.replace(part, out)
        finally:
            part.unlink(missing_ok=True)
    return {"path": str(out), "n": n, "rev": rev, "project": pid, "size": out.stat().st_size, "missing": [Path(p).name for p in r["missing"]],
            "plugins": r["plugins"], "newer": [{"n": v["n"], "who": v["who"], "at": v["at"]} for v in newer]}


def _folder(root: Path, name: str, pid: str) -> Path:
    """Carpeta del proyecto; si ese nombre ya es de otro, con un número."""
    out, k = root / name, 2
    while out.exists() and any(_pid(f) != pid for f in out.glob(f"*{EXT}")):
        out, k = root / f"{name} {k}", k + 1
    return out


def _pid(f):
    try:
        return str(manifest(f).get("project"))
    except CloudError:
        return ""


def _tmp() -> Path:
    p = paths.user_data_dir() / "temporales"
    p.mkdir(parents=True, exist_ok=True)
    return p


def _hash(f) -> str:
    h = hashlib.sha256()
    with open(f, "rb") as s:
        while chunk := s.read(1 << 20):
            h.update(chunk)
    return h.hexdigest()


# ------------------------------------------------------------------ abrir
_BAD = re.compile(r'[<>:"|?*\x00-\x1f]')
_DEVICE = re.compile(r"^(con|prn|aux|nul|com\d|lpt\d)(\.|$)", re.I)


def _ok_name(rel: str) -> bool:
    parts = rel.split("/")
    return bool(rel) and "\\" not in rel and not any(
        p in ("", ".", "..") or _BAD.search(p) or _DEVICE.match(p) or p.endswith((" ", ".")) for p in parts)


def fetch(path: str | Path, dest: str | Path) -> dict:
    """Extrae una versión en una carpeta nueva de `dest`, comprobando cada archivo. Solo audios y el proyecto: nada
    que se ejecute. Devuelve {afo, project, rev, name, n}."""
    m = manifest(path)
    files = m["files"]
    afo = str(m.get("afo", ""))
    if afo not in files or not afo.lower().endswith(".afo"):
        raise CloudError("El paquete no lleva ningún proyecto")
    total = 0
    for rel, info in files.items():
        ext = os.path.splitext(rel)[1].lower()
        if not _ok_name(rel) or (rel != afo and (not rel.startswith(project.MEDIA_DIR + "/") or ext not in project.MEDIA_EXT)):
            raise CloudError("El paquete lleva archivos que no son de un proyecto")
        total += int(info["size"])
    if len(files) > MAX_FILES or total > MAX_BYTES:
        raise CloudError("El paquete es demasiado grande")
    dest = Path(dest)
    dest.mkdir(parents=True, exist_ok=True)
    if shutil.disk_usage(dest).free < total + (64 << 20):
        raise CloudError(f"No hay sitio: hacen falta {max(1, total >> 20)} MB")
    base = safe(str(m.get("name", ""))) + f" v{int(m.get('n', 0))}"
    out, k = dest / base, 2
    while out.exists():
        out, k = dest / f"{base} ({k})", k + 1
    work = Path(tempfile.mkdtemp(dir=dest, prefix=".baja_"))
    try:
        with zipfile.ZipFile(path) as z:
            for rel, info in files.items():
                f = work / rel
                f.parent.mkdir(parents=True, exist_ok=True)
                h, left = hashlib.sha256(), int(info["size"])
                with z.open(rel) as s, f.open("wb") as w:
                    while chunk := s.read(1 << 20):
                        left -= len(chunk)
                        if left < 0:
                            raise CloudError("El paquete está dañado")
                        h.update(chunk)
                        w.write(chunk)
                if left or h.hexdigest() != info["sha256"]:
                    raise CloudError("El paquete está dañado o no ha terminado de bajarse")
        os.replace(work, out)
    except (KeyError, OSError, EOFError, zipfile.BadZipFile, zipfile.zlib.error) as exc:
        raise CloudError("El paquete está dañado o no ha terminado de bajarse") from exc
    finally:
        if work.exists():
            shutil.rmtree(work, ignore_errors=True)
    return {"afo": str(out / afo), "project": str(m.get("project")), "rev": str(m.get("rev")), "name": str(m.get("name")), "n": int(m.get("n", 0))}
