"""Proceso de tests/test_historial.py: la ventana real con un proyecto completo.
  deshacer  → una operación de cada tipo, deshecha y rehecha; y guardar → abrir → comparar
  caer      → hace la canción, espera la copia automática y se mata a sí mismo
  recuperar → otra sesión: encuentra la copia, la recupera y la compara"""
import json
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
mode, folder = sys.argv[1], Path(sys.argv[2])
out = {}

import song_factory as F                                            # noqa: E402
from PySide6.QtQuick import QQuickWindow                             # noqa: E402,F401
from PySide6.QtWidgets import QApplication                          # noqa: E402
from allforone import history, recovery                             # noqa: E402
from allforone.engine_host import EngineHost                        # noqa: E402
from allforone.native_ui import build_native_window                 # noqa: E402

app = QApplication([])
host = EngineHost.create()
engine, window, bridge = build_native_window(host)
window.show()

from PySide6.QtQml import QQmlEngine, QQmlExpression                # noqa: E402


def wait(s):
    t = time.monotonic() + s
    while time.monotonic() < t:
        app.processEvents()
        time.sleep(0.01)


def ev(expr):
    e = QQmlExpression(QQmlEngine.contextForObject(window), window, f"JSON.stringify(({expr}) ?? null)")
    v = e.evaluate()
    if e.hasError():
        raise RuntimeError(expr + ": " + e.error().toString())
    return json.loads((v[0] if isinstance(v, tuple) else v) or "null")


def flush():
    wait(0.05)
    ev("history.flush()")


def doc():
    return bridge._collect(json.dumps(ev("history.doc()")))


def norm(d):
    """El documento sin lo que cambia al recrear pistas (ids): las referencias, por su posición."""
    pos = {t["uid"]: i for i, t in enumerate(d["tracks"])}
    d = history._remap(d, {u: f"#{i}" for u, i in pos.items()})

    def r(x):
        if isinstance(x, float):
            return round(x, 3)
        if isinstance(x, dict):
            return {k: r(v) for k, v in x.items()}
        return [r(v) for v in x] if isinstance(x, (list, tuple)) else x
    return r({"tracks": [history.track_key(t) for t in d["tracks"]], **{k: history._glob(d, k) for k in history.GLOBALS}})


def diff(a, b, path=""):
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return [] if abs(a - b) < 2e-3 else [f"{path}: {a} / {b}"]
    if type(a) is not type(b):
        return [f"{path}: {str(a)[:60]} / {str(b)[:60]}"]
    if isinstance(a, dict):
        return [x for k in sorted(set(a) | set(b)) for x in diff(a.get(k), b.get(k), f"{path}.{k}")]
    if isinstance(a, list):
        if len(a) != len(b):
            return [f"{path}: {len(a)} / {len(b)}"]
        return [x for i, (p, q) in enumerate(zip(a, b)) for x in diff(p, q, f"{path}[{i}]")]
    return [] if a == b else [f"{path}: {a} / {b}"]


def song():
    """Batería, bajo y acordes del tutorial, stems de una canción sintética cantada, bus de reverb y efectos."""
    ev("project.newLoose()")
    ev("applyTempo(92)")
    for k in ("bateria", "bajo", "acordes", "secciones"):
        ev(f"tutorial.doStep('{k}')")
    F.write_song(sorted(F.GENRES)[0], folder / "stems")
    stems = sorted((folder / "stems").rglob("*.wav"))[:4]
    for p in stems:
        ev(f"addTrack(call('addAudioPath', {json.dumps(str(p))}, {json.dumps(p.stem)}).track)")
    ev("layoutCommand('aux', ['Reverb', tracks[0].id, -12], null)")
    ids = ev("tracks.map(t => [t.uid, t.id, t.type, t.name])")
    a = next(i for i in ids if i[2] == "audio")
    for key in ("eq", "compressor", "space"):
        r = ev(f"call('fxAdd', {a[1]}, '{key}', -1)")
        if not r["ok"]:
            raise RuntimeError(key + ": " + r["error"])
    ev("call('fxAdd', 0, 'limiter', -1)")
    wait(0.3)
    flush()
    return ids


