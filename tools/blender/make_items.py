"""Evin eşyalarını üretir: modeller, çarpışma biçimleri ve kırık parçalar.

Her eşya assets/props/<ad>.glb olur; kırılanların bir de <ad>_parcalar.glb dosyası vardır.
Özel alanlar (kütle, malzeme, kırılma hızı) oyuna geçer ve game/world/item_import.gd bunlarla fizik nesnesini kurar.

Kullanım (proje klasöründen; ad verilmezse hepsi üretilir):
    blender --background --factory-startup --python tools/blender/make_items.py -- assets/props [ad ...]
"""

import math
import random
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import items_bath  # noqa: E402, F401
import items_bedroom  # noqa: E402, F401
import items_extra  # noqa: E402, F401
import items_hall  # noqa: E402, F401
import items_kitchen  # noqa: E402, F401
import items_living  # noqa: E402, F401
from registry import ITEMS, glazed, item, turn  # noqa: E402
from shapes import Model, curve, shatter, vessel, write_model, write_pieces  # noqa: E402


# --- Kırılanlar ---------------------------------------------------------------

@item(pieces=13, seed=4, kutle=0.22, malzeme="cam", kirilma=2.2, tasinir=True)
def bardak(m):
    m.lathe([(0, 0.001), (0.026, 0.001, 0.001), (0.0285, 0, 0.0015), (0.0300, 0.004, 0.002), (0.0365, 0.110, 0.0011),
             (0.0341, 0.110, 0.0011), (0.0278, 0.011, 0.005), (0, 0.010)], "cam_seffaf")
    m.hull_rings([(0.0285, 0), (0.030, 0.006), (0.0365, 0.110)])


@item(pieces=10, seed=7, kutle=0.32, malzeme="seramik", kirilma=2.7, tasinir=True)
def kupa(m):
    def paint(center, normal):
        inner = normal.x * center.x + normal.y * center.y < 0 or normal.z > 0.6
        return "krem" if inner else "renkli"
    m.lathe([(0, 0.003), (0.028, 0.003, 0.001), (0.0305, 0, 0.0015), (0.034, 0.001, 0.002), (0.0405, 0.012, 0.012),
             (0.0415, 0.092, 0.0019), (0.0372, 0.092, 0.0019), (0.0362, 0.012, 0.012), (0, 0.008)], paint)
    angles = [math.radians(a) for a in range(-84, 85, 14)]
    m.tube([(0.0385 + 0.0265 * math.cos(a), 0, 0.048 + 0.026 * math.sin(a)) for a in angles], 0.0062, "renkli", sides=12, flat=0.78, wide=(0, 1, 0))
    m.hull_rings([(0.032, 0), (0.0412, 0.014), (0.0415, 0.092)])
    m.hull_box((0.030, 0.010, 0.056), (0.053, 0, 0.048))


@item(pieces=11, seed=3, kutle=0.42, malzeme="seramik", kirilma=2.2, tasinir=True)
def tabak(m):
    m.lathe([(0, 0.003), (0.060, 0.003, 0.001), (0.063, 0, 0.0015), (0.069, 0, 0.0015), (0.076, 0.005, 0.004),
             (0.119, 0.021, 0.002), (0.120, 0.0245, 0.0015), (0.116, 0.0245, 0.002), (0.112, 0.0230), (0.103, 0.0196),
             (0.100, 0.0185), (0.098, 0.0177), (0.078, 0.0100, 0.010), (0, 0.0085)],
            lambda c, n: "mavi" if n.z > 0 and (0.103 < math.hypot(c.x, c.y) < 0.112 or 0.098 < math.hypot(c.x, c.y) < 0.100) else "krem",
            segments=48)
    m.hull_rings([(0.069, 0), (0.120, 0.0205), (0.120, 0.0245)], sides=20)


@item(pieces=10, seed=5, kutle=0.36, malzeme="seramik", kirilma=2.3, tasinir=True)
def kase(m):
    def paint(center, normal):
        inner = normal.x * center.x + normal.y * center.y < 0 or normal.z > 0.5
        return "krem" if inner else "turkuaz"
    m.lathe([(0, 0.004), (0.030, 0.004, 0.001), (0.032, 0, 0.0015), (0.038, 0, 0.0015), (0.041, 0.007, 0.003),
             (0.068, 0.030, 0.030), (0.0765, 0.066, 0.0017), (0.0725, 0.066, 0.0017), (0.063, 0.032, 0.030),
             (0.032, 0.011, 0.015), (0, 0.010)], paint)
    m.hull_rings([(0.036, 0), (0.066, 0.027), (0.0765, 0.066)])


