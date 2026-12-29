"""Hol, kilitli oda ve mutfağa sonradan eklenen eşyalar."""

import math
import random

from mathutils import Matrix, Vector

from items_kitchen import (bagla, boncuk, cevir, delikli, duzle, esit_aralik, fiyonkcuk, govde, kabart, kalpcik, kap, kondur, kulakcik, kulakciklar, kutu_cizgisi, mercek, minder, otur, oval_cizgisi,
                           paticik, plaka, surat, tarak, tombul, yastik, yuz_kondur)
from kawaii import YUKARI, birlesik_cizgi, kalp_cizgisi, kedi_cizgisi, sisir, yildiz_cizgisi, yuvarla
from registry import item, move, ring, turn
from shapes import curve


# Balık pastanın kediye doğru eğimi (derece)
PASTA_LEAN = 36


# --- Hol ----------------------------------------------------------------------------

def patik(m, w, matrix, paint="beyaz", cizgi="yanak"):
    """Yerde duran tombul pati, iki parmak çizgili; w yarı eni."""
    govde(m, [(w * 0.86, w * 0.72, 0), (w * 1.00, w * 0.87, w * 0.20), (w * 0.98, w * 0.86, w * 0.42), (w * 0.80, w * 0.70, w * 0.70), (w * 0.44, w * 0.38, w * 0.90), (0, 0, w * 0.95)], paint, 2.0, 18, matrix)
    for s in (-1, 1):
        kondur(m, lambda g: g.tube([(0, 0, w * 0.22), (0, 0, w * 0.36), (0, 0, w * 0.50)], [w * 0.035, w * 0.05, w * 0.035], cizgi, sides=6), matrix @ move(s * w * 0.32, 0, 0), gom=0.0, uzak=w * 2)


def agizcik(m, en, matrix, uzak=0.2, boya="goz_siyah"):
    """Yüzeye sarılan küçük kedi ağzı; en iki yayın toplam genişliği."""
    r = en / 4
    for s in (-1, 1):
        kondur(m, lambda g: g.tube([(s * r - r * math.cos(a), 0, -r * 0.95 * math.sin(a)) for a in (math.pi * k / 6 for k in range(7))], r * 0.34, boya, sides=6), matrix, uzak=uzak, gom=0.0)


def telefon_govdesi(m):
    """Oturan kedi biçimli telefon: kadranı papatya, önünde patileri, yanında kuyruğu."""
    m.loft([(0.098, 0.086, 0), (0.107, 0.095, 0.007), (0.108, 0.096, 0.018), (0.099, 0.088, 0.042, 0, 0.002), (0.082, 0.070, 0.065, 0, 0.007), (0.067, 0.056, 0.082, 0, 0.011), (0.050, 0.041, 0.0915, 0, 0.014), (0, 0, 0.0935, 0, 0.014)], "renkli", power=2.9, segments=40)
    kulakciklar(m, 0.062, 0.076, 0.092, "renkli", "yanak", move(0, 0.050, 0.0860), yatik=12)
    dial = move(0, -0.0665, 0.0555) @ turn("X", 48)
    front = dial @ YUKARI
    cevir(m, [(0, -0.020), (0.0480, -0.020), (0.0480, 0.0060, 0.003), (0.0440, 0.0075), (0, 0.0075)], "yanak", 36, dial)
    holes = [(math.pi * (0.5 + 0.2 * k), 0.0335) for k in range(10)]
    sisir(m, birlesik_cizgi([(r * math.cos(a), r * math.sin(a), 0.0125) for a, r in holes] + [(0, 0, 0.0350)], 80), 0.0055, "beyaz", front @ move(0, -0.0070, 0), kat=2, daralma=0.10)
    for a, r in holes:
        mercek(m, 0.0066, 0.0066, 0.0011, "yanak", front @ move(r * math.cos(a), -0.0124, r * math.sin(a)), n=12, kat=1)
    cevir(m, [(0, 0.0120), (0.0205, 0.0120), (0.0200, 0.0155, 0.002), (0.0170, 0.0165), (0, 0.0165)], "beyaz", 24, dial)
    surat(m, 0.0330, "mutlu", front @ move(0, -0.0165, -0.0010), n=16)
    m.tube([(0.0465, 0, 0.0060), (0.0465, 0, 0.0165), (0.0370, 0, 0.0170)], 0.0022, "pirinc", sides=8, matrix=dial @ turn("Z", -44))
    for s in (-1, 1):
        cevir(m, [(0, 0), (0.0130, 0), (0.0115, 0.0180, 0.003), (0.0140, 0.0260, 0.002), (0, 0.0260)], "beyaz", 16, move(s * 0.036, 0.014, 0.0860))
        patik(m, 0.0240, move(s * 0.0530, -0.0900, 0))
    tail = curve([(0.030, 0.088, 0.024), (0.080, 0.090, 0.0125), (0.114, 0.052, 0.0110), (0.121, 0.006, 0.0120), (0.113, -0.036, 0.0190)], 5)
    m.tube(tail[:17], [0.0105] * 17, "renkli", sides=12)
    tip = [Vector(tail[-1]) + (Vector(tail[-1]) - Vector(tail[-2])).normalized() * step for step in (0.0030, 0.0050)]
    m.tube(tail[16:] + [tuple(point) for point in tip], [0.0108, 0.0112, 0.0110, 0.0102, 0.0086, 0.0062, 0.0024], "beyaz", sides=12)
    m.hull([(x * a, y, z) for a, y, z in ((0.106, -0.094, 0), (0.106, 0.094, 0), (0.100, -0.085, 0.030), (0.100, 0.085, 0.030), (0.058, -0.030, 0.092), (0.058, 0.055, 0.092)) for x in (-1, 1)])


def ahize_govdesi(m, at):
    """İki ucu beyaz pati olan tombul ahize; pati yastıkları altta."""
    for s in (-1, 1):
        cup = at @ move(s * 0.092, 0.014, 0.093)
        cevir(m, [(0, 0.0022), (0.0235, 0.0022), (0.0245, 0), (0.0285, 0), (0.0320, 0.0060, 0.003), (0.0315, 0.0140, 0.004), (0.0240, 0.0285, 0.006), (0.0100, 0.0335), (0, 0.0340)], "beyaz", 28, cup)
        paticik(m, 0.0400, 0.0018, "yanak", cup @ move(0, 0, 0.0022) @ turn("X", 90))
    m.tube(curve([(-0.092, 0.014, 0.1150), (-0.054, 0.014, 0.1300), (0, 0.014, 0.1325), (0.054, 0.014, 0.1300), (0.092, 0.014, 0.1150)], 4),
           [0.0118, 0.0120, 0.0124, 0.0128, 0.0133, 0.0137, 0.0140, 0.0142, 0.0143, 0.0142, 0.0140, 0.0137, 0.0133, 0.0128, 0.0124, 0.0120, 0.0118], "renkli", sides=16, matrix=at)
    kondur(m, lambda g: kalpcik(g, 0.0170, 0.0024, "beyaz"), at @ move(0, 0.014, 0.1330), uzak=0.06)


@item(kutle=1.2, malzeme="metal", ses="telefon")
def telefon(m):
    """Çevirmeli telefon."""
    telefon_govdesi(m)
    ahize_govdesi(m, move(0, 0, 0))
    m.hull([(x, y, z) for x in (-0.122, 0.122) for y in (-0.016, 0.044) for z in (0.093, 0.122)] + [(x, y, 0.1455) for x in (-0.056, 0.056) for y in (0.004, 0.024)])


@item(kutle=1.0, malzeme="metal")
def telefon_acik(m):
    """Nine konuşurken masada duran, ahizesi kaldırılmış telefon."""
    telefon_govdesi(m)


@item(kutle=0.2, malzeme="plastik")
def ahize(m):
    """Nine'nin kulağına tuttuğu ahize."""
    ahize_govdesi(m, move(0, -0.014, -0.093))
    m.hull_box((0.230, 0.060, 0.047), (0, 0, 0.0235))


def ordek_basi(m, matrix):
    """Şemsiyelerin ördek başlı sapı: boynu +Z'ye uzanır, gagası +X'e bakar. Başlangıç noktası boynun dibi."""
    m.tube(curve([(0, 0, 0), (0, 0, 0.0400), (0.0015, 0, 0.0680), (0.0060, 0, 0.0880)], 3), [0.0085, 0.0088, 0.0094, 0.0104, 0.0114, 0.0124, 0.0134, 0.0144, 0.0150, 0.0150], "ordek", sides=14, matrix=matrix)
    m.ball(1.0, (0.0095, 0, 0.0935), "ordek", scale=(0.0225, 0.0205, 0.0205), segments=20, matrix=matrix)
    m.loft([(0.0056, 0.0104, 0), (0.0052, 0.0122, 0.0090), (0.0036, 0.0118, 0.0180), (0.0016, 0.0070, 0.0250), (0, 0, 0.0265)], "turuncu", segments=16, matrix=matrix @ move(0.0275, 0, 0.0895) @ turn("Y", 96))
    for s in (-1, 1):
        side = matrix @ move(0.0165, 0, 0.0985) @ turn("Z", 0 if s < 0 else 180)
        kondur(m, lambda g: mercek(g, 0.0034, 0.0044, 0.0018, "goz_siyah", n=12, kat=2), side, uzak=0.04)
        kondur(m, lambda g: mercek(g, 0.0014, 0.0015, 0.0008, "krem", move(-0.0009, 0, 0.0016), n=8, kat=0), side, uzak=0.04)


@item(kutle=0.35, malzeme="yumusak", tasinir=True)
def semsiye(m):
    """Kapalı şemsiye; yatık durur. Ucunda kedi kulakları, eteğinde fırfır, sapında ördek başı."""
    lay = move(0, 0, 0.030) @ turn("X", 90)

    def pleat(a, r, z):
        return r * (1 - 0.13 * min(1.0, r / 0.020) * math.cos(8 * a)), z

    def lace(a, r, z):
        return r * (1 - 0.07 * math.cos(8 * a)), z + 0.0045 * abs(math.cos(8 * a)) * (z > 0.176)
    cevir(m, curve([(0.0040, -0.3200), (0.0110, -0.2820), (0.0185, -0.1950), (0.0250, -0.0850), (0.0275, 0.0250), (0.0255, 0.1150), (0.0215, 0.1560)], 2) + [(0, 0.1560)], "renkli_mat", 64, lay, bicim=pleat)
    cevir(m, [(0, 0.1480), (0.0205, 0.1480), (0.0245, 0.1560), (0.0285, 0.1700), (0.0305, 0.1820), (0.0285, 0.1826), (0.0230, 0.1680), (0, 0.1640)], "krem", 64, lay, bicim=lace)
    m.tube([(0, 0, -0.3740), (0, 0, -0.3680), (0, 0, -0.3200), (0, 0, -0.3100)], [0.0026, 0.0044, 0.0048, 0.0050], "krem", sides=10, matrix=lay)
    m.tube([(0, 0, 0.1500), (0, 0, 0.2700)], 0.0062, "krem", sides=10, matrix=lay)
    cevir(m, [(0.0270, 0.0300), (0.0298, 0.0310), (0.0298, 0.0450), (0.0266, 0.0460)], "krem", 64, lay, bicim=pleat)
    kondur(m, lambda g: kalpcik(g, 0.0240, 0.0050, "ordek"), lay @ move(0, 0, 0.0380) @ turn("Z", 180), uzak=0.08)
    kulakciklar(m, 0.0280, 0.0360, 0.0330, "renkli_mat", "krem", lay @ move(0, 0.0020, -0.2300) @ turn("X", 180), yatik=30, n=14)
    ordek_basi(m, lay @ move(0, 0, 0.2550))
    m.hull_rings([(0.008, -0.340), (0.031, -0.020), (0.030, 0.180)], sides=10, matrix=lay)
    m.hull([lay @ Vector((x, y, z)) for x in (-0.012, 0.052) for y in (-0.018, 0.018) for z in (0.330, 0.366)] + [lay @ Vector((x, y, 0.180)) for x in (-0.010, 0.010) for y in (-0.010, 0.010)])


