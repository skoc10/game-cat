"""Banyo eşyaları ve mobilyaları."""

import math
import random

from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

from kawaii import ON, YUKARI, birlesik_cizgi, bulut_cizgisi, cicek, cicek_cizgisi, fiyonk, kalp_cizgisi, pati, sisir, yildiz_cizgisi, yuvarla, yuz
from registry import glazed, item, move, ring, turn
from shapes import Model, curve, rounded, vessel


# --- Süs kalemleri ve biçimler: items_bedroom da bunları kullanır --------------------------------------------------------

class Kalem(Model):
    """Aynı modele çizen, ama her noktayı bir haritadan geçiren kalem: düz çizilen süs yüzeye yatar ya da bükülür.

    boya malzeme adlarını değiştirir (eşya başına malzeme sayısı az kalsın diye), ince yuvarlakların dilim sayısını sınırlar.
    """

    def __init__(self, m, harita, boya=None, ince=14):
        self.__dict__.update(m.__dict__)
        self.harita, self.boya, self.ince = harita, boya or {}, ince

    def _finish(self, faces, paint, matrix):
        super()._finish(faces, self.boya.get(paint, paint) if isinstance(paint, str) else paint, matrix)
        for vert in {vert for face in faces for vert in face.verts}:
            vert.co = self.harita(vert.co)

    def ball(self, radius, center, paint, scale=(1, 1, 1), segments=24, matrix=None):
        super().ball(radius, center, paint, scale, min(segments, self.ince), matrix)


def yapis(m, matrix=None, uzak=1.0, aralik=0.003, boya=None, ince=14):
    """Şimdiye kadar çizilen yüzeye süs yapıştıran kalem. matrix süs düzlemidir: x sağa, z yukarı, bakan göz -Y'de.

    Süsün her noktası göz yönünde yüzeye düşürülür: yuvarlak karında yüz, kavisli yanda kalp yüzeyle birlikte kıvrılır.
    """
    tree, place = BVHTree.FromBMesh(m.bm), matrix or Matrix()
    ahead = (place.to_3x3() @ Vector((0, 1, 0))).normalized()

    def touch(x, z):
        return tree.ray_cast(place @ Vector((x, -uzak, z)), ahead)[0]

    def harita(point):
        x, y, z = point
        here = touch(x, z) or tree.find_nearest(place @ Vector((x, 0, z)))[0]
        right = (touch(x + aralik, z) or here) - (touch(x - aralik, z) or here)
        up = (touch(x, z + aralik) or here) - (touch(x, z - aralik) or here)
        out = right.cross(up)
        out = out.normalized() if out.length > 1e-12 else -ahead
        return here - out * y

    return Kalem(m, harita, boya, ince)


def sar(m, r, matrix=None, boya=None, ince=14):
    """Düz çizileni dikey silindire saran kalem: x çevre boyunca, z yukarı, y = 0 silindirin yüzeyi."""
    place = matrix or Matrix()
    return Kalem(m, lambda p: place @ Vector(((r - p.y) * math.sin(p.x / r), -(r - p.y) * math.cos(p.x / r), p.z)), boya, ince)


def yumusak(rings, adim=3):
    """Loft kesitlerini ara kesitlerle yumuşatır."""
    return [(max(0.0, a), max(0.0, b), *rest) for a, b, *rest in curve(rings, adim)]


def dikdortgen(en, boy, r, adim=4):
    """Köşeleri yuvarlak dikdörtgen çizgisi."""
    made = []
    for k, (sx, sy) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
        for i in range(adim + 1):
            a = math.pi / 2 * (k + i / adim)
            made.append((sx * (en / 2 - r) + r * math.cos(a), sy * (boy / 2 - r) + r * math.sin(a)))
    return made


def oval(en, boy, nokta=24):
    return [(en / 2 * math.cos(a), boy / 2 * math.sin(a)) for a in (2 * math.pi * k / nokta for k in range(nokta))]


def kabart(m, en, boy, r, kalin, paint, matrix=None, pay=None, kat=3, adim=4):
    """Kenarları yumuşakça şişen dikdörtgen yastık: çekmece önü, düğme, tuş. Arkası y = 0'da düzdür."""
    pay, rings = pay or min(en, boy) * 0.22, []
    for k in range(kat + 1):
        a = math.pi / 2 * k / kat
        inset = pay * (1 - math.cos(a))
        rings.append([m.bm.verts.new((x, -kalin * math.sin(a), z)) for x, z in dikdortgen(en - 2 * inset, boy - 2 * inset, max(r - inset, r * 0.25), adim)])
    faces = m._stitch(rings, len(rings[0]))
    faces += [m.bm.faces.new(rings[0]), m.bm.faces.new(rings[-1])]
    m._finish(faces, paint, matrix)


def tombul(m, cizgi, kalin, paint, matrix=None, kat=3, daralma=0.36, orta=(0, 0)):
    """İki yüzü de bombeli yastık: kalp şişe, yıldız, çarpı. Ortası y = 0 düzlemindedir."""
    (cx, cy), rings = orta, []
    for k in range(2 * kat + 1):
        a = math.pi / 2 * (k / kat - 1)
        share = 1 - daralma * (1 - math.cos(a))
        rings.append([m.bm.verts.new((cx + (x - cx) * share, -kalin * math.sin(a), cy + (y - cy) * share)) for x, y in cizgi])
    faces = m._stitch(rings, len(cizgi))
    faces += [m.bm.faces.new(rings[0]), m.bm.faces.new(rings[-1])]
    m._finish(faces, paint, matrix)


def yama(m, cizgi, kalin, paint, matrix=None, orta=(0, 0), kat=4):
    """Kumaş yaması: kenarı yumuşak, yüzü düz levha. İç halkaları sık olduğu için yuvarlak yüzeye yatınca ortası batmaz."""
    (cx, cy), rings = orta, []
    for share, high in [(1.0, 0.0), (0.985, 0.7), (0.94, 1.0)] + [(0.94 * (1 - k / kat), 1.0) for k in range(1, kat)]:
        rings.append([m.bm.verts.new((cx + (x - cx) * share, -kalin * high, cy + (y - cy) * share)) for x, y in cizgi])
    rings.append([m.bm.verts.new((cx, -kalin, cy))])
    m._finish(m._stitch(rings, len(cizgi)), paint, matrix)


def mercek(m, cizgi, kalin, paint, matrix=None, orta=(0, 0), kat=3):
    """Ortasına kadar kavisli bombe: parlak malzemede düz yüz gibi gökyüzünü yansıtmaz. Açık ağız, dil, göz."""
    (cx, cy), rings = orta, []
    for k in range(kat):
        a = math.pi / 2 * k / kat
        rings.append([m.bm.verts.new((cx + (x - cx) * math.cos(a), -kalin * math.sin(a), cy + (y - cy) * math.cos(a))) for x, y in cizgi])
    rings.append([m.bm.verts.new((cx, -kalin, cy))])
    m._finish(m._stitch(rings, len(cizgi)), paint, matrix)


def oyuk(m, cizgi, orta, kalin, dis, ic, matrix=None):
    """Kenarı kalın, önü oyuk tombul biçim: kulak. Oyuğun içi ic rengindedir; cizgi (x, z) noktaları, orta oyuğun merkezi."""
    (cx, cz), rings = orta, []
    profile = [(0.40, 1.00), (0.72, 0.86), (0.93, 0.50), (1.00, 0.0), (0.95, -0.56), (0.84, -0.94), (0.74, -1.00), (0.66, -0.86), (0.50, -0.62), (0.25, -0.50)]
    for share, y in profile:
        rings.append([m.bm.verts.new((cx + (x - cx) * share, y * kalin / 2, cz + (z - cz) * share)) for x, z in cizgi])
    inside = m._stitch(rings[6:], len(cizgi)) + [m.bm.faces.new(rings[-1])]
    m._finish(m._stitch(rings[:7], len(cizgi)) + [m.bm.faces.new(rings[0])] + inside, dis, matrix)
    for face in inside:
        face.material_index = m.slot(ic)


def kedi_kulagi(m, en, boy, dis, ic, matrix=None, kalin=0.36, adim=3):
    """Tombul kedi kulağı: kenarı kalın, içi oyuk ve öteki renkte. Dibinin ortası başlangıç noktasıdır, ucu yukarıda."""
    line = yuvarla([(-0.50 * en, -0.10 * boy), (0.50 * en, -0.10 * boy), (0.41 * en, 0.46 * boy), (0.0, 1.04 * boy), (-0.41 * en, 0.46 * boy)], 0.34, adim)
    oyuk(m, line, (0, 0.34 * boy), en * kalin, dis, ic, matrix)


def tavsan_kulagi(m, en, boy, dis, ic, matrix=None, kalin=0.42, nokta=22, bukum=0.0):
    """Uzun tavşan kulağı; bukum derece olarak arkaya (+Y) kıvrılmasıdır."""
    line = [(en / 2 * math.sin(a) * (0.80 + 0.20 * math.cos(a)) ** -0.35, boy * (0.47 - 0.53 * math.cos(a))) for a in (2 * math.pi * k / nokta for k in range(nokta))]
    pen = m
    if bukum:
        place, turned = matrix or Matrix(), math.radians(bukum)
        far = boy / turned
        pen, matrix = Kalem(m, lambda p: place @ Vector((p.x, far - (far - p.y) * math.cos(turned * p.z / boy), (far - p.y) * math.sin(turned * p.z / boy)))), None
    oyuk(pen, line, (0, 0.50 * boy), en * kalin, dis, ic, matrix)


def seyrek(outline, pay=0.00012):
    """Çizginin gözle görülmeyecek kadar az sapan noktalarını atar: aynı biçim, daha az üçgen."""
    points = [Vector(p[:2]) for p in outline]

    def keep(i, j):
        if j <= i + 1:
            return []
        line = points[j] - points[i]
        far, at = max((abs(line.x * (points[k] - points[i]).y - line.y * (points[k] - points[i]).x) / max(line.length, 1e-9) if line.length > 1e-9 else (points[k] - points[i]).length, k) for k in range(i + 1, j))
        return keep(i, at) + [at] + keep(at, j) if far > pay else []

    return [tuple(points[k]) for k in [0] + keep(0, len(points) - 1) + [len(points) - 1]]


def kesit(m, cizgi, sira, paint, matrix=None, ilk=True, son=True):
    """Aynı (x, y) çizgisinin içeri çekilmiş hâllerini üst üste dizer; sira (içeri, z) çiftleridir. Girintili çizgilerde (bulut, çiçek, kalp) de bozulmaz.

    paint ad ya da sıra aralığı -> ad işlevidir; ilk ve son, uçların kapanıp kapanmayacağıdır."""
    count, normals = len(cizgi), []
    for (x0, y0), (x1, y1) in zip(cizgi[-1:] + cizgi[:-1], cizgi[1:] + cizgi[:1]):
        long = math.hypot(x1 - x0, y1 - y0) or 1.0
        normals.append(((y1 - y0) / long, (x0 - x1) / long))
    if _alan(cizgi) < 0:
        normals = [(-x, -y) for x, y in normals]
    rings = [[m.bm.verts.new((x - nx * inset, y - ny * inset, z)) for (x, y), (nx, ny) in zip(cizgi, normals)] for inset, z in sira]
    bands = [m._stitch([low, high], count) for low, high in zip(rings, rings[1:])]
    caps = ([m.bm.faces.new(rings[0])] if ilk else []) + ([m.bm.faces.new(rings[-1])] if son else [])
    m._finish([face for band in bands for face in band] + caps, paint(0) if callable(paint) else paint, matrix)
    if callable(paint):
        for i, band in enumerate(bands):
            for face in band:
                face.material_index = m.slot(paint(i))
        if son:
            caps[-1].material_index = m.slot(paint(len(bands)))
    for face in caps:
        face.smooth = False


def pahli(m, cizgi, alt, ust, paint, r=0.004, matrix=None, kat=3):
    """Kenarları yuvarlak levha: (x, y) çizgisi z boyunca alt'tan ust'e uzar."""
    r = min(r, (ust - alt) * 0.499)
    steps = [math.pi / 2 * k / kat for k in range(kat + 1)]
    kesit(m, cizgi, [(r * (1 - math.sin(a)), alt + r * (1 - math.cos(a))) for a in steps] + [(r * (1 - math.cos(a)), ust - r * (1 - math.sin(a))) for a in steps], paint, matrix)


def minik_kalp(m, en, kalin, paint, matrix=None):
    sisir(m, kalp_cizgisi(en, 28), kalin, paint, matrix, kat=2, daralma=0.40)


def minik_fiyonk(m, en, paint, matrix=None, dugum=None, kuyruk=True, kat=2):
    """Uzaktan görülen ya da çok sayıda olan yerler için az üçgenli fiyonk."""
    r, place = en / 2, matrix or Matrix()
    for s in (-1, 1):
        loop = [(0.0, 0.0), (0.30, 0.30), (0.78, 0.48), (1.04, 0.26), (1.04, -0.24), (0.78, -0.46), (0.30, -0.28)]
        sisir(m, yuvarla([(s * x * r, y * r) for x, y in loop][::s], 0.40, 2), r * 0.34, paint, place, kat=kat, daralma=0.42)
        if kuyruk:
            tail = [(s * -0.05, -0.04), (s * 0.42, -0.86), (s * 0.59, -0.72), (s * 0.78, -0.76), (s * 0.24, 0.02)]
            sisir(m, yuvarla([(x * r, y * r) for x, y in tail][::-s], 0.16, 1), r * 0.14, paint, place, kat=1, daralma=0.10)
    kubbe(m, 1.0, dugum or paint, place @ move(0, -r * 0.14, 0), olcek=(r * 0.21, r * 0.28, r * 0.25), segments=12)


def cizik(m, noktalar, r, paint, matrix=None, sides=10):
    """İki ucu yuvarlak çizgi: kapalı göz, ağız, bıyık. (x, z) noktalarından geçer, yarısı yüzeye gömülüdür."""
    points = [Vector((x, -r * 0.45, z)) for x, z in noktalar]
    first, last = (points[0] - points[1]).normalized(), (points[-1] - points[-2]).normalized()
    path = [points[0] + first * r * 0.95, points[0] + first * r * 0.70] + points + [points[-1] + last * r * 0.70, points[-1] + last * r * 0.95]
    m.tube(path, [r * 0.28, r * 0.74] + [r] * len(points) + [r * 0.74, r * 0.28], paint, sides=sides, matrix=matrix)


