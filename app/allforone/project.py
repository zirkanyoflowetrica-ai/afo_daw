"""Proyecto de AllForOne (.afo): JSON con la sesión para guardarla y recuperarla.

La interfaz aporta lo que solo ella sabe (pistas con sus notas, patrones y ajustes, tempo, master);
aquí se añade lo que vive en el motor: la cadena de efectos de cada pista y del master con sus
valores, puenteo y automatización, y la ruta de cada audio. Los audios no se copian: se guarda su
ruta absoluta y la relativa al proyecto, para poder mover la carpeta entera.
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
from datetime import datetime
from pathlib import Path

FORMAT = "allforone-project"
VERSION = 1
MASTER = 0                       # id del master en las cadenas de efectos del motor
BUS = 900000                     # bus de mezcla: suena antes del rack de master
AUDIO_TYPES = ("audio", "voz")
MEDIA_DIR = "Audios"
MEDIA_EXT = {".wav", ".flac", ".mp3", ".ogg", ".opus", ".aif", ".aiff", ".m4a", ".wma", ".aac", ".mid", ".midi", ".mp4", ".mov",
             ".png", ".jpg", ".jpeg", ".webp", ".gif"}
LOST_FILES: dict[int, str] = {}  # efecto → su archivo, que no apareció: se vuelve a guardar hasta que aparezca
LAB_PARTS = ("fxlab", "fxlab_b", "fxlab_end")   # FX Lab (AF-62): inicio, «Rama B» y «Fin» en la cadena


def chain_of(engine, catalog: list[dict], track_id: int, labels: dict | None = None, auto=(),
             uid_of: dict | None = None) -> list[dict]:
    """Cadena de efectos de una pista tal como se guarda (valores por id de parámetro).
    `labels`/`auto`: nombre y marca de los efectos que puso la mezcla automática. `uid_of` (id → uid):
    la pista que escucha la cadena lateral se guarda por su uid (los id cambian al abrir)."""
    labels = labels or {}
    out, index_of, effects = [], {}, list(engine.effects(track_id))
    for e in effects:                         # posición en la cadena guardada (los que no se guardan, fuera)
        if e["key"] == "vst3" or any(d["key"] == e["key"] for d in catalog):
            index_of[e["id"]] = len(index_of)
    for e in effects:
        key_from = (uid_of or {}).get(int(e.get("sidechain") or 0), "")    # G4: la pista que escucha
        if e["key"] == "vst3":               # plugin externo: su id y su estado completo (base64)
            out.append({"key": "vst3", "plugin": e["plugin_id"], "name": e["name"], "enabled": bool(e["enabled"]),
                        "state": engine.effect_state(e["id"])})
            if key_from:
                out[-1]["keyFrom"] = key_from
            continue
        desc = next((d for d in catalog if d["key"] == e["key"]), None)
        if desc is None:
            continue
        ids = [p["id"] for p in desc["params"]]
        auto_pts = {pid: [[round(t, 6), v] for t, v in engine.effect_automation(e["id"], pid)] for pid in e.get("automated", [])}
        item = {"key": e["key"], "enabled": bool(e["enabled"]), "values": dict(zip(ids, e["values"])),
                "automation": {k: v for k, v in auto_pts.items() if v}}
        if e.get("file") or e["id"] in LOST_FILES:   # respuesta al impulso, sonido o canción de referencia
            item["file"] = e.get("file") or LOST_FILES[e["id"]]
        if e.get("learned"):                 # Match EQ: lo que escuchó
            item["learned"] = [round(float(x), 3) for x in e["learned"]]
        if labels.get(e["id"]):
            item["label"] = labels[e["id"]]
        if key_from:
            item["keyFrom"] = key_from
        if e["id"] in auto:
            item["auto"] = True
        if e["key"] == "fxlab" and hasattr(engine, "effect_macros"):
            # macros del FX Lab: el efecto destino por su posición en esta misma cadena guardada
            macros = [{"target": index_of[m["effect_id"]], "param": m["param"], "macro": int(m["macro"]),
                       "amount": round(float(m["amount"]), 4)}
                      for m in engine.effect_macros(e["id"]) if m["effect_id"] in index_of]
            if macros:
                item["macros"] = macros
        out.append(item)
    return out


def update_chain(engine, catalog: list[dict], track_id: int, chain: list[dict]) -> bool:
    """Deshacer sin recargar: si la cadena tiene los mismos efectos en el mismo orden, cambia en su sitio valores,
    puenteo, automatización y archivo (los efectos conservan su id y su sonido). False: hay que rehacerla entera."""
    live = [e for e in engine.effects(track_id) if e["key"] == "vst3" or any(d["key"] == e["key"] for d in catalog)]
    chain = chain or []
    if len(live) != len(chain):
        return False
    now = chain_of(engine, catalog, track_id)
    for e, n, fx in zip(live, now, chain):
        if e["key"] != fx.get("key") or e["key"] == "vst3" and (n.get("plugin") != fx.get("plugin") or n.get("state") != fx.get("state")):
            return False
        if n.get("file") != fx.get("file") or n.get("macros") != fx.get("macros") or bool(fx.get("learned")) < bool(n.get("learned")):
            return False
    for e, n, fx in zip(live, now, chain):
        if bool(e["enabled"]) != bool(fx.get("enabled", True)):
            engine.set_effect_enabled(e["id"], bool(fx.get("enabled", True)))
        if e["key"] == "vst3":
            continue
        params = {p["id"]: p for p in next(d for d in catalog if d["key"] == e["key"])["params"]}
        want = fx.get("automation") or {}
        for pid in set(n["automation"]) | set(want):
            if pid in params and n["automation"].get(pid) != want.get(pid):
                engine.set_effect_automation(e["id"], pid, sorted((float(t), float(v)) for t, v in want.get(pid) or []))
        for pid, v in (fx.get("values") or {}).items():
            if pid in params and n["values"].get(pid) != v and not want.get(pid):
                engine.set_effect_param(e["id"], pid, min(max(float(v), params[pid]["min"]), params[pid]["max"]))
        if fx.get("learned") and fx["learned"] != n.get("learned"):
            engine.set_effect_learned(e["id"], [float(x) for x in fx["learned"]])
    return True


def restore_chain(engine, catalog: list[dict], track_id: int, chain: list[dict], on_added=None,
                  ids_out: list | None = None) -> list[str]:
    """Sustituye la cadena de la pista por la guardada. Devuelve avisos (efectos que ya no existen…).
    `on_added(id, efecto guardado)` se llama por cada efecto recreado; `ids_out` recibe el id nuevo de
    cada efecto guardado (None si no se pudo crear), para la cadena lateral cuando estén todas las pistas."""
    warnings = []
    for e in engine.effects(track_id):
        engine.remove_effect(e["id"])
    ids: list[int | None] = []                # id nuevo de cada efecto guardado (None: no se pudo crear)
    for fx in chain or []:
        ids.append(None)
        if fx.get("key") == "vst3":
            try:
                eid = engine.add_plugin_effect(track_id, fx.get("plugin", ""), -1, fx.get("state", ""))["id"]
            except Exception as exc:          # plugin desinstalado o que no carga: se avisa y se sigue
                warnings.append(f"Plugin «{fx.get('name', '?')}» no disponible: {exc}")
                continue
            ids[-1] = eid
            engine.set_effect_enabled(eid, bool(fx.get("enabled", True)))
            if on_added:
                on_added(eid, {**fx, "label": fx.get("label") or fx.get("name", "")})
            continue
        desc = next((d for d in catalog if d["key"] == fx.get("key")), None)
        if desc is None:
            warnings.append(f"Efecto desconocido «{fx.get('key')}»: se omite")
            continue
        eid = engine.add_effect(track_id, desc["key"], -1)["id"]
        ids[-1] = eid
        params = {p["id"]: p for p in desc["params"]}
        for pid, v in (fx.get("values") or {}).items():
            if pid in params:
                engine.set_effect_param(eid, pid, min(max(float(v), params[pid]["min"]), params[pid]["max"]))
        for pid, pts in (fx.get("automation") or {}).items():
            if pid in params and pts:
                engine.set_effect_automation(eid, pid, sorted((float(t), float(v)) for t, v in pts))
        if fx.get("learned"):
            engine.set_effect_learned(eid, [float(x) for x in fx["learned"]])
        if fx.get("file"):
            try:
                engine.set_effect_file(eid, str(fx["file"]))
            except Exception:                # movido o borrado: el efecto queda sin archivo y se dice
                LOST_FILES[eid] = str(fx["file"])
                warnings.append(f"«{desc['name']}»: no se encuentra el archivo {Path(str(fx['file'])).name}")
        engine.set_effect_enabled(eid, bool(fx.get("enabled", True)))
        if on_added:
            on_added(eid, fx)
    for fx, eid in zip(chain or [], ids):     # macros del FX Lab, ya con todos los efectos creados
        if eid is None or fx.get("key") != "fxlab":
            continue
        for m in fx.get("macros") or []:
            t = int(m.get("target", -1))
            tgt = ids[t] if 0 <= t < len(ids) else None
            if tgt is None or not engine.set_effect_macro(eid, int(m.get("macro", 1)), tgt, str(m.get("param", "")),
                                                          float(m.get("amount", 0.0))):
                warnings.append(f"FX Lab: una macro apuntaba a un efecto o parámetro que ya no existe; se omite")
    if ids_out is not None:
        ids_out[:] = ids
    return warnings


def collect(doc: dict, engine, catalog: list[dict], sources: dict[int, str], labels: dict | None = None,
            auto: dict | None = None, modes: dict | None = None) -> dict:
    """Completa el documento de la interfaz con lo que guarda el motor. `sources`: id → audio original.
    `labels` (efecto → nombre) y `auto` (pista → efectos) vienen de la mezcla automática."""
    auto = auto or {}
    out = dict(doc)
    out["format"] = FORMAT
    out["version"] = VERSION
    out["saved"] = datetime.now().isoformat(timespec="seconds")
    tracks = []
    uid_of = {int(t.get("id", -1)): t.get("uid", "") for t in doc.get("tracks", [])}
    for t in doc.get("tracks", []):
        t = dict(t)
        tid = int(t.get("id", -1))
        if tid >= 0:
            t["fx"] = chain_of(engine, catalog, tid, labels, auto.get(tid, ()), uid_of)
            try:                             # envíos a buses Aux: el bus se guarda por su uid (los id cambian al abrir)
                sends = [{"to": uid_of.get(int(s["aux"]), ""), "db": round(float(s["db"]), 2), "pre": bool(s["pre"])}
                         for s in engine.sends(tid)]
                if sends:
                    t["sends"] = [s for s in sends if s["to"]]
            except Exception:                # motor sin buses Aux
                pass
            try:                             # curvas del fader y del paneo de la pista
                ta = {p: [[round(x, 4), round(v, 4)] for x, v in engine.track_automation(tid, p)] for p in ("volume", "pan")}
                ta = {p: v for p, v in ta.items() if v}
                if ta:
                    t["trackAuto"] = ta
            except Exception:
                pass
            if modes and modes.get(tid, "read") != "read":
                t["autoMode"] = modes[tid]
            if t.get("type") == "inst" and (t.get("cfg") or {}).get("plugin"):
                try:                         # estado del instrumento VST3 (sonido elegido en su ventana)
                    t["cfg"] = {**t["cfg"], "pluginState": engine.track_instrument_state(tid)}
                except Exception:
                    pass
            if t.get("type") in AUDIO_TYPES:
                t["path"] = sources.get(tid, "")
                try:                         # cortes, posición, volumen, fundidos, velocidad y tono
                    t["aclips"] = [{k: c[k] for k in ("start", "length", "offset", "gain_db", "fade_in", "fade_out", "speed", "semitones")}
                                  for c in engine.clips(tid)]
                except Exception:            # motor sin edición de clips
                    pass
        tracks.append(t)
    out["tracks"] = tracks
    out["master_fx"] = chain_of(engine, catalog, MASTER, labels, auto.get(MASTER, ()), uid_of)
    out["master_ceiling"] = round(engine.master_ceiling(), 2)
    if hasattr(engine, "bus_gain_db"):
        out["bus_fx"] = chain_of(engine, catalog, BUS, labels, auto.get(BUS, ()), uid_of)
    return out


def is_media(s) -> bool:
    return isinstance(s, str) and 4 < len(s) < 1024 and "\n" not in s and os.path.splitext(s)[1].lower() in MEDIA_EXT \
        and (os.path.isabs(s) or s.startswith(MEDIA_DIR + "/"))


def media_paths(doc) -> list[str]:
    """Todo archivo que usa el proyecto, esté donde esté: pistas, tomas, pads, efectos, versiones del master…"""
    out: dict[str, None] = {}

    def walk(x):
        if isinstance(x, dict):
            for k, v in x.items():
                if k not in ("media", "recovery", "missingFiles"):
                    walk(v)
        elif isinstance(x, list):
            for v in x:
                walk(v)
        elif is_media(x):
            out[x] = None
    walk(doc)
    return list(out)


def swap_media(x, table: dict[str, str]):
    """El mismo documento con esas rutas cambiadas."""
    if isinstance(x, dict):
        return {k: v if k in ("media", "recovery") else swap_media(v, table) for k, v in x.items()}
    if isinstance(x, list):
        return [swap_media(v, table) for v in x]
    return table.get(x, x) if isinstance(x, str) else x


def pack(dest: str | Path, name: str, doc: dict, progress=None) -> dict:
    """Copia completa del proyecto en `dest`/`name`: el .afo y, en Audios, cada archivo que usa (dos iguales, una
    sola vez). Las rutas quedan relativas: se abre en otro equipo. El proyecto abierto no cambia."""
    safe = "".join(c for c in name if c not in '<>:"/\\|?*').strip(" .") or "Proyecto"
    root, n = Path(dest) / safe, 2
    while root.exists():
        root, n = Path(dest) / f"{safe} {n}", n + 1
    audio = root / MEDIA_DIR
    audio.mkdir(parents=True)
    table, media, by_hash, missing, size = {}, {}, {}, [], 0
    files = media_paths(doc)
    for i, p in enumerate(files):
        src = Path(p)
        if progress:
            progress(i, len(files))
        if not src.is_file():
            missing.append(p)
            continue
        h = hashlib.sha256()
        with src.open("rb") as f:
            while chunk := f.read(1 << 20):
                h.update(chunk)
        if h.digest() not in by_hash:
            out, k = audio / src.name, 2
            while out.exists():
                out, k = audio / f"{src.stem} {k}{src.suffix}", k + 1
            shutil.copy2(src, out)
            by_hash[h.digest()] = out
            size += out.stat().st_size
        out = by_hash[h.digest()]
        rel = f"{MEDIA_DIR}/{out.name}"
        table[p] = rel
        media[rel] = {"rel": rel, "size": out.stat().st_size}
    new = swap_media({**doc, "media": media}, table)
    for t in new.get("tracks", []):
        t.pop("rel", None)
    plugins = {fx.get("name", "?") for t in [*doc.get("tracks", []), {"fx": doc.get("master_fx")}, {"fx": doc.get("bus_fx")}] for fx in t.get("fx") or []
               if fx.get("key") == "vst3"}
    plugins |= {str(t["cfg"].get("pluginName") or "instrumento VST3") for t in doc.get("tracks", []) if (t.get("cfg") or {}).get("plugin")}
    f = root / f"{safe}.afo"
    f.write_text(json.dumps(new, ensure_ascii=False, indent=1), encoding="utf-8")
    return {"path": str(f), "files": len(by_hash), "size": size, "missing": missing, "plugins": sorted(plugins)}


def find_media(missing: list[dict], folder: str | Path) -> dict[str, str]:
    """Busca por nombre en `folder` y sus subcarpetas los archivos que faltan; si hay varios, el del mismo tamaño."""
    want: dict[str, list[dict]] = {}
    for m in missing:
        want.setdefault(m["path"].replace("\\", "/").rsplit("/", 1)[-1].lower(), []).append(m)
    seen: dict[str, list[Path]] = {}
    for d, _, files in os.walk(folder):
        for f in files:
            if f.lower() in want:
                seen.setdefault(f.lower(), []).append(Path(d) / f)
    out = {}
    for n, items in want.items():
        for m in items:
            c = seen.get(n, [])
            exact = [p for p in c if m.get("size") and p.stat().st_size == m["size"]]
            if exact or len(c) == 1:
                out[m["path"]] = str((exact or c)[0].resolve())
    return out


def save(path: str | Path, doc: dict) -> Path:
    path = Path(path)
    if path.suffix.lower() != ".afo":
        path = path.with_suffix(".afo")
    base = path.parent.resolve()
    for t in doc.get("tracks", []):
        if t.get("path"):
            try:
                t["rel"] = os.path.relpath(Path(t["path"]).resolve(), base)
            except ValueError:               # otra unidad en Windows: solo la ruta absoluta
                t.pop("rel", None)
    media = {}                               # cada archivo: dónde está respecto al proyecto y cuánto ocupa
    for p in media_paths(doc):
        media[p] = dict((doc.get("media") or {}).get(p) or {})
        try:
            media[p]["size"] = Path(p).stat().st_size
            media[p]["rel"] = os.path.relpath(Path(p).resolve(), base)
        except (OSError, ValueError):        # ya no está, o en otra unidad
            pass
    doc["media"] = media
    tmp = path.with_suffix(".afo.tmp")
    tmp.write_text(json.dumps(doc, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(tmp, path)                    # nunca deja un proyecto a medio escribir
    return path


def load(path: str | Path) -> dict:
    path = Path(path)
    doc = json.loads(path.read_text(encoding="utf-8"))
    if doc.get("format") != FORMAT:
        raise ValueError("No es un proyecto de AllForOne")
    if int(doc.get("version", 0)) > VERSION:
        raise ValueError("El proyecto es de una versión más nueva de AllForOne")
    return locate(doc, path)


def locate(doc: dict, path: str | Path) -> dict:
    """Resuelve dónde está cada archivo del proyecto; lo que no aparece queda en `missing` y `missingFiles`."""
    path = Path(path)
    base = path.parent
    missing = []
    table, lost, info = {}, {}, doc.get("media") or {}
    for t in doc.get("tracks", []):          # proyectos de antes de «media»: ruta relativa de la pista
        if t.get("rel") and t.get("path") and t["path"] not in info:
            info[t["path"]] = {"rel": t["rel"]}
    for p in media_paths(doc):
        m = info.get(p) or {}
        cands = ([base / m["rel"]] if m.get("rel") else []) + [Path(p) if os.path.isabs(p) else base / p]
        hit = next((c for c in cands if c.is_file()), None)
        if hit:
            table[p] = str(hit.resolve())
        else:
            table[p] = p if os.path.isabs(p) else str((base / p).resolve())
            lost[table[p]] = {"path": table[p], "name": Path(p).name, "size": m.get("size", 0)}
    doc = swap_media(doc, table)
    doc["missingFiles"] = list(lost.values())
    for t in doc.get("tracks", []):
        if t.get("type") not in AUDIO_TYPES or not (t.get("path") or t.get("rel")):
            continue
        cands = [Path(t["path"])] if t.get("path") else []
        if t.get("rel"):
            cands.insert(0, base / t["rel"])       # junto al proyecto primero (carpeta movida)
        found = next((c for c in cands if c.is_file()), None)
        t["path"] = str(found.resolve()) if found else t.get("path", "")
        if not found:
            t["lost"] = True                 # la pista no se pierde: vuelve cuando aparezca su audio
            missing.append(t.get("name", "?"))
    doc["missing"] = missing
    doc["file"] = str(path.resolve())
    return doc
