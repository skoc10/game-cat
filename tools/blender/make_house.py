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
from registry import arc, move, ring, turn  # noqa: E402
from shapes import Model, bmesh_to_object, clear_scene, curve, write_glb  # noqa: E402

SURFACES = {
    "duvar": (0.95, 0.84, 0.66), "tavan": (0.97, 0.95, 0.90), "zemin": (0.62, 0.42, 0.27), "pervaz": (0.97, 0.95, 0.90),
    "cephe": (0.93, 0.88, 0.78), "kiremit_cati": (0.66, 0.33, 0.24), "cim": (0.42, 0.60, 0.28), "cali": (0.30, 0.50, 0.24),
    "cali_acik": (0.45, 0.63, 0.30), "tas": (0.70, 0.67, 0.62), "kabuk": (0.42, 0.30, 0.21), "citten": (0.95, 0.93, 0.88),
}
shapes.PALETTE.update({name: (color, 0.9, 0.0, 1.0) for name, color in SURFACES.items()})
for room in plan.ROOMS:
    for part, base in (("duvar", "duvar"), ("lambri", "pervaz"), ("zemin", "zemin")):
        shapes.PALETTE[f"{part}_{room}"] = (SURFACES[base], 0.9, 0.0, 1.0)
shapes.PALETTE.update({
    "cam_pencere": ((0.86, 0.94, 0.97), 0.03, 0.0, 0.12),
    "perde": ((0.95, 0.90, 0.80), 0.95, 0.0, 1.0),
    "kirmizi_kapi": ((0.72, 0.16, 0.14), 0.40, 0.0, 1.0),
    "lokma_mavi": ((0.27, 0.55, 0.88), 0.30, 0.0, 1.0),
    "lokma_acik": ((0.70, 0.88, 0.98), 0.35, 0.0, 1.0),
    "lokma_yuzgec": ((0.36, 0.66, 0.95), 0.40, 0.0, 0.92),
    "kum": ((0.93, 0.83, 0.62), 0.95, 0.0, 1.0),
    "yosun": ((0.30, 0.62, 0.36), 0.60, 0.0, 1.0),
    "altin": ((0.98, 0.78, 0.30), 0.22, 1.0, 1.0),
})
shapes.GLOWING["isik"] = 1.6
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
        gaps = sorted((max(hole[4], low), min(hole[5], high)) for hole in holes if hole[2] < middle < hole[3])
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


def strip(m, axis, line, facing, start, end, holes, size, height, paint, radius=0.006, gap=0.0):
    """Duvar boyunca uzanan çıta (süpürgelik, lambri başlığı, tavan kartonpiyeri); boşluklarda kesilir."""
    blocked = [(hole[2] - gap, hole[3] + gap) for hole in holes if hole[4] < height + size[1] / 2 and hole[5] > height - size[1] / 2]
    at = start
    for low, high in blocked + [(end, end)]:
        if low - at > 0.02:
            long, middle = low - at, (at + low) / 2
            depth = plan.INNER + size[0] / 2 - 0.002
            x, y, z = place(axis, line, facing * depth, middle, height)
            box = (size[0], long, size[1]) if axis == "x" else (long, size[0], size[1])
            m.box(box, blender(x, y, z), paint, radius=radius, steps=3)
        at = max(at, high)


