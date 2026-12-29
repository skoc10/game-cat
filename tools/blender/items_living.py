"""Salon eşyaları ve mobilyaları."""

import math
import random

from mathutils import Matrix, Vector
from mathutils.geometry import delaunay_2d_cdt

from items_base import (birlesik_cizgi, bulut_cizgisi, burunluk, cicek_cizgisi, dalga, dilimli, etek, halka, iceri, kabart, kalp_cizgisi, kedi_basi, kose, kulakcik, kulakciklar, kurdele, oval, pati_ayak, patik, plaka, sisman,
                        tarak, tepsi, uzuv, yapis, yaprakcik, yastik, yigin, yildiz_cizgisi, yokla, yumusat, yuvar, yuvarla, yuzcuk)
from items_bath import wicker
from kawaii import ON, YUKARI
from registry import arc, item, move, ring, turn
from shapes import curve


def burgu(m, r, alt, ust, renkler, kol=6, tur=1.1, derin=0.16, kat=12, matrix=None):
    """Burgulu mum, şeker çubuğu: kolları sırayla renkler'e boyanır, tepesi hafif bombeli."""
    count, rings = kol * 4, []
    for k in range(kat + 1):
        z, turned = alt + (ust - alt) * k / kat, 2 * math.pi * tur * k / kat
        rings.append([])
        for s in range(count):
            a = 2 * math.pi * s / count
            far = r * (1 - derin * (1 - abs(math.sin(kol * a / 2)) ** 0.8))
            rings[-1].append(m.bm.verts.new((far * math.cos(a + turned), far * math.sin(a + turned), z)))
    rings.append([m.bm.verts.new((0, 0, ust + r * 0.35))])
    faces = m._stitch(rings, count)
    m._finish(faces, renkler[0], matrix)
    for i, face in enumerate(faces):
        face.material_index = m.slot(renkler[(i % count) // 4 % len(renkler)])

# --- Vitrinlik eşya ---------------------------------------------------------------

@item(kutle=1.1, malzeme="ahsap", ses="radyo")
def radyo(m):
    """Çiçek hoparlörlü, gökkuşağı kadranlı tombul radyo; iki yanında kedi kulağı var."""
    sisman(m, (0.296, 0.116, 0.182), (0, 0, 0.1040), "bebek_mavi", 0.052, (0.002, 0.004, 0.0), ara=2, yay=3)
    speaker = move(-0.067, 0, 0.1010)
    kabart(m, cicek_cizgisi(0.134, 6, 60), 0.0070, "sut", speaker, yokla(m, speaker, 0.3), daralma=0.18)
    kabart(m, oval(0.0330, 0.0330, 28), 0.0040, "seker", speaker, yokla(m, speaker, 0.3), daralma=0.25)
    ground = yokla(m, speaker, 0.3)
    for k in range(7):
        a, r = math.pi * k / 3, 0.0 if k == 6 else 0.0175
        kabart(m, oval(0.0042, 0.0042, 10, r * math.cos(a), r * math.sin(a)), 0.0008, "kakao", speaker, ground, kat=1, daralma=0.4)
    dial = move(0.0730, 0, 0.0960)
    plate = yumusat([(0.057 * math.cos(math.pi * k / 16), 0.057 * math.sin(math.pi * k / 16)) for k in range(17)] + [(-0.057, -0.010), (0.057, -0.010)], 44, 0.012)
    kabart(m, plate, 0.0040, "sut", dial, yokla(m, dial, 0.3), daralma=0.12)
    ground = yokla(m, dial, 0.3)
    for r, paint in ((0.0470, "seker"), (0.0385, "limonata"), (0.0300, "bebek_mavi")):
        m.tube([(r * math.cos(a), ground(r * math.cos(a), r * math.sin(a)) - 0.0005, r * math.sin(a)) for a in (math.pi * k / 12 for k in range(13))], 0.0043, paint, sides=6, matrix=dial)
    m.tube([(0, ground(0, 0) - 0.0060, 0.0), (0.0235, ground(0, 0) - 0.0060, 0.0440)], [0.0020, 0.0013], "kakao", sides=8, matrix=dial)
    kabart(m, kalp_cizgisi(0.0200, 24), 0.0080, "seker", dial, ground, daralma=0.5)
    for x in (0.0480, 0.0980):
        knob = move(x, 0, 0.0520)
        front = yokla(m, knob, 0.3)(0, 0.0100)
        kabart(m, kalp_cizgisi(0.0320, 30), 0.0110, "seker", knob, lambda x, z: front, daralma=0.40, gom=0.0110)
    for x in (-0.095, 0.095):
        for y in (-0.030, 0.030):
            m.ball(1.0, (x, y, 0.0100), "seker", scale=(0.0150, 0.0150, 0.0100), segments=12)
    uzuv(m, curve([(-0.066, 0, 0.186), (-0.063, 0, 0.217), (0, 0, 0.232), (0.063, 0, 0.217), (0.066, 0, 0.186)], 4), 0.0072, "seker", sides=10)
    kulakciklar(m, 0.052, 0.036, 0.214, "bebek_mavi", "seker", move(0, -0.004, 0.1880), yatik=16)
    m.hull_box((0.292, 0.124, 0.194), (0, 0, 0.099))


def coin(k):
    def build(m):
        a = k * 2.4
        place = move(0.022 * math.cos(a), 0.016 * math.sin(a), 0.050 + 0.004 * k) @ turn("X", 25 * (k % 3 - 1))
        m.lathe([(0, 0), (0.0106, 0), (0.0112, 0.0012), (0.0104, 0.0024), (0, 0.0022)], "pirinc", segments=14, matrix=place)
        kabart(m, kalp_cizgisi(0.0120, 16), 0.0010, "pirinc", place @ move(0, 0, 0.0022) @ YUKARI, kat=1, daralma=0.3, sirt=False)
    build.__name__ = f"para_{k}"
    return build


@item(pieces=11, seed=41, kutle=0.45, malzeme="seramik", kirilma=2.0, tasinir=True, whole=tuple(coin(k) for k in range(6)))
def kumbara(m):
    """Al yanaklı domuz kumbara, kulağının dibinde papatya; kırılınca kalpli paraları saçılır."""
    m.ball(1.0, (0, 0.004, 0.0640), "renkli", scale=(0.0545, 0.0640, 0.0510), segments=32)
    m.ball(1.0, (0, -0.0610, 0.0590), "renkli", scale=(0.0215, 0.0160, 0.0165), segments=20)
    nose = move(0, 0, 0.0595)
    ground = yokla(m, nose, 0.2)
    for s in (-1, 1):
        kabart(m, oval(0.0034, 0.0052, 12, s * 0.0078, 0.0), 0.0008, "goz_siyah", nose, ground, kat=2, daralma=0.8)
        kulakcik(m, 0.032, 0.028, "renkli", "yanak", move(s * 0.0300, -0.0200, 0.0985) @ turn("Z", s * 16) @ turn("Y", s * 24) @ turn("X", 20))
        for y in (-0.030, 0.036):
            m.lathe([(0, 0), (0.0125, 0), (0.0155, 0.0035), (0.0160, 0.0120), (0.0152, 0.0300), (0.0134, 0.0400), (0.0090, 0.0480), (0, 0.0520)], lambda c, n: "yanak" if c.z < 0.0080 else "renkli", segments=16, matrix=move(s * 0.0270, y, 0))
    face = move(0, 0, 0.0800)
    yuzcuk(m, 0.070, face, "agizsiz", yokla(m, face, 0.2), parlak="sut")
    m.tube([(0.0075 * math.cos(a), 0.0660 + 0.0013 * a, 0.0780 + 0.0075 * math.sin(a)) for a in (0.55 * k for k in range(15))], [0.0034 - 0.0001 * k for k in range(15)], "renkli", sides=10)
    slot = move(0, 0.0120, 0) @ YUKARI
    for wide, long, high, paint in ((0.0112, 0.0380, 0.0014, "pirinc"), (0.0046, 0.0290, 0.0005, "goz_siyah")):
        kabart(m, yuvar(wide, long, wide * 0.48, 3), high, paint, slot, yokla(m, slot, 0.2), kat=1, daralma=0.12)
    daisy = yapis((0, 0.004, 0.0640), (0.13, -0.56, 0.92))
    kabart(m, cicek_cizgisi(0.0230, 5, 40), 0.0032, "sut", daisy, yokla(m, daisy, 0.2), daralma=0.4)
    kabart(m, oval(0.0042, 0.0042, 14), 0.0022, "pirinc", daisy, yokla(m, daisy, 0.2), kat=2, daralma=0.7)
    m.hull([(x * a, y, z) for a, y, z in ((0.034, -0.040, 0), (0.034, 0.045, 0), (0.050, -0.035, 0.066), (0.050, 0.045, 0.066), (0.020, -0.074, 0.050),
                                         (0.020, -0.074, 0.084), (0.034, -0.030, 0.112), (0.034, 0.030, 0.112), (0.015, 0.068, 0.070)) for x in (-1, 1)])


def kure_ici(m):
    """Kaidesi, karı, atkılı kar kedisi ve çam ağacı."""
    dalga(m, [(0, 0.0), (0.0350, 0.0, 0.0020), (0.0405, 0.0030, 0.0035), (0.0430, 0.0100, 0.0040), (0.0400, 0.0200, 0.0025), (0.0355, 0.0265, 0.0008), (0, 0.0265)], "seker", lob=10, kat=5, matrix=turn("Z", 18))
    m.lathe([(0.0340, 0.0250), (0.0366, 0.0260), (0.0375, 0.0285), (0.0366, 0.0314), (0.0338, 0.0342), (0.0305, 0.0370), (0.0274, 0.0394), (0.0225, 0.0418), (0.0130, 0.0436), (0, 0.0442)], "sut", segments=30)
    plate = move(0, 0, 0.0120)
    kabart(m, kalp_cizgisi(0.0190, 26), 0.0028, "sut", plate, yokla(m, plate, 0.1), daralma=0.45)
    x, y = -0.0085, -0.0040
    m.ball(1.0, (x, y, 0.0520), "sut", scale=(0.0130, 0.0118, 0.0120), segments=16)
    m.ball(1.0, (x, y, 0.0700), "sut", scale=(0.0142, 0.0122, 0.0118), segments=18)
    kulakciklar(m, 0.0095, 0.0090, 0.0160, "sut", "seker", move(x, y, 0.0780), yatik=16)
    face = move(x, 0, 0.0695)
    yuzcuk(m, 0.0240, face, "sevincli", yokla(m, face, 0.03), yanak="seker")
    m.tube([(x + 0.0098 * math.cos(a), y + 0.0092 * math.sin(a), 0.0605) for a in (2 * math.pi * k / 18 for k in range(18))], 0.0026, "nane", sides=8, closed=True)
    uzuv(m, [(x + 0.0060, y - 0.0100, 0.0600), (x + 0.0085, y - 0.0125, 0.0520)], 0.0023, "nane", sides=8)
    for k in range(3):
        m.lathe([(0.0030, 0.0005), (0.0112 - 0.0026 * k, 0.0), (0.0118 - 0.0026 * k, 0.0012), (0.0040 - 0.001 * k, 0.0105), (0, 0.0112)], "nane", segments=14, matrix=move(0.0165, 0.0070, 0.0425 + 0.0075 * k))
    m.ball(0.0026, (0.0165, 0.0070, 0.0705), "seker", segments=10)
    rng = random.Random(3)
    for k in range(18):
        a, r = k * 2.4, 0.024 * math.sqrt(rng.uniform(0.35, 1))
        m.ball(0.0012, (r * math.cos(a), r * math.sin(a), 0.056 + 0.0022 * k), "sut", segments=6)


@item(pieces=11, seed=42, kutle=0.38, malzeme="cam", kirilma=2.2, tasinir=True, whole=(kure_ici,))
def kar_kuresi(m):
    """İçinde kar kedisi olan küre; camın tepesinde kedi kulakları."""
    m.lathe([(0, 0.0325)] + [(0.0400 * math.sin(math.radians(a)), 0.0675 - 0.0400 * math.cos(math.radians(a))) for a in range(30, 180, 10)] + [(0, 0.1075)], "cam_seffaf", segments=32)
    kulakciklar(m, 0.0240, 0.0200, 0.0420, "seker", "sut", move(0, 0, 0.0985), yatik=26)
    m.hull_rings([(0.041, 0), (0.042, 0.006), (0.034, 0.030)])
    m.hull_rings([(0.026, 0.036), (0.040, 0.0675), (0.026, 0.098), (0.008, 0.107)])


@item(pieces=11, seed=43, kutle=0.34, malzeme="seramik", kirilma=2.0, tasinir=True)
def porselen_kedi(m):
    """El sallayan porselen kedi: göğsünde altın kalp, boynunda çıngırak."""
    m.loft([(0.0310, 0.0290, 0), (0.0380, 0.0350, 0.0045), (0.0405, 0.0370, 0.0220), (0.0370, 0.0340, 0.0480), (0.0290, 0.0275, 0.0740), (0.0210, 0.0210, 0.0900), (0, 0, 0.0940)], "sut", segments=28)
    m.ball(1.0, (0, -0.0040, 0.1080), "sut", scale=(0.0380, 0.0320, 0.0300), segments=28)
    kulakciklar(m, 0.0280, 0.0240, 0.0430, "sut", "seker", move(0, -0.0020, 0.1290), yatik=16)
    face = move(0, 0, 0.1060)
    yuzcuk(m, 0.0620, face, "sevincli", yokla(m, face, 0.1), burun="seker", yanak="seker")
    m.tube([(0.0245 * math.cos(a), 0.0235 * math.sin(a) - 0.0010, 0.0850) for a in (2 * math.pi * k / 24 for k in range(24))], 0.0038, "cilek", sides=8, closed=True)
    m.ball(0.0070, (0, -0.0275, 0.0785), "pirinc", segments=14)
    uzuv(m, curve([(0.0260, -0.0040, 0.0600), (0.0420, -0.0100, 0.0740), (0.0470, -0.0160, 0.1000), (0.0455, -0.0200, 0.1230)], 3), [0.0112 - 0.0004 * min(k, 6 - k if k < 6 else 0) + (0.0011 if k == 9 else 0) for k in range(10)], "sut", sides=14)
    palm = move(0.0455, 0, 0.1240)
    patik(m, 0.0190, 0.0013, "seker", palm, yokla(m, palm, 0.1))
    heart = move(-0.0020, 0, 0.0400)
    kabart(m, kalp_cizgisi(0.0400, 34), 0.0070, "pirinc", heart, yokla(m, heart, 0.1), daralma=0.4)
    uzuv(m, curve([(-0.0250, -0.0060, 0.0660), (-0.0350, -0.0220, 0.0570), (-0.0330, -0.0380, 0.0470), (-0.0200, -0.0440, 0.0420)], 3), 0.0104, "sut", sides=14)
    for s in (-1, 1):
        m.ball(1.0, (s * 0.0210, -0.0340, 0.0090), "sut", scale=(0.0130, 0.0150, 0.0090), segments=16)
    uzuv(m, curve([(0.026, 0.024, 0.0090), (0.046, 0.016, 0.0090), (0.050, -0.008, 0.0095), (0.040, -0.024, 0.0100)], 3), 0.0075, "sut", sides=12)
    m.hull([(x * a, y, z) for a, y, z in ((0.036, -0.040, 0), (0.046, 0.020, 0), (0.036, 0.034, 0), (0.030, 0.034, 0.050), (0.030, -0.032, 0.050), (0.026, -0.028, 0.120),
                                         (0.026, 0.016, 0.120), (0.016, -0.004, 0.150)) for x in (-1, 1)])


@item(kutle=0.55, malzeme="metal", tasinir=True)
def samdan(m):
    """Çiçek tabaklı şamdan; kulpu kalp, mumu şeker çubuğu gibi burgulu."""
    dalga(m, [(0, 0.0015), (0.0300, 0.0015), (0.0330, 0.0), (0.0480, 0.0070, 0.0050), (0.0505, 0.0110, 0.0055), (0.0475, 0.0125, 0.0050), (0.0330, 0.0085, 0.0010), (0.0180, 0.0110), (0.0090, 0.0200), (0, 0.0260)], "pirinc", lob=9, kat=5)
    m.lathe(curve([(0.0080, 0.0180), (0.0150, 0.0330), (0.0160, 0.0420), (0.0095, 0.0560), (0.0075, 0.0700), (0.0078, 0.0900), (0.0125, 0.1010), (0.0095, 0.1120), (0.0120, 0.1200), (0.0220, 0.1270)], 2)
            + [(0.0240, 0.1310), (0.0235, 0.1350), (0.0200, 0.1360), (0.0135, 0.1340), (0.0140, 0.1480), (0.0125, 0.1500), (0, 0.1500)], "pirinc", segments=24)
    outline = kalp_cizgisi(0.0370, 32)
    low = min(z for _, z in outline)
    m.tube([(x, 0, z - low) for x, z in outline], 0.0034, "pirinc", sides=10, closed=True, matrix=move(0.0420, 0, 0.0080) @ turn("Y", 38))
    burgu(m, 0.0118, 0.1480, 0.2370, ("sut", "seker"))
    m.tube([(0, 0, 0.2390), (0.0006, 0, 0.2480)], 0.0009, "goz_siyah", sides=6)
    m.hull_rings([(0.043, 0), (0.046, 0.006), (0.012, 0.028)])
    m.hull_rings([(0.013, 0.026), (0.023, 0.134), (0.011, 0.240)], sides=10)


def abajur_sapkasi(m):
    """Fırfırlı şapka: ucunda ponponlar, önünde fiyonk; içi ışık verir."""
    outer = [(0.1050, 0.1965, 0.0085), (0.1085, 0.1985, 0.0085), (0.0985, 0.2180, 0.0015), (0.0665, 0.3270, 0.0006), (0.0705, 0.3370, 0.0045), (0.0675, 0.3380, 0.0045)]
    inner = [(0.0620, 0.3270), (0.0935, 0.2180), (0.1050, 0.1965, 0.0085)]
    dalga(m, outer + inner, ["abajur"] * len(outer) + ["isik"] * (len(inner) - 1), lob=16, kat=4)
    for k in range(16):
        a = math.radians(-90 + 22.5 * k)
        m.ball(0.0050, (0.1060 * math.cos(a), 0.1060 * math.sin(a), 0.1935), "seker", segments=8)
    m.tube([(0.0985 * math.cos(a), 0.0985 * math.sin(a), 0.2180) for a in (2 * math.pi * k / 40 for k in range(40))], 0.0030, "seker", sides=6, closed=True)
    kurdele(m, 0.0560, "seker", yapis((0, -0.0985, 0.2230), (0, -1, 0.28)))
    m.tube([(0, 0, 0.150), (0, 0, 0.262)], 0.0060, "seker", sides=10)
    m.ball(0.0220, (0, 0, 0.270), "isik", segments=16)
    for k in range(3):
        a = 2 * math.pi * k / 3
        m.tube([(0, 0, 0.318), (0.0625 * math.cos(a), 0.0625 * math.sin(a), 0.3260)], 0.0016, "seker", sides=6)
    m.tube([(0, 0, 0.262), (0, 0, 0.330)], 0.0018, "seker", sides=6)


@item(pieces=12, seed=44, kutle=1.0, malzeme="seramik", kirilma=2.0, whole=(abajur_sapkasi,), isik=True)
def abajur(m):
    """Fırfırlı abajuru şapka gibi giymiş seramik kedi."""
    m.loft([(0.0460, 0.0440, 0), (0.0550, 0.0520, 0.0050), (0.0610, 0.0570, 0.0280), (0.0560, 0.0520, 0.0600), (0.0430, 0.0410, 0.0900), (0.0300, 0.0290, 0.1050), (0, 0, 0.1080)], "renkli", segments=32)
    m.ball(1.0, (0, -0.0060, 0.1280), "renkli", scale=(0.0480, 0.0410, 0.0365), segments=30)
    kulakciklar(m, 0.0330, 0.0290, 0.0560, "renkli", "seker", move(0, -0.0050, 0.1500), yatik=20)
    face = move(0, 0, 0.1260)
    yuzcuk(m, 0.0780, face, "mutlu", yokla(m, face, 0.2), yanak="seker", parlak="abajur")
    belly = move(0, 0, 0.0450)
    kabart(m, oval(0.0300, 0.0310, 26), 0.0022, "abajur", belly, yokla(m, belly, 0.2), daralma=0.3)
    kurdele(m, 0.0420, "seker", move(0, -0.0430, 0.0930))
    for s in (-1, 1):
        m.ball(1.0, (s * 0.0290, -0.0500, 0.0110), "renkli", scale=(0.0165, 0.0190, 0.0110), segments=16)
        uzuv(m, curve([(s * 0.0400, -0.0120, 0.0760), (s * 0.0510, -0.0300, 0.0630), (s * 0.0450, -0.0470, 0.0510), (s * 0.0280, -0.0545, 0.0460)], 3), 0.0116, "renkli", sides=12)
    uzuv(m, curve([(0.034, 0.036, 0.0120), (0.062, 0.030, 0.0120), (0.074, 0.004, 0.0125), (0.066, -0.018, 0.0130)], 3), 0.0100, "renkli", sides=12)
    m.hull_rings([(0.052, 0), (0.062, 0.050), (0.056, 0.100), (0.020, 0.168)])
    m.hull_rings([(0.098, 0.200), (0.064, 0.335)])


@item(kutle=0.16, malzeme="kagit", tasinir=True)
def dergi(m):
    """Kapağında fiyonklu bir kedi olan dergi."""
    m.box((0.205, 0.275, 0.0060), (0, 0, 0.0032), "kagit", radius=0.001, steps=1)
    yigin(m, [(yuvar(0.2060, 0.2760, 0.0080, 3), 0.0060), (yuvar(0.2080, 0.2780, 0.0090, 3), 0.0064), (yuvar(0.2070, 0.2770, 0.0085, 3), 0.0074)], "renkli")
    page = move(0, 0, 0.0074) @ YUKARI
    kabart(m, dilimli(yumusat(yuvar(0.180, 0.198, 0.050), 88, 0.01), 0.0050, 22), 0.0007, "sut", page @ move(0, 0, -0.0260), kat=2, daralma=0.015)
    head = page @ move(0, -0.0006, -0.0340)
    kabart(m, kedi_basi(0.142, 0.124, 60), 0.0014, "renkli", head, kat=2, daralma=0.03)
    for s in (-1, 1):
        kabart(m, yuvarla([(s * 0.0320, 0.0370), (s * 0.0560, 0.0260), (s * 0.0510, 0.0500)][::s], 0.28, 3), 0.0007, "seker", head @ move(0, -0.0014, 0), kat=2, daralma=0.05)
        kabart(m, yildiz_cizgisi(0.026, adim=2), 0.0010, "seker", page @ move(s * 0.0740, -0.0006, 0.0560), kat=2, daralma=0.1)
    yuzcuk(m, 0.112, head @ move(0, -0.0014, -0.0120), "mutlu", yanak="seker", parlak="sut", kabarik=0.30)
    for k in range(5):
        kabart(m, kalp_cizgisi(0.026 if k % 2 else 0.032, 24), 0.0012, "sut", page @ move((k - 2) * 0.0380, 0, 0.1050), kat=2, daralma=0.1)
    m.hull_box((0.206, 0.276, 0.0085), (0, 0, 0.0043))

@item(kutle=2.4, malzeme="metal", ses="gramofon")
def gramofon(m):
    """Çiçek hunili gramofon; dört patisinin üstünde durur, kolunun ucu kalp."""
    sisman(m, (0.324, 0.324, 0.110), (0, 0, 0.0770), "lila", 0.036, (0.005, 0.005, 0.0), ara=2, yay=3)
    tepsi(m, 0.348, 0.348, 0.1220, 0.1460, "sut", kose_r=0.050, yuvarlak=0.0110)
    for side in range(4):
        face = turn("Z", 90 * side)
        tarak(m, 0.270, 0.0260, 7, 0.0080, "sut", face @ move(0, -0.1600, 0.1250), kenar=0.002, nokta=4, girinti=0.0170)
        pati_ayak(m, 0.080, 0.0400, "sut", move((0.118 if side in (0, 1) else -0.118), (-0.118 if side in (0, 3) else 0.118)), tirnak="seker", segments=14)
    badge = move(0, 0, 0.0700)
    kabart(m, kalp_cizgisi(0.0640, 40), 0.0120, "seker", badge, yokla(m, badge, 0.4), daralma=0.45)
    m.lathe([(0, 0.1460), (0.1340, 0.1460), (0.1370, 0.1475), (0.1370, 0.1520), (0.1340, 0.1540), (0, 0.1540)], "pirinc", segments=36)
    record = [(0, 0.1540), (0.1300, 0.1540), (0.1315, 0.1555), (0.1300, 0.1570)]
    for r in (0.108, 0.078):
        record += [(r + 0.005, 0.1570), (r, 0.1577), (r - 0.005, 0.1570)]
    m.lathe(record + [(0, 0.1570)], "siyah", segments=34)
    kabart(m, kalp_cizgisi(0.0860, 40), 0.0014, "seker", move(0, 0.004, 0.1572) @ YUKARI, kat=2, daralma=0.08)
    m.ball(1.0, (0, 0, 0.1595), "pirinc", scale=(0.0055, 0.0055, 0.0040), segments=12)
    m.tube([(0.150, 0.040, 0.072), (0.203, 0.040, 0.072), (0.207, 0.040, 0.066), (0.207, 0.040, 0.036)], 0.0058, "pirinc", sides=10)
    kabart(m, kalp_cizgisi(0.0380, 32), 0.0110, "seker", move(0.207, 0.040, 0.026) @ turn("Z", 90), daralma=0.6, gom=0.0)
    kabart(m, kalp_cizgisi(0.0380, 32), 0.0110, "seker", move(0.207, 0.040, 0.026) @ turn("Z", -90), daralma=0.6, gom=0.0)
    m.tube(curve([(0.120, 0.135, 0.146), (0.120, 0.150, 0.230), (0.090, 0.150, 0.285), (0.030, 0.100, 0.215), (0.012, 0.050, 0.172)], 4), 0.0090, "pirinc", sides=12)
    m.ball(1.0, (0.012, 0.048, 0.170), "sut", scale=(0.0150, 0.0170, 0.0120), segments=16)
    path = curve([(0.120, 0.150, 0.225), (0.125, 0.175, 0.330), (0.100, 0.150, 0.430), (0.050, 0.060, 0.490), (0.000, -0.040, 0.520)], 5)
    m.tube(path, [0.013 + 0.030 * (k / (len(path) - 1)) ** 1.5 for k in range(len(path))], "seker", sides=20)
    end, before = Vector(path[-1]), Vector(path[-3])
    aim = Matrix.Translation(end) @ (end - before).to_track_quat("Z", "Y").to_matrix().to_4x4()
    horn = [(0.0418, -0.0070), (0.0478, 0.0200, 0.0010), (0.0740, 0.0700, 0.0040), (0.1230, 0.1140, 0.0120), (0.1660, 0.1290, 0.0230, 0.0030), (0.1760, 0.1330, 0.0260, 0.0040), (0.1740, 0.1390, 0.0260, 0.0040),
            (0.1640, 0.1390, 0.0230, 0.0030), (0.1180, 0.1230, 0.0110), (0.0680, 0.0770, 0.0030), (0.0380, 0.0220), (0, 0.0120)]
    dalga(m, horn, ["seker"] * 5 + ["pudra"] * 6, lob=8, kat=5, keskin=0.8, matrix=aim)
    m.hull_box((0.350, 0.350, 0.146), (0, 0, 0.073))
    m.hull_rings([(0.050, 0.0), (0.170, 0.130)], sides=12, matrix=aim)
    m.hull_box((0.050, 0.060, 0.340), (0.115, 0.150, 0.300))


@item(kutle=0.13, malzeme="kagit", tasinir=True)
def plak(m):
    """Kabında gökkuşağı olan plak; yarısı dışarıda, göbeği kalp."""
    yigin(m, [(yuvar(0.2600, 0.2600, 0.0110, 4), 0.0004), (yuvar(0.2620, 0.2620, 0.0120, 4), 0.0014), (yuvar(0.2620, 0.2620, 0.0120, 4), 0.0046), (yuvar(0.2600, 0.2600, 0.0110, 4), 0.0056)], "renkli")
    cover = move(-0.0100, 0, 0.0056) @ YUKARI
    for r, paint in ((0.0880, "seker"), (0.0690, "limonata"), (0.0500, "sut")):
        band = [(q * math.cos(a), q * math.sin(a) - 0.0250) for q, a in [(r, math.pi * k / 16) for k in range(17)] + [(r - 0.0200, math.pi * k / 16) for k in range(16, -1, -1)]]
        rings = [[m.bm.verts.new((x, y, z)) for x, z in band] for y in (0.0004, -0.0007)]
        faces = m._stitch(rings, len(band)) + [m.bm.faces.new((rings[1][k], rings[1][k + 1], rings[1][32 - k], rings[1][33 - k])) for k in range(16)]
        m._finish(faces, paint, cover)
    for x, size in ((-0.0780, 0.074), (0.0780, 0.066)):
        kabart(m, bulut_cizgisi(size, size * 0.56, 48), 0.0013, "sut", cover @ move(x, 0, -0.0330), kat=2, daralma=0.05)
    for x, z, size in ((0.0, -0.0800, 0.030), (-0.0520, -0.0880, 0.018), (0.0520, -0.0880, 0.018), (0.0960, 0.0920, 0.024), (-0.0960, 0.0920, 0.024)):
        kabart(m, kalp_cizgisi(size, 24), 0.0010, "seker", cover @ move(x, 0, z), kat=2, daralma=0.08)
    m.lathe([(0.0900, 0.0012), (0.1270, 0.0012), (0.1280, 0.0020), (0.1280, 0.0040), (0.1270, 0.0048), (0.0900, 0.0048)], "siyah", segments=44, matrix=move(0.045))
    m.hull_box((0.262, 0.262, 0.0066), (0, 0, 0.0033))
    m.hull_rings([(0.128, 0.0036), (0.128, 0.0062)], center=(0.045, 0))


@item(kutle=0.75, malzeme="metal")
def dunya_kuresi(m):
    """Gülümseyen dünya: kıtaları fıstık yeşili, biri kalp biçiminde; ayağı çiçek."""
    dalga(m, [(0, 0.0020), (0.0560, 0.0020, 0.0060), (0.0620, 0.0, 0.0090), (0.0735, 0.0050, 0.0140), (0.0755, 0.0110, 0.0140), (0.0700, 0.0170, 0.0110), (0.0480, 0.0200, 0.0030), (0.0260, 0.0230), (0.0165, 0.0320), (0.0135, 0.0460), (0.0140, 0.0620), (0.0125, 0.0735), (0, 0.0765)],
          "seker", lob=6, kat=6, keskin=0.75)
    middle = Vector((0, 0, 0.188))
    tilt = turn("Y", 23, middle)
    m.ball(0.100, middle, "bebek_mavi", segments=34, matrix=tilt)
    lands = [((-0.62, -0.62, 0.62), [(-0.036, 0.012), (-0.016, -0.004), (-0.004, -0.030), (0.016, -0.024), (0.014, 0.000), (0.036, 0.010), (0.028, 0.032), (0.0, 0.026), (-0.022, 0.034)]),
             ((0.74, -0.50, 0.48), [(-0.030, 0.004), (-0.010, -0.018), (0.012, -0.034), (0.026, -0.010), (0.038, 0.014), (0.012, 0.030), (-0.014, 0.024)]),
             ((0.86, 0.10, -0.42), [(-0.020, -0.006), (0.0, -0.026), (0.022, -0.008), (0.014, 0.020), (-0.010, 0.022)]),
             ((-0.90, 0.10, -0.34), [(-0.028, 0.006), (-0.012, -0.020), (0.012, -0.032), (0.020, -0.006), (0.030, 0.018), (0.004, 0.030)]),
             ((-0.35, 0.86, -0.40), [(-0.034, 0.0), (-0.010, -0.022), (0.020, -0.020), (0.036, 0.004), (0.014, 0.022), (-0.016, 0.020)])]
    globe = lambda x, z: -math.sqrt(0.0100 - x * x - z * z)
    for way, shape in lands:
        kabart(m, yuvarla(shape, 0.5, 3), 0.0034, "fistik", yapis(middle, way), globe, kat=2, daralma=0.22)
    kabart(m, kalp_cizgisi(0.0860, 36), 0.0034, "fistik", yapis(middle, (0.30, 0.85, 0.42)), globe, kat=2, daralma=0.22)
    for way, size in (((0.10, -0.62, 0.86), 0.050), ((0.62, -0.72, -0.52), 0.040), ((0.95, 0.40, 0.30), 0.044), ((-0.70, 0.66, 0.46), 0.048)):
        kabart(m, bulut_cizgisi(size, size * 0.56, 28), 0.0052, "sut", yapis(middle, way), globe, kat=2, daralma=0.35)
    face = move(-0.0050, 0, 0.1830)
    yuzcuk(m, 0.0920, face, "gulen", yokla(m, face, 0.3), yanak="seker", parlak="sut")
    m.tube(arc(0.1140, -90, 90, 20, middle), 0.0050, "sut", sides=8, matrix=tilt)
    m.ball(0.0100, middle + Vector((0, 0, -0.110)), "sut", segments=14, matrix=tilt)
    star = tilt @ move(*(middle + Vector((0, 0, 0.1180))))
    for back in (0, 180):
        kabart(m, yildiz_cizgisi(0.0380, adim=2), 0.0085, "seker", star @ turn("Z", back), kat=2, daralma=0.6, gom=0.0, sirt=False)
    m.hull_rings([(0.070, 0), (0.073, 0.009), (0.014, 0.060)])
    m.hull([middle + 0.106 * Vector((math.cos(a) * math.cos(b), math.sin(a) * math.cos(b), math.sin(b))) for a in (k * math.pi / 5 for k in range(10)) for b in (-1.2, -0.5, 0.2, 0.9, 1.45)])


# --- Satranç -----------------------------------------------------------------------

@item(kutle=0.95, malzeme="ahsap")
def satranc_tahtasi(m):
    """Şekerleme gibi yuvarlak kareli tahta; köşelerinde kalpler."""
    tepsi(m, 0.400, 0.400, 0.0, 0.0212, "seker", kose_r=0.034, yuvarlak=0.0090)
    for i in range(8):
        for j in range(8):
            spot = move((i - 3.5) * 0.0435, (j - 3.5) * 0.0435, 0.0212)
            yigin(m, [(yuvar(0.0418, 0.0418, 0.0080, 2), -0.0006), (yuvar(0.0418, 0.0418, 0.0080, 2), 0.0006), (yuvar(0.0402, 0.0402, 0.0074, 2), 0.0013)], "sut" if (i + j) % 2 else "pudra", spot)
    for x in (-1, 1):
        for y in (-1, 1):
            kabart(m, kalp_cizgisi(0.0180, 24), 0.0016, "sut", move(x * 0.1825, y * 0.1825, 0.0212) @ YUKARI @ turn("Y", -45 * x if y > 0 else -135 * x), kat=2, daralma=0.35)
    m.hull_box((0.400, 0.400, 0.0225), (0, 0, 0.01125))


def chess(m, side, high):
    """Satranç taşının gövdesi: taban hep aynı, side tabandan boyuna doğru kesit, high taşın boyu."""
    m.lathe([(0, 0), (0.0142, 0), (0.0155, 0.0020), (0.0152, 0.0062)] + curve([(0.0128, 0.0100)] + side, 2) + [(0, side[-1][1] + 0.0010)], "renkli", segments=22)
    m.hull_rings([(0.0150, 0), (0.0155, 0.004), (0.0095, 0.016)], sides=12)
    m.hull_rings([(0.0085, 0.012), (0.0105, high * 0.72), (0.0070, high)], sides=10)


def tas_yuzu(m, en, matrix, burun="seker"):
    """Satranç taşına sığan, az üçgenli yüz."""
    ground = yokla(m, matrix, 0.06)
    for s in (-1, 1):
        kabart(m, oval(en * 0.085, en * 0.115, 10, s * en * 0.25, en * 0.04), en * 0.050, "goz_siyah", matrix, ground, kat=2, daralma=1.0, gom=0.0003)
        kabart(m, oval(en * 0.036, en * 0.040, 6, s * en * 0.25 - en * 0.024, en * 0.082), en * 0.062, "sut", matrix, ground, kat=2, daralma=1.0, gom=0.0)
        kabart(m, oval(en * 0.095, en * 0.058, 8, s * en * 0.40, -en * 0.10), en * 0.022, "seker", matrix, ground, kat=2, daralma=0.8, gom=0.0003)
    if burun:
        kabart(m, oval(en * 0.055, en * 0.040, 8, 0, -en * 0.055), en * 0.045, burun, matrix, ground, kat=2, daralma=1.0, gom=0.0003)


def sivri_kulak(m, en, boy, paint, matrix):
    m.loft([(en * 0.50, en * 0.30, -boy * 0.12), (en * 0.47, en * 0.27, boy * 0.25), (en * 0.30, en * 0.18, boy * 0.68), (0, 0, boy)], paint, segments=10, matrix=matrix)


def tac(m, r, boy, paint, matrix, lob=5):
    dalga(m, [(r, -boy * 0.10), (r * 1.18, boy, 0, boy * 0.52), (r * 1.00, boy, 0, boy * 0.52), (r * 0.84, -boy * 0.10), (r, -boy * 0.10)], paint, lob=lob, kat=4, keskin=1.0, matrix=matrix)


@item(kutle=0.030, malzeme="ahsap", tasinir=True)
def piyon(m):
    """Yavru kedi."""
    chess(m, [(0.0092, 0.0190), (0.0078, 0.0290)], 0.0515)
    m.ball(1.0, (0, 0, 0.0372), "renkli", scale=(0.0128, 0.0110, 0.0098), segments=18)
    for s in (-1, 1):
        sivri_kulak(m, 0.0094, 0.0088, "renkli", move(s * 0.0068, 0, 0.0432) @ turn("Y", s * 14))
    m.tube(ring(0.0088, 0.0283, 16), 0.0017, "seker", sides=6, closed=True)
    tas_yuzu(m, 0.0205, move(0, 0, 0.0370))


@item(kutle=0.040, malzeme="ahsap", tasinir=True)
def kale(m):
    """Gülümseyen kule."""
    chess(m, [(0.0112, 0.0220), (0.0112, 0.0400), (0.0138, 0.0470), (0.0142, 0.0535), (0.0118, 0.0548)], 0.0620)
    for k in range(6):
        a = math.pi * k / 3
        m.loft([(0.0030, 0.0037, -0.0020), (0.0034, 0.0042, 0.0015), (0.0035, 0.0043, 0.0040), (0.0031, 0.0038, 0.0060), (0.0021, 0.0026, 0.0073), (0, 0, 0.0078)], "renkli", power=2.5, segments=14, matrix=move(0.0112 * math.cos(a), 0.0112 * math.sin(a), 0.0542) @ turn("Z", 60 * k))
    m.ball(1.0, (0, 0, 0.0545), "seker", scale=(0.0085, 0.0085, 0.0045), segments=14)
    tas_yuzu(m, 0.0205, move(0, 0, 0.0310))


@item(kutle=0.042, malzeme="ahsap", tasinir=True)
def fil(m):
    """Sivri şapkalı fil yavrusu."""
    chess(m, [(0.0100, 0.0210), (0.0086, 0.0360)], 0.0735)
    m.ball(1.0, (0, 0, 0.0468), "renkli", scale=(0.0130, 0.0118, 0.0124), segments=18)
    for s in (-1, 1):
        ear = move(s * 0.0165, 0.0010, 0.0480) @ turn("Z", s * 22)
        m.ball(1.0, (0, 0, 0), "renkli", scale=(0.0088, 0.0026, 0.0100), segments=14, matrix=ear)
        kabart(m, oval(0.0054, 0.0064, 12), 0.0006, "seker", ear, yokla(m, ear, 0.02), kat=2, daralma=0.5, gom=0.0003)
    uzuv(m, curve([(0, -0.0095, 0.0450), (0, -0.0165, 0.0400), (0, -0.0185, 0.0320), (0, -0.0225, 0.0275)], 3), [0.0040 - 0.00014 * k for k in range(10)], "renkli", sides=10)
    m.lathe([(0.0072, 0.0560), (0.0076, 0.0572), (0.0014, 0.0700), (0, 0.0705)], "seker", segments=16)
    m.ball(0.0027, (0, 0, 0.0711), "sut", segments=10)
    tas_yuzu(m, 0.0250, move(0, 0, 0.0480), burun=None)


@item(kutle=0.055, malzeme="ahsap", tasinir=True)
def vezir(m):
    """Taçlı, kürk yakalı tavşan."""
    chess(m, [(0.0104, 0.0220), (0.0082, 0.0380), (0.0078, 0.0450)], 0.0870)
    m.ball(1.0, (0, 0, 0.0545), "renkli", scale=(0.0128, 0.0112, 0.0106), segments=18)
    for s in (-1, 1):
        kulakcik(m, 0.0082, 0.0240, "renkli", "seker", move(s * 0.0066, 0.0010, 0.0625) @ turn("Y", s * 9), tur="tavsan")
    dalga(m, [(0.0060, 0.0474), (0.0088, 0.0446), (0.0122, 0.0424, 0.0022), (0.0116, 0.0402, 0.0022), (0.0060, 0.0415)], "sut", lob=8, kat=4)
    tac(m, 0.0046, 0.0066, "pirinc", move(0, -0.0045, 0.0638) @ turn("X", 14))
    tas_yuzu(m, 0.0210, move(0, 0, 0.0540))


@item(kutle=0.060, malzeme="ahsap", tasinir=True)
def sah(m):
    """Taçlı ayı; tacının tepesinde kalp."""
    chess(m, [(0.0112, 0.0240), (0.0094, 0.0420), (0.0088, 0.0520)], 0.0980)
    m.ball(1.0, (0, 0, 0.0630), "renkli", scale=(0.0148, 0.0128, 0.0124), segments=18)
    for s in (-1, 1):
        m.ball(1.0, (s * 0.0115, 0, 0.0735), "renkli", scale=(0.0052, 0.0034, 0.0052), segments=12)
    snout = move(0, 0, 0.0595)
    kabart(m, oval(0.0058, 0.0044, 14), 0.0026, "sut", snout, yokla(m, snout, 0.05), kat=3, daralma=0.8, gom=0.0004)
    dalga(m, [(0.0070, 0.0545), (0.0098, 0.0516), (0.0136, 0.0492, 0.0024), (0.0130, 0.0468, 0.0024), (0.0070, 0.0485)], "sut", lob=8, kat=4)
    tac(m, 0.0082, 0.0096, "pirinc", move(0, 0, 0.0740))
    m.ball(1.0, (0, 0, 0.0770), "seker", scale=(0.0070, 0.0070, 0.0090), segments=14)
    for back in (0, 180):
        kabart(m, kalp_cizgisi(0.0130, 24), 0.0030, "seker", move(0, 0, 0.0912) @ turn("Z", back), kat=3, daralma=0.6, gom=0.0)
    tas_yuzu(m, 0.0240, move(0, 0, 0.0635), burun="goz_siyah")


@item(kutle=0.042, malzeme="ahsap", tasinir=True)
def at(m):
    """Yelesi pembe midilli."""
    chess(m, [(0.0112, 0.0150), (0.0100, 0.0200), (0.0070, 0.0225)], 0.0590)
    uzuv(m, [(0, 0.0002, 0.0170), (0, 0.0014, 0.0270), (0, 0.0, 0.0400)], [0.0088, 0.0084, 0.0080], "renkli", sides=16)
    skull = move(0, -0.0035, 0.0425) @ turn("X", 20)
    m.ball(1.0, (0, 0, 0), "renkli", scale=(0.0098, 0.0130, 0.0094), segments=18, matrix=skull)
    m.ball(1.0, (0, -0.0095, -0.0012), "sut", scale=(0.0080, 0.0068, 0.0068), segments=16, matrix=skull)
    for s in (-1, 1):
        sivri_kulak(m, 0.0066, 0.0096, "renkli", move(s * 0.0052, 0.0010, 0.0494) @ turn("Y", s * 12))
        eye = yapis(skull @ Vector((0, 0, 0.0014)), (s * 0.80, -0.62, 0.10))
        ground = yokla(m, eye, 0.05)
        kabart(m, oval(0.0021, 0.0028, 10), 0.0012, "goz_siyah", eye, ground, kat=2, daralma=1.0, gom=0.0003)
        kabart(m, oval(0.0009, 0.0010, 6, -0.0005, 0.0010), 0.0015, "sut", eye, ground, kat=2, daralma=1.0, gom=0.0)
        m.ball(1.0, (s * 0.0030, -0.0158, 0.0002), "goz_siyah", scale=(0.0009, 0.0006, 0.0012), segments=6, matrix=skull)
    for y, z, r in ((-0.0050, 0.0520, 0.0044), (0.0020, 0.0525, 0.0048), (0.0080, 0.0480, 0.0050), (0.0098, 0.0410, 0.0050), (0.0100, 0.0335, 0.0046), (0.0100, 0.0265, 0.0038)):
        m.ball(1.0, (0, y, z), "seker", scale=(r * 0.86, r, r * 1.12), segments=12)


# --- Örgü ------------------------------------------------------------------------

@item(kutle=0.6, malzeme="ahsap", katman="mobilya")
def sepet(m):
    """Yuvarlak hasır sepet: ağzından tarak kenarlı kumaşı taşıyor, önünde kocaman fiyonk; içine yumak ya da meyve konur."""
    wicker(m, [(0.135 + 0.040 * (k / 9) ** 0.7,) * 2 + (0.010 + 0.0148 * k,) for k in range(8)], thick=0.0092)
    m.lathe([(0, 0.0), (0.1330, 0.0), (0.1360, 0.0040), (0.1340, 0.0110), (0, 0.0110)], "hasir_koyu", segments=36)
    cloth = [(0.1885, 0.1080, 0.0060, -0.0140), (0.1925, 0.1100, 0.0060, -0.0140), (0.1930, 0.1360, 0.0025), (0.1880, 0.1500, 0.0010), (0.1780, 0.1560), (0.1640, 0.1500), (0.1560, 0.1200), (0.1420, 0.0500), (0.1300, 0.0190), (0, 0.0155)]
    dalga(m, cloth, "pelus_pembe", lob=16, kat=5, keskin=0.8)
    m.tube(arc(0.1720, 6, 174, 22, (0, 0, 0.125)), 0.0098, "hasir_koyu", sides=10)
    kurdele(m, 0.110, "seker", move(0, -0.1960, 0.1330))
    for s in (-1, 1):
        kurdele(m, 0.060, "seker", move(s * 0.1720, -0.0020, 0.1720) @ turn("Z", 90), kuyruk=False)
    m.hull_tub((0.300, 0.300), 0.0, 0.150, wall=0.020, floor=0.014)


@item(kutle=0.09, malzeme="yumusak", tasinir=True)
def orgu(m):
    """Şişte yarım kalmış kalpli atkı: ilmekleri iri iri, şişlerinin ucunda kedi ve kalp var."""
    rows, columns = 11, 9
    for r in range(rows):
        points = []
        for c in range(columns * 2 - 1):
            up = c % 2
            points.append((-0.0500 + 0.00625 * c, -0.0750 + 0.0143 * r + (0.0058 if up else -0.0014), 0.0070 + (0.0026 if up else 0.0)))
        m.tube(points, 0.0071, "krem" if r in (1, 3) else "renkli_mat", sides=8)
    patch = move(0.0, 0.0080, 0.0132) @ YUKARI
    kabart(m, kalp_cizgisi(0.0460, 36), 0.0050, "krem", patch, daralma=0.35, gom=0.0030)
    for k in range(6):
        x = (k - 2.5) * 0.0180
        uzuv(m, [(x, -0.0760, 0.0066), (x + 0.0015 * (-1) ** k, -0.0900, 0.0044)], 0.0040, "krem", sides=8)
    for x, lean in ((-0.026, 7), (0.022, -8)):
        spot = move(x, 0.082, 0.0140) @ turn("Z", -90 + lean)
        m.tube([(-0.104, 0, 0), (0.046, 0, 0), (0.058, 0, 0)], [0.0033, 0.0033, 0.0008], "ahsap_acik", sides=10, matrix=spot)
        end = spot @ move(-0.110, 0, 0) @ turn("Z", 90) @ turn("X", -90)
        for back in (0, 180):
            head = kedi_basi(0.0260, 0.0230, 32) if x < 0 else kalp_cizgisi(0.0240, 28)
            kabart(m, head, 0.0072, "seker", end @ turn("Z", back), kat=3, daralma=0.62, gom=0.0, sirt=False)
        if x < 0:
            floor = yokla(m, end, 0.02)
            for s in (-1, 1):
                kabart(m, oval(0.0016, 0.0022, 10, s * 0.0052, -0.0010), 0.0010, "goz_siyah", end, floor, kat=2, daralma=1.0)
            kabart(m, oval(0.0013, 0.0010, 8, 0, -0.0034), 0.0010, "krem", end, floor, kat=2, daralma=1.0)
    m.hull_box((0.112, 0.165, 0.0150), (0, -0.002, 0.0075))
    m.hull_box((0.060, 0.240, 0.0120), (0, 0.082, 0.0110))

# --- Duvardakiler: vurulana kadar asılı durur ----------------------------------------

def tablo(m, w, h, kenar, frame, zemin, kose_r=0.050, lob=0, derin=0.006):
    """Tombul çerçeveli duvar tablosu. Başlangıç noktası ortası; duvar +Y yönünde. Resmin zemini y = 0.002'dedir."""
    count = lob * 4 if lob else 88
    outer = yumusat(yuvar(w, h, kose_r, 8), count, 0.006)
    halka(m, dilimli(outer, derin, lob) if lob else outer, yumusat(yuvar(w - 2 * kenar, h - 2 * kenar, kose_r * 0.55, 8), count, 0.006), 0.0150, frame, arka=0.0115)
    plaka(m, yuvar(w - 1.5 * kenar, h - 1.5 * kenar, kose_r * 0.7, 4), 0.0020, 0.0105, zemin, yuvarlak=0.001, kat=1)
    m.hull_box((w, 0.024, h), (0, 0, 0))


def papatya(m, x, z, en, paint, orta, matrix=None, yaprak=5, kalin=0.0040):
    kabart(m, cicek_cizgisi(en, yaprak, yaprak * 8), kalin, paint, (matrix or Matrix()) @ move(x, 0.0020, z), kat=2, daralma=0.30)
    kabart(m, oval(en * 0.17, en * 0.17, 14), kalin + 0.0016, orta, (matrix or Matrix()) @ move(x, 0.0020, z), kat=2, daralma=0.7)


@item(kutle=0.8, malzeme="ahsap", asili=True)
def tablo_manzara(m):
    """Gülen güneş, tepeler ve kalp bacalı ev; çerçevesi bulut gibi."""
    tablo(m, 0.46, 0.34, 0.036, "sut", "gok", kose_r=0.080, lob=30, derin=0.0075)
    flat = move(0, 0.0020, 0)
    sun = move(0.1000, 0.0020, 0.0560)
    kabart(m, dilimli([(0.0520 * math.cos(a), 0.0520 * math.sin(a)) for a in (2 * math.pi * k / 60 for k in range(60))], 0.0090, 12, 1.1), 0.0030, "turuncu", sun, kat=2, daralma=0.12)
    kabart(m, oval(0.0400, 0.0400, 36), 0.0060, "limonata", sun, kat=3, daralma=0.25)
    yuzcuk(m, 0.0640, sun @ move(0, -0.0058, -0.0020), "gulen", yanak="turuncu", parlak="sut", kabarik=0.6)
    for x, z, size in ((-0.1080, 0.0820, 0.088), (-0.0050, 0.0980, 0.058)):
        kabart(m, bulut_cizgisi(size, size * 0.55, 48), 0.0060, "sut", flat @ move(x, 0, z), kat=3, daralma=0.35)

    def hill(points, thick, paint):
        line = curve(points, 6)
        kabart(m, [(x, max(z, -0.1330)) for x, z in line] + [(line[-1][0], -0.1330), (line[0][0], -0.1330)][::1], thick, paint, flat, kat=2, daralma=0.02, orta=(0.0, -0.1000))
    hill([(0.1930, -0.0560), (0.1300, -0.0260), (0.0600, -0.0420), (0.0000, -0.0800), (-0.0700, -0.1000)], 0.0030, "yaprak_acik")
    hill([(0.1700, -0.1320), (0.1000, -0.1180), (0.0200, -0.0880), (-0.0600, -0.0480), (-0.1400, -0.0520), (-0.1930, -0.0740)], 0.0056, "fistik")
    house = flat @ move(-0.0950, -0.0050, -0.0420)
    kabart(m, yuvar(0.0600, 0.0500, 0.0080, 3), 0.0060, "sut", house, kat=2, daralma=0.10)
    kabart(m, yuvarla([(-0.0420, 0.0200), (0.0420, 0.0200), (0.0, 0.0620)], 0.22, 4), 0.0090, "seker", house, kat=2, daralma=0.12)
    kabart(m, kalp_cizgisi(0.0230, 28), 0.0080, "seker", house @ move(0, 0, -0.0010), kat=2, daralma=0.3)
    ground = yokla(m, flat, 0.1)
    for x, z, size in ((0.0350, -0.1050, 0.026), (0.1000, -0.0980, 0.030), (0.1520, -0.0760, 0.024), (-0.0250, -0.0960, 0.024), (-0.1500, -0.0980, 0.028)):
        papatya(m, x, z, size, "seker" if x > 0 else "sut", "limonata", move(0, ground(x, z), 0), kalin=0.0030)


@item(kutle=0.6, malzeme="ahsap", asili=True)
def tablo_balik(m):
    """Tombul dudaklı balık ve kalp baloncukları; çerçevesi inci dizili."""
    w, h = 0.34, 0.27
    tablo(m, w, h, 0.034, "lavanta", "gok", kose_r=0.055)
    for x, z in yumusat(yuvar(w - 0.036, h - 0.036, 0.040, 8), 26, 0.004):
        m.ball(1.0, (x, -0.0150, z), "sut", scale=(0.0062, 0.0048, 0.0062), segments=10)
    flat = move(0, 0.0020, 0)
    body = flat @ move(-0.0080, 0, 0.0020)
    kabart(m, yuvarla([(0.0400, 0.0060), (0.0960, 0.0440), (0.0840, 0.0), (0.0960, -0.0440), (0.0400, -0.0060)], 0.34, 4), 0.0060, "seker", body, kat=3, daralma=0.25)
    kabart(m, yuvarla([(-0.0300, 0.0320), (0.0300, 0.0320), (0.0220, 0.0640), (-0.0100, 0.0620)], 0.36, 4), 0.0050, "seker", body, kat=3, daralma=0.25)
    kabart(m, oval(0.0640, 0.0450, 44), 0.0125, "turuncu", body, kat=4, daralma=0.6)
    ground = yokla(m, body, 0.1)
    for x in (0.0080, 0.0290):
        m.tube([(x + 0.0110 * math.cos(a), ground(x + 0.0110 * math.cos(a), 0.0300 * math.sin(a)) - 0.0002, 0.0300 * math.sin(a)) for a in (math.radians(-75 + 15 * k) for k in range(11))], 0.0020, "sut", sides=6, matrix=body)
    kabart(m, oval(0.0140, 0.0165, 22, -0.0310, 0.0100), 0.0030, "sut", body, ground, kat=3, daralma=0.5)
    ground = yokla(m, body, 0.1)
    kabart(m, oval(0.0092, 0.0118, 18, -0.0330, 0.0090), 0.0018, "goz_siyah", body, ground, kat=2, daralma=0.6)
    ground = yokla(m, body, 0.1)
    kabart(m, oval(0.0034, 0.0038, 10, -0.0356, 0.0136), 0.0010, "sut", body, ground, kat=2, daralma=0.8)
    kabart(m, oval(0.0100, 0.0062, 14, -0.0200, -0.0150), 0.0012, "seker", body, ground, kat=2, daralma=0.6)
    for z in (-0.0020, -0.0120):
        m.ball(1.0, (-0.0640, -0.0050, z), "seker", scale=(0.0070, 0.0060, 0.0062), segments=12, matrix=body)
    for x, z, size in ((-0.0960, 0.0240, 0.020), (-0.1060, 0.0540, 0.026), (-0.0880, 0.0800, 0.018), (0.0950, 0.0760, 0.022)):
        kabart(m, kalp_cizgisi(size, 26), 0.0050, "sut", flat @ move(x, 0, z), kat=3, daralma=0.45)
    for x, tall, lean in ((0.0980, 0.074, 1), (0.1160, 0.050, -1), (-0.1100, 0.056, 1), (0.0760, 0.040, -1)):
        points = [(x + lean * 0.0070 * math.sin(k * 0.8), 0.0010, -0.1000 + tall * k / 11) for k in range(12)]
        m.tube(points, [0.0060 - 0.0040 * (k / 11) ** 2 for k in range(12)], "fistik", sides=8, flat=0.6, wide=(1, 0, 0))


@item(kutle=0.55, malzeme="ahsap", asili=True)
def tablo_cicek(m):
    """Fiyonklu vazoda iri papatyalar; çerçevesinin tepesinde kurdele."""
    tablo(m, 0.27, 0.36, 0.033, "pudra", "vanilya", kose_r=0.066, lob=26, derin=0.0060)
    flat = move(0, 0.0020, 0)
    flowers = [(-0.0440, 0.0620, 0.074, "seker"), (0.0400, 0.0860, 0.070, "lavanta"), (0.0010, 0.0220, 0.070, "bebek_mavi"), (0.0580, 0.0200, 0.050, "seker"), (-0.0600, 0.0, 0.048, "lavanta")]
    for x, z, size, name in flowers:
        m.tube(curve([(x, 0.0010, z), (x * 0.7, 0.0010, z * 0.4 - 0.030), (x * 0.25, 0.0010, -0.0700)], 3), 0.0026, "yaprak_acik", sides=6)
    for x, z, lean in ((-0.0480, -0.0300, 40), (0.0460, -0.0260, -40), (0.0760, 0.0560, -60), (-0.0780, 0.0360, 60)):
        kabart(m, oval(0.0115, 0.0230, 18), 0.0040, "yaprak_acik", flat @ move(x, 0, z) @ turn("Y", -lean), kat=2, daralma=0.35)
    for x, z, size, name in flowers:
        papatya(m, x, z, size, name, "limonata", yaprak=6, kalin=0.0070)
    vase = yumusat(curve([(0.0240, -0.0580), (0.0260, -0.0680), (0.0460, -0.0920), (0.0420, -0.1200), (0.0260, -0.1330), (-0.0260, -0.1330), (-0.0420, -0.1200), (-0.0460, -0.0920), (-0.0260, -0.0680), (-0.0240, -0.0580)], 3)[::-1], 44, 0.008)
    kabart(m, vase, 0.0110, "bebek_mavi", flat, kat=4, daralma=0.35, orta=(0, -0.0980))
    kurdele(m, 0.0520, "seker", flat @ move(0, -0.0120, -0.0720))
    kurdele(m, 0.0960, "seker", move(0, -0.0150, 0.1640))


@item(pieces=11, seed=45, kutle=0.8, malzeme="cam", kirilma=2.2, asili=True, ses="tiktak")
def duvar_saati(m):
    """Kedi başı duvar saati: akreple yelkovan burnundan çıkıyor."""
    face = turn("X", 90)
    m.lathe([(0, -0.0140), (0.1240, -0.0140)] + curve([(0.1300, -0.0128), (0.1400, -0.0060), (0.1440, 0.0040), (0.1405, 0.0140), (0.1310, 0.0198), (0.1220, 0.0176), (0.1180, 0.0122)], 2) + [(0, 0.0120)],
            lambda c, n: "sut" if n.y < -0.9 and math.hypot(c.x, c.z) < 0.1172 else "renkli", segments=48, matrix=face)
    kulakciklar(m, 0.0860, 0.0700, 0.1700, "renkli", "seker", move(0, 0.0, 0.0960), yatik=30)
    dial = move(0, -0.0120, 0)
    for hour in range(12):
        x, z = 0.0985 * math.sin(math.pi * hour / 6), 0.0985 * math.cos(math.pi * hour / 6)
        if hour % 3 == 0:
            kabart(m, kalp_cizgisi(0.0210, 26), 0.0024, "seker", dial @ move(x, 0, z), kat=2, daralma=0.4)
        else:
            kabart(m, oval(0.0034, 0.0034, 10, x, z), 0.0005, "goz_siyah", dial, kat=2, daralma=0.6, gom=0.0001)
    yuzcuk(m, 0.1280, dial @ move(0, 0, 0.0340), "agizsiz", yanak="seker", parlak="sut", kabarik=0.55)
    for s in (-1, 1):
        m.tube([(s * 0.0090 - 0.0090 * math.cos(a), -0.0010, -0.0165 - 0.0090 * math.sin(a)) for a in (math.pi * k / 8 for k in range(9))], 0.0019, "goz_siyah", sides=6, matrix=dial)
    for s in (-1, 1):
        for k in (0, 1):
            m.tube([(s * 0.0560, -0.0006, -0.0110 - 0.0090 * k), (s * 0.0800, -0.0006, -0.0080 - 0.0160 * k)], 0.0012, "goz_siyah", sides=6, matrix=dial)
    for angle, length, wide in ((-62, 0.0560, 0.0080), (62, 0.0820, 0.0060)):
        hand = dial @ move(0, -0.0048, 0.0) @ turn("Y", angle)
        plaka(m, yuvarla([(-wide / 2, -0.0080), (wide / 2, -0.0080), (wide * 0.62, length * 0.72), (0, length), (-wide * 0.62, length * 0.72)], 0.3, 2), -0.0012, 0.0012, "seker", hand, yuvarlak=0.0008, kat=1)
    kabart(m, kalp_cizgisi(0.0240, 30), 0.0080, "seker", dial @ move(0, -0.0020, 0.0), kat=3, daralma=0.5)
    m.hull_rings([(0.140, -0.014), (0.140, 0.018)], matrix=face)


def tv_kasasi(m):
    """Televizyonun patileri ve kedi kulağı biçimindeki antenleri."""
    for x in (-0.170, 0.170):
        for y in (-0.090, 0.095):
            m.tube([(x * 1.03, y, 0.022), (x, y, 0.080)], [0.0200, 0.0260], "sut", sides=14)
            pati_ayak(m, 0.080, 0.0400, "sut", move(x * 1.03, y, 0), tirnak="seker", segments=16)
    for s in (-1, 1):
        ear = curve([(s * 0.0500, 0.040, 0.4400), (s * 0.0680, 0.040, 0.5300), (s * 0.1230, 0.040, 0.6560), (s * 0.1420, 0.040, 0.6560), (s * 0.1860, 0.040, 0.5300), (s * 0.1960, 0.040, 0.4400)], 5)
        m.tube(ear, 0.0058, "pirinc", sides=10)
        m.ball(1.0, (s * 0.1330, 0.040, 0.6640), "seker", scale=(0.0140, 0.0120, 0.0130), segments=14)


@item(pieces=15, seed=46, kutle=4.5, malzeme="cam", kirilma=2.4, whole=(tv_kasasi,), ses="tv")
def televizyon(m):
    """Tombul televizyon: antenleri kedi kulağı, düğmeleri kalp ve yıldız, hoparlörü pati."""
    sisman(m, (0.556, 0.316, 0.392), (0, 0.004, 0.2550), "pudra", 0.080, (0.002, 0.004, 0.0), ara=2, yay=5)
    plaka(m, yuvar(0.500, 0.340, 0.070, 7), -0.1680, -0.1300, "sut", move(0, 0, 0.255), yuvarlak=0.0100)
    m.puff((0.360, 0.050, 0.290), (-0.055, -0.158, 0.255), "cam_koyu", square=(0.36, 0.36), segments=36)
    heart = move(0.1860, -0.1680, 0.3480)
    kabart(m, kalp_cizgisi(0.0560, 40), 0.0180, "seker", heart, daralma=0.45)
    kabart(m, yildiz_cizgisi(0.0580, adim=3), 0.0170, "limonata", move(0.1860, -0.1680, 0.2790), daralma=0.45)
    patik(m, 0.0660, 0.0070, "seker", move(0.1860, -0.1680, 0.1960))
    m.hull_box((0.550, 0.330, 0.400), (0, 0, 0.255))
    m.hull_box((0.380, 0.240, 0.060), (0, 0, 0.030))

# --- Oturma yerleri -----------------------------------------------------------------

def upholstered(m, w, seats):
    """Ayı kucağı gibi yumuşak koltuk; w dış genişlik, seats minder sayısı. Kollarının ucu pati."""
    d, inner = 0.82, w - 0.36
    for x in (-1, 1):
        for y in (-1, 1):
            at = move(x * (w / 2 - 0.100), y * (d / 2 - 0.110))
            pati_ayak(m, 0.115, 0.062, "pelus_beyaz", at, tirnak="seker", segments=16)
            m.lathe([(0, 0.040), (0.0360, 0.040), (0.0420, 0.110), (0, 0.115)], "pelus_beyaz", segments=16, matrix=at)
    sisman(m, (w - 0.050, d - 0.070, 0.200), (0, 0.005, 0.2000), "renkli_mat", 0.060, (0, 0.004, 0), ara=2, yay=3)
    tarak(m, w - 0.300, 0.0560, round((w - 0.300) / 0.062), 0.0160, "pelus_beyaz", move(0, -d / 2 + 0.054, 0.1260), kenar=0.004, nokta=5, girinti=0.0300)
    for i in range(seats):
        x, wide = (i - (seats - 1) / 2) * inner / seats, inner / seats
        sisman(m, (wide - 0.004, 0.640, 0.170), (x, -0.075, 0.3460), "renkli_mat", 0.066, (0.0, 0.012, 0.009), ara=3, yay=3)
        pillow = turn("X", -11, (0, 0.205, 0.430))
        sisman(m, (wide - 0.018, 0.150, 0.390), (x, 0.205, 0.6000), "renkli_mat", 0.070, (0, 0.026, 0.010), ara=3, yay=3, matrix=pillow)
        front = pillow @ move(x, 0, 0.6150)
        kabart(m, kalp_cizgisi(0.180, 44), 0.0170, "pelus_beyaz", front, yokla(m, front, 0.4), kat=4, daralma=0.45, gom=0.004)
    for x in (-1, 1):
        side = x * (w / 2 - 0.097)
        sisman(m, (0.170, d - 0.110, 0.360), (side, -0.005, 0.3950), "renkli_mat", 0.060, (0, 0, 0), ara=2, yay=3)
        uzuv(m, [(side, -0.3020, 0.5820), (side, 0.0, 0.5820), (side, 0.2700, 0.5820)], [0.0950, 0.0960, 0.0950], "renkli_mat", sides=22)
        paw = move(side, 0, 0.5820)
        patik(m, 0.1400, 0.0050, "pelus_beyaz", paw, yokla(m, paw, 0.6))
    m.hull_box((w - 0.05, d - 0.08, 0.330), (0, 0.000, 0.265))
    m.hull_box((inner, 0.600, 0.060), (0, -0.080, 0.405))
    m.hull([(x * (w / 2 - 0.07), y, z) for x in (-1, 1) for y, z in ((0.170, 0.300), (0.400, 0.300), (0.300, 0.910), (0.460, 0.900))])
    for x in (-1, 1):
        side = x * (w / 2 - 0.095)
        m.hull([(side + a * 0.090, y, z) for a in (-1, 1) for y in (-0.385, 0.330) for z in (0.120, 0.590)] + [(side + a * 0.045, y, 0.677) for a in (-1, 1) for y in (-0.370, 0.330)])


@item(malzeme="yumusak", katman="sabit", tirmala=True)
def koltuk(m):
    """Ayı kulaklı koltuk."""
    upholstered(m, 0.92, 1)
    lean = turn("X", -9, (0, 0.300, 0.300))
    sisman(m, (0.830, 0.215, 0.640), (0, 0.300, 0.5780), "renkli_mat", 0.106, (0, 0.012, 0.010), ara=2, yay=5, matrix=lean)
    for s in (-1, 1):
        kulakcik(m, 0.2080, 0.1560, "renkli_mat", "pelus_beyaz", lean @ move(s * 0.3020, 0.2640, 0.7980) @ turn("Y", s * 20), "ayi")


@item(malzeme="yumusak", katman="sabit", tirmala=True)
def kanepe(m):
    """Arkası bulut gibi kabaran kanepe."""
    upholstered(m, 1.72, 2)
    lean = turn("X", -9, (0, 0.300, 0.300))
    sisman(m, (1.600, 0.200, 0.520), (0, 0.300, 0.5200), "renkli_mat", 0.090, (0, 0.010, 0), ara=2, yay=4, matrix=lean)
    for x, wide, tall in ((-0.6500, 0.1800, 0.8350), (-0.3500, 0.2100, 0.9000), (0.0, 0.2300, 0.9180), (0.3500, 0.2100, 0.9000), (0.6500, 0.1800, 0.8350)):
        m.ball(1.0, (x, 0.300, tall - 0.190), "renkli_mat", scale=(wide, 0.1160, 0.1900), segments=22, matrix=lean)


@item(malzeme="ahsap", katman="sabit")
def sehpa(m):
    """Bisküvi kenarlı orta sehpa; altında bulut rafı var, patilerinin üstünde durur."""
    line = dilimli(yumusat(kose(1.040, 0.620, 2.8, 96), 128, 0.004), 0.0090, 32)
    yigin(m, [(iceri(line, 0.0130), 0.3880), (iceri(line, 0.0036), 0.3915), (line, 0.4010), (line, 0.4130), (iceri(line, 0.0036), 0.4222), (iceri(line, 0.0130), 0.4260)], "ahsap_acik")
    apron = yumusat(kose(0.880, 0.470, 2.8, 96), 120, 0.004)
    etek(m, apron, 0.3280, 0.3930, 0.0260, 24, 0.0160, "boya_beyaz")
    shelf = dilimli(yumusat(kose(0.740, 0.360, 2.6, 96), 96, 0.004), 0.0170, 16)
    yigin(m, [(iceri(shelf, 0.0110), 0.1360), (iceri(shelf, 0.0030), 0.1390), (shelf, 0.1460), (shelf, 0.1530), (iceri(shelf, 0.0030), 0.1595), (iceri(shelf, 0.0110), 0.1620)], "pudra")
    for x in (-1, 1):
        for y in (-1, 1):
            foot = move(x * 0.395, y * 0.215)
            pati_ayak(m, 0.088, 0.048, "boya_beyaz", foot, tirnak="seker", segments=16)
            path = curve([(x * 0.395, y * 0.215, 0.030), (x * 0.368, y * 0.188, 0.120), (x * 0.352, y * 0.172, 0.240), (x * 0.362, y * 0.180, 0.390)], 3)
            m.tube(path, [0.0230, 0.0215, 0.0210, 0.0215, 0.0230, 0.0250, 0.0280, 0.0310, 0.0330, 0.0340], "boya_beyaz", sides=16)
            m.hull([(x * 0.38 + a * 0.022, y * 0.20 + b * 0.022, z) for a in (-1, 1) for b in (-1, 1) for z in (0, 0.36)])
    for y in (-1, 1):
        face = turn("Z", 0 if y < 0 else 180) @ move(0, -0.2350, 0.3560)
        kabart(m, kalp_cizgisi(0.0560, 34), 0.0120, "seker", face, daralma=0.5)
    m.hull([(x * a, y * b, z) for a, b in ((0.515, 0.170), (0.330, 0.305)) for x in (-1, 1) for y in (-1, 1) for z in (0.340, 0.426)])
    m.hull_box((0.60, 0.30, 0.022), (0, 0, 0.151))


@item(malzeme="ahsap", katman="sabit")
def sallanan_sandalye(m):
    """Nine'nin sallanan sandalyesi: başlığı kedi başı, sırt yastığı kocaman bir kalp."""
    wood = "ahsap_acik"
    for x in (-1, 1):
        ys = [-0.42 + 0.07 * k for k in range(13)]
        uzuv(m, [(x * 0.245, y, 0.0200 + 0.55 * y * y) for y in ys], [0.0200] * 13, wood, sides=12)
        for y in (-1, 1):
            m.ball(1.0, (x * 0.245, y * 0.4230, 0.1200), "pelus_beyaz", scale=(0.0270, 0.0280, 0.0270), segments=14)
        for y, top_y in ((-0.215, -0.190), (0.205, 0.170)):
            m.tube([(x * 0.240, y, 0.040), (x * 0.232, (y + top_y) / 2, 0.210), (x * 0.225, top_y, 0.380)], [0.0190, 0.0225, 0.0210], wood, sides=14)
        m.tube(curve([(x * 0.222, 0.180, 0.360), (x * 0.226, 0.250, 0.640), (x * 0.216, 0.326, 0.920), (x * 0.205, 0.345, 0.985)], 2), 0.0190, wood, sides=14)
        m.tube(curve([(x * 0.236, 0.244, 0.600), (x * 0.262, 0.050, 0.609), (x * 0.268, -0.150, 0.603), (x * 0.262, -0.225, 0.592)], 3), 0.0215, wood, sides=14, flat=0.70, wide=(1, 0, 0))
        pad = move(x * 0.262, -0.2280, 0.5930)
        m.ball(1.0, (0, 0, 0), "pelus_beyaz", scale=(0.0320, 0.0340, 0.0260), segments=16, matrix=pad)
        m.tube([(x * 0.228, -0.185, 0.380), (x * 0.262, -0.190, 0.590)], 0.0165, wood, sides=12)
        m.hull([(x * 0.245 + a * 0.018, y, z) for a in (-1, 1) for y, z in ((-0.42, 0.115), (-0.30, 0.050), (0, 0), (0.30, 0.050), (0.42, 0.115), (0.20, 0.120), (-0.20, 0.120))])
        for y in (-0.205, 0.188):
            m.hull_box((0.036, 0.040, 0.300), (x * 0.232, y, 0.230))
        m.hull_box((0.044, 0.470, 0.030), (x * 0.258, 0.000, 0.600))
        m.hull_box((0.030, 0.030, 0.210), (x * 0.246, -0.188, 0.490))
    tepsi(m, 0.500, 0.456, 0.3640, 0.4040, wood, kose_r=0.080, yuvarlak=0.0170, matrix=move(0, -0.010))
    for k in range(4):
        x = (k - 1.5) * 0.090
        m.tube([(x, 0.192, 0.390), (x, 0.262, 0.640), (x, 0.330, 0.915)], 0.0105, wood, sides=10)
    head = move(0, 0.3480, 0.9760) @ turn("X", -14)
    plaka(m, kedi_basi(0.480, 0.200, 72), -0.0190, 0.0190, wood, head, yuvarlak=0.0150)
    for s in (-1, 1):
        kabart(m, yuvarla([(s * 0.1230, 0.0440), (s * 0.1900, 0.0200), (s * 0.1760, 0.0720)][::s], 0.30, 4), 0.0040, "seker", head @ move(0, -0.0190, 0), kat=2)
    kabart(m, kalp_cizgisi(0.0900, 40), 0.0120, "seker", head @ move(0, -0.0190, -0.0240), daralma=0.45)
    sisman(m, (0.440, 0.405, 0.0820), (0, -0.015, 0.4350), "pelus_pembe", 0.0400, (0.004, 0.004, 0.0025), ara=2, yay=4)
    m.tube([(x, y - 0.015, 0.4350) for x, y in yumusat(yuvar(0.448, 0.413, 0.045, 6), 56, 0.004)], 0.0060, "pelus_beyaz", sides=8, closed=True)
    back = move(0, 0.2470, 0.6500) @ turn("X", -15)
    kabart(m, kalp_cizgisi(0.4000, 60), 0.0400, "pelus_pembe", back, kat=5, daralma=0.50, gom=0.0)
    kabart(m, kalp_cizgisi(0.4000, 60), 0.0120, "pelus_pembe", back @ turn("Z", 180), kat=3, daralma=0.35, gom=0.0)
    m.hull_box((0.480, 0.440, 0.090), (0, -0.010, 0.420))
    m.hull([(x * 0.225, y, z) for x in (-1, 1) for y, z in ((0.160, 0.400), (0.220, 0.400), (0.320, 1.020), (0.385, 1.020))])


# --- Büyükler ------------------------------------------------------------------------

@item(malzeme="metal", katman="sabit")
def soba(m):
    """Sarman kedi soba: ateş ağzında yanar. Borusu 2,8 metredeki tavana çıkar."""
    for x in (-1, 1):
        for y in (-1, 1):
            at = move(x * 0.198, y * 0.158)
            pati_ayak(m, 0.112, 0.058, "sut", at, tirnak="yanak", segments=16)
            m.lathe([(0, 0.040), (0.0380, 0.040), (0.0440, 0.150), (0, 0.155)], "seftali", segments=16, matrix=at)
    sisman(m, (0.486, 0.404, 0.496), (0, 0, 0.3860), "seftali", 0.075, (0.004, 0.006, 0), ara=3, yay=4)
    tepsi(m, 0.520, 0.440, 0.6240, 0.6550, "sut", kose_r=0.080, yuvarlak=0.0150)
    patik(m, 0.1700, 0.0016, "turuncu", move(-0.1200, -0.0650, 0.6550) @ YUKARI)
    front = move(0, 0, 0.4130)
    ground = yokla(m, front, 0.6)
    depth = ground(0, 0)
    mouth = yumusat([(-0.1250, 0.0800), (0.1250, 0.0800)][::-1] + [(0.1350 * math.cos(a), 0.0650 + 0.1500 * math.sin(a)) for a in (-math.pi * k / 16 for k in range(17))][::-1], 72, 0.016)
    plate = front @ move(0, depth, 0)
    halka(m, mouth, iceri(mouth, 0.0230), 0.0200, "sut", plate, arka=0.010)
    plaka(m, iceri(mouth, 0.0180), -0.0060, 0.0060, "kor", plate, yuvarlak=0.001, kat=1)
    kabart(m, [(x, z + 0.0050) for x, z in kalp_cizgisi(0.1080, 44)], 0.0110, "neon_sari", plate @ move(0, -0.0060, 0), kat=3, daralma=0.45)
    for x, z, size in ((-0.0800, 0.0420, 0.022), (0.0800, 0.0420, 0.022)):
        kabart(m, [(x + u, z + v) for u, v in yildiz_cizgisi(size, adim=2)], 0.0070, "neon_sari", plate @ move(0, -0.0060, 0), kat=2, daralma=0.4)
    eyes = move(0, 0, 0.5620)
    yuzcuk(m, 0.3300, eyes, "agizsiz", yokla(m, eyes, 0.6), yanak="yanak", parlak="sut", kabarik=0.8)
    for s in (-1, 1):
        for k in (0, 1):
            z = 0.4440 - 0.0360 * k
            uzuv(m, [(s * x, ground(s * x, z - 0.413) - 0.0010, z + (x - 0.1720) * (0.12 - 0.28 * k)) for x in (0.1720, 0.1930, 0.2140)], 0.0032, "goz_siyah", sides=8)
        for k in range(3):
            stripe = turn("Z", s * 90) @ move(0, 0, 0.5000 - 0.0820 * k)
            points = [(0.0700 + 0.0560, 0.0), (0.0, 0.0180), (-0.0300, 0.0), (0.0, -0.0180)]
            kabart(m, yuvarla([(-x * s, z) for x, z in points][::-s], 0.42, 4), 0.0050, "turuncu", stripe, yokla(m, stripe, 0.6), kat=2, daralma=0.35)
        kulakcik(m, 0.1220, 0.0900, "seftali", "yanak", move(s * 0.1960, 0.1500, 0.6480) @ turn("Y", s * 10))
    drawer = move(0, depth, 0.2130)
    sisman(m, (0.2300, 0.0220, 0.0660), (0, 0, 0), "sut", 0.0105, (0, 0.003, 0), ara=2, yay=3, matrix=drawer)
    kabart(m, kalp_cizgisi(0.0440, 32), 0.0180, "pirinc", drawer @ move(0, -0.0120, 0), daralma=0.5)
    pipe = move(0.100, 0.080)
    m.lathe([(0.0600, 0.6500), (0.0795, 0.6500), (0.0815, 0.6600), (0.0770, 0.6720), (0.0655, 0.6800), (0.0620, 0.6950), (0.0620, 1.6000), (0.0620, 2.7700)], "seftali", segments=26, matrix=pipe)
    for z in (1.10, 1.85):
        m.lathe([(0.0600, z - 0.004), (0.0690, z), (0.0715, z + 0.018), (0.0690, z + 0.036), (0.0600, z + 0.040)], "sut", segments=26, matrix=pipe)
    for z in (0.92, 1.47, 2.28):
        badge = pipe @ move(0, 0, z)
        kabart(m, kalp_cizgisi(0.0640, 34), 0.0070, "sut", badge, yokla(m, badge, 0.3), kat=2, daralma=0.4)
    dalga(m, [(0.0600, 2.7550), (0.0900, 2.7650, 0.0060), (0.1260, 2.7860, 0.0160), (0.1280, 2.8000, 0.0160), (0.0600, 2.8000)], "sut", lob=9, kat=4, matrix=pipe)
    m.hull_box((0.500, 0.420, 0.520), (0, 0, 0.400))
    m.hull_box((0.520, 0.440, 0.030), (0, 0, 0.640))
    for x in (-1, 1):
        for y in (-1, 1):
            m.hull_box((0.050, 0.050, 0.145), (x * 0.200, y * 0.160, 0.0725))
    m.hull_rings([(0.066, 0.650), (0.066, 2.800)], sides=10, center=(0.100, 0.080))


@item(malzeme="ahsap", katman="sabit")
def ayakli_saat(m):
    """Sarkaçlı ayaklı saat, başı kedi. Sarkaç ayrı modeldir ve dolabın içinde sallanır."""
    w, d = 0.44, 0.26
    sisman(m, (w + 0.060, d + 0.040, 0.1000), (0, 0, 0.0600), "sut", 0.0340, 0.0, ara=1, yay=3)
    for x in (-1, 1):
        pati_ayak(m, 0.1300, 0.0640, "sut", move(x * 0.1650, -0.0960), tirnak="seker", segments=18)
    sisman(m, (w, d, 0.3700), (0, 0, 0.2700), "lila", 0.0360, (0.004, 0.004, 0), ara=2, yay=3)
    panel = move(0, 0, 0.2750)
    kabart(m, kalp_cizgisi(0.2300, 52), 0.0150, "sut", panel, yokla(m, panel, 0.4), kat=4, daralma=0.30)
    kabart(m, kalp_cizgisi(0.1500, 44), 0.0120, "seker", panel, yokla(m, panel, 0.4), kat=4, daralma=0.40)
    sisman(m, (w + 0.030, d + 0.020, 0.0380), (0, 0, 0.4600), "sut", 0.0170, 0.0, ara=1, yay=3)
    for x in (-1, 1):
        sisman(m, (0.0600, d - 0.050, 0.9900), (x * 0.1700, 0, 0.9500), "lila", 0.0220, 0.0, ara=1, yay=3)
        m.hull_box((0.060, d - 0.05, 0.960), (x * 0.1700, 0, 0.950))
        for k, z in enumerate((0.640, 0.800, 0.960, 1.120, 1.280)):
            kabart(m, kalp_cizgisi(0.0340, 26) if k % 2 == 0 else cicek_cizgisi(0.0360, 5, 30), 0.0050, "sut", move(x * 0.1700, -d / 2 + 0.0250, z), kat=2, daralma=0.45)
    m.box((0.3200, 0.0200, 0.9700), (0, d / 2 - 0.040, 0.950), "pudra", radius=0, steps=1)
    for x, z, size in ((-0.0750, 0.560, 0.050), (0.0600, 0.620, 0.036), (0.0850, 1.180, 0.050), (-0.0850, 1.080, 0.040), (0.0, 1.300, 0.042), (-0.0600, 0.860, 0.034), (0.0850, 0.880, 0.040)):
        kabart(m, yildiz_cizgisi(size, adim=2), 0.0040, "sut", move(x, d / 2 - 0.050, z), kat=2, daralma=0.35)
    tarak(m, 0.3000, 0.0560, 6, 0.0140, "sut", move(0, -d / 2 + 0.0320, 1.4260), kenar=0.003, nokta=6, girinti=0.0250)
    sisman(m, (w + 0.030, d + 0.020, 0.0420), (0, 0, 1.4400), "sut", 0.0190, 0.0, ara=1, yay=3)
    sisman(m, (0.4680, d, 0.4640), (0, 0, 1.6720), "lila", 0.0800, (0.003, 0, 0.012), ara=2, yay=5)
    front = yokla(m, move(0, 0, 0), 0.4)
    for s in (-1, 1):
        kulakcik(m, 0.1560, 0.1660, "lila", "seker", move(s * 0.1350, 0, 1.9000) @ turn("Y", s * 13))
        kabart(m, oval(0.0230, 0.0150, 20, s * 0.1800, 1.5260), 0.0040, "yanak", None, front, kat=2, daralma=1.0)
    face = move(0, -d / 2, 1.665) @ turn("X", 90)
    m.lathe([(0, 0.0040), (0.1500, 0.0040), (0.1520, 0.0)], "vanilya", segments=48, matrix=face)
    m.lathe(curve([(0.1470, -0.0020), (0.1500, 0.0110), (0.1600, 0.0180), (0.1710, 0.0140), (0.1740, 0.0020), (0.1720, -0.0060)], 2), "sut", segments=48, matrix=face)
    dial = move(0, -d / 2 - 0.0040, 1.665)
    for hour in range(12):
        x, z = 0.1240 * math.sin(math.pi * hour / 6), 0.1240 * math.cos(math.pi * hour / 6)
        kabart(m, [(x + u, z + v) for u, v in (kalp_cizgisi(0.0280, 28) if hour % 3 == 0 else oval(0.0062, 0.0062, 12))], 0.0030, "seker", dial, kat=2, daralma=0.45)
    for angle, length, wide in ((-60, 0.0740, 0.0125), (0, 0.1060, 0.0095)):
        hand = dial @ move(0, -0.0045, 0) @ turn("Y", angle)
        plaka(m, yuvarla([(-wide / 2, -0.0100), (wide / 2, -0.0100), (wide * 0.70, length * 0.72), (0, length), (-wide * 0.70, length * 0.72)], 0.3, 2), -0.0014, 0.0014, "goz_siyah", hand, yuvarlak=0.0009, kat=1)
    kabart(m, kalp_cizgisi(0.0320, 32), 0.0100, "seker", dial @ move(0, -0.0010, 0), daralma=0.5)
    for back in (0, 180):
        kabart(m, kalp_cizgisi(0.1420, 48), 0.0480, "seker", move(0, 0, 2.0060) @ turn("Z", back), kat=4, daralma=0.6, gom=0.0)
    dalga(m, [(0, 1.9000), (0.0560, 1.9000, 0.0060), (0.0620, 1.9200, 0.0070), (0.0560, 1.9360, 0.0050), (0.0200, 1.9470), (0, 1.9480)], "sut", lob=8, kat=4)
    m.hull_box((w + 0.05, d + 0.04, 0.480), (0, 0, 0.240))
    m.hull_box((w - 0.080, 0.020, 0.960), (0, d / 2 - 0.040, 0.950))
    m.hull_box((w + 0.030, d + 0.020, 0.500), (0, 0, 1.670))
    m.hull([(x, y, z) for y in (-0.145, 0.145) for x, z in ((-0.250, 1.880), (0.250, 1.880), (-0.250, 1.915), (0.250, 1.915), (0, 2.05))])


@item(kutle=2.6, malzeme="metal", katman="mobilya", isik=True)
def ayakli_lamba(m):
    """Çan çiçeği abajurlu ayaklı lamba; direğinde fiyonk, açma ipinin ucunda kalp."""
    dalga(m, [(0, 0.0030), (0.1400, 0.0030, 0.0060), (0.1460, 0.0, 0.0110), (0.1590, 0.0060, 0.0150), (0.1620, 0.0140, 0.0150), (0.1540, 0.0220, 0.0120), (0.1100, 0.0280, 0.0030), (0.0560, 0.0340), (0.0240, 0.0480), (0.0150, 0.0700), (0, 0.0720)], "sut", lob=8, kat=6, keskin=0.75)
    m.tube([(0, 0, 0.040), (0, 0, 0.700), (0, 0, 1.330)], 0.0130, "pirinc", sides=14)
    for back in (0, 180):
        kabart(m, kalp_cizgisi(0.0780, 40), 0.0240, "renkli_mat", move(0, 0, 0.7000) @ turn("Z", back), kat=4, daralma=0.6, gom=0.0)
    bell = curve([(0.2040, 1.1980), (0.1880, 1.2700), (0.1600, 1.3500), (0.1260, 1.4100), (0.1180, 1.4320)], 3)
    outer = [(0.1960, 1.1900, 0.0060), (0.2160, 1.1640, 0.0180, -0.0200), (0.2200, 1.1660, 0.0180, -0.0200)] + [(x, z, 0.0045) for x, z in bell] + [(0.1260, 1.4420, 0.0060), (0.1220, 1.4440, 0.0060)]
    inner = [(x - 0.0060, z, 0.0045) for x, z in bell[::-2]] + [(0.1960, 1.1900, 0.0060)]
    dalga(m, outer + inner, ["abajur"] * len(outer) + ["isik"] * (len(inner) - 1), lob=12, kat=6, keskin=0.75)
    m.tube(ring(0.2050, 1.1950, 48), 0.0056, "renkli_mat", sides=8, closed=True)
    m.tube(ring(0.1200, 1.4300, 36), 0.0050, "renkli_mat", sides=8, closed=True)
    for k in range(12):
        a = math.radians(-90 + 30 * k)
        m.ball(0.0110, (0.2170 * math.cos(a), 0.2170 * math.sin(a), 1.1580), "renkli_mat", segments=10)
    m.ball(0.036, (0, 0, 1.330), "isik", segments=18)
    for k in range(3):
        a = 2 * math.pi * k / 3
        m.tube([(0, 0, 1.400), (0.115 * math.cos(a), 0.115 * math.sin(a), 1.4280)], 0.0028, "pirinc", sides=6)
    m.tube([(0, 0, 1.360), (0, 0, 1.405)], 0.0042, "pirinc", sides=8)
    m.tube([(0.1150, -0.0300, 1.3200), (0.1150, -0.0300, 1.0700)], 0.0018, "pirinc", sides=8)
    m.tube([(0, 0, 1.3200), (0.1150, -0.0300, 1.3200)], 0.0024, "pirinc", sides=8)
    for back in (0, 180):
        kabart(m, kalp_cizgisi(0.0400, 32), 0.0120, "renkli_mat", move(0.1150, -0.0300, 1.0560) @ turn("Z", back), kat=3, daralma=0.6, gom=0.0)
    kurdele(m, 0.1300, "renkli_mat", move(0, -0.0170, 1.1000))
    m.hull_rings([(0.156, 0), (0.158, 0.012), (0.016, 0.050)])
    m.hull_rings([(0.016, 0.030), (0.016, 1.200)], sides=8)
    m.hull_rings([(0.210, 1.170), (0.118, 1.440)])


@item(malzeme="ahsap", katman="sabit")
def alcak_dolap(m):
    """Gökyüzü dolabı: kapaklarında bulutlar, yıldız kulplar, altında dört pati."""
    w, d, h = 1.10, 0.40, 0.46
    sisman(m, (w, d, 0.3440), (0, 0, 0.2660), "bebek_mavi", 0.0400, (0.004, 0, 0), ara=2, yay=4)
    top = tepsi(m, w + 0.030, d + 0.020, h - 0.0320, h, "ahsap_acik", kose_r=0.060, yuvarlak=0.0155)
    front = -d / 2
    for i in range(3):
        x = (i - 1) * 0.3560
        sisman(m, (0.3380, 0.0300, 0.2840), (x, front - 0.0010, 0.2660), "sut", 0.0140, (0, 0.009, 0), ara=4, yay=3)
        door = move(x, front - 0.0160, 0.2660)
        ground = yokla(m, door, 0.10)
        for dx, dz, size in ((-0.0120 if i != 1 else 0.0200, 0.0480, 0.170), (0.0560 if i != 1 else -0.0560, -0.0620, 0.110)):
            kabart(m, [(u + dx, v + dz) for u, v in bulut_cizgisi(size, size * 0.56, 56)], 0.0075, "bebek_mavi", door, ground, kat=3, daralma=0.22, orta=(dx, dz - 0.008))
        knob = move(x + (0.1330 if i == 0 else -0.1330), front - 0.0190, 0.2660)
        kabart(m, yildiz_cizgisi(0.0460, adim=3), 0.0200, "limonata", knob, daralma=0.5, gom=0.004)
    for x in (-1, 1):
        for y in (-1, 1):
            at = move(x * (w / 2 - 0.075), y * (d / 2 - 0.070))
            pati_ayak(m, 0.1060, 0.0560, "sut", at, tirnak="seker", segments=16)
            m.lathe([(0, 0.0380), (0.0340, 0.0380), (0.0400, 0.1080), (0, 0.1120)], "sut", segments=16, matrix=at)
            m.hull_box((0.040, 0.040, 0.110), (x * (w / 2 - 0.065), y * (d / 2 - 0.055), 0.055))
    m.hull_box((w + 0.030, d + 0.020, 0.360), (0, 0, h - 0.180))

# --- Yeni büyükler ---------------------------------------------------------------------------

def yumurta_kabugu(m, center, size):
    """Oval gövdenin çarpışma biçimi; tepesi görünen tepeye denk gelir."""
    rows = [(math.cos(math.radians(a)), math.sin(math.radians(a))) for a in (-78, -48, -16, 16, 44, 66, 82)]
    m.hull_rings(rows, sides=14, matrix=move(*center) @ Matrix.Diagonal((*size, 1.0)))


@item(malzeme="yumusak", katman="sabit")
def pelus_dev(m):
    """Duvara yaslanıp oturan dev peluş ayı. Kucağındaki minder düzdür: kedi hem kucağına hem başına çıkar."""
    m.ball(1.0, (0, 0.1650, 0.3200), "ayi", scale=(0.3150, 0.2500, 0.3180), segments=34)
    belly = move(0, 0, 0.3900)
    kabart(m, oval(0.2050, 0.1700, 34), 0.0260, "pelus_beyaz", belly, yokla(m, belly, 0.8), kat=3, daralma=0.55, gom=0.006)
    head = (0, 0.1050, 0.7150)
    m.ball(1.0, head, "ayi", scale=(0.2900, 0.2500, 0.2200), segments=36)
    for s in (-1, 1):
        kulakcik(m, 0.1700, 0.1650, "ayi", "pelus_pembe", move(s * 0.2050, 0.0850, 0.7980) @ turn("Z", s * 8) @ turn("Y", s * 24), "ayi")
        leg = [(s * 0.1500, 0.0600, 0.1400), (s * 0.2350, -0.1200, 0.1400), (s * 0.2920, -0.2700, 0.1400)]
        uzuv(m, leg, [0.1330, 0.1380, 0.1320], "ayi", sides=20)
        foot = (s * 0.3000, -0.3300, 0.1500)
        m.ball(1.0, foot, "ayi", scale=(0.1300, 0.0660, 0.1480), segments=24)
        sole = move(s * 0.3000, 0, 0.1480)
        patik(m, 0.1750, 0.0120, "pelus_pembe", sole, yokla(m, sole, 0.8))
        uzuv(m, curve([(s * 0.2600, 0.0900, 0.5300), (s * 0.3560, 0.0000, 0.4400), (s * 0.3520, -0.1450, 0.3700), (s * 0.2980, -0.2300, 0.3500)], 3), [0.0860, 0.0880, 0.0900, 0.0910, 0.0920, 0.0930, 0.0940, 0.0940, 0.0930, 0.0920], "ayi", sides=18)
    face = move(0, 0, 0.7280)
    yuzcuk(m, 0.4100, face, "agizsiz", yokla(m, face, 0.6), parlak="pelus_beyaz", yanak="pelus_pembe", kabarik=0.8)
    m.ball(1.0, (0, -0.1300, 0.6640), "pelus_beyaz", scale=(0.1120, 0.0760, 0.0820), segments=24)
    nose = move(0, 0, 0.6800)
    burunluk(m, 0.0800, nose, yokla(m, nose, 0.6))
    kurdele(m, 0.3000, "seker", move(0, -0.1060, 0.5080) @ turn("X", -14))
    lap = (0, -0.2050, 0.2810)
    sisman(m, (0.4360, 0.3300, 0.0780), lap, "pelus_pembe", 0.0380, 0.0, ara=2, yay=4)
    m.tube([(x, y - 0.2050, 0.2810) for x, y in yumusat(yuvar(0.4400, 0.3340, 0.0420, 6), 64, 0.004)], 0.0072, "pelus_beyaz", sides=8, closed=True)
    kabart(m, kalp_cizgisi(0.1900, 44), 0.0030, "pelus_beyaz", move(0, -0.2050, 0.3200) @ YUKARI, kat=2, daralma=0.06)
    yumurta_kabugu(m, (0, 0.1650, 0.3200), (0.3150, 0.2500, 0.3180))
    yumurta_kabugu(m, head, (0.2900, 0.2500, 0.2200))
    m.hull_box((0.4200, 0.3200, 0.0760), (0, -0.2050, 0.2820))
    for s in (-1, 1):
        m.hull([(s * x + a * 0.1050, y, z) for x, y in ((0.1700, 0.0400), (0.2960, -0.3700)) for a in (-1, 1) for z in (0.0100, 0.2500)] + [(s * x, y, z) for x, y in ((0.1700, 0.0400), (0.2960, -0.3600)) for z in (0.0, 0.2820)])
        m.hull([(s * x + a * 0.0800, y, z + b * 0.0800) for x, y, z in ((0.2600, 0.0900, 0.5300), (0.3600, -0.0200, 0.4200)) for a in (-1, 1) for b in (-1, 1)])
        m.hull([(s * x + a * 0.0800, y, z + b * 0.0820) for x, y, z in ((0.3600, -0.0200, 0.4200), (0.3000, -0.3000, 0.3500)) for a in (-1, 1) for b in (-1, 1)])


@item(malzeme="ahsap", katman="sabit")
def kitaplik_ev(m):
    """Ev biçiminde alçak kitaplık: çatısı kiremitli, alnında kalp pencere, bacasında duman, temelinde papatyalar var."""
    w, d = 0.95, 0.34
    for x in (-1, 1):
        m.box((0.024, 0.326, 0.9300), (x * 0.4630, 0.0060, 0.4750), "boya_beyaz", radius=0.004, steps=2)
        m.hull_box((0.024, 0.330, 0.9300), (x * 0.4630, 0.0040, 0.4650))
        sisman(m, (0.0520, 0.0420, 0.9200), (x * 0.4490, -0.1490, 0.4720), "boya_beyaz", 0.0190, 0.0, ara=1, yay=3)
        m.hull_box((0.0500, 0.0400, 0.9200), (x * 0.4490, -0.1490, 0.4600))
    gable = [(-0.4600, 0.0100), (0.4600, 0.0100), (0.4600, 0.9200), (0.0, 1.1100), (-0.4600, 0.9200)]
    m.prism(gable, -0.1700, -0.1580, "bebek_mavi", radius=0, matrix=ON)
    m.hull([(x, y, z) for x, z in gable for y in (0.1560, 0.1690)])
    for x, z, size in ((-0.1600, 0.8600, 0.150), (0.1500, 0.8850, 0.120), (0.2600, 0.6300, 0.150), (-0.0200, 0.2900, 0.130)):
        kabart(m, bulut_cizgisi(size, size * 0.56, 44), 0.0050, "boya_beyaz", move(x, 0.1580, z), kat=2, daralma=0.15, sirt=False)
    for k, top in enumerate((0.060, 0.400, 0.740)):
        sisman(m, (0.9080, 0.3080, 0.0280), (0, 0.0030, top - 0.0140), "ahsap_acik", 0.0120, 0.0, ara=1, yay=2)
        m.hull_box((0.9060, 0.3080, 0.0280), (0, 0.0030, top - 0.0140))
        if k:
            tarak(m, 0.8500, 0.0260, 13, 0.0080, "pudra", move(0, -0.1420, top - 0.0230), kenar=0.0020, nokta=4, girinti=0.0180)
    sisman(m, (0.8560, 0.0320, 0.0400), (0, -0.1440, 0.0200), "boya_yesil", 0.0120, 0.0, ara=1, yay=2)
    m.hull_box((0.8560, 0.0320, 0.0400), (0, -0.1440, 0.0200))
    for x, size in ((-0.3300, 0.0420), (-0.2650, 0.0320), (0.0300, 0.0380), (0.2900, 0.0320), (0.3500, 0.0430)):
        flower = move(x, -0.1595, 0.0240)
        kabart(m, cicek_cizgisi(size, 5, 30), 0.0050, "boya_beyaz", flower, kat=2, daralma=0.35, sirt=False)
        kabart(m, oval(size * 0.18, size * 0.18, 12), 0.0075, "limonata", flower, kat=2, daralma=0.7, sirt=False)
    front = move(0, -0.1430, 0)
    board, lobes = [(-0.3850, 0.9580), (0.0, 1.1160), (0.3850, 0.9580)][::-1], 9
    for i in range(lobes):
        middle, half = -0.3850 + 0.7700 * (i + 0.5) / lobes, 0.3850 / lobes
        board += [(middle - half * math.cos(a), 0.9580 - 0.0260 * math.sin(a)) for a in (math.pi * k / 6 for k in range(1, 7))][:None if i < lobes - 1 else -1]
    m.prism(board, 0.0, 0.0140, "boya_beyaz", radius=0.0030, steps=1, matrix=front @ ON)
    window = front @ move(0, -0.0130, 1.0260)
    kabart(m, kalp_cizgisi(0.1240, 44), 0.0100, "seker", window, kat=3, daralma=0.12)
    kabart(m, kalp_cizgisi(0.0920, 40), 0.0125, "limonata", window, kat=2, daralma=0.08)
    m.tube([(0, -0.0125, 0.0300), (0, -0.0125, -0.0420)], 0.0030, "seker", sides=8, matrix=window)
    m.tube([(-0.0420, -0.0125, 0.0040), (0.0420, -0.0125, 0.0040)], 0.0030, "seker", sides=8, matrix=window)
    slope = math.degrees(math.atan2(0.2150, 0.4750))
    for s in (-1, 1):
        slab = move(0, -0.0060, 1.1400) @ turn("Y", s * slope) @ Matrix.Diagonal((s, 1.0, 1.0, 1.0))
        sisman(m, (0.5460, 0.3560, 0.0420), (0.2560, 0, -0.0230), "seker", 0.0190, 0.0, ara=1, yay=3, matrix=slab)
        for k in range(4)[::-1]:
            strip = slab @ move(0.0200 + 0.1220 * k, 0, 0.0002) @ turn("Y", -3.0) @ Matrix(((0, 0, -1, 0), (1, 0, 0, 0), (0, -1, 0, 0), (0, 0, 0, 1)))
            tarak(m, 0.3440, 0.1560 if k < 3 else 0.1480, 5, 0.0050, "pudra" if k % 2 else "seker", strip, kenar=0.0016, nokta=5, girinti=0.0340)
        m.hull([slab @ Vector((x, y, z)) for x in (0.0, 0.5260) for y in (-0.1740, 0.1740) for z in (-0.0420, 0.0060)])
        wall = turn("Z", s * 90) @ move(0, -0.4750, 0)
        vine = curve([(-0.0700, 0.0100), (-0.0350, 0.1400), (-0.0850, 0.2700), (-0.0300, 0.4100), (-0.0800, 0.5500), (-0.0450, 0.6600)], 4)
        m.tube([(x, -0.0010, z) for x, z in vine], [0.0046 - 0.0001 * k for k in range(21)], "yaprak_acik", sides=6, matrix=wall)
        for k, (i, side) in enumerate(((2, 1), (4, -1), (6, 1), (8, -1), (10, 1), (12, -1), (14, 1), (16, -1), (18, 1), (20, 0))):
            x, z = vine[i]
            if k in (3, 6, 9):
                spot = wall @ move(x, 0, z)
                kabart(m, cicek_cizgisi(0.0560, 5, 30), 0.0070, "seker", spot, kat=2, daralma=0.35, sirt=False)
                kabart(m, oval(0.0100, 0.0100, 12), 0.0095, "limonata", spot, kat=2, daralma=0.7, sirt=False)
            else:
                leaf = [(u, v - 0.0170) for u, v in kalp_cizgisi(0.0420, 18)]
                kabart(m, leaf, 0.0050, "yaprak_acik", wall @ move(x + side * 0.0040, 0, z) @ turn("Y", side * -72), kat=2, daralma=0.35, sirt=False)
    uzuv(m, [(0, -0.1620, 1.1330), (0, 0.1500, 1.1330)], 0.0200, "boya_beyaz", sides=14)
    sisman(m, (0.0760, 0.0860, 0.1300), (0.2550, 0.0500, 1.0560), "boya_beyaz", 0.0140, 0.0, ara=1, yay=3)
    sisman(m, (0.0960, 0.1060, 0.0260), (0.2550, 0.0500, 1.1160), "seker", 0.0120, 0.0, ara=1, yay=3)
    for x, y, z, r in ((0.2420, 0.0420, 1.1340, 0.0200), (0.2690, 0.0560, 1.1360, 0.0170), (0.2540, 0.0560, 1.1480, 0.0180)):
        m.ball(r, (x, y, z), "boya_beyaz", segments=14)


@item(malzeme="ahsap", katman="sabit")
def raf_bulut(m):
    """Uyuklayan bulut rafı: üstü dümdüz, altı kabarık puflar. Başlangıç noktası üst yüzeyin ortası; duvar +Y yönünde."""
    puffs = ((-0.2560, 0.0920, 0.0940, 0.1120), (-0.1360, 0.0960, 0.1040, 0.1360), (0.0, 0.1080, 0.1090, 0.1560), (0.1360, 0.0960, 0.1040, 0.1400), (0.2560, 0.0920, 0.0940, 0.1080))
    plan = [[(x + wide * 0.93 * math.cos(a), 0.1090 - deep + deep * 0.93 * math.sin(a)) for a in (2 * math.pi * k / 40 for k in range(40))] for x, wide, deep, _ in puffs] + [[(-0.2560, 0.0), (0.2560, 0.0), (0.2560, 0.1090), (-0.2560, 0.1090)]]
    line = yumusat(birlesik_cizgi(plan, 900, (0.0, 0.0200)), 116, 0.004)
    yigin(m, [(iceri(line, 0.0110), -0.0330), (iceri(line, 0.0030), -0.0290), (line, -0.0190), (iceri(line, 0.0010), -0.0090), (iceri(line, 0.0050), -0.0024), (iceri(line, 0.0120), 0.0)], "boya_beyaz")
    for x, wide, deep, tall in puffs:
        m.puff((wide * 2, deep * 2, tall), (x, 0.1090 - deep, -0.0040 - tall / 2), "boya_beyaz", square=(0.84, 1.0), segments=26)
    for x, y, r, tall in ((-0.2000, 0.0420, 0.0640, 0.0980), (-0.0700, 0.0400, 0.0680, 0.1200), (0.0700, 0.0400, 0.0680, 0.1220), (0.2000, 0.0420, 0.0640, 0.0960)):
        m.puff((r * 2, r * 2, tall), (x, y, -0.0040 - tall / 2), "boya_beyaz", square=(0.84, 1.0), segments=18)
    face = move(0, 0, -0.0860)
    yuzcuk(m, 0.1500, face, "uykulu", yokla(m, face, 0.3))
    for x, z, shape, paint in ((-0.1480, -0.0820, yildiz_cizgisi(0.0560, adim=3), "limonata"), (0.1480, -0.0840, yildiz_cizgisi(0.0560, adim=3), "limonata"), (-0.2660, -0.0660, kalp_cizgisi(0.0440, 32), "seker"), (0.2660, -0.0640, kalp_cizgisi(0.0440, 32), "seker")):
        spot = move(x, 0, z)
        kabart(m, shape, 0.0075, paint, spot, yokla(m, spot, 0.3), kat=3, daralma=0.45)
    m.hull([(x, y, z) for x, y in line[::4] for z in (-0.0330, 0.0)])
    m.hull([(x, y, z) for x, y, z in ((s * a, b, c) for s in (-1, 1) for a, b, c in ((0.3200, -0.0500, -0.0330), (0.3200, 0.0900, -0.0330), (0.2700, -0.0500, -0.1050), (0.2700, 0.0900, -0.1050), (0.0400, -0.0600, -0.1560), (0.0400, 0.0800, -0.1560)))])


@item(malzeme="yumusak", katman="sabit", tirmala=True)
def ayi_puf(m):
    """Ayı başlı yuvarlak puf: önünde yüzü, altında iki patisi, arkasında ponpon kuyruğu var."""
    side = curve([(0.1980, 0.0080), (0.2280, 0.0500), (0.2370, 0.1300), (0.2360, 0.2150), (0.2230, 0.2820), (0.1950, 0.3200), (0.1500, 0.3350)], 3)
    m.lathe([(0, 0.0), (0.1700, 0.0)] + side + [(0.0800, 0.3395), (0, 0.3405)], "renkli_mat", segments=44)
    m.tube([(0.2085 * math.cos(a), 0.2085 * math.sin(a), 0.3070) for a in (2 * math.pi * k / 48 for k in range(48))], 0.0065, "pelus_beyaz", sides=8, closed=True)
    face = move(0, 0, 0.1900)
    yuzcuk(m, 0.3200, face, "agizsiz", yokla(m, face, 0.5), yanak="pelus_pembe", parlak="pelus_beyaz")
    muzzle = move(0, 0, 0.1480)
    kabart(m, oval(0.0680, 0.0500, 34), 0.0300, "pelus_beyaz", muzzle, yokla(m, muzzle, 0.5), kat=4, daralma=0.75, gom=0.003)
    nose = move(0, 0, 0.1580)
    burunluk(m, 0.0460, nose, yokla(m, nose, 0.5), burun="goz_siyah")
    for s in (-1, 1):
        kulakcik(m, 0.1160, 0.1080, "renkli_mat", "pelus_pembe", move(s * 0.1480, 0.0300, 0.2860) @ turn("Z", s * 10) @ turn("Y", s * 26), "ayi")
        foot = move(s * 0.1020, -0.1880, 0) @ turn("Z", s * 14)
        m.ball(1.0, (0, 0, 0.0340), "pelus_beyaz", scale=(0.0480, 0.0560, 0.0340), segments=18, matrix=foot)
        for k in (-1, 0, 1):
            m.ball(1.0, (0.0250 * k, -0.0470 + 0.0060 * abs(k), 0.0300), "pelus_pembe", scale=(0.0105, 0.0100, 0.0125), segments=12, matrix=foot)
    m.ball(0.0320, (0, 0.2200, 0.1100), "pelus_beyaz", segments=18)
    m.hull_rings([(0.1950, 0.0), (0.2350, 0.0800), (0.2350, 0.2200), (0.2080, 0.3120), (0.1500, 0.3350), (0.0600, 0.3405)], sides=20)


@item(malzeme="seramik", katman="sabit")
def bitki_buyuk(m):
    """Kabuğunda kalp yapraklı bir bitki büyüten kaplumbağa: kabuğu saksı, başında minik bir filiz."""
    shell = curve([(0.1760, 0.0820), (0.1880, 0.1240), (0.1820, 0.1900), (0.1620, 0.2480), (0.1540, 0.2700)], 3)
    edge = [(0, 0.0260), (0.1500, 0.0260), (0.1760, 0.0300), (0.1900, 0.0390), (0.1965, 0.0520), (0.1930, 0.0650), (0.1850, 0.0745), (0.1770, 0.0800)]
    lip = [(0.1590, 0.2750), (0.1625, 0.2835), (0.1600, 0.2925), (0.1535, 0.2975), (0.1465, 0.2975), (0.1410, 0.2920), (0.1385, 0.2830), (0.1380, 0.2640), (0, 0.2640)]
    m.lathe(edge + shell + lip,
            lambda c, n: "toprak" if c.z > 0.2600 and math.hypot(c.x, c.y) < 0.1390 and n.z > 0.8 else "pudra" if c.z < 0.0800 or c.z > 0.2700 else "seker", segments=44)
    for k in range(7):
        plate = turn("Z", 51.43 * k + 25.7) @ move(0, 0, 0.1720)
        kabart(m, kalp_cizgisi(0.1240, 36), 0.0070, "pudra", plate, yokla(m, plate, 0.5), daralma=0.28)
    for angle in (-34, 34, -140, 140):
        leg = turn("Z", angle) @ move(0, -0.1560, 0.0370)
        m.ball(1.0, (0, 0, 0), "nane", scale=(0.0480, 0.0620, 0.0370), segments=18, matrix=leg)
        for x, y in ((-0.0220, -0.0480), (0.0, -0.0570), (0.0220, -0.0480)):
            m.ball(1.0, (x, y, -0.0190), "sut", scale=(0.0088, 0.0088, 0.0100), segments=8, matrix=leg)
    uzuv(m, [(0, 0.1600, 0.0440), (0, 0.2050, 0.0420), (0, 0.2300, 0.0360)], [0.0240, 0.0170, 0.0100], "nane", sides=12)
    head = move(0.0100, -0.2220, 0.1120) @ turn("Z", 8) @ turn("Y", 7)
    m.ball(1.0, (0, 0, 0), "nane", scale=(0.0780, 0.0660, 0.0690), segments=32, matrix=head)
    face = head @ move(0, 0, -0.0060)
    yuzcuk(m, 0.1360, face, "gulen", yokla(m, face, 0.3), yanak="seker", parlak="sut")
    m.tube([(0, 0, 0.0640), (0.0010, 0, 0.0790), (0.0030, 0, 0.0890)], [0.0034, 0.0030, 0.0028], "yaprak_acik", sides=8, matrix=head)
    for s in (-1, 1):
        yaprakcik(m, [(x, z + 0.0190) for x, z in kalp_cizgisi(0.0360, 20)], 0.0050, "yaprak_acik", head @ move(0.0030, 0, 0.0880) @ turn("Y", s * 62), lambda x, z: 5.0 * x * x, ince=True)
    trunk = curve([(0, 0, 0.2500), (0.0100, 0.0040, 0.5000), (-0.0080, 0.0, 0.7600), (0.0, 0.0060, 0.9900)], 4)
    m.tube(trunk, [0.0150 - 0.0006 * k for k in range(13)], "yaprak", sides=12)
    shape = kalp_cizgisi(1.0, 36)
    notch = max(z for x, z in shape if abs(x) < 0.02)
    heart = [(x, z - notch + 0.02) for x, z in shape]
    for k in range(12):
        a, height, size = math.radians(-20 + 137.5 * k), 0.4100 + 0.0520 * k, 0.3000 - 0.0110 * k
        out = Vector((math.cos(a), math.sin(a), 0))
        reach = 0.1420 - 0.0086 * k
        root = Vector(trunk[min(12, round((height - 0.2500) / 0.7400 * 12))])
        tip = out * reach + Vector((root.x, root.y, height + 0.1000))
        m.tube(curve([root, root.lerp(tip, 0.5) + Vector((0, 0, 0.0260)), tip], 3), [0.0062, 0.0060, 0.0056, 0.0052, 0.0048, 0.0044, 0.0040], "yaprak", sides=8)
        lift = 0.42 + 0.030 * k
        normal = out * lift + Vector((0, 0, 1.0 - lift * 0.35))
        place = yapis(tip, normal, -out + Vector((0, 0, lift)))
        leaf = [(x * size, z * size) for x, z in heart]
        curl = lambda x, z, size=size: 0.75 * z * z / size - 0.55 * abs(x) * (1 - abs(x) / size) + 0.0012 * math.sin(k)
        yaprakcik(m, leaf, 0.0060, "yaprak_acik" if k % 3 == 1 else "yaprak", place, curl, orta=(0.0, -0.40 * size))
        m.tube([(0, curl(0, z) - 0.0034, z) for z in (-0.0050, -0.22 * size, -0.44 * size, -0.66 * size)], [0.0036, 0.0032, 0.0024, 0.0008], "yaprak" if k % 3 == 1 else "yaprak_acik", sides=6, matrix=place)
    m.hull_rings([(0.1600, 0.0), (0.1950, 0.0450), (0.1950, 0.0700), (0.1880, 0.1300), (0.1600, 0.2850), (0.1480, 0.2970)], sides=18)
    m.hull_rings([(0.0320, 0.0480), (0.0670, 0.0880), (0.0670, 0.1360), (0.0320, 0.1780)], sides=10, center=(0.0100, -0.2220))
    m.hull_rings([(0.0160, 0.2700), (0.0120, 0.8800)], sides=6)

# --- Yeni küçükler ---------------------------------------------------------------------------

def sigdir(cizgi, en, boy):
    """Bir dış hattı tam en x boy ölçüsüne getirip ortalar."""
    (x0, x1), (y0, y1) = [(min(p[i] for p in cizgi), max(p[i] for p in cizgi)) for i in (0, 1)]
    return [((x - (x0 + x1) / 2) * en / (x1 - x0), (y - (y0 + y1) / 2) * boy / (y1 - y0)) for x, y in cizgi]


def firfir(m, cizgi, disari, dalga_boyu, kalin, paint, matrix=None):
    """Dış hattın çevresine dikilmiş büzgülü kumaş kenar: altı noktada bir iner çıkar. Çizgi xy düzlemindedir."""
    waves = [math.cos(math.pi * k / 3) for k in range(len(cizgi))]
    ahead = [Vector(cizgi[(k + 1) % len(cizgi)]) - Vector(cizgi[k - 1]) for k in range(len(cizgi))]
    outer = [Vector(p) + Vector((a.y, -a.x)).normalized() * disari * (0.94 + 0.06 * w) for p, a, w in zip(cizgi, ahead, waves)]
    rings = [[m.bm.verts.new((x, y, kalin / 2)) for x, y in cizgi], [m.bm.verts.new((x, y, w * dalga_boyu + kalin / 3)) for (x, y), w in zip(outer, waves)],
             [m.bm.verts.new((x, y, w * dalga_boyu - kalin / 3)) for (x, y), w in zip(outer, waves)], [m.bm.verts.new((x, y, -kalin / 2)) for x, y in cizgi]]
    m._finish(m._stitch(rings, len(cizgi)), paint, matrix)


def minder_kabugu(m, cizgi, orta, ust, pay=0.60):
    """Yatan minderin çarpışma biçimi: altı ve üstü düz, dikiş yeri dolgun."""
    m.hull([(x * share, y * share, z) for x, y in cizgi for share, z in ((pay, 0.0), (0.96, orta * 0.55), (1.0, orta), (0.93, orta + (ust - orta) * 0.42), (pay, ust))])


@item(malzeme="plastik", katman="sabit", isik=True)
def bulut_lamba(m):
    """Gülümseyen ışıklı bulut: beyaz yastık çerçevenin içinde parlar, altından iplerle yıldızlar ve kalpler sarkar. Duvar +Y yönünde."""
    line = yumusat(bulut_cizgisi(0.6200, 0.3600, 480), 96, 0.006)
    kabart(m, line, 0.0780, "boya_beyaz", kat=5, daralma=0.22, gom=0.0)
    glow = move(0, -0.0300, -0.0020)
    kabart(m, iceri(line, 0.0300), 0.1180, "isik", glow, kat=8, daralma=0.62)
    face = glow @ move(0, 0, -0.0150)
    yuzcuk(m, 0.2500, face, "mutlu", yokla(m, face, 0.3), yanak="seker", parlak="boya_beyaz")
    for x, z, kind in ((-0.2200, -0.2620, 0), (-0.1120, -0.3280, 1), (0.0, -0.2820, 0), (0.1120, -0.3640, 1), (0.2200, -0.2720, 0)):
        spot = move(x, -0.0420, z)
        m.tube([(0, 0, 0.0200), (0, 0, -0.1700 - z)], 0.0015, "boya_beyaz", sides=6, matrix=spot)
        m.ball(0.0055, (0, 0, 0.0420), "seker" if kind == 0 else "limonata", segments=10, matrix=spot)
        if kind:
            yastik(m, kalp_cizgisi(0.0680, 30), 0.0130, "seker", spot, kat=3, taban=1.0)
        else:
            yastik(m, yildiz_cizgisi(0.0800, adim=3), 0.0130, "limonata", spot, kat=3, dolgun=0.75, orta=(0, 0), taban=1.0)
    m.hull([(x * share, y, z * share) for x, z in line[::4] for share, y in ((1.0, 0.0), (0.97, -0.0500), (0.80, -0.1000), (0.52, -0.1460))])


def mantar_sapkasi(m):
    """Mantarın şapkası: benekleri ve solungaçları ışıklı."""
    dome = curve([(0.1150, 0.1690), (0.1200, 0.1820), (0.1140, 0.2180), (0.0900, 0.2620), (0.0500, 0.2910), (0.0, 0.3000)], 2)
    m.lathe([(0.0900, 0.1660), (0.1060, 0.1640)] + dome, "cilek", segments=34)
    m.lathe([(0.0300, 0.1880), (0.0940, 0.1690), (0.1060, 0.1630), (0.0960, 0.1645), (0.0300, 0.1800)], "isik", segments=26)
    for angle, high, size in ((-90, 0.2300, 0.0210), (-40, 0.2080, 0.0150), (-8, 0.2420, 0.0190), (38, 0.2100, 0.0170), (80, 0.2380, 0.0200), (128, 0.2060, 0.0150), (165, 0.2380, 0.0190), (212, 0.2080, 0.0165), (-62, 0.2720, 0.0130), (52, 0.2740, 0.0150), (178, 0.2760, 0.0130)):
        i = min(range(1, len(dome) - 1), key=lambda k: abs(dome[k][1] - high))
        (r0, z0), (r1, z1) = dome[i - 1], dome[i + 1]
        way = Vector((math.cos(math.radians(angle)), math.sin(math.radians(angle)), 0))
        place = yapis(way * dome[i][0] + Vector((0, 0, dome[i][1])), way * (z1 - z0) + Vector((0, 0, r0 - r1)))
        kabart(m, oval(size, size * 0.94, 16), 0.0036, "isik", place, yokla(m, place, 0.05), kat=2, daralma=0.45, sirt=False)


@item(pieces=10, seed=47, kutle=0.7, malzeme="seramik", kirilma=2.4, whole=(mantar_sapkasi,), isik=True)
def mantar_lamba(m):
    """Mantar masa lambası: yanaklı tombul sapı, çimenli tabanı, dibinde yavru mantarı ve papatyası var."""
    dalga(m, [(0.0, 0.0), (0.0740, 0.0, 0.0060), (0.0790, 0.0050, 0.0070), (0.0780, 0.0110, 0.0070), (0.0680, 0.0160, 0.0050), (0.0, 0.0180)], "fistik", lob=12, kat=4)
    side = curve([(0.0470, 0.0100), (0.0580, 0.0260), (0.0600, 0.0520), (0.0520, 0.0840), (0.0410, 0.1120), (0.0350, 0.1420), (0.0340, 0.1840)], 2)
    m.lathe([(0, 0.0100)] + side + [(0, 0.1850)], "sut", segments=26)
    dalga(m, [(0.0330, 0.1610), (0.0380, 0.1610), (0.0480, 0.1520, 0.0010), (0.0600, 0.1360, 0.0050), (0.0605, 0.1325, 0.0050), (0.0570, 0.1325, 0.0050), (0.0440, 0.1470, 0.0010), (0.0330, 0.1500)], "sut", lob=10, kat=4)
    face = move(0, 0, 0.0640)
    yuzcuk(m, 0.0960, face, "mutlu", yokla(m, face, 0.2), yanak="cilek", parlak="sut")
    baby = move(0.0620, -0.0260, 0.0120)
    m.lathe([(0, 0.0), (0.0100, 0.0), (0.0110, 0.0060), (0.0085, 0.0200), (0.0, 0.0200)], "sut", segments=16, matrix=baby)
    m.lathe([(0, 0.0170), (0.0170, 0.0165), (0.0190, 0.0200), (0.0165, 0.0280), (0.0090, 0.0345), (0.0, 0.0360)], "cilek", segments=20, matrix=baby)
    for angle, r in ((-90, 0.0046), (-20, 0.0040), (-160, 0.0040)):
        place = baby @ yapis((0.0165 * math.cos(math.radians(angle)), 0.0165 * math.sin(math.radians(angle)), 0.0265), (math.cos(math.radians(angle)), math.sin(math.radians(angle)), 0.75))
        kabart(m, oval(r, r, 10), 0.0012, "sut", place, yokla(m, place, 0.02), kat=2, daralma=0.6)
    flower = yapis((-0.0600, -0.0350, 0.0170), (-0.25, -0.45, 1.0), (0, 1, 0))
    kabart(m, cicek_cizgisi(0.0300, 5, 30), 0.0040, "sut", flower, kat=2, daralma=0.35)
    kabart(m, oval(0.0055, 0.0055, 12), 0.0062, "isik", flower, kat=2, daralma=0.7)
    m.hull_rings([(0.0740, 0.0), (0.0760, 0.0100), (0.0560, 0.0400), (0.0400, 0.1700)])
    m.hull_rings([(0.1060, 0.1640), (0.1200, 0.1830), (0.1000, 0.2460), (0.0520, 0.2890), (0.0150, 0.2990)])


@item(kutle=0.25, malzeme="yumusak", tasinir=True)
def kalp_minder(m):
    """Yatık duran tombul kalp yastık: çevresi fırfırlı, içi kalp dikişli, omuzlarının arasında fiyonk."""
    line = yumusat(sigdir(kalp_cizgisi(1.0, 240), 0.3000, 0.2640), 168, 0.008)
    lay = move(0, 0, 0.0480) @ YUKARI
    yastik(m, line[::2], 0.0820, "renkli_mat", lay, kat=5, dolgun=0.66, taban=0.585)
    firfir(m, iceri(line, 0.0060), 0.0270, 0.0062, 0.0040, "pelus_beyaz", move(0, 0, 0.0480))
    top = yokla(m, lay, 0.3)
    small = yumusat([(x * 0.60, z * 0.60 - 0.0060) for x, z in line], 60, 0.004)
    m.tube([(x, top(x, z) - 0.0004, z) for x, z in small], 0.0022, "pelus_beyaz", sides=6, closed=True, matrix=lay)
    slope = (top(0.0380, 0.0980) - top(0.0380, 0.0700)) / 0.0280
    kurdele(m, 0.1080, "pelus_beyaz", lay @ move(0, top(0.0380, 0.0840) - 0.0010, 0.0840) @ turn("X", -math.degrees(math.atan(slope))), kuyruk=True)
    minder_kabugu(m, line[::7], 0.0480, 0.1290, 0.50)


@item(kutle=0.25, malzeme="yumusak", tasinir=True)
def yildiz_minder(m):
    """Uyuyan yıldız yastık: tepesine ponponlu gece takkesi geçirmiş."""
    line = sigdir(yumusat(yildiz_cizgisi(1.0, ic=0.64, pay=0.46, adim=8), 90, 0.012), 0.3560, 0.3400)
    lay = move(0, -0.0110, 0.0450) @ YUKARI
    yastik(m, line, 0.0740, "renkli_mat", lay, kat=5, dolgun=0.72, orta=(0, -0.0100), taban=0.60)
    m.tube([(x, 0, z) for x, z in line], 0.0050, "pelus_beyaz", sides=6, closed=True, matrix=lay)
    face = lay @ move(0, 0, -0.0240)
    yuzcuk(m, 0.1900, face, "uykulu", yokla(m, face, 0.3))
    hat = curve([(0.0, -0.0180, 0.0680, 0.0785), (0.0, -0.0165, 0.1000, 0.0760), (0.0020, -0.0145, 0.1250, 0.0670), (0.0120, -0.0130, 0.1500, 0.0520), (0.0340, -0.0120, 0.1680, 0.0370), (0.0640, -0.0110, 0.1640, 0.0250), (0.0840, -0.0100, 0.1400, 0.0130)], 3)
    m.tube([p[:3] for p in hat], [p[3] for p in hat], "pelus_lila", sides=22, flat=0.78, wide=(1, 0, 0), matrix=lay)
    m.tube([(0.0800 * math.cos(a), -0.0225 + 0.0560 * math.sin(a), 0.0680) for a in (2 * math.pi * k / 32 for k in range(32))], 0.0112, "pelus_beyaz", sides=10, closed=True, matrix=lay)
    m.ball(0.0180, (0.0890, -0.0100, 0.1280), "pelus_beyaz", segments=16, matrix=lay)
    minder_kabugu(m, [(x, z - 0.0110) for x, z in line[::4]], 0.0450, 0.1185, 0.44)


@item(kutle=0.25, malzeme="yumusak", tasinir=True)
def donut_minder(m):
    """Kreması akan, şekerlemeli donut yastık."""
    big, thick, z = 0.1240, 0.0650, 0.0625
    m.tube([(big * math.cos(a), big * math.sin(a), z) for a in (2 * math.pi * k / 36 for k in range(36))], thick, "hamur", sides=16, closed=True, flat=0.96, wide=(1, 0, 0))
    count, rings = 96, []

    def spot(a, b, r):
        far = big + r * math.cos(b)
        return Vector((far * math.cos(a), far * math.sin(a), z + r * 0.96 * math.sin(b)))
    for row in range(9):
        ring_now = []
        for k in range(count):
            a = 2 * math.pi * k / count
            drip, inside = abs(math.cos(4 * a)) ** 0.65, abs(math.cos(3 * a + 0.4)) ** 0.7
            low, high = math.radians(24 - drip * (30 + 9 * math.sin(3 * a + 1))), math.radians(152 + 24 * inside)
            t = min(1.0, max(0.0, (row - 1) / 6))
            ring_now.append(m.bm.verts.new(spot(a, low + (high - low) * t, thick - 0.0030 if row in (0, 8) else thick + (0.0062 if 1 < row < 7 else 0.0040))))
        rings.append(ring_now)
    m._finish(m._stitch(rings, count), "renkli_mat", None)
    rng, placed = random.Random(5), []
    while len(placed) < 26:
        a, b = rng.uniform(0, 2 * math.pi), math.radians(rng.uniform(42, 138))
        here = spot(a, b, thick + 0.0066)
        if all((here - other).length > 0.0300 for other in placed):
            placed.append(here)
            place = yapis(here, here - spot(a, b, 0.0), (0, 0, 1) if abs(math.sin(b)) < 0.9 else (math.cos(a), math.sin(a), 0)) @ turn("Y", rng.uniform(0, 180))
            m.ball(1.0, (0, 0, 0), ("pelus_sari", "pelus_mavi", "pelus_beyaz")[len(placed) % 3], scale=(0.0105, 0.0040, 0.0040), segments=10, matrix=place)
    m.hull_rings([(0.1240, 0.0), (0.1720, 0.0200), (0.1890, 0.0620), (0.1720, 0.1080), (0.1240, 0.1310)], sides=20)


@item(kutle=0.6, malzeme="plastik")
def atari(m):
    """Gülümseyen pastel oyun konsolu: kol girişleri yanak gibi, üstünde kedi kulaklı kaset takılı."""
    tepsi(m, 0.2600, 0.2000, 0.0, 0.0130, "lavanta", kose_r=0.0480, yuvarlak=0.0060, adim=6)
    tepsi(m, 0.2480, 0.1880, 0.0100, 0.0480, "sut", kose_r=0.0440, yuvarlak=0.0160, adim=6)
    face = move(0, 0, 0.0270)
    ground = yokla(m, face, 0.3)
    yuzcuk(m, 0.1000, face, "mutlu", ground, yanak=None, parlak="sut")
    for s in (-1, 1):
        port = move(s * 0.0580, 0, 0.0255)
        kabart(m, oval(0.0145, 0.0095, 24), 0.0040, "seker", port, ground_at(ground, s * 0.0580, -0.0015), kat=3, daralma=0.30)
        for dx, dz in ((-0.0060, 0.0026), (0.0, 0.0026), (0.0060, 0.0026), (-0.0030, -0.0028), (0.0030, -0.0028)):
            kabart(m, oval(0.0014, 0.0014, 6, dx, dz), 0.0048, "goz_siyah", port, ground_at(ground, s * 0.0580, -0.0015), kat=1, daralma=0.2, sirt=False)
    kabart(m, yuvar(0.1520, 0.0460, 0.0160, 5), 0.0060, "lavanta", move(0, 0.0380, 0.0480) @ YUKARI, kat=3, daralma=0.08)
    sisman(m, (0.1180, 0.0230, 0.0360), (0, 0.0380, 0.0480), "seker", 0.0075, 0.0, ara=1, yay=3)
    for s in (-1, 1):
        kulakcik(m, 0.0280, 0.0150, "seker", "sut", move(s * 0.0410, 0.0380, 0.0630) @ turn("Y", s * 8))
    kabart(m, yuvar(0.0620, 0.0110, 0.0040, 3), 0.0010, "sut", move(0, 0.0265, 0.0600), kat=1, daralma=0.02)
    for k in (-1, 0, 1):
        patik(m, 0.0085, 0.0008, "lavanta", move(k * 0.0180, 0.0255, 0.0600), sirt=False, ince=True)
    kabart(m, kalp_cizgisi(0.0340, 30), 0.0070, "seker", move(-0.0760, -0.0400, 0.0480) @ YUKARI, kat=3, daralma=0.5)
    kabart(m, yildiz_cizgisi(0.0380, adim=3), 0.0070, "limonata", move(0.0760, -0.0400, 0.0480) @ YUKARI, kat=3, daralma=0.5)
    for k in range(3):
        uzuv(m, [(-0.0240, -0.0280 - 0.0100 * k, 0.0480), (0.0240, -0.0280 - 0.0100 * k, 0.0480)], 0.0024, "lavanta", sides=8)
    m.hull_box((0.2520, 0.1920, 0.0480), (0, 0, 0.0240))
    m.hull_box((0.1180, 0.0230, 0.0200), (0, 0.0380, 0.0560))


def ground_at(zemin, x, z):
    """Bir yüzey yoklamasını (x, z) kadar kaymış süs için kullanır."""
    return lambda u, w: zemin(x + u, z + w)


@item(kutle=0.15, malzeme="plastik", tasinir=True)
def oyun_kolu(m):
    """Tombul oyun kolu: tuşlarının biri kalp, biri pati; arkasından kısa kablosu çıkıyor."""
    parts = [(-0.0440, -0.0165, 0.0318), (0.0440, -0.0165, 0.0318), [(-0.0440, -0.0340), (0.0440, -0.0340), (0.0440, 0.0150), (-0.0440, 0.0150)]]
    line = yumusat(birlesik_cizgi(parts, 480, (0.0, -0.0120)), 72, 0.022)
    lay = move(0, 0, 0.0150) @ YUKARI
    yastik(m, line, 0.0200, "pudra", lay, kat=5, dolgun=0.34, orta=(0, -0.0120), taban=0.75)
    m.tube([(x, 0, z) for x, z in line], 0.0016, "lavanta", sides=6, closed=True, matrix=lay)
    top = yokla(m, lay, 0.2)
    cross = [(a * 0.0145, b * 0.0145) for a, b in ((0.34, 1), (-0.34, 1), (-0.34, 0.34), (-1, 0.34), (-1, -0.34), (-0.34, -0.34), (-0.34, -1), (0.34, -1), (0.34, -0.34), (1, -0.34), (1, 0.34), (0.34, 0.34))]
    kabart(m, oval(0.0190, 0.0190, 28), 0.0012, "sut", lay @ move(-0.0440, 0, -0.0130), ground_at(top, -0.0440, -0.0130), kat=1, daralma=0.05)
    kabart(m, yuvarla(cross, 0.22, 1), 0.0062, "lavanta", lay @ move(-0.0440, 0, -0.0130), ground_at(top, -0.0440, -0.0130), kat=2, daralma=0.14)
    kabart(m, kalp_cizgisi(0.0230, 26), 0.0068, "cilek", lay @ move(0.0320, 0, -0.0230), ground_at(top, 0.0320, -0.0230), kat=3, daralma=0.5)
    kabart(m, oval(0.0115, 0.0115, 22), 0.0040, "limonata", lay @ move(0.0560, 0, -0.0050), ground_at(top, 0.0560, -0.0050), kat=2, daralma=0.12)
    patik(m, 0.0145, 0.0014, "cilek", lay @ move(0.0560, top(0.0560, -0.0050) - 0.0040, -0.0050), ince=True)
    for s in (-1, 1):
        uzuv(m, [(s * 0.0085 - 0.0035, top(0, -0.0180) - 0.0006, -0.0200), (s * 0.0085 + 0.0035, top(0, -0.0180) - 0.0006, -0.0160)], 0.0026, "lavanta", sides=8, matrix=lay)
    m.tube(curve([(0, 0.0120, 0.0150), (0, 0.0240, 0.0140), (0.0040, 0.0340, 0.0090), (0.0140, 0.0400, 0.0055), (0.0260, 0.0430, 0.0048)], 3), 0.0030, "lavanta", sides=8)
    sisman(m, (0.0160, 0.0120, 0.0096), (0.0330, 0.0435, 0.0050), "sut", 0.0030, 0.0, ara=1, yay=2)
    m.tube([(0, 0.0120, 0.0150), (0, 0.0190, 0.0148)], [0.0052, 0.0044], "lavanta", sides=10)
    m.hull([(x * share, (y + 0.0120) * share - 0.0120, z) for x, y in line[::4] for share, z in ((0.72, 0.0), (1.0, 0.0100), (1.0, 0.0200), (0.72, 0.0350))])


@item(kutle=0.4, malzeme="plastik", tasinir=True, isik=True)
def isikli_tavsan(m):
    """Gece lambası tavşan: pembe buluta oturmuş, havucuna sarılmış; bir kulağı uykudan bükülmüş."""
    petals = birlesik_cizgi([(0.0520 * math.cos(a), 0.0480 * math.sin(a), 0.0235) for a in (2 * math.pi * k / 9 - math.pi / 2 for k in range(9))] + [(0, 0, 0.0560)], 900)
    cloud = yumusat(petals, 54, 0.004)
    yigin(m, [(iceri(cloud, 0.0050), 0.0), (cloud, 0.0080), (iceri(cloud, 0.0022), 0.0160), (iceri(cloud, 0.0080), 0.0200), (iceri(cloud, 0.0160), 0.0214)], "yanak")
    m.ball(1.0, (0, 0.0040, 0.0600), "isik", scale=(0.0540, 0.0480, 0.0470), segments=22)
    skull = move(0, -0.0020, 0.1290) @ Matrix.Diagonal((0.0640, 0.0540, 0.0510, 1.0))
    m.lathe([(0, -1.0)] + [(math.cos(math.radians(a)), math.sin(math.radians(a))) for a in range(-80, 90, 10)] + [(0, 1.0)], "isik", segments=26, matrix=skull)
    face = move(0, 0, 0.1270)
    yuzcuk(m, 0.1000, face, "mutlu", yokla(m, face, 0.2), burun="yanak", parlak="isik")
    kulakcik(m, 0.0370, 0.0860, "isik", "yanak", move(-0.0270, 0.0040, 0.1700) @ turn("Y", -9), "tavsan")
    fold = curve([(0.0255, 0.0040, 0.1660), (0.0315, 0.0020, 0.2030), (0.0470, -0.0020, 0.2260), (0.0680, -0.0080, 0.2160), (0.0750, -0.0115, 0.1890)], 3)
    uzuv(m, fold, [0.0120, 0.0138, 0.0154, 0.0165, 0.0168, 0.0166, 0.0164, 0.0162, 0.0160, 0.0152, 0.0136, 0.0114, 0.0086], "isik", sides=12, flat=0.48, wide=(1, 0, 0))
    uzuv(m, [(x, y - 0.0050, z) for x, y, z in fold[2:-1]], [0.0056, 0.0076, 0.0085, 0.0085, 0.0083, 0.0082, 0.0082, 0.0078, 0.0068, 0.0052], "yanak", sides=8, flat=0.48, wide=(1, 0, 0))
    m.ball(0.0165, (0, 0.0500, 0.0420), "yanak", segments=12)
    for s in (-1, 1):
        m.ball(1.0, (s * 0.0330, -0.0420, 0.0300), "isik", scale=(0.0190, 0.0230, 0.0150), segments=12)
        sole = move(s * 0.0330, 0, 0.0300)
        kabart(m, oval(0.0095, 0.0070, 14), 0.0016, "yanak", sole, yokla(m, sole, 0.2), kat=2, daralma=0.6)
    carrot = move(0, -0.0550, 0.0620) @ turn("Y", 16) @ turn("X", -8)
    m.lathe(curve([(0.0, -0.0330), (0.0070, -0.0260), (0.0130, -0.0080), (0.0165, 0.0090), (0.0130, 0.0180), (0.0, 0.0205)], 2), "turuncu", segments=16, matrix=carrot)
    for lean in (-30, 0, 30):
        uzuv(m, [(0, 0, 0.0170), (0.0280 * math.sin(math.radians(lean)), -0.0020, 0.0190 + 0.0130 * math.cos(math.radians(lean)))], [0.0030, 0.0048], "yaprak_acik", sides=6, matrix=carrot)
    for z, way in ((0.0080, -90), (-0.0040, -90), (-0.0150, -90)):
        m.tube([(r * math.cos(a), r * math.sin(a), z) for r, a in ((0.0158 if z > 0 else 0.0140 if z > -0.01 else 0.0104, math.radians(way + d)) for d in (-26, -9, 9, 26))], 0.0007, "yanak", sides=5, matrix=carrot)
    for s in (-1, 1):
        uzuv(m, [(s * 0.0440, -0.0220, 0.0720), (s * 0.0330, -0.0480, 0.0610), (s * 0.0205, -0.0610, 0.0560)], [0.0110, 0.0112, 0.0108], "isik", sides=10)
    m.hull_rings([(0.0640, 0.0), (0.0700, 0.0100), (0.0600, 0.0440), (0.0480, 0.0800)])
    m.hull_rings([(math.cos(math.radians(a)), math.sin(math.radians(a))) for a in (-60, -25, 10, 45, 78)], sides=14, matrix=skull)

# --- Posterler ve yapboz ---------------------------------------------------------------------

def afis(m, zemin):
    """Poster kâğıdı: beyaz kenarlı renkli zemin, köşelerinde kalp bantlar. Desenin oturacağı düzlemin yerini döndürür."""
    plaka(m, yuvar(0.4200, 0.5800, 0.0140, 3), -0.0050, -0.0005, "sut", yuvarlak=0.0014, kat=1)
    kabart(m, yuvar(0.3860, 0.5460, 0.0220, 4), 0.0010, zemin, move(0, -0.0050, 0), kat=1, daralma=0.004, sirt=False)
    for sx in (-1, 1):
        for sz in (-1, 1):
            kabart(m, kalp_cizgisi(0.0600, 28), 0.0045, "seker", move(sx * 0.1790, -0.0050, sz * 0.2590) @ turn("Y", sx * 32), kat=3, daralma=0.40, sirt=False)
    m.hull_box((0.4200, 0.0120, 0.5800), (0, -0.0060, 0))
    return move(0, -0.0060, 0) @ Matrix.Diagonal((1.0, 0.72, 1.0, 1.0))


def kaydir(cizgi, x, z, aci=0.0):
    """Dış hattı döndürüp (x, z) noktasına taşır."""
    c, s = math.cos(math.radians(aci)), math.sin(math.radians(aci))
    return [(x + u * c - v * s, z + u * s + v * c) for u, v in cizgi]


def ic_kulak(m, x, z, en, boy, paint, matrix, yon):
    """Yassı kedi başının kulağına oturan yumuşak üçgen; yon -1 sol, 1 sağ kulak."""
    kabart(m, yuvarla([(x - en / 2, z), (x + en / 2, z), (x + yon * en * 0.16, z + boy)], 0.26, 3), 0.0012, paint, matrix, kat=1, daralma=0.10, sirt=False)


def papatyacik(m, x, z, en, matrix, paint="sut", orta="limonata"):
    kabart(m, kaydir(cicek_cizgisi(en, 5, 30), x, z), 0.0018, paint, matrix, kat=2, daralma=0.25, sirt=False)
    kabart(m, oval(en * 0.17, en * 0.17, 12, x, z), 0.0030, orta, matrix, kat=2, daralma=0.6, sirt=False)


@item(kutle=0.12, malzeme="kagit", asili=True)
def poster_kedi(m):
    """Güneşli çayırda kalbine sarılmış kedi posteri."""
    sheet = afis(m, "bebek_mavi")
    kabart(m, kaydir(dilimli(yumusat(oval(0.1560, 0.1560, 60), 96, 0.004), 0.0140, 16), 0, 0.0420), 0.0020, "limonata", sheet, kat=1, daralma=0.02, sirt=False)
    for x, z, size in ((-0.1250, 0.2060, 0.0920), (0.1260, 0.1700, 0.0760)):
        kabart(m, kaydir(bulut_cizgisi(size, size * 0.58, 36), x, z), 0.0036, "sut", sheet, kat=2, daralma=0.16, sirt=False)
    hill = [p for p in yuvar(0.3850, 0.5450, 0.0215, 4) if p[1] < -0.2] + [(x, -0.1760 - 0.0370 * (x / 0.1925) ** 2) for x in (0.1925 - 0.0275 * k for k in range(15))]
    kabart(m, hill, 0.0034, "nane", sheet, kat=1, daralma=0.0, sirt=False)
    tail = curve([(0.0780, -0.0040, -0.2180), (0.1280, -0.0046, -0.2080), (0.1500, -0.0046, -0.1600), (0.1260, -0.0046, -0.1220), (0.1380, -0.0046, -0.0920)], 4)
    uzuv(m, tail, 0.0150, "sut", sides=10, matrix=sheet, flat=0.42, wide=(0, 0, 1))
    body = yumusat(birlesik_cizgi([(0, -0.1720, 0.0900), (0, -0.1250, 0.0800), (0, -0.0800, 0.0700), (-0.0600, -0.2130, 0.0420), (0.0600, -0.2130, 0.0420)], 480, (0, -0.1500)), 52, 0.01)
    kabart(m, body, 0.0070, "sut", sheet, kat=3, daralma=0.18, sirt=False)
    front = sheet @ move(0, -0.0068, 0)
    for s in (-1, 1):
        kabart(m, oval(0.0300, 0.0210, 22, s * 0.0430, -0.2330), 0.0060, "sut", front, kat=3, daralma=0.5, gom=0.003, sirt=False)
        for k in (-1, 1):
            m.tube([(s * 0.0430 + k * 0.0090, -0.0052, -0.2400), (s * 0.0430 + k * 0.0085, -0.0056, -0.2310)], 0.0011, "seker", sides=6, matrix=front)
    head = sheet @ move(0, -0.0030, 0.0300)
    kabart(m, kedi_basi(0.2560, 0.2160, 60), 0.0120, "sut", head, kat=4, daralma=0.20, sirt=False)
    top = head @ move(0, -0.0119, 0)
    kabart(m, yuvarla([(0.0290, 0.0400), (0.0840, 0.0280), (0.0880, 0.0640), (0.0790, 0.0900), (0.0580, 0.0760)], 0.40, 4), 0.0012, "seftali", top, kat=1, daralma=0.03, sirt=False)
    ic_kulak(m, -0.0720, 0.0500, 0.0420, 0.0300, "seker", top, -1)
    ic_kulak(m, 0.0720, 0.0500, 0.0360, 0.0270, "seker", top @ move(0, -0.0011, 0), 1)
    yuzcuk(m, 0.1900, top @ move(0, 0, -0.0260), "mutlu", burun="seker", yanak="seker", parlak="sut", kabarik=0.55)
    kabart(m, kalp_cizgisi(0.0960, 36), 0.0110, "seker", front @ move(0, 0, -0.1400), kat=4, daralma=0.45, sirt=False)
    for s in (-1, 1):
        kabart(m, kaydir(oval(0.0270, 0.0170, 20), s * 0.0440, -0.1440, s * 28), 0.0125, "sut", front, kat=3, daralma=0.45, sirt=False)
    for x, z, size in ((-0.1480, -0.2240, 0.0340), (-0.1140, -0.2480, 0.0260), (0.1200, -0.2480, 0.0300)):
        papatyacik(m, x, z, size, sheet @ move(0, -0.0029, 0))
    for x, z, size, lean in ((-0.1640, 0.0200, 0.0240, 14), (0.1620, 0.0500, 0.0280, -12), (0.1420, 0.2250, 0.0180, 8), (-0.0520, 0.2300, 0.0240, -10), (0.0420, 0.2380, 0.0180, 12)):
        kabart(m, kaydir(kalp_cizgisi(size, 20), x, z, lean), 0.0026, "seker", sheet, kat=2, daralma=0.3, sirt=False)


@item(kutle=0.12, malzeme="kagit", asili=True)
def poster_cilek(m):
    """Dantel örtünün önünde gülen koca çilek posteri; yanında yavrusu var."""
    sheet = afis(m, "nane")
    kabart(m, kaydir(dilimli(yumusat(oval(0.1720, 0.1720, 60), 108, 0.004), 0.0120, 18), 0, -0.0060), 0.0020, "sut", sheet, kat=1, daralma=0.02, sirt=False)

    def berry(size, kat, matrix):
        parts = [(s * 0.0560 * (1 - k / 9), 0.0420 - 0.1500 * k / 9, 0.0800 - 0.0400 * k / 9) for s in (-1, 1) for k in range(10)] + [(0, 0.0560, 0.0740)]
        line = [(x * size, z * size) for x, z in yumusat(birlesik_cizgi(parts, 480, (0, 0.0100)), 52 if size > 0.5 else 26, 0.01)]
        kabart(m, line, 0.0180 * size, "cilek", matrix, kat=kat, daralma=0.34, sirt=False)
        leaves = [(x * size * 1.12, 0.1130 * size + z * size * 0.44) for x, z in yildiz_cizgisi(0.1700, ic=0.46, kol=7, pay=0.36, adim=2)]
        kabart(m, leaves, 0.0045 * size + 0.0010, "yaprak_acik", matrix @ move(0, -0.0150 * size, 0), kat=2, daralma=0.22, orta=(0, 0.1130 * size), gom=0.004, sirt=False)
        uzuv(m, [(0, -0.0150 * size, 0.1150 * size), (0.0030 * size, -0.0170 * size, 0.1330 * size), (0.0120 * size, -0.0170 * size, 0.1530 * size)], [0.0070 * size, 0.0064 * size, 0.0070 * size], "yaprak_acik", sides=8, matrix=matrix)
    big = sheet @ move(0, -0.0018, -0.0120)
    berry(1.0, 4, big)
    skin = yokla(m, big, 0.1)
    for x, z in ((-0.0900, 0.0720), (-0.0460, 0.0690), (0.0, 0.0560), (0.0460, 0.0690), (0.0900, 0.0720), (-0.1060, 0.0260), (0.1060, 0.0260), (-0.0830, -0.0420), (0.0830, -0.0420), (-0.0420, -0.0640), (0.0420, -0.0640), (0.0, -0.0820), (-0.0360, -0.1040), (0.0360, -0.1040)):
        kabart(m, kaydir(yuvarla([(-0.0042, -0.0020), (0.0, -0.0080), (0.0042, -0.0020), (0.0, 0.0085)], 0.40, 2), x, z), 0.0018, "limonata", big, skin, kat=2, daralma=0.6, sirt=False)
    face = big @ move(0, 0, 0.0100)
    yuzcuk(m, 0.1720, face, "gulen", yokla(m, face, 0.1), yanak="seker", parlak="sut", kabarik=0.6)
    for x, z, size in ((-0.1180, 0.1820, 0.0660), (-0.0720, 0.2230, 0.0460), (0.1300, -0.2040, 0.0560), (0.0800, -0.2360, 0.0420)):
        papatyacik(m, x, z, size, sheet @ move(0, -0.0014, 0))
    baby = sheet @ move(-0.1080, -0.0016, -0.1950) @ turn("Y", -14)
    berry(0.40, 3, baby)
    tiny = baby @ move(0, 0, 0.0030)
    yuzcuk(m, 0.0680, tiny, "sevincli", yokla(m, tiny, 0.1), yanak="seker", parlak="sut", kabarik=0.7)
    for x, z, size, lean in ((0.1220, 0.2060, 0.0420, -14), (0.0660, 0.2280, 0.0260, 10), (0.1580, 0.1540, 0.0240, 12), (-0.0260, -0.2320, 0.0260, 8), (0.0220, -0.2100, 0.0190, -12), (-0.1600, 0.1380, 0.0220, -10)):
        kabart(m, kaydir(kalp_cizgisi(size, 22), x, z, lean), 0.0030, "seker", sheet, kat=2, daralma=0.3, sirt=False)
    for x, z in ((-0.1700, 0.2050), (0.0200, 0.2520), (0.1720, 0.0900), (-0.1720, -0.1160), (0.1720, -0.1300), (0.1720, -0.2060), (-0.0420, -0.2560), (-0.1740, 0.0800)):
        kabart(m, oval(0.0062, 0.0062, 12, x, z), 0.0014, "sut", sheet, kat=1, daralma=0.1, sirt=False)


@item(kutle=0.12, malzeme="kagit", asili=True)
def poster_uzay(m):
    """Halkalı gezegenin üstünde oturup yıldız yakalamış astronot kedi posteri."""
    sheet = afis(m, "lavanta")
    planet = sheet @ move(0, 0, -0.1280)
    kabart(m, oval(0.1140, 0.1140, 48), 0.0150, "seker", planet, kat=4, daralma=0.50, sirt=False)
    skin = yokla(m, planet, 0.1)
    for x, z, rx, rz in ((-0.0660, 0.0480, 0.0190, 0.0130), (0.0700, 0.0400, 0.0150, 0.0110), (0.0360, 0.0800, 0.0120, 0.0080), (-0.0300, -0.0860, 0.0190, 0.0110), (0.0560, -0.0760, 0.0130, 0.0090)):
        kabart(m, oval(rx, rz, 16, x, z), 0.0020, "pudra", planet, skin, kat=2, daralma=0.35, sirt=False)
    face = planet @ move(0, 0, 0.0220)
    yuzcuk(m, 0.1360, face, "mutlu", yokla(m, face, 0.1), yanak="pudra", parlak="sut", kabarik=0.6)
    belt = [(0.1700 * math.cos(a), -0.0100 + 0.0100 * math.sin(a), 0.0360 * math.sin(a) - 0.0360) for a in (2 * math.pi * k / 40 for k in range(40))]
    m.tube([(x * math.cos(0.17) - z * math.sin(0.17), y, x * math.sin(0.17) + z * math.cos(0.17)) for x, y, z in belt], 0.0074, "limonata", sides=8, closed=True, flat=0.62, wide=(0, 0, 1), matrix=planet)
    suit = sheet @ move(0, -0.0020, 0)
    kabart(m, yumusat(birlesik_cizgi([(0, 0.0230, 0.0460), (0, 0.0500, 0.0420), (-0.0300, 0.0030, 0.0220), (0.0300, 0.0030, 0.0220)], 360, (0, 0.0250)), 40, 0.01), 0.0130, "sut", suit, kat=3, daralma=0.25, sirt=False)
    for s in (-1, 1):
        kabart(m, oval(0.0210, 0.0160, 20, s * 0.0360, -0.0160), 0.0200, "seker", suit, kat=3, daralma=0.45, sirt=False)
    uzuv(m, curve([(-0.0360, -0.0090, 0.0520), (-0.0620, -0.0090, 0.0420), (-0.0680, -0.0100, 0.0200)], 3), 0.0125, "sut", sides=10, matrix=suit)
    uzuv(m, curve([(0.0360, -0.0090, 0.0520), (0.0700, -0.0090, 0.0540), (0.0960, -0.0090, 0.0800)], 3), 0.0125, "sut", sides=10, matrix=suit)
    kabart(m, kaydir(yildiz_cizgisi(0.0620, adim=3), 0.1080, 0.1080, -12), 0.0090, "limonata", suit, kat=3, daralma=0.40, sirt=False)
    kabart(m, kalp_cizgisi(0.0240, 22), 0.0020, "seker", suit @ move(0, -0.0128, 0.0260), kat=2, daralma=0.4, sirt=False)
    helmet = sheet @ move(0, 0, 0.1300)
    for s in (-1, 1):
        kabart(m, kaydir(yuvarla([(-0.0260, 0.0), (0.0260, 0.0), (0.0, 0.0420)], 0.26, 3), s * 0.0560, 0.0600, s * -32), 0.0100, "sut", helmet, kat=2, daralma=0.20, sirt=False)
        kabart(m, kaydir(yuvarla([(-0.0150, 0.0), (0.0150, 0.0), (0.0, 0.0240)], 0.26, 2), s * 0.0590, 0.0650, s * -32), 0.0016, "seker", helmet @ move(0, -0.0098, 0), kat=1, daralma=0.1, sirt=False)
    kabart(m, oval(0.0860, 0.0820, 44), 0.0140, "sut", helmet, kat=3, daralma=0.12, sirt=False)
    kabart(m, oval(0.0700, 0.0660, 40), 0.0020, "bebek_mavi", helmet @ move(0, -0.0138, 0), kat=1, daralma=0.02, sirt=False)
    head = helmet @ move(0, -0.0156, -0.0040)
    kabart(m, kedi_basi(0.1140, 0.0960, 48), 0.0060, "sut", head, kat=3, daralma=0.22, sirt=False)
    top = head @ move(0, -0.0059, 0)
    for s in (-1, 1):
        ic_kulak(m, s * 0.0330, 0.0230, 0.0180, 0.0130, "seker", top, s)
    yuzcuk(m, 0.0880, top @ move(0, 0, -0.0110), "mutlu", burun="seker", yanak="seker", parlak="sut", kabarik=0.6)
    moon = [(0.0360 * math.cos(a), 0.0360 * math.sin(a)) for a in (math.radians(d) for d in range(50, 311, 20))] + [(0.0150 + 0.0300 * math.cos(a), 0.0300 * math.sin(a)) for a in (math.radians(d) for d in range(292, 67, -25))]
    kabart(m, kaydir(moon, -0.1200, 0.1960, 18), 0.0050, "limonata", sheet, kat=2, daralma=0.10, orta=(-0.1440, 0.1880), sirt=False)
    for x, z, size, lean in ((-0.0600, 0.2420, 0.0260, 10), (0.0560, 0.2380, 0.0220, -14), (0.1480, 0.1880, 0.0300, 12), (-0.1540, 0.1060, 0.0240, -8), (-0.1200, 0.0320, 0.0200, 14), (0.1560, 0.0140, 0.0220, 8), (-0.1560, -0.0420, 0.0260, 10), (-0.1320, -0.2360, 0.0220, -12), (0.1500, -0.2080, 0.0260, 14)):
        kabart(m, kaydir(yildiz_cizgisi(size, ic=0.52, pay=0.34, adim=1), x, z, lean), 0.0024, "limonata", sheet, kat=1, daralma=0.15, sirt=False)
    for x, z in ((-0.0980, 0.1300), (0.1140, 0.2360), (0.1680, 0.1180), (-0.1720, 0.0200), (0.1700, -0.0600), (-0.0940, -0.2480), (0.1040, -0.2460), (-0.0120, 0.2520)):
        kabart(m, oval(0.0042, 0.0042, 10, x, z), 0.0014, "sut", sheet, kat=1, daralma=0.1, sirt=False)


def yapboz_kenari(a, b, yon):
    """İki yapboz parçasının ortak kenarı; yon 1 ya da -1 ise ortasında o yana bakan yuvarlak dil var."""
    start, way = Vector(a), Vector(b) - Vector(a)
    side = Vector((-way.y, way.x)) * yon
    if not yon:
        return [a]
    knob = [(0.0, 0.0), (0.36, 0.015), (0.425, 0.030)] + [(0.5 + 0.120 * math.cos(t), 0.150 + 0.110 * math.sin(t)) for t in (math.radians(d) for d in range(230, -51, -35))] + [(0.575, 0.030), (0.64, 0.015)]
    return [tuple(start + way * t + side * h) for t, h in knob]


@item(malzeme="kagit", katman="sabit")
def yapboz(m):
    """Yarım kalmış kedi yapbozu: bir köşesi ve bir parçası eksik, iki parça yanda sırasını bekliyor."""
    wide, deep, nx, ny, rng = 0.42, 0.30, 6, 4, random.Random(12)
    spot = lambda i, j: (wide * (i / nx - 0.5), deep * (j / ny - 0.5))
    flat = {(i, j): yapboz_kenari(spot(i, j), spot(i + 1, j), 0 if j in (0, ny) else rng.choice((-1, 1))) + [spot(i + 1, j)] for i in range(nx) for j in range(ny + 1)}
    tall = {(i, j): yapboz_kenari(spot(i, j), spot(i, j + 1), 0 if i in (0, nx) else rng.choice((-1, 1))) + [spot(i, j + 1)] for i in range(nx + 1) for j in range(ny)}
    cells = [(i, j) for j in range(ny) for i in range(nx)]
    lines = [(flat[i, j][:-1] + tall[i + 1, j][:-1] + flat[i, j + 1][:0:-1] + tall[i, j][:0:-1], None) for i, j in cells]
    cat = lambda line, x=0.0, z=0.0: kaydir(line, x - 0.0350, z - 0.0100)
    lines += [(kaydir(bulut_cizgisi(0.0760, 0.0440, 40), -0.1620, 0.1080), "sut"),
              (kaydir(kalp_cizgisi(0.0560, 28), 0.1300, -0.1000), "seker"), (kaydir(kalp_cizgisi(0.0360, 24), -0.1800, -0.0500), "seker"),
              (oval(0.0330, 0.0330, 24, 0.0960, 0.0960), "limonata"),
              (cat(kedi_basi(0.2360, 0.1980, 44)), "seftali"),
              (cat(yuvarla([(-0.0960, 0.0420), (-0.0540, 0.0560), (-0.0790, 0.0800)], 0.22, 2)), "seker"), (cat(yuvarla([(0.0540, 0.0560), (0.0960, 0.0420), (0.0790, 0.0800)], 0.22, 2)), "seker"),
              (cat(oval(0.0440, 0.0310, 24), 0, -0.0500), "sut")]
    for s in (-1, 1):
        lines += [(cat(oval(0.0150, 0.0200, 20), s * 0.0500, -0.0120), "goz_siyah"), (cat(oval(0.0060, 0.0065, 10), s * 0.0500 - 0.0045, -0.0040), "sut"), (cat(oval(0.0155, 0.0095, 14), s * 0.0800, -0.0420), "seker")]
        lines += [(cat([(s * 0.0100 + r * math.cos(a), r * math.sin(a)) for r, angles in ((0.0118, range(180, 361, 30)), (0.0082, range(360, 179, -30))) for a in (math.radians(d) for d in angles)], 0, -0.0520), "goz_siyah")]
    lines += [(cat(yuvarla([(-0.0090, 0.0060), (0.0, -0.0050), (0.0090, 0.0060)], 0.36, 2), 0, -0.0390), "seker")]
    verts, faces = [], []
    for line, _ in lines:
        faces.append(list(range(len(verts), len(verts) + len(line))))
        verts += [Vector(p) for p in line]
    points, _, made, _, _, source = delaunay_2d_cdt(verts, [], faces, 1, 1e-6)
    missing = {(1, 2): None, (4, 2): None, (5, 2): (0.1240, 0.0560, 24), (4, 3): (0.1840, 0.1060, -38), (5, 3): None}
    for index, cell in enumerate(cells):
        if cell in missing and missing[cell] is None:
            continue
        own = [(face, max((k for k in origin if k >= len(cells)), default=None)) for face, origin in zip(made, source) if index in origin]
        ahead = {}
        edges = {(a, b) for face, _ in own for a, b in zip(face, face[1:] + face[:1])}
        for a, b in edges:
            if (b, a) not in edges:
                ahead[a] = b
        behind = {b: a for a, b in ahead.items()}
        middle = Vector(spot(cell[0] + 0.5, cell[1] + 0.5))
        x, y, lean = missing.get(cell) or (middle.x, middle.y, 0)
        place = move(x, y, 0) @ turn("Z", lean) @ move(-middle.x, -middle.y, 0)
        top, low = {}, {}
        for k in {k for face, _ in own for k in face}:
            p = points[k]
            if k in ahead:
                way = (points[ahead[k]] - points[behind[k]]).normalized()
                p = p + Vector((-way.y, way.x)) * 0.0005
                low[k] = m.bm.verts.new((p.x, p.y, 0.0))
            top[k] = m.bm.verts.new((p.x, p.y, 0.0055))
        groups = {}
        for face, picture in own:
            groups.setdefault("bebek_mavi" if picture is None else lines[picture][1], []).append(m.bm.faces.new([top[k] for k in face]))
        groups["karton"] = [m.bm.faces.new((low[a], low[b], top[b], top[a])) for a, b in ahead.items()]
        whole = [face for part in groups.values() for face in part]
        m._finish(whole, "karton", place)
        for paint, part in groups.items():
            for face in part:
                face.material_index = m.slot(paint)
    m.hull_box((wide, deep, 0.0055), (0, 0, 0.00275))
