"""Salon eşyaları ve mobilyaları."""

import math
import random

from mathutils import Matrix, Vector

from items_bath import wicker
from registry import arc, glazed, item, move, ring, turn
from shapes import curve, vessel


# --- Vitrinlik eşya ---------------------------------------------------------------

@item(kutle=1.1, malzeme="ahsap", ses="radyo")
def radyo(m):
    m.puff((0.300, 0.125, 0.190), (0, 0, 0.100), "ahsap_orta", square=(0.24, 0.20), segments=40)
    m.box((0.150, 0.010, 0.120), (-0.055, -0.0600, 0.104), "kumas", radius=0.010, steps=3)
    for k in range(7):
        m.box((0.004, 0.006, 0.112), (-0.115 + 0.020 * k, -0.0660, 0.104), "ahsap_koyu", radius=0.0015, steps=1)
    m.box((0.092, 0.008, 0.052), (0.085, -0.0610, 0.132), "krem", radius=0.008, steps=3)
    m.box((0.0025, 0.004, 0.040), (0.098, -0.0660, 0.132), "elma", radius=0.001, steps=1)
    for x in (0.060, 0.110):
        m.lathe([(0, 0), (0.017, 0, 0.002), (0.0145, 0.014, 0.003), (0, 0.015)], "pirinc", segments=22, matrix=move(x, -0.0610, 0.066) @ turn("X", 90))
    for x in (-0.110, 0.110):
        m.ball(0.011, (x, 0, 0.009), "siyah", segments=12)
    m.tube(curve([(-0.095, 0, 0.190), (-0.090, 0, 0.222), (0, 0, 0.234), (0.090, 0, 0.222), (0.095, 0, 0.190)], 4), 0.0058, "deri", sides=10)
    m.hull_box((0.292, 0.124, 0.194), (0, 0, 0.099))


def coin(k):
    def build(m):
        a = k * 2.4
        m.lathe([(0, 0), (0.0110, 0, 0.0008), (0.0110, 0.0022, 0.0008), (0, 0.0022)], "pirinc", segments=18,
                matrix=move(0.022 * math.cos(a), 0.016 * math.sin(a), 0.050 + 0.004 * k) @ turn("X", 25 * (k % 3 - 1)))
    build.__name__ = f"para_{k}"
    return build


@item(pieces=11, seed=41, kutle=0.45, malzeme="seramik", kirilma=2.0, tasinir=True, whole=tuple(coin(k) for k in range(6)))
def kumbara(m):
    """Domuz kumbara; kırılınca paraları saçılır."""
    m.ball(1.0, (0, 0.004, 0.066), "renkli", scale=(0.052, 0.066, 0.050), segments=34)
    m.lathe([(0, 0), (0.0205, 0, 0.004), (0.0225, 0.022, 0.004), (0, 0.022)], "renkli", segments=22, matrix=move(0, -0.054, 0.066) @ turn("X", 90))
    for x in (-1, 1):
        m.ball(1.0, (x * 0.0075, -0.0762, 0.066), "siyah", scale=(0.0032, 0.0012, 0.0048), segments=10)
        m.ball(0.0045, (x * 0.0215, -0.0555, 0.0850), "siyah", segments=12)
        m.lathe([(0, 0), (0.0140, 0.001, 0.003), (0.0085, 0.017, 0.004), (0, 0.022)], "renkli", segments=16,
                matrix=move(x * 0.030, -0.030, 0.104) @ turn("Y", x * 28) @ turn("X", 18) @ Matrix.Diagonal((1, 0.45, 1, 1)))
        for y in (-0.032, 0.036):
            m.lathe([(0, 0), (0.0120, 0, 0.003), (0.0140, 0.030), (0, 0.032)], "renkli", segments=16, matrix=move(x * 0.027, y, 0))
    m.tube([(0.0065 * math.cos(a), 0.0690 + 0.0012 * a, 0.078 + 0.0065 * math.sin(a)) for a in (0.5 * k for k in range(16))], 0.0024, "renkli", sides=8)
    m.box((0.0035, 0.030, 0.002), (0, 0.006, 0.1157), "siyah", radius=0.0005, steps=1)
    m.hull([(x * a, y, z) for a, y, z in ((0.034, -0.040, 0), (0.034, 0.045, 0), (0.050, -0.035, 0.066), (0.050, 0.045, 0.066), (0.020, -0.074, 0.050),
                                         (0.020, -0.074, 0.084), (0.034, -0.030, 0.112), (0.034, 0.030, 0.112), (0.015, 0.068, 0.070)) for x in (-1, 1)])


def kure_ici(m):
    m.lathe([(0, 0), (0.0400, 0, 0.003), (0.0420, 0.006, 0.003), (0.0340, 0.026, 0.004), (0.0320, 0.032, 0.002), (0, 0.032)], "ahsap_koyu", segments=32)
    m.lathe([(0, 0.0325), (0.0300, 0.0325, 0.002), (0.0260, 0.040, 0.006), (0, 0.043)], "beyaz", segments=28)
    m.box((0.018, 0.016, 0.015), (-0.004, 0, 0.0485), "elma", radius=0.001, steps=1)
    m.prism([(-0.0125, 0), (0.0125, 0), (0, 0.011)], -0.0100, 0.0100, "beyaz", radius=0.0008, steps=1, matrix=move(-0.004, 0, 0.0555) @ turn("X", 90))
    m.box((0.004, 0.0015, 0.007), (-0.004, -0.0084, 0.0450), "ahsap_koyu", radius=0, steps=1)
    for k in range(3):
        m.lathe([(0.0095 - 0.0025 * k, 0), (0, 0.012)], "yaprak", segments=14, matrix=move(0.0150, 0.002, 0.0440 + 0.0065 * k))
    for k in range(26):
        a, r, z = k * 2.4, 0.026 * math.sqrt((k % 9 + 1) / 9), 0.050 + 0.0014 * k
        m.ball(0.0011, (r * math.cos(a) * (1 - 0.4 * k / 26), r * math.sin(a) * (1 - 0.4 * k / 26), z), "beyaz", segments=6)


@item(pieces=11, seed=42, kutle=0.38, malzeme="cam", kirilma=2.2, tasinir=True, whole=(kure_ici,))
def kar_kuresi(m):
    m.lathe([(0, 0.0325)] + [(0.0400 * math.sin(math.radians(a)), 0.0675 - 0.0400 * math.cos(math.radians(a))) for a in range(30, 180, 10)] + [(0, 0.1075)], "cam_seffaf", segments=32)
    m.hull_rings([(0.041, 0), (0.042, 0.006), (0.034, 0.030)])
    m.hull_rings([(0.026, 0.036), (0.040, 0.0675), (0.026, 0.098), (0.008, 0.107)])


