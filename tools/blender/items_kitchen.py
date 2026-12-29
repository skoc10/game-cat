"""Mutfak eşyaları ve mobilyaları. Baştaki yüzeye oturan süsleri items_hall da kullanır."""

import math
import random

import bmesh
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
from mathutils.interpolate import poly_3d_calc

from kawaii import YUKARI, birlesik_cizgi, bulut_cizgisi, cicek_cizgisi, cilek, kalp_cizgisi, kedi_cizgisi, sisir, yildiz_cizgisi, yuvarla
from registry import arc, item, move, ring, turn
from shapes import curve, rounded


# --- Yüzeye oturan süsler ve yumuşak biçimler ------------------------------------------------------------------

def kondur(m, ciz, matrix=None, gom=0.0004, uzak=0.5, kapali=False):
    """ciz(m) ile düz çizilen süsü eşyanın yüzeyine yapıştırır: havada kalmaz, içine gömülmez.

    Süs kendi ekseninde tarif edilir (önü -Y, arkası y = 0); matrix onu yüzeyin hizasına getirir. Her köşe ışınla yüzeye
    iner, kalınlığı yüzeye dik çıkar. gom süsün yüzeye gömülen payı, uzak ışının başladığı uzaklıktır. Görünmeyen sırtı
    silinir; kırılan eşyada kapali=True ile kalır (parçalar dolu olsun).
    """
    matrix = matrix or Matrix()
    tree = BVHTree.FromBMesh(m.bm)
    old_verts, old_faces = set(m.bm.verts), set(m.bm.faces)
    skin = [([vert.co.copy() for vert in face.verts], [vert.normal.copy() for vert in face.verts]) for face in m.bm.faces]
    ciz(m)
    way = (matrix.to_3x3() @ Vector((0, 1, 0))).normalized()
    backs = [] if kapali else [face for face in m.bm.faces if face not in old_faces and all(abs(vert.co.y) < 1e-7 for vert in face.verts)]
    bmesh.ops.delete(m.bm, geom=backs, context="FACES_ONLY")
    for vert in m.bm.verts:
        if vert in old_verts:
            continue
        x, y, z = vert.co
        spot, normal, index, _ = tree.ray_cast(matrix @ Vector((x, -uzak, z)), way)
        if spot is None:
            spot, normal, index, _ = tree.find_nearest(matrix @ Vector((x, 0, z)))
        corners, normals = skin[index]
        if all(near.dot(normal) > 0.75 for near in normals):
            # Yüz yüz kırılan değil, yumuşatılmış yüzey izlenir; yoksa ince çizgiler tırtıklanır
            normal = sum((near * share for near, share in zip(normals, poly_3d_calc(corners, spot))), Vector()).normalized()
        if normal.dot(way) > 0:
            normal = -normal
        vert.co = spot - normal * (y + gom)
    bmesh.ops.recalc_face_normals(m.bm, faces=[face for face in m.bm.faces if face not in old_faces])
    m.bm.normal_update()


def otur(m, matrix, uzak=0.5):
    """matrix'in baktığı yüzey noktasına, yüzeyin eğimine göre oturan eksen: düğme, fiyonk gibi biçimi bozulmayacak süsler için."""
    base = matrix.to_3x3()
    spot, normal, _, _ = BVHTree.FromBMesh(m.bm).ray_cast(matrix @ Vector((0, -uzak, 0)), (base @ Vector((0, 1, 0))).normalized())
    if normal.dot(base @ Vector((0, 1, 0))) > 0:
        normal = -normal
    side = normal.cross(base @ Vector((0, 0, 1))).normalized() * -1
    up = side.cross(-normal).normalized()
    return Matrix(((side.x, -normal.x, up.x, spot.x), (side.y, -normal.y, up.y, spot.y), (side.z, -normal.z, up.z, spot.z), (0, 0, 0, 1)))


def sikma(m, yol, r, paint, sides=7, yumusat=5):
    """Eşyanın üstüne sıkılmış krema çizgisi: (x, y) yolu tepeden yüzeye iner, inişi çıkışı yumuşatılır."""
    tree = BVHTree.FromBMesh(m.bm)
    high = [tree.ray_cast(Vector((x, y, 10.0)), Vector((0, 0, -1)))[0].z for x, y in yol]
    soft = []
    for i in range(len(high)):
        near = high[max(0, i - yumusat):i + yumusat + 1]
        soft.append(max(sum(near) / len(near), high[i] - r * 0.4))
    m.tube([(x, y, z + r * 0.15) for (x, y), z in zip(yol, soft)], [r * 0.6] + [r] * (len(yol) - 2) + [r * 0.6], paint, sides=sides)


def bagla(m):
    """Süsleri gövdeye gizli birer köprü yüzle bağlar: eşya kırılınca gözler, kulaklar saçılmaz, oturdukları parçayla düşer."""
    left, islands = set(m.bm.faces), []
    while left:
        stack, island = [next(iter(left))], set()
        while stack:
            face = stack.pop()
            if face not in island:
                island.add(face)
                stack += [near for edge in face.edges for near in edge.link_faces if near not in island]
        left -= island
        islands.append(sorted(island, key=lambda face: face.index))
    islands.sort(key=lambda island: (-sum(face.calc_area() for face in island), island[0].index))
    body, used = islands[0], set()
    for island in islands[1:]:
        tree = BVHTree.FromPolygons([vert.co for face in body for vert in face.verts], tile([len(face.verts) for face in body]))
        depth = {}
        for vert in {v for face in island for v in face.verts}:
            spot, normal, _, _ = tree.find_nearest(vert.co)
            depth[vert] = (spot - vert.co).dot(normal)
        edges = sorted({edge for face in island for edge in face.edges}, key=lambda edge: (-min(depth[v] for v in edge.verts), *edge.verts[0].co))
        hidden, ends = [edge for edge in edges if min(depth[v] for v in edge.verts) > 0], edges[:1]
        while hidden and len(ends) < 4:
            ends.append(max(hidden, key=lambda edge: min((edge.verts[0].co - end.verts[0].co).length for end in ends)))
            hidden.remove(ends[-1])
        for edge in ends:
            middle = (edge.verts[0].co + edge.verts[1].co) / 2
            face = body[tree.find_nearest(middle)[2]]
            near = [e for e in face.edges if not used & set(e.verts)] or list(face.edges)
            to = min(near, key=lambda e: ((e.verts[0].co + e.verts[1].co) / 2 - middle).length)
            (a, b), (c, d) = edge.verts, to.verts
            if (a.co - c.co).length + (b.co - d.co).length > (a.co - d.co).length + (b.co - c.co).length:
                c, d = d, c
            if m.bm.faces.get((a, b, d, c)):
                continue
            bridge = m.bm.faces.new((a, b, d, c))
            bridge.material_index, bridge.smooth = face.material_index, True
            used |= {c, d}
        body = body + island
    m.bm.normal_update()


def tile(counts):
    """Art arda duran köşelerden yüz sıraları: [3, 4] -> [[0, 1, 2], [3, 4, 5, 6]]"""
    made, at = [], 0
    for count in counts:
        made.append(list(range(at, at + count)))
        at += count
    return made


def mercek(m, a, b, kalin, paint, matrix=None, n=18, kat=3):
    """Arkası düz, önü bombeli oval: göz, yanak, benek. a ve b yarı en ile yarı boydur. Kenarı önce dik çıkar: kavisli yüzeyde çizgisi temiz kalır. kat=0 en azı."""
    rings, steps = [], [(1.0, 0.0), (0.80, 1.0)] if kat == 0 else [(1.0, 0.0)] + [(math.cos(t), 0.28 + 0.72 * math.sin(t)) for t in (math.pi / 2 * k / (kat + 0.6) for k in range(kat + 1))]
    for share, high in steps:
        rings.append([m.bm.verts.new((a * share * math.cos(u), -kalin * high, b * share * math.sin(u))) for u in (2 * math.pi * s / n for s in range(n))])
    m._finish(m._stitch(rings, n) + [m.bm.faces.new(rings[0]), m.bm.faces.new(rings[-1])], paint, matrix)


def boncuk(m, r, boy, paint, matrix=None, n=10):
    """Tabanı düz yarım inci: krema dizileri ve puantiyeler için küçük toptan ucuzdur."""
    rings = [[m.bm.verts.new((r * math.cos(t) * math.cos(a), r * math.cos(t) * math.sin(a), boy * math.sin(t))) for a in (2 * math.pi * k / n for k in range(n))] for t in (0, math.pi / 6, math.pi / 3)]
    m._finish(m._stitch(rings + [[m.bm.verts.new((0, 0, boy))]], n) + [m.bm.faces.new(rings[0])], paint, matrix)


def oval_cizgisi(a, b, n=32):
    return [(a * math.cos(u), b * math.sin(u)) for u in (2 * math.pi * k / n for k in range(n))]


def surat(m, en, ifade="mutlu", matrix=None, agiz=0.0, kabarik=1.0, goz="goz_siyah", yanak="yanak", biyik=False, n=20):
    """kawaii.yuz'ün az üçgenli eşi, oranları aynıdır. Fazladan ifadeleri: kizgin, eksi, kahkaha. agiz, ağzı kaydırır (en'in katı); None ağızsızdır. n büyük yüzlerde artar."""
    base, deep, line = matrix or Matrix(), en * 0.030 * kabarik, en * 0.0165

    def at(x, z, y=0.0):
        return base @ move(x, y, z)
    for s in (-1, 1):
        x, z = s * en * 0.262, en * 0.055
        if ifade == "uykulu" or ifade == "kirpan" and s > 0:
            m.tube([(en * 0.082 * math.cos(a), -deep * 0.45, -en * 0.070 * math.sin(a)) for a in (math.pi * k / 7 for k in range(8))], line * 1.1, goz, sides=6, matrix=at(x, z + en * 0.02))
        elif ifade == "eksi":
            m.tube([(s * en * u, -deep * 0.45, en * v) for u, v in ((0.085, 0.066), (0.030, 0.034), (-0.052, 0.0), (0.030, -0.034), (0.085, -0.066))], line * 1.1, goz, sides=6, matrix=at(x, z))
        elif ifade == "asik":
            kalpcik(m, en * 0.235, deep, "cilek", at(x, z))
        else:
            mercek(m, en * 0.076, en * 0.100, deep, goz, at(x, z), n=n)
            mercek(m, en * 0.031, en * 0.036, deep * 0.42, "beyaz", at(x - en * 0.022, z + en * 0.038, -deep * 0.72), n=12, kat=0)
            mercek(m, en * 0.015, en * 0.016, deep * 0.36, "beyaz", at(x + en * 0.028, z - en * 0.040, -deep * 0.72), n=8, kat=0)
            if ifade == "kizgin":
                m.tube([(s * en * 0.105, -deep * 0.5, en * 0.175), (s * en * 0.010, -deep * 0.5, en * 0.146), (-s * en * 0.085, -deep * 0.5, en * 0.092)], [line, line * 1.35, line * 1.1], goz, sides=6, matrix=at(x, z))
        mercek(m, en * 0.082, en * 0.052, deep * 0.55, yanak, at(s * en * 0.418, -en * 0.080), n=14, kat=2)
        for lift, lean in ((-0.045, 0.030), (-0.120, -0.022)) if biyik else ():
            m.tube([(s * en * (0.535 + 0.045 * k), -deep * 0.4, en * (lift + lean * k / 2)) for k in range(5)], [line * 0.75, line * 0.75, line * 0.72, line * 0.62, line * 0.4], goz, sides=5, matrix=base)
    if agiz is None:
        return
    low = en * (agiz - 0.055)
    if ifade in ("mutlu", "uykulu", "kirpan"):
        for s in (-1, 1):
            m.tube([(s * en * 0.046 - en * 0.046 * math.cos(a), -deep * 0.45, -en * 0.042 * math.sin(a)) for a in (math.pi * k / 6 for k in range(7))], line, goz, sides=6, matrix=at(0, low))
    elif ifade == "saskin":
        mercek(m, en * 0.034, en * 0.044, deep * 0.8, goz, at(0, low - en * 0.03), n=14, kat=2)
    elif ifade == "kizgin":
        m.tube([(-en * 0.062 * math.cos(a), -deep * 0.45, en * 0.050 * math.sin(a)) for a in (math.pi * k / 7 for k in range(8))], line, goz, sides=6, matrix=at(0, low - en * 0.065))
    elif ifade == "eksi":
        m.tube([(en * 0.11 * (k / 10 - 0.5) * 2, -deep * 0.45, en * 0.020 * math.sin(k * 1.55)) for k in range(11)], line, goz, sides=6, matrix=at(0, low - en * 0.045))
    elif ifade == "kahkaha":
        lip = [(en * 0.095 * math.cos(a), en * (0.012 if math.sin(a) > 0 else 0.115) * math.sin(a)) for a in (2 * math.pi * k / 22 for k in range(22))]
        sisir(m, lip, deep * 0.75, goz, at(0, low + en * 0.012), kat=2, daralma=0.25)
        mercek(m, en * 0.048, en * 0.030, deep * 0.30, yanak, at(0, low - en * 0.066, -deep * 0.66), n=12, kat=1)
    else:
        m.tube([(-en * 0.080 * math.cos(a), -deep * 0.45, -en * 0.072 * math.sin(a)) for a in (math.pi * k / 8 for k in range(9))], line, goz, sides=6, matrix=at(0, low + en * 0.01))


def yuz_kondur(m, en, matrix=None, ifade="mutlu", uzak=0.5, gom=0.0004, kapali=False, **ek):
    """Yüzü eşyanın yüzeyine sarar; matrix iki gözün arasını gösterir."""
    kondur(m, lambda g: surat(g, en, ifade, **ek), matrix, gom, uzak, kapali)


def kalpcik(m, en, kalin, paint, matrix=None, nokta=26):
    """Az üçgenli küçük kalp."""
    sisir(m, kalp_cizgisi(en, nokta), kalin, paint, matrix, kat=2, daralma=0.40)


def kabart(m, cizgi, kalin, paint, matrix=None, pah=0.12, kat=2, ic=2, orta=None):
    """Geniş kabartma: kenarı yuvarlak, yüzü ortasına kadar örülü; kondur ile yuvarlak yüzeye sarılınca ortası gömülmez."""
    cx, cy = orta or (sum(p[0] for p in cizgi) / len(cizgi), sum(p[1] for p in cizgi) / len(cizgi))
    shares = [(1 - pah * (1 - math.cos(a)), kalin * math.sin(a)) for a in (math.pi / 2 * k / kat for k in range(kat + 1))]
    shares += [((1 - pah) * (1 - k / (ic + 1)), kalin) for k in range(1, ic + 1)]
    rings = [[m.bm.verts.new((cx + (x - cx) * share, -high, cy + (y - cy) * share)) for x, y in cizgi] for share, high in shares] + [[m.bm.verts.new((cx, -kalin, cy))]]
    m._finish(m._stitch(rings, len(cizgi)) + [m.bm.faces.new(rings[0])], paint, matrix)


def tombul(m, cizgi, kalin, paint, matrix=None, kat=3, daralma=0.40, orta=None):
    """Bir dış hattın iki yüzü de bombeli hâli: tutaç kalbi, yıldız, kurabiye. Kalınlığı y = 0'ın iki yanına bölünür."""
    cx, cy = orta or (sum(p[0] for p in cizgi) / len(cizgi), sum(p[1] for p in cizgi) / len(cizgi))
    rings = []
    for k in range(-kat, kat + 1):
        a = math.pi / 2 * k / kat
        share, high = 1 - daralma * (1 - math.cos(a)), kalin / 2 * math.sin(a)
        rings.append([m.bm.verts.new((cx + (x - cx) * share, -high, cy + (y - cy) * share)) for x, y in cizgi])
    m._finish(m._stitch(rings, len(cizgi)) + [m.bm.faces.new(rings[0]), m.bm.faces.new(rings[-1])], paint, matrix)


def paticik(m, en, kalin, paint, matrix=None):
    """Az üçgenli küçük pati izi."""
    r, base = en / 2, matrix or Matrix()
    sisir(m, birlesik_cizgi([(0, -r * 0.18, r * 0.40), (-r * 0.30, -r * 0.46, r * 0.30), (r * 0.30, -r * 0.46, r * 0.30)], 24, (0, -r * 0.3)), kalin, paint, matrix, kat=2, daralma=0.35)
    for x, z, lean in ((-0.72, 0.12, 24), (-0.26, 0.56, 8), (0.26, 0.56, -8), (0.72, 0.12, -24)):
        mercek(m, r * 0.20, r * 0.27, kalin * 0.95, paint, base @ move(x * r, 0, z * r) @ turn("Y", -lean), n=12, kat=2)


def fiyonkcuk(m, en, paint, matrix=None, kuyruk=True, dugum=None):
    """Az üçgenli küçük fiyonk."""
    r = en / 2
    for s in (-1, 1):
        loop = [(0.0, 0.0), (0.32, 0.32), (0.80, 0.48), (1.04, 0.24), (1.04, -0.24), (0.80, -0.46), (0.32, -0.30)]
        sisir(m, yuvarla([(s * x * r, y * r) for x, y in loop][::s], 0.42, 2), r * 0.36, paint, matrix, kat=2, daralma=0.42)
        if kuyruk:
            tail = [(s * 0.02, -0.05), (s * 0.42, -0.90), (s * 0.60, -0.74), (s * 0.80, -0.78), (s * 0.26, 0.02)]
            sisir(m, yuvarla([(x * r, y * r) for x, y in tail][::-s], 0.18, 1), r * 0.15, paint, matrix, kat=1, daralma=0.12)
    mercek(m, r * 0.23, r * 0.26, r * 0.44, dugum or paint, matrix, n=12, kat=2)


def sar(m, ciz, yaricap, matrix=None):
    """Düz çizilen süsü dikey bir silindire sarar (altında yüzeyi olmayan etiketler için); y = 0 silindirin yüzüdür."""
    old = set(m.bm.verts)
    ciz(m)
    for vert in m.bm.verts:
        if vert not in old:
            a, r = vert.co.x / yaricap, yaricap - vert.co.y
            spot = Vector((r * math.sin(a), -r * math.cos(a), vert.co.z))
            vert.co = matrix @ spot if matrix else spot
    m.bm.normal_update()


def kulakcik(m, en, boy, dis, ic, matrix=None, tur="kedi", n=16):
    """kawaii.kulak'ın az üçgenli eşi: dibinin ortası başlangıç noktası, ucu yukarıda. tur: kedi, ayi, tavsan."""
    base = matrix or Matrix()
    if tur == "ayi":
        m.loft([(en * a, en * b, boy * z) for a, b, z in ((0.36, 0.16, 0.0), (0.49, 0.22, 0.28), (0.50, 0.24, 0.50), (0.42, 0.21, 0.76), (0.24, 0.13, 0.94), (0, 0, 1.0))], dis, segments=n, matrix=matrix)
        mercek(m, en * 0.30, boy * 0.30, en * 0.10, ic, base @ move(0, -en * 0.195, boy * 0.47), n=n, kat=2)
        return
    if tur == "kedi":
        outer = [(0.50, 0.28, 0.00), (0.485, 0.275, 0.18), (0.42, 0.25, 0.42), (0.31, 0.21, 0.66), (0.17, 0.16, 0.87), (0.07, 0.10, 0.97), (0, 0, 1.0)]
        inner = [(0.33, 0.215, 0.06), (0.31, 0.205, 0.22), (0.25, 0.175, 0.44), (0.16, 0.13, 0.64), (0.07, 0.085, 0.77), (0, 0, 0.81)]
        lean = move(0, -en * 0.17, 0) @ turn("X", -7)
    else:
        outer = [(0.30, 0.20, 0.0), (0.40, 0.24, 0.18), (0.50, 0.28, 0.46), (0.48, 0.27, 0.70), (0.34, 0.216, 0.90), (0.16, 0.144, 0.985), (0, 0, 1.0)]
        inner = [(0.12, 0.088, 0.08), (0.24, 0.127, 0.24), (0.32, 0.152, 0.48), (0.29, 0.143, 0.68), (0.16, 0.10, 0.85), (0, 0, 0.91)]
        lean = move(0, -en * 0.16, 0)
    m.loft([(en * a, en * b, boy * z) for a, b, z in outer], dis, power=2.2, segments=n, matrix=matrix)
    m.loft([(en * a, en * b, boy * z) for a, b, z in inner], ic, power=2.2, segments=n - 4, matrix=base @ lean)


def kulakciklar(m, en, boy, aralik, dis, ic, matrix=None, tur="kedi", yatik=14, n=16):
    """Karşılıklı iki küçük kulak; aralik ortaları arasındaki uzaklık, yatik dışa açılma (derece)."""
    for s in (-1, 1):
        kulakcik(m, en, boy, dis, ic, (matrix or Matrix()) @ move(s * aralik / 2, 0, 0) @ turn("Y", s * yatik), tur, n)


def govde(m, halkalar, paint, power=2.2, segments=32, matrix=None, adim=2, acik=False):
    """loft'un uzun kesitlere uygun eşi: halkaların arası eğriyle dolar, noktalar ayakkabı burnu gibi sivri uçlarda sıklaşır. acik=True ağzını kapatmaz."""
    rows = curve([(*row, 0.0, 0.0)[:5] for row in halkalar], adim)
    stretch, rings = math.sqrt(max(row[1] for row in rows) / max(row[0] for row in rows)), []
    for a, b, z, x, y in rows:
        if a < 1e-4 or b < 1e-4:
            rings.append([m.bm.verts.new((x, y, z))])
            continue
        ring = []
        for u in (2 * math.pi * s / segments for s in range(segments)):
            t = math.atan2(stretch * math.sin(u), math.cos(u))
            c, d = math.cos(t), math.sin(t)
            size = (abs(c) ** power + abs(d) ** power) ** (-1 / power)
            ring.append(m.bm.verts.new((x + a * c * size, y + b * d * size, z)))
        rings.append(ring)
    m._finish(m._stitch(rings, segments) + [m.bm.faces.new(ring) for ring in (rings[0], rings[-1])[:1 if acik else 2] if len(ring) > 2], paint, matrix)


