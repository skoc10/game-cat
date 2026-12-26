"""Yatak odası eşyaları ve mobilyaları."""

import math

from registry import arc, item, move, ring, turn
from shapes import curve


@item(kutle=0.55, malzeme="yumusak", katman="mobilya")
def yastik(m):
    m.puff((0.50, 0.33, 0.145), (0, 0, 0.0715), "renkli_mat", square=(0.85, 0.42), segments=40)
    m.loft([(0.248, 0.163, 0.0705), (0.258, 0.173, 0.0715), (0.248, 0.163, 0.0725)], "krem", power=4.8, segments=48)
    m.hull([(x * a, y * b, z) for a, b, z in ((0.170, 0.105, 0.002), (0.235, 0.150, 0.070), (0.170, 0.105, 0.140)) for x in (-1, 1) for y in (-1, 1)])


@item(kutle=0.65, malzeme="yumusak", katman="mobilya")
def battaniye(m):
    for k in range(4):
        m.box((0.44, 0.32, 0.034), (0.003 * (k % 2), 0, 0.0175 + 0.0325 * k), "renkli_mat", radius=0.016, steps=4)
    for x, w in ((-0.130, 0.030), (-0.090, 0.012), (0.090, 0.012), (0.130, 0.030)):
        m.box((w, 0.3215, 0.1335), (x, 0, 0.0665), "krem", radius=min(0.012, w * 0.45), steps=3)
    m.hull_box((0.436, 0.316, 0.132), (0, 0, 0.066))


@item(kutle=0.26, malzeme="metal", tasinir=True, ses="saat")
def calar_saat(m):
    face = move(0, 0, 0.062) @ turn("X", 90)
    m.lathe([(0, -0.020), (0.040, -0.020, 0.006), (0.046, -0.014, 0.006), (0.046, 0.016, 0.004), (0.041, 0.021, 0.003), (0.0395, 0.017, 0.001), (0, 0.017)],
            lambda c, n: "beyaz" if n.y < -0.9 and math.hypot(c.x, c.z - 0.062) < 0.0390 else "renkli", segments=40, matrix=face)
    for x in (-1, 1):
        lean = turn("Y", x * 32, (0, 0, 0.062))
        m.lathe([(0, 0.128), (0.012, 0.126, 0.006), (0.0225, 0.112, 0.004), (0.0215, 0.111), (0, 0.112)], "pirinc", segments=24, matrix=lean)
        m.tube([(0, 0, 0.106), (0, 0, 0.114)], 0.0030, "pirinc", sides=8, matrix=lean)
        m.tube([(x * 0.024, 0, 0.026), (x * 0.036, 0, 0.0035)], [0.0055, 0.0040], "pirinc", sides=10)
        m.ball(0.0048, (x * 0.0365, 0, 0.0050), "pirinc", segments=12)
    m.tube([(0, 0, 0.108), (0, 0, 0.122)], 0.0020, "pirinc", sides=8)
    m.ball(0.0055, (0, 0, 0.124), "pirinc", segments=12)
    m.tube(arc(0.026, 35, 145, 10, (0, 0, 0.112)), 0.0026, "pirinc", sides=8)
    for hour in range(12):
        a = math.pi * hour / 6
        m.box((0.0022, 0.0010, 0.006), (0.0325 * math.sin(a), -0.0172, 0.062 + 0.0325 * math.cos(a)), "siyah", radius=0, steps=1)
    for angle, length, wide in ((-55, 0.020, 0.0036), (35, 0.029, 0.0026)):
        m.box((wide, 0.0014, length), (0, -0.0184, 0.062 + length / 2), "siyah", radius=0.0006, steps=1, matrix=turn("Y", angle, (0, 0, 0.062)))
    m.hull_rings([(0.044, -0.020), (0.044, 0.020)], sides=14, matrix=face)
    m.hull_box((0.082, 0.014, 0.030), (0, 0, 0.015))
    m.hull_box((0.074, 0.036, 0.030), (0, 0, 0.118))


