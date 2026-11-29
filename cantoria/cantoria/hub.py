"""Launcher unificado: academia vocal y DAW conservado."""
import os
from pathlib import Path
import subprocess
import sys
from PySide6.QtWidgets import QApplication,QWidget,QVBoxLayout,QLabel,QPushButton

def main():
    app=QApplication(sys.argv);win=QWidget();win.setWindowTitle('AF Hub · Cantoria + AllForOne');win.resize(680,390)
    win.setStyleSheet("QWidget{background:#101823;color:#eff4f8;font:16px 'Segoe UI';}QPushButton{background:#1b2e3c;border:1px solid #5ddac6;border-radius:12px;padding:24px;}")
    layout=QVBoxLayout(win);layout.setContentsMargins(32,32,32,32);layout.addWidget(QLabel('AF HUB · APRENDE Y CREA'))
    layout.addWidget(QLabel('Cantoria · Tu academia de voz y canto\nAllForOne · Tu estudio de producción musical'))
    status=QLabel('Tus proyectos, modelos y datos anteriores se conservan.');status.setWordWrap(True)
    root=Path(os.environ.get('AF_ROOT',r'E:\AFO'))
    def launch(which):
        target=root/('EXE/AllForOne.exe' if which=='afo' else 'Cantoria.exe')
        try:
            if not target.is_file():raise FileNotFoundError('No se encuentra '+str(target))
            subprocess.Popen([str(target)],cwd=root);status.setText('Aplicación iniciada.')
        except OSError as e:status.setText(str(e))
    for text,key in [('Abrir Cantoria · Cantar y entrenar','voice'),('Abrir AllForOne · Producir música','afo')]:
        button=QPushButton(text);button.clicked.connect(lambda _,key=key:launch(key));layout.addWidget(button)
    layout.addWidget(status);win.show()
    if '--smoke-test' in sys.argv:
        from PySide6.QtCore import QTimer
        QTimer.singleShot(1500,win.close)
    return app.exec()
