"""Banyo eşyaları ve mobilyaları."""

import math

from registry import arc, glazed, item, move, ring, turn
from shapes import curve, vessel


@item(kutle=0.32, malzeme="plastik", tasinir=True)
def sampuan(m):
    m.loft([(0, 0, 0.001), (0.028, 0.019, 0), (0.033, 0.0225, 0.005), (0.035, 0.024, 0.060), (0.033, 0.0225, 0.115), (0.024, 0.017, 0.134),
            (0.012, 0.012, 0.141), (0, 0, 0.141)], "renkli", power=2.6, segments=32)
    m.loft([(0.0355, 0.0245, 0.034), (0.0362, 0.0252, 0.036), (0.0362, 0.0252, 0.092), (0.0350, 0.0240, 0.094)], "krem", power=2.6, segments=32)
    m.lathe([(0, 0.140), (0.0145, 0.140, 0.001), (0.0145, 0.162, 0.003), (0, 0.164)], "beyaz", segments=20)
    m.hull([(x * a, y * b, z) for a, b, z in ((0.026, 0.018, 0), (0.033, 0.022, 0.060), (0.030, 0.020, 0.118)) for x in (-1, 1) for y in (-1, 1)])
    m.hull_rings([(0.0145, 0.110), (0.0145, 0.163)], sides=10)


@item(kutle=0.07, malzeme="yumusak", tasinir=True, ses="ordek")
def ordek(m):
    m.ball(1.0, (0, 0.004, 0.029), "ordek", scale=(0.035, 0.046, 0.029), segments=28)
    m.ball(1.0, (0, 0, 0), "ordek", scale=(0.015, 0.022, 0.012), segments=16, matrix=move(0, 0.045, 0.043) @ turn("X", -38))
    m.ball(0.0245, (0, -0.021, 0.071), "ordek", segments=26)
    m.ball(1.0, (0, -0.046, 0.067), "turuncu", scale=(0.0125, 0.0130, 0.0050), segments=16)
    for x in (-1, 1):
        m.ball(1.0, (x * 0.033, 0.008, 0.034), "ordek", scale=(0.0075, 0.025, 0.015), segments=16)
        m.ball(0.0038, (x * 0.0105, -0.0425, 0.0775), "siyah", segments=12)
        m.ball(0.0012, (x * 0.0100, -0.0462, 0.0790), "beyaz", segments=8)
    m.hull([(0.026 * math.cos(a), 0.004 + 0.036 * math.sin(a), 0.0002) for a in (k * math.pi / 5 for k in range(10))]
           + [(0.036 * math.cos(a), 0.004 + 0.048 * math.sin(a), 0.032) for a in (k * math.pi / 6 for k in range(12))])
    m.hull([(0.020 * math.cos(a), -0.021 + 0.022 * math.sin(a), z) for a in (k * math.pi / 4 for k in range(8)) for z in (0.045, 0.093)])


@item(kutle=0.10, malzeme="yumusak", tasinir=True, surtunme=0.12)
def sabun(m):
    m.puff((0.082, 0.054, 0.028), (0, 0, 0.014), "renkli", square=(0.75, 0.55), segments=28)
    m.puff((0.046, 0.026, 0.006), (0, 0, 0.0270), "renkli", square=(0.8, 1.0), segments=20)
    m.hull([(x * a, y * b, z) for a, b, z in ((0.032, 0.018, 0.0005), (0.040, 0.026, 0.014), (0.032, 0.018, 0.0275)) for x in (-1, 1) for y in (-1, 1)])


@item(kutle=0.12, malzeme="kagit", tasinir=True)
def tuvalet_kagidi(m):
    m.lathe([(0.0200, 0.0005), (0.0520, 0.0005, 0.004), (0.0520, 0.0995, 0.004), (0.0200, 0.0995)], "beyaz", segments=32)
    m.lathe([(0.0200, 0.0995), (0.0185, 0.0995), (0.0185, 0.0005), (0.0200, 0.0005)], "karton", segments=24)
    m.tube([(0.0515, -0.012, 0.004), (0.0545, -0.013, 0.004), (0.0545, -0.013, 0.096), (0.0515, -0.012, 0.096)], 0.0008, "krem", sides=6)
    m.hull_rings([(0.0520, 0), (0.0520, 0.0995)], sides=18)