@item(pieces=14, seed=51, kutle=2.4, malzeme="seramik", kirilma=2.4, katman="mobilya")
def semsiyelik(m):
    """Penguen biçimli şemsiyelik; tepesi açık."""
    side = [(0.098, 0), (0.1150, 0.014), (0.1240, 0.090), (0.1200, 0.185), (0.1060, 0.275), (0.1035, 0.310), (0.1105, 0.365), (0.1150, 0.415), (0.1130, 0.442)]
    cevir(m, kap(side, 0.0070, 3), lambda c, n: "beyaz" if n.x * c.x + n.y * c.y < 0 and c.z > 0.005 else "renkli", 42)
    m.tube(ring(0.1105, 0.4460, 42), 0.0085, "renkli", sides=8, closed=True)
    mask = birlesik_cizgi([(-0.0340, 0.0060, 0.0430), (0.0340, 0.0060, 0.0430), (0, -0.0280, 0.0430)], 40, (0, -0.0050))
    kondur(m, lambda g: kabart(g, mask, 0.0050, "beyaz", pah=0.08, kat=2, ic=2, orta=(0, -0.0050)), move(0, 0, 0.3650), kapali=True)
    kondur(m, lambda g: kabart(g, oval_cizgisi(0.0840, 0.1240, 40), 0.0050, "beyaz", pah=0.05, kat=2, ic=3), move(0, 0, 0.1500), kapali=True)
    yuz_kondur(m, 0.1000, move(0, 0, 0.3680), agiz=None, kapali=True)
    m.loft([(0.0170, 0.0100, -0.0060), (0.0190, 0.0115, 0.0), (0.0140, 0.0085, 0.0110), (0.0060, 0.0040, 0.0190), (0, 0, 0.0210)], "turuncu", segments=18, matrix=move(0, -0.1120, 0.3530) @ turn("X", 82))
    fiyonkcuk(m, 0.0800, "yanak", move(0, -0.1050, 0.2980) @ turn("X", 6), kuyruk=False)
    for s in (-1, 1):
        wing = yuvarla([(-0.0260, 0.0620), (0.0260, 0.0620), (0.0320, -0.0100), (0.0100, -0.0900), (-0.0100, -0.0900), (-0.0320, -0.0100)], 0.42, 3)
        tombul(m, wing, 0.0240, "renkli", move(s * 0.1160, 0.0040, 0.2080) @ turn("Z", s * 90) @ turn("X", -9), kat=3, daralma=0.34, orta=(0, 0))
        foot = move(s * 0.0520, -0.1000, 0) @ turn("Z", s * 14)
        m.loft([(0.0270, 0.0240, 0), (0.0300, 0.0270, 0.0050), (0.0240, 0.0210, 0.0140), (0, 0, 0.0180)], "turuncu", segments=18, matrix=foot)
        for k in (-1, 0, 1):
            m.ball(1.0, (k * 0.0180, -0.0210 + 0.0050 * abs(k), 0.0078), "turuncu", scale=(0.0110, 0.0120, 0.0078), segments=12, matrix=foot)
    bagla(m)
    m.hull_tub((0.224, 0.224), 0.0, 0.450, wall=0.018, floor=0.016)


@item(kutle=0.55, malzeme="yumusak", tasinir=True)
def bot(m):
    """Yağmur botu: burnu ayıcık, konçu yumuşacık kürk."""
    govde(m, [(0.046, 0.117, 0, 0, -0.030), (0.0515, 0.124, 0.005, 0, -0.030), (0.0515, 0.124, 0.016, 0, -0.030), (0.046, 0.117, 0.023, 0, -0.030)], "beyaz", 2.5, 34)
    govde(m, [(0.045, 0.114, 0.020, 0, -0.030), (0.0495, 0.119, 0.042, 0, -0.030), (0.0485, 0.107, 0.066, 0, -0.019), (0.0450, 0.082, 0.088, 0, 0.006), (0.0435, 0.058, 0.112, 0, 0.029), (0.0430, 0.050, 0.140, 0, 0.037),
              (0.0460, 0.053, 0.205, 0, 0.038), (0.0500, 0.057, 0.250, 0, 0.038)], "renkli", 2.2, 34, acik=True)
    fur = [(0.0500, 0.0570, 0.2330), (0.0585, 0.0655, 0.2370), (0.0615, 0.0685, 0.2480), (0.0590, 0.0660, 0.2620), (0.0530, 0.0600, 0.2710), (0.0465, 0.0535, 0.2700), (0.0435, 0.0505, 0.2560), (0.0390, 0.0450, 0.1600), (0.0300, 0.0360, 0.1150), (0, 0, 0.1080)]
    m.loft([(a, b, z, 0, 0.038) for a, b, z in fur], "beyaz", power=2.2, segments=32)
    nose = move(0, -0.0950, 0.0480) @ turn("X", -34)
    for s in (-1, 1):
        kulakcik(m, 0.0340, 0.0300, "renkli", "yanak", move(s * 0.0300, -0.0800, 0.0740) @ turn("Y", s * 24) @ turn("X", -14), "ayi", 16)
    yuz_kondur(m, 0.0720, nose, agiz=None, uzak=0.2)
    kondur(m, lambda g: kabart(g, oval_cizgisi(0.0165, 0.0118, 24), 0.0042, "beyaz", pah=0.22, kat=3), nose @ move(0, 0, -0.0080), uzak=0.2)
    kondur(m, lambda g: mercek(g, 0.0056, 0.0040, 0.0028, "goz_siyah", n=14, kat=2), nose @ move(0, 0, -0.0035), uzak=0.2)
    agizcik(m, 0.0110, nose @ move(0, 0, -0.0108))
    for s in (-1, 1):
        kondur(m, lambda g: kalpcik(g, 0.0360, 0.0040, "beyaz"), move(0, 0.0370, 0.1750) @ turn("Z", s * 90), uzak=0.2)
    m.hull([(x * 0.046, y, z) for x in (-1, 1) for y, z in ((-0.145, 0), (0.086, 0), (-0.140, 0.050), (-0.060, 0.090), (0.090, 0.090))])
    m.hull([(x * 0.050, y, z) for x in (-1, 1) for y, z in ((-0.012, 0.090), (0.090, 0.090), (-0.018, 0.270), (0.096, 0.270))])


@item(kutle=0.28, malzeme="yumusak", tasinir=True)
def ayakkabi(m):
    """Nine'nin kocaman fiyonklu, bilekten bantlı ayakkabısı."""
    govde(m, [(0.037, 0.107, 0), (0.0412, 0.1120, 0.004), (0.0412, 0.1120, 0.013), (0.037, 0.107, 0.019)], "krem", 2.4, 34)
    govde(m, [(0.0365, 0.1055, 0.016), (0.0402, 0.1090, 0.032), (0.0385, 0.1000, 0.049, 0, 0.006), (0.0350, 0.0780, 0.063, 0, 0.027), (0.0335, 0.0630, 0.073, 0, 0.040), (0.0330, 0.0560, 0.084, 0, 0.047)], "renkli", 2.3, 34, acik=True)
    govde(m, [(0, 0, 0.0420, 0, 0.044), (0.0240, 0.0450, 0.0480, 0, 0.045), (0.0290, 0.0510, 0.0720, 0, 0.046), (0.0305, 0.0530, 0.0860, 0, 0.047), (0.0330, 0.0560, 0.0835, 0, 0.047)], "krem", 2.3, 34, adim=1, acik=True)
    rim = [(0.0318 * math.cos(a) * (abs(math.cos(a)) ** 2.3 + abs(math.sin(a)) ** 2.3) ** (-1 / 2.3), 0.047 + 0.0545 * math.sin(a) * (abs(math.cos(a)) ** 2.3 + abs(math.sin(a)) ** 2.3) ** (-1 / 2.3), 0.0856) for a in (2 * math.pi * k / 28 for k in range(28))]
    m.tube(rim, 0.0030, "krem", sides=6, closed=True)
    # Bilek bandı; uçları kalp düğmelerin altında kalır
    band = curve([(-0.0325, 0.0188, 0.0700), (-0.0368, 0.0180, 0.0820), (-0.0270, 0.0170, 0.0955), (0, 0.0165, 0.1000), (0.0270, 0.0170, 0.0955), (0.0368, 0.0180, 0.0820), (0.0325, 0.0188, 0.0700)], 3)
    m.tube(band, 0.0070, "renkli", sides=8, flat=0.32, wide=(0, 1, 0))
    for s in (-1, 1):
        kalpcik(m, 0.0200, 0.0060, "yanak", move(s * 0.0352, 0.0185, 0.0760) @ turn("Z", s * 90) @ turn("X", -4))
    kondur(m, lambda g: fiyonkcuk(g, 0.0600, "krem", dugum="yanak"), move(0, -0.0500, 0.0600) @ turn("X", -58), uzak=0.1, gom=-0.0004)
    for s in (-1, 1):
        for y in (-0.070, -0.040):
            kondur(m, lambda g: kalpcik(g, 0.0100, 0.0014, "krem", nokta=18), move(0, y, 0.0330) @ turn("Z", s * 84), uzak=0.1)
    m.hull([(x * 0.040, y, z) for x in (-1, 1) for y, z in ((-0.108, 0), (0.108, 0), (-0.106, 0.034), (0.100, 0.088), (0.000, 0.088), (-0.050, 0.064))])


def gemi(m):
    """Şişenin içindeki kalp yelkenli, kaptan kedi ve mantar."""
    m.ball(1.0, (-0.0120, 0, 0.0235), "mavi", scale=(0.0860, 0.0340, 0.0165), segments=24)
    for x, y, big in ((-0.0660, -0.0100, 0.0105), (-0.0560, -0.0190, 0.0080), (0.0380, -0.0160, 0.0105), (0.0500, -0.0060, 0.0080), (0.0420, 0.0120, 0.0090), (-0.0600, 0.0120, 0.0090)):
        kondur(m, lambda g: mercek(g, big, big * 0.62, big * 0.42, "beyaz", n=12, kat=2), move(x, y, 0) @ YUKARI, uzak=0.055)
    boat = move(-0.0100, 0, 0)
    m.loft([(0.0200, 0.0080, 0.0340), (0.0310, 0.0125, 0.0410), (0.0370, 0.0145, 0.0500), (0.0370, 0.0145, 0.0520), (0.0340, 0.0120, 0.0520), (0.0300, 0.0100, 0.0475), (0, 0, 0.0470)], "seker", segments=24, matrix=boat)
    m.tube([(-0.0040, 0, 0.0460), (-0.0040, 0, 0.0890)], 0.0014, "mantar", sides=6, matrix=boat)
    tombul(m, kalp_cizgisi(0.0350, 30), 0.0060, "beyaz", boat @ move(-0.0040, -0.0040, 0.0715), kat=2)
    tombul(m, kedi_cizgisi(0.0200, 0.0175, 30), 0.0110, "mantar", boat @ move(0.0225, 0, 0.0562), kat=2, daralma=0.30)
    m.lathe([(0, 0.1740), (0.0122, 0.1740), (0.0150, 0.2020, 0.004), (0.0120, 0.2060), (0, 0.2070)], "mantar", segments=16, matrix=move(0, 0, 0.0475) @ turn("Y", 90))


@item(pieces=13, seed=52, kutle=0.55, malzeme="cam", kirilma=2.2, tasinir=True, whole=(gemi,))
def sise_gemi(m):
    """Şişede kalp yelkenli gemi; boynunda fiyonk."""
    lay = move(0, 0, 0.0475) @ turn("Y", 90)
    cevir(m, [(0, -0.1040), (0.0380, -0.1040, 0.006), (0.0468, -0.0940, 0.008), (0.0470, 0.0500, 0.030), (0.0340, 0.0920, 0.020), (0.0165, 0.1140, 0.010), (0.0158, 0.1840, 0.002), (0.0192, 0.1870, 0.002), (0.0192, 0.1990, 0.003), (0, 0.2000)], "cam_seffaf", 32, lay)
    m.tube(ring(0.0172, 0.1260, 20), 0.0030, "seker", sides=8, closed=True, matrix=lay)
    fiyonkcuk(m, 0.0420, "seker", move(0.1260, -0.0170, 0.0490))
    bagla(m)
    m.hull_rings([(0.0440, -0.104), (0.0465, -0.096), (0.0465, 0.066), (0.018, 0.120)], sides=14, matrix=lay)
    m.hull_rings([(0.018, 0.110), (0.018, 0.206)], sides=8, matrix=lay)


def kalp_yaprak(m, boy, paint, matrix, egim=0.30):
    """Kalp biçimli yaprak: sapı başlangıç noktasında, ucu +X'te; ortası oluklu, ucu aşağı sarkar."""
    r, count = boy / 1.42, 32
    line = [(0.56 * r - y, x * 0.94) for x, y in kalp_cizgisi(2 * r, count)]

    def row(share, lift):
        made = []
        for x, y in line:
            px, py = boy * 0.46 + (x - boy * 0.46) * share, y * share
            made.append(m.bm.verts.new((px, py, lift * boy + 0.20 * abs(py) - egim * px * px / boy)))
        return made

    def orta(lift):
        return [m.bm.verts.new((boy * 0.46, 0, (lift - egim * 0.46 ** 2) * boy))]
    m._finish(m._stitch([orta(-0.012), row(0.62, -0.012), row(1.0, 0.0), row(0.94, 0.016), row(0.55, 0.020), orta(0.006)], count), paint, matrix)


def ugur_bocegi(m, r, matrix):
    """Yaprağın üstünde gezen uğur böceği."""
    boncuk(m, r, r * 0.82, "cilek", matrix @ move(0, 0, r * 0.10), 14)
    boncuk(m, r * 0.52, r * 0.50, "goz_siyah", matrix @ move(0, -r * 0.92, r * 0.06), 10)
    for x, y in ((-0.45, -0.32), (0.45, -0.32), (-0.52, 0.34), (0.52, 0.34)):
        kondur(m, lambda g: mercek(g, r * 0.17, r * 0.17, r * 0.05, "goz_siyah", n=8, kat=0), matrix @ move(x * r, y * r, 0) @ YUKARI, uzak=r * 3, gom=0.0001)
    m.tube([(0, r * y, r * (0.105 + 0.82 * math.sqrt(1 - y * y))) for y in (-0.78, -0.6, -0.4, -0.2, 0, 0.2, 0.4, 0.6, 0.8, 0.92)], r * 0.045, "goz_siyah", sides=5, matrix=matrix)


