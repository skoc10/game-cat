"""Mutfak eşyaları ve mobilyaları."""

import math

from mathutils import Vector

from registry import arc, glazed, item, move, ring, turn
from shapes import curve, vessel


# --- Kap kacak ------------------------------------------------------------------

@item(kutle=0.55, malzeme="metal", tasinir=True)
def tava(m):
    m.lathe([(0, 0.004), (0.078, 0.004), (0.082, 0, 0.004), (0.090, 0.002, 0.004), (0.116, 0.040, 0.002), (0.112, 0.040, 0.002),
             (0.088, 0.008, 0.006), (0, 0.008)], "demir", segments=36)
    m.tube([(0.110, 0, 0.033), (0.150, 0, 0.046), (0.230, 0, 0.054), (0.292, 0, 0.056)], [0.008, 0.009, 0.011, 0.010], "ahsap_koyu",
           flat=0.7, wide=(0, 1, 0))
    m.hull_rings([(0.088, 0), (0.116, 0.040)])
    m.hull_box((0.19, 0.022, 0.018), (0.20, 0, 0.050))


@item(kutle=0.85, malzeme="metal")
def tencere(m):
    m.lathe(vessel([(0.088, 0), (0.098, 0.012), (0.100, 0.060), (0.100, 0.112)], 0.0035), glazed("renkli", "emaye"), segments=36)
    for x in (-1, 1):
        m.tube([(x * 0.098, -0.028, 0.086), (x * 0.124, -0.024, 0.092), (x * 0.130, 0, 0.094), (x * 0.124, 0.024, 0.092),
                (x * 0.098, 0.028, 0.086)], 0.0062, "siyah")
    m.hull_rings([(0.088, 0), (0.100, 0.014), (0.100, 0.112)])
    m.hull_box((0.262, 0.056, 0.014), (0, 0, 0.091))


@item(kutle=0.25, malzeme="metal", tasinir=True)
def kapak(m):
    m.lathe([(0, 0.003), (0.094, 0.003, 0.001), (0.098, 0, 0.001), (0.103, 0.004, 0.002), (0.088, 0.017, 0.020), (0.030, 0.030, 0.020),
             (0.012, 0.031, 0.003), (0.010, 0.040, 0.003), (0.019, 0.047, 0.004), (0.015, 0.057, 0.004), (0, 0.059)],
            lambda c, n: "siyah" if c.z > 0.0315 else "renkli", segments=36)
    m.hull_rings([(0.098, 0), (0.103, 0.004), (0.030, 0.031)])
    m.hull_rings([(0.012, 0.030), (0.018, 0.057)], sides=10)


@item(kutle=0.75, malzeme="metal")
def caydanlik(m):
    m.lathe([(0, 0.003), (0.070, 0.003, 0.002), (0.075, 0, 0.002), (0.082, 0.006, 0.006), (0.094, 0.050, 0.040), (0.070, 0.108, 0.030),
             (0.040, 0.122, 0.005), (0.037, 0.126, 0.002), (0.032, 0.136, 0.010), (0.010, 0.143, 0.004), (0.008, 0.149, 0.002),
             (0.015, 0.155, 0.004), (0.010, 0.166, 0.004), (0, 0.167)], lambda c, n: "siyah" if c.z > 0.1445 else "renkli", segments=36)
    m.tube(curve([(0.076, 0, 0.040), (0.108, 0, 0.060), (0.126, 0, 0.096), (0.146, 0, 0.118)], 4),
           [0.021 - 0.0125 * k / 12 for k in range(13)], "renkli", sides=14)
    m.tube(arc(0.068, 12, 168, 14, (0, 0, 0.118)), 0.0068, "ahsap_koyu", sides=12)
    m.hull_rings([(0.075, 0), (0.094, 0.050), (0.070, 0.108), (0.034, 0.136)])
    m.hull_box((0.050, 0.022, 0.060), (0.115, 0, 0.088))
    m.hull_box((0.136, 0.012, 0.050), (0, 0, 0.166))


def kavanoz_ici(m):
    m.lathe([(0, 0.007), (0.036, 0.007, 0.004), (0.0385, 0.012, 0.004), (0.0385, 0.082, 0.004), (0, 0.084)], "renkli", segments=24)


