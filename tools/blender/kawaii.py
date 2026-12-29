"""Eşyaların kawaii süsleri: yüz, kulak, kalp, yıldız, bulut, pati, çiçek, fiyonk, çilek, fırfır.

Her süs kendi ekseninde tarif edilir: x sağa, z yukarı, önü -Y'ye bakar, arkası y = 0 düzlemindedir.
matrix onu eşyanın üstüne taşır: move(x, y, z) @ turn("Z", 90) gibi.
Yatay duran süs (kilim, pasta, tepe) için: move(x, y, z) @ YUKARI
"""

import math

from registry import move, turn
from shapes import curve

ON = turn("X", 90)
"""(x, y) çizgisini öne bakan düzleme diker."""
YUKARI = turn("X", -90)
"""Öne bakan süsü yukarı bakacak şekilde yatırır."""


# --- Çizgiler: (x, y) noktalarından kapalı dış hatlar, saat yönünün tersine -------------------------------------------

def yuvarla(koseler, pay=0.35, adim=4):
    """Köşeli bir çokgenin köşelerini yumuşatır; pay kenarın köşeye verilen kısmıdır (en çok 0.5)."""
    made = []
    for i, here in enumerate(koseler):
        before, after = koseler[i - 1], koseler[(i + 1) % len(koseler)]
        a = tuple(h + (b - h) * pay for h, b in zip(here, before))
        c = tuple(h + (n - h) * pay for h, n in zip(here, after))
        for k in range(adim + 1):
            t = k / adim
            made.append(tuple(p * (1 - t) ** 2 + 2 * h * t * (1 - t) + q * t * t for p, h, q in zip(a, here, c)))
    return made


def yildiz_cizgisi(en, ic=0.60, kol=5, pay=0.44, adim=5):
    koseler = []
    for k in range(kol * 2):
        r = en / 2 * (1.0 if k % 2 == 0 else ic)
        a = math.pi / 2 + math.pi * k / kol
        koseler.append((r * math.cos(a), r * math.sin(a)))
    return yuvarla(koseler, pay, adim)


def birlesik_cizgi(parcalar, nokta=72, orta=(0.0, 0.0)):
    """Üst üste binen dairelerin ve dışbükey çokgenlerin ortak dış hattı.

    parcalar: (x, y, r) daire ya da [(x, y), ...] çokgen. orta, bütün hattı gören bir noktadır.
    """
    made = []
    for k in range(nokta):
        a = 2 * math.pi * k / nokta
        dx, dy = math.cos(a), math.sin(a)
        far = 0.0
        for part in parcalar:
            if isinstance(part, tuple):
                x, y, r = part[0] - orta[0], part[1] - orta[1], part[2]
                along = x * dx + y * dy
                inside = r * r - (x * x + y * y - along * along)
                if inside > 0:
                    far = max(far, along + math.sqrt(inside))
            else:
                for (x0, y0), (x1, y1) in zip(part, part[1:] + part[:1]):
                    ex, ey, px, py = x1 - x0, y1 - y0, x0 - orta[0], y0 - orta[1]
                    cross = dx * ey - dy * ex
                    if abs(cross) < 1e-12:
                        continue
                    t, u = (px * ey - py * ex) / cross, (px * dy - py * dx) / cross
                    if t > 0 and -1e-9 <= u <= 1 + 1e-9:
                        far = max(far, t)
        made.append((orta[0] + far * dx, orta[1] + far * dy))
    return made


def kalp_cizgisi(en, nokta=56):
    """Tombul kalp: ucu yuvarlak, omuzları dolgun."""
    r, parts = en / 2, []
    for s in (-1, 1):
        parts += [(s * r * 0.46 * (1 - k / 9), r * (0.30 - 0.98 * k / 9), r * (0.54 - 0.41 * k / 9)) for k in range(10)]
    return birlesik_cizgi(parts, nokta, (0.0, r * 0.12))


