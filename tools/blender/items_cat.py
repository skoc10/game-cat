"""Kedinin kendi eşyaları: tırmalama direkleri, tırmanma rafları, yataklar, oyuncaklar."""

import math
import random

import bmesh
from mathutils import Matrix, Vector

from kawaii import YUKARI, birlesik_cizgi, cicek_cizgisi, kalp_cizgisi, sisir, yildiz_cizgisi, yuvarla
from registry import item, move, ring, turn
from shapes import curve

TAM = 2 * math.pi


# --- Dış hatlar -------------------------------------------------------------------------------------------------------

def seyrelt(cizgi, hata=0.0007):
    """Kapalı çizgiden, biçimi bozmadan atılabilecek noktaları atar (üçgen tasarrufu)."""
    count = len(cizgi)

    def kes(bas, son):
        (x0, y0), (x1, y1) = cizgi[bas], cizgi[son % count]
        boy = math.hypot(x1 - x0, y1 - y0) or 1e-9
        uzak, i = max(((abs((x1 - x0) * (y0 - cizgi[k][1]) - (x0 - cizgi[k][0]) * (y1 - y0)) / boy, k) for k in range(bas + 1, son)), default=(0.0, 0))
        return kes(bas, i) + kes(i, son) if uzak > hata else [cizgi[bas]]
    return kes(0, count // 2) + kes(count // 2, count)


def kaydir(cizgi, pay):
    """Kapalı çizgiyi dışa (eksi verilirse içe) kaydırır; çizgi saat yönünün tersinedir."""
    made = []
    for i, (x, y) in enumerate(cizgi):
        (x0, y0), (x1, y1) = cizgi[i - 1], cizgi[(i + 1) % len(cizgi)]
        a, b = math.hypot(x - x0, y - y0) or 1e-9, math.hypot(x1 - x, y1 - y) or 1e-9
        nx, ny = (y - y0) / a + (y1 - y) / b, -(x - x0) / a - (x1 - x) / b
        size = math.hypot(nx, ny) or 1e-9
        # Köşede iki kenarın ortak uzaklığı korunur
        far = pay / max(size / 2, 0.55)
        made.append((x + nx / size * far, y + ny / size * far))
    return made


def daire(r, nokta=24, x=0.0, y=0.0):
    """Çember; saat yönünün tersine."""
    return [(x + r * math.cos(TAM * k / nokta), y + r * math.sin(TAM * k / nokta)) for k in range(nokta)]


def kutu_cizgisi(en, boy, r, adim=4, x=0.0, y=0.0):
    """Köşeleri yuvarlak dikdörtgen."""
    made = []
    for sx, sy, start in ((1, -1, -90), (1, 1, 0), (-1, 1, 90), (-1, -1, 180)):
        for k in range(adim + 1):
            a = math.radians(start + 90 * k / adim)
            made.append((x + sx * (en / 2 - r) + r * math.cos(a), y + sy * (boy / 2 - r) + r * math.sin(a)))
    return made


# --- Yüzeyler ---------------------------------------------------------------------------------------------------------

def orme(m, halkalar, paint, matrix=None, ilk=False, son=False, kapali=False):
    """Eşit sayıda noktası olan halkaları sırayla birbirine örer. ilk ve son: uçtaki halkanın ağzı kapanır; kapali: son halka ilkine bağlanır.

    Geniş düz ağızlarda pahın eğimi gölgeyi bütün yüze yaymasın diye kenardan 8 mm içeriye bir halka daha konur.
    """
    halkalar, wide = [[Vector(p) for p in halka] for halka in halkalar], max(len(halka) for halka in halkalar)

    def genis(halka):
        middle = sum(halka, Vector()) / len(halka)
        return middle, sum((p - middle).length for p in halka) / len(halka)
    if son:
        middle, size = genis(halkalar[-1])
        if size > 0.045:
            halkalar.append([p + (middle - p).normalized() * min(0.008, (middle - p).length * 0.4) for p in halkalar[-1]])
    rows = [[m.bm.verts.new(p) for p in halka] for halka in halkalar]
    faces, caps = m._stitch(rows + ([rows[0]] if kapali else []), wide), []
    for row, wanted in ((rows[0], ilk), (rows[-1], son)):
        if wanted:
            caps.append(m.bm.faces.new(row))
    m._finish(faces + caps, paint, matrix)
    for cap in caps:
        if len(cap.verts) > 24:
            faces += bmesh.ops.triangulate(m.bm, faces=[cap], ngon_method="BEAUTY")["faces"]
        else:
            faces.append(cap)
    return faces


def pahli(low, high, alt, ust, adim=3):
    """Kenarı yumuşak levhanın kesiti: (dışa pay, yükseklik) listesi. alt ve ust kenar yuvarlaklıklarıdır."""
    turns = [math.pi / 2 * k / adim for k in range(adim + 1)]
    made = [(-alt * (1 - math.sin(a)), low + alt * (1 - math.cos(a))) for a in turns] if alt else [(0.0, low)]
    made += [(-ust * (1 - math.cos(a)), high - ust * (1 - math.sin(a))) for a in turns] if ust else [(0.0, high)]
    return [p for i, p in enumerate(made) if i == 0 or math.dist(p, made[i - 1]) > 1e-5]


def katla(m, cizgi, kesit, paint, matrix=None):
    """Bir dış hattı kat kat yükseltir: (dışa pay, yükseklik) katları. Tombul taban, minder, raf hep bundan çıkar."""
    return orme(m, [[(x, y, z) for x, y in kaydir(cizgi, pay)] for pay, z in kesit], paint, matrix, True, True)


def cevre(m, cizgi, kesit, paint, matrix=None):
    """Kapalı kesiti bir dış hattın çevresinde dolaştırır: havuz kenarı, fitil, çerçeve."""
    return orme(m, [[(x, y, z) for x, y in kaydir(cizgi, pay)] for pay, z in kesit], paint, matrix, kapali=True)


def delikli_levha(m, dis, delikler, low, high, paint, kenar=None, r=0.0, adim=2, matrix=None):
    """Delikleri olan levha: karton duvar, kapılı yüz. Bütün hatlar (x, y), saat yönünün tersine; kenar delik ağızlarının rengi."""
    faces, rims = [], []
    kesit = pahli(low, high, r, r, adim)
    for loop, sign in [(dis, 1)] + [(hole, -1) for hole in delikler]:
        rims.append([[m.bm.verts.new((x, y, z)) for x, y in (kaydir(loop, sign * pay) if pay else loop)] for pay, z in kesit])
    for level in (0, -1):
        edges = []
        for rows in rims:
            edges += [m.bm.edges.new((a, b)) for a, b in zip(rows[level], rows[level][1:] + rows[level][:1])]
        filled = bmesh.ops.triangle_fill(m.bm, use_beauty=True, use_dissolve=False, edges=edges, normal=(0, 0, 1))
        faces += [face for face in filled["geom"] if isinstance(face, bmesh.types.BMFace)]
    sides = [m._stitch(rows, len(rows[0])) for rows in rims]
    m._finish(faces + [face for side in sides for face in side], paint, matrix)
    for face in faces:
        face.smooth = False
    if kenar:
        for side in sides[1:]:
            m._paint(side, kenar)


def ormek(m, nokta, satir, sutun, paint, sar_v=False, sar_u=False, matrix=None):
    """nokta(u, v) -> (x, y, z) işlevinden yüzey örer; u ve v 0'dan 1'e gider, sar_* o yönde kapanır."""
    return orme_acik(m, [[nokta(i / satir, j / sutun) for j in range(sutun + (0 if sar_v else 1))] for i in range(satir + (0 if sar_u else 1))], paint, sar_v, sar_u, matrix)


def orme_acik(m, noktalar, paint, sar_v=False, sar_u=False, matrix=None):
    """Satır satır verilen noktalardan ağzı açık yüzey örer."""
    rows = [[m.bm.verts.new(p) for p in row] for row in noktalar]
    wide, faces = len(rows[0]), []
    for low, high in zip(rows, rows[1:] + ([rows[0]] if sar_u else [])):
        for j in range(wide if sar_v else wide - 1):
            k = (j + 1) % wide
            faces.append(m.bm.faces.new((low[j], low[k], high[k], high[j])))
    m._finish(faces, paint, matrix)
    return faces


# --- Eğri yüzeye oturan süsler ----------------------------------------------------------------------------------------

def sar(m, ciz, yuzey, yukselt=0.0):
    """Düz çizilen süsü eğri yüzeye giydirir. ciz() süsü y = 0 düzlemine çizer; yuzey(x, z) -> (nokta, dışa yön)."""
    before = set(m.bm.verts)
    ciz()
    made = [vert for vert in m.bm.verts if vert not in before]
    for vert in made:
        spot, out = yuzey(vert.co.x, vert.co.z)
        vert.co = Vector(spot) + Vector(out) * (yukselt - vert.co.y)
    for face in {face for vert in made for face in vert.link_faces}:
        face.normal_update()


def kure_yuzu(merkez, yari, matrix=None):
    """Elips topun öne (-Y) bakan yüzü."""
    a, b, c = yari

    def yuzey(x, z):
        lon, lat = x / a, z / c
        way = Vector((math.sin(lon) * math.cos(lat), -math.cos(lon) * math.cos(lat), math.sin(lat)))
        spot, out = Vector((way.x * a, way.y * b, way.z * c)) + Vector(merkez), Vector((way.x / a, way.y / b, way.z / c)).normalized()
        return (matrix @ spot, matrix.to_3x3() @ out) if matrix else (spot, out)
    return yuzey


def donel_yuz(profil, aci, s0, merkez=(0.0, 0.0)):
    """Dikey eksende dönen bir biçimin yan yüzü. profil (r, z) noktaları; aci derece (0 = ön), s0 profil boyunca başlangıç uzaklığı."""
    lengths = [0.0]
    for a, b in zip(profil, profil[1:]):
        lengths.append(lengths[-1] + math.dist(a, b))

    def yer(s):
        s = min(max(s, 0.0), lengths[-1])
        i = next((k for k in range(1, len(lengths)) if lengths[k] >= s), len(lengths) - 1)
        t = (s - lengths[i - 1]) / max(lengths[i] - lengths[i - 1], 1e-9)
        (r0, z0), (r1, z1) = profil[i - 1], profil[i]
        return r0 + (r1 - r0) * t, z0 + (z1 - z0) * t
    middle = yer(s0)[0]

    def yuzey(x, z):
        r, high = yer(s0 + z)
        (r0, z0), (r1, z1) = yer(s0 + z - 0.004), yer(s0 + z + 0.004)
        a = math.radians(aci) + x / max(middle, 1e-3)
        away = Vector((math.sin(a), -math.cos(a), 0))
        out = (away * (z1 - z0) + Vector((0, 0, r0 - r1))).normalized()
        return Vector((merkez[0], merkez[1], high)) + away * r, out
    return yuzey


def profil_r(profil, z):
    """(r, z) noktalarından o yükseklikteki yarıçap."""
    for (r0, z0), (r1, z1) in zip(profil, profil[1:]):
        if z0 <= z <= z1:
            return r0 + (r1 - r0) * (z - z0) / max(z1 - z0, 1e-9)
    return profil[0][0] if z < profil[0][1] else profil[-1][0]


def krema(m, profil, ust, etek, damla, sayi, kalin, paint, merkez=(0.0, 0.0), dilim=7, kat=3, tohum=1):
    """Saksının, kekin ağzından damla damla akan krema. ust: (r, z) noktaları içten dışa kenar; etek: damlaların ortalama ucu; damla: boy farkı."""
    rng, count = random.Random(tohum), sayi * dilim
    deep = [rng.uniform(0.55, 1.0) for _ in range(sayi)]
    rows = [[] for _ in range(len(ust) + kat + 2)]
    for j in range(count):
        a, part = TAM * j / count, (j % dilim) / dilim
        c, s = math.cos(a), math.sin(a)
        wave = math.sin(math.pi * part) ** 0.75
        end = etek + damla * 0.5 - damla * wave * deep[j // dilim]
        for i, (r, z) in enumerate(ust):
            rows[i].append((merkez[0] + r * c, merkez[1] + r * s, z))
        start = ust[-1][1]
        for k in range(1, kat + 1):
            z = start + (end + kalin * 0.6 - start) * k / kat
            r = profil_r(profil, z) + kalin
            rows[len(ust) + k - 1].append((merkez[0] + r * c, merkez[1] + r * s, z))
        for i, (out, down) in enumerate(((0.62, 0.0), (-0.3, -0.25))):
            z = end + kalin * down
            r = profil_r(profil, z) + kalin * out
            rows[len(ust) + kat + i].append((merkez[0] + r * c, merkez[1] + r * s, z))
    return orme_acik(m, rows, paint, sar_v=True)


# --- Küçük süsler -----------------------------------------------------------------------------------------------------

def kabart(m, cizgi, kalin, paint, matrix=None, kat=2, daralma=0.40, orta=None):
    """kawaii.sisir'in yüzeye yapışan eşi: görünmeyen arkası örülmez."""
    cx, cy = orta or (sum(p[0] for p in cizgi) / len(cizgi), sum(p[1] for p in cizgi) / len(cizgi))
    rows = []
    for a in (math.pi / 2 * k / kat for k in range(kat + 1)):
        share = 1 - daralma * (1 - math.cos(a))
        rows.append([(cx + (x - cx) * share, -kalin * math.sin(a), cy + (y - cy) * share) for x, y in cizgi])
    orme(m, rows, paint, matrix, son=True)


def kubbe(m, yari, paint, matrix=None, nokta=16, kat=3, merkez=(0.0, 0.0, 0.0)):
    """Yüzeye oturan yarım top: göz, yanak, düğme. yari: (en, kalınlık, boy) yarıları."""
    (a, b, c), (x, y, z) = yari, merkez
    rows = [[(x + a * math.cos(t) * math.cos(u), y - b * math.sin(u), z + c * math.sin(t) * math.cos(u)) for t in (TAM * k / nokta for k in range(nokta))] for u in (math.pi / 2 * i / kat for i in range(kat))]
    orme(m, rows + [[(x, y - b, z)]], paint, matrix)


def kalpcik(m, en, kalin, paint, matrix=None, nokta=22):
    """Az üçgenli kalp kabartması."""
    kabart(m, kalp_cizgisi(en, nokta), kalin, paint, matrix, 2, 0.42)


def yildizcik(m, en, kalin, paint, matrix=None, kat=2, adim=2):
    """Az üçgenli yıldız kabartması."""
    kabart(m, yildiz_cizgisi(en, 0.58, adim=adim), kalin, paint, matrix, kat, 0.50 if kat > 1 else 0.25, (0, 0))


def yassi(m, r, kalin, paint, matrix=None, x=0.0, z=0.0, nokta=18, boy=1.0):
    """Yuvarlak benek; boy 1'den büyükse dikine uzar."""
    kabart(m, [(x + a, z + b * boy) for a, b in daire(r, nokta)], kalin, paint, matrix, 2, 0.30, (x, z))


def cicekcik(m, en, kalin, paint, orta, matrix=None, yaprak=5):
    """Küçük çiçek: taç yaprakları tek parça, göbeği yarım top."""
    kabart(m, cicek_cizgisi(en, yaprak, yaprak * 6), kalin, paint, matrix, 2, 0.38, (0, 0))
    kubbe(m, (en * 0.17, kalin * 0.8, en * 0.17), orta, matrix, 12, 2, (0, -kalin * 0.6, 0))


def patik(m, en, kalin, paint, matrix=None):
    """Az üçgenli pati izi."""
    r = en / 2
    pad = birlesik_cizgi([(0, -r * 0.16, r * 0.40), (-r * 0.30, -r * 0.44, r * 0.30), (r * 0.30, -r * 0.44, r * 0.30)], 24, (0, -r * 0.3))
    kabart(m, pad, kalin, paint, matrix, 2, 0.32)
    for x, z, lean in ((-0.72, 0.14, 24), (-0.27, 0.58, 8), (0.27, 0.58, -8), (0.72, 0.14, -24)):
        c, s = math.cos(math.radians(lean)), math.sin(math.radians(lean))
        kabart(m, [(x * r + a * c - b * s, z * r + a * s + b * c) for a, b in ((r * 0.21 * math.cos(t), r * 0.28 * math.sin(t)) for t in (TAM * k / 12 for k in range(12)))], kalin, paint, matrix, 2, 0.32)


def yama(m, cizgi, kalin, paint, matrix=None, kat=4):
    """Geniş, ince parça: içi halka halka örülür; sar() ile eğri yüzeye sarılınca göbeği çökmez."""
    cx, cy = sum(p[0] for p in cizgi) / len(cizgi), sum(p[1] for p in cizgi) / len(cizgi)
    rings = [[(x, 0.0, y) for x, y in cizgi], [(x, -kalin, y) for x, y in kaydir(cizgi, -kalin * 0.8)]]
    rings += [[(cx + (x - cx) * k / kat, -kalin, cy + (y - cy) * k / kat) for x, y in kaydir(cizgi, -kalin * 0.8)] for k in range(kat - 1, 0, -1)]
    orme(m, rings + [[(cx, -kalin, cy)]], paint, matrix)


def kulakcik(m, en, boy, dis, ic, matrix=None, kalin=0.30):
    """Tombul kedi kulağı: önü çukur ve öbür renkte, arkası bombeli. Dibinin ortası başlangıç noktasıdır, dibi biraz aşağı uzar."""
    half = [(0.50, -0.14), (0.505, 0.06), (0.47, 0.28), (0.39, 0.52), (0.265, 0.76), (0.125, 0.94)]
    line = [(x * en, z * boy) for x, z in half] + [(0.0, boy)] + [(-x * en, z * boy) for x, z in half[::-1]]
    deep, middle = en * kalin, (0.0, boy * 0.30)

    def ring(share, y):
        return [(middle[0] + (x - middle[0]) * share, y, middle[1] + (z - middle[1]) * share) for x, z in line]
    rows = [ring(0.55, deep * 0.62), ring(0.86, deep * 0.42), ring(1.0, 0.0), ring(0.94, -deep * 0.30), ring(0.80, -deep * 0.36), ring(0.70, -deep * 0.20), ring(0.40, -deep * 0.02)]
    made = orme(m, rows, dis, matrix, True, True)
    inner = made[4 * len(line):-2] + made[-1:]
    m._paint(inner, ic)


def kulakciklar(m, en, boy, aralik, dis, ic, matrix=None, yatik=14, kalin=0.30):
    """Bir çift kulak; aralik diplerinin ortaları arasıdır, yatik dışa eğimdir."""
    for s in (-1, 1):
        spot = move(s * aralik / 2, 0, 0) @ turn("Y", s * yatik)
        kulakcik(m, en, boy, dis, ic, matrix @ spot if matrix else spot, kalin)


def fiyonkcuk(m, en, paint, matrix=None, dugum=None, kuyruk=True):
    """kawaii.fiyonk'un az üçgenli eşi."""
    r = en / 2
    for s in (-1, 1):
        loop = [(0.0, 0.0), (0.30, 0.30), (0.78, 0.48), (1.03, 0.24), (1.03, -0.22), (0.78, -0.46), (0.30, -0.28)]
        sisir(m, yuvarla([(s * x * r, y * r) for x, y in loop][::s], 0.42, 2), r * 0.34, paint, matrix, kat=3, daralma=0.42)
        if kuyruk:
            tail = [(s * 0.04, -0.05), (s * 0.44, -0.86), (s * 0.60, -0.70), (s * 0.78, -0.76), (s * 0.24, 0.02)]
            sisir(m, yuvarla([(x * r, y * r) for x, y in tail][::-s], 0.14, 1), r * 0.14, paint, matrix, kat=2, daralma=0.12)
    m.ball(1.0, (0, -r * 0.20, 0), dugum or paint, scale=(r * 0.21, r * 0.22, r * 0.25), segments=12, matrix=matrix)


def surat(m, en, matrix=None, ifade="mutlu", goz="goz_siyah", yanak="yanak", parilti="sut", kabarik=1.0):
    """kawaii.yuz'ün az üçgenli eşi; en iki yanağın dıştan dışa genişliğidir.

    ifade: mutlu (kedi ağzı), gulen (kocaman açık ağız), neseli (gülmekten kapanmış gözler), uykulu, kirpan, saskin.
    Peluşta malzeme sayısı artmasın diye yanak ve göz parıltısı eşyanın kendi kumaşından verilebilir.
    """
    def at(x, z):
        return matrix @ move(x, 0, z) if matrix else move(x, 0, z)
    deep, line = en * 0.030 * kabarik, en * 0.0165
    for s in (-1, 1):
        x, z = s * en * 0.262, en * 0.055
        if ifade in ("uykulu", "neseli") or ifade == "kirpan" and s > 0:
            up = 1 if ifade != "uykulu" else -1
            m.tube([(en * 0.084 * math.cos(a), -deep * 0.5, up * en * 0.074 * math.sin(a)) for a in (math.pi * k / 8 for k in range(9))], line * 1.2, goz, sides=6, matrix=at(x, z - up * en * 0.025))
        else:
            kubbe(m, (en * 0.077, deep, en * 0.101), goz, at(x, z), 18, 3)
            kubbe(m, (en * 0.031, deep * 0.62, en * 0.035), parilti, at(x, z), 12, 2, (-en * 0.022, -deep * 0.56, en * 0.040))
            kubbe(m, (en * 0.015, deep * 0.50, en * 0.016), parilti, at(x, z), 8, 2, (en * 0.028, -deep * 0.62, -en * 0.040))
        kubbe(m, (en * 0.082, deep * 0.55, en * 0.052), yanak, at(s * en * 0.418, -en * 0.080), 14, 2)
    low = -en * 0.055
    if ifade in ("gulen", "neseli"):
        mouth = [(en * 0.092 * math.cos(a), low + en * 0.012 + en * 0.105 * math.sin(a)) for a in (math.pi * (1 + k / 11) for k in range(12))]
        kabart(m, mouth, deep * 0.62, goz, matrix, 1, 0.10)
        kabart(m, [(en * 0.052 * math.cos(t), low - en * 0.058 + en * 0.026 * math.sin(t)) for t in (TAM * k / 12 for k in range(12))], deep * 0.90, yanak, matrix, 1, 0.20)
    elif ifade == "saskin":
        kubbe(m, (en * 0.034, deep * 0.8, en * 0.044), goz, at(0, low - en * 0.03), 14, 2)
    else:
        for s in (-1, 1):
            m.tube([(s * en * 0.046 - en * 0.046 * math.cos(a), -deep * 0.5, -en * 0.042 * math.sin(a)) for a in (math.pi * k / 6 for k in range(7))], line, goz, sides=6, matrix=at(0, low))


class Yol:
    """Noktalardan geçen çizgi: baştan s metre ilerideki yeri ve o yerdeki iki dik yönü verir."""

    def __init__(self, noktalar):
        self.points = [Vector(p) for p in noktalar]
        self.far, self.ways, normal = [0.0], [], None
        for a, b in zip(self.points, self.points[1:]):
            self.far.append(self.far[-1] + (b - a).length)
        self.boy = self.far[-1]
        for i in range(len(self.points)):
            tangent = (self.points[min(i + 1, len(self.points) - 1)] - self.points[max(i - 1, 0)]).normalized()
            normal = tangent.orthogonal() if normal is None else normal
            normal = (normal - tangent * normal.dot(tangent)).normalized()
            self.ways.append((normal, tangent.cross(normal)))

    def __call__(self, s):
        s = min(max(s, 0.0), self.boy)
        i = next((k for k in range(1, len(self.far)) if self.far[k] >= s - 1e-9), len(self.far) - 1)
        t = (s - self.far[i - 1]) / max(self.far[i] - self.far[i - 1], 1e-9)
        (n0, b0), (n1, b1) = self.ways[i - 1], self.ways[i]
        return self.points[i - 1].lerp(self.points[i], t), n0.lerp(n1, t).normalized(), b0.lerp(b1, t).normalized()


def ip_renkleri(tur):
    """Sisal sarımda her altı turdan biri koyudur."""
    return "sisal_koyu" if tur % 6 == 4 else "sisal"


def ip_sar(m, yol, r, kalin=0.018, paint=ip_renkleri, sides=18, matrix=None, adim=3):
    """Direğe sarılı kalın ip: gerçekten sarmal, her tur boğum boğum. r dış yarıçaptır (sayı ya da uzunluğa göre işlev).

    adim, ipin kesitindeki basamak sayısıdır; yakından görünen kalın iplerde artırılır.
    """
    line, size = Yol(yol), r if callable(r) else (lambda s: r)
    turns = max(1, round(line.boy / kalin))
    step, deep = line.boy / turns, kalin * 0.23
    pits = [deep] + [deep * (1 - math.sin(math.pi * k / adim) ** 0.7) if adim > 3 else 0.0 for k in range(1, adim)]
    rows = []
    for i in range(-adim, adim * turns + 1):
        row = []
        for j in range(sides + 1):
            s = step * (i / adim + j / sides)
            inside = 1e-6 < s < line.boy - 1e-6
            s = min(max(s, 0.0), line.boy)
            spot, n, b = line(s)
            a = TAM * j / sides
            wide = size(s) - (pits[i % adim] if inside else deep)
            row.append((spot + wide * (n * math.cos(a) + b * math.sin(a)), s))
        rows.append(row)
    verts, faces, names = {}, [], []

    def vert(i, j):
        if j == sides:
            i, j = i + adim, 0
        if (i, j) not in verts:
            verts[i, j] = m.bm.verts.new(rows[i][j][0] if i < len(rows) else rows[i - adim][sides][0])
        return verts[i, j]
    for i in range(len(rows) - 1):
        for j in range(sides):
            if len({rows[i][j][1], rows[i][j + 1][1], rows[i + 1][j][1], rows[i + 1][j + 1][1]}) == 1:
                continue
            faces.append(m.bm.faces.new((vert(i, j), vert(i, j + 1), vert(i + 1, j + 1), vert(i + 1, j))))
            names.append(paint((i - adim) // adim + 1) if callable(paint) else paint)
    m._finish(faces, names[0], matrix)
    for face, name in zip(faces, names):
        face.material_index = m.slot(name)


def sacak(m, matrix, boy=0.05, paint="sisal", tohum=1, yon=1):
    """Sökülmüş ip ucu: direkten (-Y) ayrılan kalın ip ve ucunda açılan ince teller."""
    rng = random.Random(tohum)
    path = curve([(-yon * boy * 0.55, 0.010, 0.004), (0, -0.002, 0.004), (yon * boy * 0.45, -boy * 0.24, -boy * 0.06), (yon * boy * 0.66, -boy * 0.42, -boy * 0.30)], 3)
    m.tube(path, [0.0068] * (len(path) - 1) + [0.0060], paint, sides=8, matrix=matrix)
    end, way = Vector(path[-1]), (Vector(path[-1]) - Vector(path[-3])).normalized()
    side, other = way.orthogonal().normalized(), way.cross(way.orthogonal().normalized())
    for k in range(11):
        a, wide = k * 2.4, 0.35 + 0.65 * math.sqrt((k + 0.5) / 11)
        out = (side * math.cos(a) + other * math.sin(a)) * wide
        far = boy * rng.uniform(0.62, 0.95)
        m.tube([end - way * 0.004 + out * 0.004, end + way * far * 0.5 + out * far * 0.20, end + way * far + out * far * 0.52 + Vector((0, 0, -far * 0.22))], [0.0021, 0.0018, 0.0007], paint, sides=4, matrix=matrix)


def ponpon(m, r, orta, paint, matrix=None, tutam=200, tohum=3):
    """Tüylü ponpon: bir topun üstünde sık, kısa tutamlar. Uzaktakinde tutam azaltılır."""
    rng, middle, faces = random.Random(tohum), Vector(orta), []
    m.ball(r * 0.85, orta, paint, segments=10, matrix=matrix)
    for k in range(tutam):
        z = 1 - 2 * (k + 0.5) / tutam
        a, flat = k * 2.399963, math.sqrt(1 - z * z)
        way = Vector((flat * math.cos(a), flat * math.sin(a), z))
        side = Matrix.Rotation(rng.uniform(0, TAM), 3, way) @ way.orthogonal().normalized()
        other, wide = way.cross(side), r * 2.3 / math.sqrt(tutam)
        base = [m.bm.verts.new(middle + way * r * 0.79 + (side * math.cos(t) + other * math.sin(t)) * wide) for t in (TAM * i / 3 for i in range(3))]
        tip = m.bm.verts.new(middle + (way + side * rng.uniform(-0.15, 0.15)).normalized() * r * rng.uniform(0.95, 1.05))
        faces += [m.bm.faces.new((base[i], base[(i + 1) % 3], tip)) for i in range(3)]
    m._finish(faces, paint, matrix)


def yay(m, yol, r, tur, kalin, paint, sides=5, matrix=None):
    """Bir yol boyunca kıvrılan yay."""
    line, count = Yol(yol), tur * 10
    path = []
    for k in range(count + 1):
        spot, n, b = line(line.boy * k / count)
        a = TAM * tur * k / count
        path.append(spot + r * (n * math.cos(a) + b * math.sin(a)))
    m.tube(path, kalin, paint, sides=sides, matrix=matrix)


def dikis(m, yol, paint, boy=0.014, ara=0.011, kalin=0.0014, kapali=False, matrix=None):
    """Kesik kesik dikiş izi."""
    line = Yol(list(yol) + ([yol[0]] if kapali else []))
    count = max(1, round(line.boy / (boy + ara)))
    step = line.boy / count
    for k in range(count):
        m.tube([line(step * k + ara * 0.5)[0], line(step * k + ara * 0.5 + step * boy / (boy + ara))[0]], kalin, paint, sides=4, matrix=matrix)


# --- Çarpışma yardımcıları --------------------------------------------------------------------------------------------

def kati_hat(m, cizgi, low, high, pay=0.0, matrix=None):
    """Dış hattın dışbükey zarfı."""
    points = [Vector((x, y, z)) for x, y in (kaydir(cizgi, pay) if pay else cizgi) for z in (low, high)]
    m.hull([matrix @ p for p in points] if matrix else points)


def kati_elips(m, merkez, yari, yan=14):
    """Elips topun dışbükey çarpışması."""
    m.hull([Vector(merkez) + Vector((yari[0] * math.cos(a) * math.cos(b), yari[1] * math.sin(a) * math.cos(b), yari[2] * math.sin(b)))
            for a in (TAM * k / yan for k in range(yan)) for b in (-1.25, -0.65, 0.0, 0.65, 1.25)])


# --- Tırmalama ---------------------------------------------------------------------------------------------------------

@item(malzeme="yumusak", katman="sabit", tirmala=True)
def tirmalama_diregi(m):
    """Çiçek tabanlı sisal direk; tepesinde peluş kedi başı, yanından yaylı ponpon sarkar."""
    cicek = seyrelt(cicek_cizgisi(0.47, 6, 360), 0.0014)
    katla(m, cicek, pahli(0.0, 0.052, 0.010, 0.026, 2), "pelus_pembe")
    katla(m, seyrelt(cicek_cizgisi(0.29, 6, 300), 0.0012), pahli(0.046, 0.074, 0.0, 0.020, 2), "pelus_beyaz")
    for k in range(6):
        kalpcik(m, 0.052, 0.006, "gul", turn("Z", 60 * k) @ move(0, -0.178, 0.051) @ YUKARI)
    ip_sar(m, [(0, 0, 0.066), (0, 0, 0.620)], 0.063, 0.0195, "sisal", 16)
    sacak(m, move(0.030, -0.058, 0.270) @ turn("Z", 28), 0.055, tohum=4)
    sacak(m, move(-0.046, -0.044, 0.470) @ turn("Z", -46), 0.050, tohum=7, yon=-1)

    middle, size = (0, 0, 0.712), (0.150, 0.122, 0.108)
    m.ball(1.0, middle, "pelus_beyaz", scale=size, segments=28)
    face = kure_yuzu(middle, size)
    leke = yuvarla([(0.022, 0.082), (0.030, 0.150), (0.120, 0.160), (0.176, 0.090), (0.130, 0.040), (0.066, 0.030)], 0.5, 4)
    sar(m, lambda: yama(m, leke, 0.0020, "pelus_sari"), face, 0.0004)
    sar(m, lambda: surat(m, 0.176, move(0, 0, -0.012), yanak="gul", parilti="pelus_beyaz"), face, 0.0006)
    kulakciklar(m, 0.104, 0.098, 0.172, "pelus_beyaz", "pelus_pembe", move(0, 0.002, 0.786), yatik=20)
    fiyonkcuk(m, 0.160, "gul", move(0, -0.080, 0.606))
    yay(m, curve([(0.100, 0, 0.660), (0.158, 0, 0.664), (0.186, 0, 0.620), (0.190, 0, 0.520)], 5), 0.0080, 7, 0.0018, "gul")
    ponpon(m, 0.038, (0.190, 0, 0.488), "pelus_sari", tutam=180)

    kati_hat(m, cicek, 0.0, 0.052)
    m.hull_rings([(0.110, 0.050), (0.125, 0.060), (0.110, 0.074)], sides=12)
    m.hull_rings([(0.063, 0.070), (0.063, 0.630)], sides=12)
    kati_elips(m, middle, size)


def dolgun_cicek(m, r, taban, gobek, matrix=None, yaprak=5):
    """Tombul çiçek: her taç yaprağı ayrı bir yastık. Önü -Y'ye bakar."""
    for k in range(yaprak):
        a = TAM * k / yaprak + math.pi / 2
        m.ball(1.0, (0.56 * r * math.cos(a), 0, 0.56 * r * math.sin(a)), taban, scale=(r * 0.45, r * 0.22, r * 0.45), segments=10, matrix=matrix)
    m.ball(1.0, (0, -r * 0.14, 0), gobek, scale=(r * 0.27, r * 0.20, r * 0.27), segments=10, matrix=matrix)


@item(malzeme="yumusak", katman="sabit", tirmala=True)
def tirmalama_kaktus(m):
    """Saksıda peluş kaktüs: gövdesi ve kolları ip sarılı, tepesinde pembe çiçek."""
    side = curve([(0.112, 0.000), (0.138, 0.018), (0.160, 0.070), (0.176, 0.140)], 2) + [(0.182, 0.170)]
    m.lathe([(0, 0.0)] + side, "pelus_pembe", segments=32)
    krema(m, side, [(0.166, 0.176), (0.172, 0.190), (0.186, 0.196), (0.200, 0.188), (0.203, 0.172), (0.193, 0.158)], 0.118, 0.046, 9, 0.0055, "pelus_beyaz", kat=2, tohum=5)
    m.lathe([(0, 0.200), (0.090, 0.199), (0.140, 0.196), (0.168, 0.188), (0.178, 0.172)], "pelus_kahve", segments=24)
    for k, a in enumerate((-54, -18, 18, 54, 140, 220)):
        sar(m, lambda: kalpcik(m, 0.044, 0.006, "gul"), donel_yuz(side, a, 0.062))

    ip_sar(m, [(0, 0, 0.180), (0, 0, 0.560)], 0.092, 0.0225, lambda k: "pelus_nane" if k % 5 == 2 else "kaktus", 16)
    profil = curve([(0.090, 0.552), (0.104, 0.572), (0.112, 0.640), (0.108, 0.730), (0.082, 0.802), (0.040, 0.838), (0.0, 0.846)], 2)
    m.lathe([(0.070, 0.548)] + profil, "kaktus", segments=28)
    sar(m, lambda: surat(m, 0.150, ifade="gulen", yanak="gul", parilti="pelus_beyaz"), donel_yuz(profil, 0, 0.100), 0.0006)
    # Dikenler: üçlü dikiş
    for a, s0 in ((-62, 0.046), (-50, 0.190), (54, 0.045), (60, 0.180), (112, 0.110), (172, 0.080), (228, 0.150), (20, 0.236)):
        def diken():
            for lean in (-44, 0, 44):
                c, n = math.cos(math.radians(lean)), math.sin(math.radians(lean))
                m.tube([(0, -0.0016, 0), (0.015 * n, -0.0022, 0.015 * c)], [0.0021, 0.0012], "pelus_beyaz", sides=5)
        sar(m, diken, donel_yuz(profil, a, s0))
    for s, low, high, far in ((-1, 0.300, 0.500, 0.188), (1, 0.390, 0.600, 0.192)):
        yol = curve([(s * 0.070, 0, low), (s * (far - 0.045), 0, low + 0.004), (s * (far - 0.006), 0, low + 0.040), (s * far, 0, low + 0.100), (s * far, 0, high)], 4)
        ip_sar(m, yol, 0.044, 0.0220, "kaktus", 11)
        m.ball(1.0, (s * far, 0, high + 0.012), "pelus_nane", scale=(0.051, 0.051, 0.054), segments=16)
        m.tube(ring(0.046, high - 0.014, 16, (s * far, 0)), 0.0075, "pelus_beyaz", sides=6, closed=True)
        dolgun_cicek(m, 0.036, "gul", "pelus_sari", move(s * (far + 0.008), -0.010, high + 0.066) @ turn("Y", s * 18) @ turn("X", -62))
    dolgun_cicek(m, 0.074, "gul", "pelus_sari", move(0.018, -0.012, 0.858) @ turn("Y", 10) @ turn("X", -58), 6)

    m.hull_rings([(0.115, 0), (0.160, 0.070), (0.203, 0.170), (0.186, 0.196)], sides=14)
    m.hull_rings([(0.092, 0.180), (0.092, 0.560), (0.112, 0.640), (0.108, 0.730), (0.070, 0.815), (0.030, 0.846)], sides=12)
    for s, low, high, far in ((-1, 0.300, 0.500, 0.188), (1, 0.390, 0.600, 0.192)):
        m.hull([(s * x, y, low + z) for x in (0.080, far - 0.020) for y in (-0.036, 0.036) for z in (-0.036, 0.044)] + [(s * (far + 0.030), y, low + 0.050) for y in (-0.030, 0.030)])
        m.hull_rings([(0.044, low + 0.030), (0.046, high), (0.046, high + 0.030), (0.024, high + 0.066)], sides=8, center=(s * far, 0))


def balikcik(m, boy, paint, matrix=None, kalin=0.006, goz="goz_siyah"):
    """Küçük balık kabartması; başı -X'e bakar."""
    r = boy / 2
    kabart(m, [(-0.24 * r + 0.76 * r * math.cos(t), 0.52 * r * math.sin(t)) for t in (TAM * k / 18 for k in range(18))], kalin, paint, matrix, 2, 0.40)
    tail = yuvarla([(0.34 * r, 0.0), (0.98 * r, -0.50 * r), (0.84 * r, 0.0), (0.98 * r, 0.50 * r)], 0.25, 2)
    kabart(m, tail, kalin * 0.7, paint, matrix, 2, 0.30)
    kubbe(m, (0.085 * r, kalin * 0.62, 0.10 * r), goz, matrix, 10, 2, (-0.58 * r, -kalin * 0.55, 0.10 * r))


@item(malzeme="kagit", katman="sabit", tirmala=True)
def tirmalama_egik(m):
    """Dalga biçimli oluklu karton yatak; iki yanında köpüklü, gülen dalga kapaklar."""
    ust = curve([(-0.262, 0.012), (-0.264, 0.080), (-0.262, 0.150), (-0.268, 0.205), (-0.300, 0.236), (-0.292, 0.274), (-0.245, 0.285), (-0.185, 0.246), (-0.125, 0.172), (-0.055, 0.112), (0.030, 0.088), (0.115, 0.096),
                 (0.190, 0.136), (0.245, 0.162), (0.285, 0.146), (0.302, 0.095), (0.298, 0.034)], 4)
    hat = ([(0.288, 0.010), (0.268, 0.0), (-0.246, 0.0)] + ust[:-1])[::-1]
    dik = turn("X", 90)
    # Gövde: üstten bakınca oluklar görünsün diye çukur koyu, üstündeki sıralar açık
    m.prism(hat, -0.108, 0.108, "ahsap_koyu", radius=0, matrix=dik)
    line = Yol([(x, 0, z) for x, z in ust])
    count, rows = 90, 7
    pitch, walk = 0.216 / rows, []
    for k in range(count + 1):
        spot = line(line.boy * k / count)[0]
        ahead = line(line.boy * min(k + 1, count) / count)[0] - line(line.boy * max(k - 1, 0) / count)[0]
        walk.append((spot, Vector((-ahead.z, 0, ahead.x)).normalized()))

    def sirt(yol, wide, high):
        """Yüzeyin üstünde uzanan ince kabarık çizgi (üçgen kesitli)."""
        orme_acik(m, [[p + Vector((0, y - wide, 0)) - n * 0.0005, p + Vector((0, y, 0)) + n * high, p + Vector((0, y + wide, 0)) - n * 0.0005] for (p, n), y in yol], "karton")
    for r in range(rows + 1):
        sirt([(w, min(max(pitch * r - 0.108, -0.1055), 0.1055)) for w in walk[::3]], 0.0026, 0.0036)
    for r in range(rows):
        sirt([(w, pitch * (r + 0.5) - 0.108 + (pitch / 2 - 0.0030) * (1 if (k + r) % 2 else -1)) for k, w in enumerate(walk)], 0.0024, 0.0030)
    # Yan kapaklar
    kapak = [(x, max(z, 0.0)) for x, z in seyrelt(kaydir(hat, 0.007), 0.0012)]
    for s in (-1, 1):
        katla(m, kapak, pahli(0.0, 0.021, 0.0, 0.008, 2), "bebek_mavi", move(0, -0.107, 0) @ dik if s < 0 else move(0, 0.107, 0) @ turn("Z", 180) @ dik @ Matrix.Diagonal((-1, 1, 1, 1)))
        out = turn("Z", 0 if s < 0 else 180)
        # Köpük: dalganın tepesinde irili ufaklı toplar
        for at, r in ((0.040, 0.016), (0.078, 0.021), (0.118, 0.026), (0.162, 0.028), (0.206, 0.025), (0.246, 0.021), (0.282, 0.017), (0.314, 0.013)):
            spot = line(at + 0.138)[0]
            m.ball(1.0, (spot.x, s * 0.120, spot.z), "sut", scale=(r, 0.014, r), segments=10)
        # Suyun kıvrımları, kabarcıklar ve bir balık
        for pts in ([(-0.02, 0.074), (0.06, 0.056), (0.14, 0.064), (0.215, 0.104)], [(-0.09, 0.040), (-0.03, 0.024), (0.04, 0.020), (0.10, 0.026)]):
            path = curve([(x, s * 0.1282, z) for x, z in pts], 3)
            m.tube(path, [0.0014] + [0.0034] * (len(path) - 2) + [0.0014], "mavi", sides=6)
        balikcik(m, 0.074, "seftali", move(0.192, s * 0.1275, 0.044) @ out @ turn("Y", 12 * s))
        for x, z, r in ((0.128, 0.060, 0.0060), (0.112, 0.076, 0.0042), (0.268, 0.108, 0.0052)):
            yassi(m, r, 0.0022, "sut", move(x, s * 0.1278, z) @ out, nokta=10)
        surat(m, 0.105, move(-0.168, s * 0.1280, 0.108) @ out, ifade="gulen", parilti="sut")
    parts = [(-0.300, 0.236, 0.274), (-0.245, 0.120, 0.285), (-0.185, 0.0, 0.246), (-0.125, 0.0, 0.172), (-0.055, 0.0, 0.112), (0.030, 0.0, 0.088), (0.115, 0.0, 0.096), (0.190, 0.0, 0.136), (0.245, 0.0, 0.162), (0.302, 0.0, 0.110)]
    for (x0, low0, high0), (x1, low1, high1) in zip(parts, parts[1:]):
        m.hull([(x, y, z) for y in (-0.126, 0.126) for x, z in ((x0, low0), (x0, high0), (x1, low1), (x1, high1))])


@item(malzeme="yumusak", katman="sabit", tirmala=True)
def kedi_mantar(m):
    """Üstüne çıkılan kocaman mantar; sapı tırmalanır, dibinde yavrusu durur."""
    sapka = [(0.270, 0.340), (0.290, 0.342), (0.304, 0.354), (0.310, 0.376), (0.307, 0.405), (0.294, 0.440), (0.270, 0.470), (0.236, 0.489), (0.200, 0.4975), (0.170, 0.500)]
    m.lathe(sapka + [(0, 0.500)], "renkli_mat", segments=48)
    # Şapkanın altındaki pileler: kedi başını kaldırınca bunları görür
    ormek(m, lambda u, v: ((0.112 + 0.160 * u) * math.cos(TAM * v), (0.112 + 0.160 * u) * math.sin(TAM * v),
                           0.370 - 0.030 * u ** 3 + (0.0075 if round(v * 56) % 2 else -0.0075) * min(1.0, 5 * max(0.0, u - 0.18), 5 * (1 - u))), 5, 56,
          lambda c, n: "pelus_pembe" if int((math.atan2(c.y, c.x) / TAM % 1.0) * 56) % 2 else "pelus_beyaz", sar_v=True)
    sap = curve([(0.146, 0.0), (0.160, 0.022), (0.148, 0.090), (0.128, 0.170), (0.118, 0.250), (0.120, 0.320), (0.128, 0.372)], 3)
    m.lathe([(0, 0.0)] + [p for p in sap if p[1] < 0.030], "pelus_beyaz", segments=28)
    ust_sap = [p for p in sap if p[1] > 0.150]
    m.lathe(ust_sap, "pelus_beyaz", segments=30)
    ip_sar(m, [(0, 0, 0.022), (0, 0, 0.160)], lambda s: profil_r(sap, 0.022 + s) + 0.005, 0.0195, "sisal", 22)
    # Yaka: sapın etrafındaki fırfır
    ormek(m, lambda u, v: ((0.126 + 0.042 * u ** 0.8 + 0.006 * u * math.sin(14 * TAM * v)) * math.cos(TAM * v), (0.126 + 0.042 * u ** 0.8 + 0.006 * u * math.sin(14 * TAM * v)) * math.sin(TAM * v),
                           0.186 - 0.034 * u ** 1.6 + 0.005 * u * math.cos(14 * TAM * v)), 3, 84, "pelus_pembe", sar_v=True)
    sar(m, lambda: surat(m, 0.150, yanak="gul", parilti="pelus_beyaz"), donel_yuz(ust_sap, 0, 0.112), 0.0008)
    # Benekler
    for k, (a, s0, r) in enumerate(((0, 0.105, 0.050), (52, 0.080, 0.034), (98, 0.110, 0.047), (150, 0.076, 0.036), (196, 0.108, 0.050), (247, 0.080, 0.033), (300, 0.104, 0.045),
                                    (27, 0.040, 0.018), (74, 0.150, 0.020), (124, 0.036, 0.020), (222, 0.042, 0.019), (274, 0.148, 0.021), (328, 0.040, 0.020), (172, 0.150, 0.017))):
        sar(m, lambda: yama(m, daire(r, 20 if r > 0.03 else 14), 0.0030, "pelus_beyaz", kat=3 if r > 0.03 else 2), donel_yuz(sapka, a, s0))
    patik(m, 0.200, 0.0020, "pelus_beyaz", move(0, 0.004, 0.5000) @ YUKARI)

    # Yavru mantar
    spot = move(0.205, -0.170, 0) @ turn("Z", 18)
    m.lathe([(0, 0), (0.030, 0.0, 0.006), (0.034, 0.012), (0.027, 0.050), (0.026, 0.085), (0, 0.090)], "pelus_beyaz", segments=18, matrix=spot)
    kucuk = curve([(0.026, 0.070), (0.055, 0.072), (0.064, 0.084), (0.056, 0.108), (0.032, 0.126), (0.0, 0.132)], 2)
    m.lathe([(0.020, 0.076)] + kucuk, "renkli_mat", segments=22, matrix=spot)
    for a, s0, r in ((-12, 0.070, 0.0135), (48, 0.062, 0.010), (-70, 0.060, 0.011), (110, 0.070, 0.012), (190, 0.066, 0.013)):
        bak = donel_yuz(kucuk, a, s0)
        sar(m, lambda: yassi(m, r, 0.0022, "pelus_beyaz", nokta=12), lambda x, z: (spot @ bak(x, z)[0], spot.to_3x3() @ bak(x, z)[1]))
    dal = donel_yuz([(0.034, 0.012), (0.027, 0.050), (0.026, 0.085)], 0, 0.027)
    sar(m, lambda: surat(m, 0.046, ifade="neseli", yanak="gul", parilti="pelus_beyaz", kabarik=1.2), lambda x, z: (spot @ dal(x, z)[0], spot.to_3x3() @ dal(x, z)[1]))

    m.hull_rings([(0.130, 0.352), (0.290, 0.342), (0.310, 0.376), (0.306, 0.410), (0.272, 0.470), (0.238, 0.489), (0.200, 0.4980), (0.170, 0.500)], sides=20)
    m.hull_rings([(0.150, 0.0), (0.160, 0.022), (0.150, 0.090), (0.122, 0.250), (0.128, 0.360)], sides=14)


def minik_cicek(m, en, kalin, paint, orta, matrix=None):
    """En az üçgenli çiçek; çayır, sarmaşık ve taç için."""
    kabart(m, cicek_cizgisi(en, 5, 25), kalin, paint, matrix, 1, 0.30, (0, 0))
    kubbe(m, (en * 0.17, kalin * 1.5, en * 0.17), orta, matrix, 10, 2)


def kapili_kutu(m, hat, kapi, y0, y1, pah, paint, matrix=None, adim=3, agiz=None):
    """Önü delikli, bütün kenarları yuvarlak kutu kabuğu. hat ve kapi (x, z) hatları aynı sayıda, aynı yönde noktadır; y0 ön, y1 arka yüz; agiz: deliğin kenarı önden ayrı bir yerdeyse."""
    turns = [math.pi / 2 * k / adim for k in range(adim + 1)]
    rows = [(kapi, y0 if agiz is None else agiz)] + [(kaydir(hat, -pah * (1 - math.sin(a))), y0 + pah * (1 - math.cos(a))) for a in turns]
    rows += [(kaydir(hat, -pah * (1 - math.cos(a))), y1 - pah * (1 - math.sin(a))) for a in turns]
    orme(m, [[(x, y, z) for x, z in line] for line, y in rows], paint, matrix, son=True)


def ortu(m, hat, tepe, pah, etek, sayi, kalin, paint, matrix=None, damla=0.016, dilim=6):
    """Kenarları yuvarlak bir kutunun üstüne serilen, eteği dalga dalga örtü. hat kutunun üstten dış hattı, tepe örtünün üst yüzü, etek dalgaların ortası."""
    line, count = Yol([(x, y, 0) for x, y in hat + hat[:1]]), sayi * dilim
    spots = [line(line.boy * k / count)[0] for k in range(count)]
    evenly = [(v.x, v.y) for v in spots]
    rows = [[(x, y, tepe) for x, y in kaydir(evenly, -pah - 0.012)]]
    for a in (math.pi / 2 * k / 3 for k in range(4)):
        rows.append([(x, y, tepe - pah * (1 - math.cos(a)) - kalin * (1 - math.cos(a))) for x, y in kaydir(evenly, -pah * (1 - math.sin(a)) + kalin * math.sin(a))])
    hem = [etek - damla * (abs(math.sin(math.pi * k / dilim)) ** 0.7 - 0.5) for k in range(count)]
    for pay, up in ((kalin * 1.1, 0.004), (kalin * 0.7, 0.0), (-0.001, 0.0005)):
        rows.append([(x, y, z + up) for (x, y), z in zip(kaydir(evenly, pay), hem)])
    orme(m, rows, paint, matrix, ilk=True)


def asili(m, bas, son, ip="pelus_beyaz"):
    """Asılı oyuncağın ipi."""
    m.tube([bas, son], 0.0017, ip, sides=5)


@item(malzeme="yumusak", katman="sabit", tirmala=True)
def kedi_agaci(m):
    """Büyük kedi ağacı: çayır taban, papatya kapılı ev, çiçek ve bulut katlar, tepede gülen yuva. Katlar z 0.45, 0.85, 1.25 ve 1.65."""
    taban = seyrelt(birlesik_cizgi([(s * 0.330, t * 0.228, 0.145) for s in (-1, 1) for t in (-1, 1)] + [(-0.105, -0.205, 0.168), (0.128, -0.212, 0.160), (0.118, 0.205, 0.168), (-0.128, 0.212, 0.160)]
                                   + [(s * 0.302, 0.0, 0.172) for s in (-1, 1)] + [[(-0.35, -0.24), (0.35, -0.24), (0.35, 0.24), (-0.35, 0.24)]], 300), 0.0032)
    katla(m, taban, [(-0.008, 0.0), (0.0, 0.012), (0.0, 0.028), (-0.009, 0.047), (-0.027, 0.055)], "pelus_nane")
    for k, (x, y, en) in enumerate(((0.060, -0.270, 0.070), (0.150, -0.140, 0.052), (0.265, -0.300, 0.060), (0.092, 0.010, 0.050), (0.400, 0.000, 0.058), (-0.405, -0.270, 0.060), (0.390, 0.250, 0.052))):
        minik_cicek(m, en, 0.0045, ("pelus_beyaz", "pelus_pembe", "pelus_sari")[k % 3], ("pelus_sari", "gul", "pelus_beyaz")[k % 3], move(x, y, 0.0548) @ turn("Z", 31 * k) @ YUKARI)

    # Ev: yuvarlak kapılı, önü papatya
    kx, kz, kr = -0.235, 0.212, 0.150
    dis = kutu_cizgisi(0.440, 0.400, 0.040, 4, kx, 0.244)
    evi = birlesik_cizgi([dis], 48, (kx, kz))
    kapili_kutu(m, evi, daire(kr, 48, kx, kz), -0.160, 0.270, 0.036, "pelus_pembe")
    oda = birlesik_cizgi([kutu_cizgisi(0.390, 0.366, 0.030, 3, kx, 0.236)], 48, (kx, kz))
    kapili_kutu(m, oda, daire(kr, 48, kx, kz), -0.140, 0.246, 0.024, "pelus_beyaz", adim=1, agiz=-0.152)
    esik = [(kx + (kr + 0.002) * math.cos(TAM * k / 36), -0.157, kz + (kr + 0.002) * math.sin(TAM * k / 36)) for k in range(36)]
    m.tube(esik, 0.0125, "pelus_sari", sides=8, closed=True)
    for k in range(16):
        a = 360 * (k + 0.5) / 16
        if 158 < a < 202:
            continue
        yassi(m, 0.0275, 0.013, "pelus_beyaz", move(kx, -0.159, kz) @ turn("Y", a), z=kr + 0.022, nokta=12, boy=1.10)
    ortu(m, kutu_cizgisi(0.440, 0.430, 0.040, 5, kx, 0.055), 0.450, 0.036, 0.412, 15, 0.006, "pelus_beyaz", damla=0.014, dilim=5)
    kulakciklar(m, 0.104, 0.092, 0.270, "pelus_pembe", "gul", move(kx, -0.118, 0.449), yatik=12)
    katla(m, kutu_cizgisi(0.366, 0.360, 0.050, 4, kx, 0.056), pahli(0.050, 0.0585, 0.0, 0.005, 2), "pelus_lila")
    kalpcik(m, 0.130, 0.0016, "pelus_pembe", move(kx, 0.030, 0.0584) @ YUKARI, 26)
    for x, z, en in ((-0.310, 0.225, 0.054), (-0.165, 0.270, 0.064), (-0.260, 0.325, 0.040)):
        yildizcik(m, en, 0.003, "pelus_sari", move(x, 0.2462, z), kat=1)
    # Yan duvarda kalp pencere
    kalpcik(m, 0.150, 0.007, "pelus_beyaz", move(-0.4548, 0.060, 0.235) @ turn("Z", -90), 30)
    kalpcik(m, 0.108, 0.010, "gul", move(-0.4548, 0.060, 0.235) @ turn("Z", -90), 26)

    # Direkler
    def direk(x, y, low, high, paint):
        m.lathe([(0.050, low), (0.050, high)], paint, segments=16, matrix=move(x, y, 0))
    direk(0.270, 0.100, 0.050, 1.600, "pelus_beyaz")
    ip_sar(m, [(-0.330, 0.190, 0.446), (-0.330, 0.190, 1.214)], 0.054, 0.0340, "sisal", 11)
    ip_sar(m, [(0.322, -0.168, 0.050), (0.322, -0.168, 0.560)], 0.050, 0.0340, "sisal", 11)
    direk(0.322, -0.168, 0.555, 0.812, "pelus_pembe")
    for x, y, z, r, paint in ((-0.330, 0.190, 0.460, 0.063, "pelus_pembe"), (0.322, -0.168, 0.566, 0.055, "pelus_beyaz"), (0.270, 0.100, 0.860, 0.060, "pelus_pembe")):
        m.tube(ring(r, z, 18, (x, y)), 0.0125, paint, sides=8, closed=True)
    # Sarmaşık: beyaz direğe dolanır, yapraklı ve çiçekli
    def dal(t):
        a = TAM * 3.6 * t + 0.6
        return Vector((0.270 + 0.0545 * math.sin(a), 0.100 - 0.0545 * math.cos(a), 0.885 + 0.690 * t)), math.degrees(a)
    m.tube([dal(k / 38)[0] for k in range(39)], 0.0058, "pelus_nane", sides=5)
    for k in range(12):
        spot, a = dal((k + 0.5) / 12)
        on = Matrix.Translation(spot) @ turn("Z", a)
        if k % 4 == 1:
            minik_cicek(m, 0.050, 0.009, ("pelus_pembe", "pelus_beyaz")[k % 2], "pelus_sari", on @ move(0, -0.004, 0))
        else:
            yassi_yaprak(m, 0.060, 0.034, "pelus_nane", 0.006, 3, 0.012, on @ turn("Y", 58 if k % 2 else -52) @ turn("X", 24))

    # İkinci kat: sakura çiçeği
    petal = [(0.240 + r * math.cos(a), -0.060 + 0.965 * r * math.sin(a)) for a, r in ((TAM * k / 80, 0.212 * (0.885 + 0.115 * abs(math.cos(2.5 * (TAM * k / 80 - math.pi / 2))) ** 0.55) - 0.010 * max(0.0, 1 - ((TAM * k / 80 - math.pi / 2 + TAM / 10) % (TAM / 5) - TAM / 10) ** 2 / 0.012)) for k in range(80))]
    katla(m, seyrelt(petal, 0.0012), [(-0.012, 0.808), (0.0, 0.820), (0.0, 0.838), (-0.004, 0.846), (-0.014, 0.850)], "pelus_lila")
    for k in range(5):
        a = math.pi / 2 + TAM * k / 5
        m.tube([(0.240 + r * math.cos(a), -0.060 + 0.965 * r * math.sin(a), 0.8502) for r in (0.062, 0.100, 0.136)], [0.0022, 0.0026, 0.0010], "pelus_beyaz", sides=5)
    yassi(m, 0.050, 0.0022, "pelus_sari", move(0.240, -0.060, 0.8498) @ YUKARI, nokta=20)

    # Üçüncü kat: bulut
    bulut = birlesik_cizgi([(-0.350, 0.090, 0.095), (-0.265, 0.045, 0.085), (-0.180, 0.055, 0.092), (-0.115, 0.125, 0.090), (-0.120, 0.235, 0.095), (-0.215, 0.262, 0.078), (-0.340, 0.245, 0.095), [(-0.35, 0.05), (-0.12, 0.05), (-0.12, 0.28), (-0.35, 0.28)]], 240, (-0.235, 0.150))
    katla(m, seyrelt(bulut, 0.0014), [(-0.013, 1.206), (0.0, 1.219), (0.0, 1.236), (-0.005, 1.2455), (-0.017, 1.250)], "pelus_beyaz")
    m.tube(ring(0.064, 1.212, 15, (-0.330, 0.190)), 0.012, "pelus_pembe", sides=6, closed=True)
    patik(m, 0.150, 0.0018, "pelus_pembe", move(-0.225, 0.140, 1.2498) @ YUKARI)

    # Tepedeki yuva: gülen kedi kase
    yer = move(0.190, 0.100, 0)
    alt = curve([(0.085, 1.592), (0.150, 1.606), (0.208, 1.640), (0.243, 1.680), (0.249, 1.708), (0.238, 1.731), (0.214, 1.739)], 2)
    ic = curve([(0.214, 1.739), (0.190, 1.731), (0.176, 1.708), (0.170, 1.640)], 2)[1:]
    m.lathe([(0, 1.588)] + alt + ic, "pelus_pembe", segments=36, matrix=yer)
    m.lathe([(0.172, 1.640), (0.166, 1.6475), (0.152, 1.650), (0, 1.650)], "pelus_beyaz", segments=28, matrix=yer)
    kalpcik(m, 0.150, 0.0018, "gul", move(0.190, 0.095, 1.6498) @ YUKARI, 28)
    bak = donel_yuz(alt, 0, 0.196)
    sar(m, lambda: surat(m, 0.165, yanak="gul", parilti="pelus_beyaz"), lambda x, z: (yer @ bak(x, z)[0], bak(x, z)[1]), 0.0006)
    for s in (-1, 1):
        kulakcik(m, 0.098, 0.084, "pelus_pembe", "gul", yer @ turn("Z", s * 33) @ move(0, -0.214, 1.733) @ turn("Y", s * 10))
    for k in range(7):
        yaprak_yuzu = donel_yuz(alt, 360 * (k + 0.5) / 7, 0.002)
        sar(m, lambda: yassi_yaprak(m, 0.150 if k % 2 else 0.128, 0.066, "pelus_nane", 0.011, 5, 0.022), lambda x, z: (yer @ yaprak_yuzu(x, z)[0], yaprak_yuzu(x, z)[1]), 0.001)
    kuyruk = curve([(0.418, 0.150, 1.672), (0.446, 0.165, 1.630), (0.450, 0.170, 1.540), (0.436, 0.168, 1.462), (0.446, 0.166, 1.412), (0.462, 0.164, 1.398)], 4)
    m.tube(kuyruk[:15:2], 0.0190, "pelus_pembe", sides=9)
    m.tube(kuyruk[14:], [0.0192, 0.0200, 0.0205, 0.0195, 0.0165, 0.0110, 0.0050][:len(kuyruk) - 14], "pelus_beyaz", sides=9)

    # Asılı oyuncaklar
    asili(m, (-0.415, 0.060, 1.215), (-0.415, 0.060, 0.905))
    iki_yuzlu(m, yildiz_cizgisi(0.088, 0.58, adim=2), 0.026, "pelus_sari", move(-0.415, 0.060, 0.865))
    asili(m, (-0.075, 0.080, 1.215), (-0.075, 0.080, 0.820))
    ponpon(m, 0.030, (-0.075, 0.080, 0.792), "gul", tutam=70)
    asili(m, (0.095, -0.120, 0.815), (0.095, -0.120, 0.555))
    iki_yuzlu(m, kalp_cizgisi(0.076, 26), 0.028, "gul", move(0.095, -0.120, 0.522))
    asili(m, (0.215, -0.215, 0.815), (0.215, -0.215, 0.480))
    ponpon(m, 0.030, (0.215, -0.215, 0.452), "pelus_sari", tutam=70, tohum=8)

    # Çarpışma: taban, ev (kapısı ve içi boş), katlar, direkler, yuva
    kati_hat(m, taban, 0.0, 0.055, -0.006)
    x0, x1, y0, y1 = -0.455, -0.015, -0.160, 0.270
    m.hull_box((0.026, 0.424, 0.372), (x0 + 0.013, 0.055, 0.236))
    m.hull_box((0.026, 0.424, 0.372), (x1 - 0.013, 0.055, 0.236))
    m.hull_box((0.424, 0.024, 0.372), (kx, y1 - 0.012, 0.236))
    for a, b in ((x0, kx - 0.150), (kx + 0.150, x1)):
        m.hull([(x, y, z) for x in (a, b) for y in (y0, y0 + 0.022) for z in (0.050, 0.420)])
    m.hull_box((0.310, 0.022, 0.038), (kx, y0 + 0.011, 0.401))
    m.hull([(kx + s * (0.220 - dx), 0.055 + t * (0.215 - dx), z) for s in (-1, 1) for t in (-1, 1) for dx, z in ((0.0, 0.419), (0.004, 0.430), (0.026, 0.450))])
    kati_hat(m, petal, 0.808, 0.850, -0.005)
    kati_hat(m, bulut, 1.206, 1.250, -0.006)
    for x, y, low, high in ((0.270, 0.100, 0.040, 1.600), (-0.330, 0.190, 0.440, 1.215), (0.322, -0.168, 0.040, 0.815)):
        m.hull_rings([(0.053, low), (0.053, high)], sides=10, center=(x, y))
    m.hull_rings([(0.090, 1.592), (0.205, 1.638), (0.205, 1.650)], sides=16, center=(0.190, 0.100))
    for k in range(6):
        points = []
        for share in (0.0, 0.5, 1.0):
            q = TAM * (k + share) / 6
            points += [(0.190 + r * math.cos(q), 0.100 + r * math.sin(q), z) for r, z in ((0.208, 1.640), (0.249, 1.700), (0.238, 1.731), (0.214, 1.739)) + (((0.186, 1.640), (0.194, 1.715), (0.206, 1.735)) if share != 0.5 else ())]
        m.hull(points)


# --- Duvar rafları -----------------------------------------------------------------------------------------------------

def iki_yuzlu(m, cizgi, kalin, paint, matrix=None, kat=2, daralma=0.35):
    """Her iki yanı da kabarık süs: asılı yıldız, kalp dirsek. Kalınlık toplamdır, ortası y = 0'da."""
    cx, cy = sum(p[0] for p in cizgi) / len(cizgi), sum(p[1] for p in cizgi) / len(cizgi)
    rings = []
    for k in range(-kat, kat + 1):
        a = math.pi / 2 * k / kat
        share = 1 - daralma * (1 - math.cos(a))
        rings.append([(cx + (x - cx) * share, -kalin / 2 * math.sin(a), cy + (y - cy) * share) for x, y in cizgi])
    orme(m, rings, paint, matrix, True, True)


def dirsek(m, x, duvar, alt, cizgi, paint, kalin=0.024, en=0.110, plaka=None):
    """Rafın altındaki süs biçimli dirsek: duvara dik durur, arkasında duvar plakası vardır. alt: rafın alt yüzü."""
    tepe, dip = max(z for _, z in cizgi), min(z for _, z in cizgi)
    m.box((0.030, 0.012, (tepe - dip) * 0.92), (x, duvar - 0.006, alt - (tepe - dip) * 0.46 + 0.003), plaka or paint, radius=0.005, steps=2)
    iki_yuzlu(m, cizgi, kalin, paint, move(x, duvar - en / 2 - 0.004, alt - tepe + 0.006) @ turn("Z", 90))


def raf_bulutu(en, derin, toplar, kose=0.040, nokta=260):
    """Üstten bakınca bulut olan rafın dış hattı; düz yanı duvarda (+Y)."""
    side, back, front = en / 2 - kose, derin / 2 - kose, derin * 0.10
    parts = [tuple(top) for top in toplar] + [(s * side, y, kose) for s in (-1, 1) for y in (back, front)]
    parts += [[(-en / 2, front), (en / 2, front), (en / 2, back), (-en / 2, back)], [(-side, 0.0), (side, 0.0), (side, derin / 2), (-side, derin / 2)]]
    return birlesik_cizgi(parts, nokta, (0.0, 0.02))


@item(malzeme="ahsap", katman="sabit")
def kedi_rafi(m):
    """Bulut raf, üstü peluş örtülü. Başlangıç noktası üst yüzün ortası; duvar +Y yönünde (y = +0.15)."""
    lobes = [(-0.200, -0.012, 0.090), (-0.085, -0.052, 0.090), (0.062, -0.043, 0.107), (0.200, -0.008, 0.090)]
    hat = seyrelt(raf_bulutu(0.58, 0.30, lobes), 0.0009)
    katla(m, hat, pahli(-0.050, -0.010, 0.012, 0.006, 2), "boya_beyaz")
    katla(m, seyrelt(kaydir(hat, -0.009), 0.0009), pahli(-0.013, 0.0, 0.0, 0.010, 3), "renkli_mat")
    dikis(m, [(x, y, 0.0004) for x, y in seyrelt(kaydir(hat, -0.028), 0.0009)], "pelus_beyaz", 0.020, 0.015, 0.0015, kapali=True)
    sar(m, lambda: surat(m, 0.105, ifade="uykulu", yanak="seker"), donel_yuz([(0.107, -0.050), (0.107, -0.010)], 0, 0.021, (0.062, -0.043)), 0.0004)
    for x in (-0.165, 0.165):
        dirsek(m, x, 0.150, -0.050, kalp_cizgisi(0.120, 30), "seker", en=0.120)
    kati_hat(m, hat, -0.050, 0.0, -0.004)


@item(malzeme="ahsap", katman="sabit")
def kedi_rafi_uzun(m):
    """Uzun raf: dalgalı kenarından kat kat gökkuşağı çıkar, bulutların üstünde durur. Başlangıç üst yüzün ortası, duvar y = +0.15."""
    front = [(-0.5 + 0.100 * (1 - math.cos(a)), -0.050 - 0.100 * math.sin(a)) for a in (math.pi / 2 * k / 8 for k in range(8))]
    front += [(x, -0.138 - 0.012 * math.cos(TAM * x / 0.200)) for x in (-0.400 + 0.80 * k / 40 for k in range(41))]
    front += [(-x, y) for x, y in front[:8][::-1]]
    hat = front + [(0.500, 0.118), (0.491, 0.141), (0.468, 0.150), (-0.468, 0.150), (-0.491, 0.141), (-0.500, 0.118)]
    colors = ("pembe", "seftali", "limonata", "nane", "bebek_mavi")
    kesit, names = [], []
    for k, name in enumerate(colors):
        top, pay = -0.0095 - 0.0082 * k, -0.0068 * k
        kesit += [(pay - 0.0025, top), (pay, top - 0.0025), (pay, top - 0.0058), (pay - 0.0025, top - 0.0082)]
        names += [name] * 4
    # Duvara değen arka kenar basamaklanmasın: kaymalar yalnız öne ve yana uygulanır
    rows = [[(x, min(max(y, -0.2), 0.150) if by < 0.149 else 0.150, z) for (x, y), (bx, by) in zip(kaydir(hat, pay), hat)] for pay, z in kesit]
    faces = orme(m, rows, colors[0], None, True, True)
    for i, name in enumerate(names[1:]):
        m._paint(faces[i * len(hat):(i + 1) * len(hat)], name)
    m._paint(faces[(len(names) - 1) * len(hat):], colors[-1])
    katla(m, kaydir(hat, -0.006), pahli(-0.012, 0.0, 0.0, 0.009, 3), "pelus_beyaz")
    dikis(m, [(x, y, 0.0004) for x, y in kaydir(hat, -0.026)], "pembe", 0.024, 0.018, 0.0015, kapali=True)
    bulut = seyrelt(birlesik_cizgi([(-0.040, -0.010, 0.030), (0.038, -0.012, 0.028), (-0.006, 0.012, 0.036), [(-0.040, -0.040), (0.038, -0.040), (0.038, 0.0), (-0.040, 0.0)]], 120), 0.0008)
    for x in (-0.330, 0.0, 0.330):
        dirsek(m, x, 0.150, -0.050, [(a * 1.0, b) for a, b in bulut], "sut", 0.040, 0.136)
    kati_hat(m, hat, -0.050, 0.0)


@item(malzeme="ahsap", katman="sabit")
def kedi_basamak(m):
    """Pati biçimli duvar basamağı. Başlangıç noktası üst yüzün ortası; duvar +Y yönünde (y = +0.14)."""
    toes = ((-0.112, -0.040, 0.047, 24), (-0.043, -0.092, 0.048, 8), (0.043, -0.092, 0.048, -8), (0.112, -0.040, 0.047, -24))
    parts = [(x, y, r) for x, y, r, _ in toes] + [(0.0, 0.010, 0.110), (-0.088, 0.070, 0.052), (0.088, 0.070, 0.052), [(-0.088, 0.0), (0.088, 0.0), (0.088, 0.122), (-0.088, 0.122)]]
    parts += [(s * 0.115, 0.115, 0.025) for s in (-1, 1)] + [[(-0.115, 0.05), (0.115, 0.05), (0.115, 0.14), (-0.115, 0.14)]]
    hat = seyrelt(birlesik_cizgi(parts, 240, (0.0, 0.02)), 0.0009)
    katla(m, hat, pahli(-0.045, -0.002, 0.012, 0.012, 3), "renkli")
    yastik = seyrelt(birlesik_cizgi([(0.0, -0.002, 0.046), (-0.044, 0.040, 0.038), (0.044, 0.040, 0.038), (0.0, 0.040, 0.040)], 90, (0.0, 0.025)), 0.0007)
    pads = [yastik] + [[(x + a * math.cos(lean) + b * math.sin(lean), y + 0.004 - a * math.sin(lean) + b * math.cos(lean)) for a, b in ((r * 0.52 * math.cos(t), r * 0.66 * math.sin(t)) for t in (TAM * k / 16 for k in range(16)))]
                       for x, y, r, lean in ((x, y, r, math.radians(lean)) for x, y, r, lean in toes)]
    for pad in pads:
        katla(m, pad, pahli(-0.006, 0.0, 0.0, 0.004, 2), "pelus_pembe")
        # Kedi basamağa alttan bakar: tabanında da pembe yastıkçıklar var
        katla(m, pad, pahli(-0.050, -0.040, 0.005, 0.0, 2), "pelus_pembe")
    dirsek(m, 0.0, 0.140, -0.045, kalp_cizgisi(0.084, 28), "seker", 0.026, 0.084)
    kati_hat(m, hat, -0.045, 0.0, -0.003)


@item(malzeme="ahsap", katman="sabit")
def kedi_kopru(m):
    """İki rafın arasına gerilen asma köprü. Başlangıç noktası uçların üst yüzünün ortası (uçlar x = ±0.60); ortası 6 cm sarkar."""
    def deck(x):
        return -0.060 * (1 - (x / 0.600) ** 2)

    def rail(x):
        return 0.070 - 0.052 * (1 - (x / 0.575) ** 2)
    colors = ("pembe", "seftali", "limonata", "nane", "bebek_mavi", "lila")
    count = 13
    for k in range(count):
        x = -0.504 + 1.008 * k / (count - 1)
        lean = math.degrees(math.atan(0.120 * x / 0.36))
        m.box((0.070, 0.256 + 0.012 * (k % 2), 0.018), (0, 0, -0.009), colors[k % 6], radius=0.007, steps=2, matrix=move(x, 0, deck(x)) @ turn("Y", -lean))
    for s in (-1, 1):
        # Tahtaların altından geçen iki ip ve yandaki tırabzan ipi
        m.tube([(x, s * 0.092, deck(x) - 0.023) for x in (-0.575 + 1.150 * k / 18 for k in range(19))], 0.0070, "sisal", sides=8)
        m.tube([(x, s * 0.127, rail(x)) for x in (-0.575 + 1.150 * k / 22 for k in range(23))], 0.0072, "sisal", sides=10)
        for k in range(1, count, 2):
            x = -0.504 + 1.008 * k / (count - 1)
            m.tube([(x, s * 0.092, deck(x) - 0.023), (x, s * 0.124, deck(x) - 0.020), (x, s * 0.135, deck(x) + 0.004), (x, s * 0.127, rail(x))], 0.0042, "sisal", sides=6)
            m.ball(1.0, (x, s * 0.127, rail(x)), "sisal", scale=(0.0115, 0.0110, 0.0125), segments=10)
        for e in (-1, 1):
            # Uçtaki kedi kulaklı direkler
            m.lathe([(0, -0.040), (0.0150, -0.040, 0.004), (0.0165, -0.020), (0.0165, 0.050), (0.0190, 0.056, 0.004), (0.0190, 0.072, 0.007), (0, 0.078)], "ahsap_acik", segments=14, matrix=move(e * 0.578, s * 0.122))
            for q in (-1, 1):
                m.lathe([(0.0075, 0), (0.0045, 0.008), (0, 0.013)], "ahsap_acik", segments=8, matrix=move(e * 0.578, s * 0.122 + q * 0.0105, 0.068) @ turn("X", -q * 14))
    for e in (-1, 1):
        m.box((0.044, 0.250, 0.030), (0, 0, -0.015), "ahsap_acik", radius=0.009, steps=2, matrix=move(e * 0.578, 0, deck(0.578)) @ turn("Y", -e * 10.9))
        sar(m, lambda: patik(m, 0.030, 0.0012, "pembe"), lambda x, z: ((e * (0.578 - z), -e * x, deck(0.578) - 0.192 * z), (-e * 0.189, 0, 0.982)))
    ends = (-0.600, -0.360, -0.120, 0.120, 0.360, 0.600)
    for a, b in zip(ends, ends[1:]):
        m.hull([(x, y, deck(x) + z) for x in (a, b) for y in (-0.130, 0.130) for z in (-0.026, 0.0)])


@item(malzeme="yumusak", katman="sabit")
def kedi_hamak(m):
    """Duvar hamağı. Başlangıç noktası üst kenarın ortası; duvar +Y yönünde (y = +0.18), yatılan yüz z = -0.06."""
    def sag(x):
        """Kumaşın üst yüzü: ortası düz, yanlarda kollara çıkar."""
        return -0.060 + 0.066 * max((abs(x) - 0.110) / 0.165, 0.0) ** 1.9
    xs = [-0.275, -0.255, -0.235, -0.213, -0.190, -0.165, -0.138, -0.110, -0.055, 0.0, 0.055, 0.110, 0.138, 0.165, 0.190, 0.213, 0.235, 0.255, 0.275]
    ys = [-0.176, -0.170, -0.155, -0.110, -0.050, 0.010, 0.070, 0.125, 0.150]

    def edge(j):
        return {0: 0.0110, 1: 0.0035}.get(j, 0.0)
    top = [[(x, y, sag(x) - edge(j)) for j, y in enumerate(ys)] for x in xs]
    low = [[(x, y, sag(x) - 0.017 + (0.004 if j == 0 else 0.0)) for j, y in enumerate(ys)] for x in xs]
    rows = [t + l[::-1] for t, l in zip(top, low)]
    orme(m, rows, "pelus_lila", None, True, True)
    # Kapitone dikişler ve ortada kalp
    for y in (-0.120, 0.095):
        dikis(m, [(x, y, sag(x) + 0.0003) for x in xs[1:-1]], "pelus_beyaz", 0.018, 0.013, 0.0014)
    kalpcik(m, 0.110, 0.0020, "pelus_beyaz", move(0, -0.012, -0.0602) @ YUKARI, 30)
    for k in range(11):
        x = -0.250 + 0.050 * k
        ponpon(m, 0.0165, (x, -0.180, sag(x) - 0.026), ("pelus_beyaz", "pelus_pembe")[k % 2], tutam=46, tohum=k)
    # Kollar: önü pati, dibi duvara bağlı
    for s in (-1, 1):
        x = s * 0.280
        m.tube([(x, 0.172, 0.000), (x, 0.150, 0.000), (x, -0.120, 0.000), (x, -0.165, 0.000)], 0.0170, "ahsap_acik", sides=14)
        m.ball(1.0, (x, -0.166, 0.001), "pelus_beyaz", scale=(0.027, 0.020, 0.023), segments=16)
        for q in (-1, 0, 1):
            m.ball(1.0, (x + q * 0.0135, -0.182, 0.005 - 0.004 * abs(q)), "pelus_pembe", scale=(0.0058, 0.0040, 0.0064), segments=8)
        m.tube(curve([(x, -0.075, -0.008), (x, 0.010, -0.050), (x, 0.090, -0.110), (x, 0.158, -0.150)], 3), 0.0120, "ahsap_acik", sides=12)
        m.box((0.044, 0.014, 0.200), (x, 0.173, -0.078), "ahsap_acik", radius=0.007, steps=2)
        kalpcik(m, 0.030, 0.004, "seker", move(x, 0.166, -0.040) , 18)
    m.box((0.560, 0.012, 0.026), (0, 0.173, -0.150), "ahsap_acik", radius=0.005, steps=2)
    ends = (-0.268, -0.213, -0.138, 0.138, 0.213, 0.268)
    for a, b in zip(ends, ends[1:]):
        m.hull([(x, y, sag(x) + d) for x in (a, b) for y in (-0.176, 0.150) for d in (-0.018, 0.0)])
    for s in (-1, 1):
        m.hull_box((0.034, 0.350, 0.034), (s * 0.280, 0.003, 0.000))


# --- Yataklar ve oyun yerleri --------------------------------------------------------------------------------------------

def simit(R, a, b, z, guc=2.3):
    """Yassı tabanlı kabarık halkanın yüzeyi: (halka açısı, kesit açısı, dışa pay) -> nokta. Kesit açısı 0 dışta, 90 tepede."""
    def yer(q, t, pay=0.0):
        c, s = math.cos(t), math.sin(t)
        size = (abs(c) ** guc + abs(s) ** guc) ** (-1 / guc)
        r = R + (a + pay) * c * size
        return r * math.cos(q), r * math.sin(q), z + (b + pay) * s * size
    return yer


def kati_simit(m, sayi, R, a, b, z, taban=0.0, guc=2.3, ic=(110, 130, 152, 180)):
    """Halkayı dilim dilim dışbükey parçaya böler; her dilimde dış yay korunur."""
    def nokta(derece):
        c, s = math.cos(math.radians(derece)), math.sin(math.radians(derece))
        size = (abs(c) ** guc + abs(s) ** guc) ** (-1 / guc)
        return R + a * c * size, z + b * s * size
    dis, icler = [(R + a, taban)] + [nokta(d) for d in (0, 28, 50, 70, 90)], [nokta(d) for d in ic] + [(R - a, taban)]
    for k in range(sayi):
        points = []
        for share in (0.0, 0.5, 1.0):
            q = TAM * (k + share) / sayi - math.pi / 2
            points += [(r * math.cos(q), r * math.sin(q), h) for r, h in (dis + icler if share != 0.5 else dis)]
        m.hull(points)


@item(malzeme="yumusak", katman="sabit")
def yatak_donut(m):
    """Kedi kulaklı donut yatak: pembe kreması akar, üstü şekerleme dolu, ortası minder."""
    R, a, b, z = 0.222, 0.106, 0.086, 0.084
    hamur = simit(R, a, b, z)
    ormek(m, lambda u, v: hamur(TAM * u, TAM * v), 52, 14, "ayi", sar_v=True, sar_u=True)
    rng = random.Random(4)
    outer, inner = [rng.uniform(0.45, 1.0) for _ in range(11)], [rng.uniform(0.5, 1.0) for _ in range(8)]

    def dalga(q, boylar):
        part = q / TAM * len(boylar)
        return math.sin(math.pi * (part % 1.0)) ** 0.7 * boylar[int(part) % len(boylar)]

    steps = ((0.0, 0.0002), (0.006, 0.0070), (0.030, 0.0112), (0.18, 0.0118), (0.34, 0.0118), (0.50, 0.0118), (0.66, 0.0118), (0.82, 0.0118), (0.970, 0.0112), (0.994, 0.0070), (1.0, 0.0002))

    def krem(u, v):
        q = TAM * u
        first, last = math.radians(24) - math.radians(38) * dalga(q, outer), math.radians(146) + math.radians(32) * dalga(q, inner)
        share, lift = steps[round(v * (len(steps) - 1))]
        return hamur(q, first + (last - first) * share, lift)
    ormek(m, krem, 88, len(steps) - 1, "pelus_pembe", sar_u=True)
    # Şekerlemeler kremanın üstüne serpilir
    colors, placed = ("pelus_sari", "pelus_mavi", "pelus_beyaz", "gul"), []
    while len(placed) < 32:
        q, t = rng.uniform(0, TAM), math.radians(rng.uniform(40, 138))
        spot = Vector(hamur(q, t, 0.0118))
        if any((spot - other).length < 0.046 for other in placed):
            continue
        placed.append(spot)
        ahead, up = Vector(hamur(q + 0.02, t, 0.0118)) - spot, Vector(hamur(q, t + 0.03, 0.0118)) - spot
        aim = Matrix.Translation(spot) @ ahead.cross(up).normalized().to_track_quat("Z", "Y").to_matrix().to_4x4() @ turn("Z", rng.uniform(0, 180))
        m.tube([(-0.0165, 0, 0.0012), (-0.0125, 0, 0.0012), (0.0125, 0, 0.0012), (0.0165, 0, 0.0012)], [0.0030, 0.0060, 0.0060, 0.0030], colors[len(placed) % 4], sides=8, matrix=aim)
    # Minder: ortası düz, kenarı halkaya gömülü
    m.lathe([(0.150, 0.020), (0.150, 0.046), (0.134, 0.0585), (0.110, 0.0600), (0, 0.0600)], "pelus_beyaz", segments=36)
    patik(m, 0.130, 0.0018, "pelus_pembe", move(0, 0, 0.0599) @ YUKARI)
    for s in (-1, 1):
        kulakcik(m, 0.100, 0.082, "pelus_pembe", "gul", move(s * 0.150, 0.168, z + b + 0.004) @ turn("Z", -s * 14) @ turn("Y", s * 13), 0.34)
    kati_simit(m, 9, R, a + 0.008, b + 0.0115, z)
    m.hull_rings([(0.140, 0.0), (0.140, 0.060)], sides=14)


@item(malzeme="yumusak", katman="sabit")
def yatak_cilek(m):
    """Çilek biçimli mağara yatak; kedi yuvarlak kapısından içine girer."""
    dis = curve([(0.150, 0.000), (0.196, 0.022), (0.232, 0.100), (0.254, 0.200), (0.260, 0.285), (0.240, 0.365), (0.190, 0.418), (0.110, 0.442), (0.0, 0.446)], 4)
    ic = curve([(0.165, 0.030), (0.196, 0.090), (0.219, 0.190), (0.224, 0.280), (0.205, 0.350), (0.158, 0.394), (0.090, 0.411), (0.0, 0.414)], 4)
    kapi, orta = 0.164, 0.222

    def esik(pay, sutun):
        """Kapı çemberinin, çileğin yüzüne oturan noktaları; pay içeri çekilmedir."""
        spots = []
        for q in (TAM * j / sutun for j in range(sutun)):
            x, z = (kapi + 0.017) * math.cos(q), orta + (kapi + 0.017) * math.sin(q)
            r = profil_r(dis, z) - pay
            spots.append(Vector((x, -math.sqrt(max(r * r - x * x, 0.0)), z)))
        return spots

    def kabuk(profil, dip, sutun, satir, paint, pay):
        """Kapının ağzından arkaya doğru halka halka örülen yüzey: ağız tam daire kalır."""
        top, middle, rows = profil[-1][1], Vector((0, 0, orta)), [esik(pay, sutun)] + [[] for _ in range(satir - 1)]

        def carp(way):
            near, far = 0.0, 0.7
            for _ in range(22):
                t = (near + far) / 2
                spot = middle + way * t
                if dip < spot.z < top and math.hypot(spot.x, spot.y) < profil_r(profil, spot.z):
                    near = t
                else:
                    far = t
            return middle + way * near
        for j, first in enumerate(rows[0]):
            q, opened = TAM * j / sutun, math.acos(-(first - middle).normalized().y)
            for i in range(1, satir):
                angle = opened + (math.pi - opened) * (i / satir) ** 0.88
                rows[i].append(carp(Vector((math.sin(angle) * math.cos(q), -math.cos(angle), math.sin(angle) * math.sin(q)))))
        return orme(m, rows + [[carp(Vector((0, 1, 0)))]], paint)
    kabuk(dis, 0.0, 52, 15, "gul", 0.004)
    kabuk(ic, 0.030, 40, 10, "pelus_pembe", 0.012)
    # Kapının kabarık ağzı
    m.tube(esik(0.007, 52), 0.0210, "pelus_beyaz", sides=12, closed=True)
    # Tohumlar
    for a, s0 in [(a, 0.335) for a in range(36, 360, 48)] + [(a, 0.255) for a in (62, 104, 146, 188, 230, 272, 310)] + [(a, 0.165) for a in (64, 100, 148, 180, 212, 260, 296)] + [(a, 0.080) for a in (76, 128, 180, 232, 284)]:
        def tohum():
            m.ball(1.0, (0, 0, 0), "pelus_sari", scale=(0.0090, 0.0050, 0.0150), segments=10)
        yer = donel_yuz(dis, a, s0)
        spot = yer(0, 0)[0]
        if spot.y > 0 or math.hypot(spot.x, spot.z - orta) > kapi + 0.058:
            sar(m, tohum, yer)
    # Yapraklar, sap ve çiçek
    for k in range(7):
        sar(m, lambda: yassi_yaprak(m, 0.215 if k % 2 else 0.240, 0.100, "pelus_nane"), tepe_yuz(dis, 360 * k / 7 + 12), 0.001)
    m.tube(curve([(0, 0, 0.440), (0.004, 0, 0.470), (0.016, 0, 0.496)], 3), [0.022, 0.020, 0.018, 0.017, 0.016, 0.017, 0.018], "pelus_nane", sides=12)
    dolgun_cicek(m, 0.050, "pelus_beyaz", "pelus_sari", move(0.105, -0.115, 0.436) @ turn("Z", 38) @ turn("X", -48))
    # İçi: kabarık minder ve arka duvarda kalpler
    m.lathe([(0.134, 0.029), (0.146, 0.031), (0.150, 0.038), (0.145, 0.0445), (0.130, 0.0460), (0, 0.0460)], "pelus_beyaz", segments=32)
    kalpcik(m, 0.150, 0.0018, "pelus_pembe", move(0, -0.010, 0.0459) @ YUKARI, 28)
    for a, s0, en in ((180, 0.215, 0.070), (143, 0.175, 0.046), (217, 0.175, 0.046), (150, 0.290, 0.036), (210, 0.290, 0.036)):
        bak = donel_yuz(ic, a, s0)
        sar(m, lambda: kalpcik(m, en, 0.004, "pelus_beyaz"), lambda x, z: (bak(x, z)[0], -bak(x, z)[1]))

    m.hull_rings([(0.150, 0.0), (0.196, 0.022), (0.200, 0.046)], sides=16)
    for k in range(6):
        points = []
        for share in (0.0, 0.5, 1.0):
            q = math.radians(-90 + 41 + 278 * (k + share) / 6)
            points += [(r * math.cos(q), r * math.sin(q), z) for r, z in ((0.196, 0.022), (0.254, 0.200), (0.260, 0.285), (0.240, 0.365), (0.205, 0.405)) + (((0.200, 0.030), (0.200, 0.395)) if share != 0.5 else ())]
        m.hull(points)
    m.hull_rings([(0.225, 0.396), (0.196, 0.424), (0.110, 0.450)], sides=16)


@item(malzeme="yumusak", katman="sabit")
def kedi_tuneli(m):
    """Boğum boğum çizgili peluş tünel (X boyunca): iki ağzı da kocaman açılmış kedi ağzı, tepesinde bakma deliği."""
    orta, dis, ic, dip, delik = 0.205, 0.224, 0.214, 0.0135, 0.120

    def yer(x, a, r, alt):
        """a: tepeden ölçülen açı."""
        return x, r * math.sin(a), max(orta + r * math.cos(a), alt)

    def bogum(x):
        """Orta bölümün dışında her çizgi kabarık bir boğumdur."""
        t = (abs(x) - 0.150) / 0.072
        return 0.0075 * max(math.sin(math.pi * (t % 1.0)), 0.0) ** 0.6 if t > 0 else 0.0
    colors = ("pelus_beyaz", "pelus_pembe", "pelus_beyaz", "pelus_lila", "pelus_beyaz")
    sutun = [TAM * k / 32 for k in range(32)]
    for s in (-1, 1):
        for k, name in enumerate(colors):
            xs = [0.150 + 0.072 * (k + t) for t in (0.0, 0.10, 0.34, 0.66, 0.90, 1.0)]
            orme(m, [[yer(s * x, a, dis + bogum(x if x < 0.1499 + 0.072 * (k + 1) else 0.150), 0.002) for a in sutun] for x in xs], name)
        for k, name in enumerate(("pelus_pembe", "pelus_beyaz", "pelus_lila", "pelus_beyaz", "pelus_pembe")):
            orme(m, [[yer(s * (0.150 + 0.0745 * (k + t)), a, ic, dip) for a in sutun] for t in (0, 1)], name)
        patik(m, 0.110, 0.0016, "pelus_beyaz", move(s * 0.188, s * 0.032, dip) @ turn("Z", -s * 82) @ YUKARI)
        patik(m, 0.110, 0.0016, "gul", move(s * 0.338, -s * 0.034, dip) @ turn("Z", -s * 98) @ YUKARI)

    # Orta bölüm: tepedeki delikten dört yana açılan yama
    def orta_bolum(r, alt, paint):
        yan, uclar = [a for a in sutun if a <= math.pi + 1e-6], [-0.150, -0.075, 0.0, 0.075, 0.150]
        S = 10
        kenar = [(0.150, a) for a in yan[:S + 1]] + [(x, yan[S]) for x in uclar[::-1][1:-1]] + [(-0.150, a) for a in yan[:S + 1][::-1]]
        kenar += [(x, -a) for x, a in kenar[1:-1][::-1]]
        rows = []
        for t in (0.0, 0.10, 0.30, 0.55, 0.78, 1.0):
            row = []
            for x, a in kenar:
                far = math.hypot(x, a * r)
                hx, ha = x / far * delik, a * r / far * delik / r
                row.append(yer(hx + (x - hx) * t, ha + (a - ha) * t, r, alt))
            rows.append(row)
        orme(m, rows, paint)
        orme_acik(m, [[yer(x, a, r, alt) for x in uclar] for a in sutun[S:32 - S + 1]], paint)
    orta_bolum(dis, 0.002, "pelus_sari")
    orta_bolum(ic, dip, "pelus_pembe")
    m.tube([yer(delik * math.cos(t), delik * math.sin(t) / dis, dis - 0.003, 0) for t in (TAM * k / 32 for k in range(32))], 0.0135, "pelus_beyaz", sides=10, closed=True)
    for s in (-1, 1):
        # Çizgilerin arasındaki fitil
        m.tube([yer(s * 0.150, a, dis + 0.001, 0.005) for a in sutun], 0.0055, "gul", sides=6, closed=True)
        # Orta bölümün iki yanında kalp cepler
        for side in (-1, 1):
            bak = lambda x, z: ((-side * x, side * (dis * math.cos(z / dis + 0.02)), orta + dis * math.sin(z / dis + 0.02)), (0, side * math.cos(z / dis + 0.02), math.sin(z / dis + 0.02)))
            if s > 0:
                sar(m, lambda: kalpcik(m, 0.120, 0.007, "gul", nokta=28), bak)
                sar(m, lambda: surat(m, 0.074, move(0, 0, 0.004), ifade="neseli", yanak="pelus_pembe", parilti="pelus_beyaz"), bak, 0.0066)

    # Ağızlar: tombul halka, üstünde gözler, burun ve kulaklar
    for s in (-1, 1):
        x, renk = s * 0.520, "pelus_pembe" if s < 0 else "pelus_lila"
        turns = [TAM * k / 44 for k in range(44)]
        kalin = [0.0265 - 0.0135 * min(max((abs(math.degrees(a) - 180) - 72) / -34, 0.0), 1.0) for a in turns]
        m.tube([yer(x, a, 0.229, r + 0.001) for a, r in zip(turns, kalin)], kalin, renk, sides=12, closed=True)
        on = move(x, 0, 0) @ turn("Z", s * 90)

        def yanda(a, out=0.0265, r=0.229):
            """Halkanın dışa bakan yüzünde, tepeden a derece ötede bir yer."""
            q = math.radians(a)
            return on @ move(r * math.sin(q), -out, orta + r * math.cos(q))
        for q in (-1, 1):
            kubbe(m, (0.0150, 0.0070, 0.0200), "goz_siyah", yanda(q * 26, 0.0225) @ turn("X", -8), 18, 3)
            kubbe(m, (0.0055, 0.0042, 0.0064), "pelus_beyaz", yanda(q * 26, 0.0265) @ turn("X", -8), 10, 2, (-0.0045, 0.0, 0.0078))
            kubbe(m, (0.0150, 0.0040, 0.0095), "gul", yanda(q * 47, 0.0240), 14, 2)
        kubbe(m, (0.0110, 0.0060, 0.0078), "gul", yanda(0, 0.0240), 14, 2)
        for q in (-1, 1):
            kulakcik(m, 0.105, 0.088, renk, "gul", on @ move(q * 0.118, 0.004, 0.424) @ turn("Y", q * 27))

    # Çarpışma: taban, uzun duvar levhaları ve deliğin iki yanındaki çatı
    def levha(acilar, xs):
        uc, points = (acilar[0], acilar[-1]), []
        for x in xs:
            points += [(x, (dis + 0.004) * math.sin(math.radians(a)), max(orta + (dis + 0.004) * math.cos(math.radians(a)), 0.0)) for a in acilar]
            points += [(x, (ic - 0.002) * math.sin(math.radians(a)), max(orta + (ic - 0.002) * math.cos(math.radians(a)), 0.0)) for a in uc]
        m.hull(points)
    m.hull_box((1.080, 0.260, 0.0145), (0, 0, 0.00725))
    for s in (-1, 1):
        for low, high in ((33, 68), (68, 104), (104, 146)):
            levha([s * a for a in (low, (low + high) / 2, high)], (-0.530, 0.530))
        levha((-33, -16, 0, 16, 33), (s * 0.120, s * 0.530))


# --- Koşu tekeri: ayağı ve çarkı ayrı modeldir --------------------------------------------------------------------------

@item(malzeme="plastik", katman="sabit")
def kedi_tekeri(m):
    """Koşu tekerinin ayağı: tekere arkadan sarılan koca kedi. Mil merkezi (0, 0, 0.64); çarkın yeri boştur."""
    bulut = seyrelt(birlesik_cizgi([(s * 0.200, t * 0.135, 0.110) for s in (-1, 1) for t in (-1, 1)] + [(-0.070, -0.130, 0.120), (0.085, -0.120, 0.130), (0.0, 0.130, 0.120), (-0.215, 0.0, 0.095), (0.215, 0.0, 0.095)]
                                   + [[(-0.2, -0.13), (0.2, -0.13), (0.2, 0.13), (-0.2, 0.13)]], 260), 0.0016)
    katla(m, bulut, pahli(0.0, 0.030, 0.006, 0.015, 2), "sut")
    # Taşıyıcı: arkada oturan armut gövdeli kedi
    yan = curve([(0.225, 0.004), (0.272, 0.060), (0.290, 0.170), (0.280, 0.300), (0.248, 0.450), (0.212, 0.600), (0.194, 0.720), (0.208, 0.800), (0.250, 0.890), (0.264, 0.970), (0.244, 1.060), (0.186, 1.128), (0.100, 1.160), (0.0, 1.168)], 3)
    hat = seyrelt([(x, z) for x, z in yan] + [(-x, z) for x, z in yan[:-1][::-1]], 0.0012)
    arka = turn("Z", 180) @ turn("X", 90)
    katla(m, hat, pahli(0.196, 0.250, 0.018, 0.024, 3), "pembe", arka)
    m.lathe([(0.072, 0.186), (0.078, 0.190), (0.080, 0.198)], "seker", segments=28, matrix=arka @ move(0, 0.640, 0))
    m.lathe([(0, 0.1855), (0.072, 0.186)], "seker", segments=28, matrix=arka @ move(0, 0.640, 0))
    for s in (-1, 1):
        kulakcik(m, 0.156, 0.152, "pembe", "seker", move(s * 0.168, 0.222, 1.102) @ turn("Y", s * 14), 0.24)
        # Çarkın üstünden sarılan patiler; çarka 7 mm boşluk kalır
        m.tube(curve([(s * 0.128, 0.222, 1.120), (s * 0.128, 0.212, 1.196), (s * 0.128, 0.165, 1.234), (s * 0.128, 0.060, 1.2365), (s * 0.128, -0.010, 1.2365)], 4), 0.0215, "pembe", sides=14)
        m.ball(1.0, (s * 0.128, -0.020, 1.2375), "sut", scale=(0.0310, 0.0290, 0.0225), segments=18)
        for q in (-1, 0, 1):
            sar(m, lambda: kubbe(m, (0.0062, 0.0026, 0.0068), "seker", None, 10, 2, (q * 0.0150, 0, 0.0020 - 0.0035 * abs(q))), kure_yuzu((s * 0.128, -0.020, 1.2375), (0.0310, 0.0290, 0.0225)), 0.0002)
        # Tabanda tombul ayaklar
        ayak = move(s * 0.205, -0.170, 0.050) @ turn("Z", s * 10)
        m.ball(1.0, (0, 0, 0), "pembe", scale=(0.066, 0.060, 0.042), segments=22, matrix=ayak)
        for x, z, a, b in ((0.0, -0.008, 0.024, 0.017), (-0.031, 0.011, 0.0085, 0.010), (-0.011, 0.021, 0.0085, 0.010), (0.011, 0.021, 0.0085, 0.010), (0.031, 0.011, 0.0085, 0.010)):
            bak = kure_yuzu((0, 0, 0), (0.066, 0.060, 0.042), ayak)
            sar(m, lambda: kubbe(m, (a, 0.0035, b), "seker", None, 12, 2, (x, 0, z)), bak, 0.0002)
    # Arkası: çizgili sırt, kalp yama ve kıvrık kuyruk
    geri = move(0, 0.2495, 0) @ turn("Z", 180)
    for z, en in ((1.075, 0.050), (1.030, 0.078), (0.985, 0.050)):
        kabart(m, [(en * math.cos(t), z + 0.0125 * math.sin(t)) for t in (TAM * k / 16 for k in range(16))], 0.004, "seker", geri, 2, 0.35)
    kalpcik(m, 0.200, 0.010, "sut", geri @ move(0, 0, 0.640), 32)
    patik(m, 0.104, 0.005, "seker", geri @ move(0, -0.0085, 0.642))
    kuyruk = curve([(0.030, 0.245, 0.130), (0.060, 0.278, 0.140), (0.130, 0.284, 0.190), (0.165, 0.284, 0.290), (0.120, 0.284, 0.385), (0.040, 0.284, 0.400), (0.010, 0.284, 0.345), (0.050, 0.284, 0.310)], 4)
    m.tube(kuyruk, [0.024 - 0.0075 * k / (len(kuyruk) - 1) for k in range(len(kuyruk))], "seker", sides=12)
    m.ball(0.0215, kuyruk[-1], "sut", segments=14)

    kati_hat(m, bulut, 0.0, 0.030, -0.004)
    for low, high in ((0.0, 0.725), (0.715, 1.170)):
        m.hull([(s * x, y, z) for x, z in yan[::2] + yan[-2:] if low <= z <= high for s in (-1, 1) for y in (0.197, 0.249)])


@item(malzeme="yumusak", katman="kapi")
def kedi_tekeri_cark(m):
    """Koşu tekerinin çarkı. Ekseni Y, başlangıç noktası mil merkezi; dışı gökkuşağı, içi pati izli kilim, arkası yıldız oymalı."""
    colors = ("pelus_pembe", "pelus_sari", "pelus_nane", "pelus_mavi", "pelus_lila")

    def boya(c, n):
        r = math.hypot(c.x, c.z)
        if r < 0.5415:
            return "pelus_lila"
        if c.y < -0.158 or r < 0.572:
            return "pelus_beyaz"
        return colors[int((math.atan2(c.x, c.z) / TAM % 1.0) * 10) % 5]
    kesit = [(0.540, -0.176), (0.540, 0.158), (0.5445, 0.1715), (0.553, 0.1785), (0.562, 0.1800), (0.572, 0.1770), (0.5785, 0.1690), (0.580, 0.158), (0.580, -0.170), (0.5765, -0.178), (0.570, -0.180), (0.540, -0.180)]
    m.lathe(kesit, boya, segments=60, matrix=turn("X", 90))
    # Kilimin tırtıkları ve pati izleri
    for k in range(30):
        a = TAM * (k + 0.5) / 30
        c, s = math.cos(a), math.sin(a)
        orme_acik(m, [[(r * s + t * c, y, r * c - t * s) for r, t in ((0.5405, -0.0075), (0.5350, 0.0), (0.5405, 0.0075))] for y in (-0.156, 0.164)], "gul")
    for k in range(10):
        def ic_yuz(x, z):
            a = TAM * k / 10 + z / 0.54
            return (0.54 * math.sin(a), x + (0.050 if k % 2 else -0.045), 0.54 * math.cos(a)), (-math.sin(a), 0, -math.cos(a))
        sar(m, lambda: patik(m, 0.092, 0.0022, "pelus_beyaz"), ic_yuz, 0.0004)
    # Arka disk: beş yıldız, aralarında yuvarlak delikler
    delikler = []
    for k in range(5):
        a = TAM * k / 5 + math.pi / 2
        c, s = 0.315 * math.cos(a), 0.315 * math.sin(a)
        delikler.append([(c + x * math.sin(a) + y * math.cos(a), s - x * math.cos(a) + y * math.sin(a)) for x, y in yildiz_cizgisi(0.215, 0.56, pay=0.40, adim=3)])
        delikler.append(daire(0.036, 18, 0.415 * math.cos(a + TAM / 10), 0.415 * math.sin(a + TAM / 10)))
        delikler.append(daire(0.022, 14, 0.230 * math.cos(a + TAM / 10), 0.230 * math.sin(a + TAM / 10)))
    delikli_levha(m, daire(0.545, 60), delikler, -0.180, -0.162, "pelus_pembe", kenar="pelus_sari", r=0.005, adim=2, matrix=turn("X", 90))
    cicekcik(m, 0.190, 0.020, "pelus_beyaz", "pelus_sari", move(0, 0.1625, 0), 6)
    m.hull_box((0.05, 0.05, 0.05), (0, 0, 0))


# --- Top havuzu ------------------------------------------------------------------------------------------------------------

@item(malzeme="yumusak", katman="sabit")
def top_havuzu(m):
    """Beş taç yapraklı çiçek havuz; tombul kenarının üstünde yürünür, içi toplar için boştur."""
    colors, bol = ("pelus_pembe", "pelus_sari", "pelus_nane", "pelus_mavi", "pelus_lila"), 18
    adet = 5 * bol

    def orta(a):
        """Kenarın orta çizgisinin merkeze uzaklığı; a = 0 öndeki yaprağın ucudur."""
        return 0.588 + 0.062 * abs(math.cos(2.5 * a)) ** 0.75

    def nokta(a, r):
        return r * math.sin(a), -r * math.cos(a)
    cizgi = [nokta(TAM * (k - 0.0) / adet, orta(TAM * k / adet)) for k in range(adet)]
    kesit = [(-0.050, 0.010), (-0.051, 0.140), (-0.050, 0.262), (-0.043, 0.308), (-0.029, 0.334), (-0.010, 0.340), (0.010, 0.340), (0.029, 0.334), (0.043, 0.308), (0.050, 0.262), (0.0515, 0.140), (0.047, 0.022), (0.036, 0.0)]
    cevre(m, cizgi, kesit, lambda c, n: colors[int(((math.atan2(c.x, -c.y) / TAM + 0.1) % 1.0) * 5) % 5])
    zemin = seyrelt(kaydir(cizgi, -0.040), 0.0015)
    katla(m, zemin, [(0.0, 0.004), (0.0, 0.020)], "pelus_beyaz")
    # Tabanda çiçeğin göbeği ve damarları: toplar azalınca görünür
    yassi(m, 0.130, 0.0022, "pelus_sari", move(0, 0, 0.0199) @ YUKARI, nokta=30)
    for k in range(5):
        a = TAM * (k + 0.5) / 5
        m.tube([(*nokta(a, orta(a) + pay), z) for pay, z in kesit[:-1]], 0.0085, "gul", sides=6)
        m.tube([(*nokta(TAM * k / 5, r), 0.0205) for r in (0.180, 0.270, 0.360)], [0.0032, 0.0044, 0.0016], "pelus_pembe", sides=6)

    def dis_yuz(a0):
        """a0 açısındaki yaprağın dış yanağı."""
        def yer(x, z):
            a = a0 + x / 0.70
            r = orta(a) + profil_r([(0.047, 0.022), (0.0515, 0.140), (0.050, 0.262), (0.043, 0.308)], z)
            return Vector((*nokta(a, r), z))

        def yuzey(x, z):
            spot = yer(x, z)
            out = (yer(x + 0.004, z) - yer(x - 0.004, z)).cross(yer(x, z + 0.004) - yer(x, z - 0.004)).normalized()
            return spot, out
        return yuzey
    sar(m, lambda: surat(m, 0.300, move(0, 0, 0.175), ifade="gulen", yanak="gul", parilti="pelus_beyaz"), dis_yuz(0.0), 0.0006)
    for k in range(1, 5):
        sar(m, lambda: cicekcik(m, 0.150, 0.010, "pelus_beyaz", colors[(k + 1) % 5], move(0, 0, 0.160)), dis_yuz(TAM * k / 5))
        for x, z, en in ((-0.160, 0.110, 0.052), (0.155, 0.215, 0.044)):
            sar(m, lambda: kalpcik(m, en, 0.005, "gul", move(x, 0, z), 18), dis_yuz(TAM * k / 5))

    kati_hat(m, zemin, 0.0, 0.020)
    for k in range(10):
        points = []
        for share in (0.0, 0.34, 0.68, 1.0):
            a = TAM * (k + share) / 10
            r = orta(a)
            points += [(*nokta(a, r + pay), z) for pay, z in ((0.049, 0.0), (0.050, 0.262), (0.029, 0.334), (0.010, 0.340))]
            if share in (0.0, 1.0):
                points += [(*nokta(a, r + pay), z) for pay, z in ((-0.036, 0.0), (-0.037, 0.262), (-0.018, 0.334), (-0.002, 0.340))]
        m.hull(points)


@item(malzeme="plastik", kutle=0.03, kure=0.037, tasinir=True)
def havuz_topu(m):
    """Top havuzunun topu; iki yanında kalp kabartması. Yüzlercesi birden çizilir, üçgeni azdır."""
    r = 0.037
    m.ball(r, (0, 0, r), "renkli", segments=18)
    for a in (0, 180):
        sar(m, lambda: yama(m, kalp_cizgisi(0.038, 16), 0.0014, "sut", kat=2), kure_yuzu((0, 0, r), (r, r, r), move(0, 0, 0) @ turn("Z", a)), 0.0002)


# --- Karton kutular ve şato ------------------------------------------------------------------------------------------------

def oluklu(m, ust, alt, matrix=None, adim=0.0085):
    """Kesik karton kenarı: iki tabakanın arasında zikzak oluk. ust ve alt, kenarın (baş, son) noktalarıdır."""
    (a, b), (c, d) = [Vector(p) for p in ust], [Vector(p) for p in alt]
    count = max(2, round((b - a).length / adim))
    rows = ([a.lerp(b, k / count) for k in range(count + 1)], [c] + [c.lerp(d, (k + 0.5) / count) for k in range(count)] + [d])
    high, low = [[m.bm.verts.new(p) for p in row] for row in rows]
    acik = [m.bm.faces.new((low[k], low[k + 1], high[k])) for k in range(count + 1)]
    koyu = [m.bm.faces.new((high[k], low[k + 1], high[k + 1])) for k in range(count)]
    m._finish(acik + koyu, "karton", matrix)
    m._paint(koyu, "ahsap_koyu")
    for face in acik + koyu:
        face.smooth = False


def boya_birlestir(m, eski, yeni):
    """Az kullanılan bir boyayı ötekine katar; malzeme sayısı bütçede kalır."""
    first, second = m.slot(eski), m.slot(yeni)
    for face in m.bm.faces:
        if face.material_index == first:
            face.material_index = second


def kapakcik(m, en, uzun, matrix, egim, ic="karton", kalin=0.005):
    """Dışa açılmış kutu kapağı. Menteşe x boyunca, başlangıçta; kapak -Y'ye açılır, egim yatayın altına kaç derece düştüğüdür."""
    path, spot, lean = [(0.0, 0.0)], Vector((0.0, 0.0)), 80.0
    for goal, step in ((40.0, 0.006), (0.0, 0.006), (-egim * 0.6, 0.007), (-egim, 0.008), (-egim - 1.5, uzun * 0.5), (-egim - 3.0, uzun * 0.5)):
        a = math.radians(goal)
        spot = spot + Vector((math.cos(a), math.sin(a))) * step
        path.append((spot.x, spot.y))
        lean = goal
    a = math.radians(lean)
    down = Vector((0, math.sin(a), -math.cos(a))) * kalin
    top = [[(s * (en / 2 - (0.012 * k / 6 if k > 2 else 0.0)), -y, z) for s in (-1, 1)] for k, (y, z) in enumerate(path)]
    low = [[Vector(p) + (Vector((0, 0.0, -kalin)) if k < 2 else down) for p in row] for k, row in enumerate(top)]
    orme_acik(m, top, ic, matrix=matrix)
    orme_acik(m, low, "karton", matrix=matrix)
    oluklu(m, (top[-1][0], top[-1][1]), (low[-1][0], low[-1][1]), matrix)
    for side in (0, 1):
        orme_acik(m, [[t[side], l[side]] for t, l in zip(top[:5], low[:5])], "karton", matrix=matrix)
        for k in (4, 5):
            oluklu(m, (top[k][side], top[k + 1][side]), (low[k][side], low[k + 1][side]), matrix)


def boya_izi(m, yol, paint, matrix, kalin=0.0021, kapali=False):
    """Mum boyayla çizilmiş çizgi: karton yüzeyine yarı gömülü yassı ip. yol (x, z) noktaları."""
    m.tube([(x, -0.0002, z) for x, z in yol], kalin, paint, sides=6, closed=kapali, flat=1.0, matrix=matrix)


def duzle(faces, alan=0.003):
    """Geniş düz yüzler düz gölgelensin: yuvarlak köşenin eğimi duvara yayılmasın."""
    for face in faces:
        if face.calc_area() > alan:
            face.smooth = False


def kenar_bandi(m, en, matrix, kalin=0.006, boy=0.020, paint="bant", kalp="sut"):
    """Kesik karton kenarının üstünden aşırılmış kalpli bant; başlangıç kenarın dış üst çizgisinin ortası, önü -Y."""
    kesit = [(-0.0011, -boy), (-0.0011, -0.001), (0.0, 0.0011), (kalin, 0.0011), (kalin + 0.0011, -0.001), (kalin + 0.0011, -boy)]
    orme_acik(m, [[(s * en / 2, y, z) for s in (-1, 1)] for y, z in kesit], paint, matrix=matrix)
    count = max(2, round(en / 0.046))
    for k in range(count):
        kabart(m, [(en * ((k + 0.5) / count - 0.5) + x, z - boy * 0.52) for x, z in kalp_cizgisi(boy * 0.62, 14)], 0.0022, kalp, matrix, 1, 0.12)


def karton_kutu(m, en, derin, boy, kapaklar, ic="karton"):
    """Üstü açık kutu: cidarı, yanlara açılmış kapakları ve çarpışması. kapaklar: yön açısı -> (uzunluk, eğim)."""
    kalin, hat = 0.006, kutu_cizgisi(en, derin, 0.009, 2)
    rows = [(-0.006, 0.0), (0.0, 0.005), (0.0, boy), (-kalin, boy), (-kalin, 0.008)]
    faces = orme(m, [[(x, y, z) for x, y in kaydir(hat, pay)] for pay, z in rows], "karton", None, True, True)
    duzle(faces)
    if ic != "karton":
        m._paint([face for face in faces if face.normal.z > 0.9 and face.calc_center_median().z < 0.02], ic)
    for a, (uzun, egim) in kapaklar.items():
        genis, uzak = (en, derin) if a % 180 == 0 else (derin, en)
        kapakcik(m, genis - 0.024, uzun, turn("Z", a) @ move(0, -uzak / 2 + 0.001, boy - 0.001), egim)
    # Tabanın birleşme çizgisi: içine oturan kedi görür
    m.box((en - 0.016, 0.0016, 0.0012), (0, 0, 0.0084), "ahsap_koyu", radius=0)
    m.hull_tub((en, derin), 0.0, boy, wall=0.012, floor=0.0090)


def kalpli_bant(m, yol, en, matrix, paint="bant", kalp="sut", ara=0.045):
    """Üstü kalpli koli bandı; yol (x, z) noktalarından geçen düz şerit."""
    line = Yol([(x, 0, z) for x, z in yol])
    a, b = Vector((yol[0][0], 0, yol[0][1])), Vector((yol[-1][0], 0, yol[-1][1]))
    way = (b - a).normalized()
    side = Vector((way.z, 0, -way.x)) * en / 2
    dis = 7
    left = [a - side, *[a + side * (2 * k / dis - 1) + way * (0.004 if k % 2 else 0.0) for k in range(1, dis)], a + side]
    right = [b + side, *[b + side * (1 - 2 * k / dis) + way * (0.004 if k % 2 else 0.0) for k in range(1, dis)], b - side]
    cizgi = [(p.x, p.z) for p in left + right]
    kabart(m, cizgi if sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(cizgi, cizgi[1:] + cizgi[:1])) > 0 else cizgi[::-1], 0.0012, paint, matrix, 1, 0.0)
    count = max(1, round(line.boy / ara))
    for k in range(count):
        spot = line(line.boy * (k + 0.5) / count)[0]
        kabart(m, [(spot.x + x, spot.z + z) for x, z in kalp_cizgisi(en * 0.50, 16)], 0.0024, kalp, matrix, 1, 0.12)


@item(malzeme="kagit", katman="sabit")
def karton_kucuk(m):
    """Küçük açık kutu: kalpli bantla kapatılmış, gülen, üstüne patiyle damga vurulmuş."""
    en, derin, boy = 0.34, 0.28, 0.17
    karton_kutu(m, en, derin, boy, {180: (0.075, 48), 90: (0.068, 36), 270: (0.068, 52)})
    on = move(0, -derin / 2, 0)
    kenar_bandi(m, en - 0.020, on @ move(0, 0, boy))
    surat(m, 0.176, on @ move(0, 0, 0.074), ifade="neseli", goz="cikolata", yanak="bant", parilti="sut")
    for s in (-1, 1):
        yan = turn("Z", s * 90) @ move(0, -en / 2, 0)
        kalpli_bant(m, [(0.0, boy - 0.030), (0.0, 0.004)], 0.044, yan)
    geri = turn("Z", 180) @ move(0, -derin / 2, 0)
    for x, z, en2, a in ((-0.085, 0.072, 0.074, 18), (0.070, 0.090, 0.060, -14), (0.010, 0.044, 0.044, 6)):
        patik(m, en2, 0.0016, "bant", geri @ move(x, 0, z) @ turn("Y", a))
    patik(m, 0.110, 0.0014, "bant", move(0.050, 0.055, 0.0079) @ turn("Z", -20) @ YUKARI)


@item(malzeme="kagit", katman="sabit")
def karton_orta(m):
    """Orta kutu: ön kapağı kedi kulağı biçiminde kesilmiş, yüzü keçeli kalemle çizilmiş."""
    en, derin, boy = 0.44, 0.36, 0.26
    karton_kutu(m, en, derin, boy, {180: (0.110, 52), 90: (0.100, 58), 270: (0.100, 42)})
    on = move(0, -derin / 2, 0)
    # Kulaklar: ön kapaktan kesilmiş, içleri pembe boyalı
    for s in (-1, 1):
        kulak = yuvarla([(s * 0.196, 0.0), (s * 0.176, 0.098), (s * 0.052, 0.0)][::s], 0.16, 4)
        katla(m, kulak, [(0.0, 0.0), (0.0, 0.0055)], "karton", on @ move(0, 0.0058, boy - 0.0005) @ turn("X", 90))
        kabart(m, [(s * 0.146 + (x - s * 0.146) * 0.58, 0.006 + (z - 0.028) * 0.58 + 0.026) for x, z in kulak], 0.0016, "seker", on @ move(0, 0.0003, boy), 1, 0.05)
    surat(m, 0.230, on @ move(0, 0, 0.140), ifade="mutlu", goz="cikolata", yanak="seker", parilti="sut", kabarik=0.6)
    for s in (-1, 1):
        for a, x, z in ((10, 0.128, 0.142), (-3, 0.132, 0.122), (-16, 0.128, 0.102)):
            c, n = math.cos(math.radians(a)), math.sin(math.radians(a))
            boya_izi(m, [(s * x, z), (s * (x + 0.030 * c), z + 0.030 * n), (s * (x + 0.056 * c), z + 0.056 * n - 0.002)], "cikolata", on, 0.0019)
    # Alnındaki tekir çizgileri
    for x, h in ((-0.022, 0.028), (0.0, 0.038), (0.022, 0.028)):
        boya_izi(m, [(x, boy - 0.006), (x * 0.92, boy - 0.006 - h)], "cikolata", on, 0.0026)
    for s in (-1, 1):
        yan = turn("Z", s * 90) @ move(0, -en / 2, 0)
        for x, z, r, a in ((-0.090, 0.150, 0.080, 16), (0.030, 0.090, 0.100, -12), (0.115, 0.180, 0.064, 22)):
            patik(m, r, 0.0016, "seker", yan @ move(x * s, 0, z) @ turn("Y", a * s))
    # Arkada kuyruk
    geri = turn("Z", 180) @ move(0, -derin / 2, 0)
    m.tube([(x, -0.0004, z) for x, _, z in curve([(0.080, 0, 0.006), (0.090, 0, 0.060), (0.050, 0, 0.100), (-0.010, 0, 0.096), (-0.050, 0, 0.116), (-0.044, 0, 0.152), (-0.010, 0, 0.150)], 4)], 0.0042, "cikolata", sides=6, matrix=geri)
    kalpcik(m, 0.150, 0.0014, "seker", move(0, 0.010, 0.0079) @ YUKARI, 26)


@item(malzeme="kagit", katman="sabit")
def karton_buyuk(m):
    """Büyük kutu: dört yanı mum boyayla resimli; içinde yumuşak battaniye."""
    en, derin, boy = 0.62, 0.52, 0.38
    karton_kutu(m, en, derin, boy, {180: (0.130, 50), 90: (0.115, 38), 270: (0.115, 54)})
    on = move(0, -derin / 2, 0)
    kenar_bandi(m, en - 0.020, on @ move(0, 0, boy), boy=0.026)

    def cember(x, z, r, n=20, boy_=1.0):
        return [(x + r * math.cos(TAM * k / n), z + r * boy_ * math.sin(TAM * k / n)) for k in range(n)]

    def kedicik(x, z, r, paint, matrix):
        """Çizgi kedi: baş, kulaklar, gövde, kuyruk ve küçük yüz."""
        basi = [(x + r * math.cos(math.radians(a)), z + r * 0.86 * math.sin(math.radians(a))) for a in range(128, 412, 24)]
        boya_izi(m, basi + [(x + r * 0.76, z + r * 1.42), (x + r * 0.26, z + r * 0.86), (x - r * 0.26, z + r * 0.86), (x - r * 0.76, z + r * 1.42)], paint, matrix, kapali=True)
        boya_izi(m, [(x - r * 0.52, z - r * 0.66), (x - r * 0.74, z - r * 2.2), (x + r * 0.74, z - r * 2.2), (x + r * 0.52, z - r * 0.66)], paint, matrix)
        boya_izi(m, [(px, pz) for px, _, pz in curve([(x + r * 0.74, 0, z - r * 2.05), (x + r * 1.45, 0, z - r * 1.8), (x + r * 1.40, 0, z - r * 1.0), (x + r * 1.75, 0, z - r * 0.7)], 3)], paint, matrix)
        for s in (-1, 1):
            kubbe(m, (r * 0.10, 0.0018, r * 0.14), paint, matrix, 10, 2, (x + s * r * 0.38, 0, z + r * 0.05))
            boya_izi(m, [(x + s * r * 0.30, z - r * 0.20), (x + s * r * 0.15, z - r * 0.32), (x, z - r * 0.20)], paint, matrix, 0.0016)
    # Önde: güneşli bir gün; ev, çiçek, kedi ve kalp
    boya_izi(m, [(-0.290, 0.040), (-0.200, 0.046), (-0.100, 0.038), (0.0, 0.046), (0.100, 0.038), (0.200, 0.046), (0.290, 0.040)], "yaprak_acik", on, 0.0034)
    boya_izi(m, [(-0.235, 0.046), (-0.235, 0.155), (-0.085, 0.155), (-0.085, 0.046)], "cilek", on, 0.0027)
    boya_izi(m, [(-0.258, 0.150), (-0.160, 0.238), (-0.062, 0.150)], "mavi", on, 0.0030)
    boya_izi(m, [(-0.185, 0.044), (-0.185, 0.092), (-0.160, 0.106), (-0.135, 0.092), (-0.135, 0.044)], "mavi", on)
    boya_izi(m, cember(-0.205, 0.126, 0.013, 12), "ordek", on)
    kabart(m, [(-0.112 + x, 0.126 + z) for x, z in kalp_cizgisi(0.026, 16)], 0.0016, "cilek", on, 1, 0.1)
    boya_izi(m, cember(0.225, 0.288, 0.036), "ordek", on, 0.0028, True)
    for k in range(9):
        a = TAM * k / 9
        boya_izi(m, [(0.225 + 0.047 * math.cos(a), 0.288 + 0.047 * math.sin(a)), (0.225 + 0.066 * math.cos(a), 0.288 + 0.066 * math.sin(a))], "ordek", on, 0.0025)
    kedicik(0.075, 0.134, 0.040, "cikolata", on)
    for x, z, paint in ((0.190, 0.108, "cilek"), (0.240, 0.092, "mavi")):
        boya_izi(m, [(x, 0.044), (x + 0.003, z - 0.014)], "yaprak_acik", on)
        kabart(m, [(x + px, z + pz) for px, pz in cicek_cizgisi(0.042, 5, 25)], 0.0014, paint, on, 1, 0.12)
        kubbe(m, (0.0065, 0.0026, 0.0065), "ordek", on, 10, 2, (x, 0, z))
    kabart(m, [(0.012 + x, 0.292 + z) for x, z in kalp_cizgisi(0.060, 24)], 0.0014, "bant", on, 1, 0.08)
    kabart(m, [(-0.045 + x, 0.262 + z) for x, z in kalp_cizgisi(0.034, 18)], 0.0014, "cilek", on, 1, 0.08)
    # Yanlarda gökkuşağı ile bant, arkada pati izinden bir yol
    for s in (-1, 1):
        yan = turn("Z", s * 90) @ move(0, -en / 2, 0)
        for k, paint in enumerate(("cilek", "ordek", "yaprak_acik", "mavi")):
            boya_izi(m, [((0.125 - 0.0125 * k) * math.cos(math.pi * i / 12), 0.105 + (0.125 - 0.0125 * k) * math.sin(math.pi * i / 12)) for i in range(13)], paint, yan, 0.0042)
        for x in (-0.108, 0.108):
            kabart(m, [(x + px, 0.098 + pz) for px, pz in birlesik_cizgi([(-0.022, -0.004, 0.016), (0.022, -0.004, 0.016), (0.0, 0.006, 0.020)], 22)], 0.0030, "bant", yan, 2, 0.25)
    geri = turn("Z", 180) @ move(0, -derin / 2, 0)
    for x, z, a in ((-0.215, 0.080, -58), (-0.125, 0.150, -40), (-0.040, 0.120, -72), (0.050, 0.180, -44), (0.130, 0.250, -28), (0.225, 0.235, -66)):
        patik(m, 0.070, 0.0016, "bant" if x < 0 else "cilek", geri @ move(x, 0, z) @ turn("Y", -a))
    # Battaniye: köşeleri kıvrımlı, kalpli
    ortu_hat = [(x * (1 + 0.020 * math.sin(9 * math.atan2(y, x))), y * (1 + 0.022 * math.cos(8 * math.atan2(y, x)))) for x, y in kutu_cizgisi(0.520, 0.420, 0.070, 7)]
    katla(m, ortu_hat, [(0.0, 0.0082), (0.0, 0.0105), (-0.004, 0.0120)], "bant", turn("Z", 5))
    for x, y, en2 in ((-0.150, 0.090, 0.070), (0.020, 0.120, 0.052), (0.150, 0.060, 0.074), (-0.060, -0.020, 0.060), (0.110, -0.090, 0.056), (-0.170, -0.110, 0.066)):
        kalpcik(m, en2, 0.0012, "cilek", move(x, y, 0.0119) @ turn("Z", 40 * x / 0.15) @ YUKARI, 18)
    boya_birlestir(m, "ahsap_koyu", "cikolata")


@item(malzeme="kagit", katman="sabit", tirmala=True)
def karton_sato(m):
    """Kartondan kedi şatosu: kemer kapıdan içeri girilir; terası z 0.50, kulelerin üstü z 0.80. Mazgalları kedi kulağıdır."""
    dik, kalin = turn("X", 90), 0.007

    def duvar(x0, x1, y, z0, z1, delikler=(), matrix=None, kenar="bant"):
        """Öne bakan karton duvar; delikler (x, z) hatlarıdır."""
        delikli_levha(m, [(x0, z0), (x1, z0), (x1, z1), (x0, z1)], list(delikler), 0.0, kalin, "karton", kenar=kenar, matrix=(matrix or Matrix()) @ move(0, y + kalin, 0) @ dik)

    def kutu(x0, x1, y0, y1, z0, z1, yuzler, paint="karton"):
        """Yalnız istenen yüzleri olan kutu: s sağ, o sol, a arka, u üst."""
        v = {(i, j, k): (x, y, z) for i, x in enumerate((x0, x1)) for j, y in enumerate((y0, y1)) for k, z in enumerate((z0, z1))}
        hepsi = {"s": [(1, 0, 0), (1, 1, 0), (1, 1, 1), (1, 0, 1)], "o": [(0, 1, 0), (0, 0, 0), (0, 0, 1), (0, 1, 1)], "a": [(1, 1, 0), (0, 1, 0), (0, 1, 1), (1, 1, 1)], "u": [(0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1)]}
        for ad in yuzler:
            face = m.bm.faces.new([m.bm.verts.new(v[p]) for p in hepsi[ad]])
            face.normal_update()
            m._paint([face], paint)
            face.smooth = False

    # Kuleler: gövde, içi koyu görünen pencereler, taşan tepelik
    kemer = [(0.036 * math.cos(a), 0.052 + 0.036 * math.sin(a)) for a in (math.pi * k / 10 for k in range(11))] + [(-0.036, 0.0), (0.036, 0.0)]
    for s in (-1, 1):
        x = s * 0.341
        x0, x1, y0, y1 = x - 0.122, x + 0.122, -0.298, -0.050
        pencere = [[(x + px, 0.560 + pz) for px, pz in kemer], [(x + px, 0.330 + pz) for px, pz in kalp_cizgisi(0.090, 26)]]
        duvar(x0, x1, y0, 0.0, 0.752, pencere)
        kutu(x0, x1, y0 + kalin, y1, 0.0, 0.752, "soa")
        ic = m.bm.faces.new([m.bm.verts.new(q) for q in ((x0, y0 + 0.070, 0.24), (x1, y0 + 0.070, 0.24), (x1, y0 + 0.070, 0.70), (x0, y0 + 0.070, 0.70))])
        m._paint([ic], "ahsap_koyu")
        ic.smooth = False
        # Tepelik: tabla ve kedi başı biçimli mazgallar
        m.box((0.270, 0.270, 0.054), (x, -0.174, 0.773), "karton", radius=0.004, steps=1)
        for a in (0, 90, 180, 270):
            for k in (-1, 1):
                mazgal = yuvarla([(k * 0.068 + px, pz) for px, pz in ((-0.052, 0.020), (0.052, 0.020), (0.053, 0.072), (0.022, 0.052), (-0.022, 0.052), (-0.053, 0.072))], 0.24, 2)
                m.prism(mazgal, 0.0, kalin, "karton", radius=0, matrix=move(x, -0.174, 0.770) @ turn("Z", a) @ move(0, -0.1275, 0) @ dik)
        # Tepeliğin altındaki bant ve düğme kalpler
        for a in (0, s * 90):
            on = move(x, -0.174, 0.773) @ turn("Z", a) @ move(0, -0.1352, 0)
            for k in (-1, 0, 1):
                kalpcik(m, 0.034, 0.0032, "bant", on @ move(k * 0.082, 0, 0), 16)
        # Bayrak: pipet direk, üçgen flama
        fx, fy = x + s * 0.112, -0.062
        m.tube([(fx, fy, 0.790), (fx, fy, 1.000)], 0.0046, "sut", sides=10)
        for k in range(5):
            m.tube([(fx, fy, 0.822 + 0.036 * k), (fx, fy, 0.838 + 0.036 * k)], 0.0053, "bant", sides=10)
        m.ball(0.0100, (fx, fy, 1.006), "ordek", segments=12)
        paint = "cilek" if s < 0 else "mavi"
        dalga = lambda t: 0.007 * math.sin(5.2 * t)
        flama = [[(fx - s * 0.118 * t, fy + dalga(t) + d, 0.952 + h * (1 - t)) for h, d in ((-0.040, 0.0), (0.0, 0.0), (0.040, 0.0))] for t in (0.0, 0.2, 0.4, 0.6, 0.8, 0.96)]
        orme_acik(m, flama, paint)
        kabart(m, [(px, pz) for px, pz in kalp_cizgisi(0.030, 16)], 0.0025, "sut", move(fx - s * 0.036, fy + dalga(0.3) - 0.0006, 0.952), 1, 0.1)
        kabart(m, [(px, pz) for px, pz in kalp_cizgisi(0.030, 16)], 0.0025, "sut", move(fx - s * 0.036, fy + dalga(0.3) + 0.0006, 0.952) @ turn("Z", 180), 1, 0.1)

    # Orta bölüm: kemer kapılı ön duvar, geniş arka oda, teras
    kapi = [(0.160, 0.0)] + [(0.160 * math.cos(a), 0.180 + 0.160 * math.sin(a)) for a in (math.pi * k / 18 for k in range(19))] + [(-0.160, 0.0)]
    on_hat = [(-0.222, 0.0)] + kapi[::-1] + [(0.222, 0.0), (0.222, 0.500), (-0.222, 0.500)]
    delikli_levha(m, on_hat, [], 0.0, kalin, "karton", matrix=move(0, -0.270 + kalin, 0) @ dik)
    m.tube([(x, -0.2695, z) for x, z in [(0.168, 0.0)] + [(0.168 * math.cos(a), 0.180 + 0.168 * math.sin(a)) for a in (math.pi * k / 20 for k in range(21))] + [(-0.168, 0.0)]], 0.0085, "bant", sides=8)
    # Arka odanın duvarları iki tabakadır: dıştan ve içten görünür
    kutu(-0.470, 0.470, -0.050, 0.304, 0.0, 0.496, "soa")
    kutu(-0.463, 0.463, -0.050, 0.297, 0.0, 0.494, "soa")
    teras = [(-0.475, -0.047), (-0.222, -0.047), (-0.222, -0.276), (0.222, -0.276), (0.222, -0.047), (0.475, -0.047), (0.475, 0.310), (-0.475, 0.310)]
    delikli_levha(m, teras, [], 0.492, 0.500, "karton")
    oluklu(m, ((-0.222, -0.2768, 0.4995), (0.222, -0.2768, 0.4995)), ((-0.222, -0.2768, 0.4925), (0.222, -0.2768, 0.4925)))
    # Terasın önünde alçak kulak mazgallar yoktur: kedi buradan atlar. Yerde pati, kenarda bant
    patik(m, 0.150, 0.0014, "bant", move(0.0, 0.080, 0.4999) @ YUKARI)
    for x, y, en in ((-0.300, 0.170, 0.070), (0.310, 0.060, 0.060), (0.230, 0.220, 0.050), (-0.180, 0.020, 0.044)):
        kalpcik(m, en, 0.0013, "cilek", move(x, y, 0.4999) @ turn("Z", x * 90) @ YUKARI, 18)

    # Mum boya çizimler
    on = move(0, -0.270, 0)
    kulaklar_ = yuvarla([(-0.052, 0.0), (-0.050, 0.052), (-0.012, 0.022), (0.012, 0.022), (0.050, 0.052), (0.052, 0.0), (0.030, -0.030), (-0.030, -0.030)][::-1], 0.30, 3)
    kabart(m, [(x, 0.418 + z) for x, z in kulaklar_], 0.0030, "sut", on, 2, 0.12)
    surat(m, 0.072, on @ move(0, -0.0030, 0.414), ifade="mutlu", goz="cikolata", yanak="bant", parilti="sut")
    for s in (-1, 1):
        kule = move(s * 0.341, -0.298, 0)
        # Taşlar
        for x, z, en in ((-0.080, 0.690, 0.052), (0.070, 0.500, 0.056), (-0.074, 0.470, 0.048), (0.076, 0.240, 0.052), (-0.080, 0.180, 0.056), (0.020, 0.130, 0.050), (0.074, 0.690, 0.044)):
            boya_izi(m, kutu_cizgisi(en, 0.026, 0.009, 2, x, z), "bant", kule, 0.0021, True)
        # Dipten tırmanan sarmaşık
        dal = curve([(s * 0.100, 0, 0.004), (s * 0.070, 0, 0.060), (s * 0.104, 0, 0.130), (s * 0.084, 0, 0.210), (s * 0.106, 0, 0.300), (s * 0.090, 0, 0.390)], 4)
        boya_izi(m, [(x, z) for x, _, z in dal], "yaprak_acik", kule, 0.0027)
        for k, (x, _, z) in enumerate(dal[1:-1:2]):
            yon = 1 if k % 2 else -1
            kabart(m, [(x + yon * (0.013 + 0.011 * math.cos(t)), z + 0.004 + 0.0065 * math.sin(t)) for t in (TAM * i / 10 for i in range(10))], 0.0022, "yaprak_acik", kule, 1, 0.2)
        minik_cicek(m, 0.036, 0.0030, "sut", "ordek", kule @ move(dal[-1][0], 0, dal[-1][2] + 0.012))
        minik_cicek(m, 0.030, 0.0030, "cilek", "ordek", kule @ move(dal[9][0] - s * 0.024, 0, dal[9][2]))
        # Yan duvar: kocaman pati ve yıldızlar
        yan = turn("Z", s * 90) @ move(0, -0.470, 0)
        patik(m, 0.170, 0.0018, "bant", yan @ move(s * 0.130, 0, 0.260))
        for x, z, en in ((0.050, 0.400, 0.054), (0.225, 0.410, 0.040), (0.040, 0.130, 0.044), (0.235, 0.110, 0.056)):
            yildizcik(m, en, 0.0022, "ordek", yan @ move(s * x, 0, z), kat=1)
        kule_yan = turn("Z", s * 90) @ move(0, -0.463, 0)
        kalpcik(m, 0.080, 0.0022, "cilek", kule_yan @ move(-s * 0.174, 0, 0.610), 20)
    # Arkada gülen bulut ve kalp yağmuru
    geri = turn("Z", 180) @ move(0, -0.304, 0)
    boya_izi(m, [(x, 0.330 + z) for x, z in seyrelt(birlesik_cizgi([(-0.100, -0.020, 0.052), (0.105, -0.020, 0.052), (-0.030, 0.025, 0.068), (0.052, 0.016, 0.058), [(-0.10, -0.072), (0.105, -0.072), (0.105, 0.0), (-0.10, 0.0)]], 90), 0.0012)], "sut", geri, 0.0036, True)
    surat(m, 0.110, geri @ move(0.004, 0, 0.322), ifade="neseli", goz="cikolata", yanak="bant", parilti="sut")
    for x, z, en, paint in ((-0.090, 0.200, 0.036, "cilek"), (-0.030, 0.165, 0.028, "bant"), (0.035, 0.205, 0.032, "bant"), (0.095, 0.160, 0.036, "cilek"), (-0.110, 0.110, 0.026, "bant"), (0.020, 0.105, 0.034, "cilek")):
        kalpcik(m, en, 0.0018, paint, geri @ move(x, 0, z), 16)
    # İçeride, arka duvarda güneş, yıldızlar ve kalpler: girince görünür
    ic_on = move(0, 0.297, 0)
    yassi(m, 0.050, 0.0020, "ordek", ic_on, 0.0, 0.330, 20)
    for k in range(10):
        a = TAM * k / 10
        boya_izi(m, [(0.066 * math.cos(a), 0.330 + 0.066 * math.sin(a)), (0.092 * math.cos(a), 0.330 + 0.092 * math.sin(a))], "ordek", ic_on, 0.0030)
    surat(m, 0.066, ic_on @ move(0, -0.0022, 0.330), ifade="uykulu", goz="cikolata", yanak="bant", parilti="sut")
    for x, z, en, paint in ((-0.200, 0.300, 0.056, "cilek"), (0.190, 0.260, 0.064, "bant"), (-0.330, 0.200, 0.070, "bant"), (0.330, 0.330, 0.050, "cilek"), (-0.110, 0.170, 0.044, "bant"), (0.120, 0.150, 0.040, "cilek")):
        kalpcik(m, en, 0.0020, paint, ic_on @ move(x, 0, z), 18)

    boya_birlestir(m, "ahsap_koyu", "cikolata")
    # Çarpışma: iki dolu kule, kapı yanları, kemer üstü, arka oda duvarları ve teras
    for s in (-1, 1):
        m.hull_box((0.258, 0.262, 0.800), (s * 0.341, -0.174, 0.400))
        m.hull([(s * x, y, z) for x in (0.158, 0.222) for y in (-0.270, -0.262) for z in (0.0, 0.495)])
        m.hull_box((0.012, 0.360, 0.495), (s * 0.467, 0.128, 0.2475))
    m.hull([(x, y, z) for x in (-0.170, 0.170) for y in (-0.270, -0.262) for z in (0.345, 0.495)])
    m.hull_box((0.940, 0.012, 0.495), (0, 0.302, 0.2475))
    m.hull([(x, y, z) for x in (-0.222, 0.222) for y in (-0.276, -0.040) for z in (0.488, 0.500)])
    m.hull([(x, y, z) for x in (-0.475, 0.475) for y in (-0.047, 0.310) for z in (0.488, 0.500)])


# --- Mama, su ve robot -----------------------------------------------------------------------------------------------------

@item(malzeme="plastik", katman="sabit")
def mama_makinesi(m):
    """Oturan tombul kedi biçimli otomatik mama makinesi: karnında pati düğme, kucağında mama kâsesi."""
    # Gövde ve baş
    govde = [(0.078, 0.066, 0.000), (0.092, 0.080, 0.006), (0.098, 0.086, 0.030), (0.098, 0.086, 0.070), (0.090, 0.080, 0.120), (0.076, 0.070, 0.160), (0.064, 0.060, 0.182)]
    m.loft([(a, b, z, 0.0, 0.072 - 0.004 * z / 0.18) for a, b, z in govde], "nane", power=2.3, segments=32)
    bas, yari = (0.0, 0.066, 0.248), (0.104, 0.092, 0.084)
    m.ball(1.0, bas, "sut", scale=yari, segments=30)
    yuzey = kure_yuzu(bas, yari)
    sar(m, lambda: surat(m, 0.142, move(0, 0, -0.012), ifade="mutlu", yanak="seker"), yuzey, 0.0003)
    kulakciklar(m, 0.074, 0.066, 0.118, "sut", "seker", move(0, 0.066, 0.303), yatik=20)
    # Haznenin kapağı: tepede beresi, üstünde kalp tutamağı
    m.lathe([(0.058, 0.3165), (0.060, 0.3205), (0.056, 0.3255), (0.040, 0.3335), (0.020, 0.3375), (0, 0.3385)], "nane", segments=28, matrix=move(0, 0.066, 0))
    iki_yuzlu(m, kalp_cizgisi(0.034, 22), 0.014, "seker", move(0, 0.066, 0.3475))
    # Bıyıklar
    for s in (-1, 1):
        for h, a in ((0.000, 8), (-0.016, -6)):
            sar(m, lambda: m.tube([(s * 0.082, -0.0008, h - 0.022), (s * 0.110, -0.0008, h - 0.022 + 0.028 * math.sin(math.radians(a)))], [0.0016, 0.0009], "goz_siyah", sides=6), yuzey)
    # Göbek düğmesi: kocaman, basılası pati
    gobek = move(0, 0.069 - 0.0822, 0.119) @ turn("X", -10)
    m.lathe([(0.041, -0.004), (0.041, 0.004), (0.036, 0.008), (0.033, 0.008)], "sut", segments=28, matrix=gobek @ turn("X", 90))
    m.lathe([(0.0325, 0.002), (0.0325, 0.012), (0.028, 0.0165), (0.016, 0.0185), (0, 0.019)], "seker", segments=28, matrix=gobek @ turn("X", 90))
    patik(m, 0.038, 0.0030, "sut", gobek @ move(0, -0.0180, 0.001))
    # Kollar kâseyi tutar
    for s in (-1, 1):
        m.tube(curve([(s * 0.082, 0.056, 0.130), (s * 0.101, 0.012, 0.098), (s * 0.094, -0.040, 0.062), (s * 0.074, -0.062, 0.049)], 3), [0.017, 0.0175, 0.018, 0.018, 0.018, 0.018, 0.018, 0.0175, 0.017, 0.0165], "nane", sides=12)
        m.ball(1.0, (s * 0.071, -0.064, 0.048), "sut", scale=(0.0195, 0.0200, 0.0180), segments=14)
    # Taban ve kâse
    taban = seyrelt(birlesik_cizgi([(0, -0.082, 0.078), (0.0, 0.070, 0.090), [(-0.076, -0.06), (0.076, -0.06), (0.09, 0.08), (-0.09, 0.08)]], 90, (0, 0)), 0.0007)
    katla(m, taban, pahli(0.0, 0.014, 0.003, 0.006, 2), "nane")
    kase = move(0, -0.082, 0)
    m.lathe([(0.046, 0.012), (0.056, 0.018), (0.066, 0.034), (0.069, 0.048), (0.0665, 0.0515), (0.063, 0.048), (0.058, 0.034), (0.050, 0.026)], "sut", segments=32, matrix=kase)
    m.lathe([(0.0600, 0.0385), (0.040, 0.0440), (0.018, 0.0475), (0, 0.0480)], "ekmek", segments=20, matrix=kase)
    rng = random.Random(6)
    for k in range(17):
        r, a = 0.050 * math.sqrt((k + 0.5) / 17), k * 2.4
        spot = kase @ move(r * math.cos(a), r * math.sin(a), 0.0495 - 0.0095 * (r / 0.050) ** 2)
        iki_yuzlu(m, kalp_cizgisi(0.0185, 10), 0.0080, "ekmek", spot @ turn("Z", rng.uniform(0, 360)) @ turn("X", -90 + rng.uniform(-26, 26)), kat=1, daralma=0.35)

    m.hull([(a * c, b * d + 0.071, z) for a, b, z in govde for c, d in daire(1.0, 14)])
    kati_elips(m, (0, 0.066, 0.246), (0.103, 0.091, 0.086))
    m.hull_rings([(0.072, 0.0), (0.069, 0.050)], sides=14, center=(0, -0.082))


@item(malzeme="seramik", katman="sabit")
def su_pinari(m):
    """Çiçekli su pınarı: papatyanın göbeğinden taşan su, kedi yüzlü kâseye dökülür."""
    dis = curve([(0.072, 0.000), (0.094, 0.005), (0.111, 0.024), (0.1180, 0.050), (0.1190, 0.076)], 3)
    m.lathe([(0, 0.0)] + dis + [(0.1175, 0.0815), (0.1130, 0.0825), (0.1090, 0.0790), (0.1060, 0.060), (0.0960, 0.036), (0.0760, 0.024), (0.028, 0.022)], "pembe", segments=44)
    m.lathe([(0.1070, 0.0640), (0.060, 0.0646), (0.024, 0.0640)], "su", segments=36)
    # Sap ve kocaman papatya
    m.lathe([(0.036, 0.020), (0.029, 0.034), (0.021, 0.060), (0.019, 0.090), (0.024, 0.112), (0.030, 0.124)], "yaprak_acik", segments=20)
    for k in range(8):
        m.ball(1.0, (0, -0.0450, 0), "sut", scale=(0.0200, 0.0300, 0.0085), segments=12, matrix=move(0, 0, 0.1290) @ turn("Z", 45 * k) @ turn("X", -9))
    m.lathe([(0.026, 0.126), (0.032, 0.134), (0.031, 0.146), (0.024, 0.153), (0.012, 0.154)], "ordek", segments=22)
    # Su: göbekten kabarır, taç yapraklarının arasından ince perdeler hâlinde dökülür
    m.lathe([(0.0130, 0.150), (0.0170, 0.156), (0.0178, 0.164), (0.0140, 0.172), (0.0070, 0.1770), (0, 0.1783)], "su", segments=18)
    for k in range(4):
        a = 90 * k + 22.5
        path = curve([(0, -0.022, 0.1560), (0, -0.040, 0.1530), (0, -0.060, 0.1480), (0, -0.0760, 0.1240), (0, -0.0830, 0.0650)], 3)
        rows = []
        for i, (_, y, z) in enumerate(path):
            wide = 0.0085 + 0.0055 * i / (len(path) - 1)
            rows.append([(wide * c, y + 0.0022 * d - 0.0016 * (1 - c * c), z + 0.0016 * d) for c, d in ((-1.0, 0.0), (-0.5, 0.9), (0.0, 1.0), (0.5, 0.9), (1.0, 0.0), (0.0, -0.8))])
        orme(m, rows, "su", turn("Z", a), True, True)
        # Döküldüğü yerde halkalar
        spot = (0.084 * math.sin(math.radians(a)), -0.084 * math.cos(math.radians(a)))
        for r, thick in ((0.0170, 0.0013), (0.0105, 0.0010)):
            m.tube(ring(r, 0.0650, 16, spot), thick, "sut", sides=5, closed=True)
    # Yüzen küçük papatyalar, kâsenin yüzü ve kulakları
    for x, y, en in ((0.060, 0.074, 0.032), (-0.078, 0.046, 0.025)):
        minik_cicek(m, en, 0.0045, "sut", "ordek", move(x, y, 0.0650) @ turn("Z", x * 400) @ YUKARI)
    sar(m, lambda: surat(m, 0.104, ifade="mutlu", parilti="sut"), donel_yuz(dis, 0, 0.0755), 0.0004)
    for s in (-1, 1):
        kulakcik(m, 0.050, 0.046, "pembe", "sut", turn("Z", s * 40) @ move(0, -0.1125, 0.0800) @ turn("X", -6) @ turn("Y", s * 6), 0.30)
    m.hull_rings([(0.080, 0.0), (0.112, 0.026), (0.119, 0.070), (0.116, 0.082)], sides=18)
    m.hull_rings([(0.030, 0.080), (0.074, 0.130), (0.070, 0.142), (0.018, 0.176)], sides=12)


@item(malzeme="plastik", katman="kapi")
def robot_supurge(m):
    """Kedinin üstünde gezeceği robot süpürge: üstü düz (z 0.10), önünde gülen yüz ve kısa kulaklar, arkasında kuyruk anten."""
    yan = [(0.158, 0.010), (0.176, 0.013), (0.1865, 0.024), (0.190, 0.042), (0.190, 0.066), (0.1870, 0.084), (0.1790, 0.0955), (0.1670, 0.1000)]
    m.lathe([(0, 0.010)] + yan + [(0.160, 0.1000), (0, 0.1000)], lambda c, n: "pembe" if c.z < 0.0985 else "sut", segments=52)
    # Üst yüz: halka oluk, ortada düğme olan pati; hepsi 2 mm'den alçak
    m.tube(ring(0.150, 0.1000, 48), 0.0016, "pembe", sides=6, closed=True)
    yassi(m, 0.052, 0.0012, "pudra", move(0, 0.010, 0.0999) @ YUKARI, nokta=32)
    patik(m, 0.072, 0.0010, "seker", move(0, 0.010, 0.1010) @ YUKARI)
    for a in (-125, 125):
        kalpcik(m, 0.034, 0.0012, "seker", turn("Z", a) @ move(0, -0.112, 0.0999) @ YUKARI, 18)
    m.tube([(0.058 * math.cos(math.radians(a)), 0.088 + 0.012 * math.sin(math.radians(a)), 0.1000) for a in range(200, 341, 20)], 0.0014, "seker", sides=5)
    # Tampon: ön yarıyı saran yumuşak bant
    m.tube([(0.1885 * math.sin(math.radians(a)), -0.1885 * math.cos(math.radians(a)), 0.020) for a in range(-104, 105, 8)], [0.0030, 0.0072] + [0.0085] * 23 + [0.0072, 0.0030], "seker", sides=8)
    sar(m, lambda: surat(m, 0.150, ifade="gulen", yanak="seker"), donel_yuz(yan, 0, 0.0645), 0.0005)
    # Kulaklar ön kenarın hemen önünde durur, uçları üst yüzeyi geçmez
    for s in (-1, 1):
        kulakcik(m, 0.054, 0.0425, "sut", "seker", turn("Z", s * 31) @ move(0, -0.1905, 0.0565) @ turn("Y", s * 8), 0.24)
    # Yan süpürgeler ve tekerlekler
    for s in (-1, 1):
        spot = move(s * 0.128, -0.118, 0.0065)
        for k in range(3):
            m.tube([(0, 0, 0.002), (0.050 * math.cos(TAM * k / 3 + 0.3), 0.050 * math.sin(TAM * k / 3 + 0.3), -0.004)], [0.0030, 0.0014], "sut", sides=5, matrix=spot)
        m.lathe([(0.017, -0.0065), (0.020, -0.0020), (0.020, 0.0100), (0, 0.0100)], "goz_siyah", segments=14, matrix=move(s * 0.105, 0.020, 0) @ move(0, 0, 0.0065))
    # Kuyruk anten
    kuyruk = curve([(0, 0.176, 0.054), (0, 0.202, 0.052), (0, 0.216, 0.064), (0, 0.217, 0.090)], 4)
    m.tube(kuyruk, [0.0085 - 0.0030 * k / (len(kuyruk) - 1) for k in range(len(kuyruk))], "pembe", sides=10)
    iki_yuzlu(m, kalp_cizgisi(0.034, 22), 0.016, "seker", move(0, 0.217, 0.1010))
    m.hull_rings([(0.170, 0.004), (0.188, 0.024), (0.190, 0.066), (0.182, 0.092), (0.170, 0.100)], sides=24)


@item(malzeme="plastik", katman="sabit")
def robot_yuvasi(m):
    """Robot süpürgenin şarj yuvası: önü açık minik ev. Robot kapıdan ön ucuyla girer; duvar arkasında (y = +0.08)."""
    # Ön cephe: beşik çatılı ev, altında robotun gireceği geniş ağız
    ev = [(-0.196, 0.0), (-0.168, 0.0)] + [(-0.168 + 0.020 * (1 - math.cos(a)), 0.108 + 0.020 * math.sin(a)) for a in (math.pi / 2 * k / 3 for k in range(4))]
    ev += [(-x, z) for x, z in ev[::-1]] + [(0.196, 0.142), (0.0, 0.222), (-0.196, 0.142)]
    delikli_levha(m, ev, [[(x, 0.168 + z) for x, z in daire(0.0230, 22)]], 0.0, 0.140, "pudra", kenar="sut", r=0.004, matrix=move(0, 0.080, 0) @ turn("X", 90))
    kubbe(m, (0.0232, 0.004, 0.0232), "isik", move(0, -0.046, 0.168), 20, 2)
    for a in (0, 90):
        m.box((0.045, 0.0050, 0.0050), (0, -0.0565, 0), "sut", radius=0.0015, steps=1, matrix=move(0, 0, 0.168) @ turn("Y", a))
    m.box((0.336, 0.012, 0.128), (0, 0.073, 0.064), "sut", radius=0.003, steps=1)
    # Çatı: tombul iki kanat, kenarında dalgalar
    for s in (-1, 1):
        kanat = move(0, 0, 0.2290) @ turn("Y", s * 22.3)
        m.box((0.222, 0.162, 0.018), (s * 0.106, -0.001, 0), "seker", radius=0.0075, steps=2, matrix=kanat)
        for k in range(6):
            m.ball(1.0, (s * (0.022 + 0.034 * k), -0.0800, -0.0055), "sut", scale=(0.0180, 0.0070, 0.0120), segments=12, matrix=kanat)
    kulakciklar(m, 0.064, 0.050, 0.180, "seker", "sut", move(0, -0.020, 0.2080), yatik=22)
    # Yüz: penceresi burun, altında gülen ağız; yanlarda kalp
    for s in (-1, 1):
        kubbe(m, (0.0100, 0.0042, 0.0130), "goz_siyah", move(s * 0.066, -0.0598, 0.150), 16, 3)
        kubbe(m, (0.0038, 0.0030, 0.0043), "sut", move(s * 0.066, -0.0598, 0.150), 10, 2, (-0.0030, -0.0024, 0.0050))
        kubbe(m, (0.0125, 0.0024, 0.0075), "seker", move(s * 0.097, -0.0598, 0.138), 14, 2)
        # Şarj uçları
        m.box((0.030, 0.006, 0.010), (s * 0.034, 0.0660, 0.046), "pirinc", radius=0.0025, steps=2)
    kalpcik(m, 0.034, 0.003, "seker", move(0, 0.0668, 0.082), 18)
    # Eşik rampası
    m.prism([(0.075, 0.0), (-0.078, 0.0), (-0.074, 0.0040), (0.075, 0.0060)][::-1], -0.166, 0.166, "sut", radius=0, matrix=Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1))))
    # Baca
    m.box((0.034, 0.034, 0.050), (0.120, 0.030, 0.205), "sut", radius=0.006, steps=2)
    m.box((0.044, 0.044, 0.012), (0.120, 0.030, 0.230), "seker", radius=0.005, steps=2)
    for s in (-1, 1):
        m.hull([(s * x, y, z) for x in (0.168, 0.196) for y in (-0.060, 0.080) for z in (0.0, 0.130)])
        m.hull([(s * x, y, z) for x, z in ((0.0, 0.128), (0.196, 0.128), (0.206, 0.140), (0.206, 0.152), (0.0, 0.238)) for y in (-0.078, 0.080)])
    m.hull_box((0.336, 0.014, 0.130), (0, 0.073, 0.065))


