import json
import os
from pathlib import Path
import sys
import threading
from PySide6.QtCore import Qt,QTimer,QObject,Signal
from PySide6.QtGui import QIcon,QPainter,QColor,QFont,QPen
from PySide6.QtWidgets import (QApplication,QMainWindow,QWidget,QVBoxLayout,QHBoxLayout,
    QLabel,QPushButton,QFrame,QProgressBar,QFileDialog,QScrollArea)
from .service import Library,ecosystem_root

STYLE='''
 QWidget{background:#101116;color:#f5f3ee;font:15px 'Segoe UI';}
 QLabel{background:transparent;} QLabel#brand{font-size:28px;font-weight:700;color:#c5f779;}
 QLabel#hero{font-size:36px;font-weight:700;} QLabel#title{font-size:26px;font-weight:600;}
 QLabel#muted{color:#b5b6c4;} QLabel#eyebrow{color:#c5f779;font-size:12px;font-weight:600;}
 QFrame#card{background:#1b1d27;border:1px solid #303344;border-radius:20px;}
 QPushButton{background:#252835;border:1px solid #555a70;border-radius:9px;padding:10px 18px;min-height:24px;}
 QPushButton:hover{border-color:#c5f779;} QPushButton:focus{border:2px solid #c5f779;}
 QPushButton#primary{background:#c5f779;color:#172007;border:0;font-weight:700;}
 QPushButton:disabled{color:#9498a8;background:#252835;border-color:#393d50;}
 QProgressBar{border:0;border-radius:4px;background:#303344;max-height:8px;}
 QProgressBar::chunk{background:#c5f779;border-radius:4px;}
 QScrollArea{border:0;}
'''
def text(value,kind=''):
    label=QLabel(value);label.setObjectName(kind);label.setWordWrap(True);return label
def button(value,fn,primary=False):
    b=QPushButton(value);b.setObjectName('primary' if primary else '');b.setMinimumHeight(44);b.clicked.connect(fn);return b

class Mark(QWidget):
    def __init__(self,kind):super().__init__();self.kind=kind;self.setFixedSize(66,66);self.setAccessibleName('Identidad de '+kind)
    def paintEvent(self,_):
        p=QPainter(self);p.setRenderHint(QPainter.Antialiasing);p.setPen(Qt.NoPen);p.setBrush(QColor('#333329' if self.kind=='Cantoria' else '#302b43'));p.drawRoundedRect(self.rect(),16,16)
        p.setPen(QColor('#c5f779' if self.kind=='Cantoria' else '#b5a5fc'));p.setFont(QFont('Segoe UI',22,QFont.Bold));p.drawText(self.rect(),Qt.AlignCenter,'C' if self.kind=='Cantoria' else 'AF')

class Events(QObject):
    progress=Signal(str)
    finished=Signal(str,str)