@item(kutle=0.045, malzeme="plastik", tasinir=True)
def gozluk(m):
    for x in (-1, 1):
        flat = move(x * 0.032, -0.046, 0.0250) @ turn("X", 78)
        m.tube(ring(0.0245, 0, 32), 0.0024, "pirinc", sides=10, closed=True, matrix=flat)
        m.lathe([(0, -0.0006), (0.0240, -0.0006), (0.0240, 0.0006), (0, 0.0006)], "cam_seffaf", segments=28, matrix=flat)
        m.tube(curve([(x * 0.0565, -0.044, 0.030), (x * 0.0600, -0.030, 0.0310), (x * 0.0600, 0.040, 0.0260), (x * 0.0570, 0.072, 0.0060)], 4), 0.0019, "pirinc", sides=8)
    m.tube(arc(0.0085, 20, 160, 8, (0, -0.0480, 0.0265)), 0.0021, "pirinc", sides=8)
    m.hull_box((0.122, 0.010, 0.050), (0, -0.046, 0.0252))
    for x in (-1, 1):
        m.hull_box((0.006, 0.112, 0.030), (x * 0.058, 0.016, 0.0165))


@item(kutle=0.16, malzeme="yumusak", tasinir=True)
def terlik(m):
    m.loft([(0.036, 0.110, 0), (0.044, 0.122, 0.004), (0.044, 0.122, 0.018), (0.040, 0.116, 0.022), (0, 0, 0.022)], "krem", power=2.4, segments=40)
    m.loft([(0.045, 0.0650, 0.012, 0, -0.054), (0.0455, 0.0660, 0.030, 0, -0.053), (0.0360, 0.0560, 0.054, 0, -0.050), (0.0170, 0.0320, 0.066, 0, -0.046),
            (0, 0, 0.069, 0, -0.045)], "renkli_mat", power=2.2, segments=36)
    m.ball(0.0150, (0, -0.075, 0.064), "krem", segments=18)
    m.hull([(x * a, y, z) for a, y, z in ((0.036, -0.110, 0), (0.036, 0.110, 0), (0.042, -0.110, 0.022), (0.042, 0.115, 0.022), (0.030, -0.095, 0.050), (0.026, -0.010, 0.060)) for x in (-1, 1)])


@item(kutle=0.28, malzeme="kagit", tasinir=False)
def sapka_kutusu(m):
    m.lathe([(0, 0.001), (0.138, 0.001, 0.002), (0.140, 0.003, 0.002), (0.140, 0.120), (0, 0.120)], "renkli", segments=44)
    m.lathe([(0, 0.112), (0.1440, 0.112, 0.001), (0.1450, 0.114, 0.002), (0.1450, 0.150, 0.004), (0, 0.151)], "krem", segments=44)
    m.lathe([(0.1405, 0.050), (0.1412, 0.050), (0.1412, 0.070), (0.1405, 0.070)], "krem", segments=44)
    for angle in (0, 90):
        m.box((0.292, 0.018, 0.0035), (0, 0, 0.1520), "gul", radius=0.001, steps=1, matrix=turn("Z", angle))
    for x in (-1, 1):
        m.puff((0.060, 0.030, 0.026), (x * 0.032, 0, 0.164), "gul", square=(1.0, 0.8), segments=18, matrix=turn("Y", -x * 14, (0, 0, 0.158)))
    m.ball(0.011, (0, 0, 0.164), "gul", segments=14)
    m.hull_rings([(0.140, 0), (0.145, 0.114), (0.145, 0.152)], sides=20)


@item(kutle=0.10, malzeme="yumusak", tasinir=True)
def sapka(m):
    m.lathe([(0, 0.002), (0.080, 0.001), (0.150, 0.006, 0.010), (0.158, 0.012, 0.002), (0.150, 0.0115, 0.002), (0.090, 0.008, 0.006), (0.084, 0.030, 0.010),
             (0.076, 0.082, 0.020), (0.045, 0.094, 0.010), (0, 0.090)], "hasir", segments=44)
    m.lathe([(0.0865, 0.010), (0.0880, 0.010), (0.0860, 0.032), (0.0845, 0.032)], "renkli_mat", segments=44)
    m.hull_rings([(0.150, 0), (0.156, 0.012)], sides=20)
    m.hull_rings([(0.088, 0.008), (0.076, 0.084), (0.045, 0.093)], sides=14)