# --- Piyano, domino, kazı kazan --------------------------------------------------------------------------------------------

@item(malzeme="ahsap", katman="sabit")
def piyano(m):
    """Yer piyanosu: gövdesi kocaman bir kedi yüzü, burnunun üstünde nota sehpası. Tuş yatağı z 0.05, üstü z 0.42; tuşlar ayrı modeldir."""
    # Gövde: üstten bakınca küçük kuyruklu piyano
    kiv = curve([(0.545, 0.060, 0), (0.500, 0.100, 0), (0.390, 0.112, 0), (0.260, 0.140, 0), (0.120, 0.200, 0), (-0.040, 0.242, 0), (-0.230, 0.250, 0), (-0.420, 0.246, 0), (-0.520, 0.222, 0), (-0.548, 0.160, 0)], 4)
    hat = [(-0.540, -0.012), (-0.530, -0.020), (0.530, -0.020), (0.540, -0.012), (0.547, 0.020)] + [(x, y) for x, y, _ in kiv] + [(-0.548, 0.020)]
    katla(m, kaydir(hat, -0.010), [(-0.014, 0.046), (0.0, 0.060), (0.0, 0.385), (-0.004, 0.396)], "pembe")
    kapak = seyrelt(kaydir(hat, 0.004), 0.0008)
    katla(m, kapak, pahli(0.386, 0.420, 0.010, 0.016, 3), "sut")
    m.tube([(x, y, 0.3830) for x, y in seyrelt(kaydir(hat, -0.008), 0.0012)], 0.0060, "seker", sides=8, closed=True)
    # Tuş yatağı ve iki yanağı
    m.box((1.080, 0.250, 0.034), (0, -0.1275, 0.0330), "sut", radius=0.007, steps=2)
    for s in (-1, 1):
        katla(m, kutu_cizgisi(0.078, 0.240, 0.030, 5, s * 0.5170, -0.1300), pahli(0.012, 0.0880, 0.006, 0.016, 3), "pembe")
        kalpcik(m, 0.050, 0.0016, "seker", move(s * 0.5170, -0.170, 0.0879) @ YUKARI, 22)
        # Kalp ayaklar: önde kolların ucunda, yanda gövdenin dibinde
        iki_yuzlu(m, kalp_cizgisi(0.072, 28), 0.026, "seker", move(s * 0.5170, -0.2460, 0.0360), kat=3, daralma=0.30)
        iki_yuzlu(m, kalp_cizgisi(0.098, 30), 0.030, "seker", move(s * 0.5380, 0.074 if s < 0 else 0.014, 0.0480) @ turn("Z", 90), kat=3, daralma=0.30)
    for x, back in ((-0.420, 0.190), (0.020, 0.160)):
        m.lathe([(0.020, 0.0), (0.030, 0.010), (0.034, 0.050)], "seker", segments=16, matrix=move(x, back, 0))
    # Yüz: gözler nota sehpasının iki yanında
    on = move(0, -0.0300, 0)
    for s in (-1, 1):
        kubbe(m, (0.0400, 0.0130, 0.0530), "goz_siyah", on @ move(s * 0.262, 0, 0.250), 26, 4)
        kubbe(m, (0.0155, 0.0080, 0.0180), "sut", on @ move(s * 0.262, 0, 0.250), 16, 3, (-0.0115, -0.0074, 0.0215))
        kubbe(m, (0.0076, 0.0060, 0.0080), "sut", on @ move(s * 0.262, 0, 0.250), 12, 2, (0.0145, -0.0080, -0.0210))
        kubbe(m, (0.0480, 0.0070, 0.0290), "yanak", on @ move(s * 0.392, 0, 0.178), 22, 3)
        for h, a in ((0.232, 9), (0.190, -3), (0.148, -14)):
            c, n = math.cos(math.radians(a)), math.sin(math.radians(a))
            m.tube([(s * 0.452, 0, h), (s * (0.452 + 0.038 * c), 0, h + 0.038 * n), (s * (0.452 + 0.072 * c), 0, h + 0.072 * n - 0.003)], [0.0034, 0.0032, 0.0018], "goz_siyah", sides=6, matrix=on)
        m.tube([(s * 0.0270 - 0.0270 * math.cos(a), -0.002, 0.1420 - 0.0230 * math.sin(a)) for a in (math.pi * k / 9 for k in range(10))], 0.0048, "goz_siyah", sides=8, matrix=on)
    kubbe(m, (0.0170, 0.0090, 0.0120), "seker", on @ move(0, 0, 0.1580), 18, 3)
    # Nota sehpası: kedi başı biçimli tabla, açık defter
    tabla = move(0, -0.0350, 0.1960) @ turn("X", -8)
    m.box((0.330, 0.042, 0.012), (0, -0.0150, 0.0), "ahsap_acik", radius=0.005, steps=2, matrix=tabla)
    sayfa = [(0.0, 0.0), (0.030, 0.0055), (0.075, 0.0070), (0.140, 0.0015)]
    for s in (-1, 1):
        orme_acik(m, [[(s * x, -0.0060 - y, z) for z in (0.0070, 0.1500)] for x, y in sayfa], "kagit", matrix=tabla)
        orme_acik(m, [[(s * x * 1.05, -0.0030 - y * 0.4, z) for z in (0.0060, 0.1560)] for x, y in sayfa], "seker", matrix=tabla)

        def kivrim(x, z):
            t = abs(x)
            for (x0, y0), (x1, y1) in zip(sayfa, sayfa[1:]):
                if t <= x1 or x1 == 0.140:
                    return (x, -0.0060 - y0 - (y1 - y0) * (t - x0) / (x1 - x0), z), (0, -1, 0)
        for row, z in enumerate((0.118, 0.078, 0.038)):
            def satir():
                m.tube([(s * x, -0.0006, z) for x in (0.016, 0.030, 0.052, 0.075, 0.100, 0.126)], 0.0010, "goz_siyah", sides=4)
                for k, x in enumerate((0.034, 0.062, 0.090, 0.114)):
                    high = z + (0.004, 0.012, 0.007, 0.015)[(k + row) % 4]
                    kabart(m, [(s * x + px, high + pz) for px, pz in kalp_cizgisi(0.0125, 12)], 0.0016, ("seker", "goz_siyah")[k % 2], None, 1, 0.15)
                    m.tube([(s * x + 0.0052, -0.0009, high + 0.002), (s * x + 0.0052, -0.0009, high + 0.019)], 0.0008, ("seker", "goz_siyah")[k % 2], sides=4)
            sar(m, satir, lambda x, z: tuple(Vector(v) if i else tabla @ Vector(v) for i, v in enumerate(kivrim(x, z))))
    # Kulaklar, kapağın üstünde pati
    for s in (-1, 1):
        kulakcik(m, 0.160, 0.112, "pembe", "seker", move(s * 0.410, 0.022, 0.4180) @ turn("Y", s * 10), 0.24)
    patik(m, 0.150, 0.0016, "pembe", move(-0.180, 0.120, 0.4199) @ turn("Z", 12) @ YUKARI)
    for x, y, en in ((0.080, 0.080, 0.060), (0.220, 0.050, 0.044), (-0.420, 0.150, 0.052)):
        kalpcik(m, en, 0.0014, "seker", move(x, y, 0.4199) @ turn("Z", -x * 60) @ YUKARI, 20)

    m.hull_box((1.080, 0.225, 0.050), (0, -0.1400, 0.025))
    for s in (-1, 1):
        m.hull_box((0.074, 0.230, 0.087), (s * 0.5170, -0.1300, 0.0435))
    m.hull([(x, y, z) for x, y in [(-0.545, -0.024), (0.080, -0.024), (0.080, 0.212)] + [(x, y) for x, y in hat if x <= 0.080 and y > 0.1] for z in (0.046, 0.420)])
    m.hull([(x, y, z) for x, y in [(0.080, -0.024), (0.545, -0.024), (0.080, 0.212)] + [(x, y) for x, y in hat if x >= 0.080 and y > 0.0] for z in (0.046, 0.420)])


