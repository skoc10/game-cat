"""Hol, kilitli oda ve mutfağa sonradan eklenen eşyalar."""

import math
import random

from mathutils import Matrix, Vector

from registry import arc, glazed, item, move, ring, turn
from shapes import curve, vessel


# Balık pastanın kediye doğru eğimi (derece)
PASTA_LEAN = 36


# --- Hol ----------------------------------------------------------------------------

def phone_base(m):
    m.loft([(0.104, 0.092, 0), (0.108, 0.096, 0.006), (0.100, 0.088, 0.030), (0.066, 0.056, 0.078, 0, 0.012), (0.056, 0.046, 0.092, 0, 0.014), (0, 0, 0.094, 0, 0.014)], "renkli", power=3.6, segments=44)
    dial = move(0, -0.0665, 0.0555) @ turn("X", 48)
    m.lathe([(0, 0), (0.046, 0, 0.002), (0.046, 0.006, 0.002), (0, 0.006)], "krem", segments=36, matrix=dial)
    m.lathe([(0, 0.006), (0.043, 0.006, 0.001), (0.042, 0.010, 0.001), (0, 0.010)], "krom", segments=36, matrix=dial)
    for k in range(10):
        a = math.radians(-50 + 30 * k)
        m.lathe([(0, 0.0101), (0.0062, 0.0101), (0.0062, 0.0106), (0, 0.0106)], "siyah", segments=12, matrix=dial @ move(0.031 * math.cos(a), 0.031 * math.sin(a)))
    m.lathe([(0, 0.010), (0.014, 0.010, 0.001), (0.013, 0.013, 0.001), (0, 0.013)], "krem", segments=20, matrix=dial)
    for x in (-1, 1):
        m.box((0.014, 0.044, 0.022), (x * 0.040, 0.014, 0.100), "renkli", radius=0.006, steps=3)
    m.hull([(x * a, y, z) for a, y, z in ((0.106, -0.094, 0), (0.106, 0.094, 0), (0.100, -0.085, 0.030), (0.100, 0.085, 0.030), (0.058, -0.030, 0.092), (0.058, 0.055, 0.092)) for x in (-1, 1)])


def handset(m, at):
    for x in (-1, 1):
        m.lathe([(0, 0), (0.030, 0, 0.003), (0.032, 0.012, 0.004), (0.020, 0.030, 0.008), (0, 0.032)], "renkli", segments=26, matrix=at @ move(x * 0.092, 0.014, 0.093))
    m.tube(curve([(-0.092, 0.014, 0.118), (-0.055, 0.014, 0.131), (0.055, 0.014, 0.131), (0.092, 0.014, 0.118)], 5), 0.0125, "renkli", sides=14, matrix=at)


@item(kutle=1.2, malzeme="metal", ses="telefon")
def telefon(m):
    """Çevirmeli telefon."""
    phone_base(m)
    handset(m, move(0, 0, 0))
    m.hull([(x, y, z) for x in (-0.122, 0.122) for y in (-0.016, 0.044) for z in (0.093, 0.128)])


@item(kutle=1.0, malzeme="metal")
def telefon_acik(m):
    """Nine konuşurken masada duran, ahizesi kaldırılmış telefon."""
    phone_base(m)


@item(kutle=0.2, malzeme="plastik")
def ahize(m):
    """Nine'nin kulağına tuttuğu ahize."""
    handset(m, move(0, -0.014, -0.093))
    m.hull_box((0.230, 0.060, 0.047), (0, 0, 0.0235))


@item(kutle=0.35, malzeme="yumusak", tasinir=True)
def semsiye(m):
    """Kapalı şemsiye; yatık durur."""
    lay = move(0, 0, 0.030) @ turn("X", 90)
    folds = [[(r * (1 + 0.16 * math.sin(8 * a))) for a in (2 * math.pi * s / 48 for s in range(48))] for r in (1,)][0]
    rings = []
    for z, r in ((-0.300, 0.005), (-0.270, 0.012), (-0.120, 0.024), (0.060, 0.029), (0.170, 0.026), (0.200, 0.014)):
        rings.append([m.bm.verts.new((r * folds[s] * math.cos(2 * math.pi * s / 48), r * folds[s] * math.sin(2 * math.pi * s / 48), z)) for s in range(48)])
    faces = m._stitch(rings, 48) + [m.bm.faces.new(rings[0]), m.bm.faces.new(rings[-1])]
    m._finish(faces, "renkli_mat", lay)
    m.tube([(0, 0, -0.360), (0, 0, -0.300), (0, 0, 0.300)], [0.0030, 0.0050, 0.0060], "krom", sides=10, matrix=lay)
    m.tube([(0, 0, 0.250)] + arc(0.034, 180, 0, 12, (0.034, 0, 0.330)) + [(0.068, 0, 0.300)], 0.0100, "ahsap_koyu", sides=12, matrix=lay)
    m.lathe([(0.0292, 0.040), (0.0320, 0.040, 0.001), (0.0320, 0.056, 0.001), (0.0292, 0.056)], "krem", segments=24, matrix=lay)
    m.hull_rings([(0.008, -0.340), (0.031, 0.020), (0.030, 0.180)], sides=10, matrix=lay)
    m.hull_box((0.090, 0.020, 0.150), (0.034, 0, 0.300), matrix=lay)