@item(pieces=11, seed=43, kutle=0.34, malzeme="seramik", kirilma=2.0, tasinir=True)
def porselen_kedi(m):
    m.loft([(0.034, 0.030, 0), (0.040, 0.036, 0.006), (0.038, 0.036, 0.040, 0, 0.002), (0.026, 0.026, 0.082, 0, 0.002), (0.016, 0.018, 0.100, 0, 0), (0, 0, 0.106)], "beyaz", segments=30)
    m.ball(1.0, (0, -0.006, 0.118), "beyaz", scale=(0.027, 0.0245, 0.0225), segments=26)
    for x in (-1, 1):
        m.lathe([(0, 0), (0.0095, 0.001, 0.001), (0.0010, 0.020, 0.001), (0, 0.0205)], "beyaz", segments=12, matrix=move(x * 0.0150, -0.004, 0.1310) @ turn("Y", x * 14) @ Matrix.Diagonal((1, 0.55, 1, 1)))
        m.ball(1.0, (x * 0.0095, -0.0285, 0.121), "siyah", scale=(0.0030, 0.0014, 0.0040), segments=10)
        m.ball(1.0, (x * 0.0140, -0.034, 0.010), "beyaz", scale=(0.0110, 0.0160, 0.0095), segments=16)
        for k in range(2):
            m.tube([(x * 0.0085, -0.0300, 0.1130 - 0.002 * k), (x * 0.0260, -0.0290, 0.1140 - 0.005 * k)], 0.0005, "mavi", sides=5)
    m.ball(1.0, (0, -0.0305, 0.1145), "pembe", scale=(0.0028, 0.0018, 0.0020), segments=10)
    m.tube(curve([(0.030, 0.026, 0.008), (0.052, 0.010, 0.008), (0.048, -0.026, 0.009), (0.026, -0.044, 0.010)], 5), 0.0070, "beyaz", sides=12)
    m.tube([(0.0205 * math.cos(a), 0.0195 * math.sin(a) - 0.001, 0.0985) for a in (2 * math.pi * k / 24 for k in range(24))], 0.0032, "mavi", sides=8, closed=True)
    m.ball(0.0052, (0, -0.0235, 0.0945), "pirinc", segments=12)
    m.hull([(x * a, y, z) for a, y, z in ((0.036, -0.040, 0), (0.046, 0.020, 0), (0.036, 0.034, 0), (0.030, 0.034, 0.050), (0.030, -0.032, 0.050), (0.026, -0.028, 0.120),
                                         (0.026, 0.016, 0.120), (0.016, -0.004, 0.150)) for x in (-1, 1)])


@item(kutle=0.55, malzeme="metal", tasinir=True)
def samdan(m):
    m.lathe([(0, 0.003), (0.040, 0.003, 0.001), (0.043, 0, 0.001), (0.046, 0.005, 0.003), (0.020, 0.014, 0.010), (0.009, 0.026, 0.008), (0.0125, 0.045, 0.006), (0.0075, 0.060, 0.008),
             (0.0075, 0.100, 0.010), (0.0140, 0.112, 0.006), (0.0100, 0.122, 0.005), (0.0230, 0.131, 0.003), (0.0230, 0.135, 0.002), (0.0130, 0.136, 0.001), (0.0130, 0.150, 0.001), (0, 0.150)],
            "pirinc", segments=32)
    m.lathe([(0, 0.148), (0.0105, 0.148), (0.0100, 0.236, 0.003), (0.0040, 0.240, 0.002), (0, 0.239)], "krem", segments=18)
    m.tube([(0, 0, 0.238), (0.0006, 0, 0.248)], 0.0008, "siyah", sides=6)
    m.hull_rings([(0.043, 0), (0.046, 0.006), (0.012, 0.028)])
    m.hull_rings([(0.013, 0.026), (0.023, 0.134), (0.011, 0.240)], sides=10)


def abajur_sapkasi(m):
    m.lathe([(0.0950, 0.200), (0.0980, 0.200, 0.001), (0.0640, 0.335, 0.001), (0.0610, 0.335, 0.001)], "abajur", segments=40)
    m.lathe([(0.0955, 0.2005), (0.0615, 0.3345)], "isik", segments=40)
    for r, z in ((0.0980, 0.202), (0.0640, 0.333)):
        m.tube(ring(r, z, 36), 0.0028, "hardal", sides=8, closed=True)
    m.tube([(0, 0, 0.170), (0, 0, 0.262)], 0.0060, "pirinc", sides=10)
    m.ball(0.0220, (0, 0, 0.270), "isik", segments=18)
    for k in range(3):
        a = 2 * math.pi * k / 3
        m.tube([(0, 0, 0.318), (0.0625 * math.cos(a), 0.0625 * math.sin(a), 0.328)], 0.0016, "pirinc", sides=6)
    m.tube([(0, 0, 0.262), (0, 0, 0.330)], 0.0018, "pirinc", sides=6)


@item(pieces=12, seed=44, kutle=1.0, malzeme="seramik", kirilma=2.0, whole=(abajur_sapkasi,), isik=True)
def abajur(m):
    side = [(0.044, 0), (0.050, 0.010), (0.062, 0.050), (0.056, 0.100), (0.030, 0.145), (0.018, 0.168)]
    m.lathe([(0, 0.003), (0.040, 0.003, 0.001)] + curve(side) + [(0, 0.170)], "renkli", segments=36)
    m.lathe([(0.0440, 0.0015), (0.0530, 0.0015, 0.001), (0.0510, 0.012, 0.001), (0.0440, 0.012)], "pirinc", segments=36)
    m.hull_rings([(0.052, 0), (0.062, 0.050), (0.056, 0.100), (0.020, 0.168)])
    m.hull_rings([(0.098, 0.200), (0.064, 0.335)])


@item(kutle=0.16, malzeme="kagit", tasinir=True)
def dergi(m):
    m.box((0.205, 0.275, 0.0060), (0, 0, 0.0032), "kagit", radius=0.001, steps=1)
    m.box((0.208, 0.278, 0.0012), (0, 0, 0.0066), "renkli", radius=0.0004, steps=1)
    m.box((0.170, 0.034, 0.0006), (0, 0.108, 0.0075), "krem", radius=0, steps=1)
    m.ball(1.0, (0, -0.012, 0.0073), "krem", scale=(0.058, 0.058, 0.0007), segments=28)
    for x in (-1, 1):
        m.prism([(x * 0.012, 0.030), (x * 0.052, 0.024), (x * 0.047, 0.070)][::x], 0.0070, 0.0079, "krem", radius=0, steps=1)
        m.ball(1.0, (x * 0.020, -0.004, 0.0081), "siyah", scale=(0.0065, 0.0085, 0.0005), segments=14)
    m.ball(1.0, (0, -0.022, 0.0081), "pembe", scale=(0.0060, 0.0042, 0.0005), segments=12)
    m.hull_box((0.206, 0.276, 0.0085), (0, 0, 0.0043))