def bulut_cizgisi(en, boy, nokta=84):
    """Altı düz, üstü kabarık bulut."""
    r = boy / 2
    parts = [(-en / 2 + r * 0.72, -r * 0.28, r * 0.72), (en / 2 - r * 0.72, -r * 0.28, r * 0.72),
             (-en * 0.17, r * 0.10, r * 0.90), (en * 0.15, r * 0.22, r * 0.78),
             [(-en / 2 + r * 0.72, -r), (en / 2 - r * 0.72, -r), (en / 2 - r * 0.72, 0.0), (-en / 2 + r * 0.72, 0.0)]]
    return birlesik_cizgi(parts, nokta)


def kedi_cizgisi(en, boy, nokta=72):
    """Kedi başı: yanakları geniş yuvarlak, iki sivri kulak."""
    a, b = en / 2, boy / 2
    head = [(a * math.copysign(abs(math.cos(t)) ** 0.86, math.cos(t)), b * 0.86 * math.copysign(abs(math.sin(t)) ** 0.86, math.sin(t)) - b * 0.14)
            for t in (2 * math.pi * k / 40 for k in range(40))]
    ears = [[(s * a * 0.94, b * 0.10), (s * a * 0.82, b * 0.98), (s * a * 0.28, b * 0.58)][::s] for s in (-1, 1)]
    ears = [yuvarla(ear, 0.16, 3) for ear in ears]
    return birlesik_cizgi([head] + ears, nokta)


def ayi_cizgisi(en, nokta=72):
    r = en * 0.44
    return birlesik_cizgi([(0, 0, r), (-r * 0.76, r * 0.80, r * 0.40), (r * 0.76, r * 0.80, r * 0.40)], nokta)


def tavsan_cizgisi(en, nokta=96):
    """Tavşan başı; kulaklarıyla birlikte boyu eninin yaklaşık iki katıdır."""
    r = en / 2
    ears = [[(s * r * 0.42 + r * 0.25 * math.cos(t) + s * r * 0.10 * math.sin(t), r * 1.42 + r * 0.92 * math.sin(t)) for t in (2 * math.pi * k / 20 for k in range(20))] for s in (-1, 1)]
    return birlesik_cizgi([(0, 0, r)] + ears, nokta, (0, r * 0.2))


def cicek_cizgisi(en, yaprak=5, nokta=70):
    r = en / 2
    return birlesik_cizgi([(r * 0.56 * math.cos(a), r * 0.56 * math.sin(a), r * 0.44) for a in (math.pi / 2 + 2 * math.pi * k / yaprak for k in range(yaprak))] + [(0, 0, r * 0.5)], nokta)


# --- Kabartmalar -----------------------------------------------------------------------------------------------------------

def sisir(m, cizgi, kalin, paint, matrix=None, kat=4, daralma=0.32, orta=None):
    """Bir dış hattı yastık gibi şişirir: arkası düz, önü bombeli. Kalp, yıldız, bulut, pati hep bundan çıkar."""
    cx, cy = orta or (sum(p[0] for p in cizgi) / len(cizgi), sum(p[1] for p in cizgi) / len(cizgi))
    rings = []
    for k in range(kat + 1):
        a = math.pi / 2 * k / kat
        share, high = 1 - daralma * (1 - math.cos(a)), kalin * math.sin(a)
        rings.append([m.bm.verts.new((cx + (x - cx) * share, -high, cy + (y - cy) * share)) for x, y in cizgi])
    faces = m._stitch(rings, len(cizgi))
    faces += [m.bm.faces.new(rings[0]), m.bm.faces.new(rings[-1])]
    m._finish(faces, paint, matrix)


def levha(m, cizgi, kalin, paint, matrix=None, kenar=0.003, adim=2):
    """Dış hattı düz yüzlü bir levha yapar: masa üstü, raf, tabela."""
    m.prism(cizgi, 0.0, kalin, paint, radius=kenar, steps=adim, matrix=(matrix @ ON) if matrix else ON)


def kalp(m, en, kalin, paint, matrix=None):
    sisir(m, kalp_cizgisi(en), kalin, paint, matrix, daralma=0.40)


