"""Evin kendisini üretir: odaların duvarları, zeminleri, kapılar, pencereler, perdeler ve bahçe.

Ölçüler house_plan.py dosyasındadır. Duvar kâğıdı, fayans ve parke desenleri modelde değil,
game/world/surfaces içindeki malzemelerdedir; UV değerleri metredir.

Kullanım: blender --background --factory-startup --python tools/blender/make_house.py -- assets/house [ad ...]
"""

import math
import random
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import house_plan as plan  # noqa: E402
import shapes  # noqa: E402
from kawaii import ON, YUKARI, birlesik_cizgi, bulut, cicek, cicek_cizgisi, fiyonk, firfir, kalp, kalp_cizgisi, kedi_basi, kulaklar, pati, sisir, yildiz, yildiz_cizgisi, yuvarla, yuz  # noqa: E402
from registry import arc, move, ring, turn  # noqa: E402
from shapes import Model, bmesh_to_object, clear_scene, curve, write_glb  # noqa: E402

SURFACES = {
    "duvar": (1.00, 0.93, 0.90), "tavan": (1.00, 0.98, 0.96), "zemin": (0.90, 0.76, 0.62), "pervaz": (1.00, 0.985, 0.97),
    "cephe": (1.00, 0.90, 0.90), "kiremit_cati": (0.96, 0.62, 0.66), "cim": (0.56, 0.78, 0.44), "cali": (0.46, 0.70, 0.44),
    "cali_acik": (0.62, 0.82, 0.50), "sakura": (1.00, 0.76, 0.85), "sakura_acik": (1.00, 0.87, 0.91), "tas": (0.92, 0.88, 0.90), "kabuk": (0.62, 0.45, 0.38), "citten": (1.00, 0.98, 0.97),
}
shapes.PALETTE.update({name: (color, 0.9, 0.0, 1.0) for name, color in SURFACES.items()})
for room in plan.ROOMS:
    for part, base in (("duvar", "duvar"), ("lambri", "pervaz"), ("zemin", "zemin")):
        shapes.PALETTE[f"{part}_{room}"] = (SURFACES[base], 0.9, 0.0, 1.0)
# Desenli tavanlar; öteki odaların tavanı düzdür.
CEILINGS = {"kedi": "tavan_kedi", "yatak": "tavan_yatak", "gizli": "tavan_yatak"}
shapes.PALETTE.update({name: (SURFACES["tavan"], 0.95, 0.0, 1.0) for name in CEILINGS.values()})
shapes.PALETTE.update({
    "cam_pencere": ((0.86, 0.94, 0.97), 0.03, 0.0, 0.12),
    "perde": ((1.00, 0.95, 0.95), 0.95, 0.0, 1.0),
    "kirmizi_kapi": ((0.93, 0.33, 0.44), 0.40, 0.0, 1.0),
    "lokma_mavi": ((0.27, 0.55, 0.88), 0.30, 0.0, 1.0),
    "lokma_acik": ((0.70, 0.88, 0.98), 0.35, 0.0, 1.0),
    "lokma_yuzgec": ((0.36, 0.66, 0.95), 0.40, 0.0, 0.92),
    "kum": ((0.93, 0.83, 0.62), 0.95, 0.0, 1.0),
    "yosun": ((0.30, 0.62, 0.36), 0.60, 0.0, 1.0),
    "altin": ((0.98, 0.78, 0.30), 0.22, 1.0, 1.0),
})
shapes.GLOWING["isik"] = 1.6
shapes.PALETTE.update({name: ((1.0, 1.0, 1.0), 1.0, 0.0, 1.0) for name in ("ufuk", "gokkubbe")})
BUILDS = {}


def house(function):
    BUILDS[function.__name__] = function
    return function


class Shell(Model):
    """Oda kabuğu: UV'si metre olan düz yüzler ve kutu çarpışmalar."""

    def __init__(self, name):
        super().__init__(name)
        self.uv = self.bm.loops.layers.uv.new("UVMap")
        self.solids = []  # (tür, köşeler)

    def quad(self, corners, uvs, paint):
        """Köşeler Godot eksenlerinde ve dışarıdan bakınca saat yönünün tersine verilir."""
        verts = [self.bm.verts.new(blender(*corner)) for corner in corners]
        face = self.bm.faces.new(verts)
        face.material_index = self.slot(paint)
        face.smooth = False
        for loop, uv in zip(face.loops, uvs):
            loop[self.uv].uv = uv
        return face

    def solid(self, kind, low, high):
        """Godot eksenlerinde kutu çarpışma. kind: duvar, zemin, tavan, cam, pervaz."""
        self.solids.append((kind, [blender(x, y, z) for x in (low[0], high[0]) for y in (low[1], high[1]) for z in (low[2], high[2])]))


def blender(x, y, z):
    return Vector((x, -z, y))


def place(axis, line, offset, u, v):
    """Duvar koordinatından (u boyunca, v yükseklik) dünyaya."""
    return (line + offset, v, u) if axis == "x" else (u, v, line + offset)


def cells(start, end, low, high, holes):
    """Duvarı boşlukların çevresinde dikdörtgenlere böler."""
    us = sorted({start, end} | {min(max(edge, start), end) for hole in holes for edge in hole[2:4]})
    for u0, u1 in zip(us, us[1:]):
        middle = (u0 + u1) / 2
        # Bu kuşağa değmeyen boşluk sayılmaz; yoksa altındaki parça kuşağın dışına taşar.
        gaps = sorted((max(hole[4], low), min(hole[5], high)) for hole in holes if hole[2] < middle < hole[3] and hole[4] < high and hole[5] > low)
        at = low
        for bottom, top in gaps + [(high, high)]:
            if bottom - at > 1e-4:
                yield u0, u1, at, bottom
            at = max(at, top)


def wall_face(m, axis, line, facing, offset, start, end, low, high, holes, paint, flip=False):
    """Tek yüzlü duvar; facing yüzün baktığı yön (+1 artan eksen)."""
    for u0, u1, v0, v1 in cells(start, end, low, high, holes):
        corners = [place(axis, line, offset, u, v) for u, v in ((u0, v0), (u1, v0), (u1, v1), (u0, v1))]
        uvs = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
        # Yön: z duvarı güneye, x duvarı batıya bakarken bu sıra doğrudur.
        if (axis == "z") != (facing > 0):
            corners, uvs = corners[::-1], uvs[::-1]
        m.quad(corners, uvs, paint)


def free_spans(start, end, holes, low, high, gap=0.0):
    """Duvar boyunca, low-high yüksekliğinde boşluğa rastlamayan aralıklar."""
    at = start
    for near, far in [(hole[2] - gap, hole[3] + gap) for hole in holes if hole[4] < high and hole[5] > low] + [(end, end)]:
        if near - at > 0.02:
            yield at, near
        at = max(at, far)


def strip(m, axis, line, facing, start, end, holes, size, height, paint, radius=0.006, gap=0.0):
    """Duvar boyunca uzanan çıta (süpürgelik, lambri başlığı, tavan kartonpiyeri); boşluklarda kesilir."""
    for low, high in free_spans(start, end, holes, height - size[1] / 2, height + size[1] / 2, gap):
        long, middle = high - low, (low + high) / 2
        x, y, z = place(axis, line, facing * (plan.INNER + size[0] / 2 - 0.002), middle, height)
        box = (size[0], long, size[1]) if axis == "x" else (long, size[0], size[1])
        m.box(box, blender(x, y, z), paint, radius=radius, steps=3)


def lace(m, axis, line, facing, start, end, holes, height, paint, size=0.045, gap=0.0):
    """Lambri başlığının altından sarkan tarak kenar: yan yana yarım daireler."""
    front, back = facing * (plan.INNER + 0.014), facing * (plan.INNER - 0.002)
    for low, high in free_spans(start, end, holes, height - size, height, gap):
        count = max(1, round((high - low) / (size * 2)))
        r = (high - low) / count / 2
        for k in range(count):
            middle = low + r * (2 * k + 1)
            points = [(middle - r * math.cos(math.pi * i / 7), height - size * math.sin(math.pi * i / 7)) for i in range(8)]
            outer = [m.bm.verts.new(blender(*place(axis, line, front, u, v))) for u, v in points]
            inner = [m.bm.verts.new(blender(*place(axis, line, back, u, v))) for u, v in points]
            faces = [m.bm.faces.new(outer)] + [m.bm.faces.new((outer[i], outer[i + 1], inner[i + 1], inner[i])) for i in range(7)]
            m._finish(faces, paint, None)
            faces[0].smooth = False


def room_shell(name):
    m = Shell(f"oda_{name}")
    (x0, x1), (z0, z1), floor_kind = plan.ROOMS[name]
    a, b, c, d, h = x0 + plan.INNER, x1 - plan.INNER, z0 + plan.INNER, z1 - plan.INNER, plan.HEIGHT
    # Zemin duvar çizgisine kadar uzanır; kapı boşluklarının altı da döşeli olur.
    m.quad([(x0, 0, z1), (x1, 0, z1), (x1, 0, z0), (x0, 0, z0)], [(x0, z1), (x1, z1), (x1, z0), (x0, z0)], f"zemin_{name}")
    m.quad([(a, h, c), (b, h, c), (b, h, d), (a, h, d)], [(a, c), (b, c), (b, d), (a, d)], CEILINGS.get(name, "tavan"))
    m.solid("zemin", (x0 - 0.35, -0.30, z0 - 0.35), (x1 + 0.35, 0.0, z1 + 0.35))
    m.solid("tavan", (x0 - 0.35, h, z0 - 0.35), (x1 + 0.35, h + 0.30, z1 + 0.35))
    panel = plan.PANEL[name]
    tiled = name in plan.TILED
    for axis, line, facing, start, end in plan.sides(name):
        low, high = start + plan.INNER, end - plan.INNER
        holes = plan.openings(axis, line, start, end, 0.028)
        offset = facing * plan.INNER
        wall_face(m, axis, line, facing, offset, low, high, 0.0, panel, holes, f"lambri_{name}")
        wall_face(m, axis, line, facing, offset, low, high, panel, h, holes, f"duvar_{name}")
        strip(m, axis, line, facing, low, high, holes, (0.026, 0.120), 0.060, "pervaz", radius=0.012, gap=0.066)
        strip(m, axis, line, facing, low, high, holes, (0.026 if tiled else 0.034, 0.040 if tiled else 0.050), panel, "pervaz", radius=0.013 if tiled else 0.016, gap=0.066)
        if not tiled:
            lace(m, axis, line, facing, low, high, holes, panel - 0.020, "pervaz", gap=0.066)
        # Kartonpiyerin yuvarlak üst kenarı tavanın içinde kalır; arada oluk kalırsa gökyüzünün mavisi sızar.
        strip(m, axis, line, facing, low, high, [], (0.070, 0.100), h - 0.070 + 0.050, "pervaz", radius=0.032)
        # Çarpışma: odanın payına düşen yarım duvar (dış duvarda bütün kalınlık). Ev düz bir dikdörtgen olmadığı için
        # aynı duvarın bir parçası dışarıya, bir parçası öteki odaya bakabilir.
        parts = plan.spans(axis, line, facing, start, end)
        for at, to, outer in parts:
            u_from = at - 0.07 if at == start else at
            u_to = to + 0.07 if to == end else to
            for u0, u1, v0, v1 in cells(u_from, u_to, 0.0, h, plan.openings(axis, line, start, end)):
                near, far = place(axis, line, offset, u0, v0), place(axis, line, -facing * (plan.OUTER if outer else 0.0), u1, v1)
                m.solid("duvar", [min(p) for p in zip(near, far)], [max(p) for p in zip(near, far)])
        for kind, title, u0, u1, v0, v1 in plan.openings(axis, line, start, end):
            if kind == "pencere":
                window_part(m, axis, line, facing, u0, u1, v0, v1, name)
    return m