def kavanoz_kapagi(m):
    m.lathe([(0, 0.108), (0.037, 0.108, 0.001), (0.0385, 0.110, 0.001), (0.0385, 0.124, 0.002), (0.034, 0.127, 0.002), (0, 0.127)], "pirinc", segments=28)


@item(pieces=11, seed=12, kutle=0.42, malzeme="cam", kirilma=2.5, tasinir=True, whole=(kavanoz_ici, kavanoz_kapagi))
def kavanoz(m):
    m.lathe([(0, 0.002), (0.034, 0.002, 0.001), (0.039, 0, 0.002), (0.043, 0.006, 0.005), (0.043, 0.092, 0.012), (0.034, 0.107, 0.004),
             (0, 0.108)], "cam_seffaf", segments=28)
    m.hull_rings([(0.039, 0), (0.043, 0.007), (0.043, 0.094), (0.038, 0.127)])


def baharat_ici(m):
    m.lathe([(0, 0.004), (0.017, 0.004, 0.002), (0.0188, 0.007, 0.002), (0.0188, 0.048, 0.002), (0, 0.049)], "renkli", segments=20)
    m.lathe([(0, 0.066), (0.019, 0.066, 0.001), (0.0205, 0.068, 0.001), (0.0205, 0.082, 0.002), (0, 0.084)], "ahsap_koyu", segments=20)


@item(pieces=7, seed=13, kutle=0.10, malzeme="cam", kirilma=2.3, tasinir=True, whole=(baharat_ici,))
def baharatlik(m):
    m.lathe([(0, 0.001), (0.018, 0, 0.001), (0.0215, 0.003, 0.003), (0.0215, 0.056, 0.006), (0.016, 0.064, 0.002), (0, 0.066)], "cam_seffaf", segments=22)
    m.hull_rings([(0.019, 0), (0.0215, 0.004), (0.0215, 0.058), (0.0205, 0.084)], sides=12)


@item(pieces=12, seed=14, kutle=0.6, malzeme="seramik", kirilma=2.2, tasinir=True)
def surahi(m):
    side = [(0.044, 0), (0.058, 0.015), (0.071, 0.060), (0.063, 0.115), (0.046, 0.150), (0.046, 0.176), (0.055, 0.196)]
    m.lathe(vessel(side, 0.0040, cuts=(0.052, 0.058)), glazed("renkli", "krem", [(0, 0.052, "krem"), (0.052, 0.058, "mavi")]), segments=36)
    m.tube(curve([(-0.044, 0, 0.172), (-0.082, 0, 0.168), (-0.098, 0, 0.128), (-0.086, 0, 0.084), (-0.064, 0, 0.066)], 4), 0.0068, "renkli",
           sides=12, flat=0.75, wide=(0, 1, 0))
    m.hull_rings([(0.044, 0), (0.071, 0.060), (0.063, 0.115), (0.046, 0.150)])
    m.hull_rings([(0.046, 0.148), (0.055, 0.196)])
    m.hull_box((0.040, 0.014, 0.104), (-0.080, 0, 0.118))


def fincan_tabagi(m):
    m.lathe([(0, 0.002), (0.030, 0.002, 0.001), (0.034, 0, 0.001), (0.040, 0.002, 0.002), (0.068, 0.012, 0.001), (0.068, 0.0145, 0.001),
             (0.040, 0.0058, 0.004), (0, 0.0052)], "krem", segments=32)


@item(pieces=7, seed=15, kutle=0.22, malzeme="seramik", kirilma=2.2, tasinir=True, whole=(fincan_tabagi,))
def fincan(m):
    m.lathe([(0, 0.008), (0.018, 0.008, 0.001), (0.020, 0.006, 0.001), (0.024, 0.008, 0.002), (0.037, 0.030, 0.016), (0.041, 0.061, 0.001),
             (0.038, 0.061, 0.001), (0.033, 0.032, 0.016), (0, 0.012)], glazed("renkli", "krem"), segments=32)
    m.tube([(0.038 + 0.016 * math.cos(a), 0, 0.038 + 0.014 * math.sin(a)) for a in (math.radians(d) for d in range(-95, 96, 19))],
           0.0032, "renkli", sides=10)
    m.hull_rings([(0.034, 0), (0.068, 0.0135)], sides=20)
    m.hull_rings([(0.024, 0.010), (0.040, 0.034), (0.041, 0.061)])


