"""Her odada kullanılan temel eşyalar: kaplar, kitaplar, masa, sandalye, raflar, halı.

Baştaki yardımcılar (kabart, yuzcuk, sisman, dalga...) salon ve görev eşyalarında da kullanılır: items_living, items_extra."""

import math
import random

from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

from kawaii import ON, YUKARI, birlesik_cizgi, bulut_cizgisi, cicek_cizgisi, kalp_cizgisi, yildiz_cizgisi, yuvarla
from registry import ITEMS, item, move, turn
from shapes import Model, curve


# --- Yardımcılar: yüzeye oturan kabartmalar ----------------------------------------------------------------------------

def yokla(m, matrix, uzak=0.25):
    """Modelin şimdiki yüzeyini yoklar: dönen işlev, süsün (x, z) noktasında yüzeyin yerel y'sini verir."""
    tree, back = BVHTree.FromBMesh(m.bm), matrix.inverted()
    way, last = (matrix.to_3x3() @ Vector((0, 1, 0))).normalized(), [0.0]

    def depth(x, z):
        hit = tree.ray_cast(matrix @ Vector((x, -uzak, z)), way)[0]
        if hit is not None:
            last[0] = (back @ hit).y
        return last[0]
    return depth


def oval(rx, rz, nokta=14, x=0.0, z=0.0):
    return [(x + rx * math.cos(a), z + rz * math.sin(a)) for a in (2 * math.pi * k / nokta for k in range(nokta))]


def yumusat(cizgi, nokta, pay=0.02):
    """Kapalı çizgiyi eşit aralıklı noktalara böler ve köşelerini yumuşatır; pay yumuşatmanın çevreye oranıdır."""
    ends = [Vector(p) for p in cizgi]
    steps = [(b - a).length for a, b in zip(ends, ends[1:] + ends[:1])]
    fine, total, walked, i = nokta * 8, sum(steps), 0.0, 0
    dense = []
    for k in range(fine):
        goal = total * k / fine
        while walked + steps[i] < goal:
            walked += steps[i]
            i += 1
        dense.append(ends[i].lerp(ends[(i + 1) % len(ends)], (goal - walked) / steps[i]))
    reach = max(1, round(fine * pay))
    weights = [1 + math.cos(math.pi * j / (reach + 1)) for j in range(-reach, reach + 1)]
    return [tuple(sum((dense[(k + j - reach) % fine] * w for j, w in enumerate(weights)), Vector((0, 0))) / sum(weights)) for k in range(0, fine, 8)]


def kedi_basi(en, boy, nokta=64):
    """Kedi başı dış hattı: tombul yanak, yumuşak uçlu iki kulak; tam en x boy ölçüsüne oturur."""
    head = [(math.copysign(abs(math.cos(t)) ** 0.84, math.cos(t)), 0.80 * math.copysign(abs(math.sin(t)) ** 0.84, math.sin(t)) - 0.20) for t in (2 * math.pi * k / 60 for k in range(60))]
    ears = [[(s * 0.97, 0.02), (s * 0.80, 1.06), (s * 0.66, 1.04), (s * 0.20, 0.50)][::s] for s in (-1, 1)]
    line = yumusat(birlesik_cizgi([head] + ears, 720), nokta, 0.014)
    wide, high, low = max(x for x, _ in line), max(y for _, y in line), min(y for _, y in line)
    return [(x / wide * en / 2, ((y - low) / (high - low) - 0.5) * boy) for x, y in line]


def yuvar(en, boy, r, adim=6):
    """Köşeleri çeyrek daire olan dikdörtgen çizgisi."""
    r = min(r, en / 2 * 0.999, boy / 2 * 0.999)
    made = []
    for i, (sx, sy) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
        for k in range(adim + 1):
            a = math.pi / 2 * (i + k / adim)
            made.append((sx * (en / 2 - r) + r * math.cos(a), sy * (boy / 2 - r) + r * math.sin(a)))
    return made


def iceri(cizgi, pay):
    """Yumuşak bir dış hattı her yerinden pay kadar içeri çeker."""
    made = []
    for i, here in enumerate(cizgi):
        ahead = Vector(cizgi[(i + 1) % len(cizgi)]) - Vector(cizgi[i - 1])
        made.append(tuple(Vector(here) + Vector((-ahead.y, ahead.x)).normalized() * pay))
    return made


def kapat(m, ring, pay=0.95):
    """Büyük düz yüzü iki parçada kapatır: kenarın yumuşak gölgesi ince bir şeritte kalır, yüzün ortasına yayılmaz."""
    middle = sum((v.co for v in ring), Vector()) / len(ring)
    inner = [m.bm.verts.new(middle + (v.co - middle) * pay) for v in ring]
    count = len(ring)
    return [m.bm.faces.new((ring[k], ring[(k + 1) % count], inner[(k + 1) % count], inner[k])) for k in range(count)] + [m.bm.faces.new(inner)]


def plaka(m, cizgi, on, arka, paint, matrix=None, yuvarlak=0.006, kat=3):
    """Kenarları yuvarlatılmış levha: önü y = on, arkası y = arka. Kedi başı arkalık, kalp ayna gibi parçalar için."""
    r = min(yuvarlak, (arka - on) * 0.4999)
    steps = [(r * (1 - math.sin(a)), r * (1 - math.cos(a))) for a in (math.pi / 2 * k / kat for k in range(kat + 1))]
    rows = [(k, arka - z) for k, z in steps] + [(k, on + z) for k, z in steps[::-1]]
    rings = [[m.bm.verts.new((x, y, z)) for x, z in (iceri(cizgi, k) if k > 1e-6 else cizgi)] for k, y in rows]
    m._finish(m._stitch(rings, len(cizgi)) + [m.bm.faces.new(rings[0])] + kapat(m, rings[-1]), paint, matrix)


def kirilir(m):
    """Eşya kırılınca hücrelere bölünüyor mu? Bölünen gövdede her parça kapalı olmalıdır."""
    return m.name not in ITEMS or ITEMS[m.name][1] > 0


def kabart(m, cizgi, kalin, paint, matrix=None, zemin=None, kat=3, daralma=0.32, orta=None, gom=0.0008, sirt=None):
    """Dış hattı bombeli kabartma yapar. zemin (yokla) verilirse kabartma eğri yüzeye sarılır, havada kalmaz.

    daralma 1 ise kubbe olur. sirt=False arkasını açık bırakır (tabak içi gibi çukur yüzeyde arka yüz öne taşmasın);
    söylenmezse kırılmayan eşyada yüzeye oturan süsün görünmeyen arkası çizilmez."""
    if sirt is None:
        sirt = zemin is None or kirilir(m)
    cx, cy = orta or (sum(p[0] for p in cizgi) / len(cizgi), sum(p[1] for p in cizgi) / len(cizgi))
    genis = max(math.hypot(x - cx, y - cy) for x, y in cizgi)
    rows = [(1.0, -gom)]
    for k in range(1, kat + 1):
        a = math.pi / 2 * k / kat
        rows.append((1 - daralma * (1 - math.cos(a)), kalin * math.sin(a)))
    tip = rows[-1][0]

    def ayrik(x, y):
        """Yüzey, süsün kenarıyla ortası arasında düz çizgiden ne kadar ayrılıyor?"""
        u, w = (x - cx) * tip, (y - cy) * tip
        return abs((zemin(cx + u, cy + w) + zemin(cx, cy)) / 2 - zemin(cx + u / 2, cy + w / 2))
    if zemin and daralma < 0.99:
        if genis > 0.030 or any(ayrik(x, y) > kalin * 0.2 for x, y in cizgi[::3]):
            rows.append((tip * 0.5, kalin))
        rows.append((0.0, kalin))
    elif daralma < 0.2 and (kat > 1 or kalin < daralma * genis):
        rows.append((tip * 0.97, kalin))
    rings = []
    for share, high in rows:
        ring = [(cx + (x - cx) * share, cy + (y - cy) * share) for x, y in cizgi] if share > 1e-4 else [(cx, cy)]
        rings.append([m.bm.verts.new((x, (zemin(x, z) if zemin else 0.0) - high, z)) for x, z in ring])
    faces = m._stitch(rings, len(cizgi))
    if len(rings[-1]) > 1:
        faces.append(m.bm.faces.new(rings[-1]))
    if sirt:
        faces.append(m.bm.faces.new(rings[0]))
    m._finish(faces, paint, matrix)


def yuzcuk(m, en, matrix=None, ifade="mutlu", zemin=None, burun=None, goz="goz_siyah", yanak="yanak", parlak="beyaz", kabarik=1.0):
    """kawaii.yuz ile aynı yüz, üçte bir üçgenle. zemin (yokla) verilirse eğri yüzeye sarılır; en yanakların dıştan dışa genişliği.

    ifade: mutlu, gulen, saskin, uykulu, kirpan, sevincli, asik, agizsiz. burun bir renk adıysa ağzın üstüne küçük burun konur; yanak boşsa yanak çizilmez."""
    deep, line, minik = en * 0.030 * kabarik, en * 0.0165, en < 0.05
    floor = zemin or (lambda x, z: 0.0)

    def stroke(points, thick):
        m.tube([(x, floor(x, z) - deep * 0.45, z) for x, z in points], thick, goz, sides=5 if minik else 6, matrix=matrix)
    for s in (-1, 1):
        x, z = s * en * 0.262, en * 0.055
        if ifade == "uykulu" or ifade == "kirpan" and s > 0:
            stroke([(x + en * 0.082 * math.cos(a), z + en * 0.020 - en * 0.070 * math.sin(a)) for a in (math.pi * k / 7 for k in range(8))], line * 1.15)
        elif ifade == "sevincli":
            stroke([(x + en * 0.082 * math.cos(a), z - en * 0.015 + en * 0.070 * math.sin(a)) for a in (math.pi * k / 7 for k in range(8))], line * 1.15)
        elif ifade == "asik":
            kabart(m, [(x + u, z + w) for u, w in kalp_cizgisi(en * 0.225, 20)], deep, "cilek", matrix, zemin, kat=2)
        else:
            rx, rz = en * 0.076, en * 0.100
            kabart(m, oval(rx, rz, 12 if minik else 16 if en < 0.15 else 24, x, z), deep, goz, matrix, floor, kat=2 if minik else 3 if en < 0.15 else 4, daralma=1.0)

            def bead(u, w, x=x, z=z):
                return floor(u, w) - deep * math.sqrt(max(0.0, 1 - ((u - x) / rx) ** 2 - ((w - z) / rz) ** 2))
            for dx, dz, r in ((-0.022, 0.040, 0.032), (0.028, -0.040, 0.0155)):
                kabart(m, oval(en * r, en * r * 1.08, (10 if r > 0.02 else 8) + (4 if en >= 0.15 else -2 if minik else 0), x + en * dx, z + en * dz), deep * 0.34, parlak, matrix, bead, kat=2, daralma=1.0)
        if yanak:
            kabart(m, oval(en * 0.082, en * 0.052, 10 if minik else 14, s * en * 0.418, -en * 0.080), deep * 0.34, yanak, matrix, floor, kat=2, daralma=1.0)
    low = -en * (0.055 if not burun else 0.070)
    if burun:
        kabart(m, yuvarla([(-en * 0.040, low + en * 0.034), (0, low - en * 0.004), (en * 0.040, low + en * 0.034)], 0.40, 1 if minik else 2), deep * 0.9, burun, matrix, floor, kat=2, daralma=0.7)
    if ifade in ("mutlu", "uykulu", "kirpan", "sevincli"):
        for s in (-1, 1):
            stroke([(s * en * 0.046 - en * 0.046 * math.cos(a), low - en * 0.042 * math.sin(a)) for a in (math.pi * k / 5 for k in range(6))], line)
    elif ifade == "saskin":
        kabart(m, oval(en * 0.034, en * 0.044, 12, 0, low - en * 0.03), deep * 0.8, goz, matrix, floor, kat=2, daralma=1.0)
    elif ifade != "agizsiz":
        stroke([(-en * 0.080 * math.cos(a), low + en * 0.010 - en * 0.072 * math.sin(a)) for a in (math.pi * k / 8 for k in range(9))], line)