@item(pieces=14, seed=51, kutle=2.4, malzeme="seramik", kirilma=2.4, katman="mobilya")
def semsiyelik(m):
    side = [(0.100, 0), (0.112, 0.020), (0.118, 0.150), (0.106, 0.300), (0.112, 0.420), (0.124, 0.450)]
    m.lathe(vessel(side, 0.0070, cuts=(0.150, 0.170, 0.280, 0.300)), glazed("renkli", "krem", [(0.150, 0.170, "krem"), (0.280, 0.300, "krem")]), segments=44)
    m.hull_tub((0.224, 0.224), 0.0, 0.450, wall=0.018, floor=0.016)


@item(kutle=0.55, malzeme="yumusak", tasinir=True)
def bot(m):
    """Yağmur botu."""
    m.loft([(0.046, 0.118, 0, 0, -0.030), (0.050, 0.124, 0.006, 0, -0.030), (0.050, 0.124, 0.018, 0, -0.030), (0.044, 0.116, 0.022, 0, -0.030)], "krem", power=2.6, segments=36)
    m.loft([(0.044, 0.114, 0.020, 0, -0.030), (0.047, 0.117, 0.045, 0, -0.029), (0.045, 0.100, 0.075, 0, -0.012), (0.043, 0.068, 0.105, 0, 0.022), (0.043, 0.050, 0.140, 0, 0.036),
            (0.048, 0.054, 0.230, 0, 0.038), (0.053, 0.060, 0.268, 0, 0.038), (0.049, 0.056, 0.270, 0, 0.038), (0.042, 0.048, 0.180, 0, 0.037), (0, 0, 0.160, 0, 0.037)], "renkli", power=2.2, segments=36)
    m.loft([(0.0535, 0.0605, 0.246, 0, 0.038), (0.0560, 0.0630, 0.250, 0, 0.038), (0.0560, 0.0630, 0.266, 0, 0.038), (0.0535, 0.0605, 0.271, 0, 0.038)], "krem", power=2.2, segments=36)
    m.hull([(x * 0.046, y, z) for x in (-1, 1) for y, z in ((-0.145, 0), (0.086, 0), (-0.140, 0.050), (-0.060, 0.090), (0.090, 0.090))])
    m.hull([(x * 0.050, y, z) for x in (-1, 1) for y, z in ((-0.012, 0.090), (0.090, 0.090), (-0.018, 0.270), (0.096, 0.270))])


@item(kutle=0.28, malzeme="yumusak", tasinir=True)
def ayakkabi(m):
    """Nine'nin bağcıklı ayakkabısı."""
    m.loft([(0.038, 0.108, 0), (0.041, 0.112, 0.004), (0.041, 0.112, 0.014), (0.037, 0.106, 0.018)], "siyah", power=2.5, segments=36)
    m.loft([(0.037, 0.105, 0.016), (0.040, 0.108, 0.034), (0.036, 0.094, 0.056, 0, 0.012), (0.032, 0.056, 0.078, 0, 0.044), (0.031, 0.050, 0.092, 0, 0.048), (0.026, 0.044, 0.092, 0, 0.048), (0, 0, 0.060, 0, 0.044)],
           "renkli", power=2.3, segments=36)
    for k in range(3):
        m.tube([(-0.019, -0.030 + 0.018 * k, 0.062 + 0.007 * k), (0, -0.032 + 0.018 * k, 0.068 + 0.007 * k), (0.019, -0.030 + 0.018 * k, 0.062 + 0.007 * k)], 0.0022, "krem", sides=6)
    m.hull([(x * 0.040, y, z) for x in (-1, 1) for y, z in ((-0.108, 0), (0.108, 0), (-0.106, 0.034), (0.100, 0.092), (0.000, 0.090), (-0.050, 0.064))])


def gemi(m):
    """Şişenin içindeki yelkenli ve mantar."""
    lay = move(0, 0, 0)
    m.prism([(-0.046, 0.034), (0.040, 0.034), (0.052, 0.050), (-0.054, 0.050)], -0.011, 0.011, "ahsap_koyu", radius=0.003, matrix=turn("X", 90))
    for x, tall in ((-0.022, 0.034), (0.014, 0.040)):
        m.tube([(x, 0, 0.048), (x, 0, 0.052 + tall)], 0.0012, "ahsap_acik", sides=6)
        m.prism([(x - 0.014, 0.054), (x + 0.014, 0.054), (x + 0.010, 0.050 + tall), (x - 0.010, 0.050 + tall)], -0.0010, 0.0010, "kumas", radius=0, matrix=turn("X", 90))
    m.ball(1.0, (0, 0, 0.026), "mavi", scale=(0.090, 0.030, 0.014), segments=24)
    m.lathe([(0, 0.176), (0.0118, 0.176), (0.0132, 0.206, 0.002), (0, 0.206)], "mantar", segments=16, matrix=move(0, 0, 0.0475) @ turn("Y", 90))


@item(pieces=13, seed=52, kutle=0.55, malzeme="cam", kirilma=2.2, tasinir=True, whole=(gemi,))
def sise_gemi(m):
    lay = move(0, 0, 0.0475) @ turn("Y", 90)
    m.lathe([(0, -0.104), (0.040, -0.104, 0.006), (0.0465, -0.096, 0.004), (0.0465, 0.070, 0.024), (0.0170, 0.122, 0.014), (0.0155, 0.186, 0.002), (0.0190, 0.188, 0.001), (0.0190, 0.200, 0.002), (0, 0.200)],
            "cam_seffaf", segments=32, matrix=lay)
    m.hull_rings([(0.0440, -0.104), (0.0465, -0.096), (0.0465, 0.066), (0.018, 0.120)], sides=14, matrix=lay)
    m.hull_rings([(0.018, 0.110), (0.018, 0.206)], sides=8, matrix=lay)