@item(kutle=2.4, malzeme="metal", ses="gramofon")
def gramofon(m):
    m.box((0.320, 0.320, 0.120), (0, 0, 0.074), "ahsap_koyu", radius=0.012, steps=4)
    m.box((0.350, 0.350, 0.020), (0, 0, 0.012), "ahsap_koyu", radius=0.008, steps=3)
    m.box((0.336, 0.336, 0.014), (0, 0, 0.138), "ahsap_orta", radius=0.006, steps=3)
    m.lathe([(0, 0.146), (0.138, 0.146, 0.001), (0.138, 0.154, 0.001), (0, 0.154)], "pirinc", segments=44)
    m.lathe([(0, 0.1545), (0.132, 0.1545, 0.001), (0.132, 0.1575, 0.001), (0, 0.1575)], lambda c, n: "elma" if math.hypot(c.x, c.y) < 0.045 else "siyah", segments=44)
    m.lathe([(0, 0.1575), (0.0445, 0.1575), (0.0445, 0.1580), (0, 0.1580)], "elma", segments=28)
    m.tube([(0.165, 0.040, 0.072), (0.205, 0.040, 0.072), (0.205, 0.040, 0.030)], 0.0055, "pirinc", sides=10)
    m.ball(0.014, (0.205, 0.040, 0.026), "ahsap_koyu", segments=14)
    m.tube(curve([(0.120, 0.135, 0.146), (0.120, 0.150, 0.230), (0.090, 0.150, 0.285), (0.030, 0.100, 0.215), (0.012, 0.050, 0.172)], 4), 0.0085, "pirinc", sides=12)
    path = curve([(0.120, 0.150, 0.225), (0.125, 0.175, 0.330), (0.100, 0.150, 0.430), (0.050, 0.060, 0.490), (0.000, -0.040, 0.520)], 6)
    radii = [0.012 + 0.030 * (k / (len(path) - 1)) ** 1.5 for k in range(len(path))]
    m.tube(path, radii, "pirinc", sides=20)
    end, before = Vector(path[-1]), Vector(path[-3])
    aim = Matrix.Translation(end) @ (end - before).to_track_quat("Z", "Y").to_matrix().to_4x4()
    m.lathe([(0.036, -0.010), (0.046, 0.020), (0.074, 0.070), (0.125, 0.115), (0.172, 0.132, 0.004), (0.170, 0.137, 0.004), (0.120, 0.121), (0.068, 0.075), (0.036, 0.020), (0, 0.000)],
            lambda c, n: "pirinc", segments=36, matrix=aim)
    m.hull_box((0.350, 0.350, 0.146), (0, 0, 0.073))
    m.hull_rings([(0.050, 0.0), (0.170, 0.130)], sides=12, matrix=aim)
    m.hull_box((0.050, 0.060, 0.340), (0.115, 0.150, 0.300))


@item(kutle=0.13, malzeme="kagit", tasinir=True)
def plak(m):
    m.box((0.262, 0.262, 0.0050), (0, 0, 0.0030), "renkli", radius=0.001, steps=1)
    m.lathe([(0, 0.0054), (0.085, 0.0054), (0.085, 0.0061), (0, 0.0061)], "krem", segments=36)
    m.lathe([(0, 0.0060), (0.050, 0.0060), (0.050, 0.0067), (0, 0.0067)], "hardal", segments=32)
    m.lathe([(0, 0.0040), (0.128, 0.0040, 0.0008), (0.128, 0.0060, 0.0008), (0, 0.0060)], "siyah", segments=44, matrix=move(0.045))
    m.hull_box((0.262, 0.262, 0.0066), (0, 0, 0.0033))
    m.hull_rings([(0.128, 0.0036), (0.128, 0.0062)], center=(0.045, 0))


@item(kutle=0.75, malzeme="metal")
def dunya_kuresi(m):
    m.lathe([(0, 0.002), (0.066, 0.002, 0.001), (0.070, 0, 0.001), (0.073, 0.008, 0.004), (0.030, 0.020, 0.010), (0.013, 0.034, 0.008), (0.013, 0.058, 0.004), (0, 0.060)], "ahsap_koyu", segments=36)
    middle = Vector((0, 0, 0.188))
    tilt = turn("Y", 23, middle)
    bumps = [(Vector(p).normalized(), r) for p, r in (((0.2, -1, 0.55), 0.62), ((0.35, -1, -0.25), 0.50), ((-1, -0.35, 0.45), 0.60), ((-0.9, -0.15, -0.5), 0.45),
                                                       ((1, 0.35, 0.65), 0.75), ((0.7, 0.85, 0.25), 0.55), ((0.6, 0.75, -0.62), 0.32), ((0, 0, -1), 0.36), ((-0.5, 0.8, 0.9), 0.40))]

    def paint(center, normal):
        way = (tilt.inverted() @ center - middle).normalized()
        wave = 0.10 * math.sin(9 * way.x + 2) * math.cos(8 * way.y) + 0.07 * math.sin(14 * way.z + 5 * way.x)
        return "yaprak_acik" if any((way - to).length < r + wave for to, r in bumps) else "mavi"
    m.ball(0.100, middle, paint, segments=72, matrix=tilt)
    m.tube(arc(0.112, -90, 90, 24, middle), 0.0042, "pirinc", sides=10, matrix=tilt)
    for z in (-1, 1):
        m.ball(0.0085, middle + Vector((0, 0, z * 0.108)), "pirinc", segments=14, matrix=tilt)
    m.hull_rings([(0.070, 0), (0.073, 0.009), (0.014, 0.060)])
    m.hull([middle + 0.106 * Vector((math.cos(a) * math.cos(b), math.sin(a) * math.cos(b), math.sin(b))) for a in (k * math.pi / 5 for k in range(10)) for b in (-1.2, -0.5, 0.2, 0.9, 1.45)])


# --- Satranç -----------------------------------------------------------------------

@item(kutle=0.95, malzeme="ahsap")
def satranc_tahtasi(m):
    m.box((0.400, 0.400, 0.022), (0, 0, 0.011), "ahsap_koyu", radius=0.006, steps=3)
    for i in range(8):
        for j in range(8):
            if (i + j) % 2:
                m.box((0.0432, 0.0432, 0.0010), ((i - 3.5) * 0.0435, (j - 3.5) * 0.0435, 0.0221), "hamur", radius=0, steps=1)
    m.hull_box((0.400, 0.400, 0.0225), (0, 0, 0.01125))