@item(kutle=0.24, malzeme="yumusak", tasinir=True)
def oyuncak_ayi(m):
    m.ball(1.0, (0, 0.006, 0.058), "ayi", scale=(0.056, 0.048, 0.060), segments=28)
    m.ball(1.0, (0, -0.028, 0.055), "krem", scale=(0.034, 0.018, 0.038), segments=22)
    m.ball(1.0, (0, 0, 0.142), "ayi", scale=(0.051, 0.046, 0.045), segments=28)
    m.ball(1.0, (0, -0.036, 0.133), "krem", scale=(0.021, 0.017, 0.016), segments=20)
    m.ball(1.0, (0, -0.0525, 0.140), "siyah", scale=(0.0075, 0.0050, 0.0055), segments=14)
    for x in (-1, 1):
        m.ball(1.0, (x * 0.038, 0.004, 0.180), "ayi", scale=(0.0175, 0.0100, 0.0175), segments=18)
        m.ball(1.0, (x * 0.038, -0.0035, 0.180), "krem", scale=(0.0105, 0.0060, 0.0105), segments=14)
        m.ball(0.0050, (x * 0.0195, -0.0400, 0.150), "siyah", segments=12)
        m.puff((0.036, 0.034, 0.080), (0, 0, 0), "ayi", square=1.0, segments=20, matrix=move(x * 0.058, -0.012, 0.074) @ turn("Y", x * -28))
        m.puff((0.044, 0.088, 0.042), (0, 0, 0), "ayi", square=1.0, segments=20, matrix=move(x * 0.040, -0.050, 0.022) @ turn("Z", x * 16))
        m.ball(1.0, (x * 0.0525, -0.0925, 0.0235), "krem", scale=(0.0130, 0.0040, 0.0130), segments=14)
    m.loft([(0.030, 0.026, 0.103), (0.036, 0.032, 0.107), (0.030, 0.026, 0.112)], "elma", segments=28)
    m.hull([(x, y, z) for x, y, z in ((-0.060, -0.085, 0), (0.060, -0.085, 0), (-0.050, 0.040, 0), (0.050, 0.040, 0), (-0.066, -0.080, 0.040), (0.066, -0.080, 0.040),
                                     (-0.060, 0.020, 0.085), (0.060, 0.020, 0.085), (-0.040, -0.030, 0.100), (0.040, -0.030, 0.100))])
    m.hull_rings([(0.034, 0.100), (0.050, 0.142), (0.044, 0.186)], sides=10)


@item(kutle=2.4, malzeme="ahsap", katman="mobilya")
def bavul(m):
    w, d, h = 0.54, 0.18, 0.37
    m.box((w, d, h), (0, 0, h / 2), "renkli", radius=0.034, steps=5)
    for x in (-0.150, 0.150):
        m.box((0.036, d + 0.006, h + 0.006), (x, 0, h / 2), "deri", radius=0.034, steps=5)
        m.box((0.046, 0.010, 0.038), (x, -d / 2 - 0.005, h * 0.66), "pirinc", radius=0.003)
    m.box((w + 0.003, 0.006, h + 0.003), (0, 0, h / 2), "deri", radius=0.003, steps=1)
    m.tube(curve([(-0.070, 0, h - 0.002), (-0.066, 0, h + 0.030), (0, 0, h + 0.040), (0.066, 0, h + 0.030), (0.070, 0, h - 0.002)], 4), 0.0095, "deri", sides=12)
    m.hull_box((w, d, h), (0, 0, h / 2))


# --- Mobilya --------------------------------------------------------------------