def buyuk_yapraklar(m):
    rng = random.Random(8)
    m.lathe([(0, 0.030), (0.098, 0.030, 0.004), (0.134, 0.206, 0.004), (0.080, 0.222, 0.010), (0, 0.224)], "toprak", segments=30)
    for i in range(17):
        around = i * 2.399 + rng.uniform(-0.2, 0.2)
        share = i / 16
        reach, height = 0.060 + 0.215 * (1 - share) + rng.uniform(-0.02, 0.03), 0.400 + 0.420 * share + rng.uniform(-0.03, 0.03)
        out = Vector((math.cos(around), math.sin(around), 0))
        base, tip = out * 0.022 + Vector((0, 0, 0.215)), out * reach + Vector((0, 0, height))
        bend = out * reach * 0.30 + Vector((0, 0, height * 0.88))
        m.tube([base.lerp(bend, t).lerp(bend.lerp(tip, t), t) for t in (0, 0.2, 0.4, 0.6, 0.8, 1.0)], [0.0058, 0.0052, 0.0046, 0.0040, 0.0036, 0.0030], "yaprak_acik", sides=8)
        size = rng.uniform(0.070, 0.092)
        tilt = Matrix.Translation(tip) @ Matrix.Rotation(around, 4, "Z") @ Matrix.Rotation(math.radians(rng.uniform(20, 55)), 4, "Y")
        leaf = "yaprak" if i % 4 else "yaprak_acik"
        m.ball(1.0, (size * 0.72, 0, 0), leaf, scale=(size, size * 0.62, size * 0.055), segments=20, matrix=tilt)
        m.tube([(0, 0, size * 0.045), (size * 0.8, 0, size * 0.075), (size * 1.6, 0, size * 0.030)], [0.0026, 0.0020, 0.0008], "yaprak_acik", sides=6, matrix=tilt)


@item(pieces=15, seed=53, kutle=4.0, malzeme="seramik", kirilma=2.2, katman="mobilya", whole=(buyuk_yapraklar,))
def saksi_buyuk(m):
    """Büyük yapraklı yer bitkisi; saksısıyla devrilir."""
    m.lathe([(0, 0), (0.105, 0, 0.005), (0.142, 0.200, 0.004), (0.158, 0.203, 0.004), (0.161, 0.250, 0.006), (0.146, 0.250, 0.004), (0.136, 0.206, 0.004), (0.100, 0.016, 0.006), (0, 0.016)], "renkli", segments=44)
    m.hull_rings([(0.105, 0), (0.142, 0.200), (0.160, 0.204), (0.160, 0.250)])
    m.hull_rings([(0.040, 0.250), (0.150, 0.500), (0.120, 0.860)], sides=8)


@item(kutle=0.9, malzeme="ahsap", katman="mobilya", asili=True)
def supurge(m):
    """Duvara asılı saplı süpürge. Başlangıç noktası sapın üstü; duvar +Y yönünde."""
    m.tube([(0, 0, 0.020), (0, 0, -0.500), (0, 0, -0.980)], [0.0110, 0.0120, 0.0125], "ahsap_acik", sides=14)
    m.tube(arc(0.018, 0, 360, 14, (0, 0, 0.034))[:-1], 0.0028, "deri", sides=6, closed=True)
    rng = random.Random(3)
    m.loft([(0.022, 0.016, -0.950), (0.040, 0.024, -0.985), (0.074, 0.032, -1.060), (0.105, 0.034, -1.190), (0.122, 0.036, -1.290), (0, 0, -1.286)][::-1], "hasir", power=2.4, segments=40)
    for z, a, b in ((-0.985, 0.0420, 0.0262), (-1.020, 0.0585, 0.0300)):
        m.tube([(a * math.cos(t), b * math.sin(t), z) for t in (2 * math.pi * k / 28 for k in range(28))], 0.0042, "elma", sides=8, closed=True)
    for k in range(34):
        t = 2 * math.pi * k / 34
        c, s = math.cos(t), math.sin(t)
        m.tube([(0.060 * c, 0.031 * s, -1.030), (0.122 * c + rng.uniform(-0.003, 0.003), 0.037 * s, -1.288 - rng.uniform(0, 0.022))], [0.0022, 0.0030], "hasir_koyu" if k % 3 == 0 else "hasir", sides=5)
    m.hull_rings([(0.013, 0.020), (0.013, -0.980)], sides=8)
    m.hull([(x * a, y * b, z) for a, b, z in ((0.040, 0.026, -0.985), (0.112, 0.036, -1.190), (0.122, 0.037, -1.300)) for x in (-1, 1) for y in (-1, 1)])


@item(kutle=0.02, malzeme="kagit", tasinir=True)
def mektup(m):
    m.box((0.150, 0.100, 0.0036), (0, 0, 0.0019), "krem", radius=0.001, steps=1)
    m.prism([(-0.074, 0.049), (0, -0.008), (0.074, 0.049)], 0.0034, 0.0044, "kagit", radius=0.0003, steps=1)
    m.lathe([(0, 0.0043), (0.0095, 0.0043, 0.001), (0.0088, 0.0068, 0.001), (0, 0.0068)], "elma", segments=18, matrix=move(0, -0.004))
    m.hull_box((0.150, 0.100, 0.0045), (0, 0, 0.00225))