class Hub(QMainWindow):
    def __init__(self,library=None):
        super().__init__();self.library=library or Library();self.busy=False;self.cards={};self.events=Events();self.events.progress.connect(self.status_message);self.events.finished.connect(self.finish_install)
        self.setWindowTitle('AF Hub · Tu espacio musical');self.resize(1180,800);self.setMinimumSize(980,720);self.setStyleSheet(STYLE)
        icon=self.library.root/'HubCatalog/AFHub.ico'
        if icon.is_file():self.setWindowIcon(QIcon(str(icon)))
        root=QWidget();v=QVBoxLayout(root);v.setContentsMargins(36,30,36,24);v.setSpacing(24);self.setCentralWidget(root)
        header=QHBoxLayout();header.addWidget(text('AF HUB','brand'));header.addStretch();tagline=text('APRENDE  /  CREA  /  COMPARTE','muted');tagline.setWordWrap(False);header.addWidget(tagline);v.addLayout(header)
        v.addWidget(text('Tu música empieza aquí.','hero'));v.addWidget(text('Una academia para tu voz. Un estudio para tus ideas. Todo en tu biblioteca.','muted'))
        row=QHBoxLayout();row.addWidget(text('TU BIBLIOTECA','eyebrow'));row.addStretch();self.refresh_button=button('Actualizar estado',self.refresh);row.addWidget(self.refresh_button);v.addLayout(row)
        grid=QHBoxLayout();grid.setSpacing(20)
        for product in self.library.products():
            frame=QFrame();frame.setObjectName('card');c=QVBoxLayout(frame);c.setContentsMargins(24,24,24,24);c.setSpacing(14)
            top=QHBoxLayout();top.addWidget(Mark(product['name']));top.addStretch();badge=text('','muted');top.addWidget(badge);c.addLayout(top)
            c.addWidget(text(product['name'],'title'));c.addWidget(text(product['tagline'],'muted'));c.addSpacing(4)
            c.addWidget(text(product['description']));c.addStretch()
            state=text('','muted');c.addWidget(state)
            action=button('',lambda _,i=product['id']:self.activate(i),True);c.addWidget(action)
            locate=button('Localizar una instalación',lambda _,i=product['id']:self.locate(i));c.addWidget(locate)
            self.cards[product['id']]=dict(frame=frame,badge=badge,state=state,action=action,locate=locate)
            grid.addWidget(frame,1)
        v.addLayout(grid,1)
        self.progress=QProgressBar();self.progress.setTextVisible(False);self.progress.hide();v.addWidget(self.progress)
        self.status=text('','muted');v.addWidget(self.status)
        row=QHBoxLayout();row.addWidget(text('Instalación local · Tus proyectos y ajustes se conservan.','muted'));row.addStretch();row.addWidget(button('Carpeta de programas',self.open_folder));v.addLayout(row)
        self.refresh();self.setStyleSheet(self.styleSheet())

    def status_message(self,value):self.status.setText(value)
    def refresh(self):
        if self.busy:return
        for identifier,card in self.cards.items():
            p=self.library.product(identifier);installed=self.library.find(identifier)
            card['badge'].setText('EN TU EQUIPO' if installed else 'DISPONIBLE')
            card['state'].setText(('Listo para abrir' if installed['managed'] else 'Instalación existente detectada') if installed else f'Paquete {p["version"]} incluido · {p["download_bytes"]/1024**2:.0f} MB')
            card['action'].setText('Abrir '+p['name'] if installed else 'Instalar '+p['name']);card['action'].setEnabled(True);card['locate'].setEnabled(True)
        self.status.setText('Elige un programa para empezar. Las instalaciones existentes se conservan.')
    def activate(self,identifier):
        if self.busy:return
        try:
            if self.library.find(identifier):
                self.library.launch(identifier);self.status.setText(self.library.product(identifier)['name']+' iniciado.');return
            self.busy=True;self.progress.setRange(0,0);self.progress.show();self.refresh_button.setEnabled(False)
            for card in self.cards.values():card['action'].setEnabled(False);card['locate'].setEnabled(False)
            self.cards[identifier]['action'].setText('Instalando…');self.status.setText('Preparando la instalación…')
            def work():
                try:self.library.install(identifier,self.events.progress.emit);self.events.finished.emit(identifier,'')
                except Exception as e:self.events.finished.emit(identifier,str(e))
            threading.Thread(target=work,daemon=True).start()
        except Exception as e:self.status.setText('No se pudo abrir: '+str(e))
    def finish_install(self,identifier,error):
        self.busy=False;self.progress.hide();self.refresh_button.setEnabled(True);self.refresh()
        self.status.setText('No se instaló: '+error if error else self.library.product(identifier)['name']+' ya está instalado. Pulsa Abrir para empezar.')
    def locate(self,identifier):
        p=self.library.product(identifier);path,_=QFileDialog.getOpenFileName(self,'Localizar '+p['name'],'','Programas de Windows (*.exe)')
        if not path:return
        try:self.library.remember(identifier,path);self.refresh();self.status.setText('Instalación vinculada a tu biblioteca.')
        except Exception as e:self.status.setText(str(e))
    def open_folder(self):
        from PySide6.QtGui import QDesktopServices
        from PySide6.QtCore import QUrl
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.library.store.root)))
    def closeEvent(self,event):
        if self.busy:self.status.setText('Espera a que termine la instalación antes de cerrar.');event.ignore()
        else:event.accept()

def main():
    app=QApplication(sys.argv);window=Hub();window.show()
    if '--smoke-test' in sys.argv:
        QTimer.singleShot(900,lambda:window.grab().save(str(window.library.data/'launcher-smoke.png')))
        QTimer.singleShot(1500,window.close)
    return app.exec()