@item(pieces=6, seed=16, kutle=0.12, malzeme="seramik", kirilma=2.3, tasinir=True)
def tuzluk(m):
    m.lathe([(0, 0.001), (0.018, 0, 0.002), (0.022, 0.004, 0.004), (0.016, 0.040, 0.014), (0.0145, 0.052, 0.003), (0.0165, 0.055, 0.002),
             (0.014, 0.070, 0.008), (0, 0.075)], lambda c, n: "krom" if c.z > 0.0535 else "renkli", segments=24)
    m.hull_rings([(0.021, 0), (0.021, 0.006), (0.016, 0.055), (0.012, 0.074)], sides=12)


@item(kutle=0.045, malzeme="ahsap", tasinir=True)
def tahta_kasik(m):
    m.tube([(0, -0.145, 0.0060), (0, -0.05, 0.0062), (0, 0.06, 0.0070), (0, 0.105, 0.0078)], [0.0058, 0.0050, 0.0055, 0.0075], "ahsap_acik")
    m.puff((0.050, 0.076, 0.015), (0, 0.132, 0.0080), "ahsap_acik", square=(1.0, 1.0), segments=20)
    m.ball(1.0, (0, 0.132, 0.0132), "ahsap_orta", scale=(0.018, 0.030, 0.0030), segments=16)
    m.hull_box((0.012, 0.250, 0.012), (0, -0.020, 0.006))
    m.hull_box((0.046, 0.072, 0.015), (0, 0.132, 0.0078))


@item(kutle=0.45, malzeme="ahsap", tasinir=True)
def oklava(m):
    lay = move(0, 0, 0.024) @ turn("Y", 90)
    half = [(0.0240, 0.128, 0.004), (0.0235, 0.136, 0.004), (0.0090, 0.138, 0.002), (0.0075, 0.150, 0.004), (0.0130, 0.182, 0.014), (0.0085, 0.205, 0.004), (0, 0.207)]
    m.lathe([(r, -z, *c) for r, z, *c in half[::-1]] + half, "ahsap_acik", segments=24, matrix=lay)
    m.hull_rings([(0.0238, -0.136), (0.0238, 0.136)], sides=14, matrix=lay)
    m.hull_rings([(0.011, -0.205), (0.011, 0.205)], sides=8, matrix=lay)


@item(kutle=0.55, malzeme="ahsap", tasinir=True)
def kesme_tahtasi(m):
    m.box((0.30, 0.21, 0.018), (0, 0, 0.009), "ahsap_acik", radius=0.006)
    m.box((0.085, 0.055, 0.018), (0.180, 0, 0.009), "ahsap_acik", radius=0.006)
    for y in (-0.055, 0.020, 0.070):
        m.box((0.296, 0.0035, 0.0004), (0, y, 0.0181), "ahsap_orta", radius=0)
    m.hull_box((0.30, 0.21, 0.018), (0, 0, 0.009))
    m.hull_box((0.085, 0.055, 0.018), (0.180, 0, 0.009))


@item(kutle=1.3, malzeme="metal")
def tost_makinesi(m):
    m.puff((0.27, 0.155, 0.165), (0, 0, 0.098), "renkli", square=(0.30, 0.28), segments=36)
    m.box((0.245, 0.135, 0.020), (0, 0, 0.012), "siyah", radius=0.006)
    for y in (-0.030, 0.030):
        m.box((0.180, 0.024, 0.006), (0, y, 0.179), "siyah", radius=0.002, steps=1)
        m.puff((0.120, 0.016, 0.055), (0, y, 0.190), "ekmek", square=0.4, segments=16)
    m.box((0.010, 0.030, 0.014), (0.137, 0, 0.125), "krom", radius=0.004)
    m.ball(0.012, (0.133, 0, 0.055), "krom", segments=14)
    m.hull_box((0.265, 0.150, 0.180), (0, 0, 0.090))