def undo_all():
    ids = song()
    q = json.dumps
    audio = [i for i in ids if i[2] == "audio"]
    au, au2 = audio[0], audio[1]
    inst = next(i for i in ids if i[2] == "inst")
    drum = next(i for i in ids if i[2] == "drum")
    aux = next(i for i in ids if i[2] == "aux")

    def at(i):                           # por posición: los uid cambian cuando la pista vuelve
        return f"tracks[{ids.index(i)}]"

    def uid(i):
        return at(i) + ".uid"

    def fx(i, n):
        return f"call('fxList', {at(i)}.id).chain[{n}].id"

    def comp(i):
        return f"call('fxList', {at(i)}.id).chain.filter(e => e.key === 'compressor')[0].id"

    def rep(i, ch):
        return f"seq.replace({uid(i)}, {ch})"

    def clip(i, rest):
        return f"arrangeView.edit({uid(i)}, Object.assign({{clip: {at(i)}.aclips[0].id}}, {rest}))"

    p0 = next(d for d in host.effect_catalog() if d["key"] == "compressor")["params"][0]
    mid = (p0["min"] + p0["max"]) / 2
    ops = [
        ("fader", f"setTrackMixUid({uid(au)}, 40, 50)"),
        ("paneo", f"setTrackMixUid({uid(au)}, 40, 20)"),
        ("mute", rep(au, "{mute: true}")),
        ("nombre", rep(au, "{name: 'Otra'}")),
        ("color", rep(au, "{color: '#aa5500'}")),
        ("efecto nuevo", f"call('fxAdd', {at(au)}.id, 'delay', 1)"),
        ("parámetro", f"call('fxParam', {comp(au)}, {q(p0['id'])}, {mid})"),
        ("puentear", f"call('fxEnable', {fx(au, 0)}, false)"),
        ("automatizar efecto", f"call('fxSetAutomation', {comp(au)}, {q(p0['id'])}, JSON.stringify([[0, {p0['min']}], [2, {p0['max']}]]))"),
        ("mover efecto", f"call('fxMove', {fx(au, 0)}, 2, {at(au)}.id)"),
        ("quitar efecto", f"call('fxRemove', {fx(au, 0)}, {at(au)}.id)"),
        ("cadena lateral", f"call('fxSidechain', {comp(au)}, {at(au2)}.id)"),
        ("cortar", clip(au, "{op: 'split', at: 2}")),
        ("fundido", clip(au, "{op: 'fades', 'in': 0.2, out: 0.1}")),
        ("estirar", clip(au, "{op: 'stretch', speed: 1.1, semitones: 3}")),
        ("borrar un clip", clip(au, "{op: 'remove'}")),
        ("borrar el último clip", clip(au, "{op: 'remove'}")),
        ("automatizar fader", f"call('trackAutoSet', {at(au2)}.id, 'volume', '[[0,-6],[3,0]]')"),
        ("notas", f"seq.setMidi({uid(inst)}, [[0, 1, 60, 100], [1, 1, 64, 90]])"),
        ("sonido", f"({rep(inst, '{cfg: Object.assign({}, ' + at(inst) + '.cfg, {bri: 81})}')}, seq.update({uid(inst)}))"),
        ("patrón", f"({rep(drum, '{midi: null, pat: {' + chr(39) + '0-3' + chr(39) + ': 1}}')}, seq.update({uid(drum)}))"),
        ("envío", f"call('sendSet', {at(au2)}.id, {at(aux)}.id, -6, true)"),
        ("carpeta", rep(au2, "{folder: " + uid(au) + "}")),
        ("congelar", f"(call('trackFreeze', {at(inst)}.id, true), {rep(inst, '{frozen: true}')})"),
        ("descongelar", f"(call('trackFreeze', {at(inst)}.id, false), {rep(inst, '{frozen: false}')})"),
        ("tempo", "applyTempo(101)"),
        ("tonalidad", "setSongKey('D', 'Menor natural', false)"),
        ("secciones", "setSongInfo(chords, [{start: 0, end: 4, label: 'Uno'}], null)"),
        ("bucle", "setLoop(true, 1, 5)"),
        ("master", "setMaster(55)"),
        ("techo", "call('setMasterCeiling', -2)"),
        ("efecto del master", "call('fxAdd', 0, 'eq', 0)"),
        ("VCA", f"setVcaMembers(addVca('Voces').id, [{at(au2)}.id])"),
        ("quitar la pista que escucha otra", f"removeTrackAt({ids.index(au2)})"),
        ("quitar el bus", f"removeTrackAt({ids.index(aux) - 1})"),
        ("quitar el instrumento", f"removeTrackAt({ids.index(inst)})"),
        ("pista nueva", "seq.addTrack('inst')"),
    ]
    start, bad = norm(doc()), []
    for name, e in ops:
        before, n = norm(doc()), ev("history.undoCount")
        try:
            r = ev(e)
        except RuntimeError as exc:
            bad.append([name, "error", str(exc)])
            continue
        if isinstance(r, dict) and r.get("ok") is False:
            bad.append([name, "falló", r.get("error")])
            continue
        flush()
        after, label = norm(doc()), ev("history.undoLabel")
        if ev("history.undoCount") != n + 1 or not diff(before, after):
            bad.append([name, "pasos", ev("history.undoCount") - n, diff(before, after)[:3], label])
        ev("history.undo()")
        d1 = diff(before, norm(doc()))
        wait(0.45)                       # lo aplicado no cuenta como edición nueva
        extra = ev("history.undoCount") - n
        ev("history.redo()")
        d2 = diff(after, norm(doc()))
        if d1 or d2 or extra:
            bad.append([name, "deshacer", d1[:4], "rehacer", d2[:4], "pasos de más", extra, label])
        print(name, "|", label, "|", "mal" if bad and bad[-1][0] == name else "bien", flush=True)
    end, k = norm(doc()), 0
    while diff(start, norm(doc())) and ev("history.undoCount") and k < 80:
        ev("history.undo()")
        k += 1
    out["al principio"] = diff(start, norm(doc()))[:6]
    while ev("history.redoCount"):
        ev("history.redo()")
    out["al final"] = diff(end, norm(doc()))[:6]
    out["pasos"], out["ops"], out["mal"] = k, len(ops), bad
    f = folder / "ida.afo"               # ida y vuelta
    ev(f"projectCommand('save', {q(str(f))})")
    saved = norm(doc())
    ev("project.newLoose()")
    ev(f"projectCommand('open', {q(str(f))})")
    wait(0.5)
    out["ida y vuelta"] = diff(saved, norm(doc()))[:8]
    t = time.perf_counter()
    doc()
    out["ms"] = round(1000 * (time.perf_counter() - t))