@item(malzeme="ahsap", katman="sabit")
def ayakkabilik(m):
    """Üstü minderli, altı açık raflı ayakkabı bankı."""
    w, d, h = 0.96, 0.34, 0.44
    for x in (-1, 0, 1):
        size, center = (0.024, d, h - 0.03), (x * (w / 2 - 0.012), 0, (h - 0.03) / 2)
        m.box(size, center, "boya_beyaz", radius=0.005)
        m.hull_box(size, center)
    for z in (0.060, 0.230, h - 0.015):
        size, center = (w, d, 0.024 if z < h - 0.02 else 0.030), (0, 0, z)
        m.box(size, center, "boya_beyaz", radius=0.006)
        m.hull_box(size, center)
    m.puff((w - 0.02, d - 0.01, 0.070), (0, 0, h + 0.030), "renkli_mat", square=(0.55, 0.16), segments=52)
    m.hull_box((w - 0.03, d - 0.02, 0.062), (0, 0, h + 0.031))


@item(malzeme="yumusak", katman="sabit", tirmala=True)
def portmanto(m):
    """Duvar askısı ve üstündeki mont, atkı, şapka. Başlangıç noktası tahtanın ortası; duvar +Y yönünde."""
    m.box((0.92, 0.024, 0.130), (0, 0, 0), "ahsap_orta", radius=0.009, steps=3)
    m.box((0.98, 0.130, 0.022), (0, -0.052, 0.075), "ahsap_orta", radius=0.008, steps=3)
    for x in (-0.345, -0.115, 0.115, 0.345):
        m.tube(curve([(x, -0.010, -0.010), (x, -0.055, -0.030), (x, -0.078, -0.012), (x, -0.080, 0.014)], 4), 0.0068, "pirinc", sides=10)
        m.ball(0.011, (x, -0.080, 0.018), "pirinc", segments=14)
    # Mont
    x = -0.115
    m.loft([(0.030, 0.026, -0.020, x, -0.055), (0.100, 0.044, -0.060, x, -0.062), (0.150, 0.060, -0.110, x, -0.070), (0.150, 0.066, -0.300, x, -0.074), (0.165, 0.074, -0.560, x, -0.078),
            (0.172, 0.080, -0.720, x, -0.080), (0.160, 0.070, -0.728, x, -0.080), (0, 0, -0.700, x, -0.080)][::-1], "renkli_mat", power=2.6, segments=44)
    for side in (-1, 1):
        m.tube(curve([(x + side * 0.120, -0.070, -0.105), (x + side * 0.176, -0.082, -0.220), (x + side * 0.182, -0.090, -0.400), (x + side * 0.172, -0.098, -0.520)], 4),
               [0.052, 0.053, 0.052, 0.050, 0.048, 0.047, 0.046, 0.046, 0.045, 0.045, 0.044, 0.044, 0.043], "renkli_mat", sides=16)
        m.box((0.070, 0.010, 0.014), (x + side * 0.080, -0.152, -0.500), "krem", radius=0.004, steps=2)
    for k in range(4):
        m.lathe([(0, 0), (0.0110, 0, 0.001), (0.0095, 0.005, 0.001), (0, 0.005)], "pirinc", segments=14, matrix=move(x, -0.137 - 0.004 * k, -0.200 - 0.120 * k) @ turn("X", 90))
    # Atkı
    for k, (dx, end) in enumerate(((-0.022, -0.540), (0.026, -0.450))):
        m.tube([(0.115 + dx * (0.3 + t), -0.070 - 0.016 * k, 0.010 + (end - 0.010) * t) for t in (0, 0.1, 0.3, 0.6, 0.9, 1.0)], [0.022, 0.036, 0.038, 0.038, 0.039, 0.038], "gul", sides=12, flat=0.24, wide=(1, 0, 0))
        for t in (0.70, 0.80, 0.90):
            z = 0.010 + (end - 0.010) * t
            m.tube([(0.115 + dx * (0.3 + t), -0.070 - 0.016 * k, z), (0.115 + dx * (0.3 + t), -0.070 - 0.016 * k, z - 0.016)], 0.0395, "krem", sides=12, flat=0.26, wide=(1, 0, 0))
    # Şapka
    hat = move(0.345, -0.072, 0.020) @ turn("X", -74)
    m.lathe([(0, 0.080), (0.060, 0.076, 0.012), (0.080, 0.020, 0.010), (0.140, 0.004, 0.006), (0.143, 0, 0.001), (0.080, 0.008, 0.008), (0, 0.012)], "hasir", segments=40, matrix=hat)
    m.lathe([(0.0725, 0.022), (0.0830, 0.022), (0.0790, 0.040), (0.0700, 0.040)], "elma", segments=40, matrix=hat)
    m.hull_box((0.98, 0.130, 0.150), (0, -0.052, 0.010))
    m.hull_box((0.360, 0.150, 0.680), (-0.115, -0.080, -0.390))


# --- Kilitli oda -----------------------------------------------------------------------

