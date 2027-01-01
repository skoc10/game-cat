"""Görevlerin küçük eşyaları: kovalanan, toplanan, ortadan kesilen ve ödül olarak verilen şeyler.

Kraker, yıldız, patlamış mısır, madalya ve yarım meyveler kendi ortalarından başlar. Bunlarda `kure` yazılmaz:
item_import.gd küreyi tabanı z = 0 sayıp bir yarıçap yukarı koyar. Çarpışmaları ortada duran dışbükey parçadır.
"""

import math
import random

from mathutils import Matrix, Vector

from items_cat import TAM, daire, dolgun_cicek, donel_yuz, fiyonkcuk, iki_yuzlu, kabart, kalpcik, kati_elips, kati_hat, katla, kaydir, kubbe, kulakcik, kure_yuzu, orme, orme_acik, pahli, patik, ponpon, sar, seyrelt, surat, yapistir
from items_base import oval, plaka, sisman, yuvar
from kawaii import YUKARI, birlesik_cizgi, cicek_cizgisi, cilek, kalp_cizgisi, yildiz_cizgisi, yuvarla
from registry import item, move, turn
from shapes import curve


# --- Ortak biçimler ---------------------------------------------------------------------------------------------------

def kenar_uzakligi(cizgi, orta=(0.0, 0.0)):
    """Kapalı bir çizginin ortasından verilen açıda kenarına olan uzaklığını bulan işlev."""
    line = [(x - orta[0], y - orta[1]) for x, y in cizgi]

    def uzak(a):
        c, s, best = math.cos(a), math.sin(a), 1e-6
        for (x0, y0), (x1, y1) in zip(line, line[1:] + line[:1]):
            d = c * (y1 - y0) - s * (x1 - x0)
            if abs(d) > 1e-12 and -1e-6 <= (x0 * s - y0 * c) / d <= 1 + 1e-6:
                best = max(best, (x0 * (y1 - y0) - y0 * (x1 - x0)) / d)
        return best
    return uzak


def yastik_yuzu(cizgi, kalin, us=2.6, orta=(0.0, 0.0)):
    """yastik biçiminin öne bakan yüzü: (x, z) -> (nokta, dışa yön)."""
    uzak = kenar_uzakligi(cizgi, orta)

    def boy(x, z):
        share = math.hypot(x - orta[0], z - orta[1]) / uzak(math.atan2(z - orta[1], x - orta[0]))
        return kalin / 2 * max(1 - min(share, 1.0) ** us, 0.0) ** 0.5

    def yuzey(x, z):
        e = 0.0008
        out = Vector(((boy(x - e, z) - boy(x + e, z)) / (2 * e), -1.0, (boy(x, z - e) - boy(x, z + e)) / (2 * e)))
        return Vector((x, -boy(x, z), z)), out.normalized()
    return yuzey


def yastik(m, cizgi, kalin, paint, matrix=None, us=2.6, katlar=(1.0, 0.94, 0.80, 0.56, 0.28), orta=(0.0, 0.0)):
    """İki yanı da ortasına kadar kabaran tombul biçim; kalin bütün kalınlıktır, ortası y = 0'da."""
    def halka(share, yon):
        y = yon * kalin / 2 * (1 - share ** us) ** 0.5
        return [(orta[0] + (x - orta[0]) * share, y, orta[1] + (z - orta[1]) * share) for x, z in cizgi]
    rows = [[(orta[0], kalin / 2, orta[1])]] + [halka(share, 1) for share in katlar[::-1]] + [halka(share, -1) for share in katlar[1:]]
    orme(m, rows + [[(orta[0], -kalin / 2, orta[1])]], paint, matrix)


def yarim_doner(m, profil, paint, dilim=14):
    """Dikey eksende yarım tur dönen kabuk; yalnız x <= 0 yanındadır. profil alttan üste (r, z) noktaları."""
    rows, faces = [], []
    for r, z in profil:
        turns = (math.pi * (0.5 + k / dilim) for k in range(dilim + 1))
        rows.append([m.bm.verts.new((0, 0, z))] if r < 1e-6 else [m.bm.verts.new((r * math.cos(a), r * math.sin(a), z)) for a in turns])
    for low, high in zip(rows, rows[1:]):
        for k in range(dilim):
            corners = [low[min(k, len(low) - 1)], low[min(k + 1, len(low) - 1)], high[min(k + 1, len(high) - 1)], high[min(k, len(high) - 1)]]
            corners = list(dict.fromkeys(corners))
            if len(corners) > 2:
                faces.append(m.bm.faces.new(corners))
    m._finish(faces, paint, None)


def kesik_cizgi(profil):
    """Yarım meyvenin kesik yüzünün dış hattı: +X'ten bakınca (sağ, yukarı) noktaları, saat yönünün tersine."""
    made = [(r, z) for r, z in profil if r > 1e-6]
    alt, ust = ([(0.0, p[1])] if p[0] < 1e-6 else [] for p in (profil[0], profil[-1]))
    return alt + made + ust + [(-r, z) for r, z in made[::-1]]