def recover():
    items = json.loads(bridge.recoveryList())["items"]
    out["copias"] = len(items)
    from PySide6.QtCore import QObject
    ev("layoutCommand('view', 'home', null)")
    ev("homeCommand('show', null, null)")
    wait(0.5)
    bar = window.findChild(QObject, "recoverBar")
    out["barra"] = bool(bar and bar.property("visible"))
    window.grabWindow().save(str(folder / "inicio.png"))
    out["abierta"] = ev(f"project.recover({json.dumps(items[0]['path'])})") if items else False
    wait(0.5)
    out["diferencias"] = diff(json.loads((folder / "antes.json").read_text(encoding="utf-8")), norm(doc()))[:8]
    out["nombre"], out["sucio"] = ev("project.name"), ev("dirty")
    ev(f"projectCommand('save', {json.dumps(str(folder / 'guardada.afo'))})")
    out["quedan"] = len(list(recovery.folder().glob("*.afo")))
    out["papelera"] = len(list((recovery.folder() / ".papelera").glob("*.afo")))


wait(1.0)
if mode == "deshacer":
    undo_all()
elif mode == "caer":
    recovery.EVERY = 0.5
    song()
    ev("project.name = 'Mi canción'")
    ev("applyTempo(93)")
    flush()
    wait(1.5)
    (folder / "antes.json").write_text(json.dumps(norm(doc())), encoding="utf-8")
    os.kill(os.getpid(), 9)              # se cae sin guardar
else:
    recover()
(folder / f"{mode}.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
sys.stdout.flush()
os._exit(0)
