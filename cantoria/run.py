import sys
import traceback
from pathlib import Path
if '--hub' in sys.argv:
    from cantoria.hub import main
else:
    from cantoria.gui import main
if __name__ == '__main__':
    try:raise SystemExit(main())
    except Exception:
        report=Path.home()/'AppData/Local/Cantoria/error.log'
        report.parent.mkdir(parents=True,exist_ok=True)
        report.write_text(traceback.format_exc(),encoding='utf-8')
        import ctypes
        ctypes.windll.user32.MessageBoxW(None,f'No se pudo abrir Cantoria. Detalle: {report}','Cantoria',16)
        raise