@item(malzeme="plastik", katman="kapi")
def piyano_tusu(m):
    """Tek piyano tuşu; başlangıç noktası arka kenarın alt ortası, tuş -Y'ye uzanır. Ucunda pati kabartması."""
    hat = kutu_cizgisi(0.1145, 0.2080, 0.018, 4, 0.0, -0.1050)
    # Arka köşeler düz: gövdeye dayanır
    hat = [(x, y) for x, y in hat if y < -0.020] + [(0.05725, -0.0010), (-0.05725, -0.0010)]
    hat = sorted(hat, key=lambda p: math.atan2(p[1] + 0.105, p[0]))
    katla(m, hat, [(-0.003, 0.0), (0.0, 0.003), (0.0, 0.0205), (-0.0025, 0.0265), (-0.0085, 0.0295), (-0.0140, 0.0300)], "renkli")
    patik(m, 0.066, 0.0020, "sut", move(0, -0.1560, 0.0299) @ YUKARI)
    m.hull([(x, y, z) for x in (-0.0585, 0.0585) for y in (-0.2090, 0.0) for z in (0.0, 0.0300)])


@item(malzeme="plastik", kutle=0.14)
def domino(m):
    """İri domino taşı: önünde kalpler ve patiler, arkasında kocaman bir pati; tabanı düzdür, dik durur."""
    m.loft([(0.0610, 0.0136, 0.0), (0.0640, 0.0148, 0.0022), (0.0650, 0.0150, 0.0060), (0.0650, 0.0150, 0.2440), (0.0636, 0.0146, 0.2520), (0.0595, 0.0128, 0.2575), (0.0530, 0.0095, 0.2600)], "renkli", power=7.0, segments=44)
    on = move(0, -0.0149, 0)
    m.tube([(x, -0.0002, 0.130) for x in (-0.052, -0.050, 0.0, 0.050, 0.052)], [0.0012, 0.0022, 0.0022, 0.0022, 0.0012], "sut", sides=8, matrix=on)
    for x, z in ((-0.032, 0.222), (0.0, 0.192), (0.032, 0.162)):
        kalpcik(m, 0.034, 0.0030, "sut", on @ move(x, 0, z), 20)
    for x, z in ((-0.030, 0.096), (0.030, 0.096), (-0.030, 0.038), (0.030, 0.038)):
        patik(m, 0.034, 0.0024, "sut", on @ move(x, 0, z))
    geri = turn("Z", 180) @ on
    patik(m, 0.092, 0.0030, "sut", geri @ move(0, 0, 0.140))
    m.hull([(x, y, z) for x, z in ((-0.0625, 0.0), (0.0625, 0.0), (-0.0650, 0.2480), (0.0650, 0.2480), (-0.0560, 0.2600), (0.0560, 0.2600)) for y in ((-0.0150, 0.0150) if z < 0.255 else (-0.0100, 0.0100))])


