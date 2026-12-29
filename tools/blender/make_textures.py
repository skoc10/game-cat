"""Evin duvar kâğıtlarını, fayanslarını, parkesini ve desenli tavanlarını hesapla çizer; hiçbiri fotoğraf değildir.

Her doku dikişsiz tekrar eder. Kenarının kaç metre olduğu SIZES tablosundadır; duvarların UV'si metre
olduğu için game/world/surfaces içindeki malzemeler bu değere böler.

Kullanım: blender --background --factory-startup --python tools/blender/make_textures.py -- assets/textures [ad ...]
"""

import math
import sys
from pathlib import Path

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kawaii import bulut_cizgisi, kalp_cizgisi, kedi_cizgisi, tavsan_cizgisi, yildiz_cizgisi, yuvarla  # noqa: E402

# ad: (kenar uzunluğu metre, piksel)
SIZES = {
    "parke": (1.68, 2048), "karo_mutfak": (1.20, 1024), "karo_banyo": (0.80, 1024),
    "kagit": (0.60, 1024), "kagit_salon": (0.96, 1024), "kagit_hol": (0.96, 1024), "kagit_yatak": (0.96, 1024), "kagit_gizli": (0.96, 1024),
    "kagit_kedi": (0.96, 1024), "kagit_mutfak": (0.96, 1024), "kagit_banyo": (0.96, 1024), "tavan_kedi": (2.40, 1024), "tavan_yatak": (1.60, 1024),
    "siva": (1.60, 1024), "fayans_mutfak": (1.50, 2048), "fayans_banyo": (1.68, 2048), "lambri": (0.40, 1024),
    "cim": (3.00, 1024), "kiremit": (1.20, 1024), "kazi_kazan": (1.52, 1536),
}
# Duvar kâğıtlarının lifi aynıdır: normal haritası tek dosyadır (kagit_n.png), renkleri ayrı.
ONLY_COLOR = ("kagit_", "tavan_", "kazi_")
ONLY_NORMAL = ("kagit",)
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

    def shape(self, outline, x, y, color, angle=0.0, strength=1.0, blur=1.0):
        """(sağa, yukarı) metre noktalarından kapalı biçim. Yalnızca kendi karesindeki piksellere dokunur."""
        co, si = math.cos(angle), math.sin(angle)
        points = np.array([(px * co - py * si, -(px * si + py * co)) for px, py in outline])
        step, edge = self.size / self.pixels, self.edge * blur
        low = np.floor((points.min(0) + (x, y) - edge * 2) / step).astype(int)
        high = np.ceil((points.max(0) + (x, y) + edge * 2) / step).astype(int)
        columns, rows = np.arange(low[0], high[0] + 1), np.arange(low[1], high[1] + 1)
        px, py = np.meshgrid((columns + 0.5) * step - x, (rows + 0.5) * step - y)
        near, inside = np.full(px.shape, 1e9), np.zeros(px.shape, dtype=bool)
        for (x0, y0), (x1, y1) in zip(points, np.roll(points, -1, 0)):
            ex, ey, wx, wy = x1 - x0, y1 - y0, px - x0, py - y0
            along = np.clip((wx * ex + wy * ey) / (ex * ex + ey * ey + 1e-15), 0, 1)
            near = np.minimum(near, (wx - ex * along) ** 2 + (wy - ey * along) ** 2)
            if y0 != y1:
                inside ^= ((y0 > py) != (y1 > py)) & (px < x0 + wy * ex / ey)
        far = np.where(inside, -1, 1) * np.sqrt(near)
        cover = (1 - smooth(-edge * 0.5, edge, far)) * strength
        spot = np.ix_(rows % self.pixels, columns % self.pixels)
        self.color[spot] += (np.asarray(color) - self.color[spot]) * cover[..., None]

    def paper(self, amount=0.014):
        """Kâğıt dokusu: çok ince liflilik ve hafif ton oynaması."""
        fiber = self.noise(0.0012, 0.008) * 0.5 + self.noise(0.007, 0.0012) * 0.5
        self.color *= (1 + amount * fiber + amount * 0.8 * self.noise(0.12, 0.12))[..., None]

    def save(self, folder, name):
        self.color = np.clip(self.color, 0, 1)
        if name not in ONLY_NORMAL:
            write(folder / f"{name}.jpg", self.color, "JPEG", "sRGB")
        if name.startswith(ONLY_COLOR):
            return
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


# --- Motifler: hepsi (x, y) çevresine, size metre genişliğinde çizilir ---------------------------------------------------

PINK, ROSE, BERRY = rgb(0.985, 0.690, 0.760), rgb(0.955, 0.540, 0.660), rgb(0.930, 0.380, 0.470)
CREAM, WHITE, LEMON = rgb(1.000, 0.955, 0.870), rgb(1.000, 0.990, 0.985), rgb(1.000, 0.865, 0.480)
MINT, SKY, LILAC, PEACH = rgb(0.640, 0.880, 0.780), rgb(0.640, 0.820, 0.970), rgb(0.800, 0.720, 0.960), rgb(1.000, 0.780, 0.650)
LEAF, INK, BLUSH = rgb(0.500, 0.760, 0.540), rgb(0.360, 0.260, 0.310), rgb(1.000, 0.620, 0.660)


def oval(x, y, a, b, count=28):
    return [(x + a * math.cos(2 * math.pi * k / count), y + b * math.sin(2 * math.pi * k / count)) for k in range(count)]


def band(x, y, radius, start, end, width, count=14):
    """Derece olarak iki açı arasında kalın yay."""
    angles = [math.radians(start + (end - start) * k / count) for k in range(count + 1)]
    return ([(x + (radius + width / 2) * math.cos(a), y + (radius + width / 2) * math.sin(a)) for a in angles]
            + [(x + (radius - width / 2) * math.cos(a), y + (radius - width / 2) * math.sin(a)) for a in angles[::-1]])