def on_wall(axis, line, facing, u, v, out=0.0):
    """Duvarın yüzüne süs asmak için: süsün önü (-Y) odaya bakar, başlangıcı duvar yüzünden out kadar önde durur."""
    yaw = {("z", 1): 0, ("z", -1): 180, ("x", 1): 90, ("x", -1): -90}[(axis, facing)]
    return move(*blender(*place(axis, line, facing * (plan.INNER + out), u, v))) @ turn("Z", yaw)


def window_part(m, axis, line, facing, u0, u1, v0, v1, room):
    """Pencere: kasa, kayıtlar, cam, denizlik. Çarpışması cam ve denizliktir."""
    wide, tall, middle, center = u1 - u0, v1 - v0, (u0 + u1) / 2, (v0 + v1) / 2
    glass, inside, outside = -facing * 0.17, facing * plan.INNER, -facing * plan.OUTER

    def bar(du, dv, size_u, size_v, offset, depth, paint="pervaz", radius=0.006):
        x, y, z = place(axis, line, offset, middle + du, center + dv)
        m.box((depth, size_u, size_v) if axis == "x" else (size_u, depth, size_v), blender(x, y, z), paint, radius=radius, steps=3)
    # Duvar kalınlığını kaplayan kasa
    lining, reach = (inside + outside) / 2, abs(inside - outside)
    for s in (-1, 1):
        bar(s * (wide / 2 + 0.012), 0, 0.034, tall + 0.05, lining, reach)
    bar(0, tall / 2 + 0.012, wide + 0.05, 0.034, lining, reach)
    bar(0, -tall / 2 - 0.012, wide + 0.05, 0.034, lining, reach)
    # Doğrama
    for s in (-1, 1):
        bar(s * (wide / 2 - 0.030), 0, 0.060, tall, glass, 0.050, radius=0.010)
        bar(0, s * (tall / 2 - 0.030), wide, 0.060, glass, 0.050, radius=0.010)
    bar(0, 0, 0.052, tall - 0.05, glass, 0.054, radius=0.012)
    for s in (-1, 1):
        bar(s * wide / 4, 0.16 * tall, wide / 2 - 0.03, 0.026, glass, 0.036, radius=0.009)
    bar(0, 0, wide - 0.05, tall - 0.05, glass, 0.006, "cam_pencere", radius=0)
    x, y, z = place(axis, line, glass - facing * 0.045, middle, center)
    size = (0.090, tall + 0.1, wide + 0.1) if axis == "x" else (wide + 0.1, tall + 0.1, 0.090)
    m.solid("cam", (x - size[0] / 2, y - size[1] / 2, z - size[2] / 2), (x + size[0] / 2, y + size[1] / 2, z + size[2] / 2))
    # İç pervaz ve denizlik; kedi odasında pencerenin kulakları, ötekilerde kalbi olur
    trim = facing * (plan.INNER + 0.012)
    for s in (-1, 1):
        bar(s * (wide / 2 + 0.042), 0.02, 0.084, tall + 0.12, trim, 0.032, radius=0.014)
    bar(0, tall / 2 + 0.048, wide + 0.21, 0.090, trim, 0.036, radius=0.016)
    top = v1 + 0.090
    if room == "kedi":
        kulaklar(m, 0.30, 0.26, wide - 0.16, "pervaz", "pudra", on_wall(axis, line, facing, middle, top, 0.016) @ Matrix.Diagonal((1, 0.22, 1, 1)), yatik=10)
    else:
        kalp(m, 0.115, 0.022, "seker", on_wall(axis, line, facing, middle, top - 0.036, 0.028))
    deep = 0.25 + plan.INNER + 0.10
    x, y, z = place(axis, line, facing * (deep / 2 - 0.16), middle, v0 - 0.004)
    size = (deep, wide + 0.20, 0.034) if axis == "x" else (wide + 0.20, deep, 0.034)
    m.box(size, blender(x, y - 0.013, z), "pervaz", radius=0.013, steps=4)
    size = (size[0], size[2], size[1])
    m.solid("pervaz", (x - size[0] / 2, v0 - 0.034, z - size[2] / 2), (x + size[0] / 2, v0, z + size[2] / 2))


for room in plan.ROOMS:
    BUILDS[f"oda_{room}"] = lambda room=room: room_shell(room)


def kabarik(m, merkez, toplar, paint, dilim=36, kat=20, yumusak=0.05, eksen=None, alt=None):
    """Toplardan tek kat kabarık yüzey: merkezden her yöne bakılır, o yöndeki en uzak top yüzeyi alınır.

    Loblar belirgin kalır, aralarındaki dikişler yumuşar (yumusak, metre). eksen kutupların yönüdür: uzun bulutlarda
    yan yatırılır. alt verilirse yüzey o yüksekliğin altına inmez (Blender ekseninde). Yüzleri döndürür.
    """
    merkez, spin = Vector(merkez), (eksen or Matrix()).to_3x3()
    balls = [(Vector(center) - merkez, r) for center, r in toplar]

    def at(way):
        reach = []
        for center, r in balls:
            along = center.dot(way)
            inside = r * r - (center.length_squared - along * along)
            if inside > 0 and along + math.sqrt(inside) > 0:
                reach.append(along + math.sqrt(inside))
        most = max(reach)
        point = merkez + way * (most + yumusak * math.log(sum(math.exp((far - most) / yumusak) for far in reach)))
        if alt is not None and point.z < alt:
            point.z = alt
        return m.bm.verts.new(point)
    rings = [[at(spin @ Vector((0, 0, 1)))]]
    for i in range(1, kat):
        a = math.pi * i / kat
        rings.append([at(spin @ Vector((math.sin(a) * math.cos(b), math.sin(a) * math.sin(b), math.cos(a)))) for b in (2 * math.pi * (j + 0.5 * (i % 2)) / dilim for j in range(dilim))])
    rings.append([at(spin @ Vector((0, 0, -1)))])
    faces = []
    for i, (one, other) in enumerate(zip(rings, rings[1:])):
        for j in range(dilim):
            k = (j + 1) % dilim
            if len(one) == 1:
                faces.append(m.bm.faces.new((one[0], other[j], other[k])))
            elif len(other) == 1:
                faces.append(m.bm.faces.new((one[j], other[0], one[k])))
            else:
                # Tek ve çift halkalar yarım dilim kayıktır; üçgenler eşkenara yakın olur.
                shift = i % 2
                faces.append(m.bm.faces.new((one[j], other[j], one[k]) if shift == 0 else (one[j], other[j], other[k])))
                faces.append(m.bm.faces.new((other[j], other[k], one[k]) if shift == 0 else (one[j], other[k], one[k])))
    for face in faces:
        face.normal_update()
    m._paint(faces, paint)
    return [(face.calc_center_median(), face.normal.copy()) for face in faces]


def loblar(rng, merkez, buyuk, sayi, basik=0.85, lob=0.40, uzak=0.74):
    """Bir gövde ve çevresine eşit dağılmış loblar: kabarik() için toplar."""
    merkez = Vector(merkez)
    made = [(merkez, buyuk * 0.80)]
    for k in range(sayi):
        z = 1 - 2 * (k + 0.5) / sayi
        a, r = k * 2.39996 + rng.uniform(-0.22, 0.22), math.sqrt(1 - z * z)
        made.append((merkez + Vector((r * math.cos(a), r * math.sin(a), z * basik)) * buyuk * uzak * rng.uniform(0.93, 1.05), buyuk * lob * rng.uniform(0.84, 1.14)))
    return made


def yuzeyde(spot, normal, turn_by=0.0):
    """Kabartmanın önünü (-Y) yüzeyin baktığı yöne çeviren matris."""
    return Matrix.Translation(spot) @ normal.to_track_quat("-Y", "Z").to_matrix().to_4x4() @ turn("Y", turn_by)


def serp(m, rng, surface, count, apart, build, up=-0.2):
    """Yüzeye birbirinden uzak süsler serper: build(matris, sıra)."""
    taken = []
    for _ in range(count * 30):
        spot, normal = rng.choice(surface)
        if normal.z < up or any((spot - other).length < apart for other in taken):
            continue
        build(yuzeyde(spot, normal, rng.uniform(-30, 30)), len(taken))
        taken.append(spot)
        if len(taken) == count:
            return


def lale(m, spot, tall, paint, rng, az=False):
    """Lale: ince sap, iki kıvrık yaprak, üç dış ve üç iç taç yaprağı. spot dibin Blender'daki yeri; az daha sadesidir."""
    lean = rng.uniform(-0.14, 0.14)
    head = spot + Vector((lean * tall, 0, tall))
    m.tube([spot, spot + Vector((lean * tall * 0.4, 0, tall * 0.55)), head], [0.0065, 0.0055, 0.0050], "cali_acik", sides=4)
    for k in range(4 if az else 6):
        a, near = (2 * math.pi * k / 3 + 0.3, k == 3) if az else (math.pi * k / 3 + 0.3, k % 2)
        out = 0.0 if az and near else 0.0175 - 0.005 * near
        side = Matrix.Translation(head + Vector((0, 0, 0.030 + 0.004 * near))) @ turn("Z", math.degrees(a)) @ move(out, 0, 0) @ turn("Y", 6 if out else 0)
        m.ball(1.0, (0, 0, 0), paint, scale=(0.0115 if out else 0.018, 0.0205 if not az else 0.0225, 0.0400 - 0.004 * near), segments=8 if out else 6, matrix=side)
    for s in (1,) if az else (-1, 1):
        a = rng.uniform(-0.5, 0.5) + (0 if s > 0 else math.pi)
        way = Vector((math.cos(a), math.sin(a), 0))
        path = curve([spot, spot + way * 0.022 + Vector((0, 0, tall * 0.42)), spot + way * 0.060 + Vector((0, 0, tall * 0.74)), spot + way * 0.095 + Vector((0, 0, tall * 0.66))], 2)
        m.tube(path, [0.0045, 0.0125, 0.0150, 0.0135, 0.0095, 0.0050, 0.0015][:len(path)], "cali_acik", sides=4, flat=0.28)