def room_shell(name):
    m = Shell(f"oda_{name}")
    (x0, x1), (z0, z1), floor_kind = plan.ROOMS[name]
    a, b, c, d, h = x0 + plan.INNER, x1 - plan.INNER, z0 + plan.INNER, z1 - plan.INNER, plan.HEIGHT
    # Zemin duvar çizgisine kadar uzanır; kapı boşluklarının altı da döşeli olur.
    m.quad([(x0, 0, z1), (x1, 0, z1), (x1, 0, z0), (x0, 0, z0)], [(x0, z1), (x1, z1), (x1, z0), (x0, z0)], f"zemin_{name}")
    m.quad([(a, h, c), (b, h, c), (b, h, d), (a, h, d)], [(a, c), (b, c), (b, d), (a, d)], "tavan")
    m.solid("zemin", (x0 - 0.35, -0.30, z0 - 0.35), (x1 + 0.35, 0.0, z1 + 0.35))
    m.solid("tavan", (x0 - 0.35, h, z0 - 0.35), (x1 + 0.35, h + 0.30, z1 + 0.35))
    panel = plan.PANEL[name]
    tiled = name in ("mutfak", "banyo")
    for axis, line, facing, start, end in plan.sides(name):
        low, high = start + plan.INNER, end - plan.INNER
        holes = plan.openings(axis, line, start, end, 0.028)
        offset = facing * plan.INNER
        wall_face(m, axis, line, facing, offset, low, high, 0.0, panel, holes, f"lambri_{name}")
        wall_face(m, axis, line, facing, offset, low, high, panel, h, holes, f"duvar_{name}")
        strip(m, axis, line, facing, low, high, holes, (0.020, 0.105), 0.0525, "pervaz", gap=0.066)
        strip(m, axis, line, facing, low, high, holes, (0.024 if tiled else 0.030, 0.034 if tiled else 0.045), panel, "pervaz", radius=0.011, gap=0.066)
        # Kartonpiyerin yuvarlak üst kenarı tavanın içinde kalır; arada oluk kalırsa gökyüzünün mavisi sızar.
        strip(m, axis, line, facing, low, high, [], (0.055, 0.080), h - 0.055 + 0.040, "pervaz", radius=0.022)
        # Çarpışma: odanın payına düşen yarım duvar (dış duvarda bütün kalınlık).
        outer = plan.OUTER if plan.is_outer(axis, line) else 0.0
        for u0, u1, v0, v1 in cells(start - 0.07, end + 0.07, 0.0, h, plan.openings(axis, line, start, end)):
            near, far = place(axis, line, offset, u0, v0), place(axis, line, -facing * outer, u1, v1)
            m.solid("duvar", [min(p) for p in zip(near, far)], [max(p) for p in zip(near, far)])
        for kind, title, u0, u1, v0, v1 in plan.openings(axis, line, start, end):
            if kind == "pencere":
                window_part(m, axis, line, facing, u0, u1, v0, v1)
    return m


def window_part(m, axis, line, facing, u0, u1, v0, v1):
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
        bar(s * wide / 4, 0.10 * tall, wide / 2 - 0.03, 0.024, glass, 0.036, radius=0.008)
    bar(0, 0, wide - 0.05, tall - 0.05, glass, 0.006, "cam_pencere", radius=0)
    x, y, z = place(axis, line, glass - facing * 0.045, middle, center)
    size = (0.090, tall + 0.1, wide + 0.1) if axis == "x" else (wide + 0.1, tall + 0.1, 0.090)
    m.solid("cam", (x - size[0] / 2, y - size[1] / 2, z - size[2] / 2), (x + size[0] / 2, y + size[1] / 2, z + size[2] / 2))
    # İç pervaz ve denizlik
    trim = facing * (plan.INNER + 0.010)
    for s in (-1, 1):
        bar(s * (wide / 2 + 0.040), 0.02, 0.075, tall + 0.12, trim, 0.026, radius=0.009)
    bar(0, tall / 2 + 0.045, wide + 0.20, 0.080, trim, 0.030, radius=0.010)
    deep = 0.25 + plan.INNER + 0.10
    x, y, z = place(axis, line, facing * (deep / 2 - 0.16), middle, v0 - 0.004)
    size = (deep, wide + 0.20, 0.034) if axis == "x" else (wide + 0.20, deep, 0.034)
    m.box(size, blender(x, y - 0.013, z), "pervaz", radius=0.013, steps=4)
    size = (size[0], size[2], size[1])
    m.solid("pervaz", (x - size[0] / 2, v0 - 0.034, z - size[2] / 2), (x + size[0] / 2, v0, z + size[2] / 2))


for room in plan.ROOMS:
    BUILDS[f"oda_{room}"] = lambda room=room: room_shell(room)