@item(kutle=0.7, malzeme="metal", katman="mobilya")
def kova(m):
    m.lathe(vessel([(0.085, 0), (0.092, 0.010), (0.108, 0.110), (0.122, 0.205)], 0.0025, cuts=(0.150, 0.165)),
            glazed("renkli", "metal", [(0.150, 0.165, "krom")]), segments=36)
    m.tube(ring(0.1225, 0.205), 0.0035, "krom", sides=8, closed=True)
    m.tube(arc(0.120, 24, 156, 16, (0, 0, 0.170), "xz"), 0.0028, "krom", sides=8, matrix=turn("X", -62, (0, 0, 0.170)))
    for x in (-1, 1):
        m.ball(0.009, (x * 0.119, 0, 0.178), "krom", segments=12)
    m.hull_tub((0.205, 0.205), 0.0, 0.205, wall=0.018, floor=0.012)


@item(kutle=1.7, malzeme="metal", katman="mobilya")
def cop_kovasi(m):
    m.lathe([(0, 0.004), (0.118, 0.004, 0.002), (0.124, 0, 0.003), (0.130, 0.010, 0.006), (0.138, 0.345, 0.004), (0.146, 0.350, 0.003),
             (0.146, 0.372, 0.006), (0.110, 0.412, 0.030), (0, 0.424)], lambda c, n: "krom" if 0.348 < c.z < 0.374 or c.z < 0.012 else "renkli", segments=40)
    m.box((0.060, 0.050, 0.012), (0, -0.140, 0.016), "siyah", radius=0.005)
    m.hull_rings([(0.128, 0), (0.146, 0.352), (0.146, 0.374), (0.100, 0.416)])


@item(kutle=0.9, malzeme="ahsap", katman="mobilya")
def meyve_kasasi(m):
    w, d, h = 0.42, 0.30, 0.19
    for x in (-1, 1):
        for y in (-1, 1):
            m.box((0.022, 0.022, h), (x * (w / 2 - 0.016), y * (d / 2 - 0.016), h / 2), "ahsap_orta", radius=0.003, steps=1)
        for z in (0.040, 0.100, 0.160):
            m.box((0.009, d, 0.045), (x * w / 2, 0, z), "ahsap_acik", radius=0.002, steps=1)
    for y in (-1, 1):
        for z in (0.040, 0.100, 0.160):
            m.box((w, 0.009, 0.045), (0, y * d / 2, z), "ahsap_acik", radius=0.002, steps=1)
    for k in range(5):
        m.box((w - 0.01, 0.050, 0.008), (0, (k - 2) * 0.058, 0.016), "ahsap_acik", radius=0.002, steps=1)
    m.hull_tub((w + 0.009, d + 0.009), 0.0, 0.1825, wall=0.014, floor=0.020)


# --- Yiyecek --------------------------------------------------------------------

@item(kutle=2.2, malzeme="yumusak", katman="mobilya")
def un_cuvali(m):
    m.loft([(0, 0, 0.003), (0.095, 0.070, 0.002), (0.125, 0.095, 0.022), (0.137, 0.106, 0.100), (0.131, 0.100, 0.200), (0.098, 0.074, 0.270),
            (0.044, 0.034, 0.302), (0.058, 0.044, 0.326), (0.074, 0.056, 0.350), (0.055, 0.040, 0.338), (0, 0, 0.318)], "cuval", power=2.5, segments=44)
    m.tube([(0.047 * math.cos(a), 0.037 * math.sin(a), 0.303) for a in (2 * math.pi * k / 24 for k in range(24))], 0.0050, "deri", sides=8, closed=True)
    m.puff((0.120, 0.008, 0.090), (0, -0.103, 0.130), "mavi", square=(1.0, 1.0), segments=24)
    m.puff((0.050, 0.008, 0.050), (0, -0.1065, 0.130), "cuval", square=(1.0, 1.0), segments=20)
    m.hull_rings([(0.095, 0), (0.118, 0.030), (0.122, 0.200), (0.050, 0.300), (0.058, 0.345)])


@item(kutle=0.35, malzeme="yumusak", tasinir=True)
def ekmek(m):
    m.puff((0.26, 0.118, 0.100), (0, 0, 0.049), "ekmek", square=(0.78, 0.62), segments=32)
    for k in range(4):
        m.ball(1.0, (0, 0, 0), "hamur", scale=(0.0085, 0.036, 0.0050), segments=14,
               matrix=move(-0.075 + 0.050 * k, 0, 0.0955 - 0.004 * abs(k - 1.5)) @ turn("Z", -32))
    m.hull([(x * w, y * d, z) for x in (-1, 1) for y in (-1, 1) for w, d, z in ((0.085, 0.040, 0), (0.122, 0.052, 0.030), (0.110, 0.045, 0.080), (0.080, 0.025, 0.098))])


