"""REV-05: ícono de AllForOne dibujado en vector (sin arte ajeno ni recoloreo).

Idea: muchas pistas que se juntan en una sola onda — barras de colores (las pistas del programa) que forman
la forma de una onda de audio, sobre un cuadrado redondeado oscuro como el fondo del programa.
Genera assets/icon/icon_<n>.png, icon_fuente.png (1024) y assets/icon.ico (16–256).
Uso: python tools/hacer_icono.py [--ver salida.png]
"""
import sys
from pathlib import Path

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QGuiApplication, QImage, QLinearGradient, QPainter, QPainterPath

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "app/allforone/qml/assets"
SIZES = (16, 24, 32, 48, 64, 128, 256)

FONDO_A, FONDO_B = QColor("#232634"), QColor("#12131a")      # el fondo del tema oscuro, con algo de luz arriba
BORDE = QColor("#3a3f55")
# Un color por pista, de la paleta de módulos del programa (azul del acento → violeta → rosa → ámbar)
PISTAS = ["#6fa8ff", "#8f9cff", "#b38bff", "#e07fd0", "#ff8a8a", "#ffb36b", "#ffd36b"]


def barras(n):
    """Alturas (0–1) de una onda que crece hacia el centro; menos barras en tamaños chicos para que se lean."""
    if n <= 24:
        return [0.38, 0.72, 1.0, 0.72, 0.38]
    return [0.30, 0.55, 0.82, 1.0, 0.82, 0.55, 0.30]


def dibujar(n):
    img = QImage(n, n, QImage.Format_ARGB32)
    img.fill(Qt.transparent)
    p = QPainter(img)
    p.setRenderHint(QPainter.Antialiasing)
    m = 0.0 if n <= 16 else n * 0.04                     # margen: en 16 px se usa todo el cuadro
    caja = QRectF(m, m, n - 2 * m, n - 2 * m)
    r = caja.width() * 0.22
    g = QLinearGradient(caja.topLeft(), caja.bottomLeft())
    g.setColorAt(0, FONDO_A)
    g.setColorAt(1, FONDO_B)
    p.setBrush(g)
    pen = BORDE if n >= 32 else Qt.NoPen
    if n >= 32:
        from PySide6.QtGui import QPen
        p.setPen(QPen(BORDE, max(1.0, n / 128)))
    else:
        p.setPen(Qt.NoPen)
    p.drawRoundedRect(caja, r, r)

    alt = barras(n)
    k = len(alt)
    cols = PISTAS if k == 7 else [PISTAS[0], PISTAS[2], PISTAS[3], PISTAS[4], PISTAS[5]]
    zona = caja.adjusted(caja.width() * 0.17, caja.height() * 0.17, -caja.width() * 0.17, -caja.height() * 0.17)
    paso = zona.width() / k
    ancho = paso * (0.62 if n >= 32 else 0.7)
    cy = zona.center().y()
    p.setPen(Qt.NoPen)
    for i, (h, c) in enumerate(zip(alt, cols)):
        x = zona.left() + paso * i + (paso - ancho) / 2
        hh = max(ancho, zona.height() * h)
        rect = QRectF(x, cy - hh / 2, ancho, hh)
        p.setBrush(QColor(c))
        p.drawRoundedRect(rect, ancho / 2, ancho / 2)
    p.end()
    return img


def escribir_ico(path, pngs):
    """ICO con cada tamaño guardado como PNG (Windows Vista en adelante lo lee así)."""
    import struct
    head = struct.pack("<HHH", 0, 1, len(pngs))
    off = 6 + 16 * len(pngs)
    dirs, datos = b"", b""
    for s, data in pngs:
        dirs += struct.pack("<BBBBHHII", s % 256, s % 256, 0, 0, 1, 32, len(data), off + len(datos))
        datos += data
    Path(path).write_bytes(head + dirs + datos)


def main():
    app = QGuiApplication.instance() or QGuiApplication(sys.argv[:1])
    if "--ver" in sys.argv:
        out = Path(sys.argv[sys.argv.index("--ver") + 1])
        hoja = QImage(16 + 24 + 32 + 48 + 64 + 128 + 256 + 8 * 10, 266, QImage.Format_ARGB32)
        hoja.fill(QColor("#ffffff"))
        p = QPainter(hoja)
        x = 10
        for s in SIZES:
            p.drawImage(x, 5, dibujar(s))
            x += s + 10
        p.end()
        hoja.save(str(out))
        chicos = hoja.copy(0, 0, 150, 60).scaled(600, 240, Qt.IgnoreAspectRatio, Qt.FastTransformation)
        chicos.save(str(out.with_name(out.stem + "_chicos.png")))
        print(out)
        return 0
    (ASSETS / "icon").mkdir(exist_ok=True)
    for s in SIZES:
        dibujar(s).save(str(ASSETS / "icon" / f"icon_{s}.png"))
    dibujar(1024).save(str(ASSETS / "icon" / "icon_fuente.png"))
    escribir_ico(ASSETS / "icon.ico", [(s, (ASSETS / "icon" / f"icon_{s}.png").read_bytes()) for s in SIZES])
    print("ícono escrito:", ASSETS / "icon.ico")
    return 0


if __name__ == "__main__":
    sys.exit(main())
