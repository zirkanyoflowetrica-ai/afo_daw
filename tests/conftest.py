import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "app"))
os.environ.setdefault("AFO_DATA_DIR", tempfile.mkdtemp(prefix="afo_tests_"))


# En GitHub no hay motor compilado: lo que lo necesita se omite (aquí, con motor, falla como cualquier prueba)
import pytest  # noqa: E402


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_call(item):
    r = yield
    if r.excinfo and isinstance(r.excinfo[1], RuntimeError) and str(r.excinfo[1]).startswith("afo_audio no disponible"):
        r.force_exception(pytest.skip.Exception("afo_audio no compilado"))


def pytest_configure(config):
    config.addinivalue_line("markers", "motor: necesita afo_audio compilado (en GitHub se omite)")


def pytest_collection_modifyitems(config, items):
    try:
        from allforone.engine_host import NATIVE_ERROR
    except Exception as exc:  # noqa: BLE001
        NATIVE_ERROR = str(exc)
    if NATIVE_ERROR is None:
        return
    for it in items:
        if it.get_closest_marker("motor"):
            it.add_marker(pytest.mark.skip(reason="afo_audio no compilado"))


def pytest_terminal_summary(terminalreporter):
    """En GitHub, cada fallo sale como aviso de la ejecución: se lee sin abrir el registro."""
    if not os.environ.get("GITHUB_ACTIONS"):
        return
    bad = terminalreporter.stats.get("failed", []) + terminalreporter.stats.get("error", [])
    for r in bad[:10]:
        text = str(r.longrepr)[-1500:].replace("%", "%25").replace("\r", "").replace("\n", "%0A")
        terminalreporter.write_line(f"::error title={r.nodeid.replace('::', ' ').replace(',', ' ')}::{text}")