def buyuk_yapraklar(m):
    """Kalp yapraklı bitki ve toprağı; bir yaprakta uğur böceği."""
    rng = random.Random(8)
    m.lathe([(0, 0.030), (0.098, 0.030, 0.004), (0.134, 0.206, 0.004), (0.080, 0.222, 0.010), (0, 0.224)], "toprak", segments=24)
    for i in range(17):
        around = i * 2.399 + rng.uniform(-0.2, 0.2)
        share = i / 16
        reach, height = 0.060 + 0.200 * (1 - share) + rng.uniform(-0.02, 0.03), 0.390 + 0.400 * share + rng.uniform(-0.03, 0.03)
        out = Vector((math.cos(around), math.sin(around), 0))
        base, tip = out * 0.022 + Vector((0, 0, 0.215)), out * reach + Vector((0, 0, height))
        bend = out * reach * 0.30 + Vector((0, 0, height * 0.88))
        m.tube([base.lerp(bend, t).lerp(bend.lerp(tip, t), t) for t in (0, 0.2, 0.4, 0.6, 0.8, 1.0)], [0.0060, 0.0054, 0.0048, 0.0043, 0.0039, 0.0034], "yaprak_acik", sides=7)
        size = rng.uniform(0.145, 0.185)
        tilt = Matrix.Translation(tip) @ Matrix.Rotation(around, 4, "Z") @ Matrix.Rotation(math.radians(rng.uniform(16, 42)), 4, "Y")
        kalp_yaprak(m, size, "yaprak" if i % 3 else "yaprak_acik", tilt)
        if i == 5:
            ugur_bocegi(m, 0.0135, otur(m, tilt @ move(size * 0.44, 0.022, 0) @ YUKARI, uzak=0.04) @ turn("X", 90) @ turn("Z", 60))


@item(pieces=15, seed=53, kutle=4.0, malzeme="seramik", kirilma=2.2, katman="mobilya", whole=(buyuk_yapraklar,))
def saksi_buyuk(m):
    """Kalp yapraklı yer bitkisi; puantiyeli, fiyonklu saksısıyla devrilir."""
    side = [(0.1000, 0), (0.1150, 0.008), (0.1330, 0.070), (0.1430, 0.140), (0.1470, 0.200)]
    cevir(m, [(0, 0.002), (0.0960, 0.002)] + curve(side, 3) + [(0.1580, 0.2040), (0.1665, 0.2140), (0.1665, 0.2390), (0.1580, 0.2505), (0.1470, 0.2490), (0.1390, 0.2350), (0.1350, 0.2060), (0.1000, 0.0160), (0, 0.0160)], "renkli", 44)
    for row, (z, count) in enumerate(((0.040, 9), (0.092, 9), (0.144, 9))):
        for k in range(count):
            spot = turn("Z", 360 * (k + 0.5 * (row % 2)) / count)
            kondur(m, lambda g: mercek(g, 0.0135, 0.0135, 0.0022, "beyaz", n=12, kat=1), spot @ move(0, 0, z), kapali=True)
    fiyonkcuk(m, 0.1500, "beyaz", move(0, -0.1620, 0.2160) @ turn("X", -4))
    bagla(m)
    m.hull_rings([(0.105, 0), (0.142, 0.200), (0.160, 0.204), (0.160, 0.250)])
    m.hull_rings([(0.040, 0.250), (0.150, 0.500), (0.120, 0.860)], sides=8)


@item(kutle=0.9, malzeme="ahsap", katman="mobilya", asili=True)
def supurge(m):
    """Duvara asılı huysuz süpürge. Başlangıç noktası sapın üstü; duvar +Y yönünde."""
    m.tube([(0, 0, 0.020), (0, 0, 0.014), (0, 0, -0.160), (0, 0, -0.165), (0, 0, -0.980)], [0.0085, 0.0112, 0.0118, 0.0120, 0.0128], lambda c, n: "pembe" if c.z > -0.163 else "ahsap_acik", sides=14)
    m.tube(ring(0.0118, -0.1640, 14), 0.0030, "cilek", sides=6, closed=True)
    m.tube([(x, 0, 0.0340 + z) for x, z in kalp_cizgisi(0.0400, 28)], 0.0028, "cilek", sides=6, closed=True)
    # Kıl demeti: boğumlu, uçları yuvarlak tutamlar; ucu şekere batırılmış gibi
    count, tufts, rows = 80, 10, []
    for z, a, b, wave in ((-0.930, 0.0155, 0.0155, 0.0), (-0.945, 0.0240, 0.0200, 0.0), (-0.966, 0.0330, 0.0240, 0.0), (-0.990, 0.0370, 0.0255, 0.0), (-1.002, 0.0400, 0.0270, 0.02), (-1.030, 0.0560, 0.0310, 0.05), (-1.080, 0.0800, 0.0345, 0.06),
                          (-1.150, 0.1010, 0.0365, 0.06), (-1.220, 0.1140, 0.0380, 0.06), (-1.256, 0.1185, 0.0385, 0.06), (-1.284, 0.1200, 0.0380, 0.07), (-1.302, 0.1150, 0.0340, 0.10), (-1.304, 0.0900, 0.0240, 0.10)):
        row = []
        for k in range(count):
            t = 2 * math.pi * k / count
            c, s = math.cos(t), math.sin(t)
            size = (abs(c) ** 2.4 + abs(s) ** 2.4) ** (-1 / 2.4) * (1 - wave * (1 - abs(math.sin(tufts * t))))
            row.append(m.bm.verts.new((a * c * size, b * s * size, z - (0.0080 * (abs(math.sin(tufts * t)) - 1) if z < -1.29 else 0.0) * -1)))
        rows.append(row)
    m._finish(m._stitch(rows, count) + [m.bm.faces.new(rows[0]), m.bm.faces.new(rows[-1])], lambda c, n: "cilek" if c.z > -1.0 else "hasir" if c.z > -1.256 else "pembe", None)
    fiyonkcuk(m, 0.1050, "cilek", move(0, -0.0260, -0.9760))
    yuz_kondur(m, 0.1300, move(0, 0, -1.1500), "kizgin", n=22)
    m.hull_rings([(0.013, 0.020), (0.013, -0.980)], sides=8)
    m.hull([(x * a, y * b, z) for a, b, z in ((0.040, 0.026, -0.985), (0.112, 0.036, -1.190), (0.122, 0.037, -1.300)) for x in (-1, 1) for y in (-1, 1)])


@item(kutle=0.02, malzeme="kagit", tasinir=True)
def mektup(m):
    """Kalp mühürlü pembe zarf; arkasında pulu var."""
    plaka(m, kutu_cizgisi(0.150, 0.100, 0.007, 3), 0.0012, 0.0042, "pudra", pah=0.0008, kat=1)
    plaka(m, yuvarla([(0.0735, 0.0486), (-0.0735, 0.0486), (0, -0.0170)], 0.08, 3), 0.0040, 0.0050, "pembe", pah=0.0004, kat=1)
    sisir(m, kalp_cizgisi(0.0270, 30), 0.0026, "cilek", move(0, -0.0060, 0.0048) @ YUKARI, kat=2, daralma=0.40)
    back = move(0, 0, 0.0013) @ turn("X", 180)
    stamp = esit_aralik(kutu_cizgisi(0.0240, 0.0290, 0.001, 1), 48)
    plaka(m, [(0.0540 + x * (1 + 0.05 * math.cos(math.pi * k / 1.5)), 0.0270 + y * (1 + 0.05 * math.cos(math.pi * k / 1.5))) for k, (x, y) in enumerate(stamp)], 0.0, 0.0008, "beyaz", back, pah=0.0002, kat=1)
    sisir(m, kalp_cizgisi(0.0150, 22), 0.0005, "cilek", back @ move(0.0540, 0.0270, 0.0007) @ YUKARI, kat=1, daralma=0.15)
    for k in range(3):
        # Adres yerine üç dalgalı çizgi
        m.tube([(-0.0560 + 0.0022 * i, -0.0020 - 0.0130 * k + 0.0016 * math.sin(0.80 * i), 0.0003) for i in range(34 - 8 * (k == 2))], 0.0009, "pembe", sides=4, matrix=back)
    m.hull_box((0.150, 0.100, 0.0050), (0, 0, 0.0025))


@item(malzeme="ahsap", katman="sabit")
def ayakkabilik(m):
    """Üstü minderli, altı açık raflı ayakkabı bankı: yanlarında kalp delikler, minderin altında taraklı etek."""
    w, d, h = 0.96, 0.34, 0.44
    side = kutu_cizgisi(d - 0.004, h - 0.012, 0.030, 4)
    heart = [(x, y + 0.075) for x, y in kalp_cizgisi(0.120, 40)]
    for x in (-1, 0, 1):
        spot = move(x * (w / 2 - 0.012), 0, (h - 0.012) / 2) @ turn("Z", 90)
        if x:
            delikli(m, side, heart, 0.024, "boya_beyaz", spot, orta=(0, 0.080), nokta=40)
        else:
            m.box((0.020, d - 0.024, h - 0.030), (0, 0, (h - 0.030) / 2), "boya_beyaz", radius=0.005, steps=2)
        m.hull_box((0.024, d, h - 0.03), (x * (w / 2 - 0.012), 0, (h - 0.03) / 2))
    for z in (0.060, 0.230, h - 0.015):
        size, center = (w, d, 0.024 if z < h - 0.02 else 0.030), (0, 0, z)
        old = set(m.bm.faces)
        m.box((w - 0.030, d - 0.010, size[2]) if z < h - 0.02 else size, center, "boya_beyaz", radius=0.010, steps=3)
        duzle(m, old)
        m.hull_box(size, center)
    tarak(m, w - 0.012, 0.046, 0.010, "seker", move(0, -d / 2 + 0.008, h - 0.029), adet=18, sirt=0.34, kenar=0.0025)
    for k in range(17):
        kalpcik(m, 0.0150, 0.0030, "beyaz", move((k - 8) * (w - 0.012) / 18, -d / 2 - 0.0016, h - 0.0440), nokta=16)
    for k in (-1, 0, 1):
        # Üç tombul minder, ortalarında kalp düğme
        x = k * 0.3150
        minder(m, 0.3120, d - 0.008, 0.0660, "renkli_mat", move(x, 0, 0.4390), r=0.055, sis=0.017)
        m.tube([(x + px, py, 0.4680) for px, py in kutu_cizgisi(0.3125, d - 0.0075, 0.055, 5)], 0.0034, "beyaz", sides=6, closed=True)
        sisir(m, kalp_cizgisi(0.0440, 28), 0.0070, "beyaz", move(x, -0.0020, 0.5035) @ YUKARI, kat=3, daralma=0.40)
    m.hull_box((w - 0.03, d - 0.02, 0.062), (0, 0, h + 0.031))