@item(malzeme="yumusak", katman="sabit")
def yatak(m):
    """Baş tarafı +Y yönünde. Altına kedi sığar."""
    w, l = 1.50, 2.00
    for x in (-1, 1):
        m.box((0.045, l - 0.06, 0.150), (x * (w / 2 + 0.010), 0, 0.385), "ahsap_orta", radius=0.012)
        for y in (-1, 1):
            m.lathe([(0, 0), (0.024, 0, 0.004), (0.034, 0.060, 0.02), (0.034, 0.460 if y < 0 else 0.800, 0.004), (0.026, 0.470 if y < 0 else 0.815, 0.004),
                     (0.036, 0.500 if y < 0 else 0.850, 0.02), (0.020, 0.530 if y < 0 else 0.885, 0.01), (0, 0.532 if y < 0 else 0.888)], "ahsap_orta", segments=22,
                    matrix=move(x * (w / 2 + 0.012), y * (l / 2 - 0.02)))
    crown = [(-w / 2, 0.330)] + [(-w / 2 * math.cos(math.pi * k / 16), 0.760 + 0.190 * math.sin(math.pi * k / 16)) for k in range(17)] + [(w / 2, 0.330)]
    m.prism(crown, -0.018, 0.018, "ahsap_orta", radius=0.008, matrix=move(0, l / 2 - 0.02) @ turn("X", 90))
    inner = [(x * 0.86, 0.330 + (z - 0.330) * 0.90) for x, z in crown]
    m.prism(inner, 0.016, 0.024, "ahsap_acik", radius=0.004, matrix=move(0, l / 2 - 0.02) @ turn("X", 90))
    m.box((w, 0.035, 0.170), (0, -l / 2 + 0.02, 0.385), "ahsap_orta", radius=0.010)
    m.puff((w - 0.02, l - 0.08, 0.220), (0, -0.005, 0.465), "beyaz", square=(0.30, 0.10), segments=56)
    m.puff((w + 0.085, 1.40, 0.262), (0, -0.300, 0.466), "renkli_mat", square=(0.26, 0.10), segments=56)
    m.puff((w + 0.095, 0.200, 0.272), (0, 0.345, 0.468), "krem", square=(0.26, 0.24), segments=44)
    m.hull_box((w + 0.05, l, 0.230), (0, 0, 0.425))
    m.hull_box((w + 0.07, 1.62, 0.120), (0, -0.215, 0.536))
    m.hull_box((w - 0.04, l - 0.08, 0.120), (0, 0, 0.512))
    m.hull_box((w, 0.040, 0.600), (0, l / 2 - 0.02, 0.620))
    for x in (-1, 1):
        for y in (-1, 1):
            m.hull_box((0.060, 0.060, 0.330), (x * (w / 2 + 0.012), y * (l / 2 - 0.02), 0.165))


def drawer_front(m, w, h, center, paint, knobs=(0,)):
    m.box((w, 0.018, h), center, paint, radius=0.006)
    for x in knobs:
        m.ball(0.012, (center[0] + x, center[1] - 0.018, center[2]), "pirinc", segments=16)


@item(malzeme="ahsap", katman="sabit")
def komodin(m):
    w, d, h = 0.44, 0.38, 0.52
    m.box((w, d, 0.330), (0, 0, 0.325), "boya_beyaz", radius=0.008)
    m.box((w + 0.030, d + 0.025, 0.026), (0, 0, h - 0.013), "ahsap_orta", radius=0.009, steps=4)
    drawer_front(m, w - 0.045, 0.130, (0, -d / 2 - 0.004, 0.410), "boya_beyaz")
    drawer_front(m, w - 0.045, 0.130, (0, -d / 2 - 0.004, 0.262), "boya_beyaz")
    for x in (-1, 1):
        for y in (-1, 1):
            m.tube([(x * (w / 2 - 0.030), y * (d / 2 - 0.030), 0), (x * (w / 2 - 0.040), y * (d / 2 - 0.040), 0.170)], [0.011, 0.018], "ahsap_orta", sides=12)
    m.hull_box((w + 0.030, d + 0.025, 0.360), (0, 0, h - 0.180))
    m.hull_box((w - 0.05, d - 0.05, 0.170), (0, 0, 0.085))


