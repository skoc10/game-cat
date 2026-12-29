"""Görevlerin istediği özel eşyalar ve duvarları, yerleri dolduran süsler."""

import math

import bmesh
import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

from items_base import (birlesik_cizgi, cicek_cizgisi, dalga, dilimli, etek, iceri, kabart, kalp_cizgisi, kedi_basi, kose, kulakcik, oval, pati_ayak, patik, plaka, sisman, uzuv, yaprakcik, yastik, yigin,
                        yildiz_cizgisi, yokla, yumusat, yuvar, yuvarla, yuzcuk)
from items_kitchen import pasta, pasta_keki
from kawaii import ON, YUKARI
from registry import arc, item, move, turn
from shapes import PALETTE, Model, clear_scene, curve

# Taşıma kutusu kawaii renklere boyanmadı: eski renkleri burada kendi adlarıyla durur.
PALETTE["kafes_krem"] = ((0.96, 0.90, 0.78), 0.35, 0.0, 1.0)
PALETTE["kafes_lila"] = ((0.70, 0.61, 0.80), 0.55, 0.0, 1.0)
PALETTE["kafes_elma"] = ((0.74, 0.14, 0.13), 0.28, 0.0, 1.0)


# --- Isırılmış pasta --------------------------------------------------------------------

def adalar(bm):
    """Birbirine değmeyen yüz kümeleri."""
    left, made = set(bm.faces), []
    while left:
        stack, island = [left.pop()], []
        while stack:
            face = stack.pop()
            island.append(face)
            near = {other for edge in face.edges for other in edge.link_faces if other in left}
            left -= near
            stack += near
        made.append(island)
    return made


def carve(m, bites, paint):
    """Modelden küre biçiminde lokmalar koparır; açılan yüz paint rengini alır. bites: (merkez, yarıçap).

    Lokmaya değen krema, çilek gibi küçük süsler bütünüyle gider: yarım süsün içi kek renginde görünmesin."""
    eaten, small = [], []
    for island in adalar(m.bm):
        spots = [vert.co for face in island for vert in face.verts]
        low, high = [Vector(pick(p[i] for p in spots) for i in range(3)) for pick in (min, max)]
        if max(high - low) < 0.060:
            small.append((island, low, high))
            if any((p - center).length < radius + 0.002 for p in spots for center, radius in bites):
                eaten.append((low, high))
    for island, low, high in small:
        middle = (low + high) / 2
        if any(all(a[i] - 0.005 <= middle[i] <= b[i] + 0.005 for i in range(3)) for a, b in eaten):
            bmesh.ops.delete(m.bm, geom=island, context="FACES")
    clear_scene()
    body = m.to_object()
    cutter = Model("lokma")
    for center, radius in bites:
        cutter.ball(radius, center, paint, segments=22)
    cutter = cutter.to_object()
    cut = body.modifiers.new("isirik", "BOOLEAN")
    cut.operation, cut.object, cut.solver, cut.use_self, cut.material_mode = "DIFFERENCE", cutter, "EXACT", True, "TRANSFER"
    made = body.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    m.bm.free()
    m.bm = bmesh.new()
    m.bm.from_mesh(made)
    m.materials[:] = [material.name.split(".")[0] for material in made.materials]


def isirilmis_kek(m):
    """Kekin ön kenarından art arda üç lokma. Yerleri kekin o günkü biçiminden bulunur; tabakta kırıntılar, kremanın üstünde bir pati izi kalır."""
    cake, plate = Model("kek"), Model("tabak")
    pasta_keki(cake)
    pasta(plate)
    tree = BVHTree.FromBMesh(cake.bm)
    low, high = min(v.co.z for v in cake.bm.verts), max(v.co.z for v in cake.bm.verts)
    walls = []
    for k in range(48):
        z = low + (high - low) * (k + 0.5) / 48
        hit = tree.ray_cast(Vector((0.012, -0.5, z)), Vector((0, 1, 0)))[0]
        if hit is not None:
            walls.append((hit.y, z))
    front = min(y for y, _ in walls)
    brim = max(z for y, z in walls if y < front + 0.010)
    pasta_keki(m)
    jam = lambda c, n: "cilek" if 0.40 < (c.z - low) / (brim - low) < 0.55 else "hamur"
    carve(m, [(Vector((x, front + deep, brim - down)), r) for x, deep, down, r in ((-0.0400, 0.004, 0.004, 0.0290), (0.0040, 0.010, 0.006, 0.0380), (0.0480, 0.004, 0.004, 0.0290))], jam)
    spot = move(0, 0, brim) @ YUKARI
    ground = yokla(plate, spot, 0.0)
    rim = max(math.hypot(v.co.x, v.co.y) for v in plate.bm.verts)
    for angle, share, r in ((-110, 0.70, 0.0050), (-101, 0.40, 0.0036), (-88, 0.75, 0.0044), (-79, 0.45, 0.0034), (-70, 0.80, 0.0038)):
        far, a = -front + (rim - 0.004 + front) * share, math.radians(angle)
        x, y = far * math.cos(a), far * math.sin(a)
        m.ball(1.0, (x, y, brim - ground(x, y) + r * 0.7), "hamur", scale=(r, r * 0.9, r * 0.8), segments=8)
    paw = move(0.012, front * 0.30, high) @ turn("Z", 14) @ YUKARI
    patik(m, 0.0420, 0.0022, "krema", paw, yokla(cake, paw, 0.01), sirt=False, ince=True)


@item(pieces=9, seed=21, kutle=0.90, malzeme="seramik", kirilma=2.0, whole=(isirilmis_kek,))
def pasta_isirik(m):
    """Kedinin tadına baktığı pasta."""
    pasta(m)

# --- Yerde duranlar ----------------------------------------------------------------------

