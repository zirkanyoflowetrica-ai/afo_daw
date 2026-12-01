"""Arranque de AllForOne: motor nativo + interfaz Qt Quick (QML), sin navegador interno."""
from __future__ import annotations

import argparse
import logging
import os
import sys
from logging.handlers import RotatingFileHandler

from . import __version__, paths

log = logging.getLogger("allforone")


def setup_logging(verbose: bool = False) -> None:
    root = logging.getLogger()
    if root.handlers:
        return
    root.setLevel(logging.DEBUG if verbose else logging.INFO)
    fmt = logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s")
    fh = RotatingFileHandler(paths.logs_dir() / "allforone.log", maxBytes=2_000_000, backupCount=3, encoding="utf-8")
    fh.setFormatter(fmt)
    root.addHandler(fh)
    if sys.stderr is not None:
        sh = logging.StreamHandler()
        sh.setFormatter(fmt)
        root.addHandler(sh)


SOURCE_PACKAGES = ("librosa", "numba")


def _source_packages() -> None:
    """En el EXE (Nuitka), librosa y numba se cargan desde su código Python en la carpeta pylibs: numba compila
    funciones a partir de su bytecode, y lo que compila Nuitka no lo tiene (el análisis fallaría). Sus
    dependencias y la biblioteca estándar siguen dentro del EXE."""
    if not paths.is_frozen():
        return
    root = paths.app_root() / "pylibs"
    if not root.is_dir():
        return
    import importlib.machinery

    class _SourceFirst:
        @staticmethod
        def find_spec(name, path=None, target=None):
            if name.partition(".")[0] not in SOURCE_PACKAGES:
                return None
            return importlib.machinery.PathFinder.find_spec(name, path if "." in name else [str(root)])
    sys.meta_path.insert(0, _SourceFirst)
    # Un `import librosa` del código compilado va directo al módulo que Nuitka lleva dentro, sin pasar por
    # sys.meta_path: se importa aquí desde código interpretado (exec) para que quede en sys.modules el de
    # pylibs. Es ligero (librosa carga sus partes y numba al usarlas, ya por el buscador de arriba).
    try:
        exec("import librosa", {})
    except Exception:
        log.exception("No se pudo cargar librosa desde pylibs")


def _prepare_qt_environment() -> None:
    os.environ.setdefault("QT_DISABLE_SHADER_DISK_CACHE", "1")   # no escribir cachés de Qt fuera de la carpeta
    # Temporales de Python, del mezclador y de librerías dentro de la carpeta de datos
    tmp = paths.user_data_dir() / "temporales"
    tmp.mkdir(parents=True, exist_ok=True)
    for var in ("TEMP", "TMP", "TMPDIR"):
        os.environ[var] = str(tmp)
    import tempfile
    tempfile.tempdir = str(tmp)
    os.environ.setdefault("NUMBA_CACHE_DIR", str(paths.user_data_dir() / "cache" / "numba"))


def channel() -> str:
    """Una ventana por carpeta de datos: quien llega con un proyecto se lo pasa a la que ya está abierta."""
    import hashlib

    return "AllForOne-" + hashlib.sha1(str(paths.user_data_dir().resolve()).lower().encode()).hexdigest()[:16]


def hand_over(path: str) -> bool:
    from PySide6.QtNetwork import QLocalSocket

    s = QLocalSocket()
    s.connectToServer(channel())
    if not s.waitForConnected(400):
        return False
    s.write(path.encode("utf-8"))
    ok = s.waitForBytesWritten(2000)
    s.disconnectFromServer()
    return ok


def listen(window):
    from PySide6.QtCore import QMetaObject, Q_ARG
    from PySide6.QtNetwork import QLocalServer

    server = QLocalServer(window)
    QLocalServer.removeServer(channel())
    if not server.listen(channel()):
        log.warning("Canal de proyectos: %s", server.errorString())

    def arrived():
        sock = server.nextPendingConnection()

        def read():
            path = bytes(sock.readAll()).decode("utf-8", "replace")
            if path.lower().endswith((".afo", ".afoz", ".als")) and os.path.isfile(path):
                window.show()
                window.raise_()
                window.requestActivate()
                QMetaObject.invokeMethod(window, "openFromOutside", Q_ARG("QVariant", path))
        sock.readyRead.connect(read)
        sock.disconnected.connect(sock.deleteLater)
        if sock.bytesAvailable():
            read()
    server.newConnection.connect(arrived)
    return server