@item(malzeme="yumusak", katman="sabit", tirmala=True)
def portmanto(m):
    """Duvar askısı: kedi kulaklı mont, ponponlu atkı, papatyalı şapka. Başlangıç noktası tahtanın ortası; duvar +Y yönünde."""
    cloud = [(x, y) for x, y in birlesik_cizgi([[(-0.4550, -0.0400), (0.4550, -0.0400), (0.4550, 0.0650), (-0.4550, 0.0650)]] + [(-0.4025 + 0.1150 * k, -0.0350, 0.0600) for k in range(8)], 180, (0, 0.010))]
    plaka(m, cloud, -0.012, 0.012, "pudra", turn("X", 90), pah=0.006, kat=3)
    old = set(m.bm.faces)
    m.box((0.98, 0.130, 0.022), (0, -0.052, 0.075), "boya_beyaz", radius=0.009, steps=3)
    duzle(m, old)
    for x in (-0.345, -0.115, 0.115, 0.345):
        cevir(m, [(0, 0), (0.0200, 0), (0.0180, 0.0060, 0.003), (0, 0.0075)], "pirinc", 18, move(x, -0.0110, -0.0080) @ turn("X", 90))
        if x > 0.3:
            m.tube([(x, -0.012, -0.0080), (x, -0.070, -0.0100)], 0.0068, "pirinc", sides=10)
            continue
        m.tube(curve([(x, -0.012, -0.0080), (x, -0.055, -0.0280), (x, -0.078, -0.0120), (x, -0.080, 0.0140)], 4), 0.0068, "pirinc", sides=10)
        tombul(m, kalp_cizgisi(0.0320, 26), 0.0150, "cilek", move(x, -0.0800, 0.0240), kat=2)
    # Mont: kapüşonu kedi kulaklı, yakası ve etekleri tüylü
    x = -0.115
    govde(m, [(0.066, 0.040, -0.150, x, -0.066), (0.112, 0.050, -0.172, x, -0.068), (0.140, 0.058, -0.215, x, -0.071), (0.148, 0.064, -0.330, x, -0.075), (0.162, 0.071, -0.520, x, -0.079), (0.174, 0.076, -0.690, x, -0.081)], "renkli_mat", 2.5, 36)
    fur = [(0.172, 0.074, -0.664), (0.184, 0.084, -0.672), (0.189, 0.088, -0.694), (0.184, 0.084, -0.716), (0.170, 0.072, -0.727), (0, 0, -0.722)]
    govde(m, [(a, b, z, x, -0.081) for a, b, z in fur], "beyaz", 2.5, 36, adim=1)
    hood = move(x, -0.0620, -0.0980) @ turn("X", 94)
    cevir(m, [(0, -0.0560), (0.0450, -0.0480), (0.0760, -0.0220), (0.0880, 0.0100), (0.0850, 0.0400), (0.0740, 0.0560)], "renkli_mat", 32, hood)
    cevir(m, [(0.0740, 0.0560), (0.0700, 0.0540), (0.0660, 0.0200), (0.0520, -0.0120), (0.0250, -0.0280), (0, -0.0300)], "gul", 32, hood)
    m.tube([(0.0725 * math.cos(a), 0.0725 * math.sin(a), 0.0540) for a in (2 * math.pi * k / 32 for k in range(32))], 0.0125, "beyaz", sides=8, closed=True, matrix=hood)
    kulakciklar(m, 0.0640, 0.0640, 0.1040, "renkli_mat", "beyaz", move(x, -0.0700, -0.0330), yatik=26)
    m.tube([(x, -0.070, -0.0180), (x, -0.074, 0.0020)], 0.0050, "renkli_mat", sides=8)
    for s in (-1, 1):
        arm = curve([(x + s * 0.066, -0.066, -0.196), (x + s * 0.116, -0.070, -0.216), (x + s * 0.160, -0.078, -0.285), (x + s * 0.184, -0.086, -0.390), (x + s * 0.186, -0.092, -0.500)], 3)
        m.tube(arm, [0.020, 0.034, 0.043, 0.048, 0.051, 0.052, 0.053, 0.053, 0.053, 0.052, 0.051, 0.050, 0.048], "renkli_mat", sides=16)
        m.tube([(x + s * 0.186, -0.0915, z) for z in (-0.488, -0.494, -0.508, -0.522, -0.530)], [0.049, 0.057, 0.061, 0.057, 0.048], "beyaz", sides=16)
        pocket = move(x + s * 0.0800, 0, -0.5300)
        kondur(m, lambda g: kabart(g, kutu_cizgisi(0.0900, 0.0860, 0.026, 4), 0.0070, "renkli_mat", pah=0.10, ic=2), pocket)
        kondur(m, lambda g: paticik(g, 0.0560, 0.0050, "beyaz"), pocket)
    buttons = [otur(m, move(x, 0, z)) for z in (-0.250, -0.350, -0.450)]
    kondur(m, lambda g: g.tube([(0, 0, -0.025 * k) for k in range(20)] + [(0, 0, -0.495)], 0.0055, "beyaz", sides=6), move(x, 0, -0.1780))
    for spot in buttons:
        kalpcik(m, 0.0420, 0.0130, "cilek", spot)
    # Atkı: uçları ponponlu
    for k, (dx, end) in enumerate(((-0.024, -0.520), (0.028, -0.430))):
        def at(t):
            return 0.115 + dx * (0.3 + t), -0.066 - 0.018 * k - 0.004 * math.sin(math.pi * t), 0.010 + (end - 0.010) * t
        steps = [0.0, 0.05, 0.14, 0.30, 0.45, 0.60, 0.70, 0.70, 0.78, 0.78, 0.86, 0.86, 0.94, 0.94, 1.0]
        m.tube([at(t + 0.0005 * i) for i, t in enumerate(steps)], [0.020, 0.028, 0.034, 0.037, 0.038, 0.038, 0.038, 0.038, 0.038, 0.038, 0.038, 0.038, 0.038, 0.038, 0.036],
               lambda c, n: "beyaz" if 0.70 < (c.z - 0.010) / (end - 0.010) < 0.785 or 0.86 < (c.z - 0.010) / (end - 0.010) < 0.945 else "gul", sides=14, flat=0.26, wide=(1, 0, 0))
        ex, ey, ez = at(1.0)
        for i in (-1, 0, 1):
            m.ball(0.0135, (ex + 0.0250 * i, ey, ez - 0.0110), "beyaz", segments=12)
    # Şapka: hasır, kurdeleli, papatyalı
    hat = move(0.345, -0.0300, -0.0740) @ turn("X", 82)
    brim = [(0, 0.0860), (0.0440, 0.0840, 0.020), (0.0700, 0.0640, 0.018), (0.0740, 0.0220, 0.010), (0.1050, 0.0100), (0.1300, 0.0050), (0.1310, 0.0015), (0.1050, 0.0040), (0.0720, 0.0100, 0.008), (0.0680, 0.0400), (0.0600, 0.0600, 0.012), (0, 0.0760)]
    cevir(m, brim, "hasir", 44, hat, bicim=lambda a, r, z: (r, z + 0.0065 * max(0.0, (r - 0.085) / 0.045) * math.sin(5 * a)))
    m.lathe([(0.0710, 0.0190), (0.0775, 0.0195), (0.0745, 0.0410), (0.0680, 0.0415)], "cilek", segments=36, matrix=hat)
    daisy = hat @ turn("Z", 142) @ move(0, -0.0860, 0.0240) @ turn("X", -66)
    for k in range(9):
        mercek(m, 0.0062, 0.0115, 0.0040, "beyaz", daisy @ turn("Y", 40 * k) @ move(0, 0, 0.0185), n=10, kat=1)
    mercek(m, 0.0098, 0.0098, 0.0075, "pirinc", daisy, n=16, kat=2)
    m.hull_box((0.98, 0.130, 0.150), (0, -0.052, 0.010))
    m.hull_box((0.360, 0.150, 0.680), (-0.115, -0.080, -0.390))


# --- Kilitli oda: doğum günü ------------------------------------------------------------

def kremali(m, r, matrix, paint="beyaz", n=11):
    """Döne döne sıkılmış krema gülü."""
    cevir(m, [(r * 0.94, 0), (r, r * 0.30), (r * 0.74, r * 0.54), (r * 0.78, r * 0.78), (r * 0.46, r * 1.08), (r * 0.44, r * 1.22), (0, r * 1.62)], paint, n, matrix)


def kubbe(m, r, boy, paint, matrix=None, n=18, kat=5):
    """Tabanı düz, pürüzsüz yarım küre: bulut, kurabiye."""
    rings = [[m.bm.verts.new((r * math.cos(t) * math.cos(a), r * math.cos(t) * math.sin(a), boy * math.sin(t))) for a in (2 * math.pi * k / n for k in range(n))] for t in (math.pi / 2 * i / kat for i in range(kat))]
    m._finish(m._stitch(rings + [[m.bm.verts.new((0, 0, boy))]], n) + [m.bm.faces.new(rings[0])], paint, matrix)


def balikcik_cizgisi(boy, n=13):
    """Yandan küçük tombul balık: burnu -X'te, kuyruğu +X'te; boy uçtan uca."""
    half = [(-0.50 + 0.38 * (1 - math.cos(a)), 0.27 * math.sin(a) ** 0.9) for a in (0.93 * math.pi * k / n for k in range(n + 1))]
    half += curve([(0.300, 0.075), (0.390, 0.185), (0.465, 0.230), (0.500, 0.165), (0.455, 0.050), (0.440, 0.0)], 2)
    return [(x * boy, z * boy) for x, z in half + [(x, -z) for x, z in half[-2:0:-1]]]


def balik_hatti(grow=0.0, adet=170):
    """Kuşbakışı tombul balık: başı -X'te, kuyruğu kalp gibi iki loblu. Noktalar eşit aralıklı."""
    body = []
    for k in range(40):
        a = math.pi * k / 39
        x = -0.300 * math.cos(a) - 0.110
        body.append((x, 0.205 * math.sin(a) ** 0.80 * (1 - 0.18 * max(0, x) / 0.3)))
    tail = curve([(0.205, 0.066), (0.262, 0.078), (0.330, 0.135), (0.392, 0.198), (0.436, 0.202), (0.447, 0.155), (0.424, 0.070), (0.404, 0.0)], 4)
    upper = [p for p in body if p[0] < 0.08 or p[1] > 0.090] + tail
    line = esit_aralik(upper + [(x, -y) for x, y in reversed(upper[1:-1])], adet)
    return kaydir(line, grow) if grow else line


def kaydir(cizgi, pay):
    """Kapalı hattı dışa (eksi ise içe) kaydırır."""
    made, count = [], len(cizgi)
    side = 1 if sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(cizgi, cizgi[1:] + cizgi[:1])) > 0 else -1
    for i, (x, y) in enumerate(cizgi):
        (x0, y0), (x1, y1) = cizgi[i - 1], cizgi[(i + 1) % count]
        size = math.hypot(x1 - x0, y1 - y0) or 1.0
        made.append((x + side * pay * (y1 - y0) / size, y - side * pay * (x1 - x0) / size))
    return made