def yildiz(m, en, kalin, paint, matrix=None):
    sisir(m, yildiz_cizgisi(en), kalin, paint, matrix, daralma=0.45, orta=(0, 0))


def bulut(m, en, boy, kalin, paint, matrix=None):
    sisir(m, bulut_cizgisi(en, boy), kalin, paint, matrix, daralma=0.22)


def kedi_basi(m, en, boy, kalin, paint, matrix=None):
    sisir(m, kedi_cizgisi(en, boy), kalin, paint, matrix, daralma=0.20, orta=(0, -boy * 0.05))


def cicek(m, en, kalin, paint, orta_paint, matrix=None, yaprak=5):
    sisir(m, cicek_cizgisi(en, yaprak), kalin, paint, matrix, daralma=0.35, orta=(0, 0))
    m.ball(1.0, (0, -kalin * 0.9, 0), orta_paint, scale=(en * 0.16, kalin * 0.55, en * 0.16), segments=16, matrix=matrix)


def pati(m, en, kalin, paint, matrix=None):
    """Pati izi: üç loblu yastık ve dört parmak."""
    r = en / 2
    pad = birlesik_cizgi([(0, -r * 0.18, r * 0.40), (-r * 0.30, -r * 0.46, r * 0.30), (r * 0.30, -r * 0.46, r * 0.30)], 40, (0, -r * 0.3))
    sisir(m, pad, kalin, paint, matrix, daralma=0.35)
    for x, z, lean in ((-0.72, 0.12, 24), (-0.26, 0.56, 8), (0.26, 0.56, -8), (0.72, 0.12, -24)):
        spot = move(x * r, 0, z * r) @ turn("Y", -lean)
        m.ball(1.0, (0, 0, 0), paint, scale=(r * 0.20, kalin * 0.95, r * 0.27), segments=14, matrix=matrix @ spot if matrix else spot)


def fiyonk(m, en, paint, matrix=None, dugum=None, kuyruk=True):
    """Tombul fiyonk: iki ilmek, bir düğüm, istenirse iki uç."""
    r = en / 2
    for s in (-1, 1):
        loop = [(0.0, 0.0), (0.30, 0.30), (0.78, 0.48), (1.02, 0.30), (1.04, 0.0), (1.02, -0.30), (0.78, -0.46), (0.30, -0.28)]
        loop = [(s * x * r, y * r) for x, y in loop][::s]
        sisir(m, yuvarla(loop, 0.40, 3), r * 0.34, paint, matrix, daralma=0.42)
        if kuyruk:
            tail = [(s * 0.04, -0.05), (s * 0.44, -0.86), (s * 0.60, -0.72), (s * 0.78, -0.76), (s * 0.24, 0.02)]
            tail = [(x * r, y * r) for x, y in tail][::-s]
            sisir(m, yuvarla(tail, 0.18, 2), r * 0.14, paint, matrix, daralma=0.12)
    m.ball(1.0, (0, -r * 0.20, 0), dugum or paint, scale=(r * 0.21, r * 0.22, r * 0.25), segments=16, matrix=matrix)