@item(malzeme="yumusak", katman="sabit", tirmala=True)
def kazi_kazan(m):
    """Duvara dayalı dev kazı kazan panosu; duvar +Y yönünde (y = +0.05). Düz yüzey 1.10 x 0.76, merkezi z 0.48, önü y -0.035."""
    m.box((1.116, 0.079, 0.776), (0, 0.0045, 0.480), "sut", radius=0, steps=1)
    # Üst ve alt kiriş, köşe yastıkları
    for z, high in ((0.0510, 0.0490), (0.9090, 0.0490)):
        boylar = [(k + t) / 10 for k in range(10) for t in (0.0, 0.10, 0.30, 0.70, 0.90)] + [1.0]
        m.loft([(high * (0.86 + 0.14 * math.sin(math.pi * (10 * u % 1.0)) ** 0.5), 0.0495 * (0.86 + 0.14 * math.sin(math.pi * (10 * u % 1.0)) ** 0.5), -0.560 + 1.120 * u) for u in boylar],
               "pelus_pembe", power=2.6, segments=22, matrix=move(0, 0, z) @ turn("Y", 90))
    for s in (-1, 1):
        # Yanlarda sisal ip sarılı direkler
        ip_sar(m, [(s * 0.600, 0, 0.108), (s * 0.600, 0, 0.852)], 0.0490, 0.0300, "sisal", 13)
        for z in (0.0510, 0.9090):
            m.puff((0.112, 0.100, 0.112), (s * 0.600, 0.0, z + (0.004 if z < 0.5 else -0.004)), "pelus_beyaz", square=0.55, segments=20)
            yildizcik(m, 0.074, 0.010, "pelus_sari", move(s * 0.600, -0.0470, z + (0.004 if z < 0.5 else -0.004)))
        # Kirişi tutan patiler
        x = s * 0.205
        m.ball(1.0, (x, -0.0210, 0.9000), "pelus_beyaz", scale=(0.0480, 0.0400, 0.0380), segments=20)
        for k in (-1, 0, 1):
            sar(m, lambda: kubbe(m, (0.0085, 0.0030, 0.0100), "gul", None, 12, 2, (k * 0.0205, 0, 0.0020 - 0.0060 * abs(k))), kure_yuzu((x, -0.0210, 0.9000), (0.0480, 0.0400, 0.0380)), 0.0003)
    # Tepelik: çerçevenin üstünden bakan kedi
    bas, yari = (0, 0.0, 0.9860), (0.1420, 0.0480, 0.0880)
    m.ball(1.0, bas, "pelus_beyaz", scale=yari, segments=32)
    bak = kure_yuzu(bas, yari)
    sar(m, lambda: yama(m, yuvarla([(0.022, 0.050), (0.026, 0.092), (0.100, 0.100), (0.142, 0.050), (0.104, 0.016), (0.052, 0.020)], 0.5, 4), 0.0020, "pelus_sari"), bak, 0.0004)
    sar(m, lambda: surat(m, 0.190, move(0, 0, 0.004), ifade="gulen", yanak="gul", parilti="pelus_beyaz"), bak, 0.0006)
    kulakciklar(m, 0.094, 0.082, 0.166, "pelus_beyaz", "pelus_pembe", move(0, 0.004, 1.0520), yatik=20)

    m.hull_box((1.120, 0.080, 0.780), (0, 0.0050, 0.480))
    for s in (-1, 1):
        m.hull_box((0.098, 0.096, 0.960), (s * 0.601, 0.0010, 0.480))
        m.hull_box((1.120, 0.096, 0.098), (0, 0.0010, 0.480 + s * 0.430))