@item(kutle=0.30, malzeme="yumusak", tasinir=True)
def havlu(m):
    for k in range(3):
        m.box((0.250 - 0.006 * (k % 2), 0.170, 0.0245), (0.002 * (k % 2), 0, 0.0125 + 0.0243 * k), "renkli_mat", radius=0.012, steps=4)
    m.box((0.016, 0.1712, 0.0735), (0.070, 0, 0.0368), "krem", radius=0.010, steps=4)
    m.box((0.006, 0.1712, 0.0735), (0.090, 0, 0.0368), "krem", radius=0.003, steps=2)
    m.hull_box((0.246, 0.166, 0.0735), (0, 0, 0.0368))


def fircalar(m):
    for x, lean, name in ((-0.010, -14, "pembe"), (0.012, 16, "turkuaz")):
        tilt = turn("Y", lean, (x, 0, 0.012))
        m.tube([(x, 0, 0.012), (x, 0, 0.090), (x, 0, 0.168)], [0.0036, 0.0032, 0.0040], name, sides=10, matrix=tilt)
        m.box((0.009, 0.011, 0.026), (x, -0.0070, 0.154), "beyaz", radius=0.002, steps=1, matrix=tilt)


@item(pieces=8, seed=31, kutle=0.24, malzeme="seramik", kirilma=2.3, tasinir=True, whole=(fircalar,))
def dis_fircalik(m):
    m.lathe(vessel([(0.030, 0), (0.0345, 0.008), (0.0350, 0.050), (0.0365, 0.092)], 0.0032, cuts=(0.030, 0.036)),
            glazed("renkli", "krem", [(0.030, 0.036, "krem")]), segments=30)
    m.hull_rings([(0.030, 0), (0.035, 0.010), (0.0365, 0.092)])


def parfum_basligi(m):
    m.lathe([(0, 0.0680), (0.0105, 0.0680, 0.001), (0.0105, 0.0780, 0.001), (0, 0.0780)], "pirinc", segments=18)
    m.ball(0.0150, (0, 0, 0.0905), "pirinc", segments=20)


@item(pieces=7, seed=32, kutle=0.16, malzeme="cam", kirilma=2.2, tasinir=True, whole=(parfum_basligi,))
def parfum(m):
    m.puff((0.062, 0.040, 0.066), (0, 0, 0.0332), "cam_pembe", square=(0.30, 0.34), segments=28)
    m.hull_box((0.058, 0.037, 0.066), (0, 0, 0.0332))
    m.hull_rings([(0.012, 0.060), (0.012, 0.104)], sides=8)


@item(kutle=0.03, malzeme="yumusak", tasinir=True)
def sunger(m):
    m.box((0.098, 0.064, 0.022), (0, 0, 0.0115), "ordek", radius=0.005, steps=2)
    m.box((0.099, 0.065, 0.008), (0, 0, 0.0260), "kaktus", radius=0.003, steps=1)
    m.hull_box((0.098, 0.064, 0.030), (0, 0, 0.0152))


def mum_ici(m):
    m.lathe([(0, 0.006), (0.0300, 0.006, 0.002), (0.0300, 0.050, 0.001), (0, 0.047)], "renkli", segments=24)
    m.tube([(0, 0, 0.046), (0.0008, 0, 0.060)], 0.0010, "siyah", sides=6)


@item(pieces=8, seed=33, kutle=0.24, malzeme="cam", kirilma=2.3, tasinir=True, whole=(mum_ici,))
def mum(m):
    m.lathe([(0, 0.002), (0.030, 0, 0.002), (0.0338, 0.004, 0.003), (0.0338, 0.076, 0.001), (0.0312, 0.076, 0.001), (0.0308, 0.0055, 0.002), (0, 0.0052)],
            "cam_seffaf", segments=28)
    m.hull_rings([(0.0320, 0), (0.0338, 0.005), (0.0338, 0.076)])


def wicker(m, sizes, paint=("hasir", "hasir_koyu"), power=2.0, thick=0.0085):
    """Üst üste dizilen kalın örgü halkaları."""
    for i, (a, b, z) in enumerate(sizes):
        points = []
        for k in range(44):
            c, s = math.cos(2 * math.pi * k / 44), math.sin(2 * math.pi * k / 44)
            size = (abs(c) ** power + abs(s) ** power) ** (-1 / power) * (1 + 0.012 * math.sin(22 * 2 * math.pi * k / 44 + math.pi * (i % 2)))
            points.append((a * c * size, b * s * size, z))
        m.tube(points, thick, paint[i % len(paint)], sides=8, closed=True)