@item(pieces=15, seed=2, kutle=0.9, malzeme="seramik", kirilma=2.0, tasinir=False)
def vazo_uzun(m):
    side = [(0.047, 0), (0.056, 0.020), (0.072, 0.065), (0.079, 0.110), (0.074, 0.158), (0.055, 0.205), (0.036, 0.240),
            (0.031, 0.266), (0.036, 0.288), (0.047, 0.303)]
    m.lathe(vessel(side, 0.0042, cuts=(0.112, 0.119, 0.126, 0.148, 0.155, 0.162)),
            glazed("turkuaz", "krem", [(0.112, 0.119, "krem"), (0.126, 0.148, "krem"), (0.155, 0.162, "krem")]))
    m.hull_rings([(0.047, 0), (0.072, 0.065), (0.079, 0.110), (0.074, 0.158), (0.036, 0.240)])
    m.hull_rings([(0.036, 0.236), (0.032, 0.266), (0.047, 0.303)])


@item(pieces=13, seed=9, kutle=0.8, malzeme="seramik", kirilma=2.0, tasinir=False)
def vazo_yuvarlak(m):
    side = [(0.046, 0), (0.063, 0.012), (0.085, 0.040), (0.094, 0.075), (0.085, 0.112), (0.064, 0.140), (0.050, 0.157),
            (0.050, 0.170), (0.060, 0.184)]
    m.lathe(vessel(side, 0.0042, cuts=(0.036, 0.040)), glazed("hardal", "krem", [(0, 0.036, "krem")]))
    m.hull_rings([(0.046, 0), (0.085, 0.040), (0.094, 0.075), (0.085, 0.112), (0.051, 0.157)])
    m.hull_rings([(0.051, 0.154), (0.060, 0.184)])


@item(pieces=13, seed=6, kutle=0.5, malzeme="cam", kirilma=2.8, tasinir=True)
def sise(m):
    m.lathe([(0, 0.005), (0.024, 0.006, 0.004), (0.033, 0, 0.003), (0.0365, 0.006, 0.004), (0.037, 0.160, 0.030),
             (0.0145, 0.206, 0.020), (0.0135, 0.254, 0.002), (0.0165, 0.256, 0.001), (0.0165, 0.268, 0.002),
             (0.0110, 0.268, 0.001), (0.0105, 0.206, 0.020), (0.0340, 0.156, 0.030), (0.0335, 0.012, 0.004), (0, 0.012)],
            "cam_yesil", segments=32)
    m.lathe([(0.0368, 0.052, 0), (0.0376, 0.052), (0.0376, 0.118), (0.0368, 0.118)], "kagit", segments=32)
    m.lathe([(0, 0.250), (0.0104, 0.250), (0.0112, 0.284, 0.002), (0, 0.284)], "mantar", segments=16)
    m.hull_rings([(0.034, 0), (0.037, 0.008), (0.037, 0.152), (0.016, 0.204)])
    m.hull_rings([(0.0165, 0.200), (0.0165, 0.284)], sides=10)


def saksi_ici(m):
    """Toprak ve bitki saksıyla kırılmaz; saksı kırılınca ayrı parçalar olarak düşerler."""
    m.lathe([(0, 0.020), (0.043, 0.020, 0.004), (0.0555, 0.090, 0.004), (0.030, 0.099, 0.010), (0, 0.100)], "toprak", segments=24)


def bitki(m):
    rng = random.Random(11)
    for i in range(15):
        around = i * 2.399 + rng.uniform(-0.2, 0.2)
        reach, height = rng.uniform(0.020, 0.085), rng.uniform(0.150, 0.245)
        reach *= 1.25 - (height - 0.150) / 0.19
        out = Vector((math.cos(around), math.sin(around), 0))
        base, tip = out * 0.012 + Vector((0, 0, 0.092)), out * reach + Vector((0, 0, height))
        bend = out * reach * 0.35 + Vector((0, 0, height * 0.86))
        m.tube([base.lerp(bend, t).lerp(bend.lerp(tip, t), t) for t in (0, 0.25, 0.5, 0.75, 1.0)], 0.0016, "yaprak_acik", sides=6)
        size = rng.uniform(0.020, 0.031)
        tilt = Matrix.Translation(tip) @ Matrix.Rotation(around, 4, "Z") @ Matrix.Rotation(math.radians(rng.uniform(18, 48)), 4, "Y")
        m.ball(size, (size * 0.45, 0, 0), "yaprak" if i % 3 else "yaprak_acik", scale=(1, 0.92, 0.16), segments=16, matrix=tilt)