@item(malzeme="ahsap", katman="sabit")
def gardirop(m):
    w, d, h = 1.20, 0.56, 1.96
    m.box((w, d, h - 0.14), (0, 0, 0.09 + (h - 0.14) / 2), "ahsap_orta", radius=0.012)
    m.box((w + 0.07, d + 0.045, 0.055), (0, 0, h - 0.0275), "ahsap_orta", radius=0.018, steps=4)
    m.box((w + 0.03, d + 0.020, 0.045), (0, 0, 0.085), "ahsap_orta", radius=0.012)
    front = -d / 2 - 0.006
    for x in (-1, 1):
        m.box((w / 2 - 0.030, 0.022, 1.36), (x * w / 4, front, 1.165), "ahsap_orta", radius=0.007)
        for z, tall in ((1.480, 0.590), (0.790, 0.500)):
            m.box((w / 2 - 0.170, 0.012, tall), (x * w / 4, front - 0.010, z), "ahsap_acik", radius=0.009)
        m.box((w / 2 - 0.030, 0.022, 0.270), (x * w / 4, front, 0.305), "ahsap_orta", radius=0.007)
        m.ball(0.015, (x * w / 4, front - 0.024, 0.305), "pirinc", segments=16)
        m.ball(0.015, (x * 0.045, front - 0.024, 1.080), "pirinc", segments=16)
        for y in (-1, 1):
            m.ball(1.0, (x * (w / 2 - 0.05), y * (d / 2 - 0.05), 0.035), "ahsap_koyu", scale=(0.038, 0.038, 0.036), segments=18)
    m.hull_box((w + 0.05, d + 0.03, h - 0.05), (0, 0, (h + 0.05) / 2))
    m.hull_box((w, d, 0.06), (0, 0, 0.03))


@item(malzeme="ahsap", katman="sabit")
def makyaj_masasi(m):
    w, d, h = 0.95, 0.42, 0.72
    m.box((w, d, 0.150), (0, 0, h - 0.100), "boya_beyaz", radius=0.008)
    m.box((w + 0.040, d + 0.030, 0.026), (0, 0, h - 0.013), "ahsap_orta", radius=0.009, steps=4)
    for x in (-0.310, 0, 0.310):
        drawer_front(m, 0.290, 0.105, (x, -d / 2 - 0.004, h - 0.100), "boya_beyaz")
    for x in (-1, 1):
        for y in (-1, 1):
            foot = (x * (w / 2 - 0.045), y * (d / 2 - 0.045))
            m.lathe([(0, 0), (0.013, 0, 0.003), (0.018, 0.200, 0.060), (0.024, 0.460, 0.020), (0.018, 0.490, 0.006), (0.026, 0.510, 0.006), (0.026, 0.580), (0, 0.580)],
                    "boya_beyaz", segments=20, matrix=move(*foot))
            m.hull_box((0.045, 0.045, 0.58), (*foot, 0.29))
        m.tube(curve([(x * 0.300, 0.150, h), (x * 0.315, 0.150, h + 0.180), (x * 0.265, 0.150, h + 0.330)], 4), 0.0100, "pirinc", sides=12)
    face = move(0, 0.150, h + 0.330) @ turn("X", 84)
    m.loft([(0, 0, -0.012), (0.250, 0.290, -0.012), (0.268, 0.308, 0.002), (0.250, 0.290, 0.018), (0.240, 0.280, 0.006)], "pirinc", segments=56, matrix=face)
    m.loft([(0, 0, 0.0055), (0.242, 0.282, 0.0060), (0, 0, 0.0065)], "ayna", segments=56, matrix=face)
    m.hull_box((w + 0.040, d + 0.030, 0.165), (0, 0, h - 0.0825))
    m.hull_box((0.520, 0.050, 0.620), (0, 0.155, h + 0.320))


@item(kutle=2.2, malzeme="yumusak", katman="mobilya")
def puf(m):
    m.puff((0.42, 0.42, 0.340), (0, 0, 0.172), "renkli_mat", square=(0.45, 1.0), segments=44)
    for z in (0.050, 0.292):
        m.tube(ring(0.2045, z, 48), 0.0070, "krem", sides=8, closed=True)
    m.ball(0.021, (0, 0, 0.342), "krem", scale=(1, 1, 0.45), segments=16)
    m.hull_rings([(0.180, 0.001), (0.206, 0.040), (0.206, 0.300), (0.150, 0.340)], sides=18)


