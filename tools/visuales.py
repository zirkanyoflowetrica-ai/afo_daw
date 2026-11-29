"""Vídeo de una canción (1920×1080, 30 fps): escena nocturna que se mueve con sus pistas. Todo local: numpy, Qt y ffmpeg.

  python tools/visuales.py config.json salida.mp4 [--fotos carpeta] [--solo 12.0,40.0]

config: {"audio": master.wav, "voz": [...], "bateria": [...], "bajo": [...], "armonia": [...], "titulo", "artista",
         "album", "secciones": [[nombre, inicio, fin]]}
Cada elemento sigue a una pista real: luna ← bajo, anillo ← onda de la voz, ventanas ← teclados, golpe de luz ← batería,
aurora ← espectro de la mezcla, lluvia ← agudos. La paleta cambia con las secciones.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import subprocess
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

ROOT = Path(__file__).resolve().parents[1]
W, H, FPS = 1920, 1080, 30
#            cielo arriba      cielo abajo      luz (luna, voz)  aurora           lluvia
PALETTES = {
    "intro":      ((8, 10, 26),   (38, 34, 72),   (206, 214, 255), (74, 92, 190),   0.55),
    "estrofa":    ((6, 12, 28),   (24, 52, 84),   (196, 226, 255), (44, 128, 178),  0.8),
    "estribillo": ((22, 8, 40),   (110, 40, 92),  (255, 214, 222), (214, 84, 140),  1.0),
    "puente":     ((4, 5, 12),    (26, 28, 40),   (224, 226, 236), (92, 96, 120),   0.1),
    "final":      ((10, 12, 24),  (58, 48, 66),   (255, 232, 204), (150, 112, 120), 0.4),
}


def mono(paths, n, sr):
    y = np.zeros(n, np.float32)
    for p in paths:
        x, s = sf.read(p, dtype="float32", always_2d=True)
        assert s == sr, (p, s)
        k = min(n, len(x))
        y[:k] += x[:k].sum(axis=1) * 0.5
    return y


def envelope(y, hop, frames, fall):
    e = np.sqrt(np.add.reduceat(y[:frames * hop] ** 2, np.arange(0, frames * hop, hop)) / hop)
    e = e / (np.percentile(e, 97) + 1e-9)
    out, v = np.zeros(frames, np.float32), 0.0
    for i, x in enumerate(np.clip(e, 0, 1.15)):
        v = x if x > v else v + (x - v) * fall
        out[i] = v
    return out


def analyse(cfg):
    info = sf.info(cfg["audio"])
    sr, n = info.samplerate, info.frames
    x, _ = sf.read(cfg["audio"], dtype="float32", always_2d=True)
    mix = x.mean(axis=1)
    hop = sr // FPS
    frames = n // hop
    voz = mono(cfg["voz"], n, sr)
    out = {"sr": sr, "hop": hop, "frames": frames, "seconds": n / sr, "voz": voz / (np.abs(voz).max() + 1e-9)}
    for k, fall in (("voz", .25), ("bajo", .12), ("armonia", .05)):
        out["e_" + k] = envelope(voz if k == "voz" else mono(cfg[k], n, sr), hop, frames, fall)
    d = mono(cfg["bateria"], n, sr)
    e = envelope(d, hop, frames, 1.0)
    kick, v = np.zeros(frames, np.float32), 0.0
    for i in range(frames):
        v = max(v * 0.80, min(1.0, max(0.0, e[i] - (e[i - 1] if i else 0)) * 1.8))
        kick[i] = v
    out["golpe"] = kick
    size, bands = 4096, 72
    win, fr = np.hanning(size), np.fft.rfftfreq(size, 1 / sr)
    edges = np.geomspace(45, 13000, bands + 1)
    idx = np.searchsorted(fr, edges)
    sp = np.zeros((frames, bands), np.float32)
    pad = np.concatenate([np.zeros(size // 2), mix, np.zeros(size)])
    for i in range(frames):
        m = np.abs(np.fft.rfft(pad[i * hop:i * hop + size] * win))
        for b in range(bands):
            sp[i, b] = m[idx[b]:max(idx[b] + 1, idx[b + 1])].mean()
    sp = 20 * np.log10(sp + 1e-6) + np.linspace(0, 22, bands)
    top = np.percentile(sp, 99)
    sp = np.clip((sp - (top - 46)) / 46, 0, 1) ** 1.6
    for i in range(1, frames):
        sp[i] = np.maximum(sp[i], sp[i - 1] * 0.86)
    out["sp"] = sp
    hi = sp[:, -22:].mean(axis=1)
    out["agudos"] = hi / (np.percentile(hi, 97) + 1e-9)
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("config")
    ap.add_argument("salida")
    ap.add_argument("--fotos", default="")
    ap.add_argument("--solo", default="", help="segundos sueltos: solo esas fotos, sin vídeo")
    args = ap.parse_args()
    cfg = json.loads(Path(args.config).read_text(encoding="utf-8"))
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtCore import QLineF, QPointF, QRectF, Qt
    from PySide6.QtGui import (QBrush, QColor, QFont, QFontDatabase, QGuiApplication, QImage, QLinearGradient, QPainter,
                               QPainterPath, QPen, QPolygonF, QRadialGradient)
    app = QGuiApplication.instance() or QGuiApplication([])
    for f in (ROOT / "app/allforone/qml/assets/fonts").glob("*.ttf"):
        QFontDatabase.addApplicationFont(str(f))
    a = analyse(cfg)
    frames, hop, rng = a["frames"], a["hop"], np.random.default_rng(5)
    secs = cfg["secciones"]

    def pal_of(name):
        return next((v for k, v in PALETTES.items() if name.lower().startswith(k)), PALETTES["estrofa"])

    def lerp(p, q, t):
        return tuple(x + (y - x) * t for x, y in zip(p, q))

    def palette(t):
        i = next((k for k, s in enumerate(secs) if s[1] <= t < s[2]), len(secs) - 1)
        p, q = pal_of(secs[i][0]), pal_of(secs[i - 1][0]) if i else pal_of(secs[0][0])
        k = min(1.0, (t - secs[i][1]) / 1.6)
        k = k * k * (3 - 2 * k)
        return tuple(lerp(u, v, k) if isinstance(u, tuple) else u + (v - u) * k for u, v in zip(q, p))

    def col(c, al=255.0):
        return QColor(*[int(max(0, min(255, v))) for v in c], int(max(0, min(255, al))))

    def layer(fmt=QImage.Format_ARGB32_Premultiplied, w=W, h=H):
        im = QImage(w, h, fmt)
        im.fill(Qt.transparent)
        return im

    # ---------------- capas fijas ----------------
    def skyline(base, hmin, hmax, wmin, wmax, color, seed):
        r = np.random.default_rng(seed)
        im, wins, x = layer(), [], 0
        p = QPainter(im)
        p.setPen(Qt.NoPen)
        while x < W:
            w, h = int(r.integers(wmin, wmax)), int(r.integers(hmin, hmax))
            w = min(w, W - x) if W - x < wmin + w else w
            p.setBrush(col(color))
            p.drawRect(x, base - h, w, H)
            if r.random() < .3:
                p.drawRect(x + w // 2 - 2, base - h - int(r.integers(14, 46)), 4, 50)
            for yy in range(base - h + 14, base - 8, 22):
                for xx in range(x + 8, x + w - 12, 18):
                    if r.random() < .30:
                        wins.append((xx, yy, float(r.random()), float(r.random())))
            x += w
        p.end()
        return im, wins
    far, _ = skyline(800, 90, 300, 60, 130, (17, 19, 40), 3)
    near, wins = skyline(930, 120, 380, 90, 190, (13, 14, 29), 8)
    stars = [(rng.random() * W, rng.random() * 620, rng.random() * 1.5 + .5, rng.random() * 6) for _ in range(190)]
    drops = np.column_stack([rng.random(520) * (W + 400) - 200, rng.random(520) * H, rng.uniform(760, 1500, 520), rng.uniform(16, 46, 520), rng.random(520)])
    craters = [(rng.uniform(-.65, .65), rng.uniform(-.65, .65), rng.uniform(.06, .22)) for _ in range(15)]
    vignette = layer()
    p = QPainter(vignette)
    g = QRadialGradient(W / 2, H / 2, W * .66)
    for s, al in ((0.0, 0), (.55, 0), (1.0, 205)):
        g.setColorAt(s, QColor(0, 0, 0, al))
    p.fillRect(0, 0, W, H, QBrush(g))
    p.end()
    grains = []
    for _ in range(6):
        v = rng.integers(0, 256, (H // 2, W // 2), dtype=np.uint8)
        px = np.zeros((H // 2, W // 2, 4), np.uint8)
        px[..., :3] = (v[..., None].astype(np.uint16) * 13 // 255).astype(np.uint8)
        px[..., 3] = 13
        grains.append(QImage(px.tobytes(), W // 2, H // 2, W * 2, QImage.Format_ARGB32_Premultiplied).copy())
    clouds = []
    for _ in range(5):
        im = layer(w=900, h=260)
        p = QPainter(im)
        p.setPen(Qt.NoPen)
        for _ in range(26):
            cx, cy, r = rng.uniform(180, 720), rng.uniform(90, 170), rng.uniform(50, 120)
            g = QRadialGradient(cx, cy, r)
            g.setColorAt(0, QColor(150, 160, 200, 15))
            g.setColorAt(1, QColor(150, 160, 200, 0))
            p.setBrush(QBrush(g))
            p.drawEllipse(QPointF(cx, cy), r, r)
        p.end()
        clouds.append((im, rng.uniform(0, W), rng.uniform(60, 470), rng.uniform(5, 14)))
    MX, MY, MR, ROOF, BX = 1230.0, 400.0, 176.0, 884.0, 560.0
    family = "Space Grotesk"

    def moon(p, light, bass, vo, t):
        for k, al in ((4.6, 46), (2.3, 78)):
            r = MR * (k * (.62 + .5 * bass))
            g = QRadialGradient(MX, MY, r)
            g.setColorAt(0, col(light, al * (.55 + .75 * bass)))
            g.setColorAt(1, col(light, 0))
            p.setBrush(QBrush(g))
            p.setPen(Qt.NoPen)
            p.drawEllipse(QPointF(MX, MY), r, r)
        g = QRadialGradient(MX - 50, MY - 60, MR * 1.6)
        g.setColorAt(0, col(lerp(light, (255, 255, 255), .4)))
        g.setColorAt(1, col(lerp(light, (70, 74, 110), .55)))
        p.setBrush(QBrush(g))
        p.drawEllipse(QPointF(MX, MY), MR, MR)
        for x, y, r in craters:
            if x * x + y * y < .62:
                p.setBrush(QColor(40, 44, 80, 22))
                p.drawEllipse(QPointF(MX + x * MR, MY + y * MR), r * MR, r * MR * .92)

    def ring(p, i, light, vo):
        seg = a["voz"][max(0, i * hop - 700):i * hop + 1500]
        if seg.size < 1500:
            return
        k = 240
        pts = seg[np.linspace(0, seg.size - 1, k).astype(int)] * np.sin(np.linspace(0, np.pi, k)) ** .5
        ang = np.linspace(-np.pi / 2, 1.5 * np.pi, k)
        pts = np.convolve(pts, np.hanning(7) / np.hanning(7).sum(), "same")
        r = MR + 62 + 12 * vo + 46 * np.tanh(pts * 2.6)
        poly = QPolygonF([QPointF(MX + math.cos(q) * u, MY + math.sin(q) * u) for q, u in zip(ang, r)])
        p.setBrush(Qt.NoBrush)
        for w, al in ((11, 26), (5, 60), (2, 225)):
            p.setPen(QPen(col(light, al * (.25 + .85 * min(1, vo))), w, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
            p.drawPolygon(poly)

    def aurora(p, i, c, t):
        b = a["sp"][i]
        sym = np.concatenate([b[::-1], b])
        sym = np.convolve(sym, np.ones(5) / 5, "same")
        for k, (hh, al, off) in enumerate(((470, 60, 0), (350, 90, 26), (210, 120, 46))):
            path = QPainterPath(QPointF(-40, H))
            xs = np.linspace(-40, W + 40, sym.size)
            ys = 720 + off - sym * hh - 12 * np.sin(xs / 210 + t * (.5 + .2 * k))
            path.lineTo(xs[0], ys[0])
            for m in range(1, sym.size):
                mx, my = (xs[m - 1] + xs[m]) / 2, (ys[m - 1] + ys[m]) / 2
                path.quadTo(xs[m - 1], ys[m - 1], mx, my)
            path.lineTo(W + 40, H)
            g = QLinearGradient(0, 720 - hh, 0, 860)
            g.setColorAt(0, col(c, 0))
            g.setColorAt(.75, col(c, al))
            g.setColorAt(1, col(c, al * .6))
            p.setPen(Qt.NoPen)
            p.setBrush(QBrush(g))
            p.drawPath(path)

    def boy(p, light, vo, t):
        br = 2.2 * math.sin(t * 1.5)
        p.setPen(Qt.NoPen)
        ink = QColor(3, 4, 9)
        p.setBrush(ink)
        p.drawRect(QRectF(-20, ROOF, BX + 104, H))                    # azotea
        p.drawRect(QRectF(-20, ROOF - 12, BX + 112, 22))
        p.save()
        p.translate(BX, ROOF - 12)
        p.scale(1.18, 1.18)
        p.setPen(QPen(col(light, 62 + 60 * min(1, vo)), 1.5))
        legs = QPainterPath(QPointF(-34, -42))                        # muslos y piernas colgando
        legs.cubicTo(30, -50, 78, -44, 112, -34)
        legs.cubicTo(128, -28, 124, 6, 118, 40)
        legs.lineTo(114, 104)
        legs.cubicTo(134, 108, 152, 116, 150, 126)
        legs.lineTo(92, 126)
        legs.lineTo(90, 30)
        legs.cubicTo(88, 10, 80, 2, 62, 2)
        legs.lineTo(-34, 2)
        legs.closeSubpath()
        body = QPainterPath(QPointF(-40, 2))                          # espalda encorvada con sudadera
        body.cubicTo(-62, -60, -52, -128, 0, -164 + br)
        body.cubicTo(20, -176 + br, 44, -172 + br, 50, -150 + br)
        body.cubicTo(56, -110, 40, -60, 34, 2)
        body.closeSubpath()
        arm = QPainterPath(QPointF(26, -138 + br))
        arm.cubicTo(62, -116, 66, -92, 60, -74)
        arm.cubicTo(80, -70, 96, -58, 104, -40)
        arm.lineTo(88, -32)
        arm.cubicTo(70, -48, 44, -54, 30, -62)
        arm.closeSubpath()
        p.drawPath(legs.united(body).united(arm))
        p.translate(48, -188 + br)                                    # cabeza gacha, pelo y audífonos
        p.rotate(24)
        head = QPainterPath()
        head.setFillRule(Qt.WindingFill)
        head.addEllipse(QPointF(0, 0), 33, 38)
        head.addEllipse(QPointF(-9, -9), 37, 35)
        head.addEllipse(QPointF(30, 12), 8, 6)
        p.drawPath(head.simplified())
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(col(light, 70 + 150 * min(1, vo)), 4.5, Qt.SolidLine, Qt.RoundCap))
        p.drawArc(QRectF(-41, -48, 74, 80), 20 * 16, 150 * 16)
        p.setBrush(col(light, 70 + 170 * min(1, vo)))
        p.setPen(Qt.NoPen)
        p.drawRoundedRect(QRectF(-17, -12, 20, 32), 9, 9)
        p.restore()
        p.setPen(QPen(col(light, 70), 2))                             # la luna perfila la espalda de la azotea
        p.drawLine(QLineF(-20, ROOF - 13, BX + 92, ROOF - 13))

    def text(p, s, x, y, px, al, weight=QFont.Bold, sp=0.0, align=Qt.AlignLeft):
        f = QFont(family)
        f.setPixelSize(px)
        f.setWeight(weight)
        f.setLetterSpacing(QFont.AbsoluteSpacing, sp)
        p.setFont(f)
        p.setPen(QColor(0, 0, 0, int(al * .5)))
        r = QRectF(x, y, 1500, px * 1.4)
        p.drawText(r.translated(0, 3), align, s)
        p.setPen(QColor(255, 255, 255, int(al)))
        p.drawText(r, align, s)

    def frame(i):
        t = i / FPS
        top, bottom, light, aur, rain = palette(t)
        bass, vo, keys, kick, hi = (float(a[k][i]) for k in ("e_bajo", "e_voz", "e_armonia", "golpe", "agudos"))
        im = QImage(W, H, QImage.Format_RGB32)
        p = QPainter(im)
        p.setRenderHint(QPainter.Antialiasing)
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        z = 1.02 + .016 * kick + .012 * math.sin(t * .18)
        p.translate(W / 2, H / 2)
        p.scale(z, z)
        p.translate(-W / 2 + 5 * math.sin(t * .31), -H / 2 + 3 * math.sin(t * .23))
        g = QLinearGradient(0, 0, 0, H * .86)
        g.setColorAt(0, col(top))
        g.setColorAt(1, col(lerp(bottom, light, .10 * kick)))
        p.fillRect(-60, -60, W + 120, H + 120, QBrush(g))
        p.setPen(Qt.NoPen)
        for x, y, r, ph in stars:
            p.setBrush(QColor(255, 255, 255, int(50 + 70 * (1 + math.sin(t * 1.3 + ph)))))
            p.drawEllipse(QPointF(x, y), r, r)
        aurora(p, i, aur, t)
        moon(p, light, bass, vo, t)
        ring(p, i, light, vo)
        for c, x, y, v in clouds:
            p.drawImage(QPointF((x + v * t) % (W + 900) - 900, y), c)
        dx = (t * 5) % W
        p.drawImage(QPointF(-dx, 0), far)
        p.drawImage(QPointF(W - dx, 0), far)
        dx = (t * 11) % W
        p.drawImage(QPointF(-dx, 0), near)
        p.drawImage(QPointF(W - dx, 0), near)
        p.setPen(Qt.NoPen)
        for x, y, th, tone in wins:
            on = keys * 1.15 - th
            if on > 0:
                xx = (x - dx) % W
                p.setBrush(col(lerp((255, 206, 128), light, tone), min(205, 60 + on * 420)))
                p.drawRect(QRectF(xx, y, 8, 11))
        g = QLinearGradient(0, 780, 0, H)
        g.setColorAt(0, col(bottom, 0))
        g.setColorAt(1, col(bottom, 110))
        p.fillRect(QRectF(-60, 780, W + 120, 360), QBrush(g))
        boy(p, light, vo, t)
        amount = rain * (.35 + .65 * min(1.0, hi))
        for q in range(4):
            sel = drops[(drops[:, 4] < amount) & (np.arange(len(drops)) % 4 == q)]
            y = (sel[:, 1] + sel[:, 2] * t) % (H + 120) - 60
            x = (sel[:, 0] - .16 * sel[:, 2] * t) % (W + 400) - 200
            p.setPen(QPen(col(light, 30 + 20 * q), 1.0 + .35 * q))
            p.drawLines([QLineF(u, v, u - ln * .16, v + ln) for u, v, ln in zip(x, y, sel[:, 3])])
        p.resetTransform()
        if kick > .25:
            p.fillRect(0, 0, W, H, col(light, 16 * kick))
        p.drawImage(0, 0, vignette)
        p.drawImage(QRectF(0, 0, W, H), grains[i % 6])

        def fade(a0, b0):
            return max(0.0, min(1.0, (t - a0) / 1.4, (b0 - t) / 1.6))
        k = max(fade(1.0, 10.5), fade(a["seconds"] - 11.5, a["seconds"] - .2))
        if k > 0:
            text(p, cfg["titulo"], 110, 116 + 12 * (1 - k), 92, 245 * k, sp=-1.5)
            text(p, f'{cfg["artista"]}   ·   {cfg["album"]}', 114, 236, 34, 215 * k, QFont.Medium, 1.5)
        k = min(1.0, t / 1.2, (a["seconds"] - t) / 2.5)
        if k < 1:
            p.fillRect(0, 0, W, H, QColor(0, 0, 0, int(255 * (1 - max(0, k)))))
        p.end()
        return im

    shots = Path(args.fotos) if args.fotos else None
    if shots:
        shots.mkdir(parents=True, exist_ok=True)
    if args.solo:
        for s in args.solo.split(","):
            frame(min(frames - 1, int(float(s) * FPS))).save(str(shots / f"foto_{float(s):06.1f}.png"))
        return 0
    cmd = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{W}x{H}", "-r", str(FPS),
           "-i", "-", "-i", cfg["audio"], "-c:v", "libx264", "-preset", "fast", "-crf", "19", "-pix_fmt", "yuv420p",
           "-c:a", "aac", "-b:a", "320k", "-movflags", "+faststart", "-shortest", args.salida]
    ff = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for i in range(frames):
        im = frame(i)                            # viva mientras se leen sus bytes
        ff.stdin.write(bytes(im.constBits()))
        if shots and i % (20 * FPS) == 10 * FPS:
            im.save(str(shots / f"foto_{i / FPS:06.1f}.png"))
        if i % 150 == 0:
            print(f"{i / frames * 100:5.1f} %", flush=True)
    ff.stdin.close()
    rc = ff.wait()
    print("FIN visuales", rc, flush=True)
    return rc


if __name__ == "__main__":
    sys.exit(main())
