"""Entrada compilada compartida. Cada aplicación funciona sin el Hub abierto."""
import sys
import traceback
from afcore.runtime import data_root

def main():
    if "--hub" in sys.argv:
        from af_hub.gui import main as run
    else:
        from training_m.__main__ import main as run
    return run()

if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception:
        path = data_root() / "logs"
        path.mkdir(parents=True, exist_ok=True)
        report = path / "ecosistema-error.log"
        report.write_text(traceback.format_exc(), encoding="utf-8")
        import ctypes
        ctypes.windll.user32.MessageBoxW(None, f"No se pudo iniciar. Detalle en {report}", "AllForOne · Ecosistema", 16)
        raise