def cevir(m, outline, paint, segments=36, matrix=None, bicim=None, adim=2):
    """lathe gibi çevirir ama köşeleri az üçgenle yuvarlar; bicim(açı, r, z) her noktayı kaydırabilir: taç yaprak, dalgalı etek, süt ağzı."""
    rings = []
    for r, z in rounded(outline, adim):
        if r < 1e-5:
            rings.append([m.bm.verts.new((0, 0, z))])
            continue
        spots = [(a, *(bicim(a, r, z) if bicim else (r, z))) for a in (2 * math.pi * s / segments for s in range(segments))]
        rings.append([m.bm.verts.new((q * math.cos(a), q * math.sin(a), h)) for a, q, h in spots])
    m._finish(m._stitch(rings, segments), paint, matrix)


def kap(side, wall, adim=3, foot=0.0025):
    """shapes.vessel'in az üçgenli eşi: kalın cidarlı kap; side alttan ağza dış eğri."""
    outer = curve(side, adim)
    inner = []
    for i, (r, z) in enumerate(outer):
        ahead = Vector(outer[min(i + 1, len(outer) - 1)]) - Vector(outer[max(i - 1, 0)])
        away = Vector((-ahead.y, ahead.x)).normalized() * wall
        if z + away.y > wall * 1.6:
            inner.append((r + away.x, z + away.y))
    lip, inside = Vector(outer[-1]), Vector(inner[-1])
    top = (lip + inside) / 2 + (lip - Vector(outer[-2])).normalized() * wall * 0.5
    return [(0, foot), (outer[0][0] - 0.006, foot), (outer[0][0] - 0.003, 0)] + outer + [tuple(top)] + inner[::-1] + [(inner[0][0] * 0.6, wall * 1.3), (0, wall * 1.2)]


def damla(u, uc):
    """Bir damlanın boyu: u 0..1 damlanın eni boyunca, sonuç 0 (iki yan) ile 1 (yuvarlak uç) arası. uc, ucun yarıçapının boya oranı."""
    w, uc = abs(2 * (u % 1.0) - 1), min(uc, 0.85)
    if w < 0.62:
        return 1 - uc + uc * math.sqrt(1 - (w / 0.62) ** 2)
    t = min(1.0, (w - 0.62) / 0.36)
    return (1 - uc) * (1 - t * t * (3 - 2 * t))


def akinti(m, side, ust, boylar, paint, kalin=0.0012, az=0.25, adim=12, matrix=None):
    """Yan yüzden aşağı akan krema: side alttan üste (r, z) dış çizgisi, boylar her damlanın ust'ten aşağı boyu, az aradaki boyun payı."""
    def radius(z):
        for (r0, z0), (r1, z1) in zip(side, side[1:]):
            if z0 <= z <= z1:
                return r0 + (r1 - r0) * (z - z0) / max(z1 - z0, 1e-9)
        return side[0][0] if z < side[0][1] else side[-1][0]
    count, rows = len(boylar) * adim, []
    for share, out in ((0.0, -0.3), (0.02, 1.0), (0.45, 1.0), (0.82, 1.0), (0.95, 0.72), (1.0, -0.3)):
        row = []
        for k in range(count):
            a, low = 2 * math.pi * k / count, az * min(boylar)
            long = boylar[k // adim] - low
            long = low + long * damla(k / adim, 0.31 * 2 * math.pi * radius(ust) / len(boylar) / long)
            z = ust - long * share
            r = radius(z) + kalin * out
            row.append(m.bm.verts.new((r * math.cos(a), r * math.sin(a), z)))
        rows.append(row)
    m._finish(m._stitch(rows, count), paint, matrix)


def yaprak_cizgisi(en, boy, n=9):
    """Sivri uçlu yaprak; sapı (0, 0), ucu (0, boy)."""
    side = [(en / 2 * math.sin(math.pi * t ** 0.82) ** 0.9, boy * t) for t in (k / n for k in range(1, n))]
    return [(0, 0)] + side + [(0, boy)] + [(-x, y) for x, y in side[::-1]]


def damlali(w, ust, boylar, az=0.35, adim=12):
    """Alt kenarından damlalar sarkan düz şerit hattı; üst kenarı ust, damlalar y = 0'dan aşağı."""
    step, low, line = w / len(boylar), az * min(boylar), [(w / 2, ust), (-w / 2, ust)]
    for k in range(len(boylar) * adim + 1):
        long = boylar[min(k // adim, len(boylar) - 1)] - low
        line.append((-w / 2 + step * k / adim, -low - long * damla(k / adim, 0.31 * step / long)))
    return line


def duzle(m, old):
    """Eklenen yüzlerden eksene dik, düz olanları düz gölgeler; yoksa yuvarlak kenar geniş yüzeyi de eğri gösterir."""
    for face in m.bm.faces:
        if face not in old:
            face.smooth = max(abs(c) for c in face.normal) < 0.9999


def kutu_cizgisi(w, h, r, adim=4):
    """Köşeleri yuvarlak dikdörtgen."""
    r = min(r, w / 2 - 1e-5, h / 2 - 1e-5)
    return [(x * (w / 2 - r) + r * math.cos(a), y * (h / 2 - r) + r * math.sin(a))
            for x, y, start in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)) for a in (math.radians(start + 90 * k / adim) for k in range(adim + 1))]


def yastik(m, w, h, kalin, paint, matrix=None, r=0.03, pah=0.014, kat=3, adim=4, bombe=0.0):
    """Öne bakan şişkin levha: dolap kapağı, çekmece, düğme. Kenarı pah kadar içeri kıvrılır, ortası bombe kadar kabarır."""
    def outline(inset, high):
        return [m.bm.verts.new((x, -high, z)) for x, z in kutu_cizgisi(w - 2 * inset, h - 2 * inset, max(r - inset, 0.0005), adim)]
    rings = [outline(pah * (1 - math.cos(a)), kalin * math.sin(a)) for a in (math.pi / 2 * k / kat for k in range(kat + 1))]
    if bombe:
        deep = min(w, h) / 2 - pah
        rings += [outline(pah + deep * t, kalin + bombe * math.sin(math.pi / 2 * t / 0.8)) for t in (0.25, 0.55, 0.8)]
    count = len(rings[0])
    m._finish(m._stitch(rings, count) + [m.bm.faces.new(rings[0]), m.bm.faces.new(rings[-1])], paint, matrix)


def minder(m, w, d, boy, paint, matrix=None, r=0.05, sis=0.020, adim=5):
    """Yatık şişkin minder: tabanı z = 0'da, dört köşesi yuvarlak, üstü hafif bombeli."""
    rows = [(0.90, 0.0), (0.35, 0.10), (0.0, 0.34), (0.0, 0.54), (0.35, 0.78), (1.0, 0.92), (2.2, 0.985)]
    rings = [[m.bm.verts.new((x, y, boy * z)) for x, y in kutu_cizgisi(w - 2 * sis * inset, d - 2 * sis * inset, max(r - sis * inset, 0.004), adim)] for inset, z in rows]
    m._finish(m._stitch(rings + [[m.bm.verts.new((0, 0, boy))]], len(rings[0])) + [m.bm.faces.new(rings[0])], paint, matrix)


def plaka(m, cizgi, alt, ust, paint, matrix=None, pah=0.003, kat=2):
    """prism'in çok noktalı hatlar için az üçgenli eşi: (x, y) hattı alt ile ust arasında levha olur, iki kenarı yuvarlanır."""
    count, rows = len(cizgi), []
    out = []
    for i in range(count):
        (x0, y0), (x1, y1) = cizgi[i - 1], cizgi[(i + 1) % count]
        size = math.hypot(x1 - x0, y1 - y0) or 1.0
        out.append(((y1 - y0) / size, -(x1 - x0) / size))
    if sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(cizgi, cizgi[1:] + cizgi[:1])) < 0:
        out = [(-x, -y) for x, y in out]
    steps = [math.pi / 2 * k / kat for k in range(kat + 1)]
    for inset, z in [(pah * (1 - math.sin(a)), alt + pah * (1 - math.cos(a))) for a in steps] + [(pah * (1 - math.cos(a)), ust - pah * (1 - math.sin(a))) for a in steps]:
        rows.append([m.bm.verts.new((x - nx * inset, y - ny * inset, z)) for (x, y), (nx, ny) in zip(cizgi, out)])
    caps = [m.bm.faces.new(rows[0]), m.bm.faces.new(rows[-1])]
    m._finish(m._stitch(rows, count) + caps, paint, matrix)
    for cap in caps:
        cap.smooth = False


def isin(cizgi, a, orta=(0.0, 0.0)):
    """orta'dan a açısıyla çıkan ışının kapalı hattı kestiği en uzak nokta."""
    dx, dy, far = math.cos(a), math.sin(a), 0.0
    for (x0, y0), (x1, y1) in zip(cizgi, list(cizgi[1:]) + [cizgi[0]]):
        ex, ey, px, py = x1 - x0, y1 - y0, x0 - orta[0], y0 - orta[1]
        cross = dx * ey - dy * ex
        if abs(cross) > 1e-12 and -1e-9 <= (px * dy - py * dx) / cross <= 1 + 1e-9:
            far = max(far, (px * ey - py * ex) / cross)
    return orta[0] + far * dx, orta[1] + far * dy


def delikli(m, dis, delik, kalin, paint, matrix=None, orta=(0.0, 0.0), nokta=48, pah=0.004):
    """Ortası delik levha (kapı, yan tahta): dis ve delik (x, z) hatlarıdır, kalınlığı y = 0'ın iki yanına bölünür. dis'in köşeleri korunur."""
    angles = sorted({round(2 * math.pi * k / nokta, 6) for k in range(nokta)} | {round(math.atan2(y - orta[1], x - orta[0]) % (2 * math.pi), 6) for x, y in dis})
    angles = [a for i, a in enumerate(angles) if a - angles[i - 1] > 0.004 or i == 0]
    outer, inner, half = [isin(dis, a, orta) for a in angles], [isin(delik, a, orta) for a in angles], kalin / 2

    def row(line, grow, y):
        return [m.bm.verts.new((orta[0] + (px - orta[0]) * (1 + grow / math.dist((px, py), orta)), y, orta[1] + (py - orta[1]) * (1 + grow / math.dist((px, py), orta)))) for px, py in line]
    rows = [row(inner, pah, -half), row(outer, -pah, -half), row(outer, 0, pah - half), row(outer, 0, half - pah), row(outer, -pah, half), row(inner, pah, half), row(inner, 0, half - pah), row(inner, 0, pah - half)]
    old = set(m.bm.faces)
    m._finish(m._stitch(rows + [rows[0]], len(angles)), paint, matrix)
    for face in m.bm.faces:
        if face not in old and max(abs(c) for c in face.normal) > 0.9999:
            face.smooth = False


def tarak(m, w, derin, kalin, paint, matrix=None, adet=10, sirt=0.35, kenar=0.0015, adim=6):
    """Alt kenarı taraklı şerit; üst kenarı z = 0, önü -Y. sirt düz kalan üst payın derine oranıdır."""
    flat, step = derin * sirt, w / adet
    line = [(w / 2, 0.0), (-w / 2, 0.0)]
    for k in range(adet):
        line += [(-w / 2 + step * (k + 0.5 - 0.5 * math.cos(math.pi * t / adim)), -flat - (derin - flat) * math.sin(math.pi * t / adim)) for t in range(0 if k == 0 else 1, adim + 1)]
    plaka(m, line, 0.0, kalin, paint, (matrix or Matrix()) @ turn("X", 90), pah=kenar, kat=1)


def spot_at(path, i):
    return tuple(path[i])


def aim(path, i):
    """Yolun i. noktasındaki yöne bakan dönme: z ekseni yolun gidişine çevrilir."""
    ahead = Vector(path[i]) - Vector(path[i - 1]) if i else Vector(path[1]) - Vector(path[0])
    return ahead.to_track_quat("Z", "Y").to_matrix().to_4x4()


# --- Kap kacak ------------------------------------------------------------------

ASILI = turn("Z", -90) @ YUKARI
"""Askıdayken odaya bakan yüz: süsün yukarısı +X, önü +Z olur."""


@item(kutle=0.55, malzeme="metal", tasinir=True)
def tava(m):
    """Tabanında pati kabartması olan emaye tava; sapının ucundaki kalpten asılır."""
    cevir(m, [(0, 0.004), (0.072, 0.004), (0.079, 0, 0.005), (0.094, 0.004, 0.012), (0.1130, 0.036, 0.010), (0.1160, 0.0400, 0.002), (0.1130, 0.0428, 0.002), (0.1090, 0.0385, 0.004), (0.0890, 0.0095, 0.012), (0, 0.0075)],
            lambda c, n: "demir" if c.z < 0.0375 and (n.x * c.x + n.y * c.y < 0 or n.z > 0.5) and c.z > 0.005 else "seker", 44)
    paticik(m, 0.105, 0.0024, "pembe", move(0, 0, 0.0074) @ ASILI)
    m.tube(curve([(0.1165, 0, 0.0355), (0.146, 0, 0.0445), (0.203, 0, 0.0515), (0.262, 0, 0.0545)], 4), [0.0085, 0.0088, 0.0094, 0.0102, 0.0112, 0.0122, 0.0132, 0.0140, 0.0146, 0.0149, 0.0148, 0.0140, 0.0085], "ahsap_acik", sides=16, flat=0.68, wide=(0, 1, 0))
    m.tube([(0.1130, 0, 0.0345), (0.1215, 0, 0.0374), (0.1310, 0, 0.0404)], 0.0106, "pirinc", sides=16, flat=0.80, wide=(0, 1, 0))
    m.tube([(0.2745 + y, x, 0.0545) for x, y in kalp_cizgisi(0.034, 26)], 0.0034, "pirinc", sides=8, closed=True)
    m.hull_rings([(0.088, 0), (0.116, 0.040)])
    m.hull_box((0.19, 0.022, 0.018), (0.20, 0, 0.050))


@item(kutle=0.85, malzeme="metal")
def tencere(m):
    """Kenarından süt taşan tombul tencere; kulpları kalp."""
    side = [(0.074, 0), (0.088, 0.004), (0.0975, 0.022), (0.1010, 0.052), (0.0995, 0.084), (0.0945, 0.108)]
    cevir(m, kap(side, 0.0035), lambda c, n: "emaye" if n.x * c.x + n.y * c.y < 0 or n.z > 0.6 else "renkli", 40)
    cevir(m, [(0.0900, 0.1045), (0.0955, 0.1025, 0.002), (0.0995, 0.1080, 0.004), (0.0950, 0.1135, 0.004), (0.0895, 0.1090, 0.003)], "emaye", 40)
    akinti(m, curve(side), 0.1060, [0.034, 0.052, 0.030, 0.044, 0.034, 0.060, 0.032, 0.048, 0.036, 0.054], "emaye", kalin=0.0016, az=0.55)
    for s in (-1, 1):
        m.tube([(s * max(0.1000, 0.1160 + y), x, 0.0910) for x, y in kalp_cizgisi(0.064, 28)], 0.0052, "pirinc", sides=8, closed=True)
    m.hull_rings([(0.088, 0), (0.100, 0.014), (0.100, 0.112)])
    m.hull_box((0.262, 0.056, 0.014), (0, 0, 0.091))


@item(kutle=0.25, malzeme="metal", tasinir=True)
def kapak(m):
    """Kedi yüzlü tencere kapağı: tutacağı burnu. Askıda kulakları yukarı bakar."""
    cevir(m, [(0, 0.003), (0.092, 0.003), (0.0970, 0, 0.001), (0.1035, 0.0045, 0.0030), (0.0985, 0.0118), (0.0900, 0.0172), (0.0760, 0.0232), (0.0560, 0.0283), (0.0300, 0.0315), (0, 0.0325)],
          lambda c, n: "beyaz" if c.z < 0.0080 else "renkli", 44)
    kondur(m, lambda g: surat(g, 0.130, agiz=-0.185, kabarik=0.62, biyik=True), move(0.008, 0, 0) @ ASILI)
    cevir(m, [(0, 0.030), (0.0090, 0.030), (0.0080, 0.0375), (0.0130, 0.0425), (0, 0.0430)], "renkli", 16)
    tombul(m, kalp_cizgisi(0.040, 30), 0.0175, "yanak", move(0, 0, 0.0490) @ ASILI)
    kulakciklar(m, 0.054, 0.048, 0.108, "renkli", "beyaz", move(0.076, 0, 0.0160) @ ASILI, yatik=20)
    m.tube([(0.1035 + 0.0085 * math.cos(a), 0.0085 * math.sin(a), 0.0075) for a in (2 * math.pi * k / 16 for k in range(16))], 0.0023, "beyaz", sides=8, closed=True)
    m.hull_rings([(0.098, 0), (0.103, 0.004), (0.030, 0.031)])
    m.hull_rings([(0.012, 0.030), (0.018, 0.057)], sides=10)


@item(kutle=0.75, malzeme="metal")
def caydanlik(m):
    """Oturan kedi biçimli çaydanlık: emziği kaldırdığı patisi, kapağının tutacağı kalp."""
    m.lathe([(0, 0.003), (0.064, 0.003)] + curve([(0.070, 0), (0.0835, 0.010), (0.0925, 0.032), (0.0945, 0.056), (0.0870, 0.084), (0.0690, 0.107), (0.0430, 0.1200)], 3), "renkli", segments=40)
    cevir(m, [(0.0405, 0.1175), (0.0460, 0.1190), (0.0455, 0.1235), (0.0380, 0.1315), (0.0240, 0.1390), (0.0100, 0.1430), (0, 0.1440)], "beyaz", 32)
    tombul(m, kalp_cizgisi(0.034, 28), 0.0165, "yanak", move(0, 0, 0.1545))
    yuz_kondur(m, 0.094, move(0, 0, 0.066), biyik=True)
    for s in (-1, 1):
        m.ball(1.0, (s * 0.032, -0.074, 0.0135), "beyaz", scale=(0.0195, 0.0210, 0.0132), segments=14)
    kulakciklar(m, 0.052, 0.050, 0.098, "renkli", "beyaz", move(0, -0.030, 0.0965), yatik=20)
    spout = curve([(0.074, 0, 0.040), (0.108, 0, 0.056), (0.127, 0, 0.092), (0.1445, 0, 0.1145)], 4)
    m.tube(spout, [0.0245 - 0.0130 * k / 12 for k in range(13)], "renkli", sides=16)
    tip = move(*spot_at(spout, -1)) @ aim(spout, -1)
    cevir(m, [(0, -0.004), (0.0105, -0.004), (0.0148, -0.001, 0.003), (0.0142, 0.0045, 0.003), (0.0095, 0.0050), (0.0085, 0.0010), (0, 0.0010)], lambda c, n: "goz_siyah" if (c - Vector(spout[-1])).length < 0.0062 else "beyaz", 16, tip)
    tail = curve([(-0.070, 0.020, 0.030), (-0.100, 0.018, 0.036), (-0.1135, 0.010, 0.062), (-0.1050, 0.004, 0.086), (-0.1120, 0, 0.108)], 4)
    m.tube(tail, [0.0090] * 13 + [0.0092, 0.0090, 0.0078, 0.0040], lambda c, n: "beyaz" if c.z > 0.092 else "renkli", sides=12)
    m.tube(arc(0.0655, -10, 190, 18, (0, 0.004, 0.118)), [0.0066] * 3 + [0.0070, 0.0078, 0.0086, 0.0090, 0.0092, 0.0092, 0.0092, 0.0092, 0.0092, 0.0090, 0.0086, 0.0078, 0.0070] + [0.0066] * 3, "ahsap_acik", sides=12)
    m.hull_rings([(0.075, 0), (0.094, 0.050), (0.070, 0.108), (0.034, 0.136)])
    m.hull_box((0.050, 0.022, 0.060), (0.115, 0, 0.088))
    m.hull_box((0.136, 0.012, 0.050), (0, 0, 0.166))


def kavanoz_ici(m):
    cevir(m, [(0, 0.0065), (0.034, 0.0065), (0.0395, 0.0120, 0.004), (0.0405, 0.0450), (0.0390, 0.0800, 0.003), (0, 0.0815)], "renkli", 24)


def kavanoz_kapagi(m):
    """Çizgili kumaşla örtülü kapak: kurdeleyle boğulmuş, eteği fırfırlı; camın önünde kalp etiketi sarkar."""
    def hem(a, r, z):
        wave = max(0.0, (0.1085 - z) / 0.0140) * math.cos(12 * a - math.pi / 2)
        return r + 0.0024 * wave, z - 0.0018 * wave
    cevir(m, [(0, 0.1290), (0.0240, 0.1285), (0.0375, 0.1255, 0.006), (0.0405, 0.1180, 0.004), (0.0370, 0.1090, 0.003), (0.0435, 0.1010), (0.0490, 0.0945), (0.0478, 0.0940), (0.0360, 0.1060), (0, 0.1060)],
          lambda c, n: "beyaz" if int(math.atan2(c.y, c.x) / (2 * math.pi) * 24 + 24) % 2 else "renkli_mat", 72, bicim=hem)
    m.tube(ring(0.0385, 0.1092, 22), 0.0026, "seker", sides=6, closed=True)
    fiyonkcuk(m, 0.040, "seker", move(0, -0.0405, 0.1092))
    sar(m, lambda g: kabart(g, kalp_cizgisi(0.040, 30), 0.0016, "beyaz", move(0, 0, 0.0520), ic=1), 0.0446)
    sar(m, lambda g: kalpcik(g, 0.022, 0.0016, "seker", move(0, 0, 0.0525)), 0.0460)