@item(pieces=11, seed=8, kutle=0.9, malzeme="seramik", kirilma=2.2, tasinir=False, whole=(saksi_ici, bitki))
def saksi(m):
    m.lathe([(0, 0.0), (0.043, 0, 0.003), (0.0585, 0.086, 0.002), (0.0660, 0.087, 0.003), (0.0675, 0.112, 0.004),
             (0.0600, 0.112, 0.003), (0.0560, 0.088, 0.002), (0.0405, 0.007, 0.004), (0, 0.007)], "kiremit")
    m.hull_rings([(0.043, 0), (0.0585, 0.086), (0.0675, 0.088), (0.0675, 0.112)])
    m.hull_rings([(0.030, 0.110), (0.075, 0.175), (0.060, 0.235)], sides=10)


# --- Kırılmayanlar ------------------------------------------------------------

@item(kutle=0.40, malzeme="kagit", tasinir=True)
def kitap(m):
    book(m, 0.030, 0.150, 0.210)


@item(kutle=0.62, malzeme="kagit", tasinir=True)
def kitap_kalin(m):
    book(m, 0.046, 0.165, 0.235)


def book(m, thick, deep, tall):
    """Rafta duran kitap; sırtı öne (-Y) bakar."""
    m.box((thick - 0.006, deep - 0.008, tall - 0.010), (0, 0.001, tall / 2), "kagit", radius=0.001, steps=1)
    for side in (-1, 1):
        m.box((0.003, deep, tall), (side * (thick - 0.003) / 2, 0, tall / 2), "renkli", radius=0.0014, steps=2)
    m.tube([(0, -deep / 2 + 0.002, 0.0), (0, -deep / 2 + 0.002, tall)], thick / 2, "renkli", sides=16, flat=0.32, wide=(1, 0, 0))
    for z in (0.14, 0.20, 0.80, 0.86):
        m.tube([(0, -deep / 2 + 0.002, tall * z), (0, -deep / 2 + 0.002, tall * z + 0.003)], thick / 2 + 0.0005, "pirinc", sides=16,
               flat=0.36, wide=(1, 0, 0))
    m.hull_box((thick, deep + 0.006, tall), (0, -0.003, tall / 2))


@item(kutle=0.09, malzeme="yumusak", kure=0.055, sekme=0.35, tasinir=True)
def yumak(m):
    """Yan yana sarılmış iplik demetleri. Her demet bir öncekinin üstünden geçer, iç içe girmez."""
    rng = random.Random(5)
    middle, bundles, thick = Vector((0, 0, 0.055)), 11, 0.0041
    m.ball(0.0455, middle, "gul", segments=24)
    for bundle in range(bundles):
        z = 1 - 2 * ((bundle * 7) % bundles + 0.5) / bundles
        axis = Vector((math.sqrt(1 - z * z) * math.cos(bundle * 2.4), math.sqrt(1 - z * z) * math.sin(bundle * 2.4), z))
        side = axis.orthogonal().normalized()
        other, layer, shift = axis.cross(side), 0.0452 + 0.0006 * bundle, rng.uniform(-0.012, 0.012)
        for strand in range(5):
            off = shift + (strand - 2) * thick * 1.85
            radius, wobble = math.sqrt(layer ** 2 - off ** 2), rng.uniform(0, 6.28)
            m.tube([middle + axis * (off + 0.0004 * math.sin(3 * a + wobble)) + radius * (side * math.cos(a) + other * math.sin(a))
                    for a in (2 * math.pi * k / 26 for k in range(26))], thick, "gul", sides=8, closed=True)


@item(kutle=0.058, malzeme="yumusak", kure=0.033, sekme=0.75, tasinir=True)
def top(m):
    m.ball(0.033, (0, 0, 0.033), "kece", segments=32)
    seam = []
    for k in range(64):
        a = 2 * math.pi * k / 64
        point = Vector((math.cos(a) + 0.42 * math.cos(3 * a), math.sin(a) - 0.42 * math.sin(3 * a), 1.30 * math.sin(2 * a)))
        seam.append(point.normalized() * 0.0328 + Vector((0, 0, 0.033)))
    m.tube(seam, 0.0011, "krem", sides=6, closed=True)