@item(malzeme="metal", katman="kapi")
def kedi_cani(m):
    """Kurdeleyle asılı kedi çanı. Başlangıç noktası kurdelenin tepesi; çan z -0.30 ile -0.18 arasında."""
    # Kurdele: tepede dönen tek ilmek
    yol = curve([(-0.0020, -0.176), (-0.0060, -0.140), (-0.0072, -0.090), (-0.0056, -0.040), (-0.0032, -0.0085), (0.0, -0.0014), (0.0032, -0.0085), (0.0056, -0.040), (0.0072, -0.090), (0.0060, -0.140), (0.0020, -0.176)], 3)
    line = Yol([(0, y, z) for y, z in yol])
    rows = []
    for k in range(len(yol)):
        spot, ahead = Vector(line.points[k]), Vector(line.points[min(k + 1, len(yol) - 1)]) - Vector(line.points[max(k - 1, 0)])
        out = Vector((0, -ahead.z, ahead.y)).normalized() * 0.0011
        rows.append([spot + Vector((x, 0, 0)) + out * d for x, d in ((-0.0125, 1), (0.0125, 1), (0.0125, -1), (-0.0125, -1))])
    orme(m, rows, "seker", None, True, True)
    for s in (-1, 1):
        for z in (-0.028, -0.062, -0.096, -0.130):
            i = min(range(len(yol)), key=lambda k: abs(yol[k][1] - z) + (0 if yol[k][0] * s > 0 else 1))
            kalpcik(m, 0.0130, 0.0014, "sut", move(0, yol[i][0] + s * 0.0008, z) @ turn("Z", 90 + 90 * s), 14)
    m.tube(ring(0.0105, 0, 16), 0.0030, "pirinc", sides=8, closed=True, matrix=move(0, 0, -0.1745) @ turn("X", 90))
    fiyonkcuk(m, 0.080, "seker", move(0, -0.0080, -0.1610))
    fiyonkcuk(m, 0.080, "seker", move(0, 0.0080, -0.1610) @ turn("Z", 180), kuyruk=False)
    # Çan: ortası kuşaklı küre, altında ağız yarığı
    orta, r = -0.2430, 0.0570
    m.ball(r, (0, 0, orta), "ordek", segments=36)
    m.tube(ring(r + 0.0004, orta - 0.0060, 36), 0.0040, "pirinc", sides=8, closed=True)
    m.lathe([(0.0160, -0.1892), (0.0140, -0.1830), (0.0080, -0.1800), (0, -0.1795)], "pirinc", segments=18)
    bak = kure_yuzu((0, 0, orta), (r, r, r))
    sar(m, lambda: surat(m, 0.078, move(0, 0, 0.0180), ifade="mutlu", yanak="seker", parilti="sut"), bak, 0.0002)
    for a in (45, 135):
        yarik = [(r * 1.0045 * math.sin(math.radians(d)), 0, orta - r * 1.0045 * math.cos(math.radians(d))) for d in range(-48, 49, 8)]
        m.tube(yarik, [0.0014] + [0.0026] * (len(yarik) - 2) + [0.0014], "goz_siyah", sides=6, matrix=turn("Z", a))
        for e in (-1, 1):
            m.ball(0.0050, (r * 1.001 * math.sin(math.radians(50)) * e, 0, orta - r * 1.001 * math.cos(math.radians(50))), "goz_siyah", segments=10, matrix=turn("Z", a))
    kulakciklar(m, 0.040, 0.036, 0.076, "ordek", "seker", move(0, 0, orta + 0.0420), yatik=36)
    kati_elips(m, (0, 0, orta), (r, r, r), 12)


