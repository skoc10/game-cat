"""Saydam zeminli küçük resimler: tırnak izi, pati izi, köpük, tüy, yumuşak nokta, konfeti, soru ve ünlem.

Hepsi hesapla çizilir. Renkleri oyunda verilir (beyaz çizilenler) ya da burada bellidir.
Kullanım: blender --background --factory-startup --python tools/blender/make_marks.py -- assets/textures [ad ...]
"""

import sys
from pathlib import Path

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kawaii import kalp_cizgisi, yildiz_cizgisi  # noqa: E402

N = 256
v, u = np.meshgrid((np.arange(N) + 0.5) / N, (np.arange(N) + 0.5) / N, indexing="ij")  # v aşağı doğru
BUILDS = {}


def mark(function):
    BUILDS[function.__name__] = function
    return function


def smooth(low, high, value):
    t = np.clip((value - low) / (high - low), 0, 1)
    return t * t * (3 - 2 * t)


def ellipse(cx, cy, rx, ry, angle=0.0):
    a = np.radians(angle)
    x, y = (u - cx) * np.cos(a) + (v - cy) * np.sin(a), -(u - cx) * np.sin(a) + (v - cy) * np.cos(a)
    return np.sqrt((x / rx) ** 2 + (y / ry) ** 2)


def dolu(cizgi, soft=0.006):
    """Ortası resmin ortasında, yukarısı +y olan kapalı hattın içi."""
    x, y = u - 0.5, 0.5 - v
    inside, away = np.zeros((N, N), bool), np.full((N, N), 9.0)
    for (ax, ay), (bx, by) in zip(cizgi, cizgi[1:] + cizgi[:1]):
        dx, dy = bx - ax, by - ay
        if dx == dy == 0:
            continue
        if dy:
            inside ^= ((ay > y) != (by > y)) & (x < dx * (y - ay) / dy + ax)
        t = np.clip(((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy), 0, 1)
        away = np.minimum(away, np.hypot(x - ax - t * dx, y - ay - t * dy))
    return smooth(-soft, soft, np.where(inside, away, -away))


def white(alpha):
    return np.dstack([np.ones((N, N, 3)), alpha])


@mark
def tirnak():
    """Dört paralel çizik: koyu yarık, kenarında açılmış lif."""
    color, alpha = np.zeros((N, N, 3)), np.zeros((N, N))
    rng = np.random.default_rng(3)
    for k in range(4):
        middle = 0.20 + 0.20 * k + 0.035 * np.sin(v * 3.0 + k) + 0.004 * np.sin(v * 60 + k * 2)
        start, stop = 0.05 + 0.05 * abs(k - 1.4), 0.95 - 0.06 * abs(k - 1.6)
        long = smooth(start, start + 0.10, v) * (1 - smooth(stop - 0.30, stop, v))
        wide = 0.020 * (0.35 + 0.65 * long)
        away = np.abs(u - middle)
        slit, frayed = (1 - smooth(wide * 0.55, wide, away)) * long, (1 - smooth(wide, wide * 2.1, away)) * long
        shade = np.array([0.16, 0.10, 0.08])
        light = np.array([0.98, 0.94, 0.86]) * (0.90 + 0.10 * rng.random())
        part = slit[..., None] * shade + (1 - slit[..., None]) * light
        cover = np.maximum(slit * 0.95, frayed * 0.60)
        color = np.where(cover[..., None] > alpha[..., None], part, color)
        alpha = np.maximum(alpha, cover)
    return np.dstack([color, alpha])


@mark
def pati_izi():
    """Kedi patisi: bir taban, dört parmak."""
    pad = np.minimum(ellipse(0.50, 0.66, 0.205, 0.150), np.minimum(ellipse(0.37, 0.72, 0.120, 0.110), ellipse(0.63, 0.72, 0.120, 0.110)))
    shape = pad
    for x, y, a in ((0.225, 0.44, -24), (0.395, 0.25, -8), (0.605, 0.25, 8), (0.775, 0.44, 24)):
        shape = np.minimum(shape, ellipse(x, y, 0.082, 0.120, a))
    return white(1 - smooth(0.90, 1.04, shape))


@mark
def leke():
    """Sıvı birikintisi: kenarı dalgalı."""
    a = np.arctan2(v - 0.5, u - 0.5)
    edge = 0.36 + 0.035 * np.sin(3 * a + 0.6) + 0.025 * np.sin(5 * a + 2.0) + 0.014 * np.sin(9 * a)
    r = np.hypot(u - 0.5, v - 0.5)
    alpha = 1 - smooth(edge - 0.012, edge + 0.004, r)
    for x, y, s in ((0.12, 0.30, 0.040), (0.90, 0.62, 0.032), (0.70, 0.08, 0.026), (0.24, 0.90, 0.034)):
        alpha = np.maximum(alpha, 1 - smooth(0.85, 1.0, ellipse(x, y, s, s)))
    return white(alpha)


@mark
def nokta():
    """Yumuşak kenarlı nokta: toz, buhar, un."""
    r = np.hypot(u - 0.5, v - 0.5) * 2
    return white(np.clip(1 - r, 0, 1) ** 1.6)


@mark
def baloncuk():
    r = np.hypot(u - 0.5, v - 0.5) * 2
    rim = smooth(0.70, 0.92, r) * (1 - smooth(0.95, 1.0, r))
    shine = 1 - smooth(0.5, 1.0, ellipse(0.34, 0.30, 0.11, 0.07, -40))
    return white(np.clip(0.18 * (1 - smooth(0.95, 1.0, r)) + 0.62 * rim + 0.9 * shine, 0, 1))


@mark
def tuy():
    """Tek kuş tüyü."""
    bend = 0.5 + 0.10 * np.sin((v - 0.1) * 2.4)
    long = smooth(0.05, 0.20, v) * (1 - smooth(0.80, 0.90, v))
    wide = 0.17 * np.sqrt(np.clip(long, 0, 1)) * (1 - 0.45 * v)
    away = np.abs(u - bend)
    barbs = 0.88 + 0.12 * np.sin((v * 2.2 + away * 1.6) * 90)
    vane = (1 - smooth(wide * 0.80, wide + 1e-4, away)) * barbs * (wide > 0.004)
    quill = (1 - smooth(0.004, 0.011, away)) * smooth(0.06, 0.12, v) * (1 - smooth(0.93, 0.97, v))
    shade = np.dstack([1 - 0.10 * quill, 1 - 0.13 * quill, 1 - 0.20 * quill])
    return np.dstack([shade, np.maximum(vane, quill)])


@mark
def kalp():
    """Eşyalardaki tombul kalbin aynısı."""
    return white(dolu(kalp_cizgisi(0.92, 120)))


@mark
def yildiz():
    """Eşyalardaki yumuşak köşeli yıldızın aynısı."""
    return white(dolu([(x, y - 0.03) for x, y in yildiz_cizgisi(1.06, adim=10)]))


@mark
def parilti():
    """Dört kollu ışıltı."""
    x, y = np.abs(u - 0.5) * 2, np.abs(v - 0.5) * 2
    glow = np.clip(1 - np.hypot(x, y) * 1.4, 0, 1) ** 2
    rays = np.clip(1 - x * 16 / (1.02 - np.clip(y, 0, 1)), 0, 1) + np.clip(1 - y * 16 / (1.02 - np.clip(x, 0, 1)), 0, 1)
    return white(np.clip(glow + rays, 0, 1))


@mark
def soru():
    a = np.degrees(np.arctan2(-(v - 0.33), u - 0.5))
    r = np.hypot(u - 0.5, v - 0.33)
    hook = (np.abs(r - 0.155) < 0.052) & (a > -75) | (np.abs(r - 0.155) < 0.052) & (a > 160)
    stem = (np.abs(u - 0.525) < 0.052) & (v > 0.45) & (v < 0.64)
    dot = ellipse(0.525, 0.79, 0.068, 0.068) < 1
    return badge(hook | stem | dot, (0.98, 0.76, 0.25))


@mark
def unlem():
    body = (np.abs(u - 0.5) < 0.075 - 0.045 * np.clip((v - 0.15) / 0.5, 0, 1)) & (v > 0.14) & (v < 0.64)
    dot = ellipse(0.5, 0.79, 0.075, 0.075) < 1
    return badge(body | dot, (0.92, 0.28, 0.22))


@mark
def nota():
    """Radyodan uçuşan nota: iki baş, iki sap, bir kiriş."""
    heads = np.minimum(ellipse(0.27, 0.74, 0.125, 0.092, -20), ellipse(0.69, 0.66, 0.125, 0.092, -20)) < 1
    stems = ((np.abs(u - 0.375) < 0.020) & (v > 0.27) & (v < 0.74)) | ((np.abs(u - 0.795) < 0.020) & (v > 0.19) & (v < 0.66))
    beam = (u > 0.355) & (u < 0.815) & (np.abs(v - (0.285 - 0.19 * (u - 0.355))) < 0.045)
    return white(smooth(0.30, 0.70, blur((heads | stems | beam).astype(float), 1)))


def badge(shape, color):
    """Renkli işaret, çevresinde krem kontur."""
    solid = blur(shape.astype(float), 2)
    near = blur(shape.astype(float), 9)
    outline = smooth(0.06, 0.16, near)
    fill = np.array(color)[None, None] * solid[..., None] + np.array([1.0, 0.97, 0.90])[None, None] * (1 - solid[..., None])
    return np.dstack([fill, np.maximum(outline, solid)])


def blur(image, size):
    kernel = np.ones(2 * size + 1) / (2 * size + 1)
    for _ in range(2):
        image = np.apply_along_axis(lambda row: np.convolve(row, kernel, "same"), 1, image)
        image = np.apply_along_axis(lambda row: np.convolve(row, kernel, "same"), 0, image)
    return image


def write(path, pixels):
    image = bpy.data.images.new(path.stem, N, N, alpha=True)
    image.alpha_mode = "CHANNEL_PACKED"
    image.pixels.foreach_set(np.clip(pixels[::-1], 0, 1).astype(np.float32).ravel())
    image.file_format = "PNG"
    image.filepath_raw = str(path)
    image.save()
    bpy.data.images.remove(image)


arguments = sys.argv[sys.argv.index("--") + 1:]
folder = Path(arguments[0])
for name in arguments[1:] or BUILDS:
    write(folder / f"{name}.png", BUILDS[name]())
    print("İZ", name)
