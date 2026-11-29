from pathlib import Path
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import Qt,QRectF
from PySide6.QtGui import QImage,QPainter,QColor,QFont,QLinearGradient
app=QApplication([]);out=Path(__file__).resolve().parent/'assets';out.mkdir(exist_ok=True)
def draw(width,height):
    image=QImage(width,height,QImage.Format_RGB32);image.fill(QColor('#101116'));p=QPainter(image);p.setRenderHint(QPainter.Antialiasing);return image,p
image,p=draw(328,628);gradient=QLinearGradient(0,0,328,628);gradient.setColorAt(0,QColor('#101116'));gradient.setColorAt(1,QColor('#302b43'));p.fillRect(image.rect(),gradient)
p.setPen(Qt.NoPen);p.setBrush(QColor('#c5f779'));p.drawRoundedRect(QRectF(28,34,112,112),26,26);p.setPen(QColor('#172007'));p.setFont(QFont('Segoe UI',42,QFont.Bold));p.drawText(QRectF(28,34,112,112),Qt.AlignCenter,'AF')
p.setPen(QColor('#f5f3ee'));p.setFont(QFont('Segoe UI',28,QFont.Bold));p.drawText(QRectF(28,190,276,210),Qt.TextWordWrap,'APRENDE.\nCREA.\nCOMPARTE.')
p.setPen(QColor('#c5f779'));p.setFont(QFont('Segoe UI',18,QFont.Bold));p.drawText(QRectF(28,450,270,48),'AF HUB')
p.setPen(QColor('#c4c4d1'));p.setFont(QFont('Segoe UI',14));p.drawText(QRectF(28,500,272,100),Qt.TextWordWrap,'Tu biblioteca musical.\nCantoria + AllForOne.');p.end();image.save(str(out/'wizard.bmp'));image.save(str(out/'wizard.png'))
image,p=draw(256,256);p.setPen(Qt.NoPen);p.setBrush(QColor('#c5f779'));p.drawRoundedRect(QRectF(10,10,236,236),50,50);p.setPen(QColor('#172007'));p.setFont(QFont('Segoe UI',88,QFont.Bold));p.drawText(image.rect(),Qt.AlignCenter,'AF');p.end();image.save(str(out/'AFHub.ico'));image.save(str(out/'AFHub.png'));image.scaled(116,116,Qt.KeepAspectRatio,Qt.SmoothTransformation).save(str(out/'wizard-small.bmp'))