def tuy(m, boy, en, paint, matrix, egim=34, tohum=1):
    """Oyuncak tüyü: kenarı üç dört yerden çentikli, ucu yuvarlak ve kıvrık. Dibi başlangıçta, +Z'ye uzar."""
    rng, rows, spot = random.Random(tohum), [[(0, 0, 0)]], Vector((0, 0, 0))
    steps, notch = (0.05, 0.16, 0.30, 0.44, 0.47, 0.60, 0.70, 0.73, 0.84, 0.93), (4, 7)
    before = 0.0
    for i, t in enumerate(steps):
        lean = math.radians(egim) * t * t
        spot = spot + Vector((0, -math.sin(lean), math.cos(lean))) * boy * (t - before)
        before = t
        on = Vector((0, -math.cos(lean), -math.sin(lean)))
        wide = en / 2 * math.sin(math.pi * t ** 0.72) ** 0.62 * (0.74 if i in notch else 1.0) * rng.uniform(0.96, 1.04)
        drop = Vector((0, 0, -wide * 0.36))
        rows.append([spot + Vector((-wide, 0, 0)) + drop, spot + on * 0.0032, spot + Vector((wide, 0, 0)) + drop, spot - on * 0.0032])
    lean = math.radians(egim)
    orme(m, rows + [[spot + Vector((0, -math.sin(lean), math.cos(lean))) * boy * 0.07]], paint, matrix)


@item(malzeme="plastik", katman="sabit")
def tuylu_olta(m):
    """Yaylı kaidede sallanan oyuncak: oltanın ucunda gerçek tüylü, tombul bir kuş asılıdır."""
    cicek = seyrelt(cicek_cizgisi(0.300, 5, 200), 0.0010)
    katla(m, cicek, pahli(0.0, 0.034, 0.006, 0.018, 3), "lila")
    tabla = [(0.074, 0.028), (0.0760, 0.038), (0.070, 0.047), (0.050, 0.054), (0.024, 0.058), (0.0, 0.059)]
    m.lathe(tabla, "sut", segments=30)
    sar(m, lambda: surat(m, 0.078, move(0, 0, -0.0450), ifade="mutlu", yanak="seker", parilti="sut", kabarik=0.9), ust_yuz(tabla), 0.0004)
    m.lathe([(0.021, 0.054), (0.020, 0.064), (0.014, 0.070), (0, 0.071)], "seker", segments=20, matrix=move(0, 0.022, 0))
    yay(m, curve([(0, 0.022, 0.066), (0.002, 0.022, 0.118), (0.012, 0.022, 0.172)], 6), 0.0125, 8, 0.0023, "seker", sides=6)
    m.lathe([(0.0135, -0.008), (0.0155, 0.0), (0.0125, 0.014), (0.0075, 0.024)], "sut", segments=16, matrix=move(0.0125, 0.022, 0.176) @ turn("Y", 14))
    sopa = curve([(0.014, 0.022, 0.184), (0.050, 0.020, 0.310), (0.078, 0.014, 0.450), (0.068, 0.006, 0.570), (0.014, 0.0, 0.612), (-0.040, -0.004, 0.592)], 5)
    m.tube(sopa, [0.0066 - 0.0034 * k / (len(sopa) - 1) for k in range(len(sopa))], "sut", sides=10)
    for k in range(3, len(sopa) - 3, 3):
        m.tube([sopa[k], sopa[k + 1]], 0.0074 - 0.0034 * k / len(sopa), "seker", sides=10)
    # Kuş: kanatları, kuyruğu ve sorgucu tüy
    uc = Vector(sopa[-1])
    m.ball(0.0062, tuple(uc), "seker", segments=10)
    kus, yari = move(uc.x, uc.y, uc.z - 0.112) @ turn("Z", 8), (0.040, 0.037, 0.036)
    m.tube([(uc.x, uc.y, uc.z), (uc.x, uc.y, uc.z - 0.078)], 0.0013, "sut", sides=5)
    m.ball(1.0, (0, 0, 0), "pelus_sari", scale=yari, segments=22, matrix=kus)
    sar(m, lambda: surat(m, 0.062, move(0, 0, 0.004), ifade="mutlu", yanak="seker", parilti="sut", kabarik=1.1), kure_yuzu((0, 0, 0), yari, kus), 0.0003)
    m.ball(1.0, (0, -0.0385, 0.0005), "seker", scale=(0.0080, 0.0085, 0.0052), segments=10, matrix=kus)
    for s in (-1, 1):
        for k, (aci, boy) in enumerate(((60, 0.062), (88, 0.076), (116, 0.064))):
            tuy(m, boy, 0.034, ("seker", "lila", "seker")[k], kus @ move(s * 0.033, 0.006 + 0.004 * k, 0.004 - 0.006 * k) @ turn("Y", s * aci), egim=-26, tohum=k + 3 * s)
    for k, (aci, boy) in enumerate(((-26, 0.100), (0, 0.124), (26, 0.100))):
        tuy(m, boy, 0.042, ("lila", "seker", "lila")[k], kus @ move(0, 0.018, -0.026) @ turn("Y", 180 + aci), egim=30, tohum=k + 11)
        tuy(m, 0.040 + 0.012 * (k == 1), 0.018, ("seker", "lila", "seker")[k], kus @ move(0, 0.004, 0.031) @ turn("Y", aci * 1.2), egim=-24, tohum=k + 20)
    kati_hat(m, cicek, 0.0, 0.034, -0.004)
    m.hull_rings([(0.076, 0.030), (0.070, 0.047), (0.024, 0.060)], sides=14)


def tepe_yuz(profil, aci):
    """Dönel biçimin tepesinden aşağı inen yüz: z tepeden aşağı uzaklık, x yana. Çilek ve kabak yaprakları böyle yatar."""
    top = profil[::-1]
    lengths = [0.0]
    for a, b in zip(top, top[1:]):
        lengths.append(lengths[-1] + math.dist(a, b))

    def yer(s):
        i = next((k for k in range(1, len(lengths)) if lengths[k] >= s), len(lengths) - 1)
        t = min(max((s - lengths[i - 1]) / max(lengths[i] - lengths[i - 1], 1e-9), 0.0), 1.0)
        return top[i - 1][0] + (top[i][0] - top[i - 1][0]) * t, top[i - 1][1] + (top[i][1] - top[i - 1][1]) * t

    def yuzey(x, z):
        r, high = yer(max(z, 0.0))
        (r0, z0), (r1, z1) = yer(max(z - 0.012, 0.0)), yer(max(z, 0.0) + 0.012)
        a = math.radians(aci) + x / max(r, 0.045)
        away = Vector((math.sin(a), -math.cos(a), 0))
        out = (away * (z0 - z1) + Vector((0, 0, r1 - r0))).normalized()
        return Vector((0, 0, high)) + away * r, out
    return yuzey


def yassi_yaprak(m, boy, en, paint, kalin=0.012, satir=7, uc=0.020, matrix=None):
    """Düz çizilmiş tombul yaprak (y = 0 düzleminde, z boyunca uzar); ucu yüzeyden biraz kalkar. sar() ile yüzeye giydirilir."""
    rows = [[(0, -0.002, 0)]]
    for i in range(1, satir + 1):
        t = i / (satir + 1)
        wide, lift = en / 2 * math.sin(math.pi * t ** 0.85) ** 0.72, uc * max(0.0, t - 0.55) ** 1.4 * 3.0
        thick = kalin * (1 - 0.35 * t)
        rows.append([(wide * x, -lift - thick * h, boy * t) for x, h in ((-1.0, 0.25), (-0.55, 1.0), (0.0, 0.50), (0.55, 1.0), (1.0, 0.25), (0.5, 0.0), (-0.5, 0.0))])
    orme(m, rows + [[(0, -uc * 0.96, boy)]], paint, matrix)