@item(kutle=0.07, malzeme="yumusak", tasinir=True)
def kruvasan(m):
    count, path, radii = 48, [], []
    for k in range(count + 1):
        t = k / count
        a = math.radians(-20 + 220 * t)
        path.append((0.044 * math.cos(a), 0.044 * math.sin(a) - 0.012, 0.021))
        radii.append((0.0045 + 0.0185 * math.sin(math.pi * t) ** 0.8) * (0.90 + 0.13 * abs(math.sin(math.pi * 7 * t))))
    m.tube(path, radii, "kruvasan", sides=16)
    m.hull([(0.056 * math.cos(math.radians(a)), 0.056 * math.sin(math.radians(a)) - 0.012, z) for a in range(-20, 201, 20) for z in (0.004, 0.034)])


def pasta_keki(m):
    layers = [(0, 0.0825), (0.100, 0.0825, 0.003), (0.104, 0.086, 0.003), (0.104, 0.103), (0.106, 0.105), (0.106, 0.111), (0.104, 0.113),
              (0.104, 0.130), (0.106, 0.132), (0.106, 0.146, 0.006), (0.098, 0.152, 0.004), (0, 0.153)]
    m.lathe(layers, lambda c, n: "krema" if 0.103 < c.z < 0.113 or c.z > 0.130 else "cikolata", segments=36)
    for k in range(9):
        a = 2 * math.pi * k / 9
        m.lathe([(0, 0.150), (0.013, 0.151, 0.003), (0.012, 0.160, 0.004), (0.004, 0.169, 0.002), (0, 0.171)], "krema", segments=12,
                matrix=move(0.082 * math.cos(a), 0.082 * math.sin(a)))
        m.ball(0.0075, (0.082 * math.cos(a), 0.082 * math.sin(a), 0.172), "elma", segments=12)


@item(pieces=9, seed=21, kutle=0.95, malzeme="seramik", kirilma=2.0, yenir=True, whole=(pasta_keki,))
def pasta(m):
    m.lathe([(0, 0.006), (0.050, 0.006, 0.002), (0.056, 0, 0.002), (0.060, 0.004, 0.002), (0.020, 0.018, 0.012), (0.012, 0.034, 0.010),
             (0.014, 0.060, 0.010), (0.040, 0.072, 0.010), (0.128, 0.074, 0.003), (0.134, 0.084, 0.002), (0.130, 0.084, 0.001), (0.122, 0.080, 0.002),
             (0, 0.080)], "krem", segments=40)
    m.hull_rings([(0.058, 0), (0.058, 0.006), (0.014, 0.036)])
    m.hull_rings([(0.014, 0.036), (0.128, 0.074), (0.134, 0.084), (0.106, 0.148)])


@item(pieces=5, seed=22, kutle=0.06, malzeme="seramik", kirilma=1.3, tasinir=True)
def yumurta(m):
    m.lathe(curve([(0, 0), (0.012, 0.0022), (0.0205, 0.012), (0.0225, 0.024), (0.0190, 0.040), (0.0110, 0.052), (0, 0.057)], 4), "yumurta", segments=24)
    m.hull_rings([(0.008, 0.0008), (0.0205, 0.013), (0.0225, 0.024), (0.018, 0.042), (0.007, 0.055)], sides=12)


@item(kutle=0.28, malzeme="yumusak", tasinir=True)
def peynir(m):
    m.prism([(-0.060, 0), (0.055, -0.042), (0.062, 0), (0.055, 0.042)], 0, 0.058, "peynir", radius=0.004)
    slope = math.degrees(math.atan2(0.042, 0.115))
    for along, z, r, side in ((0.082, 0.036, 0.0100, -1), (0.045, 0.018, 0.0065, -1), (0.104, 0.014, 0.0060, -1), (0.070, 0.036, 0.0090, 1), (0.100, 0.018, 0.0060, 1)):
        wall = move(-0.060) @ turn("Z", side * slope) @ move(along, side * 0.0002, z) @ turn("X", 90)
        m.lathe([(0, -0.0006), (r, -0.0006), (r, 0.0006), (0, 0.0006)], "peynir_koyu", segments=18, matrix=wall)
    for x, y, r in ((0.030, 0.006, 0.0110), (-0.006, -0.002, 0.0065), (0.046, -0.020, 0.0060)):
        m.lathe([(0, 0.0575), (r, 0.0575), (r, 0.0585), (0, 0.0585)], "peynir_koyu", segments=18, matrix=move(x, y))
    m.hull([(x, y, z) for x, y in ((-0.060, 0), (0.055, -0.042), (0.062, 0), (0.055, 0.042)) for z in (0, 0.058)])