@item(pieces=11, seed=12, kutle=0.42, malzeme="cam", kirilma=2.5, tasinir=True, whole=(kavanoz_ici, kavanoz_kapagi))
def kavanoz(m):
    m.lathe([(0, 0.002), (0.033, 0.002)] + curve([(0.0375, 0), (0.0432, 0.009), (0.0446, 0.045), (0.0432, 0.084), (0.0350, 0.103), (0.0345, 0.108)], 2) + [(0, 0.108)], "cam_seffaf", segments=28)
    m.hull_rings([(0.039, 0), (0.043, 0.007), (0.043, 0.094), (0.038, 0.127)])


def baharat_ici(m):
    """İçindeki baharat ve benekli mantar kapak."""
    cevir(m, [(0, 0.0035), (0.0165, 0.0035), (0.0190, 0.0070, 0.002), (0.0192, 0.0480, 0.002), (0, 0.0490)], "renkli", 20)
    cevir(m, [(0, 0.0560), (0.0130, 0.0560), (0.0140, 0.0660), (0, 0.0660)], "beyaz", 18)
    cevir(m, [(0, 0.0645), (0.0190, 0.0640), (0.0255, 0.0625, 0.0015), (0.0262, 0.0665, 0.002), (0.0225, 0.0755), (0.0140, 0.0820), (0.0060, 0.0843), (0, 0.0846)], "renkli", 26)
    for around, lean, big in ((40, 84, 0.0054), (22, 44, 0.0046), (92, 50, 0.0036), (150, 42, 0.0048), (208, 50, 0.0040), (262, 43, 0.0048), (318, 50, 0.0036)):
        kondur(m, lambda g: mercek(g, big, big, 0.0009, "beyaz", n=16, kat=2), turn("Z", around) @ move(0, 0, 0.0600) @ turn("X", -lean), uzak=0.06)
    sar(m, lambda g: kabart(g, kalp_cizgisi(0.021, 24), 0.0010, "beyaz", move(0, 0, 0.0290), ic=1), 0.0216)


@item(pieces=7, seed=13, kutle=0.10, malzeme="cam", kirilma=2.3, tasinir=True, whole=(baharat_ici,))
def baharatlik(m):
    """Mantar kapaklı baharat şişesi."""
    m.lathe([(0, 0.001), (0.0170, 0.0005)] + curve([(0.0195, 0.0010), (0.0217, 0.006), (0.0217, 0.050), (0.0190, 0.0595), (0.0150, 0.0635)], 3) + [(0, 0.0640)], "cam_seffaf", segments=22)
    m.hull_rings([(0.019, 0), (0.0215, 0.004), (0.0215, 0.058), (0.0205, 0.084)], sides=12)


def benek(m, parcalar, kalin, paint, matrix=None, nokta=24):
    """Dairelerden oluşan yumuşak leke (inek, kedi benekleri)."""
    kabart(m, birlesik_cizgi(parcalar, nokta, parcalar[0][:2]), kalin, paint, matrix, orta=parcalar[0][:2])


@item(pieces=12, seed=14, kutle=0.6, malzeme="seramik", kirilma=2.2, tasinir=True)
def surahi(m):
    """İnek biçimli süt sürahisi: ağzı +X'e döker, kulpu kuyruğu."""
    side = [(0.046, 0), (0.0625, 0.010), (0.0730, 0.050), (0.0660, 0.102), (0.0500, 0.142), (0.0480, 0.170), (0.0560, 0.1955)]

    def lip(a, r, z):
        near = math.exp(-(math.atan2(math.sin(a), math.cos(a)) / 0.42) ** 2) * max(0.0, (z - 0.150) / 0.0455)
        return r + 0.0155 * near, z + 0.0050 * near * near
    cevir(m, kap(side, 0.0042, 2), lambda c, n: "beyaz" if n.x * c.x + n.y * c.y < 0 and c.z > 0.004 else "renkli", 40, bicim=lip)
    for angle, z, parts in ((64, 0.108, ((0, 0, 0.017), (0.014, 0.010, 0.012), (-0.010, -0.012, 0.011))), (118, 0.046, ((0, 0, 0.018), (0.015, -0.006, 0.013), (-0.012, 0.012, 0.012))),
                            (205, 0.082, ((0, 0, 0.019), (0.012, 0.014, 0.012), (-0.015, 0.002, 0.012))), (-68, 0.050, ((0, 0, 0.016), (-0.013, 0.008, 0.012), (0.010, -0.010, 0.010)))):
        kondur(m, lambda g: benek(g, parts, 0.0015, "beyaz"), turn("Z", angle) @ move(0, 0, z), gom=0.0005, uzak=0.12, kapali=True)
    kondur(m, lambda g: mercek(g, 0.0265, 0.0175, 0.0058, "pembe", n=26, kat=4), move(0, 0, 0.0540), gom=0.0006, kapali=True)
    for s in (-1, 1):
        kondur(m, lambda g: mercek(g, 0.0030, 0.0042, 0.0010, "goz_siyah", n=12, kat=2), move(s * 0.0095, 0, 0.0565), kapali=True)
    yuz_kondur(m, 0.098, move(0, 0, 0.0815), gom=0.0006, kapali=True, agiz=None)
    for s in (-1, 1):
        # Yana sarkan kulaklar ve minik boynuzlar
        kulakcik(m, 0.030, 0.040, "renkli", "pembe", move(s * 0.0450, -0.006, 0.1290) @ turn("Y", s * 104), "tavsan", 14)
        m.tube(curve([(s * 0.0330, -0.026, 0.139), (s * 0.0400, -0.036, 0.152), (s * 0.0350, -0.041, 0.166)], 3), [0.0072, 0.0070, 0.0066, 0.0060, 0.0052, 0.0042, 0.0026], "beyaz", sides=10)
    m.tube(curve([(-0.046, 0, 0.1700), (-0.080, 0, 0.1690), (-0.0990, 0, 0.1320), (-0.0890, 0, 0.0860), (-0.0660, 0, 0.0660)], 4), 0.0070, "renkli", sides=12, flat=0.80, wide=(0, 1, 0))
    bagla(m)
    m.hull_rings([(0.044, 0), (0.071, 0.060), (0.063, 0.115), (0.046, 0.150)])
    m.hull_rings([(0.046, 0.148), (0.055, 0.196)])
    m.hull_box((0.040, 0.014, 0.104), (-0.080, 0, 0.118))


@item(malzeme="metal", katman="sabit")
def tava_askisi(m):
    """Duvara asılı çubuk ve kancaları. Başlangıç noktası çubuğun ortası; duvar +Y yönünde, 9 cm geride."""
    m.tube([(-0.622, 0, 0), (0.622, 0, 0)], 0.0085, "pirinc", sides=14)
    for s in (-1, 1):
        m.tube(curve([(s * 0.55, 0.080, 0.012), (s * 0.55, 0.040, 0.0135), (s * 0.55, 0, 0)], 3), 0.0075, "pirinc", sides=10)
        kedi = move(s * 0.55, 0.090, 0.010)
        sisir(m, kedi_cizgisi(0.078, 0.066, 48), 0.016, "pudra", kedi, kat=3, daralma=0.22, orta=(0, -0.003))
        tombul(m, kalp_cizgisi(0.040, 28), 0.020, "seker", move(s * 0.6270, 0, 0))
    # Kancalar: tavaların ve kapakların asıldığı yerde. dip, askının içinden geçtiği yükseklik.
    for x, front, dip in ((-0.52, 1, 0.0570), (-0.27, 0, 0.0485), (-0.02, 1, 0.0570), (0.23, 0, 0.0485), (0.48, 1, 0.0585)):
        over = [(0.0095, -0.0085), (0.0118, 0.0010), (0.0085, 0.0085), (0.0, 0.0120), (-0.0085, 0.0085), (-0.0120, 0.0)]
        if front:
            path = over + [(-0.0130, -0.0200), (-0.0165, -0.0400), (-0.0225, 0.0045 - dip), (-0.0315, -dip), (-0.0400, 0.0050 - dip), (-0.0440, 0.0160 - dip)]
        else:
            path = [(-y, z) for y, z in over] + [(0.0110, -0.0200), (0.0095, 0.0120 - dip), (0.0125, 0.0030 - dip), (0.0175, -dip), (0.0230, 0.0040 - dip), (0.0250, 0.0140 - dip)]
        m.tube([(x, y, z) for y, z in path], 0.0029, "pirinc", sides=8)
        m.ball(0.0045, (x, *path[-1]), "seker", segments=10)
        kalpcik(m, 0.024, 0.0070, "seker", move(x, -0.0125 if front else -0.0080, 0.0010))
    m.hull_box((1.25, 0.020, 0.020), (0, 0, 0))


def fincan_tabagi(m):
    """Çiçek biçimli tabak; kenarında kalp kurabiye."""
    def petal(a, r, z):
        lobe = max(0.0, (r - 0.036) / 0.030) * (abs(math.cos(4 * a)) ** 0.7 - 0.60)
        return r * (1 + 0.080 * lobe), z + 0.0016 * lobe
    cevir(m, [(0, 0.002), (0.030, 0.002), (0.034, 0, 0.001), (0.042, 0.0020, 0.003), (0.0655, 0.0108), (0.0662, 0.0130), (0.0645, 0.0138), (0.0420, 0.0060, 0.004), (0, 0.0052)], "krem", 64, bicim=petal)
    biscuit = turn("Z", -38) @ move(0, -0.0510, 0.0126) @ turn("X", -111)
    tombul(m, kalp_cizgisi(0.0250, 22), 0.0070, "hamur", biscuit, kat=2, daralma=0.22)
    for x, z in ((-0.0055, 0.0034), (0.0050, 0.0042), (0.0004, -0.0040)):
        mercek(m, 0.0018, 0.0018, 0.0010, "cikolata", biscuit @ move(x, -0.0032, z), n=8, kat=1)


@item(pieces=7, seed=15, kutle=0.22, malzeme="seramik", kirilma=2.2, tasinir=True, whole=(fincan_tabagi,))
def fincan(m):
    """Taç yapraklı fincan; kulpu kalp."""
    def petal(a, r, z):
        lobe = min(1.0, max(0.0, (z - 0.012) / 0.030)) * (abs(math.cos(3 * a + math.pi / 2)) ** 0.7 - 0.60)
        return r * (1 + 0.085 * lobe), z + 0.0040 * lobe * max(0.0, (z - 0.040) / 0.020)
    side = [(0.0215, 0.0062), (0.0300, 0.0130), (0.0385, 0.0270), (0.0405, 0.0420), (0.0395, 0.0595)]
    cevir(m, kap(side, 0.0028, 2, foot=0.0080), lambda c, n: "krem" if c.z > 0.0085 and (n.z > 0.5 or n.x * c.x + n.y * c.y < 0) else "renkli", 48, bicim=petal)
    m.tube([(max(0.0392, 0.0520 + x), 0, 0.0370 + z) for x, z in kalp_cizgisi(0.036, 26)], 0.0031, "renkli", sides=8, closed=True)
    kondur(m, lambda g: kalpcik(g, 0.0200, 0.0024, "krem", nokta=22), move(0, 0, 0.0350), gom=0.0005, kapali=True)
    bagla(m)
    m.hull_rings([(0.034, 0), (0.068, 0.0135)], sides=20)
    m.hull_rings([(0.024, 0.010), (0.040, 0.034), (0.041, 0.061)])


@item(pieces=6, seed=16, kutle=0.12, malzeme="seramik", kirilma=2.3, tasinir=True)
def tuzluk(m):
    """Tombul kuş biçimli tuzluk; tuz tepesindeki deliklerden akar."""
    cevir(m, [(0, 0.001), (0.0160, 0.001)] + curve([(0.0185, 0), (0.0222, 0.008), (0.0230, 0.022), (0.0205, 0.038), (0.0185, 0.050), (0.0140, 0.064), (0.0060, 0.0715)], 3) + [(0, 0.0725)], "renkli", 28)
    kondur(m, lambda g: kabart(g, oval_cizgisi(0.0135, 0.0150, 28), 0.0014, "beyaz"), move(0, 0, 0.0195), kapali=True)
    yuz_kondur(m, 0.0400, move(0, 0, 0.0475), gom=0.0002, kapali=True, agiz=None, kabarik=1.25)
    m.ball(1.0, (0, -0.0195, 0.0425), "ordek", scale=(0.0056, 0.0062, 0.0036), segments=12)
    for s in (-1, 1):
        m.loft([(0.0030, 0.0055, -0.0135), (0.0042, 0.0090, -0.0070), (0.0046, 0.0100, 0.0), (0.0034, 0.0075, 0.0075), (0, 0, 0.0110)], "renkli", segments=14, matrix=move(s * 0.0212, 0.0010, 0.0290) @ turn("Y", s * -12) @ turn("X", 24))
        m.ball(1.0, (s * 0.0080, -0.0205, 0.0026), "ordek", scale=(0.0052, 0.0062, 0.0026), segments=10)
    m.loft([(0.0060, 0.0045, 0), (0.0068, 0.0035, 0.0080), (0.0040, 0.0022, 0.0140), (0, 0, 0.0155)], "renkli", segments=12, matrix=move(0, 0.0185, 0.0200) @ turn("X", -52))
    for x, y in ((0, 0), (0.0052, 0.0), (-0.0052, 0.0), (0, 0.0052), (0, -0.0052)):
        kondur(m, lambda g: mercek(g, 0.0013, 0.0013, 0.0006, "goz_siyah", n=8, kat=1), move(x, y, 0) @ YUKARI, uzak=0.2, kapali=True)
    bagla(m)
    m.hull_rings([(0.021, 0), (0.021, 0.006), (0.016, 0.055), (0.012, 0.074)], sides=12)


@item(kutle=0.16, malzeme="ahsap", tasinir=True)
def karabiber(m):
    """Oturan kedi biçimli karabiberlik; başının tepesi delikli."""
    cevir(m, [(0, 0.001), (0.0215, 0.001)] + curve([(0.0240, 0), (0.0288, 0.008), (0.0292, 0.024), (0.0250, 0.044), (0.0195, 0.058)], 3) + [(0, 0.060)], "kakao", 30)
    m.puff((0.0600, 0.0520, 0.0520), (0, 0, 0.0820), "kakao", square=(0.86, 0.92), segments=28)
    kondur(m, lambda g: kabart(g, oval_cizgisi(0.0150, 0.0190, 28), 0.0014, "vanilya"), move(0, 0, 0.0270))
    kondur(m, lambda g: mercek(g, 0.0125, 0.0085, 0.0026, "vanilya", n=20), move(0, 0, 0.0742))
    yuz_kondur(m, 0.0500, move(0, 0, 0.0815), gom=0.0003, agiz=-0.015, kabarik=1.15)
    kulakciklar(m, 0.0230, 0.0240, 0.0360, "kakao", "yanak", move(0, 0.001, 0.0975), yatik=20, n=14)
    m.tube(ring(0.0208, 0.0580, 24), 0.0024, "yanak", sides=8, closed=True)
    m.ball(0.0046, (0, -0.0232, 0.0560), "vanilya", segments=12)
    for s in (-1, 1):
        m.ball(1.0, (s * 0.0105, -0.0270, 0.0052), "vanilya", scale=(0.0072, 0.0085, 0.0052), segments=12)
    m.tube(curve([(0.0180, 0.0220, 0.0080), (0.0300, 0.0140, 0.0075), (0.0310, -0.0040, 0.0085), (0.0255, -0.0165, 0.0120)], 4), [0.0052] * 9 + [0.0050, 0.0046, 0.0040, 0.0028], "kakao", sides=10)
    for x, y in ((0, 0), (0.0058, 0), (-0.0058, 0), (0.0029, 0.0050), (-0.0029, 0.0050), (0.0029, -0.0050), (-0.0029, -0.0050)):
        kondur(m, lambda g: mercek(g, 0.0014, 0.0014, 0.0006, "goz_siyah", n=8, kat=1), move(x, y, 0) @ YUKARI, uzak=0.3)
    m.hull_rings([(0.0255, 0), (0.0295, 0.010), (0.0290, 0.095), (0.0180, 0.1080)], sides=14)


@item(kutle=0.045, malzeme="ahsap", tasinir=True)
def tahta_kasik(m):
    """Kedi başlı tahta kaşık; sapının ucu şeker boyaya batırılmış."""
    m.tube([(0, y, z) for y, z in ((-0.1450, 0.0070), (-0.1430, 0.0070), (-0.1350, 0.0070), (-0.1000, 0.0066), (-0.0650, 0.0064), (0.0100, 0.0062), (0.0600, 0.0066), (0.0950, 0.0074), (0.1080, 0.0076))],
           [0.0030, 0.0060, 0.0072, 0.0066, 0.0056, 0.0050, 0.0052, 0.0064, 0.0080], lambda c, n: "yanak" if c.y < -0.080 else "ahsap_acik", sides=12)
    head = move(0, 0.1330, 0.0076) @ YUKARI
    line = kedi_cizgisi(0.0580, 0.0640, 44)
    tombul(m, line, 0.0140, "ahsap_acik", head, daralma=0.16, orta=(0, -0.004))
    m.tube([head @ Vector((x * 0.86, -0.0062, z * 0.86 - 0.0006)) for x, z in line], 0.0024, "ahsap_acik", sides=6, closed=True)
    sisir(m, [(x * 0.80, z * 0.80 - 0.0008) for x, z in line], 0.0006, "ahsap_orta", head @ move(0, -0.0068, 0), kat=1, daralma=0.03, orta=(0, -0.004))
    surat(m, 0.0370, "uykulu", head @ move(0, -0.0072, -0.0050))
    m.hull_box((0.012, 0.250, 0.012), (0, -0.020, 0.006))
    m.hull_box((0.046, 0.072, 0.015), (0, 0.132, 0.0078))


@item(kutle=0.45, malzeme="ahsap", tasinir=True)
def oklava(m):
    """Hamura pati ve kalp basan kabartmalı oklava."""
    lay = move(0, 0, 0.024) @ turn("Y", 90)
    m.lathe([(0, -0.1360), (0.0205, -0.1360), (0.0232, -0.1320, 0.002), (0.0232, 0.1320, 0.002), (0.0205, 0.1360), (0, 0.1360)], "ahsap_acik", segments=30, matrix=lay)
    for s in (-1, 1):
        end = lay @ turn("X", 0 if s > 0 else 180)
        cevir(m, [(0, 0.1340), (0.0165, 0.1340), (0.0175, 0.1385, 0.002), (0.0110, 0.1420), (0.0085, 0.1470), (0, 0.1470)], "beyaz", 16, end)
        cevir(m, [(0, 0.1440)] + curve([(0.0075, 0.1440), (0.0100, 0.1560), (0.0142, 0.1760), (0.0128, 0.1950), (0.0060, 0.2050)], 2) + [(0, 0.2065)], "seker", 16, end)
    for row in range(5):
        for k in range(5):
            spot = move(-0.1060 + 0.0530 * k, 0, 0.024) @ turn("X", 72 * row + 36 * (k % 2)) @ turn("Y", 14 * (row + k) - 28)
            if (row + k) % 2:
                kondur(m, lambda g: kabart(g, kalp_cizgisi(0.0215, 18), 0.0012, "ahsap_orta", pah=0.08, kat=1, ic=1), spot, uzak=0.05)
            else:
                def stamp(g):
                    mercek(g, 0.0068, 0.0055, 0.0012, "ahsap_orta", move(0, 0, -0.0040), n=12, kat=1)
                    for x, z in ((-0.0092, 0.0026), (-0.0034, 0.0078), (0.0034, 0.0078), (0.0092, 0.0026)):
                        mercek(g, 0.0025, 0.0032, 0.0012, "ahsap_orta", move(x, 0, z), n=8, kat=0)
                kondur(m, stamp, spot, uzak=0.05)
    m.hull_rings([(0.0238, -0.136), (0.0238, 0.136)], sides=14, matrix=lay)
    m.hull_rings([(0.011, -0.205), (0.011, 0.205)], sides=8, matrix=lay)