def chess(m, side, top):
    """side tabandan yukarı kesit, top taşın tepesini çizen işlev."""
    m.lathe([(0, 0), (0.0150, 0, 0.0012), (0.0155, 0.004, 0.002), (0.0110, 0.009, 0.003)] + side, "renkli", segments=26)
    high = top(m)
    m.hull_rings([(0.0150, 0), (0.0155, 0.004), (0.0095, 0.016)], sides=12)
    m.hull_rings([(0.0085, 0.012), (0.0105, high * 0.72), (0.0070, high)], sides=10)


@item(kutle=0.030, malzeme="ahsap", tasinir=True)
def piyon(m):
    def top(m):
        m.ball(0.0098, (0, 0, 0.0420), "renkli", segments=18)
        return 0.0515
    chess(m, [(0.0058, 0.026, 0.008), (0.0058, 0.031, 0.001), (0.0098, 0.033, 0.001), (0.0098, 0.0350, 0.001), (0, 0.0360)], top)


@item(kutle=0.040, malzeme="ahsap", tasinir=True)
def kale(m):
    def top(m):
        for k in range(6):
            m.box((0.0060, 0.0046, 0.0060), (0.0100, 0, 0.0590), "renkli", radius=0.0006, steps=1, matrix=turn("Z", 60 * k))
        return 0.0620
    chess(m, [(0.0088, 0.022, 0.008), (0.0082, 0.044, 0.004), (0.0126, 0.049, 0.002), (0.0126, 0.057, 0.0006), (0.0080, 0.0570), (0.0075, 0.0535), (0, 0.0535)], top)


@item(kutle=0.042, malzeme="ahsap", tasinir=True)
def fil(m):
    def top(m):
        m.lathe(curve([(0, 0.044), (0.0088, 0.0475), (0.0096, 0.054), (0.0060, 0.063), (0.0018, 0.068), (0, 0.0685)], 3), "renkli", segments=20)
        m.ball(0.0033, (0, 0, 0.0705), "renkli", segments=10)
        return 0.0735
    chess(m, [(0.0066, 0.030, 0.010), (0.0060, 0.040, 0.003), (0.0108, 0.0425, 0.001), (0.0108, 0.0450, 0.001), (0, 0.0455)], top)


@item(kutle=0.055, malzeme="ahsap", tasinir=True)
def vezir(m):
    def top(m):
        for k in range(8):
            a = 2 * math.pi * k / 8
            m.ball(0.0026, (0.0112 * math.cos(a), 0.0112 * math.sin(a), 0.0800), "renkli", segments=8)
        m.ball(0.0044, (0, 0, 0.0830), "renkli", segments=12)
        return 0.0870
    chess(m, [(0.0072, 0.036, 0.014), (0.0062, 0.056, 0.004), (0.0112, 0.0590, 0.001), (0.0112, 0.0615, 0.001), (0.0072, 0.0630, 0.001), (0.0125, 0.0790, 0.002), (0, 0.0810)], top)


@item(kutle=0.060, malzeme="ahsap", tasinir=True)
def sah(m):
    def top(m):
        m.box((0.0036, 0.0036, 0.0135), (0, 0, 0.0915), "renkli", radius=0.0008, steps=1)
        m.box((0.0105, 0.0036, 0.0036), (0, 0, 0.0930), "renkli", radius=0.0008, steps=1)
        return 0.0980
    chess(m, [(0.0076, 0.038, 0.014), (0.0066, 0.060, 0.004), (0.0118, 0.0630, 0.001), (0.0118, 0.0655, 0.001), (0.0078, 0.0670, 0.001), (0.0125, 0.0815, 0.003), (0, 0.0860)], top)


@item(kutle=0.042, malzeme="ahsap", tasinir=True)
def at(m):
    def top(m):
        head = [(0.0095, 0.018), (-0.0085, 0.018), (-0.0050, 0.031), (-0.0125, 0.036), (-0.0165, 0.040), (-0.0145, 0.047), (-0.0055, 0.053), (-0.0010, 0.060),
                (0.0030, 0.0555), (0.0085, 0.050), (0.0120, 0.038), (0.0105, 0.026)]
        m.prism(head, -0.0052, 0.0052, "renkli", radius=0.0022, steps=2, matrix=turn("Z", 90) @ turn("X", 90))
        for x in (-1, 1):
            m.ball(0.0014, (x * 0.0050, -0.0070, 0.0465), "siyah", segments=8)
        return 0.0590
    chess(m, [(0.0098, 0.016, 0.003), (0.0104, 0.0185, 0.001), (0, 0.0195)], top)


# --- Örgü ------------------------------------------------------------------------

@item(kutle=0.6, malzeme="ahsap", katman="mobilya")
def sepet(m):
    """Yuvarlak hasır sepet; içine yumak ya da meyve konur."""
    wicker(m, [(0.135 + 0.040 * (k / 9) ** 0.7,) * 2 + (0.010 + 0.0148 * k,) for k in range(10)], thick=0.0082)
    m.lathe([(0, 0.003), (0.134, 0.003, 0.002), (0.134, 0.013, 0.002), (0, 0.013)], "hasir_koyu", segments=36)
    m.tube(arc(0.172, 8, 172, 22, (0, 0, 0.125)), 0.0090, "hasir_koyu", sides=10)
    m.hull_tub((0.300, 0.300), 0.0, 0.150, wall=0.020, floor=0.014)


@item(kutle=0.09, malzeme="yumusak", tasinir=True)
def orgu(m):
    """Şişte yarım kalmış atkı."""
    rows, columns = 15, 11
    for r in range(rows):
        z = 0.0055 + 0.0010 * math.sin(r * 0.9)
        m.tube([(-0.050 + 0.0100 * c + 0.0012 * math.sin(r), -0.075 + 0.0105 * r + 0.0030 * (c % 2), z + 0.0022 * (c % 2)) for c in range(columns)],
               0.0058, "renkli_mat" if r % 6 < 4 else "krem", sides=8)
    for x, lean in ((-0.030, 6), (0.024, -9)):
        spot = move(x, 0.082, 0.0115) @ turn("Z", 90 + lean)
        m.tube([(-0.120, 0, 0), (0.118, 0, 0), (0.128, 0, 0)], [0.0030, 0.0030, 0.0006], "ahsap_acik", sides=10, matrix=spot)
        m.ball(0.0066, (-0.122, 0, 0), "elma", segments=14, matrix=spot)
    m.hull_box((0.112, 0.165, 0.0150), (0, -0.002, 0.0075))
    m.hull_box((0.060, 0.240, 0.0120), (0, 0.082, 0.0110))


# --- Duvardakiler: vurulana kadar asılı durur ----------------------------------------

def framed(m, w, h, frame="ahsap_koyu"):
    """Duvar tablosu. Başlangıç noktası ortası; duvar +Y yönünde."""
    lip = 0.030
    for x in (-1, 1):
        m.box((lip, 0.024, h), (x * (w - lip) / 2, 0, 0), frame, radius=0.006, steps=3)
    for z in (-1, 1):
        m.box((w - lip, 0.022, lip), (0, 0, z * (h - lip) / 2), frame, radius=0.006, steps=3)
    m.box((w - lip, 0.006, h - lip), (0, 0.004, 0), "kagit", radius=0, steps=1)
    m.hull_box((w, 0.024, h), (0, 0, 0))


