"""Evin duvar kâğıtlarını, fayanslarını ve parkesini hesapla çizer; hiçbiri fotoğraf değildir.

Her doku dikişsiz tekrar eder. Kenarının kaç metre olduğu SIZES tablosundadır; duvarların UV'si metre
olduğu için game/world/surfaces içindeki malzemeler bu değere böler.

Kullanım: blender --background --factory-startup --python tools/blender/make_textures.py -- assets/textures [ad ...]
"""

import sys
from pathlib import Path

import bpy
import numpy as np

# ad: (kenar uzunluğu metre, piksel)
SIZES = {
    "parke": (1.68, 2048), "karo_mutfak": (1.20, 1024), "karo_banyo": (0.80, 1024),
    "kagit_salon": (0.64, 1024), "kagit_hol": (0.60, 1024), "kagit_yatak": (0.56, 1024), "kagit_gizli": (0.60, 1024),
    "siva": (1.60, 1024), "fayans_mutfak": (1.50, 2048), "fayans_banyo": (1.68, 2048), "lambri": (0.40, 1024),
    "cim": (3.00, 1024), "kiremit": (1.20, 1024),
}
BUILDS = {}


def texture(function):
    BUILDS[function.__name__] = function
    return function


def rgb(*values):
    return np.array(values, dtype=np.float64)


def smooth(low, high, value):
    t = np.clip((value - low) / (high - low), 0, 1)
    return t * t * (3 - 2 * t)


class Canvas:
    """Metre biriminde, kenarları birbirine değen tuval. Resmin üst satırı v = 0'dır."""

    def __init__(self, name, seed):
        self.size, self.pixels = SIZES[name]
        self.rng = np.random.default_rng(seed)
        axis = (np.arange(self.pixels) + 0.5) / self.pixels * self.size
        self.x, self.y = np.meshgrid(axis, axis)
        self.color = np.zeros((self.pixels, self.pixels, 3))
        self.height = np.zeros((self.pixels, self.pixels))  # metre
        self.edge = 1.2 * self.size / self.pixels

    def noise(self, along_x, along_y, power=1.0):
        """Dikişsiz yumuşak gürültü, -1 ile 1 arası; along_* beneklerin metre olarak büyüklüğü."""
        frequency = np.fft.fftfreq(self.pixels, d=self.size / self.pixels)
        fx, fy = np.meshgrid(frequency, frequency)
        shape = np.exp(-((fx * along_x) ** 2 + (fy * along_y) ** 2) * power * 2.0)
        made = np.fft.ifft2(np.fft.fft2(self.rng.standard_normal((self.pixels, self.pixels))) * shape).real
        return np.clip(made / (made.std() * 2.2), -1, 1)

    def local(self, x, y, angle=0.0):
        """Noktaya göre koordinatlar; tuvalin öbür kenarına da sarar."""
        dx = (self.x - x + self.size / 2) % self.size - self.size / 2
        dy = (self.y - y + self.size / 2) % self.size - self.size / 2
        c, s = np.cos(angle), np.sin(angle)
        return c * dx + s * dy, -s * dx + c * dy

    def paint(self, inside, color, strength=1.0):
        """inside: içeride eksi olan uzaklık (metre)."""
        cover = (1 - smooth(-self.edge * 0.5, self.edge, inside)) * strength
        self.color += (np.asarray(color) - self.color) * cover[..., None]
        return cover

    def ellipse(self, x, y, wide, tall, color, angle=0.0, strength=1.0):
        dx, dy = self.local(x, y, angle)
        length = np.sqrt((dx / wide) ** 2 + (dy / tall) ** 2)
        return self.paint((length - 1) * min(wide, tall), color, strength)

    def leaf(self, x, y, long, wide, color, angle, strength=1.0):
        """Dibi (x, y) olan, ucu angle yönündeki yaprak."""
        dx, dy = self.local(x, y, angle)
        t = np.clip(dx / long, 0, 1)
        half = wide * np.sin(np.pi * t ** 0.8) ** 0.85
        inside = np.where((dx < 0) | (dx > long), np.hypot(np.maximum(-dx, dx - long), np.abs(dy)), np.abs(dy) - half)
        cover = self.paint(inside, color, strength)
        self.paint(np.where((dx < long * 0.08) | (dx > long * 0.86), 1.0, np.abs(dy) - wide * 0.05), np.asarray(color) * 0.86, strength * 0.7)
        return cover

    def stroke(self, points, width, color, strength=1.0):
        inside = np.full_like(self.x, 9.0)
        for (x0, y0), (x1, y1) in zip(points, points[1:]):
            dx, dy = self.local(x0, y0)
            vx, vy = x1 - x0, y1 - y0
            t = np.clip((dx * vx + dy * vy) / (vx * vx + vy * vy + 1e-12), 0, 1)
            inside = np.minimum(inside, np.hypot(dx - vx * t, dy - vy * t) - width / 2)
        self.paint(inside, color, strength)

    def flower(self, x, y, radius, petals, color, heart, angle=0.0):
        for k in range(petals):
            a = angle + 2 * np.pi * k / petals
            self.ellipse(x + radius * 0.56 * np.cos(a), y + radius * 0.56 * np.sin(a), radius * 0.52, radius * 0.36, color, a)
            self.ellipse(x + radius * 0.40 * np.cos(a), y + radius * 0.40 * np.sin(a), radius * 0.26, radius * 0.13, np.asarray(color) * 0.90, a, 0.6)
        self.ellipse(x, y, radius * 0.27, radius * 0.27, heart)

    def paper(self, amount=0.018):
        """Kâğıt dokusu: çok ince liflilik ve hafif ton oynaması."""
        fiber = self.noise(0.0008, 0.006) * 0.5 + self.noise(0.005, 0.0008) * 0.5
        self.color *= (1 + amount * fiber + amount * 0.8 * self.noise(0.09, 0.09))[..., None]
        self.height += 0.00005 * fiber

    def save(self, folder, name):
        self.color = np.clip(self.color, 0, 1)
        write(folder / f"{name}.jpg", self.color, "JPEG", "sRGB")
        step = self.size / self.pixels
        dx = (np.roll(self.height, -1, 1) - np.roll(self.height, 1, 1)) / (2 * step)
        dy = (np.roll(self.height, -1, 0) - np.roll(self.height, 1, 0)) / (2 * step)
        # Resimde y aşağı doğru artar; normal haritasının yeşili yukarı bakar.
        normal = np.stack([-dx, dy, np.ones_like(dx)], -1)
        normal /= np.linalg.norm(normal, axis=-1, keepdims=True)
        write(folder / f"{name}_n.png", normal * 0.5 + 0.5, "PNG", "Non-Color")