def burunluk(m, en, matrix, zemin, burun="kakao"):
    """Peluşların burnu ve gülen ağzı: yuvarlak üçgen burun, altında üç çizgi. en burnun genişliğidir."""
    kabart(m, yuvarla([(-0.50 * en, 0.40 * en), (-0.25 * en, 0.02 * en), (0.0, -0.10 * en), (0.25 * en, 0.02 * en), (0.50 * en, 0.40 * en), (0.0, 0.50 * en)], 0.42, 4), en * 0.20, burun, matrix, zemin, kat=3, daralma=0.55)
    m.tube([(0, zemin(0, z * en) - en * 0.012, z * en) for z in (-0.05, -0.20, -0.35)], en * 0.052, burun, sides=8, matrix=matrix)
    for s in (-1, 1):
        smile = [((s * 0.29 - 0.29 * math.cos(a)) * en, (-0.35 - 0.26 * math.sin(a)) * en) for a in (math.pi * k / 7 for k in range(8))]
        m.tube([(x, zemin(x, z) - en * 0.012, z) for x, z in smile], en * 0.052, burun, sides=8, matrix=matrix)


def patik(m, en, kalin, paint, matrix=None, zemin=None, sirt=True, ayri=None, ince=False):
    """Hafif pati izi: üç loblu yastık, dört parmak. ayri verilirse parmaklar o renk olur; ince, çok tekrarlanan yassı izler içindir."""
    r, iri = en / 2, en >= 0.078 and not ince
    pad = [(0.0, 0.24), (-0.24, 0.10), (-0.46, -0.16), (-0.62, -0.44), (-0.46, -0.72), (-0.20, -0.70), (0.0, -0.62), (0.20, -0.70), (0.46, -0.72), (0.62, -0.44), (0.46, -0.16), (0.24, 0.10)]
    kabart(m, yuvarla([(x * r, y * r) for x, y in pad], 0.5, 1 if ince else 4 if iri else 2), kalin, paint, matrix, zemin, kat=1 if ince else 4 if iri else 2, daralma=0.12 if ince else 0.40, sirt=sirt)
    for x, z, lean in ((-0.74, 0.14, 24), (-0.27, 0.60, 8), (0.27, 0.60, -8), (0.74, 0.14, -24)):
        c, s = math.cos(math.radians(lean)), math.sin(math.radians(lean))
        toe = [(x * r + (u * c - w * s) * r, z * r + (u * s + w * c) * r) for u, w in oval(0.20, 0.27, 20 if iri else 12)]
        kabart(m, toe, kalin * 0.95, ayri or paint, matrix, zemin, kat=1 if ince else 3 if iri else 2, daralma=0.15 if ince else 0.8, sirt=sirt)


def kulakcik(m, en, boy, dis, ic, matrix=None, tur="kedi"):
    """Bir kulak: dibinin ortası başlangıç noktası, ucu yukarıda, içi öne (-Y) bakar. tur: kedi, ayi, tavsan."""
    matrix, alone, minik = matrix or Matrix(), Model("kulak"), en < 0.030
    for part, place in ((m, matrix), (alone, None)):
        if tur == "kedi":
            rows = [(0.50, -0.06), (0.50, 0.02), (0.475, 0.20), (0.405, 0.44), (0.30, 0.67), (0.175, 0.87), (0.085, 0.965), (0.0, 1.0)]
            rows = [(0.50, -0.06), (0.49, 0.12), (0.41, 0.43), (0.27, 0.72), (0.11, 0.94), (0.0, 1.0)] if minik else rows
            part.loft([(en * a, en * (0.09 + 0.26 * a), boy * z) for a, z in rows], dis, power=2.2, segments=12 if minik else 16, matrix=place)
        elif tur == "ayi":
            part.ball(1.0, (0, 0, boy * 0.42), dis, scale=(en / 2, en * 0.25, boy * 0.58), segments=20 if en > 0.1 else 12 if minik else 16, matrix=place)
        else:
            rows = [(0.32, 0.0), (0.40, 0.16), (0.50, 0.46), (0.48, 0.70), (0.35, 0.90), (0.17, 0.985), (0.0, 1.0)]
            part.loft([(en * a, en * (0.08 + 0.36 * a), boy * z) for a, z in rows], dis, power=2.0, segments=12 if minik else 16, matrix=place)
    if tur == "kedi":
        line, thick, squash = yuvarla([(-0.31 * en, 0.10 * boy), (0.31 * en, 0.10 * boy), (0.0, 0.84 * boy)], 0.13 if minik else 0.26, 1 if minik else 2), 0.030, 0.35
    elif tur == "ayi":
        line, thick, squash = oval(en * 0.31, boy * 0.35, 16, 0, boy * 0.42), 0.035, 0.6
    else:
        line, thick, squash = [(en * 0.29 * math.cos(a) * (0.80 + 0.20 * math.sin(a)), boy * (0.50 + 0.38 * math.sin(a))) for a in (2 * math.pi * k / 18 for k in range(18))], 0.035, 0.5
    kabart(m, line, en * thick, ic, matrix, yokla(alone, Matrix(), en), kat=2, daralma=squash, gom=en * 0.02)
    alone.bm.free()


def kulakciklar(m, en, boy, aralik, dis, ic, matrix=None, tur="kedi", yatik=14):
    """Karşılıklı iki kulak; aralik ortalarının arası, yatik dışa açılma (derece)."""
    for s in (-1, 1):
        kulakcik(m, en, boy, dis, ic, (matrix or Matrix()) @ move(s * aralik / 2, 0, 0) @ turn("Y", s * yatik), tur)


def yapis(nokta, yon, ust=(0, 0, 1)):
    """nokta'da duran ve önü yon'e bakan süsün yeri."""
    front, up = Vector(yon).normalized(), Vector(ust)
    up = (up - front * up.dot(front)).normalized()
    right = up.cross(front)
    return Matrix.Translation(nokta) @ Matrix((right, -front, up)).transposed().to_4x4()


# --- Yardımcılar: tombul gövdeler ---------------------------------------------------------------------------------------

def sisman(m, size, center, paint, yaricap=0.03, bombe=0.0, ara=2, yay=3, matrix=None):
    """Şişirilmiş gibi duran kutu: geniş yuvarlak kenarlar, hafif bombeli yüzler. bombe tek sayı ya da (x, y, z) yüzlerinin kabarmasıdır."""
    half = [s / 2 for s in size]
    bulge = bombe if isinstance(bombe, tuple) else (bombe,) * 3
    r = min(yaricap, min(half) * 0.999)
    axes = []
    for h in half:
        core = h - r
        outer = [core + r * math.tan(math.pi / 4 * k / yay) for k in range(yay + 1)]
        spots = [-c for c in outer] + [core * (2 * k / ara - 1) for k in range(1, ara)] + outer
        axes.append(sorted({round(c, 7) for c in spots}))
    shared = {}

    def vertex(p):
        if p not in shared:
            core = [max(r - h, min(h - r, v)) for v, h in zip(p, half)]
            away = Vector([a - b for a, b in zip(p, core)])
            at = Vector(core) + away.normalized() * r
            for i in range(3):
                j, k = (i + 1) % 3, (i + 2) % 3
                if bulge[i] and abs(abs(p[i]) - round(half[i], 7)) < 1e-6:
                    at[i] += math.copysign(bulge[i] * (1 - (p[j] / half[j]) ** 2) * (1 - (p[k] / half[k]) ** 2), p[i])
            shared[p] = m.bm.verts.new(at)
        return shared[p]
    faces = []
    for i in range(3):
        j, k = (i + 1) % 3, (i + 2) % 3
        for end in (axes[i][0], axes[i][-1]):
            for a0, a1 in zip(axes[j], axes[j][1:]):
                for b0, b1 in zip(axes[k], axes[k][1:]):
                    corners = []
                    for a, b in ((a0, b0), (a1, b0), (a1, b1), (a0, b1)):
                        p = [0.0] * 3
                        p[i], p[j], p[k] = end, a, b
                        corners.append(vertex(tuple(p)))
                    faces.append(m.bm.faces.new(corners))
    place = Matrix.Translation(center)
    m._finish(faces, paint, matrix @ place if matrix else place)