def heart(c, x, y, size, color, angle=0.0, strength=1.0):
    c.shape(kalp_cizgisi(size), x, y, color, angle, strength)


def star(c, x, y, size, color, angle=0.0, strength=1.0):
    c.shape(yildiz_cizgisi(size), x, y, color, angle, strength)


def face(c, x, y, size, angle=0.0, mood="mutlu", ink=INK, drop=0.0):
    """Minik yüz: gözler, ağız, yanaklar. size başın eni."""
    for s in (-1, 1):
        if mood == "uykulu":
            c.shape(band(s * size * 0.20, drop * size, size * 0.068, 200, 340, size * 0.030), x, y, ink, angle)
        elif mood == "gulen":
            c.shape(band(s * size * 0.20, (drop - 0.03) * size, size * 0.068, 20, 160, size * 0.030), x, y, ink, angle)
        else:
            c.shape(oval(s * size * 0.20, drop * size, size * 0.044, size * 0.056), x, y, ink, angle)
            c.shape(oval(s * size * 0.20 + size * 0.014, (drop + 0.018) * size, size * 0.015, size * 0.017), x, y, WHITE, angle)
        c.shape(band(s * size * 0.036, (drop - 0.095) * size, size * 0.036, 190, 350, size * 0.022), x, y, ink, angle)
        c.shape(oval(s * size * 0.305, (drop - 0.100) * size, size * 0.052, size * 0.034), x, y, BLUSH, angle, 0.85)


def cat(c, x, y, size, color, inner=PINK, angle=0.0, mood="mutlu", patch=None):
    c.shape(kedi_cizgisi(size, size * 0.90), x, y, color, angle)
    for s in (-1, 1):
        ear = [(s * size * 0.385, size * 0.215), (s * size * 0.375, size * 0.365), (s * size * 0.235, size * 0.300)]
        c.shape(ear, x, y, inner, angle)
    if patch is not None:
        c.shape(oval(size * 0.205, size * 0.02, size * 0.150, size * 0.170), x, y, patch, angle, 0.8)
    face(c, x, y, size, angle, mood, drop=-0.06)


def bunny(c, x, y, size, color, inner=PINK, angle=0.0, mood="uykulu"):
    c.shape(tavsan_cizgisi(size), x, y, color, angle)
    for s in (-1, 1):
        c.shape([(px * 0.5 + s * size * 0.21, py * 0.62 + size * 0.71) for px, py in oval(0, 0, size * 0.125, size * 0.46)], x, y, inner, angle)
    face(c, x, y, size, angle, mood, drop=0.02)


def cloud(c, x, y, wide, tall, color, strength=1.0, mood=None, blur=1.0):
    c.shape(bulut_cizgisi(wide, tall), x, y, color, 0.0, strength, blur)
    if mood:
        face(c, x, y, wide * 0.62, 0.0, mood, drop=-0.04)


def paw(c, x, y, size, color, angle=0.0, strength=1.0):
    c.shape(oval(0, -size * 0.13, size * 0.255, size * 0.215), x, y, color, angle, strength)
    for px, py, a, b in ((-0.335, 0.085, 0.088, 0.115), (-0.125, 0.265, 0.092, 0.125), (0.125, 0.265, 0.092, 0.125), (0.335, 0.085, 0.088, 0.115)):
        c.shape(oval(px * size, py * size, a * size, b * size), x, y, color, angle, strength)


def blossom(c, x, y, size, color, heart_color=LEMON, angle=0.0):
    """Kiraz çiçeği: yaprak uçları çentikli."""
    for k in range(5):
        a = angle + 2 * math.pi * k / 5
        petal = [(px * 0.62, py * 0.92 + size * 0.255) for px, py in kalp_cizgisi(size * 0.50)]
        c.shape(petal, x, y, color, a)
        c.shape([(size * 0.012 * s, size * h) for s, h in ((-1, 0.08), (1, 0.08), (0.5, 0.24), (-0.5, 0.24))], x, y, np.asarray(color) * 0.88, a, 0.8)
    c.shape(oval(0, 0, size * 0.082, size * 0.082), x, y, heart_color)


def bow(c, x, y, size, color, angle=0.0):
    dark = np.asarray(color) * 0.90
    for s in (-1, 1):
        c.shape([(s * size * u, size * v) for u, v in ((0.04, 0.05), (0.06, -0.05), (0.26, -0.34), (0.13, -0.40))][::s], x, y, dark, angle)
        loop = [(0.02, 0.0), (0.20, 0.19), (0.42, 0.25), (0.50, 0.12), (0.50, -0.12), (0.42, -0.23), (0.20, -0.17)]
        c.shape([(s * size * u, size * v) for u, v in loop], x, y, color, angle)
        c.shape([(s * size * u, size * v) for u, v in ((0.08, 0.0), (0.30, 0.10), (0.36, 0.0), (0.30, -0.10))], x, y, dark, angle, 0.7)
    c.shape(oval(0, 0, size * 0.085, size * 0.105), x, y, np.asarray(color) * 0.95, angle)