@item(kutle=0.12, malzeme="yumusak", tasinir=True)
def muz(m):
    path = arc(0.090, 212, 328, 20, (0, 0, 0.108))
    radii = [0.0045, 0.0060, 0.0095, 0.0130, 0.0150, 0.0162] + [0.0170] * 8 + [0.0165, 0.0150, 0.0125, 0.0090, 0.0060, 0.0050, 0.0050]
    m.tube(path, radii, lambda c, n: "sap" if abs(c.x) > 0.0735 else "muz", sides=14, matrix=turn("X", 90, (0, 0, 0.018)))
    lying = turn("X", 90, (0, 0, 0.018))
    m.hull([lying @ Vector(p) + Vector((0, y, z)) for p in path[2:-2:3] for y in (-0.012, 0.012) for z in (-0.0165, 0.012)])


@item(kutle=0.17, malzeme="yumusak", kure=0.036, sekme=0.25, tasinir=True)
def portakal(m):
    m.ball(0.036, (0, 0, 0.036), "turuncu", scale=(1.01, 1.01, 0.97), segments=30)
    m.lathe([(0, 0.0690), (0.0048, 0.0700, 0.001), (0.0035, 0.0725, 0.001), (0, 0.0725)], "yaprak", segments=10)


@item(kutle=0.11, malzeme="yumusak", tasinir=True)
def limon(m):
    lay = move(0, 0, 0.0255) @ turn("Y", 90)
    m.lathe(curve([(0, -0.044), (0.006, -0.040), (0.016, -0.029), (0.0255, -0.008), (0.0255, 0.008), (0.016, 0.029), (0.006, 0.040), (0, 0.044)], 4),
            "ordek", segments=24, matrix=lay)
    m.hull_rings([(0.005, -0.042), (0.0255, -0.008), (0.0255, 0.008), (0.005, 0.042)], sides=12, matrix=lay @ turn("Z", 15))


@item(kutle=0.13, malzeme="yumusak", kure=0.031, sekme=0.15, tasinir=True)
def domates(m):
    m.lathe(curve([(0, 0.004), (0.012, 0.0008), (0.027, 0.010), (0.0335, 0.028), (0.028, 0.046), (0.013, 0.054), (0, 0.050)], 4), "domates", segments=30)
    for k in range(5):
        a = 2 * math.pi * k / 5
        m.ball(1.0, (0, 0, 0), "yaprak", scale=(0.0095, 0.0034, 0.0016), segments=10, matrix=move(0, 0, 0.0525) @ turn("Z", 72 * k) @ move(0.0085) @ turn("Y", 14))
    m.tube([(0, 0, 0.052), (0.001, 0, 0.060)], 0.0018, "yaprak", sides=6)


@item(kutle=0.45, malzeme="kagit", tasinir=True)
def sut_kutusu(m):
    m.box((0.070, 0.070, 0.135), (0, 0, 0.0675), "beyaz", radius=0.002, steps=1)
    m.box((0.0712, 0.0712, 0.045), (0, 0, 0.030), "renkli", radius=0.002, steps=1)
    m.puff((0.040, 0.004, 0.040), (0, -0.0345, 0.095), "renkli", square=(1.0, 1.0), segments=20)
    m.prism([(-0.035, 0), (0.035, 0), (0.002, 0.034), (-0.002, 0.034)], -0.035, 0.035, "beyaz", radius=0.001, steps=1,
            matrix=move(0, 0, 0.1345) @ turn("X", 90))
    m.box((0.003, 0.070, 0.018), (0, 0, 0.1755), "renkli", radius=0.001, steps=1)
    m.hull_box((0.070, 0.070, 0.135), (0, 0, 0.0675))
    m.hull([(x, y, 0.135) for x in (-0.035, 0.035) for y in (-0.035, 0.035)] + [(0, y, 0.184) for y in (-0.035, 0.035)])


