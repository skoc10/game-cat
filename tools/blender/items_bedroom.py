"""Yatak odası eşyaları ve mobilyaları."""

import math
import random

from mathutils import Matrix, Vector

from items_bath import (Kalem, around, boru, cevre, cizik, dikdortgen, dikis, dilimli, esit, etek, kabart, kedi_kulagi, kesit, kubbe, kumas, minik_fiyonk, minik_kalp, oval, oyuk, pahli, pati_ayak, serit, seyrek,
                        surat, tarak, tavsan_kulagi, tombul, yama, yapis, yumusak)
from kawaii import ON, YUKARI, birlesik_cizgi, bulut_cizgisi, cicek, cicek_cizgisi, fiyonk, kalp_cizgisi, sisir, yildiz_cizgisi, yuvarla
from registry import arc, item, move, ring, turn
from shapes import curve, rounded


# --- Küçük eşyalar -------------------------------------------------------------------------------------------------------

def yatay_firfir(m, a, b, power, z, en, paint, dalga=0.010, adet=22, nokta=8, matrix=None, kat=3):
    """Yastığın çevresine dikilen yatay büzgülü fırfır; dışa doğru en kadar açılır."""
    count = adet * nokta
    rows = [(k / kat, 1.0) for k in range(kat + 1)] + [(1.0, -1.0), (0.30, -1.0)]

    def yer(i, t):
        share, side = rows[i]
        turned = 2 * math.pi * t
        x, y = around(turned, a, b, power, out=en * share)
        return x, y, z + dalga * share * math.cos(2 * math.pi * adet * t) + (0.0014 if side > 0 else -0.0014)

    kumas(m, yer, len(rows) - 1, count, paint, matrix=matrix)


def ponpon(m, r, center, paint, segments=12, yonler=((1, 1, 1), (1, -1, -1), (-1, 1, -1), (-1, -1, 1), (0, -1.6, 0), (0, 0, 1.7), (1.6, 0, 0), (-1.6, 0, 0))):
    """Tüylü ponpon: ortada bir top, çevresinde yüzeyi pütürlü gösteren küçükler. yonler görünen pütürleri seçer."""
    m.ball(r, center, paint, segments=segments)
    for x, y, z in yonler:
        m.ball(r * 0.62, tuple(c + r * 0.33 * d for c, d in zip(center, (x, y, z))), paint, segments=10)


@item(kutle=0.55, malzeme="yumusak", katman="mobilya")
def yastik(m):
    """Fırfırlı uyku yastığı: ortasında işlemeli ay ile yıldızlar."""
    m.puff((0.500, 0.330, 0.1440), (0, 0, 0.0720), "renkli_mat", square=(0.80, 0.46), segments=36)
    yatay_firfir(m, 0.240, 0.156, 4.0, 0.0720, 0.036, "krem", dalga=0.0070, adet=24, nokta=9)
    top = yapis(m, YUKARI, uzak=0.5, ince=14)
    moon = [(0.062 * math.cos(a), 0.062 * math.sin(a)) for a in (math.radians(48 + 264 * k / 22) for k in range(23))]
    moon += [(0.0235 + 0.0500 * math.cos(a), 0.0500 * math.sin(a)) for a in (math.radians(294 - 228 * k / 16) for k in range(1, 16))]
    rows = [[top.bm.verts.new((x * u + 0.0 * (1 - u), -0.0030 * h, z * u)) for x, z in moon] for u, h in ((1.0, -0.3), (0.985, 0.7), (0.955, 1.0))]
    top._finish(top._stitch(rows, len(moon)) + [top.bm.faces.new(rows[-1])], "krem", move(-0.030, 0, 0) @ turn("Y", -18))
    for x, z, size, turned in ((0.052, 0.012, 0.050, 12), (0.098, -0.052, 0.034, -8), (0.112, 0.048, 0.028, 20), (-0.142, -0.050, 0.034, 10), (-0.150, 0.058, 0.026, -14)):
        yama(top, yildiz_cizgisi(size, adim=2), 0.0026, "krem", move(x, 0, z) @ turn("Y", turned), kat=1)
    minik_fiyonk(m, 0.0800, "krem", move(0.206, -0.118, 0.1010) @ turn("Z", 38) @ turn("X", -52) @ move(0, -0.0045, 0), kat=3)
    m.hull([(x * a, y * b, z) for a, b, z in ((0.170, 0.105, 0.002), (0.235, 0.150, 0.070), (0.170, 0.105, 0.140)) for x in (-1, 1) for y in (-1, 1)])


@item(kutle=0.65, malzeme="yumusak", katman="mobilya")
def battaniye(m):
    """Katlanmış pofuduk battaniye: katları şişkin, kurdeleyle bağlı, köşelerinden ponponlar sarkar."""
    for k in range(3):
        pahli(m, dikdortgen(0.440 - 0.008 * (k % 2), 0.318, 0.050, 6), 0.0003 + 0.0432 * k, 0.0463 + 0.0432 * k, "renkli_mat", r=0.0225, matrix=move(0.004 * (k % 2), 0, 0), kat=4)
    for x in (-0.118, 0.118):
        m.tube([(x, y, z + 0.0708) for y, z in dikdortgen(0.3202, 0.1262, 0.0236, 6)], 0.0190, "krem", sides=10, closed=True, flat=0.30, wide=(1, 0, 0))
    minik_fiyonk(m, 0.1400, "krem", move(-0.118, -0.1610, 0.0740), kat=3)
    tombul(m, kalp_cizgisi(0.0500, 36), 0.0120, "krem", move(0.118, -0.1655, 0.0690), kat=3)
    for s in (-1, 1):
        for z in (0.0240, 0.0670, 0.1100):
            ponpon(m, 0.0145, (s * 0.2080, -0.1520, z), "krem", yonler=((s * 1.5, 0.3, 0.2), (s * 1.0, -1.1, 0.8), (s * 0.2, -1.6, -0.3), (s * 0.9, -0.8, -1.1)))
    m.hull_box((0.436, 0.316, 0.132), (0, 0, 0.066))


@item(kutle=0.26, malzeme="metal", tasinir=True, ses="saat")
def calar_saat(m):
    """Kedi çalar saat: zil yerine kulak, ayak yerine pati, arkasında kıvrık kuyruk. Burnu akreple yelkovanın mili."""
    face = move(0, 0, 0.0620) @ ON
    m.lathe(seyrek(rounded([(0, -0.0200), (0.0360, -0.0200, 0.010), (0.0462, -0.0060, 0.014), (0.0462, 0.0100, 0.012), (0.0400, 0.0205, 0.006), (0.0366, 0.0190, 0.003), (0.0362, 0.0150)]), 0.0002), "renkli", segments=36, matrix=face)
    m.lathe([(0.0366, 0.0150), (0.0200, 0.0162), (0, 0.0166)], "sut", segments=36, matrix=face)
    dial = move(0, -0.0160, 0.0620)
    for hour in (0, 1, 2, 3, 5, 6, 7, 9, 10, 11):
        a, big = math.pi * hour / 6, hour % 3 == 0
        kubbe(m, 1.0, "renkli", dial @ move(0.0308 * math.sin(a), 0.0003, 0.0308 * math.cos(a)), olcek=(0.0023, 0.0012, 0.0023) if big else (0.0013, 0.0011, 0.0013), segments=10 if big else 8)
    for angle, length, wide in ((-55, 0.0165, 0.0021), (35, 0.0235, 0.0016)):
        m.tube([(0, -0.0016, 0.0020), (0, -0.0016, length * 0.6), (0, -0.0016, length)], [wide, wide * 0.9, wide * 0.35], "goz_siyah", sides=8, flat=0.5, wide=(1, 0, 0), matrix=dial @ turn("Y", angle))
    look = dial @ move(0, 0, -0.0085)
    for s in (-1, 1):
        cizik(m, [(s * 0.0150 + 0.0044 * math.cos(a), -0.0010 + 0.0042 * math.sin(a)) for a in (math.pi * k / 7 for k in range(8))], 0.0010, "goz_siyah", look, sides=8)
        m.ball(1.0, (s * 0.0235, 0, -0.0060), "yanak", scale=(0.0044, 0.0012, 0.0029), segments=12, matrix=look)
        cizik(m, [(s * 0.0027 - 0.0027 * math.cos(a), -0.0046 - 0.0026 * math.sin(a)) for a in (math.pi * k / 5 for k in range(6))], 0.0009, "goz_siyah", look, sides=8)
        kedi_kulagi(m, 0.0400, 0.0330, "renkli", "yanak", move(s * 0.0270, 0, 0.0940) @ turn("Y", s * 30), kalin=0.42)
        pati_ayak(m, 0.0125, move(s * 0.0220, -0.0040, 0), "renkli", "sut", ince=12)
        m.tube([(s * 0.0220, 0, 0.0120), (s * 0.0200, 0, 0.0260)], 0.0085, "renkli", sides=12)
    m.ball(1.0, (0, -0.0024, 0), "yanak", scale=(0.0034, 0.0020, 0.0026), segments=12, matrix=dial)
    m.tube(curve([(0, 0.0180, 0.0300), (0.0060, 0.0215, 0.0320), (0.0180, 0.0225, 0.0380), (0.0220, 0.0220, 0.0500), (0.0140, 0.0215, 0.0580)], 3), [0.0044] * 9 + [0.0043, 0.0040, 0.0030, 0.0012], "renkli", sides=10)
    m.hull_rings([(0.044, -0.020), (0.044, 0.020)], sides=14, matrix=face)
    m.hull_box((0.082, 0.014, 0.030), (0, 0, 0.015))
    m.hull_box((0.074, 0.030, 0.020), (0, 0, 0.1115))


@item(kutle=0.045, malzeme="plastik", tasinir=True)
def gozluk(m):
    """Nine'nin kalın çerçeveli gözlüğü: köşeleri kedi kulağı gibi kalkık, saplarında kalp, ucunda inci zincir."""
    for s in (-1, 1):
        flat = move(s * 0.0315, -0.0460, 0.0250) @ turn("X", 78)
        rim = [(0.0232 * math.cos(a) + s * 0.0075 * max(0.0, math.cos(a - math.radians(52 if s > 0 else 128))) ** 9, 0.0222 * math.sin(a) + 0.0050 * max(0.0, math.cos(a - math.radians(52 if s > 0 else 128))) ** 9, 0.0) for a in (2 * math.pi * k / 36 for k in range(36))]
        m.tube(rim, 0.0036, "seker", sides=10, closed=True, matrix=flat)
        m.lathe([(0, -0.0006), (0.0226, -0.0006), (0.0226, 0.0006), (0, 0.0006)], "cam_seffaf", segments=28, matrix=flat @ Matrix.Diagonal((1, 0.957, 1, 1)))
        m.tube(curve([(s * 0.0570, -0.0440, 0.0350), (s * 0.0590, -0.0300, 0.0345), (s * 0.0595, 0.0380, 0.0290), (s * 0.0570, 0.0700, 0.0070)], 4), 0.0026, "seker", sides=8, flat=0.75, wide=(0, 0, 1))
        minik_kalp(m, 0.0095, 0.0018, "pirinc", move(s * 0.0612, -0.0290, 0.0345) @ turn("Z", s * 90))
        m.ball(0.0038, (s * 0.0568, 0.0705, 0.0060), "sut", segments=12)
    m.tube(arc(0.0090, 20, 160, 8, (0, -0.0475, 0.0250)), 0.0030, "seker", sides=10)
    # Boyundan sarkan inci zincir: yere yayılır
    chain = curve([(-0.0560, 0.0700, 0.0040), (-0.0380, 0.0560, 0.0026), (-0.0180, 0.0620, 0.0026), (0.0060, 0.0480, 0.0026), (0.0280, 0.0580, 0.0026), (0.0440, 0.0520, 0.0026), (0.0560, 0.0700, 0.0040)], 4)
    for k, spot in enumerate(chain[1:-1]):
        m.ball(0.0024, spot, "sut" if k % 4 else "seker", segments=8)
    m.hull_box((0.122, 0.010, 0.050), (0, -0.046, 0.0252))
    for x in (-1, 1):
        m.hull_box((0.006, 0.112, 0.030), (x * 0.058, 0.016, 0.0165))


@item(kutle=0.16, malzeme="yumusak", tasinir=True)
def terlik(m):
    """Tavşan terlik: burnu tavşan başı, kulakları arkaya yatık, topuğunda ponpon kuyruk."""
    right = [(0.0500 * math.sin(a), -0.0400 - 0.0850 * math.cos(a)) for a in (math.pi / 2 * k / 10 for k in range(11))]
    right += [(0.0405 + 0.0095 * math.cos(math.pi / 2 * k / 5) ** 2, -0.0400 + 0.0170 * k) for k in range(1, 6)] + [(0.0405, 0.0640)]
    right += [(0.0405 * math.cos(a), 0.0810 + 0.0400 * math.sin(a)) for a in (math.pi / 2 * k / 8 for k in range(9))]
    sole = right + [(-x, y) for x, y in reversed(right[1:-1])]
    pahli(m, sole, 0.0, 0.0200, "krem", r=0.0070, kat=2)
    pahli(m, esit([(x * 0.84, y * 0.93) for x, y in sole], 44, 1), 0.0150, 0.0225, "yanak", r=0.0030, kat=1)

    # Üstü açık burun: dış yüz, kürklü ağız, içi pembe
    def upper(i, t):
        inner = i > 11
        k = 11 - 2.75 * (i - 12) if inner else i
        turned = math.radians(2 + 112 * k / 11)
        thick = 0.0050 if inner else 0.0
        s, a = math.sin(turned), math.pi * (1.10 * t - 0.05)
        wide, tall = 0.0470 - thick, 0.0520 - thick
        return -wide * s * math.copysign(abs(math.cos(a)) ** 0.90, math.cos(a)), -0.0400 - (0.0820 - thick) * math.cos(turned), 0.0130 + tall * s * math.sin(a)

    kumas(m, upper, 16, 26, lambda i: "renkli_mat" if i < 11 else "yanak", kapali=False)
    m.tube([(0.0467 * math.sin(a), -0.0400 - 0.0814 * math.cos(a), 0.0186) for a in (math.radians(-110 + 220 * k / 22) for k in range(23))], 0.0026, "krem", sides=6)
    lip = [upper(11, 0.02 + 0.96 * k / 22) for k in range(23)]
    m.tube([(x * 0.970, y + 0.001, z - 0.001) for x, y, z in lip], [0.0040, 0.0056] + [0.0066] * 19 + [0.0056, 0.0040], "krem", sides=10)
    face = yapis(m, move(0, -0.0800, 0.0400) @ turn("X", -38), uzak=0.3, ince=16)
    surat(face, 0.0660, "mutlu", move(0, 0, 0.0040), adim=6, parca=16)
    kubbe(face, 1.0, "yanak", move(0, -0.0010, 0.0020), olcek=(0.0036, 0.0022, 0.0026), segments=10)
    for s in (-1, 1):
        tavsan_kulagi(m, 0.0290, 0.0900, "renkli_mat", "yanak", move(s * 0.0150, -0.0640, 0.0560) @ turn("Z", s * -13) @ turn("X", -56), bukum=34)
    ponpon(m, 0.0170, (0, 0.1170, 0.0290), "krem", yonler=((1, 1, 1), (-1, -1, 1), (0, 0, 1.7), (1.6, 0, 0), (-1.6, 0, 0)))
    m.hull([(x * a, y, z) for a, y, z in ((0.036, -0.110, 0), (0.036, 0.110, 0), (0.042, -0.110, 0.022), (0.042, 0.115, 0.022), (0.030, -0.095, 0.050), (0.026, -0.010, 0.060)) for x in (-1, 1)])