@item(kutle=0.8, malzeme="ahsap", asili=True)
def tablo_manzara(m):
    framed(m, 0.46, 0.34)
    m.box((0.396, 0.002, 0.276), (0, 0.0005, 0), "gok", radius=0, steps=1)
    m.ball(1.0, (0.095, -0.0008, 0.070), "hardal", scale=(0.030, 0.0012, 0.030), segments=26)
    for x, z, a, b, name in ((-0.105, -0.095, 0.092, 0.070, "yaprak"), (0.080, -0.110, 0.115, 0.068, "yaprak_acik"), (-0.010, -0.128, 0.170, 0.045, "yaprak")):
        m.prism([(x + a * math.cos(t), max(z, -0.137) + b * math.sin(t)) for t in (math.pi * k / 18 for k in range(19))], 0.0004 if name == "yaprak" else 0.0010, 0.0022, name, radius=0,
                matrix=turn("X", 90))
    m.box((0.040, 0.002, 0.030), (-0.055, -0.0030, -0.070), "krem", radius=0, steps=1)
    m.prism([(-0.082, -0.056), (-0.028, -0.056), (-0.055, -0.030)], 0.0018, 0.0034, "elma", radius=0, matrix=turn("X", 90))
    for x, z in ((-0.100, 0.075), (-0.075, 0.084), (-0.052, 0.074)):
        m.ball(1.0, (x, -0.0008, z), "beyaz", scale=(0.024, 0.0012, 0.013), segments=18)


@item(kutle=0.6, malzeme="ahsap", asili=True)
def tablo_balik(m):
    framed(m, 0.34, 0.27, "pirinc")
    m.box((0.276, 0.002, 0.206), (0, 0.0005, 0), "turkuaz", radius=0, steps=1)
    m.ball(1.0, (-0.012, -0.0012, 0.004), "turuncu", scale=(0.066, 0.0022, 0.040), segments=28)
    m.prism([(0.045, 0.004), (0.098, 0.044), (0.086, 0.004), (0.098, -0.036)], 0.0004, 0.0022, "turuncu", radius=0, matrix=turn("X", 90))
    m.prism([(-0.030, 0.040), (0.022, 0.036), (0.010, 0.064)], 0.0004, 0.0022, "hardal", radius=0, matrix=turn("X", 90))
    m.ball(1.0, (-0.046, -0.0032, 0.014), "beyaz", scale=(0.0100, 0.0010, 0.0100), segments=16)
    m.ball(1.0, (-0.048, -0.0040, 0.014), "siyah", scale=(0.0050, 0.0008, 0.0050), segments=12)
    for x, z, r in ((-0.098, 0.040, 0.0085), (-0.090, 0.064, 0.0060), (-0.104, 0.080, 0.0042)):
        m.ball(1.0, (x, -0.0008, z), "gok", scale=(r, 0.0010, r), segments=14)


@item(kutle=0.55, malzeme="ahsap", asili=True)
def tablo_cicek(m):
    framed(m, 0.27, 0.36, "ahsap_acik")
    m.box((0.206, 0.002, 0.296), (0, 0.0005, 0), "hamur", radius=0, steps=1)
    for x, z, r, name in ((-0.045, 0.060, 0.030, "gul"), (0.038, 0.076, 0.034, "elma"), (0.000, 0.020, 0.028, "hardal"), (0.058, 0.010, 0.022, "lila"), (-0.062, 0.004, 0.022, "pembe")):
        m.tube([(x, -0.0010, z), (x * 0.25, -0.0010, -0.070)], 0.0018, "yaprak", sides=6)
        for k in range(7):
            a = 2 * math.pi * k / 7
            m.ball(1.0, (x + r * 0.60 * math.cos(a), -0.0016, z + r * 0.60 * math.sin(a)), name, scale=(r * 0.46, 0.0014, r * 0.46), segments=14)
        m.ball(1.0, (x, -0.0028, z), "ordek", scale=(r * 0.34, 0.0012, r * 0.34), segments=14)
    m.prism([(-0.036, -0.050), (0.036, -0.050), (0.046, -0.090), (0.026, -0.132), (-0.026, -0.132), (-0.046, -0.090)], 0.0006, 0.0036, "mavi", radius=0.0008, steps=1, matrix=turn("X", 90))


@item(pieces=11, seed=45, kutle=0.8, malzeme="cam", kirilma=2.2, asili=True, ses="tiktak")
def duvar_saati(m):
    face = turn("X", 90)
    m.lathe([(0, -0.014), (0.128, -0.014, 0.004), (0.142, 0.002, 0.010), (0.130, 0.020, 0.008), (0.118, 0.012, 0.002), (0, 0.012)],
            lambda c, n: "beyaz" if n.y < -0.9 and math.hypot(c.x, c.z) < 0.119 else "renkli", segments=48, matrix=face)
    for hour in range(12):
        a = math.pi * hour / 6
        big = hour % 3 == 0
        m.box((0.0060 if big else 0.0030, 0.0016, 0.020 if big else 0.012), (0, -0.0124, 0.100), "siyah", radius=0, steps=1, matrix=turn("Y", 30 * hour))
    for angle, length, wide in ((-62, 0.058, 0.0085), (62, 0.086, 0.0060)):
        m.box((wide, 0.0020, length), (0, -0.0140, length / 2 - 0.008), "siyah", radius=0.0008, steps=1, matrix=turn("Y", angle))
    m.lathe([(0, 0.013), (0.0080, 0.013, 0.001), (0.0070, 0.018, 0.001), (0, 0.018)], "pirinc", segments=16, matrix=face)
    m.hull_rings([(0.140, -0.014), (0.140, 0.018)], matrix=face)


def tv_kasasi(m):
    for x in (-0.150, 0.150):
        for y in (-0.080, 0.100):
            m.tube([(x * 1.25, y * 1.2, 0), (x, y, 0.060)], [0.0075, 0.0120], "ahsap_koyu", sides=10)
    for x, lean in ((-0.045, -24), (0.045, 24)):
        rod = turn("Y", lean, (0, 0.06, 0.460))
        m.tube([(0, 0.06, 0.460), (0, 0.06, 0.690)], 0.0024, "krom", sides=8, matrix=rod)
        m.ball(0.0060, (0, 0.06, 0.692), "krom", segments=12, matrix=rod)
    m.lathe([(0, 0.448), (0.034, 0.448, 0.002), (0.022, 0.466, 0.006), (0, 0.468)], "siyah", segments=24, matrix=move(0, 0.06))