@item(kutle=0.55, malzeme="ahsap", tasinir=True)
def kesme_tahtasi(m):
    """Balık biçimli kesme tahtası; kuyruğu sapıdır."""
    body = [(-0.020 + 0.130 * math.cos(a), 0.105 * math.sin(a) ** 0.94) for a in (math.pi * (1 - 0.76 * k / 24) for k in range(25))]
    tail = curve([body[-1], (0.110, 0.0430), (0.133, 0.0330), (0.156, 0.0480), (0.180, 0.0800), (0.2020, 0.0850), (0.2150, 0.0690), (0.2060, 0.0400), (0.1930, 0.0140), (0.1900, 0.0)], 4)
    half = body + tail[1:-1]
    plaka(m, half[::-1] + [(x, -y) for x, y in half[1:]] + [(0.1900, 0.0)], 0, 0.018, "ahsap_acik", pah=0.0050, kat=3)
    top = move(0, 0, 0.018) @ YUKARI
    for x, tall in ((0.020, 0.070), (0.058, 0.056)):
        # Pul çizgileri
        for k in (-1, 0, 1):
            m.tube([(x - 0.016 * math.cos(a), tall * 0.62 * k + tall * 0.29 * math.sin(a), 0.0180) for a in (math.pi * (t / 8 - 0.5) for t in range(9))], 0.0014, "ahsap_orta", sides=6)
    for s in (-1, 1):
        m.tube(curve([(0.158, s * 0.016, 0.0180), (0.180, s * 0.032, 0.0180), (0.196, s * 0.047, 0.0180)], 3), 0.0014, "ahsap_orta", sides=6)
    mercek(m, 0.0095, 0.0120, 0.0026, "goz_siyah", top @ move(-0.090, 0, 0.026), n=18)
    mercek(m, 0.0038, 0.0044, 0.0010, "beyaz", top @ move(-0.0930, -0.0022, 0.0310), n=10, kat=1)
    mercek(m, 0.0120, 0.0078, 0.0014, "yanak", top @ move(-0.066, 0, -0.004), n=16, kat=2)
    m.tube(curve([(-0.134, 0.004, 0.0180), (-0.122, -0.010, 0.0180), (-0.106, -0.010, 0.0180), (-0.096, -0.001, 0.0180)], 4), 0.0021, "goz_siyah", sides=6)
    m.hull([(x, s * y, z) for x, y in body[::3] + [(0.110, 0.043)] for s in (-1, 1) for z in (0, 0.018)])
    m.hull([(x, s * y, z) for x, y in ((0.085, 0.040), (0.168, 0.052), (0.182, 0.086), (0.214, 0.064), (0.208, 0.030)) for s in (-1, 1) for z in (0, 0.018)])


def dilim(m, w, h, matrix):
    """Kızarmış ekmek dilimi; dibi yuvasının içinde kalır."""
    line = [(-0.42, 0), (0.42, 0), (0.42, 0.50), (0.50, 0.68), (0.44, 0.93), (0.18, 1.0), (-0.18, 1.0), (-0.44, 0.93), (-0.50, 0.68), (-0.42, 0.50)]
    plaka(m, yuvarla([(x * w, y * h) for x, y in line], 0.32, 2), -0.0075, 0.0075, "ekmek", matrix @ turn("X", 90), pah=0.0030, kat=2)
    for side in (0, 180):
        sisir(m, yuvarla([(x * w * 0.84, y * h * 0.90) for x, y in line], 0.32, 2), 0.0012, "hamur", matrix @ turn("Z", side) @ move(0, -0.0074, 0), kat=1, daralma=0.03)


@item(kutle=1.3, malzeme="metal")
def tost_makinesi(m):
    """Uyuyan ayı biçimli tost makinesi; yan kolu kalp."""
    m.puff((0.264, 0.155, 0.166), (0, 0, 0.0970), "renkli", square=(0.42, 0.36), segments=44)
    for s in (-1, 1):
        kulakcik(m, 0.062, 0.050, "renkli", "yanak", move(s * 0.0930, 0, 0.1610) @ turn("Y", s * 22), "ayi", 20)
        m.ball(1.0, (s * 0.066, -0.0700, 0.0170), "beyaz", scale=(0.0260, 0.0165, 0.0165), segments=16)
        m.lathe([(0, 0), (0.0160, 0), (0.0150, 0.0240), (0, 0.0240)], "goz_siyah", segments=14, matrix=move(s * 0.085, 0.045))
    kondur(m, lambda g: mercek(g, 0.0330, 0.0235, 0.0080, "beyaz", n=26, kat=4), move(0, 0, 0.0800))
    kondur(m, lambda g: mercek(g, 0.0092, 0.0062, 0.0040, "goz_siyah", n=16), move(0, 0, 0.0905))
    yuz_kondur(m, 0.1600, move(0, 0, 0.0980), "uykulu", agiz=-0.055)
    for y in (-0.030, 0.030):
        m.box((0.176, 0.024, 0.005), (0, y, 0.1785), "beyaz", radius=0.002, steps=1)
        m.box((0.164, 0.0165, 0.005), (0, y, 0.1795), "goz_siyah", radius=0, steps=1)
        dilim(m, 0.118, 0.090, move(-0.012 if y < 0 else 0.014, y, 0.1290 if y < 0 else 0.1220))
    m.box((0.016, 0.012, 0.060), (0.1290, 0, 0.1100), "goz_siyah", radius=0.003, steps=1)
    m.tube([(0.128, 0, 0.128), (0.140, 0, 0.128)], 0.0050, "beyaz", sides=10)
    tombul(m, kalp_cizgisi(0.036, 26), 0.0130, "yanak", move(0.1430, 0, 0.1280) @ turn("Z", 90))
    m.hull_box((0.265, 0.150, 0.180), (0, 0, 0.090))


@item(kutle=0.7, malzeme="metal", katman="mobilya")
def kova(m):
    """Üstünde uyuyan yağmur bulutu olan kova."""
    side = [(0.080, 0), (0.0900, 0.006), (0.1010, 0.055), (0.1120, 0.120), (0.1190, 0.198)]
    cevir(m, kap(side, 0.0026), lambda c, n: "beyaz" if n.x * c.x + n.y * c.y < 0 and c.z > 0.004 else "renkli", 40)
    cevir(m, [(0.1165, 0.1975), (0.1205, 0.1930, 0.002), (0.1265, 0.1990, 0.004), (0.1205, 0.2060, 0.004), (0.1150, 0.2015)], "beyaz", 40)
    kondur(m, lambda g: kabart(g, bulut_cizgisi(0.128, 0.076, 44), 0.0070, "beyaz", pah=0.14, kat=3, ic=3, orta=(0, -0.006)), move(0, 0, 0.1240), gom=0.0008)
    yuz_kondur(m, 0.0640, move(0, 0, 0.1180), "uykulu")
    for x, z, big in ((-0.036, 0.068, 1.0), (0.002, 0.054, 1.15), (0.038, 0.070, 0.9)):
        drop = [(0.0085 * big * math.sin(t) * math.sin(t / 2) ** 1.4, -0.0115 * big * math.cos(t) * -1) for t in (2 * math.pi * k / 20 for k in range(20))]
        kondur(m, lambda g: kabart(g, drop[::-1], 0.0034, "bebek_mavi", pah=0.35, ic=1, orta=(0, -0.003)), move(x, 0, z), gom=0.0006)
    grip = turn("X", -62, (0, 0, 0.170))
    m.tube(arc(0.1200, 14, 166, 18, (0, 0, 0.170)), 0.0030, "beyaz", sides=8, matrix=grip)
    m.tube(arc(0.1200, 70, 110, 6, (0, 0, 0.170)), [0.0060, 0.0076, 0.0082, 0.0084, 0.0082, 0.0076, 0.0060], "yanak", sides=12, matrix=grip)
    for x in (-1, 1):
        mercek(m, 0.0125, 0.0125, 0.0070, "yanak", move(x * 0.1160, 0, 0.1800) @ turn("Z", x * 90), n=16)
    m.hull_tub((0.205, 0.205), 0.0, 0.205, wall=0.018, floor=0.012)


@item(kutle=1.7, malzeme="metal", katman="mobilya")
def cop_kovasi(m):
    """Kurbağa biçimli pedallı çöp kovası: ağzı kapağının altı, pedalı ayağı."""
    cevir(m, [(0, 0.004), (0.110, 0.004), (0.119, 0, 0.004), (0.1320, 0.014, 0.014), (0.1395, 0.110), (0.1410, 0.220), (0.1385, 0.3440), (0, 0.3440)], "renkli", 48)
    cevir(m, [(0, 0.3400), (0.1385, 0.3400), (0.1450, 0.3440, 0.003), (0.1460, 0.3640, 0.006), (0.1370, 0.3830), (0.1200, 0.3980), (0.0900, 0.4090), (0.0500, 0.4150), (0, 0.4170)], "renkli", 48)
    cevir(m, [(0.1370, 0.3370), (0.1425, 0.3385, 0.001), (0.1425, 0.3445, 0.001), (0.1370, 0.3460)], "beyaz", 48)
    for s in (-1, 1):
        m.ball(1.0, (s * 0.0640, -0.0660, 0.4040), "renkli", scale=(0.0430, 0.0400, 0.0420), segments=24)
        bump = move(s * 0.0640, -0.0660, 0.4090) @ turn("X", -8)
        kondur(m, lambda g: mercek(g, 0.0215, 0.0255, 0.0050, "goz_siyah", n=26), bump, uzak=0.2)
        kondur(m, lambda g: mercek(g, 0.0084, 0.0094, 0.0018, "beyaz", n=16, kat=2), bump @ move(-0.0060, 0, 0.0095), uzak=0.2)
        kondur(m, lambda g: mercek(g, 0.0040, 0.0042, 0.0016, "beyaz", n=12, kat=2), bump @ move(0.0080, 0, -0.0105), uzak=0.2)
        kondur(m, lambda g: mercek(g, 0.0200, 0.0125, 0.0030, "yanak", n=20), move(s * 0.0900, 0, 0.3080))
        foot = move(s * 0.0600, -0.1260, 0)
        m.loft([(0.0400, 0.0330, 0), (0.0440, 0.0370, 0.0060), (0.0400, 0.0330, 0.0170), (0.0220, 0.0190, 0.0230), (0, 0, 0.0240)], "renkli", segments=22, matrix=foot)
        for k in (-1, 0, 1):
            m.ball(1.0, (k * 0.0270, -0.0300 + 0.0070 * abs(k), 0.0090), "renkli", scale=(0.0145, 0.0150, 0.0090), segments=12, matrix=foot)
    kondur(m, lambda g: g.tube(curve([(-0.0600, 0, 0.0080), (-0.0400, 0, -0.0090), (0, 0, -0.0170), (0.0400, 0, -0.0090), (0.0600, 0, 0.0080)], 4), 0.0032, "goz_siyah", sides=6), move(0, 0, 0.3210))
    kondur(m, lambda g: kabart(g, oval_cizgisi(0.0820, 0.0980, 40), 0.0042, "beyaz", pah=0.08, ic=4), move(0, 0, 0.1520), gom=0.0010)
    m.hull_rings([(0.128, 0), (0.146, 0.352), (0.146, 0.374), (0.100, 0.416)])


@item(kutle=0.9, malzeme="ahsap", katman="mobilya")
def meyve_kasasi(m):
    """Yuvarlak başlı ayaklar, tombul çıtalar; kenarından taraklı örtü sarkar."""
    w, d, h = 0.42, 0.30, 0.19
    for x in (-1, 1):
        for y in (-1, 1):
            post = move(x * (w / 2 - 0.012), y * (d / 2 - 0.012))
            cevir(m, [(0, 0.001), (0.0140, 0.0010), (0.0165, 0.0050), (0.0165, h - 0.0260, 0.004), (0.0090, h - 0.0210), (0, h - 0.0210)], "seker", 16, post)
            m.ball(0.0165, (0, 0, h - 0.0110), "seker", scale=(1, 1, 0.84), segments=16, matrix=post)
        for z in (0.040, 0.0925, 0.145):
            m.box((0.012, d - 0.030, 0.046), (x * (w / 2 - 0.003), 0, z), "ahsap_acik", radius=0.0055, steps=2)
    for y in (-1, 1):
        for z in (0.040, 0.0925, 0.145):
            m.box((w - 0.030, 0.012, 0.046), (0, y * (d / 2 - 0.003), z), "ahsap_acik", radius=0.0055, steps=2)
    for k in range(5):
        m.box((w - 0.012, 0.052, 0.009), (0, (k - 2) * 0.054, 0.0165), "ahsap_acik", radius=0.003, steps=1)
    # Örtü: kenarın üstünü saran yuvarlak kıvrım ve dışarı sarkan taraklı etek
    for side, long, reach, count in ((0, w, d / 2, 9), (90, d, w / 2, 6), (180, w, d / 2, 9), (270, d, w / 2, 6)):
        spot = turn("Z", side) @ move(0, -reach - 0.0035, 0.1720)
        tarak(m, long - 0.040, 0.052, 0.0030, "pudra", spot, adet=count, sirt=0.45, kenar=0.0008, adim=4)
        m.tube([(-(long - 0.040) / 2, 0.0065, 0), ((long - 0.040) / 2, 0.0065, 0)], 0.0098, "pudra", sides=10, matrix=spot)
        for k in range(count):
            mercek(m, 0.0052, 0.0052, 0.0012, "beyaz", spot @ move((k - (count - 1) / 2) * (long - 0.040) / count, -0.0028, -0.0310), n=10, kat=1)
    m.hull_tub((w + 0.009, d + 0.009), 0.0, 0.1825, wall=0.014, floor=0.020)


# --- Yiyecek --------------------------------------------------------------------

@item(kutle=2.2, malzeme="yumusak", katman="mobilya")
def un_cuvali(m):
    """Tavşan biçimli un çuvalı: bağlanan ağzı kulakları, karnında kalp yaması."""
    m.loft([(0, 0, 0.003), (0.092, 0.070, 0.002), (0.121, 0.092, 0.015), (0.1355, 0.105, 0.062), (0.1360, 0.106, 0.120), (0.1280, 0.099, 0.185), (0.1040, 0.080, 0.236),
            (0.0640, 0.050, 0.268), (0.0440, 0.035, 0.282), (0.0500, 0.040, 0.292), (0.0600, 0.046, 0.302), (0.0480, 0.036, 0.301), (0, 0, 0.292)], "cuval", power=2.4, segments=44)
    m.tube([(0.0465 * math.cos(a), 0.0375 * math.sin(a), 0.2825) for a in (2 * math.pi * k / 26 for k in range(26))], 0.0060, "seker", sides=8, closed=True)
    fiyonkcuk(m, 0.092, "seker", move(0, -0.0400, 0.2830))
    kulakciklar(m, 0.0520, 0.0660, 0.0560, "cuval", "yanak", move(0, 0.002, 0.2880), "tavsan", yatik=15, n=18)
    yuz_kondur(m, 0.1300, move(0, 0, 0.1880), kabarik=0.8)
    kondur(m, lambda g: kabart(g, kalp_cizgisi(0.0620, 34), 0.0040, "seker"), move(0, 0, 0.0920))
    stitch = kalp_cizgisi(0.0500, 36)
    kondur(m, lambda g: [g.tube([(stitch[k][0], 0, stitch[k][1]), (stitch[(k + 2) % 36][0], 0, stitch[(k + 2) % 36][1])], 0.0011, "beyaz", sides=5) for k in range(0, 36, 3)], move(0, 0, 0.0915), gom=-0.0004)
    for s in (-1, 1):
        # Kalbi iki yanından tutan kollar
        m.ball(1.0, (0, 0, 0), "cuval", scale=(0.0150, 0.0165, 0.0240), segments=16, matrix=move(s * 0.0470, -0.0990, 0.1080) @ turn("Y", s * 38))
        foot = move(s * 0.0660, -0.0860, 0.0280) @ turn("Z", s * 14)
        m.ball(1.0, (0, 0, 0), "cuval", scale=(0.0270, 0.0220, 0.0275), segments=18, matrix=foot)
        kondur(m, lambda g: mercek(g, 0.0105, 0.0090, 0.0020, "yanak", move(0, 0, -0.0050), n=14, kat=2), foot, uzak=0.1)
        for x, z in ((-0.0125, 0.0100), (0.0, 0.0145), (0.0125, 0.0100)):
            kondur(m, lambda g: mercek(g, 0.0042, 0.0046, 0.0018, "yanak", move(x, 0, z), n=10, kat=1), foot, uzak=0.1)
    m.hull_rings([(0.095, 0), (0.118, 0.030), (0.122, 0.200), (0.050, 0.300), (0.058, 0.345)])


@item(kutle=0.35, malzeme="yumusak", tasinir=True)
def ekmek(m):
    """Patilerini altına toplamış, uyuyan kedi biçimli somun."""
    m.puff((0.256, 0.118, 0.098), (0, 0, 0.049), "ekmek", square=(0.76, 0.60), segments=36)
    kondur(m, lambda g: mercek(g, 0.0200, 0.0125, 0.0045, "hamur", n=20), move(0, 0, 0.0385))
    yuz_kondur(m, 0.0920, move(0, 0, 0.0520), "uykulu", agiz=-0.055, kabarik=1.2)
    kulakciklar(m, 0.0400, 0.0360, 0.0920, "ekmek", "hamur", move(0, -0.0060, 0.0860), yatik=20)
    for x, long in ((0, 0.0230), (-0.0165, 0.0170), (0.0165, 0.0170), (-0.0780, 0.0260), (0.0780, 0.0260), (-0.0990, 0.0200), (0.0990, 0.0200)):
        # Fırıncının çizikleri tekir çizgisi olur
        kondur(m, lambda g: mercek(g, 0.0048, long, 0.0030, "hamur", n=14, kat=2), move(x, 0.0050 if abs(x) < 0.05 else 0, 0) @ YUKARI)
    m.tube(curve([(0.0950, 0.0360, 0.0220), (0.1250, 0.0280, 0.0170), (0.1390, -0.0020, 0.0145), (0.1260, -0.0360, 0.0140), (0.0960, -0.0530, 0.0140)], 4), [0.0130] * 13 + [0.0132, 0.0128, 0.0112, 0.0070],
           lambda c, n: "hamur" if c.y < -0.0400 else "ekmek", sides=12)
    for s in (-1, 1):
        m.ball(1.0, (s * 0.0240, -0.0530, 0.0105), "hamur", scale=(0.0150, 0.0120, 0.0100), segments=14)
    m.hull([(x * w, y * d, z) for x in (-1, 1) for y in (-1, 1) for w, d, z in ((0.085, 0.040, 0), (0.122, 0.052, 0.030), (0.110, 0.045, 0.080), (0.080, 0.025, 0.098))])


@item(kutle=0.07, malzeme="yumusak", tasinir=True)
def kruvasan(m):
    """Kat kat açılmış kruvasan; üstünde çilekli sos."""
    count, path, radii = 63, [], []
    for k in range(count + 1):
        t = k / count
        a, step = math.radians(-20 + 220 * t), (abs(t - 0.5) * 7 + 0.5) % 1.0
        path.append((0.044 * math.cos(a), 0.044 * math.sin(a) - 0.012, 0.0235))
        radii.append((0.0042 + 0.0180 * math.sin(math.pi * t) ** 0.8) * (1.06 - 0.17 * step ** 1.6))

    def layer(c, n):
        t = (math.degrees(math.atan2(c.y + 0.012, c.x)) + 20) % 360 / 220
        return "hamur" if (abs(t - 0.5) * 7 + 0.5) % 1.0 > 0.84 else "kruvasan"
    ends = [tuple(2 * a - b for a, b in zip(path[i], path[j])) for i, j in ((0, 1), (-1, -2))]
    m.tube([ends[0]] + path + [ends[1]], [0.0022] + radii + [0.0022], layer, sides=16)
    wave = []
    for k in range(111):
        t = k / 110
        a, r = math.radians(8 + 164 * t - 3.4 * math.sin(2 * math.pi * 11 * t)), 0.0440 + 0.0112 * math.sin(math.pi * t) ** 0.4 * math.sin(2 * math.pi * 5.5 * t)
        wave.append((r * math.cos(a), r * math.sin(a) - 0.012))
    sikma(m, wave, 0.0027, "seker")
    m.hull([(0.056 * math.cos(math.radians(a)), 0.056 * math.sin(math.radians(a)) - 0.012, z) for a in range(-20, 201, 20) for z in (0.0005, 0.034)])


def cilekcik(m, boy, matrix=None, tohum=9):
    """Az üçgenli süs çileği; başlangıç noktası ortası."""
    base = matrix or Matrix()
    m.lathe([(r * boy, z * boy) for r, z in ((0, -0.50), (0.15, -0.44), (0.30, -0.20), (0.40, 0.06), (0.41, 0.22), (0.30, 0.38), (0, 0.43))], "cilek", segments=16, matrix=matrix)
    for k in range(tohum):
        z, r = ((0.20, 0.408), (0.0, 0.378), (-0.20, 0.300))[k % 3]
        m.ball(1.0, (0, 0, 0), "limonata", scale=(boy * 0.024, boy * 0.016, boy * 0.036), segments=5, matrix=base @ turn("Z", 360 * k / tohum + 12) @ move(0, -r * boy, z * boy))
    for k in range(5):
        m.loft([(boy * 0.03, boy * 0.02, 0), (boy * 0.085, boy * 0.025, boy * 0.12), (0, 0, boy * 0.30)], "yaprak_acik", segments=5, matrix=base @ move(0, 0, boy * 0.40) @ turn("Z", 72 * k) @ turn("X", -76))