@item(kutle=0.11, malzeme="metal", tasinir=True)
def teneke(m):
    ribs = [(0.0360, 0.020 + 0.006 * k + (0.003 if j else 0)) for k in range(2) for j in range(2)]
    m.lathe([(0, 0.002), (0.034, 0.002, 0.001), (0.0350, 0, 0.0008), (0.0375, 0, 0.0008), (0.0375, 0.003, 0.0008), (0.0362, 0.005)]
            + [(r + (0.0008 if i % 2 else 0), z - 0.012) for i, (r, z) in enumerate(ribs)]
            + [(0.0362, 0.105), (0.0375, 0.107, 0.0008), (0.0375, 0.110, 0.0008), (0.0350, 0.110, 0.0008), (0.0345, 0.106), (0, 0.106)],
            "metal")
    m.lathe([(0.0360, 0.022), (0.0368, 0.022), (0.0368, 0.094), (0.0360, 0.094)], "renkli")
    m.lathe([(0.0362, 0.050), (0.0371, 0.050), (0.0371, 0.066), (0.0362, 0.066)], "krem")
    m.hull_rings([(0.0375, 0), (0.0375, 0.110)])


@item(kutle=0.30, malzeme="ahsap", tasinir=True)
def cerceve(m):
    lean = turn("X", -11)
    for x in (-0.069, 0.069):
        m.box((0.022, 0.014, 0.200), (x, 0, 0.100), "ahsap_koyu", radius=0.004, matrix=lean)
    for z in (0.011, 0.189):
        m.box((0.146, 0.012, 0.021), (0, 0, z), "ahsap_koyu", radius=0.004, matrix=lean)
    m.box((0.120, 0.004, 0.160), (0, 0.002, 0.100), "gok", radius=0, matrix=lean)
    m.ball(0.045, (-0.022, 0.0005, 0.042), "yaprak", scale=(1.05, 0.02, 0.75), segments=20, matrix=lean)
    m.ball(0.040, (0.030, 0.0000, 0.038), "yaprak_acik", scale=(0.85, 0.02, 0.62), segments=20, matrix=lean)
    m.ball(0.013, (0.028, 0.0005, 0.140), "hardal", scale=(1, 0.05, 1), segments=20, matrix=lean)
    m.box((0.040, 0.004, 0.130), (0, 0.057, 0.064), "ahsap_koyu", radius=0.001, matrix=turn("X", 18, (0, 0.057, 0.064)))
    m.hull_box((0.160, 0.016, 0.200), (0, 0, 0.100), lean)
    m.hull_box((0.040, 0.070, 0.010), (0, 0.044, 0.005))


@item(kutle=0.16, malzeme="yumusak", kure=0.035, sekme=0.25, tasinir=True)
def elma(m):
    m.lathe(curve([(0, 0.0065), (0.007, 0.0025), (0.017, 0.0005), (0.028, 0.010), (0.0355, 0.027), (0.0375, 0.044), (0.032, 0.061),
                   (0.019, 0.069), (0.008, 0.064), (0, 0.057)], steps=4), "elma", segments=32)
    m.tube([(0, 0, 0.056), (0.001, 0, 0.068), (0.005, 0, 0.078)], 0.0014, "sap", sides=6)
    m.ball(0.011, (0.014, 0, 0.074), "yaprak", scale=(1, 0.5, 0.12), segments=12, matrix=turn("Y", -18, (0.005, 0, 0.074)))


