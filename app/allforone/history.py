"""ALFA-04: un solo historial de deshacer para todo el proyecto.

Cada paso es el documento completo del proyecto (el mismo que se guarda en .afo). Las pistas que no cambian se
comparten entre pasos, así que un historial largo ocupa poco. `plan` dice qué cambia de un estado a otro para
que la interfaz toque solo eso: nada se recarga si no hace falta.
"""
from __future__ import annotations

LIMIT = 200
VOLATILE_TRACK = ("id", "rel", "stem")          # no son ediciones
GLOBALS = ("bpm", "click", "loop", "songKey", "chords", "markers", "sus", "hidden", "master", "vcas", "ai",
           "masterVersions", "versionSel", "bus_fx", "busPos", "master_fx", "master_ceiling",
           "midiMap", "meter")


def _clean_fx(chain):
    """El estado interno de un VST3 puede cambiar solo: se guarda, pero no cuenta como edición."""
    return [{k: v for k, v in fx.items() if k != "state"} for fx in chain or []]


def track_key(t: dict) -> dict:
    out = {k: v for k, v in t.items() if k not in VOLATILE_TRACK and v not in (None, [], {}, "")}
    for k in ("take", "fold", "mute", "solo", "start"):     # sin valor = 0 o no
        if not out.get(k):
            out.pop(k, None)
    if "fx" in out:
        out["fx"] = _clean_fx(out["fx"])
    if isinstance(out.get("cfg"), dict):
        out["cfg"] = {k: v for k, v in out["cfg"].items() if k != "pluginState"}
    return out


def _glob(doc: dict, k: str):
    v = doc.get(k)
    if k == "ai" and isinstance(v, dict):       # lo que la mezcla va diciendo no es una edición
        v = {x: y for x, y in v.items() if x not in ("runs", "abState", "masterAb")}
        return {**v, "tune": {x: y for x, y in (v.get("tune") or {}).items() if x not in ("confirmed", "status")}}
    if k == "masterVersions":                   # la cadena del que suena ya es master_fx; medir no es editar
        return [{x: y for x, y in m.items() if x in ("name", "kind", "preset")} for m in v or []]
    return _clean_fx(v) if k in ("master_fx", "bus_fx") else v


def same(a: dict, b: dict) -> bool:
    ta, tb = a.get("tracks", []), b.get("tracks", [])
    if [t.get("uid") for t in ta] != [t.get("uid") for t in tb]:
        return False
    if any(x is not y and track_key(x) != track_key(y) for x, y in zip(ta, tb)):
        return False
    return all(_glob(a, k) == _glob(b, k) for k in GLOBALS)


def plan(cur: dict, want: dict) -> dict:
    """Qué hay que tocar para ir de `cur` a `want`: pistas que sobran, que faltan y campos que cambian."""
    a = {t.get("uid"): t for t in cur.get("tracks", [])}
    b = {t.get("uid"): t for t in want.get("tracks", [])}
    changed = {}
    for uid, t in b.items():
        if uid not in a or a[uid] is t:
            continue
        x, y = track_key(a[uid]), track_key(t)
        fields = sorted(k for k in set(x) | set(y) if x.get(k) != y.get(k))
        if fields:
            changed[uid] = fields
    return {"remove": [u for u in a if u not in b], "add": [u for u in b if u not in a], "changed": changed,
            "globals": [k for k in GLOBALS if _glob(cur, k) != _glob(want, k)],
            "order": [t.get("uid") for t in want.get("tracks", [])]}


FIELDS = {"fx": "efectos", "vol": "volumen", "pan": "paneo", "mute": "mute", "solo": "solo", "aclips": "clips", "midi": "notas",
          "roll": "notas", "pat": "patrón", "cfg": "sonido", "sends": "envíos", "trackAuto": "automatización", "name": "nombre",
          "color": "color", "path": "audio", "takes": "toma", "take": "toma", "folder": "carpeta", "frozen": "congelar", "out": "salida"}
NAMES = {"bpm": "tempo", "click": "metrónomo", "loop": "bucle", "songKey": "tonalidad", "chords": "acordes", "markers": "secciones",
         "master": "master", "master_fx": "efectos del master", "bus_fx": "efectos de la mezcla", "busPos": "nivel de la mezcla",
         "masterVersions": "masters", "versionSel": "master elegido", "master_ceiling": "techo del master", "vcas": "grupos VCA",
         "ai": "ajustes de mezcla", "hidden": "módulos", "sus": "sostenido", "midiMap": "controles MIDI", "meter": "compás"}