def kesik_yuz(m, profil, bantlar, bombe=0.004, orta=(0.0, 0.0), kat=3, pay=0.012):
    """Kesilmiş meyvenin sağa bakan sulu yüzü: dıştan içe renk halkaları; kenardan pay kadar içeride bombe yüksekliğine çıkar.

    bantlar: (halkanın kenardan uzaklığı, rengi); sonuncunun rengi ortaya dek sürer. Yüzeyi veren işlevi döndürür.
    """
    line = kesik_cizgi(profil)
    sides = [(Vector(a), Vector(b) - Vector(a)) for a, b in zip(line, line[1:] + line[:1])]

    def boy(x, z):
        spot = Vector((x, z))
        near = min((spot - a - way * min(max((spot - a).dot(way) / way.length_squared, 0.0), 1.0)).length for a, way in sides)
        return bombe * (1 - (1 - min(near / pay, 1.0)) ** 2.2)
    rings, names = [line], []
    for inset, paint in bantlar[:-1]:
        rings.append(kaydir(line, -inset))
        names.append(paint)
    wide, tall = max(x for x, z in line), (max(z for x, z in line) - min(z for x, z in line)) / 2
    for k in range(kat - 1, 0, -1):
        # Ortaya yaklaştıkça hat ovale döner: elmanın tepesindeki çukur içeri iz bırakmaz
        share, made = k / kat, []
        for x, z in rings[len(bantlar) - 1]:
            a = math.atan2((z - orta[1]) / tall, (x - orta[0]) / wide)
            made.append(tuple(Vector((x - orta[0], z - orta[1])).lerp(Vector((wide * math.cos(a), tall * math.sin(a))), 1 - share) * share + Vector(orta)))
        rings.append(made)
        names.append(bantlar[-1][1])
    names.append(bantlar[-1][1])
    rows = [[m.bm.verts.new((boy(x, z), x, z)) for x, z in row] for row in rings] + [[m.bm.verts.new((boy(*orta), orta[0], orta[1]))]]
    faces = m._stitch(rows, len(line))
    m._finish(faces, names[0], None)
    for i, face in enumerate(faces):
        face.material_index = m.slot(names[i // len(line)])

    def yuzey(x, z):
        e = 0.0008
        return Vector((boy(x, z), x, z)), Vector((1.0, (boy(x - e, z) - boy(x + e, z)) / (2 * e), (boy(x, z - e) - boy(x, z + e)) / (2 * e))).normalized()
    return yuzey


def daire_profili(r, boy, adim=12):
    """Alttan üste yarım elips: (yarıçap, yükseklik) noktaları."""
    turns = [math.pi * (k / adim - 0.5) for k in range(1, adim)]
    return [(0.0, -boy / 2)] + [(r * math.cos(a), boy / 2 * math.sin(a)) for a in turns] + [(0.0, boy / 2)]


def kati_yarim(m, profil, bombe=0.004, dilim=6):
    """Yarım meyvenin tek dışbükey çarpışması."""
    middle = (profil[0][1] + profil[-1][1]) / 2
    points = [(r * math.cos(a), r * math.sin(a), z) for r, z in profil for a in (math.pi * (0.5 + k / dilim) for k in range(dilim + 1))]
    m.hull(points + [(bombe, y * 0.45, middle + (z - middle) * 0.45) for y, z in kesik_cizgi(profil)])


def parilti(m, x, z, en, boy, egim, yuzey, paint="sut"):
    """Sulu yüzde ya da kabukta ışık lekesi."""
    c, s = math.cos(math.radians(egim)), math.sin(math.radians(egim))
    line = [(en / 2 * math.cos(t), boy / 2 * math.sin(t)) for t in (TAM * k / 10 for k in range(10))]
    sar(m, lambda: kabart(m, [(x + a * c - b * s, z + a * s + b * c) for a, b in line], 0.0006, paint, kat=1, daralma=0.2), yuzey, 0.0003)


def dilimler(m, profil, sayi, paint, kabuk, ic, bosluk, yuz, kalin=0.0026, orta=(0.0, 0.0), ilk=0.0):
    """Portakalın, limonun sulu dilimleri: her biri köşeleri yuvarlak, kendi başına kabarık bir yastık."""
    uzak = kenar_uzakligi(kesik_cizgi(profil), orta)
    for k in range(sayi):
        a0, a1 = TAM * k / sayi + ilk, TAM * (k + 1) / sayi + ilk
        middle = (a0 + a1) / 2
        points = [(orta[0] + ic * math.cos(middle), orta[1] + ic * math.sin(middle))]
        points += [(orta[0] + (uzak(a) - kabuk) * math.cos(a), orta[1] + (uzak(a) - kabuk) * math.sin(a)) for a in (a0 + (a1 - a0) * i / 4 for i in range(5))]
        line = yuvarla(kaydir(points, -bosluk / 2), 0.42, 2)
        middle = Vector((sum(p[0] for p in line), sum(p[1] for p in line))) / len(line)
        rows = [[(middle.x + (x - middle.x) * share, -kalin * lift, middle.y + (z - middle.y) * share) for x, z in line] for share, lift in ((1.0, 0.0), (0.93, 0.55), (0.74, 0.90), (0.40, 1.0))]
        sar(m, lambda: orme(m, rows + [[(middle.x, -kalin * 1.02, middle.y)]], paint), yuz, 0.0004)


def cekirdek(m, x, z, boy, paint, yuzey, aci=0.0, kalin=0.0016):
    """Damla biçimli çekirdek; aci sivri ucun baktığı yöndür (derece, 0 yukarı)."""
    c, s = math.cos(math.radians(aci)), math.sin(math.radians(aci))
    line = [(math.sin(t) * boy * 0.30 * (1 + 0.34 * math.cos(t)) ** -1.0, -math.cos(t) * boy * 0.5) for t in (TAM * k / 12 for k in range(12))]
    line = [(px * (1 - 0.45 * max(pz / (boy * 0.5), 0.0)), pz) for px, pz in line]
    sar(m, lambda: kabart(m, [(x + px * c - pz * s, z + px * s + pz * c) for px, pz in line], kalin, paint, kat=2, daralma=0.45), yuzey, 0.0002)


# --- Kovalanan ve atlanan ----------------------------------------------------------------------------------------------

@item(malzeme="yumusak", kutle=0.02, kure=0.05)
def toz_tavsani(m):
    """Toz tavşanı: yatak altında biriken tüyden yumak; kürküne kayıp bir düğme takılmış."""
    rng, orta, r = random.Random(11), Vector((0, 0, 0.050)), 0.0430

    def yuzde(way):
        """Yüzün ortasında 0, kürkün başladığı yerde 1."""
        lon, lat = math.degrees(math.atan2(way.x, -way.y)), math.degrees(math.asin(max(-1.0, min(1.0, way.z))))
        return math.hypot(lon / 48, (lat + 2) / (42 if lat > -2 else 31))
    m.ball(r, orta, "pelus_lila", scale=(1.0, 0.98, 0.97), segments=20)
    # Kürk: yukarıdan aşağı üst üste binen, uçları dışa kıvrık yumuşak tutamlar
    tufts, count = {"pelus_lila": [], "lavanta": [], "pelus_beyaz": []}, 250
    for k in range(count):
        z = 1 - 2 * (k + 0.5) / count
        a, flat = k * 2.399963, math.sqrt(1 - z * z)
        way = Vector((flat * math.cos(a), flat * math.sin(a), z))
        if yuzde(way) < 1.0:
            continue
        lean = Vector((0, 0, -1)) + way * z
        lean = lean.normalized() if lean.length > 0.05 else Vector((1, 0, 0))
        lean = Matrix.Rotation(rng.uniform(-0.55, 0.55), 3, way) @ lean
        side, wide, uzun = way.cross(lean), 0.0047 * rng.uniform(0.85, 1.2), 0.019 * rng.uniform(0.80, 1.20)
        rows = []
        for t, size, rad in ((0.0, 0.80, 0.0425), (0.38, 1.0, 0.0462), (0.74, 0.70, 0.0484)):
            out = (way + lean * uzun * t / r).normalized()
            spot = orta + out * rad
            rows.append([m.bm.verts.new(p) for p in (spot - side * wide * size, spot + out * 0.0011, spot + side * wide * size)])
        out = (way + lean * uzun / r).normalized()
        tip = m.bm.verts.new(orta + out * min(0.0508 + rng.uniform(-0.0016, 0.0022), 0.0498 if out.z < -0.3 else 1.0))
        faces = tufts["pelus_beyaz" if rng.random() < 0.09 else "lavanta" if rng.random() < 0.16 else "pelus_lila"]
        for low, high in zip(rows, rows[1:]):
            faces += [m.bm.faces.new((low[i], low[i + 1], high[i + 1], high[i])) for i in (0, 1)]
        faces += [m.bm.faces.new((rows[-1][i], rows[-1][i + 1], tip)) for i in (0, 1)]
    for paint, faces in tufts.items():
        m._finish(faces, paint, None)
    # Kulaklar: biri dik, birinin ucu düşük
    for s, path in ((-1, [(0, 0, -0.006), (-0.0015, 0, 0.008), (-0.0040, 0, 0.022), (-0.0065, 0, 0.034)]), (1, [(0, 0, -0.006), (0.0025, 0, 0.008), (0.0068, -0.0010, 0.019), (0.0150, -0.0050, 0.0225)])):
        on, path = move(s * 0.0145, 0.002, 0.0905), curve(path, 3)
        sizes = [0.0062, 0.0074, 0.0084, 0.0090, 0.0092, 0.0090, 0.0083, 0.0069, 0.0048, 0.0018]
        m.tube(path, sizes, "pelus_lila", sides=10, flat=0.55, wide=(1, 0, 0), matrix=on)
        m.tube([Vector(p) + Vector((0, -0.0030, 0)) for p in path[2:-1]], [v * 0.52 for v in sizes[2:-1]], "seker", sides=8, flat=0.62, wide=(1, 0, 0), matrix=on)
    # Yüz ve patiler
    yuz = kure_yuzu(orta, (r, r * 0.98, r * 0.97))

    def ciz():
        for s in (-1, 1):
            kubbe(m, (0.0092, 0.0026, 0.0118), "goz_siyah", move(s * 0.0158, 0, 0.0030), 18, 3)
            kubbe(m, (0.0037, 0.0018, 0.0042), "pelus_beyaz", move(s * 0.0158, 0, 0.0030), 12, 2, (-0.0026, -0.0014, 0.0046))
            kubbe(m, (0.0018, 0.0014, 0.0020), "pelus_beyaz", move(s * 0.0158, 0, 0.0030), 8, 2, (0.0032, -0.0016, -0.0050))
            kubbe(m, (0.0062, 0.0012, 0.0038), "seker", move(s * 0.0270, 0, -0.0098), 14, 2)
            m.tube([(s * 0.0024 - 0.0024 * math.cos(a), -0.0006, -0.0105 - 0.0022 * math.sin(a)) for a in (math.pi * k / 5 for k in range(6))], 0.0007, "goz_siyah", sides=5)
        kalpcik(m, 0.0058, 0.0016, "seker", move(0, 0, -0.0082), 14)
    sar(m, ciz, yuz, 0.0003)
    for s in (-1, 1):
        m.ball(1.0, (s * 0.0160, -0.0315, 0.0066), "pelus_beyaz", scale=(0.0088, 0.0125, 0.0066), segments=14)
        for d in (-0.0028, 0.0028):
            m.tube([(s * 0.0160 + d, -0.0424, 0.0098), (s * 0.0160 + d * 1.05, -0.0436, 0.0074), (s * 0.0160 + d, -0.0428, 0.0050)], [0.0004, 0.0007, 0.0004], "lavanta", sides=4)
    ponpon(m, 0.0125, (0, 0.0490, 0.0360), "pelus_beyaz", tutam=60)
    # Kürke takılan düğme
    way = Vector((0.60, -0.42, 0.68)).normalized()
    on = yapistir(orta + way * 0.0482, way)
    m.lathe([(0, 0), (0.0066, 0), (0.0074, 0.0010), (0.0074, 0.0022), (0.0062, 0.0030), (0.0050, 0.0022), (0, 0.0022)], "seker", segments=16, matrix=on @ turn("X", 90))
    for s in (-1, 1):
        kubbe(m, (0.0011, 0.0004, 0.0011), "goz_siyah", on @ move(s * 0.0019, -0.0021, 0), 8, 1)


@item(malzeme="yumusak", kutle=0.12)
def salatalik(m):
    """Yere pusu kurmuş yaramaz salatalık: ucunda sarı çiçeği, yanında çarpık sırıtışı var."""
    half, wide = 0.1080, 0.0325

    def eksen(x):
        return Vector((x, 0.013 * (x / half) ** 2 - 0.004, wide))

    def kalinlik(x):
        t = min(abs(x) / half, 1.0)
        return wide * (1 - t ** 4.6) ** 0.5 * (1 - 0.05 * t * t)

    def yer(x, aci, pay=0.0):
        """x kesitinde, önden (-Y) yukarı doğru aci radyan dönülen yüzey noktası ve dışa yönü."""
        def nokta(u, a):
            return eksen(u) + kalinlik(u) * Vector((0, -math.cos(a), math.sin(a)))
        out = (nokta(x, aci + 0.02) - nokta(x, aci - 0.02)).cross(nokta(x - 0.001, aci) - nokta(x + 0.001, aci)).normalized()
        out = -out if out.dot(nokta(x, aci) - eksen(x)) < 0 else out
        return nokta(x, aci) + out * pay, out
    stations = [half * s for s in (-1, -0.985, -0.94, -0.86, -0.74, -0.56, -0.36, -0.12, 0.12, 0.36, 0.56, 0.74, 0.86, 0.94, 0.985, 1)]
    orme(m, [[eksen(x)] if kalinlik(x) < 1e-5 else [yer(x, a)[0] for a in (TAM * k / 22 for k in range(22))] for x in stations], "yaprak")
    # Çiçek ucundan başlayan açık damarlar
    for k in range(9):
        a, son = TAM * k / 9 + 0.30, (-0.020, 0.036, -0.052)[k % 3]
        rows = []
        for i in range(10):
            t = i / 9
            x, size = 0.1010 + (son - 0.1010) * t ** 1.3, 0.056 * math.sin(math.pi * (0.03 + 0.97 * t)) ** 0.7
            rows.append([yer(x, a + 0.03 * math.sin(9 * t) + s * size, 0.0006)[0] for s in (-1, 1)])
        orme_acik(m, rows, "yaprak_acik")
    # Pütürler; yüzün olduğu yer boş kalır
    rng = random.Random(8)
    for k in range(46):
        x, a = -0.096 + 0.186 * ((k * 0.618) % 1.0), k * 2.399963 + rng.uniform(-0.2, 0.2)
        a = (a + math.pi) % TAM - math.pi
        if -0.070 < x < 0.014 and -0.75 < a < 1.45:
            continue
        spot, out = yer(x, a)
        kubbe(m, (0.0028, 0.0011, 0.0028), "yaprak_acik", yapistir(spot, out, (1, 0, 0)), 8, 2)
    # Yüz: yarı kapalı gözler, kalkık kaş, tek dişi görünen çarpık sırıtış
    yuz = lambda x, z: yer(x - 0.026, 0.36 + z / wide)

    def ciz():
        for s in (-1, 1):
            on = move(s * 0.0165, 0, 0.0040)
            kubbe(m, (0.0086, 0.0026, 0.0100), "goz_siyah", on, 18, 3)
            kubbe(m, (0.0034, 0.0016, 0.0034), "sut", on, 10, 2, (-0.0026, -0.0016, 0.0006))
            kubbe(m, (0.0016, 0.0012, 0.0017), "sut", on, 8, 2, (0.0030, -0.0016, -0.0046))
            # Göz kapağı: üst yarısını eğik keser
            lid = [(0.0100 * math.cos(t), 0.0116 * math.sin(t)) for t in (math.radians(-8 + 196 * k / 12) for k in range(13))]
            lid = [(x, max(z, 0.0034 - s * x * 0.30)) for x, z in lid]
            kabart(m, lid, 0.0034, "yaprak", on, 2, 0.16)
            m.tube(curve([(s * 0.0100, -0.0034, 0.0002), (s * 0.0010, -0.0040, 0.0034 - 0.0003), (-s * 0.0100, -0.0034, 0.0066)][::-1], 2), 0.0011, "goz_siyah", sides=6, matrix=on @ move(0, 0, 0.0002))
            m.tube([(s * 0.0090, -0.0010, 0.0190 + (0.0036 if s > 0 else 0.0)), (s * 0.0010, -0.0014, 0.0172 + (0.0036 if s > 0 else 0.0)), (-s * 0.0070, -0.0010, 0.0134 + (0.0020 if s > 0 else 0.0))], [0.0008, 0.0015, 0.0011], "goz_siyah", sides=6, matrix=on)
        top = [(-0.0185, -0.0086), (-0.0100, -0.0110), (0.0, -0.0116), (0.0110, -0.0092), (0.0205, -0.0030)]
        low = [(0.0190, -0.0090), (0.0120, -0.0162), (0.0020, -0.0192), (-0.0080, -0.0178), (-0.0150, -0.0134)]
        mouth = [p[:2] for p in curve(low[::-1] + [top[-1]], 2)] + [p[:2] for p in curve(top[::-1], 2)][1:-1]
        kabart(m, mouth, 0.0012, "goz_siyah", None, 1, 0.06)
        teeth = [p[:2] for p in curve([(x, z - 0.0007) for x, z in top[1:]], 2)]
        kabart(m, [(x, z - 0.0040 * math.sin(math.pi * (i + 0.6) / (len(teeth) + 0.2))) for i, (x, z) in enumerate(teeth)] + teeth[::-1], 0.0022, "sut", None, 1, 0.05)
        kabart(m, yuvarla([(-0.0098, -0.0116), (-0.0058, -0.0118), (-0.0076, -0.0168)][::-1], 0.2, 1)[::-1], 0.0022, "sut", None, 1, 0.10)
        for x, z, a in ((-0.0190, -0.0080, 120), (0.0210, -0.0020, 60)):
            c, n = math.cos(math.radians(a)), math.sin(math.radians(a))
            m.tube([(x - 0.0022 * c, -0.0008, z - 0.0022 * n), (x + 0.0026 * c, -0.0008, z + 0.0026 * n)], [0.0011, 0.0007], "goz_siyah", sides=5)
    sar(m, ciz, yuz, 0.0003)
    # Uçlar: bir yanda çiçek, öbür yanda kıvrık sap
    on = yapistir(eksen(half * 0.985) + Vector((0.0030, 0, 0)), (1, 0.16, 0.10))
    dolgun_cicek(m, 0.0275, "ordek", "sut", on)
    m.tube(curve([(-0.1040, 0.0085, wide), (-0.1110, 0.0098, wide + 0.0010), (-0.1180, 0.0100, wide + 0.0068)], 2), [0.0070, 0.0056, 0.0048, 0.0046, 0.0052], "yaprak_acik", sides=9)
    m.hull([yer(x, a)[0] for x in (-half * 0.985, -half * 0.86, -half * 0.45, 0, half * 0.45, half * 0.86, half * 0.985) for a in (TAM * k / 10 + 0.314 for k in range(10))])


# --- Toplanan ----------------------------------------------------------------------------------------------------------

@item(malzeme="ahsap", kutle=0.01, tasinir=True)
def balik_kraker(m):
    """Fırından yeni çıkmış balık kraker: kenarı kabarık, yüzü çatal delikleriyle çizilmiş. İki yanı aynıdır."""
    ust = [(-0.0325, 0.0000), (-0.0285, 0.0100), (-0.0180, 0.0165), (-0.0050, 0.0172), (0.0070, 0.0120), (0.0150, 0.0076), (0.0215, 0.0130), (0.0285, 0.0170), (0.0325, 0.0130), (0.0290, 0.0)]
    line = seyrelt(yuvarla((ust + [(x, -z) for x, z in ust[1:-1][::-1]])[::-1], 0.46, 3), 0.00016)
    kesit = [(0.0, 0.0), (-0.0003, 0.0034), (-0.0014, 0.0064), (-0.0028, 0.0079), (-0.0042, 0.0076), (-0.0054, 0.0068)]
    rows = [[(x, y, z) for x, z in kaydir(line, pay)] for pay, y in kesit[::-1] + [(p, -y) for p, y in kesit[1:]]]
    faces = orme(m, rows, "peynir", None, True, True)
    m._paint([f for f in faces if abs(f.calc_center_median().y) < 0.0052], "kruvasan")
    for s, on in ((1, Matrix()), (-1, turn("Z", 180))):
        yer = on @ move(0, -0.0066, 0)
        kubbe(m, (0.0029, 0.0005, 0.0032), "ekmek", yer @ move(-s * 0.0180, 0, 0.0052), 12, 1)
        for k in range(6):
            a = math.radians(-160 + 24 * k)
            kubbe(m, (0.0012, 0.0005, 0.0012), "ekmek", yer @ move(s * (-0.0150 + 0.0092 * math.cos(a)), 0, 0.0014 + 0.0092 * math.sin(a)), 8, 1)
        # Pul izleri ve tuz taneleri
        for x, z in ((-0.0020, 0.0078), (-0.0020, -0.0002), (-0.0020, -0.0082), (0.0048, 0.0038), (0.0048, -0.0042)):
            m.tube([(s * (x + 0.0030 * math.cos(a)), -0.0002, z + 0.0034 * math.sin(a)) for a in (math.radians(-70 + 35 * k) for k in range(5))], [0.0003, 0.0007, 0.0008, 0.0007, 0.0003], "kruvasan", sides=5, matrix=yer)
        for x, z, a in ((-0.0085, 0.0118, 50), (0.0118, 0.0004, 10), (0.0232, 0.0076, 35), (0.0236, -0.0082, 65), (-0.0080, -0.0128, 30), (-0.0075, 0.0032, 20)):
            m.box((0.0013, 0.0011, 0.0013), (0, 0, 0), "sut", radius=0, matrix=yer @ move(s * x, -0.0003, z) @ turn("Y", a) @ turn("X", 20))
    kati_hat(m, line, -0.0072, 0.0072, 0.0, turn("X", 90))


@item(malzeme="plastik", kutle=0.02)
def yildiz_para(m):
    """Havada dönen tombul yıldız: bir yüzü güler, öbür yüzü göz kırpar."""
    line = yildiz_cizgisi(0.1480, 0.64, pay=0.42, adim=4)
    yastik(m, line, 0.0500, "ordek", katlar=(1.0, 0.95, 0.82, 0.60, 0.30))
    m.tube([(x, 0, z) for x, z in line], 0.0058, "limonata", sides=8, closed=True)
    on_yuz = yastik_yuzu(line, 0.0500)
    for arka, ifade in ((False, "gulen"), (True, "kirpan")):
        yer = Matrix.Rotation(math.pi, 4, "Z") if arka else Matrix()

        def yuzey(x, z):
            spot, out = on_yuz(x, z)
            return yer @ spot, yer.to_3x3() @ out
        sar(m, lambda: surat(m, 0.0740, move(0, 0, 0.0010), ifade=ifade, yanak="seker"), yuzey, 0.0003)
        # Üst kolda ışıltı
        sar(m, lambda: kabart(m, [(-0.0050 + 0.0024 * math.cos(t), 0.0450 + 0.0066 * math.sin(t)) for t in (TAM * k / 10 for k in range(10))], 0.0006, "sut", turn("Y", 10), 1, 0.2), yuzey, 0.0002)
    kati_hat(m, yildiz_cizgisi(0.1480, 0.64, pay=0.42, adim=1), -0.0170, 0.0170, 0.0, turn("X", 90))


@item(malzeme="yumusak", kutle=0.004)
def misir_tanesi(m):
    """Patlamış mısır: bulut gibi boğum boğum, aralarından tereyağı sızar, altında kabuğunun kırıntısı durur."""
    m.ball(0.0112, (0.0010, -0.0010, -0.0012), "hardal", segments=10)
    for x, y, z, r in ((-0.0100, -0.0020, 0.0052, 0.0100), (0.0092, -0.0034, 0.0064, 0.0094), (0.0062, 0.0092, -0.0008, 0.0096), (-0.0070, 0.0084, -0.0044, 0.0088), (-0.0022, 0.0030, 0.0134, 0.0084),
                       (-0.0176, 0.0034, 0.0000, 0.0056), (0.0166, 0.0040, 0.0040, 0.0058), (-0.0076, -0.0106, -0.0010, 0.0064), (0.0112, -0.0066, -0.0062, 0.0060)):
        m.ball(r, (x, y, z), "krema", segments=10)
    m.ball(1.0, (0.0014, -0.0016, -0.0142), "kruvasan", scale=(0.0064, 0.0056, 0.0046), segments=10)
    kati_elips(m, (0, 0, 0), (0.0200, 0.0200, 0.0200), 10)


# --- Yarış ve süs ------------------------------------------------------------------------------------------------------

@item(malzeme="ahsap", kutle=0.05)
def bayrak(m):
    """Yarış bayrağı: pati biçimli ağırlığın üstünde, rüzgârda dalgalanan kalpli flama."""
    pati = seyrelt(birlesik_cizgi([(0, 0.006, 0.0330), (-0.0300, -0.0170, 0.0135), (-0.0108, -0.0310, 0.0142), (0.0108, -0.0310, 0.0142), (0.0300, -0.0170, 0.0135)], 120), 0.0004)
    katla(m, pati, pahli(0.0, 0.0220, 0.0040, 0.0110, 3), "sut")
    for x, y, r in ((-0.0300, -0.0170, 0.0076), (-0.0108, -0.0325, 0.0080), (0.0108, -0.0325, 0.0080), (0.0300, -0.0170, 0.0076)):
        kubbe(m, (r, 0.0030, r * 1.12), "seker", move(x, y, 0.0212) @ turn("Z", -math.degrees(math.atan2(x, 0.030)) * -0.6) @ YUKARI, 14, 2)
    m.lathe([(0.0165, 0.0216), (0.0160, 0.0244), (0.0125, 0.0262), (0.0085, 0.0270), (0.0070, 0.0300), (0.0, 0.0300)], "seker", segments=20, matrix=move(0, 0.006, 0))
    direk = move(0, 0.006, 0)
    m.tube([(0, 0, 0.024), (0, 0, 0.190)], 0.0040, "ahsap_acik", sides=10, matrix=direk)
    m.ball(0.0076, (0, 0, 0.1924), "ordek", segments=14, matrix=direk)

    # Flama: direğe geçen kılıf, uca doğru artan dalga
    alt, ust, uzun = 0.1040, 0.1820, 0.1240

    def dalga(x):
        t = max(x / uzun, 0.0)
        return 0.0150 * t ** 0.7 * math.sin(6.6 * t + 0.2)

    def yer(x, h, pay=0.0):
        """h alt kenarda 0, üst kenarda 1."""
        t = min(x / uzun, 1.0)
        orta = (alt + ust) / 2 - 0.004 * t
        slope = (dalga(x + 0.001) - dalga(x - 0.001)) / 0.002
        out = Vector((slope, -1.0, 0.0)).normalized()
        return Vector((x, dalga(x), orta + (h - 0.5) * (ust - alt) * (1 - 0.94 * t ** 1.12))) + out * pay, out
    steps = [uzun * k / 12 for k in range(13)]
    rows = [[yer(x, h, 0.0012)[0] for h in (0.0, 0.5, 1.0)] + [yer(x, h, -0.0012)[0] for h in (1.0, 0.5, 0.0)] for x in steps]
    orme(m, rows, "renkli_mat", direk, True, True)
    for h in (0.0, 1.0):
        m.tube([yer(x, h)[0] for x in steps], [0.0024] * 12 + [0.0021], "sut", sides=7, matrix=direk)
    m.ball(0.0052, yer(uzun, 0.5)[0], "sut", segments=12, matrix=direk)
    m.lathe([(0.0042, alt - 0.003), (0.0064, alt - 0.002, 0.001), (0.0066, ust + 0.002, 0.001), (0.0042, ust + 0.003)], "renkli_mat", segments=12, matrix=direk)
    for x, en in ((0.0270, 0.0330), (0.0580, 0.0250), (0.0840, 0.0165)):
        for yon in (1, -1):
            def yuzey(u, v):
                spot, out = yer(x + yon * u, 0.5)
                return direk @ (spot + out * yon * 0.0014 + Vector((0, 0, v))), out * yon
            sar(m, lambda: kabart(m, kalp_cizgisi(en, 20), 0.0011, "sut", kat=1, daralma=0.14), yuzey)
    kati_hat(m, pati, 0.0, 0.0220)
    m.hull_rings([(0.0125, 0.0200), (0.0070, 0.0300), (0.0070, 0.1960), (0.0040, 0.2000)], sides=8, center=(0, 0.006))


@item(malzeme="cam", kutle=0.05)
def oje(m):
    """Kedi kapaklı oje şişesi; camın içindeki oje yerleşimde renklenir."""
    dis = curve([(0.0150, 0.0), (0.0205, 0.0022), (0.0238, 0.0100), (0.0232, 0.0200), (0.0180, 0.0300), (0.0112, 0.0360), (0.0084, 0.0420)], 2)
    m.lathe([(0.0, 0.0)] + dis, "cam_seffaf", segments=28)
    ic = curve([(0.0130, 0.0038), (0.0186, 0.0056), (0.0213, 0.0115), (0.0209, 0.0190), (0.0172, 0.0268)], 2)
    m.lathe([(0.0, 0.0038)] + ic + [(0.0, 0.0268)], "renkli", segments=26)
    # Kapak: uyuyan kedi
    m.lathe([(0.0, 0.0395), (0.0128, 0.0395, 0.002), (0.0140, 0.0425), (0.0140, 0.0455), (0.0118, 0.0470), (0.0, 0.0470)], "seker", segments=22)
    kafa, yari = (0, 0, 0.0565), (0.0150, 0.0138, 0.0122)
    m.ball(1.0, kafa, "sut", scale=yari, segments=22)
    for s in (-1, 1):
        kulakcik(m, 0.0115, 0.0120, "sut", "seker", move(s * 0.0082, 0, 0.0650) @ turn("Y", s * 20))
    sar(m, lambda: surat(m, 0.0225, move(0, 0, -0.0012), ifade="uykulu", yanak="seker", kabarik=1.2), kure_yuzu(kafa, yari), 0.0002)
    # Camın üstünde kabartma pati
    sar(m, lambda: patik(m, 0.0190, 0.0012, "sut"), donel_yuz(dis, 0, 0.0195))
    m.hull_rings([(0.0165, 0.0), (0.0236, 0.0080), (0.0236, 0.0230), (0.0140, 0.0370)], sides=12)
    m.hull_rings([(0.0140, 0.0370), (0.0150, 0.0560), (0.0090, 0.0680)], sides=10)


# --- İkiye bölünen meyveler ---------------------------------------------------------------------------------------------

@item(malzeme="yumusak", kutle=0.03)
def karpuz_yari(m):
    """Yarım karpuz; çekirdekleri kalp biçiminde dizili."""
    profil = daire_profili(0.0850, 0.1700, 20)
    yarim_doner(m, profil, "yaprak_acik", 14)
    for k in range(5):
        orta = math.radians(108 + 36 * k)
        rows = []
        for i in range(17):
            lat = math.radians(-82 + 164 * i / 16)
            size = (0.165 + 0.050 * math.sin(i * 2.3 + k)) * math.cos(lat) ** 0.35
            shift = 0.045 * math.sin(i * 1.7 + 2 * k)
            # Şeridin iki kenarı kabuğun içine dalar, ortası ondan bir milimetreden çok kabarır
            rows.append([(r * math.cos(lat) * math.cos(a), r * math.cos(lat) * math.sin(a), r * math.sin(lat)) for r, a in ((r, orta + shift + size * t) for t, r in ((-0.50, 0.0836), (-0.42, 0.0864), (0.0, 0.0867), (0.42, 0.0864), (0.50, 0.0836)))])
        orme_acik(m, rows, "yaprak")
    yuz = kesik_yuz(m, profil, [(0.0032, "yaprak_acik"), (0.0105, "beyaz"), (0, "elma")], 0.0045, kat=3, pay=0.020)
    for k in range(12):
        x, z = kalp_cizgisi(0.0800, 48)[k * 4]
        cekirdek(m, x * 1.04, z - 0.001, 0.0150, "goz_siyah", yuz, math.degrees(math.atan2(-x, z + 0.004)) + 180, 0.0024)
    parilti(m, -0.0560, 0.0320, 0.0062, 0.0200, -30, yuz, "beyaz")
    parilti(m, -0.0645, 0.0100, 0.0050, 0.0070, -10, yuz, "beyaz")
    # Sap tam ortadan çıkar: iki yarı birleşince kökü tek görünür, iki kıvrımı iki yana açılır
    m.tube(curve([(0, 0, 0.0842), (-0.0012, 0, 0.0925), (-0.0092, 0.0018, 0.0975), (-0.0150, 0.0050, 0.0912)], 3), [0.0044, 0.0037, 0.0033, 0.0030, 0.0028, 0.0026, 0.0024, 0.0022, 0.0020, 0.0016], "yaprak", sides=8)
    kati_yarim(m, profil[::3] + profil[-1:], 0.0045)


@item(malzeme="yumusak", kutle=0.03)
def portakal_yari(m):
    """Yarım portakal: on sulu dilim, arkasında yıldız biçimli sapı."""
    profil = daire_profili(0.0475, 0.0940, 18)
    yarim_doner(m, profil, "turuncu", 14)
    yuz = kesik_yuz(m, profil, [(0.0021, "turuncu"), (0, "sut")], 0.0025, kat=2, pay=0.010)
    dilimler(m, profil, 10, "turuncu", 0.0044, -0.0030, 0.0018, yuz, ilk=math.radians(18))
    for x, z, en, boy, egim in ((-0.0250, 0.0190, 0.0030, 0.0088, 52), (-0.0110, 0.0320, 0.0030, 0.0080, 18), (-0.0335, 0.0060, 0.0024, 0.0034, 80)):
        parilti(m, x, z, en, boy, egim, lambda u, v: (yuz(u, v)[0] + Vector((0.0025, 0, 0)), yuz(u, v)[1]))
    kabart(m, yildiz_cizgisi(0.0190, 0.45, adim=2), 0.0024, "yaprak", yapistir((-0.0470, 0, 0), (-1, 0, 0)), 2, 0.40, (0, 0))
    kati_yarim(m, profil[::3], 0.0040)


@item(malzeme="yumusak", kutle=0.03)
def limon_yari(m):
    """Yarım limon: iki ucu memeli, içi sekiz dilim."""
    half = curve([(0.0, -0.0500), (0.0052, -0.0484), (0.0098, -0.0428), (0.0220, -0.0335), (0.0338, -0.0180), (0.0375, 0.0)], 3)
    profil = [(max(r, 0.0), z) for r, z in half] + [(max(r, 0.0), -z) for r, z in half[::-1][1:]]
    yarim_doner(m, profil, "ordek", 14)
    yuz = kesik_yuz(m, profil, [(0.0019, "ordek"), (0, "sut")], 0.0025, kat=2, pay=0.009)
    ic = daire_profili(0.0375, 0.0850, 16)
    dilimler(m, ic, 8, "limonata", 0.0042, -0.0026, 0.0018, yuz, ilk=math.radians(22.5))
    for x, z, en, boy, egim in ((-0.0205, 0.0150, 0.0028, 0.0078, 50), (-0.0260, 0.0040, 0.0022, 0.0032, 80)):
        parilti(m, x, z, en, boy, egim, lambda u, v: (yuz(u, v)[0] + Vector((0.0025, 0, 0)), yuz(u, v)[1]))
    kati_yarim(m, profil[::3], 0.0040)


@item(malzeme="yumusak", kutle=0.03)
def cilek_yari(m):
    """Yarım çilek: içi beyaza dönen pembe, ortasında kalp."""
    profil = [(max(r, 0.0), z) for r, z in curve([(0.0, -0.0375), (0.0110, -0.0338), (0.0225, -0.0160), (0.0318, 0.0070), (0.0300, 0.0215), (0.0170, 0.0285), (0.0, 0.0285)], 3)]
    yarim_doner(m, profil, "cilek", 14)
    orta = (0.0, 0.0030)
    yuz = kesik_yuz(m, profil, [(0.0030, "cilek"), (0, "seker")], 0.0028, orta, kat=2, pay=0.010)
    uzak = kenar_uzakligi(kesik_cizgi(profil), orta)
    for k in range(14):
        a = math.radians(90 + 360 * (k + 0.5) / 14)
        c, s, far = math.cos(a), math.sin(a), uzak(a)
        sar(m, lambda: m.tube([(orta[0] + c * r, -0.0003, orta[1] + s * r) for r in (far * 0.45, far * 0.62, far * 0.80)], [0.0007, 0.0011, 0.0004], "pudra", sides=4), yuz)
    sar(m, lambda: kabart(m, [(x, orta[1] + z) for x, z in kalp_cizgisi(0.0370, 26)], 0.0010, "pudra", kat=1, daralma=0.12), yuz, 0.0002)
    sar(m, lambda: kabart(m, [(x, orta[1] + z) for x, z in kalp_cizgisi(0.0245, 24)], 0.0024, "sut", kat=2, daralma=0.40), yuz, 0.0002)
    for z, r, count in ((-0.0225, 0.0178, 3), (-0.0100, 0.0252, 4), (0.0030, 0.0304, 5), (0.0150, 0.0317, 4)):
        for k in range(count):
            a = math.pi * (0.5 + (k + 0.5) / count)
            out = Vector((math.cos(a), math.sin(a), 0.30 if z > 0.010 else -0.42))
            kubbe(m, (0.0014, 0.0011, 0.0022), "sut", yapistir((r * math.cos(a), r * math.sin(a), z), out), 7, 2)
    # Yapraklar kabuğun üstüne taşar; sap tam ortadadır, iki yarı birleşince tek görünür
    for k in range(5):
        a = 90 + 180 * (k + 0.5) / 5
        rows = [[(0.0034 * x, 0.0014 * h - 0.0020, 0.0) for x, h in ((-1, 0), (0, -1), (1, 0), (0, 1))]]
        for t, en, sark in ((0.35, 0.0064, 0.0), (0.68, 0.0056, 0.0022)):
            rows.append([(en * x, -0.0265 * t, 0.0022 - sark * 1.4 + 0.0012 * h) for x, h in ((-1, -0.6), (0, 1.0), (1, -0.6), (0, -0.5))])
        orme(m, rows + [[(0, -0.0285, -0.0036)]], "yaprak_acik", move(-0.0012, 0, 0.0290) @ turn("Z", a + 90), True)
    m.tube([(0, 0, z) for z in (0.0284, 0.0312, 0.0345, 0.0375, 0.0405)], [0.0032, 0.0026, 0.0022, 0.0024, 0.0030], "yaprak_acik", sides=8)
    kati_yarim(m, profil[::3], 0.0040)


@item(malzeme="yumusak", kutle=0.03)
def elma_yari(m):
    """Yarım elma: çekirdek yuvası kalp biçiminde."""
    profil = [(max(r, 0.0), z) for r, z in curve([(0.0, -0.0375), (0.0090, -0.0405), (0.0200, -0.0420), (0.0355, -0.0285), (0.0465, -0.0020), (0.0458, 0.0200), (0.0350, 0.0372), (0.0205, 0.0408), (0.0085, 0.0355), (0.0, 0.0318)], 2)]
    yarim_doner(m, profil, "elma", 16)
    orta = (0.0, -0.0010)
    yuz = kesik_yuz(m, profil, [(0.0023, "elma"), (0, "krem")], 0.0030, orta, kat=3, pay=0.011)
    sar(m, lambda: kabart(m, [(x, z - 0.0030) for x, z in kalp_cizgisi(0.0360, 30)], 0.0007, "limonata", kat=1, daralma=0.08), yuz, 0.0002)
    sar(m, lambda: kabart(m, [(x, z - 0.0026) for x, z in kalp_cizgisi(0.0290, 30)], 0.0012, "krem", kat=1, daralma=0.08), yuz, 0.0002)
    for s in (-1, 1):
        cekirdek(m, s * 0.0056, -0.0010, 0.0122, "cikolata", yuz, s * 14, 0.0028)
    # Sap tam ortadadır: iki yarı birleşince tek sap, iki yaprak olur
    m.tube([(0, 0, z) for z in (0.0316, 0.0365, 0.0420, 0.0475, 0.0530)], [0.0024, 0.0021, 0.0022, 0.0026, 0.0033], "cikolata", sides=8)
    yaprak = yuvarla([(0.0, -0.0015), (0.0110, -0.0088), (0.0280, 0.0), (0.0110, 0.0088), (0.0, 0.0015)], 0.40, 2)
    iki_yuzlu(m, yaprak, 0.0036, "yaprak_acik", move(-0.0012, 0.0010, 0.0430) @ turn("Z", 125) @ turn("Y", -24), 2, 0.40)
    kati_yarim(m, profil[::3], 0.0040)


# --- Fırın ve eğlence ----------------------------------------------------------------------------------------------------

@item(malzeme="ahsap", kutle=0.03, yenir=True)
def kurabiye_kedi(m):
    """Kedi başı kurabiye; başlangıç noktası yüzün ortasıdır. Oradaki 5 cm'lik düz yer pati izi için boştur."""
    kulak = [[(s * x, z) for x, z in ((0.0130, 0.0380), (0.0505, 0.0110), (0.0470, 0.0560), (0.0440, 0.0590), (0.0400, 0.0585))][::s] for s in (-1, 1)]
    line = birlesik_cizgi([[(0.0545 * math.cos(t), 0.0455 * math.sin(t)) for t in (TAM * k / 48 for k in range(48))]] + kulak, 144)
    line = seyrelt(yuvarla(seyrelt(line, 0.0009), 0.40, 2), 0.0002)
    kesit = [(-0.0032, 0.0), (-0.0004, 0.0030), (0.0, 0.0075), (-0.0009, 0.0130), (-0.0028, 0.0168), (-0.0048, 0.0180), (-0.0070, 0.0173), (-0.0088, 0.0160), (-0.0096, 0.0156)]
    faces = katla(m, line, kesit, "hamur")
    m._paint([f for f in faces if f.calc_center_median().z < 0.0110], "kruvasan")
    for s in (-1, 1):
        # Damla çikolata göz, şekerleme yanak ve kulak içi
        on = move(s * 0.0335, 0.0060, 0.0154)
        m.lathe([(0.0, 0.0), (0.0062, 0.0), (0.0068, 0.0012), (0.0060, 0.0034), (0.0036, 0.0054), (0.0014, 0.0070), (0.0, 0.0078)], "cikolata", segments=14, matrix=on @ turn("X", 12))
        kubbe(m, (0.0016, 0.0008, 0.0016), "sut", on @ turn("X", 12) @ yapistir((-0.0026, -0.0004, 0.0059), (-0.50, -0.15, 0.85), (0, 1, 0)), 10, 2)
        kubbe(m, (0.0054, 0.0016, 0.0034), "seker", move(s * 0.0360, -0.0105, 0.0154) @ YUKARI, 14, 2)
        kabart(m, yuvarla([(s * 0.0285, 0.0395), (s * 0.0455, 0.0300), (s * 0.0430, 0.0520)][::s], 0.30, 2), 0.0022, "seker", move(0, 0, 0.0160) @ YUKARI, 2, 0.30)
        m.tube([(s * (0.0036 - 0.0036 * math.cos(a)), -0.0308 - 0.0036 * math.sin(a), 0.0160) for a in (math.pi * k / 9 for k in range(10))], 0.0012, "cikolata", sides=6)
    m.hull([(x, y, z) for x, y in seyrelt(line, 0.002) for z in (0.0, 0.0180)])


@item(malzeme="plastik", kutle=0.03)
def balon_hayvan(m):
    """Sosis balondan bükülmüş kedi; burnu balonun düğümüdür, kuyruğu kıvrık."""
    def bogum(path, r, uclar=(True, True), sides=14):
        """Balonun iki büküm arası: uçları sıkılmış (True) ya da yuvarlak kıvrılmış (False) sosis."""
        line = [Vector(p) for p in path]
        far = [0.0]
        for a, b in zip(line, line[1:]):
            far.append(far[-1] + (b - a).length)
        spots, sizes = [], []
        for t in (0.0, 0.03, 0.09, 0.19, 0.34, 0.5, 0.66, 0.81, 0.91, 0.97, 1.0):
            s = t * far[-1]
            i = next(k for k in range(1, len(far)) if far[k] >= s - 1e-9)
            spots.append(line[i - 1].lerp(line[i], (s - far[i - 1]) / (far[i] - far[i - 1])))
            u = min(t, 1 - t) * far[-1] / r
            pinched = uclar[0] if t < 0.5 else uclar[1]
            size = math.sqrt(max(1 - max(1 - u, 0.0) ** 2, 0.0))
            sizes.append(r * max(size, 0.20 if pinched else 0.02))
        m.tube(spots, sizes, "renkli", sides=sides)
    omuz, sirt = Vector((0, -0.038, 0.086)), Vector((0, 0.058, 0.086))
    bogum([omuz, (0, 0.010, 0.089), sirt], 0.0255, sides=16)
    for s in (-1, 1):
        bogum([omuz, (s * 0.0150, -0.0440, 0.060), (s * 0.0205, -0.0470, 0.0)], 0.0178, (True, False))
        bogum([sirt, (s * 0.0150, 0.0620, 0.060), (s * 0.0205, 0.0660, 0.0)], 0.0178, (True, False))
    bogum([omuz, (0, -0.0480, 0.108), (0, -0.0540, 0.134)], 0.0165)
    kafa, yari = Vector((0, -0.0640, 0.1660)), (0.0430, 0.0370, 0.0360)
    m.ball(1.0, kafa, "renkli", scale=yari, segments=24)
    for s in (-1, 1):
        # Kulak: dibi bükülü, ucu sivri küçük balon
        path = [(s * 0.0210, -0.062, 0.1930), (s * 0.0250, -0.062, 0.2030), (s * 0.0290, -0.062, 0.2140), (s * 0.0322, -0.062, 0.2250)]
        m.tube(curve(path, 3), [0.0060, 0.0110, 0.0142, 0.0152, 0.0146, 0.0130, 0.0106, 0.0078, 0.0046, 0.0014], "renkli", sides=12)
        m.ball(1.0, (s * 0.0108, -0.0985, 0.1545), "renkli", scale=(0.0125, 0.0105, 0.0100), segments=14)
    yuz = kure_yuzu(kafa, yari)

    def ciz():
        for s in (-1, 1):
            kubbe(m, (0.0066, 0.0022, 0.0086), "goz_siyah", move(s * 0.0185, 0, 0.0040), 16, 3)
            kubbe(m, (0.0026, 0.0015, 0.0030), "sut", move(s * 0.0185, 0, 0.0040), 10, 2, (-0.0018, -0.0013, 0.0033))
            kubbe(m, (0.0013, 0.0011, 0.0014), "sut", move(s * 0.0185, 0, 0.0040), 8, 2, (0.0023, -0.0014, -0.0035))
            kubbe(m, (0.0062, 0.0010, 0.0038), "seker", move(s * 0.0310, 0, -0.0070), 12, 2)
        kabart(m, [(-0.0220 + 0.0030 * math.cos(t) - 0.0010 * math.sin(t), 0.0225 + 0.0062 * math.sin(t) + 0.0010 * math.cos(t)) for t in (TAM * k / 12 for k in range(12))], 0.0005, "sut", turn("Y", 24), 1, 0.2)
    sar(m, ciz, yuz, 0.0003)
    # Burun: balonun bağlandığı düğüm
    burun = move(0, -0.1080, 0.1630) @ turn("X", 90)
    m.lathe([(0.0, -0.010), (0.0040, -0.008), (0.0042, -0.002), (0.0024, 0.0006), (0.0052, 0.0036), (0.0060, 0.0050), (0.0030, 0.0046), (0.0, 0.0030)], "seker", segments=12, matrix=burun)
    # Kuyruk: arkadan kalkıp öne kıvrılır, ucu sönük kalmıştır
    path = curve([(0, 0.0580, 0.0860), (0, 0.0820, 0.0920), (0, 0.1060, 0.1160), (0, 0.1100, 0.1480), (0, 0.0920, 0.1720), (0, 0.0680, 0.1680), (0, 0.0610, 0.1480), (0, 0.0720, 0.1360), (0, 0.0830, 0.1420)], 3)
    count = len(path) - 1
    m.tube(path, [0.0036, 0.0088, 0.0112] + [0.0122] * (count - 7) + [0.0118, 0.0104, 0.0070, 0.0042, 0.0024], "renkli", sides=12)
    # Işık çizgileri
    for y0, y1, x, z, r in ((-0.0120, 0.0300, -0.0120, 0.1085, 0.0020),):
        m.tube([(x, y0, z), (x, (y0 + y1) / 2, z + 0.0010), (x, y1, z)], [0.0008, r, 0.0008], "sut", sides=6, flat=0.45, wide=(1, 0, 0.5))
    fiyonkcuk(m, 0.0440, "sut", move(0, -0.0690, 0.1210) @ turn("X", -8))
    kati_elips(m, kafa, yari, 12)
    m.hull([(x, y, z) for x in (-0.018, 0.018) for y in (-0.038, 0.058) for z in (0.064, 0.112)])
    for y in (-0.0455, 0.0645):
        m.hull([(s * x, y + d, z) for s in (-1, 1) for d in (-0.013, 0.013) for x, z in ((0.036, 0.004), (0.028, 0.066))])


@item(malzeme="metal", kutle=0.05)
def madalya(m):
    """Pembe minesinin ortasında altın pati duran madalya; çizgili kurdelesinin dibinde fiyonk, arkasında kalp."""
    pul = move(0, 0, -0.0245)
    tarak = birlesik_cizgi([(0.0300 * math.cos(TAM * k / 14), 0.0300 * math.sin(TAM * k / 14), 0.0066) for k in range(14)] + [(0, 0, 0.0310)], 84)
    iki_yuzlu(m, tarak, 0.0090, "ordek", pul, 3, 0.10)
    for yon in (Matrix(), turn("Z", 180)):
        on = pul @ yon @ move(0, -0.0044, 0)
        kabart(m, daire(0.0258, 32), 0.0006, "seker", on, 1, 0.02)
        m.tube([on @ Vector((x, 0, z)) for x, z in daire(0.0262, 32)], 0.0018, "pirinc", sides=6, closed=True)
    patik(m, 0.0390, 0.0034, "ordek", pul @ move(0, -0.0048, 0.0010))
    kabart(m, kalp_cizgisi(0.0310, 28), 0.0034, "ordek", pul @ turn("Z", 180) @ move(0, -0.0048, 0), 2, 0.40)
    # Kurdele: çapraz iki kol, ortaları beyaz çizgili
    for s, y in ((-1, 0.0012), (1, -0.0012)):
        for en, kalin, paint in ((0.0180, 0.0016, "seker"), (0.0060, 0.0028, "sut")):
            alt, ust = Vector((-s * 0.0010, 0.0100)), Vector((s * 0.0190, 0.0600))
            yan = Vector((1.0, 0.0)) * en / 2
            m.prism([tuple(p) for p in (alt - yan, alt + yan, ust + yan, ust - yan)], -kalin / 2, kalin / 2, paint, radius=0.0005, steps=1, matrix=move(0, y, 0) @ turn("X", 90))
    for yon in (Matrix(), turn("Z", 180)):
        fiyonkcuk(m, 0.0440, "seker", yon @ move(0, -0.0030, 0.0130), "sut", False)
    m.hull([pul @ Vector((x, y, z)) for x, z in daire(0.0360, 12) for y in (-0.0060, 0.0060)] + [(x, y, 0.0600) for x in (-0.0270, 0.0270) for y in (-0.0025, 0.0025)])


# --- Duvardakiler: uğur böceği ve guguklu saat ------------------------------------------------------------------------

def ugur_sirti(orta, yari):
    """Uğur böceğinin sırtı, tepeden bakılınca: çizimin sağı -X'e, yukarısı başına (-Y) düşer. (x, z) -> (nokta, dışa yön)"""
    (cx, cy, cz), (a, b, c) = orta, yari

    def yuzey(x, z):
        share = max(1 - (x / a) ** 2 - (z / b) ** 2, 0.02)
        spot = Vector((cx - x, cy - z, cz + c * share ** 0.5))
        return spot, Vector(((spot.x - cx) / a ** 2, (spot.y - cy) / b ** 2, (spot.z - cz) / c ** 2)).normalized()
    return yuzey


@item(malzeme="plastik", kutle=0.01)
def ugur_bocegi(m):
    """Tombul uğur böceği, kanat kapakları olmadan (ugur_kanadi). Yere değil duvara basar; yüzü tepeden de görünsün diye yukarı bakar."""
    m.ball(1.0, (0, 0.006, 0.0125), "goz_siyah", scale=(0.0300, 0.0370, 0.0150), segments=20)
    m.ball(1.0, (0, 0.006, 0.0150), "goz_siyah", scale=(0.0270, 0.0330, 0.0170), segments=20)
    for s in (-1, 1):
        for y, out in ((-0.0140, 14), (0.0070, 0), (0.0270, -18)):
            m.ball(1.0, (s * 0.0315, y, 0.0050), "goz_siyah", scale=(0.0080, 0.0048, 0.0046), segments=8, matrix=turn("Z", s * out, (s * 0.0315, y, 0)))
    # Baş: koyu başlığın içinde açık renk yüz
    bas = move(0, -0.0330, 0.0190) @ turn("X", -46)
    m.ball(1.0, (0, 0, 0), "goz_siyah", scale=(0.0225, 0.0195, 0.0195), segments=20, matrix=bas)
    kubbe(m, (0.0186, 0.0060, 0.0158), "vanilya", bas @ move(0, -0.0158, -0.0010), 20, 3)
    yuz = bas @ move(0, -0.0158, -0.0010)
    sar(m, lambda: surat(m, 0.0330, move(0, 0, 0.0004), ifade="gulen", yanak="seker"), kure_yuzu((0, 0, 0), (0.0190, 0.0064, 0.0162), yuz), 0.0001)
    for s in (-1, 1):
        m.tube(curve([(s * 0.0080, -0.0020, 0.0160), (s * 0.0125, -0.0060, 0.0270), (s * 0.0170, -0.0120, 0.0310)], 3), 0.0013, "goz_siyah", sides=6, matrix=bas)
        m.ball(0.0040, (s * 0.0176, -0.0128, 0.0316), "seker", segments=10, matrix=bas)
    kati_elips(m, (0, 0, 0.018), (0.032, 0.046, 0.018), 10)


@item(malzeme="plastik", kutle=0.01)
def ugur_kanadi(m):
    """Uğur böceğinin +X yanındaki kanat kapağı, kalp benekli. Başlangıç noktası menteşesi: başın arkası, sırtın ortası."""
    mentese, orta, yari = Vector((0.0015, -0.0190, 0.0330)), (0.0, 0.0085, 0.0070), (0.0345, 0.0385, 0.0330)
    arka = -mentese
    yuzey = ugur_sirti(orta, yari)

    def nokta(boyu, eni, icerde):
        """boyu 0 önde, 1 arkada; eni 0 sırt çizgisinde, 1 kenarda."""
        a, b = math.pi * (0.06 + 0.94 * boyu), math.pi / 2 * eni
        k = 1.0 - 0.055 * icerde
        return Vector((orta[0] + 0.0007 + yari[0] * k * math.sin(a) * math.sin(b), orta[1] - yari[1] * k * math.cos(a), orta[2] + yari[2] * k * math.sin(a) * math.cos(b) - 0.0004 * icerde))
    en, boy = 9, 16
    halkalar = []
    for i in range(boy + 1):
        dis = [nokta(i / boy, j / en, 0) for j in range(en + 1)]
        ic = [nokta(i / boy, j / en, 1) for j in range(en, -1, -1)]
        halkalar.append([p + arka for p in dis + ic])
    orme(m, halkalar, "renkli", None, True, True)
    for x, z, size, angle in ((-0.0115, 0.0130, 0.0125, 8), (-0.0205, -0.0060, 0.0125, 14), (-0.0090, -0.0200, 0.0120, -6)):
        sar(m, lambda: kalpcik(m, size, 0.0009, "goz_siyah", move(x, 0, z) @ turn("Y", angle), 20), lambda u, v: (yuzey(u, v)[0] + arka, yuzey(u, v)[1]), 0.0001)
    kati_elips(m, (0.015, 0.026, -0.010), (0.012, 0.022, 0.010), 8)


SAAT_ONU = -0.1165
"""Guguklu saatin ön yüzü; kuşun deliği ve kadranı bunun üstündedir."""
GUGUK_DELIGI = 0.0760


@item(malzeme="ahsap", katman="sabit")
def guguklu_saat(m):
    """Pasta evi gibi guguklu saat. Sırtı y = 0'da duvara yaslanır; kapağı, kuşu ve sarkacı ayrı modellerdir."""
    sisman(m, (0.2700, 0.1080, 0.3000), (0, -0.0600, 0.0), "renkli", 0.0420, (0.003, 0.0, 0.003), ara=3, yay=4)
    # Çatının altındaki üçgen duvar
    plaka(m, yuvarla([(-0.1240, 0.1000), (0.1240, 0.1000), (0.0, 0.2260)], 0.2, 3), -0.1120, -0.0080, "renkli", yuvarlak=0.0120)
    # Krema çatı: iki yana inen tombul dilimler, alt kenarında damlalar, üstünde şekerler
    tepe, uc = Vector((0.0, 0.2450)), Vector((0.1850, 0.0830))
    egim, boy = math.degrees(math.atan2(tepe.y - uc.y, uc.x)), (uc - tepe).length
    for s in (-1, 1):
        yer = move(s * uc.x / 2, 0, (tepe.y + uc.y) / 2) @ turn("Y", s * egim)
        plaka(m, yuvar(boy + 0.0520, 0.0520, 0.0250, 5), -0.1420 - 0.0004 * s, -0.0020, "seker", yer, yuvarlak=0.0160, kat=3)
        for k in range(7):
            x = s * (boy / 2 - 0.0060 - (boy - 0.0220) * k / 6.6)
            r = 0.0150 if k % 2 else 0.0120
            m.ball(1.0, (x, -0.1330, -0.0240), "sut", scale=(r, 0.0110, r * (1.45 if k % 2 else 1.05)), segments=10, matrix=yer)
        for x, z, name, angle in ((-0.0700, 0.0060, "bebek_mavi", 30), (-0.0160, -0.0040, "limonata", -25), (0.0340, 0.0080, "nane", 65), (0.0800, 0.0, "limonata" if s < 0 else "bebek_mavi", 10)):
            m.tube([(-0.0060, 0, 0), (0.0060, 0, 0)], 0.0030, name, sides=6, matrix=yer @ move(s * x, -0.1432, z) @ turn("Y", angle))
        dolgun_cicek(m, 0.0260, "limonata" if s < 0 else "bebek_mavi", "sut", move(s * 0.1740, -0.1500, 0.0920) @ turn("Y", s * 12))
    kalpcik(m, 0.0640, 0.0170, "cilek", move(0, -0.1420, 0.2560), 30)
    # Kuşun deliği ve çevresindeki halka
    delik = move(0, SAAT_ONU, GUGUK_DELIGI)
    kabart(m, oval(0.0470, 0.0470, 30), 0.0010, "kakao", delik, 1, 0.02)
    m.tube([(0.0500 * math.cos(a), -0.0020, 0.0500 * math.sin(a)) for a in (TAM * k / 32 for k in range(32))], 0.0078, "sut", sides=8, closed=True, matrix=delik)
    # Papatya kadran: yüzü gülüyor, akrebi yelkovanı burnundan çıkıyor
    kadran = move(0, SAAT_ONU + 0.0010, -0.0640)
    kabart(m, cicek_cizgisi(0.1640, 10, 80), 0.0080, "sut", kadran, 2, 0.22)
    kabart(m, oval(0.0540, 0.0540, 32), 0.0060, "limonata", kadran @ move(0, -0.0074, 0), 2, 0.10)
    on = kadran @ move(0, -0.0134, 0)
    surat(m, 0.0800, on @ move(0, 0, -0.0060), ifade="mutlu", yanak="seker", kabarik=0.6)
    for k in range(4):
        a = math.pi / 2 * k
        kalpcik(m, 0.0135, 0.0018, "seker", on @ move(0.0445 * math.sin(a), 0, 0.0445 * math.cos(a)), 14)
    for angle, length, wide in ((-52, 0.0250, 0.0058), (40, 0.0360, 0.0044)):
        plaka(m, yuvarla([(-wide / 2, 0.0), (wide / 2, 0.0), (wide * 0.7, length * 0.7), (0, length), (-wide * 0.7, length * 0.7)], 0.3, 2), -0.0012, 0.0008, "seker", on @ move(0, -0.0040, 0.0030) @ turn("Y", angle), yuvarlak=0.0006, kat=1)
    kalpcik(m, 0.0110, 0.0030, "cilek", on @ move(0, -0.0046, 0.0020), 16)
    # İki yandan zincirle sarkan çilekler
    for s, low in ((-1, -0.2550), (1, -0.2250)):
        zincir = [(s * 0.0800, -0.0600, -0.1420 - 0.0115 * k) for k in range(round((-0.1420 - low - 0.0220) / 0.0115) + 1)]
        for k, (x, y, z) in enumerate(zincir):
            m.ball(1.0, (x, y, z), "ordek", scale=(0.0040, 0.0040, 0.0064), segments=8)
        cilek(m, 0.0460, move(s * 0.0800, -0.0600, low))
    m.hull_box((0.2760, 0.1150, 0.3100), (0, -0.0575, 0))
    m.hull_box((0.3600, 0.1440, 0.0900), (0, -0.0730, 0.1250))
    m.hull_box((0.1700, 0.1440, 0.0900), (0, -0.0730, 0.2150))


@item(malzeme="ahsap", kutle=0.02)
def guguk_kapagi(m):
    """Kuşun deliğinin kapağı. Başlangıç noktası soldaki menteşesi; kalp biçimli minik penceresi vardır."""
    plaka(m, oval(0.0470, 0.0470, 32, 0.0470, 0.0), -0.0100, 0.0, "seker", yuvarlak=0.0040, kat=2)
    kalpcik(m, 0.0400, 0.0040, "sut", move(0.0470, -0.0098, 0.0), 26)
    for z in (-0.0200, 0.0200):
        m.ball(1.0, (0.0030, -0.0050, z), "ordek", scale=(0.0046, 0.0050, 0.0080), segments=8)
    m.ball(0.0050, (0.0850, -0.0120, 0.0), "ordek", segments=10)
    m.hull_box((0.094, 0.012, 0.094), (0.047, -0.005, 0))


@item(malzeme="ahsap", kutle=0.05)
def guguk_kusu(m):
    """Saatten çıkan mavi guguk. Başlangıç noktası deliğin ortası; yaylı kolu arkasında, gövdesi önünde (-Y)."""
    # Yaylı kol; kuş dışarıdayken ucu deliğin içinde kalacak kadar uzundur
    yay = [(0.0110 * math.cos(a), 0.0720 - 0.0820 * k / 60, 0.0110 * math.sin(a) - 0.0060) for k, a in ((k, TAM * k / 12) for k in range(61))]
    m.tube(yay, 0.0024, "ordek", sides=6)
    orta = (0, -0.0330, -0.0020)
    m.ball(1.0, orta, "bebek_mavi", scale=(0.0330, 0.0310, 0.0320), segments=24)
    on = kure_yuzu(orta, (0.0330, 0.0310, 0.0320))
    # Açık renk göbek, yüzün altında
    sar(m, lambda: kabart(m, oval(0.0200, 0.0165, 24, 0.0, -0.0190), 0.0008, "sut", None, 2, 0.3), on, 0.0)
    sar(m, lambda: surat(m, 0.0500, move(0, 0, 0.0050), ifade="saskin", yanak="seker"), on, 0.0002)
    # Açık gaga: ağız "gu!" der
    for up, size in ((1, 1.0), (-1, 0.78)):
        m.lathe([(0.0062 * size, 0.0), (0.0048 * size, 0.0060), (0.0016, 0.0115 * size), (0.0, 0.0125 * size)], "turuncu", segments=12,
                matrix=move(0, -0.0620, 0.0040 + up * 0.0030) @ turn("X", 90 + up * 20))
    for s in (-1, 1):
        m.ball(1.0, (s * 0.0350, -0.0290, -0.0040), "lavanta", scale=(0.0062, 0.0150, 0.0125), segments=12, matrix=turn("X", -18, (0, -0.029, -0.004)))
    # Tepesindeki üç tüy ve fiyongu
    for x, lean in ((-0.0060, 24), (0.0, 0), (0.0060, -24)):
        m.ball(1.0, (0, 0, 0.0080), "lavanta", scale=(0.0036, 0.0036, 0.0100), segments=8, matrix=move(x, -0.0300, 0.0270) @ turn("Y", -lean))
    fiyonkcuk(m, 0.0280, "seker", move(0, -0.0615, -0.0165), kuyruk=False)
    kati_elips(m, orta, (0.033, 0.031, 0.032), 10)


@item(malzeme="ahsap", kutle=0.05)
def guguk_sarkaci(m):
    """Guguklu saatin altında sallanan kalp. Başlangıç noktası asıldığı yer."""
    m.tube([(0, 0, 0.006), (0, 0, -0.1060)], 0.0032, "ordek", sides=8)
    yastik(m, [(x, z - 0.1280) for x, z in kalp_cizgisi(0.0620, 36)], 0.0240, "cilek", orta=(0.0, -0.1280))
    surat(m, 0.0400, move(0, -0.0118, -0.1260), ifade="uykulu", yanak="seker")
    m.hull_box((0.060, 0.024, 0.060), (0, 0, -0.128))