def kulak(m, en, boy, dis, ic, matrix=None, tur="kedi"):
    """Bir kulak: dibinin ortası başlangıç noktası, ucu yukarıda. tur: kedi, ayi, tavsan."""
    if tur == "kedi":
        kabuk = [(0.50, 0.00), (0.485, 0.18), (0.42, 0.42), (0.31, 0.66), (0.17, 0.87), (0.07, 0.97), (0.0, 1.0)]
        m.loft([(en * a, en * (0.10 + 0.36 * a), boy * z) for a, z in kabuk], dis, power=2.2, segments=24, matrix=matrix)
        # Pembe iç, kulağın ön yüzünü izler ve ondan biraz taşar; ucu kabuğun içinde biter.
        rows = []
        for a, z in [(0.33, 0.06), (0.31, 0.22), (0.25, 0.44), (0.16, 0.64), (0.07, 0.77), (0.0, 0.81)]:
            low, high = next((p, n) for p, n in zip(kabuk, kabuk[1:]) if p[1] <= z <= n[1])
            wide = low[0] + (high[0] - low[0]) * (z - low[1]) / (high[1] - low[1])
            deep = 0.05 + 0.20 * a
            rows.append((en * a, en * deep, boy * z, 0.0, -en * (0.10 + 0.36 * wide - deep + 0.025)))
        m.loft(rows, ic, power=2.2, segments=20, matrix=matrix)
    elif tur == "ayi":
        m.ball(1.0, (0, 0, boy * 0.42), dis, scale=(en / 2, en * 0.24, boy * 0.58), segments=22, matrix=matrix)
        m.ball(1.0, (0, -en * 0.13, boy * 0.42), ic, scale=(en * 0.30, en * 0.15, boy * 0.36), segments=18, matrix=matrix)
    else:
        rows = [(0.30, 0.0), (0.40, 0.18), (0.50, 0.46), (0.48, 0.70), (0.34, 0.90), (0.16, 0.985), (0.0, 1.0)]
        m.loft([(en * a, en * (0.08 + 0.40 * a), boy * z) for a, z in rows], dis, power=2.0, segments=22, matrix=matrix)
        rows = [(0.12, 0.08), (0.24, 0.24), (0.32, 0.48), (0.29, 0.68), (0.16, 0.85), (0.0, 0.91)]
        inner = move(0, -en * 0.16, 0)
        m.loft([(en * a, en * (0.05 + 0.32 * a), boy * z) for a, z in rows], ic, power=2.0, segments=18, matrix=matrix @ inner if matrix else inner)


def kulaklar(m, en, boy, aralik, dis, ic, matrix=None, tur="kedi", yatik=14):
    """Karşılıklı iki kulak; aralik ortaları arasındaki uzaklık, yatik dışa açılma (derece)."""
    for s in (-1, 1):
        spot = move(s * aralik / 2, 0, 0) @ turn("Y", s * yatik)
        kulak(m, en, boy, dis, ic, matrix @ spot if matrix else spot, tur)


def yuz(m, en, matrix=None, ifade="mutlu", egri=None, goz="goz_siyah", yanak="yanak", kabarik=1.0):
    """Küçük kawaii yüz; en iki yanağın dıştan dışa genişliğidir.

    matrix yüzün ortasını (iki gözün arasını) yüzeyin üstüne koyar. ifade: mutlu (kedi ağzı), gulen, saskin, uykulu,
    asik (kalp gözler), kirpan. egri verilirse yüz bu yarıçaptaki dikey silindirin yüzeyine sarılır; matrix yine yüzeydeki
    noktadır: yarıçapı 0.05 olan kupada yuz(m, 0.06, move(0, -0.05, 0.05), egri=0.05).
    """
    def at(x, z):
        if egri:
            spot = move(0, egri, 0) @ turn("Z", math.degrees(x / egri)) @ move(0, -egri, z)
        else:
            spot = move(x, 0, z)
        return matrix @ spot if matrix else spot

    deep = en * 0.030 * kabarik
    line = en * 0.0155
    for s in (-1, 1):
        x, z = s * en * 0.262, en * 0.055
        closed = ifade == "uykulu" or ifade == "kirpan" and s > 0
        if closed:
            m.tube([(en * 0.082 * math.cos(a), -deep * 0.5, -en * 0.070 * math.sin(a)) for a in (math.pi * k / 8 for k in range(9))], line * 1.15, goz, sides=8, matrix=at(x, z + en * 0.02))
        elif ifade == "asik":
            kalp(m, en * 0.225, deep, "cilek", at(x, z))
        else:
            m.ball(1.0, (0, 0, 0), goz, scale=(en * 0.076, deep, en * 0.100), segments=20, matrix=at(x, z))
            m.ball(1.0, (-en * 0.022, -deep * 0.78, en * 0.040), "beyaz", scale=(en * 0.031, deep * 0.42, en * 0.035), segments=12, matrix=at(x, z))
            m.ball(1.0, (en * 0.028, -deep * 0.78, -en * 0.040), "beyaz", scale=(en * 0.015, deep * 0.34, en * 0.016), segments=10, matrix=at(x, z))
        m.ball(1.0, (0, 0, 0), yanak, scale=(en * 0.082, deep * 0.55, en * 0.052), segments=16, matrix=at(s * en * 0.418, -en * 0.080))
    low = -en * 0.055
    if ifade in ("mutlu", "uykulu", "kirpan"):
        for s in (-1, 1):
            m.tube([(s * en * 0.046 - en * 0.046 * math.cos(a), -deep * 0.5, -en * 0.042 * math.sin(a)) for a in (math.pi * k / 7 for k in range(8))], line, goz, sides=8, matrix=at(0, low))
    elif ifade == "saskin":
        m.ball(1.0, (0, 0, 0), goz, scale=(en * 0.034, deep * 0.8, en * 0.044), segments=14, matrix=at(0, low - en * 0.03))
    else:
        m.tube([(-en * 0.080 * math.cos(a), -deep * 0.5, -en * 0.072 * math.sin(a)) for a in (math.pi * k / 9 for k in range(10))], line, goz, sides=8, matrix=at(0, low + en * 0.01))


