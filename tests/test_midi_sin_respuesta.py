"""Windows limpio: el servicio MIDI puede no contestar. La ventana sigue viva y el motor sigue sonando."""
import os
import subprocess
import sys
import time
from pathlib import Path

import pytest

from allforone.engine_host import afo_audio

CODE = """
import sys, time
from allforone.engine_host import EngineHost, afo_audio
h = EngineHost.create()
assert h.ok, h.error
t0 = time.perf_counter()
afo_audio.pump_messages(1500)
late = time.perf_counter() - t0
inputs = h.engine.midi_inputs()
tid = h.engine.add_synth_track("Teclas", 0)["id"]
h.engine.set_synth_midi(tid, [(0.0, 1.0, 48, 100)], 0.0)
err = h.engine.arm_midi(tid)          # «All MIDI Ins» no depende del servicio
print("RES", round(late, 2), len(inputs), repr(err), flush=True)
if sys.argv[1:] == ["espera"]:
    afo_audio.pump_messages(5000)
    print("LUEGO", len(h.engine.midi_inputs()), flush=True)
h.engine.stop()
h.engine = None
"""


def run(delay, *args):
    if afo_audio is None:
        pytest.skip("afo_audio no compilado")
    env = {**os.environ, "AFO_MIDI_LENTO": str(delay), "PYTHONPATH": os.pathsep.join(sys.path),
           "PYTHONUTF8": "1"}
    p = subprocess.run([sys.executable, "-c", CODE, *args], env=env, capture_output=True, text=True, timeout=60,
                       cwd=Path(__file__).parent)
    assert p.returncode == 0, p.stderr
    return [ln.split() for ln in p.stdout.splitlines() if ln.startswith(("RES", "LUEGO"))]


def test_servicio_midi_que_no_contesta_no_congela():
    res = run(600000)[0]                       # tarda 10 min: ni esperar al abrir ni al cerrar
    assert float(res[1]) < 2.5 and res[2] == "0" and res[3] == "''"


def test_servicio_midi_que_tarda_acaba_apareciendo():
    """Con 2 s de retraso el primer repaso sale vacío; al contestar, la lista es la misma que sin retraso."""
    later0 = run(0, "espera")[1]
    res, later = run(2000, "espera")
    assert float(res[1]) < 2.5 and res[2] == "0"
    assert later[1] == later0[1]


def test_el_proceso_que_despierta_el_midi_no_sobrevive_al_programa(tmp_path):
    """Huérfano, dejaba el .exe en uso y no se podía reinstalar ni desinstalar."""
    if afo_audio is None:
        pytest.skip("afo_audio no compilado")
    mark = tmp_path / "pid.txt"
    child = f"import os, time; open({str(mark)!r}, 'w').write(str(os.getpid())); time.sleep(60)"
    code = f"""
import os, subprocess, sys, time
from allforone.engine_host import EngineHost, afo_audio
real = afo_audio.set_midi_waker
afo_audio.set_midi_waker = lambda _: real(subprocess.list2cmdline([sys.executable, "-c", {child!r}]))
h = EngineHost.create()
t0 = time.time()
while not os.path.exists({str(mark)!r}) and time.time() - t0 < 10:
    afo_audio.pump_messages(100)
time.sleep(0.3)
os._exit(0)
"""
    env = {**os.environ, "AFO_MIDI_LENTO": "600000", "PYTHONPATH": os.pathsep.join(sys.path), "PYTHONUTF8": "1"}
    subprocess.run([sys.executable, "-c", code], env=env, timeout=60, capture_output=True, cwd=Path(__file__).parent)
    pid = int(mark.read_text())
    import ctypes
    time.sleep(1)
    k = ctypes.windll.kernel32
    handle = k.OpenProcess(0x00100000, False, pid)         # SYNCHRONIZE
    alive = bool(handle) and k.WaitForSingleObject(handle, 0) == 0x102
    if alive:
        os.kill(pid, 9)
    assert not alive


def test_el_proceso_que_despierta_el_midi_acaba_bien():
    """Es el propio programa: ni ventana, ni motor, ni registro."""
    p = subprocess.run([sys.executable, "-m", "allforone", "--despertar-midi"], capture_output=True, text=True, timeout=60,
                       env={**os.environ, "PYTHONPATH": os.pathsep.join(sys.path)})
    assert p.returncode == 0 and not p.stdout and not p.stderr


def test_el_programa_empaquetado_se_relanza_a_si_mismo(monkeypatch):
    """Nuitka deja sys.executable en un python.exe inexistente: plugins, scripts y reinicio usan el .exe real."""
    from allforone import paths, plugin_scan, script_host
    monkeypatch.setattr(paths, "is_frozen", lambda: True)
    monkeypatch.setattr(sys, "executable", "C:/falta/python.exe")
    assert Path(paths.program()).is_file()
    assert script_host.child_command(Path("a.py"), Path("b.json"))[0] == paths.program()
    src = Path(plugin_scan.__file__).parent
    assert [f.name for f in src.glob("*.py") if f.name != "paths.py" and "sys.executable" in f.read_text("utf-8")] == []


@pytest.mark.parametrize("area,size", [((0, 0, 1520, 738), (1504, 690)), ((0, 0, 1920, 1040), (1600, 900)),
                                       ((1920, 0, 800, 500), (900, 560))])
def test_la_ventana_inicial_cabe_en_la_pantalla(area, size):
    from PySide6.QtCore import QRect
    from allforone.main import fit_screen

    class Win:
        minimumWidth, minimumHeight = (lambda s: 900), (lambda s: 560)
        width, height = (lambda s: 1600), (lambda s: 900)

        def resize(self, w, h):
            self.size = (w, h)

        def setPosition(self, x, y):
            self.pos = (x, y)

    win, rect = Win(), QRect(*area)
    fit_screen(win, rect)
    assert win.size == size
    assert win.pos[0] >= rect.x() and win.pos[1] >= rect.y()
    if size[0] < rect.width():
        assert win.pos[1] + size[1] <= rect.y() + rect.height()