@item(pieces=15, seed=46, kutle=4.5, malzeme="cam", kirilma=2.4, whole=(tv_kasasi,), ses="tv")
def televizyon(m):
    m.puff((0.560, 0.330, 0.400), (0, 0, 0.255), "ahsap_orta", square=(0.20, 0.20), segments=44)
    m.box((0.500, 0.020, 0.340), (0, -0.158, 0.255), "krem", radius=0.030, steps=5)
    m.puff((0.360, 0.050, 0.290), (-0.055, -0.158, 0.255), "cam_koyu", square=(0.36, 0.36), segments=36)
    for z in (0.350, 0.290):
        m.lathe([(0, 0), (0.0230, 0, 0.002), (0.0190, 0.020, 0.004), (0, 0.021)], "siyah", segments=22, matrix=move(0.186, -0.166, z) @ turn("X", 90))
        m.box((0.0040, 0.004, 0.030), (0.186, -0.187, z), "krom", radius=0.001, steps=1)
    for k in range(6):
        m.box((0.070, 0.004, 0.0050), (0.186, -0.169, 0.232 - 0.013 * k), "siyah", radius=0.001, steps=1)
    m.hull_box((0.550, 0.330, 0.400), (0, 0, 0.255))
    m.hull_box((0.380, 0.240, 0.060), (0, 0, 0.030))


# --- Oturma yerleri -----------------------------------------------------------------

def upholstered(m, w, seats):
    """Yuvarlak kollu, kabarık koltuk; w dış genişlik, seats minder sayısı."""
    d, inner = 0.82, w - 0.36
    for x in (-1, 1):
        for y in (-1, 1):
            m.lathe([(0, 0), (0.017, 0, 0.003), (0.027, 0.095, 0.004), (0, 0.10)], "ahsap_koyu", segments=16, matrix=move(x * (w / 2 - 0.08), y * (d / 2 - 0.08)))
    m.box((w - 0.05, d - 0.06, 0.190), (0, 0.010, 0.190), "renkli_mat", radius=0.035, steps=5)
    lean = turn("X", -9, (0, 0.300, 0.300))
    m.puff((w - 0.10, 0.230, 0.660), (0, 0.300, 0.590), "renkli_mat", square=(0.34, 0.24), segments=52, matrix=lean)
    for i in range(seats):
        x, wide = (i - (seats - 1) / 2) * inner / seats, inner / seats
        m.puff((wide - 0.004, 0.640, 0.180), (x, -0.075, 0.350), "renkli_mat", square=(0.42, 0.22), segments=44)
        m.puff((wide - 0.020, 0.180, 0.400), (x, 0.205, 0.600), "renkli_mat", square=(0.46, 0.34), segments=40, matrix=turn("X", -11, (0, 0.205, 0.430)))
        for dx, dz in ((-0.24, 0.10), (0.24, 0.10), (0, 0), (-0.24, -0.10), (0.24, -0.10)):
            m.ball(1.0, (x + dx * wide, 0.112 + (0.10 - dz) * 0.06, 0.610 + dz), "renkli_mat", scale=(0.013, 0.007, 0.013), segments=12, matrix=turn("X", -11, (0, 0.205, 0.430)))
    for x in (-1, 1):
        side = x * (w / 2 - 0.105)
        m.box((0.150, d - 0.10, 0.340), (side, -0.005, 0.400), "renkli_mat", radius=0.050, steps=5)
        m.tube([(side + x * 0.012, -0.390, 0.585), (side + x * 0.012, -0.370, 0.585), (side + x * 0.012, 0.300, 0.585), (side + x * 0.012, 0.335, 0.585)],
               [0.082, 0.096, 0.096, 0.080], "renkli_mat", sides=26)
        m.lathe([(0, 0), (0.074, 0, 0.004), (0.070, 0.008, 0.004), (0, 0.010)], "renkli_mat", segments=26, matrix=move(side + x * 0.012, -0.388, 0.585) @ turn("X", 90))
        m.ball(1.0, (side + x * 0.012, -0.400, 0.585), "pirinc", scale=(0.012, 0.006, 0.012), segments=14)
    m.hull_box((w - 0.05, d - 0.08, 0.330), (0, 0.000, 0.265))
    m.hull_box((inner, 0.600, 0.060), (0, -0.080, 0.405))
    m.hull([(x * (w / 2 - 0.07), y, z) for x in (-1, 1) for y, z in ((0.170, 0.300), (0.400, 0.300), (0.300, 0.910), (0.460, 0.900))])
    for x in (-1, 1):
        side = x * (w / 2 - 0.095)
        m.hull([(side + a * 0.090, y, z) for a in (-1, 1) for y in (-0.385, 0.330) for z in (0.120, 0.590)] + [(side + a * 0.045, y, 0.677) for a in (-1, 1) for y in (-0.370, 0.330)])


@item(malzeme="yumusak", katman="sabit", tirmala=True)
def koltuk(m):
    upholstered(m, 0.92, 1)


@item(malzeme="yumusak", katman="sabit", tirmala=True)
def kanepe(m):
    upholstered(m, 1.72, 2)


@item(malzeme="ahsap", katman="sabit")
def sehpa(m):
    m.loft([(0.500, 0.290, 0.392), (0.520, 0.310, 0.400), (0.520, 0.310, 0.418), (0.508, 0.298, 0.426)], "ahsap_orta", power=2.8, segments=56)
    m.loft([(0.400, 0.200, 0.340), (0.400, 0.200, 0.394)], "ahsap_orta", power=2.8, segments=48)
    m.loft([(0.350, 0.165, 0.140), (0.358, 0.172, 0.146), (0.358, 0.172, 0.156), (0.350, 0.165, 0.162)], "ahsap_orta", power=2.8, segments=48)
    for x in (-1, 1):
        for y in (-1, 1):
            m.tube(curve([(x * 0.400, y * 0.215, 0), (x * 0.360, y * 0.180, 0.110), (x * 0.330, y * 0.158, 0.240), (x * 0.345, y * 0.166, 0.370)], 4),
                   [0.013 + 0.012 * (k / 12) for k in range(13)], "ahsap_orta", sides=14)
            m.hull([(x * 0.38 + a * 0.022, y * 0.20 + b * 0.022, z) for a in (-1, 1) for b in (-1, 1) for z in (0, 0.36)])
    m.hull([(x * a, y * b, z) for a, b in ((0.515, 0.170), (0.330, 0.305)) for x in (-1, 1) for y in (-1, 1) for z in (0.340, 0.426)])
    m.hull_box((0.60, 0.30, 0.022), (0, 0, 0.151))


