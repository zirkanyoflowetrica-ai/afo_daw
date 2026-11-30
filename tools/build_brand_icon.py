"""Icono vectorial de la interfaz: cable circular + f, legible a 16–256 px."""
from pathlib import Path
from PySide6.QtCore import QByteArray, Qt
from PySide6.QtGui import QImage, QPainter
from PySide6.QtSvg import QSvgRenderer
import struct

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "app/allforone/qml/assets"
SVG = '''<svg xmlns="http://www.w3.org/2000/svg" width="256" height="256" viewBox="0 0 256 256">
<rect width="256" height="256" rx="56" fill="#111820"/>
<path d="M174 66 A80 80 0 1 1 112 49" fill="none" stroke="#63d9cb" stroke-width="22" stroke-linecap="round"/>
<path d="M104 181 V103 Q104 80 128 80 H145 M83 122 H147" fill="none" stroke="#edf3f8" stroke-width="20" stroke-linecap="round" stroke-linejoin="round"/>
<path d="M174 66 L188 48" fill="none" stroke="#63d9cb" stroke-width="22" stroke-linecap="round"/>
</svg>'''

def main():
    (ASSETS / "brand.svg").write_text(SVG, encoding="utf-8")
    renderer = QSvgRenderer(QByteArray(SVG.encode()))
    sizes = (16, 24, 32, 48, 64, 128, 256)
    for size in sizes:
        im = QImage(size * 4, size * 4, QImage.Format_ARGB32)
        im.fill(0)
        painter = QPainter(im); renderer.render(painter); painter.end()
        p = ASSETS / "icon" / f"icon_{size}.png"
        im.scaled(size, size, Qt.IgnoreAspectRatio, Qt.SmoothTransformation).save(str(p))
    blobs = [(ASSETS / "icon" / f"icon_{s}.png").read_bytes() for s in sizes]
    offset = 6 + 16 * len(sizes)
    directory = bytearray(struct.pack("<HHH", 0, 1, len(sizes)))
    for size, blob in zip(sizes, blobs):
        directory.extend(struct.pack("<BBBBHHII", size % 256, size % 256, 0, 0, 1, 32, len(blob), offset))
        offset += len(blob)
    (ASSETS / "icon.ico").write_bytes(directory + b"".join(blobs))

if __name__ == "__main__":
    main()