@item(malzeme="yumusak", katman="sabit", yenir=True)
def balik_pasta(m):
    """Dev balık pasta: finalin sürprizi. Başı -X yönünde; kedi yerden de görsün diye eğik bir altlıkta durur."""
    m.loft([(0.560, 0.300, 0), (0.580, 0.320, 0.010), (0.580, 0.320, 0.026), (0.560, 0.300, 0.034)], "ahsap_acik", power=3.0, segments=60)

    def outline(grow):
        body = []
        for k in range(40):
            a = math.pi * k / 39
            x = -0.300 * math.cos(a) - 0.110
            body.append((x - grow * math.cos(a), (0.205 + grow) * math.sin(a) ** 0.80 * (1 - 0.18 * max(0, x) / 0.3)))
        tail = [(0.235, 0.060 + grow), (0.330, 0.120 + grow), (0.440 + grow, 0.210 + grow), (0.415 + grow, 0.100), (0.395 + grow, 0.0)]
        upper = [p for p in body if p[0] < 0.05 or p[1] > 0.075 + grow] + tail
        return upper + [(x, -y) for x, y in reversed(upper[1:-1])]
    m.prism(outline(0.0), 0.034, 0.110, "hamur", radius=0.012, steps=3)
    m.prism(outline(0.006), 0.100, 0.122, "krema", radius=0.008, steps=3)
    m.prism(outline(-0.004), 0.120, 0.186, "hamur", radius=0.012, steps=3)
    m.prism(outline(0.004), 0.178, 0.214, lambda c, n: "turkuaz" if c.x > -0.235 else "krema", radius=0.013, steps=4)
    for row in range(6):
        for k in range(-3, 4):
            x, y = -0.180 + 0.062 * row, 0.052 * k + 0.026 * (row % 2)
            if abs(y) < 0.180 * math.cos((x + 0.110) / 0.300 * 1.25) - 0.010:
                m.ball(1.0, (x, y, 0.212), ("mavi", "gok", "krema")[(row + k) % 3], scale=(0.027, 0.0255, 0.012), segments=16)
    m.ball(1.0, (-0.300, 0.060, 0.216), "krema", scale=(0.036, 0.036, 0.013), segments=22)
    m.ball(1.0, (-0.306, 0.060, 0.228), "cikolata", scale=(0.019, 0.019, 0.009), segments=18)
    m.tube(arc(0.062, 200, 330, 12, (-0.352, -0.005, 0.216), "xy"), 0.0075, "pembe", sides=10)
    for x, y in ((0.330, 0.105), (0.330, -0.105), (0.300, 0), (0.385, 0.150), (0.385, -0.150), (0.365, 0.045), (0.365, -0.045)):
        m.ball(1.0, (x, y, 0.214), "gok", scale=(0.030, 0.012, 0.010), segments=14)
    edge = outline(0.012)
    for k in range(0, len(edge), 2):
        m.lathe([(0, 0), (0.0165, 0.002, 0.004), (0.0130, 0.016, 0.005), (0.0045, 0.027, 0.002), (0, 0.029)], "krema", segments=12, matrix=move(edge[k][0], edge[k][1], 0.032))
    m.hull_box((1.120, 0.600, 0.034), (0, 0, 0.017))
    m.hull([(x, y * s, z) for x, y in ((-0.405, 0.050), (-0.330, 0.150), (-0.110, 0.205), (0.120, 0.120), (0.235, 0.060)) for s in (-1, 1) for z in (0.034, 0.216)])
    m.hull([(x, y * s, z) for x, y in ((0.200, 0.060), (0.440, 0.215), (0.410, 0.100)) for s in (-1, 1) for z in (0.034, 0.214)])
    lean, lift = math.radians(PASTA_LEAN), 0.232
    tilt = move(0, 0, lift) @ turn("X", PASTA_LEAN)
    m.bm.transform(tilt)
    m.hulls = [[tilt @ point for point in hull] for hull in m.hulls]
    # Eğik altlık: yandan bakınca kama biçiminde
    side = Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
    wedge = [(-0.232, 0.0), (0.232, 0.0)] + [(t * math.cos(lean), lift + t * math.sin(lean)) for t in (0.283, -0.283)]
    m.prism(wedge, -0.505, 0.505, "pembe", radius=0.010, steps=3, matrix=side)
    m.hull([(x, y, z) for x in (-0.505, 0.505) for y, z in wedge])
    for k in range(27):
        m.ball(0.0125, (-0.494 + 0.038 * k, -0.238, 0.0125), "krema", segments=12)
    # "1" biçimli mum: kedi geleli bir yıl oldu
    base = tilt @ Vector((-0.080, 0, 0.206))
    stand = move(base.x, base.y + 0.009, base.z) @ turn("X", 90)
    m.prism([(-0.016, 0), (0.016, 0), (0.016, 0.128), (-0.002, 0.128), (-0.040, 0.092), (-0.028, 0.078), (-0.016, 0.090)], 0, 0.018,
            lambda c, n: "krema" if (c.z - base.z) % 0.032 < 0.013 else "kiremit", radius=0.004, steps=3, matrix=stand)
    m.tube([(base.x + 0.004, base.y, base.z + 0.126), (base.x + 0.004, base.y, base.z + 0.141)], 0.0015, "siyah", sides=8)
    m.ball(1.0, (base.x + 0.004, base.y, base.z + 0.156), "isik", scale=(0.0090, 0.0090, 0.0185), segments=14)
    # Önünde çikolata plaka: kedinin adını oyun yazar
    m.box((0.400, 0.014, 0.090), (0, 0, 0.045), "cikolata", radius=0.006, steps=3, matrix=move(0, -0.300, 0.002) @ turn("X", -20))