@item(malzeme="ahsap", katman="sabit")
def sallanan_sandalye(m):
    """Nine'nin sallanan sandalyesi."""
    for x in (-1, 1):
        m.tube([(x * 0.245, y, 0.018 + 0.55 * y * y) for y in (-0.42 + 0.06 * k for k in range(15))], 0.0155, "ahsap_koyu", sides=12, flat=0.8, wide=(0, 0, 1))
        for y, top_y in ((-0.215, -0.190), (0.205, 0.170)):
            m.tube([(x * 0.240, y, 0.040), (x * 0.225, top_y, 0.380)], [0.0165, 0.0200], "ahsap_koyu", sides=12)
        m.tube([(x * 0.222, 0.180, 0.360), (x * 0.226, 0.250, 0.640), (x * 0.218, 0.330, 0.930), (x * 0.205, 0.372, 1.060)], [0.019, 0.018, 0.016, 0.014], "ahsap_koyu", sides=12)
        m.tube(curve([(x * 0.238, 0.240, 0.600), (x * 0.262, 0.050, 0.612), (x * 0.268, -0.150, 0.606), (x * 0.262, -0.230, 0.580)], 4), 0.0190, "ahsap_koyu", sides=12, flat=0.62, wide=(1, 0, 0))
        m.tube([(x * 0.228, -0.185, 0.380), (x * 0.262, -0.190, 0.595)], 0.0135, "ahsap_koyu", sides=12)
        m.hull([(x * 0.245 + a * 0.018, y, z) for a in (-1, 1) for y, z in ((-0.42, 0.115), (-0.30, 0.050), (0, 0), (0.30, 0.050), (0.42, 0.115), (0.20, 0.120), (-0.20, 0.120))])
        for y in (-0.205, 0.188):
            m.hull_box((0.036, 0.040, 0.300), (x * 0.232, y, 0.230))
        m.hull_box((0.044, 0.470, 0.030), (x * 0.258, 0.000, 0.600))
        m.hull_box((0.030, 0.030, 0.210), (x * 0.246, -0.188, 0.490))
    m.box((0.480, 0.440, 0.034), (0, -0.010, 0.385), "ahsap_koyu", radius=0.014, steps=4)
    for k in range(6):
        x = (k - 2.5) * 0.072
        m.tube([(x, 0.192, 0.390), (x, 0.262, 0.640), (x, 0.342, 0.930)], 0.0078, "ahsap_koyu", sides=10)
    m.tube(curve([(-0.225, 0.330, 0.935), (-0.110, 0.358, 0.985), (0, 0.366, 1.000), (0.110, 0.358, 0.985), (0.225, 0.330, 0.935)], 4), 0.052, "ahsap_koyu", sides=16, flat=0.26, wide=(0, 0.3, 1))
    m.puff((0.430, 0.400, 0.085), (0, -0.015, 0.436), "gul", square=(0.7, 0.35), segments=36)
    m.puff((0.360, 0.085, 0.420), (0, 0.232, 0.660), "gul", square=(0.40, 0.55), segments=36, matrix=turn("X", -15, (0, 0.200, 0.450)))
    m.hull_box((0.480, 0.440, 0.090), (0, -0.010, 0.420))
    m.hull([(x * 0.225, y, z) for x in (-1, 1) for y, z in ((0.160, 0.400), (0.220, 0.400), (0.320, 1.020), (0.385, 1.020))])


# --- Büyükler ------------------------------------------------------------------------

@item(malzeme="metal", katman="sabit")
def soba(m):
    """Döküm soba. Borusu 2,6 metredeki tavana çıkar."""
    for x in (-1, 1):
        for y in (-1, 1):
            m.tube(curve([(x * 0.185, y * 0.150, 0.150), (x * 0.205, y * 0.165, 0.075), (x * 0.195, y * 0.160, 0.025), (x * 0.225, y * 0.185, 0.008)], 3), [0.026, 0.024, 0.022, 0.018, 0.016, 0.015, 0.014, 0.015, 0.018, 0.020],
                   "demir", sides=12)
    m.box((0.500, 0.420, 0.030), (0, 0, 0.150), "demir", radius=0.010, steps=3)
    m.box((0.440, 0.360, 0.470), (0, 0, 0.395), "demir", radius=0.028, steps=4)
    m.box((0.520, 0.440, 0.030), (0, 0, 0.640), "demir", radius=0.012, steps=3)
    m.lathe([(0, 0.655), (0.092, 0.655, 0.002), (0.088, 0.663, 0.002), (0, 0.664)], "siyah", segments=30, matrix=move(-0.100, -0.060))
    front = -0.182
    m.box((0.300, 0.022, 0.230), (0, front, 0.450), "demir", radius=0.012, steps=3)
    m.box((0.232, 0.016, 0.150), (0, front - 0.008, 0.455), "kor", radius=0.010, steps=3)
    for k in range(5):
        m.box((0.009, 0.010, 0.160), (-0.090 + 0.045 * k, front - 0.020, 0.455), "demir", radius=0.003, steps=1)
    m.box((0.240, 0.018, 0.070), (0, front, 0.255), "demir", radius=0.008, steps=2)
    for x, z in ((0.168, 0.450), (0, 0.255)):
        m.tube([(x, front - 0.008, z), (x, front - 0.045, z)], 0.0055, "pirinc", sides=10)
        m.ball(0.015, (x, front - 0.052, z), "pirinc", segments=16)
    m.lathe([(0.066, 0.655), (0.082, 0.655, 0.002), (0.080, 0.680, 0.004), (0.066, 0.682)], "demir", segments=26, matrix=move(0.100, 0.080))
    m.tube([(0.100, 0.080, 0.655), (0.100, 0.080, 1.500), (0.100, 0.080, 2.590)], 0.062, "demir", sides=26)
    for z in (1.10, 1.85):
        m.lathe([(0.062, z), (0.069, z, 0.001), (0.069, z + 0.030, 0.001), (0.062, z + 0.030)], "siyah", segments=26, matrix=move(0.100, 0.080))
    m.lathe([(0.062, 2.560), (0.125, 2.590, 0.002), (0.125, 2.600, 0.001), (0.062, 2.600)], "pirinc", segments=30, matrix=move(0.100, 0.080))
    m.hull_box((0.500, 0.420, 0.520), (0, 0, 0.400))
    m.hull_box((0.520, 0.440, 0.030), (0, 0, 0.640))
    for x in (-1, 1):
        for y in (-1, 1):
            m.hull_box((0.050, 0.050, 0.145), (x * 0.200, y * 0.160, 0.0725))
    m.hull_rings([(0.066, 0.650), (0.066, 2.600)], sides=10, center=(0.100, 0.080))