@item(malzeme="ahsap", katman="sabit")
def yuvarlak_sehpa(m):
    """Çiçek sehpa: tablası taç yapraklı, gövdesi yapraklı bir sap, ayakları üç pati."""
    rows = [(0, 0.4740), (0.2280, 0.4740, 0.018), (0.2640, 0.4770, 0.026), (0.2750, 0.4850, 0.029), (0.2770, 0.4910, 0.029), (0.2730, 0.4985, 0.029), (0.2620, 0.5030, 0.027), (0.2050, 0.5030, 0.004), (0.1980, 0.5030), (0, 0.5030)]
    dalga(m, rows, ["pudra"] * 7 + ["boya_beyaz"] * 2, lob=10, kat=8, keskin=0.7)
    m.lathe(curve([(0.0300, 0.0700), (0.0480, 0.0860), (0.0500, 0.1120), (0.0360, 0.1700), (0.0270, 0.2500), (0.0270, 0.3500), (0.0340, 0.4200), (0.0700, 0.4600), (0.1050, 0.4760)], 3), "boya_yesil", segments=26)
    m.lathe([(0, 0.0690), (0.0300, 0.0700)], "boya_yesil", segments=26)
    leaf = yuvarla([(0.0, -0.0060), (0.0360, 0.0360), (0.0450, 0.0900), (0.0, 0.1560), (-0.0450, 0.0900), (-0.0360, 0.0360)], 0.42, 3)
    for angle, z, size in ((-128, 0.2100, 1.0), (38, 0.2700, 0.86)):
        bend = lambda x, y: 2.6 * y * y - 0.35 * abs(x)
        place = move(0, 0, z) @ turn("Z", angle) @ move(0, -0.0220, 0) @ turn("X", 56) @ Matrix.Scale(size, 4)
        yaprakcik(m, leaf, 0.0085, "yaprak_acik", place, bend, orta=(0.0, 0.070))
    for k in range(3):
        around = turn("Z", 180 + 120 * k)
        path = curve([(0, -0.0150, 0.1100), (0, -0.0800, 0.1180), (0, -0.1450, 0.0820), (0, -0.1980, 0.0330)], 3)
        m.tube(path, [0.0330, 0.0320, 0.0310, 0.0300, 0.0290, 0.0275, 0.0262, 0.0252, 0.0245, 0.0240], "boya_yesil", sides=14, matrix=around)
        pati_ayak(m, 0.0920, 0.0520, "pudra", around @ move(0, -0.2020), tirnak="seker", segments=18)
        m.hull([around @ Vector(p) for p in ((-0.02, -0.02, 0.10), (0.02, -0.02, 0.10), (0, -0.02, 0.19), (-0.030, -0.235, 0), (0.030, -0.235, 0), (-0.030, -0.180, 0), (0.030, -0.180, 0), (0, -0.215, 0.044))])
    m.hull_rings([(0.036, 0.10), (0.036, 0.48)], sides=8)
    m.hull_rings([(0.250, 0.478), (0.271, 0.503)], sides=24)


def bavul_teknesi(m, w, d, h, astar, matrix):
    """Bavulun bir yarısı: kalın cidarlı yuvarlak tekne; dışı eşyanın rengi, içi astar, ağzı fitilli."""
    def line(pay):
        return yuvar(w - 2 * pay, d - 2 * pay, max(0.085 - pay, 0.030), 5)
    rows = [(0.022, 0.0), (0.007, 0.004), (0.001, 0.016), (0.0, 0.040), (0.0, h - 0.010), (0.003, h - 0.003), (0.009, h), (0.016, h - 0.001), (0.020, h - 0.008), (0.021, 0.050), (0.028, 0.032), (0.044, 0.022)]
    yigin(m, [(line(pay), z) for pay, z in rows], ["renkli"] * 7 + [astar] * 5, matrix)
    m.tube([(x, y, h - 0.008) for x, y in yumusat(line(-0.001), 52, 0.004)], 0.0068, "deri", sides=6, closed=True, matrix=matrix)


def kosebent(m, w, d, kose, matrix=None):
    """Bavulun bir alt köşesini saran deri parça. kose: 0 (+x+y), 1 (-x+y), 2 (-x-y), 3 (+x-y)."""
    rows = []
    for pay, z in ((0.0020, 0.0600), (-0.0036, 0.0580), (-0.0042, 0.0180), (0.0035, 0.0022), (0.0240, -0.0008)):
        line = yuvar(w - 2 * pay, d - 2 * pay, 0.085 - pay, 7)[kose * 8:kose * 8 + 8]
        rows.append([m.bm.verts.new((x, y, z)) for x, y in line])
    faces = [m.bm.faces.new((low[k], low[k + 1], high[k + 1], high[k])) for low, high in zip(rows, rows[1:]) for k in range(7)]
    m._finish(faces, "deri", matrix)


def katli(m, size, center, paint, donus=0.0):
    """Katlanmış giysi: üst üste iki yumuşak kat."""
    wide, tall, thick = size
    place = move(*center) @ turn("Z", donus)
    sisman(m, (wide, tall, thick * 0.54), (0, 0, -thick * 0.23), paint, thick * 0.26, 0.0, ara=1, yay=1, matrix=place)
    sisman(m, (wide * 0.97, tall * 0.96, thick * 0.54), (0, 0.002, thick * 0.23), paint, thick * 0.26, (0.002, 0.002, 0.003), ara=2, yay=2 if thick > 0.043 else 1, matrix=place)
    return place @ move(0, 0, thick * 0.5 + 0.0015) @ YUKARI