def fit_screen(window, area) -> None:
    """La ventana inicial cabe entera en la pantalla (con su marco), centrada: en un portátil pequeño no se corta."""
    w = max(window.minimumWidth(), min(window.width(), area.width() - 16))
    h = max(window.minimumHeight(), min(window.height(), area.height() - 48))
    window.resize(w, h)
    window.setPosition(area.x() + max(0, (area.width() - w) // 2), area.y() + max(36, (area.height() - h + 32) // 2))


def main(argv: list[str] | None = None) -> int:
    if "--despertar-midi" in (argv if argv is not None else sys.argv[1:]):
        import ctypes                           # proceso desechable del motor (MidiGate.cpp): si se cuelga, se mata

        ctypes.windll.winmm.midiInGetNumDevs()
        return 0
    _source_packages()                          # antes de que nada importe librosa (EXE)
    parser = argparse.ArgumentParser(prog="AllForOne")
    parser.add_argument("--selftest", action="store_true", help="Ejecuta la verificación integrada y sale")
    parser.add_argument("--report", help="Ruta del informe JSON de --selftest")
    parser.add_argument("--screenshot", help="Ruta de la captura de --selftest")
    parser.add_argument("--nativo", action="store_true", help=argparse.SUPPRESS)   # antes elegía la interfaz nativa; hoy es la única
    parser.add_argument("--scan-plugins", metavar="LISTA", help=argparse.SUPPRESS)   # proceso buscador de VST3
    parser.add_argument("--run-script", metavar="SCRIPT", help=argparse.SUPPRESS)   # F8: proceso de un script del usuario
    parser.add_argument("--script-io", metavar="JSON", help=argparse.SUPPRESS)
    parser.add_argument("--verbose", action="store_true")
    parser.add_argument("proyecto", nargs="?", help="Proyecto .afo que se abre (doble clic en el Explorador)")
    args, qt_args = parser.parse_known_args(argv if argv is not None else sys.argv[1:])

    if args.scan_plugins:                       # sin interfaz ni motor: solo abrir plugins y guardar la lista
        from .plugin_scan import run_child

        return run_child(args.scan_plugins)
    if args.run_script:                         # F8: sin interfaz ni motor: el script sobre una copia del proyecto
        from .script_host import run_child as run_script

        return run_script(args.run_script, args.script_io)

    setup_logging(args.verbose)
    from . import diagnostics

    diagnostics.install()
    _prepare_qt_environment()
    from . import procs

    try:                                   # motores de IA que dejó una sesión anterior caída
        gone = procs.reap_orphans()
        if gone:
            log.info("Cerrados %d motores de IA de una sesión anterior", len(gone))
    except Exception:
        log.exception("No se pudieron revisar los motores de IA de sesiones anteriores")
    log.info("AllForOne %s | Python %s | %s", __version__, sys.version.split()[0], paths.program())

    from PySide6.QtCore import QCoreApplication, Qt
    from PySide6.QtWidgets import QApplication

    QCoreApplication.setAttribute(Qt.ApplicationAttribute.AA_ShareOpenGLContexts)
    app = QApplication([sys.argv[0], *qt_args])
    app.setApplicationName("AllForOne")
    app.setOrganizationName("AllForOne")

    doc = os.path.abspath(args.proyecto) if args.proyecto and args.proyecto.lower().endswith((".afo", ".afoz", ".als")) else ""
    if doc and not args.selftest and hand_over(doc):
        return 0                                # ya hay una ventana: lo abre ella

    from .engine_host import EngineHost

    host = EngineHost.create()

    if args.selftest:
        from .selftest import run_selftest

        try:
            return run_selftest(app, host, args.report, args.screenshot)
        finally:
            host.engine = None  # cerrar el motor (hilos de audio) antes que Python

    from .native_ui import build_native_window

    qml_engine, window, _bridge = build_native_window(host)
    fit_screen(window, window.screen().availableGeometry())
    window.show()
    server = listen(window)                     # noqa: F841  vivo mientras dure la ventana
    if doc:
        from PySide6.QtCore import QMetaObject, Q_ARG, QTimer

        QTimer.singleShot(400, lambda: QMetaObject.invokeMethod(window, "openFromOutside", Q_ARG("QVariant", doc)))
    rc = app.exec()
    if host.ok:
        host.engine.stop()
    del window, qml_engine
    host.engine = None  # destruir el motor antes que QApplication
    return rc