# Çamaşır sepeti: yakalanan kedi içine girer, o yüzden içi de görünür. Ölçüler game/world/hamper.gd ile aynı.
BASKET = 0.500


def basket_side(z):
    """Sepetin o yükseklikteki yarı eni ve yarı boyu; yukarı doğru genişler."""
    return 0.203 + 0.030 * z / BASKET, 0.173 + 0.030 * z / BASKET


def around(t, a, b, power=3.0, out=0.0):
    c, s = math.cos(t), math.sin(t)
    size = (abs(c) ** power + abs(s) ** power) ** (-1 / power)
    return (a + out) * c * size, (b + out) * s * size


def braid(m, a, b, z, thick=0.0085, turns=26, paint=("hasir", "hasir_koyu"), shift=(0, 0)):
    """Birbirine dolanan iki kalın lif: sepetin ve kapağın kenarı."""
    for k in range(2):
        points = []
        for i in range(turns * 5):
            t = 2 * math.pi * i / (turns * 5)
            twist = turns * t + math.pi * k
            points.append((*around(t, a, b, out=0.0065 * math.cos(twist)), z + 0.0065 * math.sin(twist)))
        m.tube(points, thick, paint[k], sides=6, closed=True, matrix=move(*shift, 0))


def sock(m, place, paint="renkli_mat", other="krem", wide=(0, 0, 1)):
    """Çizgili çorap: koncu çizgili, topuğu ve burnu öteki renkte. Yol koncun ağzından buruna gider."""
    path = curve(place, 9)
    last = len(path) - 1
    thick = []
    for i in range(last + 1):
        u = i / last
        size = 0.0275 - 0.0030 * u + 0.0060 * math.exp(-((u - 0.52) / 0.10) ** 2)
        thick.append(max(0.0015, size * math.sqrt(max(0.0, 1.0 - max(0.0, (u - 0.86) / 0.14) ** 2))))

    def stripes(c, n):
        u = min(range(last + 1), key=lambda i: math.dist(path[i], c)) / last
        if u > 0.84 or 0.45 < u < 0.60 or u < 0.10:
            return other
        return paint if int(u * 26) % 2 == 0 else other

    m.tube(path, thick, stripes, sides=18, flat=0.42, wide=wide)


@item(malzeme="ahsap", katman="sabit")
def camasir_sepeti(m):
    rings = 23
    for i in range(rings):
        z = 0.016 + 0.0205 * i
        a, b = basket_side(z)
        points = []
        for k in range(84):
            t = 2 * math.pi * k / 84
            # Her sıra çubukların bir önünden bir arkasından geçer.
            points.append((*around(t, a, b, out=0.0042 * math.sin(14 * t + math.pi * (i % 2))), z))
        m.tube(points, 0.0078, "hasir" if i % 6 < 4 else "hasir_koyu", sides=6, closed=True)
    for k in range(28):
        t = 2 * math.pi * (k + 0.5) / 28
        low, high = (*around(t, *basket_side(0.0)), 0.004), (*around(t, *basket_side(BASKET)), BASKET - 0.012)
        m.tube([low, high], 0.0048, "hasir_koyu", sides=6)
    braid(m, *basket_side(0.0), 0.010)
    braid(m, *basket_side(BASKET), BASKET - 0.014)
    m.loft([(0, 0, 0.005), (0.200, 0.170, 0.004), (0.200, 0.170, 0.016), (0, 0, 0.017)], "hasir_koyu", power=3.0)
    for x in (-1, 1):
        m.tube(curve([(x * 0.226, -0.062, 0.385), (x * 0.252, -0.050, 0.418), (x * 0.260, 0, 0.432), (x * 0.252, 0.050, 0.418), (x * 0.226, 0.062, 0.385)], 4), 0.0085, "deri", sides=10)
    # Dipteki kirliler: kedinin patileri bunların üstünde durur.
    for x, y, a, b, h, turned, name in ((-0.075, 0.050, 0.200, 0.160, 0.075, 20, "gok"), (0.080, 0.060, 0.190, 0.150, 0.070, -28, "pembe"), (0.060, -0.075, 0.210, 0.140, 0.080, 14, "krem"),
                                        (-0.085, -0.065, 0.170, 0.150, 0.070, -40, "hardal"), (0.000, 0.005, 0.150, 0.130, 0.095, 62, "beyaz")):
        m.puff((a, b, h), (0, 0, 0), name, square=(0.75, 0.70), segments=24, matrix=move(x, y, 0.042) @ turn("Z", turned) @ turn("X", 9))
    # Kapağın kenarından sarkan çorap
    sock(m, [(0.050, -0.150, 0.440), (0.051, -0.190, 0.498), (0.052, -0.222, 0.480), (0.053, -0.226, 0.410), (0.056, -0.222, 0.352), (0.082, -0.220, 0.318), (0.124, -0.219, 0.314)],
         "elma", "krem", wide=(1, 0, 0))
    m.hull_tub((0.470, 0.410), 0.0, BASKET, wall=0.036, floor=0.055)


