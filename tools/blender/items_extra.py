"""Görevlerin istediği özel eşyalar ve duvarları, köşeleri dolduran süsler."""

import math
import random

import bmesh
import bpy
from mathutils import Vector

from registry import arc, item, move, ring, turn
from items_kitchen import pasta, pasta_keki
from shapes import Model, bmesh_to_object, clear_scene, curve


def carve(m, bites, paint):
    """Modelden küre biçiminde lokmalar koparır; açılan yüz paint rengini alır. bites: (merkez, yarıçap)."""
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
    pasta_keki(m)
    carve(m, [((-0.012, -0.108, 0.150), 0.036), ((0.026, -0.112, 0.146), 0.034), ((0.006, -0.104, 0.118), 0.032)], "hamur")


@item(pieces=9, seed=21, kutle=0.90, malzeme="seramik", kirilma=2.0, whole=(isirilmis_kek,))
def pasta_isirik(m):
    pasta(m)


@item(malzeme="ahsap", katman="sabit")
def yuvarlak_sehpa(m):
    m.lathe([(0, 0.478), (0.245, 0.478, 0.006), (0.270, 0.488, 0.006), (0.272, 0.500, 0.006), (0.258, 0.506, 0.004), (0.250, 0.503), (0, 0.503)], "ahsap_orta", segments=56)
    m.lathe([(0, 0.110), (0.030, 0.112, 0.006), (0.038, 0.150, 0.020), (0.022, 0.200, 0.020), (0.019, 0.300, 0.030), (0.036, 0.380, 0.030), (0.024, 0.430, 0.012), (0.075, 0.470, 0.012), (0.080, 0.480), (0, 0.480)], "ahsap_orta", segments=28)
    for k in range(3):
        m.tube(curve([(0.010, 0, 0.170), (0.090, 0, 0.165), (0.150, 0, 0.080), (0.205, 0, 0.018), (0.235, 0, 0.016)], 4), [0.021 - 0.0006 * i for i in range(17)], "ahsap_orta", sides=12, flat=0.8,
               wide=(0, 1, 0), matrix=turn("Z", 90 + 120 * k))
        m.hull([turn("Z", 90 + 120 * k) @ Vector(p) for p in ((0.02, -0.02, 0.10), (0.02, 0.02, 0.10), (0.02, 0, 0.19), (0.235, -0.015, 0), (0.235, 0.015, 0), (0.235, 0, 0.034))])
    m.hull_rings([(0.036, 0.10), (0.036, 0.48)], sides=8)
    m.hull_rings([(0.250, 0.478), (0.271, 0.503)], sides=24)


@item(malzeme="yumusak", katman="sabit", islev="saklan")
def bavul_acik(m):
    """Yerde açık duran bavul; içindeki giysilerin arasına kedi saklanır. Kapağı +Y yönünde açık."""
    w, d, h = 0.62, 0.44, 0.150
    for x in (-1, 1):
        m.box((0.022, d, h), (x * (w / 2 - 0.011), 0, h / 2), "renkli", radius=0.010, steps=3)
        for y in (-1, 1):
            m.box((0.050, 0.050, h * 0.55), (x * (w / 2 - 0.022), y * (d / 2 - 0.022), h * 0.275), "deri", radius=0.012, steps=3)
    for y in (-1, 1):
        m.box((w, 0.022, h), (0, y * (d / 2 - 0.011), h / 2), "renkli", radius=0.010, steps=3)
        m.box((w + 0.004, 0.026, 0.010), (0, y * (d / 2 - 0.011), h), "deri", radius=0.004, steps=2)
    m.box((w - 0.01, d - 0.01, 0.020), (0, 0, 0.010), "krem", radius=0.004, steps=2)
    lid = move(0, d / 2 + 0.004, h) @ turn("X", 106)
    m.box((w, d, 0.018), (0, d / 2, -0.080), "renkli", radius=0.012, steps=3, matrix=lid)
    for x in (-1, 1):
        m.box((0.022, d, 0.085), (x * (w / 2 - 0.011), d / 2, -0.044), "renkli", radius=0.009, steps=3, matrix=lid)
    for y in (0.011, d - 0.011):
        m.box((w, 0.022, 0.085), (0, y, -0.044), "renkli", radius=0.009, steps=3, matrix=lid)
    m.box((w - 0.050, d - 0.050, 0.010), (0, d / 2, -0.066), "krem", radius=0.004, steps=2, matrix=lid)
    m.box((0.36, 0.016, 0.180), (0, 0.17, -0.055), "krem", radius=0.008, steps=2, matrix=lid @ turn("X", 90, (0, 0.17, -0.055)))
    rng = random.Random(8)
    for x, y, wide, tall, paint in ((-0.150, 0.090, 0.26, 0.15, "lila"), (0.140, 0.100, 0.25, 0.15, "hardal"), (-0.155, -0.090, 0.24, 0.16, "beyaz"), (0.150, -0.085, 0.25, 0.16, "turkuaz")):
        m.puff((wide, tall, 0.052), (x, y, 0.038), paint, square=(0.6, 0.35), segments=22, matrix=turn("Z", rng.uniform(-7, 7), (x, y, 0)))
    m.hull_tub((w, d), 0.0, h, 0.024, 0.045)
    m.hull([lid @ Vector((x, y, z)) for x in (-w / 2, w / 2) for y in (0, d) for z in (-0.088, -0.004)])