@item(malzeme="yumusak", katman="sabit", islev="saklan")
def bavul_acik(m):
    """Yerde açık duran tombul bavul; içindeki giysilerin arasına kedi saklanır. Kapağı +Y yönünde açık, üstü çıkartma dolu."""
    w, d, h = 0.62, 0.44, 0.150
    bavul_teknesi(m, w, d, h, "pudra", None)
    etek(m, yumusat(yuvar(w - 0.044, d - 0.044, 0.060, 7), 112, 0.004), h - 0.052, h - 0.010, 0.017, 28, 0.0040, "sut")
    front = move(0, -d / 2, 0)
    uzuv(m, [(-0.0720, 0.002, 0.0880), (-0.0660, -0.0160, 0.0900), (0.0, -0.0205, 0.0905), (0.0660, -0.0160, 0.0900), (0.0720, 0.002, 0.0880)], 0.0088, "deri", sides=12, matrix=front)
    for s in (-1, 1):
        sisman(m, (0.0440, 0.0140, 0.0400), (s * 0.1500, -0.0040, h - 0.0260), "deri", 0.0065, (0, 0.002, 0), ara=2, yay=1, matrix=front)
        kabart(m, kalp_cizgisi(0.0250, 26), 0.0050, "seker", front @ move(s * 0.1500, -0.0118, h - 0.0260), kat=2, daralma=0.45)
    kosebent(m, w, d, 2)
    kosebent(m, w, d, 3)
    kabart(m, kalp_cizgisi(0.0560, 32), 0.0030, "sut", front @ move(-0.0860, 0, 0.0480) @ turn("Y", 14), kat=2, daralma=0.12)
    kabart(m, yildiz_cizgisi(0.0520, adim=2), 0.0030, "pelus_sari", front @ move(0.0900, 0, 0.0470) @ turn("Y", -12), kat=2, daralma=0.12)
    cover = move(0, d / 2 + 0.004, h) @ turn("X", 106) @ move(0, d / 2, -0.088)
    bavul_teknesi(m, w, d, 0.086, "pudra", cover)
    kosebent(m, w, d, 0, cover)
    kosebent(m, w, d, 1, cover)
    pocket = cover @ move(0, 0, 0.0225) @ YUKARI
    line = [(-0.2100, -0.1650), (0.2100, -0.1650)]
    for i in range(6):
        line += [(0.1750 - 0.0700 * i + 0.0350 * math.cos(a), -0.0200 + 0.0220 * math.sin(a)) for a in (math.pi * k / 6 for k in range(7))][0 if i == 0 else 1:]
    kabart(m, line, 0.0130, "sut", pocket, kat=3, daralma=0.05, orta=(0.0, -0.0900))
    for x in (-0.1050, 0.0, 0.1050):
        kabart(m, kalp_cizgisi(0.0460, 32), 0.0050, "seker", pocket @ move(x, -0.0128, -0.0850), kat=2, daralma=0.35)
    back = cover @ ON
    kabart(m, kalp_cizgisi(0.1500, 44), 0.0050, "sut", back @ move(-0.1450, 0, -0.0300) @ turn("Y", 168), kat=2, daralma=0.08)
    patik(m, 0.1100, 0.0050, "sut", back @ move(0.1500, 0, 0.0500) @ turn("Y", 196), ince=True)
    kabart(m, yildiz_cizgisi(0.1000, adim=3), 0.0050, "pelus_sari", back @ move(0.0300, 0, -0.0900) @ turn("Y", 172), kat=2, daralma=0.08)
    sweater = katli(m, (0.250, 0.160, 0.044), (-0.1480, 0.0920, 0.0440), "pelus_lila", -4)
    kabart(m, kalp_cizgisi(0.0720, 36), 0.0040, "sut", sweater, kat=2, daralma=0.35)
    towel = katli(m, (0.240, 0.155, 0.042), (0.1450, 0.0980, 0.0430), "pelus_sari", 5)
    for x in (-0.0850, -0.0600):
        kabart(m, yuvar(0.0140, 0.1420, 0.0060, 2), 0.0020, "sut", towel @ move(x, 0, 0), kat=1, daralma=0.06)
    shirt = katli(m, (0.235, 0.165, 0.040), (-0.1500, -0.0920, 0.0420), "sut", 5)
    for x, z in ((-0.0750, -0.0450), (-0.0250, 0.0100), (0.0300, -0.0400), (0.0780, 0.0220), (-0.0800, 0.0420), (0.0220, 0.0560), (0.0820, -0.0520)):
        kabart(m, oval(0.0095, 0.0095, 12, x, z), 0.0020, "seker", shirt, kat=1, daralma=0.3, sirt=False)
    hat = katli(m, (0.245, 0.160, 0.042), (0.1480, -0.0880, 0.0430), "pelus_nane", -5)
    patik(m, 0.0720, 0.0040, "sut", hat, ince=True)
    m.hull_tub((w, d), 0.0, h, 0.024, 0.045)
    m.hull([cover @ Vector((x, y, z)) for x in (-w / 2, w / 2) for y in (-d / 2, d / 2) for z in (0.0, 0.084)])


@item(malzeme="plastik", katman="sabit", islev="tasima")
def tasima_kutusu(m):
    """Kedi taşıma kutusu; önü (-Y) açık, kapısı ayrı modeldir. İçi görünür. Oyuncunun isteğiyle eski hâlinde durur."""
    w, d, h = 0.40, 0.56, 0.40
    m.box((w, d, 0.050), (0, 0, 0.025), "kafes_krem", radius=0.020, steps=4)
    m.box((w - 0.05, d - 0.05, 0.012), (0, 0, 0.052), "kafes_lila", radius=0.005, steps=2)
    for x in (-1, 1):
        m.box((0.022, d, 0.120), (x * (w / 2 - 0.011), 0, 0.095), "kafes_krem", radius=0.009, steps=3)
        m.box((0.022, d, 0.075), (x * (w / 2 - 0.011), 0, h - 0.055), "renkli", radius=0.009, steps=3)
        for k in range(7):
            m.box((0.020, 0.030, 0.200), (x * (w / 2 - 0.011), -d / 2 + 0.020 + k * (d - 0.040) / 6, 0.230), "renkli", radius=0.007, steps=2)
    m.box((w, 0.022, h - 0.03), (0, d / 2 - 0.011, h / 2), "renkli", radius=0.010, steps=3)
    m.box((w, d, 0.030), (0, 0, h - 0.015), "renkli", radius=0.014, steps=4)
    m.box((w - 0.05, d - 0.07, 0.022), (0, 0, h + 0.004), "renkli", radius=0.010, steps=3)
    m.tube(curve([(0, -0.090, h + 0.006), (0, -0.080, h + 0.048), (0, 0, h + 0.056), (0, 0.080, h + 0.048), (0, 0.090, h + 0.006)], 4), 0.0115, "kafes_krem", sides=12)
    for x in (-1, 1):
        m.box((0.050, 0.030, h - 0.03), (x * (w / 2 - 0.025), -d / 2 + 0.015, h / 2), "renkli", radius=0.010, steps=3)
    m.box((w - 0.030, 0.024, 0.055), (0, -d / 2 + 0.015, h - 0.045), "renkli", radius=0.008, steps=3)
    m.hull_box((w, d, 0.058), (0, 0, 0.029))
    m.hull_box((w, d, 0.034), (0, 0, h - 0.010))
    for x in (-1, 1):
        m.hull_box((0.024, d, h), (x * (w / 2 - 0.012), 0, h / 2))
    m.hull_box((w, 0.024, h), (0, d / 2 - 0.012, h / 2))


@item(malzeme="metal", katman="kapi")
def tasima_kapisi(m):
    """Taşıma kutusunun tel kapısı. Menteşe başlangıç noktasında, kapı +X yönünde uzanır."""
    w, h = 0.300, 0.290
    frame = [(0, 0, 0.008), (w, 0, 0.008), (w, 0, h), (0, 0, h)]
    m.tube(frame, 0.0065, "krom", sides=10, closed=True)
    for k in range(1, 7):
        m.tube([(w * k / 7, 0, 0.010), (w * k / 7, 0, h - 0.002)], 0.0034, "krom", sides=8)
    for k in range(1, 3):
        m.tube([(0.004, 0, h * k / 3), (w - 0.004, 0, h * k / 3)], 0.0034, "krom", sides=8)
    m.box((0.045, 0.026, 0.060), (w - 0.012, 0, h / 2), "kafes_elma", radius=0.008, steps=3)
    m.hull_box((w, 0.016, h), (w / 2, 0, h / 2))