# --- Mobilya --------------------------------------------------------------------

def counter(m, w, doors):
    """Tezgâh gövdesi; üst yüzey 88 cm."""
    d, h = 0.60, 0.88
    m.box((w - 0.002, d - 0.05, h - 0.14), (0, 0.015, 0.10 + (h - 0.14) / 2), "boya_mavi", radius=0.003, steps=1)
    m.box((w - 0.002, d - 0.14, 0.10), (0, 0.04, 0.05), "ahsap_koyu", radius=0, steps=1)
    front, wide = -d / 2 + 0.032, w / doors
    for i in range(doors):
        x = (i - (doors - 1) / 2) * wide
        m.box((wide - 0.022, 0.020, 0.135), (x, front, 0.755), "boya_mavi", radius=0.006)
        m.box((wide - 0.022, 0.020, 0.545), (x, front, 0.395), "boya_mavi", radius=0.006)
        m.box((wide - 0.115, 0.010, 0.450), (x, front - 0.008, 0.395), "boya_mavi", radius=0.005)
        m.ball(0.013, (x, front - 0.020, 0.755), "pirinc", segments=16)
        m.ball(0.013, (x + (wide / 2 - 0.036) * (1 if i % 2 == 0 else -1), front - 0.020, 0.600), "pirinc", segments=16)
    m.hull_box((w, d - 0.03, 0.78), (0, 0.010, 0.44))


@item(malzeme="ahsap", katman="sabit")
def tezgah(m):
    counter(m, 0.60, 1)
    m.box((0.602, 0.63, 0.040), (0, 0, 0.860), "ahsap_orta", radius=0.008)
    m.hull_box((0.602, 0.63, 0.050), (0, 0, 0.855))


@item(malzeme="ahsap", katman="sabit")
def tezgah_evye(m):
    counter(m, 0.90, 2)
    for size, center in (((0.902, 0.100, 0.040), (0, -0.265, 0.860)), ((0.902, 0.130, 0.040), (0, 0.250, 0.860)),
                         ((0.170, 0.420, 0.040), (-0.366, -0.010, 0.860)), ((0.170, 0.420, 0.040), (0.366, -0.010, 0.860))):
        m.box(size, center, "ahsap_orta", radius=0.006)
        m.hull_box(size, center)
    m.loft([(0.292, 0.212, 0.883), (0.300, 0.220, 0.883), (0.300, 0.220, 0.878), (0.288, 0.208, 0.876), (0.276, 0.196, 0.790), (0.240, 0.160, 0.755),
            (0, 0, 0.750)], "emaye", power=7.0, segments=48)
    m.lathe([(0, 0.752), (0.028, 0.752, 0.001), (0.030, 0.7565, 0.001), (0, 0.7565)], "krom", segments=20)
    m.tube(curve([(0, 0.225, 0.880), (0, 0.225, 1.060), (0, 0.170, 1.130), (0, 0.095, 1.115), (0, 0.075, 1.060)], 5), 0.0115, "krom", sides=14)
    for x in (-1, 1):
        m.lathe([(0, 0), (0.017, 0, 0.002), (0.015, 0.030, 0.004), (0.026, 0.036, 0.004), (0.024, 0.052, 0.005), (0, 0.054)], "krom", segments=16,
                matrix=move(x * 0.085, 0.235, 0.880))
    m.hull_box((0.04, 0.04, 0.24), (0, 0.225, 1.0))


