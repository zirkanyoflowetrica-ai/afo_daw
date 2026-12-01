"""F10: fondo opcional de la ventana (FLUJO_PROFESIONAL §7): una imagen o capas de parallax.

Al elegirlo, se copia a `datos/fondos/<fecha>/` ya preparado, una sola vez:
  * cada capa se reduce a 2560 px de ancho como mucho (memoria de la gráfica);
  * la de atrás se desenfoca un poco (reducir y volver a ampliar con suavizado), así no compite con
    la interfaz; las de delante quedan nítidas y con su transparencia;
  * se mide el píxel más oscuro y el más claro (por luminancia) de lo que se verá, para que el
    selftest compruebe el contraste de los textos con el peor caso.
La interfaz solo traslada `Image`: nada de sombreadores ni desenfoque en vivo, y el audio no se entera.
El programa no trae ni descarga imágenes: las pone el usuario, o las pinta `paint` (escenas dibujadas
aquí mismo con el color del tema). De cada fondo salen sus matices (`hues_of`): los colores del tema.
"""
from __future__ import annotations

import re
from datetime import datetime
from pathlib import Path

import numpy as np

from . import paths

MAX_W = 2560
EXT = (".png", ".jpg", ".jpeg", ".webp", ".bmp")


def folder() -> Path:
    p = paths.user_data_dir() / "fondos"
    p.mkdir(parents=True, exist_ok=True)
    return p


def _layers_of(src: Path) -> list[Path]:
    """Capas de una carpeta de parallax: 1.png (fondo) … n.png (delante); si no van numeradas, por nombre."""
    files = [p for p in src.iterdir() if p.suffix.lower() in EXT]

    def key(p: Path):
        m = re.match(r"^(\d+)", p.stem)
        return (0, int(m.group(1)), p.name) if m else (1, 0, p.name.lower())
    return sorted(files, key=key)


def _rgba(img) -> np.ndarray:
    from PySide6.QtGui import QImage
    img = img.convertToFormat(QImage.Format.Format_RGBA8888)
    w, h = img.width(), img.height()
    a = np.frombuffer(img.constBits(), np.uint8, count=img.sizeInBytes())
    return a.reshape(h, img.bytesPerLine())[:, : w * 4].reshape(h, w, 4).copy()   # copia: la QImage convertida muere aquí


def _extremes(arrs: list[np.ndarray]) -> tuple[str, str]:
    """Píxel más oscuro y más claro (luminancia relativa) de las partes visibles de las capas."""
    best_lo, best_hi = (2.0, "#000000"), (-1.0, "#ffffff")
    for a in arrs:
        px = a[a[..., 3] > 127][:, :3]
        if px.size == 0:
            continue
        c = px.astype(np.float64) / 255
        lin = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
        y = lin @ np.array([0.2126, 0.7152, 0.0722])
        i, j = int(np.argmin(y)), int(np.argmax(y))
        if y[i] < best_lo[0]:
            best_lo = (float(y[i]), "#%02x%02x%02x" % tuple(px[i]))
        if y[j] > best_hi[0]:
            best_hi = (float(y[j]), "#%02x%02x%02x" % tuple(px[j]))
    return best_lo[1], best_hi[1]