# Yatakta sırtüstü yatan Nine'nin yorgandan yüksekliği (m): boyuna uzaklık (baş +), gövdenin ortasındaki yükseklik.
# Oyundaki gövdeden ölçüldü; yatış değişirse yeniden ölçülmeli.
SLEEPER = ((-1.00, 0.0), (-0.92, 0.055), (-0.85, 0.215), (-0.76, 0.345), (-0.66, 0.430), (-0.52, 0.420), (-0.34, 0.395), (-0.18, 0.372), (-0.06, 0.385), (0.04, 0.428), (0.12, 0.415), (0.20, 0.330), (0.26, 0.285))
ACROSS = ((0.0, 1.0), (0.08, 0.985), (0.15, 0.930), (0.21, 0.810), (0.27, 0.670), (0.33, 0.430), (0.39, 0.200), (0.46, 0.060), (0.56, 0.018), (0.90, 0.012))


def along(points, at):
    """Noktaların arasından yumuşakça geçen değer."""
    if at <= points[0][0]:
        return points[0][1]
    for (a, low), (b, high) in zip(points, points[1:]):
        if at <= b:
            t = (at - a) / (b - a)
            return low + (high - low) * t * t * (3 - 2 * t)
    return points[-1][1]


@item(malzeme="yumusak", katman="sabit")
def battaniye_serili(m):
    """Uyuyan Nine'nin üstüne serilen battaniye. Başlangıç noktası Nine'nin durağıyla aynıdır, başı -Y yönündedir.

    Gövdeyi sarar, sağda yatağa iner, solda (-X) yatağın kenarından aşağı sarkar. Üstünde kabarık kalpler, kenarında ponpon dizisi var."""
    left, right, foot, head, nx, ny = -0.66, 0.58, -0.97, 0.245, 46, 42
    edge, bend = -0.405, 0.052

    def sheet(s, z):
        """s: kumaş boyunca enine uzaklık."""
        rise = along(SLEEPER, z)
        side = along(ACROSS, abs(s) * (1.0 + 0.10 * math.sin(z * 7.0 + (0 if s < 0 else 2))))
        slope = max(0.0, min(1.0, (abs(s) - 0.17) / 0.12)) * max(0.0, 1.0 - (abs(s) - 0.29) / 0.30)
        fold = 0.011 * math.sin(z * 31 + 2.2 * math.sin(s * 5)) * slope + 0.004 * math.sin(s * 23 + z * 11) * math.sin(z * 13 + 1)
        up = 0.014 + rise * side + fold + 0.006
        x = s
        if s < edge:
            along_side = edge - s
            angle = min(along_side / bend, math.pi / 2)
            x = edge - bend * math.sin(angle) - 0.006 * math.sin(z * 24) * min(1.0, along_side / 0.10)
            up -= bend * (1 - math.cos(angle)) + max(0.0, along_side - bend * math.pi / 2)
        return Vector((x, -z, up if s < edge else max(0.010, up)))

    def outward(s, z):
        """Kumaşın o noktadaki dışa bakan yönü."""
        normal = (sheet(s + 0.006, z) - sheet(s - 0.006, z)).cross(sheet(s, z + 0.006) - sheet(s, z - 0.006)).normalized()
        flip = normal.x > 0 if s < edge - bend else normal.z < 0
        return -normal if flip else normal

    def spot(i, j):
        return left + (right - left) * i / nx, foot + (head - foot) * j / ny
    outer = [[m.bm.verts.new(sheet(*spot(i, j))) for i in range(nx + 1)] for j in range(ny + 1)]
    inner = [[m.bm.verts.new(sheet(*spot(i, j)) - outward(*spot(i, j)) * 0.011) for i in range(nx + 1)] for j in range(ny + 1)]
    faces, over = [], []
    for j in range(ny):
        for i in range(nx):
            faces.append(m.bm.faces.new((outer[j][i], outer[j][i + 1], outer[j + 1][i + 1], outer[j + 1][i])))
            over.append((faces[-1], j))
            faces.append(m.bm.faces.new((inner[j][i], inner[j + 1][i], inner[j + 1][i + 1], inner[j][i + 1])))
    rim = [(0, i) for i in range(nx)] + [(j, nx) for j in range(ny)] + [(ny, i) for i in range(nx, 0, -1)] + [(j, 0) for j in range(ny, 0, -1)]
    for (j, i), (l, k) in zip(rim, rim[1:] + rim[:1]):
        faces.append(m.bm.faces.new((outer[l][k], outer[j][i], inner[j][i], inner[l][k])))
    m._finish(faces, "renkli_mat", None)
    for face, j in over:
        if j >= ny - 5:
            face.material_index = m.slot("pelus_beyaz")

    grid = [[sheet(*spot(i, j)) for i in range(nx + 1)] for j in range(ny + 1)]

    def cloth(s, z):
        """Seyrek dokunmuş kumaşın o noktadaki gerçek yeri: yamalar kumaşa gömülmesin diye."""
        u, v = max(0.0, (s - left) / (right - left) * nx), max(0.0, (z - foot) / (head - foot) * ny)
        i, j = min(nx - 1, int(u)), min(ny - 1, int(v))
        return grid[j][i].lerp(grid[j][i + 1], u - i).lerp(grid[j + 1][i].lerp(grid[j + 1][i + 1], u - i), v - j)

    def patch(line, s0, z0, thick, paint):
        """Kumaşın kıvrımlarına uyan yumuşak yama; yokuşta esnemesin diye ölçüsü kumaş boyunca alınır."""
        def walk(x, y):
            s, z = s0, z0
            for _ in range(6):
                wide = (sheet(s + 0.004, z) - sheet(s - 0.004, z)).length / 0.008
                tall = (sheet(s, z + 0.004) - sheet(s, z - 0.004)).length / 0.008
                s, z = s + x / 6 / wide, z + y / 6 / tall
            return s, z
        rings = []
        for share, high in ((1.0, 0.0), (0.93, 0.85), (0.72, 1.0), (0.36, 1.0), (0.0, 1.0)):
            ring = [walk(x * share, y * share) for x, y in line] if share else [(s0, z0)]
            rings.append([m.bm.verts.new(cloth(s, z) + outward(s, z) * (thick * high - 0.001)) for s, z in ring])
        m._finish(m._stitch(rings, len(line)), paint, None)
    for r in range(5):
        for c in range(6):
            s0, z0 = -0.555 + 0.205 * c + (0.1025 if r % 2 else 0.0), -0.860 + 0.215 * r
            if s0 < right - 0.050 and z0 < 0.090:
                patch(kalp_cizgisi(0.100, 18), s0, z0, 0.0055, "pelus_beyaz")
    seam = head - (head - foot) * 5 / ny
    m.tube([sheet(left + (right - left) * k / 60, seam) + outward(left + (right - left) * k / 60, seam) * 0.001 for k in range(61)], 0.0050, "pelus_pembe", sides=6)
    border = [(left, foot + (head - foot) * k / 17) for k in range(17)] + [(left + (right - left) * k / 17, head) for k in range(17)]
    border += [(right, head - (head - foot) * k / 17) for k in range(17)] + [(right - (right - left) * k / 17, foot) for k in range(17)]
    for s, z in border:
        m.ball(0.0165, sheet(s, z) - outward(s, z) * 0.0050, "pelus_beyaz", segments=10)
    m.hull_box((right - edge, head - foot, 0.03), ((right + edge) / 2, -(head + foot) / 2, 0.015))