@house
def cephe():
    """Evin dışı ve çatısı: pencereden görünür, güneşi keser."""
    m = Shell("cephe")
    h, out = plan.HEIGHT + 0.25, plan.OUTER
    runs = plan.facade()

    def reach(axis, line, facing, u, way):
        """Köşede dış yüzün nereye kadar gideceği: dışbükey köşede uzar, girintide kısalır."""
        x, z = (line + facing * 0.01, u + way * 0.01) if axis == "x" else (u + way * 0.01, line + facing * 0.01)
        return u - way * out if plan.room_at(x, z) else u + way * out
    for axis, line, facing, start, end in runs:
        holes = plan.openings(axis, line, start, end, 0.02)
        wall_face(m, axis, line, facing, facing * out, reach(axis, line, facing, start, -1), reach(axis, line, facing, end, 1), -0.30, h, holes, "cephe")
        for kind, title, u0, u1, v0, v1 in plan.openings(axis, line, start, end):
            wide, middle, depth = u1 - u0, (u0 + u1) / 2, facing * (out + 0.014)
            for du, dv, su, sv in ((-(wide / 2 + 0.05), 0, 0.10, v1 - v0 + 0.20), (wide / 2 + 0.05, 0, 0.10, v1 - v0 + 0.20), (0, (v1 - v0) / 2 + 0.05, wide + 0.24, 0.10)):
                x, y, z = place(axis, line, depth, middle + du, (v0 + v1) / 2 + dv)
                m.box((0.040, su, sv) if axis == "x" else (su, 0.040, sv), blender(x, y, z), "pervaz", radius=0.014, steps=2)
            if kind == "pencere" and v0 > 0.5:
                # Pencerenin önünde çiçek kutusu
                x, y, z = place(axis, line, facing * (out + 0.10), middle, v0 - 0.12)
                m.box((0.16, wide * 0.9, 0.15) if axis == "x" else (wide * 0.9, 0.16, 0.15), blender(x, y, z), "pudra", radius=0.03, steps=3)
                rng = random.Random(int(middle * 100))
                count = int(wide / 0.17)
                for k in range(count + 2):
                    u = middle + (k - (count + 1) / 2) * wide * 0.84 / (count + 1)
                    x, y, z = place(axis, line, facing * (out + 0.10 + rng.uniform(-0.015, 0.015)), u, v0 - 0.055 + rng.uniform(0, 0.015))
                    m.ball(wide * 0.86 / (count + 1) * 0.62, blender(x, y, z), "cali_acik", scale=(1, 1, 0.72), segments=10)
                for k in range(count):
                    u = middle + (k - (count - 1) / 2) * wide * 0.80 / max(count - 1, 1) + rng.uniform(-0.02, 0.02)
                    x, y, z = place(axis, line, facing * (out + 0.10 + rng.uniform(-0.03, 0.03)), u, v0 - 0.05)
                    lale(m, Vector(blender(x, y, z)), rng.uniform(0.080, 0.125), ("seker", "sakura", "limonata", "lila")[k % 4], rng, az=True)
    # Dış kapının üstünde çizgili, tarak kenarlı tente ve kedi kulaklı küçük alınlık
    axis, line, middle = plan.DOORS["giris"]
    stripes, wide, deep = 9, 1.62, 0.62
    for k in range(stripes):
        u0, u1 = middle - wide / 2 + wide * k / stripes, middle - wide / 2 + wide * (k + 1) / stripes
        paint = "seker" if k % 2 == 0 else "sut"
        near, far = line + out + 0.005, line + out + deep
        for low, sign in ((0.0, 1), (-0.012, -1)):
            corners = [(u0, 2.62 + low, near), (u0, 2.34 + low, far), (u1, 2.34 + low, far), (u1, 2.62 + low, near)][::sign]
            m.quad(corners, [(0, 0)] * 4, paint)
        r = (u1 - u0) / 2
        edge = [m.bm.verts.new(blender(u0 + r - r * math.cos(math.pi * i / 8), 2.34 - 0.115 * math.sin(math.pi * i / 8), far)) for i in range(9)]
        for points in (edge, [m.bm.verts.new(v.co + Vector((0, 0.006, 0))) for v in edge][::-1]):
            m._paint([m.bm.faces.new(points)], paint)
    for s in (-1, 1):
        m.tube([blender(middle + s * wide * 0.47, 2.22, line + out), blender(middle + s * wide * 0.47, 2.33, line + out + deep * 0.95)], 0.012, "pirinc", sides=8)
    # Tavan döşemesi: ışık sızmasın diye kalın
    for (x0, x1), (z0, z1), _ in plan.ROOMS.values():
        m.box((x1 - x0 + 2 * out, z1 - z0 + 2 * out, 0.22), blender((x0 + x1) / 2, plan.HEIGHT + 0.125, (z0 + z1) / 2), "cephe", radius=0, steps=1)
    # Kırma çatılar: ana gövde ve kedi odası; küçüğü büyüğün içine girer
    x_low, x_high, z_low, z_high = plan.bounds()
    main = min(x for room, ((x, _), _, _) in plan.ROOMS.items() if room != "kedi")
    (kx0, kx1), (kz0, kz1), _ = plan.ROOMS["kedi"]
    e = 0.45
    for x0, x1, z0, z1, ridge, inset_low, inset_high in ((main, x_high, z_low, z_high, 2.1, 5.2, 5.2), (kx0, kx1 + 3.4, kz0, kz1, 1.35, 2.6, 0.2)):
        base = [(x0 - out - e, h, z0 - out - e), (x1 + out + e, h, z0 - out - e), (x1 + out + e, h, z1 + out + e), (x0 - out - e, h, z1 + out + e)]
        top = [(x0 + inset_low, h + ridge, (z0 + z1) / 2), (x1 - inset_high, h + ridge, (z0 + z1) / 2)]
        for face in ((base[3], base[2], top[1], top[0]), (base[1], base[0], top[0], top[1]), (base[0], base[3], top[0]), (base[2], base[1], top[1])):
            m.quad(face, [(p[0], p[2]) for p in face], "kiremit_cati")
        m.quad(base, [(p[0], p[2]) for p in base], "cephe")
    return m


@house
def kasalar():
    """Kapı kasaları, kemer, kedi geçitlerinin ve yuvarlak deliğin ağzı."""
    m = Shell("kasalar")
    for name, (axis, line, middle) in plan.DOORS.items():
        wide, tall = plan.DOOR
        outer = plan.is_outer(axis, line, middle)
        inward = plan.facing_of(axis, line, middle) if outer else 1
        lining, reach = (-inward * 0.115, 0.38) if outer else (0.0, 0.152)

        def bar(du, v, size_u, size_v, offset, depth, radius=0.007):
            x, y, z = place(axis, line, offset, middle + du, v)
            m.box((depth, size_u, size_v) if axis == "x" else (size_u, depth, size_v), blender(x, y, z), "pervaz", radius=radius, steps=3)
        for s in (-1, 1):
            bar(s * (wide / 2 + 0.014), tall / 2, 0.028, tall, lining, reach)
        bar(0, tall + 0.014, wide + 0.056, 0.028, lining, reach)
        for face in ((inward,) if outer else (-1, 1)):
            for s in (-1, 1):
                bar(s * (wide / 2 + 0.052), tall / 2 + 0.01, 0.086, tall + 0.02, face * (plan.INNER + 0.014), 0.034, radius=0.014)
                bar(s * (wide / 2 + 0.052), 0.085, 0.098, 0.170, face * (plan.INNER + 0.018), 0.042, radius=0.016)
            bar(0, tall + 0.052, wide + 0.19, 0.090, face * (plan.INNER + 0.014), 0.036, radius=0.016)
            # Kasanın tepesinde kedi kulakları ve ortada kalp
            spot = on_wall(axis, line, face, middle, tall + 0.090, 0.012)
            kulaklar(m, 0.17, 0.15, wide - 0.02, "pervaz", "pudra", spot @ Matrix.Diagonal((1, 0.28, 1, 1)), yatik=10)
            kalp(m, 0.105, 0.022, "seker", on_wall(axis, line, face, middle, tall + 0.056, 0.030))
        # Eşik
        bar(0, 0.003, wide, 0.012, lining, reach + 0.01, radius=0.005)
    for name, (axis, line, middle) in plan.PASSAGES.items():
        wide, tall = plan.CAT_HOLE
        r = wide / 2 - 0.004
        mouth(m, axis, line, middle, arch_line(r, tall - r - 0.004), tall - r - 0.004, r + 0.052,
              [[(s * 0.186, 0.235), (s * 0.196, 0.425), (s * 0.052, 0.350)][::s] for s in (-1, 1)], "pudra", 0.024)
    for name, (axis, line, middle, wide, tall) in plan.ARCHES.items():
        r = wide / 2 - 0.004
        mouth(m, axis, line, middle, arch_line(r, tall - r - 0.004, 40), tall - r - 0.004, r + 0.125,
              [[(s * 0.735, 1.80), (s * 0.780, 2.50), (s * 0.200, 2.235)][::s] for s in (-1, 1)], "pervaz", 0.040)
        for face in (-1, 1):
            for s in (-1, 1):
                ear = yuvarla([(s * 0.690, 2.060), (s * 0.722, 2.390), (s * 0.420, 2.250)][::s], 0.22, 3)
                sisir(m, [(face_side(axis, face) * u, v) for u, v in ear][::face_side(axis, face)], 0.012, "pudra", on_wall(axis, line, face, middle, 0.0, 0.039))
            cicek(m, 0.15, 0.022, "seker", "limonata", on_wall(axis, line, face, middle, tall + 0.062, 0.038))
    for name, (axis, line, middle, low, wide) in plan.PORTHOLES.items():
        r, center = wide / 2 - 0.006, low + wide / 2
        circle = [(r * math.cos(a), center + r * math.sin(a)) for a in (2 * math.pi * k / 48 for k in range(48))]
        petals = [(0.255 * math.cos(a), 0.255 * math.sin(a), 0.098) for a in (2 * math.pi * k / 10 for k in range(10))]
        rim = [(u, v + center) for u, v in birlesik_cizgi(petals + [(0, 0, 0.300)], 48)]
        frame(m, axis, line, middle, circle, rim, "seker", 0.032, closed=True)
    return m


def face_side(axis, facing):
    """on_wall ile asılan süsün sağı duvarda artan yöne mi bakıyor (+1), eksilene mi (-1)?"""
    return {("z", 1): 1, ("z", -1): -1, ("x", 1): -1, ("x", -1): 1}[(axis, facing)]