@item(kutle=0.28, malzeme="kagit", tasinir=False)
def sapka_kutusu(m):
    """Şeker çizgili yuvarlak şapka kutusu: kapağı dantel dişli, tepesinde kocaman fiyonk."""
    count = 64
    m.lathe([(0, 0.0010), (0.1360, 0.0010, 0.003), (0.1385, 0.0060, 0.003), (0.1385, 0.1250), (0, 0.1250)], lambda c, n: "renkli" if abs(n.z) > 0.8 or int(math.atan2(c.y, c.x) / (2 * math.pi) * count + count) // 2 % 2 else "krem", segments=count)

    def lid(i, t):
        r, z, tooth = ((0.1418, 0.1060, 1.0), (0.1444, 0.1085, 1.0), (0.1448, 0.1200, 0.45), (0.1448, 0.1430, 0.0), (0.1425, 0.1490, 0.0), (0.1370, 0.1512, 0.0))[i]
        return r * math.cos(2 * math.pi * t), r * math.sin(2 * math.pi * t), z - tooth * 0.0085 * abs(math.sin(math.pi * 22 * t))

    kumas(m, lid, 5, 132, "krem")
    m.lathe([(0.1372, 0.1511), (0, 0.1516)], "krem", segments=44)
    for angle in (0, 90):
        half = [(0.1470, 0.1060), (0.1476, 0.1280), (0.1470, 0.1440), (0.1420, 0.1515), (0.1300, 0.1537)]
        serit(m, [(x, 0, z) for x, z in half] + [(0, 0, 0.1540)] + [(-x, 0, z) for x, z in reversed(half)], 0.0120, "gul", wide=(0, 1, 0), closed=False, matrix=turn("Z", angle))
    bow = Kalem(m, Vector, ince=16)
    for s in (-1, 1):
        fiyonk(bow, 0.1300, "gul", move(0, s * 0.0100, 0.1690) @ turn("Z", 90 - s * 90) @ turn("X", -34), kuyruk=False)
    m.hull_rings([(0.140, 0), (0.145, 0.114), (0.145, 0.152)], sides=20)


@item(kutle=0.10, malzeme="yumusak", tasinir=True)
def sapka(m):
    """Nine'nin hasır yazlık şapkası: halka halka örgü, dalgalı kenar, kurdele, yanında papatyalar."""
    outline = [(0.0, 0.0905), (0.020, 0.0903), (0.044, 0.0880), (0.062, 0.0800), (0.0735, 0.0640), (0.0800, 0.0420), (0.0845, 0.0220), (0.0920, 0.0110), (0.1080, 0.0075), (0.1300, 0.0068), (0.1500, 0.0080)]
    path = curve(outline, 2)
    rows = [(r, z + 0.0020 * (k % 2)) for k, (r, z) in enumerate(path)] + [(0.1545, 0.0088), (0.1560, 0.0064), (0.1530, 0.0045)] + [(r, z - 0.0040) for r, z in reversed(outline[1:-1])]

    def straw(i, t):
        r, z = rows[i]
        wave = 0.0030 * max(0.0, (r - 0.095) / 0.06) * math.cos(2 * math.pi * 6 * t + 0.6)
        return max(r, 0.0006) * math.cos(2 * math.pi * t), max(r, 0.0006) * math.sin(2 * math.pi * t), z + wave

    kumas(m, straw, len(rows) - 1, 42, "hasir")
    m.ball(1.0, (0, 0, 0.0902), "hasir", scale=(0.0085, 0.0085, 0.0030), segments=14)
    m.lathe([(0.0800, 0.0424), (0.0820, 0.0428), (0.0832, 0.0412), (0.0874, 0.0232), (0.0870, 0.0206), (0.0850, 0.0190)], "renkli_mat", segments=40)
    side = move(0, 0, 0.0320) @ turn("Z", 34)
    minik_fiyonk(m, 0.0700, "renkli_mat", side @ move(0, -0.0860, 0.0010) @ turn("X", -12), kat=3)
    for angle, size, z in ((-14, 0.0330, 0.0310), (-38, 0.0270, 0.0290), (-60, 0.0230, 0.0300)):
        spot = turn("Z", angle) @ move(0, -0.0855, z) @ turn("X", -14)
        sisir(m, cicek_cizgisi(size, 7, 42), 0.0038, "sut", spot, kat=2, daralma=0.30, orta=(0, 0))
        m.ball(1.0, (0, -0.0036, 0), "limonata", scale=(size * 0.17, 0.0024, size * 0.17), segments=12, matrix=spot)
    m.hull_rings([(0.150, 0), (0.156, 0.012)], sides=20)
    m.hull_rings([(0.088, 0.008), (0.076, 0.084), (0.045, 0.093)], sides=14)


@item(kutle=0.24, malzeme="yumusak", tasinir=True)
def oyuncak_ayi(m):
    """Oturan tombul ayıcık: kocaman baş, kalp taban, puantiyesiz sade fiyonk, göbeğinde dikiş."""
    m.loft(yumusak([(0.034, 0.034, 0.0010, 0, 0.006), (0.0500, 0.0460, 0.0120, 0, 0.006), (0.0540, 0.0490, 0.0360, 0, 0.005), (0.0470, 0.0430, 0.0680, 0, 0.004), (0.0330, 0.0310, 0.0980, 0, 0.002), (0.0260, 0.0250, 0.1120, 0, 0.002)], 2), "ayi", segments=20)
    m.ball(1.0, (0, -0.0020, 0.1420), "ayi", scale=(0.0610, 0.0520, 0.0490), segments=26)
    face = yapis(m, move(0, 0, 0.1420), uzak=0.3, ince=18)
    yama(face, oval(0.0440, 0.0310, 22), 0.0050, "krem", move(0, 0, -0.0130), kat=2)
    look = yapis(m, move(0, 0, 0.1460), uzak=0.3, ince=18)
    en = 0.0860
    for s in (-1, 1):
        kubbe(look, 1.0, "goz_siyah", move(s * en * 0.300, 0, en * 0.030), olcek=(en * 0.070, 0.0024, en * 0.092), segments=16)
        kubbe(look, 1.0, "krem", move(s * en * 0.300 - 0.0018, -0.0020, en * 0.066), olcek=(0.0025, 0.0010, 0.0029), segments=10)
        kubbe(look, 1.0, "yanak", move(s * en * 0.440, 0, -en * 0.105), olcek=(en * 0.085, 0.0014, en * 0.056), segments=14)
        cizik(look, [(s * 0.0042 - 0.0042 * math.cos(a), -0.0160 - 0.0040 * math.sin(a)) for a in (math.pi * k / 6 for k in range(7))], 0.0012, "goz_siyah", sides=8)
        ear = move(s * 0.0440, 0.0020, 0.1810) @ turn("Y", s * 24)
        oyuk(m, oval(0.0400, 0.0380, 16), (0, 0), 0.0190, "ayi", "yanak", ear)
        m.puff((0.0330, 0.0330, 0.0700), (0, 0, 0), "ayi", square=1.0, segments=16, matrix=move(s * 0.0560, -0.0180, 0.0760) @ turn("X", 28) @ turn("Y", s * -34))
        leg = move(s * 0.0400, -0.0480, 0.0225) @ turn("Z", s * 17)
        m.loft([(0, 0, -0.0430), (0.0125, 0.0120, -0.0400), (0.0195, 0.0190, -0.0290), (0.0224, 0.0214, -0.0120), (0.0220, 0.0211, 0.0080), (0.0222, 0.0215, 0.0240), (0.0214, 0.0208, 0.0330), (0.0184, 0.0180, 0.0395), (0.0120, 0.0118, 0.0425), (0, 0, 0.0432)], "ayi", segments=16, matrix=leg @ ON)
        yama(yapis(m, leg, uzak=0.2, ince=10), kalp_cizgisi(0.0250, 26), 0.0020, "yanak", move(0, 0, 0.0010), kat=2)
    look.ball(1.0, (0, -0.0035, -0.0100), "goz_siyah", scale=(0.0062, 0.0036, 0.0044), segments=14)
    belly = yapis(m, move(0, 0, 0.0560), uzak=0.3, ince=10)
    yama(belly, oval(0.0520, 0.0560, 24), 0.0022, "krem", kat=3)
    minik_fiyonk(m, 0.0620, "cilek", move(0, -0.0380, 0.0970) @ turn("X", -10), kat=3)
    m.hull([(x, y, z) for x, y, z in ((-0.060, -0.085, 0), (0.060, -0.085, 0), (-0.050, 0.040, 0), (0.050, 0.040, 0), (-0.066, -0.080, 0.040), (0.066, -0.080, 0.040),
                                     (-0.060, 0.020, 0.085), (0.060, 0.020, 0.085), (-0.040, -0.030, 0.100), (0.040, -0.030, 0.100))])
    m.hull_rings([(0.034, 0.100), (0.050, 0.142), (0.044, 0.186)], sides=10)


@item(kutle=2.4, malzeme="ahsap", katman="mobilya")
def bavul(m):
    """Tombul tatil bavulu: köşeleri yusyuvarlak, kayışları kalp tokalı, üstünde yapıştırma süsler."""
    w, d, h = 0.54, 0.18, 0.37
    body = dikdortgen(w, h, 0.085, 6)
    pahli(m, body, -d / 2, d / 2, "renkli", r=0.036, matrix=move(0, 0, h / 2) @ ON, kat=4)
    seam = [(x * 1.003, 0, max(0.0044, z * 1.004 + h / 2)) for x, z in body]
    m.tube(seam, 0.0070, "krem", closed=True, flat=0.6, wide=(0, 1, 0))
    for s in (-1, 1):
        x = s * 0.150
        loop = [(x, y, z + h / 2 + 0.0020) for y, z in dikdortgen(d + 0.006, h - 0.0130, 0.034, 4)]
        serit(m, loop, 0.0200, "deri", wide=(1, 0, 0))
        kabart(m, 0.0560, 0.0560, 0.0160, 0.0085, "deri", move(x, -d / 2 - 0.0030, h * 0.66), pay=0.006, kat=2)
        minik_kalp(m, 0.0420, 0.0080, "krem", move(x, -d / 2 - 0.0105, h * 0.66))
        m.ball(1.0, (s * 0.205, -0.040, 0.0110), "krem", scale=(0.0160, 0.0160, 0.0110), segments=14)
        m.ball(1.0, (s * 0.205, 0.040, 0.0110), "krem", scale=(0.0160, 0.0160, 0.0110), segments=14)
        m.tube([(s * 0.0700, 0, h - 0.0030), (s * 0.0700, 0, h + 0.0060)], 0.0150, "krem", sides=14)
    m.tube(curve([(-0.070, 0, h + 0.002), (-0.066, 0, h + 0.030), (-0.030, 0, h + 0.041), (0.030, 0, h + 0.041), (0.066, 0, h + 0.030), (0.070, 0, h + 0.002)], 4), 0.0115, "deri", sides=12)
    # Yapıştırmalar: düz, ince
    front = move(0, -d / 2 + 0.0004, h / 2)
    sisir(m, yildiz_cizgisi(0.0840), 0.0036, "krem", front @ move(-0.012, 0, 0.052) @ turn("Y", 12), kat=2, daralma=0.08, orta=(0, 0))
    cicek(m, 0.0760, 0.0036, "krem", "deri", front @ move(0.052, 0, -0.058) @ turn("Y", 8))
    sisir(m, bulut_cizgisi(0.1060, 0.0600, 48), 0.0036, "krem", front @ move(-0.050, 0, -0.074) @ turn("Y", -8), kat=2, daralma=0.08)
    m.hull_box((w, d, h), (0, 0, h / 2))


# --- Mobilya --------------------------------------------------------------------

def kalp_kulp(m, place, en, paint, kalin=0.27):
    """Çekmece ve kapak kulpu: kısa boyun üstünde, yüzü ortasına kadar bombeli kalp; arkası y = 0'da."""
    m.lathe([(en * 0.18, 0), (en * 0.16, en * 0.24), (0, en * 0.24)], paint, segments=12, matrix=place @ ON)
    line, deep, rings = kalp_cizgisi(en, 28), en * kalin, []
    for share, high in ((0.80, -0.80), (0.96, -0.45), (1.0, 0.0), (0.95, 0.42), (0.80, 0.76), (0.54, 0.95), (0.26, 1.02)):
        rings.append([m.bm.verts.new((x * share, -deep * high, z * share)) for x, z in line])
    faces = m._stitch(rings + [[m.bm.verts.new((0, -deep * 1.03, 0))]], len(line))
    m._finish(faces + [m.bm.faces.new(rings[0])], paint, place @ move(0, -en * 0.38, 0))


def ampul(m, yer, r, derin, kenar):
    """Vitrin ışığı: az üçgenle önden yuvarlak görünen küçük bombe; yer matrisinin -Y yönüne bakar."""
    m.lathe([(r, -derin * 0.15), (r * 0.80, derin * 0.58), (0, derin)], "isik", segments=kenar, matrix=yer @ ON)


def dalgali_levha(en, alt, ust, adet, dis, adim=6):
    """Üst kenarı yarım yuvarlak dişli levha çizgisi: ayakucu tahtası, taç, bulut kenar."""
    line = [(-en / 2 + 0.02, alt), (en / 2 - 0.02, alt), (en / 2, alt + 0.02)]
    for k in range(adet):
        for i in range(adim + 1) if k == 0 else range(1, adim + 1):
            a = math.pi * i / adim
            line.append((en / 2 - en * (k + (1 - math.cos(a)) / 2) / adet, ust - dis + dis * math.sin(a)))
    return line + [(-en / 2, alt + 0.02)]


def ortu(m, y0, y1, yan, ust, etek_z, r, paint, kare=None, sis=0.0, bol=5, matrix=None):
    """Yatağa serilen, iki yandan sarkan örtü. kare verilirse kapitone: o boydaki kareler sis kadar kabarır. İki ucu da yuvarlak biter."""
    side = [(-yan, etek_z), (-yan, ust - r)] + [(-yan + r - r * math.cos(a), ust - r + r * math.sin(a)) for a in (math.pi / 2 * k / 4 for k in range(1, 5))]
    path = [Vector(p) for p in side + [(-x, z) for x, z in reversed(side)]]
    lengths = [(q - p).length for p, q in zip(path, path[1:])]
    total, long = sum(lengths), y1 - y0
    across, along_ = (max(1, round(total / kare)), max(1, round(long / kare))) if kare else (0, 0)
    # Düzgün aralıklı sütunlara köşe dönüşlerinin noktaları eklenir: yan kenar kırık durmasın.
    corners = [sum(lengths[:k]) / total for k in range(1, len(path) - 1)]
    stops = sorted({round(t, 4) for t in corners + [k / (across * bol if kare else 6) for k in range((across * bol if kare else 6) + 1)] if all(abs(t - c) > 0.006 or t == c for c in corners)})
    columns = len(stops) - 1
    ways = [(q - p).normalized() for p, q in zip(path, path[1:])]
    outs = [Vector((-way.y, way.x)) for way in (ways[0], *((a + b).normalized() for a, b in zip(ways, ways[1:])), ways[-1])]

    def at(s):
        goal, i = s * total, 0
        while i < len(lengths) - 1 and goal > lengths[i]:
            goal -= lengths[i]
            i += 1
        return path[i] + ways[i] * goal, outs[i].lerp(outs[i + 1], min(1.0, goal / lengths[i])).normalized()

    bend = min(r * 0.62, long * 0.24)
    even = along_ * bol if kare else 4
    turn_rows = [bend * share / long for share in (0.0, 0.07, 0.28, 0.62)]
    rows = turn_rows + [k / even for k in range(even + 1) if bend * 0.85 < k / even * long < long - bend * 0.85] + [1 - v for v in reversed(turn_rows)]
    grid = []
    for v in rows:
        near = min(v, 1 - v) * long
        inset = bend - math.sqrt(max(0.0, bend ** 2 - max(0.0, bend - near) ** 2))
        grid.append((y0 + v * long, inset, math.sqrt(abs(math.sin(math.pi * v * along_))) if kare else 0.0))

    def yer(i, t):
        t = stops[round(t * columns)]
        y, inset, lift = grid[i]
        (x, z), out = at(t)
        puff = sis * lift * math.sqrt(abs(math.sin(math.pi * t * across))) if kare else 0.0
        return x + out.x * (puff - inset), y, max(etek_z, z + out.y * (puff - inset)) if t not in (0, 1) else etek_z

    made = kumas(m, yer, len(grid) - 1, columns, paint, kapali=False, matrix=matrix)
    m._finish([m.bm.faces.new(made[0]), m.bm.faces.new(made[-1])], paint, None)


@item(malzeme="yumusak", katman="sabit")
def yatak(m):
    """Uyuyan kedi yatak: başlığı kedi başı, ayakucunda iki pati, kapitone yorgan, fırfırlı etek. Baş tarafı +Y yönünde; altına kedi sığar."""
    w, l = 1.50, 2.00
    curl = [(0.500 + 0.280 * math.cos(a), 0.640 + 0.280 * math.sin(a)) for a in (math.pi / 2 * k / 9 for k in range(10))]
    board = [(-0.750, 0.300), (0.750, 0.300), (0.780, 0.330)] + curl + [(-x, z) for x, z in reversed(curl)] + [(-0.780, 0.330)]
    pahli(m, board, -0.034, 0.026, "pudra", r=0.026, matrix=move(0, l / 2 - 0.022) @ ON, kat=4)
    surat(Kalem(m, Vector, ince=26), 0.6000, "uykulu", move(0, l / 2 - 0.0480, 0.8050), kabarik=0.8)
    for s in (-1, 1):
        kedi_kulagi(m, 0.3000, 0.2250, "pudra", "seker", move(s * 0.5900, l / 2 - 0.0420, 0.7650) @ turn("Y", s * 22), kalin=0.24, adim=5)
        # Yan tahtalar, büzgülü etek, ayaklar
        m.box((0.050, l - 0.06, 0.140), (s * 0.7420, 0, 0.3950), "pudra", radius=0.018, steps=3)
        etek(m, [(s * 0.7785, y * s) for y in ((0.945, -0.925) if s > 0 else (0.925, -0.945))], 0.4350, 0.2780, "sut", dalga=0.0082, boy=0.105, kapali=False, kat=2, acilma=0.0060, nokta=6)
        for y in (-1, 1):
            leg = move(s * 0.7300, y * 0.9600, 0)
            m.loft([(0.044, 0.044, 0.030), (0.046, 0.046, 0.180), (0.057, 0.057, 0.330)], "pudra", segments=16, matrix=leg)
            pati_ayak(m, 0.0560, leg @ turn("Z", s * 20), "pudra", "sut", ince=12 if y < 0 else 10)
        # Ayakucuna yaslanmış pati
        paw = move(s * 0.4400, -l / 2 + 0.0060, 0.4960)
        m.puff((0.1700, 0.0720, 0.1600), (0, 0, 0), "pudra", square=(0.80, 0.90), segments=20, matrix=paw)
        for x, z in ((-0.0520, -0.0480), (0.0, -0.0620), (0.0520, -0.0480)):
            m.ball(1.0, (x, -0.0140, z), "pudra", scale=(0.0290, 0.0280, 0.0310), segments=14, matrix=paw)
    pahli(m, dalgali_levha(1.540, 0.300, 0.5300, 7, 0.050), -0.018, 0.018, "pudra", r=0.016, matrix=move(0, -l / 2 + 0.020) @ ON, kat=3)
    # Şilte, kapitone yorgan, katlanmış ucu
    m.puff((w - 0.02, l - 0.10, 0.220), (0, 0.010, 0.4650), "sut", square=(0.30, 0.10), segments=32)
    ortu(m, -0.9580, 0.2600, 0.7980, 0.5830, 0.3650, 0.062, "renkli_mat", kare=0.176, sis=0.0170)
    ortu(m, 0.2380, 0.4460, 0.8080, 0.5980, 0.3520, 0.062, "krem")
    lace = yapis(m, YUKARI, uzak=1.0, ince=12)
    for k in range(9):
        minik_kalp(lace, 0.0700, 0.0030, "seker", move(-0.640 + 0.160 * k, 0, 0.3420))
    m.hull_box((w + 0.05, l, 0.230), (0, 0, 0.425))
    m.hull_box((w + 0.07, 1.62, 0.120), (0, -0.215, 0.536))
    m.hull_box((w - 0.04, l - 0.08, 0.120), (0, 0, 0.512))
    m.hull_box((w, 0.040, 0.600), (0, l / 2 - 0.02, 0.620))
    for x in (-1, 1):
        for y in (-1, 1):
            m.hull_box((0.060, 0.060, 0.330), (x * (w / 2 + 0.012), y * (l / 2 - 0.02), 0.165))


@item(malzeme="ahsap", katman="sabit")
def komodin(m):
    """Kuzu komodin: gövdesi kıvırcık yün, çekmecesi kuzunun yüzü (burnu kulp), tablası düz."""
    w, d, h = 0.44, 0.38, 0.52
    m.box((0.392, 0.330, 0.320), (0, 0, 0.330), "sut", radius=0.060, steps=4)
    rng = random.Random(3)
    for z, count, r, faz in ((0.222, 14, 0.052, 0.5), (0.312, 14, 0.057, 0.0), (0.402, 14, 0.055, 0.5), (0.470, 15, 0.040, 0.0)):
        for x, y, turned in cevre(0.180, 0.150, 4.0, count, faz):
            if y < -0.10 and abs(x) < 0.115 and 0.26 < z < 0.43 or y > 0.10 and z > 0.45:
                continue
            size = r * rng.uniform(0.92, 1.08)
            kubbe(m, 1.0, "sut", move(x, y, z) @ turn("Z", turned), olcek=(size, 0.046, size), segments=10 if y > 0.10 else 14, aci=92)
    # Yüz: çekmecenin önü
    front = move(0, -0.1640, 0.3420)
    m.puff((0.2320, 0.0880, 0.2000), (0, 0, 0), "seftali", square=(0.85, 0.80), segments=26, matrix=front)
    for x, z, r in ((-0.066, 0.086, 0.040), (0.0, 0.100, 0.047), (0.066, 0.086, 0.040)):
        kubbe(m, 1.0, "sut", front @ move(x, -0.0060, z), olcek=(r, 0.040, r * 0.86), segments=14, aci=100)
    for s in (-1, 1):
        ear = front @ move(s * 0.1020, -0.0120, 0.0420) @ turn("Y", s * 112) @ turn("X", 8)
        oyuk(m, [(x * (1 - 0.30 * (z / 0.0950)), z) for x, z in ((0.0300 * math.cos(a), 0.0400 + 0.0440 * math.sin(a)) for a in (2 * math.pi * k / 20 for k in range(20)))], (0, 0.040), 0.0250, "seftali", "pudra", ear)
        for y in (-1, 1):
            leg = move(s * 0.1500, y * 0.1200, 0)
            m.lathe([(0, 0.0005), (0.0290, 0.0005, 0.007), (0.0320, 0.0400, 0.006), (0.0270, 0.0470, 0.004), (0.0280, 0.2000)], lambda c, n: "seker" if c.z < 0.0450 else "seftali", segments=18, matrix=leg)
    look = yapis(m, front, uzak=0.4, ince=20)
    surat(look, 0.1760, "mutlu", move(0, 0, 0.0060), adim=9, parca=18)
    minik_kalp(look, 0.0260, 0.0070, "seker", move(0, 0, 0.0095))
    # Tabla
    top = esit(birlesik_cizgi([(x * 0.93, y * 0.92, 0.0265) for x, y, _ in cevre(0.226, 0.198, 7.0, 30)] + [dikdortgen(0.440, 0.376, 0.03, 3)], 300), 150, 3)
    pahli(m, top, h - 0.0300, h, "pudra", r=0.0110, matrix=move(0, -0.0100, 0), kat=3)
    m.hull_box((w + 0.030, d + 0.025, 0.360), (0, 0, h - 0.180))
    m.hull_box((w - 0.05, d - 0.05, 0.170), (0, 0, 0.085))


def cicek_kutusu(m, en, place, rng, kutu="sut"):
    """Pencere önü çiçekliği: dalgalı kutu, içinde tombul laleler ve yapraklar. Önü -Y'ye bakar, arkası y = 0'da."""
    pahli(m, dalgali_levha(en, -0.0320, 0.0360, 5, 0.0120, 5), 0.0, 0.0420, kutu, r=0.0100, matrix=place @ ON, kat=3)
    count = 5
    for k in range(count):
        x = en * 0.80 * (k / (count - 1) - 0.5)
        tall, lean = rng.uniform(0.060, 0.085), rng.uniform(-9, 9)
        stem = place @ move(x, -0.0210, 0.0200) @ turn("Y", lean)
        m.tube([(0, 0, 0), (0, 0, tall)], 0.0038, "yaprak_acik", sides=6, matrix=stem)
        for s in (-1, 1):
            m.ball(1.0, (0, 0, 0.0240), "yaprak_acik", scale=(0.0085, 0.0045, 0.0260), segments=10, matrix=stem @ turn("Y", s * 38))
        tulip = stem @ move(0, 0, tall)

        def petal(i, t):
            r, z, tip = ((0.0040, -0.0080, 0), (0.0125, -0.0040, 0), (0.0172, 0.0060, 0), (0.0168, 0.0170, 0), (0.0135, 0.0250, 0.0055), (0.0100, 0.0235, 0.0045), (0.0008, 0.0140, 0))[i]
            return r * math.cos(2 * math.pi * t), r * math.sin(2 * math.pi * t), z + tip * math.cos(2 * math.pi * 3 * t)

        kumas(m, petal, 6, 15, "limonata" if k % 2 else "seker", matrix=tulip)


@item(malzeme="ahsap", katman="sabit")
def gardirop(m):
    """Küçük bir butik gibi gardırop: çizgili tente, perdeli pencereler, pencere önünde çiçeklik, kalp kulplu çekmeceler. Üstü düz; şapka kutuları durur."""
    w, d, h = 1.20, 0.56, 1.96
    pahli(m, dikdortgen(w, d, 0.060, 5), 0.075, h - 0.040, "vanilya", r=0.012, kat=1)
    pahli(m, dikdortgen(w + 0.070, d + 0.050, 0.075, 5), h - 0.062, h, "pudra", r=0.022, kat=4)
    pahli(m, dikdortgen(w + 0.040, d + 0.030, 0.070, 5), 0.062, 0.110, "pudra", r=0.018, kat=3)
    front, rng = -d / 2, random.Random(21)
    for s in (-1, 1):
        for y in (-1, 1):
            pati_ayak(m, 0.0520, move(s * (w / 2 - 0.075), y * (d / 2 - 0.070), 0) @ turn("Z", s * 16 if y < 0 else 180), "pudra", "sut", ince=16 if y < 0 else 10)
        x = s * w / 4
        # Kapı: tombul levha, kemerli pencere, perde
        kabart(m, w / 2 - 0.040, 1.3400, 0.070, 0.0240, "pudra", move(x * 0.985, front + 0.0010, 1.1080), pay=0.020, kat=3, adim=5)
        arch = [(-0.170, 0.0), (0.170, 0.0)] + [(0.170 * math.cos(a), 0.360 + 0.170 * math.sin(a)) for a in (math.pi * k / 14 for k in range(15))]
        pane = move(x * 0.985, front - 0.0230, 1.1100)
        m.tube([(px, 0.0, pz) for px, pz in arch], 0.0165, "sut", sides=10, closed=True, matrix=pane)
        sisir(m, arch, 0.0030, "gok", pane @ move(0, 0.0020, 0), kat=1, daralma=0.02, orta=(0, 0.25))
        for side in (-1, 1):
            # Ortadan bağlanmış perde kanadı
            def drape(i, t, side=side):
                z = (0.500, 0.440, 0.360, 0.270, 0.200, 0.160, 0.110, 0.055, 0.008)[i]
                wide = (0.158, 0.156, 0.146, 0.110, 0.066, 0.048, 0.064, 0.084, 0.092)[i]
                outer = min(0.158, math.sqrt(max(0.0, 0.158 ** 2 - max(0.0, z - 0.360) ** 2)))
                u = outer - min(wide, outer) * t
                return side * u, -0.0075 - 0.0050 * math.cos(2 * math.pi * 5 * t), z
            kumas(m, drape, 8, 25, "sut", kapali=False, matrix=pane)
            tie = pane @ move(side * 0.1330, -0.0110, 0.1600)
            m.ball(1.0, (0, 0, 0), "seker", scale=(0.0300, 0.0100, 0.0100), segments=14, matrix=tie @ turn("Y", side * 8))
        minik_fiyonk(m, 0.1300, "seker", pane @ move(0, -0.0150, 0.5300), kat=3)
        cicek_kutusu(m, 0.3700, pane @ move(0, -0.0010, -0.0620), rng)
        # Alt pano: kapitone, kalp düğmeli
        low = move(x * 0.985, front - 0.0225, 0.7100)
        kabart(m, 0.4200, 0.4100, 0.0600, 0.0130, "vanilya", low, pay=0.016, kat=3, adim=5)
        cushion = yapis(m, low, uzak=0.3, ince=12)
        minik_kalp(cushion, 0.1700, 0.0150, "pudra", move(0, 0, 0.0100))
        dikis(cushion, kalp_cizgisi(0.2400, 44) + kalp_cizgisi(0.2400, 44)[:1], 0.0240, 0.0032, "seker", ara=0.9)
        kalp_kulp(m, move(s * 0.0430, front - 0.0200, 0.9600), 0.0560, "seker")
        # Çekmece
        kabart(m, w / 2 - 0.040, 0.2700, 0.060, 0.0240, "pudra", move(x * 0.985, front + 0.0010, 0.2700), pay=0.020, kat=3, adim=5)
        kabart(m, 0.4400, 0.1700, 0.050, 0.0110, "vanilya", move(x * 0.985, front - 0.0225, 0.2700), pay=0.014, kat=2, adim=7)
        kalp_kulp(m, move(x * 0.985, front - 0.0325, 0.2750), 0.0640, "seker")
    # Tente: çizgili, ucu dişli
    stripes = 14

    def awning(i, t):
        out, z = ((0.0, 0.0), (0.0190, -0.0180), (0.0370, -0.0420), (0.0500, -0.0720), (0.0540, -0.1000), (0.0500, -0.1000), (0.0440, -0.0760))[i]
        tooth = 0.0200 * abs(math.sin(math.pi * stripes * t)) ** 0.6 if i in (4, 5) else 0.0
        return (w + 0.030) * (t - 0.5), front - 0.0040 - out, h - 0.0560 + z - tooth

    made = kumas(m, awning, 6, stripes * 6, "sut", kapali=False)
    pink = m.slot("seker")
    for face in {face for row in made for vert in row for face in vert.link_faces}:
        if int((face.calc_center_median().x / (w + 0.030) + 0.5) * stripes) % 2 == 0:
            face.material_index = pink
    m.hull_box((w + 0.05, d + 0.03, h - 0.05), (0, 0, (h + 0.05) / 2))
    m.hull_box((w, d, 0.06), (0, 0, 0.03))


@item(malzeme="ahsap", katman="sabit")
def makyaj_masasi(m):
    """Yıldız odası makyaj masası: ışıklı tombul ayna, dantel etek, pati ayaklar. Aynanın yeri ve eğimi mirror.gd'dedir; önüne bir şey konmaz."""
    w, d, h = 0.95, 0.42, 0.72
    m.box((w - 0.010, d - 0.010, 0.140), (0, 0, h - 0.0980), "sut", radius=0.022, steps=3)
    pahli(m, dikdortgen(w + 0.040, d + 0.030, 0.060, 6), h - 0.030, h, "pudra", r=0.0130, kat=3)
    for k, x in enumerate((-0.310, 0, 0.310)):
        kabart(m, 0.2820, 0.1020, 0.0340, 0.0170, "pudra", move(x, -d / 2 + 0.0060, h - 0.0880), pay=0.014, kat=3, adim=6)
        kalp_kulp(m, move(x, -d / 2 - 0.0100, h - 0.0860), 0.0400, "seker")
    tarak(m, w - 0.090, 0.0480, 13, 0.0080, "sut", move(0, -d / 2 + 0.0100, h - 0.1560), dis=0.030)
    for s in (-1, 1):
        for y in (-1, 1):
            foot = (s * (w / 2 - 0.045), y * (d / 2 - 0.045))
            m.loft(yumusak([(0.0250, 0.0250, 0.020), (0.0190, 0.0190, 0.110), (0.0230, 0.0230, 0.300), (0.0310, 0.0310, 0.470), (0.0340, 0.0340, 0.570)], 2), "sut", segments=14, matrix=move(*foot))
            pati_ayak(m, 0.0340, move(*foot) @ turn("Z", s * 22), "sut", "seker", ince=14)
            m.hull_box((0.045, 0.045, 0.58), (*foot, 0.29))
        m.tube(curve([(s * 0.2350, 0.1580, h - 0.004), (s * 0.2850, 0.1580, h + 0.090), (s * 0.2950, 0.1570, h + 0.200), (s * 0.2820, 0.1540, h + 0.310)], 3), 0.0170, "pudra", sides=12)
        m.ball(0.0235, (s * 0.2860, 0.1550, h + 0.3180), "seker", segments=16)
        m.lathe([(0, 0), (0.0360, 0, 0.004), (0.0330, 0.0140, 0.006), (0, 0.0160)], "pudra", segments=20, matrix=move(s * 0.2350, 0.1580, h - 0.0010))
    face = move(0, 0.150, h + 0.330) @ turn("X", 84)
    # Çerçevenin kesiti yuvarlak; son halkası camın altında kalır, yoksa kapağı aynayı örter
    bow = [math.radians(a) for a in (-62, -36, -12, 12, 36, 60, 84, 108, 132, 156)]
    frame = [(0, 0, -0.0170)] + [(0.2642 + 0.0217 * math.cos(a), 0.3042 + 0.0217 * math.cos(a), 0.0060 + 0.0217 * math.sin(a)) for a in bow] + [(0.2425, 0.2825, 0.0048)]
    m.loft(frame, "pudra", segments=56, matrix=face)
    m.loft([(0, 0, 0.0055), (0.2430, 0.2830, 0.0060), (0, 0, 0.0065)], "ayna", segments=48, matrix=face)
    for k in range(1, 17):
        a = math.pi / 2 + 2 * math.pi * (k + 0.5) / 18
        spot = face @ move(0.2650 * math.cos(a), 0.3050 * math.sin(a), 0.0270)
        m.lathe([(0.0150, -0.0010), (0.0140, 0.0050), (0.0100, 0.0060)], "sut", segments=12, matrix=spot)
        m.ball(1.0, (0, 0, 0.0110), "isik", scale=(0.0112, 0.0112, 0.0110), segments=12, matrix=spot)
    fiyonk(Kalem(m, Vector, ince=18), 0.1300, "seker", face @ move(0, 0.3050, 0.0270) @ turn("X", -90), kuyruk=False)
    m.hull_box((w + 0.040, d + 0.030, 0.165), (0, 0, h - 0.0825))
    m.hull_box((0.520, 0.050, 0.620), (0, 0.155, h + 0.320))


@item(kutle=2.2, malzeme="yumusak", katman="mobilya")
def puf(m):
    """Makaron puf: iki kabuk, arasından taşan krema, tepesinde krema gülü."""
    shell = [(0.0, 0.0010), (0.1200, 0.0010, 0.030), (0.1850, 0.0120, 0.040), (0.2090, 0.0560, 0.030), (0.2075, 0.0980, 0.012), (0.2020, 0.1180, 0.004), (0, 0.1180)]
    m.lathe(seyrek(rounded(shell), 0.0004), "renkli_mat", segments=48)
    top = [(0.0, 0.3445), (0.1050, 0.3440, 0.060), (0.1760, 0.3280, 0.050), (0.2090, 0.2780, 0.034), (0.2075, 0.2340, 0.012), (0.2020, 0.2140, 0.004), (0, 0.2140)]
    m.lathe(seyrek(rounded(top), 0.0004), "renkli_mat", segments=48)
    # Kabukların pütürlü eteği
    for z in (0.1100, 0.2160):
        dilimli(m, [(0.1960, 0.1960, z - 0.0100, 0.0), (0.2110, 0.2110, z - 0.0060, 0.030), (0.2150, 0.2150, z + 0.0010, 0.045), (0.2110, 0.2110, z + 0.0080, 0.030), (0.1960, 0.1960, z + 0.0110, 0.0)], "renkli_mat", 34, 136, faz=0.5)
    dilimli(m, yumusak([(0.1700, 0.1700, 0.1160, 0.02), (0.2020, 0.2020, 0.1260, 0.05), (0.2130, 0.2130, 0.1460, 0.06), (0.2140, 0.2140, 0.1660, 0.06), (0.2120, 0.2120, 0.1880, 0.06), (0.2010, 0.2010, 0.2060, 0.05), (0.1700, 0.1700, 0.2160, 0.02)], 2), "krem", 20, 80)
    dilimli(m, [(0.0340, 0.0340, 0.3425, 0.05), (0.0385, 0.0385, 0.3450, 0.07), (0.0360, 0.0360, 0.3475, 0.07), (0.0250, 0.0250, 0.3482, 0.0)], "krem", 10, 40)
    turns = [(k / 44, 2 * math.pi * 2.2 * k / 44) for k in range(45)]
    m.tube([(0.0265 * (1 - t) ** 0.85 * math.cos(a), 0.0265 * (1 - t) ** 0.85 * math.sin(a), 0.3462 + 0.0022 * t) for t, a in turns], [0.0020, 0.0046] + [0.0058 - 0.0016 * t for t, _ in turns[2:]], "krem")
    m.hull_rings([(0.180, 0.001), (0.206, 0.040), (0.206, 0.290), (0.158, 0.332), (0.108, 0.3432)], sides=18)


@item(malzeme="ahsap", katman="sabit")
def sandik(m):
    """Oyuncak sandığı gibi şapka sandığı: kapitone minder kapak, kalp kilit, ip kulplar, pati ayaklar. Üstü eşya konacak kadar düzdür."""
    w, d, h = 0.86, 0.44, 0.30
    body = dikdortgen(w - 0.010, d - 0.010, 0.060, 5)
    pahli(m, body, 0.034, h + 0.030, "lila", r=0.018, kat=2)
    front = -d / 2 + 0.0050
    for x in (-0.285, 0.0, 0.285):
        kabart(m, 0.2550, 0.2150, 0.0420, 0.0130, "pudra", move(x, front + 0.0010, 0.1750), pay=0.014, kat=3, adim=4)
    sisir(yapis(m, move(0, 0, 0.1420), uzak=0.5), bulut_cizgisi(0.1700, 0.0960, 56), 0.0100, "sut", kat=3, daralma=0.16)
    for s in (-1, 1):
        pen = yapis(m, move(s * 0.285, 0, 0.1750), uzak=0.5, ince=14)
        sisir(pen, yildiz_cizgisi(0.1250), 0.0100, "limonata", kat=3, daralma=0.35, orta=(0, 0))
        for y in (-1, 1):
            pati_ayak(m, 0.0420, move(s * (w / 2 - 0.070), y * (d / 2 - 0.066), 0) @ turn("Z", s * 18 if y < 0 else 180), "pudra", "sut", ince=16)
        m.tube(curve([(s * (w / 2 - 0.006), -0.085, 0.2350), (s * (w / 2 + 0.014), -0.078, 0.2050), (s * (w / 2 + 0.018), 0, 0.1800), (s * (w / 2 + 0.014), 0.078, 0.2050), (s * (w / 2 - 0.006), 0.085, 0.2350)], 4), 0.0120, "krem", sides=10)
        for y in (-0.085, 0.085):
            m.ball(1.0, (s * (w / 2 - 0.004), y, 0.2350), "seker", scale=(0.0140, 0.0220, 0.0220), segments=16)
    # Kapak: kenarı şişkin minder
    pahli(m, dikdortgen(w + 0.004, d + 0.004, 0.062, 5), h + 0.0320, h + 0.0660, "pudra", r=0.0150, kat=3)
    lid = [(0.0, h + 0.060), (-0.0020, h + 0.080), (0.0, h + 0.110), (0.0080, h + 0.140), (0.0240, h + 0.164), (0.0480, h + 0.1790), (0.0760, h + 0.1838)]
    kesit(m, dikdortgen(w - 0.006, d - 0.006, 0.090, 6), lid, "sut", ilk=False)
    pillow = yapis(m, YUKARI, uzak=1.0, ince=12)
    for x in (-0.24, 0.0, 0.24):
        for y in (-0.075, 0.075):
            minik_kalp(pillow, 0.0420, 0.0030, "seker", move(x + (0.06 if y > 0 else -0.06), 0, y))
    piping = [(x * 0.998, y * 0.998, h + 0.0690) for x, y in dikdortgen(w - 0.002, d - 0.002, 0.085, 6)]
    m.tube(piping, 0.0080, "seker", closed=True)
    # Kalp kilit
    lock = move(0, front - 0.0110, h - 0.0120)
    kabart(m, 0.0700, 0.1050, 0.0260, 0.0110, "krem", lock @ move(0, 0.0100, 0.0260), pay=0.008, kat=2)
    tombul(m, kalp_cizgisi(0.0920, 40), 0.0170, "seker", lock @ move(0, -0.0060, -0.0160), kat=3)
    hole = yapis(m, lock @ move(0, 0, -0.0130), uzak=0.3, ince=12)
    hole.ball(1.0, (0, 0, 0.0050), "krem", scale=(0.0085, 0.0014, 0.0085), segments=12)
    sisir(hole, yuvarla([(-0.0045, 0.0030), (-0.0075, -0.0210), (0.0075, -0.0210), (0.0045, 0.0030)], 0.2, 2), 0.0014, "krem", kat=1, daralma=0.10)
    m.hull_box((w, d, h + 0.030), (0, 0, (h + 0.030) / 2))
    m.hull([(x, y, z) for x in (-w / 2, w / 2) for y, z in ((-d / 2, h + 0.03), (d / 2, h + 0.03), (-0.208, h + 0.142), (0.208, h + 0.142), (-0.160, h + 0.1835), (0.160, h + 0.1835))])


def halkalar(m, loops, paint, ilk=True, son=True, matrix=None):
    """Aynı sayıda noktası olan kapalı halkaları birbirine örer. paint halka aralığı -> ad işlevidir; son kapağın sırası len(loops) - 1'dir."""
    rings = [[m.bm.verts.new(p) for p in loop] for loop in loops]
    bands = [m._stitch([low, high], len(low)) for low, high in zip(rings, rings[1:])]
    caps = ([m.bm.faces.new(rings[0])] if ilk else []) + ([m.bm.faces.new(rings[-1])] if son else [])
    m._finish([face for band in bands for face in band] + caps, paint(0), matrix)
    for i, band in enumerate(bands):
        for face in band:
            face.material_index = m.slot(paint(i))
    if son:
        caps[-1].material_index = m.slot(paint(len(bands)))
    for cap in caps:
        cap.smooth = False


def kutu_cizgisi(x0, x1, z0, z1, ust, alt, adim=6):
    """Üst ve alt köşe yuvarlaklıkları ayrı dikdörtgen: (x, z) noktaları, 4 * (adim + 1) tane."""
    made = []
    for k, (cx, cz, r) in enumerate(((x1 - ust, z1 - ust, ust), (x0 + ust, z1 - ust, ust), (x0 + alt, z0 + alt, alt), (x1 - alt, z0 + alt, alt))):
        for i in range(adim + 1):
            a = math.pi / 2 * (k + i / adim)
            made.append((cx + r * math.cos(a), cz + r * math.sin(a)))
    return made


def minik_kiyafet(m, tur, place):
    """Dolaptaki kedi kıyafetleri; askının kancası başlangıç noktasında, kıyafet aşağı sarkar, önü -Y'ye bakar."""
    m.tube([(0.0035, 0, 0.0020), (0.0, 0, 0.0075), (-0.0040, 0, 0.0035), (0.0, 0, -0.0060), (0.0, 0, -0.0140)], 0.0014, "krem", sides=6, matrix=place)
    m.tube([(-0.0300, 0, -0.0260), (-0.0160, 0, -0.0170), (0, 0, -0.0140), (0.0160, 0, -0.0170), (0.0300, 0, -0.0260)], 0.0020, "krem", sides=6, matrix=place)
    at = place @ move(0, 0, -0.0160)

    def sleeves(paint, cuff, long=0.044, r=0.0105):
        for s in (-1, 1):
            path = curve([(s * 0.0240, 0, -0.0090), (s * 0.0380, -0.0010, -0.0200), (s * 0.0440, -0.0030, -0.0120 - long)], 2)
            m.tube(path, [r] * len(path), paint, sides=10, flat=0.85, matrix=at)
            m.loft([(r * 0.80, r * 0.72, -r * 0.75), (r * 1.18, r * 1.05, -r * 0.35), (r * 1.18, r * 1.05, r * 0.35), (r * 0.80, r * 0.72, r * 0.75)], cuff, segments=10, matrix=at @ move(*path[-1]))

    if tur == "kazak":
        rows = [(0.0130, 0.0080, 0.0010), (0.0270, 0.0125, -0.0060), (0.0322, 0.0150, -0.0190), (0.0338, 0.0157, -0.0370), (0.0342, 0.0160, -0.0550), (0.0338, 0.0158, -0.0730), (0.0330, 0.0155, -0.0900)]
        for k, (low, high) in enumerate(zip(rows, rows[1:])):
            m.loft([low, high], "bebek_mavi" if k in (2, 4) else "krem", segments=18, matrix=at)
        m.loft([(0.0330, 0.0158, -0.0990), (0.0360, 0.0180, -0.0960), (0.0360, 0.0180, -0.0900), (0.0330, 0.0158, -0.0870)], "krem", segments=18, matrix=at)
        sleeves("krem", "bebek_mavi")
        minik_kalp(m, 0.0230, 0.0040, "seker", at @ move(0, -0.0150, -0.0420))
    elif tur == "elbise":
        dilimli(m, [(0.0120, 0.0080, 0.0010, 0), (0.0250, 0.0120, -0.0060, 0), (0.0230, 0.0125, -0.0260, 0), (0.0200, 0.0120, -0.0400, 0.02), (0.0300, 0.0170, -0.0580, 0.08), (0.0420, 0.0220, -0.0860, 0.12), (0.0470, 0.0240, -0.1060, 0.13)], "seker", 9, 36, matrix=at)
        dilimli(m, [(0.0440, 0.0220, -0.1010, 0.13), (0.0500, 0.0265, -0.1040, 0.13), (0.0510, 0.0270, -0.1130, 0.13), (0.0450, 0.0230, -0.1160, 0.13)], "krem", 9, 36, matrix=at)
        for s in (-1, 1):
            m.ball(1.0, (s * 0.0290, 0, -0.0130), "krem", scale=(0.0130, 0.0115, 0.0105), segments=10, matrix=at)
        minik_fiyonk(m, 0.0340, "krem", at @ move(0, -0.0135, -0.0410))
    elif tur == "yagmurluk":
        m.loft(curve([(0.0130, 0.0090, 0.0010), (0.0280, 0.0135, -0.0060), (0.0320, 0.0165, -0.0320), (0.0380, 0.0195, -0.0700), (0.0430, 0.0215, -0.1040)], 2), "limonata", segments=20, matrix=at)
        sleeves("limonata", "limonata")
        m.ball(1.0, (0, -0.0060, -0.0020), "limonata", scale=(0.0205, 0.0125, 0.0145), segments=12, matrix=at)
        for s in (-1, 1):
            m.lathe([(0.0068, 0), (0.0036, 0.0085), (0, 0.0125)], "limonata", segments=10, matrix=at @ move(s * 0.0125, -0.0070, 0.0075) @ turn("Y", s * 24))
        for z in (-0.0300, -0.0530, -0.0760):
            kubbe(m, 1.0, "seker", at @ move(0, -0.0160 + z * 0.040, z), olcek=(0.0042, 0.0034, 0.0042), segments=10)
    else:
        dilimli(m, [(0.0150, 0.0090, 0.0030, 0), (0.0270, 0.0130, -0.0060, 0.02), (0.0340, 0.0160, -0.0360, 0.06), (0.0430, 0.0190, -0.0760, 0.10), (0.0500, 0.0215, -0.1120, 0.12), (0.0440, 0.0170, -0.1100, 0.10)], "renkli", 7, 35, matrix=at)
        m.tube(ring(0.0170, 0.0020, 14), 0.0060, "krem", closed=True, matrix=at @ Matrix.Diagonal((1.0, 0.68, 1, 1)))
        sisir(m, yildiz_cizgisi(0.0340, adim=3), 0.0050, "limonata", at @ move(0, -0.0155, -0.0600) @ turn("X", -4), kat=2, daralma=0.35, orta=(0, 0))


@item(malzeme="ahsap", katman="sabit", islev="dolap")
def kedi_dolabi(m):
    """Kedinin giyinme dolabı: tepesi gülen kedi, ağzı gibi açılan vitrininde minik kıyafetler, şapkalar ve ışıklı boy aynası; altında kalp kulplu çekmece."""
    w, d, h = 0.58, 0.34, 0.74
    f = -d / 2
    out = kutu_cizgisi(-w / 2, w / 2, 0.052, h, 0.070, 0.040, 8)

    def inset(line, r, cx=0.0, cz=0.40, en=w / 2, boy=0.344):
        return [(cx + (x - cx) * (1 - r / en), cz + (z - cz) * (1 - r / boy)) for x, z in line]

    hole = kutu_cizgisi(-0.2420, 0.2420, 0.2280, 0.6040, 0.1150, 0.0300, 8)
    big = lambda r, adim=8: kutu_cizgisi(-0.2420 - r, 0.2420 + r, 0.2280 - r, 0.6040 + r, 0.1150 + r, 0.0300 + r, adim)
    loops = [[(x, y, z) for x, z in line] for line, y in ((inset(out, 0.010), d / 2), (out, d / 2 - 0.010), (out, f + 0.030), (inset(out, 0.006), f + 0.010), (inset(out, 0.020), f + 0.001), (inset(out, 0.032), f), (big(0.020), f), (big(0.012), f - 0.0050),
                                                          (big(0.004), f - 0.0030), (hole, f + 0.010), (hole, 0.1100))]
    halkalar(m, loops, lambda i: "bebek_mavi" if i > 8 else "krem" if i in (6, 7, 8) else "renkli")
    # Kaide, ayaklar, çekmece
    pahli(m, dikdortgen(w + 0.026, d + 0.020, 0.060, 5), 0.040, 0.078, "krem", r=0.015, kat=3)
    for s in (-1, 1):
        for y in (-1, 1):
            pati_ayak(m, 0.0350, move(s * (w / 2 - 0.058), y * (d / 2 - 0.052), 0) @ turn("Z", s * 18 if y < 0 else 180), "krem", "seker", ince=14 if y < 0 else 8)
    kabart(m, 0.500, 0.1080, 0.0440, 0.0150, "krem", move(0, f + 0.0010, 0.1480), pay=0.016, kat=3, adim=5)
    for s in (-1, 1):
        kalp_kulp(m, move(s * 0.1300, f - 0.0130, 0.1480), 0.0420, "seker")
    minik_fiyonk(m, 0.0900, "renkli", move(0, f - 0.0130, 0.1560))
    # Kulaklar ve yüz
    for s in (-1, 1):
        kedi_kulagi(m, 0.2000, 0.1560, "renkli", "seker", move(s * 0.1960, f + 0.0560, 0.7080) @ turn("Y", s * 15), kalin=0.34, adim=5)
        m.hull([(s * a, y, z) for a, z in ((0.095, h - 0.03), (0.285, h - 0.06), (0.236, h + 0.110)) for y in (f + 0.024, f + 0.090)])
    face = Kalem(m, Vector, ince=24)
    en = 0.2700
    for s in (-1, 1):
        look = move(s * en * 0.262, f, 0.6830)
        kubbe(m, 1.0, "goz_siyah", look, olcek=(en * 0.066, 0.0060, en * 0.086), segments=20)
        face.ball(1.0, (-en * 0.019, -0.0050, en * 0.034), "krem", scale=(en * 0.027, 0.0024, en * 0.031), segments=12, matrix=look)
        face.ball(1.0, (en * 0.025, -0.0048, -en * 0.034), "krem", scale=(en * 0.0135, 0.0020, en * 0.0145), segments=10, matrix=look)
        kubbe(m, 1.0, "seker", move(s * en * 0.440, f, 0.6600), olcek=(en * 0.074, 0.0032, en * 0.047), segments=16)
        cizik(m, [(s * 0.0135 - 0.0135 * math.cos(a), -0.0120 * math.sin(a)) for a in (math.pi * k / 7 for k in range(8))], 0.0042, "goz_siyah", move(0, f, 0.6600))
    minik_kalp(m, 0.0260, 0.0070, "seker", move(0, f + 0.0005, 0.6680))
    # Vitrinin ışıkları: kemer boyunca
    path = [Vector((x, z)) for x, z in big(0.0120, 6)[1:13]]
    lights = [path[0].lerp(path[0] + Vector((0, -0.29)), k / 5) for k in range(5, 0, -1)] + path[::2] + [path[-1]] + [path[-1].lerp(path[-1] + Vector((0, -0.29)), k / 5) for k in range(1, 6)]
    for spot in lights:
        ampul(m, move(spot.x, f - 0.0040, spot.y), 0.0072, 0.0100, 14)
    # Bölme, raf, askı borusu
    m.box((0.0140, 0.2420, 0.3760), (0.0800, -0.0200, 0.4160), "krem", radius=0.0050, steps=2)
    m.box((0.3180, 0.2360, 0.0130), (-0.0830, -0.0150, 0.3420), "krem", radius=0.0045, steps=2)
    m.tube([(-0.2420, -0.0250, 0.5540), (0.0740, -0.0250, 0.5540)], 0.0056, "seker", sides=10)
    for x, z, size in ((-0.1750, 0.4400, 0.0720), (0.0050, 0.5050, 0.0600)):
        pahli(m, bulut_cizgisi(size, size * 0.52, 28), 0.0, 0.0040, "krem", r=0.0015, matrix=move(x, 0.1100, z) @ ON, kat=1)
    for k, name in enumerate(("kazak", "elbise", "yagmurluk", "pelerin")):
        minik_kiyafet(m, name, move(-0.1980 + 0.0790 * k, -0.0250, 0.5540) @ turn("Z", -34) @ Matrix.Scale(1.18, 4))
    # Şapkalar: bere, taç, çiçekli hasır
    for x in (-0.1870, -0.0820, 0.0200):
        m.lathe([(0.0240, 0.0), (0.0230, 0.0045), (0.0120, 0.0065), (0.0070, 0.0100), (0.0070, 0.0300)], "krem", segments=16, matrix=move(x, -0.0700, 0.2280))
    beanie = move(-0.1870, -0.0700, 0.2520)
    dilimli(m, [(0.0400, 0.0400, 0.0060, 0.04), (0.0410, 0.0410, 0.0160, 0.05), (0.0360, 0.0360, 0.0320, 0.06), (0.0230, 0.0230, 0.0440, 0.06), (0.0060, 0.0060, 0.0490, 0)], "seker", 12, 36, matrix=beanie)
    dilimli(m, [(0.0385, 0.0385, -0.0020, 0.04), (0.0450, 0.0450, 0.0, 0.05), (0.0460, 0.0460, 0.0080, 0.05), (0.0430, 0.0430, 0.0130, 0.04), (0.0380, 0.0380, 0.0120, 0.0)], "krem", 16, 48, matrix=beanie)
    m.ball(0.0145, (-0.1870, -0.0700, 0.3090), "krem", segments=12)
    crown = move(-0.0820, -0.0700, 0.2560) @ turn("X", 8)
    points = 5

    def tips(i, t):
        r, z, tall = ((0.0330, 0.0, 0.0), (0.0350, 0.0060, 0.0), (0.0365, 0.0140, 0.0), (0.0400, 0.0150, 1.0), (0.0375, 0.0150, 1.0), (0.0330, 0.0060, 0.0))[i]
        peak = 0.0290 * (1 - abs(2 * ((points * t) % 1.0) - 1)) ** 0.8
        return r * math.cos(2 * math.pi * t), r * math.sin(2 * math.pi * t), z + tall * peak

    kumas(m, tips, 5, 40, "limonata", matrix=crown)
    for k in range(points):
        a = 2 * math.pi * (k + 0.5) / points
        m.ball(0.0056, (0.0395 * math.cos(a), 0.0395 * math.sin(a), 0.0455), "limonata", segments=10, matrix=crown)
        if math.sin(a) < 0.3:
            m.ball(1.0, (0.0352 * math.cos(a), 0.0352 * math.sin(a), 0.0090), "seker", scale=(0.0040, 0.0040, 0.0048), segments=10, matrix=crown)
    straw = move(0.0200, -0.0700, 0.2560)
    m.lathe([(0, 0.0345), (0.0110, 0.0338), (0.0190, 0.0305), (0.0240, 0.0230), (0.0270, 0.0120), (0.0290, 0.0040), (0.0400, 0.0024), (0.0490, 0.0012), (0.0500, -0.0010), (0.0400, -0.0006), (0.0270, 0.0)], "krem", segments=28, matrix=straw)
    m.lathe([(0.0275, 0.0050), (0.0302, 0.0062), (0.0290, 0.0128), (0.0262, 0.0136)], "bebek_mavi", segments=28, matrix=straw)
    bloom = straw @ turn("Z", -16) @ move(0, -0.0290, 0.0100) @ turn("X", -10)
    for k in range(5):
        kubbe(m, 1.0, "seker", bloom @ turn("Y", 72 * k) @ move(0, 0, 0.0075), olcek=(0.0058, 0.0044, 0.0064), segments=10)
    kubbe(m, 1.0, "limonata", bloom, olcek=(0.0050, 0.0062, 0.0050), segments=10)
    # Işıklı boy aynası
    glass = move(0.1645, f + 0.0500, 0.0)
    line = kutu_cizgisi(-0.0690, 0.0690, 0.2440, 0.5760, 0.0660, 0.0260)
    pahli(m, [(x, -z) for x, z in line], 0.0, 0.0160, "krem", r=0.0065, matrix=glass @ turn("X", 90) @ Matrix.Diagonal((1, -1, 1, 1)), kat=2)
    inner = kutu_cizgisi(-0.0520, 0.0520, 0.2610, 0.5590, 0.0500, 0.0140)
    m._finish([m.bm.faces.new([m.bm.verts.new((x, -0.0172, z)) for x, z in inner])], "ayna", glass)
    edge = [Vector(p) for p in kutu_cizgisi(-0.0605, 0.0605, 0.2525, 0.5675, 0.0580, 0.0190)]
    edge = edge + edge[:1]
    lengths = [(q - p).length for p, q in zip(edge, edge[1:])]
    for k in range(18):
        goal, i = sum(lengths) * k / 18, 0
        while goal > lengths[i]:
            goal -= lengths[i]
            i += 1
        spot = edge[i].lerp(edge[i + 1], goal / max(lengths[i], 1e-9))
        ampul(m, glass @ move(spot.x, -0.0150, spot.y), 0.0058, 0.0070, 12)
    m.hull_box((w, d, h), (0, 0, h / 2))


def cikartma(m, cizgi, kalin, paint, matrix=None, pay=0.10, orta=(0, 0)):
    """Kumaşa dikilmiş düz süs: arkası çizilmez, kumaşın içinden bakınca görünmez."""
    (cx, cy), rings = orta, []
    for share, high in ((1.0, 0.25), (1.0 - pay * 0.3, 0.8), (1.0 - pay, 1.0)):
        rings.append([m.bm.verts.new((cx + (x - cx) * share, -kalin * high, cy + (y - cy) * share)) for x, y in cizgi])
    m._finish(m._stitch(rings, len(cizgi)) + [m.bm.faces.new(rings[-1])], paint, matrix)


@item(malzeme="yumusak", katman="sabit")
def cadir(m):
    """Oyun çadırı: dört direk, yıldızlı kumaş, kedi kulaklı kemerli giriş, yana bağlanmış perdeler, ışık dizisi, içinde minder."""
    base, top, high = 0.628, 0.088, 1.300
    long, lean = math.hypot(base - top, high), math.degrees(math.atan2(base - top, high))
    slope, en, dik = (base - top) / long, 0.330, 0.500
    half = lambda v: base - slope * v
    side = lambda k: turn("Z", 90 * k) @ move(0, -base, 0) @ turn("X", -lean)
    # Üç yan duvar: direkler arasında hafifçe içeri sarkan kumaş, dibinde açık renk bant
    rows = (0.004, 0.075, 0.090, 0.240, 0.420, 0.600, 0.790, 0.980, 1.170, long)
    for k in (1, 2, 3):
        def duvar(i, t):
            v = rows[i]
            return half(v) * (2 * t - 1), 0.050 * math.sin(math.pi * t) * math.sin(math.pi * min(1.0, v / long) ** 0.8), v
        kumas(m, duvar, len(rows) - 1, 12, lambda i: "kumas" if i == 0 else "renkli_mat", kapali=False, matrix=side(k))
    # Ön duvar: kemerli giriş
    corner = math.degrees(math.atan2(long - dik, top))
    angles = [0, 13, 26, 39, 52, 65, 76, corner, 90, 180 - corner, 104, 115, 128, 141, 154, 167, 180]
    arch = [(en, z) for z in (0.004, 0.170, 0.335)] + [(en * math.cos(math.radians(a)), dik + en * math.sin(math.radians(a))) for a in angles] + [(-en, z) for z in (0.335, 0.170, 0.004)]
    outer = [(half(z), z) for z in (0.004, 0.170, 0.335)]
    for a in angles:
        c, d = math.cos(math.radians(a)), math.sin(math.radians(a))
        r = half(dik) / (abs(c) + slope * d)
        r = (long - dik) / d if dik + r * d > long else r
        outer.append((r * c, dik + r * d))
    outer += [(-half(z), z) for z in (0.335, 0.170, 0.004)]
    front = side(0)

    def on(i, t):
        k, share = round(t * (len(arch) - 1)), i / 4
        (x0, z0), (x1, z1) = arch[k], outer[k]
        return x0 + (x1 - x0) * share, 0.018 * math.sin(math.pi * share), z0 + (z1 - z0) * share

    kumas(m, on, 4, len(arch) - 1, "renkli_mat", kapali=False, matrix=front)
    # Girişin tombul kenarı ve fırfırı
    path = [Vector(p) for p in arch]
    lengths = [(q - p).length for p, q in zip(path, path[1:])]
    waves = 26

    def ruffle(i, t):
        goal, k = t * sum(lengths), 0
        while k < len(lengths) - 1 and goal > lengths[k]:
            goal -= lengths[k]
            k += 1
        way = (path[k + 1] - path[k]).normalized()
        spot, share = path[k] + way * goal, (0.0, 0.55, 1.0)[i]
        return spot.x + way.y * 0.052 * share, -0.010 - 0.011 * share * (1 + math.cos(2 * math.pi * waves * t)), max(0.004, spot.y - way.x * 0.052 * share)

    kumas(m, ruffle, 2, waves * 6, "kumas", kapali=False, matrix=front)
    m.tube([(x, -0.008, z) for x, z in arch], 0.0170, "seker", sides=10, matrix=front)
    for s in (-1, 1):
        kedi_kulagi(m, 0.2050, 0.1750, "renkli_mat", "seker", front @ move(s * 0.2150, -0.0340, 0.7780) @ turn("Y", s * 27), kalin=0.30, adim=5)

        def drape(i, t, s=s):
            z, inner = ((0.822, 0.002), (0.770, 0.040), (0.690, 0.105), (0.590, 0.185), (0.490, 0.248), (0.400, 0.284), (0.330, 0.272), (0.200, 0.260), (0.030, 0.254))[i]
            rim = en if z < dik else math.sqrt(max(0.0, en ** 2 - (z - dik) ** 2))
            return s * (rim - (rim - inner) * t), 0.022 + 0.012 * math.cos(2 * math.pi * 5 * t), z

        kumas(m, drape, 8, 25, "kumas", kapali=False, matrix=front)
        minik_fiyonk(m, 0.1150, "seker", front @ move(s * 0.3000, -0.0100, 0.4000) @ turn("Y", s * 6), kat=3)
        # Ön direkler boyunca ve girişin üstünde ışıklar
        for v in (0.340, 0.480, 0.620, 0.760, 0.900):
            kubbe(m, 1.0, "isik", front @ move(s * (half(v) - 0.004), -0.0190, v), olcek=(0.0165, 0.0220, 0.0165), segments=14)
        m.tube([(s * (half(v) - (0.004 if s > 0 else 0.012)), -0.0182, v) for v in (0.300, 0.620, 0.940, 1.060)], 0.0030, "kumas", sides=6, matrix=front)
    for v, dip, count in ((1.060, 0.050, 6), (1.200, 0.034, 4)):
        swag = [(half(v) * u, v - dip * (1 - u * u)) for u in (2 * k / 14 - 1 for k in range(15))]
        # Direkler tepede çaprazlaşır: soldaki ipin önünde, sağdaki arkasında kalır; ip ikisine de bağlanır
        m.tube([(0.0100 - half(v), -0.0130, v - 0.0010)] + [(x, -0.0130, z) for x, z in swag[1:]] + [(half(v) + 0.0165, 0.0080, v + 0.0030)], 0.0030, "kumas", sides=6, matrix=front)
        for k in range(count):
            u = 2 * (k + 0.5) / count - 1
            m.ball(1.0, (half(v) * u, -0.0170, v - dip * (1 - u * u) - 0.0150), "isik", scale=(0.0150, 0.0150, 0.0185), segments=12, matrix=front)
    # Yıldızlar
    spots = [(-0.30, 0.21, 0.115, 10), (0.05, 0.30, 0.150, -8), (0.36, 0.19, 0.090, 16), (-0.17, 0.52, 0.100, -14), (0.20, 0.56, 0.120, 12), (-0.03, 0.80, 0.130, 6), (0.15, 0.98, 0.075, -10), (-0.10, 1.08, 0.085, 14)]
    for k in (1, 2, 3):
        pen = yapis(m, side(k), uzak=0.5)
        for x, z, size, turned in spots:
            cikartma(pen, yildiz_cizgisi(size, adim=2), 0.0050, "kumas", move(x if k != 2 else -x, 0, z) @ turn("Y", turned))
    pen = yapis(m, front, uzak=0.5)
    for x, z, size, turned in ((-0.470, 0.150, 0.080, 12), (0.475, 0.200, 0.070, -10), (0.410, 0.420, 0.045, 8), (-0.415, 0.400, 0.050, -14)):
        cikartma(pen, yildiz_cizgisi(size, adim=2), 0.0050, "kumas", move(x, 0, z) @ turn("Y", turned))
    # İçeride, girişin karşısında ay ve yıldızlar
    pen = yapis(m, Matrix(), uzak=0.0)
    moon = [(0.110 * math.cos(a), 0.110 * math.sin(a)) for a in (math.radians(50 + 260 * k / 20) for k in range(21))]
    moon += [(0.048 + 0.086 * math.cos(a), 0.086 * math.sin(a)) for a in (math.radians(282 - 204 * k / 14) for k in range(1, 14))]
    cikartma(pen, moon, 0.0040, "limonata", move(-0.060, 0, 0.560) @ turn("Y", -20), pay=0.03, orta=(-0.060, 0))
    for x, z, size, turned in ((0.130, 0.640, 0.080, 12), (0.190, 0.460, 0.060, -10), (0.040, 0.400, 0.050, 20), (-0.250, 0.420, 0.070, -16)):
        cikartma(pen, yildiz_cizgisi(size, adim=2), 0.0040, "limonata", move(x, 0, z) @ turn("Y", turned))
    # Direkler ve tepedeki kumaş yaka
    for k in range(4):
        u = Vector((math.cos(math.pi / 4 + math.pi / 2 * k), math.sin(math.pi / 4 + math.pi / 2 * k), 0)) * math.sqrt(2)
        across, tip = Vector((-u.y, u.x, 0)), base - (base - top) * 1.578 / high
        ends = [u * base, u * tip + across * 0.026 + Vector((0, 0, 1.578))]
        m.tube([ends[0].lerp(ends[1], 0.005), ends[1]], 0.0165, "ahsap_acik", sides=12)
        m.ball(0.0230, ends[1], "seker", segments=12)
    yaka = dikdortgen(0.200, 0.200, 0.030, 3)
    etek(m, yaka, 1.3350, 1.1900, "kumas", dalga=0.0110, boy=0.080, kat=3, acilma=0.0700, nokta=6)
    m._finish([m.bm.faces.new([m.bm.verts.new((x, y, 1.3350)) for x, y in yaka])], "kumas", None)
    m.tube([(x, y, 1.3280) for x, y in yaka], 0.0130, "seker", sides=12, closed=True)
    minik_fiyonk(m, 0.1900, "seker", move(0, -0.1120, 1.3150) @ turn("X", -14), kat=3)
    # Minder
    pahli(m, dikdortgen(1.020, 1.020, 0.110, 6), 0.0010, 0.0275, "pudra", r=0.0130, kat=3)
    floor = yapis(m, YUKARI, uzak=0.0600, ince=14)
    cikartma(floor, kalp_cizgisi(0.4600, 44), 0.0030, "kumas", move(0, 0, 0.0100), pay=0.04)
    for x, z, size in ((-0.36, 0.36, 0.120), (0.36, 0.36, 0.120), (-0.36, -0.36, 0.120), (0.36, -0.36, 0.120)):
        cikartma(floor, yildiz_cizgisi(size, adim=2), 0.0030, "kumas", move(x, 0, z))
    m.hull([(x * a, y * a, z) for a, z in ((0.510, 0.0), (0.505, 0.018), (0.490, 0.028)) for x in (-1, 1) for y in (-1, 1)])
    for k in (1, 2, 3):
        m.hull([side(k) @ Vector((x * a, y, v)) for a, v in ((base, 0.0), (top, long)) for x in (-1, 1) for y in (-0.012, 0.012)])
    for s in (-1, 1):
        m.hull([front @ Vector((s * x, y, v)) for x, v in ((base, 0.0), (en + 0.012, 0.0), (en + 0.012, dik), (half(0.800), 0.800)) for y in (-0.012, 0.012)])
    m.hull([front @ Vector((s * x, y, v)) for x, v in ((half(0.860), 0.860), (top, long)) for s in (-1, 1) for y in (-0.012, 0.012)])
    m.hull_box((0.170, 0.170, 0.060), (0, 0, 1.330))


@item(malzeme="ahsap", katman="sabit")
def calisma_masasi(m):
    """Gökkuşağı çalışma masası: arkasını buluttan buluta uzanan gökkuşağı tutar, altından geçilir. Üstü dümdüzdür."""
    w, d, h = 1.15, 0.55, 0.72
    pahli(m, dikdortgen(w, d, 0.065, 6), h - 0.0360, h, "ahsap_acik", r=0.0130, kat=3)
    m.box((w - 0.060, d - 0.070, 0.0500), (0, 0, h - 0.0570), "sut", radius=0.0120, steps=2)
    tarak(m, 0.6600, 0.0540, 11, 0.0080, "sut", move(-0.1900, -d / 2 + 0.0360, h - 0.0680))
    # Çekmeceler: bulut ayaklı dolap
    x0, wide = 0.3600, 0.3500
    m.box((wide, 0.4800, 0.5700), (x0, 0.0050, 0.3650), "pudra", radius=0.0240, steps=4)
    front = move(x0, 0.0050 - 0.2400, 0)
    for z, tall in ((0.5300, 0.1900), (0.2700, 0.2800)):
        kabart(m, wide - 0.0500, tall, 0.0480, 0.0170, "sut", front @ move(0, 0.0010, z), pay=0.018, kat=3, adim=5)
        kalp_kulp(m, front @ move(0, -0.0150, z + tall / 2 - 0.0650), 0.0620, "seker")
    low = yapis(m, front @ move(0, 0, 0.2150), uzak=0.3, ince=14)
    sisir(low, bulut_cizgisi(0.1500, 0.0820, 40), 0.0080, "bebek_mavi", kat=2, daralma=0.14)
    sisir(low, yildiz_cizgisi(0.0560, adim=3), 0.0110, "limonata", move(0.0620, 0, 0.0400) @ turn("Y", 14), kat=2, daralma=0.35, orta=(0, 0))
    for x in (-0.1250, 0.1250):
        for y in (-0.1750, 0.1750):
            dilimli(m, [(0.0340, 0.0340, 0.0010, 0.10), (0.0500, 0.0500, 0.0130, 0.13), (0.0520, 0.0520, 0.0320, 0.13), (0.0440, 0.0440, 0.0560, 0.12), (0.0330, 0.0330, 0.0820, 0.08)], "sut", 6, 30, matrix=move(x0 + x, y + 0.0050, 0))
    # Sol ön ayak; arkayı gökkuşağı tutar
    leg = move(-0.5180, -0.2150, 0)
    m.loft([(0.0300, 0.0300, 0.0300), (0.0310, 0.0310, 0.2500), (0.0360, 0.0360, 0.4800), (0.0400, 0.0400, 0.6500)], "sut", segments=18, matrix=leg)
    dilimli(m, [(0.0340, 0.0340, 0.0010, 0.10), (0.0500, 0.0500, 0.0130, 0.13), (0.0520, 0.0520, 0.0320, 0.13), (0.0420, 0.0420, 0.0560, 0.12), (0.0240, 0.0240, 0.0660, 0.08)], "bebek_mavi", 6, 30, matrix=leg)
    # Gökkuşağı: tepesi masanın kuşağına değer
    middle, rise, back = -0.1950, 0.3060, 0.2150
    for r, paint in ((0.3150, "seker"), (0.2760, "limonata"), (0.2370, "bebek_mavi")):
        path = [(middle + r, back, 0.0500)] + [(middle + x, back, rise + z) for x, _, z in arc(r, 0, 180, 18)] + [(middle - r, back, 0.0500)]
        m.tube(path, 0.0205, paint, sides=12)
    for s in (-1, 1):
        cloud = move(middle + s * 0.2750, back, 0.0620) @ ON
        pahli(m, bulut_cizgisi(0.1920, 0.1180, 40), -0.0350, 0.0370, "sut", r=0.0300, matrix=cloud, kat=4)
        m.hull_box((0.1250, 0.0500, rise), (middle + s * 0.2760, back, rise / 2))
        for a in (0, 45):
            m.hull([(middle + s * r * math.cos(math.radians(a + b)), back + y, rise + r * math.sin(math.radians(a + b))) for r in (0.2160, 0.3360) for b in (0, 22.5, 45) for y in (-0.0210, 0.0210)])
    m.hull_box((w, d, 0.0850), (0, 0, h - 0.0425))
    m.hull_box((wide, 0.4900, 0.6400), (x0, 0.0020, 0.3200))
    m.hull_box((0.0720, 0.0720, 0.6400), (-0.5180, -0.2150, 0.3200))


@item(malzeme="yumusak", katman="sabit", tirmala=True)
def oyuncu_koltugu(m):
    """Kedi koltuk: sırtlığı kulaklı, kolçakları pati, arkasında kıvrık kuyruk; beş tekerlekli ayak üstünde."""
    seat = 0.4500
    for k in range(5):
        spoke = turn("Z", 90 + 72 * k)
        m.tube(*topuz([(0.0200, 0, 0.0900), (0.1200, 0, 0.0820), (0.1800, 0, 0.0730), (0.2240, 0, 0.0650)], [0.0300, 0.0262, 0.0230, 0.0206]), "sut", sides=14, matrix=spoke)
        m.lathe([(0, -0.0150), (0.0200, -0.0150), (0.0270, -0.0090), (0.0285, 0.0), (0.0270, 0.0090), (0.0200, 0.0150), (0, 0.0150)], "seker", segments=16, matrix=spoke @ move(0.2260, 0, 0.0290) @ turn("X", 90))
    m.lathe([(0, 0.0560), (0.0440, 0.0580), (0.0540, 0.0780), (0.0480, 0.1080), (0.0300, 0.1200), (0.0280, 0.1900), (0.0320, 0.1950), (0.0320, 0.2100), (0.0230, 0.2150), (0.0230, 0.3000), (0.1100, 0.3280), (0.1100, 0.3400)], "sut", segments=24)
    # Oturak
    outline = dikdortgen(0.4900, 0.4700, 0.1300, 7)
    kesit(m, outline, [(0.0700, 0.3230), (0.0300, 0.3260), (0.0080, 0.3400), (0.0, 0.3650), (0.0, 0.3980), (0.0070, 0.4220), (0.0230, 0.4390), (0.0480, 0.4470), (0.0900, seat)], "pelus_pembe", matrix=move(0, -0.0150, 0))
    m.tube([(x * 1.002, y * 1.002 - 0.0150, 0.3820) for x, y in outline], 0.0080, "sut", closed=True)
    pad = yapis(m, YUKARI, uzak=0.7, ince=14)
    cikartma(pad, kalp_cizgisi(0.2100, 40), 0.0030, "pelus_beyaz", move(0, 0, -0.0250), pay=0.05)
    # Sırtlık
    back = move(0, 0.1850, 0.4300) @ turn("X", -7)
    shape = yuvarla([(-0.1750, 0.0), (0.1750, 0.0), (0.2200, 0.1600), (0.2200, 0.4000), (0.1500, 0.5000), (-0.1500, 0.5000), (-0.2200, 0.4000), (-0.2200, 0.1600)], 0.40, 4)
    tombul(m, shape, 0.0500, "pelus_pembe", back, kat=4, daralma=0.20, orta=(0, 0.2500))
    inner = [(x * 0.70, 0.2500 + (z - 0.2500) * 0.72) for x, z in shape]
    sisir(m, inner, 0.0260, "pelus_beyaz", back @ move(0, -0.0480, 0), kat=3, daralma=0.16, orta=(0, 0.2500))
    front = yapis(m, back, uzak=0.4, ince=16)
    pillow = back @ move(0, -0.0720, 0.1200)
    tombul(m, kalp_cizgisi(0.1900, 44), 0.0300, "seker", pillow, kat=3, daralma=0.42)
    minik_fiyonk(m, 0.1200, "seker", back @ move(0, -0.0720, 0.3750), kat=3)
    for s in (-1, 1):
        kedi_kulagi(m, 0.1700, 0.1250, "pelus_pembe", "seker", back @ move(s * 0.1330, 0, 0.4640) @ turn("Y", s * 18), kalin=0.36, adim=5)
        # Kolçak: ucu pati
        m.tube(curve([(s * 0.2050, 0.0450, 0.3700), (s * 0.2450, 0.0450, 0.4000), (s * 0.2520, 0.0420, 0.5000), (s * 0.2480, 0.0300, 0.6000)], 3), 0.0170, "sut", sides=12)
        arm = move(s * 0.2440, 0.0150, 0.6180)
        m.puff((0.0700, 0.2700, 0.0560), (0, 0, 0), "pelus_pembe", square=(0.80, 0.60), segments=22, matrix=arm)
        for x in (-0.0200, 0, 0.0200):
            m.ball(1.0, (x, -0.1240 - (0.0080 if x == 0 else 0.0), 0.0020), "pelus_beyaz", scale=(0.0125, 0.0160, 0.0175), segments=12, matrix=arm)
    # Kuyruk ve arkadaki pati izi
    tail = curve([(0, 0.2300, 0.4700), (0.0100, 0.2600, 0.4500), (0.0350, 0.2700, 0.4900), (0.0500, 0.2640, 0.5700), (0.0250, 0.2620, 0.6300), (-0.0200, 0.2640, 0.6250), (-0.0300, 0.2660, 0.5900)], 4)
    m.tube(tail, [0.0200 + 0.0040 * math.sin(math.pi * k / (len(tail) - 1)) for k in range(len(tail) - 1)] + [0.0120], "pelus_pembe", sides=12)
    m.ball(0.0225, tail[-1], "pelus_beyaz", segments=14)
    m.hull_rings([(0.255, 0.0), (0.255, 0.058), (0.050, 0.110)], sides=10)
    m.hull_box((0.0700, 0.0700, 0.2300), (0, 0, 0.2150))
    m.hull([(x * a, y * b - 0.0150, z) for a, b, z in ((0.200, 0.190, 0.325), (0.243, 0.233, 0.375), (0.215, 0.205, seat)) for x in (-1, 1) for y in (-1, 1)])
    m.hull([back @ Vector((x, y, z)) for x, z in ((-0.175, 0), (0.175, 0), (0.218, 0.16), (0.218, 0.40), (0.15, 0.50), (-0.15, 0.50), (-0.218, 0.40), (-0.218, 0.16)) for y in (-0.060, 0.045)])
    for s in (-1, 1):
        m.hull_box((0.0640, 0.2700, 0.0500), (s * 0.2440, 0.0120, 0.6190))


def oyuklu_levha(m, dis, ic, kalin, paint, matrix=None, r=0.006, orta=(0, 0)):
    """Ortasında kalp gibi bir oyuk olan levha: iki yüzü, dış kenarı ve oyuğun duvarı. dis çizgisi oyuğun ortasından bakınca tek parça görünmelidir."""
    (cx, cz), count = orta, len(ic)
    loop, lines = [], list(zip(dis, dis[1:] + dis[:1]))
    for x, z in ic:
        way = Vector((x - cx, z - cz)).normalized()
        best = None
        for (x0, z0), (x1, z1) in lines:
            ax, az, bx, bz = x0 - cx, z0 - cz, x1 - x0, z1 - z0
            cross = way.x * bz - way.y * bx
            if abs(cross) < 1e-12:
                continue
            reach, share = (ax * bz - az * bx) / cross, (ax * way.y - az * way.x) / cross
            if reach > 0 and -1e-6 <= share <= 1 + 1e-6 and (best is None or reach < best):
                best = reach
        loop.append((cx + way.x * best, cz + way.y * best))
    shrink = lambda line, out: [(cx + (x - cx) * (1 + out / max(math.hypot(x - cx, z - cz), 1e-9)), cz + (z - cz) * (1 + out / max(math.hypot(x - cx, z - cz), 1e-9))) for x, z in line]
    half = kalin / 2
    rows = [(ic, -half + r), (shrink(ic, r * 0.3), -half + r * 0.3), (shrink(ic, r), -half), (shrink(loop, -r), -half), (shrink(loop, -r * 0.3), -half + r * 0.3), (loop, -half + r),
            (loop, half - r), (shrink(loop, -r * 0.3), half - r * 0.3), (shrink(loop, -r), half), (shrink(ic, r), half), (shrink(ic, r * 0.3), half - r * 0.3), (ic, half - r)]
    rings = [[m.bm.verts.new((x, y, z)) for x, z in line] for line, y in rows]
    m._finish(m._stitch(rings + rings[:1], count), paint, matrix)


@item(malzeme="ahsap", katman="sabit")
def pelus_rafi(m):
    """Peluş tribünü: iki basamak, yanlarında kalp oyuk, basamak önlerinde renkli bayraklar. Basamak üstleri 0.12 ve 0.30."""
    w = 1.10
    for y0, y1, z in ((-0.1700, 0.0060, 0.1200), (-0.0040, 0.1700, 0.3000)):
        pahli(m, dikdortgen(w - 0.0500, y1 - y0, 0.0120, 2), z - 0.0240, z, "pudra", r=0.0090, matrix=move(0, (y0 + y1) / 2, 0), kat=3)
    m.box((w - 0.0500, 0.0140, 0.1040), (0, -0.1530, 0.0530), "vanilya", radius=0.0030, steps=1)
    m.box((w - 0.0500, 0.0140, 0.1700), (0, 0.0130, 0.1950), "vanilya", radius=0.0030, steps=1)
    m.box((w - 0.0500, 0.0100, 0.2700), (0, 0.1580, 0.1450), "vanilya", radius=0.0030, steps=1)
    heart = [(x + 0.0830, z + 0.1650) for x, z in kalp_cizgisi(0.0950, 44)]
    for s in (-1, 1):
        panel = move(s * (w / 2 - 0.0150), 0, 0) @ turn("Z", 90)
        oyuklu_levha(m, kutu_cizgisi(-0.0040, 0.1720, 0.0010, 0.2995, 0.0480, 0.0110), heart, 0.0300, "sut", panel, r=0.0090, orta=(0.0830, 0.1700))
        pahli(m, kutu_cizgisi(-0.1720, 0.0420, 0.0010, 0.1220, 0.0400, 0.0110, 5), -0.0138, 0.0138, "sut", r=0.0090, matrix=panel @ ON, kat=3)
    # Bayrak ipleri
    colors = ("seker", "limonata", "bebek_mavi", "sut")
    for y, z, tall in ((-0.1600, 0.0880, 0.0420), (0.0060, 0.2660, 0.0560)):
        swags, each = 4, (w - 0.1000) / 4
        line = [(-(w - 0.1000) / 2 + each * (k + u), z - 0.0140 * 4 * u * (1 - u)) for k in range(swags) for u in (0, 0.2, 0.4, 0.6, 0.8)] + [((w - 0.1000) / 2, z)]
        m.tube([(x, y - 0.0020, high) for x, high in line], 0.0026, "sut", sides=6)
        for k in range(swags * 3):
            u = (k % 3 + 0.5) / 3
            x, high = -(w - 0.1000) / 2 + each * (k // 3 + u), z - 0.0140 * 4 * u * (1 - u)
            flag = yuvarla([(-0.0260, 0.0), (0.0, -tall), (0.0260, 0.0)], 0.16, 2)
            sisir(m, flag, 0.0034, colors[k % 4], move(x, y - 0.0012, high), kat=1, daralma=0.08, orta=(0, -tall * 0.35))
        for k in range(1, swags):
            minik_kalp(m, 0.0240, 0.0060, "seker", move(-(w - 0.1000) / 2 + each * k, y - 0.0030, z))
    m.hull_box((w, 0.1750, 0.1200), (0, -0.0825, 0.0600))
    m.hull_box((w, 0.1720, 0.3000), (0, 0.0840, 0.1500))


# --- Peluşlar -------------------------------------------------------------------------------------------------------------

def pelus_bas(m, renk, en=0.0750, derin=0.0620, alt=0.0600, boy=0.1100, matrix=None, segments=22, yanak=1.0):
    """Peluş başı: yanakları dolgun, tepesi yuvarlak lokum. en ve derin yarı ölçüdür."""
    rows = [(0.52, 0.52, 0.012), (0.82 * yanak, 0.82, 0.105), (0.99 * yanak, 0.98, 0.290), (1.00, 1.00, 0.460), (0.93, 0.94, 0.650), (0.75, 0.77, 0.825), (0.45, 0.47, 0.950), (0, 0, 1.0)]
    m.loft(yumusak([(a * en, b * derin, alt + boy * z) for a, b, z in rows], 2), renk, segments=segments, matrix=matrix)


def pelus_govde(m, renk, en=0.0530, derin=0.0490, boy=0.0800, segments=18):
    """Oturan küçük göbekli gövde; tabanı z = 0'da."""
    rows = [(0, 0, 0.0005), (0.68, 0.68, 0.0010), (0.93, 0.93, 0.120), (1.00, 1.00, 0.340), (0.93, 0.94, 0.600), (0.76, 0.78, 0.820), (0.56, 0.58, 1.0)]
    m.loft(yumusak([(a * en, b * derin, max(0.0005, boy * z)) for a, b, z in rows], 2), renk, segments=segments)


def pelus_kol(m, renk, x, y, z, boy, en, egim, one=0.0):
    """Gövdeye dikilmiş kol: aşağı sarkan tombul damla; egim yana, one öne açılmasıdır."""
    rows = [(0.0, 0.08), (0.70, 0.0), (0.94, -0.15), (1.03, -0.36), (1.06, -0.58), (1.01, -0.74), (0.85, -0.87), (0.52, -0.965), (0.0, -1.0)]
    m.loft([(en * a, en * a, boy * h) for a, h in rows], renk, segments=14, matrix=move(x, y, z) @ turn("Y", -egim) @ turn("X", -one))


def topuz(yol, kalin, acilar=(28, 54, 74, 87)):
    """Borunun son ucunu yarım topla kapatır: (yol, kalınlıklar) döndürür. acilar kapağın halkalarıdır."""
    last, way, r = Vector(yol[-1]), (Vector(yol[-1]) - Vector(yol[-2])).normalized(), kalin[-1]
    ends = [math.radians(a) for a in acilar]
    return [*yol, *(tuple(last + way * r * math.sin(a)) for a in ends)], [*kalin, *(r * math.cos(a) for a in ends)]


def pelus_ayak(m, renk, taban, x, y, r, donus=0, parmak=True):
    """Tabanı öne bakan ayak: yastıkçık ve üç parmak izi."""
    foot = move(x, y, r * 0.98) @ turn("Z", donus)
    m.ball(1.0, (0, 0, 0), renk, scale=(r, r * 1.12, r), segments=14, matrix=foot)
    kubbe(m, 1.0, taban, foot @ move(0, -r * 0.94, -r * 0.16), olcek=(r * 0.46, r * 0.26, r * 0.38), segments=12)
    if parmak:
        for a in (-42, 0, 42):
            kubbe(m, 1.0, taban, foot @ move(r * 0.60 * math.sin(math.radians(a)), -r * 0.86, r * 0.62 * math.cos(math.radians(a)) - r * 0.06), olcek=(r * 0.17, r * 0.26, r * 0.17), segments=10)


def pelus_goz(m, yer, boy):
    """Işıltılı boncuk göz; boy yarı yüksekliğidir. m bir yapis() kalemi olabilir."""
    kubbe(m, 1.0, "goz_siyah", yer, olcek=(boy * 0.77, boy * 0.29, boy), segments=16)
    kubbe(m, 1.0, "pelus_beyaz", yer @ move(-boy * 0.23, -boy * 0.23, boy * 0.41), olcek=(boy * 0.32, boy * 0.12, boy * 0.37), segments=10)
    kubbe(m, 1.0, "pelus_beyaz", yer @ move(boy * 0.29, -boy * 0.23, -boy * 0.41), olcek=(boy * 0.155, boy * 0.10, boy * 0.175), segments=10)


def pelus_carpisma(m, govde=(0.0500, 0.0), bas=(0.0740, 0.1150, 0.0560)):
    """Gövde ve baş: iki dışbükey parça. bas (yarı en, orta yükseklik, yarı boy)."""
    r, y = govde
    m.hull([(r * a * math.cos(t), y + r * a * math.sin(t) * 0.95, z) for a, z in ((0.80, 0.0), (1.05, 0.024), (0.82, 0.074)) for t in (math.pi / 5 * k for k in range(10))])
    en, z, boy = bas
    m.hull([(en * a * math.cos(t), en * a * math.sin(t) * 0.83, z + boy * b) for a, b in ((0.55, -0.98), (0.97, -0.40), (0.97, 0.20), (0.55, 0.90)) for t in (math.pi / 5 * k for k in range(10))])


SADE = {"sut": "pelus_beyaz"}


@item(kutle=0.2, malzeme="yumusak", tasinir=True)
def pelus_tavsan(m):
    """Bir kulağı dik, öteki düşmüş tavşan; göbeğinde dikişli kalp yama, boynunda fiyonk."""
    pelus_govde(m, "pelus_beyaz")
    pelus_bas(m, "pelus_beyaz", alt=0.0580, boy=0.1060)
    for s in (-1, 1):
        pelus_ayak(m, "pelus_beyaz", "pelus_pembe", s * 0.0340, -0.0420, 0.0215, donus=s * 14)
        pelus_kol(m, "pelus_beyaz", s * 0.0370, -0.0200, 0.0660, 0.0400, 0.0125, s * 30, one=18)
    tavsan_kulagi(m, 0.0350, 0.0780, "pelus_beyaz", "pelus_pembe", move(-0.0330, 0.0060, 0.1500) @ turn("Y", -12), kalin=0.50, nokta=20)
    # Düşen kulak: ortasından öne kıvrılır, ucu aşağı sarkar
    place = move(0.0350, 0.0060, 0.1500) @ turn("Y", 16)

    def dusuk(p):
        y, z, steps = 0.0, 0.0, 24
        angle = lambda u: math.radians(158) * max(0.0, min(1.0, (u - 0.0300) / 0.0260)) ** 1.2
        for k in range(steps):
            a = angle(max(p.z, 0.0) * (k + 0.5) / steps)
            y, z = y - math.sin(a) * max(p.z, 0.0) / steps, z + math.cos(a) * max(p.z, 0.0) / steps
        a = angle(p.z)
        return place @ Vector((p.x, y + p.y * math.cos(a), z + min(p.z, 0.0) + p.y * math.sin(a)))

    ear = [(0.0070, 0.0060, -0.0070), (0.0108, 0.0080, 0.0060), (0.0132, 0.0092, 0.0240), (0.0146, 0.0096, 0.0430), (0.0172, 0.0092, 0.0600), (0.0160, 0.0082, 0.0760), (0.0098, 0.0060, 0.0870), (0, 0, 0.0920)]
    Kalem(m, dusuk).loft(yumusak(ear, 2), "pelus_beyaz", segments=16)
    face = yapis(m, move(0, 0, 0.1010), uzak=0.3, ince=16, boya=SADE)
    surat(face, 0.1000, "mutlu", move(0, 0, 0), adim=6, parca=16)
    kubbe(m, 1.0, "yanak", move(0, -0.0600, 0.1015), olcek=(0.0058, 0.0050, 0.0042), segments=12)
    belly = yapis(m, move(0, 0, 0.0330), uzak=0.3, ince=12)
    yama(belly, kalp_cizgisi(0.0400, 28), 0.0020, "pelus_pembe", move(0, 0, 0.0040), kat=2)
    minik_fiyonk(m, 0.0460, "yanak", move(0, -0.0480, 0.0680) @ turn("X", -14), kat=3)
    m.ball(0.0175, (0, 0.0500, 0.0250), "pelus_beyaz", segments=11)
    pelus_carpisma(m, bas=(0.0740, 0.1120, 0.0540))


@item(kutle=0.2, malzeme="yumusak", tasinir=True)
def pelus_kurbaga(m):
    """Taçlı kurbağa: gözleri tepesinde, ağzı kulaktan kulağa, bacakları iki yana açık."""
    pelus_govde(m, "pelus_nane", en=0.0560, derin=0.0500)
    pelus_bas(m, "pelus_nane", en=0.0840, derin=0.0620, alt=0.0580, boy=0.0880, yanak=1.03)
    for s in (-1, 1):
        m.ball(1.0, (s * 0.0430, -0.0100, 0.1390), "pelus_nane", scale=(0.0250, 0.0240, 0.0260), segments=16)
        # Yana açık bacak, ucunda üç yuvarlak parmak
        m.tube(*topuz(curve([(s * 0.0300, -0.0100, 0.0230), (s * 0.0560, -0.0260, 0.0200), (s * 0.0660, -0.0520, 0.0150)], 3), [0.0190, 0.0190, 0.0182, 0.0172, 0.0162, 0.0152, 0.0142], (36, 64, 86)), "pelus_nane", sides=12)
        for a in (-38, 0, 38):
            toe = move(s * 0.0680, -0.0560, 0.0120) @ turn("Z", s * 18 + a)
            m.ball(1.0, (0, -0.0130, 0), "pelus_nane", scale=(0.0088, 0.0112, 0.0100), segments=10, matrix=toe)
        pelus_kol(m, "pelus_nane", s * 0.0390, -0.0180, 0.0660, 0.0420, 0.0120, s * 26, one=30)
        eye = move(s * 0.0430, -0.0325, 0.1420)
        kubbe(m, 1.0, "goz_siyah", eye, olcek=(0.0105, 0.0052, 0.0130), segments=18)
        kubbe(m, 1.0, "pelus_beyaz", eye @ move(-0.0030, -0.0040, 0.0050), olcek=(0.0040, 0.0020, 0.0046), segments=10)
        kubbe(m, 1.0, "pelus_beyaz", eye @ move(0.0038, -0.0036, -0.0050), olcek=(0.0021, 0.0018, 0.0023), segments=10)
    face = yapis(m, move(0, 0, 0.1040), uzak=0.3, ince=16)
    cizik(face, [(0.0400 * math.cos(a), 0.0060 + 0.0200 * math.sin(a)) for a in (math.pi + math.pi * k / 12 for k in range(13))], 0.0016, "goz_siyah", sides=6)
    for s in (-1, 1):
        kubbe(face, 1.0, "yanak", move(s * 0.0520, 0, 0.0020), olcek=(0.0105, 0.0016, 0.0068), segments=14)
        kubbe(face, 1.0, "goz_siyah", move(s * 0.0060, 0, 0.0190), olcek=(0.0013, 0.0010, 0.0019), segments=10)
    belly = yapis(m, move(0, 0, 0.0320), uzak=0.3, ince=12)
    line = [(x, z) for x, z in oval(0.0660, 0.0560, 26)]
    yama(belly, line, 0.0024, "pelus_beyaz", kat=2)
    dikis(yapis(m, move(0, 0, 0.0320), uzak=0.3, ince=12), [(x * 0.80, z * 0.80) for x, z in line] + [(line[0][0] * 0.80, line[0][1] * 0.80)], 0.0090, 0.0008, "yanak", ara=1.0)
    crown = move(0, 0.0020, 0.1410) @ turn("X", 6)

    def tips(i, t):
        r, z, tall = ((0.0170, 0.0, 0.0), (0.0185, 0.0040, 0.0), (0.0190, 0.0100, 0.0), (0.0205, 0.0110, 1.0), (0.0180, 0.0110, 1.0), (0.0160, 0.0040, 0.0))[i]
        return r * math.cos(2 * math.pi * t), r * math.sin(2 * math.pi * t), z + tall * 0.0135 * (1 - abs(2 * ((5 * t) % 1.0) - 1)) ** 0.8

    kumas(m, tips, 5, 30, "pelus_sari", matrix=crown)
    for k in range(5):
        a = 2 * math.pi * (k + 0.5) / 5
        m.ball(0.0030, (0.0195 * math.cos(a), 0.0195 * math.sin(a), 0.0255), "pelus_sari", segments=8, matrix=crown)
    pelus_carpisma(m, govde=(0.0560, 0.0), bas=(0.0820, 0.1080, 0.0560))


@item(kutle=0.2, malzeme="yumusak", tasinir=True)
def pelus_penguen(m):
    """Atkılı yavru penguen: yüzü beyaz kalp, kanatları iki yana açık, ayakları öne uzanmış."""
    pelus_govde(m, "pelus_mavi", en=0.0580, derin=0.0520, boy=0.0840)
    pelus_bas(m, "pelus_mavi", en=0.0730, derin=0.0640, alt=0.0580, boy=0.1120)
    front = yapis(m, move(0, 0, 0.1060), uzak=0.3, ince=14)
    yama(front, [(x * 1.02, z) for x, z in kalp_cizgisi(0.1160, 40)], 0.0024, "pelus_beyaz", move(0, 0, -0.0030), kat=5)
    belly = yapis(m, move(0, 0, 0.0350), uzak=0.3, ince=14)
    yama(belly, oval(0.0800, 0.0640, 26), 0.0026, "pelus_beyaz", move(0, 0, -0.0010), kat=3)
    face = yapis(m, move(0, 0, 0.1040), uzak=0.3, ince=16, boya=SADE)
    for s in (-1, 1):
        look = move(s * 0.0270, 0, 0.0060)
        pelus_goz(face, look, 0.0098)
        kubbe(face, 1.0, "yanak", move(s * 0.0372, 0, -0.0072), olcek=(0.0076, 0.0014, 0.0050), segments=14)
        # Kanat ve ayak
        pelus_kol(m, "pelus_mavi", s * 0.0440, -0.0020, 0.0660, 0.0520, 0.0135, s * 52, one=6)
        foot = move(s * 0.0270, -0.0520, 0.0100) @ turn("Z", s * 16)
        m.ball(1.0, (0, 0, 0), "pelus_sari", scale=(0.0165, 0.0200, 0.0095), segments=14, matrix=foot)
        for a in (-34, 0, 34):
            m.ball(1.0, (0, -0.0165, -0.0010), "pelus_sari", scale=(0.0066, 0.0100, 0.0084), segments=10, matrix=foot @ turn("Z", a))
    m.loft([(0.0, 0.0, -0.0080), (0.0070, 0.0050, -0.0050), (0.0105, 0.0070, 0.0010), (0.0100, 0.0066, 0.0050), (0, 0, 0.0075)], "pelus_sari", segments=16, matrix=move(0, -0.0665, 0.1030) @ turn("X", 76))
    # Tepede üç tel tüy
    for a, tall in ((-26, 0.0200), (0, 0.0260), (26, 0.0200)):
        m.tube([(0, 0, -0.0040), (0, 0, tall * 0.55), (0.0006, 0.0022, tall * 0.86), (0.0010, 0.0040, tall)], [0.0058, 0.0048, 0.0030, 0.0006], "pelus_mavi", sides=10, matrix=move(0, 0.0020, 0.1680) @ turn("Y", a))
    # Atkı
    neck = [(0.0590 * math.cos(a), 0.0540 * math.sin(a), 0.0665 + 0.0030 * math.sin(a)) for a in (2 * math.pi * k / 24 for k in range(24))]
    m.tube(neck, 0.0095, "yanak", sides=10, closed=True)
    knot = move(0.0290, -0.0520, 0.0610) @ turn("Y", -10) @ turn("X", -8)
    m.ball(1.0, (0, -0.0020, 0.0020), "yanak", scale=(0.0120, 0.0100, 0.0110), segments=14, matrix=knot)
    pahli(m, dikdortgen(0.0190, 0.0420, 0.0050, 3), -0.0030, 0.0036, "yanak", r=0.0028, matrix=knot @ move(0, -0.0040, -0.0230) @ ON, kat=2)
    for x in (-0.0062, 0.0, 0.0062):
        m.ball(1.0, (x, -0.0040, -0.0450), "pelus_beyaz", scale=(0.0036, 0.0034, 0.0056), segments=8, matrix=knot)
    pelus_carpisma(m, govde=(0.0560, 0.0), bas=(0.0730, 0.1140, 0.0560))


@item(kutle=0.2, malzeme="yumusak", tasinir=True)
def pelus_civciv(m):
    """Yumurtadan yeni çıkmış civciv: yarım kabuğun içinde oturur, başında kabuktan bere."""
    shell = 26
    zig = lambda t: 0.0070 * (1 - 2 * abs(2 * ((9 * t) % 1.0) - 1))

    def kabuk(i, t):
        r, z, w = ((0.0, 0.0010, 0), (0.0300, 0.0012, 0), (0.0480, 0.0080, 0), (0.0600, 0.0220, 0), (0.0655, 0.0400, 0.4), (0.0668, 0.0560, 1), (0.0650, 0.0562, 1), (0.0600, 0.0530, 1), (0.0560, 0.0440, 0))[i]
        return max(r, 0.0002) * math.cos(2 * math.pi * t), max(r, 0.0002) * math.sin(2 * math.pi * t), z + w * zig(t)

    kumas(m, kabuk, 8, 54, "pelus_beyaz")
    pelus_bas(m, "pelus_sari", en=0.0740, derin=0.0660, alt=0.0300, boy=0.1420, segments=shell)
    face = yapis(m, move(0, 0, 0.1120), uzak=0.3, ince=16, boya=SADE)
    for s in (-1, 1):
        look = move(s * 0.0280, 0, 0.0030)
        pelus_goz(face, look, 0.0100)
        kubbe(face, 1.0, "yanak", move(s * 0.0440, 0, -0.0100), olcek=(0.0088, 0.0014, 0.0056), segments=12)
        # Kanat: kabuğun kenarına konmuş
        m.loft(yumusak([(0, 0, 0.0040), (0.0100, 0.0080, 0.0), (0.0150, 0.0100, -0.0140), (0.0125, 0.0090, -0.0280), (0, 0, -0.0360)], 2), "pelus_sari", segments=14, matrix=move(s * 0.0680, -0.0160, 0.0860) @ turn("Z", s * 24) @ turn("Y", -s * 30))
    for z, lean in ((0.0030, 0), (-0.0030, 0)):
        m.loft([(0.0, 0.0, -0.0040), (0.0078, 0.0040, -0.0030), (0.0088, 0.0044, 0.0060), (0.0050, 0.0030, 0.0125), (0, 0, 0.0145)], "turuncu", segments=14, matrix=move(0, -0.0640, 0.1070 + z) @ turn("X", 82 if z > 0 else 100))
    # Kabuk bere ve altından çıkan perçem
    cap = move(0.0060, 0.0040, 0.1580) @ turn("Y", 14) @ turn("X", 6) @ Matrix.Diagonal((1.15, 1.13, 1.04, 1.0))

    def bere(i, t):
        r, z, w = ((0.0445, -0.0080, 1), (0.0480, -0.0082, 1), (0.0476, 0.0005, 0.3), (0.0452, 0.0074, 0), (0.0405, 0.0134, 0), (0.0338, 0.0186, 0), (0.0252, 0.0228, 0), (0.0156, 0.0256, 0), (0.0070, 0.0269, 0), (0.0002, 0.0273, 0))[i]
        low = w * 0.95 * zig(t * 7 / 9)
        r += 0.62 * low + 0.0006 * w
        return r * math.cos(2 * math.pi * t), r * math.sin(2 * math.pi * t), z - low

    kumas(m, bere, 9, 42, "pelus_beyaz", matrix=cap)
    curl = yapis(m, move(0, 0, 0.1420), uzak=0.3, ince=16)
    for x, lean in ((-0.0080, 24), (0.0, 4), (0.0080, -18)):
        curl.ball(1.0, (0, -0.0010, 0), "pelus_sari", scale=(0.0046, 0.0050, 0.0100), segments=16, matrix=move(x, 0, 0) @ turn("Y", lean))
    pelus_carpisma(m, govde=(0.0640, 0.0), bas=(0.0730, 0.1160, 0.0660))


@item(kutle=0.2, malzeme="yumusak", tasinir=True)
def pelus_ahtapot(m):
    """Sekiz tombul kollu ahtapot: şaşkın ağızlı, başında fiyonk, alnında yara bandı."""
    pelus_bas(m, "pelus_lila", en=0.0760, derin=0.0700, alt=0.0300, boy=0.1350, segments=28)
    yer = lambda x, y, z, a: turn("Z", a) @ move(x, y, z) @ turn("Z", 90)
    for k in range(8):
        a = 22.5 + 45 * k
        arm = turn("Z", a)
        lift = 0.0080 if k % 2 else 0.0
        path = curve([(0.0340, 0, 0.0380), (0.0690, 0, 0.0172), (0.0880, 0, 0.0215), (0.0935, 0, 0.0370 + lift / 2), (0.0840, 0, 0.0470 + lift)], 2)
        m.tube(*topuz(path, [0.0188, 0.0182, 0.0170, 0.0165, 0.0152, 0.0138, 0.0124, 0.0112, 0.0102], (42, 78)), "pelus_lila", sides=12, matrix=arm)
        # Kıvrılan ucun dışına bakan vantuzlar
        for spot, r, lean in (((0.1052, 0, 0.0243), 0.0056, 20), ((0.1056, 0, 0.0395 + lift / 2), 0.0044, -10)):
            kubbe(m, 1.0, "pelus_pembe", yer(*spot, a) @ turn("X", lean), olcek=(r, 0.0036, r), segments=8)
    face = yapis(m, move(0, 0, 0.0930), uzak=0.3, ince=16, boya=SADE)
    surat(face, 0.1040, "saskin", move(0, 0, 0), adim=7, parca=16)
    # Yara bandı
    tape = yapis(m, move(0.0360, 0, 0.1380) @ turn("Y", 28), uzak=0.3, ince=12)
    yama(tape, dikdortgen(0.0340, 0.0120, 0.0056, 3), 0.0018, "pelus_pembe", kat=4)
    for x in (-0.0030, 0.0030):
        for z in (-0.0024, 0.0024):
            kubbe(tape, 1.0, "pelus_beyaz", move(x, -0.0016, z), olcek=(0.0010, 0.0006, 0.0010), segments=8)
    minik_fiyonk(m, 0.0520, "yanak", move(-0.0300, -0.0250, 0.1560) @ turn("Y", -24) @ turn("X", -34), kat=2)
    pelus_carpisma(m, govde=(0.0920, 0.0), bas=(0.0750, 0.1100, 0.0560))


@item(kutle=0.2, malzeme="yumusak", tasinir=True)
def pelus_panda(m):
    """Bambu yaprağına sarılmış uykucu panda; göz halkaları damla biçimli."""
    pelus_govde(m, "pelus_beyaz", en=0.0560, derin=0.0510)
    pelus_bas(m, "pelus_beyaz", en=0.0780, derin=0.0630, alt=0.0580, boy=0.1040)
    for s in (-1, 1):
        ear = move(s * 0.0540, 0.0060, 0.1500) @ turn("Y", s * 34)
        oyuk(m, [(0.0220 * math.cos(a), 0.0100 + 0.0210 * math.sin(a)) for a in (2 * math.pi * k / 18 for k in range(18))], (0, 0.0100), 0.0180, "siyah", "yanak", ear)
        pelus_ayak(m, "siyah", "yanak", s * 0.0360, -0.0430, 0.0220, donus=s * 14)
        # Bambuyu tutan kollar
        arm = topuz(curve([(s * 0.0400, -0.0080, 0.0660), (s * 0.0500, -0.0300, 0.0560), (s * 0.0350, -0.0550, 0.0520), (s * 0.0190, -0.0620, 0.0535)], 3), [0.0150, 0.0152, 0.0150, 0.0145, 0.0140, 0.0136, 0.0133, 0.0131, 0.0130, 0.0128])
        m.tube(*arm, "siyah", sides=12)
    pen = yapis(m, move(0, 0, 0.1060), uzak=0.3, ince=16)
    for s in (-1, 1):
        yama(pen, [(x * 0.0290, z * 0.0350) for x, z in ((0.5 * math.cos(a) * (1.0 + 0.16 * math.sin(a)), 0.5 * math.sin(a)) for a in (2 * math.pi * k / 20 for k in range(20)))], 0.0014, "siyah", move(s * 0.0290, 0, 0.0030) @ turn("Y", -s * 26), kat=2)
    face = yapis(m, move(0, 0, 0.1060), uzak=0.3, ince=16)
    for s in (-1, 1):
        cizik(face, [(s * 0.0270 + 0.0078 * math.cos(a), 0.0070 - 0.0066 * math.sin(a)) for a in (math.pi * k / 7 for k in range(8))], 0.0013, "pelus_beyaz", sides=6)
        kubbe(face, 1.0, "yanak", move(s * 0.0450, 0, -0.0160), olcek=(0.0086, 0.0014, 0.0056), segments=12)
        cizik(face, [(s * 0.0046 - 0.0046 * math.cos(a), -0.0130 - 0.0042 * math.sin(a)) for a in (math.pi * k / 6 for k in range(7))], 0.0011, "siyah", sides=8)
    kubbe(m, 1.0, "siyah", move(0, -0.0600, 0.0985), olcek=(0.0062, 0.0052, 0.0044), segments=12)
    # Bambu
    stalk = move(0, -0.0740, 0.0580) @ turn("Y", 64)
    m.lathe([(0, -0.0440), (0.0040, -0.0434), (0.0056, -0.0410), (0.0056, 0.0470), (0.0040, 0.0494), (0, 0.0500)], "yaprak_acik", segments=12, matrix=stalk)
    for z in (-0.0310, 0.0020, 0.0350):
        m.lathe([(0.0050, -0.0030), (0.0070, 0.0), (0.0050, 0.0030)], "yaprak_acik", segments=12, matrix=stalk @ move(0, 0, z))
    leaf = [(0, 0, 0), (0.0034, 0.0014, 0.0030), (0.0070, 0.0024, 0.0100), (0.0086, 0.0029, 0.0180), (0.0078, 0.0026, 0.0270), (0.0048, 0.0018, 0.0360), (0.0018, 0.0008, 0.0420), (0, 0, 0.0440)]
    for z, lean, big in ((0.0470, -16, 1.0), (0.0460, 36, 0.92), (0.0060, 58, 0.80)):
        m.loft([(a * big, b * big, c * big) for a, b, c in leaf], "yaprak_acik", segments=8, matrix=stalk @ move(0, 0, z) @ turn("Y", lean))
    m.ball(0.0130, (0, 0.0500, 0.0240), "pelus_beyaz", segments=10)
    pelus_carpisma(m, govde=(0.0560, 0.0), bas=(0.0770, 0.1110, 0.0530))


# --- Masa üstü, duvar ve müzik kutusu -------------------------------------------------------------------------------------

def tuslar(m, yerler, alt, ust, derin, paint):
    """Klavye tuşları: (x, y, en, renk) listesi; her tuş tepesi daralan beş yüzlü küçük kutu."""
    faces, colors = [], []
    for x, y, en, renk in yerler:
        low = [m.bm.verts.new((x + sx * en / 2, y + sy * derin / 2, alt)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        high = [m.bm.verts.new((x + sx * (en / 2 - 0.0020), y + sy * (derin / 2 - 0.0020), ust)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        made = m._stitch([low, high], 4) + [m.bm.faces.new(high)]
        faces, colors = faces + made, colors + [renk] * len(made)
    m._finish(faces, paint, None)
    for face, renk in zip(faces, colors):
        face.material_index = m.slot(renk)


@item(malzeme="plastik", katman="sabit")
def laptop(m):
    """Açık dizüstü: pastel tuşlar, arkasında kalp ve bulut çıkartmalar. Ekran camı arkaya 15 derece yatıktır; yazısını oyun koyar."""
    w, d = 0.3400, 0.2100
    body = move(0, -0.0250, 0)
    pahli(m, dikdortgen(w, d, 0.0240, 6), 0.0020, 0.0195, "pudra", r=0.0072, matrix=body, kat=3)
    for x in (-0.1400, 0.1400):
        for y in (-0.0800, 0.0800):
            m.lathe([(0.0090, 0.0), (0.0090, 0.0035)], "sut", segments=12, matrix=body @ move(x, y, 0))
    pahli(m, dikdortgen(0.3040, 0.1080, 0.0070, 3), 0.0150, 0.0206, "sut", r=0.0008, matrix=body @ move(0, 0.0420, 0), kat=1)
    keys, step, tall = [], 0.0225, 0.0198
    for row in range(5):
        y = -0.0250 + 0.0420 + tall * (2 - row)
        if row == 4:
            layout = [(0.0290, "bebek_mavi"), (0.0205, "sut"), (0.0290, "bebek_mavi"), (0.1105, "seker"), (0.0290, "bebek_mavi"), (0.0205, "sut"), (0.0205, "sut"), (0.0205, "bebek_mavi")]
        else:
            layout = [(0.0205, "seker" if (k + row) % 5 == 0 else "bebek_mavi" if (k + row) % 5 == 2 else "sut") for k in range(13)]
        x = -(sum(en for en, _ in layout) + (len(layout) - 1) * (step - 0.0205)) / 2
        for en, renk in layout:
            keys.append((x + en / 2, y, en, renk))
            x += en + step - 0.0205
    tuslar(m, keys, 0.0204, 0.0228, 0.0178, "sut")
    pahli(m, dikdortgen(0.0900, 0.0560, 0.0100, 4), 0.0150, 0.0206, "sut", r=0.0008, matrix=body @ move(0, -0.0560, 0), kat=1)
    pen = yapis(m, move(0.1330, -0.1000, 0) @ YUKARI, uzak=0.2)
    minik_kalp(pen, 0.0180, 0.0012, "seker")
    # Menteşe ve kapak
    lid = move(0, 0.0780, 0.0170) @ turn("X", -15)
    m.tube([(-0.1150, 0.0760, 0.0170), (0.1150, 0.0760, 0.0170)], 0.0062, "sut", sides=12)
    pahli(m, [(x, z + 0.1080) for x, z in dikdortgen(w, 0.2140, 0.0240, 6)], -0.0010, 0.0100, "pudra", r=0.0048, matrix=lid @ ON, kat=3)
    pahli(m, [(x, z + 0.1130) for x, z in dikdortgen(0.3060, 0.1960, 0.0120, 4)], 0.0060, 0.0111, "sut", r=0.0008, matrix=lid @ ON, kat=1)
    m._finish([m.bm.faces.new([m.bm.verts.new((x, -0.0123, z + 0.1130)) for x, z in ((-0.1450, -0.0900), (0.1450, -0.0900), (0.1450, 0.0900), (-0.1450, 0.0900))])], "cam_koyu", lid)
    minik_kalp(m, 0.0090, 0.0020, "seker", lid @ move(0, -0.0096, 0.2130))
    back = yapis(m, lid @ move(0, 0, 0.1130) @ turn("Z", 180), uzak=0.1, ince=14)
    sisir(back, kalp_cizgisi(0.0820, 40), 0.0060, "seker", kat=3, daralma=0.40)
    sisir(back, bulut_cizgisi(0.0560, 0.0310, 32), 0.0030, "sut", move(-0.1120, 0, -0.0640), kat=2, daralma=0.12)
    sisir(back, yildiz_cizgisi(0.0320, adim=3), 0.0030, "bebek_mavi", move(0.1220, 0, 0.0660) @ turn("Y", 14), kat=2, daralma=0.30, orta=(0, 0))
    sisir(back, yildiz_cizgisi(0.0200, adim=2), 0.0026, "sut", move(0.0980, 0, 0.0420) @ turn("Y", -12), kat=1, daralma=0.20, orta=(0, 0))
    m.hull_box((w, d, 0.0200), (0, -0.0250, 0.0120))
    m.hull_box((w, 0.0110, 0.2140), (0, -0.0045, 0.1080), matrix=lid)


@item(malzeme="kagit", katman="sabit")
def tuval(m):
    """Yere serilen tuval: ince pastel çerçeve, köşelerinde kalpler. İç 1.00 x 0.70 yüzey düz ve boştur; resmi oyun çizer."""
    outer = lambda inset, z: [(x, y, z) for x, y in dikdortgen(1.1000 - 2 * inset, 0.8000 - 2 * inset, 0.0440 - inset, 7)]
    inner = lambda out, z: [(x, y, z) for x, y in dikdortgen(1.0000 + 2 * out, 0.7000 + 2 * out, 0.0010 + out, 7)]
    loops = [outer(0.0040, 0.0005), outer(0.0, 0.0050), outer(0.0, 0.0120), outer(0.0030, 0.0180), outer(0.0100, 0.0215), inner(0.0100, 0.0215), inner(0.0030, 0.0195), inner(0.0, 0.0160)]
    halkalar(m, loops, lambda i: "sut" if i == 7 else "pudra")
    pen = yapis(m, YUKARI, uzak=0.1, ince=12)
    for x in (-1, 1):
        for y in (-1, 1):
            minik_kalp(m, 0.0290, 0.0032, "seker", move(x * 0.5190, y * 0.3690, 0.0208) @ YUKARI @ turn("Y", x * 45 if y > 0 else x * 135))
        for k in range(-3, 4):
            cikartma(pen, oval(0.0130, 0.0130, 14), 0.0014, "sut", move(x * 0.5250, 0, k * 0.0880), pay=0.20)
    for y in (-1, 1):
        for k in range(-5, 6):
            cikartma(pen, oval(0.0130, 0.0130, 14), 0.0014, "sut", move(k * 0.0870, 0, y * 0.3750), pay=0.20)
    m.hull_box((1.1000, 0.8000, 0.0180), (0, 0, 0.0090))


@item(malzeme="ahsap", katman="sabit")
def muzik_kutusu(m):
    """Açık kapaklı müzik kutusu: kapağının içi yıldızlı gökyüzü, içi kadife, ortasında balerinin döndüğü yuva (tepesi z 0.075)."""
    line = []
    for sx, sy, r, start in ((1, 1, 0.0120, 0), (-1, 1, 0.0120, 1), (-1, -1, 0.0460, 2), (1, -1, 0.0460, 3)):
        line += [(sx * (0.0970 - r) + r * math.cos(a), sy * (0.0590 - r) + r * math.sin(a)) for a in (math.pi / 2 * (start + k / 7) for k in range(8))]
    walls = [(0.0060, 0.0040), (0.0010, 0.0060), (0.0, 0.0110), (0.0, 0.0610), (-0.0030, 0.0640), (-0.0030, 0.0690), (0.0, 0.0720), (0.0050, 0.0730), (0.0100, 0.0720), (0.0110, 0.0680), (0.0110, 0.0645)]
    kesit(m, line, walls, lambda i: "limonata" if 3 <= i <= 8 else "seker" if i >= 9 else "pudra")
    # Kadife düğmeler ve yuva
    m.lathe([(0.0300, 0.0635), (0.0290, 0.0660), (0.0240, 0.0670), (0.0235, 0.0735), (0.0220, 0.0750), (0, 0.0750)], "limonata", segments=32)
    for k in range(10):
        a = 2 * math.pi * (k + 0.5) / 10
        kubbe(m, 1.0, "sut", move(0.0340 * math.cos(a), 0.0340 * math.sin(a), 0.0646) @ YUKARI, olcek=(0.0036, 0.0036, 0.0036), segments=10)
    for x, y in ((-0.0640, 0.0200), (-0.0640, -0.0160), (0.0640, 0.0200), (0.0640, -0.0160)):
        minik_kalp(yapis(m, move(x, y, 0) @ YUKARI, uzak=0.09), 0.0160, 0.0016, "sut")
    # Ayaklar, dantel, notalar
    for x in (-0.0760, 0.0760):
        for y in (-0.0400, 0.0460):
            m.ball(1.0, (x, y, 0.0060), "limonata", scale=(0.0095, 0.0095, 0.0060), segments=12)
    lace = Kalem(m, lambda p: Vector((*_cevrede(line, p.x), p.z)) + Vector((*_disari(line, p.x), 0)) * -p.y, ince=10)
    total = _uzunluk(line)
    teeth = 32
    edge = [(0.0, 0.0610)] + [(total * (k + (1 - math.cos(math.pi * i / 8)) / 2) / teeth, 0.0565 - 0.0085 * math.sin(math.pi * i / 8)) for k in range(teeth) for i in range(8)] + [(total, 0.0565), (total, 0.0610)]
    rows = [[lace.bm.verts.new((x, y, z)) for x, z in edge[1:-1]] for y in (-0.0002, -0.0016)]
    top = [lace.bm.verts.new((x, -0.0016, 0.0612)) for x, _ in edge[1:-1]]
    faces = [lace.bm.faces.new((low[k], low[k + 1], high[k + 1], high[k])) for low, high in ((rows[0], rows[1]), (rows[1], top)) for k in range(len(top) - 1)]
    lace._finish(faces, "sut", None)
    for x, z, size, lean in ((-0.0420, 0.0320, 1.0, -8), (0.0440, 0.0330, 0.9, 10)):
        pen = yapis(m, move(x, 0, z) @ turn("Y", lean) @ Matrix.Scale(size, 4), uzak=0.3, ince=12)
        for a in (-0.0085, 0.0085):
            sisir(pen, [(a - 0.0024 + 0.0050 * math.cos(t) + 0.0012 * math.sin(t), -0.0090 + 0.0036 * math.sin(t)) for t in (2 * math.pi * k / 16 for k in range(16))], 0.0030, "seker", kat=2, daralma=0.40)
            cizik(pen, [(a + 0.0020, -0.0080), (a + 0.0020, 0.0100)], 0.0011, "seker", sides=8)
        cizik(pen, [(-0.0065, 0.0095), (0.0105, 0.0095)], 0.0024, "seker", sides=8)
    minik_fiyonk(m, 0.0400, "seker", move(0, -0.0590, 0.0350), kat=3)
    # Kurma kolunun yuvası
    m.lathe([(0.0120, 0.0), (0.0120, 0.0016), (0.0095, 0.0034), (0.0040, 0.0036), (0.0035, 0.0010)], "limonata", segments=20, matrix=move(0.0964, 0, 0.0600) @ turn("Y", 90))
    # Kapak: dışı bombeli, içi gökyüzü
    lid = move(0, 0.0600, 0.0720) @ turn("X", -14)
    door = [(x, 0.0590 - y) for x, y in line][::-1]
    rows = [(0.0200, 0.0110), (0.0110, 0.0090), (0.0040, 0.0040), (0.0, -0.0020), (0.0, -0.0100), (0.0030, -0.0130), (0.0070, -0.0130), (0.0095, -0.0105), (0.0100, -0.0040)]
    kesit(m, door, [(inset, -y) for inset, y in rows], lambda i: "lavanta" if i >= 7 else "limonata" if i in (4, 5, 6) else "pudra", matrix=lid @ ON)
    sky = yapis(m, lid @ move(0, -0.0050, 0.0590), uzak=0.004, ince=10)
    moon = [(0.0170 * math.cos(a), 0.0170 * math.sin(a)) for a in (math.radians(50 + 260 * k / 18) for k in range(19))]
    moon += [(0.0074 + 0.0133 * math.cos(a), 0.0133 * math.sin(a)) for a in (math.radians(282 - 204 * k / 12) for k in range(1, 12))]
    cikartma(sky, moon, 0.0024, "limonata", move(-0.0480, 0, 0.0190) @ turn("Y", -18), pay=0.04, orta=(-0.0090, 0))
    for x, z, size, turned in ((0.0520, 0.0240, 0.0200, 10), (0.0240, 0.0330, 0.0100, -12), (-0.0160, 0.0290, 0.0130, 16), (0.0680, -0.0020, 0.0110, -8), (-0.0700, -0.0100, 0.0120, 12), (-0.0420, -0.0220, 0.0150, -14), (0.0420, -0.0200, 0.0130, 18), (0.0100, 0.0080, 0.0090, 0)):
        cikartma(sky, yildiz_cizgisi(size, adim=2), 0.0018, "limonata", move(x, 0, z) @ turn("Y", turned), pay=0.12)
    m.hull([(x, y, z) for x, y in line[::3] for z in (0.0, 0.0700)])
    m.hull([lid @ Vector((x, y, z)) for x, z in door[::3] for y in (-0.0130, 0.0110)])


def _uzunluk(line):
    return sum(math.dist(p, q) for p, q in zip(line, line[1:] + line[:1]))


def _cevrede(line, yol):
    """Kapalı (x, y) çizgisi üstünde yol kadar ilerideki nokta."""
    for p, q in zip(line, line[1:] + line[:1]):
        long = math.dist(p, q)
        if yol <= long + 1e-9:
            return p[0] + (q[0] - p[0]) * yol / max(long, 1e-9), p[1] + (q[1] - p[1]) * yol / max(long, 1e-9)
        yol -= long
    return line[0]


def _disari(line, yol, pay=0.0015):
    """Kapalı (x, y) çizgisinin oradaki dış normali."""
    total = _uzunluk(line)
    (x0, y0), (x1, y1) = _cevrede(line, (yol - pay) % total), _cevrede(line, (yol + pay) % total)
    long = math.hypot(x1 - x0, y1 - y0) or 1.0
    return (y1 - y0) / long, (x0 - x1) / long


@item(malzeme="plastik", katman="kapi")
def balerin_kedi(m):
    """Müzik kutusunun balerini: tek ayak ucunda, kolları başının üstünde, tulumlu ve fiyonklu kedi. Başlangıç ayağının altıdır."""
    m.tube(curve([(0, 0, 0.0004), (0, 0, 0.0100), (0.0004, 0, 0.0240), (0.0020, 0, 0.0400)], 3), [0.0022, 0.0030, 0.0036, 0.0038, 0.0038, 0.0038, 0.0040, 0.0044, 0.0048, 0.0052], lambda c, n: "seker" if c.z < 0.0110 else "sut", sides=12)
    bent = curve([(-0.0020, 0, 0.0412), (-0.0110, -0.0036, 0.0408), (-0.0176, -0.0056, 0.0388), (-0.0196, -0.0060, 0.0350), (-0.0166, -0.0056, 0.0314), (-0.0108, -0.0048, 0.0276), (-0.0034, -0.0040, 0.0230)], 3)
    boru(m, bent, [0.0050, 0.0050, 0.0049, 0.0048, 0.0047, 0.0046, 0.0045, 0.0044, 0.0044, 0.0043, 0.0043, 0.0042, 0.0041, 0.0040, 0.0038, 0.0036, 0.0033, 0.0028, 0.0014], lambda i: "seker" if i >= 13 else "sut", sides=10, wide=(0, 1, 0))
    # Tulumlu gövde, yaka, bel fiyongu
    m.loft(yumusak([(0, 0, 0.0350), (0.0072, 0.0066, 0.0366), (0.0098, 0.0088, 0.0420), (0.0090, 0.0078, 0.0500), (0.0084, 0.0072, 0.0570), (0.0060, 0.0056, 0.0630)], 2), "seker", segments=16)
    dilimli(m, [(0.0060, 0.0056, 0.0576, 0.0), (0.0116, 0.0104, 0.0548, 0.16), (0.0118, 0.0106, 0.0562, 0.16), (0.0060, 0.0056, 0.0600, 0.0)], "sut", 10, 40)
    minik_fiyonk(m, 0.0190, "bebek_mavi", move(0, 0.0074, 0.0490) @ turn("Z", 180), kat=2)
    # Baş
    head = [(0, 0, 0.0600), (0.0118, 0.0104, 0.0606), (0.0178, 0.0150, 0.0650), (0.0202, 0.0168, 0.0730), (0.0194, 0.0162, 0.0810), (0.0142, 0.0122, 0.0876), (0, 0, 0.0896)]
    m.loft(yumusak(head, 2), "sut", segments=22)
    for s in (-1, 1):
        kedi_kulagi(m, 0.0145, 0.0135, "sut", "seker", move(s * 0.0118, 0, 0.0838) @ turn("Y", s * 24), kalin=0.42, adim=2)
        # Baş üstünde birleşen kollar
        m.tube(curve([(s * 0.0070, 0, 0.0570), (s * 0.0190, -0.0010, 0.0620), (s * 0.0262, -0.0010, 0.0780), (s * 0.0220, -0.0010, 0.0950), (s * 0.0052, -0.0010, 0.1060)], 3), [0.0032, 0.0033, 0.0033, 0.0033, 0.0033, 0.0032, 0.0032, 0.0031, 0.0031, 0.0031, 0.0031, 0.0030, 0.0028], "sut", sides=10)
        m.ball(0.0042, (s * 0.0058, -0.0010, 0.1057), "sut", scale=(1.05, 0.95, 0.90), segments=10)
    face = yapis(m, move(0, 0, 0.0735), uzak=0.2, ince=16)
    surat(face, 0.0310, "uykulu", adim=5, parca=12)
    kubbe(m, 1.0, "seker", move(0, -0.0162, 0.0736), olcek=(0.0014, 0.0012, 0.0011), segments=10)
    minik_fiyonk(m, 0.0170, "bebek_mavi", move(0.0080, -0.0060, 0.0888) @ turn("Y", 16) @ turn("X", -34), kat=2)
    # Kuyruk
    m.tube(curve([(0, 0.0070, 0.0420), (0.0020, 0.0170, 0.0400), (0.0060, 0.0240, 0.0480), (0.0060, 0.0230, 0.0600), (0.0010, 0.0240, 0.0660)], 2), [0.0028, 0.0031, 0.0031, 0.0031, 0.0030, 0.0029, 0.0028, 0.0025, 0.0010], "sut", sides=10)
    m.hull_rings([(0.0080, 0.0), (0.0200, 0.0400), (0.0240, 0.0750), (0.0100, 0.1080)], sides=10)


@item(malzeme="metal", katman="kapi")
def muzik_kolu(m):
    """Müzik kutusunun kurma kolu: X ekseninde döner (başlangıç), ucundaki tutamak kalptir."""
    m.tube([(-0.0040, 0, 0), (0.0100, 0, 0)], 0.0046, "pirinc", sides=14)
    m.lathe([(0, 0.0080), (0.0075, 0.0080, 0.001), (0.0082, 0.0110, 0.0015), (0.0060, 0.0145, 0.002), (0, 0.0155)], "pirinc", segments=18, matrix=turn("Y", 90))
    m.tube(curve([(0.0110, 0, -0.0060), (0.0118, 0, 0.0060), (0.0130, 0, 0.0170), (0.0170, 0, 0.0250), (0.0240, 0, 0.0270), (0.0290, 0, 0.0270)], 3), [0.0040] + [0.0036] * 14 + [0.0034], "pirinc", sides=12, flat=0.9)
    m.ball(0.0048, (0.0110, 0, -0.0070), "pirinc", segments=12)
    tombul(m, kalp_cizgisi(0.0270, 44), 0.0075, "seker", move(0.0355, 0, 0.0270), kat=4, daralma=0.42)
    m.hull_box((0.0560, 0.0140, 0.0460), (0.0230, 0, 0.0140))


@item(malzeme="plastik", katman="sabit")
def yildiz_asili(m):
    """Tavandan sarkan parlak yıldız: iki yüzü bombeli, gülen yüzlü, ipi boncuklu. Başlangıç yıldızın ortası, ip tepesinden 0.45 m."""
    line = yildiz_cizgisi(0.1720, ic=0.62, pay=0.46, adim=8)
    tombul(m, line, 0.0190, "neon_sari", kat=5, daralma=0.42)
    face = yapis(m, move(0, 0, -0.0010), uzak=0.2, ince=18)
    surat(face, 0.0940, "gulen", adim=9, parca=18)
    top = max(z for _, z in line)
    m.tube([(0, 0, top - 0.0050), (0, 0, top + 0.4500)], 0.0014, "sut", sides=6)
    for z, r, paint in ((top + 0.0040, 0.0060, "sut"), (top + 0.0140, 0.0050, "yanak"), (top + 0.0225, 0.0042, "sut")):
        m.ball(r, (0, 0, z), paint, segments=12)
    minik_fiyonk(m, 0.0480, "yanak", move(0, -0.0085, top + 0.0030) @ turn("X", -24), kat=3)
    m.hull([(x * 0.94, y, z * 0.94) for x, z in line[::3] for y in (-0.0120, 0.0120)])


@item(kutle=0.6, malzeme="plastik", isik=True)
def ay_lamba(m):
    """Uyuyan hilal gece lambası: buluta oturmuş, başında ponponlu uyku şapkası."""
    for x, y, en, derin, boy in ((0.0, 0.0, 0.0700, 0.0540, 0.0660), (-0.0720, -0.0020, 0.0420, 0.0420, 0.0480), (0.0740, 0.0020, 0.0400, 0.0400, 0.0440), (-0.0380, -0.0280, 0.0380, 0.0300, 0.0400), (0.0340, -0.0300, 0.0400, 0.0290, 0.0380),
                                 (0.0360, 0.0260, 0.0400, 0.0320, 0.0520), (-0.0380, 0.0280, 0.0380, 0.0300, 0.0460)):
        kubbe(m, 1.0, "sut", move(x, y, 0.0002) @ YUKARI, olcek=(en, boy, derin), segments=18, aci=90)
    middle, tip = Vector((0.0180, 0, 0.1560)), (0.0, 0.004, 0.013, 0.028, 0.050)
    path, radii = [], []
    for t in (*tip, *(0.080 + 0.028 * k for k in range(31)), *(1 - t for t in reversed(tip))):
        a = math.radians(64 + 240 * t)
        path.append(middle + Vector((math.cos(a), 0, math.sin(a))) * 0.0660)
        radii.append(0.0005 + 0.0480 * math.sin(math.pi * min(t, 1 - t)) ** 0.68)
    m.tube(path, radii, "isik", sides=20, flat=0.86, wide=(1, 0, 0))
    face = yapis(m, move(-0.0480, 0, 0.1500) @ turn("Y", -10), uzak=0.3, ince=18)
    surat(face, 0.0720, "uykulu", adim=9, parca=18)
    # Uyku şapkası: ucu kıvrılıp yana düşer
    cap = curve([(0.0060, 0, 0.2090), (0.0280, 0, 0.2280), (0.0560, 0, 0.2400), (0.0840, 0, 0.2320), (0.0980, 0, 0.2080), (0.1010, 0, 0.1880)], 4)
    m.tube(cap, [0.0290 * (1 - k / (len(cap) - 1)) ** 0.75 + 0.0040 for k in range(len(cap))], "lavanta", sides=16, flat=0.92, wide=(0, 1, 0))
    along = (Vector(cap[1]) - Vector(cap[0])).normalized()
    rim = Matrix.Translation(cap[0]) @ along.to_track_quat("Z", "Y").to_matrix().to_4x4()
    dilimli(m, [(0.0270, 0.0270, -0.0090, 0.02), (0.0360, 0.0345, -0.0070, 0.05), (0.0385, 0.0370, 0.0, 0.05), (0.0360, 0.0345, 0.0075, 0.05), (0.0270, 0.0270, 0.0100, 0.02)], "sut", 16, 48, matrix=rim)
    ponpon(m, 0.0110, tuple(Vector(cap[-1]) + Vector((0.0005, 0, -0.0080))), "sut", segments=10, yonler=((1, -1, 0.6), (1.4, -0.4, -0.8), (0.2, -1.6, -0.6), (-1, -1, 0.4), (-1.3, 0.2, -0.8), (0.6, 1.2, -0.6)))
    pen = yapis(m, move(0.0340, 0, 0.0170), uzak=0.3, ince=12)
    sisir(pen, yildiz_cizgisi(0.0300, adim=3), 0.0040, "lavanta", turn("Y", 12), kat=2, daralma=0.35, orta=(0, 0))
    m.hull([(x, y, z) for x, z in ((-0.100, 0.0), (0.100, 0.0), (-0.106, 0.036), (0.106, 0.036), (-0.050, 0.082), (0.052, 0.080)) for y in (-0.050, 0.050)])
    m.hull([(0.0180 + 0.1140 * math.cos(a) * (1.0 if math.cos(a) < 0 else 0.55), y, 0.1560 + 0.1080 * math.sin(a)) for a in (2 * math.pi * k / 14 for k in range(14)) for y in (-0.030, 0.030)])


@item(kutle=0.2, malzeme="plastik", tasinir=True)
def kulaklik(m):
    """Kedi kulaklı kulaklık: tombul yastıkları üstünde durur, yanlarında pati izi var."""
    for s in (-1, 1):
        cup = move(s * 0.0700, 0, 0.0420) @ turn("Y", s * 90)
        shell = [(0, 0.0250), (0.0200, 0.0245), (0.0300, 0.0215), (0.0385, 0.0130), (0.0410, 0.0030), (0.0395, -0.0030), (0.0340, -0.0050)]
        m.lathe(shell, "pudra", segments=30, matrix=cup)
        m.lathe([(0.0335, -0.0020), (0.0388, -0.0036), (0.0413, -0.0080), (0.0413, -0.0135), (0.0390, -0.0186), (0.0340, -0.0218), (0.0278, -0.0222), (0.0215, -0.0196), (0.0176, -0.0140), (0, -0.0120)], "sut", segments=28, matrix=cup)
        print_ = move(s * 0.0930, 0, 0.0400) @ turn("Z", s * 90)
        kubbe(m, 1.0, "seker", print_ @ move(0, 0, -0.0040), olcek=(0.0125, 0.0060, 0.0098), segments=18)
        for x, z, tall in ((-0.0150, 0.0060, 0.0052), (-0.0056, 0.0128, 0.0060), (0.0056, 0.0128, 0.0060), (0.0150, 0.0060, 0.0052)):
            kubbe(m, 1.0, "seker", print_ @ move(x, 0, z) @ turn("Y", x * 1400), olcek=(0.0042, 0.0050, tall), segments=12)
        m.tube(curve([(s * 0.0800, 0, 0.0600), (s * 0.0900, 0, 0.0850), (s * 0.0890, 0, 0.1050)], 3), [0.0080, 0.0080, 0.0080, 0.0078, 0.0074, 0.0066, 0.0050], "sut", sides=12, flat=0.8, wide=(0, 1, 0))
        kedi_kulagi(m, 0.0560, 0.0480, "pudra", "seker", move(s * 0.0480, 0, 0.1560) @ turn("Y", s * 26), kalin=0.36, adim=4)
    band = [(0.0890 * math.cos(a), 0, 0.0900 + 0.0830 * math.sin(a)) for a in (math.pi * k / 24 for k in range(25))]
    m.tube(band, [0.0090 + 0.0035 * math.sin(math.pi * k / 24) for k in range(25)], "pudra", sides=14, wide=(0, 1, 0), flat=0.75)
    pad = [(0.0790 * math.cos(a), 0, 0.0900 + 0.0730 * math.sin(a)) for a in (math.radians(38 + 104 * k / 14) for k in range(15))]
    m.tube(pad, [0.0050] + [0.0110] * 13 + [0.0050], "seker", sides=12, wide=(0, 1, 0), flat=0.7)
    for s in (-1, 1):
        m.hull_rings([(0.0400, -0.0200), (0.0410, 0.0020), (0.0260, 0.0240)], sides=12, matrix=move(s * 0.0700, 0, 0.0420) @ turn("Y", s * 90))
    m.hull([(x, y, z) for x, z in ((-0.086, 0.105), (0.086, 0.105), (-0.060, 0.155), (0.060, 0.155), (-0.020, 0.176), (0.020, 0.176)) for y in (-0.010, 0.010)])


@item(kutle=0.12, malzeme="cam", tasinir=True)
def cep_telefonu(m):
    """Sırtüstü duran telefon: tavşan kulaklı kılıf, yıldız uçlu boncuk askı. Ekranı düzdür."""
    pahli(m, dikdortgen(0.0750, 0.1500, 0.0130, 5), 0.0002, 0.0084, "pudra", r=0.0036, kat=3)
    pahli(m, dikdortgen(0.0670, 0.1420, 0.0095, 4), 0.0060, 0.0095, "sut", r=0.0008, kat=1)
    m._finish([m.bm.faces.new([m.bm.verts.new((x, y + 0.0030, 0.0106)) for x, y in dikdortgen(0.0600, 0.1240, 0.0060, 4)])], "cam_koyu", None)
    for s in (-1, 1):
        ear = move(s * 0.0170, 0.0700, 0.0046) @ turn("Z", -s * 9) @ YUKARI
        tavsan_kulagi(m, 0.0190, 0.0460, "pudra", "seker", ear, kalin=0.44, nokta=18)
    minik_kalp(m, 0.0080, 0.0012, "seker", move(0, -0.0655, 0.0096) @ YUKARI)
    # Askı
    strap = curve([(0.0330, -0.0700, 0.0040), (0.0420, -0.0800, 0.0045), (0.0500, -0.0760, 0.0045), (0.0540, -0.0640, 0.0045), (0.0520, -0.0500, 0.0045)], 3)
    for k, point in enumerate(strap[1:]):
        m.ball(0.0036, (point[0], point[1], 0.0037), ("sut", "seker", "limonata")[k % 3], segments=8)
    tombul(m, yildiz_cizgisi(0.0200, adim=3), 0.0040, "limonata", move(0.0500, -0.0380, 0.0042) @ YUKARI @ turn("Y", 20), kat=2, daralma=0.40)
    m.hull_box((0.0750, 0.1500, 0.0100), (0, 0, 0.0050))


@item(malzeme="kagit", katman="sabit")
def foto_ipi(m):
    """Duvara gerilmiş ipte mandallı küçük resimler, kalpler ve ışıklar. Başlangıç ipin üst ortası, duvar +Y."""
    wide, dip = 1.1000, 0.0560
    rope = lambda x: -0.0060 - dip * (1 - (2 * x / wide) ** 2)
    m.tube([(x, -0.0120, rope(x)) for x in (wide * (k / 24 - 0.5) for k in range(25))], 0.0016, "ahsap_acik", sides=6)
    for s in (-1, 1):
        tombul(m, kalp_cizgisi(0.0300, 28), 0.0080, "seker", move(s * (wide / 2 - 0.0040), -0.0110, -0.0060), kat=2, daralma=0.42)

    def clip(x, z):
        at = move(x, -0.0125, z)
        for y in (-0.0034, 0.0034):
            m.box((0.0085, 0.0040, 0.0340), (0, y, 0.0010), "ahsap_acik", radius=0.0012, steps=1, matrix=at)

    def card(x, lean, sky, draw):
        z = rope(x)
        at = move(x, -0.0116, z + 0.0060) @ turn("Y", lean) @ Matrix.Diagonal((1.24, 1.0, 1.24, 1.0))
        pahli(m, [(a, b - 0.0640) for a, b in dikdortgen(0.1040, 0.1280, 0.0060, 3)], -0.0006, 0.0008, "sut", r=0.0004, matrix=at @ ON, kat=1)
        pane = [(a, b - 0.0560) for a, b in dikdortgen(0.0860, 0.0900, 0.0040, 2)]
        m._finish([m.bm.faces.new([m.bm.verts.new((a, -0.0019, b)) for a, b in pane])], sky, at)
        draw(at @ move(0, -0.0020, -0.0560))
        clip(x, z)

    flat = lambda cizgi, paint, at, kalin=0.0012, orta=(0, 0): cikartma(m, cizgi, kalin, paint, at, orta=orta)

    def kedi(at):
        head = birlesik_cizgi([oval(0.0530, 0.0390, 32), [(-0.0250, 0.0040), (-0.0060, 0.0170), (-0.0210, 0.0310)], [(0.0060, 0.0170), (0.0250, 0.0040), (0.0210, 0.0310)]], 52)
        flat(head, "sut", at @ move(0, 0, -0.0060))
        for s in (-1, 1):
            flat(oval(0.0046, 0.0060, 12), "goz_siyah", at @ move(s * 0.0100, -0.0012, -0.0050), 0.0008)
            flat(oval(0.0070, 0.0042, 12), "seker", at @ move(s * 0.0160, -0.0012, -0.0110), 0.0006)
        flat(oval(0.0034, 0.0024, 10), "goz_siyah", at @ move(0, -0.0012, -0.0090), 0.0008)

    def gokkusagi(at):
        for r, paint in ((0.0290, "seker"), (0.0225, "limonata"), (0.0160, "sut")):
            outer = [(r * math.cos(a), r * math.sin(a)) for a in (math.pi * k / 14 for k in range(15))]
            band = outer + [((r - 0.0062) * math.cos(a), (r - 0.0062) * math.sin(a)) for a in (math.pi * k / 14 for k in range(14, -1, -1))]
            m._finish([m.bm.faces.new([m.bm.verts.new((a, -0.0011, b)) for a, b in (outer[k], outer[k + 1], band[len(band) - 2 - k], band[len(band) - 1 - k])]) for k in range(14)], paint, at @ move(0, 0, -0.0140))
        for s in (-1, 1):
            flat(bulut_cizgisi(0.0280, 0.0150, 24), "sut", at @ move(s * 0.0240, -0.0012, -0.0150))

    def cicekli(at):
        flat(cicek_cizgisi(0.0460, 5, 40), "sut", at @ move(0, 0, 0.0030))
        flat(oval(0.0160, 0.0160, 16), "limonata", at @ move(0, -0.0012, 0.0030), 0.0010)

    def ayli(at):
        moon = [(0.0220 * math.cos(a), 0.0220 * math.sin(a)) for a in (math.radians(50 + 260 * k / 16) for k in range(17))]
        moon += [(0.0096 + 0.0172 * math.cos(a), 0.0172 * math.sin(a)) for a in (math.radians(282 - 204 * k / 10) for k in range(1, 10))]
        flat(moon, "limonata", at @ turn("Y", -18), orta=(-0.0120, 0))
        for x, z, size in ((0.0180, 0.0120, 0.0170), (0.0060, -0.0040, 0.0100), (0.0250, -0.0200, 0.0120)):
            flat(yildiz_cizgisi(size, adim=2), "limonata", at @ move(x, 0, z))

    def kalpli(at):
        flat(kalp_cizgisi(0.0420, 32), "seker", at @ move(-0.0060, 0, 0.0) @ turn("Y", -10))
        flat(kalp_cizgisi(0.0220, 24), "sut", at @ move(0.0200, -0.0014, -0.0180) @ turn("Y", 14))

    for x, lean, sky, draw in ((-0.4350, 5, "bebek_mavi", gokkusagi), (-0.2250, -4, "seker", kedi), (0.0, 3, "lavanta", ayli), (0.2250, -5, "bebek_mavi", cicekli), (0.4350, 4, "limonata", kalpli)):
        card(x, lean, sky, draw)
    for x, paint in ((-0.3300, "seker"), (-0.1120, "limonata"), (0.1120, "seker"), (0.3300, "limonata")):
        z = rope(x)
        shape = kalp_cizgisi(0.0560, 36) if paint == "seker" else yildiz_cizgisi(0.0620, adim=3)
        tombul(m, shape, 0.0070, paint, move(x, -0.0125, z - 0.0420) @ turn("Y", 6 if x < 0 else -6) @ Matrix.Diagonal((1.15, 1.0, 1.15, 1.0)), kat=2, daralma=0.40)
        clip(x, z)
    m.hull_box((wide, 0.0140, 0.2150), (0, -0.0110, -0.1080))