@item(kutle=0.16, malzeme="ahsap", tasinir=True, sekme=0.2)
def lobut(m):
    """Elma bowlinginin tombul ahşap kedisi: boynunda atkı, göbeğinde kalp."""
    body = curve([(0.0260, 0.0), (0.0335, 0.0150), (0.0365, 0.0430), (0.0335, 0.0800), (0.0250, 0.1120), (0.0205, 0.1290)], 3)
    m.lathe([(0, 0), (0.0235, 0)] + body + [(0, 0.1290)], "sut", segments=30)
    m.ball(1.0, (0, 0, 0.1560), "sut", scale=(0.0282, 0.0258, 0.0262), segments=26)
    for s in (-1, 1):
        kulakcik(m, 0.0240, 0.0250, "sut", "yanak", move(s * 0.0148, -0.0020, 0.1722) @ turn("Y", s * 16))
        uzuv(m, [(s * 0.0285, -0.0120, 0.0840), (s * 0.0250, -0.0260, 0.0720), (s * 0.0150, -0.0340, 0.0640)], [0.0066, 0.0070, 0.0072], "sut", sides=10)
    face = move(0, 0, 0.1570)
    yuzcuk(m, 0.0440, face, "mutlu", yokla(m, face, 0.1), parlak="sut")
    belly = move(0, 0, 0.0390)
    kabart(m, kalp_cizgisi(0.0300, 30), 0.0030, "renkli", belly, yokla(m, belly, 0.1), kat=2, daralma=0.4)
    m.tube([(0.0232 * math.cos(a), 0.0232 * math.sin(a), 0.1270) for a in (2 * math.pi * k / 24 for k in range(24))], 0.0068, "renkli", sides=10, closed=True)
    uzuv(m, [(0.0120, -0.0225, 0.1240), (0.0170, -0.0290, 0.1100), (0.0185, -0.0335, 0.0960)], [0.0056, 0.0066, 0.0072], "renkli", sides=10, flat=0.6, wide=(1, 0, 0))
    m.tube(curve([(0, 0.0300, 0.0200), (0.0120, 0.0390, 0.0220), (0.0260, 0.0350, 0.0320), (0.0310, 0.0300, 0.0480), (0.0260, 0.0290, 0.0600)], 3), [0.0062] * 12 + [0.0050], "sut", sides=10)
    m.hull_rings([(0.026, 0), (0.036, 0.055), (0.030, 0.100), (0.026, 0.168), (0.016, 0.194)], sides=14)

# --- Kilimler ------------------------------------------------------------------------------

@item(malzeme="yumusak", katman="sabit")
def yolluk(m):
    """Holün uzun kilimi: dantel kenarlı, üstünden bir kedi yürüyüp geçmiş."""
    w, l = 0.86, 2.70
    lace = dilimli(yumusat(yuvar(w + 0.020, l + 0.060, 0.150, 8), 60 * 5, 0.004), 0.0260, 60, 0.9)
    plaka(m, lace, -0.0076, 0.0, "hali_acik", YUKARI, yuvarlak=0.0030, kat=1)
    panel = yumusat(yuvar(w - 0.080, l - 0.040, 0.110, 8), 120, 0.004)
    top = move(0, 0, 0.0076) @ YUKARI
    kabart(m, panel, 0.0014, "renkli_mat", top, kat=1, daralma=0.006, orta=(0, 0))
    upper = move(0, 0, 0.0088) @ YUKARI
    stitches = yumusat(yuvar(w - 0.150, l - 0.110, 0.090, 8), 128, 0.004)
    for k in range(0, 128, 2):
        (x0, y0), (x1, y1) = stitches[k], stitches[(k + 1) % 128]
        lean = math.degrees(math.atan2(y1 - y0, x1 - x0))
        kabart(m, yuvar(0.0340, 0.0090, 0.0044, 1), 0.0012, "hali_acik", upper @ move((x0 + x1) / 2, 0, (y0 + y1) / 2) @ turn("Y", -lean), kat=1, daralma=0.03, sirt=False)
    for k in range(11):
        side = 1 if k % 2 else -1
        paw = upper @ move(side * 0.090, 0, -0.950 + 0.190 * k) @ turn("Y", side * 7)
        patik(m, 0.155, 0.0014, "hali_acik", paw, sirt=False, ince=True)
    for s in (-1, 1):
        for x, size in ((0.0, 0.150), (-0.215, 0.090), (0.215, 0.090)):
            kabart(m, kalp_cizgisi(size, 36), 0.0014, "hali_acik", upper @ move(x, 0, s * (1.170 if not x else 1.130)) @ turn("Y", 0 if s > 0 else 180), kat=1, daralma=0.03, sirt=False)
    m.hull_box((w, l, 0.009), (0, 0, 0.0045))


