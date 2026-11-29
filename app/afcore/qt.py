"""Configuración visual común; reutiliza las fuentes ya incluidas en AFO."""
from pathlib import Path
from PySide6.QtGui import QFont, QFontDatabase
from PySide6.QtQuickControls2 import QQuickStyle

def configure_fonts(app):
    QQuickStyle.setStyle("Basic")
    fonts = Path(__file__).resolve().parents[1] / "allforone/qml/assets/fonts"
    for path in fonts.glob("*.ttf"):
        QFontDatabase.addApplicationFont(str(path))
    app.setFont(QFont("Space Grotesk", 11))