@item(malzeme="ahsap", katman="sabit")
def ayakli_saat(m):
    """Sarkaçlı ayaklı saat. Sarkaç ayrı modeldir ve dolabın içinde sallanır."""
    w, d, h = 0.44, 0.26, 2.02
    m.box((w + 0.06, d + 0.04, 0.110), (0, 0, 0.055), "ahsap_koyu", radius=0.014, steps=4)
    m.box((w, d, 0.360), (0, 0, 0.270), "ahsap_koyu", radius=0.010, steps=3)
    m.box((w - 0.110, 0.012, 0.240), (0, -d / 2 - 0.002, 0.280), "ahsap_orta", radius=0.008, steps=3)
    m.box((w + 0.030, d + 0.020, 0.035), (0, 0, 0.460), "ahsap_koyu", radius=0.012, steps=4)
    for x in (-1, 1):
        m.box((0.060, d - 0.05, 0.960), (x * (w / 2 - 0.060), 0, 0.950), "ahsap_koyu", radius=0.008, steps=3)
    m.box((w - 0.080, 0.020, 0.960), (0, d / 2 - 0.040, 0.950), "ahsap_orta", radius=0, steps=1)
    m.box((w + 0.030, d + 0.020, 0.040), (0, 0, 1.440), "ahsap_koyu", radius=0.012, steps=4)
    m.box((w, d, 0.440), (0, 0, 1.660), "ahsap_koyu", radius=0.010, steps=3)
    face = move(0, -d / 2, 1.665) @ turn("X", 90)
    m.lathe([(0, 0.004), (0.150, 0.004), (0.152, 0.000)], "krem", segments=48, matrix=face)
    m.lathe([(0.148, -0.002), (0.172, 0.002, 0.004), (0.168, 0.018, 0.006), (0.148, 0.012, 0.004)], "pirinc", segments=48, matrix=face)
    for hour in range(12):
        big = hour % 3 == 0
        m.box((0.0085 if big else 0.0045, 0.0020, 0.030 if big else 0.018), (0, -d / 2 - 0.0050, 1.665 + 0.120), "siyah", radius=0, steps=1, matrix=turn("Y", 30 * hour, (0, 0, 1.665)))
    for angle, length, wide in ((-60, 0.074, 0.0110), (0, 0.108, 0.0075)):
        m.box((wide, 0.0024, length), (0, -d / 2 - 0.0075, 1.665 + length / 2 - 0.010), "siyah", radius=0.001, steps=1, matrix=turn("Y", angle, (0, 0, 1.665)))
    m.ball(0.0090, (0, -d / 2 - 0.0085, 1.665), "pirinc", segments=14)
    crown = [(-0.250, 1.880), (0.250, 1.880), (0.250, 1.915), (0.150, 1.950), (0.070, 2.010), (0, 2.040), (-0.070, 2.010), (-0.150, 1.950), (-0.250, 1.915)]
    m.prism(crown, -0.145, 0.145, "ahsap_koyu", radius=0.010, steps=3, matrix=turn("X", 90))
    m.ball(0.026, (0, 0, 2.058), "pirinc", segments=18)
    m.hull_box((w + 0.05, d + 0.04, 0.480), (0, 0, 0.240))
    for x in (-1, 1):
        m.hull_box((0.060, d - 0.05, 0.960), (x * (w / 2 - 0.060), 0, 0.950))
    m.hull_box((w - 0.080, 0.020, 0.960), (0, d / 2 - 0.040, 0.950))
    m.hull_box((w + 0.030, d + 0.020, 0.500), (0, 0, 1.670))
    m.hull([(x, y, z) for y in (-0.145, 0.145) for x, z in ((-0.250, 1.880), (0.250, 1.880), (-0.250, 1.915), (0.250, 1.915), (0, 2.05))])


@item(kutle=2.6, malzeme="metal", katman="mobilya", isik=True)
def ayakli_lamba(m):
    m.lathe([(0, 0.003), (0.150, 0.003, 0.002), (0.156, 0, 0.002), (0.160, 0.010, 0.006), (0.060, 0.026, 0.020), (0.014, 0.044, 0.008), (0.0125, 0.060)], "pirinc", segments=40)
    m.tube([(0, 0, 0.040), (0, 0, 0.700), (0, 0, 1.330)], 0.0115, "pirinc", sides=14)
    m.ball(0.022, (0, 0, 0.700), "pirinc", segments=16)
    m.lathe([(0.205, 1.180), (0.210, 1.180, 0.001), (0.118, 1.440, 0.001), (0.113, 1.440, 0.001)], "abajur", segments=44)
    m.lathe([(0.2055, 1.1805), (0.1135, 1.4395)], "isik", segments=44)
    for r, z in ((0.2095, 1.182), (0.1175, 1.438)):
        m.tube(ring(r, z, 44), 0.0045, "renkli_mat", sides=8, closed=True)
    for k in range(30):
        a = 2 * math.pi * k / 30
        m.tube([(0.2090 * math.cos(a), 0.2090 * math.sin(a), 1.180), (0.2090 * math.cos(a), 0.2090 * math.sin(a), 1.150)], [0.0030, 0.0042], "renkli_mat", sides=6)
    m.ball(0.036, (0, 0, 1.330), "isik", segments=20)
    for k in range(3):
        a = 2 * math.pi * k / 3
        m.tube([(0, 0, 1.400), (0.115 * math.cos(a), 0.115 * math.sin(a), 1.432)], 0.0025, "pirinc", sides=6)
    m.tube([(0, 0, 1.360), (0, 0, 1.405)], 0.0040, "pirinc", sides=8)
    m.hull_rings([(0.156, 0), (0.158, 0.012), (0.016, 0.050)])
    m.hull_rings([(0.016, 0.030), (0.016, 1.200)], sides=8)
    m.hull_rings([(0.210, 1.170), (0.118, 1.440)])


@item(malzeme="ahsap", katman="sabit")
def alcak_dolap(m):
    w, d, h = 1.10, 0.40, 0.46
    m.box((w, d, 0.330), (0, 0, 0.265), "ahsap_orta", radius=0.012, steps=4)
    m.box((w + 0.030, d + 0.020, 0.026), (0, 0, h - 0.013), "ahsap_orta", radius=0.010, steps=4)
    front = -d / 2 - 0.004
    for i in range(3):
        x = (i - 1) * 0.358
        m.box((0.340, 0.018, 0.290), (x, front, 0.268), "ahsap_acik", radius=0.008, steps=3)
        m.ball(0.013, (x + (0.135 if i == 0 else -0.135), front - 0.018, 0.300), "pirinc", segments=16)
    for x in (-1, 1):
        for y in (-1, 1):
            m.tube([(x * (w / 2 - 0.050), y * (d / 2 - 0.045), 0), (x * (w / 2 - 0.080), y * (d / 2 - 0.065), 0.110)], [0.0115, 0.0195], "ahsap_koyu", sides=12)
            m.hull_box((0.040, 0.040, 0.110), (x * (w / 2 - 0.065), y * (d / 2 - 0.055), 0.055))
    m.hull_box((w + 0.030, d + 0.020, 0.360), (0, 0, h - 0.180))