@item(malzeme="yumusak", katman="sabit")
def yuvarlak_hali(m):
    """Tığ işi papatya halı: taç yapraklarında kalpler, göbeğinde bir çiçek."""
    def disk(radius, dent, lob, low, high, paint, faz=-90.0, kat=5):
        dalga(m, [(radius - 0.004, low, dent), (radius, low + (high - low) * 0.45, dent), (radius - 0.005, high - 0.0003, dent), (radius - 0.020, high, dent), (0, high)], paint, lob=lob, kat=kat, keskin=0.75, faz=faz)
    m.lathe([(0, 0.0), (0.800, 0.0)], "hali_acik", segments=40, matrix=turn("X", 180))
    disk(0.845, 0.030, 32, 0.0, 0.0058, "hali_acik", kat=4)
    disk(0.765, 0.070, 12, 0.0042, 0.0068, "renkli_mat", kat=8)
    disk(0.520, 0.030, 12, 0.0052, 0.0077, "hali_acik", faz=-75.0, kat=7)
    disk(0.430, 0.055, 8, 0.0062, 0.0085, "renkli_mat", kat=8)
    disk(0.205, 0.022, 10, 0.0072, 0.0093, "pelus_sari", kat=6)
    for k in range(12):
        petal = move(0, 0, 0.0066) @ turn("Z", 30 * k) @ move(0, -0.630, 0) @ YUKARI
        kabart(m, kalp_cizgisi(0.120, 32), 0.0014, "hali_acik", petal, kat=1, daralma=0.04, sirt=False)
    for k in range(8):
        petal = move(0, 0, 0.0083) @ turn("Z", 45 * k) @ move(0, -0.310, 0) @ YUKARI
        kabart(m, oval(0.044, 0.062, 22), 0.0010, "hali_acik", petal, kat=1, daralma=0.05, sirt=False)
    kabart(m, kalp_cizgisi(0.190, 44), 0.0008, "renkli_mat", move(0, 0, 0.0091) @ YUKARI, kat=1, daralma=0.03, sirt=False)
    m.hull_rings([(0.83, 0), (0.83, 0.010)], sides=28)


# --- Duvar süsleri -----------------------------------------------------------------------------

@item(kutle=0.12, malzeme="kagit", asili=True, tasinir=True)
def takvim(m):
    """Uyuyan yavru kedili takvim; özel gün kalple işaretli."""
    plaka(m, yuvar(0.200, 0.290, 0.016, 5), -0.0030, 0.0030, "sut", yuvarlak=0.0014, kat=1)
    picture = move(0, -0.0030, 0.0620)
    kabart(m, yuvar(0.1760, 0.1300, 0.0160, 5), 0.0012, "lavanta", picture, kat=1, daralma=0.012)
    sky = picture @ move(0, -0.0012, 0)
    kabart(m, oval(0.0180, 0.0180, 28, 0.0560, 0.0360), 0.0024, "limonata", sky, kat=2, daralma=0.35, sirt=False)
    for x, z, size in ((-0.0620, 0.0420, 0.017), (-0.0310, 0.0500, 0.012), (0.0040, 0.0480, 0.013), (-0.0680, 0.0080, 0.011), (0.0700, 0.0020, 0.012)):
        kabart(m, [(x + u, z + v) for u, v in yildiz_cizgisi(size * 1.25, ic=0.52, pay=0.30, adim=1)], 0.0018, "limonata", sky, kat=1, daralma=0.12, sirt=False)
    cushion = [(x * 0.0720, -0.0420 + y * 0.0190) for x, y in oval(1.0, 1.0, 28)]
    kabart(m, cushion, 0.0050, "seker", sky, kat=2, daralma=0.35, sirt=False)
    kabart(m, oval(0.0540, 0.0310, 32, 0.0060, -0.0230), 0.0085, "sut", sky, kat=3, daralma=0.55, sirt=False)
    head = sky @ move(-0.0270, -0.0060, -0.0170)
    kabart(m, kedi_basi(0.0600, 0.0500, 40), 0.0060, "sut", head, kat=2, daralma=0.30, sirt=False)
    yuzcuk(m, 0.0420, head @ move(0, -0.0058, -0.0060), "uykulu", burun="seker", yanak="seker", kabarik=0.7)
    for s in (-1, 1):
        kabart(m, yuvarla([(s * 0.0130, 0.0150), (s * 0.0230, 0.0080), (s * 0.0225, 0.0200)][::s], 0.28, 2), 0.0012, "seker", head @ move(0, -0.0050, 0), kat=1, daralma=0.12)
    tail = curve([(0.0560, -0.0074, -0.0300), (0.0440, -0.0098, -0.0440), (0.0200, -0.0108, -0.0460), (0.0020, -0.0108, -0.0430)], 4)
    uzuv(m, tail, 0.0064, "sut", sides=10, matrix=sky)
    for k, (x, z, size) in enumerate(((0.0100, 0.0150, 0.0080), (0.0190, 0.0290, 0.0105))):
        kabart(m, [(x + u, z + v) for u, v in kalp_cizgisi(size, 18)], 0.0016, "sut", sky, kat=1, daralma=0.15)
    for r in range(4):
        for k in range(7):
            place = move(-0.0780 + 0.0260 * k, -0.0030, -0.0340 - 0.0280 * r)
            if (r, k) in ((1, 5), (2, 2)):
                kabart(m, kalp_cizgisi(0.0230, 24), 0.0022, "seker", place, kat=2, daralma=0.35)
            else:
                kabart(m, yuvar(0.0180, 0.0160, 0.0060, 2), 0.0012, "limonata" if k > 4 else "lavanta", place, kat=1, daralma=0.08, sirt=False)
    for k in range(4):
        x = (k - 1.5) * 0.0480
        m.tube([(x, -0.0016 + 0.0062 * math.cos(a), 0.1430 + 0.0070 * math.sin(a)) for a in (2 * math.pi * i / 10 for i in range(10))], 0.0015, "limonata", sides=6, closed=True)
    m.tube([(-0.0500, 0.0010, 0.1440), (-0.0060, 0.0010, 0.1690), (0, 0.0010, 0.1710), (0.0060, 0.0010, 0.1690), (0.0500, 0.0010, 0.1440)], 0.0018, "seker", sides=8)
    m.hull_box((0.200, 0.010, 0.290), (0, 0, 0))