def describe(cur: dict, want: dict) -> str:
    """Qué se hizo, en pocas palabras: «efectos de Voz», «añadir Bajo»."""
    p = plan(cur, want)
    names = {t.get("uid"): t.get("name", "") for d in (cur, want) for t in d.get("tracks", [])}
    if p["add"] or p["remove"]:
        verb, uids = ("añadir", p["add"]) if p["add"] else ("quitar", p["remove"])
        return f"{verb} {names.get(uids[0], '')}" if len(uids) == 1 else f"{verb} {len(uids)} pistas"
    if p["changed"]:
        uid, fields = next(iter(p["changed"].items()))
        what = next((v for k, v in FIELDS.items() if k in fields), "cambio")
        return f"{what} de {names.get(uid, '')}" if len(p["changed"]) == 1 else f"{what} de {len(p['changed'])} pistas"
    return NAMES.get(p["globals"][0], "cambio") if p["globals"] else "orden de las pistas"


class History:
    def __init__(self, limit: int = LIMIT):
        self.limit = limit
        self.reset(None)

    def reset(self, doc: dict | None) -> None:
        self.undo_list: list[tuple[str, dict]] = []
        self.redo_list: list[tuple[str, dict]] = []
        self.cur = doc

    def _share(self, doc: dict) -> dict:
        if self.cur:
            old = {t.get("uid"): t for t in self.cur.get("tracks", [])}
            doc = {**doc, "tracks": [old[t["uid"]] if old.get(t.get("uid")) == t else t for t in doc.get("tracks", [])]}
        return doc

    def capture(self, doc: dict, label: str = "") -> bool:
        """Apunta el estado nuevo. True si era una edición (distinto del anterior)."""
        if self.cur is None:
            self.cur = doc
            return False
        doc = self._share(doc)
        if same(self.cur, doc):
            return False
        self.undo_list.append((label or describe(self.cur, doc), self.cur))
        del self.undo_list[:-self.limit]
        self.redo_list.clear()
        self.cur = doc
        return True

    def step(self, back: bool) -> dict | None:
        """Paso atrás o adelante: {doc, plan, label}; queda como estado actual."""
        src, dst = (self.undo_list, self.redo_list) if back else (self.redo_list, self.undo_list)
        if not src or self.cur is None:
            return None
        label, want = src.pop()
        dst.append((label, self.cur))
        out = {"doc": want, "plan": plan(self.cur, want), "label": label}
        self.cur = want
        return out

    def settle(self, doc: dict) -> None:
        """Tras aplicar un paso, el estado real del motor (redondeos incluidos) pasa a ser el actual."""
        self.cur = self._share(doc)

    def remap(self, uids: dict[str, str]) -> None:
        """Las pistas que vuelven tienen uid nuevo: se cambia en todo el historial."""
        uids = {k: v for k, v in uids.items() if k != v}
        if not uids:
            return
        self.undo_list = [(lb, _remap(d, uids)) for lb, d in self.undo_list]
        self.redo_list = [(lb, _remap(d, uids)) for lb, d in self.redo_list]
        if self.cur:
            self.cur = _remap(self.cur, uids)

    def state(self) -> dict:
        return {"undo": len(self.undo_list), "redo": len(self.redo_list),
                "undoLabel": self.undo_list[-1][0] if self.undo_list else "",
                "redoLabel": self.redo_list[-1][0] if self.redo_list else ""}


def _remap(doc: dict, m: dict[str, str]) -> dict:
    def g(u):
        return m.get(u, u)

    def chain(fx_list):
        return [{**fx, "keyFrom": g(fx["keyFrom"])} if fx.get("keyFrom") else fx for fx in fx_list or []]
    tracks = []
    for t in doc.get("tracks", []):
        t = {**t, "uid": g(t.get("uid", ""))}
        if t.get("folder"):
            t["folder"] = g(t["folder"])
        if t.get("sends"):
            t["sends"] = [{**s, "to": g(s.get("to", ""))} for s in t["sends"]]
        if t.get("fx"):
            t["fx"] = chain(t["fx"])
        tracks.append(t)
    if doc.get("midiMap"):
        doc = {**doc, "midiMap": [{**x, "to": {**x["to"], "uid": g(x["to"]["uid"])}} if x.get("to", {}).get("uid") else x
                                  for x in doc["midiMap"]]}
    return {**doc, "tracks": tracks, "master_fx": chain(doc.get("master_fx")), "bus_fx": chain(doc.get("bus_fx")),
            "vcas": [{**v, "members": [g(u) for u in v.get("members", [])]} for v in doc.get("vcas") or []]}
