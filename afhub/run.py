import sys,traceback
from afhub.gui import main
if __name__=='__main__':
    try:raise SystemExit(main())
    except Exception:
        from afhub.service import hub_data
        report=hub_data()/'launcher-error.log';report.parent.mkdir(parents=True,exist_ok=True);report.write_text(traceback.format_exc(),encoding='utf-8')
        import ctypes
        ctypes.windll.user32.MessageBoxW(None,f'No se pudo abrir AF Hub. Detalle: {report}','AF Hub',16)
        raise
