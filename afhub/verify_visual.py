import json,sys
from pathlib import Path
from PySide6.QtWidgets import QApplication
from afhub.gui import Hub
from afhub.service import Library
root=Path(__file__).resolve().parents[1];out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True);app=QApplication([])
w=Hub(Library(root,root/'logs/afhub/visual-existing'));w.show();app.processEvents();w.grab().save(str(out/'01-biblioteca-instalada.png'));w.resize(980,720);app.processEvents();w.grab().save(str(out/'02-biblioteca-minima.png'));w.close()
isolated=root/'.cache/afhub-library-test'
if isolated.is_dir():
    w=Hub(Library(isolated,root/'logs/afhub/visual-empty'));w.show();app.processEvents();w.grab().save(str(out/'03-programas-por-instalar.png'));w.close()
print('Capturas del launcher real correctas.')