@item(malzeme="yumusak", katman="sabit")
def kedi_minderi(m):
    """Pati biçimli yer minderi."""
    toes = ((-0.187, 0.038, 0.072, 26), (-0.071, 0.146, 0.076, 9), (0.071, 0.146, 0.076, -9), (0.187, 0.038, 0.072, -26))
    hat = seyrelt(birlesik_cizgi([(x, y, r) for x, y, r, _ in toes] + [(0, -0.060, 0.158), (-0.108, -0.122, 0.106), (0.108, -0.122, 0.106), (0, -0.140, 0.102)], 300, (0.0, -0.03)), 0.0012)
    katla(m, hat, [(-0.012, 0.0), (-0.003, 0.006), (0.0, 0.017), (-0.004, 0.030), (-0.016, 0.042), (-0.032, 0.0475), (-0.050, 0.0485)], "renkli_mat")
    m.tube([(x, y, 0.016) for x, y in kaydir(hat, 0.0005)], 0.0052, "pelus_beyaz", sides=6, closed=True)

    def yastikcik(cizgi, high):
        katla(m, cizgi, [(0.0, 0.040), (0.0, 0.046), (-0.004, high - 0.004), (-0.013, high - 0.0008), (-0.022, high)], "seker")
    yastikcik(seyrelt(birlesik_cizgi([(0, -0.066, 0.078), (-0.062, -0.118, 0.056), (0.062, -0.118, 0.056), (0, -0.118, 0.058)], 90, (0.0, -0.09)), 0.0009), 0.0530)
    for x, y, r, lean in toes:
        c, n = math.cos(math.radians(lean)), math.sin(math.radians(lean))
        yastikcik([(x + a * c - b * n, y + a * n + b * c) for a, b in ((r * 0.52 * math.cos(t), r * 0.66 * math.sin(t)) for t in (TAM * k / 18 for k in range(18)))], 0.0525)
    kati_hat(m, birlesik_cizgi([(0, -0.060, 0.158), (-0.108, -0.122, 0.106), (0.108, -0.122, 0.106), (0, -0.140, 0.102)], 24, (0.0, -0.06)), 0.0, 0.0505, -0.008)
    for x, y, r, _ in toes:
        kati_hat(m, daire(r, 12, x, y) + [(x * 0.35, y * 0.35)], 0.0, 0.0500)


def yapistir(nokta, disa, yukari=(0.0, 0.0, 1.0)):
    """Süsü bir noktaya, önü dışa bakacak biçimde oturtan dönüşüm; yukari süsün tepesinin yönüdür."""
    out, up = Vector(disa).normalized(), Vector(yukari)
    up = (up - out * out.dot(up)).normalized()
    side = up.cross(out)
    return Matrix(((side.x, -out.x, up.x, nokta[0]), (side.y, -out.y, up.y, nokta[1]), (side.z, -out.z, up.z, nokta[2]), (0, 0, 0, 1)))


def govde(m, kesitler, paint, matrix=None, nokta=20):
    """Yatan tombul gövde: kesitler önden arkaya (y, yarım en, alt z, üst z); en 0 ise o uç noktada kapanır."""
    rows = []
    for y, en, alt, ust in kesitler:
        orta, boy = (alt + ust) / 2, (ust - alt) / 2
        rows.append([(0.0, y, orta)] if en < 1e-6 else [(en * math.cos(t), y, orta + boy * math.sin(t)) for t in (TAM * k / nokta for k in range(nokta))])
    return orme(m, rows, paint, matrix)


def govde_yeri(kesitler, y, aci, yukari=(0.0, 0.0, 1.0), pay=0.0):
    """govde yüzeyinde süs yeri: aci 0 sağ yan, 90 tepe, 180 sol yan."""
    def nokta(y, a):
        i = next((k for k in range(1, len(kesitler)) if kesitler[k][0] >= y), len(kesitler) - 1)
        t = (y - kesitler[i - 1][0]) / (kesitler[i][0] - kesitler[i - 1][0])
        en, alt, ust = (kesitler[i - 1][k] + (kesitler[i][k] - kesitler[i - 1][k]) * t for k in (1, 2, 3))
        return Vector((en * math.cos(a), y, (alt + ust) / 2 + (ust - alt) / 2 * math.sin(a)))
    a = math.radians(aci)
    spot = nokta(y, a)
    out = (nokta(y, a + 0.05) - nokta(y, a - 0.05)).cross(nokta(y - 0.003, a) - nokta(y + 0.003, a)).normalized()
    return yapistir(spot + out * pay, out, yukari)


@item(kutle=0.06, malzeme="yumusak", tasinir=True)
def oyuncak_fare(m):
    """Peluş fare: kocaman kulaklı, sırtı dikişli; ip kuyruğu yanına kıvrılır. Burnu öne (-Y) bakar."""
    beden = curve([(-0.0440, 0.0045, 0.0110, 0.0200), (-0.0370, 0.0120, 0.0050, 0.0285), (-0.0240, 0.0200, 0.0010, 0.0380), (-0.0060, 0.0250, 0.0, 0.0445), (0.0120, 0.0250, 0.0, 0.0445), (0.0260, 0.0195, 0.0015, 0.0385), (0.0340, 0.0090, 0.0080, 0.0270)], 3)
    govde(m, [(-0.0455, 0, 0.0110, 0.0200)] + beden + [(0.0362, 0, 0.0080, 0.0270)], "renkli_mat", nokta=22)
    m.ball(1.0, (0, -0.0462, 0.0170), "gul", scale=(0.0052, 0.0042, 0.0044), segments=12)
    for s in (-1, 1):
        # Kulak: yuvarlak yastık, içi pembe
        kulak_ = move(s * 0.0190, -0.0110, 0.0470) @ turn("Z", -s * 14) @ turn("X", -14) @ turn("Y", s * 24)
        iki_yuzlu(m, daire(0.0165, 20), 0.0090, "renkli_mat", kulak_, daralma=0.26)
        kubbe(m, (0.0115, 0.0016, 0.0115), "pelus_pembe", kulak_ @ move(0, -0.0044, -0.0010), 16, 2)
        # Göz, yanak, bıyık, ön pati
        yer = govde_yeri(beden, -0.0290, 90 - s * 50)
        kubbe(m, (0.0042, 0.0026, 0.0050), "goz_siyah", yer, 14, 3)
        kubbe(m, (0.0016, 0.0012, 0.0018), "pelus_beyaz", yer, 8, 2, (-0.0012, -0.0021, 0.0019))
        kubbe(m, (0.0040, 0.0012, 0.0028), "pelus_pembe", govde_yeri(beden, -0.0250, 90 - s * 84), 12, 2)
        for aci, lift in ((92, 0.0030), (74, 0.0060)):
            bas = govde_yeri(beden, -0.0395, 90 - s * aci).translation
            m.tube([bas, bas + Vector((s * 0.0130, 0.0025, lift - 0.002)), bas + Vector((s * 0.0240, 0.0070, lift - 0.004))], [0.0007, 0.0006, 0.0003], "pelus_beyaz", sides=4)
        m.ball(1.0, (s * 0.0120, -0.0215, 0.0040), "renkli_mat", scale=(0.0064, 0.0090, 0.0042), segments=10)
        m.ball(1.0, (s * 0.0205, 0.0190, 0.0042), "renkli_mat", scale=(0.0070, 0.0115, 0.0044), segments=10)
    # Sırt dikişi ve kalp yama
    sirt = [govde_yeri(beden, y, 90, (0, -1, 0), 0.0003).translation for y in (-0.036, -0.028, -0.018, -0.008, 0.002)]
    dikis(m, sirt, "pelus_beyaz", boy=0.0042, ara=0.0030, kalin=0.0007)
    kalpcik(m, 0.0180, 0.0022, "gul", govde_yeri(beden, 0.0165, 90, (0, -1, 0)), 20)
    kuyruk = curve([(0, 0.0330, 0.0140), (0.0030, 0.0430, 0.0060), (0.0150, 0.0530, 0.0030), (0.0290, 0.0500, 0.0029), (0.0340, 0.0370, 0.0029), (0.0290, 0.0290, 0.0045)], 4)
    m.tube(kuyruk, [0.0030 - 0.0010 * k / (len(kuyruk) - 1) for k in range(len(kuyruk))], "gul", sides=8)
    m.hull([(en * c, y, max(0.0, (alt + ust) / 2 + (ust - alt) / 2 * d)) for y, en, alt, ust in beden[::3] for c, d in daire(1.0, 8)])


@item(kutle=0.06, malzeme="yumusak", tasinir=True)
def oyuncak_balik(m):
    """Yan yatmış peluş balık: çizgili gövde, dikişle tutturulmuş gözler, kalp kuyruk. Ağzı öne (-Y) bakar."""
    beden = curve([(-0.0950, 0.0080, 0.0240, 0.0360), (-0.0860, 0.0235, 0.0125, 0.0475), (-0.0640, 0.0365, 0.0050, 0.0550), (-0.0360, 0.0405, 0.0025, 0.0575), (-0.0060, 0.0365, 0.0035, 0.0565), (0.0220, 0.0265, 0.0085, 0.0515), (0.0440, 0.0150, 0.0165, 0.0435), (0.0560, 0.0110, 0.0205, 0.0395)], 4)
    serit = (-0.0480, -0.0330, -0.0180, -0.0030, 0.0120, 0.0270)

    def at(y):
        i = next(k for k in range(1, len(beden)) if beden[k][0] >= y)
        t = (y - beden[i - 1][0]) / (beden[i][0] - beden[i - 1][0])
        return tuple(a + (b - a) * t for a, b in zip(beden[i - 1], beden[i]))
    kesit = sorted([p for p in beden if all(abs(p[0] - y) > 0.003 for y in serit)] + [at(y) for y in serit])

    def renk(c, n):
        return "pelus_beyaz" if sum(c.y > y for y in serit) % 2 else "pelus_mavi"
    govde(m, [(-0.0975, 0, 0.0240, 0.0360)] + kesit + [(0.0590, 0, 0.0205, 0.0395)], renk, nokta=24)
    # Dikiş fitili gövdeyi çepeçevre dolaşır
    m.tube([(0, -0.0978, 0.0300)] + [(en, y, (alt + ust) / 2) for y, en, alt, ust in beden[::2]] + [(-en, y, (alt + ust) / 2) for y, en, alt, ust in beden[::2]][::-1], 0.0019, "gul", sides=6, closed=True)
    # Kuyruk kalp, yüzgeçler yastık
    iki_yuzlu(m, kalp_cizgisi(0.078, 30), 0.0190, "pelus_sari", move(0, 0.0760, 0.0290) @ YUKARI, kat=3, daralma=0.34)
    for s in (-1, 1):
        for en, y, lean in ((0.036, -0.0220, 34), (0.026, 0.0140, 46)):
            fin = yuvarla([(-0.50 * en, -0.10 * en), (0.50 * en, -0.10 * en), (0.62 * en, 0.62 * en), (0.18 * en, 0.92 * en), (-0.34 * en, 0.60 * en)], 0.40, 3)
            iki_yuzlu(m, fin, 0.0120, "pelus_sari", move(s * (at(y)[1] - 0.0030), y, 0.0290) @ turn("Z", -s * 90 + s * (lean - 40)) @ YUKARI, daralma=0.34)
        # İki yanı da aynı: göz, yanak, ağız
        def yer(y, x, yukari=(0, -1, 0)):
            _, en, alt, ust = at(y)
            return govde_yeri(beden, y, s * math.degrees(math.acos(max(-1.0, min(1.0, x / en)))), yukari)
        goz = yer(-0.0640, 0.0110, (1, 0, 0))
        kubbe(m, (0.0118, 0.0018, 0.0118), "pelus_beyaz", goz, 20, 2)
        kubbe(m, (0.0078, 0.0020, 0.0084), "goz_siyah", goz @ move(0, -0.0012, 0), 18, 3)
        kubbe(m, (0.0029, 0.0009, 0.0032), "pelus_beyaz", goz @ move(-0.0024 * s, -0.0029, 0.0028), 10, 2)
        for k in range(8):
            t = TAM * (k + 0.5) / 8
            m.tube([(0.0100 * math.cos(t), -0.0013, 0.0100 * math.sin(t)), (0.0118 * math.cos(t), -0.0009, 0.0118 * math.sin(t)), (0.0138 * math.cos(t), 0.0004, 0.0138 * math.sin(t))], 0.0007, "goz_siyah", sides=4, matrix=goz)
        kubbe(m, (0.0078, 0.0016, 0.0052), "gul", yer(-0.0560, -0.0110, (1, 0, 0)), 16, 2)
        agiz = [yer(y, x).translation for y, x, _ in curve([(-0.0890, 0.0030, 0), (-0.0862, -0.0040, 0), (-0.0800, -0.0080, 0), (-0.0735, -0.0070, 0), (-0.0705, -0.0020, 0)], 4)]
        m.tube(agiz, [0.0006] + [0.0011] * (len(agiz) - 2) + [0.0006], "goz_siyah", sides=6)
    m.hull([(en * c, y, (alt + ust) / 2 + (ust - alt) / 2 * d) for y, en, alt, ust in beden[::4] for c, d in daire(1.0, 10)] + [(x, 0.0980, z) for x in (-0.030, 0.030) for z in (0.021, 0.037)] + [(x, -0.0640, z) for x in (0.004, 0.018) for z in (0.0, 0.060)])


@item(kutle=0.04, malzeme="plastik", kure=0.03, tasinir=True)
def zilli_top(m):
    """Kafesli oyuncak top: burgulu renkli çubukların arasında sallanan altın zil."""
    orta = move(0, 0, 0.0300)
    for k in range(6):
        cubuk = []
        for i in range(11):
            lat = math.radians(-62 + 12.4 * i)
            lon = math.radians(60 * k + 34 * math.sin(lat))
            cubuk.append((0.0280 * math.cos(lat) * math.cos(lon), 0.0280 * math.cos(lat) * math.sin(lon), 0.0280 * math.sin(lat)))
        m.tube(cubuk, 0.0021, ("seker", "nane")[k % 2], sides=7, matrix=orta)
    m.tube(ring(0.0276, 0, 30), 0.0026, "sut", sides=8, closed=True, matrix=orta)
    for s in (0, 180):
        m.lathe([(0.0124, 0.0214), (0.0140, 0.0226), (0.0146, 0.0243), (0.0136, 0.0264), (0.0106, 0.0284), (0.0060, 0.0297), (0, 0.0300)], "sut", segments=22, matrix=orta @ turn("X", s))
        kabart(m, yildiz_cizgisi(0.0160, 0.58, adim=2), 0.0012, "seker", orta @ turn("X", s) @ move(0, 0, 0.0290) @ YUKARI, 1, 0.2, (0, 0))
    m.tube([(0, 0, -0.0240), (0, 0, 0.0240)], 0.0012, "sut", sides=6, matrix=orta)
    m.ball(0.0128, (0, 0, 0), "pirinc", segments=20, matrix=orta)
    m.tube(ring(0.0129, 0, 20), 0.0013, "pirinc", sides=6, closed=True, matrix=orta)
    for a in (0, 90):
        m.tube([(0.0131 * math.cos(math.radians(d)), 0, 0.0131 * math.sin(math.radians(d))) for d in range(-160, -19, 20)], 0.0008, "goz_siyah", sides=4, matrix=orta @ turn("Z", a))


@item(kutle=0.05, malzeme="yumusak", tasinir=True)
def yarasa_oyuncak(m):
    """Tombul peluş arı: kalp kanatlı, kuyruğu yaylı, ucunda ponpon yıldız. Yüzü öne (-Y) bakar."""
    beden = curve([(-0.0400, 0.0120, 0.0140, 0.0370), (-0.0330, 0.0220, 0.0060, 0.0460), (-0.0160, 0.0290, 0.0006, 0.0530), (0.0040, 0.0290, 0.0004, 0.0530), (0.0200, 0.0220, 0.0060, 0.0470), (0.0290, 0.0110, 0.0150, 0.0370)], 4)
    serit = (-0.0100, 0.0000, 0.0090, 0.0180)

    def at(y):
        i = next(k for k in range(1, len(beden)) if beden[k][0] >= y)
        t = (y - beden[i - 1][0]) / (beden[i][0] - beden[i - 1][0])
        return tuple(a + (b - a) * t for a, b in zip(beden[i - 1], beden[i]))
    kesit = sorted([p for p in beden if all(abs(p[0] - y) > 0.0022 for y in serit)] + [at(y) for y in serit])
    govde(m, [(-0.0430, 0, 0.0140, 0.0370)] + kesit + [(0.0315, 0, 0.0150, 0.0370)], lambda c, n: "pelus_kahve" if sum(c.y > y for y in serit) % 2 else "pelus_sari", nokta=24)
    # Yüz gövdenin ön yarısını sarar
    sar(m, lambda: surat(m, 0.0500, ifade="gulen", yanak="gul", parilti="pelus_beyaz", kabarik=1.2), kure_yuzu((0, -0.0100, 0.0258), (0.0272, 0.0325, 0.0262)), 0.0004)
    for s in (-1, 1):
        # Kanatlar: yukarı kalkık iki kalp
        kanat = move(s * 0.0150, 0.0030, 0.0480) @ turn("Y", s * 58) @ turn("X", -66)
        iki_yuzlu(m, kalp_cizgisi(0.0520, 26), 0.0085, "pelus_beyaz", kanat @ move(0, 0, 0.0230), daralma=0.30)
        kalpcik(m, 0.0250, 0.0014, "gul", kanat @ move(0, -0.0042, 0.0240), 16)
        # Duyargalar ve ayaklar
        yol = curve([(s * 0.0080, -0.0290, 0.0460), (s * 0.0120, -0.0350, 0.0590), (s * 0.0190, -0.0430, 0.0640)], 3)
        m.tube(yol, 0.0011, "pelus_kahve", sides=6)
        m.ball(0.0042, yol[-1], "gul", segments=10)
        for y in (-0.0160, 0.0080):
            m.ball(1.0, (s * 0.0130, y, 0.0026), "pelus_kahve", scale=(0.0046, 0.0056, 0.0030), segments=8)
    # Yaylı kuyruk
    yay(m, curve([(0, 0.0290, 0.0260), (0, 0.0440, 0.0280), (0, 0.0580, 0.0340)], 5), 0.0056, 5, 0.0010, "gul", sides=5)
    iki_yuzlu(m, yildiz_cizgisi(0.0300, 0.60, adim=2), 0.0120, "pelus_sari", move(0, 0.0640, 0.0380) @ turn("Z", 90), daralma=0.40)
    m.hull([(en * c, y, (alt + ust) / 2 + (ust - alt) / 2 * d) for y, en, alt, ust in beden[::4] for c, d in daire(1.0, 8)])


# --- Gösteri: karaoke, sahne, neon, oyuncak makinesi --------------------------------------------------------------------


def dolgun_yuz(kesitler, power):
    """loft ile yapılmış dolgun gövdenin öne bakan yüzü; kesitler loft'unkiler gibidir: (yarı en, yarı boy, z, x, y)."""
    def nokta(x, z):
        i = next((k for k in range(1, len(kesitler)) if kesitler[k][2] >= z), len(kesitler) - 1)
        t = min(max((z - kesitler[i - 1][2]) / max(kesitler[i][2] - kesitler[i - 1][2], 1e-9), 0.0), 1.0)
        a, b, _, cx, cy = (p + (q - p) * t for p, q in zip(kesitler[i - 1], kesitler[i]))
        return Vector((x, cy - b * max(1 - min(abs(x - cx) / a, 1.0) ** power, 0.0) ** (1 / power), z))

    def yuzey(x, z):
        out = (nokta(x + 0.003, z) - nokta(x - 0.003, z)).cross(nokta(x, z + 0.003) - nokta(x, z - 0.003)).normalized()
        return nokta(x, z), out
    return yuzey


def nota(m, boy, paint, matrix, cift=False, kalin=0.003):
    """Kalp başlı müzik notası; cift: iki nota kirişle bağlı."""
    en = boy * 0.46
    for x in ((-en * 0.62, en * 0.62) if cift else (0.0,)):
        kabart(m, [(x + px, pz + en * 0.45) for px, pz in kalp_cizgisi(en, 18)], kalin, paint, matrix, 2, 0.30)
        m.tube([(x + en * 0.42, -kalin * 0.5, en * 0.5), (x + en * 0.42, -kalin * 0.5, boy)], kalin * 0.62, paint, sides=6, matrix=matrix)
    if cift:
        m.tube([(-en * 0.20, -kalin * 0.5, boy), (en * 1.04, -kalin * 0.5, boy)], kalin * 0.95, paint, sides=6, matrix=matrix)
    else:
        m.tube([(en * 0.42, -kalin * 0.5, boy), (en * 0.80, -kalin * 0.5, boy * 0.86), (en * 0.86, -kalin * 0.5, boy * 0.66)], [kalin * 0.8, kalin * 0.7, kalin * 0.35], paint, sides=6, matrix=matrix)


@item(malzeme="plastik", katman="sabit")
def karaoke(m):
    """Kedi biçimli karaoke makinesi: gözleri hoparlör, göbeği ekran, çevresi neon. Ekran camının merkezi (0, -0.161, 0.423), 8 derece geriye yatık."""
    taban = seyrelt(birlesik_cizgi([(s * 0.215, t * 0.105, 0.100) for s in (-1, 1) for t in (-1, 1)] + [(s * 0.075, t * 0.110, 0.100) for s in (-1, 1) for t in (-1, 1)] + [[(-0.25, -0.12), (0.25, -0.12), (0.25, 0.12), (-0.25, 0.12)]], 200), 0.0012)
    katla(m, taban, pahli(0.0, 0.072, 0.012, 0.030, 3), "sut")
    beden = [(0.240, 0.130, 0.060, 0, 0.030), (0.262, 0.150, 0.085, 0, 0.030), (0.268, 0.156, 0.140, 0, 0.030), (0.268, 0.152, 0.400, 0, 0.032), (0.262, 0.144, 0.620, 0, 0.034), (0.250, 0.130, 0.680, 0, 0.034)]
    m.loft(beden, "lila", power=4.6, segments=40)
    kafa = [(0.200, 0.095, 0.636, 0, 0.030), (0.268, 0.138, 0.652, 0, 0.030), (0.298, 0.158, 0.690, 0, 0.030), (0.306, 0.164, 0.770, 0, 0.030), (0.300, 0.160, 0.860, 0, 0.030), (0.278, 0.146, 0.912, 0, 0.030), (0.240, 0.122, 0.938, 0, 0.030), (0.205, 0.098, 0.945, 0, 0.030)]
    m.loft(kafa, "lila", power=3.4, segments=40)
    m.tube([(x, y, 0.6440) for x, y, _ in ring(1.0, 0, 40) for x, y in [(0.258 * math.copysign(abs(x) ** 0.55, x), 0.030 + 0.138 * math.copysign(abs(y) ** 0.55, y))]], 0.0070, "neon_mavi", sides=7, closed=True)
    kulakciklar(m, 0.158, 0.128, 0.372, "lila", "neon_pembe", move(0, 0.030, 0.922), yatik=15, kalin=0.34)

    # Gözler: hoparlör konileri
    for s in (-1, 1):
        goz = move(s * 0.150, -0.1300, 0.802) @ turn("X", 90)
        m.lathe([(0.0960, -0.050), (0.0960, 0.016), (0.0925, 0.0235), (0.0860, 0.0260), (0.0790, 0.0235), (0.0765, 0.0170)], "sut", segments=40, matrix=goz)
        m.lathe([(0.0775, 0.0150), (0.0740, 0.0205), (0.0680, 0.0225), (0.0620, 0.0200), (0.0590, 0.0130)], "seker", segments=36, matrix=goz)
        m.lathe([(0.0610, 0.0150), (0.0540, 0.0090), (0.0450, 0.0060), (0.0430, 0.0080), (0.0400, 0.0170), (0.0320, 0.0240), (0.0180, 0.0282), (0, 0.0295)], "goz_siyah", segments=32, matrix=goz)
        yuz_ = goz @ turn("X", -90)
        kubbe(m, (0.0190, 0.0070, 0.0215), "sut", yapistir(yuz_ @ Vector((-0.0165, -0.0225, 0.0190)), (-0.34, -0.88, 0.36)), 20, 3)
        kubbe(m, (0.0092, 0.0045, 0.0100), "sut", yapistir(yuz_ @ Vector((0.0190, -0.0225, -0.0180)), (0.36, -0.88, -0.34)), 14, 3)
        m.tube(ring(0.1010, 0.0060, 40), 0.0058, "neon_pembe", sides=7, closed=True, matrix=goz)
    alin = dolgun_yuz(kafa, 3.4)

    def burun():
        kubbe(m, (0.0165, 0.0110, 0.0115), "seker", None, 16, 3, (0, 0, 0.758))
        for s in (-1, 1):
            m.tube([(s * 0.0230 - 0.0230 * math.cos(a), -0.0020, 0.7420 - 0.0200 * math.sin(a)) for a in (math.pi * k / 8 for k in range(9))], 0.0042, "goz_siyah", sides=7)
            kubbe(m, (0.0260, 0.0055, 0.0140), "seker", None, 18, 2, (s * 0.2320, 0, 0.6880))
    sar(m, burun, alin, 0.0004)
    # Alında üç yıldız
    for x, z, en in ((0.0, 0.888, 0.050), (-0.046, 0.872, 0.030), (0.046, 0.872, 0.030)):
        sar(m, lambda: yildizcik(m, en, 0.0050, "neon_sari", move(x, 0, z), adim=3), alin, 0.0004)

    # Göbek: ekran, kalın sütlü çerçeve, neon halka
    ekran = move(0, -0.1390, 0.4200) @ turn("X", -8)
    delikli_levha(m, kutu_cizgisi(0.512, 0.372, 0.052, 6), [kutu_cizgisi(0.440, 0.300, 0.012, 3)], -0.030, 0.034, "sut", r=0.010, adim=3, matrix=ekran @ turn("X", 90))
    m.box((0.450, 0.004, 0.310), (0, -0.0160, 0), "goz_siyah", radius=0, steps=1, matrix=ekran)
    m.box((0.450, 0.002, 0.310), (0, -0.0212, 0), "cam_koyu", radius=0, steps=1, matrix=ekran)
    m.tube([(x, -0.0240, z) for x, z in kutu_cizgisi(0.532, 0.392, 0.062, 6)], 0.0068, "neon_pembe", sides=8, closed=True, matrix=ekran)
    # Ses ışıkları ve iki ayar düğmesi
    on = dolgun_yuz(beden, 4.6)
    for k, high in enumerate((0.030, 0.052, 0.074, 0.046, 0.088, 0.060, 0.080, 0.050, 0.034)):
        x = (k - 4) * 0.0340
        m.box((0.0240, 0.0160, high), (x, on(x, 0.120)[0].y - 0.0040, 0.0980 + high / 2), ("neon_pembe", "neon_sari", "neon_mavi")[k % 3], radius=0.0055, steps=2)
    for s in (-1, 1):
        spot = on(s * 0.206, 0.145)
        dugme_ = yapistir(spot[0], spot[1])
        m.lathe([(0.0300, -0.004), (0.0300, 0.0080), (0.0275, 0.0120), (0.0230, 0.0135), (0.0210, 0.0135), (0, 0.0135)], "sut", segments=22, matrix=dugme_ @ turn("X", 90))
        kalpcik(m, 0.0340, 0.0075, "seker", dugme_ @ move(0, -0.0132, 0) @ turn("Y", s * 14), 20)
        # Yanlarda notalar
        for y, z, boy, cift in ((0.000, 0.420, 0.130, True), (0.010, 0.250, 0.110, False)):
            nota(m, boy, "sut", move(s * 0.2672, 0.030 + y, z) @ turn("Z", s * 90) @ turn("Y", 8), cift, 0.005)

    kati_hat(m, taban, 0.0, 0.072)
    m.hull([(cx + a * c * p, cy + b * d * p, z) for a, b, z, cx, cy in (beden[0], beden[2], beden[4]) for c, d in daire(1.0, 16) for p in [(abs(c) ** 4.6 + abs(d) ** 4.6) ** (-1 / 4.6)]])
    m.hull([(cx + a * c * p, cy + b * d * p, z) for a, b, z, cx, cy in kafa[1:] for c, d in daire(1.0, 16) for p in [(abs(c) ** 3.4 + abs(d) ** 3.4) ** (-1 / 3.4)]])


@item(malzeme="metal", katman="sabit")
def mikrofon(m):
    """Kedi boyunda ayaklı mikrofon: başı kedi kulaklı, boynu fiyonklu. Başının ortası z 0.30."""
    cicek = seyrelt(cicek_cizgisi(0.218, 6, 240), 0.0008)
    katla(m, cicek, pahli(0.0, 0.024, 0.004, 0.012, 3), "pembe")
    m.lathe([(0.052, 0.020), (0.054, 0.028), (0.048, 0.034), (0.020, 0.037), (0.012, 0.044), (0.0095, 0.054)], "sut", segments=28)
    for k in range(6):
        kalpcik(m, 0.024, 0.0022, "seker", turn("Z", 60 * k) @ move(0, -0.080, 0.0238) @ YUKARI, 16)
    m.lathe([(0.0062, 0.040), (0.0062, 0.236), (0, 0.238)], "krom", segments=14)
    m.lathe([(0.0062, 0.132), (0.0115, 0.136), (0.0125, 0.146), (0.0115, 0.156), (0.0062, 0.160)], "seker", segments=18)
    # Mikrofon: sap geriye yatık, baş öne bakar
    m.ball(0.0130, (0, 0.004, 0.240), "seker", segments=16)
    mik = move(0, -0.0350, 0.3000) @ turn("X", 34)
    m.lathe([(0, -0.1240), (0.0100, -0.1235), (0.0128, -0.1200), (0.0136, -0.1100), (0.0170, -0.0600), (0.0200, -0.0420), (0.0215, -0.0360)], "pembe", segments=22, matrix=mik)
    m.lathe([(0.0225, -0.0385), (0.0285, -0.0350), (0.0305, -0.0290), (0.0290, -0.0240)], "seker", segments=26, matrix=mik)
    r = 0.0370
    m.ball(r - 0.0010, (0, 0, 0), "goz_siyah", segments=22, matrix=mik)
    # Tel kafes
    for k in range(8):
        a = math.pi * k / 8
        m.tube([(r * math.cos(t) * math.cos(a), r * math.cos(t) * math.sin(a), r * math.sin(t)) for t in (math.radians(d) for d in range(-40, 221, 20))], 0.0011, "krom", sides=4, matrix=mik)
    for lat in (-22, 0, 22, 44, 66):
        t = math.radians(lat)
        m.tube(ring(r * math.cos(t), r * math.sin(t), 16), 0.0011, "krom", sides=4, closed=True, matrix=mik)
    m.tube(ring(r + 0.0008, -0.0040, 26), 0.0030, "sut", sides=7, closed=True, matrix=mik)
    kulakciklar(m, 0.034, 0.030, 0.046, "seker", "sut", move(0, -0.0330, 0.3260), yatik=26)
    fiyonkcuk(m, 0.062, "seker", mik @ move(0, -0.0275, -0.0390) @ turn("X", -12), dugum="sut")
    # Kablo: sapın dibinden tabana iner
    son = mik @ Vector((0, 0, -0.1220))
    m.tube(curve([son, son + Vector((0, 0.014, -0.022)), (0.012, 0.070, 0.120), (0.022, 0.080, 0.060), (0.030, 0.064, 0.022)], 5), 0.0024, "sut", sides=6)
    kati_hat(m, cicek, 0.0, 0.024, -0.003)
    m.hull_rings([(0.012, 0.024), (0.012, 0.240)], sides=8)
    kati_elips(m, (0, -0.0350, 0.3000), (0.038, 0.038, 0.038), 10)