@item(malzeme="ahsap", katman="sabit")
def sepet_kapagi(m):
    """Çamaşır sepetinin kapağı. Başlangıç noktası arkadaki menteşede, kapak -Y yönünde uzanır."""
    a, b = basket_side(BASKET)
    back = move(0, -b, 0)
    count = 9
    for i in range(count):
        size = 1.0 - (i + 0.6) / (count + 0.2)
        points = []
        for k in range(66):
            t = 2 * math.pi * k / 66
            rise = 0.012 + 0.036 * (1.0 - size ** 2)
            points.append((*around(t, a * size, b * size, out=0.0036 * math.sin(11 * t + math.pi * (i % 2))), rise))
        m.tube(points, 0.0088, "hasir" if i % 4 < 3 else "hasir_koyu", sides=6, closed=True, matrix=back)
    for k in range(22):
        t = 2 * math.pi * (k + 0.5) / 22
        m.tube([(*around(t, a * u, b * u), 0.012 + 0.036 * (1.0 - u ** 2)) for u in (1.0, 0.75, 0.5, 0.25, 0.04)], 0.0044, "hasir_koyu", sides=6, matrix=back)
    braid(m, a, b, 0.010, shift=(0, -b))
    m.tube(curve([(-0.045, 0, 0.044), (-0.032, 0, 0.074), (0, 0, 0.084), (0.032, 0, 0.074), (0.045, 0, 0.044)], 4), 0.0085, "deri", sides=10, matrix=back)
    m.hull([(x * u * a, -b + y * u * b, z) for u, z in ((1.02, 0.0), (1.02, 0.020), (0.45, 0.050)) for x, y in ((1, 0.8), (0.8, 1), (-0.8, 1), (-1, 0.8), (-1, -0.8), (-0.8, -1), (0.8, -1), (1, -0.8))])


@item(kutle=0.04, malzeme="yumusak", tasinir=True)
def corap(m):
    sock(m, [(-0.012, 0.105, 0.0122), (-0.010, 0.050, 0.0122), (-0.006, 0.000, 0.0125), (0.018, -0.030, 0.0125), (0.062, -0.034, 0.0118), (0.098, -0.032, 0.0105)])
    m.tube([(-0.012, 0.090, 0.0128), (-0.012, 0.094, 0.0128), (-0.012, 0.105, 0.0128), (-0.012, 0.109, 0.0128)], [0.0270, 0.0302, 0.0302, 0.0280], "krem", sides=18, flat=0.42, wide=(0, 0, 1))
    m.hull_box((0.052, 0.120, 0.022), (-0.008, 0.045, 0.0122))
    m.hull_box((0.110, 0.050, 0.022), (0.045, -0.030, 0.0122))


# --- Mobilya --------------------------------------------------------------------