@item(malzeme="metal", katman="sabit")
def ocak(m):
    w, d, h = 0.60, 0.60, 0.88
    m.box((w - 0.004, d - 0.03, h - 0.07), (0, 0.01, 0.07 + (h - 0.07) / 2), "emaye", radius=0.012, steps=3)
    m.box((w - 0.06, d - 0.12, 0.07), (0, 0.03, 0.035), "siyah", radius=0, steps=1)
    m.box((w, d + 0.01, 0.022), (0, 0, h), "demir", radius=0.006)
    for x in (-0.145, 0.145):
        for y in (-0.130, 0.140):
            m.lathe([(0, 0), (0.048, 0, 0.003), (0.045, 0.012, 0.003), (0, 0.013)], "siyah", segments=24, matrix=move(x, y, h + 0.010))
            m.tube(ring(0.085, h + 0.026, 28, (x, y)), 0.0050, "demir", sides=8, closed=True)
            for a in range(4):
                c, s = math.cos(a * math.pi / 2), math.sin(a * math.pi / 2)
                m.tube([(x + c * 0.030, y + s * 0.030, h + 0.026), (x + c * 0.100, y + s * 0.100, h + 0.026)], 0.0048, "demir", sides=8)
    front = -d / 2 + 0.018
    m.box((w - 0.05, 0.024, 0.470), (0, front, 0.385), "emaye", radius=0.010)
    m.box((w - 0.18, 0.010, 0.250), (0, front - 0.012, 0.370), "cam_koyu", radius=0.012)
    m.tube([(-0.210, front - 0.010, 0.560), (-0.205, front - 0.045, 0.565), (0.205, front - 0.045, 0.565), (0.210, front - 0.010, 0.560)], 0.0085, "krom", sides=12)
    for k in range(5):
        m.lathe([(0, 0), (0.023, 0, 0.002), (0.019, 0.022, 0.004), (0, 0.024)], "siyah" if k != 2 else "elma", segments=20,
                matrix=move((k - 2) * 0.100, front - 0.004, 0.735) @ turn("X", 90))
    m.box((w, 0.022, 0.110), (0, d / 2 - 0.006, h + 0.060), "emaye", radius=0.006)
    m.hull_box((w, d, h + 0.011), (0, 0, (h + 0.011) / 2))
    m.hull_box((w, 0.022, 0.120), (0, d / 2 - 0.006, h + 0.060))
    for x in (-0.145, 0.145):
        for y in (-0.130, 0.140):
            m.hull_rings([(0.100, h + 0.010), (0.100, h + 0.031)], sides=12, center=(x, y))


@item(malzeme="metal", katman="sabit")
def buzdolabi(m):
    w, d, h = 0.68, 0.62, 1.62
    m.box((w, d - 0.06, h - 0.06), (0, 0.03, 0.06 + (h - 0.06) / 2), "nane", radius=0.070, steps=7)
    front = -d / 2 + 0.035
    m.box((w - 0.02, 0.075, 0.985), (0, front, 0.585), "nane", radius=0.034, steps=6)
    m.box((w - 0.02, 0.075, 0.455), (0, front, 1.325), "nane", radius=0.034, steps=6)
    for z, tall in ((0.900, 0.230), (1.215, 0.160)):
        m.tube([(-0.255, front - 0.030, z - tall / 2), (-0.255, front - 0.068, z - tall / 2 + 0.03), (-0.255, front - 0.068, z + tall / 2 - 0.03),
                (-0.255, front - 0.030, z + tall / 2)], 0.0105, "krom", sides=12)
    m.puff((0.150, 0.012, 0.034), (0.150, front - 0.036, 1.420), "krom", square=(0.6, 0.5), segments=20)
    for x in (-1, 1):
        for y in (-0.18, 0.22):
            m.lathe([(0, 0), (0.026, 0, 0.004), (0.022, 0.07), (0, 0.07)], "siyah", segments=14, matrix=move(x * 0.27, y))
    m.hull_box((w, d, h - 0.06), (0, 0, 0.06 + (h - 0.06) / 2))


@item(malzeme="metal", katman="sabit")
def tava_askisi(m):
    """Duvara asılı çubuk. Başlangıç noktası çubuğun ortası; duvar +Y yönünde, 9 cm geride."""
    m.tube([(-0.62, 0, 0), (0.62, 0, 0)], 0.0085, "pirinc", sides=14)
    for x in (-0.55, 0.55):
        m.tube([(x, 0, 0), (x, 0.045, 0.012), (x, 0.086, 0.012)], 0.0075, "pirinc", sides=10)
        m.lathe([(0, 0), (0.026, 0, 0.002), (0.024, 0.008, 0.003), (0, 0.009)], "pirinc", segments=18, matrix=move(x, 0.090, 0.012) @ turn("X", 90))
    for x in (-0.625, 0.625):
        m.ball(0.015, (x, 0, 0), "pirinc", segments=16)
    m.hull_box((1.25, 0.020, 0.020), (0, 0, 0))