@item(malzeme="plastik", kutle=0.02)
def balon(m):
    """Kedi kulaklı uçan balon. Başlangıç noktası balonun ortası; ipi 0.32 m sarkar."""
    profil = curve([(0.012, -0.1280), (0.036, -0.1130), (0.080, -0.0700), (0.1090, -0.0150), (0.1160, 0.0300), (0.1040, 0.0760), (0.0660, 0.1080), (0.0, 0.1200)], 4)
    m.lathe(profil, "renkli", segments=36)
    kulakciklar(m, 0.082, 0.070, 0.128, "renkli", "sut", move(0, 0.004, 0.0820), yatik=30, kalin=0.42)
    yuz_ = donel_yuz(profil, 0, 0.170)
    sar(m, lambda: surat(m, 0.138, ifade="gulen", yanak="seker", parilti="sut"), yuz_, 0.0003)
    # Parlaklık: yanağa yakın iki süt damlası
    for a, s0, en, boy in ((-40, 0.232, 0.0110, 0.0210), (-46, 0.194, 0.0062, 0.0072)):
        sar(m, lambda: yama(m, [(en * math.cos(t) + 0.009 * (math.sin(t) ** 2) * (en / 0.011), boy * math.sin(t)) for t in (TAM * k / 18 for k in range(18))], 0.0011, "sut", kat=2), donel_yuz(profil, a, s0))
    # Boğum, fiyonk, ip
    m.lathe([(0.0110, -0.1270), (0.0075, -0.1330), (0.0125, -0.1430), (0.0145, -0.1465), (0, -0.1440)], "renkli", segments=16)
    m.tube(ring(0.0088, -0.1325, 14), 0.0032, "seker", sides=6, closed=True)
    fiyonkcuk(m, 0.064, "seker", move(0, -0.0090, -0.1330))
    ip = curve([(0, 0, -0.1400), (0.010, 0.003, -0.200), (-0.010, 0.006, -0.270), (0.011, -0.002, -0.340), (-0.007, 0.002, -0.410), (0.002, 0, -0.460)], 5)
    m.tube(ip, 0.0017, "sut", sides=6)
    m.hull([(r * c, r * d, z) for r, z in profil[::4] + [profil[-1]] for c, d in daire(1.0, 12)])


@item(malzeme="plastik", katman="sabit", isik=True)
def neon_kedi(m):
    """Duvarda parlayan neon kedi başı. Başlangıç noktası ortası; duvar +Y tarafında, y = 0'dadır."""
    y, r = -0.0270, 0.0082

    def tup(noktalar, paint, kalin=r, kapali=False):
        path = [(x, y, z) for x, z in noktalar]
        m.tube(path, kalin if kapali else [kalin * 0.72] + [kalin] * (len(path) - 2) + [kalin * 0.72], paint, sides=9, closed=kapali)

    def ayak(x, z):
        """Tüpü duvara tutan küçük şeffaf olmayan çıta."""
        m.lathe([(0.0085, 0.0), (0.0085, 0.0030), (0.0042, 0.0046), (0.0042, 0.0260)], "sut", segments=12, matrix=move(x, 0, z) @ turn("X", 90))
        m.tube([(x - 0.0001, y + 0.0095 * math.cos(t), z + 0.0095 * math.sin(t)) for t in (TAM * k / 12 for k in range(12))], 0.0026, "sut", sides=6, closed=True)
    sag = [(0.0, -0.285), (0.150, -0.283), (0.262, -0.232), (0.326, -0.120), (0.336, 0.010), (0.318, 0.100), (0.322, 0.170), (0.330, 0.262), (0.316, 0.300), (0.284, 0.296), (0.216, 0.244), (0.150, 0.186), (0.080, 0.168)]
    hat = yuvarla(sag + [(-x, z) for x, z in sag[::-1] if x > 0], 0.5, 3)
    tup(hat, "neon_pembe", 0.0092, True)
    for x, z in ((0.0, -0.285), (0.3335, 0.006), (-0.3335, 0.006), (0.0, 0.168)):
        ayak(x, z)
    for s in (-1, 1):
        # İç kulak, gülen göz, bıyıklar, yanak
        tup([(s * x, z) for x, z, _ in curve([(0.206, 0.196, 0), (0.262, 0.240, 0), (0.292, 0.246, 0), (0.294, 0.196, 0), (0.284, 0.140, 0)], 4)], "neon_mavi", 0.0066)
        tup([(s * 0.150 + 0.056 * math.cos(t), -0.040 + 0.056 * math.sin(t)) for t in (math.pi * k / 12 for k in range(13))], "neon_mavi")
        for z0, z1 in ((-0.078, -0.060), (-0.128, -0.140)):
            tup([(s * 0.258, z0), (s * 0.305, (z0 + z1) / 2 + 0.003), (s * 0.350, z1)], "neon_mavi", 0.0062)
        tup([(s * 0.206 + px, -0.128 + pz) for px, pz in daire(0.024, 14)], "neon_pembe", 0.0060, True)
        tup([(s * 0.036 - 0.036 * math.cos(t), -0.142 - 0.034 * math.sin(t)) for t in (math.pi * k / 9 for k in range(10))], "neon_mavi")
        ayak(s * 0.150, 0.016)
        ayak(s * 0.036, -0.176)
    tup([(px, -0.104 + pz) for px, pz in seyrelt(kalp_cizgisi(0.056, 40), 0.0006)], "neon_pembe", 0.0066, True)
    m.hull_box((0.640, 0.034, 0.460), (0, -0.0170, -0.055))


@item(malzeme="ahsap", katman="sabit")
def kedi_sahnesi(m):
    """Yarım daire küçük sahne: tahta döşeme (z 0.14), ortasında yıldız, kenarında ampuller, eteği pileli. Düz arkası +Y'de."""
    r, cy = 0.590, 0.190
    yayi = [(r * math.cos(a), cy + r * math.sin(a)) for a in (math.pi * (1 + k / 40) for k in range(41))]
    hat = yayi + [(r, 0.400), (-r, 0.400)]
    # Pileli etek yalnız önde ve yanlarda
    line = Yol([(-r, 0.396, 0)] + [(x, y, 0) for x, y in yayi] + [(r, 0.396, 0)])
    count, rows = 264, [[], [], [], []]
    for k in range(count + 1):
        spot, _, _ = line(line.boy * k / count)
        out = Vector((spot.x, min(0.0, spot.y - cy), 0)).normalized()
        wave = math.cos(math.pi * k / 3)
        for row, (z, pay, dalga) in enumerate(((0.110, -0.020, 0.002), (0.070, -0.016, 0.004), (0.024, -0.012, 0.0055), (0.004, -0.012, 0.0055))):
            p = spot + out * (pay + dalga * wave)
            rows[row].append((p.x, p.y, z))
    orme_acik(m, rows, "pudra")
    m.box((2 * r - 0.030, 0.006, 0.108), (0, 0.391, 0.058), "pudra", radius=0, steps=1)
    # Fisto: her diliminde bir kalp
    count, dilim = 15, 10
    rows = [[], [], [], []]
    for k in range(count * dilim + 1):
        spot, _, _ = line(line.boy * k / (count * dilim))
        out = Vector((spot.x, min(0.0, spot.y - cy), 0)).normalized()
        dip = 0.094 - 0.030 * math.sin(math.pi * (k % dilim) / dilim) ** 0.7
        for row, (z, pay) in enumerate(((0.112, -0.004), (0.104, -0.001), (dip + 0.002, 0.0005), (dip, -0.0030))):
            p = spot + out * pay
            rows[row].append((p.x, p.y, z))
    orme_acik(m, rows, "seker")
    for k in range(count):
        spot, _, _ = line(line.boy * (k + 0.5) / count)
        out = Vector((spot.x, min(0.0, spot.y - cy), 0)).normalized()
        kalpcik(m, 0.030, 0.0030, "sut", yapistir(spot + out * 0.0008 + Vector((0, 0, 0.0830)), out), 16)
    # Döşeme: kenarı yuvarlak tabla, üstünde tek tek tahtalar
    katla(m, hat, [(-0.010, 0.104), (0.0, 0.110), (0.0, 0.128), (-0.0035, 0.1345), (-0.010, 0.1370)], "sut")
    ic = r - 0.012
    count = 11
    for k in range(count):
        x0, x1 = -ic + 2 * ic * k / count + 0.0012, -ic + 2 * ic * (k + 1) / count - 0.0012
        on = [(x, cy - math.sqrt(max(ic * ic - x * x, 0.0))) for x in (x0 + (x1 - x0) * i / 6 for i in range(7))]
        m.prism(on + [(x1, 0.388), (x0, 0.388)], 0.1340, 0.1400, ("ahsap_acik", "ahsap_orta")[k % 2], radius=0.0012, steps=1)
    m.tube([(x, y, 0.1180) for x, y in [(-r, 0.392)] + yayi + [(r, 0.392)]], 0.0062, "ordek", sides=7)
    kabart(m, yildiz_cizgisi(0.400, 0.60, adim=5), 0.0014, "ordek", move(0, -0.090, 0.1398) @ YUKARI, 1, 0.012, (0, 0))
    kabart(m, yildiz_cizgisi(0.300, 0.60, adim=5), 0.0012, "sut", move(0, -0.090, 0.1411) @ YUKARI, 1, 0.012, (0, 0))
    patik(m, 0.130, 0.0010, "seker", move(0, -0.090, 0.1422) @ YUKARI)
    for x, y, en in ((-0.400, 0.120, 0.070), (0.400, 0.120, 0.070), (-0.310, -0.110, 0.050), (0.310, -0.110, 0.050)):
        kabart(m, yildiz_cizgisi(en, 0.60, adim=3), 0.0014, "ordek", move(x, y, 0.1398) @ turn("Z", x * 60) @ YUKARI, 1, 0.03, (0, 0))
    # Ampuller kenar boyunca, yuvalarının içinde
    count = 17
    for k in range(count):
        spot, _, _ = line(0.110 + (line.boy - 0.220) * k / (count - 1))
        out = Vector((spot.x, min(0.0, spot.y - cy), 0)).normalized()
        yer = yapistir(spot + Vector((0, 0, 0.1180)), out)
        m.lathe([(0.0150, 0.0), (0.0158, 0.0052), (0.0130, 0.0092)], "ordek", segments=14, matrix=yer @ turn("X", 90))
        m.ball(1.0, (0, -0.0110, 0), "isik", scale=(0.0118, 0.0105, 0.0118), segments=12, matrix=yer)
    kati_hat(m, hat[::2] + hat[-2:], 0.0, 0.140)


@item(malzeme="metal", katman="sabit")
def pence_makinesi(m):
    """Oyuncak kapma makinesi: gövdesi ağzını kocaman açmış bir kedi, ödül oradan çıkar. Kafesin içi (0.80 x 0.80, z 0.66-1.46) boştur."""
    # Gövde kabuğu: önünde ağız deliği
    agiz, kose = kutu_cizgisi(0.300, 0.240, 0.070, 6, 0.0, 0.198), 0.050
    hat = kutu_cizgisi(0.900, 0.610, kose, 6, 0.0, 0.317)
    turns, pah = [math.pi / 2 * k / 3 for k in range(4)], 0.040
    rows = [(agiz, -0.450), (kaydir(hat, -pah - 0.008), -0.450)] + [(kaydir(hat, -pah * (1 - math.sin(a))), -0.450 + pah * (1 - math.cos(a))) for a in turns]
    rows += [(kaydir(hat, -pah * (1 - math.cos(a))), 0.450 - pah * (1 - math.sin(a))) for a in turns]
    duzle(orme(m, [[(x, y, z) for x, z in line] for line, y in rows], "bebek_mavi", son=True), 0.012)
    duzle(orme(m, [[(x, y, z) for x, z in line] for line, y in ((kaydir(agiz, 0.002), -0.4490), (kaydir(agiz, 0.002), -0.1900), (kaydir(agiz, -0.014), -0.1740))], "cilek", son=True), 0.004)
    m.tube([(x, -0.4500, z) for x, z in kaydir(agiz, 0.008)], 0.0125, "sut", sides=8, closed=True)
    # Dil: ağzın tabanına yatar, ucu dudaktan sarkar
    yol = curve([(-0.180, 0.0720), (-0.300, 0.0725), (-0.440, 0.0725), (-0.4760, 0.0600), (-0.4850, 0.0340), (-0.4800, 0.0140)], 3)
    rows = []
    for k, (y, z) in enumerate(yol):
        ahead = Vector(yol[min(k + 1, len(yol) - 1)]) - Vector(yol[max(k - 1, 0)])
        up = Vector((0, ahead.y, -ahead.x)).normalized()
        share = k / (len(yol) - 1)
        wide = 0.092 if share < 0.66 else 0.092 * math.sqrt(max(0.10, 1 - ((share - 0.66) / 0.36) ** 2))
        rows.append([Vector((wide * math.copysign(abs(math.cos(t)) ** 0.7, math.cos(t)), y, z)) + up * 0.0080 * math.sin(t) * (1 - 0.45 * math.exp(-(math.cos(t) / 0.16) ** 2) * (math.sin(t) > 0)) for t in (TAM * i / 18 for i in range(18))])
    orme(m, rows, "seker", None, True, True)
    # Yüz: iri gözler, burun, dişler, yanaklar
    on = move(0, -0.4500, 0)
    for s in (-1, 1):
        kubbe(m, (0.0480, 0.0150, 0.0620), "goz_siyah", on @ move(s * 0.225, 0, 0.440), 24, 3)
        kubbe(m, (0.0185, 0.0085, 0.0215), "sut", on @ move(s * 0.225, 0, 0.440), 16, 3, (-0.0135, -0.0092, 0.0250))
        kubbe(m, (0.0090, 0.0060, 0.0095), "sut", on @ move(s * 0.225, 0, 0.440), 12, 2, (0.0165, -0.0100, -0.0250))
        kubbe(m, (0.0560, 0.0070, 0.0340), "seker", on @ move(s * 0.330, 0, 0.345), 20, 2)
        m.lathe([(0.0170, 0.0), (0.0145, 0.0160), (0.0080, 0.0300), (0, 0.0350)], "sut", segments=14, matrix=move(s * 0.082, -0.4440, 0.3190) @ turn("X", 180))
        for h, a in ((0.300, 4), (0.262, -8)):
            c, n = math.cos(math.radians(a)), math.sin(math.radians(a))
            m.tube([(s * 0.330, 0, h), (s * (0.330 + 0.040 * c), 0, h + 0.040 * n), (s * (0.330 + 0.078 * c), 0, h + 0.078 * n - 0.003)], [0.0036, 0.0034, 0.0018], "goz_siyah", sides=6, matrix=on)
        # Ön patiler
        m.ball(1.0, (s * 0.300, -0.4550, 0.0420), "sut", scale=(0.0820, 0.0640, 0.0430), segments=18)
        bak = kure_yuzu((s * 0.300, -0.4550, 0.0420), (0.0820, 0.0640, 0.0430))
        for k in (-1, 1):
            sar(m, lambda: m.tube([(k * 0.024, 0, -0.012), (k * 0.026, 0, 0.004), (k * 0.024, 0, 0.018)], [0.0016, 0.0026, 0.0014], "goz_siyah", sides=6), bak)
        # Yan yüzler: kocaman pati, kalpler
        yan = turn("Z", s * 90) @ move(0, -0.4500, 0)
        patik(m, 0.300, 0.0040, "sut", yan @ move(0.0, 0, 0.330))
        for x, z, en in ((-0.260, 0.460, 0.090), (0.270, 0.200, 0.110), (-0.250, 0.170, 0.070), (0.250, 0.480, 0.064)):
            kalpcik(m, en, 0.0040, "seker", yan @ move(x, 0, z), 24)
    kubbe(m, (0.0260, 0.0140, 0.0180), "seker", on @ move(0, 0, 0.3720), 20, 3)

    # Kontrol tablası: kedi iki patisiyle tepsi gibi tutar
    tepsi = [(0.360, -0.440), (-0.360, -0.440)] + [(-0.290 + 0.070 * math.cos(a), -0.540 + 0.070 * math.sin(a)) for a in (math.pi * (1 + k / 12) for k in range(7))] + [(0.290 + 0.070 * math.cos(a), -0.540 + 0.070 * math.sin(a)) for a in (math.pi * (1.5 + k / 12) for k in range(7))]
    katla(m, tepsi, pahli(0.574, 0.620, 0.016, 0.010, 3), "sut")
    m.tube([(x, y, 0.5970) for x, y in kaydir(tepsi, 0.001) if y < -0.445], 0.0070, "neon_pembe", sides=8)
    for s in (-1, 1):
        kol = curve([(s * 0.350, -0.430, 0.470), (s * 0.345, -0.500, 0.500), (s * 0.335, -0.560, 0.545), (s * 0.325, -0.585, 0.572)], 3)
        m.tube(kol, [0.034, 0.034, 0.034, 0.033, 0.033, 0.032, 0.031, 0.030, 0.029, 0.028], "bebek_mavi", sides=11)
        m.ball(1.0, (s * 0.322, -0.5880, 0.5850), "sut", scale=(0.0400, 0.0300, 0.0360), segments=16)
        dug = move(s * 0.165, -0.5250, 0.6190)
        m.lathe([(0.0640, 0.0), (0.0640, 0.0060), (0.0610, 0.0095), (0.0520, 0.0100)], "bebek_mavi", segments=26, matrix=dug)
        m.lathe([(0.0520, 0.0040), (0.0520, 0.0180), (0.0490, 0.0240), (0.0420, 0.0275), (0.0280, 0.0285), (0, 0.0290)], "seker" if s < 0 else "neon_sari", segments=26, matrix=dug)
        (patik if s < 0 else kalpcik)(m, 0.050, 0.0016, "sut" if s < 0 else "seker", dug @ move(0, 0, 0.0284) @ YUKARI)
    kabart(m, yildiz_cizgisi(0.080, 0.60, adim=3), 0.0014, "seker", move(0, -0.5250, 0.6198) @ YUKARI, 1, 0.03, (0, 0))

    # Kafes: taban, şeker çubuğu direkler, camlar
    katla(m, kutu_cizgisi(0.904, 0.904, 0.040, 4), pahli(0.612, 0.6600, 0.010, 0.012, 2), "seker")
    katla(m, kutu_cizgisi(0.780, 0.780, 0.030, 3), [(0.0, 0.6590), (0.0, 0.6606), (-0.001, 0.6612)], "sut")
    rng = random.Random(8)
    for k in range(16):
        x, y = -0.285 + 0.19 * (k % 4) + rng.uniform(-0.045, 0.045), -0.285 + 0.19 * (k // 4) + rng.uniform(-0.045, 0.045)
        spot, en = move(x, y, 0.6611) @ turn("Z", rng.uniform(0, 360)) @ YUKARI, rng.uniform(0.034, 0.052)
        kabart(m, kalp_cizgisi(en, 28) if k % 2 else yildiz_cizgisi(en * 1.15, 0.60, adim=3), 0.0010, ("neon_sari", "seker", "bebek_mavi")[k % 3], spot, 1, 0.03, (0, 0))
    for x in (-0.420, 0.420):
        for y in (-0.420, 0.420):
            ip_sar(m, [(x, y, 0.652), (x, y, 1.466)], 0.0245, 0.0680, lambda tur: "seker" if tur % 2 else "sut", 20, adim=6)
            for z, s in ((0.6590, 1), (1.4590, -1)):
                m.lathe([(0.0300, 0.0), (0.0325, s * 0.0060), (0.0320, s * 0.0130), (0.0280, s * 0.0185), (0.0215, s * 0.0200)], "sut", segments=16, matrix=move(x, y, z))
    for a in (0, 90, 180, 270):
        orme_acik(m, [[(x, -0.420, z) for x in (-0.402, 0.402)] for z in (0.658, 1.462)], "cam_seffaf", matrix=turn("Z", a))

    # Tepelik: ışıklı çatı, neon yıldız ve kalpler, kulaklar
    katla(m, kutu_cizgisi(0.904, 0.904, 0.046, 5), pahli(1.456, 1.576, 0.012, 0.040, 4), "bebek_mavi")
    katla(m, kutu_cizgisi(0.560, 0.560, 0.080, 5), [(-0.004, 1.4510), (0.0, 1.4530), (0.0, 1.4580)], "neon_sari")
    m.tube([(x, y, 1.4860) for x, y in kutu_cizgisi(0.908, 0.908, 0.048, 5)], 0.0085, "neon_pembe", sides=8, closed=True)
    on = move(0, -0.4490, 1.5160)
    levha_ = seyrelt(birlesik_cizgi([(0, 0.030, 0.100), (-0.100, 0.010, 0.076), (0.100, 0.010, 0.076), (-0.180, -0.006, 0.054), (0.180, -0.006, 0.054)], 120), 0.0008)
    katla(m, levha_, pahli(-0.006, 0.0200, 0.0, 0.008, 3), "sut", on @ turn("X", 90))
    m.tube([(x, -0.0190, z) for x, z in kaydir(levha_, -0.014)], 0.0050, "neon_pembe", sides=7, closed=True, matrix=on)
    kabart(m, yildiz_cizgisi(0.128, 0.60, adim=4), 0.0120, "neon_sari", on @ move(0, -0.0198, 0.034), 2, 0.34, (0, 0))
    for s in (-1, 1):
        kabart(m, [(s * 0.112 + x, 0.012 + z) for x, z in kalp_cizgisi(0.074, 26)], 0.0100, "neon_pembe", on @ move(0, -0.0198, 0), 2, 0.34)
        kabart(m, [(s * 0.184 + x, -0.004 + z) for x, z in yildiz_cizgisi(0.044, 0.60, adim=3)], 0.0070, "neon_sari", on @ move(0, -0.0198, 0), 2, 0.34)
    kulakciklar(m, 0.230, 0.160, 0.560, "bebek_mavi", "seker", move(0, -0.300, 1.5480), yatik=12, kalin=0.32)

    # Çarpışma: ağzın içi ve kafes boş kalır
    for s in (-1, 1):
        m.hull_box((0.300, 0.900, 0.660), (s * 0.300, 0, 0.330))
        m.hull_rings([(0.060, 0.6190), (0.050, 0.6475)], sides=12, center=(s * 0.165, -0.5250))
        m.hull_box((0.900, 0.050, 0.800), (0, s * 0.425, 1.060))
        m.hull_box((0.050, 0.800, 0.800), (s * 0.425, 0, 1.060))
    m.hull_box((0.300, 0.900, 0.342), (0, 0, 0.489))
    m.hull_box((0.300, 0.280, 0.079), (0, -0.310, 0.0395))
    m.hull_box((0.300, 0.620, 0.318), (0, 0.140, 0.159))
    kati_hat(m, tepsi, 0.574, 0.620)
    m.hull([(x, y, z) for z, r in ((1.460, 0.448), (1.540, 0.448), (1.576, 0.408)) for x in (-r, r) for y in (-r, r)])


@item(malzeme="metal", katman="kapi")
def pence(m):
    """Oyuncak makinesinin pençesi: kedi başlı göbek, ucu patili üç parmak. Başlangıç noktası tepedeki kablo halkası; 0.22 m aşağı uzanır."""
    m.tube(ring(0.0082, 0, 16), 0.0024, "krom", sides=8, closed=True, matrix=move(0, 0, -0.0106) @ turn("X", 90))
    m.lathe([(0, -0.0190), (0.0100, -0.0195), (0.0140, -0.0225), (0.0140, -0.0460)], "krom", segments=20)
    bas, yari = (0, 0, -0.0800), (0.0460, 0.0420, 0.0390)
    m.ball(1.0, bas, "pembe", scale=yari, segments=24)
    sar(m, lambda: surat(m, 0.0700, move(0, 0, 0.0040), ifade="gulen", yanak="seker", parilti="sut"), kure_yuzu(bas, yari), 0.0003)
    kulakciklar(m, 0.0360, 0.0330, 0.0560, "pembe", "seker", move(0, 0.002, -0.0530), yatik=26)
    m.tube(ring(0.0395, -0.0985, 24), 0.0042, "seker", sides=7, closed=True)
    for a in (0, 120, 240):
        yer = turn("Z", a)
        yol = [(0, r, z) for r, z, _ in curve([(0.030, -0.0980, 0), (0.0540, -0.1060, 0), (0.0715, -0.1290, 0), (0.0700, -0.1620, 0), (0.0480, -0.1920, 0)], 4)]
        m.tube(yol, [0.0070] * (len(yol) - 2) + [0.0066, 0.0060], "krom", sides=9, matrix=yer)
        m.ball(0.0096, (0, 0.0560, -0.1080), "seker", segments=12, matrix=yer)
        # Uçtaki pati: içe bakan yastıkları pembe
        uc = yer @ move(0, 0.0420, -0.2010) @ turn("X", 32)
        m.ball(1.0, (0, 0, 0), "sut", scale=(0.0165, 0.0140, 0.0175), segments=14, matrix=uc)
        patik(m, 0.0190, 0.0016, "seker", uc @ move(0, -0.0132, 0.0))
    m.hull_rings([(0.012, 0.0), (0.014, -0.046), (0.044, -0.070), (0.045, -0.092), (0.030, -0.116)], sides=12)


@item(malzeme="yumusak", katman="sabit")
def trambolin(m):
    """Minik trambolin: on yastıklı pastel kenar, gökkuşağı halkalı gergin yüz (z 0.22), pileli etek, pati ayaklar."""
    renkler = ("pelus_pembe", "pelus_sari", "pelus_nane", "pelus_mavi", "pelus_lila")
    big, a, b, orta, dilim = 0.4370, 0.0630, 0.0460, 0.1940, 10

    def yastik(lon, p):
        """Kenar yastığının yüzeyi; lon önden (-Y) ölçülen açı, p kesitteki açı (0 dış yan, 90 derece tepe)."""
        size = 0.83 + 0.17 * abs(math.sin(math.pi * (lon / TAM * dilim + 0.5))) ** 0.5
        r = big + a * size * math.cos(p)
        return Vector((r * math.sin(lon), -r * math.cos(lon), orta + b * size * math.sin(p)))
    ormek(m, lambda u, v: yastik(TAM * (u - 0.5 / dilim), TAM * v), dilim * 7, 14, lambda c, n: renkler[int((math.atan2(c.x, -c.y) / TAM + 0.5 / dilim) % 1.0 * dilim) % 5], sar_v=True, sar_u=True)
    # Gergin yüz: dıştan içe gökkuşağı
    halkalar = (0.3950, 0.3400, 0.2900, 0.2400, 0.1900, 0.1400)
    m.lathe([(r, 0.2200) for r in halkalar] + [(0, 0.2200)], lambda c, n: (renkler + ("pelus_beyaz",))[max(0, sum(math.hypot(c.x, c.y) < r for r in halkalar) - 1)], segments=60)
    patik(m, 0.170, 0.0014, "gul", move(0, -0.002, 0.2199) @ YUKARI)
    # Etek: pileli, ucu dalgalı
    rows = []
    for v in (0.0, 0.5, 1.0):
        row = []
        for k in range(240):
            u = TAM * k / 240
            r = 0.4600 + 0.0100 * v + 0.0055 * (0.3 + 0.7 * v) * math.cos(40 * u)
            row.append((r * math.cos(u), r * math.sin(u), 0.1700 - v * (0.1080 + 0.0160 * abs(math.cos(5 * u)))))
        rows.append(row)
    orme_acik(m, rows, "pelus_beyaz", sar_v=True)
    for k in range(6):
        yer, yari = turn("Z", 60 * k + 30), (0.0440, 0.0540, 0.0300)
        m.ball(1.0, (0, -0.4380, 0.0290), "pelus_pembe", scale=yari, segments=18, matrix=yer)
        for x, z in ((-0.0210, 0.0060), (0.0, 0.0100), (0.0210, 0.0060)):
            sar(m, lambda: kubbe(m, (0.0080, 0.0026, 0.0092), "gul", None, 12, 2, (x, 0, z)), kure_yuzu((0, -0.4380, 0.0290), yari, yer), 0.0003)

    def on_yastik(x, z):
        lon, p = x / (big + a), z / b
        out = Vector((math.cos(p) / a * math.sin(lon), -math.cos(p) / a * math.cos(lon), math.sin(p) / b)).normalized()
        return yastik(lon, p), out
    sar(m, lambda: surat(m, 0.130, move(0, 0, 0.0020), ifade="neseli", yanak="gul", parilti="pelus_beyaz"), on_yastik, 0.0004)

    m.hull_rings([(0.3850, 0.0), (0.3850, 0.2200)], sides=20)
    for k in range(10):
        points = []
        for lon in (math.radians(36 * k + d) for d in (-18, -6, 6, 18)):
            for r, z in ((0.3850, 0.0), (0.4700, 0.0), (0.4990, 0.1940), (0.4780, 0.2280), (0.4370, 0.2370), (0.3950, 0.2240)):
                points.append((r * math.cos(lon), r * math.sin(lon), z))
        m.hull(points)


def ust_yuz(profil):
    """Dönel biçimin bombeli tepesi: x sağa, z arkaya uzanır (önden bakan süsü dik görür); profil (r, z) noktalarıdır."""
    line = sorted((r, z) for r, z, *_ in profil)

    def yukseklik(r):
        i = next((k for k in range(1, len(line)) if line[k][0] >= r), len(line) - 1)
        t = min(max((r - line[i - 1][0]) / max(line[i][0] - line[i - 1][0], 1e-9), 0.0), 1.0)
        return line[i - 1][1] + (line[i][1] - line[i - 1][1]) * t

    def yuzey(x, z):
        r = math.hypot(x, z) or 1e-9
        slope = (yukseklik(r + 0.002) - yukseklik(max(r - 0.002, 0.0))) / 0.004
        return Vector((x, z, yukseklik(r))), Vector((-slope * x / r, -slope * z / r, 1.0)).normalized()
    return yuzey
