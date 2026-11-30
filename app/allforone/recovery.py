"""ALFA-02: autoguardado y recuperación. Una copia del proyecto en datos/recuperacion mientras hay cambios sin
guardar; se va al guardar o al cerrar bien. Si al arrancar hay una de un proceso que ya no existe, se ofrece."""
from __future__ import annotations

import json
import os
import threading
import time
import uuid
from pathlib import Path

from . import paths, project

EVERY = 10.0                                    # segundos entre copias


ROOT: Path | None = None                        # otra carpeta (autoprueba)


def folder() -> Path:
    d = ROOT or paths.user_data_dir() / "recuperacion"
    d.mkdir(parents=True, exist_ok=True)
    return d


def alive(pid: int) -> bool:
    if pid <= 0:
        return False
    if os.name == "nt":
        import ctypes
        k = ctypes.windll.kernel32
        k.OpenProcess.restype = ctypes.c_void_p
        h = k.OpenProcess(0x1000, False, pid)   # PROCESS_QUERY_LIMITED_INFORMATION
        if not h:
            return False
        code = ctypes.c_ulong()
        k.GetExitCodeProcess(ctypes.c_void_p(h), ctypes.byref(code))
        k.CloseHandle(ctypes.c_void_p(h))
        return code.value == 259                # STILL_ACTIVE
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False


class Autosave:
    def __init__(self):
        self.sid = uuid.uuid4().hex[:12]
        self.last = -1e9
        self._lock = threading.Lock()
        self._pending: tuple[dict, str, str] | None = None
        self._timer: threading.Timer | None = None

    @property
    def path(self) -> Path:
        return folder() / f"{self.sid}.afo"

    def offer(self, doc: dict, file: str, name: str) -> None:
        """Hay un estado nuevo sin guardar: se escribe fuera del hilo de la interfaz, como mucho cada EVERY s."""
        with self._lock:
            self._pending = (doc, file, name)
            if self._timer is None:
                self._timer = threading.Timer(max(0.05, EVERY - (time.monotonic() - self.last)), self.flush)
                self._timer.daemon = True
                self._timer.start()

    def flush(self) -> None:
        with self._lock:
            job, self._pending = self._pending, None
            if self._timer:
                self._timer.cancel()
                self._timer = None
            if job is None:
                return
            doc, file, name = job
            self.last = time.monotonic()
            # Las rutas van absolutas: la copia no vive junto al proyecto
            out = {**doc, "tracks": [{k: v for k, v in t.items() if k != "rel"} for t in doc.get("tracks", [])],
                   "recovery": {"pid": os.getpid(), "file": file, "name": name, "time": time.time()}}
            tmp = self.path.with_suffix(".tmp")
            tmp.write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")
            os.replace(tmp, self.path)

    def clear(self) -> None:
        with self._lock:
            self._pending = None
            if self._timer:
                self._timer.cancel()
                self._timer = None
            self.path.unlink(missing_ok=True)   # la copia propia de esta sesión


    def rotate(self) -> None:
        """Se abre otro proyecto: si el anterior tenía cambios sin guardar, su copia se queda por si hace falta."""
        self.flush()
        self.sid = uuid.uuid4().hex[:12]
        self.last = -1e9


def pending() -> list[dict]:
    """Copias de sesiones que no se cerraron bien, de la más nueva a la más vieja."""
    out = []
    for p in folder().glob("*.afo"):
        try:
            d = json.loads(p.read_text(encoding="utf-8"))
            r = d.get("recovery") or {}
            if d.get("format") != project.FORMAT or alive(int(r.get("pid", 0))):
                continue
            out.append({"path": str(p), "name": r.get("name") or "Sin título", "file": r.get("file") or "",
                        "time": float(r.get("time", 0)), "tracks": len(d.get("tracks", []))})
        except (OSError, ValueError):
            continue
    return sorted(out, key=lambda x: -x["time"])[:8]


def discard(path: str) -> None:
    """No se borra: pasa a la papelera de recuperación."""
    p = Path(path)
    if p.resolve().parent != folder().resolve():
        raise ValueError("No es una copia de recuperación")
    trash = folder() / ".papelera"
    trash.mkdir(exist_ok=True)
    os.replace(p, trash / f"{int(time.time())}_{p.name}")