@item(kutle=0.8, malzeme="yumusak", katman="mobilya")
def minder(m):
    half, cells, pinch = 0.23, 28, 0.09
    top, bottom = 0.085, 0.045

    def outline(u, v):
        return half * u * (1 - pinch * math.cos(math.pi * v / 2)), half * v * (1 - pinch * math.cos(math.pi * u / 2))

    def height(u, v, upper):
        dome = max(0.0, (1 - u * u) * (1 - v * v)) ** 0.42
        if not upper:
            return bottom - bottom * dome
        around = u * u + v * v
        folds = 0.0035 * math.cos(8 * math.atan2(v, u)) * math.exp(-((math.sqrt(around) - 0.33) ** 2) / 0.02)
        return bottom + top * dome * (1 - 0.36 * math.exp(-around / 0.05)) + folds

    shared, faces = {}, []
    def vertex(i, j, upper):
        edge = i in (0, cells) or j in (0, cells)
        key = (i, j, upper or edge)
        if key not in shared:
            u, v = 2 * i / cells - 1, 2 * j / cells - 1
            shared[key] = m.bm.verts.new((*outline(u, v), bottom if edge else height(u, v, upper)))
        return shared[key]
    for upper in (True, False):
        for i in range(cells):
            for j in range(cells):
                corners = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
                faces.append(m.bm.faces.new([vertex(a, b, upper) for a, b in corners]))
    m._finish(faces, "gul", None)
    steps = [2 * k / cells - 1 for k in range(cells)]
    rim = [(u, -1) for u in steps] + [(1, v) for v in steps] + [(-u, 1) for u in steps] + [(-1, -v) for v in steps]
    m.tube([(*outline(u, v), bottom) for u, v in rim], 0.0065, "krem", sides=8, closed=True)
    m.ball(0.021, (0, 0, height(0, 0, True) + 0.004), "hardal", scale=(1, 1, 0.42))
    m.hull([(*outline(u, v), bottom) for u, v in rim[::4]]
           + [(*outline(u, v), height(u, v, upper)) for u in (-0.6, 0, 0.6) for v in (-0.6, 0, 0.6) for upper in (True, False)])


@item(kutle=0.9, malzeme="kagit", katman="mobilya")
def kutu(m):
    w, d, h, t = 0.50, 0.40, 0.30, 0.005
    walls = [((w, d, t), (0, 0, t / 2)), ((t, d, h), (-w / 2, 0, h / 2)), ((t, d, h), (w / 2, 0, h / 2)),
             ((w, t, h), (0, -d / 2, h / 2)), ((w, t, h), (0, d / 2, h / 2))]
    for size, center in walls:
        m.box(size, center, "karton", radius=0.002, steps=1)
        m.hull_box([max(s, 0.012) for s in size], center)
    for side, angle in ((-1, 128), (1, 152)):
        m.box((d * 0.46, d * 0.98, t), (side * (w / 2 + d * 0.23), 0, h), "karton", radius=0.002, steps=1,
              matrix=turn("Y", side * (angle - 90), (side * w / 2, 0, h)))
    for side, angle in ((-1, 140), (1, 118)):
        m.box((w * 0.98, d * 0.46, t), (0, side * (d / 2 + d * 0.23), h), "karton", radius=0.002, steps=1,
              matrix=turn("X", -side * (angle - 90), (0, side * d / 2, h)))
    m.box((0.050, d + 0.004, 0.001), (0, 0, t + 0.001), "bant", radius=0)
    m.box((0.050, 0.0012, 0.070), (0, -d / 2 - 0.0032, 0.035), "bant", radius=0)


# --- Yerinden oynamayan mobilyalar --------------------------------------------

@item(malzeme="ahsap", katman="sabit")
def masa(m):
    w, d, h = 1.50, 0.85, 0.75
    m.box((w, d, 0.036), (0, 0, h - 0.018), "ahsap_koyu", radius=0.012, steps=4)
    m.hull_box((w, d, 0.036), (0, 0, h - 0.018))
    for y in (-1, 1):
        m.box((w - 0.24, 0.022, 0.085), (0, y * (d / 2 - 0.085), h - 0.078), "ahsap_koyu", radius=0.003, steps=2)
        m.hull_box((w - 0.24, 0.022, 0.085), (0, y * (d / 2 - 0.085), h - 0.078))
    for x in (-1, 1):
        m.box((0.022, d - 0.24, 0.085), (x * (w / 2 - 0.085), 0, h - 0.078), "ahsap_koyu", radius=0.003, steps=2)
        m.hull_box((0.022, d - 0.24, 0.085), (x * (w / 2 - 0.085), 0, h - 0.078))
        for y in (-1, 1):
            at = (x * (w / 2 - 0.085), y * (d / 2 - 0.085))
            m.lathe([(0, 0), (0.017, 0, 0.004), (0.022, 0.030, 0.010), (0.018, 0.060, 0.008), (0.030, 0.300, 0.100), (0.033, 0.520, 0.060),
                     (0.024, 0.560, 0.010), (0.034, 0.580, 0.008), (0.026, 0.602, 0.006), (0.036, 0.625, 0.006), (0.036, 0.714), (0, 0.714)],
                    "ahsap_koyu", segments=24, matrix=Matrix.Translation((*at, 0)))
            m.hull_rings([(0.026, 0), (0.034, 0.5), (0.036, 0.714)], sides=8, center=at)