@house
def cephe():
    """Evin dışı ve çatısı: pencereden görünür, güneşi keser."""
    m = Shell("cephe")
    x0, x1, z0, z1, h, out = -3.0, 9.0, -6.5, 2.5, plan.HEIGHT + 0.25, plan.OUTER
    for axis, line, facing, start, end in (("z", z0, -1, x0, x1), ("z", z1, 1, x0, x1), ("x", x0, -1, z0, z1), ("x", x1, 1, z0, z1)):
        wall_face(m, axis, line, facing, facing * out, start - out, end + out, -0.30, h, plan.openings(axis, line, start, end, 0.02), "cephe")
        for kind, title, u0, u1, v0, v1 in plan.openings(axis, line, start, end):
            wide, middle, depth = u1 - u0, (u0 + u1) / 2, facing * (out + 0.014)
            for du, dv, su, sv in ((-(wide / 2 + 0.05), 0, 0.10, v1 - v0 + 0.20), (wide / 2 + 0.05, 0, 0.10, v1 - v0 + 0.20), (0, (v1 - v0) / 2 + 0.05, wide + 0.24, 0.10)):
                x, y, z = place(axis, line, depth, middle + du, (v0 + v1) / 2 + dv)
                m.box((0.040, su, sv) if axis == "x" else (su, 0.040, sv), blender(x, y, z), "pervaz", radius=0.010, steps=2)
    # Tavan döşemesi: ışık sızmasın diye kalın
    m.box((x1 - x0 + 2 * out, z1 - z0 + 2 * out, 0.22), blender((x0 + x1) / 2, plan.HEIGHT + 0.125, (z0 + z1) / 2), "cephe", radius=0, steps=1)
    # Kırma çatı
    e, ridge = 0.45, 1.9
    base = [(x0 - out - e, h, z0 - out - e), (x1 + out + e, h, z0 - out - e), (x1 + out + e, h, z1 + out + e), (x0 - out - e, h, z1 + out + e)]
    top = [(x0 + 4.2, h + ridge, (z0 + z1) / 2), (x1 - 4.2, h + ridge, (z0 + z1) / 2)]
    for face in ((base[3], base[2], top[1], top[0]), (base[1], base[0], top[0], top[1]), (base[0], base[3], top[0]), (base[2], base[1], top[1])):
        m.quad(face, [(p[0], p[2]) for p in face], "kiremit_cati")
    m.quad(base, [(p[0], p[2]) for p in base], "cephe")
    return m


@house
def kasalar():
    """Kapı kasaları ve kedi geçitlerinin ağzı."""
    m = Shell("kasalar")
    for name, (axis, line, middle) in plan.DOORS.items():
        wide, tall = plan.DOOR
        outer = plan.is_outer(axis, line)
        lining, reach = (0.115, 0.38) if outer else (0.0, 0.152)

        def bar(du, v, size_u, size_v, offset, depth, radius=0.007):
            x, y, z = place(axis, line, offset, middle + du, v)
            m.box((depth, size_u, size_v) if axis == "x" else (size_u, depth, size_v), blender(x, y, z), "pervaz", radius=radius, steps=3)
        for s in (-1, 1):
            bar(s * (wide / 2 + 0.014), tall / 2, 0.028, tall, lining, reach)
        bar(0, tall + 0.014, wide + 0.056, 0.028, lining, reach)
        for face in ((-1,) if outer else (-1, 1)):
            for s in (-1, 1):
                bar(s * (wide / 2 + 0.050), tall / 2 + 0.01, 0.078, tall + 0.02, face * (plan.INNER + 0.011), 0.026, radius=0.009)
                bar(s * (wide / 2 + 0.050), 0.085, 0.086, 0.170, face * (plan.INNER + 0.014), 0.032, radius=0.008)
                bar(s * (wide / 2 + 0.050), tall + 0.050, 0.096, 0.096, face * (plan.INNER + 0.015), 0.034, radius=0.010)
            bar(0, tall + 0.050, wide + 0.02, 0.078, face * (plan.INNER + 0.011), 0.026, radius=0.009)
        # Eşik
        bar(0, 0.003, wide, 0.012, lining, reach + 0.01, radius=0.005)
    for name, (axis, line, middle) in plan.PASSAGES.items():
        passage_mouth(m, axis, line, middle)
    return m


