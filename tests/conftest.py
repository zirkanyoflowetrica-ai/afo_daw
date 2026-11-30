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