@item(malzeme="ahsap", katman="sabit")
def sandalye(m):
    seat, w, d = 0.45, 0.42, 0.42
    m.box((w, d, 0.030), (0, 0, seat - 0.015), "ahsap_acik", radius=0.013, steps=4)
    m.hull_box((w, d, 0.030), (0, 0, seat - 0.015))
    for x in (-1, 1):
        for y in (-1, 1):
            foot, top_at = Vector((x * 0.185, y * 0.185, 0)), Vector((x * 0.160, y * 0.160, seat - 0.024))
            m.tube([foot.lerp(top_at, t) for t in (0, 0.12, 0.45, 0.80, 1.0)], [0.012, 0.015, 0.019, 0.016, 0.015], "ahsap_acik", sides=14)
            m.hull([foot.lerp(top_at, t) + Vector((a * 0.015, b * 0.015, 0)) for t in (0, 1) for a in (-1, 1) for b in (-1, 1)])
        m.tube([(x * 0.175, -0.172, 0.150), (x * 0.175, 0.172, 0.150)], 0.009, "ahsap_acik", sides=10)
        m.tube([(x * 0.178, 0.186, seat - 0.02), (x * 0.182, 0.205, 0.62), (x * 0.180, 0.235, 0.80), (x * 0.172, 0.258, 0.93)],
               [0.015, 0.016, 0.015, 0.012], "ahsap_acik", sides=14)
    for z, y, tall in ((0.885, 0.246, 0.062), (0.745, 0.222, 0.036), (0.615, 0.202, 0.036)):
        path = [(-0.172 + 0.344 * t, y + 0.026 * math.sin(math.pi * t), z) for t in (0, 0.2, 0.4, 0.6, 0.8, 1.0)]
        m.tube(path, tall / 2, "ahsap_acik", sides=14, flat=0.32, wide=(0, 0, 1))
    m.hull([(x, y + dy, z) for x in (-0.19, 0.19) for y, z in ((0.186, seat), (0.262, 0.94)) for dy in (-0.008, 0.026)])


@item(malzeme="ahsap", katman="sabit")
def kitaplik(m):
    w, d, h, t = 1.05, 0.34, 1.96, 0.026
    boards = [((t, d, h), (x * (w / 2 - t / 2), 0, h / 2)) for x in (-1, 1)]
    boards += [((w - 2 * t, d - 0.012, t), (0, 0.004, z)) for z in (0.085, 0.455, 0.825, 1.195, 1.565)]
    boards += [((w + 0.05, d + 0.03, 0.034), (0, -0.004, h)), ((w - 2 * t, 0.012, h - 0.02), (0, d / 2 - 0.008, h / 2))]
    boards += [((w - 2 * t, 0.018, 0.072), (0, -d / 2 + 0.022, 0.036))]
    for size, center in boards:
        m.box(size, center, "boya_krem", radius=0.005, steps=3)
        m.hull_box(size, center)


@item(malzeme="ahsap", katman="sabit")
def konsol(m):
    w, d, legs, h = 1.25, 0.42, 0.24, 0.82
    middle = (legs + h - 0.03) / 2
    m.box((w, d, h - 0.03 - legs), (0, 0, middle), "boya_yesil", radius=0.008, steps=3)
    m.box((w + 0.05, d + 0.03, 0.030), (0, 0, h - 0.015), "ahsap_koyu", radius=0.010, steps=4)
    m.hull_box((w, d, h - 0.03 - legs), (0, 0, middle))
    m.hull_box((w + 0.05, d + 0.03, 0.030), (0, 0, h - 0.015))
    for x in (-1, 1):
        for y in (-1, 1):
            foot, top_at = Vector((x * (w / 2 - 0.05), y * (d / 2 - 0.05), 0)), Vector((x * (w / 2 - 0.07), y * (d / 2 - 0.07), legs + 0.01))
            m.tube([foot, foot.lerp(top_at, 0.5), top_at], [0.013, 0.019, 0.025], "ahsap_koyu", sides=14)
            m.hull([foot.lerp(top_at, k) + Vector((a * 0.018, b * 0.018, 0)) for k in (0, 1) for a in (-1, 1) for b in (-1, 1)])
    front = -d / 2 - 0.004
    for i in range(3):
        x = (i - 1) * 0.408
        m.box((0.385, 0.018, 0.140), (x, front, 0.705), "boya_yesil", radius=0.007, steps=3)
        m.box((0.385, 0.018, 0.355), (x, front, 0.437), "boya_yesil", radius=0.007, steps=3)
        m.box((0.295, 0.008, 0.265), (x, front - 0.010, 0.437), "boya_yesil", radius=0.004, steps=2)
        m.ball(0.013, (x, front - 0.022, 0.705), "pirinc", segments=16)
        m.ball(0.013, (x + (0.165 if i == 0 else -0.165), front - 0.022, 0.470), "pirinc", segments=16)