def passage_mouth(m, axis, line, middle):
    """Kemerli ahşap ağız: duvardaki dikdörtgen boşluğun köşelerini örter."""
    wide, tall = plan.CAT_HOLE
    r = wide / 2 - 0.004
    inner = [(-r, 0.0)] + [(-r * math.cos(math.pi * k / 20), tall - r + r * math.sin(math.pi * k / 20) - 0.004) for k in range(21)] + [(r, 0.0)]
    edge = wide / 2 + 0.050
    outer = [(-edge, 0.0)] + [(-edge * math.cos(math.pi * k / 20), tall - r + (edge) * math.sin(math.pi * k / 20) - 0.004) for k in range(21)] + [(edge, 0.0)]

    def spot(u, v, offset):
        return blender(*place(axis, line, offset, middle + u, v))
    faces, front = [], plan.INNER + 0.020
    for s in (-1, 1):
        rows = [[m.bm.verts.new(spot(u, v, s * front)) for u, v in line_] for line_ in (inner, outer)]
        back = [m.bm.verts.new(spot(u, v, s * (plan.INNER - 0.002))) for u, v in outer]
        for k in range(len(inner) - 1):
            faces.append(m.bm.faces.new((rows[0][k], rows[0][k + 1], rows[1][k + 1], rows[1][k])))
            faces.append(m.bm.faces.new((rows[1][k], rows[1][k + 1], back[k + 1], back[k])))
    tube = [[m.bm.verts.new(spot(u, v, s * front)) for u, v in inner] for s in (-1, 1)]
    for k in range(len(inner) - 1):
        faces.append(m.bm.faces.new((tube[0][k], tube[0][k + 1], tube[1][k + 1], tube[1][k])))
    m._finish(faces, "ahsap_orta", None)
    for face in faces:
        face.smooth = False


# --- Kapı kanatları: menteşe başlangıç noktasında, kanat +X yönünde uzanır; ön yüz -Y -------------------------

def door_leaf(m, paint, window=False):
    w, h, t = 0.818, 2.012, 0.040
    m.box((w, t, h), (w / 2 + 0.003, 0, h / 2 + 0.008), paint, radius=0.006, steps=3)
    m.hull_box((w, t, h), (w / 2 + 0.003, 0, h / 2 + 0.008))
    panels = [(0.36, 0.52), (1.32, 0.98)] if not window else [(0.36, 0.52), (1.00, 0.44)]
    for s in (-1, 1):
        for z, tall in panels:
            for x in (0.225, 0.600):
                m.box((0.275, 0.012, tall), (x, s * (t / 2 + 0.002), z), paint, radius=0.009, steps=3)
                m.box((0.215, 0.012, tall - 0.06), (x, s * (t / 2 + 0.007), z), paint, radius=0.009, steps=3)
        m.lathe([(0, 0), (0.030, 0, 0.002), (0.028, 0.006, 0.002), (0.011, 0.010, 0.004), (0.010, 0.034, 0.006), (0.024, 0.040, 0.008), (0.029, 0.054, 0.010), (0.018, 0.070, 0.008), (0, 0.073)],
                "pirinc", segments=28, matrix=move(0.755, s * t / 2, 1.00) @ turn("X", s * -90))
        m.box((0.044, 0.006, 0.190), (0.755, s * (t / 2 + 0.002), 0.955), "pirinc", radius=0.003, steps=2)
    m.hull_box((0.05, 0.19, 0.05), (0.755, 0, 1.00))
    if window:
        m.lathe([(0.150, -0.030), (0.182, -0.030, 0.008), (0.182, 0.030, 0.008), (0.150, 0.030)], paint, segments=44, matrix=move(0.412, 0, 1.560) @ turn("X", 90))
        m.lathe([(0, -0.022), (0.152, -0.022), (0.152, 0.022), (0, 0.022)], "isik", segments=40, matrix=move(0.412, 0, 1.560) @ turn("X", 90))
        for angle in (0, 90):
            m.box((0.30, 0.060, 0.016), (0.412, 0, 1.560), paint, radius=0.004, steps=2, matrix=turn("Y", angle, (0.412, 0, 1.560)))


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
    m.box((0.300, 0.012, 0.070), (0.412, 0.026, 0.840), "pirinc", radius=0.004, steps=2)
    m.props = {"malzeme": "ahsap", "katman": "kapi", "tirmala": True}
    return m