def arch_line(r, spring, steps=20):
    """Kemerin iç çizgisi: soldaki tabandan başlar, tepeden dolanıp sağdaki tabanda biter."""
    return [(-r, 0.0)] + [(-r * math.cos(math.pi * k / steps), spring + r * math.sin(math.pi * k / steps)) for k in range(steps + 1)] + [(r, 0.0)]


def mouth(m, axis, line, middle, inner, spring, edge, ears, paint, thick):
    """Kedi kulaklı kemer çerçevesi: duvardaki dikdörtgen boşluğun köşelerini örter."""
    outer = [(-edge, 0.0)]
    for u, v in inner[1:-1]:
        a = math.atan2(v - spring, u)
        far = edge
        for ear in ears:
            for (x0, y0), (x1, y1) in zip(ear, ear[1:] + ear[:1]):
                ex, ey, px, py, dx, dy = x1 - x0, y1 - y0, x0, y0 - spring, math.cos(a), math.sin(a)
                cross = dx * ey - dy * ex
                if abs(cross) > 1e-9:
                    t, w = (px * ey - py * ex) / cross, (px * dy - py * dx) / cross
                    if t > 0 and 0 <= w <= 1:
                        far = max(far, t)
        outer.append((far * math.cos(a), spring + far * math.sin(a)))
    frame(m, axis, line, middle, inner, outer + [(edge, 0.0)], paint, thick)


def frame(m, axis, line, middle, inner, outer, paint, thick, closed=False):
    """Duvarın iki yüzünde inner ile outer arasını kaplayan pahlı çerçeve ve aradaki kalınlık."""
    def spot(point, offset):
        return m.bm.verts.new(blender(*place(axis, line, offset, middle + point[0], point[1])))

    def between(a, b, share):
        return a[0] + (b[0] - a[0]) * share, a[1] + (b[1] - a[1]) * share
    pairs = list(zip(inner, outer))
    faces, base = [], plan.INNER - 0.002
    for s in (-1, 1):
        rows = [[spot(between(a, b, share), s * (plan.INNER + out)) for a, b in pairs]
                for share, out in ((0.0, thick * 0.55), (0.10, thick * 0.92), (0.22, thick), (0.80, thick), (0.93, thick * 0.80), (1.0, thick * 0.30))]
        rows.append([spot(b, s * base) for a, b in pairs])
        for low, high in zip(rows, rows[1:]):
            count = len(pairs)
            faces += [m.bm.faces.new((low[k], low[(k + 1) % count], high[(k + 1) % count], high[k])) for k in range(count if closed else count - 1)]
    tube = [[spot(a, s * (plan.INNER + thick * 0.55)) for a, b in pairs] for s in (-1, 1)]
    count = len(pairs)
    faces += [m.bm.faces.new((tube[0][k], tube[0][(k + 1) % count], tube[1][(k + 1) % count], tube[1][k])) for k in range(count if closed else count - 1)]
    m._finish(faces, paint, None)


# --- Kapı kanatları: menteşe başlangıç noktasında, kanat +X yönünde uzanır; ön yüz -Y -------------------------

def door_leaf(m, paint, window=False, panels=True):
    """Tombul kapı kanadı: üstte kalpli, altta patili beyaz kabartma; kulpu altın kedi başı."""
    w, h, t = 0.818, 2.012, 0.040
    m.box((w, t, h), (w / 2 + 0.003, 0, h / 2 + 0.008), paint, radius=0.012, steps=4)
    m.hull_box((w, t, h), (w / 2 + 0.003, 0, h / 2 + 0.008))
    middle = 0.412
    for s in (-1, 1):
        side = turn("Z", 0 if s < 0 else 180, (middle, 0, 0))
        front = -t / 2
        for z, tall in ((0.400, 0.560), (1.360, 1.020)) if panels else ():
            if window and z > 1:
                z, tall = 1.080, 0.460
            frame_line = yuvarla([(-0.300, -tall / 2), (0.300, -tall / 2), (0.300, tall / 2), (-0.300, tall / 2)], 0.16 if tall < 0.7 else 0.10, 5)
            sisir(m, frame_line, 0.012, "boya_beyaz", side @ move(middle, front + 0.001, z), kat=3, daralma=0.05)
            inner = [(x * 0.87, y * (1 - 0.078 / tall)) for x, y in frame_line]
            sisir(m, inner, 0.005, paint, side @ move(middle, front - 0.0105, z), kat=2, daralma=0.03)
        if panels:
            pati(m, 0.250, 0.012, "boya_beyaz", side @ move(middle, front - 0.015, 0.400))
            if not window:
                kalp(m, 0.330, 0.016, "boya_beyaz", side @ move(middle, front - 0.015, 1.440))
                for x, z, size in ((-0.150, 1.690, 0.085), (0.160, 1.720, 0.060), (0.140, 1.180, 0.075), (-0.170, 1.130, 0.055)):
                    kalp(m, size, 0.010, "boya_beyaz", side @ move(middle + x, front - 0.015, z))
        # Kulp: kısa boyun ve altın kedi başı
        knob = move(0.755, s * t / 2, 1.00) @ turn("Z", 0 if s < 0 else 180)
        m.lathe([(0, 0), (0.032, 0, 0.002), (0.030, 0.007, 0.003), (0.011, 0.011, 0.004), (0.010, 0.036, 0.004), (0, 0.037)], "pirinc", segments=24, matrix=knob @ turn("X", 90))
        kedi_basi(m, 0.074, 0.064, 0.030, "pirinc", knob @ move(0, -0.034, 0.002))
    m.hull_box((0.05, 0.19, 0.05), (0.755, 0, 1.00))
    if window:
        # Kalp biçimli ışıklı cam
        for s in (-1, 1):
            side = turn("Z", 0 if s < 0 else 180, (middle, 0, 0))
            sisir(m, kalp_cizgisi(0.400), 0.018, "boya_beyaz", side @ move(middle, -t / 2 + 0.001, 1.610), kat=3, daralma=0.08)
            sisir(m, kalp_cizgisi(0.300), 0.006, "isik", side @ move(middle, -t / 2 - 0.016, 1.612), kat=2, daralma=0.05)


@house
def kapi():
    m = Model("kapi")
    door_leaf(m, "renkli")
    m.props = {"malzeme": "ahsap", "katman": "kapi", "tirmala": True}
    return m