@item(malzeme="yumusak", katman="sabit")
def parti_masasi(m):
    """Alçak kutlama masası: yere kadar inen fistolu örtü, önünde flamalar. Kedi önünde durunca üstünü görür."""
    a, b, top, n = 0.700, 0.430, 0.300, 168
    power = 4.5

    def spot(k, grow, z):
        c, d = math.cos(2 * math.pi * k / n), math.sin(2 * math.pi * k / n)
        size = (abs(c) ** power + abs(d) ** power) ** (-1 / power)
        return Vector(((a + grow) * c * size, (b + grow) * d * size, z))
    # Üst yüz ve eteğin kıvrımları tek parça örtüdür.
    rings = [[m.bm.verts.new((0, 0, top))]]
    for share in (0.35, 0.70, 0.93):
        rings.append([m.bm.verts.new((spot(k, 0, top).x * share, spot(k, 0, top).y * share, top)) for k in range(n)])
    rings.append([m.bm.verts.new(spot(k, 0.004, top - 0.005)) for k in range(n)])
    for step in range(1, 9):
        t = step / 8
        row = []
        for k in range(n):
            wave = 0.5 + 0.5 * math.sin(2 * math.pi * k * 28 / n)
            hem = 0.016 * abs(math.sin(math.pi * k * 28 / n)) if step == 8 else 0.0
            row.append(m.bm.verts.new(spot(k, 0.008 + 0.028 * t * wave + 0.012 * t, top - 0.006 - (top - 0.030) * t + hem)))
        rings.append(row)
    faces = m._stitch(rings, n)
    m._finish(faces, lambda c, _n: "renkli_mat" if c.z < 0.066 else ("krem" if c.z < 0.084 else "kumas"), None)
    # Önde ve arkada üçgen flamalar: iki sarkık ip
    colors = ("kiremit", "hardal", "turkuaz", "pembe", "mavi", "lila")
    for s in (-1, 1):
        for part in (-1, 1):
            rope = []
            for k in range(17):
                t = k / 16
                rope.append(Vector((part * (0.030 + 0.610 * t), s * (b + 0.030), top - 0.022 - 0.200 * t * (1 - t))))
            m.tube(rope, 0.0026, "hasir", sides=6)
            for k in range(1, 16, 2):
                at = rope[k]
                half = 0.030
                m.prism([(-half, 0), (half, 0), (0, -0.062)], -0.0012, 0.0012, colors[(k // 2 + (3 if part > 0 else 0)) % 6], radius=0.0005, steps=1,
                        matrix=move(at.x, at.y + s * 0.003, at.z) @ turn("X", 90))
    m.hull([(x * p, y * q, z) for p, q in ((a, b * 0.72), (a * 0.80, b)) for x in (-1, 1) for y in (-1, 1) for z in (0, top)])


@item(kutle=0.10, malzeme="yumusak", tasinir=True, yenir=True)
def kapkek(m):
    """Parti kapkeki: kâğıt kalıp, döne döne sıkılmış krema, tepesinde küçük balık bisküvi."""
    cup = []
    for r, z in ((0.0215, 0.0), (0.0290, 0.030)):
        cup.append([m.bm.verts.new(((r + 0.0012 * (k % 2)) * math.cos(2 * math.pi * k / 48), (r + 0.0012 * (k % 2)) * math.sin(2 * math.pi * k / 48), z)) for k in range(48)])
    faces = m._stitch(cup, 48) + [m.bm.faces.new(ring_) for ring_ in cup]
    m._finish(faces, "renkli", None)
    m.lathe([(0, 0.028), (0.0290, 0.028, 0.003), (0.0315, 0.034, 0.004), (0.0270, 0.040, 0.004), (0, 0.042)], "hamur", segments=30)
    path, wide = [], []
    for k in range(76):
        t = k / 75
        r = 0.0190 * (1 - t) ** 0.8
        path.append((r * math.cos(k * 0.52), r * math.sin(k * 0.52), 0.043 + 0.026 * t))
        wide.append(0.0092 * (1 - 0.72 * t))
    m.tube(path, wide, "krema", sides=10)
    body = [(-0.0150 * math.cos(math.pi * k / 11) - 0.002, 0.0075 * math.sin(math.pi * k / 11)) for k in range(12)]
    fish = body + [(0.0205, 0.0080), (0.0180, 0.0)] + [(0.0205, -0.0080)] + [(x, -y) for x, y in body[-2:0:-1]]
    m.prism(fish, -0.0016, 0.0016, "gok", radius=0.0007, steps=2, matrix=move(0, 0.002, 0.0735) @ turn("X", 78) @ turn("Z", 24))
    m.ball(0.0014, (-0.0085, -0.0002, 0.0722), "siyah", segments=8)
    m.hull_rings([(0.0215, 0), (0.0310, 0.034), (0.0270, 0.050), (0.0080, 0.070)], sides=12)


@item(malzeme="yumusak", katman="sabit", tirmala=True)
def kedi_evi(m):
    """Tırmanılan kedi evi: iki ip sarılı direk, bir yuva, üç basamak."""
    m.box((0.760, 0.560, 0.050), (0, 0, 0.025), "renkli_mat", radius=0.020, steps=4)
    posts = ((-0.240, 0.130, 0.050, 1.180), (0.250, 0.120, 0.050, 0.780), (0.220, -0.150, 0.050, 0.420))
    for x, y, low, high in posts:
        m.tube([(x, y, low), (x, y, high)], 0.040, "hasir_koyu", sides=18)
        turns = int((high - low) / 0.017)
        for k in range(turns):
            m.tube(ring(0.0435, low + 0.010 + 0.017 * k, 20, (x, y)), 0.0088, "hasir", sides=6, closed=True)
        m.hull_rings([(0.052, low), (0.052, high)], sides=10, center=(x, y))
    # Yuva: önünde yuvarlak giriş
    w, d, low, high = 0.420, 0.400, 0.050, 0.430
    cx, cy = -0.150, -0.050
    for size, center in (((0.022, d, high - low), (cx - w / 2, cy, (low + high) / 2)), ((0.022, d, high - low), (cx + w / 2, cy, (low + high) / 2)), ((w, 0.022, high - low), (cx, cy + d / 2, (low + high) / 2))):
        m.box(size, center, "renkli_mat", radius=0.009, steps=3)
        m.hull_box(size, center)
    hole, corners = 0.125, []
    for k in range(48):
        a = 2 * math.pi * k / 48
        c, s = math.cos(a), math.sin(a)
        size = 1 / max(abs(c) / (w / 2), abs(s) / ((high - low) / 2))
        corners.append(((hole * c, hole * s), (c * size, s * size)))
    middle = (low + high) / 2
    front = cy - d / 2
    rows = [[m.bm.verts.new((cx + p[0], front + dy, middle + p[1])) for p in side] for side, dy in
            (([a for a, b in corners], -0.011), ([b for a, b in corners], -0.011), ([b for a, b in corners], 0.011), ([a for a, b in corners], 0.011))]
    faces = [m.bm.faces.new((rows[i][k], rows[i][(k + 1) % 48], rows[(i + 1) % 4][(k + 1) % 48], rows[(i + 1) % 4][k])) for i in range(4) for k in range(48)]
    m._finish(faces, "renkli_mat", None)
    m.tube([(cx + hole * math.cos(a), front - 0.010, middle + hole * math.sin(a)) for a in (2 * math.pi * k / 40 for k in range(40))], 0.0130, "krem", sides=10, closed=True)
    for x in (-1, 1):
        m.hull_box((w / 2 - hole + 0.010, 0.022, high - low), (cx + x * (w / 4 + hole / 2), front, middle))
    m.hull_box((w, 0.022, middle - hole - low + 0.010), (cx, front, (low + middle - hole) / 2))
    # Basamaklar
    for x, y, z, a, b in ((cx, cy, 0.445, 0.250, 0.235), (0.235, 0.020, 0.795, 0.200, 0.230), (-0.215, 0.090, 1.195, 0.215, 0.180), (0.225, -0.160, 0.430, 0.150, 0.110)):
        m.loft([(a - 0.012, b - 0.012, z - 0.018, x, y), (a, b, z - 0.008, x, y), (a, b, z + 0.006, x, y), (a - 0.014, b - 0.014, z + 0.018, x, y)], "renkli_mat", power=3.4, segments=44)
        m.hull([(x + s * a * 0.96, y + t * b * 0.96, z + h) for s in (-1, 1) for t in (-1, 1) for h in (-0.018, 0.018)])
    m.tube([(x, y, z) for x, y, z in ((0.030, 0.020, 1.180), (0.030, 0.020, 0.960))], 0.0022, "krem", sides=6)
    m.ball(0.026, (0.030, 0.020, 0.936), "elma", segments=18)
    for dx in (-0.014, 0, 0.014):
        m.ball(1.0, (0.030 + dx, 0.020, 0.905), "hardal", scale=(0.006, 0.003, 0.018), segments=10)
    m.hull_box((0.760, 0.560, 0.050), (0, 0, 0.025))


@item(kutle=0.22, malzeme="metal", tasinir=True)
def mama_kabi(m):
    m.lathe([(0, 0.004), (0.060, 0.004, 0.001), (0.072, 0, 0.002), (0.078, 0.006, 0.004), (0.066, 0.040, 0.002), (0.063, 0.042, 0.002), (0.058, 0.038, 0.002), (0.052, 0.014, 0.006), (0, 0.011)],
            glazed("renkli", "metal"), segments=36)
    for k in range(46):
        a, r = k * 2.4, 0.045 * math.sqrt((k + 0.5) / 46)
        m.ball(1.0, (r * math.cos(a), r * math.sin(a), 0.0165 + 0.0085 * (1 - (r / 0.045) ** 2) + 0.002 * (k % 2)), "deri" if k % 3 else "ekmek", scale=(0.0070, 0.0062, 0.0050), segments=8)
    m.hull_rings([(0.074, 0), (0.078, 0.007), (0.066, 0.041)])


def ribbon_box(m, w, h):
    m.box((w, w, h), (0, 0, h / 2), "renkli", radius=0.003, steps=2)
    m.box((w + 0.008, w + 0.008, h * 0.22), (0, 0, h * 0.90), "renkli", radius=0.003, steps=2)
    band = w * 0.13
    for angle in (0, 90):
        spin = turn("Z", angle)
        m.box((w + 0.011, band, 0.0035), (0, 0, h * 1.012), "krem", radius=0.001, steps=1, matrix=spin)
        for x in (-1, 1):
            m.box((0.003, band, h * 0.79), (x * (w / 2 + 0.0005), 0, h * 0.395), "krem", radius=0.001, steps=1, matrix=spin)
            m.box((0.003, band, h * 0.23), (x * (w / 2 + 0.0045), 0, h * 0.90), "krem", radius=0.001, steps=1, matrix=spin)
    for k, angle in enumerate((20, 160, 95, 265)):
        m.puff((w * 0.34, w * 0.15, w * 0.13), (w * 0.17, 0, 0), "krem", square=(1.0, 0.8), segments=16, matrix=move(0, 0, h * 1.03) @ turn("Z", angle) @ turn("Y", -24 if k < 2 else -8))
    m.ball(w * 0.055, (0, 0, h * 1.06), "krem", segments=14)
    m.hull_box((w + 0.008, w + 0.008, h * 1.01), (0, 0, h * 0.505))
    m.hull_rings([(w * 0.24, h), (w * 0.16, h * 1.03 + w * 0.15)], sides=8)


@item(kutle=0.22, malzeme="kagit", tasinir=True)
def hediye(m):
    ribbon_box(m, 0.145, 0.120)


@item(kutle=0.9, malzeme="kagit", katman="mobilya")
def hediye_buyuk(m):
    ribbon_box(m, 0.300, 0.240)


@item(malzeme="yumusak", katman="sabit")
def balonlar(m):
    """Ağırlığa bağlı balon demeti."""
    m.lathe([(0, 0), (0.050, 0, 0.004), (0.052, 0.012, 0.004), (0.030, 0.045, 0.006), (0.010, 0.056, 0.003), (0, 0.057)], "hardal", segments=28)
    for k, (x, y, z, name) in enumerate(((-0.170, 0.020, 1.280, "elma"), (0.150, 0.060, 1.360, "turkuaz"), (0.010, -0.120, 1.180, "hardal"), (-0.010, 0.120, 1.480, "pembe"), (0.210, -0.090, 1.150, "lila"))):
        m.tube(curve([(0, 0, 0.055), (x * 0.25, y * 0.25, 0.400), (x * 0.70, y * 0.70, 0.800), (x, y, z - 0.150)], 5), 0.0014, "krem", sides=5)
        m.lathe(curve([(0, -0.145), (0.010, -0.142), (0.052, -0.092), (0.098, -0.010), (0.092, 0.062), (0.052, 0.104), (0, 0.118)], 4), name, segments=30, matrix=move(x, y, z))
        m.lathe([(0, 0), (0.0110, 0, 0.001), (0.0040, 0.012, 0.001), (0, 0.012)], name, segments=12, matrix=move(x, y, z - 0.156))
    m.hull_rings([(0.052, 0), (0.052, 0.012), (0.012, 0.057)])


# --- Mutfağa ek --------------------------------------------------------------------------

def biscuit(k):
    def build(m):
        a = k * 2.2
        spot = move(0.026 * math.cos(a), 0.026 * math.sin(a), 0.014 + 0.017 * k) @ turn("X", 14 * math.sin(k * 1.7)) @ turn("Y", 12 * math.cos(k))
        m.lathe([(0, 0), (0.0290, 0, 0.004), (0.0290, 0.0085, 0.004), (0, 0.0100)], "hamur", segments=22, matrix=spot)
        for i in range(6):
            b = i * 1.9 + k
            m.ball(0.0034, (0.0165 * math.cos(b) * (0.4 + 0.12 * i), 0.0165 * math.sin(b) * (0.4 + 0.12 * i), 0.0092), "cikolata", segments=8, matrix=spot)
    build.__name__ = f"kurabiye_{k}"
    return build


@item(pieces=13, seed=61, kutle=0.95, malzeme="seramik", kirilma=2.0, whole=tuple(biscuit(k) for k in range(7)))
def kurabiye_kavanozu(m):
    m.lathe([(0, 0.004), (0.054, 0.004, 0.001), (0.058, 0, 0.002), (0.074, 0.020, 0.018), (0.080, 0.075, 0.030), (0.068, 0.135, 0.016), (0.056, 0.146, 0.004), (0.052, 0.146, 0.002), (0.062, 0.132, 0.014),
             (0.073, 0.075, 0.030), (0.066, 0.022, 0.016), (0, 0.012)], glazed("krem", "krem", [(0.045, 0.110, "renkli")]), segments=40)
    m.lathe([(0, 0.140), (0.050, 0.140, 0.001), (0.052, 0.149, 0.001), (0.063, 0.150, 0.002), (0.058, 0.158, 0.006), (0.018, 0.174, 0.010), (0.008, 0.178, 0.002), (0.014, 0.187, 0.006), (0.010, 0.196, 0.005), (0, 0.198)],
            "renkli", segments=36)
    m.hull_rings([(0.058, 0), (0.080, 0.070), (0.068, 0.135), (0.062, 0.152)])
    m.hull_rings([(0.060, 0.150), (0.016, 0.176), (0.012, 0.197)], sides=10)


@item(kutle=0.09, malzeme="yumusak", tasinir=True)
def havuc(m):
    # Ucu da yere değecek kadar eğik yatar.
    lay = move(0, 0, 0.0126) @ turn("X", 84.1)
    m.lathe([(0, -0.095)] + [(r * (1 + 0.05 * (k % 2)), z) for k, (r, z) in enumerate(((0.0035, -0.088), (0.0070, -0.070), (0.0095, -0.050), (0.0115, -0.030), (0.0135, -0.010), (0.0150, 0.012), (0.0165, 0.032), (0.0175, 0.050)))]
            + [(0.0150, 0.060, 0.004), (0, 0.062)], "turuncu", segments=20, matrix=lay)
    for k in range(6):
        a = 2 * math.pi * k / 6
        m.tube(curve([(0.003 * math.cos(a), 0.003 * math.sin(a), 0.058), (0.010 * math.cos(a), 0.008 * math.sin(a), 0.085), (0.020 * math.cos(a), 0.012 * math.sin(a), 0.120)], 3), [0.0020, 0.0032, 0.0042, 0.0050, 0.0056, 0.0050, 0.0030],
               "yaprak" if k % 2 else "yaprak_acik", sides=7, matrix=lay)
    m.hull_rings([(0.003, -0.094), (0.0135, -0.010), (0.0178, 0.050), (0.012, 0.062)], sides=12, matrix=lay @ turn("Z", 15))
    m.hull_rings([(0.010, 0.060), (0.018, 0.118)], sides=6, matrix=lay)


@item(kutle=0.10, malzeme="yumusak", tasinir=True)
def bez(m):
    """Katlı mutfak bezi."""
    m.box((0.170, 0.120, 0.0120), (0, 0, 0.0064), "kumas", radius=0.0055, steps=3)
    m.box((0.166, 0.118, 0.0110), (0.002, 0, 0.0172), "kumas", radius=0.0050, steps=3)
    for x in (-0.055, -0.040, 0.040, 0.055):
        m.box((0.0070, 0.1215, 0.0232), (x, 0, 0.0117), "renkli_mat", radius=0.0030, steps=2)
    m.hull_box((0.168, 0.118, 0.0230), (0, 0, 0.0116))