@house
def kapi_kilitli():
    """KEDİ GİREMEZ kapısı. Yazı oyunda, dile göre yazılır; levha ve çarpı işareti burada."""
    m = Model("kapi_kilitli")
    door_leaf(m, "kirmizi_kapi")
    front = -0.020
    m.box((0.520, 0.016, 0.230), (0.412, front - 0.010, 1.560), "krem", radius=0.010, steps=3)
    for x in (-0.236, 0.236):
        m.ball(0.0085, (0.412 + x, front - 0.018, 1.650), "pirinc", segments=12)
    m.tube([(0.412 - 0.235, front - 0.010, 1.670), (0.412, front - 0.014, 1.800), (0.412 + 0.235, front - 0.010, 1.670)], 0.0035, "deri", sides=8)
    m.ball(0.011, (0.412, front - 0.012, 1.802), "pirinc", segments=12)
    # Alttaki yuvarlak yasak levhası: patinin üstünde çizgi
    sign = move(0.412, front - 0.004, 0.620) @ turn("X", 90)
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
    m.box((0.330, 0.018, 0.330), (0, 0, 0.165), "ahsap_koyu", radius=0.006, steps=2)
    for x in (-0.110, 0, 0.110):
        m.box((0.100, 0.010, 0.300), (x, -0.012, 0.165), "ahsap_orta", radius=0.006, steps=2)
        m.box((0.100, 0.010, 0.300), (x, 0.012, 0.165), "ahsap_orta", radius=0.006, steps=2)
    m.hull_box((0.330, 0.040, 0.330), (0, 0, 0.165))
    m.props = {"malzeme": "ahsap", "katman": "kapi"}
    return m


@house
def asma_kilit():
    """Renkli asma kilit; oyunda anahtarın rengini alır. Başlangıç noktası halkanın tepesi."""
    m = Model("asma_kilit")
    m.tube([(-0.026, 0, -0.070)] + arc(0.026, 180, 0, 12, (0, 0, -0.028)) + [(0.026, 0, -0.070)], 0.0058, "krom", sides=12)
    m.puff((0.092, 0.034, 0.080), (0, 0, -0.105), "renkli", square=(0.45, 0.30), segments=32)
    m.lathe([(0, 0), (0.0125, 0, 0.001), (0.0125, 0.0040, 0.001), (0, 0.0040)], "pirinc", segments=20, matrix=move(0, -0.0155, -0.100) @ turn("X", 90))
    m.box((0.0050, 0.004, 0.020), (0, -0.0190, -0.108), "siyah", radius=0.001, steps=1)
    m.ball(1.0, (0, -0.0195, -0.098), "siyah", scale=(0.0045, 0.0015, 0.0045), segments=10)
    m.hull_box((0.092, 0.034, 0.140), (0, 0, -0.075))
    m.props = {"malzeme": "metal", "kutle": 0.25, "tasinir": True, "asili": True}
    return m


@house
def anahtar():
    m = Model("anahtar")
    lay = move(0, 0, 0.0065)
    m.tube([(-0.052 + 0.022 * math.cos(a), 0.022 * math.sin(a), 0) for a in (2 * math.pi * k / 28 for k in range(28))], 0.0055, "altin", sides=12, closed=True, matrix=lay)
    m.ball(1.0, (-0.052, 0, 0), "renkli", scale=(0.0175, 0.0175, 0.0042), segments=22, matrix=lay)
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
    m.box((0.014, 0.006, 0.620), (0, 0, -0.310), "ahsap_acik", radius=0.002, steps=2)
    m.lathe([(0, -0.008), (0.066, -0.006, 0.004), (0.072, 0, 0.003), (0.066, 0.006, 0.004), (0, 0.008)], "altin", segments=44, matrix=move(0, 0, -0.660) @ turn("X", 90))
    m.box((0.010, 0.006, 0.050), (0, 0, -0.750), "pirinc", radius=0.002, steps=1)
    return m