@item(kutle=0.15, malzeme="ahsap", asili=True, tasinir=True)
def kasnak(m):
    """Nakış kasnağı: yarım kalmış kedi işlemesi, iğnesi üstünde duruyor."""
    m.tube([(0.115 * math.cos(a), 0, 0.115 * math.sin(a)) for a in (2 * math.pi * k / 48 for k in range(48))], 0.0078, "seftali", sides=10, closed=True)
    m.lathe([(0, -0.002), (0.113, -0.002), (0.113, 0.002), (0, 0.002)], "sut", segments=48, matrix=turn("X", 90))
    uzuv(m, [(-0.0070, 0, 0.1270), (0.0070, 0, 0.1270)], 0.0060, "seker", sides=10)
    kabart(m, kalp_cizgisi(0.0270, 28), 0.0060, "seker", move(0, -0.0030, 0.1290), kat=2, daralma=0.5)
    cloth = move(0, -0.0020, 0)
    line = kedi_basi(0.1120, 0.0920, 48)
    head = cloth @ move(0, 0, 0.0080)
    kabart(m, line, 0.0028, "seftali", head, kat=2, daralma=0.10)
    for k in range(0, 48, 2):
        (x0, z0), (x1, z1) = iki_nokta(line, k, 1.045)
        m.tube([(x0, -0.0012, z0), (x1, -0.0012, z1)], 0.0014, "seker", sides=5, matrix=head)
    yuzcuk(m, 0.0800, head @ move(0, -0.0027, -0.0080), "mutlu", burun="seker", yanak="seker", parlak="sut", kabarik=0.5)
    for s in (-1, 1):
        kabart(m, yuvarla([(s * 0.0240, 0.0290), (s * 0.0430, 0.0150), (s * 0.0420, 0.0370)][::s], 0.28, 2), 0.0012, "seker", head @ move(0, -0.0026, 0), kat=1, daralma=0.12)
    for x, tall in ((-0.0085, 0.0090), (0.0, 0.0120), (0.0085, 0.0090)):
        kabart(m, oval(0.0019, tall / 2, 10, x, 0.0205), 0.0010, "sut", head @ move(0, -0.0026, 0), kat=2, daralma=0.35, sirt=False)
    for k, (angle, paint) in enumerate(((205, "seker"), (237, "seftali"), (270, "seker"), (303, "seftali"), (335, "seker"))):
        a = math.radians(angle)
        flower = cloth @ move(0.0820 * math.cos(a), 0, 0.0820 * math.sin(a))
        kabart(m, cicek_cizgisi(0.0270 if k % 2 == 0 else 0.0230, 5, 30), 0.0022, paint, flower, kat=2, daralma=0.25)
        kabart(m, oval(0.0044, 0.0044, 12), 0.0034, "seker" if k % 2 else "sut", flower, kat=2, daralma=0.6)
    for angle in (189, 221, 253, 287, 319, 351):
        a = math.radians(angle)
        kabart(m, yuvarla([(-0.0028, 0.0), (0.0, -0.0080), (0.0028, 0.0), (0.0, 0.0080)], 0.4, 2), 0.0014, "yaprak_acik", cloth @ move(0.0870 * math.cos(a), 0, 0.0870 * math.sin(a)) @ turn("Y", 90 - angle + 40), kat=1, daralma=0.2)
    m.tube(curve([(0.0560, -0.0030, 0.0300), (0.0700, -0.0060, 0.0480), (0.0800, -0.0055, 0.0300), (0.0880, -0.0070, 0.0140), (0.0900, -0.0085, 0.0000)], 4), 0.0011, "seker", sides=6)
    m.tube([(0.0880, -0.0088, 0.0050), (0.0940, -0.0088, -0.0190), (0.0975, -0.0088, -0.0320)], [0.0017, 0.0015, 0.0003], "goz_siyah", sides=8)
    m.hull_rings([(0.122, -0.008), (0.122, 0.008)], sides=20, matrix=turn("X", 90))


def iki_nokta(cizgi, k, pay):
    """Dış hattın biraz dışındaki dikişin iki ucu."""
    here, there = Vector(cizgi[k]) * pay, Vector(cizgi[(k + 1) % len(cizgi)]) * pay
    return tuple(here.lerp(there, 0.05)), tuple(here.lerp(there, 0.95))


@item(pieces=8, seed=31, kutle=0.28, malzeme="seramik", kirilma=2.2, asili=True)
def duvar_tabagi(m):
    """Duvara asılan dilimli tabak; ortasında gülen bir çilek."""
    face = turn("X", 90)
    rows = [(0, 0.0045), (0.0480, 0.0045), (0.0600, 0.0056, 0.0006), (0.0760, 0.0106), (0.0930, 0.0170, 0.0050), (0.1060, 0.0200, 0.0080), (0.1120, 0.0202, 0.0090), (0.1130, 0.0180, 0.0090), (0.1060, 0.0150, 0.0080), (0.0780, 0.0052, 0.0022), (0.0600, 0.0), (0, 0.0)]
    dalga(m, rows, ["sut"] * 3 + ["renkli"] * 8, lob=12, kat=5, matrix=face, keskin=0.75)
    middle = move(0, -0.0045, -0.0040) @ Matrix.Diagonal((1.34, 1.15, 1.34, 1.0))
    berry = yuvarla([(0.0, -0.0330), (0.0230, -0.0060), (0.0240, 0.0170), (0.0090, 0.0240), (-0.0090, 0.0240), (-0.0240, 0.0170), (-0.0230, -0.0060)], 0.42, 3)
    kabart(m, berry, 0.0060, "cilek", middle, kat=3, daralma=0.40)
    ground = yokla(m, middle, 0.1)
    kabart(m, yuvarla([(0.0, 0.0400), (0.0060, 0.0270), (0.0200, 0.0290), (0.0110, 0.0190), (0.0140, 0.0090), (0.0, 0.0165), (-0.0140, 0.0090), (-0.0110, 0.0190), (-0.0200, 0.0290), (-0.0060, 0.0270)][::-1], 0.34, 2), 0.0026, "yaprak_acik", middle, ground, kat=2, daralma=0.25)
    yuzcuk(m, 0.0345, middle @ move(0, 0, -0.0030), "mutlu", yokla(m, middle @ move(0, 0, -0.0030), 0.1), yanak="sut", parlak="sut", kabarik=0.6)
    for x, z in ((-0.0150, 0.0110), (0.0150, 0.0110), (0.0, -0.0220), (-0.0090, -0.0150), (0.0090, -0.0150)):
        kabart(m, oval(0.0013, 0.0021, 8, x, z), 0.0006, "sut", middle, ground, kat=2, daralma=0.8)
    ground = yokla(m, Matrix(), 0.1)
    for k in range(12):
        a = math.radians(30 * k - 90)
        kabart(m, oval(0.0036, 0.0036, 12, 0.0960 * math.cos(a), 0.0960 * math.sin(a)), 0.0006, "sut", None, ground, kat=2, daralma=0.8)
    m.hull_rings([(0.112, 0.020), (0.062, 0.0)], sides=20, matrix=face)