@item(malzeme="plastik", katman="sabit", islev="tasima")
def tasima_kutusu(m):
    """Kedi taşıma kutusu; önü (-Y) açık, kapısı ayrı modeldir. İçi görünür."""
    w, d, h = 0.40, 0.56, 0.40
    m.box((w, d, 0.050), (0, 0, 0.025), "krem", radius=0.020, steps=4)
    m.box((w - 0.05, d - 0.05, 0.012), (0, 0, 0.052), "lila", radius=0.005, steps=2)
    for x in (-1, 1):
        m.box((0.022, d, 0.120), (x * (w / 2 - 0.011), 0, 0.095), "krem", radius=0.009, steps=3)
        m.box((0.022, d, 0.075), (x * (w / 2 - 0.011), 0, h - 0.055), "renkli", radius=0.009, steps=3)
        for k in range(7):
            m.box((0.020, 0.030, 0.200), (x * (w / 2 - 0.011), -d / 2 + 0.020 + k * (d - 0.040) / 6, 0.230), "renkli", radius=0.007, steps=2)
    m.box((w, 0.022, h - 0.03), (0, d / 2 - 0.011, h / 2), "renkli", radius=0.010, steps=3)
    m.box((w, d, 0.030), (0, 0, h - 0.015), "renkli", radius=0.014, steps=4)
    m.box((w - 0.05, d - 0.07, 0.022), (0, 0, h + 0.004), "renkli", radius=0.010, steps=3)
    m.tube(curve([(0, -0.090, h + 0.006), (0, -0.080, h + 0.048), (0, 0, h + 0.056), (0, 0.080, h + 0.048), (0, 0.090, h + 0.006)], 4), 0.0115, "krem", sides=12)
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
    m.box((0.045, 0.026, 0.060), (w - 0.012, 0, h / 2), "elma", radius=0.008, steps=3)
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

    Gövdeyi sarar, sağda yatağa iner, solda (-X) yatağın kenarından aşağı sarkar."""
    left, right, foot, head, nx, ny = -0.66, 0.58, -0.97, 0.245, 62, 54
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

    def spot(i, j):
        return left + (right - left) * i / nx, foot + (head - foot) * j / ny
    top = [[sheet(*spot(i, j)) for i in range(nx + 1)] for j in range(ny + 1)]
    outer, inner = [], []
    for j in range(ny + 1):
        outer.append([m.bm.verts.new(v) for v in top[j]])
        row = []
        for i in range(nx + 1):
            across = top[j][min(nx, i + 1)] - top[j][max(0, i - 1)]
            down = top[min(ny, j + 1)][i] - top[max(0, j - 1)][i]
            normal = across.cross(-down).normalized()
            if normal.z < 0 and top[j][i].x > edge:
                normal = -normal
            row.append(m.bm.verts.new(top[j][i] - normal * 0.011))
        inner.append(row)
    faces = []
    for j in range(ny):
        for i in range(nx):
            faces.append(m.bm.faces.new((outer[j][i], outer[j][i + 1], outer[j + 1][i + 1], outer[j + 1][i])))
            faces.append(m.bm.faces.new((inner[j][i], inner[j + 1][i], inner[j + 1][i + 1], inner[j][i + 1])))
    rim = [(0, i) for i in range(nx)] + [(j, nx) for j in range(ny)] + [(ny, i) for i in range(nx, 0, -1)] + [(j, 0) for j in range(ny, 0, -1)]
    for (j, i), (l, k) in zip(rim, rim[1:] + rim[:1]):
        faces.append(m.bm.faces.new((outer[l][k], outer[j][i], inner[j][i], inner[l][k])))
    bands = (0.200, 0.150, -0.880, -0.925)
    m._finish(faces, lambda c, n: "krem" if any(abs(-c.y - b) < 0.012 for b in bands) or 0.515 < c.x < 0.540 or (c.x < edge and -0.150 < c.z < -0.125) else "renkli_mat", None)
    m.hull_box((right - edge, head - foot, 0.03), ((right + edge) / 2, -(head + foot) / 2, 0.015))


@item(kutle=0.16, malzeme="ahsap", tasinir=True, sekme=0.2)
def lobut(m):
    """Elma bowlinginin ahşap kedisi."""
    m.lathe([(0, 0), (0.026, 0, 0.004), (0.036, 0.040, 0.030), (0.034, 0.085, 0.030), (0.020, 0.125, 0.014), (0.0225, 0.142, 0.008), (0.0265, 0.168, 0.020), (0.018, 0.192, 0.012), (0, 0.197)],
            lambda c, n: "renkli" if 0.100 < c.z < 0.122 or 0.030 < c.z < 0.052 else "ahsap_acik", segments=36)
    for x in (-1, 1):
        m.lathe([(0.0085, 0), (0, 0.020)], "ahsap_acik", segments=12, matrix=move(x * 0.0135, 0, 0.183) @ turn("Y", x * 16))
        m.ball(0.0024, (x * 0.0085, -0.0238, 0.170), "siyah", segments=10)
    m.ball(1.0, (0, -0.0262, 0.163), "pembe", scale=(0.0028, 0.0018, 0.0020), segments=10)
    m.hull_rings([(0.026, 0), (0.036, 0.055), (0.030, 0.100), (0.026, 0.168), (0.016, 0.194)], sides=14)


# --- Kilimler ------------------------------------------------------------------------------------------------------------

@item(malzeme="yumusak", katman="sabit")
def yolluk(m):
    """Holün uzun kilimi: şeritler ve baklavalar."""
    w, l = 0.86, 2.70
    m.box((w, l, 0.008), (0, 0, 0.004), "renkli_mat", radius=0.003, steps=2)
    for s in (-1, 1):
        m.box((0.030, l - 0.10, 0.0092), (s * (w / 2 - 0.055), 0, 0.0046), "krem", radius=0.002, steps=1)
        for y, tall, paint in ((l / 2 - 0.070, 0.034, "krem"), (l / 2 - 0.130, 0.020, "mavi"), (l / 2 - 0.180, 0.034, "hardal")):
            m.box((w - 0.004, tall, 0.0094), (0, s * y, 0.0047), paint, radius=0.002, steps=1)
        for k in range(22):
            x = -w / 2 + 0.02 + k * (w - 0.04) / 21
            m.tube([(x, s * l / 2, 0.004), (x + 0.004 * math.sin(k * 2.0), s * (l / 2 + 0.045), 0.0025)], 0.0026, "krem", sides=6)
    for k in range(5):
        y = -0.88 + 0.44 * k
        for size, paint, z in ((0.190, "krem", 0.0096), (0.150, "mavi", 0.0100), (0.105, "hardal", 0.0104), (0.050, "krem", 0.0108)):
            m.prism([(0, -size), (size * 0.95, 0), (0, size), (-size * 0.95, 0)], 0.002, z, paint, radius=0.0008, steps=1, matrix=move(0, y))
    m.hull_box((w, l, 0.009), (0, 0, 0.0045))


@item(malzeme="yumusak", katman="sabit")
def yuvarlak_hali(m):
    """Yatak odasının tığ işi yuvarlak halısı."""
    rows = ((0.80, "krem"), (0.72, "renkli_mat"), (0.60, "krem"), (0.54, "pembe"), (0.42, "krem"), (0.36, "renkli_mat"), (0.24, "krem"), (0.16, "pembe"))
    for k, (radius, paint) in enumerate(rows):
        z = 0.0085 + 0.0005 * k
        m.lathe([(0, 0.001), (radius, 0.001, 0.003), (radius, z, 0.003), (0, z)], paint, segments=72)
    for k in range(40):
        a = 2 * math.pi * k / 40
        m.ball(1.0, (0.805 * math.cos(a), 0.805 * math.sin(a), 0.0045), "krem", scale=(0.040, 0.040, 0.0042), segments=14)
    m.hull_rings([(0.83, 0), (0.83, 0.010)], sides=28)


# --- Duvar süsleri ----------------------------------------------------------------------------------------------------------

@item(kutle=0.12, malzeme="kagit", asili=True, tasinir=True)
def takvim(m):
    m.box((0.200, 0.006, 0.290), (0, 0, 0), "kagit", radius=0.002, steps=1)
    m.box((0.186, 0.003, 0.140), (0, -0.0035, 0.066), "gok", radius=0.001, steps=1)
    m.ball(1.0, (0.030, -0.0045, 0.072), "hardal", scale=(0.022, 0.002, 0.022), segments=22)
    m.prism([(-0.093, -0.004), (-0.040, 0.050), (0.002, 0.012), (0.044, 0.040), (0.093, -0.004)], -0.001, 0.001, "yaprak", radius=0.0005, steps=1, matrix=move(0, -0.0050, 0.000) @ turn("X", 90))
    for r in range(4):
        for k in range(7):
            m.box((0.0140, 0.002, 0.0110), (-0.078 + 0.026 * k, -0.0034, -0.034 - 0.028 * r), "elma" if (r, k) == (2, 4) else "hasir", radius=0.001, steps=1)
    m.tube([(-0.050, 0, 0.144), (0, 0, 0.172), (0.050, 0, 0.144)], 0.0018, "deri", sides=6)
    m.hull_box((0.200, 0.010, 0.290), (0, 0, 0))


@item(kutle=0.15, malzeme="ahsap", asili=True, tasinir=True)
def kasnak(m):
    """Nakış kasnağı: gergin kumaşta işlenmiş kalp ve çiçekler."""
    m.tube([(0.115 * math.cos(a), 0, 0.115 * math.sin(a)) for a in (2 * math.pi * k / 48 for k in range(48))], 0.0075, "ahsap_acik", sides=10, closed=True)
    m.lathe([(0, -0.002), (0.113, -0.002), (0.113, 0.002), (0, 0.002)], "beyaz", segments=48, matrix=turn("X", 90))
    m.box((0.018, 0.012, 0.018), (0, 0, 0.128), "pirinc", radius=0.003, steps=2)
    heart = [(0.040 * 0.0625 * 16 * math.sin(t) ** 3, 0.0025 * (13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t))) for t in (2 * math.pi * k / 30 for k in range(30))]
    m.prism(heart[::-1], -0.0015, 0.0015, "elma", radius=0.0008, steps=1, matrix=move(0, -0.0035, 0.010) @ turn("X", 90))
    for k in range(10):
        a = 2 * math.pi * k / 10
        x, z = 0.078 * math.cos(a), 0.078 * math.sin(a)
        for j in range(5):
            b = 2 * math.pi * j / 5
            m.ball(1.0, (x + 0.0075 * math.cos(b), -0.0035, z + 0.0075 * math.sin(b)), ("pembe", "mavi", "hardal")[k % 3], scale=(0.0052, 0.0016, 0.0052), segments=10)
        m.ball(1.0, (x, -0.0045, z), "krem", scale=(0.0040, 0.0016, 0.0040), segments=10)
    m.hull_rings([(0.122, -0.008), (0.122, 0.008)], sides=20, matrix=turn("X", 90))


@item(pieces=8, seed=31, kutle=0.28, malzeme="seramik", kirilma=2.2, asili=True)
def duvar_tabagi(m):
    """Duvara asılan boyalı tabak."""
    face = turn("X", 90)
    m.lathe([(0, 0.004), (0.060, 0.004, 0.006), (0.100, 0.018, 0.010), (0.112, 0.020, 0.0015), (0.112, 0.016, 0.0015), (0.062, 0.000, 0.006), (0, 0.000)],
            lambda c, n: "renkli" if math.hypot(c.x, c.z) > 0.092 else "krem", segments=48, matrix=face)
    for k in range(8):
        a = 2 * math.pi * k / 8
        m.ball(1.0, (0.034 * math.cos(a), -0.0055, 0.034 * math.sin(a)), "mavi", scale=(0.013, 0.0016, 0.013), segments=14)
    m.ball(1.0, (0, -0.0065, 0), "hardal", scale=(0.0145, 0.0022, 0.0145), segments=16)
    m.hull_rings([(0.112, 0.020), (0.062, 0.0)], sides=20, matrix=face)


@item(kutle=0.06, malzeme="yumusak", asili=True, tasinir=True)
def tutacak(m):
    """Fırın eldiveni."""
    outline = [(-0.045, -0.120), (0.045, -0.120), (0.050, -0.020), (0.072, -0.002), (0.082, 0.030), (0.066, 0.042), (0.046, 0.022), (0.046, 0.070), (0.030, 0.110), (0.0, 0.122), (-0.030, 0.110), (-0.048, 0.070)]
    m.prism(outline, -0.012, 0.012, "renkli_mat", radius=0.009, steps=4, matrix=turn("X", 90))
    m.box((0.104, 0.030, 0.034), (0, 0, -0.112), "krem", radius=0.008, steps=3)
    m.tube(arc(0.012, 0, 180, 10, (0, 0, 0.118)), 0.0028, "krem", sides=8)
    m.hull([(x, y, z) for x, z in ((-0.045, -0.125), (0.045, -0.125), (0.080, 0.030), (0.030, 0.112), (-0.030, 0.112), (-0.048, 0.050)) for y in (-0.011, 0.011)])


def sarkan_bitki(m):
    rng = random.Random(5)
    for k in range(15):
        a = 2.4 * k
        reach, drop = rng.uniform(0.075, 0.105), rng.uniform(0.06, 0.36)
        path = curve([(0.02 * math.cos(a), 0.02 * math.sin(a), -0.330), (reach * 0.7 * math.cos(a), reach * 0.7 * math.sin(a), -0.285), (reach * math.cos(a), reach * math.sin(a), -0.330),
                      (reach * 1.06 * math.cos(a + 0.1), reach * 1.06 * math.sin(a + 0.1), -0.340 - drop)], 5)
        m.tube(path, 0.0022, "sap", sides=6)
        for i in range(2, len(path), 2):
            p = Vector(path[i])
            m.ball(1.0, p + Vector((math.cos(a + i) * 0.012, math.sin(a + i) * 0.012, 0)), "yaprak" if (i + k) % 3 else "kaktus", scale=(0.0150, 0.0110, 0.0045), segments=10, matrix=turn("Y", 28 * math.sin(i * 1.9 + k), p))


@item(pieces=7, seed=33, kutle=0.90, malzeme="seramik", kirilma=1.8, asili=True, whole=(sarkan_bitki,))
def askili_saksi(m):
    """Tavandan iple sarkan saksı. Başlangıç noktası asıldığı kanca."""
    for k in range(4):
        a = math.pi / 4 + k * math.pi / 2
        m.tube([(0, 0, 0), (0.030 * math.cos(a), 0.030 * math.sin(a), -0.120), (0.100 * math.cos(a), 0.100 * math.sin(a), -0.335), (0.084 * math.cos(a), 0.084 * math.sin(a), -0.430), (0, 0, -0.480)], 0.0036, "krem", sides=8)
    m.lathe([(0, -0.465), (0.050, -0.465, 0.010), (0.088, -0.400, 0.030), (0.096, -0.330, 0.004), (0.088, -0.326, 0.003), (0.080, -0.345), (0, -0.345)], lambda c, n: "toprak" if c.z > -0.350 and n.z > 0.8 and math.hypot(c.x, c.y) < 0.08 else "renkli", segments=36)
    m.hull_rings([(0.050, -0.465), (0.096, -0.340), (0.080, -0.280)], sides=16)