@item(malzeme="yumusak", katman="sabit", yenir=True)
def balik_pasta(m):
    """Dev balık pasta: finalin sürprizi. Gülen yüzü -X ucunda; kedi yerden de görsün diye eğik bir altlıkta durur."""
    plaka(m, kutu_cizgisi(1.150, 0.630, 0.110, 7), 0.0, 0.034, "pembe", pah=0.010, kat=3)
    lace = balik_hatti(0.048, 160)
    lace = [(x + (x - a) * 0.22 * (abs(math.sin(math.pi * k / 8)) - 0.4), y + (y - b) * 0.22 * (abs(math.sin(math.pi * k / 8)) - 0.4)) for k, ((x, y), (a, b)) in enumerate(zip(lace, balik_hatti(0.0, 160)))]
    plaka(m, lace, 0.0330, 0.0370, "beyaz", pah=0.001, kat=1)
    plaka(m, balik_hatti(0.0, 84), 0.036, 0.104, "hamur", pah=0.012, kat=2)
    plaka(m, balik_hatti(0.004, 84), 0.098, 0.124, "beyaz", pah=0.010, kat=2)
    plaka(m, balik_hatti(0.0, 84), 0.118, 0.190, "hamur", pah=0.010, kat=1)
    # Mavi sos: kenarından damlar, kuyruğu pembedir
    count = 170
    drops = [0.030, 0.046, 0.024, 0.040, 0.034, 0.052, 0.028, 0.044, 0.032, 0.038]
    rows = []
    for grow, high, fall in ((0.0000, 0.186, 1.0), (0.0065, 0.190, 0.94), (0.0085, 0.194, 0.70), (0.0090, 0.196, 0.0), (0.0060, 0.2060, 0.0), (-0.0020, 0.2125, 0.0), (-0.0160, 0.2150, 0.0)):
        row = []
        for k, (x, y) in enumerate(kaydir(balik_hatti(0.0, count), grow)):
            wave = 0.5 - 0.5 * math.cos(2 * math.pi * k / 10)
            row.append(m.bm.verts.new((x, y, high - fall * (0.010 + drops[k // 10 % 10] * wave ** 1.4))))
        rows.append(row)
    # Üst yüz kuyruğun dibinden ikiye bölünür: iki renk, tek parça
    tail = [k for k, vert in enumerate(rows[-1]) if vert.co.x > 0.212]
    first, last = tail[0] - 1, tail[-1] + 1
    caps = [m.bm.faces.new(rows[-1][first:last + 1]), m.bm.faces.new(rows[-1][last:] + rows[-1][:first + 1])]
    m._finish(m._stitch(rows, count) + caps, lambda c, n: "pembe" if c.x > 0.212 else "bebek_mavi", None)
    # Kuyruğun dibindeki krema şeridi ve kuyruk çizgileri
    m.tube(curve([(0.214, -0.0760, 0.196), (0.214, -0.0660, 0.2140), (0.206, 0, 0.2150), (0.214, 0.0660, 0.2140), (0.214, 0.0760, 0.196)], 4), 0.0085, "beyaz", sides=8)
    for y, bend in ((0.112, 0.050), (0.050, 0.020), (-0.050, -0.020), (-0.112, -0.050)):
        m.tube(curve([(0.302, y - bend * 0.7, 0.2150), (0.345, y, 0.2150), (0.392, y + bend * 0.6, 0.2150)], 4), [0.0030] + [0.0060] * 7 + [0.0030], "beyaz", sides=6)
    # Makaron pullar
    for row in range(5):
        for k in range(-2, 3):
            x, y = 0.158 - 0.050 * row, 0.0560 * k + 0.0280 * (row % 2)
            if abs(y) < 0.182 * math.cos((x + 0.110) / 0.300 * 1.30) - 0.022 and not (row == 4 and abs(y) > 0.10):
                boncuk(m, 0.0290, 0.0125, ("beyaz", "pembe", "bebek_mavi")[(row + k) % 3], move(x, y, 0.2120), 14)
    top = move(0, 0, 0.2150) @ YUKARI
    surat(m, 0.2350, "kahkaha", top @ move(-0.2350, 0, 0.0060), yanak="pembe", kabarik=1.0, n=26)
    edge = balik_hatti(0.0190, 26)
    for k, (x, y) in enumerate(edge):
        kremali(m, 0.0205 if k % 2 else 0.0215, move(x, y, 0.0365), "beyaz" if k % 2 else "pembe")
        if k % 2 == 0:
            boncuk(m, 0.0110, 0.0125, "cilek", move(x, y, 0.0680), 12)
    m.hull_box((1.120, 0.600, 0.034), (0, 0, 0.017))
    m.hull([(x, y * s, z) for x, y in ((-0.405, 0.050), (-0.330, 0.150), (-0.110, 0.205), (0.120, 0.120), (0.235, 0.060)) for s in (-1, 1) for z in (0.034, 0.216)])
    m.hull([(x, y * s, z) for x, y in ((0.200, 0.060), (0.440, 0.215), (0.410, 0.100)) for s in (-1, 1) for z in (0.034, 0.214)])
    lean, lift = math.radians(PASTA_LEAN), 0.232
    tilt = move(0, 0, lift) @ turn("X", PASTA_LEAN)
    m.bm.transform(tilt)
    m.hulls = [[tilt @ point for point in hull] for hull in m.hulls]
    # Eğik altlık: yandan bakınca kama biçiminde, yanlarında birer kalp
    side = Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
    wedge = [(-0.232, 0.0), (0.232, 0.0)] + [(t * math.cos(lean), lift + t * math.sin(lean)) for t in (0.283, -0.283)]
    m.prism(wedge, -0.505, 0.505, "pembe", radius=0.010, steps=3, matrix=side)
    m.hull([(x, y, z) for x in (-0.505, 0.505) for y, z in wedge])
    for s in (-1, 1):
        kalpcik(m, 0.1300, 0.0080, "beyaz", move(s * 0.5050, 0.0700, 0.1150) @ turn("Z", s * 90), nokta=36)
    for k in range(27):
        boncuk(m, 0.0190, 0.0200, "beyaz", move(-0.494 + 0.038 * k, -0.2380, 0))
    # "1" biçimli mum: kedi geleli bir yıl oldu
    base = tilt @ Vector((-0.080, 0, 0.206))
    kremali(m, 0.0330, tilt @ move(-0.080, 0, 0.2130) @ Matrix.Diagonal((1, 1, 0.55, 1)), n=18)
    one = yuvarla([(-0.0190, 0), (0.0190, 0), (0.0190, 0.1290), (-0.0040, 0.1290), (-0.0430, 0.0960), (-0.0270, 0.0740), (-0.0190, 0.0830)], 0.26, 3)
    spot = Matrix.Translation(base)
    tombul(m, one, 0.0260, "pembe", spot, kat=3, daralma=0.16, orta=(0, 0.0640))
    for x, z in ((0.0060, 0.0340), (-0.0060, 0.0560), (0.0070, 0.0780), (0.0050, 0.1070), (-0.0190, 0.0950)):
        for s in (0, 180):
            mercek(m, 0.0056, 0.0056, 0.0012, "beyaz", spot @ move(x, -0.0128 if s == 0 else 0.0128, z) @ turn("Z", s), n=12, kat=1)
    m.tube([(0.004, 0, 0.126), (0.004, 0, 0.142)], 0.0018, "cikolata", sides=6, matrix=spot)
    m.lathe(curve([(0, 0.1370), (0.0066, 0.1405), (0.0098, 0.1495), (0.0078, 0.1600), (0.0030, 0.1710), (0, 0.1745)], 2), "isik", segments=16, matrix=spot @ move(0.004, 0, 0))
    # Önünde çikolata plaka: kedinin adını oyun yazar
    m.box((0.400, 0.014, 0.090), (0, 0, 0.045), "cikolata", radius=0.006, steps=3, matrix=move(0, -0.300, 0.002) @ turn("X", -20))


@item(malzeme="yumusak", katman="sabit")
def parti_masasi(m):
    """Alçak kutlama masası: yere kadar inen kıvrımlı örtü, üstünde dantel, önünde kalpli flamalar. Kedi önünde durunca üstünü görür."""
    a, b, top, n = 0.700, 0.430, 0.300, 224
    power = 4.5

    def spot(k, grow, z):
        c, d = math.cos(2 * math.pi * k / n), math.sin(2 * math.pi * k / n)
        size = (abs(c) ** power + abs(d) ** power) ** (-1 / power)
        return Vector(((a + grow) * c * size, (b + grow) * d * size, z))

    def fold(k, t):
        return 0.008 + 0.028 * t * (0.5 + 0.5 * math.sin(2 * math.pi * k * 28 / n)) + 0.012 * t
    # Üst yüz ve eteğin kıvrımları tek parça örtüdür.
    rings = [[m.bm.verts.new((0, 0, top))]]
    for share in (0.60, 0.95):
        rings.append([m.bm.verts.new((spot(k, 0, top).x * share, spot(k, 0, top).y * share, top)) for k in range(n)])
    rings.append([m.bm.verts.new(spot(k, 0.004, top - 0.005)) for k in range(n)])
    for t in (0.10, 0.32, 0.55, 0.775, 0.825, 0.94, 1.0):
        hem = 0.016 if t == 1.0 else 0.0
        rings.append([m.bm.verts.new(spot(k, fold(k, t), top - 0.006 - (top - 0.010) * t + hem * abs(math.sin(math.pi * k * 28 / n)))) for k in range(n)])
    m._finish(m._stitch(rings, n), lambda c, _n: "renkli_mat" if c.z < 0.055 else ("beyaz" if c.z < 0.068 else "kumas"), None)
    # Dantel üst örtü: kenarı taraklı, etekle birlikte kıvrılır
    lace = []
    for share, z in ((0.970, 0.3006), (0.985, 0.3022)):
        lace.append([m.bm.verts.new((spot(k, 0, z).x * share, spot(k, 0, z).y * share, z)) for k in range(n)])
    lace.append([m.bm.verts.new(spot(k, 0.0078, top - 0.0040)) for k in range(n)])
    for t in (0.10, 0.20, 1.0):
        row = []
        for k in range(n):
            u = 0.17 + 0.115 * abs(math.sin(math.pi * k * 14 / n)) ** 0.7 if t == 1.0 else min(t, 0.16)
            row.append(m.bm.verts.new(spot(k, fold(k, u) + 0.0048, top - 0.006 - (top - 0.010) * u)))
        lace.append(row)
    m._finish(m._stitch(lace, n), "pembe", None)
    # Çepeçevre kalpli flamalar: örtüyü izleyen sarkık ipler, uçlarında fiyonk
    colors = ("cilek", "limonata", "bebek_mavi", "lila")

    def yer(degree, away, z):
        """Masanın kenarında bir nokta ve oradan dışarı bakan eksen."""
        c, d = math.cos(math.radians(degree)), math.sin(math.radians(degree))
        size = (abs(c) ** power + abs(d) ** power) ** (-1 / power)
        x, y = c * size, d * size
        out = Vector((math.copysign(abs(x) ** (power - 1), x) / a, math.copysign(abs(y) ** (power - 1), y) / b, 0)).normalized()
        return move(a * x + out.x * away, b * y + out.y * away, z) @ turn("Z", math.degrees(math.atan2(out.y, out.x)) + 90)
    corner, count, first = 45.0, 14, 0
    for start, stop in ((-90, -corner), (-90, corner - 180), (90, corner), (90, 180 - corner), (-corner, corner), (180 - corner, 180 + corner)):
        line = [yer(start + (stop - start) * k / 60, 0, 0).to_translation() for k in range(61)]
        walk = [0.0]
        for p, q in zip(line, line[1:]):
            walk.append(walk[-1] + (q - p).length)
        rope = []
        for k in range(count + 1):
            t = k / count
            i = next(j for j in range(60) if walk[j + 1] >= walk[-1] * t - 1e-9)
            share = (i + (walk[-1] * t - walk[i]) / (walk[i + 1] - walk[i])) / 60
            rope.append(yer(start + (stop - start) * share, 0.0170 + 0.048 * t * (1 - t), top - 0.030 - 0.200 * t * (1 - t)))
        m.tube([place.to_translation() for place in rope], 0.0026, "beyaz", sides=5)
        for k in range(1, count, 2):
            tombul(m, kalp_cizgisi(0.0600, 24), 0.0090, colors[(k // 2 + first) % 4], rope[k] @ move(0, 0, -0.0190), kat=1, daralma=0.22)
        first += 1
    for degree in (-90, 90, corner, -corner, 180 - corner, 180 + corner):
        fiyonkcuk(m, 0.1000 if abs(degree) == 90 else 0.0800, "cilek", yer(degree, 0.0150, top - 0.032))
    m.hull([(x * p, y * q, z) for p, q in ((a, b * 0.72), (a * 0.80, b)) for x in (-1, 1) for y in (-1, 1) for z in (0, top)])


@item(kutle=0.10, malzeme="yumusak", tasinir=True, yenir=True)
def kapkek(m):
    """Parti kapkeki: kıvrımlı kâğıt kalıp, döne döne sıkılmış krema, tepesinde küçük balık bisküvi."""
    cevir(m, [(0, 0.0008), (0.0212, 0.0008), (0.0222, 0), (0.0298, 0.0315), (0.0280, 0.0322), (0, 0.0300)], "renkli", 44, bicim=lambda a, r, z: (r + 0.0010 * math.cos(22 * a) * (r > 0.02), z))
    cevir(m, curve([(0.0270, 0.0290), (0.0306, 0.0325), (0.0300, 0.0385), (0.0230, 0.0430)], 3) + [(0, 0.0440)], "hamur", 28)
    path, wide = [], []
    for k in range(76):
        t = k / 75
        r = 0.0192 * (1 - t) ** 0.75
        path.append((r * math.cos(k * 0.27), r * math.sin(k * 0.27), 0.0450 + 0.0235 * t))
        wide.append(0.0098 * (1 - 0.70 * t))
    m.tube(path, wide, "krema", sides=12)
    m.ball(1.0, (0, 0, 0.0480), "krema", scale=(0.0160, 0.0160, 0.0140), segments=12)
    fish = move(0.0010, 0.0015, 0.0765) @ turn("Z", -18) @ turn("X", -8) @ turn("Y", -10)
    tombul(m, balikcik_cizgisi(0.0380), 0.0090, "gok", fish, kat=3, daralma=0.34, orta=(-0.0050, 0))
    for y in (-1, 1):
        mercek(m, 0.0016, 0.0020, 0.0010, "goz_siyah", fish @ move(-0.0110, 0.0040 * y, 0.0022) @ turn("Z", 0 if y < 0 else 180), n=12, kat=1)
        m.tube([fish @ Vector((-0.0062 + 0.0022 * math.sin(math.pi * k / 5), 0.0044 * y, 0.0040 - 0.0016 * k)) for k in range(6)], 0.0005, "goz_siyah", sides=4)
    for k in range(9):
        # Krema dalgasına serpilmiş inci şekerler
        spot = turn("Z", 40 * k + 14)
        kondur(m, lambda g: boncuk(g, 0.0021, 0.0022, ("gok", "hamur", "renkli")[k % 3], turn("X", 90), 9), spot @ move(0, 0, 0.0480 + 0.0060 * (k % 2)), uzak=0.1)
    m.hull_rings([(0.0215, 0), (0.0310, 0.034), (0.0270, 0.050), (0.0080, 0.070)], sides=12)


def hediye_kutusu(m, w, h, bow, desen):
    """Kapaklı, kurdeleli kutu; bow fiyonğun boyu. desen: puantiye ya da kalp."""
    r = w * 0.035
    m.box((w, w, h * 0.84), (0, 0, h * 0.42), "renkli", radius=r, steps=3)
    lid = h * 0.24
    m.box((w + 0.010, w + 0.010, lid), (0, 0, h - lid / 2 + 0.0015), "renkli", radius=r, steps=3)
    band = w * 0.17
    for angle in (0, 90):
        spin = turn("Z", angle)
        m.box((w + 0.0145, band, 0.0060), (0, 0, h + 0.0010), "krem", radius=0.0028, steps=2, matrix=spin)
        for s in (-1, 1):
            m.box((0.0060, band, h * 0.80), (s * (w / 2 + 0.0002), 0, h * 0.40), "krem", radius=0.0028, steps=2, matrix=spin)
            m.box((0.0060, band, lid + 0.0030), (s * (w / 2 + 0.0052), 0, h - lid / 2 + 0.0012), "krem", radius=0.0028, steps=2, matrix=spin)
    for side in range(4):
        spin = turn("Z", 90 * side)
        for s in (-1, 1):
            for i, (x, z) in enumerate(((0.210, 0.150), (0.360, 0.330), (0.210, 0.510), (0.360, 0.690)) if desen == "puantiye" else ((0.290, 0.200), (0.290, 0.520))):
                spot = spin @ move(s * x * w, -w / 2, z * h)
                if desen == "puantiye":
                    mercek(m, w * 0.044, w * 0.044, w * 0.009, "krem", spot, n=14, kat=0)
                else:
                    kalpcik(m, w * 0.150, w * 0.016, "krem", spot @ turn("Y", s * 10 * (1 if i else -1)), nokta=28)
    # Fiyonk: içi boş dört ilmek, iki uç, bir düğüm
    for k, (angle, long, tall) in enumerate(((24, 1.0, 1.0), (204, 1.0, 1.0), (-38, 0.80, 0.86), (142, 0.80, 0.86))):
        size, high = w * 0.40 * long, bow * tall
        loop = curve([(0.10, 0.10), (0.46, 0.06), (0.88, 0.22), (1.0, 0.52), (0.82, 0.86), (0.46, 0.80), (0.08, 0.30)], 3)
        m.tube([(size * x, 0, h + 0.0040 + (high - 0.0060) * z) for x, z in loop], [band * (0.30 + 0.26 * math.sin(math.pi * i / (len(loop) - 1))) for i in range(len(loop))], "krem", sides=8, flat=0.18, wide=(0, 1, 0), matrix=turn("Z", angle))
    for angle in (76, 298):
        m.tube([(0, 0, h + 0.0100), (w * 0.12, 0, h + 0.0080), (w * 0.30, 0, h + 0.0062), (w * 0.40, 0, h + 0.0060)], [band * 0.24, band * 0.32, band * 0.36, band * 0.40], "krem", sides=6, flat=0.16, wide=(0, 1, 0), matrix=turn("Z", angle))
    m.ball(1.0, (0, 0, h + bow * 0.26), "krem", scale=(band * 0.62, band * 0.62, bow * 0.30), segments=16)
    m.hull_box((w + 0.008, w + 0.008, h + 0.0030), (0, 0, (h + 0.0030) / 2))
    m.hull_rings([(w * 0.24, h), (w * 0.20, h + bow * 0.96)], sides=8)


@item(kutle=0.22, malzeme="kagit", tasinir=True)
def hediye(m):
    """Puantiyeli küçük hediye."""
    hediye_kutusu(m, 0.145, 0.118, 0.040, "puantiye")


@item(kutle=0.9, malzeme="kagit", katman="mobilya")
def hediye_buyuk(m):
    """Kalpli büyük hediye; üstüne küçük kutu konabilir."""
    hediye_kutusu(m, 0.300, 0.238, 0.057, "kalp")


def balon_dugumu(m, paint, matrix):
    """Balonun altındaki küçük düğüm."""
    cevir(m, [(0, -0.0030), (0.0115, -0.0030), (0.0120, 0.0), (0.0045, 0.0110), (0.0070, 0.0200), (0, 0.0200)], paint, 12, matrix)


@item(malzeme="yumusak", katman="sabit")
def balonlar(m):
    """Uyuyan buluta bağlı balon demeti: kedi, kalp, yıldız ve iki yuvarlak."""
    kubbe(m, 0.0400, 0.0440, "beyaz", None, 22)
    for x, y, r, tall in ((-0.0330, 0.0020, 0.0230, 0.0290), (0.0330, 0.0020, 0.0230, 0.0310), (-0.0150, 0.0240, 0.0260, 0.0370), (0.0170, 0.0230, 0.0250, 0.0350)):
        kubbe(m, r, tall, "beyaz", move(x, y), 16, 4)
    m.ball(1.0, (0, 0.0030, 0.0440), "beyaz", scale=(0.0170, 0.0160, 0.0130), segments=16)
    yuz_kondur(m, 0.0520, move(0, 0, 0.0185), "uykulu", uzak=0.2, kabarik=1.3)
    for x, y, z, name, spin, low in ((-0.170, 0.020, 1.290, "pembe", 8, 0.112), (0.150, 0.060, 1.370, "bebek_mavi", 0, 0.138), (0.010, -0.120, 1.170, "limonata", -6, 0.0845), (-0.010, 0.120, 1.490, "cilek", 0, 0.0930), (0.210, -0.090, 1.140, "lila", 0, 0.138)):
        spot = move(x, y, z) @ turn("Z", spin)
        m.tube(curve([(0, 0.0030, 0.0550), (x * 0.25, y * 0.25, 0.380), (x * 0.70, y * 0.70, 0.760), (x, y, z - low - 0.012)], 4), 0.0015, "beyaz", sides=4)
        balon_dugumu(m, name, move(x, y, z - low - 0.0160))
        if name == "pembe":
            tombul(m, kedi_cizgisi(0.2500, 0.2280, 56), 0.1500, name, spot, kat=5, daralma=0.46, orta=(0, -0.012))
            yuz_kondur(m, 0.1500, spot @ move(0, 0, -0.0180), "mutlu", uzak=0.2, biyik=True, kabarik=0.8, n=22)
        elif name == "limonata":
            tombul(m, yildiz_cizgisi(0.2500, 0.62, 5, 0.40, 4), 0.1100, name, spot, kat=4, daralma=0.55, orta=(0, 0))
        elif name == "cilek":
            tombul(m, kalp_cizgisi(0.2300, 44), 0.1300, name, spot, kat=5, daralma=0.50)
            kondur(m, lambda g: mercek(g, 0.0110, 0.0240, 0.0022, "beyaz", n=18, kat=1), spot @ move(-0.0560, 0, 0.0420) @ turn("Y", 34), uzak=0.2, gom=-0.0006)
        else:
            m.lathe(curve([(0, -0.138), (0.012, -0.135), (0.056, -0.090), (0.099, -0.010), (0.094, 0.062), (0.054, 0.106), (0, 0.120)], 3), name, segments=26, matrix=spot)
            if name == "bebek_mavi":
                for row, (high, count) in enumerate(((0.055, 7), (-0.005, 7), (-0.062, 7))):
                    for k in range(count):
                        kondur(m, lambda g: mercek(g, 0.0135, 0.0135, 0.0022, "beyaz", n=16, kat=1), spot @ turn("Z", 360 * (k + 0.5 * (row % 2)) / count) @ move(0, 0, high), uzak=0.2, gom=-0.0006)
            else:
                kondur(m, lambda g: mercek(g, 0.0100, 0.0230, 0.0022, "beyaz", n=18, kat=1), spot @ turn("Z", -24) @ move(0, 0, 0.0480) @ turn("Y", 14), uzak=0.2, gom=-0.0008)
    m.hull_rings([(0.052, 0), (0.052, 0.012), (0.012, 0.057)])


def dil(m, yol, en, kalin, paint, matrix=None, uc=0.30):
    """Sarkan yumuşak dil: yol (y, z) noktaları, en tam genişliği, uc yolun yuvarlak ucuna giden payı; ortası oluklu."""
    path, rings = curve([(0.0, y, z) for y, z in yol], 4), []
    walked = [0.0]
    for a, b in zip(path, path[1:]):
        walked.append(walked[-1] + math.dist(a, b))
    across = [math.sin(math.pi / 2 * k / 5) for k in range(-5, 6)]
    for i, (_, y, z) in enumerate(path):
        t = walked[i] / walked[-1]
        half = en / 2 * (math.sqrt(max(0.0, 1 - ((t - 1 + uc) / uc) ** 2)) if t > 1 - uc else 1.0)
        near, far = path[max(i - 1, 0)], path[min(i + 1, len(path) - 1)]
        dy, dz = far[1] - near[1], far[2] - near[2]
        size = math.hypot(dy, dz)
        up = (dz / size, -dy / size)
        thick = kalin / 2 * min(1.0, 0.25 + half / en * 1.6)

        def at(u, side):
            high = side * thick * (1 - abs(u) ** 3) - (thick * 0.55 * math.exp(-(u / 0.16) ** 2) if side > 0 else 0.0)
            return m.bm.verts.new((u * max(half, en * 0.03), y + up[0] * high, z + up[1] * high))
        rings.append([at(u, 1) for u in across] + [at(u, -1) for u in across[-2:0:-1]])
    m._finish(m._stitch(rings, len(rings[0])) + [m.bm.faces.new(rings[0]), m.bm.faces.new(rings[-1])], paint, matrix)


def ip_direk(m, x, y, low, high, n=12):
    """İp sarılı tırmanma direği: her sarım bir boğum."""
    turns, outline = round((high - low) / 0.034), []
    step = (high - low) / turns
    for k in range(turns):
        outline += [(0.0465, low + step * k), (0.0520, low + step * (k + 0.30)), (0.0520, low + step * (k + 0.70))]
    m._finish(m._stitch([[m.bm.verts.new((x + r * math.cos(a), y + r * math.sin(a), z)) for a in (2 * math.pi * s / n for s in range(n))] for r, z in outline + [(0.0465, high)]], n), "sisal", None)
    m.hull_rings([(0.052, low), (0.052, high)], sides=10, center=(x, y))


def basamak(m, x, y, z, a, b, etek=0):
    """Tırmanma basamağı: şişkin minder, krem biyesi, istenirse altında taraklı etek; z minderin ortası."""
    m.loft([(a - 0.016, b - 0.016, z - 0.018, x, y), (a - 0.003, b - 0.003, z - 0.011, x, y), (a, b, z - 0.002, x, y), (a - 0.002, b - 0.002, z + 0.008, x, y), (a - 0.010, b - 0.010, z + 0.0155, x, y), (a - 0.026, b - 0.026, z + 0.0180, x, y)], "renkli_mat", power=3.4, segments=44)

    def rim(t, grow=0.0):
        c, s = math.cos(t), math.sin(t)
        size = (abs(c) ** 3.4 + abs(s) ** 3.4) ** (-1 / 3.4)
        return x + (a + grow) * c * size, y + (b + grow) * s * size
    m.tube([(*rim(2 * math.pi * k / 44), z - 0.002) for k in range(44)], 0.0050, "krem", sides=5, closed=True)
    if etek:
        line = esit_aralik([rim(2 * math.pi * k / 96, -0.006) for k in range(96)], etek * 5)
        rows = []
        for grow, flat in ((0.0030, True), (0.0040, False), (0.0005, False), (0.0, True)):
            rows.append([m.bm.verts.new((x + (px - x) * (1 + grow / a), y + (py - y) * (1 + grow / b), z - 0.0120 if flat else z - 0.0220 - 0.0200 * math.sin(math.pi * (k % 5) / 5) ** 0.8)) for k, (px, py) in enumerate(line)])
        m._finish(m._stitch(rows, len(line)), "krem", None)
    m.hull([(*rim(2 * math.pi * (k + 0.5) / 16, -0.004), z + h) for k in range(16) for h in (-0.018, 0.018)])


@item(malzeme="yumusak", katman="sabit", tirmala=True)
def kedi_evi(m):
    """Tırmanılan kedi evi: yuvası ağzını kocaman açmış bir kedi, girişi ağzı; iki ip sarılı direk, üç basamak."""
    m.box((0.760, 0.560, 0.050), (0, 0, 0.025), "renkli_mat", radius=0.020, steps=4)
    for post in ((-0.240, 0.130, 0.050, 1.180), (0.250, 0.120, 0.050, 0.780), (0.220, -0.150, 0.050, 0.420)):
        ip_direk(m, *post)
    # Yuva: önünde yuvarlak giriş, yanlarında kalp pencere
    w, d, low, high = 0.420, 0.400, 0.050, 0.430
    cx, cy, middle, tall, hole = -0.150, -0.050, 0.240, 0.380, 0.125
    front = cy - d / 2
    heart = [(x, z + 0.030) for x, z in kalp_cizgisi(0.110, 34)]
    for s in (-1, 1):
        delikli(m, kutu_cizgisi(d, tall, 0.004, 1), heart, 0.022, "renkli_mat", move(cx + s * w / 2, cy, middle) @ turn("Z", 90), orta=(0, 0.034), nokta=36)
        m.hull_box((0.022, d, tall), (cx + s * w / 2, cy, middle))
    m.box((w, 0.022, tall), (cx, cy + d / 2, middle), "renkli_mat", radius=0.004, steps=1)
    m.hull_box((w, 0.022, tall), (cx, cy + d / 2, middle))
    delikli(m, kutu_cizgisi(w, tall, 0.004, 1), oval_cizgisi(hole, hole, 48), 0.022, "renkli_mat", move(cx, front, middle), nokta=48)
    for x in (-1, 1):
        m.hull_box((w / 2 - hole + 0.010, 0.022, tall), (cx + x * (w / 4 + hole / 2), front, middle))
        for y in (front, cy + d / 2):
            m.tube([(cx + x * w / 2, y, low), (cx + x * w / 2, y, high)], 0.0165, "renkli_mat", sides=14)
    m.hull_box((w, 0.022, middle - hole - low + 0.010), (cx, front, (low + middle - hole) / 2))
    face = move(cx, front - 0.0110, middle)
    m.tube([(hole * math.cos(a), 0.001, hole * math.sin(a)) for a in (2 * math.pi * k / 38 for k in range(38))], 0.0130, "krem", sides=9, closed=True, matrix=face)
    for s in (-1, 1):
        # Gözler, yanaklar, bıyıklar: giriş kedinin açık ağzı
        mercek(m, 0.0165, 0.0215, 0.0060, "goz_siyah", face @ move(s * 0.1660, 0, 0.1090), n=22)
        mercek(m, 0.0066, 0.0076, 0.0026, "beyaz", face @ move(s * 0.1660 - 0.0050, -0.0042, 0.1172), n=12, kat=0)
        mercek(m, 0.0032, 0.0034, 0.0022, "beyaz", face @ move(s * 0.1660 + 0.0060, -0.0042, 0.1000), n=8, kat=0)
        mercek(m, 0.0190, 0.0120, 0.0034, "yanak", face @ move(s * 0.1740, 0, 0.0660), n=16, kat=2)
        for lift, lean in ((0.0240, 0.010), (-0.0020, -0.006)):
            m.tube([(s * (0.1520 + 0.0120 * k), -0.0010, lift + lean * k / 4) for k in range(5)], [0.0024, 0.0026, 0.0026, 0.0024, 0.0014], "goz_siyah", sides=5, matrix=face)
        patik(m, 0.0370, move(cx + s * 0.1700, front + 0.0020, 0.0490))
        kulakcik(m, 0.1150, 0.0850, "renkli_mat", "yanak", move(cx + s * 0.1620, front + 0.0300, 0.4520) @ turn("Y", s * 10), n=18)
    # Dili: yalnız süs, girişin altından sarkar
    dil(m, [(0.0250, -0.1130), (0.0050, -0.1080), (-0.0140, -0.1140), (-0.0190, -0.1300), (-0.0120, -0.1580), (-0.0060, -0.1800)], 0.1000, 0.0110, "yanak", face, uc=0.42)
    # Kapının üstünde ad levhası: adı oyun yazar, yüzü yazının hemen arkasında kalmalı
    plaka(m, kutu_cizgisi(0.300, 0.046, 0.020, 5), -0.0010, 0.0014, "kakao", face @ move(0, 0, 0.402 - middle) @ turn("X", 90), pah=0.0006, kat=1)
    basamak(m, cx, cy, 0.445, 0.250, 0.235)
    basamak(m, 0.235, 0.020, 0.795, 0.200, 0.230, 20)
    basamak(m, -0.215, 0.090, 1.195, 0.215, 0.180, 18)
    basamak(m, 0.225, -0.160, 0.430, 0.150, 0.110, 12)
    # Üst basamaktan sarkan balık oyuncak
    m.tube([(-0.036, 0.020, 1.186), (-0.036, 0.020, 1.004)], 0.0016, "krem", sides=5)
    toy = move(-0.036, 0.020, 0.950) @ turn("Z", 40) @ turn("Y", 90)
    tombul(m, balikcik_cizgisi(0.110), 0.0300, "ordek", toy, kat=3, daralma=0.42, orta=(-0.0140, 0))
    for s in (0, 180):
        kondur(m, lambda g: mercek(g, 0.0042, 0.0052, 0.0020, "goz_siyah", n=12, kat=1), toy @ move(-0.0330, 0, 0.0040) @ turn("Z", s), uzak=0.1)
    m.hull_box((0.760, 0.560, 0.050), (0, 0, 0.025))


@item(kutle=0.22, malzeme="metal", tasinir=True)
def mama_kabi(m):
    """Boş mama kabı: arkasında iki kedi kulağı, önünde kabartma balık. Oyun içine süt doldurabilir."""
    cevir(m, [(0, 0.004), (0.060, 0.004), (0.071, 0, 0.002), (0.0785, 0.008, 0.005), (0.0745, 0.0260, 0.010), (0.0665, 0.0400, 0.003), (0.0640, 0.0420, 0.002), (0.0610, 0.0400, 0.002)], "renkli", 44)
    cevir(m, [(0.0612, 0.0402), (0.0570, 0.0340, 0.004), (0.0520, 0.0145, 0.007), (0.0420, 0.0112, 0.003), (0, 0.0110)], "beyaz", 44)
    for s in (-1, 1):
        # Kulaklar yassı ve kenarın kavsinde: dipleri cidarın içinde kalır
        kulakcik(m, 0.0370, 0.0370, "renkli", "yanak", turn("Z", s * -36) @ move(0, 0.0690, 0.0270) @ Matrix.Diagonal((1, 0.60, 1, 1)), n=18)
    front = move(0, 0, 0.0205)
    kondur(m, lambda g: sisir(g, balikcik_cizgisi(0.0440, 11), 0.0024, "beyaz", kat=2, daralma=0.30, orta=(-0.0050, 0)), front, uzak=0.2)
    kondur(m, lambda g: mercek(g, 0.0017, 0.0021, 0.0008, "renkli", n=10, kat=0), front @ move(-0.0125, 0, 0.0020), uzak=0.2)
    for s in (-1, 1):
        for k in (1, 2):
            kondur(m, lambda g: kalpcik(g, 0.0150, 0.0020, "beyaz", nokta=26), turn("Z", s * (4 + 31 * k)) @ front, uzak=0.2)
    m.hull_rings([(0.074, 0), (0.078, 0.007), (0.066, 0.041)])


# --- Mutfağa ek --------------------------------------------------------------------------

def biscuit(k):
    """Kavanozdaki kurabiye; damla çikolatalı."""
    def build(m):
        a = k * 2.2
        spot = move(0.026 * math.cos(a), 0.026 * math.sin(a), 0.014 + 0.017 * k) @ turn("X", 14 * math.sin(k * 1.7)) @ turn("Y", 12 * math.cos(k))
        m.lathe([(0, 0), (0.0270, 0), (0.0294, 0.0045), (0.0262, 0.0088), (0, 0.0104)], "hamur", segments=15, matrix=spot)
        for i in range(4):
            b = i * 1.9 + k
            m.lathe([(0.0038, 0), (0.0026, 0.0022), (0, 0.0028)], "goz_siyah", segments=6, matrix=spot @ move(0.0165 * math.cos(b) * (0.4 + 0.12 * i), 0.0165 * math.sin(b) * (0.4 + 0.12 * i), 0.0094))
    build.__name__ = f"kurabiye_{k}"
    return build


@item(pieces=13, seed=61, kutle=0.95, malzeme="seramik", kirilma=2.0, whole=tuple(biscuit(k) for k in range(7)))
def kurabiye_kavanozu(m):
    """Kedi başlı kurabiye kavanozu: kapağı başının tepesi, tutacağı bir kurabiye; önünde patileri."""
    cevir(m, [(0, 0.004), (0.0540, 0.004)] + curve([(0.0580, 0), (0.0715, 0.0200), (0.0800, 0.0720), (0.0725, 0.1230), (0.0610, 0.1450)], 3) + [(0.0585, 0.1470)] + curve([(0.0550, 0.1440), (0.0680, 0.1210), (0.0740, 0.0720), (0.0650, 0.0230), (0.0480, 0.0120)], 2) + [(0, 0.0120)], "renkli", 36, adim=1)
    # Kapak
    cevir(m, [(0, 0.1400), (0.0530, 0.1400), (0.0540, 0.1470), (0.0640, 0.1475)] + curve([(0.0655, 0.1500), (0.0560, 0.1630), (0.0340, 0.1720), (0.0120, 0.1750)], 3) + [(0, 0.1755)], "renkli", 36, adim=1)
    m.tube(ring(0.0640, 0.1475, 36), 0.0028, "beyaz", sides=6, closed=True)
    kulakciklar(m, 0.0400, 0.0420, 0.0720, "renkli", "yanak", move(0, 0, 0.1560), yatik=20)
    cookie = move(0, 0, 0.1850) @ turn("X", 90)
    cevir(m, [(0, -0.0052), (0.0128, -0.0052, 0.003), (0.0150, 0.0, 0.003), (0.0128, 0.0052, 0.003), (0, 0.0060)], "hamur", 20, cookie, adim=1)
    for x, z in ((-0.0060, 0.0050), (0.0050, 0.0060), (0.0010, -0.0010), (0.0075, -0.0030)):
        boncuk(m, 0.0020, 0.0016, "goz_siyah", cookie @ move(x, z, 0.0052), 8)
    # Yüz: ağzın çevresi beyaz
    face = move(0, 0, 0.0920)
    kondur(m, lambda g: kabart(g, birlesik_cizgi([(-0.0108, -0.0180, 0.0152), (0.0108, -0.0180, 0.0152)], 30, (0, -0.0180)), 0.0032, "beyaz", pah=0.16, kat=2, ic=1, orta=(0, -0.0180)), face, kapali=True, uzak=0.2)
    yuz_kondur(m, 0.0900, face, "mutlu", agiz=None, biyik=True, kapali=True, uzak=0.2)
    kondur(m, lambda g: mercek(g, 0.0046, 0.0034, 0.0022, "yanak", n=12, kat=1), face @ move(0, 0, -0.0090), kapali=True, uzak=0.2)
    agizcik(m, 0.0190, face @ move(0, 0, -0.0170))
    for s in (-1, 1):
        patik(m, 0.0170, move(s * 0.0270, -0.0560, 0), "beyaz")
    bagla(m)
    m.hull_rings([(0.058, 0), (0.080, 0.070), (0.068, 0.135), (0.062, 0.152)])
    m.hull_rings([(0.060, 0.150), (0.030, 0.174), (0.012, 0.199)], sides=10)


@item(kutle=0.09, malzeme="yumusak", tasinir=True)
def havuc(m):
    """Uyuyan tombul havuç: ucu da yere değecek kadar eğik yatar."""
    lay = turn("X", 83.7)
    side = curve([(0, -0.0870), (0.0052, -0.0830), (0.0120, -0.0520), (0.0190, -0.0100), (0.0245, 0.0360), (0.0236, 0.0520), (0.0130, 0.0650), (0, 0.0660)], 3)
    m.lathe(side, "turuncu", segments=28, matrix=lay)
    for z, a in ((-0.0560, 30), (-0.0380, -45), (-0.0300, 130), (-0.0480, 200), (0.0100, 110), (0.0300, -115), (0.0000, -100)):
        # Havucun üstündeki kısa çizgiler
        kondur(m, lambda g: g.tube([(0.0052 * math.cos(t), 0, 0.0014 * math.sin(t)) for t in (math.pi * k / 5 for k in range(6))], [0.0003, 0.0006, 0.0007, 0.0007, 0.0006, 0.0003], "goz_siyah", sides=5), lay @ turn("Z", 180 + a) @ move(0, 0, z), uzak=0.1, gom=-0.0002)
    yuz_kondur(m, 0.0400, lay @ turn("Z", 180) @ move(0, 0, 0.0230), "uykulu", uzak=0.1, kabarik=1.4, gom=-0.0002)
    for k in range(6):
        a = math.radians(60 * k + 30)
        long, out = (0.0560, 0.0130) if k % 2 else (0.0480, 0.0190)
        c, s = math.cos(a), math.sin(a)
        m.tube(curve([(0.003 * c, 0.003 * s, 0.0600), (out * 0.55 * c, out * 0.45 * s, 0.0600 + long * 0.40), (out * c, out * 0.72 * s, 0.0600 + long)], 4), [0.0024, 0.0036, 0.0050, 0.0062, 0.0070, 0.0072, 0.0066, 0.0050, 0.0022], "yaprak" if k % 2 else "yaprak_acik", sides=9, flat=0.62, wide=(-s, c, 0), matrix=lay)
    m.hull_rings([(0.0052, -0.0840), (0.0120, -0.0520), (0.0190, -0.0100), (0.0245, 0.0360), (0.0160, 0.0630)], sides=12, matrix=lay @ turn("Z", 15))
    m.hull_rings([(0.010, 0.0640), (0.019, 0.1140)], sides=6, matrix=lay)
    lift = move(0, 0, -min(point.z for hull in m.hulls for point in hull))
    m.bm.transform(lift)
    m.hulls = [[lift @ point for point in hull] for hull in m.hulls]


@item(kutle=0.10, malzeme="yumusak", tasinir=True)
def bez(m):
    """Katlı mutfak bezi: bir köşesi kıvrık, kenarı dantelli, üstünde işlemeli pati."""
    fold = 0.0360
    plaka(m, kutu_cizgisi(0.170, 0.116, 0.010, 4), 0.0004, 0.0116, "kumas", pah=0.0046, kat=3)
    plaka(m, yuvarla([(-0.083, -0.057), (0.083 - fold, -0.057), (0.083, -0.057 + fold), (0.083, 0.057), (-0.083, 0.057)], 0.12, 4), 0.0110, 0.0222, "kumas", pah=0.0046, kat=3)
    m.tube([(-0.080, 0.0565, 0.0112), (0.080, 0.0565, 0.0112)], 0.0085, "kumas", sides=12)
    # Kıvrık köşe: bezin arkası renkli
    plaka(m, yuvarla([(0.083 - fold - 0.001, -0.057 + fold + 0.001), (0.083 - fold - 0.001, -0.0545), (0.0805, -0.057 + fold + 0.001)], 0.20, 4), 0.0216, 0.0250, "renkli_mat", pah=0.0014, kat=2)
    for x in (-0.066, -0.057, 0.059, 0.068):
        near = -0.054 if x < 0 else -0.057 + fold
        m.box((0.0046, 0.0565 - near, 0.0010), (x, (0.0565 + near) / 2, 0.0224), "renkli_mat", radius=0.0004, steps=1)
        m.box((0.0046, 0.0010, 0.0090), (x, -0.0580, 0.0060), "renkli_mat", radius=0.0004, steps=1)
    tarak(m, 0.1600, 0.0100, 0.0016, "krem", move(0, -0.0545, 0.0104) @ turn("X", -90), adet=14, sirt=0.45, kenar=0.0004)
    paticik(m, 0.0400, 0.0014, "renkli_mat", move(-0.0140, -0.0080, 0.0221) @ YUKARI)
    m.hull_box((0.168, 0.118, 0.0230), (0, 0, 0.0116))


# --- Hole ek ------------------------------------------------------------------------------

@item(malzeme="metal", katman="sabit")
def posta_kutusu(m):
    """Duvarda tavşan posta kutusu: ağzı kocaman, mektup dilinin üstünden kayıp düşer. Başlangıç noktası ortası; duvar +Y yönünde."""
    w, mouth = 0.300, -0.1200
    shape = yuvarla([(-w / 2, -0.1780), (w / 2, -0.1780), (w / 2, 0.0800), (-w / 2, 0.0800)], 0.30, 7)
    back = turn("X", 90)
    plaka(m, shape, 0.0, 0.1020, "pembe", back, pah=0.008, kat=2)
    plaka(m, kutu_cizgisi(0.216, 0.076, 0.018, 3), 0.1005, 0.1030, "kakao", move(0, 0, mouth) @ back, pah=0.0008, kat=1)
    opening = kutu_cizgisi(0.190, 0.050, 0.0245, 6)
    old = set(m.bm.faces)
    delikli(m, [(x, z - mouth) for x, z in shape], opening, 0.0450, "pembe", move(0, -0.1235, mouth), nokta=96, pah=0.0120)
    duzle(m, old)
    front = move(0, -0.1460, 0)
    m.tube([(x, 0.0050, z) for x, z in kutu_cizgisi(0.2030, 0.0630, 0.0310, 6)], 0.0098, "beyaz", sides=10, closed=True, matrix=front @ move(0, 0, mouth))
    # Dil: mektubun kaydığı küçük kaydırak
    dil(m, [(0.0420, -0.0290), (0.0220, -0.0215), (0.0, -0.0165), (-0.0150, -0.0210), (-0.0210, -0.0350), (-0.0170, -0.0540)], 0.0980, 0.0095, "yanak", front @ move(0, 0, mouth), uc=0.40)
    for s in (-1, 1):
        yastik(m, 0.0210, 0.0240, 0.0070, "beyaz", front @ move(s * 0.0112, 0.0040, mouth + 0.0170), r=0.008, pah=0.0035, kat=2, adim=3)
        kulakcik(m, 0.0700, 0.1120, "pembe", "beyaz", move(s * 0.0640, -0.0730, 0.0690) @ turn("Y", s * 10), "tavsan", n=18)
        for lift, lean in ((0.004, 0.006), (-0.010, -0.004)):
            m.tube([(s * (0.0860 + 0.0095 * k), 0.0002, -0.0560 + lift + lean * k / 4) for k in range(5)], [0.0012, 0.0014, 0.0014, 0.0012, 0.0007], "goz_siyah", sides=5, matrix=front)
    surat(m, 0.2000, "mutlu", front @ move(0, 0.0004, -0.0160), agiz=None, kabarik=0.8, n=24)
    mercek(m, 0.0115, 0.0085, 0.0070, "yanak", front @ move(0, 0.0004, -0.0520), n=16, kat=2)
    # Yan bayrak: içinde mektup var demek
    cevir(m, [(0, 0), (0.0120, 0), (0.0110, 0.0070, 0.002), (0, 0.0080)], "beyaz", 16, move(0.1490, -0.0760, -0.0300) @ turn("Y", 90))
    m.tube([(0.1540, -0.0760, -0.0300), (0.1540, -0.0760, 0.0400)], 0.0036, "beyaz", sides=8)
    tombul(m, kalp_cizgisi(0.0480, 30), 0.0100, "cilek", move(0.1540, -0.0760, 0.0540) @ turn("Z", 90), kat=3)
    m.hull([(x, y, z) for x, z in ((-0.150, -0.150), (-0.120, -0.178), (0.120, -0.178), (0.150, -0.150), (0.150, 0.020), (0.090, 0.079), (-0.090, 0.079), (-0.150, 0.020)) for y in (0.0, -0.1460)])


@item(kutle=0.30, malzeme="plastik", tasinir=True)
def semsiye_acik(m):
    """Açık kedi şemsiye: kedi sapını ağzına alıp süzülür. Sapın ucu yere basan bir pati; kubbenin içi alttan görünür."""
    gores, n, rim, top = 8, 64, 0.3000, 0.5820

    def dome(a, r, z):
        # Teller arası şişer, kenarı yukarı kavislenir
        share, puff = r / rim, abs(math.sin(gores * a / 2))
        return r * (1 - 0.055 * puff * share ** 3), z + 0.010 * puff * share * (1.6 - share) + 0.012 * puff * share ** 3
    outer = [(r, top - 0.152 * (r / rim) ** 2.1) for r in (0.0, 0.050, 0.110, 0.170, 0.225, 0.270, rim)]
    rows = []
    for r, z in outer + [(r, z - 0.0030) for r, z in outer[::-1]]:
        rows.append([m.bm.verts.new((q * math.cos(a), q * math.sin(a), h)) for a, (q, h) in ((a, dome(a, r, z)) for a in (2 * math.pi * k / n for k in range(n)))] if r else [m.bm.verts.new((0, 0, z))])
    m._finish(m._stitch(rows, n), lambda c, normal: "renkli" if normal.z > 0 else "beyaz", None)
    # Fırfır
    k_all, frill = 192, []
    for r, z, wave in ((0.2960, 0.4335, 0.0), (0.3120, 0.4270, 0.0040), (0.3290, 0.4190, 0.0075), (0.3280, 0.4170, 0.0075), (0.3110, 0.4245, 0.0040), (0.2960, 0.4305, 0.0)):
        row = []
        for k in range(k_all):
            a = 2 * math.pi * k / k_all
            puff = abs(math.sin(gores * a / 2))
            row.append(m.bm.verts.new((r * (1 - 0.055 * puff) * math.cos(a), r * (1 - 0.055 * puff) * math.sin(a), z + 0.018 * puff + wave * math.cos(32 * a))))
        frill.append(row)
    m._finish(m._stitch(frill, k_all), "beyaz", None)
    # Teller ve uçlarındaki toplar
    for k in range(gores):
        a = 2 * math.pi * k / gores
        c, s = math.cos(a), math.sin(a)
        m.tube([(r * c, r * s, z - 0.0050) for r, z in outer], 0.0024, "krem", sides=5)
        m.tube([(0.0080 * c, 0.0080 * s, 0.4700), (0.1550 * c, 0.1550 * s, top - 0.152 * (0.1550 / rim) ** 2.1 - 0.0060)], 0.0020, "krem", sides=5)
        m.ball(0.0080, (0.3010 * c, 0.3010 * s, 0.4290), "ordek", segments=10)
    before = set(m.bm.verts)
    kulakciklar(m, 0.1300, 0.1120, 0.2500, "renkli", "beyaz", move(0, 0, 0.5270), yatik=17, n=20)
    for vert in m.bm.verts:
        # Kulak dibi kubbenin eğimine oturur, alttan görünmez
        if vert not in before:
            r = vert.co.xy.length
            _, high = dome(math.atan2(vert.co.y, vert.co.x), r, top - 0.152 * (r / rim) ** 2.1)
            vert.co.z = max(vert.co.z, high - 0.0012)
    for face in [face for face in m.bm.faces if len(face.verts) > 8 and not any(vert in before for vert in face.verts)]:
        m.bm.faces.remove(face)
    m.bm.normal_update()
    cevir(m, [(0, 0.0), (0.0180, 0.0), (0.0140, 0.0070, 0.003), (0.0060, 0.0120), (0.0080, 0.0200, 0.004), (0, 0.0270)], "ordek", 16, move(0, 0, top - 0.0020))
    # Sap: tutma yeri renkli, ucu pati
    m.tube([(0, 0, 0.0200), (0, 0, top - 0.004)], 0.0058, "krem", sides=10)
    cevir(m, [(0.0058, 0.4600), (0.0110, 0.4620), (0.0110, 0.4760), (0.0058, 0.4780)], "krem", 12)
    m.tube([(0, 0, z) for z in (0.0300, 0.0340, 0.0700, 0.1060, 0.1120, 0.1140)], [0.0078, 0.0086, 0.0090, 0.0088, 0.0080, 0.0060], "renkli", sides=12)
    m.loft([(0.0390, 0.0390, 0.0), (0.0420, 0.0420, 0.0050), (0.0410, 0.0410, 0.0130), (0.0330, 0.0330, 0.0240), (0.0170, 0.0170, 0.0310), (0.0075, 0.0075, 0.0380)], "beyaz", power=2.0, segments=24)
    for s in (-1, 1):
        kondur(m, lambda g: g.tube([(0, 0, 0.0070), (0, 0, 0.0130), (0, 0, 0.0190)], [0.0010, 0.0016, 0.0010], "yanak", sides=5), move(s * 0.0130, 0, 0), gom=0.0, uzak=0.1)
    m.hull_rings([(0.0410, 0), (0.0410, 0.0130), (0.0150, 0.0330)])
    m.hull_rings([(0.0090, 0.0300), (0.0090, 0.4400)], sides=6)
    m.hull_rings([(0.3000, 0.4280), (0.2250, 0.4990), (0.1100, 0.5640), (0.0200, 0.5830)], sides=16)


@item(kutle=1.2, malzeme="yumusak")
def okul_cantasi(m):
    """Tavşanlı sırt çantası: kapağı uyanık bir tavşan, bir kulağı düşük; cebinde havuç."""
    govde(m, [(0.1260, 0.0500, 0, 0, 0.010), (0.1390, 0.0610, 0.0100, 0, 0.010), (0.1450, 0.0660, 0.0500, 0, 0.010), (0.1420, 0.0645, 0.1600, 0, 0.010), (0.1310, 0.0580, 0.2450, 0, 0.012), (0.1060, 0.0440, 0.2880, 0, 0.014), (0.0540, 0.0220, 0.3020, 0, 0.014), (0, 0, 0.3040, 0, 0.014)], "pelus_lila", 3.0, 40)
    # Ön cep
    pocket = move(0, -0.0480, 0.0640)
    yastik(m, 0.2000, 0.1080, 0.0270, "pelus_lila", pocket, r=0.030, pah=0.014, kat=3, adim=4, bombe=0.004)
    m.tube([(x, -0.0280, z) for x, z in kutu_cizgisi(0.1740, 0.0830, 0.0180, 3)], 0.0022, "beyaz", sides=5, closed=True, matrix=pocket)
    carrot = pocket @ move(0, -0.0305, -0.0040) @ turn("Y", 24)
    tombul(m, yuvarla([(-0.0130, 0.0160), (0.0130, 0.0160), (0.0020, -0.0330), (-0.0020, -0.0330)], 0.34, 4), 0.0120, "turuncu", carrot, kat=3, daralma=0.34)
    for a in (-32, 0, 32):
        m.loft([(0.0026, 0.0020, 0), (0.0052, 0.0034, 0.0090), (0.0040, 0.0028, 0.0170), (0, 0, 0.0220)], "yaprak", segments=8, matrix=carrot @ move(0, 0, 0.0130) @ turn("Y", a))
    # Kapak: tavşanın başı çantanın önüne sarılır, kulakları tepesinden çıkar
    head = move(0, 0, 0.2140)
    line = birlesik_cizgi([(-0.0400, 0.0, 0.0660), (0.0400, 0.0, 0.0660), (-0.0460, -0.0100, 0.0620), (0.0460, -0.0100, 0.0620), (0, 0.0020, 0.0690), (-0.0200, 0.0015, 0.0680), (0.0200, 0.0015, 0.0680), (0, -0.0080, 0.0650)], 64, (0, 0))
    kondur(m, lambda g: kabart(g, line, 0.0200, "beyaz", pah=0.18, kat=4, ic=3, orta=(0, 0)), head, uzak=0.4)
    yuz_kondur(m, 0.1560, head @ move(-0.0040, 0, 0.0020), "mutlu", uzak=0.4, n=22)
    kondur(m, lambda g: mercek(g, 0.0058, 0.0042, 0.0040, "yanak", n=14, kat=2), head @ move(-0.0040, 0, 0.0035), uzak=0.4)
    kulakcik(m, 0.0620, 0.0980, "beyaz", "yanak", move(-0.0440, -0.0450, 0.2620) @ turn("Y", -9) @ turn("X", -4), "tavsan", n=20)
    bend = curve([(0.0440, -0.0430, 0.2620), (0.0500, -0.0450, 0.2960), (0.0620, -0.0540, 0.3200), (0.0790, -0.0670, 0.3190), (0.0930, -0.0760, 0.2960), (0.0990, -0.0790, 0.2680)], 3)
    m.tube(bend + [(0.0995, -0.0792, 0.2600)], [0.0150, 0.0180, 0.0205, 0.0226, 0.0242, 0.0254, 0.0262, 0.0268, 0.0270, 0.0270, 0.0266, 0.0256, 0.0238, 0.0212, 0.0176, 0.0124, 0.0030], "beyaz", sides=18, flat=0.34, wide=(1, 0, 0.25))
    # Tutma halkası ve askılar
    m.tube(curve([(-0.0260, 0.0340, 0.2920), (-0.0240, 0.0400, 0.3260), (0, 0.0420, 0.3400), (0.0240, 0.0400, 0.3260), (0.0260, 0.0340, 0.2920)], 4), 0.0068, "beyaz", sides=10)
    for s in (-1, 1):
        strap = curve([(s * 0.0480, 0.0400, 0.2860), (s * 0.0600, 0.0740, 0.2560), (s * 0.0730, 0.0840, 0.1700), (s * 0.0850, 0.0810, 0.0800), (s * 0.0960, 0.0620, 0.0240)], 4)
        m.tube(strap, [0.0150] + [0.0190] * 11 + [0.0186, 0.0170, 0.0140, 0.0110, 0.0100], "beyaz", sides=10, flat=0.32, wide=(1, 0, 0))
    m.hull([(x * a, 0.010 + y * b, z) for a, b, z in ((0.1300, 0.0540, 0), (0.1420, 0.0640, 0.0400), (0.1390, 0.0630, 0.2000), (0.0960, 0.0390, 0.2930)) for x, y in ((1, 0.55), (0.75, 1), (-0.75, 1), (-1, 0.55), (-1, -0.55), (-0.75, -1), (0.75, -1), (1, -0.55))])
    m.hull_box((0.1960, 0.0300, 0.1040), (0, -0.0610, 0.0640))