def berry(c, x, y, size, angle=0.0, mood=None):
    """Çilek."""
    body = [(0.0, -0.50), (-0.20, -0.36), (-0.38, -0.08), (-0.42, 0.14), (-0.30, 0.32), (0.0, 0.36), (0.30, 0.32), (0.42, 0.14), (0.38, -0.08), (0.20, -0.36)]
    c.shape(yuvarla([(px * size, py * size) for px, py in body], 0.42, 4), x, y, BERRY, angle)
    c.shape([(px * size, py * size) for px, py in ((-0.30, 0.10), (-0.22, 0.24), (-0.12, 0.27), (-0.20, 0.08))], x, y, rgb(1.0, 0.66, 0.70), angle, 0.7)
    for px, py in ((-0.24, -0.04), (0.0, 0.06), (0.24, -0.04), (-0.12, -0.20), (0.12, -0.20), (0.0, -0.34)):
        if not mood or py < -0.15:
            c.shape(oval(px * size, py * size, size * 0.022, size * 0.034, 12), x, y, CREAM, angle)
    for k in range(5):
        a = math.radians(-64 + 32 * k)
        tip, side = (math.sin(a) * 0.30, 0.34 + math.cos(a) * 0.10 - abs(math.sin(a)) * 0.16), 0.055
        c.shape([(px * size, py * size) for px, py in ((-side, 0.36), tip, (side, 0.36), (0.0, 0.42))], x, y, LEAF, angle)
    c.shape([(px * size, py * size) for px, py in ((-0.02, 0.36), (0.02, 0.36), (0.05, 0.52), (0.01, 0.53))], x, y, LEAF, angle)
    if mood:
        face(c, x, y, size * 0.86, angle, mood)


def fish(c, x, y, size, color, fin, angle=0.0, flip=1):
    c.shape([(flip * px * size, py * size) for px, py in ((-0.22, 0.0), (-0.50, 0.24), (-0.44, 0.0), (-0.50, -0.24))], x, y, fin, angle)
    c.shape([(flip * (px + size * 0.08), py) for px, py in oval(0, 0, size * 0.36, size * 0.225, 36)], x, y, color, angle)
    c.shape([(flip * px * size, py * size) for px, py in ((-0.06, 0.20), (0.06, 0.33), (0.20, 0.17))], x, y, fin, angle)
    c.shape(band(flip * size * 0.04, 0, size * 0.13, -50, 50, size * 0.024) if flip > 0 else band(-size * 0.04, 0, size * 0.13, 130, 230, size * 0.024), x, y, fin, angle)
    c.shape(oval(flip * size * 0.27, size * 0.045, size * 0.034, size * 0.040), x, y, INK, angle)
    c.shape(oval(flip * size * 0.25, -size * 0.060, size * 0.036, size * 0.022), x, y, BLUSH, angle, 0.8)


def moon(c, x, y, size, color, angle=0.0, mood="uykulu"):
    r = size / 2
    outer = [(r * math.cos(math.radians(a)), r * math.sin(math.radians(a))) for a in range(58, 303, 7)]
    inner = [(r * 0.42 + r * 0.82 * math.cos(math.radians(a)), r * 0.82 * math.sin(math.radians(a))) for a in range(277, 82, -7)]
    c.shape(outer + inner, x, y, color, angle)


def rainbow(c, x, y, size, strength=1.0):
    for k, color in enumerate((rgb(1.0, 0.70, 0.74), rgb(1.0, 0.86, 0.62), rgb(0.72, 0.90, 0.76), rgb(0.70, 0.84, 0.98))):
        c.shape(band(0, 0, size * (0.44 - 0.075 * k), 0, 180, size * 0.076, 26), x, y, color, 0.0, strength)
    for s in (-1, 1):
        cloud(c, x + s * size * 0.33, y + size * 0.02, size * 0.42, size * 0.22, WHITE, strength)


# --- Zeminler ---------------------------------------------------------------------------------------------------------