@house
def kapi_giris():
    m = Model("kapi_giris")
    door_leaf(m, "renkli", window=True)
    # Dış yüzde mektup kapağı ve kurdeleli çelenk
    m.box((0.300, 0.014, 0.070), (0.412, 0.036, 0.800), "pirinc", radius=0.006, steps=3)
    wreath = turn("Z", 180, (0.412, 0, 0)) @ move(0.412, -0.040, 1.080)
    for k in range(14):
        a = 2 * math.pi * k / 14
        m.ball(0.030, (0.105 * math.cos(a), 0, 0.105 * math.sin(a)), ("cali_acik", "cali")[k % 2], segments=12, matrix=wreath)
        if k % 2 == 0:
            m.ball(0.017, (0.112 * math.cos(a + 0.2), -0.024, 0.112 * math.sin(a + 0.2)), ("seker", "limonata")[k // 2 % 2], segments=10, matrix=wreath)
    fiyonk(m, 0.150, "cilek", wreath @ move(0, -0.026, 0.105))
    m.props = {"malzeme": "ahsap", "katman": "kapi", "tirmala": True}
    return m


@house
def kapi_kilitli():
    """KEDİ GİREMEZ kapısı. Yazı oyunda, dile göre yazılır; levha ve çarpı işareti burada."""
    m = Model("kapi_kilitli")
    door_leaf(m, "kirmizi_kapi", panels=False)
    front = -0.020
    for x, z, a, b in ((0.340, 0.480, 0.245, 0.340), (0.412, 1.420, 0.320, 0.430)):
        for s in (-1, 1):
            spot = turn("Z", 0 if s < 0 else 180, (0.412, 0, 0)) @ move(0.412 + s * (0.412 - x), 0, z)
            for edge, thick, out, paint in ((0.0, 0.008, 0.001, "pudra"), (0.025, 0.003, -0.0065, "kirmizi_kapi")):
                line = yuvarla([(-a + edge, -b + edge), (a - edge, -b + edge), (a - edge, b - edge), (-a + edge, b - edge)], 0.10, 5)
                sisir(m, line, thick, paint, spot @ move(0, front + out, 0), kat=2, daralma=0.03)
    # Levhanın kedi kulakları: kedi giremez ama levha kedi!
    kulaklar(m, 0.120, 0.110, 0.360, "krem", "pudra", move(0.412, front - 0.009, 1.660) @ Matrix.Diagonal((1, 0.12, 1, 1)), yatik=10)
    m.box((0.520, 0.014, 0.230), (0.412, front - 0.0115, 1.560), "krem", radius=0.022, steps=4)
    for x in (-0.236, 0.236):
        m.ball(0.0085, (0.412 + x, front - 0.024, 1.648), "pirinc", segments=12)
    m.tube([(0.412 - 0.235, front - 0.016, 1.670), (0.412, front - 0.018, 1.820), (0.412 + 0.235, front - 0.016, 1.670)], 0.0045, "seker", sides=8)
    fiyonk(m, 0.110, "seker", move(0.412, front - 0.014, 1.822))
    # Alttaki yuvarlak yasak levhası: patinin üstünde çizgi
    sign = move(0.340, front - 0.009, 0.500) @ turn("X", 90)
    m.lathe([(0, 0), (0.150, 0, 0.002), (0.150, 0.010, 0.003), (0, 0.010)], "krem", segments=48, matrix=sign)
    m.lathe([(0.118, 0.009), (0.146, 0.009), (0.146, 0.015, 0.002), (0.118, 0.015, 0.002)], "elma", segments=48, matrix=sign)
    m.ball(1.0, (0, -0.028, 0.012), "siyah", scale=(0.042, 0.034, 0.003), segments=24, matrix=sign)
    for x, y in ((-0.050, 0.014), (-0.018, 0.040), (0.018, 0.040), (0.050, 0.014)):
        m.ball(1.0, (x, y, 0.012), "siyah", scale=(0.0145, 0.0185, 0.003), segments=16, matrix=sign)
    m.box((0.250, 0.022, 0.006), (0, 0, 0.016), "elma", radius=0.002, steps=1, matrix=sign @ turn("Z", 45))
    # Dört asma kilidin takıldığı halkalar; oyundaki yerleri house.gd LOCKS dizisinde.
    for x in (0.640, 0.755):
        for z in (0.560, 0.330):
            m.box((0.062, 0.006, 0.050), (x, front - 0.002, z - 0.016), "krom", radius=0.006, steps=3)
            for side in (-1, 1):
                m.ball(0.0042, (x + side * 0.023, front - 0.006, z - 0.016), "pirinc", segments=10)
            m.tube([(x, front, z - 0.022)] + [(x, front - 0.023 - 0.014 * math.sin(a), z - 0.008 - 0.014 * math.cos(a)) for a in (math.pi * k / 8 for k in range(9))] + [(x, front, z + 0.006)], 0.0036, "krom", sides=10)
    m.props = {"malzeme": "ahsap", "katman": "kapi", "tirmala": True}
    return m


@house
def gecit_kapagi():
    """Kedi geçidinin sürgülü kapağı; oda açılınca yukarı kalkar."""
    m = Model("gecit_kapagi")
    m.box((0.330, 0.020, 0.330), (0, 0, 0.165), "renkli", radius=0.008, steps=3)
    for s in (-1, 1):
        side = turn("Z", 0 if s < 0 else 180)
        sisir(m, yuvarla([(-0.150, -0.150), (0.150, -0.150), (0.150, 0.150), (-0.150, 0.150)], 0.20, 5), 0.008, "boya_beyaz", side @ move(0, -0.009, 0.165), kat=2, daralma=0.05)
        pati(m, 0.190, 0.008, "seker", side @ move(0, -0.016, 0.165))
    m.hull_box((0.330, 0.040, 0.330), (0, 0, 0.165))
    m.props = {"malzeme": "ahsap", "katman": "kapi"}
    return m


@house
def asma_kilit():
    """Renkli asma kilit; oyunda anahtarın rengini alır. Başlangıç noktası halkanın tepesi."""
    m = Model("asma_kilit")
    m.tube([(-0.026, 0, -0.070)] + arc(0.026, 180, 0, 12, (0, 0, -0.028)) + [(0.026, 0, -0.070)], 0.0058, "krom", sides=12)
    for s in (-1, 1):
        sisir(m, kalp_cizgisi(0.100), 0.019, "renkli", move(0, 0, -0.108) @ turn("Z", 0 if s < 0 else 180), daralma=0.34)
    yuz(m, 0.056, move(0, -0.0185, -0.100))
    m.lathe([(0, 0), (0.0070, 0, 0.001), (0.0070, 0.0030, 0.001), (0, 0.0030)], "pirinc", segments=16, matrix=move(0, -0.0170, -0.124) @ turn("X", 90))
    m.hull_box((0.092, 0.034, 0.140), (0, 0, -0.075))
    m.props = {"malzeme": "metal", "kutle": 0.25, "tasinir": True, "asili": True}
    return m


@house
def anahtar():
    m = Model("anahtar")
    lay = move(0, 0, 0.0065)
    # Kalp biçimli halka, içinde renkli kalp taş
    heart = [(-0.054 - y, x, 0) for x, y in kalp_cizgisi(0.052, 40)]
    m.tube(heart, 0.0052, "altin", sides=10, closed=True, matrix=lay)
    sisir(m, kalp_cizgisi(0.036, 32), 0.0046, "renkli", lay @ move(-0.054, 0, 0) @ turn("Z", 90) @ YUKARI)
    sisir(m, kalp_cizgisi(0.036, 32), 0.0046, "renkli", lay @ move(-0.054, 0, 0) @ turn("Z", 90) @ turn("X", 90) @ turn("Y", 0))
    m.tube([(-0.030, 0, 0), (-0.024, 0, 0), (-0.018, 0, 0), (0.060, 0, 0), (0.066, 0, 0)], [0.0060, 0.0078, 0.0052, 0.0052, 0.0040], "altin", sides=14, matrix=lay)
    for x, long in ((0.036, 0.021), (0.047, 0.015), (0.058, 0.023)):
        m.box((0.0070, long, 0.0062), (x, long / 2 + 0.002, 0), "altin", radius=0.0014, steps=2, matrix=lay)
    m.hull_box((0.146, 0.052, 0.0130), (-0.004, 0, 0.0065))
    m.props = {"malzeme": "metal", "kutle": 0.09, "tasinir": True}
    return m


@house
def dugme():
    """Evde saklı parlak düğme (dik durur, oyunda döner)."""
    m = Model("dugme")
    face = move(0, 0, 0.030) @ turn("X", 90)
    m.lathe([(0, -0.0030), (0.0180, -0.0030, 0.001), (0.0205, -0.0055, 0.002), (0.0265, -0.0045, 0.003), (0.0265, 0.0045, 0.003), (0.0205, 0.0055, 0.002), (0.0180, 0.0030, 0.001), (0, 0.0030)],
            "altin", segments=40, matrix=face)
    for x in (-0.0062, 0.0062):
        for y in (-0.0062, 0.0062):
            m.lathe([(0, -0.0034), (0.0032, -0.0034), (0.0032, 0.0034), (0, 0.0034)], "deri", segments=14, matrix=face @ move(x, y))
    return m


@house
def sarkac():
    """Ayaklı saatin sarkacı. Başlangıç noktası asıldığı yer."""
    m = Model("sarkac")
    m.box((0.014, 0.006, 0.600), (0, 0, -0.300), "ahsap_acik", radius=0.002, steps=2)
    for s in (-1, 1):
        kedi_basi(m, 0.160, 0.140, 0.010, "altin", move(0, 0, -0.655) @ turn("Z", 0 if s < 0 else 180))
    yuz(m, 0.096, move(0, -0.0100, -0.660), "gulen")
    return m


def cloth(m, wide, tall, folds, paint, at, depth=0.034, flare=1.0, squeeze=1.0, side=0, tie=None, rows=22, fine=10):
    """Kıvrımlı kumaş; tie yüksekliğinde toplanabilir. at üst orta nokta."""
    columns = folds * fine
    grid = []
    for r in range(rows + 1):
        v = r / rows
        pull = 1.0
        if tie is not None:
            pull = 1.0 - 0.62 * math.exp(-((v - tie) / 0.13) ** 2) - (0.22 if v > tie else 0.0) * min(1, (v - tie) / 0.2)
        line = []
        for c in range(columns + 1):
            u = c / columns
            wave = math.sin(u * folds * 2 * math.pi + 0.5 * math.sin(v * 3 + u * 5))
            x = (u - 0.5) * wide * squeeze * pull
            if tie is not None:
                x += side * wide * 0.5 * (1 - pull)
            y = wave * depth * (0.55 + 0.45 * v * flare) * (1.15 - 0.35 * pull)
            line.append(m.bm.verts.new((at[0] + x, at[1] + y, at[2] - v * tall)))
        grid.append(line)
    faces = [m.bm.faces.new((grid[r][c], grid[r][c + 1], grid[r + 1][c + 1], grid[r + 1][c])) for r in range(rows) for c in range(columns)]
    m._finish(faces, paint, None)
    return grid


@house
def perde():
    """1,5 metrelik pencere için toplanmış iki perde ve korniş. Başlangıç noktası kornişin ortası; duvar +Y."""
    m = Model("perde")
    m.tube([(-0.98, 0, 0), (0.98, 0, 0)], 0.0125, "boya_beyaz", sides=14)
    for s in (-1, 1):
        kalp(m, 0.085, 0.022, "seker", move(s * 1.010, -0.004, 0.004))
        kalp(m, 0.085, 0.018, "seker", move(s * 1.010, -0.004, 0.004) @ turn("Z", 180))
        m.tube([(s * 0.90, 0, 0), (s * 0.90, 0.085, 0.010)], 0.0095, "boya_beyaz", sides=10)
        cloth(m, 0.52, 1.62, 6, "perde", (s * 0.700, 0, -0.012), side=s, tie=0.60, rows=20, fine=8)
        for k in range(7):
            m.tube(ring(0.019, 0, 14), 0.0028, "pirinc", sides=6, closed=True, matrix=move(s * (0.46 + 0.080 * k), 0, -0.004) @ turn("Y", 90))
        m.tube([(s * 0.76 + 0.115 * math.cos(a), 0.062 * math.sin(a), -0.985 + 0.020 * math.cos(a) * s) for a in (2 * math.pi * k / 28 for k in range(28))], 0.0140, "renkli_mat", sides=10, closed=True)
        fiyonk(m, 0.170, "renkli_mat", move(s * 0.760, -0.066, -0.985))
    # Tepede boydan boya fırfırlı kısa kumaş
    cloth(m, 1.84, 0.200, 22, "renkli_mat", (0, -0.034, 0.030), depth=0.016, rows=3, fine=8)
    cloth(m, 1.84, 0.030, 22, "perde", (0, -0.0345, -0.166), depth=0.018, rows=1, fine=8)
    return m


@house
def perde_kisa():
    """Mutfak ve banyo için yarım perde. Başlangıç noktası kornişin ortası; duvar +Y."""
    m = Model("perde_kisa")
    m.tube([(-0.62, 0, 0), (0.62, 0, 0)], 0.0095, "boya_beyaz", sides=12)
    for s in (-1, 1):
        m.ball(0.0200, (s * 0.63, 0, 0), "seker", segments=14)
        m.tube([(s * 0.57, 0, 0), (s * 0.57, 0.060, 0.006)], 0.0070, "boya_beyaz", sides=8)
        cloth(m, 0.36, 0.44, 5, "perde", (s * 0.395, 0, -0.006), depth=0.020, rows=8, fine=8)
        cloth(m, 0.36, 0.050, 5, "renkli_mat", (s * 0.395, -0.004, -0.410), depth=0.0225, rows=1, fine=8)
    cloth(m, 1.16, 0.130, 14, "renkli_mat", (0, -0.026, 0.022), depth=0.013, rows=3, fine=8)
    cloth(m, 1.16, 0.022, 14, "perde", (0, -0.0265, -0.104), depth=0.0145, rows=1, fine=8)
    return m


@house
def perde_kapali():
    """Gizli odanın kapalı perdesi."""
    m = Model("perde_kapali")
    m.tube([(-0.90, 0, 0), (0.90, 0, 0)], 0.0125, "boya_beyaz", sides=14)
    for s in (-1, 1):
        kalp(m, 0.085, 0.022, "seker", move(s * 0.930, -0.004, 0.004))
        cloth(m, 0.86, 1.62, 9, "renkli_mat", (s * 0.425, 0, -0.012), depth=0.030, rows=10, fine=8)
    cloth(m, 1.72, 0.190, 20, "perde", (0, -0.044, 0.030), depth=0.016, rows=3, fine=8)
    return m


def lamp_stem(m, down):
    m.lathe([(0, 0), (0.062, 0, 0.002), (0.056, -0.024, 0.014), (0.012, -0.032, 0.004), (0, -0.032)][::-1], "boya_beyaz", segments=24)
    m.tube([(0, 0, -0.026), (0, 0, -down)], 0.0062, "pirinc", sides=8)


@house
def avize():
    """Lale biçimli tavan lambası: tarak kenarlı şapka, sarkan inciler. Başlangıç noktası tavan; ışığı oyunda eklenir."""
    m = Model("avize")
    lamp_stem(m, 0.330)
    count, petals = 48, 8
    rows = []
    for t in (0.0, 0.12, 0.30, 0.52, 0.74, 0.90, 1.0):
        r = 0.045 + 0.185 * math.sin(t * math.pi / 2) ** 0.9
        rows.append([(r * (1 + 0.05 * t * abs(math.sin(petals * a / 2))), -0.312 - 0.185 * t ** 1.4 - 0.026 * t ** 3 * abs(math.sin(petals * a / 2)), a) for a in (2 * math.pi * k / count for k in range(count))])
    for shrink, paint in ((1.0, "renkli"), (0.965, "abajur")):
        made = [[m.bm.verts.new((r * shrink * math.cos(a), r * shrink * math.sin(a), z - (1 - shrink) * 0.02)) for r, z, a in row] for row in rows]
        m._finish(m._stitch(made, count), paint, None)
    for k in range(petals):
        a = 2 * math.pi * k / petals
        x, y = 0.226 * math.cos(a), 0.226 * math.sin(a)
        m.tube([(x, y, -0.494), (x, y, -0.522)], 0.0016, "pirinc", sides=5)
        m.ball(0.0135, (x, y, -0.533), "sut" if k % 2 else "seker", segments=12)
    m.ball(0.058, (0, 0, -0.420), "isik", segments=20)
    m.tube([(0, 0, -0.330), (0, 0, -0.375)], [0.018, 0.022], "pirinc", sides=12)
    fiyonk(m, 0.150, "seker", move(0, -0.034, -0.312))
    return m


@house
def avize_bulut():
    """Işıklı bulut lamba; altından yıldızlar ve yağmur damlaları sarkar. Başlangıç noktası tavan."""
    m = Model("avize_bulut")
    lamp_stem(m, 0.300)
    for x, y, z, r in ((0, 0, -0.400, 0.150), (-0.165, 0.010, -0.440, 0.112), (0.165, -0.010, -0.440, 0.115), (-0.085, -0.085, -0.450, 0.108), (0.090, 0.085, -0.450, 0.110), (-0.255, 0, -0.470, 0.074), (0.262, 0, -0.470, 0.076)):
        m.ball(r, (x, y, z), "isik", scale=(1, 1, 0.80), segments=22)
    for s, mood in ((-1, "uykulu"), (1, "mutlu")):
        m.ball(0.135, (0, s * 0.075, -0.440), "isik", scale=(1, 1, 0.86), segments=22)
        yuz(m, 0.190, turn("Z", 0 if s < 0 else 180) @ move(0, -0.2105, -0.436), mood, egri=0.135)
    for x, y, long, kind in ((-0.225, 0.0, 0.20, 0), (-0.120, -0.060, 0.30, 1), (-0.010, 0.030, 0.17, 2), (0.105, -0.040, 0.27, 0), (0.215, 0.020, 0.19, 1)):
        m.tube([(x, y, -0.500), (x, y, -0.500 - long)], 0.0014, "pirinc", sides=5)
        spot = move(x, y, -0.500 - long - 0.026)
        for s in (-1, 1):
            side = spot @ turn("Z", 0 if s < 0 else 180)
            if kind == 0:
                yildiz(m, 0.074, 0.013, "limonata", side)
            elif kind == 1:
                kalp(m, 0.062, 0.013, "seker", side)
            else:
                yildiz(m, 0.058, 0.011, "bebek_mavi", side)
    return m


@house
def avize_ay():
    """Yatak odasının hilal lambası: kucağında yıldız. Başlangıç noktası tavan."""
    m = Model("avize_ay")
    lamp_stem(m, 0.270)
    points = [(0.150 * math.cos(math.radians(a)), 0, -0.440 + 0.150 * math.sin(math.radians(a))) for a in range(72, 325, 9)]
    count = len(points) - 1
    m.tube(points, [0.010 + 0.058 * math.sin(math.pi * k / count) ** 0.75 for k in range(count + 1)], "isik", sides=20, flat=0.72, wide=(1, 0, 0))
    for s in (-1, 1):
        yuz(m, 0.074, turn("Z", 0 if s < 0 else 180) @ move(0.147 * s, -0.0485, -0.446), "uykulu")
    m.tube([(0.070, 0, -0.290), (0.070, 0, -0.375)], 0.0014, "pirinc", sides=5)
    for s in (-1, 1):
        yildiz(m, 0.130, 0.024, "neon_sari", move(0.070, 0, -0.430) @ turn("Z", 0 if s < 0 else 180))
    return m


@house
def isik_dizisi():
    """İki metrelik ışık dizisi: yıldız ve kalp ampuller; ortası sarkık. Başlangıç uçların ortası."""
    m = Model("isik_dizisi")
    line = [(-1.0 + 2.0 * k / 28, 0, -0.16 * (1 - (2 * k / 28 - 1) ** 2)) for k in range(29)]
    m.tube(line, 0.0026, "sut", sides=5)
    for k in range(11):
        t = (k + 0.5) / 11
        x, z = -1.0 + 2.0 * t, -0.16 * (1 - (2 * t - 1) ** 2)
        m.tube([(x, 0, z), (x, 0, z - 0.022)], 0.0045, "pirinc", sides=6)
        for s in (-1, 1):
            side = move(x, 0, z - 0.046) @ turn("Z", 0 if s < 0 else 180)
            if k % 2:
                kalp(m, 0.052, 0.011, "neon_pembe", side)
            else:
                yildiz(m, 0.062, 0.011, "neon_sari", side)
    return m


@house
def kol_saati():
    """Kedinin görev saati. Pati modelinin eksenlerinde durur: kol +Y'den -Y'ye uzanır, ekran yukarı bakar.

    Ekranın kendisi oyunda çizilir (0.034 x 0.028, yükseklik 0.0352).
    """
    m = Model("kol_saati")
    at = move(0, -0.045, 0)
    m.lathe([(0.0212, -0.0090), (0.0240, -0.0090, 0.0010), (0.0246, 0, 0.004), (0.0240, 0.0090, 0.0010), (0.0212, 0.0090), (0.0208, 0), (0.0212, -0.0090)], "renkli_mat", segments=48, matrix=at @ turn("X", 90))
    for k in range(5):
        a = math.radians(238 + 16 * k)
        m.ball(1.0, (0.0244 * math.cos(a), -0.045, 0.0244 * math.sin(a)), "krem", scale=(0.0012, 0.0012, 0.0012), segments=8)
    m.box((0.0100, 0.0230, 0.0040), (0, -0.045, -0.0246), "pirinc", radius=0.0014, steps=3)
    m.box((0.0370, 0.0430, 0.0125), (0, -0.045, 0.0280), "krem", radius=0.0056, steps=6)
    m.box((0.0318, 0.0378, 0.0026), (0, -0.045, 0.0338), "siyah", radius=0.0012, steps=3)
    # Kedi kulakları: ekranın üst kenarında (yazının yukarısı -X)
    for y in (-0.0600, -0.0300):
        m.prism([(0, -0.0068), (-0.0092, 0.0010), (0, 0.0068)], 0.0245, 0.0305, "krem", radius=0.0020, steps=4, matrix=move(-0.0170, y))
        m.prism([(0, -0.0036), (-0.0050, 0.0006), (0, 0.0036)], 0.0290, 0.0310, "pembe", radius=0.0008, steps=2, matrix=move(-0.0178, y))
    m.lathe([(0, 0), (0.0030, 0, 0.0008), (0.0030, 0.0030, 0.0008), (0, 0.0030)], "pirinc", segments=20, matrix=move(0.0182, -0.045, 0.0285) @ turn("Y", 90))
    return m


# --- Lokma ---------------------------------------------------------------------------------------------------------

@house
def fanus():
    """Lokma'nın fanusu; kırılmaz, yerinden oynamaz. İçindeki balık ayrı modeldir."""
    m = Model("fanus")
    points = [(0.150 * math.sin(math.radians(a)), 0.146 - 0.146 * math.cos(math.radians(a))) for a in range(34, 137, 8)]
    m.lathe([(0, 0.012), (0.066, 0.012, 0.004)] + points + [(0.104, 0.262, 0.003), (0.112, 0.268, 0.003), (0.108, 0.274, 0.003), (0.098, 0.262, 0.003)]
            + [(r - 0.005, z) for r, z in points[::-1][1:]] + [(0.066, 0.022, 0.004), (0, 0.022)], "cam_seffaf", segments=56)
    m.lathe([(0, 0), (0.092, 0, 0.004), (0.096, 0.008, 0.004), (0.080, 0.026, 0.004), (0, 0.026)], "ahsap_koyu", segments=44)
    m.lathe([(0, 0.024), (0.078, 0.024), (0.098, 0.048, 0.010), (0.050, 0.056, 0.030), (0, 0.050)], "kum", segments=36)
    rng = random.Random(4)
    for k in range(5):
        a = 0.9 + k * 1.15
        x, y = 0.062 * math.cos(a), 0.062 * math.sin(a)
        m.tube(curve([(x, y, 0.046), (x * 1.15 + 0.008, y * 1.1, 0.090), (x * 1.05 - 0.008, y * 1.15, 0.130), (x * 1.1, y * 1.05, 0.120 + 0.018 * k)], 4),
               [0.0050 - 0.0032 * i / 12 for i in range(13)], "yosun", sides=8, flat=0.45, wide=(1, 0.3, 0))
    m.box((0.040, 0.030, 0.034), (-0.030, 0.046, 0.066), "kiremit", radius=0.006, steps=2)
    m.lathe([(0.026, 0), (0, 0.026)], "elma", segments=20, matrix=move(-0.030, 0.046, 0.082))
    m.box((0.012, 0.004, 0.016), (-0.030, 0.030, 0.062), "siyah", radius=0.003, steps=1)
    for k in range(9):
        a = k * 2.4
        m.ball(rng.uniform(0.0050, 0.0085), (0.052 * math.cos(a), 0.052 * math.sin(a) - 0.01, 0.052), ("tas", "krem", "gok")[k % 3], scale=(1, 0.9, 0.6), segments=12)
    m.hull_rings([(0.096, 0), (0.150, 0.146), (0.112, 0.250), (0.110, 0.274)], sides=20)
    m.props = {"malzeme": "cam", "katman": "sabit", "islev": "lokma"}
    return m


@house
def su():
    """Fanusun suyu: camdan ayrı, hafifçe dalgalanır."""
    m = Model("su")
    points = [(0.142 * math.sin(math.radians(a)), 0.146 - 0.138 * math.cos(math.radians(a))) for a in range(40, 118, 8)]
    m.lathe([(0, 0.030), (0.085, 0.036)] + points + [(0, points[-1][1])], "su", segments=48)
    return m


@house
def lokma():
    """Tombul mavi balık. Başı -Y; parçaları oyunda ayrı ayrı oynar (kuyruk, yüzgeçler, kapaklar)."""
    objects = []
    body = Model("govde")
    body.ball(1.0, (0, 0, 0), "lokma_mavi", scale=(0.027, 0.036, 0.029), segments=36)
    body.ball(1.0, (0, -0.004, -0.0065), "lokma_acik", scale=(0.0245, 0.0325, 0.0235), segments=32)
    for x in (-1, 1):
        body.ball(0.0098, (x * 0.0172, -0.0205, 0.0088), "beyaz", segments=22)
        body.ball(0.0062, (x * 0.0205, -0.0262, 0.0092), "siyah", segments=18)
        body.ball(0.0021, (x * 0.0205, -0.0318, 0.0122), "beyaz", segments=10)
        body.ball(1.0, (x * 0.0175, -0.0240, -0.0050), "pembe", scale=(0.0052, 0.0038, 0.0034), segments=12)
    body.tube(arc(0.0052, 205, 335, 10, (0, -0.0368, 0.0010), "xz"), 0.0012, "deri", sides=8)
    body.prism([(-0.014, 0.022), (0.016, 0.020), (0.020, 0.040), (0.008, 0.046), (-0.004, 0.040)], -0.0016, 0.0016, "lokma_yuzgec", radius=0.0012, steps=2, matrix=turn("Z", 90) @ turn("X", 90))
    objects.append(body)
    tail = Model("kuyruk")
    tail.prism([(0, -0.004), (0.022, -0.026), (0.040, -0.028), (0.034, -0.008), (0.030, 0.000), (0.036, 0.010), (0.042, 0.030), (0.022, 0.027), (0, 0.005)], -0.0016, 0.0016, "lokma_yuzgec",
               radius=0.0014, steps=2, matrix=turn("Z", 90) @ turn("X", 90))
    objects.append(tail)
    for side, name in ((-1, "yuzgec_sag"), (1, "yuzgec_sol")):
        fin = Model(name)
        fin.prism([(0, -0.005), (0.016, -0.012), (0.024, -0.004), (0.022, 0.006), (0.012, 0.009), (0, 0.005)], -0.0013, 0.0013, "lokma_yuzgec", radius=0.0011, steps=2,
                  matrix=Matrix.Diagonal((side, 1, 1, 1)) @ turn("Y", 28))
        objects.append(fin)
    clear_scene()
    spots = {"govde": (0, 0, 0), "kuyruk": (0, 0.031, 0), "yuzgec_sag": (-0.0245, 0.0, -0.006), "yuzgec_sol": (0.0245, 0.0, -0.006)}
    made = {part.name: part.to_object() for part in objects}
    for name, item in made.items():
        item.location = spots[name]
        if name != "govde":
            item.parent = made["govde"]
    return None


# --- Kilitli oda ve dışarısı ------------------------------------------------------------------------------------------

@house
def flama():
    """İki duvar arasına asılan üçgen bayraklar (2 m, ortası sarkık)."""
    m = Model("flama")
    line = [(-1.0 + 2.0 * k / 32, 0, -0.20 * (1 - (2 * k / 32 - 1) ** 2)) for k in range(33)]
    m.tube(line, 0.0032, "krem", sides=6)
    colors = ("seker", "limonata", "bebek_mavi", "pudra", "nane", "lila", "seftali")
    for k in range(11):
        t = (k + 0.5) / 11
        x, z = -1.0 + 2.0 * t, -0.20 * (1 - (2 * t - 1) ** 2)
        spot = move(x, 0, z) @ turn("Y", 11.5 * (1 - 2 * t))
        m.prism(yuvarla([(-0.066, 0), (0, -0.150), (0.066, 0)][::1], 0.14, 3), -0.0014, 0.0014, colors[k % 7], radius=0.0008, steps=1, matrix=spot @ ON)
        for s in (-1, 1):
            side = spot @ move(0, 0, -0.050) @ turn("Z", 0 if s < 0 else 180) @ move(0, -0.0012, 0)
            (kalp if k % 2 else yildiz)(m, 0.046, 0.0022, "sut", side)
    return m


@house
def foto_cerceve():
    """Fotoğraf çerçevesi: "foto" yüzeyine oyunda çekilen kare konur. Duvar +Y yönünde."""
    m = Shell("foto_cerceve")
    w, h, lip = 0.320, 0.225, 0.020
    for x in (-1, 1):
        m.box((lip, 0.018, h), (x * (w - lip) / 2, 0, 0), "renkli", radius=0.005, steps=3)
    for z in (-1, 1):
        m.box((w - lip, 0.017, lip), (0, 0, z * (h - lip) / 2), "renkli", radius=0.005, steps=3)
    a, b = w / 2 - lip + 0.002, h / 2 - lip + 0.002
    m.quad([(-a, -b, 0.004), (a, -b, 0.004), (a, b, 0.004), (-a, b, 0.004)], [(0, 1), (1, 1), (1, 0), (0, 0)], "kagit")
    return m


@house
def bahce():
    """Pencereden görünen bahçe: çim, çalılar, ağaçlar, çit, taş yol."""
    m = Model("bahce")
    rng = random.Random(12)
    m.lathe([(0, -0.32), (38.0, -0.32), (40.0, -1.2)], "cim", segments=48, matrix=move(1.0, 2.5))

    def plank(size, center):
        """Pahsız çıta. box() her çağrıda bütün modeli tarar; yüzlerce çit tahtasında dakikalar tutar."""
        made = bmesh.ops.create_cube(m.bm, size=1.0)["verts"]
        bmesh.ops.transform(m.bm, matrix=Matrix.Translation(center) @ Matrix.Diagonal((*size, 1)), verts=made)
        faces = list({face for vert in made for face in vert.link_faces})
        m._paint(faces, "citten")
        for face in faces:
            face.smooth = False

    def blossom(paint, middle, size):
        """Beş yapraklı küçük çiçek."""
        def build(matrix, k):
            sisir(m, cicek_cizgisi(size, 5, 20), size * 0.16, paint[k % len(paint)], matrix, kat=1, daralma=0.22, orta=(0, 0))
            m.ball(1.0, (0, -size * 0.15, 0), middle, scale=(size * 0.15, size * 0.08, size * 0.15), segments=6, matrix=matrix)
        return build

    def bush(x, z, size, paint):
        middle = blender(x, -0.32 + size * 0.42, z)
        surface = kabarik(m, middle, loblar(rng, middle, size, 13, 0.72, 0.42, 0.72), paint, 30, 15, size * 0.045, alt=-0.36)
        serp(m, rng, [one for one in surface if one[0].z > -0.10], 9, size * 0.42, blossom(("seker", "sakura_acik", "limonata", "lila"), "vanilya", 0.17), 0.0)

    def tree(x, z, tall, leaves):
        """Pamuk şeker gibi kabarık ağaç: pembelerin üstünde çiçekler, yeşillerin üstünde kalp biçimli meyveler."""
        m.tube(curve([blender(x, -0.35, z), blender(x + 0.05, tall * 0.25, z), blender(x - 0.05, tall * 0.62, z + 0.05)], 3), [0.25, 0.20, 0.18, 0.16, 0.15, 0.14, 0.13], "kabuk", sides=10)
        middle = blender(x, tall * 0.76, z)
        surface = kabarik(m, middle, loblar(rng, middle, tall * 0.29, 24, 0.80, 0.34, 0.80), leaves[0], 44, 24, tall * 0.010)
        if "sakura" in leaves:
            serp(m, rng, surface, 20, tall * 0.095, blossom(("sakura_acik", "sut", "seker"), "limonata", tall * 0.050), -0.7)
        else:
            serp(m, rng, surface, 16, tall * 0.110, lambda matrix, k: sisir(m, kalp_cizgisi(tall * 0.046, 18), tall * 0.012, ("cilek", "seker")[k % 2], matrix, kat=1, daralma=0.28), -0.7)
        for k in range(14 if "sakura" in leaves else 0):
            a, far = rng.uniform(0, 6.28), rng.uniform(0.4, 2.2)
            flake(x + far * math.cos(a), -0.311, z + far * math.sin(a), 0.055, "sakura_acik")

    def flake(x, y, z, r, paint, petals=0, tilt=0.0):
        """Yere düşmüş yaprak ya da tepeden bakan çiçek: tek, düz bir yüz."""
        count = petals * 4 or 6
        points = []
        for k in range(count):
            a = 2 * math.pi * k / count
            far = r * (1.0 if not petals else 0.62 + 0.38 * abs(math.sin(petals * a / 2)))
            points.append(m.bm.verts.new(blender(x + far * math.cos(a), y + tilt * far * math.sin(a), z + far * math.sin(a))))
        face = m.bm.faces.new(points[::-1])
        face.normal_update()
        if face.normal.z < 0:
            face.normal_flip()
        m._paint([face], paint)
    x0, x1, z0, z1 = plan.bounds()
    for x, z, size, paint in ((x0 - 2.0, -1.2, 0.62, "cali"), (x0 - 2.3, 2.6, 0.70, "cali_acik"), (-7.2, -4.3, 0.60, "cali_acik"), (-5.6, -7.6, 0.66, "cali"), (-8.4, 5.9, 0.62, "cali"), (-4.4, 6.0, 0.66, "cali_acik"),
                              (0.9, 6.0, 0.72, "cali"), (7.2, 5.8, 0.62, "cali"), (11.4, 5.6, 0.70, "cali_acik"), (13.8, -0.6, 0.72, "cali"), (13.6, 2.4, 0.60, "cali_acik"), (13.7, -4.6, 0.66, "cali"),
                              (-2.8, -10.8, 0.70, "cali"), (1.4, -10.7, 0.62, "cali_acik"), (5.4, -11.0, 0.66, "cali"), (9.6, -10.8, 0.70, "cali_acik")):
        bush(x, z, size, paint)
    pink, green = ("sakura", "sakura_acik"), ("cali_acik", "cali")
    for x, z, tall, leaves in ((-13.0, -1.6, 5.6, pink), (-14.0, 4.6, 6.2, green), (-7.6, -9.0, 5.4, pink), (-9.5, 10.5, 5.6, green), (-2.0, 11.0, 5.8, pink), (5.6, 13.0, 6.2, green), (12.6, 9.6, 5.6, pink),
                               (17.6, 1.6, 6.0, pink), (17.0, -7.0, 5.4, green), (6.6, -15.2, 6.2, pink), (-1.6, -15.0, 5.6, green), (12.6, -14.0, 5.6, pink)):
        tree(x, z, tall, leaves)
    # Beyaz çit; bahçe kapısının yeri açık kalır
    fence = [(x0 - 4.6, 8.4), (16.0, 8.4), (16.0, -13.2), (x0 - 4.6, -13.2)]
    door = plan.DOORS["giris"][2]
    for (ax, az), (bx, bz) in zip(fence, fence[1:] + fence[:1]):
        long = math.hypot(bx - ax, bz - az)
        count = int(long / 0.30)
        for k in range(count):
            t = k / count
            x, z = ax + (bx - ax) * t, az + (bz - az) * t
            if abs(x - door) < 0.65 and z == 8.4:
                continue
            plank((0.110, 0.030, 0.95) if az == bz else (0.030, 0.110, 0.95), blender(x, 0.15, z))
            m.ball(0.062, blender(x, 0.64, z), "citten", scale=(1, 0.35, 1) if az == bz else (0.35, 1, 1), segments=6)
        parts = [(min(ax, bx), door - 0.72), (door + 0.72, max(ax, bx))] if az == bz == 8.4 else [(min(ax, bx), max(ax, bx)) if az == bz else (min(az, bz), max(az, bz))]
        for low, high in parts:
            for y in (0.0, 0.38):
                plank((high - low, 0.030, 0.070) if az == bz else (0.030, high - low, 0.070), blender((low + high) / 2, y, az + 0.03) if az == bz else blender(ax, y, (low + high) / 2))
    # Kapıya gelen yol: pati biçimli taşlar
    for k in range(7):
        x, z = door + 0.12 * math.sin(k * 2.1), z1 + 0.95 + 0.66 * k
        m.ball(1.0, blender(x, -0.315, z + 0.06), "tas", scale=(0.24, 0.19, 0.035), segments=16)
        for s, d in ((-0.24, -0.10), (-0.09, -0.22), (0.09, -0.22), (0.24, -0.10)):
            m.ball(1.0, blender(x + s, -0.315, z + d), "pudra", scale=(0.066, 0.080, 0.030), segments=10)
    # Çiçek tarhları: evin önü ve kedi odasının çevresi
    for ax, az, bx, bz in ((-9.0, z1 + 0.75, 3.4, z1 + 0.75), (5.9, z1 + 0.75, 10.8, z1 + 0.75), (x0 - 0.75, -2.0, x0 - 0.75, 2.8)):
        count = int(math.hypot(bx - ax, bz - az) / 0.34)
        for k in range(count):
            t = (k + 0.5) / count
            x, z, tall = ax + (bx - ax) * t + rng.uniform(-0.08, 0.08), az + (bz - az) * t + rng.uniform(-0.14, 0.14), rng.uniform(0.16, 0.34)
            m.tube([blender(x, -0.32, z), blender(x + 0.02, -0.32 + tall, z)], 0.010, "cali", sides=5)
            flake(x + 0.02, -0.32 + tall, z, 0.085, ("seker", "sakura_acik", "limonata", "lila", "bebek_mavi")[k % 5], petals=5, tilt=-0.5)
            m.ball(0.024, blender(x + 0.02, -0.312 + tall, z), "ordek", segments=6)
    return m


@house
def ufuk():
    """Bahçenin ötesi: pastel tepeler, mantar evcikler ve bulutlar. Gölge düşürmez, seken ışığa girmez."""
    m = Model("ufuk")
    rng = random.Random(5)
    cx, cz = 1.0, -2.5

    def around(a, far, y):
        return Vector(blender(cx + far * math.cos(a), y, cz + far * math.sin(a)))
    # Tepeler iki sıra: arkadakiler daha yüksek ve soluk
    for row, (count, far, wide, tall, paints) in enumerate(((13, 41.0, (9.5, 12.0), (4.2, 6.2), ("pelus_nane", "bebek_mavi", "lila")), (17, 34.5, (6.0, 8.0), (1.7, 3.2), ("fistik", "cali_acik", "yaprak_acik")))):
        for k in range(count):
            a = 2 * math.pi * (k + 0.5 * row + rng.uniform(-0.15, 0.15)) / count
            r, high = rng.uniform(*wide), rng.uniform(*tall)
            at = around(a, far + rng.uniform(-1, 1), -0.9)
            # Yalnızca yerin üstünde kalan yarısı
            rings = [(r * math.cos(b), (high + 0.6) * math.sin(b)) for b in (math.pi / 2 * i / 8 for i in range(9))]
            m.lathe([(max(near, 0), up) for near, up in rings], paints[k % 3], segments=32, matrix=Matrix.Translation(at))

    def cottage(a, far, y, size, cap):
        """Mantar evcik: krem gövde, benekli şapka, ışıklı pencere, yuvarlak kapı. Yüzü eve bakar."""
        at = around(a, far, y)
        to = Vector(blender(cx, y, cz)) - at
        spot = Matrix.Translation(at) @ Matrix.Rotation(math.atan2(to.y, to.x) + math.pi / 2, 4, "Z") @ Matrix.Scale(size, 4)
        m.lathe([(0.62, -0.60), (0.66, 0.0), (0.60, 0.55), (0.52, 1.00), (0, 1.02)], "vanilya", segments=16, matrix=spot)
        m.lathe([(0, 1.92), (0.36, 1.84), (0.74, 1.58), (1.00, 1.18), (1.08, 0.92), (0.98, 0.82), (0.50, 0.88), (0, 0.90)], cap, segments=20, matrix=spot)
        for u, tilt, r in ((0, 34, 0.17), (52, 52, 0.12), (-52, 50, 0.13), (104, 40, 0.15), (-108, 44, 0.12), (24, 66, 0.09), (-26, 64, 0.10)):
            way = turn("Z", u) @ turn("X", -tilt)
            normal = (way.to_3x3() @ Vector((0, 0, 1))).normalized()
            m.ball(1.0, (0, 0, 0), "sut", scale=(r, 0.045, r), segments=10, matrix=spot @ yuzeyde(Vector((0, 0, 0.90)) + Vector((normal.x * 1.03, normal.y * 1.03, normal.z * 0.99)), normal))
        m.ball(1.0, (0, -0.62, 0.24), "kakao", scale=(0.20, 0.05, 0.34), segments=16, matrix=spot)
        m.ball(1.0, (0, -0.655, 0.60), "isik", scale=(0.105, 0.03, 0.105), segments=14, matrix=spot)
        m.tube([(0.52, 0.25, 1.30), (0.52, 0.25, 1.95)], 0.12, "seftali", sides=12, matrix=spot)
    for a, far, y, size, cap in ((0.62, 30.5, 0.55, 1.7, "cilek"), (1.30, 31.5, 0.75, 1.5, "lavanta"), (1.98, 31.0, 0.60, 1.8, "seker"), (2.80, 30.5, 0.60, 1.6, "seftali"), (3.45, 31.0, 0.70, 1.7, "cilek"),
                                 (4.40, 31.5, 0.70, 1.6, "lavanta"), (4.98, 30.5, 0.60, 1.7, "seker"), (5.60, 31.0, 0.70, 1.5, "seftali"), (6.12, 30.8, 0.60, 1.8, "lavanta")):
        cottage(a, far, y, size, cap)

    def cloud(a, far, y, size, mood):
        """Altı düzce, üstü kabarık bulut; mood verilirse yüzü de olur."""
        at = around(a, far, y)
        to = Vector(blender(cx, y - 3.0, cz)) - at
        spot = Matrix.Translation(at) @ Matrix.Rotation(math.atan2(to.y, to.x) + math.pi / 2, 4, "Z")
        balls = [((0, 0, 0.10), 1.05), ((-1.15, 0.10, -0.12), 0.80), ((1.15, 0.05, -0.10), 0.84), ((-2.05, 0.05, -0.34), 0.52), ((2.05, 0.10, -0.32), 0.55), ((0.62, 0.15, 0.66), 0.66), ((-0.62, 0.20, 0.52), 0.62)]
        # Alt yanı düzleşir; kutuplar bulutun iki ucundadır, dilimler boyunca eşit dağılır.
        surface = kabarik(m, spot @ Vector((0, 0, 0.05 * size)), [(spot @ (Vector(center) * size), r * size) for center, r in balls], "pelus_beyaz", 24, 26, 0.09 * size, spot.to_3x3().to_4x4() @ turn("Y", 90), at.z - 0.62 * size)
        if mood:
            back = spot.inverted()
            front = min((back @ one[0]).y for one in surface if abs((back @ one[0]).x) < 0.3 * size and abs((back @ one[0]).z) < 0.3 * size)
            yuz(m, 1.9 * size, spot @ move(0, front + 0.03 * size, 0.05 * size), mood)
    for k, (a, y, size, mood) in enumerate(((0.35, 12.5, 1.5, "uykulu"), (0.95, 15.5, 1.1, None), (1.52, 12.0, 1.6, "mutlu"), (2.25, 14.5, 1.2, None), (2.72, 11.5, 1.4, "uykulu"), (3.28, 13.5, 1.5, "mutlu"),
                                             (3.95, 15.5, 1.1, None), (4.55, 11.8, 1.5, "uykulu"), (5.15, 14.5, 1.2, "mutlu"), (5.75, 12.4, 1.4, None))):
        cloud(a, 33.0 + 2.0 * (k % 2), y, size, mood)
    # Bütün renkler köşelere yazılır: tek malzeme, tek çizim (far_land.gdshader).
    kinds = {"isik": 0.0, "pelus_beyaz": 0.5}
    paint = m.bm.loops.layers.float_color.new("Color")
    for face in m.bm.faces:
        name = m.materials[face.material_index]
        color = (*shapes.linear(shapes.PALETTE[name][0])[:3], kinds.get(name, 1.0))
        for loop in face.loops:
            loop[paint] = color
        face.material_index = 0
    m.materials[:] = ["ufuk"]
    # Gök kubbe: içe bakan yarım küre (sky_dome.gdshader)
    low, rows, sides, r = math.radians(-6), 8, 32, 50.0
    points = [[m.bm.verts.new(around(2 * math.pi * j / sides, r * math.cos(b), r * math.sin(b))) for j in range(sides)] for b in (low + (math.radians(86) - low) * i / rows for i in range(rows + 1))]
    m._paint([m.bm.faces.new((one[j], one[(j + 1) % sides], other[(j + 1) % sides], other[j])[::1]) for one, other in zip(points, points[1:]) for j in range(sides)] + [m.bm.faces.new(points[-1])], "gokkubbe")
    return m


def write(name, made, folder):
    """Odaların çarpışması katı kutulardır; ötekiler eşyalar gibi dışbükey biçimlerle yazılır."""
    if made is None:
        write_glb(folder / f"{name}.glb")
        return
    if isinstance(made, Shell):
        clear_scene()
        made.to_object()
        for i, (kind, corners) in enumerate(made.solids):
            bm = bmesh.new()
            for corner in corners:
                bm.verts.new(corner)
            bmesh.ops.convex_hull(bm, input=bm.verts)
            bmesh_to_object(f"kati_{kind}_{i}", bm, [])
        write_glb(folder / f"{name}.glb")
    else:
        shapes.write_model(made, folder)
    print(f"EV {name}: {sum(len(face.verts) - 2 for face in made.bm.faces)} üçgen")


def main():
    arguments = sys.argv[sys.argv.index("--") + 1:]
    folder, wanted = Path(arguments[0]), arguments[1:] or list(BUILDS)
    folder.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for name in wanted:
        write(name, BUILDS[name](), folder)


main()