def cloth(m, wide, tall, folds, paint, at, depth=0.034, flare=1.0, squeeze=1.0, side=0, tie=None):
    """Kıvrımlı kumaş; tie yüksekliğinde toplanabilir. at üst orta nokta."""
    columns, rows = folds * 10, 22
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
    m.tube([(-0.98, 0, 0), (0.98, 0, 0)], 0.0115, "ahsap_orta", sides=14)
    for s in (-1, 1):
        m.ball(0.024, (s * 0.995, 0, 0), "ahsap_orta", segments=16)
        m.tube([(s * 0.90, 0, 0), (s * 0.90, 0.085, 0.010)], 0.0085, "ahsap_orta", sides=10)
        cloth(m, 0.52, 1.62, 6, "perde", (s * 0.700, 0, -0.012), side=s, tie=0.60)
        for k in range(7):
            m.tube(ring(0.017, 0, 14), 0.0025, "ahsap_koyu", sides=6, closed=True, matrix=move(s * (0.46 + 0.080 * k), 0, -0.004) @ turn("Y", 90))
        m.tube([(s * 0.76 + 0.115 * math.cos(a), 0.062 * math.sin(a), -0.985 + 0.020 * math.cos(a) * s) for a in (2 * math.pi * k / 28 for k in range(28))], 0.0125, "renkli_mat", sides=10, closed=True)
    return m


@house
def perde_kisa():
    """Mutfak ve banyo için yarım perde. Başlangıç noktası kornişin ortası; duvar +Y."""
    m = Model("perde_kisa")
    m.tube([(-0.62, 0, 0), (0.62, 0, 0)], 0.0085, "pirinc", sides=12)
    for s in (-1, 1):
        m.ball(0.0165, (s * 0.63, 0, 0), "pirinc", segments=14)
        m.tube([(s * 0.57, 0, 0), (s * 0.57, 0.060, 0.006)], 0.0065, "pirinc", sides=8)
        cloth(m, 0.36, 0.44, 5, "perde", (s * 0.395, 0, -0.006), depth=0.020)
        cloth(m, 0.36, 0.030, 5, "renkli_mat", (s * 0.395, -0.001, -0.428), depth=0.0215)
    return m


@house
def perde_kapali():
    """Gizli odanın kapalı perdesi."""
    m = Model("perde_kapali")
    m.tube([(-0.90, 0, 0), (0.90, 0, 0)], 0.0115, "ahsap_koyu", sides=14)
    for s in (-1, 1):
        m.ball(0.024, (s * 0.915, 0, 0), "ahsap_koyu", segments=16)
        cloth(m, 0.86, 1.62, 9, "renkli_mat", (s * 0.425, 0, -0.012), depth=0.030)
    return m