@item(malzeme="seramik", katman="sabit")
def kuvet(m):
    p, r = 3.2, [(0, 0, 0.150), (0.560, 0.200, 0.145), (0.680, 0.285, 0.190), (0.760, 0.345, 0.380), (0.785, 0.362, 0.560), (0.812, 0.388, 0.572),
                 (0.822, 0.398, 0.588), (0.812, 0.388, 0.602), (0.775, 0.352, 0.600), (0.755, 0.334, 0.575), (0.728, 0.314, 0.390), (0.648, 0.256, 0.225),
                 (0.520, 0.170, 0.198), (0, 0, 0.195)]
    m.loft(r, lambda c, n: "nane" if c.z < 0.555 and n.x * c.x + n.y * c.y > 0 else "emaye", power=p, segments=64)
    for x in (-0.52, 0.52):
        for y in (-0.22, 0.22):
            m.tube(curve([(x, y, 0.200), (x * 1.10, y * 1.25, 0.130), (x * 1.08, y * 1.18, 0.055), (x * 1.16, y * 1.38, 0.020)], 3),
                   [0.040, 0.038, 0.034, 0.030, 0.026, 0.022, 0.020, 0.020, 0.024, 0.026], "pirinc", sides=14)
            m.ball(0.030, (x * 1.16, y * 1.38, 0.028), "pirinc", segments=16)
    m.lathe([(0, 0.197), (0.030, 0.197, 0.001), (0.032, 0.202, 0.001), (0, 0.202)], "krom", segments=20, matrix=move(-0.40))
    m.tube(curve([(0.800, 0, 0.590), (0.800, 0, 0.760), (0.740, 0, 0.812), (0.660, 0, 0.790), (0.650, 0, 0.745)], 5), 0.0145, "krom", sides=14)
    for y in (-0.085, 0.085):
        m.lathe([(0, 0), (0.020, 0, 0.002), (0.016, 0.050, 0.004), (0.032, 0.058, 0.004), (0.030, 0.074, 0.005), (0, 0.076)], "krom", segments=18,
                matrix=move(0.800, y, 0.598))
    m.hull_box((1.40, 0.56, 0.060), (0, 0, 0.170))
    for s in (-1, 1):
        m.hull([(x, s * y, z) for x in (-0.70, 0.70) for y, z in ((0.250, 0.190), (0.340, 0.190), (0.320, 0.420), (0.392, 0.420), (0.345, 0.600), (0.396, 0.600))])
        m.hull([(s * x, y, z) for y in (-0.31, 0.31) for x, z in ((0.620, 0.190), (0.740, 0.190), (0.725, 0.420), (0.800, 0.420), (0.765, 0.600), (0.820, 0.600))])


@item(malzeme="seramik", katman="sabit")
def lavabo(m):
    m.loft([(0.125, 0.105, 0), (0.125, 0.105, 0.030), (0.090, 0.078, 0.060), (0.072, 0.064, 0.300), (0.082, 0.072, 0.560), (0.120, 0.105, 0.680)], "emaye", power=2.4, segments=36)
    m.loft([(0, 0, 0.665), (0.120, 0.105, 0.670), (0.230, 0.175, 0.735), (0.285, 0.215, 0.810), (0.295, 0.225, 0.838), (0.288, 0.218, 0.850),
            (0.250, 0.180, 0.850), (0.235, 0.165, 0.838), (0.200, 0.140, 0.770), (0.110, 0.080, 0.735), (0, 0, 0.730)], "emaye", power=2.6, segments=56)
    m.box((0.420, 0.110, 0.040), (0, 0.205, 0.832), "emaye", radius=0.014, steps=3)
    m.lathe([(0, 0.732), (0.020, 0.732, 0.001), (0.022, 0.7365, 0.001), (0, 0.7365)], "krom", segments=18)
    m.tube(curve([(0, 0.205, 0.850), (0, 0.205, 0.935), (0, 0.150, 0.972), (0, 0.090, 0.950), (0, 0.082, 0.915)], 4), 0.0110, "krom", sides=14)
    for x in (-0.095, 0.095):
        m.lathe([(0, 0), (0.017, 0, 0.002), (0.013, 0.028, 0.004), (0.026, 0.034, 0.004), (0.024, 0.050, 0.005), (0, 0.052)], "krom", segments=16, matrix=move(x, 0.205, 0.850))
    m.hull_rings([(0.120, 0), (0.095, 0.66)], sides=10)
    m.hull_tub((0.570, 0.430), 0.700, 0.850, wall=0.060, floor=0.030)
    m.hull_box((0.420, 0.110, 0.150), (0, 0.205, 0.777))


@item(malzeme="seramik", katman="sabit")
def klozet(m):
    m.loft([(0.105, 0.200, 0, 0, 0.020), (0.108, 0.205, 0.020, 0, 0.020), (0.085, 0.165, 0.070, 0, 0.040), (0.095, 0.170, 0.200, 0, 0.030),
            (0.165, 0.225, 0.320, 0, -0.030), (0.185, 0.245, 0.375, 0, -0.045), (0.180, 0.240, 0.390, 0, -0.045), (0, 0, 0.390, 0, -0.045)], "emaye", power=2.3, segments=44)
    m.loft([(0.192, 0.250, 0.390, 0, -0.045), (0.198, 0.256, 0.400, 0, -0.045), (0.196, 0.254, 0.418, 0, -0.045), (0.180, 0.238, 0.428, 0, -0.045),
            (0, 0, 0.434, 0, -0.045)], "ahsap_orta", power=2.3, segments=44)
    m.box((0.380, 0.180, 0.370), (0, 0.265, 0.585), "emaye", radius=0.030, steps=5)
    m.box((0.400, 0.200, 0.035), (0, 0.262, 0.785), "emaye", radius=0.014, steps=4)
    m.lathe([(0, 0), (0.020, 0, 0.002), (0.018, 0.010, 0.003), (0, 0.011)], "krom", segments=18, matrix=move(0, 0.262, 0.802))
    m.hull_box((0.210, 0.400, 0.330), (0, 0.020, 0.165))
    m.hull([(x * a, -0.045 + y * b, z) for a, b in ((0.110, 0.250), (0.195, 0.140)) for x in (-1, 1) for y in (-1, 1) for z in (0.320, 0.430)])
    m.hull_box((0.400, 0.200, 0.440), (0, 0.262, 0.583))