def sos(m, r, ust, boylar, paint, kalin=0.0030, az=0.55, adim=10):
    """Kekin üstünü örten ve damla damla sarkan sos; kapalı bir kabuktur (pasta ısırılınca düzgün kesilir). r kekin yarıçapı, ust üst yüzü."""
    count, rows = len(boylar) * adim, [[m.bm.verts.new((0, 0, ust + kalin))]]

    def drop(k):
        low = az * min(boylar)
        long = boylar[k // adim] - low
        return low + long * damla(k / adim, 0.31 * 2 * math.pi * r / len(boylar) / long)
    for q, z in ((r * 0.55, kalin), (r * 0.94, kalin), (r + kalin * 0.55, kalin * 0.45), (r + kalin, -kalin * 0.8), (r + kalin, None), (r + kalin * 0.72, None), (r - 0.002, None), (r - 0.002, -0.002)):
        row = []
        for k in range(count):
            a = 2 * math.pi * k / count
            low = {r + kalin: -drop(k) * 0.90, r + kalin * 0.72: -drop(k) * 0.98, r - 0.002: -drop(k)}.get(q, 0.0) if z is None else z
            row.append(m.bm.verts.new((q * math.cos(a), q * math.sin(a), ust + low)))
        rows.append(row)
    m._finish(m._stitch(rows + [[m.bm.verts.new((0, 0, ust - 0.002))]], count), paint, None)


def pasta_keki(m):
    """Çilekli yaş pasta: pembe sosu kenarından akar, üstünde krema gülleri ve çilekler."""
    m.lathe([(0, 0.0825), (0.0990, 0.0825), (0.1030, 0.0860), (0.1035, 0.1010), (0.1020, 0.1035), (0.1055, 0.1060), (0.1055, 0.1100), (0.1020, 0.1125), (0.1035, 0.1150), (0.1035, 0.1440), (0.1000, 0.1480), (0, 0.1480)],
            lambda c, n: "krema" if 0.1030 < c.z < 0.1130 and c.x * c.x + c.y * c.y > 0.0095 else "hamur" if c.z < 0.1475 else "krema", segments=36)
    sos(m, 0.1035, 0.1475, [0.022, 0.034, 0.018, 0.030, 0.024, 0.038, 0.020, 0.032, 0.026, 0.036, 0.021], "pembe")
    for k in range(10):
        spot = turn("Z", 36 * k + 18) @ move(0, -0.0790, 0.1500)
        if k % 2:
            m.lathe([(0, -0.002), (0.0150, -0.0010), (0.0165, 0.0035), (0.0130, 0.0065), (0.0135, 0.0100), (0.0095, 0.0125), (0.0090, 0.0155), (0.0040, 0.0185), (0, 0.0225)], "krema", segments=14, matrix=spot)
        else:
            cilekcik(m, 0.0300, spot @ move(0, 0, 0.0085) @ turn("X", -76), tohum=6)
    for k in range(22):
        # Dibindeki krema incileri
        a = 2 * math.pi * k / 22
        boncuk(m, 0.0116, 0.0165, "krema", move(0.1040 * math.cos(a), 0.1040 * math.sin(a), 0.0790))


@item(pieces=9, seed=21, kutle=0.95, malzeme="seramik", kirilma=2.0, yenir=True, whole=(pasta_keki,))
def pasta(m):
    """Dantel kenarlı ayaklı tabakta çilekli pasta."""
    def lace(a, r, z):
        wave = max(0.0, (r - 0.112) / 0.020) * (abs(math.cos(9 * a)) ** 0.8 - 0.62)
        return r * (1 + 0.035 * wave), z + 0.0030 * wave
    cevir(m, [(0, 0.006), (0.0500, 0.006), (0.0580, 0, 0.002), (0.0600, 0.005, 0.003), (0.0300, 0.0160, 0.010), (0.0150, 0.0300, 0.006), (0.0220, 0.0400, 0.006), (0.0150, 0.0500, 0.006), (0.0300, 0.0680), (0, 0.0700)], "krem", 28)
    cevir(m, [(0, 0.0700), (0.0300, 0.0680), (0.1240, 0.0735), (0.1310, 0.0790), (0.1315, 0.0830), (0.1280, 0.0842), (0.1200, 0.0800, 0.003), (0, 0.0800)], "krem", 72, bicim=lace)
    m.hull_rings([(0.058, 0), (0.058, 0.006), (0.014, 0.036)])
    m.hull_rings([(0.014, 0.036), (0.128, 0.074), (0.134, 0.084), (0.106, 0.148)])


@item(pieces=5, seed=22, kutle=0.06, malzeme="seramik", kirilma=1.3, tasinir=True)
def yumurta(m):
    """Uyuklayan yumurta."""
    m.lathe(curve([(0, 0), (0.012, 0.0018), (0.0205, 0.0110), (0.0230, 0.0230), (0.0200, 0.0385), (0.0115, 0.0520), (0, 0.0570)], 4), "yumurta", segments=26)
    yuz_kondur(m, 0.0300, move(0, 0, 0.0270), "uykulu", gom=0.0002, kapali=True, kabarik=1.3)
    bagla(m)
    m.hull_rings([(0.008, 0.0008), (0.0205, 0.013), (0.0225, 0.024), (0.018, 0.042), (0.007, 0.055)], sides=12)


@item(kutle=0.28, malzeme="yumusak", tasinir=True)
def peynir(m):
    """Delikleri kalp biçimli peynir dilimi."""
    corners = [(-0.060, 0), (0.055, -0.042), (0.062, 0), (0.055, 0.042)]
    plaka(m, yuvarla([(-0.0580, 0.0075), (-0.0580, -0.0075)] + corners[1:], 0.30, 5), 0, 0.058, "peynir", pah=0.0050, kat=3)
    slope = math.degrees(math.atan2(0.042, 0.115))
    for side in (-1, 1):
        wall = move(-0.060) @ turn("Z", side * slope)
        for along, z, big, heart in ((0.0820, 0.0330, 0.0300, True), (0.0480, 0.0190, 0.0130, False), (0.1070, 0.0150, 0.0110, False), (0.0560, 0.0430, 0.0085, False)):
            spot = wall @ move(along, 0, z) @ turn("Z", 0 if side < 0 else 180)
            line = kalp_cizgisi(big, 26) if heart else oval_cizgisi(big / 2, big / 2, 18)
            kondur(m, lambda g: sisir(g, line, 0.0011, "peynir_koyu", kat=1, daralma=0.10), spot, uzak=0.03)
    for x, y, big, heart in ((0.0300, 0.0040, 0.0260, True), (0.0020, -0.0040, 0.0120, False), (0.0470, -0.0230, 0.0090, False)):
        line = kalp_cizgisi(big, 26) if heart else oval_cizgisi(big / 2, big / 2, 18)
        sisir(m, line, 0.0007, "peynir_koyu", move(x, y, 0.0580) @ YUKARI @ turn("Y", 90), kat=1, daralma=0.10)
    m.hull([(x, y, z) for x, y in corners for z in (0, 0.058)])


@item(kutle=0.12, malzeme="yumusak", tasinir=True)
def muz(m):
    """Tombul muz; çilleri kalp, üstünde minik etiket."""
    path = arc(0.090, 212, 328, 20, (0, 0, 0.108))
    radii = [0.0050, 0.0066, 0.0102, 0.0138, 0.0160, 0.0172] + [0.0178] * 8 + [0.0172, 0.0156, 0.0130, 0.0094, 0.0064, 0.0055, 0.0055]
    lying = turn("X", 90, (0, 0, 0.018))
    m.tube(path, radii, lambda c, n: "sap" if abs(c.x) > 0.0735 else "muz", sides=16, matrix=lying)
    for along, lean, big in ((232, 0.004, 0.0120), (247, -0.006, 0.0090), (289, 0.005, 0.0100), (303, -0.004, 0.0120)):
        a = math.radians(along)
        spot = move(0.090 * math.cos(a), -(0.090 + 0.090 * math.sin(a)) + lean, 0) @ YUKARI @ turn("Y", 270 - along)
        kondur(m, lambda g: kabart(g, kalp_cizgisi(big, 16), 0.0009, "kruvasan", kat=1, ic=1), spot, gom=0.0001, uzak=0.1)
    kondur(m, lambda g: kabart(g, cicek_cizgisi(0.0230, 6, 36), 0.0012, "seker", kat=1), move(0, 0.001, 0) @ YUKARI, gom=0.0001, uzak=0.1)
    kondur(m, lambda g: kabart(g, kalp_cizgisi(0.0125, 18), 0.0009, "beyaz", kat=1, ic=1), move(0, 0.001, 0) @ YUKARI, gom=0.0001, uzak=0.1)
    m.hull([lying @ Vector(p) + Vector((0, y, z)) for p in path[2:-2:3] for y in (-0.012, 0.012) for z in (-0.0165, 0.012)])


@item(kutle=0.17, malzeme="yumusak", kure=0.036, sekme=0.25, tasinir=True)
def portakal(m):
    """Dalından yeni kopmuş portakal: iki yaprak, bir çiçek."""
    m.ball(0.036, (0, 0, 0.036), "turuncu", scale=(1.01, 1.01, 0.97), segments=30)
    for lean, big in ((35, 1.0), (165, 0.86)):
        kondur(m, lambda g: kabart(g, yaprak_cizgisi(0.0200 * big, 0.0320 * big), 0.0026, "yaprak_acik", pah=0.20, ic=1), turn("Z", lean) @ YUKARI, uzak=0.1)
    flower = move(0.0010, -0.0020, 0.0732) @ turn("X", 10) @ YUKARI
    for k in range(5):
        mercek(m, 0.0043, 0.0058, 0.0024, "beyaz", flower @ turn("Y", 72 * k) @ turn("X", -12) @ move(0, -0.0008, 0.0068), n=14, kat=2)
    mercek(m, 0.0034, 0.0034, 0.0040, "ordek", flower, n=12, kat=2)


@item(kutle=0.11, malzeme="yumusak", tasinir=True)
def limon(m):
    """Kendi ekşiliğine yüzünü buruşturan limon."""
    lay = move(0, 0, 0.0255) @ turn("Y", 90)
    m.lathe(curve([(0, -0.0450), (0.0062, -0.0405), (0.0170, -0.0300), (0.0255, -0.0100), (0.0255, 0.0100), (0.0170, 0.0300), (0.0062, 0.0405), (0, 0.0450)], 4), "ordek", segments=26, matrix=lay)
    yuz_kondur(m, 0.0440, move(0, 0, 0.0270), "eksi", gom=0.0002, kabarik=1.2)
    tombul(m, yaprak_cizgisi(0.0150, 0.0270), 0.0030, "yaprak_acik", move(0.0400, -0.0010, 0.0290) @ turn("Y", 52) @ turn("X", -14), kat=2, daralma=0.30)
    m.tube([(0.0420, 0, 0.0255), (0.0475, 0, 0.0262)], 0.0022, "yaprak_acik", sides=8)
    m.hull_rings([(0.005, -0.042), (0.0255, -0.008), (0.0255, 0.008), (0.005, 0.042)], sides=12, matrix=lay @ turn("Z", 15))


@item(kutle=0.13, malzeme="yumusak", kure=0.031, sekme=0.15, tasinir=True)
def domates(m):
    """Boğum boğum tombul domates; yıldız biçimli sapı."""
    def lobe(a, r, z):
        return r * (1 + 0.040 * (abs(math.cos(3 * a)) ** 0.8 - 0.6)), z
    cevir(m, curve([(0, 0.0040), (0.0130, 0.0008), (0.0280, 0.0100), (0.0340, 0.0275), (0.0290, 0.0450), (0.0140, 0.0530), (0, 0.0490)], 4), "domates", 36, bicim=lobe)
    kondur(m, lambda g: kabart(g, yildiz_cizgisi(0.0420, 0.36, 6, 0.36, 2), 0.0016, "yaprak", pah=0.20, orta=(0, 0)), YUKARI, uzak=0.2)
    m.tube(curve([(0, 0, 0.0490), (0.0004, 0, 0.0560), (0.0040, 0, 0.0610)], 3), [0.0030, 0.0027, 0.0024, 0.0022, 0.0022, 0.0024, 0.0026], "yaprak", sides=8)


@item(kutle=0.45, malzeme="kagit", tasinir=True)
def sut_kutusu(m):
    """Çatısından çilekli süt akan yüzlü karton."""
    m.box((0.070, 0.070, 0.135), (0, 0, 0.0675), "beyaz", radius=0.0065, steps=3)
    m.prism([(-0.0350, 0), (0.0350, 0), (0.0345, 0.004), (0.0045, 0.0350), (-0.0045, 0.0350), (-0.0345, 0.004)], -0.0350, 0.0350, "renkli", radius=0.0022, steps=2, matrix=move(0, 0, 0.1300) @ turn("X", 90))
    m.box((0.0085, 0.0700, 0.0230), (0, 0, 0.1735), "beyaz", radius=0.0030, steps=2)
    for side, drips in enumerate(((0.0210, 0.0320, 0.0170), (0.0170, 0.0260, 0.0210), (0.0210, 0.0180, 0.0300), (0.0300, 0.0190, 0.0210))):
        # Çatının altından her yüze sarkan süt damlaları
        plaka(m, damlali(0.0660, 0.0060, drips), 0, 0.0026, "renkli", turn("Z", 90 * side) @ move(0, -0.0342, 0.1300) @ turn("X", 90), pah=0.0012)
    m.box((0.0716, 0.0716, 0.0180), (0, 0, 0.0092), "renkli", radius=0.0068, steps=2)
    surat(m, 0.0560, "mutlu", move(0, -0.0350, 0.0660))
    m.hull_box((0.070, 0.070, 0.135), (0, 0, 0.0675))
    m.hull([(x, y, 0.135) for x in (-0.035, 0.035) for y in (-0.035, 0.035)] + [(0, y, 0.184) for y in (-0.035, 0.035)])


# --- Mobilya --------------------------------------------------------------------

YANA = Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
"""(y, z) hattını +X boyunca uzatır: tezgâh kenarı, tente."""


def tezgah_ustu(m, w, oyuk=None):
    """Önü dolgun, yanları düz (yan yana dizilsin) ahşap üst; oyuk evyenin boşluğu: (en, derinlik, y)."""
    old, d, low, top, r = set(m.bm.faces), 0.63, 0.840, 0.880, 0.016

    def edge(inset, z):
        return [m.bm.verts.new((x, y * (1 - (inset if y < 0 else inset * 0.3) / (d / 2)), z)) for x, y in kutu_cizgisi(w, d, 0.002, 3)]
    rows = [edge(0.006, low), edge(0, low + 0.006)] + [edge(r * (1 - math.cos(a)), top - r + r * math.sin(a)) for a in (math.pi / 8 * k for k in range(5))]
    caps = []
    if oyuk:
        rows += [[m.bm.verts.new((x, y + oyuk[2], z)) for x, y in kutu_cizgisi(oyuk[0], oyuk[1], 0.05, 3)] for z in (top, low)]
    else:
        caps = [m.bm.faces.new(rows[-1])]
    m._finish(m._stitch(rows, len(rows[0])) + caps, "ahsap_orta", None)
    duzle(m, old)
    tarak(m, w, 0.028, 0.005, "boya_beyaz", move(0, -0.300, 0.8425), adet=round(w / 0.05), sirt=0.40)


def counter(m, w, doors, evye=False):
    """Tezgâh gövdesi; üst yüzey 88 cm. Her kapakta bir kedi başı çıtası, kulpu burnu; çekmecenin kulpu pati."""
    d, tall = 0.60, 0.64 if evye else 0.74
    m.box((w - 0.002, d - 0.05, tall), (0, 0.015, 0.10 + tall / 2), "boya_mavi", radius=0.003, steps=1)
    if evye:
        for size, center in (((w - 0.002, 0.020, 0.106), (0, -0.250, 0.788)), ((w - 0.002, 0.020, 0.106), (0, 0.280, 0.788)), ((0.020, 0.52, 0.106), (w / 2 - 0.011, 0.015, 0.788)), ((0.020, 0.52, 0.106), (0.011 - w / 2, 0.015, 0.788))):
            m.box(size, center, "boya_mavi", radius=0, steps=1)
    m.box((w - 0.002, d - 0.14, 0.10), (0, 0.04, 0.05), "boya_beyaz", radius=0, steps=1)
    wide = w / doors
    for i in range(doors):
        x = (i - (doors - 1) / 2) * wide
        yastik(m, wide - 0.022, 0.134, 0.020, "boya_mavi", move(x, -0.2585, 0.745), r=0.036, pah=0.013, bombe=0.004)
        yastik(m, wide - 0.022, 0.548, 0.020, "boya_mavi", move(x, -0.2585, 0.393), r=0.050, pah=0.013, bombe=0.004)
        big = min(0.390, wide - 0.090)
        cat = move(x, 0, 0.385)
        kondur(m, lambda g: g.tube([(px, 0, pz) for px, pz in kedi_cizgisi(big, big * 0.90, 56)], 0.0060, "boya_beyaz", sides=8, closed=True), cat, gom=-0.0010)
        nose = -big * 0.085
        for s in (-1, 1):
            for lift, lean in ((0.012, 0.012), (-0.018, -0.010)):
                kondur(m, lambda g: g.tube([(s * big * 0.235, 0, nose + lift), (s * big * 0.375, 0, nose + lift + lean)], 0.0042, "boya_beyaz", sides=6), cat, gom=-0.0006)
            kondur(m, lambda g: g.tube([(s * 0.0175 - 0.0175 * math.cos(a), 0, nose - 0.038 - 0.0160 * math.sin(a)) for a in (math.pi * k / 7 for k in range(8))], 0.0042, "boya_beyaz", sides=6), cat, gom=-0.0006)
        m.tube([(x, -0.278, 0.385 + nose), (x, -0.296, 0.385 + nose)], 0.0080, "pirinc", sides=12)
        tombul(m, kalp_cizgisi(0.052, 30), 0.0190, "pirinc", move(x, -0.2990, 0.385 + nose))
        paticik(m, 0.0560, 0.0110, "pirinc", move(x, -0.2810, 0.7470))
    if evye:
        m.hull_box((w, d - 0.03, 0.70), (0, 0.010, 0.400))
    else:
        m.hull_box((w, d - 0.03, 0.78), (0, 0.010, 0.44))


@item(malzeme="ahsap", katman="sabit")
def tezgah(m):
    counter(m, 0.60, 1)
    tezgah_ustu(m, 0.602)
    m.hull_box((0.602, 0.63, 0.050), (0, 0, 0.855))


@item(malzeme="ahsap", katman="sabit")
def tezgah_evye(m):
    """Musluğu kuğu, vanaları kalp olan evye; haznenin içine girilir."""
    counter(m, 0.90, 2, evye=True)
    tezgah_ustu(m, 0.902, (0.584, 0.424, 0.0))
    for size, center in (((0.902, 0.107, 0.130), (0, -0.2615, 0.815)), ((0.902, 0.107, 0.130), (0, 0.2615, 0.815)), ((0.167, 0.420, 0.130), (-0.3675, 0, 0.815)), ((0.167, 0.420, 0.130), (0.3675, 0, 0.815))):
        m.hull_box(size, center)
    m.loft([(0.292, 0.212, 0.8815), (0.297, 0.217, 0.8835), (0.303, 0.223, 0.8830), (0.305, 0.225, 0.8795), (0.303, 0.223, 0.8770), (0.286, 0.206, 0.8765), (0.280, 0.200, 0.860), (0.274, 0.194, 0.785), (0.262, 0.182, 0.762), (0.236, 0.156, 0.7525), (0, 0, 0.7510)][::-1],
           "emaye", power=6.0, segments=52)
    kondur(m, lambda g: mercek(g, 0.0300, 0.0300, 0.0030, "pirinc", n=20, kat=2), YUKARI, uzak=0.80)
    # Kuğu: gövdesi tezgâha oturur, su gagasından akar
    m.loft([(0.044, 0.040, 0), (0.050, 0.046, 0.006), (0.050, 0.046, 0.018), (0.040, 0.037, 0.034), (0.022, 0.022, 0.050), (0, 0, 0.056)], "emaye", segments=24, matrix=move(0, 0.232, 0.878))
    neck = curve([(0, 0.232, 0.915), (0, 0.236, 1.000), (0, 0.226, 1.075), (0, 0.180, 1.127), (0, 0.126, 1.128), (0, 0.096, 1.106)], 5)
    m.tube(neck, [0.0235, 0.0215, 0.0200, 0.0188, 0.0178, 0.0172, 0.0167, 0.0163, 0.0160, 0.0158, 0.0156, 0.0155, 0.0154, 0.0153, 0.0152, 0.0152, 0.0152, 0.0153, 0.0154, 0.0156, 0.0160, 0.0164, 0.0168, 0.0170, 0.0170, 0.0168], "emaye", sides=16)
    m.ball(1.0, (0, 0.092, 1.106), "emaye", scale=(0.0225, 0.0260, 0.0225), segments=20)
    m.tube([(0, 0.080, 1.094), (0, 0.075, 1.080), (0, 0.075, 1.060)], [0.0145, 0.0125, 0.0110], "turuncu", sides=14, flat=0.86, wide=(1, 0, 0))
    for s in (-1, 1):
        side = move(0, 0.092, 1.110) @ turn("Z", s * 62)
        kondur(m, lambda g: mercek(g, 0.0052, 0.0064, 0.0024, "goz_siyah", n=14, kat=2), side, uzak=0.05)
        kondur(m, lambda g: mercek(g, 0.0021, 0.0023, 0.0010, "emaye", move(-0.0015, 0, 0.0024), n=8, kat=0), side, uzak=0.05)
        kondur(m, lambda g: mercek(g, 0.0062, 0.0042, 0.0016, "seker", move(s * 0.0020, 0, -0.0100), n=12, kat=2), side, uzak=0.05)
        wing = move(s * 0.047, 0.236, 0.900) @ turn("Z", s * 90)
        m.loft([(0.020, 0.0060, -0.014), (0.030, 0.0085, -0.004), (0.026, 0.0080, 0.010), (0.013, 0.0055, 0.022), (0, 0, 0.028)], "emaye", segments=16, matrix=wing @ turn("Y", s * -14))
        spot = move(s * 0.105, 0.240, 0.879)
        cevir(m, [(0, 0), (0.0185, 0), (0.0165, 0.0080, 0.003), (0.0090, 0.0120), (0.0085, 0.0260), (0, 0.0260)], "pirinc", 18, spot)
        tombul(m, kalp_cizgisi(0.046, 28), 0.0200, "seker", spot @ move(0, 0, 0.0420))
    m.hull_box((0.05, 0.05, 0.24), (0, 0.232, 1.0))


@item(malzeme="metal", katman="sabit")
def ocak(m):
    """Fırın camı kedi başı, düğmeleri kalp, ızgaraları çiçek, sırtı bulut."""
    w, d, h = 0.60, 0.60, 0.88
    m.box((w - 0.004, d - 0.03, h - 0.07), (0, 0.01, 0.07 + (h - 0.07) / 2), "emaye", radius=0.012, steps=3)
    m.box((w - 0.06, d - 0.12, 0.07), (0, 0.03, 0.035), "pudra", radius=0, steps=1)
    m.box((w, d + 0.01, 0.022), (0, 0, h), "pudra", radius=0.008)
    for x in (-0.145, 0.145):
        for y in (-0.130, 0.140):
            cevir(m, [(0, 0), (0.052, 0), (0.050, 0.0085, 0.003), (0.034, 0.0130), (0, 0.0135)], "demir", 24, move(x, y, h + 0.010))
            kalpcik(m, 0.040, 0.0035, "seker", move(x, y, h + 0.0232) @ YUKARI)
            m.tube([(x + px, y + py, h + 0.026) for px, py in cicek_cizgisi(0.196, 6, 54)], 0.0050, "demir", sides=8, closed=True)
            for k in range(6):
                a = math.pi / 2 + math.pi * k / 3 + math.pi / 6
                c, s = math.cos(a), math.sin(a)
                m.tube([(x + c * 0.084, y + s * 0.084, h + 0.026), (x + c * 0.058, y + s * 0.058, h + 0.026), (x + c * 0.056, y + s * 0.056, h + 0.012)], 0.0044, "demir", sides=6)
    yastik(m, w - 0.044, 0.500, 0.020, "pudra", move(0, -0.2735, 0.365), r=0.060, pah=0.014, bombe=0.005)
    window = move(0, 0, 0.330)
    line = kedi_cizgisi(0.350, 0.312, 72)
    kondur(m, lambda g: kabart(g, line, 0.0030, "cam_koyu", pah=0.03, kat=1, ic=1, orta=(0, -0.01)), window)
    for x, z, long in ((0.088, 0.052, 0.034), (0.108, 0.040, 0.020)):
        # Camdaki parıltı
        kondur(m, lambda g: mercek(g, 0.0055, long, 0.0016, "emaye", n=14, kat=1), window @ move(x, 0, z) @ turn("Y", 28))
    kondur(m, lambda g: g.tube([(x, 0, z) for x, z in line], 0.0085, "emaye", sides=8, closed=True), window, gom=-0.0010)
    m.tube(curve([(-0.215, -0.292, 0.562), (-0.206, -0.316, 0.566), (-0.150, -0.3225, 0.567), (0.150, -0.3225, 0.567), (0.206, -0.316, 0.566), (0.215, -0.292, 0.562)], 3), 0.0115, "pirinc", sides=12)
    yastik(m, w - 0.044, 0.112, 0.012, "emaye", move(0, -0.2735, 0.735), r=0.040, pah=0.008, bombe=0.002)
    for k in range(5):
        spot = move((k - 2) * 0.100, -0.2850, 0.735)
        cevir(m, [(0, 0), (0.0270, 0), (0.0250, 0.0060, 0.002), (0.0120, 0.0080), (0.0115, 0.0140), (0, 0.0140)], "pudra", 20, spot @ turn("X", 90))
        tombul(m, kalp_cizgisi(0.045, 28), 0.0190, "cilek" if k == 2 else "seker", spot @ move(0, -0.0200, 0))
    hills = birlesik_cizgi([(-0.222, 0, 0.076), (-0.118, 0.004, 0.086), (0, 0.008, 0.104), (0.118, 0.004, 0.086), (0.222, 0, 0.076), [(-0.298, -0.01), (0.298, -0.01), (0.298, 0.02), (-0.298, 0.02)]], 110, (0, 0.0))
    plaka(m, [(x, max(z, -0.004)) for x, z in hills], 0, 0.022, "emaye", move(0, 0.305, 0.884) @ turn("X", 90), pah=0.006, kat=3)
    for x, z, big in ((-0.150, 0.042, 0.034), (0.0, 0.060, 0.046), (0.150, 0.042, 0.034)):
        kalpcik(m, big, 0.0050, "seker", move(x, 0.2835, 0.884 + z))
    m.hull_box((w, d, h + 0.011), (0, 0, (h + 0.011) / 2))
    m.hull_box((w, 0.022, 0.120), (0, d / 2 - 0.006, h + 0.060))
    for x in (-0.145, 0.145):
        for y in (-0.130, 0.140):
            m.hull_rings([(0.100, h + 0.010), (0.100, h + 0.031)], sides=12, center=(x, y))


def kulp(m, low, high, matrix=None):
    """Buzdolabının dikey tombul kulpu: iki ucu kalp ayak."""
    base = matrix or Matrix()
    for z in (low, high):
        tombul(m, kalp_cizgisi(0.058, 32), 0.0180, "seker", base @ move(0, -0.0060, z))
        m.tube([(0, -0.008, z), (0, -0.034, z)], 0.0100, "beyaz", sides=12, matrix=matrix)
    m.tube([(0, -0.0340, z) for z in (low - 0.030, low - 0.027, low - 0.018, low, (low + high) / 2, high, high + 0.018, high + 0.027, high + 0.030)], [0.0050, 0.0095, 0.0130, 0.0140, 0.0145, 0.0140, 0.0130, 0.0095, 0.0050], "beyaz", sides=16, matrix=matrix)


@item(malzeme="metal", katman="sabit")
def buzdolabi(m):
    """Kedi kulaklı pastel dolap: dondurucusu kapalı durur, soğutucusunun önü açıktır (kapağı ayrı eşya: buzdolabi_kapi)."""
    old, back, front = set(m.bm.faces), 0.310, -0.300

    def outer(inset, y):
        return [m.bm.verts.new((x, y, z + 0.8325)) for x, z in kutu_cizgisi(0.680 - 2 * inset, 1.575 - 2 * inset, 0.085 - inset, 6)]

    def inner(grow, y):
        return [m.bm.verts.new((x, y, z + 0.650)) for x, z in kutu_cizgisi(0.572 + 2 * grow, 0.980 + 2 * grow, 0.030 + grow, 6)]
    rows = [outer(0.030, back), outer(0.009, back - 0.009), outer(0, back - 0.030), outer(0, front + 0.012), outer(0.0035, front + 0.0035), outer(0.012, front),
            inner(0.006, front), inner(0.0018, front + 0.0018), inner(0, front + 0.006), inner(0, 0.180), inner(-0.006, 0.194), inner(-0.020, 0.200)]
    m._finish(m._stitch(rows, 28) + [m.bm.faces.new(rows[0]), m.bm.faces.new(rows[-1])],
              lambda c, n: "sut" if front + 0.0005 < c.y < 0.25 and abs(c.x) < 0.295 and 0.150 < c.z < 1.148 else "pudra", None)
    duzle(m, old)
    # Dondurucunun kapağı: gövdeye yapışık
    yastik(m, 0.670, 0.440, 0.044, "pudra", move(0, -0.2990, 1.400), r=0.080, pah=0.024, kat=4, adim=6, bombe=0.008)
    kulp(m, 1.300, 1.420, move(0.262, -0.3440, 0))
    kulakciklar(m, 0.180, 0.142, 0.390, "pudra", "seker", move(0, -0.040, 1.606), yatik=13, n=26)
    for s in (-1, 1):
        # Öndeki iki ayak pati, arkadakiler düz
        paw = move(s * 0.215, -0.250, 0)
        m.loft([(0.052, 0.050, 0), (0.058, 0.056, 0.008), (0.056, 0.054, 0.030), (0.044, 0.042, 0.046), (0, 0, 0.052)], "beyaz", segments=22, matrix=paw)
        for k in (-1, 1):
            m.tube([(k * 0.0165, -0.0585, 0.008), (k * 0.0160, -0.0575, 0.022), (k * 0.0150, -0.0480, 0.034)], 0.0024, "seker", sides=6, matrix=paw)
        m.lathe([(0, 0), (0.030, 0), (0.027, 0.060), (0, 0.060)], "beyaz", segments=14, matrix=move(s * 0.250, 0.230))
    for top in (0.480, 0.800):
        shelf = set(m.bm.faces)
        plaka(m, kutu_cizgisi(0.571, 0.412, 0.004, 1), top - 0.014, top, "sut", move(0, -0.007, 0), pah=0.003, kat=1)
        duzle(m, shelf)
        tarak(m, 0.566, 0.026, 0.005, "bebek_mavi", move(0, -0.2115, top - 0.0015), adet=12, sirt=0.45)
    kabart(m, bulut_cizgisi(0.190, 0.105, 44), 0.014, "isik", move(0, -0.120, 1.1410) @ turn("X", 90), pah=0.16, kat=3, ic=1)
    for x, z, big in ((-0.200, 1.010, 0.050), (-0.075, 0.930, 0.036), (0.060, 1.020, 0.044), (0.195, 0.940, 0.050), (-0.170, 0.640, 0.044), (-0.020, 0.700, 0.050), (0.150, 0.630, 0.040), (-0.090, 0.330, 0.046), (0.110, 0.350, 0.050)):
        sisir(m, yildiz_cizgisi(big, 0.52, 6, 0.40, 2), 0.0030, "bebek_mavi", move(x, 0.2005, z), kat=1, daralma=0.22, orta=(0, 0))
    for s in (-1, 1):
        m.hull([(s * x, y, z) for x, z in ((0.285, 0.045), (0.340, 0.045), (0.340, 1.555), (0.316, 1.606), (0.285, 1.620)) for y in (front, back)])
    m.hull_box((0.570, 0.110, 1.575), (0, 0.255, 0.8325))
    m.hull_box((0.570, 0.500, 0.115), (0, -0.050, 0.1025))
    m.hull_box((0.570, 0.500, 0.480), (0, -0.050, 1.380))
    m.hull_box((0.670, 0.050, 0.440), (0, -0.325, 1.400))
    for top in (0.480, 0.800):
        m.hull_box((0.570, 0.412, 0.014), (0, -0.007, top - 0.007))


@item(malzeme="metal", katman="kapi")
def buzdolabi_kapi(m):
    """Buzdolabının gülümseyen kapağı. Başlangıç noktası sol menteşe ekseni, altta; kapak +X'e uzanır, önüne (-Y) açılır."""
    yastik(m, 0.670, 1.020, 0.042, "pudra", move(0.335, -0.0030, 0.510), r=0.080, pah=0.024, kat=4, adim=6, bombe=0.0095)
    yuz_kondur(m, 0.330, move(0.335, 0, 0.560), kabarik=0.62, biyik=True, n=30)
    kulp(m, 0.420, 0.600, move(0.606, -0.0450, 0))
    # Mıknatısla tutturulmuş resim, bir de çiçek
    paper = move(0.170, 0, 0.850) @ turn("Y", -6)
    kondur(m, lambda g: kabart(g, kutu_cizgisi(0.120, 0.150, 0.004, 1), 0.0012, "beyaz", pah=0.01, kat=1, ic=1), paper, gom=0.0001)
    kondur(m, lambda g: kabart(g, kedi_cizgisi(0.062, 0.054, 36), 0.0010, "bebek_mavi", pah=0.04, kat=1, ic=1, orta=(0, -0.002)), paper @ move(0, 0, -0.014), gom=0)
    for s in (-1, 1):
        kondur(m, lambda g: mercek(g, 0.0032, 0.0044, 0.0009, "goz_siyah", n=10, kat=0), paper @ move(s * 0.012, 0, -0.012), gom=0)
    kondur(m, lambda g: sisir(g, kalp_cizgisi(0.040, 26), 0.0090, "seker", kat=3, daralma=0.35), paper @ move(0, 0, 0.066))
    flower = move(0.452, 0, 0.880)
    kondur(m, lambda g: sisir(g, cicek_cizgisi(0.066, 5, 40), 0.0090, "bebek_mavi", kat=3, daralma=0.35, orta=(0, 0)), flower)
    kondur(m, lambda g: mercek(g, 0.0120, 0.0120, 0.0050, "limonata", n=14, kat=2), flower)
    # İç yüz: astar, iki sepet ve içindekiler
    lining = set(m.bm.faces)
    plaka(m, kutu_cizgisi(0.520, 0.930, 0.040, 4), 0, 0.014, "sut", move(0.335, -0.0040, 0.505) @ turn("X", -90), pah=0.006)
    for z in (0.190, 0.560):
        m.box((0.460, 0.062, 0.008), (0.335, 0.040, z), "sut", radius=0.003, steps=1)
        plaka(m, [(x, y + 0.004) for x, y in kutu_cizgisi(0.464, 0.062, 0.022, 4)], 0, 0.008, "bebek_mavi", move(0.335, 0.066, z + 0.024) @ turn("X", -90), pah=0.003)
        for s in (-1, 1):
            m.box((0.008, 0.060, 0.056), (0.335 + s * 0.228, 0.040, z + 0.026), "bebek_mavi", radius=0.003, steps=1)
    duzle(m, lining)
    for x, z, big in ((0.170, 0.194, 1.0), (0.245, 0.194, 0.9), (0.430, 0.564, 1.0)):
        cevir(m, [(0, 0), (0.0270, 0), (0.0290, 0.0060, 0.003), (0.0290, 0.0850), (0.0140, 0.1080), (0.0130, 0.1230), (0, 0.1230)], "beyaz" if z < 0.5 else "limonata", 18, move(x, 0.0400, z) @ Matrix.Scale(big, 4))
        cevir(m, [(0, 0.1190), (0.0170, 0.1190), (0.0175, 0.1330, 0.003), (0, 0.1350)], "seker", 16, move(x, 0.0400, z) @ Matrix.Scale(big, 4))
    for k in range(4):
        m.ball(1.0, (0.150 + 0.048 * k, 0.0400, 0.592), "limonata" if k % 2 else "beyaz", scale=(0.0215, 0.0215, 0.0270), segments=14)
    m.hull_box((0.670, 0.053, 1.020), (0.335, -0.0285, 0.510))


# --- Tezgâh üstü makineler ------------------------------------------------------

def seritli(m, rings, renk, matrix=None):
    """Kapalı halkaları birbirine diker; renk(dilim, sıra) her yüzün malzemesidir: çizgili tente, balon, şemsiye."""
    count = max(len(row) for row in rings)
    faces = m._stitch(rings, count)
    m._finish(faces, renk(0, 0), matrix)
    for i, face in enumerate(faces):
        face.material_index = m.slot(renk(i % count, i // count))


def esit_aralik(cizgi, adet):
    """Kapalı hattın üstünde eşit aralıklı noktalar."""
    ends = list(cizgi) + [cizgi[0]]
    steps = [math.dist(a, b) for a, b in zip(ends, ends[1:])]
    made, i, walked = [], 0, 0.0
    for k in range(adet):
        goal = sum(steps) * k / adet
        while walked + steps[i] < goal:
            walked += steps[i]
            i += 1
        t = (goal - walked) / max(steps[i], 1e-9)
        made.append(tuple(a + (b - a) * t for a, b in zip(ends[i], ends[i + 1])))
    return made


def baklava(m, yaricap, alt, sira, boy, adet, kabarik, paint, matrix=None, atla=None):
    """Dönel bir gövdenin üstüne şaşırtmalı, kabarık baklava dilimleri dizer. yaricap(z) gövdenin yarıçapı, atla(x, z) boş kalacak yer."""
    top = alt + boy * (sira - 0.5)
    for row in range(sira):
        z = alt + boy * row
        for k in range(adet):
            middle = 2 * math.pi * (k + 0.5 * (row % 2)) / adet
            if atla and math.sin(middle) < 0 and atla(yaricap(z) * math.cos(middle), z):
                continue
            rings = []
            for share, lift in ((0.95, -0.35), (0.88, 0.50), (0.62, 0.90), (0.0, 1.0)):
                spots = []
                for da, dz in ((1, 0), (0, 1), (-1, 0), (0, -1)) if share else ((0, 0),):
                    h = min(top, max(alt - boy * 0.5, z + dz * boy * share))
                    a, r = middle + da * share * math.pi / adet, yaricap(h) + kabarik * lift
                    spots.append(m.bm.verts.new((r * math.cos(a), r * math.sin(a), h)))
                rings.append(spots)
            m._finish(m._stitch(rings, 4), paint, matrix)


def puf(m, r, paint, matrix, n=10):
    """Patlamış mısır yığınının bir kabarığı: altı yığına gömülü, açık yarım top; matrix'in önüne bakar."""
    rings = [[m.bm.verts.new((r * math.cos(t) * math.cos(u), r * (0.28 - math.sin(t)), r * math.cos(t) * math.sin(u))) for u in (2 * math.pi * s / n for s in range(n))] for t in (math.radians(-10), math.radians(25), math.radians(58))]
    m._finish(m._stitch(rings + [[m.bm.verts.new((0, -0.72 * r, 0))]], n), paint, matrix)


@item(kutle=0.02, malzeme="yumusak", kure=0.015, tasinir=True, yenir=True)
def misir(m):
    """Tek patlamış mısır."""
    for x, y, z, r, paint in ((0, 0, 0.0185, 0.0098, "krema"), (0.0088, 0.0020, 0.0150, 0.0084, "krema"), (-0.0080, 0.0042, 0.0158, 0.0086, "krema"), (0.0012, -0.0090, 0.0144, 0.0080, "krema"), (0.0, 0.0040, 0.0070, 0.0068, "limonata")):
        m.ball(r, (x, y, z), paint, segments=12)


@item(malzeme="metal", katman="sabit")
def misir_makinesi(m):
    """Tezgâh üstü patlamış mısır makinesi: önü açık, içi mısır dolu; burnu patiyle basılan kalp düğme."""
    old = set(m.bm.faces)
    m.box((0.340, 0.290, 0.143), (0, 0, 0.0795), "seker", radius=0.026, steps=4)
    duzle(m, old)
    for x in (-0.130, 0.130):
        for y in (-0.105, 0.105):
            m.lathe([(0, 0), (0.0200, 0), (0.0220, 0.0100), (0, 0.0100)], "beyaz", segments=14, matrix=move(x, y))
    surat(m, 0.300, "mutlu", move(0, -0.1450, 0.0800), agiz=None, kabarik=0.70, n=26)
    kabart(m, kalp_cizgisi(0.1040, 44), 0.0035, "beyaz", move(0, -0.1450, 0.0750), pah=0.06)
    sisir(m, kalp_cizgisi(0.0840, 44), 0.0125, "elma", move(0, -0.1475, 0.0750), kat=4, daralma=0.34)
    # Cam bölme: dört direk, üç cam, önde alçak bir çubuk
    for x in (-0.150, 0.150):
        for y in (-0.120, 0.120):
            m.tube([(x, y, 0.146), (x, y, 0.372)], 0.0090, "beyaz", sides=12)
        m.box((0.0040, 0.226, 0.216), (x, 0, 0.260), "cam_seffaf", radius=0, steps=1)
        m.hull_box((0.0100, 0.250, 0.220), (x, 0, 0.260))
    m.box((0.286, 0.0040, 0.216), (0, 0.120, 0.260), "cam_seffaf", radius=0, steps=1)
    m.tube([(-0.150, -0.120, 0.176), (0.150, -0.120, 0.176)], 0.0070, "beyaz", sides=10)
    # Mısır yığını: tepeciğin üstünde irili ufaklı kabarıklar, aralarında sarı kabuklar
    m.loft([(0.136, 0.106, 0.149), (0.133, 0.103, 0.162), (0.104, 0.081, 0.183), (0.056, 0.044, 0.196), (0, 0, 0.200)], "krema", power=2.8, segments=24)
    rng, puffs = random.Random(8), []
    for k in range(70):
        t, a = ((k + 0.5) / 70) ** 0.46, k * 2.39996
        # Süperelips: köşelere de mısır dolsun
        size = (abs(math.cos(a)) ** 3 + abs(math.sin(a)) ** 3) ** (-1 / 3)
        shell = k % 6 == 3
        puffs.append((0.0085 if shell else rng.uniform(0.0125, 0.0180), "limonata" if shell else "beyaz" if k % 3 == 0 else "krema", otur(m, move(0.1325 * t * size * math.cos(a), 0.1025 * t * size * math.sin(a), 0) @ YUKARI)))
    for r, paint, spot in puffs:
        puf(m, r, paint, spot)
    # Tavandan sarkan kazan
    m.tube([(0, 0.020, 0.300), (0, 0.020, 0.375)], 0.0060, "beyaz", sides=8)
    cevir(m, [(0, 0.2680), (0.0300, 0.2690), (0.0440, 0.2800, 0.006), (0.0460, 0.3060), (0.0500, 0.3090, 0.002), (0.0480, 0.3130), (0.0200, 0.3200), (0, 0.3210)], "seker", 18, move(0, 0.020))
    # Tente: çizgili, etekleri taraklı
    count, stripe = 96, 4
    roof = esit_aralik(kutu_cizgisi(0.360, 0.320, 0.040, 6), count)

    def row(share, z, wave=0.0):
        made = []
        for k, (x, y) in enumerate(roof):
            made.append(m.bm.verts.new((x * share, y * share, z - wave * math.sin(math.pi * ((k % stripe) / stripe)))))
        return made
    rows = [[m.bm.verts.new((0, 0, 0.362))], row(0.970, 0.362), row(0.985, 0.3440, 0.0100), row(1.0, 0.3425, 0.0110), row(1.0, 0.368), row(0.970, 0.384), row(0.860, 0.406), row(0.700, 0.424), row(0.560, 0.4330), [m.bm.verts.new((0, 0, 0.4335))]]
    seritli(m, rows, lambda k, line: "beyaz" if (k // stripe) % 2 or line > 7 else "elma")
    kulakciklar(m, 0.0820, 0.0800, 0.150, "beyaz", "seker", move(0, 0, 0.4230), yatik=13, n=20)
    m.hull_box((0.340, 0.290, 0.150), (0, 0, 0.075))
    m.hull_box((0.300, 0.0100, 0.220), (0, 0.120, 0.260))
    m.hull([(x * s, y * s, z) for s, z in ((1.0, 0.350), (1.0, 0.372), (0.58, 0.4325)) for x, y in ((-0.180, -0.150), (0.180, -0.150), (0.180, 0.150), (-0.180, 0.150))])
    m.hull([(x * s, y * s, z) for s, z in ((1.0, 0.150), (1.0, 0.180), (0.62, 0.212)) for x, y in ((-0.140, -0.100), (0.140, -0.100), (0.140, 0.112), (-0.140, 0.112))])


@item(malzeme="metal", katman="sabit")
def kurabiye_tepsisi(m):
    """Pati basılmayı bekleyen altı hamurlu fırın tepsisi; kulpları kalp."""
    old = set(m.bm.faces)

    def edge(inset, z):
        return [m.bm.verts.new((x, y, z)) for x, y in kutu_cizgisi(0.472 - 2 * inset, 0.352 - 2 * inset, 0.050 - inset, 6)]
    rows = [edge(0.024, 0), edge(0.0195, 0.0015), edge(0.0040, 0.0265), edge(0.0, 0.0280), edge(0.0008, 0.0300), edge(0.0050, 0.0302), edge(0.0110, 0.0280), edge(0.0260, 0.0085), edge(0.0320, 0.0075)]
    m._finish(m._stitch(rows, 28) + [m.bm.faces.new(rows[0]), m.bm.faces.new(rows[-1])], "bebek_mavi", None)
    duzle(m, old)
    for s in (-1, 1):
        m.tube([(s * max(0.2300, 0.2330 + y), x, 0.0265) for x, y in kalp_cizgisi(0.060, 30)], 0.0046, "pirinc", sides=8, closed=True)
    paper = esit_aralik(kutu_cizgisi(0.404, 0.286, 0.012, 2), 144)
    middle = [(x * (1 + 0.010 * math.cos(math.pi * k / 2)), y * (1 + 0.014 * math.cos(math.pi * k / 2))) for k, (x, y) in enumerate(paper)]
    plaka(m, middle, 0.0070, 0.0090, "beyaz", pah=0.0005, kat=1)
    for x in (-0.16, 0, 0.16):
        for y in (-0.085, 0.085):
            cevir(m, [(0, 0.0085), (0.0500, 0.0085), (0.0555, 0.0125, 0.003), (0.0550, 0.0180), (0.0520, 0.0212), (0.0480, 0.0220), (0, 0.0220)], "hamur", 36, move(x, y))
            m.hull_rings([(0.0535, 0.004), (0.0550, 0.014), (0.0490, 0.0220)], sides=16, center=(x, y))
    m.hull_box((0.428, 0.308, 0.0085), (0, 0, 0.00425))
    for s in (-1, 1):
        m.hull([(s * x, y, z) for x, z in ((0.208, 0), (0.214, 0.008), (0.226, 0.029), (0.236, 0.029), (0.218, 0)) for y in (-0.161, 0.161)])
        m.hull([(x, s * y, z) for y, z in ((0.148, 0), (0.154, 0.008), (0.166, 0.029), (0.176, 0.029), (0.158, 0)) for x in (-0.221, 0.221)])


@item(malzeme="plastik", katman="sabit")
def blender_makinesi(m):
    """Ördek biçimli blender: düğmesi göbeğinde, geniş ağızlı haznesinin içi boş."""
    m.lathe([(0, 0.001), (0.0980, 0.001)] + curve([(0.1040, 0), (0.1140, 0.008), (0.1185, 0.034), (0.1165, 0.074), (0.1075, 0.114), (0.0985, 0.144), (0.0920, 0.158)], 3) + [(0.0840, 0.1630), (0, 0.1630)], "limonata", segments=44)
    yuz_kondur(m, 0.1150, move(0, 0, 0.1230), agiz=None, n=22)
    m.loft([(0.0150, 0.0060, -0.0040), (0.0215, 0.0100, 0.0), (0.0190, 0.0090, 0.0050), (0.0090, 0.0050, 0.0085), (0, 0, 0.0095)], "turuncu", segments=20, matrix=move(0, -0.1100, 0.1120) @ turn("X", 78))
    kondur(m, lambda g: kabart(g, oval_cizgisi(0.0370, 0.0370, 36), 0.0040, "beyaz", pah=0.10), move(0, 0, 0.0600), gom=0.0008)
    kondur(m, lambda g: mercek(g, 0.0280, 0.0280, 0.0110, "cilek", n=30, kat=4), move(0, 0, 0.0600))
    kondur(m, lambda g: kalpcik(g, 0.0260, 0.0022, "beyaz"), move(0, 0, 0.0600), gom=0.0006)
    for s in (-1, 1):
        m.loft([(0.0120, 0.0050, -0.0300), (0.0220, 0.0085, -0.0180), (0.0270, 0.0100, 0.0), (0.0200, 0.0085, 0.0170), (0.0080, 0.0045, 0.0280), (0, 0, 0.0310)], "limonata", segments=18, matrix=move(s * 0.1130, -0.0060, 0.0800) @ turn("Z", s * 82) @ turn("Y", s * -24))
        foot = move(s * 0.0480, -0.1040, 0) @ turn("Z", s * 16)
        m.loft([(0.0230, 0.0220, 0), (0.0260, 0.0250, 0.0040), (0.0200, 0.0190, 0.0110), (0, 0, 0.0140)], "turuncu", segments=16, matrix=foot)
        for k in (-1, 0, 1):
            m.ball(1.0, (k * 0.0155, -0.0190 + 0.0040 * abs(k), 0.0056), "turuncu", scale=(0.0092, 0.0100, 0.0056), segments=10, matrix=foot)
    glass = [(0, 0.1622), (0.0860, 0.1622), (0.0915, 0.1660, 0.003), (0.0945, 0.1900), (0.0970, 0.2600), (0.1010, 0.3360), (0.1000, 0.3385), (0.0970, 0.3360), (0.0925, 0.2600), (0.0900, 0.1900), (0.0870, 0.1740, 0.004), (0, 0.1700)]
    m.lathe(glass, "cam_seffaf", segments=36)
    m.tube(ring(0.0992, 0.3370, 36), 0.0034, "cilek", sides=8, closed=True)
    m.tube(curve([(0.0960, 0, 0.3080), (0.1160, 0, 0.3060), (0.1210, 0, 0.2720), (0.1150, 0, 0.2360), (0.0940, 0, 0.2280)], 4), 0.0068, "cilek", sides=10, flat=0.8, wide=(0, 1, 0))
    for z, big in ((0.2060, 0.0150), (0.2440, 0.0190), (0.2860, 0.0230)):
        kondur(m, lambda g: kabart(g, kalp_cizgisi(big, 22), 0.0010, "cilek", kat=1, ic=1), move(0, 0, z), gom=0.0001, uzak=0.2)
    sisir(m, cicek_cizgisi(0.0620, 4, 36), 0.0050, "beyaz", move(0, 0, 0.1712) @ YUKARI, kat=2, daralma=0.40, orta=(0, 0))
    m.hull_rings([(0.1060, 0), (0.1180, 0.0300), (0.1160, 0.0740), (0.0920, 0.1580), (0.0900, 0.1710)])
    for k in range(8):
        m.hull_box((0.0800, 0.0060, 0.1700), (0, -0.0965, 0.2540), turn("Z", 45 * k + 22.5))


# --- Yeni yiyecekler ------------------------------------------------------------

@item(kutle=0.05, malzeme="yumusak", kure=0.026, tasinir=True, yenir=True)
def cilek_tane(m):
    """Tek çilek."""
    cilek(m, 0.054, move(0, 0, 0.0272))


@item(kutle=0.22, malzeme="yumusak", tasinir=True, yenir=True)
def karpuz(m):
    """Gülen karpuz dilimi; kabuğunun üstünde dik durur."""
    def layer(low, high, thick, paint, pah):
        def at(x, lift):
            return x, 0.0010 + 0.0190 * (abs(x) / 0.084) ** 2.2 + lift
        def wide(lift):
            return 0.0845 - lift * 0.86
        bottom = [at(wide(low) * (k / 8 - 1), low) for k in range(17)]
        if high is None:
            line = yuvarla([bottom[0], bottom[4], bottom[8], bottom[12], bottom[16], (0.0085, 0.0995), (-0.0085, 0.0995)], 0.30, 4)
        else:
            line = bottom + [at(wide(high) * (1 - k / 8), high) for k in range(17)]
        plaka(m, line, -thick / 2, thick / 2, paint, turn("X", 90), pah=pah, kat=2)
    layer(0.0, 0.0110, 0.0500, "yaprak", 0.0040)
    layer(0.0095, 0.0170, 0.0480, "beyaz", 0.0015)
    layer(0.0160, None, 0.0470, "cilek", 0.0042)
    surat(m, 0.0720, "gulen", move(0, -0.0234, 0.0480))
    for side, spots in ((0, ((-0.0560, 0.0400, 30), (0.0560, 0.0400, -30), (-0.0130, 0.0790, 12), (0.0140, 0.0800, -12), (0, 0.0265, 0))), (180, ((-0.0480, 0.0400, 24), (0.0, 0.0400, 0), (0.0480, 0.0400, -24), (-0.0230, 0.0600, 12), (0.0230, 0.0600, -12), (0, 0.0790, 0)))):
        for x, z, lean in spots:
            m.ball(1.0, (0, 0, 0), "goz_siyah", scale=(0.0020, 0.0012, 0.0034), segments=8, matrix=turn("Z", side) @ move(x, -0.0236, z) @ turn("Y", -lean))
    m.hull([(x, y, z) for x, z in ((-0.045, 0), (0.045, 0), (0.081, 0.022), (0.011, 0.0985), (-0.011, 0.0985), (-0.081, 0.022)) for y in (-0.024, 0.024)])


@item(kutle=0.6, malzeme="ahsap")
def ananas(m):
    """Gülümseyen ananas; kabuğu baklava dilimli."""
    side = curve([(0.0300, 0), (0.0470, 0.0110), (0.0555, 0.0420), (0.0565, 0.0800), (0.0510, 0.1200), (0.0370, 0.1470)], 3)

    def radius(z):
        return next(r0 + (r1 - r0) * (z - z0) / (z1 - z0) for (r0, z0), (r1, z1) in zip(side, side[1:]) if z0 <= z <= z1)
    m.lathe([(0, 0.0010)] + side + [(0.0160, 0.1550), (0, 0.1560)], "turuncu", segments=22)
    # Yüzü düz bir yamanın üstünde; çevresini kabarık baklavalar sarar
    kondur(m, lambda g: kabart(g, oval_cizgisi(0.0410, 0.0290, 36), 0.0044, "ordek", pah=0.10, kat=3), move(0, 0, 0.0740), gom=0.0004)
    yuz_kondur(m, 0.0720, move(0, 0, 0.0750), "gulen", kabarik=1.1)
    baklava(m, radius, 0.0135, 11, 0.0118, 11, 0.0031, "ordek", atla=lambda x, z: (x / 0.0400) ** 2 + ((z - 0.0740) / 0.0270) ** 2 < 0.92)
    for count, long, wide, lean, first in ((7, 0.0620, 0.0270, 58, 0), (6, 0.0760, 0.0260, 32, 25), (4, 0.0840, 0.0230, 11, 10)):
        for k in range(count):
            leaf = move(0, 0, 0.1500) @ turn("Z", first + 360 * k / count) @ turn("X", lean)
            bend = 0.30 * long
            m.loft([(wide * 0.36, 0.0040, 0, 0, 0), (wide * 0.50, 0.0046, long * 0.28, 0, -bend * 0.05), (wide * 0.42, 0.0040, long * 0.58, 0, -bend * 0.24), (wide * 0.22, 0.0028, long * 0.84, 0, -bend * 0.60), (0, 0, long, 0, -bend)],
                   "yaprak_acik", segments=8, matrix=leaf)
    m.hull_rings([(0.0330, 0), (0.0480, 0.012), (0.0580, 0.050), (0.0570, 0.090), (0.0380, 0.150)])
    m.hull_rings([(0.0300, 0.150), (0.0450, 0.190), (0.0160, 0.232)], sides=10)


@item(kutle=0.05, malzeme="yumusak", tasinir=True)
def aci_biber(m):
    """Çok kızgın kırmızı biber."""
    path = curve([(0.0400, 0, 0.0172), (0.0240, 0, 0.0174), (0.0020, 0, 0.0170), (-0.0220, 0.0020, 0.0140), (-0.0420, 0.0060, 0.0120), (-0.0580, 0.0110, 0.0165)], 4)
    m.tube(path, [0.0110, 0.0140, 0.0160, 0.0171, 0.0174, 0.0174, 0.0173, 0.0170, 0.0166, 0.0160, 0.0153, 0.0145, 0.0136, 0.0126, 0.0116, 0.0105, 0.0094, 0.0082, 0.0068, 0.0050, 0.0018], "elma", sides=20)
    cap = move(0.0370, 0, 0.0174) @ turn("Y", 90)
    cevir(m, [(0, -0.0040), (0.0165, -0.0040), (0.0162, 0.0010), (0.0125, 0.0060), (0.0052, 0.0085), (0, 0.0085)], "yaprak_acik", 40, cap,
          bicim=lambda a, r, z: (r, z - 0.0052 * max(0.0, (r - 0.012) / 0.0045) * (0.5 + 0.5 * math.cos(5 * a))))
    m.tube(curve([(0.0440, 0, 0.0174), (0.0530, 0, 0.0186), (0.0610, 0, 0.0240)], 3), [0.0040, 0.0036, 0.0033, 0.0031, 0.0031, 0.0034, 0.0038], "yaprak_acik", sides=10)
    yuz_kondur(m, 0.0400, move(0.0100, 0, 0.0182), "kizgin", kabarik=1.2)
    m.hull([(x, y, z) for x, w, h in ((0.0430, 0.0080, 0.0300), (0.0200, 0.0130, 0.0335), (-0.0200, 0.0120, 0.0280), (-0.0480, 0.0060, 0.0200)) for y, z in ((-w, 0.0004), (w, 0.0004), (-w * 1.15, h * 0.5), (w * 1.15, h * 0.5), (-w * 0.6, h), (w * 0.6, h))])


@item(kutle=0.35, malzeme="yumusak", yenir=True)
def jole(m):
    """Tabakta titreyen kedi biçimli jöle; içinde kalpler yüzer."""
    def petal(a, r, z):
        lobe = max(0.0, (r - 0.048) / 0.032) * (abs(math.cos(5 * a)) ** 0.8 - 0.62)
        return r * (1 + 0.060 * lobe), z + 0.0020 * lobe
    cevir(m, [(0, 0.002), (0.0400, 0.002), (0.0450, 0, 0.001), (0.0530, 0.0020, 0.003), (0.0785, 0.0110), (0.0790, 0.0132), (0.0770, 0.0138), (0.0530, 0.0062, 0.004), (0, 0.0055)], "beyaz", 60, bicim=petal)
    m.loft([(0.0500, 0.0450, 0.0062), (0.0570, 0.0515, 0.0120), (0.0610, 0.0550, 0.0330), (0.0590, 0.0530, 0.0610), (0.0520, 0.0465, 0.0850), (0.0390, 0.0345, 0.1010), (0.0200, 0.0175, 0.1090), (0, 0, 0.1110)], "cam_pembe", power=2.3, segments=40)
    old = set(m.bm.faces)
    kulakciklar(m, 0.0420, 0.0420, 0.0660, "cam_pembe", "yanak", move(0, 0, 0.0890), yatik=20, n=18)
    # Kulakların dibi açık: saydam gövdenin içinde taban yüzü görünmesin
    bmesh.ops.delete(m.bm, geom=[face for face in m.bm.faces if face not in old and len(face.verts) > 8], context="FACES_ONLY")
    yuz_kondur(m, 0.0880, move(0, 0, 0.0600), biyik=True)
    for x, y, z, big, lean in ((-0.028, 0.012, 0.036, 0.024, 20), (0.026, 0.016, 0.044, 0.028, -14), (0.000, 0.014, 0.082, 0.024, 6)):
        tombul(m, kalp_cizgisi(big, 18), big * 0.42, "cilek", move(x, y, z) @ turn("Y", lean), kat=2)
    for k in range(9):
        a = 2 * math.pi * (k + 0.5) / 9
        cevir(m, [(0, 0.004), (0.0098, 0.0050), (0.0108, 0.0090), (0.0076, 0.0128), (0.0080, 0.0150), (0.0036, 0.0192), (0, 0.0222)], "beyaz", 10, move(0.0670 * math.cos(a), 0.0640 * math.sin(a), 0.0030))
    m.hull_rings([(0.0440, 0), (0.0780, 0.0125)], sides=20)
    m.hull_rings([(0.0500, 0.008), (0.0570, 0.034), (0.0550, 0.061), (0.0370, 0.101), (0.0190, 0.110)], sides=14)


@item(kutle=0.12, malzeme="yumusak", tasinir=True, yenir=True)
def dondurma(m):
    """Yan yatmış külahta iki top dondurma; üstteki top uyuyan kedi. Külahın ucu -X'e bakar."""
    lie = move(-0.0790, 0, 0.0176) @ turn("Y", 78) @ turn("Z", -42)

    def radius(z):
        return 0.0030 + 0.0260 * z / 0.0800
    m.lathe([(0, 0), (0.0030, 0.0), (radius(0.0800), 0.0800), (0, 0.0800)], "kruvasan", segments=22, matrix=lie)
    baklava(m, radius, 0.0085, 9, 0.0092, 9, 0.0016, "hamur", lie)
    m.ball(0.0036, (0, 0, 0.0010), "kruvasan", segments=10, matrix=lie)

    def skirt(a, r, z):
        wave = max(0.0, (0.0830 - z) / 0.0100) * math.cos(6 * a + 0.6)
        return r + 0.0012 * wave, z + 0.0036 * wave
    cevir(m, [(0, 0.0760), (0.0290, 0.0760), (0.0345, 0.0770), (0.0360, 0.0815), (0.0335, 0.0855), (0.0350, 0.0930), (0.0340, 0.1060), (0.0290, 0.1180), (0.0200, 0.1260), (0, 0.1310)], "pembe", 36, lie, bicim=skirt)

    def skirt2(a, r, z):
        wave = max(0.0, (0.1230 - z) / 0.0080) * math.cos(5 * a)
        return r + 0.0010 * wave, z + 0.0026 * wave
    cevir(m, [(0, 0.1170), (0.0240, 0.1170), (0.0288, 0.1180), (0.0298, 0.1215), (0.0278, 0.1245), (0.0292, 0.1330), (0.0284, 0.1440), (0.0236, 0.1555), (0.0150, 0.1630), (0, 0.1665)], "beyaz", 32, lie, bicim=skirt2)
    yuz_kondur(m, 0.0460, lie @ move(0, 0, 0.1400), "uykulu", uzak=0.1, kabarik=1.1, yanak="pembe")
    kulakciklar(m, 0.0190, 0.0180, 0.0330, "beyaz", "pembe", lie @ move(0, 0, 0.1545), yatik=26, n=12)
    for k in range(9):
        a = k * 2.4 + 0.5
        spot = lie @ turn("Z", math.degrees(a)) @ move(0, 0, 0.0930 + 0.0230 * ((k * 5) % 9) / 9) @ turn("Y", 40 * k)
        kondur(m, lambda g: mercek(g, 0.0011, 0.0034, 0.0014, "kruvasan" if k % 2 else "beyaz", n=8, kat=1), spot, gom=0.0002, uzak=0.06)
    m.hull([(x, y, 0.0) for x in (-0.012, 0.030) for y in (-0.019, 0.019)] + [(x, y, z) for x, r, z in ((0.006, 0.0350, 0.0360), (0.030, 0.0330, 0.0400), (0.062, 0.0280, 0.0465)) for y in (-r, r)]
           + [(0.004, y, 0.0700) for y in (-0.012, 0.012)] + [(0.050, y, 0.0740) for y in (-0.012, 0.012)] + [(0.052, y, 0.0190) for y in (-0.012, 0.012)] + [(-0.080, y, z) for y in (-0.004, 0.004) for z in (0.0145, 0.0210)])


@item(kutle=0.08, malzeme="yumusak", tasinir=True, yenir=True)
def donut(m):
    """Kreması kenarından akan, şekerlemeli donut."""
    middle, wide, tall, up, count = 0.0300, 0.0172, 0.0164, 0.0166, 48
    dough = [[m.bm.verts.new(((middle + wide * math.cos(t)) * math.cos(a), (middle + wide * math.cos(t)) * math.sin(a), up + tall * math.sin(t))) for a in (2 * math.pi * k / count for k in range(count))]
             for t in (2 * math.pi * j / 14 for j in range(14))]
    m._finish(m._stitch(dough + [dough[0]], count), "kruvasan", None)
    cream, steps = [], 11
    for j in range(steps + 1):
        row = []
        for k in range(count):
            a = 2 * math.pi * k / count
            low = math.radians(4 - 17 * math.sin(4 * a + 0.4) - 9 * math.sin(7 * a))
            high = math.pi - math.radians(24 + 9 * math.sin(5 * a + 1.0))
            t = low + (high - low) * (0 if j == 0 else 1 if j == steps else (j - 1) / (steps - 2))
            lift = -0.0008 if j in (0, steps) else 0.0009 if j in (1, steps - 1) else 0.0019
            row.append(m.bm.verts.new(((middle + (wide + lift) * math.cos(t)) * math.cos(a), (middle + (wide + lift) * math.cos(t)) * math.sin(a), up + (tall + lift) * math.sin(t))))
        cream.append(row)
    m._finish(m._stitch(cream, count), "renkli", None)
    for k in range(27):
        a, t = k * 2.39996, math.radians(48 + 84 * ((k * 7) % 27) / 27)
        spot = turn("Z", math.degrees(a)) @ move((middle + (wide + 0.0024) * math.cos(t)), 0, up + (tall + 0.0024) * math.sin(t)) @ turn("Y", 90 - math.degrees(t)) @ turn("Z", 67 * k)
        m.ball(1.0, (0, 0, 0), ("beyaz", "limonata", "bebek_mavi")[k % 3], scale=(0.0036, 0.0012, 0.0011), segments=6, matrix=spot)
    m.hull_rings([(0.0380, 0.0002), (0.0465, 0.0100), (0.0470, 0.0230), (0.0390, 0.0345)])


@item(kutle=0.25, malzeme="yumusak", tasinir=True, yenir=True)
def sosis_dizi(m):
    """Dört boğum sosis; her boğumun keyfi başka."""
    half, spots = 0.0350, []
    for k, mood in enumerate(("mutlu", "uykulu", "saskin", "gulen")):
        x, y, lean = (k - 1.5) * 0.0745, 0.0042 * (1 if k % 2 else -1), 7 * (1 if k % 2 else -1)
        spot = move(x, y, 0.0192) @ turn("Z", lean)
        spots.append((spot, mood))
        rows = []
        for u in (-1.0, -0.97, -0.88, -0.70, -0.45, -0.15, 0.15, 0.45, 0.70, 0.88, 0.97, 1.0):
            r = 0.0192 * (1 - abs(u) ** 3.4) ** 0.46 if abs(u) < 1 else 0.0
            rows.append((max(r, 0.0050), max(r, 0.0050), u * half, 0, 0.0030 * (1 - u * u) - 0.0015))
        m.loft(rows, "kiremit", segments=16, matrix=spot @ turn("Y", 90))
    for k in range(5):
        # Boğumlar: iki uçta düğüm, aralarda büzgü
        end = k in (0, 4)
        x = (k - 2) * 0.0745
        m.ball(1.0, (x * (0.975 if end else 1.0), 0, 0.0192), "yanak", scale=(0.0062 if end else 0.0052, 0.0066, 0.0066), segments=10)
    for spot, mood in spots:
        yuz_kondur(m, 0.0400, spot @ move(0, 0, 0.0030) @ turn("X", -24), mood, gom=0.0002, uzak=0.05, kabarik=1.2)
    m.hull([(x, y, z) for x, y, z in ((s * 0.146, t * 0.010, h) for s in (-1, 1) for t in (-1, 1) for h in (0.012, 0.026))] + [(s * 0.128, t * w, h) for s in (-1, 1) for t in (-1, 1) for w, h in ((0.0140, 0.0), (0.0220, 0.0190), (0.0120, 0.0380))])


def tabaktaki_balik(m):
    """Kocaman gülümseyen balık ve limon dilimleri."""
    lay = move(-0.0060, 0.0130, 0.0130) @ YUKARI
    # Kuyruk yatık bir kalp: sivri ucu gövdenin içinde
    tombul(m, [(0.0690 + z, x * 1.10) for x, z in kalp_cizgisi(0.0800, 36)], 0.0260, "yanak", lay @ move(0, -0.0050, 0), kat=3, daralma=0.34, orta=(0.0740, 0))
    rows = []
    for k in range(-5, 6):
        a = math.pi / 2 * k / 5
        size = math.cos(a) ** 0.72
        rows.append([m.bm.verts.new((-0.0180 + 0.0740 * size * math.cos(u) * (1 - 0.10 * math.cos(u)), -(0.0245 if a > 0 else 0.0135) * math.sin(a), 0.0470 * size * math.sin(u) * (1 - 0.16 * max(0.0, math.cos(u)) ** 2))) for u in (2 * math.pi * t / 40 for t in range(40))] if size > 0.02 else [m.bm.verts.new((-0.0180, -(0.0245 if a > 0 else 0.0135) * math.sin(a), 0))])
    m._finish(m._stitch(rows, 40), "turuncu", lay @ move(0, -0.0080, 0))
    top = lay @ move(0, -0.0080, 0)
    # Sırt ve karın yüzgeçleri
    tombul(m, yuvarla([(-0.0420, 0.0360), (0.0200, 0.0340), (0.0230, 0.0520), (0.0060, 0.0610), (-0.0200, 0.0560)], 0.35, 3), 0.0110, "yanak", top, kat=2, daralma=0.30)
    tombul(m, yuvarla([(-0.0150, -0.0340), (0.0190, -0.0320), (0.0270, -0.0500), (0.0170, -0.0580), (0.0020, -0.0550)], 0.40, 3), 0.0110, "yanak", top, kat=2, daralma=0.30)
    kondur(m, lambda g: kabart(g, oval_cizgisi(0.0150, 0.0090, 20), 0.0048, "yanak", pah=0.30, kat=3, ic=1), top @ turn("X", 24) @ move(0.0130, 0, -0.0060) @ turn("Y", 16), uzak=0.1)
    for x, z in ((0.0060, 0.0170), (0.0220, 0.0100), (0.0240, 0.0230)):
        kondur(m, lambda g: g.tube([(x + 0.0062 * math.cos(a), 0, z + 0.0062 * math.sin(a)) for a in (math.pi * (0.62 + 0.76 * t / 6) for t in range(7))], 0.0011, "yanak", sides=5), top, uzak=0.1, gom=-0.0002)
    yuz_kondur(m, 0.0700, top @ turn("X", 40) @ move(-0.0400, 0, 0.0020), "kahkaha", uzak=0.1, n=18)
    for x, y, z, lean in ((0.0400, -0.0560, 0.0100, 20), (0.0130, -0.0610, 0.0105, -30)):
        slice_at = move(x, y, z) @ turn("X", -8) @ turn("Z", lean)
        cevir(m, [(0, 0), (0.0165, 0), (0.0180, 0.0012), (0.0180, 0.0044), (0.0165, 0.0056), (0, 0.0056)], "ordek", 22, slice_at)
        for k in range(6):
            wedge = [(0.0022 * math.cos(math.pi / 6) + 0.0118 * r * math.cos(b), 0.0118 * r * math.sin(b)) for r, b in ((0.10, 0.0), (1.0, -0.40), (1.08, 0.0), (1.0, 0.40))]
            sisir(m, yuvarla(wedge, 0.25, 1), 0.0009, "beyaz", slice_at @ move(0, 0, 0.0055) @ turn("Z", 60 * k) @ YUKARI, kat=1, daralma=0.15)


@item(pieces=9, seed=31, kutle=0.5, malzeme="seramik", kirilma=2.2, yenir=True, whole=(tabaktaki_balik,))
def balik_tabagi(m):
    """Oval tabakta kocaman gülümseyen balık."""
    def lace(r, z, lift=0.0):
        made = []
        for k in range(60):
            a = 2 * math.pi * k / 60
            wave = 1 + (0.022 * (abs(math.cos(6 * a)) ** 0.8 - 0.62) if r > 0.85 else 0.0)
            made.append(m.bm.verts.new((0.130 * r * wave * math.cos(a), 0.100 * r * wave * math.sin(a), z)))
        return made
    rows = [[m.bm.verts.new((0, 0, 0.0025))], lace(0.50, 0.0025), lace(0.53, 0.0), lace(0.56, 0.0), lace(0.62, 0.0030), lace(0.97, 0.0145), lace(1.0, 0.0165), lace(0.995, 0.0185), lace(0.96, 0.0185), lace(0.66, 0.0082), lace(0.56, 0.0066), [m.bm.verts.new((0, 0, 0.0062))]]
    m._finish(m._stitch(rows, 60), "beyaz", None)
    m.hull([(0.130 * r * math.cos(a), 0.100 * r * math.sin(a), z) for r, z in ((0.55, 0.0), (0.99, 0.0165)) for a in (2 * math.pi * k / 18 for k in range(18))])
    m.hull([(-0.0240 + 0.0740 * r * math.cos(a), 0.0130 + 0.0470 * r * math.sin(a), z) for r, z in ((0.80, 0.0080), (1.0, 0.0210), (0.80, 0.0370), (0.45, 0.0440)) for a in (2 * math.pi * k / 12 for k in range(12))])


@item(kutle=3.0, malzeme="metal")
def mikser(m):
    """Fil biçimli ayaklı mikser: hortumunun ucu çırpıcı."""
    m.loft([(0.0880, 0.1600, 0), (0.0930, 0.1660, 0.0050), (0.0930, 0.1660, 0.0160), (0.0860, 0.1590, 0.0270), (0.0700, 0.1420, 0.0300), (0, 0, 0.0305)], "lila", power=3.4, segments=36)
    m.loft([(0.0560, 0.0480, 0.0200, 0, 0.1060), (0.0480, 0.0420, 0.0600, 0, 0.1080), (0.0440, 0.0400, 0.1300, 0, 0.1040), (0.0480, 0.0480, 0.1900, 0, 0.0920), (0.0560, 0.0600, 0.2400, 0, 0.0780)], "lila", power=2.6, segments=28)
    m.puff((0.1500, 0.2660, 0.1420), (0, 0.0060, 0.2760), "lila", square=(0.86, 0.80), segments=36)
    for s in (-1, 1):
        ear = move(s * 0.0660, -0.0260, 0.2900) @ turn("Z", s * 58) @ turn("Y", s * 6)
        tombul(m, birlesik_cizgi([(s * 0.0330, 0.0060, 0.0480), (s * 0.0300, -0.0220, 0.0360)], 32, (s * 0.0320, 0)), 0.0200, "lila", ear, kat=3, daralma=0.34)
        sisir(m, birlesik_cizgi([(s * 0.0350, 0.0060, 0.0330), (s * 0.0320, -0.0160, 0.0250)], 28, (s * 0.0340, 0)), 0.0030, "yanak", ear @ move(0, -0.0092, 0), kat=2, daralma=0.30)
        cevir(m, [(0, 0), (0.0150, 0), (0.0145, 0.0060), (0, 0.0075)], "beyaz", 16, move(s * 0.0465, 0.1060, 0.1000) @ turn("Y", s * 90))
    yuz_kondur(m, 0.1260, move(0, 0, 0.2920), agiz=None, n=22)
    trunk = curve([(0, -0.1080, 0.2740), (0, -0.1400, 0.2620), (0, -0.1520, 0.2360), (0, -0.1360, 0.2120), (0, -0.1040, 0.2000), (0, -0.0800, 0.1880), (0, -0.0720, 0.1720)], 4)
    m.tube(trunk, [0.0290 - 0.0145 * min(1.0, k / 20) + 0.0010 * (k % 2) for k in range(25)], "lila", sides=18)
    cevir(m, [(0, -0.0050), (0.0165, -0.0050), (0.0175, 0.0030, 0.003), (0.0140, 0.0090), (0, 0.0090)], "seker", 20, move(0, -0.0720, 0.1690))
    for k in range(4):
        # Çırpıcının telleri
        m.tube([(0.0, 0, 0.1660), (0.0130, 0, 0.1480), (0.0250, 0, 0.1240), (0.0245, 0, 0.1060), (0.0120, 0, 0.0960), (0.0, 0, 0.0940)], 0.0017, "krom", sides=5, matrix=move(0, -0.0720) @ turn("Z", 90 * k))
    side = [(0.0420, 0.0300), (0.0520, 0.0340), (0.0720, 0.0600), (0.0810, 0.0960), (0.0830, 0.1380)]
    cevir(m, [(r, z) for r, z in kap(side, 0.0030, 2, foot=0.0320)], lambda c, n: "beyaz", 36, move(0, -0.0720))
    cevir(m, [(0.0800, 0.1370), (0.0830, 0.1350), (0.0865, 0.1390), (0.0830, 0.1425), (0.0798, 0.1395)], "seker", 36, move(0, -0.0720))
    cevir(m, [(0, 0.1130)] + [(0.0785 * k / 7, 0.1130 + 0.0042 * (1 - math.cos(math.pi * k)) * (1 - k / 9)) for k in range(1, 8)] + [(0.0785, 0.1080), (0, 0.1080)], "beyaz", 28, move(0, -0.0720))
    kondur(m, lambda g: kalpcik(g, 0.0380, 0.0040, "seker"), move(0, 0, 0.0900))
    m.hull([(x, y, z) for x, y, z in ((s * a, b, h) for s in (-1, 1) for a, b, h in ((0.0880, -0.1450, 0), (0.0700, -0.1640, 0), (0.0880, 0.1450, 0), (0.0700, 0.1640, 0), (0.0880, -0.1450, 0.0280), (0.0700, -0.1560, 0.0290), (0.0880, 0.1450, 0.0280), (0.0700, 0.1560, 0.0290)))])
    m.hull_box((0.0940, 0.0860, 0.2000), (0, 0.1020, 0.1300))
    m.hull([(s * a, y, z) for s in (-1, 1) for a, y, z in ((0.0500, -0.1250, 0.2760), (0.0700, -0.0900, 0.2760), (0.0700, 0.1050, 0.2760), (0.0500, 0.1380, 0.2760), (0.0440, -0.0900, 0.3380), (0.0440, 0.1050, 0.3380), (0.0440, -0.0900, 0.2120), (0.0440, 0.1050, 0.2120))])
    m.hull_rings([(0.0520, 0.0300), (0.0800, 0.0900), (0.0850, 0.1410)], center=(0, -0.0720))


def minik_kek(m, matrix, kagit, krema, n=12):
    """Az üçgenli kapkek; boyu 8 cm."""
    cevir(m, [(0, 0.001), (0.0225, 0.001), (0.0240, 0.0), (0.0310, 0.0340), (0.0290, 0.0350), (0, 0.0350)], kagit, 28, matrix, bicim=lambda a, r, z: (r + 0.0012 * math.cos(14 * a) * (r > 0.02), z))
    cevir(m, [(0, 0.0330), (0.0320, 0.0340), (0.0345, 0.0400), (0.0290, 0.0460), (0.0300, 0.0500), (0.0220, 0.0560), (0.0225, 0.0595), (0.0120, 0.0660), (0, 0.0710)], krema, 20, matrix)
    m.ball(0.0085, (0, 0, 0.0740), "cilek", segments=12, matrix=matrix)


KEK_YERI = [turn("Z", 120 * k) @ move(0, -0.0560, 0.0888) for k in range(3)]


def fanus_keki_1(m):
    minik_kek(m, KEK_YERI[0], "seker", "beyaz")


def fanus_keki_2(m):
    minik_kek(m, KEK_YERI[1], "limonata", "beyaz")


def fanus_keki_3(m):
    minik_kek(m, KEK_YERI[2], "bebek_mavi", "beyaz")


def fanus_ayagi(m):
    """Dantel kenarlı ayaklı tabak."""
    def lace(a, r, z):
        wave = max(0.0, (r - 0.120) / 0.018) * (abs(math.cos(9 * a)) ** 0.8 - 0.62)
        return r * (1 + 0.030 * wave), z + 0.0030 * wave
    cevir(m, [(0, 0.004), (0.0580, 0.004), (0.0640, 0, 0.002), (0.0660, 0.0050, 0.003), (0.0340, 0.0170, 0.008), (0.0165, 0.0320, 0.006), (0.0240, 0.0430, 0.006), (0.0170, 0.0540, 0.006), (0.0320, 0.0740), (0, 0.0760)], "beyaz", 28)
    cevir(m, [(0, 0.0760), (0.0320, 0.0740), (0.1290, 0.0815), (0.1370, 0.0870), (0.1380, 0.0910), (0.1340, 0.0920), (0.1250, 0.0890, 0.002), (0, 0.0890)], "beyaz", 72, bicim=lace)


@item(pieces=11, seed=33, kutle=1.2, malzeme="cam", kirilma=2.2, whole=(fanus_ayagi, fanus_keki_1, fanus_keki_2, fanus_keki_3))
def kek_fanusu(m):
    """Ayaklı kek standı; cam kubbesinin altında üç kapkek, tepesinde kedi başı tutaç."""
    outer = curve([(0.1165, 0.0886), (0.1175, 0.1300), (0.1130, 0.1750), (0.0960, 0.2150), (0.0620, 0.2420), (0.0200, 0.2520)], 3)
    inner = curve([(0.1130, 0.0886), (0.1140, 0.1300), (0.1096, 0.1735), (0.0930, 0.2120), (0.0600, 0.2380), (0.0190, 0.2480)], 2)
    m.lathe([(0, 0.2525)] + outer[::-1] + inner + [(0, 0.2485)], "cam_seffaf", segments=36)
    m.lathe([(0, 0.2490), (0.0140, 0.2500), (0.0100, 0.2580), (0.0110, 0.2640), (0, 0.2660)], "seker", segments=16)
    tombul(m, kedi_cizgisi(0.0500, 0.0440, 40), 0.0280, "seker", move(0, 0, 0.2800), kat=3, daralma=0.28, orta=(0, -0.002))
    surat(m, 0.0340, "uykulu", move(0, -0.0138, 0.2765), yanak="cilek")
    bagla(m)
    m.hull_rings([(0.0640, 0), (0.0650, 0.006), (0.0240, 0.040)])
    m.hull_rings([(0.0240, 0.040), (0.1300, 0.0815), (0.1370, 0.0905), (0.1180, 0.1300), (0.1130, 0.1750), (0.0960, 0.2150), (0.0620, 0.2420), (0.0200, 0.2540)])
    m.hull_box((0.0460, 0.0260, 0.0520), (0, 0, 0.2740))


@item(kutle=3.5, malzeme="ahsap", katman="mobilya")
def tabure_cilek(m):
    """Çilek minderli alçak tabure; yaprakları minderin altından sarkar."""
    for x in (-1, 1):
        for y in (-1, 1):
            m.tube([(x * 0.0880, y * 0.0880, 0.330), (x * 0.1160, y * 0.1160, 0.060), (x * 0.1222, y * 0.1222, 0.008)], [0.0200, 0.0180, 0.0165], "ahsap_acik", sides=14)
            m.tube([(x * 0.1172, y * 0.1172, 0.054), (x * 0.1170, y * 0.1170, 0.052), (x * 0.1218, y * 0.1218, 0.0080), (x * 0.1222, y * 0.1222, 0.0035)], [0.0170, 0.0200, 0.0190, 0.0160], "pudra", sides=14)
            m.hull([(x * (a + dx), y * (b + dy), z) for a, b, z in ((0.0880, 0.0880, 0.335), (0.1220, 0.1220, 0.0)) for dx in (-0.017, 0.017) for dy in (-0.017, 0.017)])
    m.tube(ring(0.1450, 0.1300, 40), 0.0100, "ahsap_acik", sides=10, closed=True)
    m.lathe([(0, 0.3240), (0.1100, 0.3240), (0.1400, 0.3340), (0.1520, 0.3440), (0, 0.3480)], "ahsap_acik", segments=36)
    m.lathe([(0, 0.3400), (0.1350, 0.3400)] + curve([(0.1520, 0.3430), (0.1690, 0.3580), (0.1760, 0.3800), (0.1730, 0.4060), (0.1600, 0.4280), (0.1380, 0.4420), (0.1000, 0.4490)], 3) + [(0.0400, 0.4510), (0, 0.4500)], "cilek", segments=48)
    for count, r, z, lean, first in ((14, 0.1700, 0.3830, 0, 0), (14, 0.1520, 0.4260, 48, 12.8), (9, 0.1060, 0.4480, 82, 6), (4, 0.0480, 0.4500, 90, 28)):
        for k in range(count):
            kondur(m, lambda g: mercek(g, 0.0046, 0.0074, 0.0030, "limonata", n=10, kat=1), turn("Z", first + 360 * k / count) @ move(0, -r, z) @ turn("X", -lean), uzak=0.05)
    for k in range(9):
        # Çanak yaprakları minderin dibini sarar, uçları hafifçe dışa kıvrılır
        rows = [(0.0470 * (0.62 + 0.38 * math.sin(math.pi * min(1.0, t / 0.5))) * (1 - max(0.0, (t - 0.34) / 0.66) ** 2.3), 0.0054 * (1 - 0.6 * t), 0.0740 * t, 0, -0.0420 * t * (1 - t)) for t in (0.0, 0.12, 0.26, 0.42, 0.56, 0.70, 0.82, 0.92, 0.975)]
        m.loft(rows + [(0, 0, 0.0745, 0, 0)], "yaprak_acik", segments=10, matrix=turn("Z", 40 * k + 20) @ move(0, -0.1280, 0.3440) @ turn("X", 142))
    m.hull_rings([(0.1380, 0.3300), (0.1700, 0.3600), (0.1750, 0.3850), (0.1600, 0.4270), (0.1300, 0.4450), (0.0900, 0.4495)], sides=20)
