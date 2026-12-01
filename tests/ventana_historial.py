"""Proceso de tests/test_historial.py: la ventana real con un proyecto completo.
  deshacer  → una operación de cada tipo, deshecha y rehecha; y guardar → abrir → comparar
  caer      → hace la canción, espera la copia automática y se mata a sí mismo
  viajar, llegar → copia con todo, originales movidos: se abre la copia; y el original busca lo que falta
  lecciones → cada lección del tutorial: se prueba, suena, se quita y el proyecto vuelve a como estaba
  accesible → lector de pantalla (árbol de accesibilidad) y teclado en todas las vistas
  atajos → cada tecla anunciada existe; cambiarlas, choques y volver a las de fábrica
  midi → perillas del controlador: aprender, sin saltos, efectos, órdenes, guardar y abrir; y la salida de una pista
  escala → la ventana a la escala de Windows de QT_SCALE_FACTOR, en pantallas completas (AFO_TAMANOS)
  ableton → canción completa exportada para Ableton Live y abierta otra vez desde el .als: pistas y sonido
  nube → canción completa subida como versión a una carpeta sincronizada y abierta desde ella
  aspecto → luz, color y fondo: matices de la imagen, escenas, tema guardado y cargado; perillas por grupos
  web → capturas reales para la página (web/img): el mismo proyecto sonando en varios aspectos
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
    F.write_song(sorted(F.GENRES)[int(os.environ.get("AFO_GENERO", "0"))], folder / "stems")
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
        ("compás", "setMeter(3)"),
        ("controles MIDI", "(midiMap.set([{ch: 1, cc: 7, to: {kind: 'master'}}]), markDirty())"),
        ("salida de una pista", f"setTrackOut({uid(au)}, 'Otra 3/4')"),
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


def names(d):                            # dónde está cada archivo no cuenta; cuál es, sí
    import ntpath
    from allforone import project
    return project.swap_media(d, {p: ntpath.basename(p) for p in project.media_paths(d)})


def travel():
    import numpy as np
    import soundfile as sf
    ids = song()
    media = folder / "fuera"
    media.mkdir()
    t = np.arange(24000) / 48000
    rng = np.random.default_rng(3)
    sf.write(str(media / "sala.wav"), rng.standard_normal((24000, 2)) * np.exp(-9 * t)[:, None] * 0.2, 48000)
    sf.write(str(media / "caja.wav"), rng.standard_normal(9000) * np.exp(-30 * t[:9000]) * 0.5, 48000)
    sf.write(str(media / "refer.wav"), np.sin(700 * t) * 0.2, 48000)
    au = [i for i in ids if i[2] == "audio"]
    drum = next(i for i in ids if i[2] == "drum")
    for tid, key, f in ((au[0][1], "convolution", "sala"), (0, "reference", "refer")):
        ev(f"call('fxAdd', {tid}, '{key}', -1)")
        e = ev(f"call('fxList', {tid}).chain.filter(e => e.key === '{key}')[0].id")
        r = ev(f"call('fxSetFile', {e}, {json.dumps(str(media / (f + '.wav')))})")
        assert r["ok"], r
    ev(f"seq.replace('{drum[0]}', {{cfg: Object.assign({{}}, seq.trackOf('{drum[0]}').cfg, {{smp: ['', {json.dumps(str(media / 'caja.wav'))}]}})}})")
    ev(f"seq.update('{drum[0]}')")
    ev("project.name = 'Viaje'")
    flush()
    was = names(norm(doc()))
    f = folder / "original" / "Viaje.afo"
    f.parent.mkdir()
    ev(f"projectCommand('save', {json.dumps(str(f))})")
    (folder / "usb").mkdir()
    ev(f"project.pack({json.dumps(str(folder / 'usb'))})")
    for _ in range(300):
        wait(0.1)
        if not ev("project.packing"):
            break
    p = ev("project.lastPack")
    out["copia"], text = {k: p.get(k) for k in ("ok", "files", "missing", "plugins")}, Path(p["path"]).read_text(encoding="utf-8")
    out["privado"] = str(folder).replace("\\", "\\\\") in text or "Users" in text
    out["path"], out["was"] = p["path"], was
    (folder / "viaje.json").write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")


def arrive():                            # otro proceso: el motor del primero tenía abiertos los archivos
    out.update(json.loads((folder / "viaje.json").read_text(encoding="utf-8")))
    was, p, f, media = out.pop("was"), {"path": out.pop("path")}, folder / "original" / "Viaje.afo", folder / "fuera"
    (folder / "usb").rename(folder / "otro equipo")
    (folder / "stems").rename(folder / "disco viejo")
    media.rename(folder / "disco viejo" / "sonidos")
    q = folder / "otro equipo" / Path(p["path"]).relative_to(folder / "usb")
    ev(f"project.open({json.dumps(str(q))})")
    wait(0.8)
    out["faltan en la copia"] = ev("project.missingFiles.length")
    out["copia igual"] = diff(was, names(norm(doc())))[:8]
    ev(f"project.open({json.dumps(str(f))})")
    wait(0.8)
    out["faltan"], out["aviso"], out["perdidas"] = ev("project.missingFiles.length"), ev("missingBox.opened"), ev("project.lost.length")
    window.grabWindow().save(str(folder / "faltan.png"))
    ev("project.save(false)")             # guardar sin ellos no los pierde
    ev(f"project.open({json.dumps(str(f))})")
    out["siguen"] = ev("project.lost.length")
    out["nada"] = ev(f"project.find({json.dumps(str(folder / 'original'))})")
    out["encontrados"] = ev(f"project.find({json.dumps(str(folder / 'disco viejo'))})")
    wait(0.8)
    out["quedan"], out["cerrado"] = ev("project.missingFiles.length"), not ev("missingBox.opened")
    out["original igual"] = diff(was, names(norm(doc())))[:8]


def bands(path):
    """Nivel (dB) de toda la mezcla y de sus graves, medios y agudos."""
    import numpy as np
    import soundfile as sf
    y, sr = sf.read(str(path), always_2d=True)
    p = np.abs(np.fft.rfft(y.mean(axis=1))) ** 2
    f = np.fft.rfftfreq(len(y), 1 / sr)
    return [round(10 * np.log10(p[(f >= a) & (f < b)].sum() / len(y) ** 2 + 1e-15), 2) for a, b in ((20, 20000), (20, 200), (200, 2000), (2000, 16000))]


def ableton():
    ids = song()
    au = [i for i in ids if i[2] == "audio"]
    inst = next(i for i in ids if i[2] == "inst")
    ev(f"call('fxAdd', {au[1][1]}, 'delay', -1)")
    ev(f"call('fxAdd', {au[2][1]}, 'bitcrusher', -1)")                      # sin equivalente: sale grabada
    ev(f"call('fxAdd', {inst[1]}, 'gain', -1)")
    ev("call('fxAdd', 0, 'eq', 0)")
    ev(f"setTrackMixUid('{au[0][0]}', 55, 20)")
    ev(f"call('trackAutoSet', {au[1][1]}, 'volume', JSON.stringify([[0, 0], [3, -12], [6, 0]]))")
    c = ev(f"call('clipList', {au[0][1]}).clips[0]")
    ev(f"call('clipEdit', {au[0][1]}, JSON.stringify({{op: 'split', clip: {c['id']}, at: 2.5}}))")
    ev("setLoop(true, 2, 6, true)")
    flush()
    ev("project.name = 'Ida y vuelta'")
    d0 = doc()
    eng = host.engine
    assert eng.render_to_wav(str(folder / "antes.wav"))
    ev(f"project.exportAls({json.dumps(str(folder))})")
    for _ in range(300):
        wait(0.1)
        if not ev("project.packing"):
            break
    r = ev("project.lastAls")
    assert r["ok"], r
    out["salida"] = {k: r[k] for k in ("files", "devices", "printed", "missing", "notes")}
    out["informe de salida"] = ev("abletonBox.opened") and ev("abletonBox.rows.length")
    wait(0.3)
    window.grabWindow().save(str(folder / "salida.png"))
    ev("abletonBox.close()")
    out["sigue igual"] = diff(norm(d0), norm(doc()))[:5]
    n0 = json.dumps([[t["name"], t["type"], t.get("mute"), [f["key"] for f in t.get("fx") or []]] for t in d0["tracks"]])
    out["abre"] = ev(f"project.open({json.dumps(r['path'])})")
    wait(1.2)
    d1 = doc()
    out["antes"], out["despues"] = json.loads(n0), [[t["name"], t["type"], t.get("mute"), [f["key"] for f in t.get("fx") or []]] for t in d1["tracks"]]
    out["sin guardar"] = [ev("project.file"), ev("dirty"), ev("project.name"), ev("abletonBox.opened")]
    out["bucle"], out["bpm"] = d1["loop"], d1["bpm"]
    out["secciones"] = [[m["label"] for m in d["markers"]] for d in (d0, d1)]
    out["notas"] = [sum(len(t.get("midi") or []) for t in d["tracks"] if t["type"] == "inst") for d in (d0, d1)]
    out["envios"] = [sorted(round(s["db"], 1) for t in d["tracks"] if not t.get("mute") for s in t.get("sends") or []) for d in (d0, d1)]
    wait(0.3)
    window.grabWindow().save(str(folder / "entrada.png"))
    ev("abletonBox.close()")
    assert eng.render_to_wav(str(folder / "despues.wav"))
    out["nivel"] = [bands(folder / "antes.wav"), bands(folder / "despues.wav")]
    ev(f"projectCommand('save', {json.dumps(str(folder / 'vuelta.afo'))})")
    out["guardado"] = (folder / "vuelta.afo").is_file()


def cloud_trip():
    song()
    ev("project.name = 'Compartida'")
    flush()
    nube = folder / "Servicio"
    nube.mkdir()
    was = names(norm(doc()))
    assert host.engine.render_to_wav(str(folder / "antes.wav"))
    r = ev(f"call('cloudAddPlace', {json.dumps(str(nube))})")
    assert r["ok"], r
    ev("cloudView.open()")
    wait(1)

    def push(note):
        assert ev(f"cloudView.push({json.dumps(note)})")
        for _ in range(300):
            wait(0.1)
            if not ev("cloudView.busy"):
                break
        wait(1)
        return ev("cloudView.projects")
    ps = push("Primera versión completa")
    out["subida"] = {"n": ps[0]["versions"][0]["n"], "missing": []}
    ps = push("Otra")
    out["segunda"], out["lista"] = ps[0]["versions"][0]["n"], [v["n"] for v in ps[0]["versions"]]
    window.grabWindow().save(str(folder / "nube.png"))
    ev("project.newLoose()")
    ev(f"cloudView.get({json.dumps(ps[0]['versions'][1]['path'])})")
    for _ in range(300):
        wait(0.1)
        if ev("project.file"):
            break
    wait(1)
    out["igual"] = diff(was, names(norm(doc())))[:6]
    assert host.engine.render_to_wav(str(folder / "despues.wav"))
    out["nivel"] = [bands(folder / "antes.wav"), bands(folder / "despues.wav")]
    out["origen"] = ev("project.cloud.rev") == ps[0]["versions"][1]["rev"]


def lessons_all():
    """Todo el tutorial sobre una canción completa, sin altavoces (master a cero): nivel de la pista que se prueba."""
    ids = song()
    voz = next(i for i in ids if i[2] == "audio")
    ev(f"seq.replace('{voz[0]}', {{gen: {{kind: 'part', cfg: {{part: 'Voz cantada'}}}}}})")
    ev("setMaster(0)")
    ev("lessons.load() && tutorial.load()")
    for s in ("lead", "pad", "chords"):
        ev(f"lessons.source('{s}')")
    ev("setLoop(true, 1, 3, true)")
    flush()
    was, out["lecciones"], out["mal"], out["sin control"], out["mudos"] = norm(doc()), 0, [], [], []
    loop = ev("loop")
    for c in ev("lessons.chapters.map(c => [c.id, c.lessons])"):
        for x in c[1]:
            out["lecciones"] += 1
            ev(f"(lessons.chapter = {json.dumps(c[0])})")
            if x["kind"] == "flow":
                ev(f"lessons.showIt({json.dumps(x)})")
                wait(0.15)
                if x["show"] and not ev(f"!!findNamed(contentItem, {json.dumps(x['show'])})"):
                    out["sin control"].append(x["id"])
                ev("closeOverlays()") if ev("typeof closeOverlays === 'function'") else None
                continue
            if not ev(f"lessons.tryIt({json.dumps(x)})"):
                out["mal"].append(f"{x['id']}: no se probó")
                continue
            peak, t = -100.0, time.monotonic()
            tid = ev("lessons.trying.track")
            while time.monotonic() - t < 2.5 and peak < -50:
                wait(0.1)
                peak = max(peak, ev("Math.max.apply(null, tracks.map(t => trackLevel(t.id)))") if tid == 0 else ev(f"trackLevel({tid})"))
            if peak < -50:
                out["mudos"].append(f"{x['id']} {peak:.0f}")
            if x["kind"] == "fx":
                ev("lessons.toggle()")
                wait(0.1)
                if ev("lessons.trying.on"):
                    out["mal"].append(f"{x['id']}: no se quita al comparar")
            ev("lessons.stopTry(false)")
            wait(0.1)
            d = diff(was, norm(doc()))
            if d or ev("playing") or ev("loop") != loop or ev("tracks.some(t => !!t.solo)"):
                out["mal"].append(f"{x['id']}: {d[:2]} {ev('loop')} {ev('playing')}")
                was = norm(doc())
    ev("lessons.judge('fx.eq', 1, '')")
    ev("lessons.judge('fx.space', 0, 'suena metálica')")
    r = ev(f"call('lessonReport', JSON.stringify(seq.insts), {json.dumps(str(folder / 'lista.md'))})")
    out["lista"] = (folder / "lista.md").read_text(encoding="utf-8")[:400] if r["ok"] else r["error"]
    ev("lessons.chapter = 'fx:Voz profesional'")
    ev("goTo('learn')")
    wait(0.5)
    window.grabWindow().save(str(folder / "lecciones.png"))


def accessible():
    """Lo que ve un lector de pantalla en cada vista: controles con nombre, pulsables; y Tab por los controles."""
    from PySide6.QtCore import Qt
    from PySide6.QtGui import QAccessible
    from PySide6.QtTest import QTest
    R = QAccessible.Role
    roles = {R.PushButton: "botón", R.Button: "botón", R.Slider: "deslizador", R.Dial: "perilla", R.ComboBox: "lista", R.CheckBox: "casilla",
             R.PageTab: "pestaña", R.ListItem: "elemento", R.RadioButton: "opción", R.ButtonMenu: "menú", R.MenuItem: "orden"}
    QAccessible.setActive(True)
    song()

    def walk():
        seen, todo = [], [QAccessible.queryAccessibleInterface(window)]
        while todo:
            i = todo.pop()
            if i is None or not i.isValid():
                continue
            seen.append(i)
            todo += [i.child(k) for k in range(i.childCount())]
        return seen

    def look(where):
        wait(0.4)
        bare, kinds = [], {}
        for i in walk():
            k = roles.get(i.role())
            if not k or i.state().invisible:
                continue
            kinds[k] = kinds.get(k, 0) + 1
            if not i.text(QAccessible.Text.Name).strip():
                o = i.object()
                bare.append(f"{k} {o.metaObject().className()} {o.objectName()}")
        out["vistas"][where] = kinds
        out["sin nombre"] += [f"{where}: {b}" for b in bare]

    out["vistas"], out["sin nombre"] = {}, []
    ev("view = 'home'")
    look("Inicio")
    for v in ("arrange", "mixer"):
        ev(f"view = '{v}'")
        for z in ("navZ", "inspZ", "detZ"):
            for t in ev(f"{z}.tabs.map(t => t[0])"):
                ev(f"{z}.folded = false")
                ev(f"{z}.current = '{t}'")
                if v == "arrange":
                    look(f"Arreglo · {t}")
        if v == "mixer":
            look("Mezclador")
    # pulsar desde el lector de pantalla: el silencio de una pista, y subir un fader
    tid = ev("tracks.filter(t => t.type === 'audio')[0].id")
    hit = next((i for i in walk() if i.role() in (R.PushButton, R.Button) and i.text(QAccessible.Text.Name).lower().startswith("silenci")), None)
    out["silencio"] = hit.text(QAccessible.Text.Name) if hit else None
    if hit:
        was = ev("tracks.map(t => !!t.mute)")
        hit.actionInterface().doAction("Press")
        wait(0.3)
        out["pulsa"] = ev("tracks.map(t => !!t.mute)") != was
        hit.actionInterface().doAction("Press")
        wait(0.3)
    sl = next((i for i in walk() if i.role() == R.Slider and i.valueInterface()), None)
    out["deslizador"] = [sl.text(QAccessible.Text.Name), sl.valueInterface().currentValue(), sl.valueInterface().maximumValue()] if sl else None
    # Tab: de fábrica cambia de vista; con la orden, recorre los controles
    window.requestActivate()
    wait(0.3)
    ev("contentItem.forceActiveFocus()")
    v0 = ev("view")
    QTest.keyClick(window, Qt.Key_Tab)
    wait(0.2)
    out["tab de fábrica"] = ev("view") != v0
    ev("runAction('view.tabFocus')")
    v0, names = ev("view"), []
    for _ in range(60):
        QTest.keyClick(window, Qt.Key_Tab)
        wait(0.02)
        f = window.activeFocusItem()
        i = QAccessible.queryAccessibleInterface(f) if f else None
        names.append(i.text(QAccessible.Text.Name) if i else "")
    out["tab"], out["misma vista"] = names, ev("view") == v0
    f = next((i for i in walk() if i.text(QAccessible.Text.Name) == "Menú Archivo"), None)
    if f:
        f.object().forceActiveFocus()
        QTest.keyClick(window, Qt.Key_Return)
        wait(0.4)
        i = QAccessible.queryAccessibleInterface(window.activeFocusItem())
        out["menú"] = i.text(QAccessible.Text.Name) if i else ""
        QTest.keyClick(window, Qt.Key_Down)
        wait(0.1)
        i = QAccessible.queryAccessibleInterface(window.activeFocusItem())
        out["menú abajo"] = i.text(QAccessible.Text.Name) if i else ""


def controls():
    """Lo que manda un controlador (entra por el mismo sitio que el de verdad) mueve lo aprendido."""
    ids = song()
    q = json.dumps
    a = next(i for i in ids if i[2] == "audio")
    b = [i for i in ids if i[2] == "audio"][1]

    def cc(control, *values, ch=1):
        for v in values:
            host.engine.inject_midi_cc(ch, control, v)
            wait(0.12)

    def tr(uid):
        return ev(f"tracks.filter(t => t.uid === {q(uid)})[0]")
    ev("runAction('edit.midiMap')")
    wait(0.3)
    out["paso 1"] = ev("midiMap.learning")
    ev(f"setTrackMixUid({q(a[0])}, 40, 50)")
    out["paso 2"] = ev("midiMap.name(midiMap.touched)")
    cc(21, 10)
    ev(f"setTrackMixUid({q(b[0])}, {tr(b[0]).get('vol', 70)}, 20)")
    cc(22, 10)
    ev("setMaster(60)")
    cc(23, 10)
    ev("runAction('transport.metronome')")
    ev("runAction('transport.metronome')")
    cc(40, 127)
    ev(f"rackTrack = {a[1]}")
    ev("goTo('fx')")
    wait(0.6)
    ev("rackApi.pickTarget(%d)" % a[1])
    chain = ev("rackApi.chain")
    i = next(n for n, e in enumerate(chain) if e["key"] == "compressor")
    d = next(x for x in host.effect_catalog() if x["key"] == "compressor")
    p = d["params"][0]
    ev(f"rackApi.setParamOf(rackApi.chain[{i}], 0, {(p['min'] + p['max']) / 2})")
    cc(24, 64)
    out["mapa"] = ev("midiMap.map.map(x => [x.cc, midiMap.name(x.to)])")
    window.grabWindow().save(str(folder / "controles.png"))
    ev("runAction('edit.midiMap')")
    out["aprender apagado"] = not ev("midiMap.learning")
    # sin saltos: el fader está en 40 y la perilla llega desde abajo
    ev(f"setTrackMixUid({q(a[0])}, 40, 50)")
    cc(21, 12, 20, 35)
    out["antes de alcanzarlo"] = tr(a[0])["vol"]
    cc(21, 49, 55, 90)
    out["después"] = tr(a[0])["vol"]
    out["motor dB"] = host.engine.track_volume_db(a[1]) if hasattr(host.engine, "track_volume_db") else None
    cc(22, 20, 30, 127)
    out["paneo"] = tr(b[0])["pan"]
    cc(23, 70, 77, 80, 127)
    out["master"] = ev("masterPos")
    on = ev("clickOn")
    cc(40, 0, 127, 0)
    out["orden"] = ev("clickOn") != on
    cc(40, 127, 0)
    out["orden otra vez"] = ev("clickOn") == on
    cc(24, 64, 70, 100, 127)
    fx = ev(f"call('fxList', {a[1]}).chain[{i}]")
    out["efecto"] = [round(fx["values"][0], 3), p["min"], p["max"]]
    out["otro canal no mueve"] = (cc(21, 5, 5, ch=2), tr(a[0])["vol"])[1]
    flush()
    ev("history.undo()")
    ev("history.redo()")
    n = len(ev("midiMap.map"))
    f = folder / "con_controles.afo"
    r = ev(f"call('projectSave', JSON.stringify(project.snapshot()), {q(str(f))})")
    out["guardado"] = r.get("ok")
    ev("project.newLoose()")
    out["proyecto nuevo sin controles"] = ev("midiMap.map.length") == 0
    ev(f"project.open({q(str(f))})")
    wait(0.5)
    out["abierto"] = [n, ev("midiMap.map.map(x => midiMap.name(x.to))")]
    v = ev("tracks.filter(t => t.type === 'audio')[0].vol")
    cc(21, round(v * 1.27), 60)
    out["sigue moviendo"] = [v, ev("tracks.filter(t => t.type === 'audio')[0].vol")]
    # ALFA-12: salida de una pista
    t = ev("tracks.filter(t => t.type === 'audio')[0]")
    out["otras salidas"] = host.engine.wave_outputs()
    ev(f"setTrackOut({q(t['uid'])}, 'Salida que no existe 7/8')")
    out["salida que falta"] = [host.engine.track_output(t["id"]), ev("tracks.filter(t => t.type === 'audio')[0].out"), host.engine.direct_out_tracks()]
    flush()
    ev("history.undo()")
    out["deshacer la salida"] = ev("tracks.filter(t => t.type === 'audio')[0].out || ''")
    if out["otras salidas"]:
        o = out["otras salidas"][0]
        ev(f"setTrackOut({q(t['uid'])}, {q(o)})")
        out["por otra"] = [o, host.engine.track_output(t["id"]), host.engine.direct_out_tracks() == [t["id"]]]
        ev(f"setTrackOut({q(t['uid'])}, '')")
        out["de vuelta"] = host.engine.direct_out_tracks()


def scales():
    """Sin huecos, sin cabecera cortada y con sitio para la vista principal, a esta escala."""
    song()
    out["escala"] = window.devicePixelRatio()
    out["medidos"], out["mal"] = [], {}
    for s in os.environ["AFO_TAMANOS"].split(","):
        w, h = (int(x) for x in s.split("x"))
        window.resize(w, h)
        for v in ("arrange", "mixer", "home"):
            ev(f"view = '{v}'")
            wait(0.5)
            f = ev("layoutCommand('fit', [], null)")
            W, H = int(f["w"]), int(f["h"])
            out["medidos"].append(f"{W}x{H} {v}")
            probs = [] if (W, H) == (w, h) else [f"pedido {w}x{h}"]
            if v != "home":
                body = H - f["zones"]["menus"]["h"] - f["zones"]["cabecera"]["h"] - f["zones"]["estado"]["h"]
                probs += [n for n, ok in (("huecos", f["covered"] == W * H), ("cabecera se sale", f["headerRight"] <= W),
                                          ("vista estrecha", f["mainW"] >= 0.4 * W), ("vista baja", f["mainH"] >= 0.4 * body)) if not ok]
            if probs:
                out["mal"][f"{W}x{H} {v}"] = [probs, {k: f[k] for k in ("covered", "headerRight", "mainW", "mainH")}]
            window.grabWindow().save(str(folder / f"{W}x{H}_{v}.png"))


def shortcuts():
    from PySide6.QtCore import QObject, Qt
    from PySide6.QtTest import QTest
    song()
    ev("view = 'arrange'")
    wait(0.4)
    keys = set()
    for o in window.findChildren(QObject):
        if o.metaObject().className() == "QQuickShortcut":
            for p in ("portableText",):
                keys.add(str(o.property(p)))
            for s in (o.property("sequences") or []):
                from PySide6.QtGui import QKeySequence
                keys |= {k.toString(QKeySequence.PortableText) for k in QKeySequence.keyBindings(QKeySequence.StandardKey(s))} if isinstance(s, int) else {str(s)}
    out["teclas"] = sorted(keys)
    shown = {"Espacio": "Space", "Supr": "Del", "Mayús": "Shift"}
    out["anunciadas sin tecla"] = []
    for a in ev("actionsReg.filter(x => x.keys).map(x => [x.id, x.keys])"):
        k = a[1]
        for es, en in shown.items():
            k = k.replace(es, en)
        if k not in keys:
            out["anunciadas sin tecla"].append(a)
    on = lambda: ev("clickOn")

    def press(k, mod=Qt.NoModifier):
        QTest.keyClick(window, k, mod)
        wait(0.2)
    c0 = on()
    press(Qt.Key_C)
    out["C de fábrica"] = on() != c0
    ev("runAction('edit.keys')")
    wait(0.5)
    box = window.findChild(QObject, "keysBox")
    ev("keysBox.grab('transport.metronome')")
    wait(0.2)
    press(Qt.Key_L)
    out["choque"] = box.property("clash")
    press(Qt.Key_M, Qt.ControlModifier | Qt.ShiftModifier)
    out["cogidas"] = [box.property("grabbing"), ev("actionsReg.filter(x => x.id === 'transport.metronome')[0].keys")]
    window.grabWindow().save(str(folder / "atajos.png"))
    ev("keysBox.close()")
    wait(0.5)
    c0 = on()
    press(Qt.Key_C)
    out["C ya no"] = on() == c0
    press(Qt.Key_M, Qt.ControlModifier | Qt.ShiftModifier)
    out["las nuevas sí"] = on() != c0
    out["guardadas"] = json.loads(ev("layoutStore.load()"))["keys"]
    ev("setKey('transport.metronome', null)")
    wait(0.2)
    c0 = on()
    press(Qt.Key_C)
    out["de fábrica otra vez"] = on() != c0
    ev("runAction('view.mixer')")
    press(Qt.Key_F5)
    out["F5"] = ev("view")


wait(1.0)
def aspecto():
    """ASP-01 con un proyecto completo: cada combinación de luz, color y fondo se lee; los colores salen del fondo."""
    import numpy as np
    from PySide6.QtGui import QImage
    from allforone import paths, themes
    paths.app_root = lambda: folder                # los temas guardados van a la carpeta de la prueba
    import shutil
    for n in themes.FAMILY:
        shutil.copytree(Path(__file__).resolve().parents[1] / "templates" / n, folder / "templates" / n, dirs_exist_ok=True)
    window.resize(1600, 900)
    ids = song()
    au = next(i for i in ids if i[2] == "audio")
    q = json.dumps

    def shot(name):
        wait(0.5)
        window.grabWindow().save(str(folder / f"{name}.png"))

    def lum(c):
        v = [int(c[-6:][k:k + 2], 16) / 255 for k in (0, 2, 4)]
        v = [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in v]
        return 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2]

    def low():
        out = []
        for what, a, b in ev("layoutCommand('contrast', null, null)"):
            x, y = lum(a), lum(b)
            if (max(x, y) + 0.05) / (min(x, y) + 0.05) < 4.5:
                out.append([what, a, b])
        return out
    a = np.zeros((900, 1600, 4), np.uint8)
    a[..., 3] = 255
    a[:, :1100, :3] = (190, 70, 30)                # naranja con una franja turquesa
    a[:, 1100:, :3] = (20, 130, 140)
    QImage(a.tobytes(), 1600, 900, 6400, QImage.Format.Format_RGBA8888).copy().save(str(folder / "atardecer.png"))
    ev(f"layoutCommand('select', tracks.findIndex(t => t.id === {au[1]}), null)")
    ev("layoutCommand('goto', 'fx', null)")
    shot("fabrica")
    res = {"low": {}}
    ev("layoutCommand('backdrop', 'none', null)")
    ev("layoutCommand('backdrop', 'look', {hue: -1, auto: false})")
    fab = ev("String(Theme.accent)")
    for light in themes.FAMILY:
        ev(f"setTheme('{light}')")
        for hue in (30, 150, 260):
            ev(f"layoutCommand('backdrop', 'look', {{hue: {hue}, auto: false}})")
            res["low"][f"{light}{hue}"] = low()
        shot(f"color_{light}")
    ev("setTheme('Oscuro')")
    res["scenes"] = {}
    for kind in ("montanas", "ciudad", "ondas"):
        s = ev(f"layoutCommand('backdrop', 'scene', '{kind}')")
        res["scenes"][kind] = [len(s["state"]["layers"]), s["visible"], s["state"]["scene"], low()]
        shot(f"escena_{kind}")
    d0 = ev("backdrop.dir")
    ev("layoutCommand('backdrop', 'look', {hue: 150, auto: false})")
    res["repaint"] = d0 != ev("backdrop.dir")
    ev("layoutCommand('view', 'home', null)")
    shot("escena_inicio")
    ev("layoutCommand('view', 'arrange', null)")
    im = ev(f"layoutCommand('backdrop', 'image', {q(str(folder / 'atardecer.png'))})")
    res["image"] = [im["state"]["hues"], im["look"], im["accent"], fab, low()]
    ev("setBackdrop({atten: 30})")
    shot("imagen")
    ev("layoutCommand('run', 'view.backdrop', null)")
    shot("cuadro")
    ev("layoutCommand('backdrop', 'close', null)")
    for light in ("Grafito", "Claro"):
        ev(f"setTheme('{light}')")
        res["low"]["imagen" + light] = low()
        shot(f"imagen_{light}")
    acc = ev("String(Theme.accent)")
    res["saved"] = ev("saveTheme('Atardecer')")
    res["again"] = ev("saveTheme('Atardecer')")
    ev("layoutCommand('backdrop', 'none', null)")
    ev("setTheme('Oscuro')")
    ev("layoutCommand('backdrop', 'look', {hue: -1, auto: false})")
    res["factory"] = ev("String(Theme.accent)") == fab
    ev("setTheme('Atardecer')")
    res["loaded"] = [ev("String(Theme.accent)") == acc, ev("backdrop.dir"), ev("Theme.light"), ev("Theme.name")]
    res["themes"] = ev("themes.map(t => t.name)")
    ev("layoutCommand('backdrop', 'none', null)")
    ev("setTheme('Oscuro')")
    ev("layoutCommand('backdrop', 'look', {hue: -1, auto: false})")
    ev(f"layoutCommand('select', tracks.findIndex(t => t.id === {au[1]}), null)")
    # cada tarjeta de efecto con sus perillas por grupos, en la ventana
    out["r"] = res


def web():
    window.resize(1600, 900)
    ids = song()
    piano = next(n for n, i in enumerate(ids) if i[3] == "Piano")
    for key in ("eq", "compressor", "space"):
        ev(f"call('fxAdd', {ids[piano][1]}, '{key}', -1)")
    ev("project.name = 'Balada'")
    ev(f"layoutCommand('select', {piano}, null)")
    ev("layoutCommand('goto', 'fx', null)")
    ev("layoutCommand('run', 'transport.play', null)")
    wait(12)

    def shot(name):
        wait(1)
        im = window.grabWindow()
        s = im.width() / 1600
        im.copy(0, 0, im.width(), round(868 * s)).save(str(folder / f"{name}.webp"), "WEBP", 84)      # sin la barra de estado
        im.copy(0, 0, im.width(), round(868 * s)).save(str(folder / f"{name}.png"))
    shot("arreglo-fabrica")
    for name, light, hue in (("coral", "Oscuro", 30), ("verde", "Grafito", 150), ("claro", "Claro", 260)):
        ev(f"setTheme('{light}')")
        ev(f"layoutCommand('backdrop', 'look', {{hue: {hue}, auto: false}})")
        shot("arreglo-" + name)
    ev("setTheme('Oscuro')")
    ev("layoutCommand('backdrop', 'look', {hue: 260, auto: false})")
    ev("layoutCommand('backdrop', 'scene', 'montanas')")
    shot("arreglo-fondo")
    ev("layoutCommand('backdrop', 'none', null)")
    ev("layoutCommand('backdrop', 'look', {hue: -1, auto: false})")
    ev("layoutCommand('run', 'transport.stop', null)")
    out["r"] = True


if mode == "atajos":
    shortcuts()
elif mode == "escala":
    scales()
elif mode == "midi":
    controls()
elif mode == "accesible":
    accessible()
elif mode == "deshacer":
    undo_all()
elif mode == "viajar":
    travel()
elif mode == "llegar":
    arrive()
elif mode == "aspecto":
    aspecto()
elif mode == "web":
    web()
elif mode == "nube":
    cloud_trip()
elif mode == "ableton":
    ableton()
elif mode == "lecciones":
    lessons_all()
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
