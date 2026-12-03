"""Plantillas de proyecto (REV-03): la forma de una sesión para empezar otra igual.

Una plantilla guarda pistas (tipo, nombre, color, carpeta, salida), instrumentos con su sonido, cadenas de
efectos con sus valores, envíos, grupos VCA, la mezcla (volumen y paneo), el bus y los masters; también el
tempo, el compás y la tonalidad. No guarda lo grabado: una pista de audio pasa a ser una pista de voz vacía,
lista para grabar. Las notas y ritmos solo si se pide (`notes`). La automatización no se guarda (es de una canción).

Vive en `templates/<nombre>/` junto a los temas: `plantilla.json` (qué es) y el `.afo`, con los archivos que
usen sus instrumentos o efectos (muestras, respuestas de sala) copiados al lado. Copiar la carpeta = compartirla.
"""
from __future__ import annotations

import copy
import json
import logging
from datetime import datetime
from pathlib import Path

from . import project, themes

log = logging.getLogger("allforone.plantillas")
META = "plantilla.json"
# Lo que se lleva de la sesión entera (lo demás —bucle, nube, medidas, versión abierta— es de una canción)
KEEP = ("bpm", "meter", "click", "songKey", "hidden", "sus", "oct", "master", "master_fx", "master_ceiling", "bus_fx",
        "busPos", "vcas", "midiMap", "masterVersions", "versionSel", "masterBare", "format", "version")
TRACK_KEEP = ("uid", "type", "name", "vol", "pan", "cfg", "color", "folder", "fold", "out", "sends", "fx", "mix", "stem")
NOTES = ("roll", "pat", "clips", "midi")
AI_KEEP = ("profile", "genre", "mode", "stepKnob", "space", "masterSel")


def folder() -> Path:
    return themes.folder()


def _no_auto(chain: list | None) -> list:
    out = []
    for fx in chain or []:
        fx = dict(fx)
        if "automation" in fx:
            fx["automation"] = {}
        out.append(fx)
    return out


def strip(doc: dict, notes: bool = False) -> dict:
    """La forma del proyecto, sin lo grabado ni la automatización; con `notes`, también notas y ritmos."""
    doc = copy.deepcopy(doc)
    out = {k: doc[k] for k in KEEP if k in doc}
    if notes:
        out["chords"] = doc.get("chords") or []
        out["markers"] = doc.get("markers") or []
    ai = doc.get("ai") or {}
    out["ai"] = {k: ai[k] for k in AI_KEEP if k in ai}
    out["master_fx"] = _no_auto(out.get("master_fx"))
    out["bus_fx"] = _no_auto(out.get("bus_fx"))
    for v in out.get("masterVersions") or []:
        if isinstance(v, dict):
            v["chain"] = _no_auto(v.get("chain"))
            v["lufs"] = v["peak"] = v["stats"] = None
    tracks = []
    for t in doc.get("tracks", []):
        if t.get("type") == "ia":                       # pistas de la antigua demostración: no tenían sonido propio
            continue
        n = {k: t[k] for k in TRACK_KEEP if k in t}
        n["fx"] = _no_auto(n.get("fx"))
        n["mute"] = n["solo"] = False
        if t.get("type") in project.AUDIO_TYPES:        # lo grabado no viaja: queda la pista lista para grabar
            n["type"] = "voz"
            n["start"] = 0
        elif t.get("type") in ("inst", "drum"):
            if notes:
                n.update({k: t[k] for k in NOTES if k in t})
            else:
                n.update(roll={}, pat={}, clips=[])
        tracks.append(n)
    out["tracks"] = tracks
    return out


def _safe(name: str) -> str:
    return "".join(c for c in str(name) if c not in '<>:"/\\|?*').strip(" .")


def save(name: str, doc: dict, notes: bool = False, description: str = "") -> dict:
    """Escribe la plantilla en templates/<nombre>/. No pisa otra con el mismo nombre."""
    safe = _safe(name)
    if not safe:
        raise ValueError("Escribe un nombre para la plantilla")
    if (folder() / safe).exists():
        raise FileExistsError(f"Ya hay una carpeta «{safe}» en templates: elige otro nombre")
    shape = strip(doc, notes)
    res = project.pack(folder(), safe, shape)
    root = Path(res["path"]).parent
    media = root / project.MEDIA_DIR
    if media.is_dir() and not any(media.iterdir()):
        media.rmdir()                                   # sin archivos que llevar: la carpeta queda limpia
    meta = {"kind": "project-template", "name": str(name).strip(), "description": str(description or "").strip(),
            "afo": Path(res["path"]).name, "tracks": len(shape["tracks"]), "notes": bool(notes),
            "types": sorted({t["type"] for t in shape["tracks"]}),
            "created": datetime.now().isoformat(timespec="seconds")}
    (root / META).write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
    return {**meta, "folder": str(root), "missing": res["missing"], "plugins": res["plugins"]}


def _read(d: Path) -> dict | None:
    try:
        m = json.loads((d / META).read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        if (d / META).exists():
            log.warning("Plantilla ilegible %s: %s", d, exc)
        return None
    if not isinstance(m, dict) or not (d / str(m.get("afo", ""))).is_file():
        return None
    m.setdefault("name", d.name)
    return m


def list_templates() -> list[dict]:
    out = []
    for d in sorted(folder().iterdir(), key=lambda p: p.name.lower()):
        if d.is_dir() and (m := _read(d)):
            out.append({"name": m["name"], "folder": d.name, "description": m.get("description", ""),
                        "tracks": int(m.get("tracks", 0)), "notes": bool(m.get("notes")), "types": m.get("types", [])})
    return out


def load(name: str) -> dict:
    """El documento de la plantilla, listo para abrir como proyecto nuevo (sin archivo propio)."""
    for d in folder().iterdir():
        if d.is_dir() and (m := _read(d)) and (m["name"] == name or d.name == name):
            doc = project.load(d / m["afo"])
            doc.pop("file", None)
            doc.pop("cloud", None)
            return doc
    raise FileNotFoundError(f"No hay ninguna plantilla «{name}» en {folder()}")