def prepare(mode: str, src: str) -> dict:
    """Copia y prepara el fondo. mode «image» (un archivo) o «parallax» (carpeta de capas)."""
    from PySide6.QtCore import Qt
    from PySide6.QtGui import QImage
    s = Path(src)
    if mode == "image":
        if not s.is_file() or s.suffix.lower() not in EXT:
            return {"ok": False, "error": f"No es una imagen que se pueda usar (PNG, JPG, WebP o BMP): {s.name}"}
        sources = [s]
    elif mode == "parallax":
        if not s.is_dir():
            return {"ok": False, "error": f"No existe la carpeta {s}"}
        sources = _layers_of(s)
        if len(sources) < 2:
            return {"ok": False, "error": "Para el parallax hacen falta al menos 2 capas (1.png el fondo … n.png la de delante)"}
        sources = sources[:8]
    else:
        return {"ok": False, "error": f"Modo de fondo desconocido: {mode}"}
    out = folder() / f"fondo_{datetime.now():%Y%m%d_%H%M%S_%f}"
    out.mkdir(parents=True)
    layers, arrs = [], []
    for i, p in enumerate(sources):
        img = QImage(str(p))
        if img.isNull():
            return {"ok": False, "error": f"No se pudo leer la imagen {p.name}"}
        if img.width() > MAX_W:
            img = img.scaledToWidth(MAX_W, Qt.TransformationMode.SmoothTransformation)
        if i == 0:                                # la de atrás: desenfoque suave, una vez
            w, h = img.width(), img.height()
            small = img.scaled(max(1, w // 10), max(1, h // 10), Qt.AspectRatioMode.IgnoreAspectRatio,
                               Qt.TransformationMode.SmoothTransformation)
            img = small.scaled(w, h, Qt.AspectRatioMode.IgnoreAspectRatio, Qt.TransformationMode.SmoothTransformation)
        dst = out / f"{i + 1}.png"
        if not img.save(str(dst), "PNG"):
            return {"ok": False, "error": f"No se pudo guardar {dst}"}
        layers.append(str(dst))
        arrs.append(_rgba(img))
    dark, light = _extremes(arrs)
    return {"ok": True, "mode": mode, "scene": "", "dir": str(out), "name": s.name, "layers": layers, "dark": dark, "light": light,
            "hues": hues_of(arrs)}


def _oklch(px: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    c = px.astype(np.float64) / 255
    c = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    lms = np.cbrt(c @ np.array([[0.4122214708, 0.5363325363, 0.0514459929], [0.2119034982, 0.6806995451, 0.1073969566],
                                [0.0883024619, 0.2817188376, 0.6299787005]]).T)
    lab = lms @ np.array([[0.2104542553, 0.7936177850, -0.0040720468], [1.9779984951, -2.4285922050, 0.4505937099],
                          [0.0259040371, 0.7827717662, -0.8086757660]]).T
    return lab[:, 0], np.hypot(lab[:, 1], lab[:, 2]), np.degrees(np.arctan2(lab[:, 2], lab[:, 1])) % 360


def hues_of(arrs: list[np.ndarray]) -> list[float]:
    """Matices OKLCH dominantes de las capas, el que más pesa primero (hasta 5). Vacío si es gris."""
    hist, n = np.zeros(36), 0
    for a in arrs:
        step = max(1, int((a.shape[0] * a.shape[1] / 60000) ** 0.5))
        px = a[::step, ::step].reshape(-1, 4)
        px = px[px[:, 3] > 127][:, :3]
        if not len(px):
            continue
        n += len(px)
        L, C, h = _oklch(px)
        ok = (C > 0.03) & (L > 0.12) & (L < 0.97)
        hist += np.bincount((h[ok] // 10).astype(int) % 36, weights=C[ok], minlength=36)
    if n == 0 or hist.sum() / n < 0.004:
        return []
    soft = hist + 0.6 * (np.roll(hist, 1) + np.roll(hist, -1))
    out: list[float] = []
    total = hist.sum()
    for i in np.argsort(soft)[::-1]:
        if len(out) == 5 or soft[i] < 0.06 * total:
            break
        near = [(i - 1) % 36, i, (i + 1) % 36]
        ang = np.radians([k * 10 + 5 for k in near])
        hue = float(np.degrees(np.arctan2((hist[near] * np.sin(ang)).sum(), (hist[near] * np.cos(ang)).sum())) % 360)
        if all(min(abs(hue - o), 360 - abs(hue - o)) >= 30 for o in out):
            out.append(round(hue, 1))
    return out


def hues_of_files(layers: list[str]) -> list[float]:
    from PySide6.QtGui import QImage
    imgs = [QImage(p) for p in layers]
    return hues_of([_rgba(i.scaledToWidth(min(320, i.width()))) for i in imgs if not i.isNull()])


# ---------------- escenas dibujadas (fondo sin imagen propia) ----------------
SCENES = {"montanas": "Montañas", "ciudad": "Ciudad", "ondas": "Ondas"}
W, H = 2560, 1440


def _col(L: float, C: float, h: float, alpha: float = 1.0):
    """Color OKLCH como QColor (se baja el croma si no cabe en sRGB)."""
    from PySide6.QtGui import QColor
    for _ in range(40):
        a, b = C * np.cos(np.radians(h)), C * np.sin(np.radians(h))
        l, m, s = (L + 0.3963377774 * a + 0.2158037573 * b) ** 3, (L - 0.1055613458 * a - 0.0638541728 * b) ** 3, (L - 0.0894841775 * a - 1.2914855480 * b) ** 3
        c = np.array([4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s, -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s,
                      -0.0041960863 * l - 0.7034186147 * m + 1.7076147010 * s])
        if (c >= -0.0005).all() and (c <= 1.0005).all():
            break
        C *= 0.93
    c = np.clip(c, 0, 1)
    c = np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055)
    return QColor.fromRgbF(*[float(x) for x in c], alpha)


def paint(kind: str, hue: float, light: str) -> dict:
    """Pinta una escena de 4 capas con el color del tema y su complementario. Se guarda por nombre y se reutiliza."""
    from PySide6.QtCore import QPointF, QRectF, Qt
    from PySide6.QtGui import QImage, QLinearGradient, QPainter, QPolygonF, QRadialGradient
    if kind not in SCENES:
        return {"ok": False, "error": f"No hay ninguna escena «{kind}»"}
    hue, other = float(hue) % 360, (float(hue) + 180) % 360
    lum = {"Claro": (0.90, 0.80, 0.72, 0.64, 0.56), "Grafito": (0.46, 0.40, 0.34, 0.29, 0.24)}.get(light, (0.36, 0.29, 0.23, 0.18, 0.14))
    d = folder() / f"escena_{kind}_{light}_{round(hue):03d}"
    d.mkdir(parents=True, exist_ok=True)
    files = [d / f"{i}.png" for i in (1, 2, 3, 4)]
    if not all(f.is_file() for f in files):
        rng = np.random.default_rng(sum(map(ord, kind)))
        x = np.linspace(0, W, 321)

        def ridge(base, amp, rough, seed):
            r, y = np.random.default_rng(seed), np.zeros_like(x)
            for k in range(1, rough):
                y += r.normal() / k ** 1.1 * np.sin(x / W * 2 * np.pi * k * 0.9 + r.uniform(0, 6.3))
            return base + amp * y / (np.abs(y).max() + 1e-9)
        for i, f in enumerate(files):
            img = QImage(W, H, QImage.Format.Format_ARGB32_Premultiplied)
            img.fill(Qt.GlobalColor.transparent)
            p = QPainter(img)
            p.setRenderHint(QPainter.RenderHint.Antialiasing)
            p.setPen(Qt.PenStyle.NoPen)
            if i == 0:                           # cielo: del color a su complementario, con una luz baja
                g = QLinearGradient(0, 0, 0, H)
                g.setColorAt(0, _col(lum[1], 0.06, hue)); g.setColorAt(0.6, _col(lum[0], 0.075, hue)); g.setColorAt(1, _col(lum[0], 0.075, other))
                p.fillRect(0, 0, W, H, g)
                sun = QRadialGradient(QPointF(W * 0.68, H * 0.5), H * 0.5)
                sun.setColorAt(0, _col(min(0.96, lum[0] + 0.22), 0.09, other, 0.9)); sun.setColorAt(0.16, _col(min(0.94, lum[0] + 0.16), 0.09, other, 0.55))
                sun.setColorAt(1, _col(lum[0], 0.07, other, 0.0))
                p.setBrush(sun); p.drawRect(QRectF(0, 0, W, H))
            else:
                L, h = lum[i + 1], hue if i % 2 else (hue + 14) % 360
                g = QLinearGradient(0, H * 0.3, 0, H)
                g.setColorAt(0, _col(L + 0.05, 0.06, h)); g.setColorAt(1, _col(L, 0.045, h))
                p.setBrush(g)
                top = H * (0.40 + 0.13 * i)
                if kind == "ciudad":
                    cx = -40.0
                    while cx < W:
                        bw, bh = rng.uniform(70, 170) * (0.7 + 0.2 * i), rng.uniform(0.05, 0.30) * H
                        p.setBrush(g); p.drawRect(QRectF(cx, top - bh, bw - 4, H))
                        p.setBrush(_col(min(0.95, L + 0.26), 0.09, other, 0.75))     # ventanas encendidas
                        for wy in np.arange(top - bh + 22, min(H, top + 0.2 * H), 34):
                            for wx in np.arange(cx + 14, cx + bw - 24, 26):
                                if rng.random() < 0.16:
                                    p.drawRect(QRectF(wx, wy, 10, 14))
                        cx += bw
                else:
                    y = ridge(top, H * 0.13, 22, 7 * i) if kind == "montanas" else top + H * 0.06 * np.sin(x / W * 2 * np.pi * (1.2 + 0.5 * i) + i * 1.7)
                    poly = QPolygonF([QPointF(a, b) for a, b in zip(x, y)] + [QPointF(W, H), QPointF(0, H)])
                    p.drawPolygon(poly)
            p.end()
            if not img.save(str(f), "PNG"):
                return {"ok": False, "error": f"No se pudo guardar {f}"}
    dark, hi = _extremes([_rgba(QImage(str(f)).scaledToWidth(640)) for f in files])
    return {"ok": True, "mode": "parallax", "scene": kind, "dir": str(d), "name": SCENES[kind], "layers": [str(f) for f in files],
            "dark": dark, "light": hi, "hues": []}