def write(path, color, kind, space):
    tall, wide, _ = color.shape
    image = bpy.data.images.new(path.stem, wide, tall, alpha=False)
    image.colorspace_settings.name = space
    pixels = np.ones((tall, wide, 4), dtype=np.float32)
    pixels[..., :3] = color[::-1]
    image.pixels.foreach_set(pixels.ravel())
    image.file_format = kind
    image.filepath_raw = str(path)
    image.save(quality=90) if kind == "JPEG" else image.save()
    bpy.data.images.remove(image)


# --- Zeminler ---------------------------------------------------------------------------------------------------------

@texture
def parke(c):
    """Boyuna döşenmiş meşe tahtalar; her tahtanın tonu, damarı ve budağı başka."""
    wide, count = 0.14, 12
    row = np.floor(c.x / wide).astype(int) % count
    across = c.x / wide - np.floor(c.x / wide)
    board = np.zeros_like(row)
    edge = np.minimum(across, 1 - across) * wide
    number = 0
    for k in range(count):
        cuts = np.sort(((np.array([0.0, 0.5]) + c.rng.uniform(-0.09, 0.09, 2)) * c.size + k * 0.37 * c.size) % c.size)
        mine = row == k
        second = (c.y > cuts[0]) & (c.y <= cuts[1])
        board = np.where(mine, number + second, board)
        number += 2
        for cut in cuts:
            gap = np.abs((c.y - cut + c.size / 2) % c.size - c.size / 2)
            edge = np.where(mine, np.minimum(edge, gap), edge)
    tone = c.rng.uniform(-1, 1, number)[board]
    shift = c.rng.uniform(0, 50, number)[board]
    lean = c.rng.uniform(-0.5, 0.5, number)[board]
    # Yıllık halkalar: tahtanın ortasından uzaklığın gürültüyle bükülmüş hali
    warp = c.noise(0.05, 0.60) * 0.30 + c.noise(0.02, 0.22) * 0.07
    rings = (across - 0.5 - lean * 0.6) * 6.5 + warp * 5.0 + shift
    line = 0.5 + 0.5 * np.sin(rings * 2 * np.pi)
    line = line ** 2.2
    fine = c.noise(0.0010, 0.060)
    pores = np.clip(c.noise(0.0007, 0.018) - 0.35, 0, 1)
    dark, light = rgb(0.52, 0.335, 0.200), rgb(0.775, 0.570, 0.375)
    mix = np.clip(0.56 + 0.17 * tone - 0.20 * line + 0.10 * fine + 0.06 * c.noise(0.3, 0.5), 0, 1)
    c.color = dark + (light - dark) * mix[..., None]
    c.color *= (1 - 0.30 * pores)[..., None]
    c.color *= rgb(1.0, 0.985, 0.96) ** tone[..., None]
    for k in range(5):
        x, y = (c.rng.integers(count) + c.rng.uniform(0.3, 0.7)) * wide, c.rng.uniform(0, c.size)
        dx, dy = c.local(x, y)
        far = np.sqrt((dx / 0.010) ** 2 + (dy / 0.017) ** 2)
        same = row == int(x // wide)
        c.color *= np.where(same, 1 - 0.55 * np.exp(-far ** 2) - 0.12 * np.exp(-((far - 1.8) / 0.4) ** 2), 1)[..., None]
    gap = smooth(0.0, 0.0022, edge)
    c.color *= (0.36 + 0.64 * gap)[..., None]
    c.height = 0.0011 * smooth(0.0, 0.0034, edge) - 0.00010 * line - 0.00016 * pores + 0.00020 * tone * gap


def grid(c, across, grout, bevel=0.004):
    """Kare döşeme: (sütun, satır, kenara uzaklık, içerideki -0.5..0.5 konum)."""
    count = round(c.size / across)
    u, v = c.x / across, c.y / across
    column, row = np.floor(u).astype(int) % count, np.floor(v).astype(int) % count
    fu, fv = u - np.floor(u) - 0.5, v - np.floor(v) - 0.5
    # Yuvarlak köşeli kare
    half, round_ = across / 2 - grout / 2, 0.006
    qx, qy = np.abs(fu) * across - half + round_, np.abs(fv) * across - half + round_
    edge = -(np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - round_)
    return column, row, edge, fu, fv, count


def glaze(c, edge, grout_color, wobble=0.00022):
    """Derzi boyar, sırın hafif dalgasını ve pahını yükseklik haritasına işler."""
    inside = smooth(-c.edge, c.edge, edge)
    c.color = np.asarray(grout_color) * (1 + 0.05 * c.noise(0.002, 0.002))[..., None] * (1 - inside)[..., None] + c.color * inside[..., None]
    c.height = 0.0016 * smooth(0.0, 0.0050, edge) + wobble * c.noise(0.045, 0.045) * inside


@texture
def karo_mutfak(c):
    """Krem ve kiremit rengi damalı yer karosu."""
    column, row, edge, fu, fv, count = grid(c, 0.30, 0.005)
    tone = c.rng.uniform(-1, 1, (count, count))[row, column]
    dark = (column + row) % 2 == 0
    cream, clay = rgb(0.905, 0.840, 0.715), rgb(0.700, 0.385, 0.270)
    c.color = np.where(dark[..., None], clay, cream)
    cloud = c.noise(0.05, 0.05) * 0.5 + c.noise(0.012, 0.012) * 0.3
    c.color = c.color * (1 + 0.045 * tone + 0.055 * cloud)[..., None]
    speck = np.clip(c.noise(0.0014, 0.0014) - 0.55, 0, 1)
    c.color *= (1 - 0.35 * speck)[..., None]
    c.color *= (1 - 0.10 * (1 - smooth(0.0, 0.022, edge)))[..., None]
    glaze(c, edge, rgb(0.62, 0.55, 0.46))


@texture
def karo_banyo(c):
    """Beyaz sekizgen karolar, aralarında küçük mavi baklavalar."""
    across, count = 0.10, 8
    u, v = c.x / across, c.y / across
    fu, fv = u - np.floor(u) - 0.5, v - np.floor(v) - 0.5
    column, row = np.floor(u).astype(int) % count, np.floor(v).astype(int) % count
    tone = c.rng.uniform(-1, 1, (count, count))[row, column]
    cut = 0.030
    straight = across / 2 - np.maximum(np.abs(fu), np.abs(fv)) * across
    corner = (across - (np.abs(fu) + np.abs(fv)) * across - cut) / np.sqrt(2)
    tile = np.minimum(straight, corner) - 0.0013
    gem = -corner - 0.0013
    c.color = np.broadcast_to(rgb(0.925, 0.930, 0.905), c.color.shape) * (1 + 0.020 * tone + 0.018 * c.noise(0.03, 0.03))[..., None]
    blue = rgb(0.330, 0.520, 0.640) * (1 + 0.05 * c.noise(0.02, 0.02))[..., None]
    c.color = np.where((gem > tile)[..., None], blue, c.color)
    glaze(c, np.maximum(tile, gem), rgb(0.70, 0.72, 0.70), 0.00014)


# --- Duvar kâğıtları -------------------------------------------------------------------------------------------------------

@texture
def kagit_salon(c):
    """Bal rengi zeminde ince şeritler, aralarında dal ve turuncu çiçekler."""
    stripe = 0.5 + 0.5 * np.cos(c.x / 0.16 * 2 * np.pi)
    c.color = rgb(0.955, 0.865, 0.690) + (rgb(0.975, 0.910, 0.775) - rgb(0.955, 0.865, 0.690)) * smooth(0.42, 0.58, stripe)[..., None]
    for x in np.arange(0.04, 0.64, 0.16):
        for offset in (0.0, 0.080):
            dx, _ = c.local(x + offset, 0)
            c.paint(np.abs(dx) - 0.0011, rgb(0.860, 0.690, 0.450), 0.65)
    green, soft = rgb(0.520, 0.600, 0.400), rgb(0.640, 0.690, 0.490)
    for k in range(4):
        x = 0.16 * k
        for j in range(2):
            y = 0.32 * j + (0.16 if k % 2 else 0.0) + 0.08
            points = [(x + 0.012 * np.sin(t * 2.6), y + 0.070 - 0.140 * t) for t in np.linspace(0, 1, 9)]
            c.stroke(points, 0.0024, green)
            for t, side in ((0.22, 1), (0.36, -1), (0.52, 1), (0.66, -1), (0.80, 1)):
                px, py = x + 0.012 * np.sin(t * 2.6), y + 0.070 - 0.140 * t
                c.leaf(px, py, 0.030, 0.0068, soft if side > 0 else green, -np.pi / 2 + side * 0.95)
            c.flower(points[-1][0], points[-1][1] - 0.004, 0.0185, 5, rgb(0.910, 0.560, 0.360), rgb(0.980, 0.830, 0.480), 0.3 * k)
            c.flower(x - 0.021, y + 0.036, 0.0100, 5, rgb(0.930, 0.690, 0.520), rgb(0.980, 0.860, 0.560), 0.8)
    c.paper()


@texture
def kagit_hol(c):
    """Adaçayı yeşili üstüne açık tonda kıvrımlı damask."""
    c.color[:] = rgb(0.640, 0.715, 0.600)
    light = rgb(0.735, 0.795, 0.690)
    for x, y in ((0.15, 0.15), (0.45, 0.45), (0.45, 0.15), (0.15, 0.45)):
        if (x < 0.3) == (y < 0.3):
            # Yelpaze gibi açılan yapraklar, tepesinde küçük bir lale
            c.stroke([(x, y + 0.095), (x, y - 0.050)], 0.0050, light)
            for s, long, wide, lean, at in ((-1, 0.088, 0.0165, 0.62, 0.088), (1, 0.088, 0.0165, 0.62, 0.088), (-1, 0.066, 0.0130, 0.70, 0.040), (1, 0.066, 0.0130, 0.70, 0.040),
                                            (-1, 0.044, 0.0095, 0.78, -0.004), (1, 0.044, 0.0095, 0.78, -0.004)):
                c.leaf(x, y + at, long, wide, light, -np.pi / 2 + s * lean)
            for s in (-0.34, 0.34, 0.0):
                c.leaf(x, y - 0.040, 0.056, 0.0125, light, -np.pi / 2 + s)
            c.ellipse(x, y + 0.104, 0.0085, 0.0085, light)
        else:
            c.flower(x, y, 0.017, 8, light, rgb(0.640, 0.715, 0.600))
            for a in range(4):
                c.leaf(x, y, 0.046, 0.0075, light, np.pi / 4 + a * np.pi / 2)
    c.paper(0.022)


@texture
def kagit_yatak(c):
    """Puslu mavi üstüne serpilmiş küçük pembe ve beyaz çiçekler."""
    c.color[:] = rgb(0.665, 0.755, 0.825)
    spots = [(0.07, 0.08, 1.0, 0), (0.21, 0.22, 0.8, 1), (0.35, 0.07, 0.9, 1), (0.49, 0.20, 1.0, 0), (0.09, 0.36, 0.85, 1), (0.23, 0.49, 1.0, 0),
             (0.37, 0.34, 1.0, 0), (0.50, 0.47, 0.85, 1)]
    for k, (x, y, scale, pink) in enumerate(spots):
        a = k * 1.7
        for s in (0.5, -0.4, 2.4):
            c.leaf(x, y, 0.036 * scale, 0.0078 * scale, rgb(0.480, 0.620, 0.560), a + s)
        c.flower(x, y, 0.0215 * scale, 5, rgb(0.930, 0.690, 0.710) if pink else rgb(0.965, 0.955, 0.925), rgb(0.960, 0.810, 0.450), a)
        c.ellipse(x + 0.060 * np.cos(a + 2), y + 0.060 * np.sin(a + 2), 0.0036, 0.0036, rgb(0.880, 0.905, 0.930))
        c.ellipse(x + 0.052 * np.cos(a + 4), y + 0.052 * np.sin(a + 4), 0.0028, 0.0028, rgb(0.930, 0.750, 0.760))
    c.paper()


@texture
def kagit_gizli(c):
    """Kedi için hazırlanan odanın kâğıdı: gün batımı pembesi üstünde balıklar ve yıldızlar."""
    c.color[:] = rgb(0.930, 0.700, 0.560)
    fish, fin = rgb(0.985, 0.915, 0.790), rgb(0.970, 0.830, 0.610)
    for k, (x, y, flip) in enumerate(((0.10, 0.10, 1), (0.40, 0.10, -1), (0.25, 0.25, -1), (0.55, 0.25, 1), (0.10, 0.40, -1), (0.40, 0.40, 1), (0.25, 0.55, 1), (0.55, 0.55, -1))):
        a = 0.22 * (-1) ** k
        for s in (-1, 1):
            c.leaf(x - flip * 0.026, y, 0.034, 0.0095, fin, (np.pi if flip > 0 else 0) + s * 0.5 + a)
        c.ellipse(x, y, 0.034, 0.0185, fish, a)
        c.ellipse(x + flip * 0.017, y - 0.0045, 0.0030, 0.0030, rgb(0.330, 0.220, 0.200))
        c.stroke([(x + flip * 0.004 * np.cos(t) - flip * 0.002, y + 0.011 * np.sin(t)) for t in np.linspace(-1.2, 1.2, 7)], 0.0018, fin)
        star = [(x + 0.15 + (0.0125 if j % 2 == 0 else 0.0052) * np.sin(j * np.pi / 5), y - (0.0125 if j % 2 == 0 else 0.0052) * np.cos(j * np.pi / 5)) for j in range(11)]
        c.stroke(star, 0.0032, rgb(0.990, 0.860, 0.500))
        c.ellipse(x + 0.15, y, 0.0062, 0.0062, rgb(0.990, 0.860, 0.500))
    c.paper()


@texture
def siva(c):
    """Badanalı duvar: rengi malzemeden gelir, burada yalnızca fırça izi ve dalga var."""
    cloud = c.noise(0.25, 0.25) * 0.5 + c.noise(0.06, 0.06) * 0.35
    brush = c.noise(0.004, 0.030) * 0.5 + c.noise(0.030, 0.004) * 0.5
    c.color = np.ones_like(c.color) * (0.965 + 0.022 * cloud + 0.012 * brush)[..., None]
    c.height = 0.00045 * c.noise(0.05, 0.05) + 0.00014 * brush


# --- Fayans ve lambri ----------------------------------------------------------------------------------------------------------

@texture
def fayans_mutfak(c):
    """Krem duvar fayansı: nane yeşili kuşak, arada elle boyanmış çiçekler."""
    column, row, edge, fu, fv, count = grid(c, 0.15, 0.0035)
    tone = c.rng.uniform(-1, 1, (count, count))[row, column]
    c.color = np.broadcast_to(rgb(0.950, 0.915, 0.830), c.color.shape) * (1 + 0.020 * tone)[..., None]
    band = (row == 1) | (row == 9)
    c.color = np.where(band[..., None], rgb(0.610, 0.765, 0.680) * (1 + 0.035 * tone)[..., None], c.color)
    for column_, row_ in ((1, 3), (4, 5), (7, 3), (9, 6), (2, 7), (6, 7)):
        x, y = (column_ + 0.5) * 0.15, (row_ + 0.5) * 0.15
        for a in range(4):
            c.leaf(x, y, 0.050, 0.0095, rgb(0.440, 0.620, 0.500), np.pi / 4 + a * np.pi / 2)
        c.flower(x, y, 0.027, 6, rgb(0.850, 0.440, 0.330), rgb(0.960, 0.800, 0.420))
    glaze(c, edge, rgb(0.800, 0.780, 0.720))


@texture
def fayans_banyo(c):
    """Parlak beyaz fayans: tek sıra deniz mavisi kuşak, arada deniz kabukları."""
    column, row, edge, fu, fv, count = grid(c, 0.12, 0.0030)
    tone = c.rng.uniform(-1, 1, (count, count))[row, column]
    c.color = np.broadcast_to(rgb(0.915, 0.950, 0.945), c.color.shape) * (1 + 0.018 * tone)[..., None]
    c.color = np.where((row == 2)[..., None], rgb(0.480, 0.700, 0.760) * (1 + 0.05 * tone)[..., None], c.color)
    for column_, row_ in ((1, 5), (5, 8), (9, 4), (12, 7), (3, 10), (7, 11), (11, 11)):
        x, y = (column_ + 0.5) * 0.12, (row_ + 0.5) * 0.12
        shell = rgb(0.560, 0.740, 0.800)
        for a in np.linspace(-1.0, 1.0, 7):
            c.leaf(x, y + 0.026, 0.050, 0.0065, shell, -np.pi / 2 + a)
        c.ellipse(x, y + 0.027, 0.011, 0.0065, shell)
    glaze(c, edge, rgb(0.780, 0.830, 0.830))


@texture
def lambri(c):
    """Dikey ahşap kaplama: rengi malzemeden gelir."""
    wide = 0.10
    across = c.x / wide - np.floor(c.x / wide)
    edge = np.minimum(across, 1 - across) * wide
    bead = np.exp(-((np.abs(across - 0.5) * wide - 0.040) / 0.0020) ** 2)
    fine = c.noise(0.0012, 0.070)
    c.color = np.ones_like(c.color) * (0.975 + 0.012 * fine)[..., None]
    c.color *= (0.72 + 0.28 * smooth(0.0, 0.0032, edge))[..., None]
    c.height = 0.0022 * smooth(0.0, 0.0050, edge) - 0.0007 * bead + 0.00005 * fine


# --- Dışarısı ----------------------------------------------------------------------------------------------------------------------

@texture
def cim(c):
    blades = c.noise(0.010, 0.030) * 0.5 + c.noise(0.006, 0.006) * 0.5
    cloud = c.noise(0.35, 0.35)
    mix = np.clip(0.5 + 0.30 * blades + 0.22 * cloud, 0, 1)
    c.color = rgb(0.300, 0.450, 0.170) + (rgb(0.560, 0.700, 0.330) - rgb(0.300, 0.450, 0.170)) * mix[..., None]
    c.height = 0.006 * blades


@texture
def kiremit(c):
    row = np.floor(c.y / 0.20).astype(int)
    fv = c.y / 0.20 - np.floor(c.y / 0.20)
    u = c.x / 0.15 + 0.5 * (row % 2)
    fu = u - np.floor(u)
    tone = c.rng.uniform(-1, 1, (6, 16))[row % 6, np.floor(u).astype(int) % 8]
    c.color = rgb(0.690, 0.350, 0.250) * (1 + 0.10 * tone + 0.05 * c.noise(0.02, 0.02))[..., None]
    curve = np.sqrt(np.clip(1 - (2 * fu - 1) ** 2, 0, 1))
    c.color *= ((0.55 + 0.45 * smooth(0.0, 0.25, curve)) * (0.60 + 0.40 * smooth(0.0, 0.10, fv)))[..., None]
    c.height = 0.030 * curve + 0.015 * fv


def main():
    arguments = sys.argv[sys.argv.index("--") + 1:]
    folder, wanted = Path(arguments[0]), arguments[1:] or list(BUILDS)
    folder.mkdir(parents=True, exist_ok=True)
    for name in wanted:
        canvas = Canvas(name, seed=11 + list(BUILDS).index(name))
        BUILDS[name](canvas)
        canvas.save(folder, name)
        print(f"DOKU {name}: {SIZES[name][1]} piksel, {SIZES[name][0]} m")


main()
