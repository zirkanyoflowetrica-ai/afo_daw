"""ALFA-06: aguante. La ventana real con 64 pistas completas (stems cantados de varios géneros, instrumentos y
baterías, con EQ y compresor en todas y 4 buses de reverb), sonando con el master a cero. Mide carga, cortes y
memoria; después guarda y abre el proyecto muchas veces y mira si la memoria crece.

  python tools/aguante.py --minutos 60 --veces 50 --salida logs/aguante.json
"""
import argparse
import ctypes
import json
import os
import sys
import tempfile
import time
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument("--minutos", type=float, default=60)
ap.add_argument("--veces", type=int, default=50)
ap.add_argument("--pistas", type=int, default=64)
ap.add_argument("--buffer", type=int, default=0)
ap.add_argument("--salida", default="logs/aguante.json")
A = ap.parse_args()
ROOT = Path(__file__).resolve().parents[1]
FOLDER = Path(tempfile.mkdtemp(prefix="aguante_"))
os.environ["AFO_DATA_DIR"] = str(FOLDER / "data")
sys.path[:0] = [str(ROOT / "app"), str(ROOT / "tests")]

import song_factory as F                                            # noqa: E402
from PySide6.QtWidgets import QApplication                          # noqa: E402
from allforone.engine_host import EngineHost                        # noqa: E402
from allforone.native_ui import build_native_window                 # noqa: E402


class PMC(ctypes.Structure):
    _fields_ = [("cb", ctypes.c_ulong), ("faults", ctypes.c_ulong)] + [(n, ctypes.c_size_t) for n in
                ("peak", "rss", "qpp", "qp", "qnp", "qn", "pagefile", "peakpage", "private")]


def mb():
    p = PMC()
    p.cb = ctypes.sizeof(p)
    k = ctypes.windll.kernel32
    k.GetCurrentProcess.restype = ctypes.c_void_p
    ctypes.windll.psapi.GetProcessMemoryInfo(ctypes.c_void_p(k.GetCurrentProcess()), ctypes.byref(p), p.cb)
    return round(p.private / 2**20, 1)


app = QApplication([])
host = EngineHost.create()
if A.buffer:
    d = host.engine.device_info()
    print("búfer:", host.engine.set_audio_device(d["type"], d["output"], d["input"], d["sample_rate"], A.buffer) or A.buffer)
engine, window, bridge = build_native_window(host)
window.show()
from PySide6.QtQml import QQmlEngine, QQmlExpression                # noqa: E402


def wait(s):
    t = time.monotonic() + s
    while time.monotonic() < t:
        app.processEvents()
        app.sendPostedEvents(None, 52)          # DeferredDelete: sin exec() no se procesan solas
        time.sleep(0.005)


def ev(expr):
    e = QQmlExpression(QQmlEngine.contextForObject(window), window, f"JSON.stringify(({expr}) ?? null)")
    v = e.evaluate()
    if e.hasError():
        raise RuntimeError(expr + ": " + e.error().toString())
    return json.loads((v[0] if isinstance(v, tuple) else v) or "null")


wait(1)
ev("project.newLoose()")
ev("applyTempo(92)")
for k in ("bateria", "bajo", "acordes", "secciones"):
    ev(f"tutorial.doStep('{k}')")
stems = []
for g in sorted(F.GENRES):
    F.write_song(g, FOLDER / g)
    stems += sorted((FOLDER / g).rglob("*.wav"))
n = 0
while ev("tracks.length") < A.pistas - 4:
    p = stems[n % len(stems)]
    ev(f"addTrack(call('addAudioPath', {json.dumps(str(p))}, {json.dumps(p.stem + ' ' + str(n))}).track)")
    n += 1
buses = []
for i in range(4):
    ev(f"layoutCommand('aux', ['Reverb {i + 1}', tracks[{i}].id, -14], null)")
for t in ev("tracks.map(t => [t.id, t.type])"):
    for key in ("eq", "compressor") if t[1] != "aux" else ("space",):
        r = ev(f"call('fxAdd', {t[0]}, '{key}', -1)")
        assert r["ok"], r
aux = ev("tracks.filter(t => t.type === 'aux').map(t => t.id)")
for i, t in enumerate(ev("tracks.filter(t => t.type !== 'aux').map(t => t.id)")):
    if aux:
        ev(f"call('sendSet', {t}, {aux[i % len(aux)]}, -14, false)")
ev("setMaster(0)")                                                  # suena para el motor, no para los altavoces
ev("setLoop(true, 0, 16, true)")
ev("layoutCommand('view', 'mixer', null)")
wait(2)
out = {"pistas": ev("tracks.length"), "efectos": sum(len(host.engine.effects(t["id"])) for t in host.engine.tracks()),
       "dispositivo": host.engine.device_info(), "muestras": []}
f = FOLDER / "aguante.afo"
ev(f"projectCommand('save', {json.dumps(str(f))})")
base = host.performance()[1]
assert ev("call('togglePlay')")["ok"]
wait(5)
start, t0, next_report = host.performance()[1], time.monotonic(), 0
out["cortes al arrancar"] = start - base
cpu = []
while time.monotonic() - t0 < A.minutos * 60:
    wait(0.5)
    cpu.append(host.performance()[0])
    if time.monotonic() - t0 >= next_report:
        m = {"min": round((time.monotonic() - t0) / 60, 1), "cpu": round(sum(cpu[-120:]) / len(cpu[-120:]), 1), "cpu max": max(cpu),
             "cortes": host.performance()[1] - start, "MB": mb(), "suena": host.engine.is_playing()}
        out["muestras"].append(m)
        print(m, flush=True)
        next_report += 60
        Path(A.salida).write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
out["cortes"], out["cpu media"], out["cpu max"] = host.performance()[1] - start, round(sum(cpu) / len(cpu), 1), max(cpu)
ev("call('stop')")
out["abrir y guardar"] = []
for i in range(A.veces):
    t = time.monotonic()
    ok = ev(f"project.open({json.dumps(str(f))})")
    wait(0.3)
    t1 = time.monotonic()
    ok = ok and ev(f"projectCommand('save', {json.dumps(str(f))})")
    out["abrir y guardar"].append({"vez": i + 1, "ok": ok, "abrir s": round(t1 - t, 2), "guardar s": round(time.monotonic() - t1, 2),
                                   "MB": mb(), "pistas": ev("tracks.length")})
    print(out["abrir y guardar"][-1], flush=True)
Path(A.salida).write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
print("cortes", out["cortes"], "cpu", out["cpu media"], out["cpu max"], "->", A.salida, flush=True)
os._exit(0)