@item(malzeme="ahsap", katman="sabit")
def sandik(m):
    w, d, h = 0.86, 0.44, 0.30
    m.box((w, d, h), (0, 0, h / 2 + 0.030), "ahsap_koyu", radius=0.010)
    # Kapağın kenarları yuvarlak, üstü eşya konacak kadar düzdür.
    dome = [(-d / 2, 0)] + [(d / 2 * -math.cos(math.pi * k / 20), 0.020 + 0.130 * (1 - math.cos(math.pi * k / 20) ** 6) ** 0.5) for k in range(21)] + [(d / 2, 0)]
    m.prism(dome, -w / 2, w / 2, "ahsap_koyu", radius=0.006, matrix=move(0, 0, h + 0.034) @ turn("Z", 90) @ turn("X", 90))
    for x in (-0.300, 0.300):
        m.box((0.045, d + 0.010, h + 0.004), (x, 0, h / 2 + 0.030), "pirinc", radius=0.004, steps=1)
        band = [(y * 1.03, z * 1.045) for y, z in dome]
        m.prism(band, -0.0225, 0.0225, "pirinc", radius=0.003, steps=1, matrix=move(x, 0, h + 0.034) @ turn("Z", 90) @ turn("X", 90))
    m.box((0.090, 0.016, 0.100), (0, -d / 2 - 0.006, h), "pirinc", radius=0.005)
    for x in (-1, 1):
        for y in (-1, 1):
            m.ball(0.030, (x * (w / 2 - 0.04), y * (d / 2 - 0.04), 0.022), "ahsap_koyu", segments=14)
    m.hull_box((w, d, h + 0.030), (0, 0, (h + 0.030) / 2))
    m.hull([(x, y, z) for x in (-w / 2, w / 2) for y, z in ((-d / 2, h + 0.03), (d / 2, h + 0.03), (-0.200, h + 0.142), (0.200, h + 0.142), (-0.130, h + 0.1835), (0.130, h + 0.1835))])


@item(malzeme="ahsap", katman="sabit", islev="dolap")
def kedi_dolabi(m):
    """Kedinin kıyafet dolabı: kedi kulaklı, patili küçük gardırop."""
    w, d, h = 0.58, 0.34, 0.74
    m.box((w, d, h - 0.07), (0, 0, 0.07 + (h - 0.07) / 2), "renkli", radius=0.030, steps=5)
    m.box((w + 0.030, d + 0.020, 0.030), (0, 0, 0.075), "krem", radius=0.010)
    front = -d / 2 - 0.004
    for x in (-1, 1):
        ear = [(x * 0.095, h - 0.030), (x * 0.285, h - 0.060), (x * 0.262, h + 0.135)]
        m.prism(ear if x > 0 else ear[::-1], -0.045, 0.045, "renkli", radius=0.024, steps=4, matrix=turn("X", 90))
        small = [(x * 0.150, h + 0.000), (x * 0.258, h - 0.015), (x * 0.246, h + 0.094)]
        m.prism(small if x > 0 else small[::-1], 0.040, 0.050, "pembe", radius=0.008, steps=2, matrix=turn("X", 90))
        m.box((w / 2 - 0.028, 0.020, h - 0.190), (x * (w / 4 - 0.004), front, 0.395), "renkli", radius=0.009, steps=3)
        m.box((w / 2 - 0.085, 0.010, h - 0.260), (x * (w / 4 - 0.004), front - 0.008, 0.395), "krem", radius=0.008, steps=3)
        m.ball(0.014, (x * 0.030, front - 0.022, 0.380), "pirinc", segments=16)
        for y in (-1, 1):
            m.ball(1.0, (x * (w / 2 - 0.05), y * (d / 2 - 0.05), 0.034), "krem", scale=(0.034, 0.034, 0.036), segments=16)
    face = move(0, front - 0.004, h - 0.052)
    m.ball(1.0, (0, 0, 0), "krem", scale=(0.026, 0.008, 0.021), segments=20, matrix=face)
    for x, z in ((-0.030, 0.018), (-0.0110, 0.034), (0.0110, 0.034), (0.030, 0.018)):
        m.ball(1.0, (x, 0, z), "krem", scale=(0.0092, 0.0070, 0.0115), segments=14, matrix=face)
    m.hull_box((w, d, h), (0, 0, h / 2))
    for x in (-1, 1):
        m.hull([(x * a, y, z) for a, z in ((0.095, h - 0.03), (0.285, h - 0.06), (0.262, h + 0.13)) for y in (-0.045, 0.045)])