@house
def avize():
    """Tavan lambası. Başlangıç noktası tavan; ışığı oyunda eklenir."""
    m = Model("avize")
    m.lathe([(0, 0), (0.056, 0, 0.002), (0.050, -0.022, 0.012), (0.012, -0.030, 0.004), (0, -0.030)][::-1], "pirinc", segments=28)
    m.tube([(0, 0, -0.025), (0, 0, -0.330)], 0.0055, "pirinc", sides=10)
    m.lathe([(0.030, -0.310), (0.045, -0.318, 0.006), (0.190, -0.430, 0.020), (0.205, -0.480, 0.004), (0.200, -0.480, 0.002), (0.186, -0.434, 0.020), (0.042, -0.324, 0.006)], "renkli", segments=44)
    m.lathe([(0.040, -0.326), (0.184, -0.436), (0.198, -0.478)], "abajur", segments=44)
    m.ball(0.052, (0, 0, -0.420), "isik", segments=24)
    m.tube([(0, 0, -0.330), (0, 0, -0.375)], [0.018, 0.022], "pirinc", sides=14)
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
    colors = ("elma", "hardal", "turkuaz", "pembe", "mavi", "kaktus", "lila")
    for k in range(11):
        t = (k + 0.5) / 11
        x, z = -1.0 + 2.0 * t, -0.20 * (1 - (2 * t - 1) ** 2)
        m.prism([(-0.062, 0), (0, -0.150), (0.062, 0)], -0.0012, 0.0012, colors[k % 7], radius=0.0008, steps=1, matrix=move(x, 0, z) @ turn("Y", 11.5 * (1 - 2 * t)) @ turn("X", 90))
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
    m.lathe([(0, -0.32), (34.0, -0.32), (36.0, -1.2)], "cim", segments=48, matrix=move(3.0, 2.0))

    def bush(x, z, size, paint):
        for k in range(5):
            a = 2 * math.pi * k / 5 + rng.uniform(0, 1)
            m.ball(size * rng.uniform(0.55, 0.75), blender(x + size * 0.55 * math.cos(a), -0.32 + size * rng.uniform(0.35, 0.60), z + size * 0.55 * math.sin(a)), paint, scale=(1, 1, 0.85), segments=14)
        m.ball(size * 0.80, blender(x, -0.32 + size * 0.75, z), paint, scale=(1, 1, 0.9), segments=16)
        for k in range(9):
            a, b = rng.uniform(0, 6.28), rng.uniform(0.3, 1.2)
            m.ball(0.045, blender(x + size * 1.05 * math.cos(a) * math.cos(b), -0.32 + size * (0.70 + 0.68 * math.sin(b)), z + size * 1.05 * math.sin(a) * math.cos(b)), ("pembe", "beyaz", "hardal")[k % 3], segments=8)

    def tree(x, z, tall):
        m.tube(curve([blender(x, -0.35, z), blender(x + 0.05, tall * 0.25, z), blender(x - 0.05, tall * 0.55, z + 0.05)], 4), [0.20, 0.18, 0.16, 0.15, 0.14, 0.13, 0.12, 0.11, 0.10], "kabuk", sides=12)
        for k in range(7):
            a = k * 2.4
            m.ball(tall * rng.uniform(0.20, 0.27), blender(x + tall * 0.20 * math.cos(a), tall * rng.uniform(0.58, 0.88), z + tall * 0.20 * math.sin(a)), "cali" if k % 2 else "cali_acik", segments=18)
    for x, z, size, paint in ((-5.6, -1.9, 0.62, "cali"), (-5.9, 1.2, 0.70, "cali_acik"), (-5.4, -5.6, 0.60, "cali_acik"), (-3.9, 5.2, 0.62, "cali"), (0.8, 5.6, 0.72, "cali_acik"),
                              (6.0, 5.4, 0.62, "cali"), (9.4, 5.2, 0.70, "cali_acik"), (12.0, -1.2, 0.72, "cali"), (11.6, 1.6, 0.60, "cali_acik"), (11.8, -4.2, 0.66, "cali"),
                              (-2.2, -9.6, 0.70, "cali"), (1.2, -9.4, 0.62, "cali_acik"), (4.9, -9.7, 0.66, "cali"), (8.3, -9.5, 0.70, "cali_acik")):
        bush(x, z, size, paint)
    for x, z, tall in ((-9.0, -4.0, 5.2), (-10.5, 3.0, 6.0), (-6.5, 9.5, 5.6), (2.5, 11.5, 6.2), (10.5, 9.0, 5.4), (15.5, 2.0, 6.0), (15.0, -6.0, 5.4), (5.5, -14.0, 6.2), (-3.0, -13.5, 5.6)):
        tree(x, z, tall)
    # Beyaz çit
    fence = [(-8.0, 7.6), (14.0, 7.6), (14.0, -12.0), (-8.0, -12.0)]
    for (ax, az), (bx, bz) in zip(fence, fence[1:] + fence[:1]):
        long = math.hypot(bx - ax, bz - az)
        count = int(long / 0.30)
        for k in range(count):
            t = k / count
            x, z = ax + (bx - ax) * t, az + (bz - az) * t
            if 3.4 < x < 4.6 and z == 7.6:
                continue
            m.box((0.090, 0.028, 0.95) if az == bz else (0.028, 0.090, 0.95), blender(x, 0.15, z), "citten", radius=0.010, steps=1)
        for y in (0.0, 0.38):
            m.box((long, 0.030, 0.070) if az == bz else (0.030, long, 0.070), blender((ax + bx) / 2, y, (az + bz) / 2 + (0.03 if az == bz else 0)), "citten", radius=0.006, steps=1)
    for k in range(8):
        m.ball(1.0, blender(4.0 + 0.10 * math.sin(k * 2.1), -0.315, 3.3 + 0.58 * k), "tas", scale=(0.30, 0.23, 0.035), segments=16)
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
