"""Temas de la interfaz: carpeta `templates/` junto al programa (la raíz del proyecto en desarrollo).

Cada subcarpeta con un `theme.json` es un tema; para compartirlo basta copiar la carpeta. El
contenido lo interpreta `qml/theme/Theme.qml` (lo que falte toma el valor de la familia: Oscuro).
Un tema es solo color y, si quiere, un fondo: `light` (Oscuro, Grafito o Claro), `look` (matiz, ver
`Harmony.js`) y `backdrop` (capas junto al theme.json). La letra y la forma no cambian (ASP-01).
Los temas con `"legacy": true` (los de antes del 26-11-2026) se pueden cargar por nombre pero no se listan.
"""
from __future__ import annotations

import json
import logging
import re
import shutil
from pathlib import Path

from . import paths

log = logging.getLogger("allforone.themes")
DEFAULT = "Oscuro"
# Orden de la familia (docs/FLUJO_PROFESIONAL.md §6); los temas «legacy» no salen en la lista
FAMILY = ("Oscuro", "Grafito", "Claro")


def folder() -> Path:
    p = paths.app_root() / "templates"
    p.mkdir(parents=True, exist_ok=True)
    return p


def _read(d: Path) -> dict | None:
    try:
        t = json.loads((d / "theme.json").read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        if (d / "theme.json").exists():
            log.warning("Tema ilegible %s: %s", d, exc)
        return None
    if not isinstance(t, dict):
        return None
    t.setdefault("name", d.name)
    return t


def list_themes() -> list[dict]:
    out = []
    for d in sorted(folder().iterdir(), key=lambda p: p.name.lower()):
        if d.is_dir() and (t := _read(d)) and not t.get("legacy"):
            out.append({"name": t["name"], "folder": d.name, "description": t.get("description", ""), "dark": bool(t.get("dark"))})
    # la familia primero, en su orden (Oscuro es el de fábrica); después los temas del usuario
    out.sort(key=lambda t: (FAMILY.index(t["name"]) if t["name"] in FAMILY else len(FAMILY), t["name"].lower()))
    return out


def load(name: str) -> dict:
    for d in folder().iterdir():
        if d.is_dir() and (t := _read(d)) and (t["name"] == name or d.name == name):
            return _expand(d, t)
    raise FileNotFoundError(f"no hay ningún tema «{name}» en {folder()}")


def _expand(d: Path, t: dict) -> dict:
    """Un tema guardado toma los colores de su luz; las capas del fondo, con su ruta completa."""
    if (light := t.get("light")) in FAMILY and t["name"] not in FAMILY:
        base = _read(folder() / light) or {}
        t = {**base, **t, "colors": {**base.get("colors", {}), **t.get("colors", {})}, "dark": bool(base.get("dark", True))}
        t.pop("family", None)
    b = t.get("backdrop")
    if isinstance(b, dict) and b.get("layers"):
        # solo archivos de su propia carpeta: un tema compartido no puede señalar a otro sitio
        files = [d / Path(str(x)).name for x in b["layers"]]
        ok = all(f.is_file() for f in files)
        t["backdrop"] = {**b, "layers": [str(f) for f in files], "dir": str(d)} if ok else {"mode": "none"}
    return t


def save(name: str, light: str, look: dict, backdrop: dict) -> dict:
    """Guarda el aspecto actual como tema: `templates/<nombre>/theme.json` y las capas del fondo a su lado."""
    name = re.sub(r"\s+", " ", name or "").strip()[:40]
    safe = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "", name).strip(" .")
    if not safe:
        return {"ok": False, "error": "Escribe un nombre para el tema"}
    if name.lower() in {t["name"].lower() for t in list_themes()} or (folder() / safe).exists():
        return {"ok": False, "error": f"Ya hay un tema «{name}»: ponle otro nombre"}
    light = light if light in FAMILY else DEFAULT
    out = {"name": name, "light": light, "dark": light != "Claro", "description": f"Tema propio sobre {light}",
           "look": {"hue": float(look.get("hue", -1)), "auto": bool(look.get("auto"))}, "backdrop": {"mode": "none"}}
    src = [Path(p) for p in backdrop.get("layers") or []] if backdrop.get("mode") not in (None, "none") else []
    if any(not p.is_file() for p in src):
        return {"ok": False, "error": "Falta alguna capa del fondo"}
    d = folder() / safe
    d.mkdir()
    if src:
        names = [f"{i + 1}{p.suffix.lower()}" for i, p in enumerate(src)]
        for p, n in zip(src, names):
            shutil.copy2(p, d / n)
        keep = ("mode", "name", "scene", "dark", "light", "hues", "intensity", "atten", "zoneAlpha")
        out["backdrop"] = {**{k: backdrop[k] for k in keep if k in backdrop}, "layers": names}
    (d / "theme.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    return {"ok": True, "name": name, "folder": str(d)}