def dalga(m, rows, paint, lob=8, kat=6, keskin=0.8, matrix=None, faz=-90.0):
    """Dilimli torna: kesiti çiçek gibi dalgalanan kap, etek, minder. rows (yarıçap, yükseklik[, girinti, iniş]) noktalarıdır.

    girinti iki dilimin arasında yarıçapın, iniş yüksekliğin ne kadar azalacağıdır. İlk dilimin ortası faz yönündedir (-90: ön).
    paint liste ise her sıra arasının kendi rengi olur."""
    count, rings = lob * kat, []
    for r, z, *rest in rows:
        inward, drop = (list(rest) + [0.0, 0.0])[:2]
        if r < 1e-5:
            rings.append([m.bm.verts.new((0, 0, z))])
            continue
        ring = []
        for s in range(count):
            a = 2 * math.pi * s / count
            dent = 1 - abs(math.cos(lob * a / 2)) ** keskin
            b = a + math.radians(faz)
            ring.append(m.bm.verts.new(((r - inward * dent) * math.cos(b), (r - inward * dent) * math.sin(b), z - drop * dent)))
        rings.append(ring)
    faces = m._stitch(rings, count)
    m._finish(faces, paint if not isinstance(paint, list) else paint[0], matrix)
    if isinstance(paint, list):
        for i, face in enumerate(faces):
            face.material_index = m.slot(paint[i // count])


def uzuv(m, yol, kalin, paint, sides=14, matrix=None, flat=1.0, wide=None):
    """İki ucu yuvarlak tombul kol, bacak, kulp. kalin tek sayı ya da nokta başına yarıçap."""
    points = [Vector(p) for p in yol]
    radii = list(kalin) if isinstance(kalin, (list, tuple)) else [kalin] * len(points)
    cap = ((0.985, 0.17), (0.866, 0.50), (0.50, 0.866)) if max(radii) > 0.0125 else ((0.94, 0.34), (0.64, 0.77))
    start, end = (points[0] - points[1]).normalized(), (points[-1] - points[-2]).normalized()
    path = [points[0] + start * radii[0] * a for a, _ in cap] + points + [points[-1] + end * radii[-1] * a for a, _ in cap[::-1]]
    m.tube(path, [radii[0] * b for _, b in cap] + radii + [radii[-1] * b for _, b in cap[::-1]], paint, sides=sides, flat=flat, wide=wide, matrix=matrix)


def pati_ayak(m, en, boy, paint, matrix=None, tirnak=None, segments=20):
    """Mobilyanın ucundaki tombul pati: tabanı yere oturur, üç parmağı öne bakar."""
    rows = [(0.42, 0.0), (0.485, 0.09), (0.50, 0.32), (0.45, 0.62), (0.31, 0.86), (0.0, 1.0)]
    m.loft([(en * a, en * a * 1.05, boy * z) for a, z in rows], paint, segments=segments, matrix=matrix)
    for x, y in ((-0.29, -0.36), (0.0, -0.46), (0.29, -0.36)):
        m.ball(1.0, (en * x, en * y, boy * 0.31), tirnak or paint, scale=(en * 0.165, en * 0.170, boy * 0.31), segments=12 if en > 0.085 else 10, matrix=matrix)


def tarak(m, en, boy, adet, kalin, paint, matrix=None, kenar=0.002, nokta=5, girinti=None):
    """Üstü düz, altı yarım ay dilimli şerit (dolap eteği, raf kenarı). Üst kenarının ortası başlangıç noktası, önü -Y."""
    wide = en / adet
    deep = girinti or min(wide / 2, boy * 0.6)
    line = [(en / 2, 0.0), (-en / 2, 0.0)]
    for i in range(adet):
        middle = -en / 2 + wide * (i + 0.5)
        arc = [(middle - wide / 2 * math.cos(a), deep - boy - deep * math.sin(a)) for a in (math.pi * k / nokta for k in range(nokta + 1))]
        line += arc if i == 0 else arc[1:]
    m.prism(line, 0.0, kalin, paint, radius=kenar, steps=1, matrix=(matrix @ ON) if matrix else ON)


def kurdele(m, en, paint, matrix=None, dugum=None, kuyruk=True):
    """Hafif tombul fiyonk: iki dolgun ilmek, bir düğüm, istenirse iki uç. Her yandan görünür."""
    r, minik = en / 2, en < 0.075
    for s in (-1, 1):
        loop = [(0.05, 0.0, 0.10), (0.28, 0.03, 0.24), (0.58, 0.06, 0.40), (0.84, 0.05, 0.42), (0.98, 0.03, 0.28), (1.03, 0.02, 0.10)]
        m.tube([(s * x * r, 0, z * r) for x, z, _ in loop], [k * r for _, _, k in loop], paint, sides=10 if minik else 12, flat=0.46, wide=(0, 0, 1), matrix=matrix)
        if kuyruk:
            tail = yuvarla([(s * x * r, z * r) for x, z in [(0.02, -0.02), (0.36, -0.86), (0.56, -0.70), (0.80, -0.74), (0.26, 0.06)]][::-s], 0.16, 1)
            m.prism(tail, -r * 0.06, r * 0.06, paint, radius=0 if minik else r * 0.035, steps=1, matrix=(matrix @ ON) if matrix else ON)
    m.ball(1.0, (0, -r * 0.04, 0.02 * r), dugum or paint, scale=(r * 0.19, r * 0.26, r * 0.24), segments=8 if minik else 12, matrix=matrix)


def kesit(yan, kalin, adim=3, taban=0.0025, agiz=3):
    """Kalın cidarlı kabın torna çizgisi (shapes.vessel'in seyrek hâli): yan alttan ağza dış eğridir."""
    outer = [Vector(p) for p in curve(yan, adim)]
    inner = []
    for i, point in enumerate(outer):
        ahead = outer[min(i + 1, len(outer) - 1)] - outer[max(i - 1, 0)]
        inside = point + Vector((-ahead.y, ahead.x)).normalized() * kalin
        if inside.y > kalin * 1.6:
            inner.append(inside)
    lip, brim = outer[-1], inner[-1]
    middle, up = (lip + brim) / 2, (lip - outer[-2]).normalized() * kalin * 0.55
    rim = [middle + (lip - brim) / 2 * math.cos(a) + up * math.sin(a) for a in (math.pi * k / (agiz + 1) for k in range(1, agiz + 1))]
    base = outer[0].x
    return ([(0, taban), (base - 0.007, taban), (base - 0.004, 0.0)] + [tuple(p) for p in outer + rim + inner[::-1]]
            + [(inner[0].x * 0.6, kalin * 1.3), (0, kalin * 1.2)])


def icli(dis, ic, kusak=()):
    """Dışı başka, içi başka renk; kusak dışta (alt, üst, renk) şeritleridir."""
    def paint(center, normal):
        if normal.x * center.x + normal.y * center.y < 0:
            return ic
        return next((name for low, high, name in kusak if low < center.z < high), dis)
    return paint


def kose(en, boy, us=7.0, nokta=48):
    """Köşeleri yuvarlak dikdörtgen çizgisi; us büyüdükçe köşe keskinleşir. Aynı nokta sayılı çizgiler birbirine denk gelir."""
    made = []
    for k in range(nokta):
        c, s = math.cos(2 * math.pi * k / nokta), math.sin(2 * math.pi * k / nokta)
        size = (abs(2 * c / en) ** us + abs(2 * s / boy) ** us) ** (-1 / us)
        made.append((c * size, s * size))
    return made


def dilimli(cizgi, derin, lob, keskin=0.8):
    """Bir dış hattın çevresini yay yay dalgalandırır (dantel, bulut kenar). Eşit aralıklı çizgide (yumusat) dilimler de eşit olur."""
    count, made = len(cizgi), []
    for k, here in enumerate(cizgi):
        dent = 1 - abs(math.cos(math.pi * lob * k / count)) ** keskin
        ahead = Vector(cizgi[(k + 1) % count]) - Vector(cizgi[k - 1])
        made.append(tuple(Vector(here) + Vector((-ahead.y, ahead.x)).normalized() * derin * dent))
    return made


def halka(m, dis, ic, kalin, paint, matrix=None, arka=0.004, gom=0.55):
    """İki dış hattın arasını tombul çerçeveyle doldurur: tablo, ayna, saat çerçevesi. Önü -Y, arkası y = arka."""
    def mix(t):
        return [(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t) for a, b in zip(ic, dis)]
    rows = [(0.0, arka), (0.0, -kalin * gom), (0.10, -kalin * 0.84), (0.30, -kalin * 0.98), (0.60, -kalin), (0.86, -kalin * 0.82), (1.0, -kalin * 0.42), (1.0, arka)]
    rings = [[m.bm.verts.new((x, y, z)) for x, z in mix(t)] for t, y in rows]
    m._finish(m._stitch(rings + [rings[0]], len(dis)), paint, matrix)


def yigin(m, katlar, paint, matrix=None):
    """(dış hat, yükseklik) katlarını üst üste diker; altı üstü kapalıdır. Dış hatların nokta sayısı aynı olmalı.

    paint liste ise her kat arasının kendi rengi olur, son renk tepenindir."""
    rings = [[m.bm.verts.new((x, y, z)) for x, y in line] for line, z in katlar]
    count, sides = len(rings[0]), m._stitch(rings, len(rings[0]))
    top = kapat(m, rings[-1])
    base = m.bm.faces.new(rings[0])
    many = isinstance(paint, list)
    m._finish(sides + [base] + top, paint[0] if many else paint, matrix)
    if many:
        for i, face in enumerate(sides):
            face.material_index = m.slot(paint[i // count])
        for face in top:
            face.material_index = m.slot(paint[-1])


def tepsi(m, en, boy, alt, ust, paint, kose_r=0.10, yuvarlak=0.018, adim=7, matrix=None):
    """Köşeleri ve kenarları yuvarlak tabla: masa, sehpa, dolap üstü. Üst yüzü dümdüzdür; çarpışma için dış hattını döndürür."""
    r = min(yuvarlak, (ust - alt) * 0.4999)
    rows = [(r, alt), (r * 0.29, alt + r * 0.29), (0, alt + r), (0, ust - r), (r * 0.076, ust - r * 0.617), (r * 0.29, ust - r * 0.29), (r * 0.617, ust - r * 0.076), (r, ust)]
    yigin(m, [(yuvar(en - 2 * k, boy - 2 * k, max(kose_r - k, 0.002), adim), z) for k, z in rows], paint, matrix)
    return yuvar(en - r * 0.4, boy - r * 0.4, kose_r, 3)


def etek(m, cizgi, alt, ust, derin, lob, kalin, paint, matrix=None):
    """Bir dış hattın altından sarkan tarak kenarlı kuşak; cizgi eşit aralıklı ve nokta sayısı lob'un katı olmalı."""
    count = len(cizgi)
    inside = iceri(cizgi, kalin)
    low = [alt + derin * (1 - abs(math.cos(math.pi * lob * k / count)) ** 0.8) for k in range(count)]
    rings = [[m.bm.verts.new((*p, ust)) for p in cizgi], [m.bm.verts.new((*p, z)) for p, z in zip(cizgi, low)],
             [m.bm.verts.new((*p, z)) for p, z in zip(inside, low)], [m.bm.verts.new((*p, ust)) for p in inside]]
    m._finish(m._stitch(rings[::-1], count), paint, matrix)


def yaprakcik(m, cizgi, kalin, paint, matrix=None, egri=None, orta=None, ince=False):
    """İki yüzü de görünen ince yaprak ya da kalp. egri(x, z) yaprağın o noktada ne kadar geriye (+Y) kaçtığıdır; ince küçükler içindir."""
    cx, cy = orta or (sum(p[0] for p in cizgi) / len(cizgi), sum(p[1] for p in cizgi) / len(cizgi))
    bend = egri or (lambda x, z: 0.0)
    rows = ((0.0, 0.5), (1.0, 0.0), (0.62, -0.5), (0.0, -0.5)) if ince else ((0.0, 0.5), (0.45, 0.5), (0.86, 0.42), (1.0, 0.0), (0.86, -0.42), (0.45, -0.5), (0.0, -0.5))
    rings = []
    for share, high in rows:
        ring = [(cx + (x - cx) * share, cy + (y - cy) * share) for x, y in cizgi] if share else [(cx, cy)]
        rings.append([m.bm.verts.new((x, bend(x, z) + high * kalin, z)) for x, z in ring])
    m._finish(m._stitch(rings, len(cizgi)), paint, matrix)


def yastik(m, cizgi, kalin, paint, matrix=None, kat=5, dolgun=0.62, orta=None, taban=0.55):
    """İki yanı da dolgun yastık: taban arkanın öne göre kabarıklığıdır. Önü -Y; yere yatan minder için YUKARI ile çevrilir."""
    cx, cy = orta or (sum(p[0] for p in cizgi) / len(cizgi), sum(p[1] for p in cizgi) / len(cizgi))
    steps = [math.pi / 2 * k / kat for k in range(kat + 1)]
    rows = [(1 - dolgun * (1 - math.cos(a)), kalin * taban * math.sin(a)) for a in steps[:0:-1]] + [(1 - dolgun * (1 - math.cos(a)), -kalin * math.sin(a)) for a in steps]
    rows = [(0.0, rows[0][1])] + rows + [((1 - dolgun) * 0.5, -kalin), (0.0, -kalin)]
    rings = []
    for share, y in rows:
        ring = [(cx + (x - cx) * share, cy + (z - cy) * share) for x, z in cizgi] if share else [(cx, cy)]
        rings.append([m.bm.verts.new((x, y, z)) for x, z in ring])
    m._finish(m._stitch(rings, len(cizgi)), paint, matrix)

# --- Kırılanlar ---------------------------------------------------------------

@item(pieces=13, seed=4, kutle=0.22, malzeme="cam", kirilma=2.2, tasinir=True)
def bardak(m):
    """Boğum boğum tombul bardak: tabanı pembe cam, ağzı ince pembe şeritli, önünde kabarık kalp."""
    side = [(0.0250, 0.0), (0.0325, 0.0050), (0.0364, 0.0190), (0.0312, 0.0360), (0.0364, 0.0540), (0.0314, 0.0715), (0.0362, 0.0880), (0.0345, 0.1020), (0.0352, 0.1085)]
    m.lathe(kesit(side, 0.0021), lambda c, n: "cam_pembe" if c.z < 0.0350 else "cam_seffaf", segments=32)
    m.lathe([(0.0350, 0.1052), (0.0358, 0.1060), (0.0362, 0.1086), (0.0350, 0.1100), (0.0332, 0.1092)], "pembe", segments=32)
    spot = move(0, 0, 0.0545)
    kabart(m, kalp_cizgisi(0.024, 28), 0.0024, "seker", spot, yokla(m, spot, 0.1), daralma=0.55)
    m.hull_rings([(0.0285, 0), (0.030, 0.006), (0.0365, 0.110)])


@item(pieces=10, seed=7, kutle=0.32, malzeme="seramik", kirilma=2.7, tasinir=True)
def kupa(m):
    """Göbekli kupa: sırı üstünden damla damla akmış, kulpu yarım kalp, önünde kabarık kalp."""
    def paint(center, normal):
        if normal.x * center.x + normal.y * center.y < 0 or normal.z > 0.75:
            return "krem"
        wave = 0.0250 + 0.0075 * (1 - abs(math.cos(3 * math.atan2(center.y, center.x) + math.radians(270))) ** 0.9)
        return "krem" if center.z < wave else "renkli"
    outer = [(0, 0.003), (0.0250, 0.003), (0.0280, 0.0), (0.0330, 0.0012), (0.0375, 0.0065), (0.0398, 0.0140), (0.0411, 0.0250, 0, -0.0075), (0.0415, 0.0460), (0.0413, 0.0640), (0.0403, 0.0800), (0.0396, 0.0890),
             (0.0390, 0.0914), (0.0378, 0.0920), (0.0364, 0.0908), (0.0366, 0.0800), (0.0374, 0.0500), (0.0362, 0.0160), (0.0290, 0.0080), (0, 0.0072)]
    dalga(m, outer, paint, lob=6, kat=8, keskin=0.9)
    loop = curve([(0.0395, 0, 0.0712), (0.0450, 0, 0.0728), (0.0530, 0, 0.0785), (0.0606, 0, 0.0755), (0.0645, 0, 0.0650), (0.0605, 0, 0.0500), (0.0525, 0, 0.0380), (0.0455, 0, 0.0315), (0.0395, 0, 0.0298)], 3)
    m.tube(loop, 0.0060, "renkli", sides=12, flat=0.95, wide=(0, 1, 0))
    spot = move(0, 0, 0.0580)
    kabart(m, kalp_cizgisi(0.027, 32), 0.0024, "krem", spot, yokla(m, spot, 0.1), daralma=0.55)
    m.hull_rings([(0.032, 0), (0.0412, 0.014), (0.0415, 0.092)])
    m.hull_box((0.030, 0.010, 0.056), (0.053, 0, 0.048))


@item(pieces=11, seed=3, kutle=0.42, malzeme="seramik", kirilma=2.2, tasinir=True)
def tabak(m):
    """Papatya gibi dilimli tabak; ortasında pati izi."""
    rows = [(0, 0.003), (0.060, 0.003), (0.063, 0.0), (0.069, 0.0), (0.077, 0.0050), (0.099, 0.0128, 0.0010), (0.1160, 0.0200, 0.0045), (0.1197, 0.0222, 0.0060), (0.1200, 0.0238, 0.0060), (0.1180, 0.0246, 0.0058),
            (0.1120, 0.0232, 0.0040), (0.1060, 0.0205, 0.0026), (0.0980, 0.0174, 0.0010), (0.0830, 0.0112), (0.0730, 0.0088), (0, 0.0085)]
    dalga(m, rows, lambda c, n: "mavi" if n.z > 0 and math.hypot(c.x, c.y) > 0.1035 else "krem", lob=14, kat=5, keskin=0.9)
    spot = move(0, 0, 0.0085) @ turn("X", -90)
    patik(m, 0.058, 0.0014, "pembe", spot)
    m.hull_rings([(0.069, 0), (0.120, 0.0205), (0.120, 0.0245)], sides=20)


@item(pieces=10, seed=5, kutle=0.36, malzeme="seramik", kirilma=2.3, tasinir=True)
def kase(m):
    """Lale gibi açılan dilimli kâse; dibinde küçük bir kalp saklı."""
    rows = [(0, 0.004), (0.028, 0.004), (0.0305, 0.0), (0.0365, 0.0), (0.0395, 0.0065), (0.0500, 0.0120, 0.0008), (0.0625, 0.0240, 0.0022), (0.0705, 0.0400, 0.0036), (0.0748, 0.0560, 0.0050, 0.0022), (0.0765, 0.0640, 0.0058, 0.0040),
            (0.0752, 0.0658, 0.0058, 0.0040), (0.0730, 0.0650, 0.0056, 0.0038), (0.0708, 0.0560, 0.0048, 0.0022), (0.0660, 0.0405, 0.0034), (0.0575, 0.0265, 0.0020), (0.0440, 0.0155, 0.0008), (0.0280, 0.0105), (0, 0.0100)]
    dalga(m, rows, lambda c, n: "krem" if n.x * c.x + n.y * c.y < 0 or n.z > 0.5 or c.z < 0.0062 else "turkuaz", lob=9, kat=8, keskin=0.9)
    kabart(m, kalp_cizgisi(0.030, 24), 0.0022, "seker", move(0, 0, 0.0100) @ turn("X", -90), daralma=0.5)
    m.hull_rings([(0.036, 0), (0.066, 0.027), (0.0765, 0.066)])


@item(pieces=15, seed=2, kutle=0.9, malzeme="seramik", kirilma=2.0, tasinir=False)
def vazo_uzun(m):
    """Boynu fiyonklu, ağzı çiçek gibi açılan uzun vazo; gövdesinde kabarık bulutlar."""
    side = curve([(0.0400, 0.0030), (0.0440, 0.0), (0.0560, 0.0130), (0.0730, 0.0560), (0.0790, 0.1050), (0.0735, 0.1560), (0.0545, 0.2030), (0.0370, 0.2380), (0.0325, 0.2620)], 3)
    rows = [(0, 0.0030)] + side + [(0.0350, 0.2760, 0.0014), (0.0425, 0.2920, 0.0050, 0.0040), (0.0490, 0.3040, 0.0085, 0.0085), (0.0478, 0.3055, 0.0085, 0.0085), (0.0440, 0.3030, 0.0080, 0.0080),
                                     (0.0375, 0.2900, 0.0048, 0.0040), (0.0300, 0.2740, 0.0012), (0.0285, 0.2600), (0.0480, 0.2040), (0.0680, 0.1560), (0.0740, 0.1050), (0.0680, 0.0560), (0.0480, 0.0120), (0, 0.0080)]
    dalga(m, rows, icli("lila", "krem"), lob=6, kat=7, keskin=1.0)
    for angle, z, size in ((0, 0.106, 0.088), (118, 0.132, 0.070), (238, 0.090, 0.078)):
        spot = turn("Z", angle) @ move(0, 0, z)
        kabart(m, bulut_cizgisi(size, size * 0.56, 34), 0.0038, "krem", spot, yokla(m, spot, 0.2), daralma=0.40)
    m.lathe([(0.0325, 0.2420), (0.0385, 0.2450), (0.0375, 0.2520), (0.0318, 0.2550)], "seker", segments=28)
    kurdele(m, 0.066, "seker", move(0, -0.0395, 0.2480))
    m.hull_rings([(0.047, 0), (0.072, 0.065), (0.079, 0.110), (0.074, 0.158), (0.036, 0.240)])
    m.hull_rings([(0.036, 0.236), (0.032, 0.266), (0.047, 0.303)])


@item(pieces=13, seed=9, kutle=0.8, malzeme="seramik", kirilma=2.0, tasinir=False)
def vazo_yuvarlak(m):
    """Yumurtasından yeni çıkmış civciv: gövdesi vazonun karnı, kırık kabuk ağzı."""
    body = [(0, 0.0030), (0.0400, 0.0030), (0.0440, 0.0)] + curve([(0.0470, 0.0008), (0.0640, 0.0110), (0.0855, 0.0400), (0.0940, 0.0770), (0.0855, 0.1130), (0.0690, 0.1370)], 3)
    shell = [(0.0680, 0.1370, -0.0110, 0.0110), (0.0715, 0.1385, -0.0110, 0.0115), (0.0690, 0.1480, -0.0030, 0.0020), (0.0605, 0.1615), (0.0590, 0.1730), (0.0635, 0.1845), (0.0620, 0.1870), (0.0570, 0.1840), (0.0525, 0.1720)]
    inside = [(0.0530, 0.1560), (0.0700, 0.1300), (0.0850, 0.0950), (0.0840, 0.0600), (0.0640, 0.0200), (0, 0.0080)]
    dalga(m, body + shell + inside, ["limonata"] * len(body) + ["krem"] * (len(shell) + len(inside) - 1), lob=11, kat=4, keskin=1.0)
    face = move(0, 0, 0.0900)
    ground = yokla(m, face, 0.2)
    yuzcuk(m, 0.092, face, "agizsiz", ground, parlak="krem")
    m.ball(1.0, (0, ground(0, -0.0070) - 0.0040, 0.0900 - 0.0070), "turuncu", scale=(0.0125, 0.0135, 0.0080), segments=16)
    for s in (-1, 1):
        wing = turn("Z", s * 80) @ move(0, 0, 0.0720)
        shape = yuvarla([(0.032 * s, 0.024), (-0.022 * s, 0.030), (-0.038 * s, 0.002), (-0.018 * s, -0.028), (0.010 * s, -0.020)][::s], 0.45, 3)
        kabart(m, shape, 0.0095, "limonata", wing, yokla(m, wing, 0.2), daralma=0.55)
        m.ball(1.0, (s * 0.025, -0.054, 0.0060), "turuncu", scale=(0.0150, 0.0190, 0.0060), segments=14)
    m.hull_rings([(0.046, 0), (0.085, 0.040), (0.094, 0.075), (0.085, 0.112), (0.051, 0.157)])
    m.hull_rings([(0.051, 0.154), (0.060, 0.184)])


@item(pieces=13, seed=6, kutle=0.5, malzeme="cam", kirilma=2.8, tasinir=True)
def sise(m):
    """Tombul gazoz şişesi: kalp etiket, boynunda fiyonk, tıpası küçük bir kedi başı."""
    side = [(0.0235, 0.0), (0.0340, 0.0050), (0.0380, 0.0320), (0.0372, 0.0950), (0.0345, 0.1450), (0.0245, 0.1820), (0.0158, 0.2060), (0.0142, 0.2280), (0.0148, 0.2480)]
    m.lathe(kesit(side, 0.0028, adim=2), "cam_pembe", segments=32)
    m.lathe([(0, 0.2420), (0.0112, 0.2420), (0.0116, 0.2560), (0, 0.2560)], "sut", segments=14)
    m.ball(1.0, (0, 0, 0.2660), "sut", scale=(0.0195, 0.0175, 0.0150), segments=20)
    kulakciklar(m, 0.0145, 0.0125, 0.0225, "sut", "seker", move(0, 0, 0.2755), yatik=16)
    face = move(0, 0, 0.2655)
    yuzcuk(m, 0.030, face, "uykulu", yokla(m, face, 0.1), yanak="seker")
    for size, z, thick, paint in ((0.060, 0.0820, 0.0014, "sut"), (0.030, 0.0845, 0.0022, "seker")):
        label = move(0, 0, z)
        kabart(m, kalp_cizgisi(size, 32), thick, paint, label, yokla(m, label, 0.1), kat=2, daralma=0.35)
    m.lathe([(0.0160, 0.2120), (0.0192, 0.2135), (0.0180, 0.2190), (0.0142, 0.2205)], "seker", segments=20)
    kurdele(m, 0.048, "seker", move(0, -0.0195, 0.2160))
    m.hull_rings([(0.034, 0), (0.037, 0.008), (0.037, 0.152), (0.016, 0.204)])
    m.hull_rings([(0.0165, 0.200), (0.0165, 0.284)], sides=10)


def saksi_ici(m):
    """Toprak ve bitki saksıyla kırılmaz; saksı kırılınca ayrı parçalar olarak düşerler."""
    m.lathe([(0, 0.0200), (0.0405, 0.0200), (0.0440, 0.0240), (0.0552, 0.0850), (0.0535, 0.0905), (0.0300, 0.0980), (0, 0.1000)], "toprak", segments=20)


def bitki(m):
    """Yuvarlak yapraklı para çiçeği, arasında üç küçük papatya."""
    rng = random.Random(4632)
    for i in range(13):
        around = i * 2.399 + rng.uniform(-0.2, 0.2)
        reach, height = rng.uniform(0.022, 0.080), rng.uniform(0.150, 0.235)
        reach *= 1.25 - (height - 0.150) / 0.19
        out = Vector((math.cos(around), math.sin(around), 0))
        base, tip = out * 0.012 + Vector((0, 0, 0.092)), out * reach + Vector((0, 0, height))
        bend = out * reach * 0.35 + Vector((0, 0, height * 0.86))
        m.tube([base.lerp(bend, t).lerp(bend.lerp(tip, t), t) for t in (0, 0.25, 0.5, 0.75, 1.0)], 0.0016, "yaprak", sides=5)
        size = rng.uniform(0.022, 0.031)
        if i % 5 == 2:
            top = yapis(tip, out * 0.55 + Vector((0, -0.25, 0.8)), (0.01, 0.99, 0.2))
            kabart(m, cicek_cizgisi(size * 1.5, 6, 30), 0.0034, "beyaz", top, kat=2, orta=(0, 0))
            m.ball(1.0, (0, -0.0034, 0), "yanak", scale=(size * 0.30, 0.0030, size * 0.30), segments=10, matrix=top)
            continue
        tilt = Matrix.Translation(tip) @ Matrix.Rotation(around, 4, "Z") @ Matrix.Rotation(math.radians(rng.uniform(18, 48)), 4, "Y")
        yaprakcik(m, oval(size, size * 0.94, 16), size * 0.20, "yaprak", tilt @ move(size * 0.45, 0, 0) @ YUKARI, ince=True)


@item(pieces=11, seed=8, kutle=0.9, malzeme="seramik", kirilma=2.2, tasinir=False, whole=(saksi_ici, bitki))
def saksi(m):
    """Kedi suratlı tombul saksı: ağzında iki kulak, altında minik patiler."""
    outer = curve([(0.0400, 0.0), (0.0515, 0.0060), (0.0635, 0.0320), (0.0655, 0.0560), (0.0615, 0.0820), (0.0610, 0.0890)], 2)
    m.lathe([(0, 0.0025), (0.036, 0.0025)] + outer + [(0.0655, 0.0910), (0.0680, 0.0970), (0.0675, 0.1060), (0.0655, 0.1112), (0.0625, 0.1122), (0.0600, 0.1100), (0.0580, 0.0900), (0.0480, 0.0120), (0, 0.0090)], "kiremit", segments=32)
    face = move(0, 0, 0.0520)
    yuzcuk(m, 0.084, face, "mutlu", yokla(m, face, 0.2))
    for s in (-1, 1):
        kulakcik(m, 0.042, 0.038, "kiremit", "yanak", move(s * 0.0345, -0.0520, 0.1060) @ turn("Z", s * 20) @ turn("Y", s * 14))
        m.ball(1.0, (s * 0.024, -0.048, 0.0075), "kiremit", scale=(0.0145, 0.0170, 0.0075), segments=12)
    m.hull_rings([(0.043, 0), (0.0585, 0.086), (0.0675, 0.088), (0.0675, 0.112)])
    m.hull_rings([(0.030, 0.110), (0.075, 0.175), (0.060, 0.235)], sides=10)

# --- Kırılmayanlar ------------------------------------------------------------

@item(kutle=0.40, malzeme="kagit", tasinir=True)
def kitap(m):
    book(m, 0.030, 0.150, 0.210, kalp_cizgisi(0.0215, 24))


@item(kutle=0.62, malzeme="kagit", tasinir=True)
def kitap_kalin(m):
    book(m, 0.046, 0.165, 0.235, yildiz_cizgisi(0.034, adim=2))


def book(m, thick, deep, tall, mark):
    """Rafta duran kitap; sırtı öne (-Y) bakar. mark sırtındaki kabartmanın dış hattıdır."""
    m.box((thick - 0.006, deep - 0.010, tall - 0.010), (0, 0.000, tall / 2), "kagit", radius=0.002, steps=1)
    cover = [(-deep / 2, 0.0)] + [(deep / 2 - 0.010 * (1 - math.cos(a)), 0.010 - 0.010 * math.sin(a)) for a in (math.pi / 2 * (1 - k / 3) for k in range(4))]
    cover += [(deep / 2 - 0.010 * (1 - math.cos(a)), tall - 0.010 + 0.010 * math.sin(a)) for a in (math.pi / 2 * k / 3 for k in range(4))] + [(-deep / 2, tall)]
    for side in (-1, 1):
        m.prism(cover, 0.0, 0.0036, "renkli", radius=0.0013, steps=1, matrix=move(side * (thick / 2 - 0.0018) - 0.0018, 0, 0) @ turn("Z", 90) @ ON)
    m.tube([(0, -deep / 2 + 0.002, z) for z in (0.0, 0.0015, tall - 0.0015, tall)], [thick / 2 - 0.0012, thick / 2, thick / 2, thick / 2 - 0.0012], "renkli", sides=16, flat=0.34, wide=(1, 0, 0))
    for z in (0.10, 0.90):
        m.tube([(0, -deep / 2 + 0.002, tall * z + dz) for dz in (-0.0030, -0.0022, 0.0022, 0.0030)], [thick / 2 - 0.0002, thick / 2 + 0.0004, thick / 2 + 0.0004, thick / 2 - 0.0002], "sut", sides=16, flat=0.42, wide=(1, 0, 0))
    spot = move(0, 0, tall * 0.70)
    kabart(m, mark, 0.0020, "sut", spot, yokla(m, spot, 0.3), kat=2, daralma=0.45)
    m.hull_box((thick, deep + 0.006, tall), (0, -0.003, tall / 2))


@item(kutle=0.09, malzeme="yumusak", kure=0.055, sekme=0.35, tasinir=True)
def yumak(m):
    """Yan yana sarılmış kalın iplik demetleri; ipin yalnız görünen yarısı çizilir."""
    rng = random.Random(5)
    middle, bundles, thick, turns = Vector((0, 0, 0.055)), 8, 0.0056, 18
    m.ball(0.0462, middle, "gul", segments=18)
    arc = [math.radians(a) for a in (-74, -37, 0, 37, 74)]
    for bundle in range(bundles):
        z = 1 - 2 * ((bundle * 7) % bundles + 0.5) / bundles
        axis = Vector((math.sqrt(1 - z * z) * math.cos(bundle * 2.4), math.sqrt(1 - z * z) * math.sin(bundle * 2.4), z))
        side = axis.orthogonal().normalized()
        other, layer, shift = axis.cross(side), 0.0438 + 0.0005 * bundle + (0.0016 if bundle == bundles - 1 else 0), rng.uniform(-0.010, 0.010)
        for strand in range(4):
            off = shift + (strand - 1.5) * thick * 1.80
            radius, wobble = math.sqrt(layer ** 2 - off ** 2), rng.uniform(0, 6.28)
            rings = []
            for k in range(turns):
                a = 2 * math.pi * (k + 0.5 * (strand % 2)) / turns
                spot = axis * (off + 0.0005 * math.sin(3 * a + wobble)) + radius * (side * math.cos(a) + other * math.sin(a))
                out = spot.normalized()
                flank = (axis - out * axis.dot(out)).normalized()
                rings.append([m.bm.verts.new(middle + spot + thick * (out * math.cos(b) + flank * math.sin(b))) for b in arc])
            faces = [m.bm.faces.new((low[j], low[j + 1], high[j + 1], high[j])) for low, high in zip(rings, rings[1:] + rings[:1]) for j in range(4)]
            m._finish(faces, "pelus_pembe" if bundle == bundles - 1 else "gul", None)


@item(kutle=0.058, malzeme="yumusak", kure=0.033, sekme=0.75, tasinir=True)
def top(m):
    """Keçe top: kıvrılan beyaz dikişi ve iki yanında pati izi."""
    m.ball(0.0325, (0, 0, 0.033), "pelus_nane", segments=32)
    seam = []
    for k in range(56):
        a = 2 * math.pi * k / 56
        point = Vector((math.cos(a) + 0.42 * math.cos(3 * a), math.sin(a) - 0.42 * math.sin(3 * a), 1.30 * math.sin(2 * a)))
        seam.append(point.normalized() * 0.0324 + Vector((0, 0, 0.033)))
    m.tube(seam, 0.0015, "krem", sides=6, closed=True)
    for way in ((1, -1, 0), (-1, 1, 0)):
        spot = yapis((0, 0, 0.033), way)
        patik(m, 0.030, 0.0012, "seker", spot, yokla(m, spot, 0.1))


@item(kutle=0.11, malzeme="metal", tasinir=True)
def teneke(m):
    """Kedi maması konservesi: dalgalı etiketinde küçük bir balık, kapağında halka."""
    rows = [(0, 0.0020), (0.0335, 0.0020), (0.0352, 0.0), (0.0374, 0.0008), (0.0376, 0.0042), (0.0364, 0.0066), (0.0366, 0.0140, 0, 0.0028), (0.0374, 0.0148, 0, 0.0028), (0.0375, 0.0230, 0, 0.0028),
            (0.0375, 0.0860, 0, -0.0028), (0.0374, 0.0950, 0, -0.0028), (0.0366, 0.0958, 0, -0.0028), (0.0364, 0.1034), (0.0376, 0.1058), (0.0374, 0.1092), (0.0358, 0.1100), (0.0344, 0.1072), (0.0320, 0.1060), (0, 0.1060)]
    paints = ["metal"] * 6 + ["krem", "krem", "renkli", "krem", "krem"] + ["metal"] * 7
    dalga(m, rows, paints, lob=8, kat=8, keskin=0.9)
    m.tube([(0.0085 * math.cos(a), -0.0120 + 0.0085 * math.sin(a), 0.1078) for a in (2 * math.pi * k / 16 for k in range(16))], 0.0013, "metal", sides=6, closed=True)
    m.box((0.0090, 0.0130, 0.0016), (0, 0.0005, 0.1072), "metal", radius=0.0006, steps=1)
    spot = move(0, 0, 0.0550)
    ground = yokla(m, spot, 0.1)
    kabart(m, kose(0.052, 0.036, 2.5, 40), 0.0010, "krem", spot, ground, kat=2, daralma=0.20)
    ground = yokla(m, spot, 0.1)
    kabart(m, yuvarla([(0.006, 0.000), (0.0205, 0.0100), (0.0175, 0.0), (0.0205, -0.0100)], 0.30, 2), 0.0016, "turuncu", spot, ground, kat=2, daralma=0.4)
    kabart(m, oval(0.0135, 0.0090, 26, -0.0045, 0.0), 0.0026, "turuncu", spot, ground, daralma=0.8)
    kabart(m, oval(0.0018, 0.0022, 10, -0.0105, 0.0020), 0.0010, "goz_siyah", spot, yokla(m, spot, 0.1), kat=2, daralma=0.8)
    m.hull_rings([(0.0375, 0), (0.0375, 0.110)])


@item(kutle=0.30, malzeme="ahsap", tasinir=True)
def cerceve(m):
    """Kedi kulaklı tombul fotoğraf çerçevesi; içinde bir kedinin vesikalığı."""
    lean = turn("X", -11)
    spot = lean @ move(0, 0, 0.100)
    halka(m, dilimli(yumusat(yuvar(0.160, 0.200, 0.034), 80, 0.01), 0.0045, 20), yumusat(yuvar(0.112, 0.150, 0.022), 80, 0.01), 0.013, "pudra", spot, arka=0.004)
    m.box((0.122, 0.003, 0.160), (0, 0.0015, 0.100), "gok", radius=0, steps=1, matrix=lean)
    m.box((0.140, 0.004, 0.180), (0, 0.0045, 0.100), "pudra", radius=0.0015, steps=1, matrix=lean)
    photo = spot @ move(0, 0.0004, 0)
    kabart(m, [(x, y - 0.045) for x, y in yuvarla([(-0.050, -0.0340), (0.050, -0.0340), (0.040, 0.016), (-0.040, 0.016)], 0.42, 5)], 0.0030, "sut", photo, kat=2, daralma=0.15)
    head = photo @ move(0, 0.0006, -0.004)
    kabart(m, kedi_basi(0.086, 0.078, 56), 0.0075, "sut", head, daralma=0.22, orta=(0, -0.004))
    for s in (-1, 1):
        kabart(m, yuvarla([(s * 0.0175, 0.0210), (s * 0.0345, 0.0130), (s * 0.0325, 0.0305)][::s], 0.25, 2), 0.0015, "seker", head, yokla(m, head, 0.05), kat=2)
    front = head @ move(0, 0, -0.0070)
    yuzcuk(m, 0.064, front, "mutlu", yokla(m, front, 0.05), burun="seker", yanak="seker", parlak="sut")
    bow = photo @ move(0, -0.0060, -0.0480)
    kurdele(m, 0.034, "seker", bow, kuyruk=False)
    kulakciklar(m, 0.046, 0.034, 0.096, "pudra", "seker", spot @ move(0, -0.004, 0.0925), yatik=10)
    m.box((0.040, 0.004, 0.130), (0, 0.057, 0.064), "pudra", radius=0.0015, steps=1, matrix=turn("X", 18, (0, 0.057, 0.064)))
    m.hull_box((0.160, 0.016, 0.200), (0, 0, 0.100), lean)
    m.hull_box((0.040, 0.070, 0.010), (0, 0.044, 0.005))


@item(kutle=0.16, malzeme="yumusak", kure=0.035, sekme=0.25, tasinir=True)
def elma(m):
    """Kalp lekeli tombul elma."""
    m.lathe(curve([(0, 0.0060), (0.0080, 0.0020), (0.0190, 0.0010), (0.0310, 0.0120), (0.0375, 0.0300), (0.0380, 0.0460), (0.0320, 0.0610), (0.0195, 0.0680), (0.0080, 0.0630), (0, 0.0550)], steps=3), "elma", segments=32)
    spot = move(0, 0, 0.0380)
    kabart(m, kalp_cizgisi(0.0260, 28), 0.0009, "pudra", spot, yokla(m, spot, 0.1), kat=2, daralma=0.35)
    m.tube([(0, 0, 0.055), (0.0005, 0, 0.066), (0.0035, 0, 0.0745), (0.0050, 0, 0.0760)], [0.0015, 0.0015, 0.0022, 0.0014], "sap", sides=10)
    for s, size in ((1, 0.0135), (-1, 0.0095)):
        leaf = move(0.001 * s, 0, 0.0680) @ turn("Y", -24 * s) @ turn("Z", 12)
        m.ball(size, (s * size * 1.02, 0, 0), "yaprak_acik", scale=(1, 0.56, 0.20), segments=14, matrix=leaf)


@item(kutle=0.8, malzeme="yumusak", katman="mobilya")
def minder(m):
    """Papatya minder: sekiz tombul yaprak, ortasında pati işlemeli yumuşak göbek."""
    # Başlık ekranında yakından görünür: ışık yapraklarda kırılmadan dolaşsın.
    side = [(0.150, 0.0, 0.006), (0.205, 0.006, 0.022), (0.232, 0.030, 0.036), (0.236, 0.054, 0.040), (0.226, 0.080, 0.040), (0.200, 0.101, 0.034), (0.160, 0.112, 0.022), (0.120, 0.113, 0.010), (0.092, 0.104, 0.002)]
    dalga(m, [(0, 0.0)] + [tuple(one) for one in curve(side, 2)] + [(0, 0.100)], "gul", lob=8, kat=14, keskin=0.75)
    m.lathe(curve([(0.094, 0.096), (0.099, 0.106), (0.088, 0.1155), (0.050, 0.1190), (0, 0.1190)], 3), "krem", segments=40)
    m.tube([(0.0965 * math.cos(a), 0.0965 * math.sin(a), 0.1045) for a in (2 * math.pi * k / 40 for k in range(40))], 0.0042, "pelus_pembe", sides=8, closed=True)
    spot = move(0, 0, 0.100) @ turn("X", -90)
    patik(m, 0.112, 0.0040, "gul", spot, yokla(m, spot, 0.1))
    # Kenarı yatık: kedi zıplamadan üstünden yürür.
    m.hull([(r * math.cos(a), r * math.sin(a), z) for r, z in ((0.170, 0.001), (0.214, 0.034), (0.140, 0.086), (0.070, 0.110)) for a in (2 * math.pi * k / 16 for k in range(16))])


@item(kutle=0.9, malzeme="kagit", katman="mobilya")
def kutu(m):
    """Kedilerin en sevdiği şey: önünde uykulu kedi baskısı, yanlarında kalp tutma delikleri olan karton kutu."""
    w, d, h, t = 0.50, 0.40, 0.30, 0.005
    walls = [((w, d, t), (0, 0, t / 2)), ((t, d, h), (-w / 2, 0, h / 2)), ((t, d, h), (w / 2, 0, h / 2)),
             ((w, t, h), (0, -d / 2, h / 2)), ((w, t, h), (0, d / 2, h / 2))]
    for size, center in walls:
        m.box(size, center, "karton", radius=0.0024, steps=2)
        m.hull_box([max(s, 0.012) for s in size], center)

    def flap(wide, tall):
        return yuvarla([(-wide / 2, 0), (wide / 2, 0), (wide / 2 - 0.012, tall), (-wide / 2 + 0.012, tall)], 0.18, 6)
    for side, angle in ((-1, 128), (1, 152)):
        m.prism(flap(d * 0.98, d * 0.46), -t / 2, t / 2, "karton", radius=0.0016, steps=1, matrix=move(side * w / 2, 0, h) @ turn("Y", side * (angle - 90)) @ turn("Z", -90 * side))
    for side, angle in ((-1, 140), (1, 118)):
        m.prism(flap(w * 0.98, d * 0.46), -t / 2, t / 2, "karton", radius=0.0016, steps=1, matrix=move(0, side * d / 2, h) @ turn("X", -side * (angle - 90)) @ turn("Z", 0 if side > 0 else 180))
    # Yüz, kedi gözüne en iyi görünen yere, öne sarkan kapağın üstüne basılıdır.
    lid = move(0, -d / 2, h) @ turn("X", 140 - 90) @ move(0, -d * 0.235, t / 2) @ turn("X", -90)
    yuzcuk(m, 0.235, lid, "uykulu", burun="seker", yanak="seker", kabarik=0.35)
    for s in (-1, 1):
        for k in (-1, 0, 1):
            m.tube([(s * (0.146 + 0.006 * abs(k)), -0.0012, -0.012 - 0.018 * k), (s * 0.196, -0.0012, -0.012 - 0.028 * k)], 0.0020, "goz_siyah", sides=6, matrix=lid)
        hole = turn("Z", s * 90) @ move(0, -w / 2 - t / 2, 0.165)
        kabart(m, kalp_cizgisi(0.088, 36), 0.0016, "goz_siyah", hole, kat=2, daralma=0.08)
        for x, z, lean in ((0.196, 0.055, -16), (0.128, 0.105, -28), (0.112, 0.036, -10)):
            patik(m, 0.050, 0.0014, "seker", move(s * x, -d / 2 - t / 2, z) @ turn("Y", s * lean))
    m.prism([(-0.028, 0), (0.028, 0), (0.028, 0.072)] + [(0.028 - 0.008 * k, 0.072 - (0.006 if k % 2 else 0)) for k in range(1, 7)] + [(-0.028, 0.072)], 0, 0.0016, "pelus_pembe", radius=0, matrix=move(0, -d / 2 - t / 2, 0.002) @ ON)
    sisman(m, (w - 0.030, d - 0.030, 0.012), (0, 0, 0.0085), "pelus_pembe", 0.006, (0, 0, 0.0005), ara=2, yay=2)

# --- Yerinden oynamayan mobilyalar --------------------------------------------

@item(malzeme="ahsap", katman="sabit")
def masa(m):
    """Yuvarlak köşeli tombul yemek masası: tarak kenarlı etek, ortasında kalp, dört kedi patisi."""
    w, d, h = 1.50, 0.85, 0.75
    edge = tepsi(m, w, d, h - 0.046, h, "ahsap_acik", kose_r=0.130, yuvarlak=0.021, adim=9)
    m.hull([(x, y, z) for x, y in edge for z in (h - 0.040, h)])
    for y in (-1, 1):
        face = move(0, y * (d / 2 - 0.074), h - 0.044) @ turn("Z", 0 if y < 0 else 180)
        tarak(m, w - 0.24, 0.086, 13, 0.020, "boya_beyaz", face, kenar=0.004, nokta=6, girinti=0.034)
        kabart(m, kalp_cizgisi(0.078, 36), 0.011, "seker", face @ move(0, -0.0200, -0.036), daralma=0.5)
        m.hull_box((w - 0.24, 0.022, 0.075), (0, y * (d / 2 - 0.085), h - 0.0730))
    for x in (-1, 1):
        face = move(x * (w / 2 - 0.074), 0, h - 0.044) @ turn("Z", 90 * x)
        tarak(m, d - 0.24, 0.086, 6, 0.020, "boya_beyaz", face, kenar=0.004, nokta=6, girinti=0.034)
        m.hull_box((0.022, d - 0.24, 0.075), (x * (w / 2 - 0.085), 0, h - 0.0730))
        for y in (-1, 1):
            at = (x * (w / 2 - 0.088), y * (d / 2 - 0.088))
            leg = curve([(0.0270, 0.030), (0.0280, 0.075), (0.0300, 0.220), (0.0370, 0.430), (0.0400, 0.540), (0.0330, 0.600)], 3)
            m.lathe([(0, 0.030)] + leg + [(0.0440, 0.612), (0.0460, 0.628), (0.0420, 0.644), (0.0420, 0.716), (0, 0.716)], "boya_beyaz", segments=24, matrix=move(*at))
            pati_ayak(m, 0.094, 0.052, "boya_beyaz", move(*at), tirnak="pudra")
            m.hull_rings([(0.034, 0), (0.037, 0.45), (0.040, 0.714)], sides=8, center=at)


@item(malzeme="ahsap", katman="sabit")
def sandalye(m):
    """Arkalığı kedi başı, oturağı yumuşak minder; ayaklarında örgü pati çoraplar."""
    seat, w = 0.45, 0.42
    tepsi(m, w, w, seat - 0.050, seat - 0.016, "ahsap_acik", kose_r=0.090, yuvarlak=0.014)
    pad = ((0.355, -0.018), (0.372, -0.015), (0.378, -0.009), (0.372, -0.0035), (0.350, 0.0), (0.300, 0.0018), (0.200, 0.0024))
    yigin(m, [(yuvar(a, a, a * 0.24, 7), seat + z) for a, z in pad], "pelus_pembe")
    m.hull([(x, y, z) for x, y in yuvar(w - 0.006, w - 0.006, 0.090, 3) for z in (seat - 0.048, seat)])
    for x in (-1, 1):
        for y in (-1, 1):
            foot, top_at = Vector((x * 0.180, y * 0.180, 0.012)), Vector((x * 0.156, y * 0.156, seat - 0.040))
            m.tube([foot, foot.lerp(top_at, 0.5), top_at], [0.0165, 0.0195, 0.0210], "ahsap_acik", sides=14)
            sock = move(foot.x, foot.y)
            pati_ayak(m, 0.064, 0.036, "pelus_beyaz", sock, segments=16)
            m.lathe([(0.0220, 0.018), (0.0235, 0.040), (0.0225, 0.066), (0.0245, 0.070), (0.0260, 0.078), (0.0240, 0.086), (0.0180, 0.088)], lambda c, n: "seker" if c.z > 0.068 else "pelus_beyaz", segments=16, matrix=sock)
            m.hull([foot.lerp(top_at, t) + Vector((a * 0.017, b * 0.017, 0.016 if t else -0.012)) for t in (0, 1) for a in (-1, 1) for b in (-1, 1)])
        m.tube([(x * 0.120, 0.172, seat - 0.035), (x * 0.122, 0.196, 0.560), (x * 0.122, 0.222, 0.700)], [0.0190, 0.0175, 0.0165], "ahsap_acik", sides=14)
    back = move(0, 0.2290, 0.7650) @ turn("X", -9.5)
    plaka(m, kedi_basi(0.400, 0.335, 72), -0.0140, 0.0140, "ahsap_acik", back, yuvarlak=0.0110)
    kabart(m, kalp_cizgisi(0.170, 44), 0.0200, "pelus_pembe", back @ move(0, -0.0135, -0.020), daralma=0.45)
    kabart(m, kalp_cizgisi(0.120, 40), 0.0060, "seker", back @ move(0, 0.0135, -0.020) @ turn("Z", 180), kat=2, daralma=0.4)
    for s in (-1, 1):
        ear = yuvarla([(s * 0.090, 0.096), (s * 0.158, 0.060), (s * 0.146, 0.134)][::s], 0.30, 4)
        kabart(m, ear, 0.0050, "seker", back @ move(0, -0.0135, 0), kat=2)
    m.hull([(x, y + dy, z) for x in (-0.19, 0.19) for y, z in ((0.186, seat), (0.262, 0.94)) for dy in (-0.008, 0.026)])


@item(malzeme="ahsap", katman="sabit")
def kitaplik(m):
    """Fırfır kenarlı tombul kitaplık: pembe sırtı, kalpli tacı, önde iki patisi var."""
    w, d, h, t = 1.05, 0.34, 1.96, 0.026
    boards = [((t, d, h), (x * (w / 2 - t / 2), 0, h / 2)) for x in (-1, 1)]
    boards += [((w - 2 * t + 0.004, d - 0.030, t), (0, -0.005, z)) for z in (0.085, 0.455, 0.825, 1.195, 1.565)]
    for size, center in boards:
        sisman(m, size, center, "boya_beyaz", 0.0110, ara=1, yay=2)
        m.hull_box([min(size[0], w - 2 * t) if size[0] > 0.5 else size[0], size[1], size[2]], center)
    top = tepsi(m, w + 0.05, d + 0.03, h - 0.021, h + 0.017, "boya_beyaz", kose_r=0.050, yuvarlak=0.016)
    m.hull([(x, y, z) for x, y in top for z in (h - 0.017, h + 0.017)])
    m.box((w - 2 * t + 0.004, 0.010, h - 0.04), (0, d / 2 - 0.009, h / 2), "pudra", radius=0, steps=1)
    m.hull_box((w - 2 * t, 0.012, h - 0.02), (0, d / 2 - 0.008, h / 2))
    front = -d / 2 + 0.012
    for z in (0.455, 0.825, 1.195, 1.565):
        tarak(m, w - 2 * t, 0.024, 18, 0.007, "pudra", move(0, front + 0.004, z - t / 2 + 0.004), kenar=0, nokta=4, girinti=0.016)
    tarak(m, w - 2 * t + 0.010, 0.066, 11, 0.012, "boya_beyaz", move(0, front - 0.002, h - 0.018), kenar=0.003, nokta=6, girinti=0.036)
    kabart(m, kalp_cizgisi(0.092, 40), 0.012, "seker", move(0, front - 0.0135, h - 0.040), daralma=0.5)
    m.box((w - 2 * t + 0.004, 0.018, 0.074), (0, front + 0.010, 0.037), "boya_beyaz", radius=0.004, steps=2)
    m.hull_box((w - 2 * t, 0.018, 0.072), (0, -d / 2 + 0.022, 0.036))
    for x in (-1, 1):
        pati_ayak(m, 0.120, 0.062, "boya_beyaz", move(x * (w / 2 - 0.050), -d / 2 + 0.046), tirnak="pudra")
        for z, size in ((0.50, 0.110), (1.00, 0.140), (1.48, 0.110)):
            kabart(m, kalp_cizgisi(size, 36), 0.0055, "pudra", turn("Z", 90 * x) @ move(0, -w / 2, z), kat=2, daralma=0.35)


@item(malzeme="ahsap", katman="sabit")
def konsol(m):
    """Şişman çekmeceli konsol: kalp kulplar, dolap kapaklarında kabarık kediler, pati ayaklar."""
    w, d, legs, h = 1.25, 0.42, 0.24, 0.82
    middle = (legs + h - 0.03) / 2
    sisman(m, (w, d, h - 0.030 - legs), (0, 0, middle), "boya_yesil", 0.034, (0.004, 0, 0), ara=2, yay=4)
    top = tepsi(m, w + 0.05, d + 0.03, h - 0.036, h, "ahsap_acik", kose_r=0.070, yuvarlak=0.017)
    m.hull_box((w, d, h - 0.03 - legs), (0, 0, middle))
    m.hull([(x, y, z) for x, y in top for z in (h - 0.030, h)])
    for x in (-1, 1):
        for y in (-1, 1):
            foot, top_at = Vector((x * (w / 2 - 0.066), y * (d / 2 - 0.066), 0.030)), Vector((x * (w / 2 - 0.080), y * (d / 2 - 0.080), legs + 0.030))
            m.tube([foot, foot.lerp(top_at, 0.5), top_at], [0.0240, 0.0290, 0.0370], "ahsap_acik", sides=16)
            pati_ayak(m, 0.086, 0.050, "boya_beyaz", move(foot.x, foot.y), tirnak="seker")
            m.hull([foot.lerp(top_at, k) + Vector((a * 0.026, b * 0.026, -0.030 if k == 0 else -0.020)) for k in (0, 1) for a in (-1, 1) for b in (-1, 1)])
    front = -d / 2
    tarak(m, w - 0.120, 0.052, 13, 0.012, "boya_beyaz", move(0, front + 0.016, legs + 0.020), kenar=0.003, nokta=5, girinti=0.034)
    for i in range(3):
        x = (i - 1) * 0.394
        sisman(m, (0.376, 0.030, 0.132), (x, front - 0.003, 0.7080), "boya_beyaz", 0.014, (0, 0.007, 0), ara=4, yay=3)
        sisman(m, (0.376, 0.030, 0.352), (x, front - 0.003, 0.4520), "boya_beyaz", 0.014, (0, 0.010, 0), ara=4, yay=3)
        drawer = move(x, front - 0.0245, 0.7080)
        kabart(m, kalp_cizgisi(0.054, 32), 0.0170, "seker", drawer, daralma=0.55, gom=0.004)
        door = move(x, front - 0.018, 0.4520)
        ground = yokla(m, door, 0.10)
        kabart(m, kedi_basi(0.210, 0.180, 56), 0.0060, "pudra", door, ground, kat=3, daralma=0.16, orta=(0, -0.010))
        knob = move(x + (0.150 if i == 0 else -0.150), front - 0.022, 0.4700)
        m.ball(1.0, (0, -0.012, 0), "seker", scale=(0.0150, 0.0130, 0.0150), segments=14, matrix=knob)


@item(malzeme="ahsap", katman="sabit")
def raf(m):
    """Duvar rafı: tarak kenarlı, iki kalp taşıyor. Başlangıç noktası üst yüzeyin ortası; duvar +Y yönünde."""
    w, d = 0.85, 0.24
    edge = tepsi(m, w, d, -0.030, 0.0, "ahsap_acik", kose_r=0.070, yuvarlak=0.013)
    m.hull([(x, y, z) for x, y in edge for z in (-0.028, 0)])
    tarak(m, w - 0.130, 0.044, 12, 0.010, "boya_beyaz", move(0, -d / 2 + 0.024, -0.026), kenar=0.0025, nokta=5, girinti=0.028)
    for x in (-0.27, 0.27):
        uzuv(m, curve([(x, d / 2 - 0.020, -0.086), (x, 0.066, -0.084), (x, 0.016, -0.068), (x, -0.030, -0.030)], 3), 0.0135, "boya_beyaz", sides=12)
        heart = move(x, d / 2, -0.118)
        kabart(m, kalp_cizgisi(0.150, 44), 0.044, "seker", heart, kat=4, daralma=0.62, gom=0.0)


@item(malzeme="yumusak", katman="sabit")
def hali(m):
    """Uyuyan kedi başı biçiminde peluş halı."""
    w, d = 2.04, 1.44
    head = kedi_basi(w, d, 96)
    kabart(m, head, 0.0068, "hali_koyu", YUKARI, kat=3, daralma=0.012, orta=(0, 0), gom=0)
    kabart(m, [(x * 0.950, y * 0.930 - 0.008) for x, y in head], 0.0020, "hali_acik", move(0, 0, 0.0066) @ YUKARI, kat=2, daralma=0.012, orta=(0, 0))
    upper = move(0, 0, 0.0085) @ YUKARI
    for s in (-1, 1):
        kabart(m, yuvarla([(s * 0.44, 0.440), (s * 0.80, 0.250), (s * 0.74, 0.590)][::s], 0.26, 5), 0.0012, "hali_koyu", upper, kat=2, daralma=0.03)
        kabart(m, oval(0.150, 0.095, 28, s * 0.640, -0.250), 0.0012, "hali_koyu", upper, kat=2, daralma=0.06)
        m.tube([(s * 0.400 + 0.130 * math.cos(a), 0.0004, -0.060 - 0.100 * math.sin(a)) for a in (math.pi * k / 12 for k in range(13))], 0.0170, "kakao", sides=8, flat=0.10, wide=(1, 0, 0.01), matrix=upper)
        m.tube([(s * 0.075 - 0.075 * math.cos(a), 0.0004, -0.270 - 0.070 * math.sin(a)) for a in (math.pi * k / 9 for k in range(10))], 0.0140, "kakao", sides=8, flat=0.11, wide=(1, 0, 0.01), matrix=upper)
        for k in (-1, 0, 1):
            m.tube([(s * 0.790, 0.0004, -0.130 - 0.090 * k), (s * 0.930, 0.0004, -0.120 - 0.115 * k)], 0.0120, "hali_mavi", sides=6, flat=0.12, wide=(0, 0, 1), matrix=upper)
    kabart(m, yuvarla([(-0.060, -0.185), (0.0, -0.245), (0.060, -0.185)], 0.36, 4), 0.0014, "hali_koyu", upper, kat=2, daralma=0.05)
    for x, tall in ((-0.140, 0.130), (0.0, 0.180), (0.140, 0.130)):
        kabart(m, kose(0.075, tall, 2.6, 24) if not x else [(u + x, v) for u, v in kose(0.075, tall, 2.6, 24)], 0.0012, "hali_mavi", upper @ move(0, 0, 0.225), kat=2, daralma=0.06)
    skull = [(x, y) for x, y in head if y < 0.42 or abs(x) < 0.25]
    m.hull([(x * 0.99, y * 0.99, z) for x, y in skull[::3] for z in (0, 0.009)])
    for s in (-1, 1):
        m.hull([(s * x, y, z) for x, y in ((0.28, 0.40), (0.95, 0.10), (0.86, 0.66), (0.78, 0.70)) for z in (0, 0.009)])