def surat(m, en, ifade="mutlu", matrix=None, adim=12, parca=24, kabarik=1.0):
    """Yakından bakılan iri yüz: kawaii.yuz ile aynı oranlar, daha pürüzsüz çizgiler. m bir yapis() kalemi olmalıdır (ince >= parca)."""
    at = matrix or Matrix()
    deep, line = en * 0.026 * kabarik, en * 0.0150
    for s in (-1, 1):
        eye = at @ move(s * en * 0.262, 0, en * 0.055)
        if ifade == "uykulu" or ifade == "kirpan" and s > 0:
            cizik(m, [(en * 0.084 * math.cos(a), en * 0.030 - en * 0.072 * math.sin(a)) for a in (math.pi * k / adim for k in range(adim + 1))], line * 1.15, "goz_siyah", eye)
        elif ifade == "nese":
            cizik(m, [(en * 0.082 * math.cos(a), -en * 0.030 + en * 0.074 * math.sin(a)) for a in (math.pi * k / adim for k in range(adim + 1))], line * 1.15, "goz_siyah", eye)
        else:
            kubbe(m, 1.0, "goz_siyah", eye, olcek=(en * 0.077, deep, en * 0.102), segments=parca)
            kubbe(m, 1.0, "sut", eye @ move(-en * 0.022, -deep * 0.80, en * 0.040), olcek=(en * 0.031, deep * 0.42, en * 0.036), segments=max(10, parca // 2))
            kubbe(m, 1.0, "sut", eye @ move(en * 0.029, -deep * 0.80, -en * 0.040), olcek=(en * 0.0155, deep * 0.34, en * 0.0165), segments=10)
        kubbe(m, 1.0, "yanak", at @ move(s * en * 0.418, 0, -en * 0.080), olcek=(en * 0.083, deep * 0.50, en * 0.053), segments=max(12, parca * 2 // 3))
    low = -en * 0.055
    if ifade == "gulen":
        cizik(m, [(-en * 0.082 * math.cos(a), low + en * 0.012 - en * 0.074 * math.sin(a)) for a in (math.pi * k / adim for k in range(adim + 1))], line, "goz_siyah", at)
    elif ifade in ("nese", "kahkaha"):
        half = [(en * 0.118 * math.cos(a), low + en * 0.022 + en * 0.130 * math.sin(a)) for a in (math.pi + math.pi * k / 14 for k in range(15))]
        mercek(m, yuvarla(half, 0.30, 2), deep * 0.95, "goz_siyah", at, orta=(0, low - en * 0.030), kat=4)
        mercek(m, [(x, z + low - en * 0.068) for x, z in oval(en * 0.130, en * 0.060, 18)], deep * 1.20, "cilek", at, orta=(0, low - en * 0.068))
    elif ifade == "saskin":
        kubbe(m, 1.0, "goz_siyah", at @ move(0, 0, low - en * 0.030), olcek=(en * 0.036, deep * 0.8, en * 0.046), segments=max(12, parca * 2 // 3))
    else:
        half = max(5, adim * 2 // 3)
        for s in (-1, 1):
            cizik(m, [(s * en * 0.046 - en * 0.046 * math.cos(a), low - en * 0.043 * math.sin(a)) for a in (math.pi * k / half for k in range(half + 1))], line, "goz_siyah", at)


def kubbe(m, r, paint, matrix, olcek=(1, 1, 1), segments=20, aci=100):
    """Yüzeye gömülen yarım top: görünmeyen arkası çizilmez. Tepesi matrix'in -Y yönüne bakar; olcek (en, derinlik, boy)."""
    steps = max(3, segments // 4 + 1)
    outline = [(r * math.sin(a), r * math.cos(a)) for a in (math.radians(aci * (1 - k / steps)) for k in range(steps + 1))]
    m.lathe(outline, paint, segments=segments, matrix=matrix @ ON @ Matrix.Diagonal((olcek[0], olcek[2], olcek[1], 1)))


def dilimli(m, rings, paint, kol, segments, power=2.0, matrix=None, faz=0.0):
    """Çiçek ya da balkabağı gibi dilimli gövde. Kesitler (yarı en, yarı boy, yükseklik, çukurluk[, x, y]); çukurluk dilim aralarının payıdır."""
    made = []
    for a, b, z, deep, *shift in rings:
        x, y = shift or (0.0, 0.0)
        if a < 1e-5:
            made.append([m.bm.verts.new((x, y, z))])
            continue
        loop = []
        for s in range(segments):
            t = 2 * math.pi * s / segments
            c, d = math.cos(t), math.sin(t)
            u = 2 * ((kol * t / (2 * math.pi) + faz) % 1.0) - 1
            size = (abs(c) ** power + abs(d) ** power) ** (-1 / power) * (1 - deep * abs(u) ** 2.2)
            loop.append(m.bm.verts.new((x + a * c * size, y + b * d * size, z)))
        made.append(loop)
    faces = m._stitch(made, segments)
    faces += [m.bm.faces.new(loop) for loop in (made[0], made[-1]) if len(loop) > 2]
    m._finish(faces, paint, matrix)


def kumas(m, yer, satir, sutun, paint, kapali=True, matrix=None):
    """Izgaradan kumaş: yer(i, t) i. satırın t (0-1) payındaki noktasını verir. paint ad ya da satır aralığı -> ad işlevidir. Satırların noktalarını döndürür."""
    grid = [[m.bm.verts.new(yer(i, k / sutun)) for k in range(sutun if kapali else sutun + 1)] for i in range(satir + 1)]
    bands = [[m.bm.faces.new((low[k], low[(k + 1) % len(low)], high[(k + 1) % len(low)], high[k])) for k in range(sutun)] for low, high in zip(grid, grid[1:])]
    m._finish([face for band in bands for face in band], paint(0) if callable(paint) else paint, matrix)
    if callable(paint):
        for i, band in enumerate(bands):
            for face in band:
                face.material_index = m.slot(paint(i))
    return grid


def etek(m, yol, ust, alt, paint, dalga=0.012, boy=0.06, kapali=True, matrix=None, kat=4, acilma=0.0, nokta=8):
    """Büzgülü kumaş: (x, y) yolu boyunca ust yüksekliğinden alt yüksekliğine iner, indikçe dalgalanır ve acilma kadar yana açılır."""
    points = [Vector(p) for p in yol] + ([Vector(yol[0])] if kapali else [])
    lengths = [(b - a).length for a, b in zip(points, points[1:])]
    total = sum(lengths)
    count = max(3, round(total / boy)) * nokta
    line, i, walked = [], 0, 0.0
    for k in range(count + (0 if kapali else 1)):
        goal = min(total * k / count, total - 1e-9)
        while walked + lengths[i] < goal and i < len(lengths) - 1:
            walked += lengths[i]
            i += 1
        way = (points[i + 1] - points[i]).normalized()
        line.append((points[i] + way * (goal - walked), Vector((way.y, -way.x)), 2 * math.pi * k / nokta))
    # Son iki sıra kumaşın kıvrılan kenarıdır: etek ucu kalın görünür.
    rows = [(k / kat, 0.0) for k in range(kat + 1)] + [(1.0, 0.0035), (1.0 - 0.10 / kat, 0.0045)]
    grid = []
    for share, inner in rows:
        soft = share ** 0.75
        grid.append([m.bm.verts.new((*(at + out * (dalga * soft * math.cos(wave) + acilma * share - inner)), ust + (alt - ust) * share)) for at, out, wave in line])
    faces = []
    for low, high in zip(grid, grid[1:]):
        for s in range(len(line) if kapali else len(line) - 1):
            faces.append(m.bm.faces.new((low[s], low[(s + 1) % len(line)], high[(s + 1) % len(line)], high[s])))
    m._finish(faces, paint, matrix)


def tarak(m, en, boy, adet, kalin, paint, matrix=None, dis=None):
    """Dantel şeridi: üst kenarı z = 0'da düz, alt kenarı yarım yuvarlak dişli. Önü -Y'ye bakar, arkası y = 0'da."""
    dis = dis or en / adet / 2
    line = [(-en / 2, 0.0)]
    for k in range(adet):
        x = -en / 2 + en * (k + 0.5) / adet
        line += [(x - en / adet / 2 * math.cos(a), -boy + dis - dis * math.sin(a)) for a in (math.pi * i / 8 for i in range(0 if k == 0 else 1, 9))]
    line += [(en / 2, 0.0)]
    m.prism(line[::-1] if _alan(line) < 0 else line, 0.0, kalin, paint, radius=min(0.0012, kalin * 0.4), steps=1, matrix=(matrix @ ON) if matrix else ON)


def esit(line, adet, tur=2):
    """Kapalı çizgiyi eşit aralıklı noktalara böler; köşeleri tur kadar yumuşatır."""
    points = [Vector(p) for p in line]
    points.append(points[0])
    lengths = [(q - p).length for p, q in zip(points, points[1:])]
    made, i, gone = [], 0, 0.0
    for k in range(adet):
        goal = sum(lengths) * k / adet
        while gone + lengths[i] < goal:
            gone += lengths[i]
            i += 1
        made.append(points[i].lerp(points[i + 1], (goal - gone) / max(lengths[i], 1e-9)))
    for _ in range(tur):
        made = [(made[k - 1] + made[k] * 2 + made[(k + 1) % adet]) / 4 for k in range(adet)]
    return [tuple(p) for p in made]


def _alan(line):
    return sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(line, line[1:] + line[:1])) / 2


def boru(m, path, radii, paint, sides=16, flat=1.0, wide=(1, 0, 0), matrix=None):
    """Model.tube gibi, ama paint halka sırası -> ad işlevidir: çizgiler dirsekte de düzgün kalır."""
    points, normal, rings = [Vector(p) for p in path], Vector(wide), []
    for i, point in enumerate(points):
        tangent = (points[min(i + 1, len(points) - 1)] - points[max(i - 1, 0)]).normalized()
        normal = (normal - tangent * normal.dot(tangent)).normalized()
        side = tangent.cross(normal)
        rings.append([m.bm.verts.new(point + radii[i] * (normal * math.cos(a) + side * math.sin(a) * flat)) for a in (2 * math.pi * k / sides for k in range(sides))])
    bands = [m._stitch([low, high], sides) for low, high in zip(rings, rings[1:])]
    bands[0].append(m.bm.faces.new(rings[0]))
    bands[-1].append(m.bm.faces.new(rings[-1]))
    m._finish([face for band in bands for face in band], paint(0), matrix)
    for i, band in enumerate(bands):
        for face in band:
            face.material_index = m.slot(paint(i))


def dikis(m, noktalar, boy, r, paint, ara=0.75):
    """Kesik kesik dikiş izi: (x, z) noktalarından geçen yol boyunca kısa ilmekler. ara, boşluğun ilmeğe oranıdır."""
    points = [Vector(p) for p in noktalar]
    lengths = [(b - a).length for a, b in zip(points, points[1:])]
    total = sum(lengths)
    count = max(1, round(total / (boy * (1 + ara))))

    def along(goal):
        for a, b, length in zip(points, points[1:], lengths):
            if goal <= length:
                return a.lerp(b, goal / max(length, 1e-9))
            goal -= length
        return points[-1]

    for k in range(count):
        middle = total * (k + 0.5) / count
        a, b = along(max(0.0, middle - boy / 2)), along(min(total, middle + boy / 2))
        m.tube([(p.x, -r * 0.25, p.y) for p in (a, a.lerp(b, 0.25), a.lerp(b, 0.75), b)], [r * 0.45, r, r, r * 0.45], paint, sides=6)


def pati_ayak(m, r, matrix, paint, parmak=None, ince=20):
    """Kısa, tombul kedi patisi: mobilya ayağı. Tabanı z = 0'da, parmakları -Y'ye bakar."""
    m.puff((r * 1.90, r * 2.10, r * 1.50), (0, 0, r * 0.75), paint, square=(0.80, 0.95), segments=ince, matrix=matrix)
    for x, y in ((-0.56, -0.74), (0.0, -0.94), (0.56, -0.74)):
        m.ball(1.0, (x * r, y * r, r * 0.42), parmak or paint, scale=(r * 0.36, r * 0.38, r * 0.42), segments=min(14, ince), matrix=matrix)


# --- Kırılmayan küçük eşyalar --------------------------------------------------------------------------------------------

@item(kutle=0.32, malzeme="plastik", tasinir=True)
def sampuan(m):
    """Kollarını kaldırmış ayıcık şişe: gövde şampuan, baş burgulu kapak."""
    m.loft(yumusak([(0, 0, 0.0008), (0.0280, 0.0200, 0.0), (0.0350, 0.0250, 0.008), (0.0375, 0.0268, 0.030), (0.0360, 0.0258, 0.056), (0.0315, 0.0230, 0.080),
                    (0.0235, 0.0185, 0.098), (0.0150, 0.0140, 0.105), (0, 0, 0.105)], 2), "renkli", power=2.2, segments=26)
    m.lathe([(0.0160, 0.1000), (0.0180, 0.1035, 0.002), (0.0180, 0.1110, 0.002), (0.0120, 0.1130)], "sut", segments=20)
    m.ball(1.0, (0, 0, 0.1340), "sut", scale=(0.0330, 0.0285, 0.0268), segments=22)
    for s in (-1, 1):
        ear = move(s * 0.0225, 0.002, 0.1550) @ turn("Y", s * 24)
        m.ball(1.0, (0, 0, 0), "renkli", scale=(0.0125, 0.0078, 0.0125), segments=14, matrix=ear)
        m.ball(1.0, (0, -0.0044, 0), "yanak", scale=(0.0076, 0.0046, 0.0076), segments=12, matrix=ear)
        m.ball(1.0, (0, 0, 0), "renkli", scale=(0.0092, 0.0092, 0.0185), segments=12, matrix=move(s * 0.0345, -0.0105, 0.0710) @ turn("Y", s * 26) @ turn("X", 16))
        m.ball(1.0, (0, 0, 0), "renkli", scale=(0.0128, 0.0110, 0.0090), segments=14, matrix=move(s * 0.0190, -0.0225, 0.0088))
        m.ball(1.0, (0, 0, 0), "yanak", scale=(0.0068, 0.0020, 0.0054), segments=12, matrix=move(s * 0.0190, -0.0330, 0.0096))
    yuz(yapis(m, move(0, 0, 0.1335), boya={"beyaz": "sut"}, ince=12), 0.0470)
    yama(yapis(m, move(0, 0, 0.0460), aralik=0.005), oval(0.0430, 0.0500, 22), 0.0014, "sut", kat=3)
    minik_kalp(yapis(m, move(0, 0, 0.0480)), 0.0210, 0.0020, "yanak")
    m.hull([(x * a, y * b, z) for a, b, z in ((0.026, 0.018, 0), (0.035, 0.024, 0.060), (0.030, 0.020, 0.100)) for x in (-1, 1) for y in (-1, 1)])
    m.hull_rings([(0.018, 0.104), (0.031, 0.130), (0.016, 0.1610)], sides=10)


@item(kutle=0.07, malzeme="yumusak", tasinir=True, ses="ordek")
def ordek(m):
    m.loft(yumusak([(0, 0, 0.0002, 0, 0.002), (0.0230, 0.0290, 0.0, 0, 0.002), (0.0350, 0.0430, 0.0080, 0, 0.003), (0.0405, 0.0490, 0.0230, 0, 0.005), (0.0375, 0.0460, 0.0370, 0, 0.007),
                    (0.0270, 0.0350, 0.0480, 0, 0.008), (0.0120, 0.0180, 0.0530, 0, 0.008), (0, 0, 0.0538, 0, 0.008)], 2), "ordek", segments=26)
    m.loft(yumusak([(0.0200, 0.0150, -0.0140), (0.0190, 0.0125, 0.0040), (0.0130, 0.0080, 0.0180), (0.0060, 0.0040, 0.0265), (0, 0, 0.0285)], 2), "ordek", segments=16, matrix=move(0, 0.0420, 0.0370) @ turn("X", -34))
    m.ball(1.0, (0, -0.0170, 0.0680), "ordek", scale=(0.0295, 0.0280, 0.0275), segments=26)
    for s in (-1, 1):
        wing = move(s * 0.0375, -0.0100, 0.0300) @ turn("Z", s * 14) @ turn("X", -62)
        m.loft(yumusak([(0, 0, -0.0125), (0.0046, 0.0080, -0.0100), (0.0072, 0.0125, -0.0030), (0.0082, 0.0145, 0.0080), (0.0076, 0.0132, 0.0190), (0.0058, 0.0098, 0.0290), (0.0032, 0.0055, 0.0370), (0, 0, 0.0400)], 2), "ordek", segments=16, matrix=wing)
    # Tepedeki üç tutam
    for lean, tall in ((-26, 0.0110), (4, 0.0150), (30, 0.0105)):
        tuft = move(0, -0.0150, 0.0935) @ turn("Y", lean)
        m.tube([(0, 0, 0), (0, 0.0005, tall * 0.55), (0, -0.0030, tall)], [0.0034, 0.0028, 0.0010], "ordek", sides=10, matrix=tuft)
    face = yapis(m, move(0, 0, 0.0720))
    for s in (-1, 1):
        face.ball(1.0, (s * 0.0118, 0, 0.0015), "goz_siyah", scale=(0.0043, 0.0018, 0.0060), segments=16)
        face.ball(1.0, (s * 0.0118 - 0.0012, -0.0016, 0.0038), "beyaz", scale=(0.0017, 0.0008, 0.0020), segments=10)
        face.ball(1.0, (s * 0.0196, 0, -0.0070), "yanak", scale=(0.0050, 0.0011, 0.0034), segments=14)
    m.loft(yumusak([(0.0070, 0.0060, -0.0020, 0, 0.006), (0.0130, 0.0115, 0, 0, 0), (0.0110, 0.0100, 0.0030, 0, 0.0005), (0.0050, 0.0050, 0.0052, 0, 0.0020), (0, 0, 0.0056, 0, 0.0025)], 2),
           "turuncu", segments=18, matrix=move(0, -0.0455, 0.0630) @ turn("X", -8))
    m.ball(1.0, (0, -0.0430, 0.0590), "turuncu", scale=(0.0090, 0.0095, 0.0030), segments=14, matrix=turn("X", 12, (0, -0.040, 0.059)))
    m.hull([(0.026 * math.cos(a), 0.003 + 0.036 * math.sin(a), 0.0002) for a in (k * math.pi / 5 for k in range(10))]
           + [(0.040 * math.cos(a), 0.006 + 0.049 * math.sin(a), 0.030) for a in (k * math.pi / 6 for k in range(12))])
    m.hull([(0.024 * math.cos(a), -0.017 + 0.024 * math.sin(a), z) for a in (k * math.pi / 4 for k in range(8)) for z in (0.045, 0.0935)])


@item(kutle=0.10, malzeme="yumusak", tasinir=True, surtunme=0.12)
def sabun(m):
    """Üstünde kocaman pati kabartması, köşesinde köpükler."""
    m.puff((0.083, 0.056, 0.0275), (0, 0, 0.01385), "renkli", square=(0.72, 0.72), segments=32)
    pati(yapis(m, YUKARI, aralik=0.002), 0.0460, 0.0026, "sut", move(-0.0070, 0, -0.0010) @ turn("Y", -8))
    for x, y, z, r in ((0.0300, 0.0110, 0.0215, 0.0092), (0.0210, 0.0195, 0.0205, 0.0070), (0.0375, 0.0010, 0.0165, 0.0066), (0.0268, 0.0040, 0.0262, 0.0046), (0.0385, 0.0125, 0.0140, 0.0062),
                       (0.0290, 0.0215, 0.0130, 0.0068), (0.0110, 0.0245, 0.0170, 0.0050), (0.0345, 0.0090, 0.0302, 0.0036), (0.0410, 0.0060, 0.0060, 0.0050), (0.0190, 0.0265, 0.0080, 0.0054)):
        m.ball(r, (x, y, z), "sut", segments=16 if r > 0.006 else 12)
    m.hull([(x * a, y * b, z) for a, b, z in ((0.032, 0.018, 0.0005), (0.040, 0.026, 0.014), (0.032, 0.018, 0.0275)) for x in (-1, 1) for y in (-1, 1)])


@item(kutle=0.12, malzeme="kagit", tasinir=True)
def tuvalet_kagidi(m):
    """Uyuklayan rulo; ucundan kalpli yaprağı sarkar."""
    m.lathe([(0.0200, 0.0010), (0.0510, 0.0005, 0.007), (0.0520, 0.0140, 0.02), (0.0520, 0.0860, 0.02), (0.0510, 0.0995, 0.007), (0.0390, 0.0990), (0.0384, 0.0983), (0.0378, 0.0990), (0.0310, 0.0988),
             (0.0304, 0.0981), (0.0298, 0.0988), (0.0200, 0.0985)], "beyaz", segments=36)
    m.lathe([(0.0205, 0.0992), (0.0186, 0.0992), (0.0186, 0.0003), (0.0205, 0.0003)], "pembe", segments=24)
    # Yaprak ruloya sarılı başlar, ucuna doğru açılır.
    sheet, rows = [], (0.0030, 0.0965)
    for k in range(11):
        u = k / 10
        a, r = math.radians(-66 + 50 * u), 0.0523 + 0.0090 * max(0.0, u - 0.35) ** 1.6
        sheet.append([m.bm.verts.new((r * math.cos(a), r * math.sin(a), z)) for z in rows])
    faces = [m.bm.faces.new((a[0], b[0], b[1], a[1])) for a, b in zip(sheet, sheet[1:])]
    m._finish(faces, "beyaz", None)
    edge = [Vector(v.co) for v in sheet[-1]]
    m.tube([edge[0], edge[1]], 0.0006, "pembe", sides=6)
    printed = yapis(m, turn("Z", 62), uzak=0.2)
    for z in (0.0230, 0.0410, 0.0590, 0.0770):
        minik_kalp(printed, 0.0120, 0.0011, "pembe", move(0, 0, z))
    yuz(yapis(m, move(-0.0060, 0, 0.0520)), 0.0600, ifade="uykulu")
    m.hull_rings([(0.0520, 0), (0.0520, 0.0995)], sides=18)


@item(kutle=0.30, malzeme="yumusak", tasinir=True)
def havlu(m):
    """Katlı bornoz havlusu: önüne sarkan kapüşonu kedi kulaklı, uyuyan yüzlü. Üst üste dizilir, üstü düz kalır."""
    for k in range(3):
        m.box((0.250 - 0.005 * (k % 2), 0.168, 0.0245), (0.002 * (k % 2), 0.002, 0.01245 + 0.0244 * k), "renkli_mat", radius=0.0120, steps=3)
    # İki yandan dolanan dantelli şerit
    for s in (-1, 1):
        m.tube([(s * 0.0900, 0.002 + y, 0.0379 + z) for y, z in dikdortgen(0.1712, 0.0698, 0.0120, 4)], 0.0104, "sut", sides=10, closed=True, flat=0.24, wide=(1, 0, 0))
        for k in range(8):
            m.ball(1.0, (s * 0.0795, -0.066 + 0.0190 * k, 0.0735), "sut", scale=(0.0070, 0.0090, 0.0013), segments=10)
    hood = [(-0.052, 0.014), (-0.044, 0.004), (0.044, 0.004), (0.052, 0.014), (0.056, 0.050), (0.050, 0.069), (-0.050, 0.069), (-0.056, 0.050)]
    sisir(m, yuvarla(hood, 0.42, 4), 0.0085, "renkli_mat", move(0, -0.0790, 0), kat=3, daralma=0.10, orta=(0, 0.036))
    for s in (-1, 1):
        kedi_kulagi(m, 0.0360, 0.0270, "renkli_mat", "yanak", move(s * 0.0385, -0.0860, 0.0460) @ turn("Y", s * 16))
    yuz(yapis(m, move(0, 0, 0.0300), boya={"beyaz": "sut"}), 0.0640, ifade="uykulu")
    m.hull_box((0.246, 0.166, 0.0735), (0, 0, 0.0368))


def fircalar(m):
    """Ayı kulaklı iki diş fırçası: dipte çaprazlaşır, bardağın ağzına değmeden iki yana yaslanır."""
    for x, y, lean, name in ((0.005, -0.0065, -18, "yanak"), (-0.004, 0.0065, 19, "bebek_mavi")):
        tilt = move(0, y, 0) @ turn("Y", lean, (x, 0, 0.012))
        m.tube([(x, 0, 0.012), (x, 0, 0.060), (x, 0, 0.100), (x, 0, 0.126), (x, 0, 0.134)], [0.0046, 0.0052, 0.0044, 0.0030, 0.0036], name, sides=10, matrix=tilt)
        m.puff((0.0135, 0.0090, 0.0330), (x, 0, 0.1480), name, square=(0.80, 0.90), segments=16, matrix=tilt)
        for s in (-1, 1):
            m.ball(1.0, (x + s * 0.0052, 0.0008, 0.1635), name, scale=(0.0036, 0.0028, 0.0036), segments=10, matrix=tilt)
        for z, tint in ((0.1395, "sut"), (0.1480, name), (0.1565, "sut")):
            m.box((0.0095, 0.0085, 0.0078), (x, -0.0070, z), tint, radius=0.0016, steps=1, matrix=tilt)


@item(pieces=8, seed=31, kutle=0.24, malzeme="seramik", kirilma=2.3, tasinir=True, whole=(fircalar,))
def dis_fircalik(m):
    """Azı dişi biçimli bardak: dört tombul köşe, dalgalı ağız, altta kökleri."""
    side = seyrek(rounded(vessel([(0.0250, 0.0060), (0.0325, 0.0140), (0.0358, 0.0330), (0.0345, 0.0560), (0.0352, 0.0760), (0.0380, 0.0920)], 0.0036)), 0.00025)
    cusps = Kalem(m, lambda p: p + Vector((0, 0, 0.0028 * max(0.0, (p.z - 0.055) / 0.037) ** 2 * math.cos(4 * math.atan2(p.y, p.x) + math.pi))))
    dilimli(cusps, [(r, r, z, 0.11 * min(1.0, z / 0.012) if r > 0.012 else 0.0) for r, z in side], glazed("renkli", "sut"), 4, 36, power=2.3, faz=0.5)
    for k in range(4):
        a = math.pi / 4 + math.pi / 2 * k
        m.ball(1.0, (0.0215 * math.cos(a), 0.0215 * math.sin(a), 0.0100), "renkli", scale=(0.0102, 0.0102, 0.0100), segments=12)
    yuz(yapis(m, move(0, 0, 0.0480), boya={"beyaz": "sut"}, ince=12), 0.0480)
    m.hull_rings([(0.030, 0), (0.035, 0.010), (0.0365, 0.092)])


def parfum_basligi(m):
    """Boyundaki halka, kedi kulaklı kapak ve kurdele."""
    m.lathe([(0, 0.0560), (0.0090, 0.0560, 0.001), (0.0090, 0.0740, 0.001), (0.0120, 0.0745, 0.001), (0.0120, 0.0790, 0.0015), (0, 0.0790)], "pirinc", segments=20)
    m.ball(1.0, (0, 0, 0.0895), "pirinc", scale=(0.0155, 0.0145, 0.0135), segments=22)
    for s in (-1, 1):
        kedi_kulagi(m, 0.0130, 0.0115, "pirinc", "pudra", move(s * 0.0088, 0, 0.0985) @ turn("Y", s * 18), kalin=0.5)
    fiyonk(Kalem(m, Vector), 0.0420, "pudra", move(0, -0.0090, 0.0690))


@item(pieces=7, seed=32, kutle=0.16, malzeme="cam", kirilma=2.2, tasinir=True, whole=(parfum_basligi,))
def parfum(m):
    """Kalp şişe; içindeki parfüm camın arkasından görünür."""
    heart = [(x, y * 1.16) for x, y in kalp_cizgisi(0.0620, 44)]
    tombul(m, heart, 0.0185, "cam_pembe", move(0, 0, 0.0350), kat=4, daralma=0.30)
    tombul(m, [(x * 0.82, y * 0.82) for x, y in heart], 0.0130, "seker", move(0, 0, 0.0345), kat=2, daralma=0.34)
    m.loft([(0.0150, 0.0125, 0.0), (0.0190, 0.0155, 0.0015), (0.0190, 0.0155, 0.0045), (0.0130, 0.0110, 0.0085), (0.0110, 0.0095, 0.0110)], "pirinc", segments=24)
    m.hull_box((0.058, 0.037, 0.066), (0, 0, 0.0332))
    m.hull_rings([(0.012, 0.060), (0.012, 0.104)], sides=8)


@item(kutle=0.03, malzeme="yumusak", tasinir=True)
def sunger(m):
    """Bulut biçimli iki katlı sünger; gözenekleri yumuşak oyuklar gibi durur."""
    cloud = bulut_cizgisi(0.098, 0.064, 48)
    pahli(m, cloud, 0.0005, 0.0092, "nane", r=0.0030, kat=2)
    pahli(m, [(x * 0.985, y * 0.975) for x, y in cloud], 0.0088, 0.0300, "limonata", r=0.0055)
    rng = random.Random(4)
    spots = [(-0.030, -0.014, 0.0040), (-0.018, 0.006, 0.0050), (-0.004, -0.016, 0.0034), (0.010, 0.013, 0.0044), (0.022, -0.008, 0.0050), (0.036, -0.016, 0.0034), (0.006, -0.002, 0.0028), (-0.034, 0.002, 0.0026),
             (-0.012, 0.019, 0.0030), (0.031, 0.004, 0.0028)]
    for x, y, r in spots:
        m.ball(1.0, (x, y, 0.0300), "hardal", scale=(r, r * rng.uniform(0.75, 0.95), 0.0010), segments=12)
    for angle, r, z in ((-100, 0.0036, 0.019), (-76, 0.0026, 0.023), (-60, 0.0032, 0.016), (-122, 0.0028, 0.015), (-20, 0.0034, 0.020), (200, 0.0034, 0.019), (100, 0.0030, 0.020), (60, 0.0036, 0.018)):
        yapis(m, move(0, 0, z) @ turn("Z", angle + 90), uzak=0.2).ball(1.0, (0, 0, 0), "hardal", scale=(r, 0.0010, r), segments=12)
    m.hull_box((0.098, 0.064, 0.030), (0, 0, 0.0152))


def mum_ici(m):
    """Kremalı mum, fitili ve kavanozun kurdelesi: cam kırılınca bütün kalırlar."""
    m.lathe([(0, 0.0060), (0.0290, 0.0060, 0.003), (0.0312, 0.0180, 0.008), (0.0312, 0.0430, 0.003), (0, 0.0440)], "renkli", segments=28)
    for r, z, thick in ((0.0225, 0.0455, 0.0068), (0.0140, 0.0525, 0.0062), (0.0060, 0.0590, 0.0052)):
        m.tube(ring(r, z, 22, wobble=0.0012, waves=5), thick, "sut", sides=10, closed=True)
    m.tube([(0, 0, 0.0580), (0.0006, 0, 0.0660), (0.0026, 0, 0.0710)], 0.0011, "kakao", sides=8)
    for k in range(5):
        a = 2 * math.pi * k / 5 + 0.4
        m.ball(0.0024, (0.0195 * math.cos(a), 0.0195 * math.sin(a), 0.0518), "cilek", segments=10)
    m.lathe([(0.0346, 0.0600), (0.0362, 0.0605), (0.0362, 0.0665), (0.0346, 0.0670)], "cilek", segments=30)
    minik_fiyonk(m, 0.0380, "cilek", move(0, -0.0355, 0.0632), kat=3)


@item(pieces=8, seed=33, kutle=0.24, malzeme="cam", kirilma=2.3, tasinir=True, whole=(mum_ici,))
def mum(m):
    """Tombul kavanozda pasta gibi kremalı mum."""
    m.lathe(seyrek(rounded([(0, 0.0020), (0.0280, 0, 0.003), (0.0350, 0.0090, 0.010), (0.0350, 0.0480, 0.016), (0.0338, 0.0640, 0.006), (0.0352, 0.0760, 0.0012), (0.0324, 0.0760, 0.0012),
                            (0.0316, 0.0640, 0.006), (0.0326, 0.0480, 0.016), (0.0326, 0.0110, 0.008), (0.0260, 0.0052, 0.004), (0, 0.0052)])), "cam_seffaf", segments=30)
    m.hull_rings([(0.0320, 0), (0.0345, 0.007), (0.0345, 0.076)])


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


def cevre(a, b, power, adet, faz=0.0):
    """Yuvarlak köşeli dikdörtgenin çevresinde eşit aralıklı (x, y, dönüş) yerleri; dönüş -Y'yi dışa çevirir. İlki önün ortasındadır."""
    dense = [Vector(around(-math.pi / 2 + 2 * math.pi * k / 720, a, b, power)) for k in range(721)]
    lengths = [(q - p).length for p, q in zip(dense, dense[1:])]
    total, made, i, walked = sum(lengths), [], 0, 0.0
    for k in range(adet):
        goal = total * ((k + faz) % adet) / adet
        if goal < walked:
            i, walked = 0, 0.0
        while walked + lengths[i] < goal and i < 719:
            walked += lengths[i]
            i += 1
        x, y = dense[i].lerp(dense[i + 1], (goal - walked) / max(lengths[i], 1e-9))
        out = [math.copysign((abs(v) / size) ** (power - 1) / size, v) for v, size in ((x, a), (y, b))]
        made.append((x, y, math.degrees(math.atan2(out[0], -out[1]))))
    return made


def serit(m, points, genis, paint, wide=(0, 0, 1), closed=True, matrix=None):
    """Yassı, bombeli hasır şeridi; genis yarı enidir."""
    m.tube(points, genis, paint, sides=6, closed=closed, flat=0.42, wide=wide, matrix=matrix)


def sock(m, place, paint="renkli_mat", other="krem", wide=(1, 0, 0), adim=6, sides=16):
    """Çizgili çorap: koncu çizgili, topuğu ve burnu öteki renkte. Yol koncun ağzından buruna gider, wide yassı yüzün enidir."""
    path = curve(place, adim)
    last = len(path) - 1
    thick = []
    for i in range(last + 1):
        u = i / last
        size = 0.0255 - 0.0010 * u + 0.0065 * math.exp(-((u - 0.50) / 0.11) ** 2) + 0.0045 * math.exp(-((u - 0.86) / 0.12) ** 2)
        thick.append(max(0.0030, size * math.sqrt(max(0.0, 1.0 - max(0.0, (u - 0.86) / 0.14) ** 2))))

    def stripes(i):
        u = (i + 0.5) / last
        return other if u > 0.76 or 0.40 < u < 0.60 or int(u * last / 2) % 2 else paint

    boru(m, path, thick, stripes, sides, flat=0.52, wide=wide)


@item(malzeme="ahsap", katman="sabit")
def camasir_sepeti(m):
    """Hasırdan örülmüş ayıcık: yüzü önünde, kulakları kapağında (sepet_kapagi), içinde dantelli astarı."""
    rows, posts = 14, 24
    for i in range(rows):
        z = 0.031 + 0.0292 * i
        a, b = basket_side(z)
        # Her sıra çubukların bir önünden bir arkasından geçer.
        serit(m, [(*around(t, a, b, out=0.0058 * math.sin(posts / 2 * t + math.pi * (i % 2))), z) for t in (2 * math.pi * k / 48 for k in range(48))], 0.0122, "pembe" if i in (1, 2, 11) else "hasir")
    for k in range(posts):
        t = 2 * math.pi * (k + 0.5) / posts
        low, high = Vector((*around(t, *basket_side(0.0)), 0.004)), Vector((*around(t, *basket_side(BASKET)), BASKET - 0.020))
        aside = Vector(around(t + 0.05, *basket_side(0.0))) - Vector(around(t - 0.05, *basket_side(0.0)))
        serit(m, [low, high], 0.0075, "hasir", wide=(*aside, 0.0), closed=False)
    foot = [(*around(t, *basket_side(0.0)), 0.0125) for t in (2 * math.pi * k / 44 for k in range(44))]
    m.tube(foot, 0.0125, "pembe", sides=10, closed=True)
    m.loft([(0, 0, 0.005), (0.200, 0.170, 0.004), (0.200, 0.170, 0.016), (0, 0, 0.017)], "hasir", power=3.0, segments=32)
    # Ağzından dışarı katlanan astar; ucu dantelli ve büzgülü
    fold = [(-0.0150, 0.4300), (-0.0165, 0.4600), (-0.0130, 0.4850), (-0.0040, 0.4970), (0.0060, 0.4965), (0.0145, 0.4850), (0.0190, 0.4600), (0.0230, 0.4300), (0.0265, 0.4060), (0.0290, 0.3880), (0.0255, 0.3890)]

    def lining(i, t):
        out, z = fold[i]
        hang = max(0.0, (0.4850 - z) / 0.10) if i > 4 else 0.0
        turn_ = 2 * math.pi * t
        x, y = around(turn_, *basket_side(min(z, BASKET)), out=out + 0.0060 * hang * math.cos(18 * turn_))
        return x, y, z - (0.0100 * abs(math.sin(9 * turn_)) if i > 7 else 0.0)

    kumas(m, lining, len(fold) - 1, 108, lambda i: "sut" if i > 7 else "pudra")
    for s in (-1, 1):
        m.tube(curve([(s * 0.219, -0.055, 0.352), (s * 0.244, -0.050, 0.330), (s * 0.252, 0, 0.314), (s * 0.244, 0.050, 0.330), (s * 0.219, 0.055, 0.352)], 3), 0.0100, "sut", sides=10)
        for y in (-0.055, 0.055):
            m.ball(1.0, (s * 0.2260, y, 0.352), "pembe", scale=(0.0110, 0.0150, 0.0150), segments=14)

    # Ayıcığın yüzü örgünün üstünde durur, sepetle birlikte kavislenir.
    def front(p):
        a, b = basket_side(p.z)
        return Vector((p.x, -(b + 0.0105) * (1 - min(0.98, abs(p.x) / (a + 0.012)) ** 3) ** (1 / 3) + p.y, p.z))

    face = Kalem(m, front, ince=22)
    yama(face, oval(0.1360, 0.0980, 30), 0.0070, "sut", move(0, 0, 0.2020), kat=3)
    surat(face, 0.2600, "mutlu", move(0, -0.0040, 0.2380))
    face.ball(1.0, (0, -0.0080, 0.2340), "goz_siyah", scale=(0.0165, 0.0080, 0.0115), segments=18)
    # Yüzün arkası hasır rengi yamayla örtülür: sepetin içine giren kedi göz oyuğu görmesin
    for x, y, z, en, boy in ((0, 0.0005, 0.2020, 0.1340, 0.0960), *((s * a, -0.0029 if a < 0.1 else -0.0034, z, en, boy) for s in (-1, 1) for a, z, en, boy in ((0.0681, 0.2523, 0.0394, 0.0522), (0.1087, 0.2172, 0.0424, 0.0270)))):
        face._finish([face.bm.faces.new([face.bm.verts.new((x + a, y, z + b)) for a, b in oval(en, boy, 20)])], "hasir", None)
    # Dipteki kirliler: kedinin patileri bunların üstünde durur.
    for x, y, a, b, h, turned, name in ((-0.075, 0.050, 0.200, 0.160, 0.075, 20, "bebek_mavi"), (0.080, 0.060, 0.190, 0.150, 0.070, -28, "pembe"), (0.060, -0.075, 0.210, 0.140, 0.080, 14, "sut"),
                                        (-0.085, -0.065, 0.170, 0.150, 0.070, -40, "limonata"), (0.000, 0.005, 0.150, 0.130, 0.095, 62, "pudra")):
        m.puff((a, b, h), (0, 0, 0), name, square=(0.75, 0.70), segments=18, matrix=move(x, y, 0.060) @ turn("Z", turned) @ turn("X", 9))
    # Ağzından sarkan çorap
    sock(m, [(0.196, 0.106, 0.440), (0.226, 0.107, 0.508), (0.258, 0.108, 0.484), (0.262, 0.106, 0.414), (0.258, 0.100, 0.352), (0.256, 0.072, 0.318), (0.256, 0.030, 0.312)], "bebek_mavi", "sut", wide=(0, 1, 0), adim=4)
    m.hull_tub((0.470, 0.410), 0.0, BASKET, wall=0.036, floor=0.055)


@item(malzeme="ahsap", katman="sabit")
def sepet_kapagi(m):
    """Çamaşır sepetinin kapağı: ayıcığın kulakları ve kocaman fiyonku. Başlangıç noktası arkadaki menteşede, kapak -Y yönünde uzanır."""
    a, b = basket_side(BASKET)
    back = move(0, -b, 0)

    def dome(u):
        return 0.012 + 0.036 * (1.0 - u ** 2)

    for i, size in enumerate((0.89, 0.735, 0.58, 0.425, 0.27)):
        points = [(*around(t, a * size, b * size), dome(size) + 0.0040 * math.sin(11 * t + math.pi * (i % 2))) for t in (2 * math.pi * k / 44 for k in range(44))]
        serit(m, points, 0.0135, "pembe" if i == 1 else "hasir", wide=(1, 0, 0), matrix=back)
    m.ball(1.0, (0, 0, dome(0.0) - 0.002), "pudra", scale=(0.0360, 0.0320, 0.0120), segments=20, matrix=back)
    for k in range(22):
        t = 2 * math.pi * (k + 0.5) / 22
        spokes = [Vector((*around(t, a * u, b * u), dome(u))) for u in (1.0, 0.72, 0.44, 0.12 if k % 2 else 0.40)]
        serit(m, spokes, 0.0062, "hasir", wide=(-math.sin(t), math.cos(t), 0), closed=False, matrix=back)
    m.tube([(*around(t, a, b, out=0.001), 0.0085) for t in (2 * math.pi * k / 48 for k in range(48))], 0.0135, "pudra", sides=12, closed=True, matrix=back)
    for s in (-1, 1):
        ear = back @ move(s * 0.1420, -0.0900, 0.0480) @ turn("Y", s * 20) @ turn("X", 6)
        m.ball(1.0, (0, 0, 0), "hasir", scale=(0.0480, 0.0230, 0.0480), segments=22, matrix=ear)
        m.ball(1.0, (0, -0.0125, 0.0020), "pembe", scale=(0.0300, 0.0150, 0.0300), segments=18, matrix=ear)
    fiyonk(Kalem(m, Vector, ince=18), 0.1500, "seker", back @ move(0, 0.0050, 0.0640) @ turn("X", -40))
    m.hull([(x * u * a, -b + y * u * b, z) for u, z in ((1.02, 0.0), (1.02, 0.020), (0.45, 0.050)) for x, y in ((1, 0.8), (0.8, 1), (-0.8, 1), (-1, 0.8), (-1, -0.8), (-0.8, -1), (0.8, -1), (1, -0.8))])


@item(kutle=0.04, malzeme="yumusak", tasinir=True)
def corap(m):
    """Yana yatmış çizgili çorap: kıvrık lastiği, bileğinde kalp, burnunda pati izi."""
    sock(m, [(-0.012, 0.100, 0.0140), (-0.010, 0.050, 0.0140), (-0.006, 0.004, 0.0160), (0.016, -0.026, 0.0160), (0.058, -0.033, 0.0150), (0.098, -0.031, 0.0150)], sides=18)
    cuff = move(-0.0120, 0.0860, 0.0155) @ turn("X", -90)
    dilimli(m, [(0.0262, 0.0130, -0.0010, 0.07), (0.0296, 0.0152, 0.0020, 0.07), (0.0305, 0.0156, 0.0120, 0.07), (0.0296, 0.0150, 0.0215, 0.07), (0.0260, 0.0124, 0.0245, 0.07), (0.0225, 0.0090, 0.0200, 0.0)],
            "krem", 18, 72, matrix=cuff)
    top = yapis(m, YUKARI, uzak=0.2)
    minik_kalp(top, 0.0250, 0.0020, "renkli_mat", move(0.0030, 0, -0.0050) @ turn("Y", 40))
    pati(top, 0.0320, 0.0018, "renkli_mat", move(0.0820, 0, -0.0320) @ turn("Y", 90))
    m.hull_box((0.056, 0.124, 0.026), (-0.010, 0.050, 0.0133))
    m.hull_box((0.112, 0.054, 0.026), (0.046, -0.028, 0.0133))


# --- Mobilya --------------------------------------------------------------------

def kalp_musluk(m, place, paint="seker"):
    """Kalp başlı musluk kulpu; dibi z = 0'da."""
    m.lathe([(0, 0), (0.0230, 0, 0.004), (0.0220, 0.009, 0.004), (0.0125, 0.014, 0.004), (0.0110, 0.028), (0, 0.028)], "pirinc", segments=16, matrix=place)
    tombul(m, kalp_cizgisi(0.062, 32), 0.0165, paint, place @ move(0, 0, 0.0520), kat=3)


@item(malzeme="seramik", katman="sabit")
def kuvet(m):
    """Bulut küvet: dışı kabarık bulut, önünde uyuyan yüz, altında dört kedi patisi.

    İçinin biçimi, kenarı ve musluğun yeri game/world/house.gd ile tap.gd'de yazılıdır."""
    shell = [(0, 0, 0.152), (0.560, 0.205, 0.147), (0.690, 0.285, 0.190), (0.745, 0.330, 0.330), (0.758, 0.343, 0.540), (0.790, 0.372, 0.543), (0.816, 0.396, 0.549),
             (0.830, 0.409, 0.561), (0.834, 0.413, 0.575), (0.829, 0.408, 0.589), (0.814, 0.393, 0.5995), (0.794, 0.372, 0.6025), (0.777, 0.355, 0.598), (0.765, 0.343, 0.586),
             (0.755, 0.334, 0.566), (0.728, 0.314, 0.390), (0.648, 0.256, 0.225), (0.520, 0.170, 0.198), (0, 0, 0.195)]
    m.loft(shell, lambda c, n: "sut" if c.z < 0.5405 and n.x * c.x + n.y * c.y > 0 else "pudra" if c.z > 0.5405 and abs(c.x / 0.762) ** 3.2 + abs(c.y / 0.340) ** 3.2 > 1 else "emaye", power=3.2, segments=64)
    # Bulutun lobları: altta küçükler, üstte büyükler; önün ortasındaki en büyüğünde yüz var. Arkadakiler duvara bakar: basık ve seyrek.
    wall = [(0.147, 0.554, 0.199), (0.190, 0.684, 0.279), (0.330, 0.739, 0.324), (0.540, 0.752, 0.337), (0.620, 0.752, 0.337)]

    def disarida(p):
        # Lobun tabanı teknenin duvarı içinde biter: küvetin içinden kenarı görünmez.
        z = min(max(p.z, wall[0][0]), wall[-1][0] - 1e-6)
        (z0, a0, b0), (z1, a1, b1) = next(pair for pair in zip(wall, wall[1:]) if pair[0][0] <= z < pair[1][0])
        t = (z - z0) / (z1 - z0)
        size = (abs(p.x / (a0 + (a1 - a0) * t)) ** 3.2 + abs(p.y / (b0 + (b1 - b0) * t)) ** 3.2) ** (1 / 3.2)
        return Vector((p.x / min(1.0, size), p.y / min(1.0, size), p.z))

    lobe = Kalem(m, disarida, ince=32)
    rng = random.Random(12)
    for a, b, z, count, r, deep, faz in ((0.706, 0.300, 0.252, 22, 0.108, 0.090, 0.5), (0.752, 0.336, 0.414, 20, 0.136, 0.088, 0.0)):
        for x, y, turned in cevre(a, b, 3.2, count, faz):
            if y < 0 and abs(x) < 0.14:
                continue
            size, back = r * rng.uniform(0.95, 1.05), y > b * 0.8
            deep_ = min(deep, 0.408 - y) if back else deep * (0.74 if y < 0 and abs(x) < 0.30 else 1.0)
            kubbe(lobe, 1.0, "sut", move(x, y, z + rng.uniform(-0.006, 0.006)) @ turn("Z", turned), olcek=(size * 1.08, deep_, size), segments=12 if back else 18, aci=94)
    kubbe(lobe, 1.0, "sut", move(0, -0.3075, 0.356), olcek=(0.225, 0.114, 0.186), segments=32, aci=94)
    surat(yapis(m, move(0, 0, 0.372), ince=24), 0.3000, "uykulu")
    for s in (-1, 1):
        for y in (-1, 1):
            leg = move(s * 0.560, y * 0.262, 0) @ turn("Z", s * 26 if y < 0 else 180 - s * 26)
            m.loft(yumusak([(0.078, 0.078, 0.200), (0.068, 0.068, 0.130), (0.058, 0.060, 0.066), (0.050, 0.050, 0.030)], 2), "sut", segments=16, matrix=leg)
            pati_ayak(m, 0.068, leg @ move(0, -0.012, 0), "sut", "pudra")
    # Gider ve musluk
    m.lathe([(0, 0.197), (0.030, 0.197, 0.001), (0.032, 0.202, 0.001), (0, 0.202)], "pirinc", segments=20, matrix=move(-0.40))
    m.lathe([(0, 0), (0.030, 0, 0.004), (0.027, 0.012, 0.005), (0, 0.014)], "pirinc", segments=20, matrix=move(0.800, 0, 0.600))
    m.tube(curve([(0.800, 0, 0.600), (0.800, 0, 0.745), (0.782, 0, 0.798), (0.735, 0, 0.817), (0.680, 0, 0.805), (0.654, 0, 0.778), (0.650, 0, 0.757)], 3), 0.0170, "pirinc", sides=12)
    m.lathe([(0.0135, 0.0160), (0.0135, 0.0008, 0.001), (0.0220, 0, 0.003), (0.0225, 0.0160, 0.004), (0.0150, 0.0210)], "pirinc", segments=18, matrix=move(0.650, 0, 0.744))
    for y in (-0.088, 0.088):
        kalp_musluk(m, move(0.800, y, 0.601) @ turn("Z", -90))
    m.hull_box((1.40, 0.56, 0.060), (0, 0, 0.170))
    for s in (-1, 1):
        m.hull([(x, s * y, z) for x in (-0.70, 0.70) for y, z in ((0.250, 0.190), (0.340, 0.190), (0.320, 0.420), (0.396, 0.420), (0.345, 0.600), (0.402, 0.600))])
        m.hull([(s * x, y, z) for y in (-0.31, 0.31) for x, z in ((0.620, 0.190), (0.740, 0.190), (0.725, 0.420), (0.805, 0.420), (0.765, 0.600), (0.826, 0.600))])


@item(malzeme="seramik", katman="sabit")
def lavabo(m):
    """Çiçek yapraklı lavabo: teknesi açılmış bir çiçek, ayağının boynunda fiyonk. Teknenin içi ve musluk house.gd ile tap.gd'de yazılıdır."""
    dilimli(m, [(0.128, 0.110, 0.0, 0.10), (0.140, 0.120, 0.010, 0.10), (0.140, 0.120, 0.030, 0.10), (0.118, 0.100, 0.056, 0.08), (0.088, 0.078, 0.100, 0.06), (0.076, 0.068, 0.220, 0.06), (0.074, 0.066, 0.400, 0.06),
                (0.080, 0.072, 0.540, 0.06), (0.104, 0.090, 0.640, 0.06), (0.130, 0.112, 0.690, 0.05)], "emaye", 10, 60, power=2.2)
    dilimli(m, [(0.090, 0.080, 0.664, 0.0), (0.150, 0.122, 0.676, 0.06), (0.205, 0.158, 0.705, 0.09), (0.252, 0.190, 0.752, 0.10), (0.282, 0.213, 0.800, 0.095), (0.296, 0.226, 0.830, 0.085), (0.296, 0.226, 0.842, 0.080),
                (0.288, 0.218, 0.850, 0.070), (0.272, 0.202, 0.8515, 0.040), (0.250, 0.180, 0.848, 0.0), (0.235, 0.165, 0.836, 0.0), (0.200, 0.140, 0.770, 0.0), (0.110, 0.080, 0.735, 0.0), (0, 0, 0.730, 0.0)],
            lambda c, n: "pudra" if n.x * c.x + n.y * c.y > 0 and c.z < 0.8505 or c.z < 0.72 and n.z < 0 else "emaye", 11, 88, power=2.5, faz=0.75)
    m.loft([(0.196, 0.044, 0.800, 0, 0.205), (0.210, 0.055, 0.812, 0, 0.205), (0.210, 0.055, 0.842, 0, 0.205), (0.204, 0.049, 0.8515, 0, 0.205), (0, 0, 0.852, 0, 0.205)], "emaye", power=4.0, segments=40)
    m.lathe([(0, 0.732), (0.020, 0.732, 0.001), (0.022, 0.7365, 0.001), (0, 0.7365)], "pirinc", segments=18)
    m.lathe([(0, 0), (0.024, 0, 0.004), (0.022, 0.010, 0.004), (0, 0.012)], "pirinc", segments=20, matrix=move(0, 0.205, 0.850))
    m.tube(curve([(0, 0.205, 0.850), (0, 0.205, 0.925), (0, 0.192, 0.958), (0, 0.150, 0.973), (0, 0.108, 0.962), (0, 0.086, 0.940), (0, 0.082, 0.925)], 4), 0.0130, "pirinc", sides=14)
    m.lathe([(0.0100, 0.0130), (0.0100, 0.0008, 0.001), (0.0170, 0, 0.003), (0.0175, 0.0130, 0.004), (0.0115, 0.0170)], "pirinc", segments=16, matrix=move(0, 0.082, 0.9145))
    for x in (-0.092, 0.092):
        kalp_musluk(m, move(x, 0.205, 0.850))
    m.tube([(0.0800 * math.cos(a), 0.0720 * math.sin(a), 0.540) for a in (2 * math.pi * k / 32 for k in range(32))], 0.0130, "seker", sides=8, closed=True, flat=0.24, wide=(0, 0, 1))
    fiyonk(Kalem(m, Vector, ince=16), 0.170, "seker", move(0, -0.0730, 0.545))
    m.hull_rings([(0.130, 0), (0.090, 0.66)], sides=10)
    m.hull_tub((0.570, 0.430), 0.700, 0.850, wall=0.060, floor=0.030)
    m.hull_box((0.420, 0.110, 0.150), (0, 0.205, 0.777))


@item(malzeme="seramik", katman="sabit")
def klozet(m):
    """Tombul klozet: kapağında dantelli peluş örtü ve kabarık kalp, haznesinde bulut kapak ve çiçek düğme."""
    m.loft(yumusak([(0.118, 0.205, 0, 0, 0.020), (0.132, 0.220, 0.014, 0, 0.020), (0.126, 0.212, 0.046, 0, 0.022), (0.106, 0.180, 0.090, 0, 0.036), (0.116, 0.182, 0.180, 0, 0.026), (0.162, 0.220, 0.285, 0, -0.018),
                    (0.188, 0.246, 0.345, 0, -0.045), (0.190, 0.248, 0.376, 0, -0.045), (0.180, 0.238, 0.390, 0, -0.045)], 2), "emaye", power=2.3, segments=44)
    # Örtünün fırfırı, sonra peluş kapak
    skirt = [(x, y - 0.045) for x, y in (around(2 * math.pi * k / 60, 0.190, 0.247, 2.3) for k in range(60))]
    etek(m, skirt, 0.4120, 0.3620, "sut", dalga=0.0070, boy=0.058, kat=3, acilma=0.0130, nokta=10)
    m.loft([(0.176, 0.233, 0.391, 0, -0.045), (0.194, 0.251, 0.396, 0, -0.045), (0.200, 0.257, 0.408, 0, -0.045), (0.196, 0.253, 0.421, 0, -0.045), (0.182, 0.239, 0.4285, 0, -0.045), (0.150, 0.205, 0.4305, 0, -0.045), (0, 0, 0.4315, 0, -0.045)],
           "pelus_pembe", power=2.3, segments=48)
    lid = yapis(m, move(0, -0.060, 0) @ YUKARI)
    sisir(lid, kalp_cizgisi(0.190, 48), 0.0030, "seker", kat=2, daralma=0.10)
    dikis(lid, [p for p in kalp_cizgisi(0.232, 48)] + [kalp_cizgisi(0.232, 48)[0]], 0.0120, 0.0013, "sut")
    # Hazne
    pahli(m, dikdortgen(0.384, 0.372, 0.080, 6), -0.352, -0.166, "emaye", r=0.034, matrix=move(0, 0, 0.590) @ ON, kat=5)
    top = birlesik_cizgi([(-0.150, 0, 0.066), (-0.075, -0.030, 0.070), (0, -0.036, 0.072), (0.075, -0.030, 0.070), (0.150, 0, 0.066), (-0.075, 0.030, 0.070), (0, 0.036, 0.070), (0.075, 0.030, 0.070)], 72)
    pahli(m, top, 0.768, 0.8035, "pudra", r=0.0140, matrix=move(0, 0.262, 0), kat=4)
    m.lathe([(0, 0), (0.036, 0, 0.002), (0.034, 0.006, 0.003), (0, 0.007)], "pirinc", segments=24, matrix=move(0, 0.262, 0.8030))
    cicek(m, 0.056, 0.0070, "sut", "limonata", move(0, 0.262, 0.8095) @ YUKARI)
    fiyonk(Kalem(m, Vector, ince=16), 0.150, "seker", move(0, 0.1690, 0.700))
    m.hull_box((0.210, 0.400, 0.330), (0, 0.020, 0.165))
    m.hull([(x * a, -0.045 + y * b, z) for a, b in ((0.110, 0.250), (0.195, 0.140)) for x in (-1, 1) for y in (-1, 1) for z in (0.320, 0.430)])
    m.hull_box((0.400, 0.200, 0.440), (0, 0.262, 0.583))


@item(malzeme="metal", katman="sabit")
def camasir_makinesi(m):
    """Kapağı gülen kedi olan çamaşır makinesi; sağ altında patiyle basılacak iri düğme (ortası x 0.200, z 0.150)."""
    w, d, h = 0.60, 0.56, 0.85
    front = -d / 2
    m.box((w, d, h - 0.022), (0, 0, 0.022 + (h - 0.022) / 2), "sut", radius=0.044, steps=5)
    m.box((w - 0.05, d - 0.05, 0.05), (0, 0, 0.026), "pudra", radius=0.012, steps=2)
    kabart(m, 0.530, 0.108, 0.050, 0.0130, "pudra", move(0, front, 0.764), pay=0.012, kat=3, adim=5)
    # Kapak: kulaklı çerçeve, köpüklü cam, gülen yüz
    door = move(0, front, 0.395)
    out = door @ ON
    for s in (-1, 1):
        kedi_kulagi(m, 0.150, 0.110, "pudra", "seker", door @ move(s * 0.128, -0.018, 0.150) @ turn("Y", s * 32), kalin=0.24, adim=4)
    m.lathe(seyrek(rounded([(0.222, 0), (0.222, 0.020, 0.012), (0.205, 0.040, 0.016), (0.176, 0.038, 0.012), (0.162, 0.016, 0.008), (0.158, 0.004)]), 0.0003), "pudra", segments=52, matrix=out)
    glass = curve([(0.166, 0.006), (0.150, 0.0210), (0.110, 0.0360), (0.055, 0.0440), (0.0, 0.0465)], 3)
    m.lathe([(max(0.0, r), z) for r, z in glass], "gok", segments=40, matrix=out)
    face = yapis(m, door @ move(0, 0, 0.020), ince=24)
    surat(face, 0.2320, "kahkaha")
    # Camın içindeki köpükler
    for x, z, r in ((-0.098, -0.086, 0.020), (-0.066, -0.108, 0.025), (0.100, -0.084, 0.018), (0.070, -0.107, 0.024), (-0.120, -0.052, 0.012), (0.122, -0.048, 0.013), (0.030, -0.124, 0.017), (-0.022, -0.123, 0.018)):
        face.ball(1.0, (x, 0, z - 0.012), "sut", scale=(r, r * 0.5, r), segments=14)
    # Panel: çiçek kadran, üç düğme, küçük ekran
    panel = move(0, front - 0.0130, 0.764)
    cicek(m, 0.076, 0.0130, "seker", "limonata", panel @ move(0.205, 0, 0), yaprak=6)
    for k, name in enumerate(("limonata", "gok", "seker")):
        m.ball(1.0, (0, 0, 0), name, scale=(0.0165, 0.0090, 0.0165), segments=16, matrix=panel @ move(-0.216 + 0.046 * k, 0, 0))
    kabart(m, 0.150, 0.050, 0.016, 0.0040, "goz_siyah", panel @ move(0.046, 0.0010, 0), pay=0.004, kat=2)
    for k in range(3):
        minik_kalp(m, 0.024, 0.0030, "seker" if k < 2 else "sut", panel @ move(0.006 + 0.040 * k, -0.0030, 0))
    # Patiyle basılacak düğme
    button = move(0.200, front, 0.150)
    m.lathe([(0.066, 0), (0.066, 0.008, 0.005), (0.054, 0.012, 0.005), (0.050, 0.004)], "pudra", segments=32, matrix=button @ ON)
    m.lathe([(0.0505, 0.002), (0.0500, 0.020, 0.010), (0.030, 0.027, 0.02), (0, 0.028)], "seker", segments=32, matrix=button @ ON)
    pati(yapis(m, button), 0.062, 0.0034, "sut", move(0, 0, 0.003))
    m.hull([(x * (w / 2 - i), y * (d / 2 - i), z) for x in (-1, 1) for y in (-1, 1) for z, i in ((0.0, 0.02), (h - 0.026, 0.0), (h, 0.026))])


def open_shelves(m, w, d, h, levels, paint, t=0.022, sus="pudra"):
    """Arkası açık raf: boğumlu yuvarlak direkler, dantel kenarlı tahtalar. levels tahtaların üst yüzleridir."""
    for x in (-1, 1):
        for y in (-1, 1):
            spot = move(x * (w / 2 - 0.021), y * (d / 2 - 0.021))
            m.lathe(seyrek(rounded([(0, 0), (0.020, 0, 0.007), (0.0270, 0.020, 0.014), (0.0185, 0.046, 0.010), (0.0190, h - 0.080, 0.006), (0.0245, h - 0.072, 0.005), (0.0245, h - 0.060, 0.005), (0.0120, h - 0.052)]), 0.0003),
                    paint, segments=16, matrix=spot)
            m.ball(1.0, (0, 0, h - 0.0280), "seker", scale=(0.0285, 0.0285, 0.0300), segments=18, matrix=spot)
            m.hull_box((0.036, 0.036, h), (x * (w / 2 - 0.021), y * (d / 2 - 0.021), h / 2))
    for z in levels:
        pahli(m, dikdortgen(w + 0.004, d + 0.004, 0.040, 5), z - t - 0.004, z, sus, r=0.0120)
        tarak(m, w - 0.090, 0.046, 9, 0.009, paint, move(0, -d / 2 + 0.0130, z - t + 0.002), dis=0.030)
        m.hull_box((w - 0.006, d - 0.006, t), (0, 0, z - t / 2))


@item(malzeme="ahsap", katman="sabit")
def banyo_rafi(m):
    w, d, h = 0.66, 0.30, 1.42
    levels = (0.16, 0.54, 0.92, 1.30)
    open_shelves(m, w, d, h, levels, "boya_beyaz")
    # Yanlarda ortası kalpli korkuluklar, tepede bulut
    for x in (-1, 1):
        for z in levels[:3]:
            m.tube([(x * (w / 2 - 0.021), -d / 2 + 0.021, z + 0.090), (x * (w / 2 - 0.021), d / 2 - 0.021, z + 0.090)], 0.0075, "boya_beyaz", sides=10)
            tombul(m, kalp_cizgisi(0.080, 40), 0.0150, "seker", move(x * (w / 2 - 0.021), 0, z + 0.090) @ turn("Z", 90), kat=3)
    pahli(m, bulut_cizgisi(0.560, 0.170, 60), -0.011, 0.011, "boya_beyaz", r=0.0100, matrix=move(0, d / 2 - 0.021, 1.362) @ ON)
    sisir(m, yildiz_cizgisi(0.072), 0.0110, "limonata", move(0.066, d / 2 - 0.0315, 1.380) @ turn("Y", 14), kat=3, daralma=0.45, orta=(0, 0))
    minik_kalp(m, 0.056, 0.0100, "seker", move(-0.072, d / 2 - 0.0315, 1.372) @ turn("Y", -12))


@item(malzeme="cam", katman="sabit")
def ayna(m):
    """Kedi kulaklı yuvarlak duvar aynası; alt kenarını iki pati tutar. Başlangıç noktası ortası, duvar +Y yönünde.

    Cam r = 0.262 ve y = -0.0075'te kalır: yansımayı game/world/mirror.gd, buğuyu bugu.gd tam önüne koyar."""
    lace = birlesik_cizgi([(0.2930 * math.cos(a), 0.2930 * math.sin(a), 0.0200) for a in (2 * math.pi * k / 34 for k in range(34))] + [(0, 0, 0.2960)], 238)
    pahli(m, lace, -0.0120, -0.0010, "sut", r=0.0040, matrix=ON, kat=2)
    m.lathe(seyrek(rounded([(0.2625, -0.0050), (0.2625, 0.0170, 0.004), (0.2720, 0.0265, 0.012), (0.2900, 0.0240, 0.012), (0.2985, 0.0080, 0.010), (0.2960, -0.0060)]), 0.0003), "pudra", segments=60, matrix=ON)
    m.lathe([(0, 0.0075), (0.264, 0.0075)], "ayna", segments=56, matrix=ON)
    for s in (-1, 1):
        kedi_kulagi(m, 0.1700, 0.1200, "pudra", "seker", move(s * 0.1900, -0.0100, 0.2240) @ turn("Y", s * 38), kalin=0.20, adim=5)
        paw = move(s * 0.1080, -0.0190, -0.2660) @ turn("Y", s * -20)
        m.puff((0.0780, 0.0440, 0.0660), (0, 0, 0), "sut", square=(0.95, 0.95), segments=22, matrix=paw)
        for x, z in ((-0.0240, 0.0190), (0.0, 0.0255), (0.0240, 0.0190)):
            m.ball(1.0, (x, -0.0110, z), "sut", scale=(0.0135, 0.0150, 0.0145), segments=14, matrix=paw)
    fiyonk(Kalem(m, Vector, ince=16), 0.1150, "cilek", move(-0.1920, -0.0262, 0.2300) @ turn("Y", -38))
    m.hull_rings([(0.295, -0.012), (0.295, 0.020)], sides=20, matrix=ON)


@item(malzeme="yumusak", katman="sabit")
def paspas(m):
    """Gülümseyen balık paspas. Kedi üstünde yürür: kabartmaları bir iki milimetredir."""
    parts = [[(-0.085 + 0.305 * math.cos(a), 0.232 * math.sin(a)) for a in (2 * math.pi * k / 48 for k in range(48))], (0.255, 0.085, 0.085), (0.255, -0.085, 0.085), (0.300, 0.128, 0.090), (0.300, -0.128, 0.090),
             (0.215, 0.0, 0.060), (-0.030, 0.186, 0.064), (0.030, 0.170, 0.052), (-0.010, -0.190, 0.058)]
    fish = esit(birlesik_cizgi(parts, 720, (0.150, 0.0)), 150, 3)
    pahli(m, fish, 0.0, 0.0085, "sut", r=0.0042, kat=3)
    inner = [tuple(Vector(p) + (Vector(q) - Vector(o)).orthogonal().normalized() * 0.0165) for o, p, q in zip(fish[-1:] + fish[:-1], fish, fish[1:] + fish[:1])]
    pahli(m, esit(inner, 150, 1), 0.0040, 0.0120, "renkli_mat", r=0.0040, kat=3)

    def kordon(line, genis, wide, paint="sut"):
        # İşleme ipi: iki ucu yuvarlak
        line = [Vector(p) for p in line]
        first, last = (line[0] - line[1]).normalized() * genis, (line[-1] - line[-2]).normalized() * genis
        serit(m, [line[0] + first * 0.95, line[0] + first * 0.65] + line + [line[-1] + last * 0.65, line[-1] + last * 0.95], [genis * 0.30, genis * 0.78] + [genis] * len(line) + [genis * 0.78, genis * 0.30], paint, wide=wide, closed=False)

    flat = move(0, 0, 0.0117) @ YUKARI
    # Pullar: sıra sıra yarım halkalar
    for column, x in enumerate((-0.060, 0.010, 0.080, 0.148)):
        count = (4, 3, 2, 1)[column]
        for row in range(count):
            y = (row - (count - 1) / 2) * 0.096
            kordon([(x + 0.040 * math.sin(math.pi * k / 10), y - 0.044 * math.cos(math.pi * k / 10), 0.0118) for k in range(11)], 0.0052, (1, 0, 0))
    for s in (-1, 1):
        for lean in (0.0, 0.5, 1.0):
            kordon(curve([(0.262, s * (0.034 + 0.030 * lean), 0.0118), (0.300, s * (0.060 + 0.052 * lean), 0.0118), (0.342 - 0.014 * lean, s * (0.080 + 0.086 * lean), 0.0118)], 2), 0.0046, (0, 1, 0))
    kordon([(-0.150 + 0.060 * math.cos(a), 0.150 * math.sin(a), 0.0118) for a in (math.radians(-66 + 132 * k / 12) for k in range(13))], 0.0055, (1, 0, 0))
    # Yüz: başı -X'e bakar, önden (-Y) bakınca dik durur.
    m.ball(1.0, (-0.226, 0.046, 0.0120), "goz_siyah", scale=(0.0260, 0.0330, 0.0024), segments=24)
    m.ball(1.0, (-0.235, 0.058, 0.0138), "sut", scale=(0.0098, 0.0112, 0.0014), segments=14)
    m.ball(1.0, (-0.216, 0.032, 0.0138), "sut", scale=(0.0048, 0.0052, 0.0012), segments=12)
    m.ball(1.0, (-0.186, -0.012, 0.0120), "yanak", scale=(0.0270, 0.0175, 0.0018), segments=18)
    kordon([(-0.318 + 0.034 * math.cos(a), -0.022 + 0.030 * math.sin(a), 0.0124) for a in (math.radians(200 + 130 * k / 10) for k in range(11))], 0.0042, (1, 0, 0), "goz_siyah")
    m.hull([(-0.085 + 0.300 * math.cos(a), 0.240 * math.sin(a), z) for a in (2 * math.pi * k / 16 for k in range(16)) for z in (0.0, 0.0120)])
    m.hull([(x, y, z) for x, y in ((0.160, -0.060), (0.160, 0.060), (0.300, 0.215), (0.300, -0.215), (0.385, 0.150), (0.385, -0.150)) for z in (0.0, 0.0120)])


# --- Yeni banyo oyuncakları ----------------------------------------------------------------------------------------------

@item(malzeme="plastik", katman="sabit")
def baskul(m):
    """Kedi başı biçimli tartı. Üstü z = 0.045'te düz; göstergesi (0.12 x 0.045) y = -0.105'te, sayıyı kod yazar."""
    def head(share):
        round_ = [(0.170 * share * math.copysign(abs(math.cos(t)) ** 0.88, math.cos(t)), -0.030 + 0.140 * share * math.copysign(abs(math.sin(t)) ** 0.88, math.sin(t))) for t in (2 * math.pi * k / 48 for k in range(48))]
        return birlesik_cizgi([round_] + [yuvarla([(s * x, y - (1 - share) * 0.10) for x, y in ((0.160 * share, 0.010), (0.150 * share, 0.186), (0.034 * share, 0.090))][::s], 0.30, 5) for s in (-1, 1)], 120, (0, -0.030))

    pahli(m, head(1.0), 0.0080, 0.0420, "pembe", r=0.0110, kat=4)
    pahli(m, head(0.920), 0.0380, 0.0452, "sut", r=0.0020, kat=2)
    for s in (-1, 1):
        ear = yuvarla([(s * 0.130, 0.076), (s * 0.128, 0.140), (s * 0.076, 0.100)][::s], 0.26, 3)
        pahli(m, ear, 0.0440, 0.0462, "seker", r=0.0010, kat=1)
        for x, y in ((s * 0.110, 0.090), (s * 0.110, -0.100)):
            m.lathe([(0.024, 0), (0.026, 0.003, 0.002), (0.024, 0.012)], "seker", segments=16, matrix=move(x, y))
    # Kedi üstüne basar: yüz yassıdır, ama titremesin diye her parçası yüzeyden 1-2 mm yukarıdadır.
    flat = Kalem(m, lambda p: Vector((p.x, p.y, 0.0452 + (p.z - 0.0452) * 0.38)), ince=20)
    surat(flat, 0.2100, "gulen", move(0, 0.0060, 0.0452) @ YUKARI)
    pahli(m, dikdortgen(0.1360, 0.0610, 0.0190, 4), 0.0430, 0.0462, "seker", r=0.0012, matrix=move(0, -0.1050, 0), kat=1)
    pahli(m, dikdortgen(0.1200, 0.0450, 0.0110, 4), 0.0450, 0.0474, "cam_koyu", r=0.0006, matrix=move(0, -0.1050, 0), kat=1)
    m.hull([(x, y, z) for x, y in ((0.110, -0.168), (0.166, -0.110), (0.170, -0.010), (0.142, 0.160), (-0.142, 0.160), (-0.170, -0.010), (-0.166, -0.110), (-0.110, -0.168)) for z in (0.004, 0.0450)])


@item(malzeme="plastik", katman="sabit")
def dis_macunu(m):
    """Yan yatmış tombul diş macunu; ağzı -X'te (z 0.026) açık, kapağı arkaya devrik. Kedi karnına zıplar."""
    place = turn("Y", 90)
    body = [(-0.0700, 0.0120, 0.0120), (-0.0690, 0.0190, 0.0180), (-0.0640, 0.0265, 0.0240), (-0.0520, 0.0312, 0.0268), (-0.0300, 0.0338, 0.0275), (-0.0050, 0.0345, 0.0272), (0.0220, 0.0350, 0.0245), (0.0480, 0.0358, 0.0185),
            (0.0700, 0.0366, 0.0105), (0.0840, 0.0370, 0.0046), (0.0862, 0.0372, 0.0036), (0.0975, 0.0374, 0.0034), (0.0990, 0.0366, 0.0024)]
    dense = curve(body, 2)
    m.loft([(h, w, x, -max(h, 0.0040), 0) for x, w, h in dense], lambda c, n: "seker" if c.x > 0.0850 else "sut" if c.x < -0.0520 or c.x > 0.0560 else "nane", power=2.1, segments=36, matrix=place)
    for x in (0.0885, 0.0918, 0.0951):
        m.tube([(x, -0.0345, 0.0085), (x, 0.0345, 0.0085)], 0.0011, "sut", sides=6)
    # Boğaz, bilezik ve arkaya devrik kapak
    m.lathe([(0.0125, 0), (0.0125, 0.0080), (0.0165, 0.0090, 0.001), (0.0165, 0.0190, 0.0015), (0.0120, 0.0200, 0.001), (0.0085, 0.0205), (0.0085, 0.0120), (0, 0.0120)], "seker", segments=24, matrix=move(-0.0680, 0, 0.0262) @ turn("Y", -90))
    lid = move(-0.0790, 0, 0.0425) @ turn("Y", 24)
    m.box((0.0060, 0.0120, 0.0060), (0, 0, 0.0010), "seker", radius=0.0020, steps=2, matrix=lid)
    tombul(m, kalp_cizgisi(0.0300, 28), 0.0048, "seker", lid @ move(0.0010, 0, 0.0165) @ turn("Z", -90), kat=2)
    # Ucundaki macun: kıvrık bir damla
    m.loft([(0.0082, 0.0082, 0, 0, 0), (0.0088, 0.0088, 0.0050, 0.0010, 0), (0.0080, 0.0080, 0.0100, 0.0030, 0.0008), (0.0052, 0.0052, 0.0142, 0.0062, 0.0016), (0.0022, 0.0022, 0.0166, 0.0088, 0.0022), (0, 0, 0.0174, 0.0100, 0.0025)],
           "sut", segments=16, matrix=move(-0.0855, 0, 0.0262) @ turn("Y", -90))
    front = yapis(m, move(-0.0020, 0, 0.0270) @ turn("X", -36), uzak=0.2, ince=18, boya={"cilek": "yanak"})
    surat(front, 0.0600, "nese", move(0, 0, 0.0010), adim=8, parca=16)
    side = yapis(m, YUKARI, uzak=0.2)
    for x, y, size in ((0.0385, -0.0170, 0.0130), (0.0400, 0.0150, 0.0100), (-0.0420, 0.0160, 0.0100)):
        minik_kalp(side, size, 0.0010, "sut" if x > 0 else "seker", move(x, 0, -y))
    m.hull([(x, y, z) for x, w, h in ((-0.0690, 0.022, 0.044), (-0.0500, 0.030, 0.0530), (0.0000, 0.032, 0.0545), (0.0450, 0.034, 0.0390), (0.0980, 0.036, 0.0100)) for y in (-w, w) for z in (0.0002, h * 0.62)]
           + [(x, y, h) for x, w, h in ((-0.0690, 0.010, 0.0440), (-0.0500, 0.015, 0.0530), (0.0000, 0.016, 0.0545), (0.0450, 0.020, 0.0390), (0.0980, 0.034, 0.0100)) for y in (-w, w)])


@item(malzeme="plastik", katman="sabit")
def fon_makinesi(m):
    """Oturan domuzcuk biçimli saç kurutma makinesi. Burnu üfler: ağzı -Y'ye bakar, ortası z 0.200; göbek düğmesi z 0.050'de, ön yüzde."""
    # Gövde: oturan karın, ayaklar, kollar
    m.loft(yumusak([(0.040, 0.040, 0.0005), (0.062, 0.060, 0.006), (0.0720, 0.0700, 0.030), (0.0700, 0.0680, 0.060), (0.0580, 0.0560, 0.095), (0.0440, 0.0430, 0.130), (0.0380, 0.0380, 0.150)], 2), "pembe", segments=32)
    for s in (-1, 1):
        foot = move(s * 0.0480, -0.0540, 0.0175) @ turn("Z", s * 20)
        m.ball(1.0, (0, 0, 0), "pembe", scale=(0.0220, 0.0270, 0.0175), segments=18, matrix=foot)
        m.ball(1.0, (0, -0.0225, 0.0010), "seker", scale=(0.0130, 0.0060, 0.0110), segments=14, matrix=foot)
        m.puff((0.0290, 0.0290, 0.0640), (0, 0, 0), "pembe", square=(0.90, 1.0), segments=16, matrix=move(s * 0.0600, -0.0320, 0.0930) @ turn("Y", s * -36) @ turn("X", -30))
    # Göbek düğmesi
    button = move(0, -0.0665, 0.0500)
    m.lathe([(0.0315, -0.004), (0.0315, 0.0040, 0.003), (0.0265, 0.0062, 0.002), (0.0245, 0.0030)], "sut", segments=28, matrix=button @ ON)
    m.lathe([(0.0248, 0.0010), (0.0245, 0.0090, 0.005), (0.0150, 0.0130, 0.010), (0, 0.0135)], "cilek", segments=28, matrix=button @ ON)
    minik_kalp(m, 0.0220, 0.0020, "sut", button @ move(0, -0.0126, 0))
    # Baş: öne bakan tombul boru
    head = move(0, 0, 0.2000) @ ON
    m.lathe(seyrek(rounded([(0, -0.1080), (0.0300, -0.1080, 0.008), (0.0560, -0.0920, 0.030), (0.0720, -0.0300, 0.050), (0.0720, 0.0260, 0.040), (0.0560, 0.0640, 0.024), (0.0400, 0.0760, 0.006), (0, 0.0760)]), 0.0003), "pembe", segments=36, matrix=head)
    m.loft([(0.0380, 0.0310, 0.0700), (0.0415, 0.0345, 0.0760), (0.0420, 0.0350, 0.1020), (0.0405, 0.0335, 0.1120), (0.0360, 0.0290, 0.1160), (0.0330, 0.0260, 0.1130), (0, 0, 0.1120)], "seker", segments=36, matrix=head)
    for s in (-1, 1):
        m.ball(1.0, (s * 0.0150, -0.1120, 0.2000), "goz_siyah", scale=(0.0072, 0.0012, 0.0115), segments=18)
        ear = move(s * 0.0430, -0.0080, 0.2480) @ turn("Y", s * 34) @ turn("X", 20)
        kedi_kulagi(m, 0.0520, 0.0460, "pembe", "seker", ear, kalin=0.34, adim=4)
    face = yapis(m, move(0, 0, 0.2480), uzak=0.3, ince=18)
    for s in (-1, 1):
        face.ball(1.0, (s * 0.0335, 0, 0.0000), "goz_siyah", scale=(0.0078, 0.0030, 0.0102), segments=18)
        face.ball(1.0, (s * 0.0335 - 0.0022, -0.0024, 0.0040), "sut", scale=(0.0031, 0.0013, 0.0036), segments=10)
        face.ball(1.0, (s * 0.0335 + 0.0030, -0.0024, -0.0042), "sut", scale=(0.0016, 0.0010, 0.0017), segments=8)
        face.ball(1.0, (s * 0.0545, 0, -0.0230), "yanak", scale=(0.0088, 0.0018, 0.0062), segments=14)
    # Arkada hava ızgarası ve kıvırcık kuyruk
    for r in (0.0140, 0.0240):
        m.tube([(r * math.cos(a), 0.1085, 0.2000 + r * math.sin(a)) for a in (2 * math.pi * k / 20 for k in range(20))], 0.0020, "seker", sides=6, closed=True)
    m.tube(curve([(0.0100 * math.cos(a) , 0.0640 + 0.0050 * k, 0.0520 + 0.0100 * math.sin(a)) for k, a in ((k, math.radians(80 * k)) for k in range(8))], 3), [0.0052] * 19 + [0.0046, 0.0032, 0.0008], "seker", sides=10)
    m.hull_rings([(0.066, 0.0005), (0.070, 0.050), (0.045, 0.130)], sides=12)
    m.hull_rings([(0.036, -0.104), (0.070, -0.030), (0.070, 0.026), (0.041, 0.112)], sides=12, matrix=head)


@item(kutle=0.12, malzeme="yumusak", kure=0.034, tasinir=True)
def banyo_topu(m):
    """Pastel banyo topu: ortasında ince kuşak, tepesinde çiçek, çevresinde şekerlemeler."""
    r, at = 0.0340, move(0, 0, 0.0340) @ turn("X", 24)
    m.lathe(seyrek(rounded([(r * math.sin(a) - (0.0011 if abs(a - math.pi / 2) < 0.03 else 0.0), r * math.cos(a)) for a in (math.pi * k / 26 for k in range(27))]), 0.00005), "renkli_mat", segments=30, matrix=at)
    m.lathe([(r - 0.0014, -0.0017), (r + 0.0003, -0.0012), (r + 0.0003, 0.0012), (r - 0.0014, 0.0017)], "sut", segments=30, matrix=at)
    top = yapis(m, at @ YUKARI, uzak=0.1, ince=12)
    yama(top, cicek_cizgisi(0.0300, 5, 40), 0.0014, "sut", kat=3)
    kubbe(top, 1.0, "limonata", move(0, -0.0012, 0), olcek=(0.0046, 0.0014, 0.0046), segments=12)
    grain = [(s * 0.0022 + 0.0014 * math.cos(a), 0.0014 * math.sin(a)) for s, start in ((1, -90), (-1, 90)) for a in (math.radians(start + 36 * k) for k in range(6))]
    rng = random.Random(5)
    for k in range(18):
        a, z = 2 * math.pi * k * 0.382, 0.020 - 0.050 * (k + 0.5) / 18
        if abs(z) < 0.0045:
            continue
        spot = at @ turn("Z", math.degrees(a)) @ turn("X", math.degrees(math.asin(z / r))) @ move(0, -r, 0) @ turn("Y", rng.uniform(0, 180))
        mercek(m, grain, 0.0009, ("sut", "limonata", "seker")[k % 3], spot @ move(0, 0.0003, 0), kat=3)


@item(malzeme="plastik", katman="sabit")
def boya_kabi(m):
    """Çiçek biçimli sığ boya kabı: kedi içine basar. Boyanın yüzü z = 0.022'de düz."""
    flower = birlesik_cizgi([(0.0660 * math.cos(a), 0.0660 * math.sin(a), 0.0540) for a in (math.pi / 2 + 2 * math.pi * k / 6 for k in range(6))] + [(0, 0, 0.080)], 108)
    kesit(m, flower, [(0.0180, 0.0), (0.0100, 0.0008), (0.0050, 0.0050), (0.0012, 0.0180), (0.0, 0.0340), (0.0004, 0.0395), (0.0032, 0.0430), (0.0068, 0.0420), (0.0086, 0.0380), (0.0100, 0.0200), (0.0120, 0.0165)], "sut", son=False)
    kesit(m, flower, [(0.0088, 0.0200), (0.0092, 0.0220)], "renkli")
    # Kenardan taşan boya: içeriden çıkar, kenarı aşar, dışarıda üç damla olur.
    line = [Vector(p) for p in flower]
    for middle, wide, drops in ((99, 8.0, ((-0.54, 0.55), (0.02, 1.0), (0.56, 0.74))), (27, 7.0, ((-0.42, 0.90), (0.40, 0.55))), (63, 7.5, ((-0.45, 0.62), (0.30, 1.0)))):
        def spill(i, t):
            u = 2 * t - 1
            at = middle + wide * u
            k, share = int(math.floor(at)), at - math.floor(at)
            here = line[k % 108].lerp(line[(k + 1) % 108], share)
            way = (line[(k + 2) % 108] - line[(k - 1) % 108]).normalized()
            out = Vector((way.y, -way.x))
            edge = max(0.0, 1 - abs(u) ** 6)
            low = 0.0385 - 0.0275 * edge * max([0.10] + [size * math.exp(-((u - spot) / 0.20) ** 4) for spot, size in drops])
            fat = 0.0016 * edge
            path = [(-0.0112, 0.0212), (-0.0102 - fat, 0.0300), (-0.0092 - fat, 0.0385), (-0.0070 - fat * 0.4, 0.0424 + fat), (-0.0032, 0.0432 + fat), (-0.0004 + fat, 0.0398 + fat * 0.6)]
            if i < 6:
                away, z = path[i]
            else:
                f = (i - 5) / 6
                away, z = (fat * (0.8 + 0.9 * f) * math.sqrt(max(0.0, 1 - f ** 5)) - 0.0004 - 0.0010 * max(0.0, (0.030 - (0.0390 + (low - 0.0390) * f)) / 0.03), 0.0390 + (low - 0.0390) * f)
            return here.x + out.x * away, here.y + out.y * away, z
        kumas(m, spill, 11, 34, "renkli", kapali=False)
    # Dış yanda minik kalpler
    for k in range(3):
        minik_kalp(yapis(m, turn("Z", 120 * k), uzak=0.3), 0.0240, 0.0020, "seker", move(0, 0, 0.0200))
    m.hull([(0.104 * math.cos(a), 0.104 * math.sin(a), z) for a in (2 * math.pi * k / 12 for k in range(12)) for z in (0.0, 0.0220)])
    for k in range(6):
        a = math.radians(60 * k)
        m.hull([((r + 0.004) * math.cos(a) - w * math.sin(a), (r + 0.004) * math.sin(a) + w * math.cos(a), z) for r in (0.103, 0.112) for w in (-0.050, 0.050) for z in (0.0, 0.0420)])


@item(malzeme="plastik", katman="sabit")
def balon_makinesi(m):
    """Balina balon makinesi: fıskiyesinin halka ağzı (0, 0, 0.260) yukarı bakar; iri düğmesi sağ önde (x 0.087, y -0.085, z 0.042)."""
    base = birlesik_cizgi([(0.098 * math.cos(a), 0.078 * math.sin(a), 0.024) for a in (2 * math.pi * (k + 0.5) / 16 for k in range(16))] + [[(0.100 * math.cos(a), 0.080 * math.sin(a)) for a in (2 * math.pi * k / 32 for k in range(32))]], 96)
    pahli(m, base, 0.0, 0.0240, "sut", r=0.0100, kat=3)
    # Gövde: karnı beyaz, tombul damla; kuyruğu sağda yukarı kıvrılır.
    body = move(-0.0080, 0, 0.0200)
    m.loft(yumusak([(0.050, 0.042, 0.0), (0.082, 0.066, 0.012), (0.0960, 0.0770, 0.040), (0.0980, 0.0790, 0.068), (0.0900, 0.0740, 0.100), (0.0700, 0.0590, 0.128), (0.0380, 0.0330, 0.146), (0, 0, 0.151)], 2),
           lambda c, n: "sut" if c.z < 0.0600 else "gok", segments=40, power=2.15, matrix=body)
    m.tube(curve([(0.060, 0.010, 0.080), (0.090, 0.012, 0.086), (0.108, 0.012, 0.112), (0.105, 0.012, 0.140)], 4), [0.0420, 0.0390, 0.0350, 0.0310, 0.0270, 0.0235, 0.0205, 0.0180, 0.0160, 0.0140, 0.0125, 0.0115, 0.0100], "gok", sides=18)
    fluke = move(0.1050, 0.0120, 0.1360) @ turn("Y", 6)
    for s in (-1, 1):
        m.loft(yumusak([(0, 0, -0.0060), (0.0130, 0.0090, 0.0040), (0.0165, 0.0100, 0.0180), (0.0130, 0.0080, 0.0320), (0.0055, 0.0045, 0.0420), (0, 0, 0.0450)], 2), "gok", segments=16, matrix=fluke @ turn("Y", s * 52))
        fin = move(-0.0080 + s * 0.0780, -0.0420, 0.0560) @ turn("Z", s * 30) @ turn("Y", s * 128)
        m.loft(yumusak([(0.0120, 0.0080, -0.0040), (0.0170, 0.0090, 0.0120), (0.0140, 0.0075, 0.0280), (0.0060, 0.0040, 0.0380), (0, 0, 0.0410)], 2), "gok", segments=14, matrix=fin)
    front = yapis(m, move(-0.0080, 0, 0.0980), uzak=0.3, ince=22)
    surat(front, 0.1280, "mutlu", adim=10, parca=20)
    # Karındaki oluklar
    for z, wide in ((0.0310, 0.0400), (0.0400, 0.0470), (0.0490, 0.0530)):
        cizik(front, [(x * wide, z - 0.0980 + 0.004 * x * x) for x in (k / 7 - 1 for k in range(15))], 0.0014, "gok", sides=6)
    # Tepesindeki fıskiye ve halka ağız
    m.lathe(seyrek(rounded([(0.0300, 0.160), (0.0170, 0.178, 0.010), (0.0165, 0.205, 0.020), (0.0270, 0.236, 0.016), (0.0360, 0.252, 0.006)]), 0.0002), "sut", segments=28)
    m.tube([(0.0345 * math.cos(a), 0.0345 * math.sin(a), 0.2530) for a in (2 * math.pi * k / 32 for k in range(32))], 0.0075, "seker", sides=12, closed=True)
    m.lathe([(0, 0.2500), (0.0290, 0.2500)], "gok", segments=24)
    for a, tall in ((70, 0.036), (180, 0.040), (290, 0.036)):
        spot = turn("Z", a) @ move(0.0220, 0, 0.1980)
        m.tube(curve([(-0.0100, 0, -0.0060), (0.010, 0, tall * 0.62), (0.026, 0, tall * 0.70), (0.036, 0, tall * 0.30), (0.037, 0, 0.0)], 2), [0.0050, 0.0052, 0.0053, 0.0054, 0.0056, 0.0060, 0.0062, 0.0050, 0.0012], "sut", sides=10, matrix=spot)
    # Yan önde iri düğme
    button = move(0.0800, -0.0760, 0.0300) @ turn("Z", 40) @ turn("X", -48)
    m.lathe([(0.0300, -0.0120), (0.0310, 0.0040, 0.003), (0.0260, 0.0062, 0.002), (0.0240, 0.0030)], "pudra", segments=26, matrix=button @ ON)
    m.lathe([(0.0244, 0.0), (0.0240, 0.0100, 0.006), (0.0140, 0.0150, 0.010), (0, 0.0155)], "seker", segments=26, matrix=button @ ON)
    m.hull_rings([(0.110, 0.0), (0.110, 0.022)], sides=12, matrix=Matrix.Diagonal((1.05, 0.90, 1, 1)))
    m.hull([(-0.008 + a * math.cos(t), b * math.sin(t), z) for a, b, z in ((0.088, 0.070, 0.024), (0.098, 0.079, 0.088), (0.070, 0.059, 0.148), (0.030, 0.028, 0.168)) for t in (2 * math.pi * k / 12 for k in range(12))])
    m.hull_rings([(0.026, 0.165), (0.026, 0.215), (0.040, 0.250), (0.040, 0.259)], sides=10)


@item(malzeme="yumusak", katman="sabit")
def bornoz(m):
    """Askıda kedi kulaklı bornoz. Başlangıç askının duvardaki noktası (üst orta); duvar +Y yönünde, eteği z = -0.95'e iner."""
    # Askı: kalp tabanlı kanca ve bornozun ilmeği
    sisir(m, kalp_cizgisi(0.0700, 36), 0.0130, "seker", move(0, -0.0010, -0.0100), kat=3, daralma=0.25)
    m.tube(curve([(0, -0.0100, -0.0120), (0, -0.0400, -0.0150), (0, -0.0670, -0.0080), (0, -0.0690, 0.0060)], 3), 0.0065, "seker", sides=10)
    m.ball(0.0105, (0, -0.0690, 0.0080), "seker", segments=14)
    m.tube(curve([(-0.0120, -0.0610, -0.0460), (-0.0130, -0.0560, -0.0250), (0, -0.0530, -0.0070), (0.0130, -0.0560, -0.0250), (0.0120, -0.0610, -0.0460)], 3), 0.0042, "sut", sides=10)
    hang = move(0, -0.0710, 0)
    # Gövde: omuzları düşük, eteği kıvrım kıvrım
    dilimli(m, [(0.060, 0.034, -0.236, 0.0), (0.100, 0.046, -0.262, 0.0), (0.134, 0.052, -0.300, 0.02), (0.146, 0.052, -0.350, 0.04), (0.140, 0.048, -0.440, 0.06), (0.134, 0.045, -0.525, 0.07), (0.146, 0.049, -0.590, 0.09), (0.170, 0.055, -0.720, 0.12),
                (0.186, 0.058, -0.860, 0.14), (0.189, 0.058, -0.905, 0.14)], "pudra", 13, 65, power=2.5, matrix=hang, faz=0.5)
    dilimli(m, [(0.184, 0.055, -0.890, 0.14), (0.196, 0.062, -0.894, 0.13), (0.201, 0.065, -0.912, 0.13), (0.199, 0.064, -0.934, 0.13), (0.190, 0.058, -0.9490, 0.13), (0.176, 0.050, -0.9500, 0.12), (0.168, 0.044, -0.920, 0.10)], "sut", 13, 65, power=2.5, matrix=hang, faz=0.5)
    # Kollar
    for s in (-1, 1):
        arm = curve([(s * 0.092, 0, -0.292), (s * 0.138, -0.002, -0.326), (s * 0.160, -0.006, -0.410), (s * 0.166, -0.008, -0.510), (s * 0.167, -0.008, -0.600)], 3)
        m.tube(arm, [(0.036, 0.041, 0.045, 0.047, 0.047, 0.046, 0.045, 0.044, 0.043, 0.043, 0.043, 0.044, 0.045)[k] for k in range(len(arm))], "pudra", sides=18, flat=0.80, wide=(1, 0, 0), matrix=hang)
        dilimli(m, [(0.036, 0.030, -0.056, 0.0), (0.050, 0.041, -0.054, 0.09), (0.0545, 0.046, -0.042, 0.09), (0.0545, 0.046, -0.014, 0.09), (0.049, 0.040, 0.0, 0.09), (0.034, 0.028, 0.0, 0.0)], "sut", 9, 36, matrix=hang @ move(s * 0.1670, -0.0080, -0.5900) @ turn("Y", s * -2))
    skin = yapis(m, hang, uzak=0.4, ince=18)
    # Şal yaka, kapanan ön, kuşak, cepler
    for path, ends in (([(0.086, -0.268), (0.066, -0.330), (0.036, -0.400), (0.002, -0.462)], (0.0172, 0.0164, 0.0156, 0.0148)), ([(-0.086, -0.268), (-0.062, -0.330), (-0.020, -0.410), (0.010, -0.505), (0.014, -0.620), (0.016, -0.760), (0.018, -0.900)], ())):
        line = [(x, 0.0, z) for x, z in curve(path, 4)]
        skin.tube(line, [0.0180] * (len(line) - len(ends)) + list(ends), "sut", sides=10, flat=0.66, wide=(1, 0, 0))
    waist = [(*around(2 * math.pi * k / 36, 0.1400, 0.0510, 2.5), -0.520) for k in range(36)]
    m.tube(waist, 0.0210, "seker", sides=8, closed=True, flat=0.42, wide=(0, 0, 1), matrix=hang)
    fiyonk(Kalem(m, Vector, ince=18), 0.1450, "seker", hang @ move(0.0120, -0.0590, -0.5200))
    for s in (-1, 1):
        kabart(skin, 0.0900, 0.0880, 0.0300, 0.0070, "pudra", move(s * 0.0920, 0, -0.6980), pay=0.012, kat=2)
        kabart(skin, 0.0980, 0.0210, 0.0100, 0.0120, "sut", move(s * 0.0920, 0, -0.6600), pay=0.006, kat=2)
    pocket = yapis(m, hang, uzak=0.4, ince=12)
    pati(pocket, 0.0540, 0.0030, "seker", move(0.0920, 0, -0.7060))
    minik_kalp(pocket, 0.0480, 0.0035, "seker", move(-0.0920, 0, -0.7040))
    # Kapüşon: tombul uyuyan kedi; boynunda kürklü yaka
    m.loft(yumusak([(0.064, 0.036, -0.284), (0.102, 0.050, -0.268), (0.128, 0.060, -0.226), (0.134, 0.064, -0.168), (0.122, 0.060, -0.106), (0.090, 0.048, -0.064), (0.044, 0.027, -0.044), (0, 0, -0.040)], 2), "pudra", segments=34, power=2.2, matrix=hang @ move(0, -0.0040, 0))
    m.tube([(*around(2 * math.pi * k / 40, 0.0980, 0.0480, 2.3), -0.2720 - 0.010 * math.sin(2 * math.pi * k / 40) * -1) for k in range(40)], 0.0225, "sut", sides=12, closed=True, matrix=hang)
    for s in (-1, 1):
        kedi_kulagi(m, 0.0960, 0.0840, "pudra", "seker", hang @ move(s * 0.0860, -0.0040, -0.0820) @ turn("Y", s * 30), kalin=0.34, adim=3)
    surat(yapis(m, hang @ move(0, 0, -0.1580), uzak=0.4, ince=20), 0.2050, "uykulu", adim=10, parca=20)
    m.hull([(s * a, b, h) for s in (-1, 1) for a, h in ((0.050, -0.042), (0.125, -0.110), (0.190, -0.300), (0.210, -0.600), (0.200, -0.945)) for b in (-0.122, -0.006)])