@texture
def parke(c):
    """Boyuna döşenmiş açık huş tahtalar; her tahtanın tonu, damarı ve budağı başka."""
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
    dark, light = rgb(0.865, 0.700, 0.585), rgb(1.000, 0.905, 0.800)
    mix = np.clip(0.56 + 0.17 * tone - 0.20 * line + 0.10 * fine + 0.06 * c.noise(0.3, 0.5), 0, 1)
    c.color = dark + (light - dark) * mix[..., None]
    c.color *= (1 - 0.16 * pores)[..., None]
    c.color *= rgb(1.0, 0.985, 0.975) ** tone[..., None]
    for k in range(3):
        x, y = (c.rng.integers(count) + c.rng.uniform(0.3, 0.7)) * wide, c.rng.uniform(0, c.size)
        dx, dy = c.local(x, y)
        far = np.sqrt((dx / 0.010) ** 2 + (dy / 0.017) ** 2)
        same = row == int(x // wide)
        c.color *= np.where(same, 1 - 0.30 * np.exp(-far ** 2) - 0.07 * np.exp(-((far - 1.8) / 0.4) ** 2), 1)[..., None]
    gap = smooth(0.0, 0.0022, edge)
    c.color *= (0.62 + 0.38 * gap)[..., None]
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
    """Süt beyazı ve çilekli süt rengi damalı yer karosu; bazı beyazlarda kalp."""
    column, row, edge, fu, fv, count = grid(c, 0.30, 0.005)
    tone = c.rng.uniform(-1, 1, (count, count))[row, column]
    dark = (column + row) % 2 == 0
    c.color = np.where(dark[..., None], rgb(0.975, 0.700, 0.750), rgb(1.000, 0.965, 0.950))
    cloud_ = c.noise(0.05, 0.05) * 0.5 + c.noise(0.012, 0.012) * 0.3
    c.color = c.color * (1 + 0.020 * tone + 0.022 * cloud_)[..., None]
    for x, y, size in ((0.45, 0.15, 0.115), (1.05, 0.75, 0.115)):
        heart(c, x, y, size, rgb(0.975, 0.700, 0.750))
    for x, y in ((0.15, 0.45), (0.75, 1.05)):
        paw(c, x, y - 0.004, 0.120, rgb(0.980, 0.760, 0.800))
    c.color *= (1 - 0.06 * (1 - smooth(0.0, 0.022, edge)))[..., None]
    glaze(c, edge, rgb(0.930, 0.860, 0.850))


@texture
def karo_banyo(c):
    """Minik altıgen mozaik: beyazların arasında çiçekler."""
    columns, rows = 16, 18
    wide, tall = c.size / columns, c.size / rows
    best, cell = np.full(c.x.shape, 9.0), np.zeros(c.x.shape, dtype=int)
    second = np.full(c.x.shape, 9.0)
    base = np.floor(c.y / tall).astype(int)
    for dr in (-1, 0, 1, 2):
        r = base + dr
        shift = 0.5 * (r % 2)
        q = np.round(c.x / wide - shift - 0.5)
        for dq in (-1, 0, 1):
            qq = q + dq
            far = np.hypot(c.x - (qq + shift + 0.5) * wide, (c.y - (r + 0.5) * tall) * (wide * 0.866 / tall))
            closer = far < best
            second = np.where(closer, best, np.minimum(second, far))
            cell = np.where(closer, (r % rows) * columns + (qq.astype(int) % columns), cell)
            best = np.minimum(best, far)
    edge = (second - best) / 2 - 0.0012
    colors = np.tile(rgb(0.985, 0.985, 0.975), (columns * rows, 1)) * (1 + 0.018 * c.rng.uniform(-1, 1, (columns * rows, 1)))
    petals = (rgb(0.985, 0.700, 0.770), rgb(0.640, 0.840, 0.960), rgb(0.810, 0.740, 0.960), rgb(0.690, 0.900, 0.810), rgb(1.000, 0.800, 0.690), rgb(0.985, 0.700, 0.770))
    for k, (r, q) in enumerate(((1, 2), (1, 10), (7, 6), (7, 14), (13, 2), (13, 10))):
        near = [(r, q - 1), (r, q + 1)] + [(r + d, q + e) for d in (-1, 1) for e in ((0, 1) if r % 2 else (-1, 0))]
        for a, b in near:
            colors[(a % rows) * columns + b % columns] = petals[k]
        colors[(r % rows) * columns + q % columns] = rgb(1.000, 0.880, 0.520)
    c.color = colors[cell] * (1 + 0.014 * c.noise(0.02, 0.02))[..., None]
    glaze(c, edge, rgb(0.860, 0.900, 0.900), 0.00010)


# --- Duvar kâğıtları -------------------------------------------------------------------------------------------------------

@texture
def kagit(c):
    """Bütün duvar kâğıtlarının ortak lifi; yalnızca normal haritası yazılır."""
    c.height = 0.00005 * (c.noise(0.0008, 0.006) * 0.5 + c.noise(0.005, 0.0008) * 0.5)


def scatter(c, count, gap, taken, margin=0.0):
    """Büyük motiflerin arasına düşen boş noktalar; taken: (x, y, yarıçap)."""
    made = []
    for _ in range(4000):
        if len(made) == count:
            break
        x, y = c.rng.uniform(0, c.size, 2)
        near = [(math.hypot((x - a + c.size / 2) % c.size - c.size / 2, (y - b + c.size / 2) % c.size - c.size / 2) - r) for a, b, r in taken]
        if min(near, default=9.0) > gap:
            made.append((x, y))
            taken.append((x, y, margin))
    return made


@texture
def kagit_salon(c):
    """Pudra pembesi geniş şeritler üstünde kiraz çiçekleri, kalpler, fiyonklar."""
    stripe = np.cos(c.x / 0.24 * 2 * np.pi)
    c.color = rgb(1.000, 0.905, 0.910) + (rgb(1.000, 0.955, 0.945) - rgb(1.000, 0.905, 0.910)) * smooth(-0.05, 0.05, stripe)[..., None]
    for x in np.arange(0.06, 0.96, 0.12):
        dx, _ = c.local(x, 0)
        c.paint(np.abs(dx) - 0.0012, rgb(0.985, 0.800, 0.830), 0.7)
    for k in range(4):
        for j in range(2):
            x, y = 0.24 * k + 0.12, 0.48 * j + (0.24 if k % 2 else 0.0) + 0.10
            blossom(c, x - 0.012, y, 0.088, rgb(0.990, 0.690, 0.765), angle=0.4 * k + j)
            blossom(c, x + 0.034, y + 0.052, 0.050, rgb(1.000, 0.800, 0.840), angle=1.0 + k)
            c.leaf(x - 0.030, y + 0.034, 0.042, 0.0090, rgb(0.640, 0.830, 0.640), 2.4)
            heart(c, x, y + 0.235, 0.046, (rgb(0.985, 0.660, 0.740), rgb(1.0, 0.800, 0.700))[(k + j) % 2], 0.25 * (-1) ** k)
            x += 0.12
            (heart if (k + j) % 2 else star)(c, x, y + 0.120, 0.026, rgb(0.985, 0.760, 0.800))
            if (k + j) % 2:
                bow(c, x, y - 0.120, 0.072, rgb(0.985, 0.720, 0.780))
            else:
                heart(c, x, y - 0.120, 0.030, WHITE)
    c.paper()


@texture
def kagit_hol(c):
    """Nane rengi gökyüzünde bulutlar ve gökkuşakları."""
    c.color[:] = rgb(0.760, 0.925, 0.860)
    taken = []
    for k, (x, y, kind) in enumerate(((0.16, 0.14, 0), (0.64, 0.14, 1), (0.40, 0.38, 2), (0.88, 0.38, 0), (0.16, 0.62, 1), (0.64, 0.62, 0), (0.40, 0.86, 0), (0.88, 0.86, 2))):
        if kind == 1:
            rainbow(c, x, y + 0.045, 0.200)
        else:
            cloud(c, x, y, 0.170, 0.092, WHITE, mood="uykulu" if kind == 0 else "mutlu")
            for s, color in ((-0.045, SKY), (0.0, PINK), (0.045, SKY)):
                c.shape([(px * 0.8, py) for px, py in kalp_cizgisi(0.017)], x + s, y + 0.066 + 0.010 * abs(s) / 0.045, color)
        taken.append((x, y, 0.105))
    for k, (x, y) in enumerate(scatter(c, 20, 0.022, taken, 0.045)):
        (star if k % 3 else heart)(c, x, y, 0.024 + 0.008 * (k % 2), (WHITE, rgb(1.0, 0.930, 0.700), rgb(0.990, 0.800, 0.840))[k % 3], k * 0.7)
    c.paper()


@texture
def kagit_yatak(c):
    """Lavanta rengi gecede ay, yıldızlar ve uyuyan tavşanlar."""
    c.color[:] = rgb(0.845, 0.785, 0.965)
    taken = []
    for k, (x, y, kind) in enumerate(((0.14, 0.16, 0), (0.62, 0.16, 1), (0.38, 0.40, 2), (0.86, 0.40, 0), (0.14, 0.64, 1), (0.62, 0.64, 0), (0.38, 0.88, 0), (0.86, 0.88, 2))):
        if kind == 0:
            moon(c, x, y, 0.120, rgb(1.000, 0.925, 0.680), 0.35)
            c.shape(band(-0.034, -0.002, 0.0075, 200, 340, 0.0035), x, y, INK)
            star(c, x + 0.034, y + 0.004, 0.036, rgb(1.000, 0.870, 0.500), 0.2)
        elif kind == 1:
            bunny(c, x, y + 0.026, 0.094, rgb(1.0, 0.985, 0.985), angle=0.12 * (-1) ** k)
        else:
            cloud(c, x, y, 0.150, 0.080, rgb(0.960, 0.940, 1.000), mood="uykulu")
        taken.append((x, y, 0.090))
    for k, (x, y) in enumerate(scatter(c, 24, 0.020, taken, 0.040)):
        star(c, x, y, (0.036, 0.020, 0.027)[k % 3], (rgb(1.0, 0.930, 0.690), WHITE, rgb(0.990, 0.800, 0.880))[k % 3], k * 0.9)
    c.paper()


@texture
def kagit_gizli(c):
    """Kedi için hazırlanan odanın kâğıdı: şeftali rengi üstünde balıklar, parti şapkaları, konfeti."""
    c.color[:] = rgb(1.000, 0.835, 0.760)
    taken = []
    tints = ((rgb(0.700, 0.860, 0.970), rgb(0.560, 0.760, 0.930)), (rgb(1.000, 0.950, 0.860), rgb(1.000, 0.860, 0.560)), (rgb(0.985, 0.700, 0.780), rgb(0.950, 0.560, 0.670)))
    for k, (x, y, kind) in enumerate(((0.14, 0.14, 0), (0.62, 0.14, 1), (0.38, 0.38, 0), (0.86, 0.38, 2), (0.14, 0.62, 2), (0.62, 0.62, 0), (0.38, 0.86, 1), (0.86, 0.86, 0))):
        if kind == 0:
            fish(c, x, y, 0.135, *tints[k % 3], 0.2 * (-1) ** k, 1 if k % 4 else -1)
        elif kind == 1:
            cat(c, x, y + 0.018, 0.098, WHITE, mood="gulen")
            c.shape([(-0.030, 0.026), (0.030, 0.026), (0.0, 0.092)], x, y, rgb(0.800, 0.720, 0.960))
            c.shape(oval(0, 0.094, 0.0095, 0.0095), x, y, LEMON)
        else:
            star(c, x, y, 0.082, rgb(1.000, 0.900, 0.560), 0.2)
            face(c, x, y, 0.066, 0.0, "gulen")
        taken.append((x, y, 0.085))
    for k, (x, y) in enumerate(scatter(c, 34, 0.012, taken, 0.030)):
        color = (rgb(0.985, 0.690, 0.760), rgb(0.700, 0.860, 0.970), WHITE, rgb(1.0, 0.920, 0.620), rgb(0.800, 0.730, 0.960))[k % 5]
        c.shape(oval(0, 0, 0.0085, 0.0085) if k % 2 else [(-0.011, -0.0035), (0.011, -0.0035), (0.011, 0.0035), (-0.011, 0.0035)], x, y, color, k * 1.1)
    c.paper()


@texture
def kagit_kedi(c):
    """Bebek mavisi üstünde renk renk kedi başları ve patiler."""
    c.color[:] = rgb(0.785, 0.905, 0.975)
    taken = []
    looks = ((WHITE, PINK, None), (rgb(1.0, 0.830, 0.690), rgb(1.0, 0.640, 0.620), None), (rgb(0.880, 0.850, 0.930), PINK, None), (WHITE, PINK, rgb(1.0, 0.800, 0.620)),
             (rgb(0.990, 0.790, 0.840), rgb(0.950, 0.560, 0.670), None), (rgb(1.0, 0.945, 0.840), PINK, rgb(0.780, 0.640, 0.590)))
    moods = ("mutlu", "gulen", "uykulu")
    for k, (x, y) in enumerate(((0.13, 0.13), (0.61, 0.13), (0.37, 0.37), (0.85, 0.37), (0.13, 0.61), (0.61, 0.61), (0.37, 0.85), (0.85, 0.85))):
        fur, inner, patch = looks[k % 6]
        cat(c, x, y, 0.120, fur, inner, 0.10 * (-1) ** (k // 2), moods[k % 3], patch)
        taken.append((x, y, 0.080))
    for k, (x, y) in enumerate(((0.37, 0.13), (0.85, 0.13), (0.13, 0.37), (0.61, 0.37), (0.37, 0.61), (0.85, 0.61), (0.13, 0.85), (0.61, 0.85))):
        paw(c, x, y, 0.066, (WHITE, rgb(0.985, 0.780, 0.830))[(k // 2 + k) % 2], 0.35 * (-1) ** k)
        taken.append((x, y, 0.045))
    for k, (x, y) in enumerate(scatter(c, 22, 0.016, taken, 0.035)):
        (heart if k % 2 else star)(c, x, y, 0.021, (rgb(1.0, 0.920, 0.640), rgb(0.990, 0.760, 0.810), WHITE)[k % 3], k * 0.8)
    c.paper()


@texture
def kagit_mutfak(c):
    """Kremalı pötikare üstünde çilekler ve kiraz çiçekleri."""
    pitch = 0.06
    base, tint = rgb(1.000, 0.975, 0.930), rgb(0.990, 0.800, 0.810)
    weave = 0.94 + 0.06 * np.sin((c.x + c.y) / 0.0030 * 2 * np.pi)
    a, b = (np.floor(c.x / pitch).astype(int) % 2 == 0), (np.floor(c.y / pitch).astype(int) % 2 == 0)
    amount = (a * 0.34 + b * 0.34) * weave
    c.color = base + (tint - base) * amount[..., None]
    for k, (x, y) in enumerate(((0.15, 0.15), (0.63, 0.15), (0.39, 0.39), (0.87, 0.39), (0.15, 0.63), (0.63, 0.63), (0.39, 0.87), (0.87, 0.87))):
        if k % 4 == 3:
            blossom(c, x, y, 0.086, WHITE, angle=0.5 * k)
            blossom(c, x + 0.052, y + 0.040, 0.046, WHITE, angle=k)
        else:
            c.leaf(x + 0.030, y - 0.030, 0.046, 0.011, LEAF, -0.6)
            berry(c, x, y, 0.094, 0.22 * (-1) ** k, "mutlu" if k % 4 == 0 else None)
        heart(c, (x + 0.24) % c.size, y, 0.030, rgb(0.985, 0.640, 0.700), 0.2)
    c.paper()


@texture
def kagit_banyo(c):
    """Su yeşili üstünde köpükler, damlalar, minik ördekler."""
    c.color[:] = rgb(0.800, 0.950, 0.945)
    taken = []
    for k, (x, y) in enumerate(((0.16, 0.18), (0.64, 0.18), (0.40, 0.50), (0.88, 0.50), (0.16, 0.82), (0.64, 0.82))):
        flip = 1 if k % 2 else -1
        yellow = rgb(1.000, 0.880, 0.480)
        c.shape(yuvarla([(flip * px, py) for px, py in ((-0.058, 0.026), (-0.050, -0.030), (0.0, -0.036), (0.046, -0.030), (0.050, 0.006), (0.012, 0.012), (-0.020, 0.000))], 0.42, 5), x, y, yellow)
        c.shape(oval(flip * 0.022, 0.024, 0.025, 0.025), x, y, yellow)
        c.shape(oval(flip * -0.008, -0.006, 0.020, 0.012), x, y, rgb(1.0, 0.810, 0.380))
        c.shape([(flip * px, py) for px, py in ((0.042, 0.026), (0.062, 0.021), (0.043, 0.013))], x, y, rgb(1.0, 0.620, 0.380))
        c.shape(oval(flip * 0.028, 0.029, 0.0032, 0.0040), x, y, INK)
        c.shape(oval(flip * 0.020, 0.018, 0.0045, 0.0030), x, y, BLUSH)
        taken.append((x, y, 0.070))
    for k, (x, y) in enumerate(scatter(c, 44, 0.014, taken, 0.036)):
        r = (0.030, 0.016, 0.022, 0.012)[k % 4]
        if k % 5 == 4:
            heart(c, x, y, 0.028, rgb(0.990, 0.770, 0.820))
            continue
        c.shape(oval(0, 0, r, r), x, y, WHITE, 0.0, 0.55)
        c.shape(band(0, 0, r, 0, 360, 0.0026, 40), x, y, WHITE)
        c.shape(oval(-r * 0.36, r * 0.38, r * 0.20, r * 0.15), x, y, WHITE)
    c.paper()


@texture
def tavan_kedi(c):
    """Gökyüzü: yumuşak kenarlı bulutlar."""
    c.color[:] = rgb(0.690, 0.865, 0.990)
    c.color += (0.018 * c.noise(0.5, 0.5))[..., None]
    for k, (x, y, wide, tall) in enumerate(((0.45, 0.40, 0.78, 0.36), (1.70, 0.62, 0.92, 0.42), (0.95, 1.30, 0.70, 0.32), (2.15, 1.55, 0.62, 0.30), (0.30, 1.85, 0.86, 0.38), (1.45, 2.08, 0.64, 0.28))):
        cloud(c, x, y + 0.018, wide, tall, rgb(0.830, 0.920, 1.000), 0.9, blur=9)
        cloud(c, x, y, wide * 0.97, tall * 0.94, WHITE, blur=5)
    for k, (x, y) in enumerate(((1.12, 0.18), (0.10, 1.15), (1.55, 1.18), (0.85, 0.80), (2.22, 1.05), (0.98, 1.72), (1.98, 2.08), (2.28, 0.12))):
        (star if k % 2 else heart)(c, x, y, 0.070, (rgb(1.0, 0.930, 0.700), rgb(0.990, 0.830, 0.880))[k % 2], k * 0.6)


@texture
def tavan_yatak(c):
    """Lavanta gökte yıldızlar; oyunda hafifçe parlar."""
    c.color[:] = rgb(0.780, 0.720, 0.950)
    c.color += (0.020 * c.noise(0.4, 0.4))[..., None]
    taken = [(0.40, 0.45, 0.20), (1.20, 1.20, 0.17)]
    moon(c, 0.40, 0.45, 0.300, rgb(1.000, 0.930, 0.700), 0.3)
    cloud(c, 1.20, 1.20, 0.34, 0.17, rgb(0.930, 0.905, 1.000), blur=2)
    for k, (x, y) in enumerate(scatter(c, 40, 0.050, taken, 0.040)):
        star(c, x, y, (0.090, 0.040, 0.062, 0.030)[k % 4], (rgb(1.0, 0.930, 0.690), WHITE, rgb(1.0, 0.850, 0.910), WHITE)[k % 4], k * 0.9)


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
    """Süt beyazı duvar fayansı: nane ve pembe kuşaklar, arada elle boyanmış çilekler, kalpler, kediler."""
    column, row, edge, fu, fv, count = grid(c, 0.15, 0.0035)
    tone = c.rng.uniform(-1, 1, (count, count))[row, column]
    c.color = np.broadcast_to(rgb(1.000, 0.965, 0.940), c.color.shape) * (1 + 0.014 * tone)[..., None]
    c.color = np.where(((row == 1) | (row == 9))[..., None], rgb(0.700, 0.900, 0.815) * (1 + 0.025 * tone)[..., None], c.color)
    c.color = np.where((((row == 1) | (row == 9)) & (column % 2 == 0))[..., None], rgb(0.985, 0.740, 0.780) * (1 + 0.025 * tone)[..., None], c.color)
    for k, (column_, row_) in enumerate(((1, 3), (4, 5), (7, 3), (9, 6), (2, 7), (6, 7), (0, 5), (8, 8), (5, 2), (3, 4))):
        x, y = (column_ + 0.5) * 0.15, (row_ + 0.5) * 0.15
        if k % 3 == 0:
            berry(c, x, y, 0.086, 0.2 * (-1) ** k, "mutlu" if k % 2 == 0 else None)
        elif k % 3 == 1:
            cat(c, x, y, 0.092, rgb(1.0, 0.850, 0.720) if k % 2 else rgb(0.985, 0.800, 0.850), mood="gulen")
        else:
            blossom(c, x, y, 0.092, rgb(0.985, 0.720, 0.780), angle=k)
    glaze(c, edge, rgb(0.925, 0.900, 0.880))


@texture
def fayans_banyo(c):
    """Parlak beyaz fayans: deniz mavisi ve pembe kuşak; arada ördek, balina, köpük."""
    column, row, edge, fu, fv, count = grid(c, 0.12, 0.0030)
    tone = c.rng.uniform(-1, 1, (count, count))[row, column]
    c.color = np.broadcast_to(rgb(0.965, 0.990, 0.985), c.color.shape) * (1 + 0.012 * tone)[..., None]
    c.color = np.where((row == 2)[..., None], rgb(0.600, 0.850, 0.910) * (1 + 0.03 * tone)[..., None], c.color)
    c.color = np.where((row == 3)[..., None], rgb(0.985, 0.780, 0.830) * (1 + 0.03 * tone)[..., None], c.color)
    for k, (column_, row_) in enumerate(((1, 5), (5, 8), (9, 5), (12, 7), (3, 10), (7, 11), (11, 11), (6, 5), (0, 8), (9, 9))):
        x, y = (column_ + 0.5) * 0.12, (row_ + 0.5) * 0.12
        if k % 3 == 0:
            whale = rgb(0.560, 0.790, 0.930)
            c.shape(yuvarla([(-0.044, 0.004), (-0.038, -0.022), (-0.010, -0.028), (0.022, -0.024), (0.034, -0.002), (0.050, 0.014), (0.036, 0.030), (0.028, 0.010), (0.012, 0.010), (-0.012, 0.024), (-0.036, 0.022)], 0.40, 4), x, y + 0.004, whale)
            c.shape(oval(-0.016, -0.016, 0.018, 0.007), x, y + 0.004, WHITE)
            c.shape(oval(-0.024, 0.000, 0.0032, 0.0040), x, y + 0.004, INK)
            c.shape(oval(-0.014, -0.007, 0.0046, 0.0030), x, y + 0.004, BLUSH)
            for s in (-1, 1):
                c.shape(band(-0.016 + s * 0.006, 0.030, 0.006, 90 - s * 90, 90 + s * 20, 0.0026), x, y + 0.004, whale)
        elif k % 3 == 1:
            yellow = rgb(1.000, 0.870, 0.450)
            c.shape(oval(-0.004, -0.012, 0.034, 0.019), x, y, yellow)
            c.shape(oval(0.014, 0.014, 0.019, 0.019), x, y, yellow)
            c.shape([(0.030, 0.016), (0.045, 0.011), (0.030, 0.006)], x, y, rgb(1.0, 0.600, 0.360))
            c.shape(oval(0.018, 0.018, 0.0027, 0.0034), x, y, INK)
        else:
            for dx, dy, r in ((-0.014, -0.006, 0.021), (0.018, 0.012, 0.014), (0.014, -0.020, 0.009)):
                c.shape(oval(dx, dy, r, r), x, y, rgb(0.780, 0.915, 0.975))
                c.shape(oval(dx - r * 0.35, dy + r * 0.38, r * 0.24, r * 0.18), x, y, WHITE)
    glaze(c, edge, rgb(0.860, 0.910, 0.915))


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
    c.color = rgb(0.420, 0.640, 0.330) + (rgb(0.690, 0.850, 0.500) - rgb(0.420, 0.640, 0.330)) * mix[..., None]
    c.height = 0.006 * blades


@texture
def kiremit(c):
    row = np.floor(c.y / 0.20).astype(int)
    fv = c.y / 0.20 - np.floor(c.y / 0.20)
    u = c.x / 0.15 + 0.5 * (row % 2)
    fu = u - np.floor(u)
    tone = c.rng.uniform(-1, 1, (6, 16))[row % 6, np.floor(u).astype(int) % 8]
    c.color = rgb(0.985, 0.640, 0.690) * (1 + 0.05 * tone + 0.05 * c.noise(0.02, 0.02))[..., None]
    curve = np.sqrt(np.clip(1 - (2 * fu - 1) ** 2, 0, 1))
    c.color *= ((0.72 + 0.28 * smooth(0.0, 0.25, curve)) * (0.74 + 0.26 * smooth(0.0, 0.10, fv)))[..., None]
    c.height = 0.030 * curve + 0.015 * fv


# --- Kazı kazan panosu -----------------------------------------------------------------------------------------------

def confetti(c, count, taken, area):
    """Alanın (x0, y0, x1, y1) içine serpilmiş renkli kâğıtlar ve yıldızlar."""
    tones = (BERRY, LEMON, MINT, SKY, LILAC, PEACH)
    made = 0
    while made < count:
        x, y = c.rng.uniform(area[0], area[2]), c.rng.uniform(area[1], area[3])
        if any(math.hypot(x - a, y - b) < r for a, b, r in taken):
            continue
        if made % 4 == 0:
            star(c, x, y, 0.036, tones[made % 6], made)
        else:
            c.shape([(-0.010, -0.004), (0.010, -0.004), (0.010, 0.004), (-0.010, 0.004)], x, y, tones[made % 6], made * 0.8)
        made += 1


@texture
def kazi_kazan(c):
    """Soldaki 1.10 metrelik şeridin üst yarısı (0.76 m) gizli resim, alt yarısı onu örten folyo; sağ yan boştur."""
    # Resim: altın balığını kucaklayan taçlı kedi; arkasında güneş ışınları ve gökkuşağı
    dx, dy = c.x - 0.55, c.y - 0.45
    ray = smooth(-0.10, 0.10, np.sin(np.arctan2(dy, dx) * 14))
    c.color[:] = rgb(1.000, 0.880, 0.900)
    c.color += (rgb(1.000, 0.950, 0.800) - c.color) * ray[..., None]
    c.color += (WHITE - c.color) * (np.exp(-(dx ** 2 + dy ** 2) / 0.05) * 0.9)[..., None]
    for s in (-1, 1):
        rainbow(c, 0.55 + s * 0.39, 0.27, 0.270)
        berry(c, 0.55 + s * 0.44, 0.59, 0.130, s * 0.18, "gulen")
    confetti(c, 90, [(0.55, 0.39, 0.31), (0.16, 0.23, 0.17), (0.94, 0.23, 0.17), (0.11, 0.59, 0.10), (0.99, 0.59, 0.10)], (0.03, 0.03, 1.07, 0.73))
    # Kedi: gövde, baş, taç ve kucağındaki balık
    c.shape(oval(0, 0, 0.165, 0.165, 40), 0.55, 0.660, WHITE)
    for s in (-1, 1):
        c.shape(oval(0, 0, 0.066, 0.040), 0.55 + s * 0.115, 0.728, rgb(0.985, 0.960, 0.950))
    cat(c, 0.55, 0.390, 0.330, WHITE, PINK, 0.0, "gulen", rgb(1.0, 0.840, 0.700))
    crown = [(-0.080, 0.0), (-0.092, 0.088), (-0.046, 0.046), (0.0, 0.108), (0.046, 0.046), (0.092, 0.088), (0.080, 0.0)]
    c.shape(crown, 0.55, 0.266, rgb(1.0, 0.780, 0.300))
    c.shape([(-0.080, 0.0), (-0.081, 0.018), (0.081, 0.018), (0.080, 0.0)], 0.55, 0.266, rgb(0.960, 0.660, 0.230))
    for px, py, tone in ((-0.092, 0.090, BERRY), (0.0, 0.110, SKY), (0.092, 0.090, BERRY)):
        c.shape(oval(px, py, 0.013, 0.013), 0.55, 0.266, tone)
    fish(c, 0.55, 0.620, 0.300, rgb(1.0, 0.700, 0.300), rgb(0.985, 0.520, 0.260))
    for s in (-1, 1):
        c.shape(oval(0, 0, 0.040, 0.030), 0.55 + s * 0.085, 0.672, WHITE)
        for k in (-1, 0, 1):
            c.shape(oval(k * 0.017, 0.012, 0.004, 0.011), 0.55 + s * 0.085, 0.672, rgb(0.930, 0.860, 0.870))
    for x, y, size, tone in ((0.34, 0.46, 0.052, BERRY), (0.76, 0.43, 0.060, ROSE), (0.30, 0.10, 0.050, ROSE), (0.80, 0.10, 0.056, BERRY)):
        heart(c, x, y, size, tone, (x - 0.55) * 0.8)
    # Folyo: gümüş pembe, patili, yıldızlı; çevresinde kesik çizgi
    low = 0.76
    foil = (c.y > low)[..., None]
    shine = np.sin((c.x * 0.8 + c.y) * 2 * math.pi / 0.55)
    silver = rgb(0.860, 0.800, 0.900) + (rgb(0.960, 0.900, 0.960) - rgb(0.860, 0.800, 0.900)) * smooth(-0.2, 1.0, shine)[..., None]
    c.color = np.where(foil, silver + (0.030 * c.noise(0.004, 0.004))[..., None], c.color)
    for k in range(5):
        for i in range(8):
            x, y = 0.07 + 0.137 * i + (0.068 if k % 2 else 0.0), low + 0.065 + 0.158 * k
            if x < 1.06:
                tone = (rgb(0.790, 0.700, 0.860), rgb(0.930, 0.740, 0.830))[(i + k) % 2]
                (paw if (i + k) % 3 else star)(c, x, y, 0.074 if (i + k) % 3 else 0.066, tone, (i * 7 + k * 3) % 5 * 0.25 - 0.5)
    for i in range(27):
        for y in (0.024, 0.736):
            c.shape([(-0.012, -0.0025), (0.012, -0.0025), (0.012, 0.0025), (-0.012, 0.0025)], 0.03 + 0.04 * i, low + y, WHITE)
    for i in range(18):
        for x in (0.024, 1.076):
            c.shape([(-0.0025, -0.012), (0.0025, -0.012), (0.0025, 0.012), (-0.0025, 0.012)], x, low + 0.04 + 0.04 * i, WHITE)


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