@item(malzeme="metal", katman="sabit")
def camasir_makinesi(m):
    w, d, h = 0.60, 0.56, 0.85
    m.box((w, d, h), (0, 0, h / 2), "emaye", radius=0.018, steps=4)
    front = -d / 2
    m.box((w - 0.03, 0.010, 0.115), (0, front - 0.002, 0.775), "boya_mavi", radius=0.004)
    out = move(0, front, 0.400) @ turn("X", 90)
    m.lathe([(0.150, 0), (0.205, 0, 0.004), (0.200, 0.028, 0.010), (0.158, 0.030, 0.008), (0.150, 0.010, 0.004)], "krom", segments=44, matrix=out)
    m.lathe([(0, 0.018), (0.090, 0.014, 0.05), (0.156, 0.002)], "cam_koyu", segments=36, matrix=out)
    m.lathe([(0, 0), (0.032, 0, 0.003), (0.028, 0.026, 0.005), (0, 0.028)], "krom", segments=24, matrix=move(0.190, front - 0.006, 0.775) @ turn("X", 90))
    for k in range(3):
        m.lathe([(0, 0), (0.011, 0, 0.002), (0.010, 0.008, 0.002), (0, 0.009)], ("elma", "beyaz", "beyaz")[k], segments=14,
                matrix=move(-0.220 + 0.045 * k, front - 0.006, 0.775) @ turn("X", 90))
    m.hull_box((w, d, h), (0, 0, h / 2))


def open_shelves(m, w, d, h, levels, paint, t=0.022):
    """Arkası açık, ince ayaklı raf; levels raf yükseklikleri."""
    for x in (-1, 1):
        for y in (-1, 1):
            m.box((0.030, 0.030, h), (x * (w / 2 - 0.015), y * (d / 2 - 0.015), h / 2), paint, radius=0.006)
            m.hull_box((0.030, 0.030, h), (x * (w / 2 - 0.015), y * (d / 2 - 0.015), h / 2))
    for z in levels:
        m.box((w - 0.006, d - 0.006, t), (0, 0, z - t / 2), paint, radius=0.005)
        m.hull_box((w - 0.006, d - 0.006, t), (0, 0, z - t / 2))


@item(malzeme="ahsap", katman="sabit")
def banyo_rafi(m):
    open_shelves(m, 0.66, 0.30, 1.42, (0.16, 0.54, 0.92, 1.30), "boya_beyaz")


@item(malzeme="cam", katman="sabit")
def ayna(m):
    """Yuvarlak duvar aynası. Başlangıç noktası ortası; duvar +Y yönünde."""
    face = turn("X", 90)
    m.lathe([(0, -0.012), (0.285, -0.012, 0.004), (0.298, 0.004, 0.010), (0.285, 0.022, 0.008), (0.266, 0.018, 0.004), (0.262, 0.006, 0.002)], "pirinc", segments=56, matrix=face)
    m.lathe([(0, 0.0075), (0.264, 0.0075)], "ayna", segments=56, matrix=face)
    m.hull_rings([(0.295, -0.012), (0.295, 0.020)], sides=20, matrix=face)


@item(malzeme="yumusak", katman="sabit")
def paspas(m):
    m.box((0.78, 0.50, 0.012), (0, 0, 0.006), "renkli_mat", radius=0.006, steps=3)
    m.box((0.66, 0.38, 0.0035), (0, 0, 0.0125), "krem", radius=0.0015, steps=1)
    m.box((0.62, 0.34, 0.0035), (0, 0, 0.0135), "renkli_mat", radius=0.0015, steps=1)
    m.hull_box((0.78, 0.50, 0.012), (0, 0, 0.006))