@item(malzeme="ahsap", katman="sabit")
def raf(m):
    """Duvar rafı. Başlangıç noktası üst yüzeyin ortası; duvar +Y yönünde."""
    w, d = 0.85, 0.24
    m.box((w, d, 0.028), (0, 0, -0.014), "ahsap_acik", radius=0.008, steps=4)
    m.hull_box((w, d, 0.028), (0, 0, -0.014))
    for x in (-0.28, 0.28):
        curve = [(x, d / 2 - 0.008, -0.170), (x, d / 2 - 0.030, -0.110), (x, 0.030, -0.055), (x, -0.060, -0.032)]
        m.tube(curve, 0.0085, "pirinc", sides=10)
        m.box((0.022, 0.010, 0.190), (x, d / 2 - 0.006, -0.110), "pirinc", radius=0.004, steps=2)


@item(malzeme="yumusak", katman="sabit")
def hali(m):
    a, b, high = 1.02, 0.72, 0.009

    def paint(center, normal):
        reach = (abs(center.x / a) ** 2.6 + abs(center.y / b) ** 2.6) ** (1 / 2.6)
        for limit, name in ((0.24, "hali_acik"), (0.30, "hali_mavi"), (0.56, "hali_koyu"), (0.62, "hali_acik"), (0.86, "hali_mavi"), (0.92, "hali_acik")):
            if reach < limit:
                return name
        return "hali_koyu"

    def ring(share, z):
        points = []
        for k in range(96):
            angle = 2 * math.pi * k / 96
            c, s = math.cos(angle), math.sin(angle)
            size = (abs(c) ** 2.6 + abs(s) ** 2.6) ** (-1 / 2.6) * share
            points.append(m.bm.verts.new((a * c * size, b * s * size, z)))
        return points
    shares = [0.12, 0.24, 0.30, 0.43, 0.56, 0.62, 0.74, 0.86, 0.92, 0.985]
    rings = [ring(1.0, 0.0)] + [ring(1.0, high * 0.6)] + [ring(share, high) for share in reversed(shares)]
    faces = [m.bm.faces.new((low[k], low[(k + 1) % 96], up[(k + 1) % 96], up[k])) for low, up in zip(rings, rings[1:]) for k in range(96)]
    faces += [m.bm.faces.new(rings[-1]), m.bm.faces.new(rings[0])]
    m._finish(faces, paint, None)
    m.hull([(x * a * 0.99, y * b * 0.80, z) for x in (-1, 1) for y in (-1, 1) for z in (0, high)]
           + [(x * a * 0.80, y * b * 0.99, z) for x in (-1, 1) for y in (-1, 1) for z in (0, high)])


def main():
    arguments = sys.argv[sys.argv.index("--") + 1:]
    folder, wanted = Path(arguments[0]), arguments[1:] or list(ITEMS)
    folder.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for name in wanted:
        build, count, seed, whole, props = ITEMS[name]
        model = Model(name)
        build(model)
        pieces, materials = shatter(model.bm, list(model.materials), count, seed) if count else ([], [])
        for extra in whole:
            part = Model(extra.__name__)
            extra(part)
            offset = len(materials)
            for face in part.bm.faces:
                face.material_index += offset
            pieces.append(part.bm)
            materials += part.materials
            extra(model)
        model.props = props
        triangles = write_model(model, folder)
        if pieces:
            write_pieces(model, pieces, materials, folder)
        print(f"URETILDI {name}: {triangles} üçgen, {len(model.hulls)} çarpışma biçimi, {len(pieces)} parça")


main()