@item(kutle=0.06, malzeme="yumusak", asili=True, tasinir=True)
def tutacak(m):
    """Kedi patisi fırın eldiveni: avucunda yumuşak yastıkları, bileğinde beyaz kürkü var."""
    paw = [(-0.0350, 0.0690, 0.0225), (-0.0125, 0.0900, 0.0230), (0.0125, 0.0900, 0.0230), (0.0350, 0.0690, 0.0225), (0.0, 0.0300, 0.0540), [(-0.0450, -0.1200), (0.0450, -0.1200), (0.0490, 0.0150), (-0.0490, 0.0150)]]
    paw += [(0.0360 + 0.0060 * k, -0.0100 + 0.0078 * k, 0.0240 - 0.0008 * k) for k in range(6)]
    yastik(m, yumusat(birlesik_cizgi(paw, 720, (0.0, 0.0100)), 90, 0.008), 0.0130, "renkli_mat", kat=4, dolgun=0.24, orta=(0.0, 0.0), taban=0.90)
    palm = move(0, 0, 0.0400)
    patik(m, 0.0800, 0.0060, "pelus_pembe", palm, yokla(m, palm, 0.1))
    kabart(m, kalp_cizgisi(0.0340, 30), 0.0040, "pelus_beyaz", move(0, 0, -0.0420), yokla(m, move(0, 0, -0.0420), 0.1), kat=3, daralma=0.4)
    back = turn("Z", 180) @ move(0, 0, 0.0100)
    kabart(m, kalp_cizgisi(0.0560, 36), 0.0040, "pelus_beyaz", back, yokla(m, back, 0.1), kat=3, daralma=0.4)
    fur = dilimli(yumusat(kose(0.1080, 0.0380, 3.6, 96), 72, 0.003), 0.0020, 18)
    yigin(m, [(iceri(fur, 0.0090), -0.0165), (iceri(fur, 0.0030), -0.0148), (fur, -0.0085), (fur, 0.0045), (iceri(fur, 0.0026), 0.0108), (iceri(fur, 0.0066), 0.0135)], "pelus_beyaz", move(0, 0, -0.1130))
    m.tube(arc(0.012, 0, 180, 10, (0, 0, 0.1080)), 0.0030, "pelus_beyaz", sides=8)
    m.hull([(x, y, z) for x, z in ((-0.045, -0.125), (0.045, -0.125), (0.080, 0.030), (0.030, 0.112), (-0.030, 0.112), (-0.048, 0.050)) for y in (-0.011, 0.011)])


def sarkan_bitki(m):
    """Kalp kalbe: iplere dizili kalp yapraklar."""
    heart = kalp_cizgisi(0.0300, 12)
    for k in range(9):
        a = math.radians(-90 + 56 + 248 * k / 8)
        reach, drop = 0.0880 + 0.0140 * ((k * 5) % 7) / 6, 0.070 + 0.240 * ((k * 7) % 9) / 8
        out = Vector((math.cos(a), math.sin(a), 0))
        path = curve([out * 0.020 + Vector((0, 0, -0.3400)), out * reach * 0.72 + Vector((0, 0, -0.2960)), out * reach * 1.04 + Vector((0, 0, -0.3300)), out * reach * 1.10 + Vector((0, 0, -0.3500 - drop))], 4)
        m.tube(path[::2], 0.0019, "yaprak", sides=5)
        lengths = [0.0]
        for here, there in zip(path, path[1:]):
            lengths.append(lengths[-1] + (Vector(there) - Vector(here)).length)
        count = max(4, round((lengths[-1] - 0.045) / 0.0265))
        for i in range(count):
            goal = 0.045 + (lengths[-1] - 0.045) * (i + 1) / count
            j = next(j for j in range(1, len(path)) if lengths[j] >= goal - 1e-6)
            here = Vector(path[j - 1]).lerp(Vector(path[j]), (goal - lengths[j - 1]) / (lengths[j] - lengths[j - 1]))
            facing = (out + Vector((-out.y, out.x, 0)) * (0.8 if i % 2 else -0.8)).normalized()
            spot = yapraga(here + facing * 0.0090 + Vector((0, 0, -0.0030)), facing)
            yaprakcik(m, heart, 0.0038, "yaprak_acik" if (i + k) % 3 == 0 else "yaprak", spot @ turn("Y", 14 if i % 2 else -14), ince=True)
    for k in range(9):
        a = 2.4 * k + 0.5
        out = Vector((math.cos(a), math.sin(a), 0)) * (0.020 + 0.0052 * k)
        yaprakcik(m, heart, 0.0038, "yaprak_acik" if k % 3 == 0 else "yaprak", yapraga(out + Vector((0, 0, -0.3330 + 0.0030 * (k % 3))), out.normalized() + Vector((0, 0, 0))) @ turn("X", -48), ince=True)


def yapraga(nokta, yon):
    """nokta'da duran, önü yon'e bakan yaprağın yeri."""
    front = Vector(yon).normalized()
    right = Vector((0, 0, 1)).cross(front)
    return Matrix.Translation(nokta) @ Matrix((right, -front, (0, 0, 1))).transposed().to_4x4()


@item(pieces=7, seed=33, kutle=0.90, malzeme="seramik", kirilma=1.8, asili=True, whole=(sarkan_bitki,))
def askili_saksi(m):
    """Tavandan iple sarkan ayıcık saksı, içinde kalp yapraklı bitki. Başlangıç noktası asıldığı kanca."""
    pot = curve([(0.0420, -0.4650), (0.0740, -0.4520), (0.0950, -0.4100), (0.0960, -0.3700), (0.0880, -0.3400)], 3)
    m.lathe([(0, -0.4640), (0.0360, -0.4650)] + pot + [(0.0880, -0.3340), (0.0840, -0.3310), (0.0790, -0.3340), (0.0780, -0.3480), (0, -0.3480)], lambda c, n: "toprak" if c.z > -0.3490 and n.z > 0.8 and math.hypot(c.x, c.y) < 0.078 else "renkli", segments=28)
    face = move(0, 0, -0.3980)
    ground = yokla(m, face, 0.3)
    kabart(m, oval(0.0330, 0.0240, 24, 0, -0.0100), 0.0060, "sut", face, ground, kat=3, daralma=0.75)
    yuzcuk(m, 0.1050, face, "mutlu", yokla(m, face, 0.3), burun="goz_siyah", yanak="seker", parlak="sut")
    for s in (-1, 1):
        kulakcik(m, 0.0440, 0.0400, "renkli", "seker", move(s * 0.0700, -0.0220, -0.3480) @ turn("Z", s * 18) @ turn("Y", s * 24), "ayi")
    for k in range(4):
        a = math.pi / 4 + k * math.pi / 2
        m.tube(curve([(0, 0, 0), (0.0300 * math.cos(a), 0.0300 * math.sin(a), -0.1200), (0.0930 * math.cos(a), 0.0930 * math.sin(a), -0.3300), (0.0990 * math.cos(a), 0.0990 * math.sin(a), -0.3900), (0.0700 * math.cos(a), 0.0700 * math.sin(a), -0.4600), (0, 0, -0.4780)], 2), 0.0034, "sut", sides=6)
    m.ball(0.0095, (0, 0, -0.0060), "sut", segments=12)
    m.ball(0.0120, (0, 0, -0.4800), "seker", segments=12)
    m.hull_rings([(0.050, -0.465), (0.096, -0.340), (0.080, -0.280)], sides=16)