def cilek(m, boy, matrix=None, paint="cilek", tohum="limonata", yaprak="yaprak_acik"):
    """Tombul çilek; başlangıç noktası ortası, sapı yukarıda."""
    outline = curve([(0.0, -0.50), (0.17, -0.40), (0.34, -0.10), (0.42, 0.18), (0.34, 0.38), (0.0, 0.44)], 4)
    m.lathe([(max(0.0, r) * boy, z * boy) for r, z in outline], paint, segments=28, matrix=matrix)
    for row, (z, r, count) in enumerate(((0.24, 0.415, 8), (0.02, 0.395, 8), (-0.20, 0.300, 6), (-0.36, 0.195, 4))):
        for k in range(count):
            spot = turn("Z", 360 * (k + 0.5 * (row % 2)) / count) @ move(0, -r * boy, z * boy)
            m.ball(1.0, (0, 0, 0), tohum, scale=(boy * 0.020, boy * 0.012, boy * 0.032), segments=8, matrix=matrix @ spot if matrix else spot)
    for k in range(6):
        spot = move(0, 0, boy * 0.42) @ turn("Z", 60 * k) @ turn("X", -72)
        m.ball(1.0, (0, 0, boy * 0.15), yaprak, scale=(boy * 0.075, boy * 0.022, boy * 0.17), segments=10, matrix=matrix @ spot if matrix else spot)
    m.tube([(0, 0, boy * 0.42), (boy * 0.02, 0, boy * 0.52), (boy * 0.05, 0, boy * 0.58)], boy * 0.026, yaprak, sides=8, matrix=matrix)


def firfir(m, yol, buyuk, paint, kalin=None, kapali=False, matrix=None):
    """Bir yol boyunca yan yana dizilen yarım toplar: dantel, tarak kenar, bulut kenar. Yol yatay ya da dikey olabilir."""
    points = [tuple(p) for p in yol] + ([tuple(yol[0])] if kapali else [])
    lengths = [math.dist(a, b) for a, b in zip(points, points[1:])]
    total = sum(lengths)
    count = max(2, round(total / (buyuk * 1.62)))
    step, walked, i = total / count, 0.0, 0
    for k in range(count if kapali else count + 1):
        goal = min(k * step, total - 1e-9)
        while walked + lengths[i] < goal and i < len(lengths) - 1:
            walked += lengths[i]
            i += 1
        t = (goal - walked) / max(lengths[i], 1e-9)
        spot = tuple(a + (b - a) * t for a, b in zip(points[i], points[i + 1]))
        m.ball(1.0, spot, paint, scale=(buyuk, buyuk, kalin or buyuk), segments=14, matrix=matrix)


def noktalar(m, yerler, r, paint, matrix=None, kalin=0.0015):
    """Öne bakan düz bir yüze serpilmiş puantiyeler; yerler (x, z) listesidir."""
    for x, z in yerler:
        m.ball(1.0, (x, 0, z), paint, scale=(r, kalin, r), segments=14, matrix=matrix)
