"""Kedinin tam gövdesini ve kostümlerini üretir.

Gövde tek parça bir yüzeydir. Önce yumuşakça kaynaşan biçimlerden bir uzaklık alanı kurulur, sonra bu alandan
örgü çıkarılır; böylece eklerde ne kat izi ne de top görüntüsü kalır. Kemik payları, tüyün boyu ve yattığı yön,
desen alanları aynı biçimlerden hesaplanıp köşelere gömülür. Tüyün kendisi game/player/coat.gdshader içindedir.

Eksenler: +Y ileri, +Z yukarı, +X kedinin sağı. Birim metre, başlangıç noktası zeminde, patilerin ortasında.

Kullanım: blender --background --factory-startup --python tools/blender/make_cat_body.py -- assets/cat
"""

import json
import math
import struct
import sys
from pathlib import Path

import bpy
import numpy as np
import openvdb

sys.path.insert(0, str(Path(__file__).resolve().parent))
import shapes  # noqa: E402

SIDES = {"r": 1.0, "l": -1.0}


# --- Uzaklık alanı: biçimler ve yumuşak birleşme ---

def smin(a, b, k):
    """İki biçimi k genişliğinde bir kavisle kaynaştırır."""
    if k <= 0:
        return np.minimum(a, b)
    h = np.maximum(k - np.abs(a - b), 0.0) / k
    return np.minimum(a, b) - h * h * h * k / 6.0


def smax(a, b, k):
    return -smin(-a, -b, k)


def smoothstep(low, high, v):
    t = np.clip((v - low) / (high - low), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def mix(a, b, t):
    return a + (b - a) * t


def unit(v):
    v = np.asarray(v, float)
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def mirrored(v, side):
    return np.asarray(v, float) * (side, 1.0, 1.0)


class Ellipsoid:
    """turn verilirse sütunları yarıçapların eksenleridir."""

    def __init__(self, center, radii, turn=None):
        self.c, self.r, self.turn = np.asarray(center, float), np.asarray(radii, float), turn

    def __call__(self, x, y, z):
        q = [x - self.c[0], y - self.c[1], z - self.c[2]]
        if self.turn is not None:
            q = [q[0] * axis[0] + q[1] * axis[1] + q[2] * axis[2] for axis in np.asarray(self.turn).T]
        a = np.sqrt(sum((v / r) ** 2 for v, r in zip(q, self.r)))
        b = np.sqrt(sum((v / (r * r)) ** 2 for v, r in zip(q, self.r)))
        return a * (a - 1.0) / np.maximum(b, 1e-6)


class Cone:
    """İki ucu yuvarlak, kalınlığı değişen çubuk."""

    def __init__(self, a, b, r1, r2):
        self.a, self.b, self.r1, self.r2 = np.asarray(a, float), np.asarray(b, float), r1, r2

    def __call__(self, x, y, z):
        ba = self.b - self.a
        l2 = ba @ ba
        rr = self.r1 - self.r2
        a2, il2 = l2 - rr * rr, 1.0 / l2
        px, py, pz = x - self.a[0], y - self.a[1], z - self.a[2]
        t = px * ba[0] + py * ba[1] + pz * ba[2]
        w = t - l2
        x2 = (px * l2 - ba[0] * t) ** 2 + (py * l2 - ba[1] * t) ** 2 + (pz * l2 - ba[2] * t) ** 2
        t2, w2 = t * t * l2, w * w * l2
        k = math.copysign(1.0, rr) * rr * rr * x2
        body = (np.sqrt(x2 * a2 * il2) + t * rr) * il2 - self.r1
        end = np.sqrt(x2 + w2) * il2 - self.r2
        start = np.sqrt(x2 + t2) * il2 - self.r1
        return np.where(np.sign(w) * a2 * w2 > k, end, np.where(np.sign(t) * a2 * t2 < k, start, body))


class Shape:
    """Sırayla kaynaştırılan biçimler."""

    def __init__(self, *forms):
        self.steps = [(form, 0.0, False) for form in forms]

    def add(self, form, k=0.0):
        self.steps.append((form, k, False))
        return self

    def cut(self, form, k=0.0):
        self.steps.append((form, k, True))
        return self

    def chain(self, points, radii, k):
        for a, b, r1, r2 in zip(points, points[1:], radii, radii[1:]):
            self.add(Cone(a, b, r1, r2), k)
        return self

    def __call__(self, x, y, z):
        total = None
        for form, k, hollow in self.steps:
            here = form(x, y, z)
            total = here if total is None else smax(total, -here, k) if hollow else smin(total, here, k)
        return total


# --- Kedinin biçimi ---

HEAD = np.array((0.0, 0.190, 0.256))

# Kemiklerin dinlenme yerleri: ad -> (üst kemik, eklem). Sağ taraf yazılır, sol taraf aynalanır.
SPINE = ["hips", "spine1", "spine2", "chest", "neck", "head"]
JOINTS = {
    "root": (None, (0, 0, 0)),
    "hips": ("root", (0, -0.122, 0.170)),
    "spine1": ("hips", (0, -0.062, 0.175)),
    "spine2": ("spine1", (0, -0.002, 0.175)),
    "chest": ("spine2", (0, 0.056, 0.170)),
    "neck": ("chest", (0, 0.108, 0.192)),
    "head": ("neck", (0, 0.156, 0.224)),
}
PAIRED = {
    "ear": ("head", (0.0385, 0.180, 0.295)),
    "eye": ("head", (0.0298, 0.2205, 0.2512)),
    "arm": ("chest", (0.0350, 0.090, 0.146)),
    "fore": ("arm", (0.0405, 0.080, 0.096)),
    "paw": ("fore", (0.0405, 0.094, 0.034)),
    "thigh": ("hips", (0.0300, -0.118, 0.156)),
    "shin": ("thigh", (0.0440, -0.088, 0.104)),
    "foot": ("shin", (0.0435, -0.134, 0.054)),
    "toe": ("foot", (0.0435, -0.114, 0.016)),
}
for _name, (_parent, _at) in PAIRED.items():
    for _tag, _side in SIDES.items():
        _up = f"{_parent}_{_tag}" if _parent in PAIRED else _parent
        JOINTS[f"{_name}_{_tag}"] = (_up, tuple(mirrored(_at, _side)))
TAIL_START, TAIL_WAY, TAIL_STEP, TAIL_BONES = np.array((0, -0.166, 0.186)), unit((0, -0.86, 0.50)), 0.036, 8
for _i in range(TAIL_BONES):
    JOINTS[f"tail{_i + 1}"] = (f"tail{_i}" if _i else "hips", tuple(TAIL_START + TAIL_WAY * TAIL_STEP * _i))
BONES = list(JOINTS)


def joint(name):
    return np.array(JOINTS[name][1], float)


def torso():
    return (Shape(Ellipsoid((0, 0.070, 0.152), (0.059, 0.064, 0.061)))
            .add(Ellipsoid((0, -0.022, 0.149), (0.066, 0.098, 0.062)), 0.040)
            .add(Ellipsoid((0, -0.108, 0.151), (0.061, 0.062, 0.062)), 0.040)
            .add(Cone((0, 0.092, 0.166), (0, 0.158, 0.222), 0.046, 0.037), 0.036))


def skull():
    h = HEAD
    head = Shape(Ellipsoid(h + (0, -0.004, 0.008), (0.0610, 0.0530, 0.0480)))
    for side in SIDES.values():
        head.add(Ellipsoid(h + mirrored((0.031, 0.010, -0.018), side), (0.033, 0.033, 0.026)), 0.024)
    head.add(Ellipsoid(h + (0, 0.034, -0.022), (0.025, 0.021, 0.015)), 0.018)
    head.add(Cone(h + (0, 0.032, 0.008), h + (0, 0.0500, -0.0130), 0.0120, 0.0076), 0.012)
    head.add(Ellipsoid(h + (0, 0.0445, -0.0355), (0.0110, 0.0100, 0.0075)), 0.007)
    pads = Shape()
    for side in SIDES.values():
        pads.add(Ellipsoid(h + mirrored((0.0108, 0.0470, -0.0232), side), (0.0134, 0.0128, 0.0108)), 0.002)
    return head.add(pads, 0.007)


def eye_front(side):
    """Göz yuvasının baktığı yön: ileri, biraz dışa."""
    return unit(mirrored((math.sin(0.25), math.cos(0.25), 0.04), side))


def ear_frame(side):
    """Kulağın eksenleri: (en, ön, boy)."""
    tall = unit(mirrored((0.30, -0.10, 1.0), side))
    front = mirrored((0.40, 0.92, 0.0), side)
    front = unit(front - tall * (front @ tall))
    return np.cross(front, tall), front, tall


class Ear:
    """Öne bakan, içi oyuk, ucu yuvarlak üçgen kulak."""

    HEIGHT, WIDTH, CUP = 0.055, 0.0240, 13.0

    def __init__(self, side):
        self.base = joint("ear_r" if side > 0 else "ear_l")
        self.axes = ear_frame(side)

    def local(self, x, y, z):
        q = (x - self.base[0], y - self.base[1], z - self.base[2])
        return [sum(a * b for a, b in zip(q, axis)) for axis in self.axes]

    def __call__(self, x, y, z):
        u, v, t = self.local(x, y, z)
        tip = 0.0032
        rise = np.clip(t / self.HEIGHT, -0.6, 1.4)
        wide = self.WIDTH * np.where(rise > 0, 1.0 - np.abs(rise) ** 1.45, 1.0 - 2.6 * rise * rise)
        edge = (np.abs(u) - wide + tip) * 0.86 - tip
        thick = mix(0.0034, 0.0014, np.clip(rise, 0, 1))
        sheet = np.abs(v - self.CUP * u * u + 0.004) - thick
        return smax(smax(sheet, edge, 0.0035), -0.030 - t, 0.004)


def limb_front(side):
    s, e, w = (mirrored(PAIRED[name][1], side) for name in ("arm", "fore", "paw"))
    leg = Shape(Ellipsoid(s + (0, -0.002, -0.008), (0.026, 0.036, 0.042)))
    leg.chain([s, e, w], [0.030, 0.0230, 0.0186], 0.012)
    return foot(leg, w + (0, 0.0125, -0.0175))


def limb_back(side):
    h, k, a, t = (mirrored(PAIRED[name][1], side) for name in ("thigh", "shin", "foot", "toe"))
    leg = Shape(Ellipsoid(h + mirrored((0.003, 0.010, -0.016), side), (0.030, 0.046, 0.046)))
    leg.chain([h, k, a], [0.034, 0.0265, 0.0172], 0.018)
    leg.add(Cone(a, t, 0.0172, 0.0168), 0.010)
    return foot(leg, t + (0, 0.0140, 0.0005))


def foot(leg, center):
    """Tombul pati ve dört parmağı."""
    leg.add(Ellipsoid(center, (0.0222, 0.0268, 0.0158)), 0.014)
    toes = Shape()
    for x, y, spread in ((-0.0153, 0.0145, 0.24), (-0.0053, 0.0215, 0.07), (0.0053, 0.0215, -0.07), (0.0153, 0.0145, -0.24)):
        turn = np.array(((math.cos(spread), -math.sin(spread), 0), (math.sin(spread), math.cos(spread), 0), (0, 0, 1)))
        toes.add(Ellipsoid(center + (x, y, -0.0040), (0.0077, 0.0112, 0.0096), turn), 0.0)
    return leg.add(toes, 0.0040)


def tail():
    points = [TAIL_START - TAIL_WAY * 0.020] + [TAIL_START + TAIL_WAY * TAIL_STEP * i for i in range(TAIL_BONES + 1)]
    return Shape().chain(points, [0.0190, 0.0175, 0.0150, 0.0140, 0.0136, 0.0133, 0.0130, 0.0124, 0.0112, 0.0085], 0.004)


GROUPS = {"torso": torso(), "head": skull(), "tail": tail()}
for _tag, _side in SIDES.items():
    GROUPS[f"front_{_tag}"] = limb_front(_side)
    GROUPS[f"back_{_tag}"] = limb_back(_side)
    GROUPS[f"ear_{_tag}"] = Ear(_side)
# Parçaların gövdeye kaynaşma genişliği.
FUSE = {"torso": 0.0, "head": 0.030, "front": 0.022, "back": 0.028, "tail": 0.020, "ear": 0.009}


class Eye:
    """Göz yuvası ve kapak kenarının biçimi. Açılar göz merkezinden ölçülür."""

    RADIUS, LID = 0.0205, 0.0017
    OUTER, INNER, TOP, LOW, TILT = 0.92, 0.76, 0.78, 0.76, 0.12
    # 0.5 düz oval; büyüdükçe göz pınarları sivrilir.
    ALMOND = 0.55

    def __init__(self, side):
        self.side = side
        self.center = mirrored(PAIRED["eye"][1], side)
        self.front = eye_front(side)
        self.out = unit(np.cross(self.front, (0, 0, 1)) * side)
        self.up = np.cross(self.out, self.front) * side

    def angles(self, x, y, z):
        """(dışa açı, yukarı açı, merkeze uzaklık)."""
        q = (x - self.center[0], y - self.center[1], z - self.center[2])
        out, front, up = (q[0] * a[0] + q[1] * a[1] + q[2] * a[2] for a in (self.out, self.front, self.up))
        far = np.sqrt(out * out + front * front + up * up)
        return np.arctan2(out, front), np.arcsin(np.clip(up / np.maximum(far, 1e-9), -1, 1)), far

    def toward(self, az, el):
        """Verilen açılara bakan birim yön."""
        return np.sin(el)[:, None] * self.up + (np.cos(el) * np.cos(az))[:, None] * self.front + (np.cos(el) * np.sin(az))[:, None] * self.out

    def wide(self, az):
        return np.where(az > 0, self.OUTER, self.INNER)

    def tall(self, az):
        """Açıklığın o düşey çizgideki yüksekliği (0-1)."""
        return np.clip(1.0 - (az / self.wide(az)) ** 2, 0, 1) ** self.ALMOND

    def edge(self, az, el):
        """Kapak açıklığının kenarına uzaklık (metre); içeride eksi."""
        el = el - self.TILT * az
        limit = np.where(el > 0, self.TOP, self.LOW)
        wide = self.wide(az)
        a, b, power = np.abs(az) / wide, np.abs(el) / limit, 1.0 / self.ALMOND
        r = np.sqrt(a * a + b ** power)
        slope = np.sqrt((a / wide) ** 2 + (0.5 * power * b ** (power - 1.0) / limit) ** 2) / np.maximum(r, 1e-6)
        return (r - 1.0) / np.maximum(slope, 0.4) * self.RADIUS

    def lid(self, x, y, z):
        """Göz küresini saran deri."""
        return np.sqrt((x - self.center[0]) ** 2 + (y - self.center[1]) ** 2 + (z - self.center[2]) ** 2) - self.RADIUS - self.LID

    def view(self, x, y, z):
        """Gözün önünde boş kalması gereken yer: burun kökü ve yanak gözü kapatmasın."""
        az, el, far = self.angles(x, y, z)
        return np.maximum(self.edge(az, el) - 0.0045, self.RADIUS + self.LID * 0.5 - far)


EYES = {tag: Eye(side) for tag, side in SIDES.items()}


def body(x, y, z):
    total = GROUPS["torso"](x, y, z)
    for name, form in GROUPS.items():
        if name != "torso":
            total = smin(total, form(x, y, z), FUSE[name.split("_")[0]])
    for eye in EYES.values():
        total = smin(smax(total, -eye.view(x, y, z), 0.009), eye.lid(x, y, z), 0.004)
    # Tabanlar yere düz basar.
    return smax(total, 0.0022 - z, 0.004)


# --- Alandan örgüye ---

def polygonize(field, low, high, voxel):
    """Alanın sıfır yüzeyini üçgenlere çevirir. Yalnızca yüzeye yakın bloklar hesaplanır."""
    size = voxel * 8
    low = np.asarray(low, float)
    count = np.ceil((np.asarray(high, float) - low) / size).astype(int)
    corners = low + np.indices(count).reshape(3, -1).T * size
    rough = field(*(corners + size / 2).T)
    limit = voxel * 3
    values = np.repeat(np.where(rough > 0, limit, -limit)[:, None], 512, axis=1).astype(np.float32)
    near = np.abs(rough) < size * 1.2 + 0.004
    inner = np.indices((8, 8, 8)).reshape(3, -1).T * voxel
    points = (corners[near][:, None, :] + inner[None]).reshape(-1, 3)
    values[near] = np.clip(field(*points.T), -limit, limit).reshape(-1, 512)
    dense = values.reshape(*count, 8, 8, 8).transpose(0, 3, 1, 4, 2, 5).reshape(*(count * 8))
    grid = openvdb.FloatGrid(limit)
    grid.copyFromArray(np.ascontiguousarray(dense))
    verts, triangles, quads = grid.convertToPolygons(0.0)
    faces = np.concatenate([triangles, quads[:, [0, 1, 2]], quads[:, [0, 2, 3]]]).astype(int)
    verts = low + verts * voxel
    a, b, c = (verts[faces[:, i]] for i in range(3))
    if np.einsum("ij,ij->", a, np.cross(b, c)) < 0:
        faces = faces[:, ::-1]
    return largest(verts, faces)


def largest(verts, faces):
    """Birbirine değmeyen parçalardan en büyüğünü bırakır."""
    label = np.arange(len(verts))
    while True:
        low = np.minimum.reduce([label[faces[:, i]] for i in range(3)])
        new = label.copy()
        for i in range(3):
            np.minimum.at(new, faces[:, i], low)
        new = new[new]
        if (new == label).all():
            break
        label = new
    names, sizes = np.unique(label[faces[:, 0]], return_counts=True)
    return compact(verts, faces[label[faces[:, 0]] == names[sizes.argmax()]])


def compact(verts, faces, *extra):
    used, faces = np.unique(faces, return_inverse=True)
    faces = faces.reshape(-1, 3)
    return (verts[used], faces, *(values[used] for values in extra))


def thin(verts, faces, target, detail=None, mirror=False):
    """Üçgen sayısını azaltır; detail (0-1) büyük olan yerde örgü sık kalır, mirror sağla solu eş tutar."""
    mesh = bpy.data.meshes.new("ham")
    mesh.from_pydata(verts.tolist(), [], faces.tolist())
    made = bpy.data.objects.new("ham", mesh)
    bpy.context.collection.objects.link(made)
    modifier = made.modifiers.new("DECIMATE", "DECIMATE")
    modifier.ratio = min(1.0, target / len(faces))
    modifier.use_symmetry, modifier.symmetry_axis = mirror, "X"
    if detail is not None:
        # Blender'da grubun payı "ne kadar azaltılsın" demektir; kalan kenar boyu ayrıntıyla ters orantılı olur.
        group = made.vertex_groups.new(name="detay")
        steps = np.clip(np.round((1.0 - detail) * 50), 1, 50).astype(int)
        for step in np.unique(steps):
            group.add(np.flatnonzero(steps == step).tolist(), step / 50, "REPLACE")
        modifier.vertex_group = "detay"
        modifier.vertex_group_factor = 1.0
    bpy.context.view_layer.update()
    result = bpy.data.meshes.new_from_object(made.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    result.calc_loop_triangles()
    points = np.empty(len(result.vertices) * 3)
    result.vertices.foreach_get("co", points)
    triangles = np.empty(len(result.loop_triangles) * 3, dtype=int)
    result.loop_triangles.foreach_get("vertices", triangles)
    bpy.data.objects.remove(made, do_unlink=True)
    return points.reshape(-1, 3), triangles.reshape(-1, 3)


def trim(verts, faces, level):
    """level alanının eksi olduğu yeri keser; kenar tam sıfır çizgisinden geçer."""
    verts, kept, cuts = list(verts), [], {}

    def crossing(a, b):
        key = (min(a, b), max(a, b))
        if key not in cuts:
            cuts[key] = len(verts)
            verts.append(verts[a] + (verts[b] - verts[a]) * level[a] / (level[a] - level[b]))
        return cuts[key]

    sign = level[faces] >= 0
    kept += faces[sign.all(axis=1)].tolist()
    for face, inside in zip(faces[sign.any(axis=1) & ~sign.all(axis=1)], sign[sign.any(axis=1) & ~sign.all(axis=1)]):
        # Tek kalan köşe başa gelecek biçimde döndür.
        turn = int(np.flatnonzero(inside == (inside.sum() == 1))[0])
        a, b, c = (int(face[(turn + i) % 3]) for i in range(3))
        ab, ca = crossing(a, b), crossing(a, c)
        kept += [(a, ab, ca)] if inside.sum() == 1 else [(ab, b, c), (ab, c, ca)]
    return compact(np.array(verts), np.array(kept))


def gradient(field, points, step=3e-4):
    parts = []
    for axis in range(3):
        move = np.zeros(3)
        move[axis] = step
        parts.append((field(*(points + move).T) - field(*(points - move).T)) / (2 * step))
    return np.stack(parts, axis=1)


def spread(faces, values, count):
    """Her köşenin komşularının ortalaması."""
    a = np.concatenate([faces[:, [0, 1, 2]].ravel(), faces[:, [1, 2, 0]].ravel()])
    b = np.concatenate([faces[:, [1, 2, 0]].ravel(), faces[:, [0, 1, 2]].ravel()])
    total = np.bincount(a, minlength=count)
    flat = values.reshape(count, -1)
    mean = np.stack([np.bincount(a, weights=flat[b, i], minlength=count) for i in range(flat.shape[1])], axis=1)
    return (mean / np.maximum(total, 1)[:, None]).reshape(values.shape)


def on_border(faces, count):
    """Örgünün açık kenarındaki köşeler."""
    edges = np.sort(np.concatenate([faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 0]]]), axis=1)
    edges, used = np.unique(edges, axis=0, return_counts=True)
    border = np.zeros(count, dtype=bool)
    border[edges[used == 1]] = True
    return border


def settle(field, verts, faces, rounds=8, pull=0.5):
    """Köşeleri yüzey üzerinde kaydırarak üçgenleri düzgünleştirir, sonra yüzeye oturtur. pull köşe başına verilebilir."""
    pull = np.broadcast_to(pull, len(verts))[:, None]
    for _ in range(rounds):
        slope = gradient(field, verts)
        normal = unit(slope)
        move = spread(faces, verts, len(verts)) - verts
        verts = verts + pull * (move - normal * np.einsum("ij,ij->i", move, normal)[:, None])
        slope = gradient(field, verts)
        steep = np.maximum(np.einsum("ij,ij->i", slope, slope), 0.05)
        verts = verts - slope * np.clip(field(*verts.T) / steep, -0.002, 0.002)[:, None]
    return verts


# --- Köşelere gömülen bilgiler ---

def shares(points, soft=0.006):
    """Her köşenin hangi parçaya ne kadar ait olduğu: ad -> 0-1."""
    far = np.stack([form(*points.T) for form in GROUPS.values()], axis=1)
    near = np.exp(-(far - far.min(axis=1, keepdims=True)) / soft)
    return dict(zip(GROUPS, (near / near.sum(axis=1, keepdims=True)).T))


def along(points, path, soft=0.007):
    """Köşelerin bir eklem zinciri üzerindeki yeri (metre). Zincirin iki ucu dışarı uzar."""
    path = np.asarray(path, float)
    start, places, far = 0.0, [], []
    for i, (a, b) in enumerate(zip(path, path[1:])):
        size = np.linalg.norm(b - a)
        t = (points - a) @ (b - a) / size
        inside = np.clip(t, -np.inf if i == 0 else 0, np.inf if i == len(path) - 2 else size)
        far.append(np.linalg.norm(points - a - np.clip(t, 0, size)[:, None] * (b - a) / size, axis=1))
        places.append(start + inside)
        start += size
    far = np.stack(far)
    near = np.exp(-(far - far.min(axis=0)) / soft)
    return (np.stack(places) * near).sum(axis=0) / near.sum(axis=0)


def stops(names):
    path = np.array([joint(name) for name in names])
    return np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))])


def chain_weights(place, edges):
    """edges: [(geçiş yeri, yarı genişliği)]; sıradaki kemiğe geçişler. n geçiş, n + 1 kemik."""
    steps = [np.ones_like(place)] + [smoothstep(at - half, at + half, place) for at, half in edges] + [np.zeros_like(place)]
    return [a - b for a, b in zip(steps, steps[1:])]


def bone_weights(points, faces=None, soft=0.006):
    """Köşe başına kemik payları: (n, kemik sayısı)."""
    part = shares(points, soft)
    total = np.zeros((len(points), len(BONES)))

    def give(names, amounts, share):
        for name, amount in zip(names, amounts):
            total[:, BONES.index(name)] += amount * share

    at = stops(SPINE)
    place = along(points, [joint(name) for name in SPINE], 0.02)
    give(SPINE, chain_weights(place, [(at[1], 0.034), (at[2], 0.034), (at[3], 0.034), (at[4], 0.030), (at[5] - 0.004, 0.022)]), part["torso"])
    give(["head"], [1.0], part["head"])

    names = ["hips"] + [f"tail{i + 1}" for i in range(TAIL_BONES)]
    place = (points - TAIL_START) @ TAIL_WAY
    give(names, chain_weights(place, [(TAIL_STEP * i, 0.012 if i == 0 else 0.017) for i in range(TAIL_BONES)]), part["tail"])

    for tag in SIDES:
        names = [f"arm_{tag}", f"fore_{tag}", f"paw_{tag}"]
        tip = joint(names[2]) + (0, 0.030, -0.020)
        at = stops(names)
        place = along(points, [joint(name) for name in names] + [tip])
        give(["chest"] + names, chain_weights(place, [(-0.010, 0.030), (at[1], 0.018), (at[2], 0.010)]), part[f"front_{tag}"])

        names = [f"thigh_{tag}", f"shin_{tag}", f"foot_{tag}", f"toe_{tag}"]
        tip = joint(names[3]) + (0, 0.040, -0.006)
        at = stops(names)
        place = along(points, [joint(name) for name in names] + [tip])
        give(["hips"] + names, chain_weights(place, [(-0.022, 0.026), (at[1], 0.017), (at[2], 0.011), (at[3], 0.009)]), part[f"back_{tag}"])

        rise = GROUPS[f"ear_{tag}"].local(*points.T)[2]
        give(["head", f"ear_{tag}"], chain_weights(rise, [(0.004, 0.010)]), part[f"ear_{tag}"])
    if faces is not None:
        for _ in range(4):
            total = mix(total, spread(faces, total, len(points)), 0.5)
    return total


def strongest(weights):
    """Köşe başına en etkili dört kemik."""
    order = np.argsort(-weights, axis=1)[:, :4]
    picked = np.take_along_axis(weights, order, axis=1)
    picked[picked < 0.01] = 0.0
    return order.astype(np.uint8), (picked / picked.sum(axis=1, keepdims=True)).astype(np.float32)


def bump(points, center, radii):
    """Merkezde 1, yarıçaplarda yaklaşık 0.37 olan yumuşak leke."""
    return np.exp(-(((points - np.asarray(center)) / np.asarray(radii)) ** 2).sum(axis=1))


def either(points, center, radii):
    """Sağda ve solda aynı leke."""
    return np.maximum(bump(points, center, radii), bump(points, mirrored(center, -1), radii))


def coat_data(points, normals):
    """Tüyün boyu, yattığı yön ve desen alanları."""
    part = shares(points)
    x, y, z = points.T
    h = points - HEAD
    front = sum(part[f"front_{tag}"] for tag in SIDES)
    back = sum(part[f"back_{tag}"] for tag in SIDES)
    ears = sum(part[f"ear_{tag}"] for tag in SIDES)

    # Kıl boyu
    under = smoothstep(0.1, 0.9, -normals[:, 2])
    chest = bump(points, (0, 0.128, 0.165), (0.045, 0.040, 0.050))
    trunk = 0.0095 + 0.003 * under + 0.006 * chest
    leg = mix(0.0036, 0.0085, smoothstep(0.018, 0.105, z))
    leg = mix(0.0008, leg, smoothstep(0.0035, 0.010, z))
    face = 0.0062 + 0.0065 * either(h, (0.056, -0.006, -0.026), (0.020, 0.030, 0.026))
    face = mix(face, 0.0016, bump(h, (0, 0.060, -0.018), (0.030, 0.024, 0.022)))
    face = mix(face, 0.0034, bump(h, (0, 0.040, 0.030), (0.045, 0.030, 0.030)) * 0.8)
    length = part["torso"] * trunk + (front + back) * leg + part["head"] * face + ears * 0.0034 + part["tail"] * 0.0145
    rim = np.min([eye.edge(*eye.angles(x, y, z)[:2]) + np.where(eye.angles(x, y, z)[2] > 0.045, 1.0, 0.0) for eye in EYES.values()], axis=0)
    # Göz çevresindeki kıl, göze yetişemeyecek kadar kısadır.
    length = np.minimum(length, np.maximum(rim - 0.0006, 0.0) * 0.50)

    # Kılların yattığı yön
    nose = HEAD + (0, 0.066, -0.012)
    way = part["torso"][:, None] * (np.array((0, -1.0, -0.25)) + chest[:, None] * (0, 0.7, -1.2))
    way = way + part["head"][:, None] * unit(unit(points - nose) + (0, -0.35, -0.12))
    way = way + part["tail"][:, None] * TAIL_WAY + (front + back)[:, None] * np.array((0, -0.25, -1.0))
    inner = np.zeros(len(points))
    for tag in SIDES:
        ear = GROUPS[f"ear_{tag}"]
        u, _, t = ear.local(x, y, z)
        way = way + part[f"ear_{tag}"][:, None] * ear.axes[2]
        facing = normals @ ear.axes[1]
        inner = np.maximum(inner, part[f"ear_{tag}"] * smoothstep(0.15, 0.6, facing) * smoothstep(0.0215, 0.012, np.abs(u) + np.clip(t, 0, 1) * 0.36))
    length = mix(length, 0.0016, inner)
    way = way - normals * np.einsum("ij,ij->i", way, normals)[:, None]

    # Desen alanları (metre; artı değer desenin içidir)
    white = Shape(Ellipsoid(HEAD + (0, 0.050, -0.026), (0.030, 0.030, 0.019)))
    white.chain([(0, 0.200, 0.205), (0, 0.150, 0.165), (0, 0.100, 0.100), (0, 0.010, 0.080), (0, -0.090, 0.082)],
                [0.034, 0.040, 0.038, 0.030, 0.020], 0.020)
    white = -white(x, y, z)
    points_mask = np.clip(np.maximum.reduce([
        bump(h, (0, 0.056, -0.016), (0.050, 0.050, 0.036)) * 1.12, ears * smoothstep(0.004, 0.030, h[:, 2] - 0.030) * 1.2,
        part["tail"] * smoothstep(-0.150, -0.215, y),
        (front + back) * smoothstep(0.095, 0.035, z)]), 0, 1)

    def flank(at):
        """Gövdedeki çizgilerin evresi; her tam sayıda bir çizgi."""
        return along(at, [joint(name) for name in SPINE], 0.02) / 0.0300 + 0.5 * np.abs(at[:, 0]) / 0.06

    phase = flank(points) * (part["torso"] + part["head"] + ears)
    for tag in SIDES:
        for name, meet in ((f"front_{tag}", (0.060, 0.088, 0.135)), (f"back_{tag}", (0.062, -0.100, 0.135))):
            meet = mirrored(meet, SIDES[tag])
            phase = phase + part[name] * ((z - meet[2]) / 0.0235 + flank(meet[None])[0])
    root = TAIL_START - TAIL_WAY * 0.01
    phase = phase + part["tail"] * (flank(root[None])[0] - (points - root) @ TAIL_WAY / 0.0330)
    lines = back_line(points)
    near = crowding(body, points, normals)
    # Üç renkli kedinin lekeleri elle yerleştirildi: bir gözü turuncunun, bir kulağı siyahın içinde kalır.
    orange, dark = Shape(), Shape()
    for center, size in (((-0.053, 0.193, 0.302), 0.056), ((0.040, -0.035, 0.196), 0.058), ((-0.052, -0.125, 0.170), 0.050), ((0, -0.250, 0.232), 0.040),
                         ((-0.045, 0.110, 0.130), 0.030)):
        orange.add(Ellipsoid(center, (size, size * 1.15, size)), 0.012)
    for center, size in (((0.054, 0.168, 0.314), 0.047), ((-0.040, 0.040, 0.200), 0.050), ((0.052, -0.140, 0.178), 0.040), ((0, -0.345, 0.287), 0.046),
                         ((0.052, 0.090, 0.160), 0.032)):
        dark.add(Ellipsoid(center, (size, size * 1.15, size)), 0.012)
    return {
        "patch": -orange(x, y, z), "patch_dark": -dark(x, y, z),
        "length": length, "comb": unit(way), "inner": inner, "rim": smoothstep(0.0022, 0.0002, rim),
        "phase": phase, "white": white, "lines": lines, "points": points_mask, "shade": near,
        "head": part["head"] + ears, "tail": part["tail"], "ears": ears, "front": front,
        "bandana": bandana_zone(x, y, z), "scarf": np.maximum(scarf_strip(x, y, z, 0)[0], scarf_strip(x, y, z, 1)[0]),
    }


def crowding(field, points, normals):
    """Köşenin önü ne kadar kapalı: açıkta 0, derin girintide 1. Gölge gibi boyanır."""
    return np.clip(sum((d - field(*(points + normals * d).T)) / d for d in (0.006, 0.014, 0.028, 0.050)) / 4 * 1.6, 0, 1)


def on_skin(points):
    """Noktaları en yakın deriye taşır."""
    for _ in range(12):
        slope = gradient(body, points)
        points = points - slope * (body(*points.T) / np.maximum((slope ** 2).sum(axis=1), 0.2))[:, None]
    return points


def back_line(points):
    """Sırt boyunca uzanan şerit: kenarına uzaklık, içeride artı."""
    # Sırt boyunca koyu şerit
    path = on_skin(np.array(shapes.curve([(0, 0.110, 0.235), (0, 0.070, 0.220), (0, -0.030, 0.216), (0, -0.115, 0.218), (0, -0.165, 0.205)], 4)))
    widths = np.interp(np.linspace(0, 1, len(path)), [0, 0.25, 0.8, 1], [0.005, 0.009, 0.010, 0.009])
    return np.maximum(-Shape().chain(path, widths, 0.0)(*points.T), -0.05)


def blink(points):
    """Göz kapaklarını kapatan kayma. İki aşama döner: yarı kapalı, kapalı."""
    stages = []
    for amount in (0.5, 1.0):
        moved = points.copy()
        for eye in EYES.values():
            az, el, far = eye.angles(*points.T)
            level = el - eye.TILT * az
            open_part = eye.tall(az)
            top, low = eye.TOP * open_part, -eye.LOW * open_part
            # Dış yan içten çok iner; yoksa yarı kapalı göz kızgın bakar.
            close = -(0.40 + 0.30 * np.clip(az, -0.8, 0.9)) * open_part
            above = level > (top + low) / 2
            t = np.where(above, (level - top) / 0.62, (low - level) / 0.46)
            pull = 1.0 - smoothstep(0.0, 1.0, np.maximum(t, 0.0))
            if amount < 1.0:
                # Yarı kapalı göz de yuvarlak kalır: alt kapak da kalkar, üst kapak düz bir çizgi olmaz.
                shift = np.where(above, (0.36 - 0.10 * az) * open_part - top, -0.52 * open_part - low) * pull
            else:
                shift = np.where(above, close - top - 0.05 * open_part, close - low + 0.02 * open_part) * pull
            new = level + shift
            # Kapak kürenin üstünde kayar, içine girmez.
            skin = eye.RADIUS + eye.LID
            over = smoothstep(top + 0.55, top - 0.05, new) * smoothstep(low - 0.45, low + 0.05, new) * smoothstep(1.35, 1.0, np.abs(az))
            distance = np.where(far > skin, skin + (far - skin) * mix(1.0, 0.25, over * amount), far)
            el2 = new + eye.TILT * az
            near = (far < 0.045) & (np.abs(az) < 1.5) & (np.abs(shift) > 1e-5)
            moved = np.where(near[:, None], eye.center + eye.toward(az, el2) * distance[:, None], moved)
        stages.append(moved)
    return stages


def vertex_normals(verts, faces):
    a, b, c = (verts[faces[:, i]] for i in range(3))
    flat = np.cross(b - a, c - a)
    total = np.zeros_like(verts)
    for i in range(3):
        np.add.at(total, faces[:, i], flat)
    return unit(total)


# --- GLB yazımı ---

def gl(v):
    """Blender eksenlerinden glTF (ve Godot) eksenlerine."""
    v = np.asarray(v, float)
    return np.stack([v[..., 0], v[..., 2], -v[..., 1]], axis=-1)


class Glb:
    """İskeletli örgüleri tek dosyaya yazar. Kemiklerin dinlenme dönüşü yoktur; bu, oyundaki hesabı kolaylaştırır."""

    TYPES = {1: "SCALAR", 2: "VEC2", 3: "VEC3", 4: "VEC4", 16: "MAT4"}

    def __init__(self):
        self.data = bytearray()
        self.views, self.accessors, self.meshes, self.materials = [], [], [], []
        self.nodes, self.extra_nodes = [], []
        children = {name: [i for i, other in enumerate(BONES) if JOINTS[other][0] == name] for name in BONES}
        for name in BONES:
            up = JOINTS[name][0]
            node = {"name": name, "translation": gl(joint(name) - (joint(up) if up else 0)).tolist()}
            if children[name]:
                node["children"] = children[name]
            self.nodes.append(node)
        inverse = np.tile(np.eye(4), (len(BONES), 1, 1))
        inverse[:, 3, :3] = [-gl(joint(name)) for name in BONES]
        self.skin = {"joints": list(range(len(BONES))), "skeleton": 0, "inverseBindMatrices": self.store(inverse.reshape(-1, 16))}

    def store(self, values, target=None, limits=False):
        values = np.asarray(values)
        if values.dtype.kind == "f":
            values = values.astype(np.float32)
        elif values.dtype != np.uint8:
            values = values.astype(np.uint32)
        flat = values.reshape(len(values), -1)
        while len(self.data) % 4:
            self.data.append(0)
        view = {"buffer": 0, "byteOffset": len(self.data), "byteLength": flat.nbytes}
        if target:
            view["target"] = target
        self.data += flat.tobytes()
        self.views.append(view)
        kind = {"f": 5126, "u": 5121 if values.dtype == np.uint8 else 5125}[values.dtype.kind]
        made = {"bufferView": len(self.views) - 1, "componentType": kind, "count": len(flat), "type": self.TYPES[flat.shape[1]]}
        if limits:
            made["min"], made["max"] = flat.min(axis=0).tolist(), flat.max(axis=0).tolist()
        self.accessors.append(made)
        return len(self.accessors) - 1

    def material(self, name):
        for i, made in enumerate(self.materials):
            if made["name"] == name:
                return i
        color, roughness, metallic, alpha = shapes.PALETTE[name]
        made = {"name": name, "pbrMetallicRoughness": {
            "baseColorFactor": shapes.linear(color)[:3] + [alpha], "metallicFactor": metallic, "roughnessFactor": roughness}}
        if alpha < 1.0:
            made["alphaMode"] = "BLEND"
        self.materials.append(made)
        return len(self.materials) - 1

    def add(self, name, parts, extras=None):
        """parts: her biri bir malzeme olan sözlükler (verts, normals, faces, weights, material ve isteğe bağlı alanlar)."""
        primitives, targets = [], []
        for part in parts:
            joints, weights = strongest(part["weights"])
            used = {"POSITION": self.store(gl(part["verts"]), 34962, True), "NORMAL": self.store(gl(part["normals"]), 34962),
                    "JOINTS_0": self.store(joints, 34962), "WEIGHTS_0": self.store(weights, 34962)}
            if "comb" in part:
                used["TANGENT"] = self.store(np.concatenate([gl(part["comb"]), np.ones((len(part["comb"]), 1))], axis=1), 34962)
            for i, uv in enumerate(part.get("uvs", [])):
                used[f"TEXCOORD_{i}"] = self.store(uv, 34962)
            if "color" in part:
                used["COLOR_0"] = self.store(part["color"], 34962)
            made = {"attributes": used, "indices": self.store(part["faces"].reshape(-1, 1).astype(np.uint32), 34963),
                    "material": self.material(part["material"])}
            if "morphs" in part:
                made["targets"] = [{"POSITION": self.store(gl(move), 34962, True), "NORMAL": self.store(gl(turn), 34962)}
                                   for move, turn in part["morphs"].values()]
                targets = list(part["morphs"])
            primitives.append(made)
        mesh = {"name": name, "primitives": primitives}
        if targets:
            mesh["weights"], mesh["extras"] = [0.0] * len(targets), {"targetNames": targets}
        self.meshes.append(mesh)
        node = {"name": name, "mesh": len(self.meshes) - 1, "skin": 0}
        if extras:
            node["extras"] = extras
        self.extra_nodes.append(node)

    def write(self, path):
        nodes = self.nodes + self.extra_nodes
        tree = {"asset": {"version": "2.0", "generator": "make_cat_body.py"}, "scene": 0,
                "scenes": [{"nodes": [0] + list(range(len(self.nodes), len(nodes)))}],
                "nodes": nodes, "meshes": self.meshes, "skins": [self.skin], "materials": self.materials,
                "accessors": self.accessors, "bufferViews": self.views, "buffers": [{"byteLength": len(self.data)}]}
        text = json.dumps(tree, separators=(",", ":")).encode()
        text += b" " * (-len(text) % 4)
        data = bytes(self.data) + b"\0" * (-len(self.data) % 4)
        with open(path, "wb") as out:
            out.write(struct.pack("<III", 0x46546C67, 2, 28 + len(text) + len(data)))
            out.write(struct.pack("<II", len(text), 0x4E4F534A) + text)
            out.write(struct.pack("<II", len(data), 0x004E4942) + data)


# --- Gövdenin parçaları ---

def rigid(count, bone):
    weights = np.zeros((count, len(BONES)))
    weights[:, BONES.index(bone)] = 1.0
    return weights


def ball(center, radii, rows=12, turn=None):
    """Kutupları +Z yönünde olan elips top: (köşeler, üçgenler)."""
    columns = rows * 2
    v = np.linspace(0, math.pi, rows + 1)
    u = np.linspace(0, 2 * math.pi, columns + 1)[:-1]
    grid = np.stack([np.outer(np.sin(v), np.cos(u)), np.outer(np.sin(v), np.sin(u)), np.outer(np.cos(v), np.ones(columns))], axis=-1)
    points = grid.reshape(-1, 3) * np.asarray(radii)
    if turn is not None:
        points = points @ np.asarray(turn).T
    faces = []
    for r in range(rows):
        for c in range(columns):
            a, b = r * columns + c, r * columns + (c + 1) % columns
            faces += [(a, a + columns, b + columns), (a, b + columns, b)]
    return points + np.asarray(center), np.array(faces)


def rope(path, radii, sides=6, flat=1.0):
    """Yol boyunca uzanan, uçları kapalı ince boru."""
    path = np.asarray(path, float)
    ways = unit(np.gradient(path, axis=0))
    normal = unit(np.cross(ways[0], (0.3, 0.2, 1.0)))
    rings = []
    for point, way, radius in zip(path, ways, radii):
        normal = unit(normal - way * (normal @ way))
        side = np.cross(way, normal)
        angles = np.arange(sides) * 2 * math.pi / sides
        rings.append(point + radius * (np.outer(np.cos(angles), normal) + np.outer(np.sin(angles), side) * flat))
    verts = np.concatenate(rings + [path[:1] - ways[:1] * radii[0] * 0.8, path[-1:] + ways[-1:] * radii[-1] * 0.8])
    faces = []
    for i in range(len(path) - 1):
        for s in range(sides):
            a, b = i * sides + s, i * sides + (s + 1) % sides
            faces += [(a, b, b + sides), (a, b + sides, a + sides)]
    first, last = len(path) * sides, len(path) * sides + 1
    for s in range(sides):
        faces += [(first, (s + 1) % sides, s), (last, (len(path) - 1) * sides + s, (len(path) - 1) * sides + (s + 1) % sides)]
    return verts, np.array(faces)


def simple(verts, faces, material, bone):
    return {"verts": verts, "faces": faces, "normals": vertex_normals(verts, faces), "material": material, "weights": rigid(len(verts), bone)}


def join(parts):
    """Aynı malzemeli parçaları tek parçada toplar."""
    made, start = dict(parts[0]), 0
    faces = []
    for part in parts:
        faces.append(part["faces"] + start)
        start += len(part["verts"])
    made["faces"] = np.concatenate(faces)
    for key in ("verts", "normals", "weights", "comb", "color"):
        if key in made:
            made[key] = np.concatenate([part[key] for part in parts])
    if "uvs" in made:
        made["uvs"] = [np.concatenate([part["uvs"][i] for part in parts]) for i in range(len(made["uvs"]))]
    return made


def liner():
    """Göz kapağının kenarını çevreleyen koyu, ince şerit; kapakla birlikte kapanır."""
    parts = []
    for eye in EYES.values():
        turn = np.linspace(0, 2 * math.pi, 49)[:-1]
        az, level = eye.wide(np.cos(turn)) * np.cos(turn), np.sin(turn)
        el = np.where(level > 0, eye.TOP, eye.LOW) * np.sign(level) * eye.tall(az) + eye.TILT * az
        way = eye.toward(az, el)
        path = eye.center + way * (eye.RADIUS + 0.0006)
        # Üst kapağın çizgisi kalın, alttaki ince.
        thick = 0.00095 + 0.00040 * level
        ahead = unit(np.roll(path, -1, axis=0) - np.roll(path, 1, axis=0))
        across = np.cross(ahead, way)
        sides = 6
        angles = np.arange(sides) * 2 * math.pi / sides
        rings = np.stack([path + 0.0013 * math.cos(a) * way + (thick * 1.25 * math.sin(a))[:, None] * across for a in angles], axis=1)
        count = len(path)
        faces = []
        for i in range(count):
            for s in range(sides):
                a, b, c, d = i * sides + s, i * sides + (s + 1) % sides, ((i + 1) % count) * sides + s, ((i + 1) % count) * sides + (s + 1) % sides
                faces += [(a, c, d), (a, d, b)]
        verts, faces = rings.reshape(-1, 3), np.array(faces)
        normals = vertex_normals(verts, faces)
        if ((verts - np.repeat(path, sides, axis=0)) * normals).sum() < 0:
            faces, normals = faces[:, ::-1], -normals
        parts.append((verts, faces, normals))
    start = len(parts[0][0])
    return (np.concatenate([parts[0][0], parts[1][0]]), np.concatenate([parts[0][1], parts[1][1] + start]),
            np.concatenate([parts[0][2], parts[1][2]]))


def skin_part():
    verts, faces = polygonize(body, (-0.1056, -0.46, -0.010), (0.1056, 0.27, 0.37), 0.0011)
    h = verts - HEAD
    rim = np.min([np.abs(eye.edge(*eye.angles(*verts.T)[:2])) + 10 * np.maximum(eye.angles(*verts.T)[2] - 0.030, 0) for eye in EYES.values()], axis=0)
    detail = np.clip(0.16 + 1.0 * smoothstep(0.012, 0.003, rim) + 0.7 * either(h, (0.029, 0.034, -0.004), (0.026, 0.024, 0.030)) + 0.8 * bump(h, (0, 0.058, -0.022), (0.026, 0.020, 0.022))
                     + 0.25 * smoothstep(0.10, 0.14, verts[:, 1]) + 0.35 * smoothstep(0.036, 0.014, verts[:, 2]), 0, 1)
    ears = [GROUPS[f"ear_{tag}"].local(*verts.T)[2] for tag in SIDES]
    detail = np.maximum(detail, 0.80 * smoothstep(0.0, 0.010, np.maximum(*ears)) * (verts[:, 2] > 0.29) * (verts[:, 1] > 0.12))
    verts, faces = thin(verts, faces, 20600, detail, mirror=True)
    # İnce kulaklar kaydırılırsa uçları körelir.
    rise = np.maximum(*[np.where(np.abs(GROUPS[f"ear_{tag}"](*verts.T)) < 0.002, GROUPS[f"ear_{tag}"].local(*verts.T)[2], -1.0) for tag in SIDES])
    verts = settle(body, verts, faces, pull=0.5 * smoothstep(0.010, 0.0, rise))
    for eye in EYES.values():
        az, el, far = eye.angles(*verts.T)
        verts, faces = trim(verts, faces, np.where(far < eye.RADIUS * 1.6, eye.edge(az, el), 1.0))
    normals = unit(gradient(body, verts))
    data = coat_data(verts, normals)
    weights = bone_weights(verts, faces)
    line = liner()
    count, more = len(verts), len(line[0])
    verts, faces, normals = np.concatenate([verts, line[0]]), np.concatenate([faces, line[1] + count]), np.concatenate([normals, line[2]])
    weights = np.concatenate([weights, rigid(more, "head")])
    for key, values in data.items():
        data[key] = np.concatenate([values, np.zeros((more, *values.shape[1:]))])
    data["rim"][count:], data["comb"][count:], data["head"][count:] = 1.0, (0, 0, 1), 1.0
    morphs = {}
    for name, moved in zip(("half", "shut"), blink(verts)):
        turned = vertex_normals(moved, faces)
        changed = np.linalg.norm(moved - verts, axis=1) > 1e-6
        near = spread(faces, changed.astype(float), len(verts)) > 0
        morphs[name] = (moved - verts, np.where(near[:, None], turned - normals, 0.0))
    rest = gl(verts)
    uvs = [np.stack(pair, axis=1) for pair in (
        (data["front"], data["ears"]), (data["bandana"], data["scarf"]), (rest[:, 0], rest[:, 1]), (rest[:, 2], data["length"]),
        (data["phase"], data["white"]), (data["lines"], data["points"]), (data["patch"], data["patch_dark"]), (data["head"], data["tail"]))]
    color = np.stack([data["inner"], data["rim"], data["shade"], np.ones(len(verts))], axis=1).astype(np.float32)
    return {"verts": verts, "faces": faces, "normals": normals, "comb": data["comb"], "material": "kurk", "uvs": uvs,
            "color": color, "weights": weights, "morphs": morphs}


def eye_parts():
    parts = []
    for tag, eye in EYES.items():
        # Bakış göz yuvasından biraz içeri döner; tam yuva yönünde kalsa kedi iki yana bakıyormuş gibi olur.
        gaze = unit(mix(eye.front, np.array((0, 1.0, 0.0)), 0.45))
        side = unit(np.cross(gaze, (0, 0, 1)))
        turn = np.stack([side, np.cross(side, gaze) * -1, gaze], axis=1)
        turn[:, 1] = np.cross(gaze, side) * -1
        verts, faces = ball((0, 0, 0), (eye.RADIUS - 0.0005,) * 3, 18)
        keep = verts[:, 2] > -eye.RADIUS * 0.35
        verts, faces = compact(verts, faces[keep[faces].all(axis=1)])
        disc = verts[:, :2] / eye.RADIUS
        world = verts @ turn.T
        if np.linalg.det(turn) < 0:
            faces = faces[:, ::-1]
        parts.append({"verts": world + eye.center, "faces": faces, "normals": unit(world), "material": "goz",
                      "weights": rigid(len(verts), f"eye_{tag}"), "comb": np.tile(turn[:, 0], (len(verts), 1)),
                      "uvs": [disc, np.stack([np.full(len(verts), SIDES[tag]), verts[:, 2] / eye.RADIUS], axis=1)]})
    return parts


def on_face(x, z, lift=0.0):
    """Yüzün önünden bakınca (x, z) noktasına denk gelen deri noktası; HEAD'e göre."""
    points = np.tile(HEAD + (x, 0.075, z), (1, 1))
    for _ in range(60):
        points[:, 1] -= np.clip(body(*points.T), -0.002, 0.004) * 0.8
    normal = unit(gradient(body, points))
    return (points + normal * lift)[0]


def nose_part():
    middle = HEAD + (0, 0.0565, -0.0132)
    form = Shape(Ellipsoid(middle + (0, 0, 0.0008), (0.0062, 0.0046, 0.0032)))
    form.add(Ellipsoid(middle + (0, 0.0002, -0.0026), (0.0032, 0.0040, 0.0034)), 0.005)

    def field(x, y, z):
        total = form(x, y, z)
        for side in SIDES.values():
            total = smax(total, -Ellipsoid(middle + mirrored((0.0036, 0.0042, -0.0008), side), (0.0013, 0.0014, 0.0008))(x, y, z), 0.0008)
        return total
    verts, faces = polygonize(field, middle - 0.009, middle + 0.009, 0.0004)
    verts, faces = thin(verts, faces, 420)
    return simple(verts, faces, "burun", "head")


def mouth_part():
    ropes = []
    for path in ([(0, -0.0182), (0, -0.0230), (0, -0.0276)],
                 *[[(0, -0.0276), (side * 0.0034, -0.0302), (side * 0.0078, -0.0310), (side * 0.0118, -0.0294), (side * 0.0144, -0.0264)]
                   for side in SIDES.values()]):
        smooth = np.array(shapes.curve([(x, z, 0) for x, z in path], 4))
        points = np.array([on_face(x, z, 0.0009) for x, z, _ in smooth])
        taper = np.linspace(1.0, 0.55 if len(path) > 3 else 1.0, len(points))
        ropes.append(simple(*rope(points, 0.00085 * taper, 6), "agiz", "head"))
    return join(ropes)


def whisker_part():
    made = []
    for side in SIDES.values():
        for x, z, way, size in ((0.0168, -0.0225, (1.0, 0.10, 0.20), 0.052), (0.0180, -0.0258, (1.0, 0.02, 0.02), 0.058),
                                (0.0168, -0.0290, (1.0, -0.04, -0.18), 0.053), (0.0130, -0.0245, (1.0, 0.18, 0.06), 0.046),
                                (0.0300, 0.0235, (0.82, 0.42, 0.46), 0.024), (0.0255, 0.0250, (0.68, 0.46, 0.56), 0.020)):
            root = on_face(side * x, z, -0.0005)
            way = unit(mirrored(way, side))
            t = np.linspace(0, 1, 9)[:, None]
            bend = np.array((0, -0.30, -0.34 if z < 0 else -0.10)) * size
            points = root + way * size * t + bend * t * t
            made.append(simple(*rope(points, 0.00042 * (1 - 0.72 * t[:, 0]), 5), "biyik", "head"))
    return join(made)


def pad_part():
    """Patilerin altındaki pembe yastıklar."""
    made = []
    for tag, side in SIDES.items():
        for bone, center in ((f"paw_{tag}", mirrored(PAIRED["paw"][1], side) + (0, 0.0125, -0.0175)),
                             (f"toe_{tag}", mirrored(PAIRED["toe"][1], side) + (0, 0.0140, 0.0005))):
            for x, y in ((-0.0137, 0.0155), (-0.0047, 0.0225), (0.0047, 0.0225), (0.0137, 0.0155)):
                made.append(simple(*ball(center + (x, y, -0.0128), (0.0040, 0.0052, 0.0026), 6), "yastik", bone))
            made.append(simple(*ball(center + (0, -0.0005, -0.0132), (0.0098, 0.0080, 0.0028), 8), "yastik", bone))
    return join(made)


shapes.PALETTE.update({
    "kurk": ((0.60, 0.60, 0.62), 1.0, 0.0, 1.0),
    "yastik": ((0.93, 0.62, 0.62), 0.55, 0.0, 1.0),
    "goz": ((0.40, 0.62, 0.30), 0.08, 0.0, 1.0),
    "burun": ((0.90, 0.52, 0.52), 0.38, 0.0, 1.0),
    "agiz": ((0.30, 0.17, 0.16), 0.85, 0.0, 1.0),
    "biyik": ((0.97, 0.96, 0.93), 0.45, 0.0, 1.0),
})


# --- Kostüm araçları ---
# Kostümler gövdenin iskeletiyle yazılır, oyunda kedinin iskeletine takılır. Altta kalan tüyün nerede kısalacağı
# da burada hesaplanır ve modele yazılır; oyun bu sayıları coat.gdshader'a verir.

def make_turn(lean=0.0, roll=0.0, turn=0.0):
    """Derece: lean geriye, roll sağa yatırır, turn sola döndürür."""
    a, b, c = (math.radians(v) for v in (lean, roll, turn))
    x = np.array(((1, 0, 0), (0, math.cos(a), -math.sin(a)), (0, math.sin(a), math.cos(a))))
    y = np.array(((math.cos(b), 0, math.sin(b)), (0, 1, 0), (-math.sin(b), 0, math.cos(b))))
    z = np.array(((math.cos(c), -math.sin(c), 0), (math.sin(c), math.cos(c), 0), (0, 0, 1)))
    return z @ y @ x


class Place:
    """Kostümün kendi eksenleri: +X sağ, +Y ileri, +Z yukarı. axes sütunları bu eksenlerin kedideki yönleridir."""

    def __init__(self, at, axes=None):
        self.at, self.axes = np.asarray(at, float), np.eye(3) if axes is None else np.asarray(axes, float)

    def out(self, points):
        return np.asarray(points, float) @ self.axes.T + self.at

    def way(self, ways):
        return np.asarray(ways, float) @ self.axes.T

    def into(self, x, y, z):
        q = (x - self.at[0], y - self.at[1], z - self.at[2])
        return [q[0] * a[0] + q[1] * a[1] + q[2] * a[2] for a in self.axes.T]


HERE = Place((0, 0, 0))


def formed(field, low, high, voxel, count, hidden=None, detail=None, mirror=False, rounds=6):
    """Alandan sadeleştirilmiş örgü: (köşeler, üçgenler, normaller). hidden alanının eksi olduğu yer atılır."""
    verts, faces = polygonize(field, low, high, voxel)
    if hidden is not None:
        seen = hidden(*verts.T) > 0
        verts, faces = compact(verts, faces[seen[faces].any(axis=1)])
    verts, faces = thin(verts, faces, count, detail(verts) if detail else None, mirror)
    # Açık kenar yerinde durur; kaydırılırsa içeri çekilir.
    verts = settle(field, verts, faces, rounds, np.where(on_border(faces, len(verts)), 0.0, 0.4))
    return verts, faces, unit(gradient(field, verts, voxel * 0.4))


def piece(shape, material, weights, place=HERE, chart=None, edge=None, shade=None, lining=None):
    """Kostümün tek malzemeli parçası. weights bir kemiğin adı, köşe payları ya da bu payları veren işlevdir.

    chart kumaşın ilmek düzenidir: (çevredeki yön iki sayı, boyunca metre, çevre yarıçapı).
    """
    verts, faces, normals = shape if len(shape) == 3 else (*shape, None)
    verts = place.out(verts)
    normals = vertex_normals(verts, faces) if normals is None else place.way(normals)
    if callable(weights):
        weights = weights(verts)
    elif isinstance(weights, str):
        weights = rigid(len(verts), weights)
    made = {"verts": verts, "faces": faces, "normals": normals, "material": material, "weights": weights}
    if chart is not None:
        def filled(values, otherwise):
            return np.broadcast_to(otherwise if values is None else values, len(verts)).astype(float)
        rest, zero = gl(verts), np.zeros(len(verts))
        s, c, v, radius = (np.broadcast_to(part, len(verts)) for part in chart)
        made["uvs"] = [np.stack(pair, axis=1) for pair in (
            (zero, zero), (zero, zero), (rest[:, 0], rest[:, 1]), (rest[:, 2], filled(edge, 1.0)), (s, c), (v, radius),
            (filled(shade, 0.0), filled(lining, 0.0)), (zero, zero))]
    return made


def at_point(point, shares_at=None):
    """Bütün köşeleri, kedinin o noktasındaki deriyle (ya da kumaşla) birlikte tek parça taşıyan paylar."""
    share = (shares_at or bone_weights)(np.asarray(point, float)[None])
    return lambda verts: np.repeat(share, len(verts), axis=0)


def turned(outline, segments=32):
    """(yarıçap, yükseklik[, köşe yuvarlaklığı]) çizgisini +Z ekseninde çevirir."""
    line = np.array(shapes.rounded(outline))
    angles = np.arange(segments) * 2 * math.pi / segments
    verts = np.stack([np.outer(line[:, 0], np.cos(angles)), np.outer(line[:, 0], np.sin(angles)), np.repeat(line[:, 1:2], segments, axis=1)], axis=-1)
    faces = []
    for i in range(len(line) - 1):
        for s in range(segments):
            a, b = i * segments + s, i * segments + (s + 1) % segments
            faces += [(a, b, b + segments), (a, b + segments, a + segments)]
    verts, faces = verts.reshape(-1, 3), np.array(faces)
    keep = np.linalg.norm(np.cross(verts[faces[:, 1]] - verts[faces[:, 0]], verts[faces[:, 2]] - verts[faces[:, 0]]), axis=1) > 1e-12
    return verts, faces[keep]


def hoop(path, outs, outline):
    """Kapalı yol boyunca sabit kesitli kuşak. outline: (dışa, yana) noktaları. Döner: (köşeler, üçgenler, normaller, yol payı)."""
    path, outs = np.asarray(path, float), unit(outs)
    ahead = unit(np.roll(path, -1, axis=0) - np.roll(path, 1, axis=0))
    across = unit(np.cross(outs, ahead))
    outline = np.asarray(outline, float)
    rings = path[:, None] + outline[None, :, :1] * outs[:, None] + outline[None, :, 1:] * across[:, None]
    count, sides = len(path), len(outline)
    faces = []
    for i in range(count):
        for s in range(sides):
            a, b = i * sides + s, i * sides + (s + 1) % sides
            c, d = ((i + 1) % count) * sides + s, ((i + 1) % count) * sides + (s + 1) % sides
            faces += [(a, b, d), (a, d, c)]
    verts, faces = rings.reshape(-1, 3), np.array(faces)
    normals = vertex_normals(verts, faces)
    if ((verts - np.repeat(path, sides, axis=0)) * normals).sum() < 0:
        faces, normals = faces[:, ::-1], -normals
    return verts, faces, normals


def oval(wide, tall, power=2.0, sides=12):
    """Kuşak kesiti: köşeleri power ile sertleşen oval."""
    turn = np.arange(sides) * 2 * math.pi / sides
    c, s = np.cos(turn), np.sin(turn)
    size = (np.abs(c) ** power + np.abs(s) ** power) ** (-1 / power)
    return np.stack([wide * c * size, tall * s * size], axis=1)


def box(x, y, z, size, corner):
    """Kenarları yuvarlak kutu; size yarı ölçülerdir."""
    q = [np.abs(v) - s + corner for v, s in zip((x, y, z), size)]
    return np.sqrt(sum(np.maximum(v, 0) ** 2 for v in q)) + np.minimum(np.maximum(np.maximum(q[0], q[1]), q[2]), 0) - corner


def puck(x, y, z, radius, low, high, corner):
    """Kenarı yuvarlak silindir."""
    a, b = np.hypot(x, y) - radius + corner, np.abs(z - (low + high) / 2) - (high - low) / 2 + corner
    return np.hypot(np.maximum(a, 0), np.maximum(b, 0)) + np.minimum(np.maximum(a, b), 0) - corner


def pompom(radius, tufts=110, seed=3):
    """Yünden ponpon: yüzeyi tutam tutam."""
    rng = np.random.default_rng(seed)
    ways = unit(rng.normal(size=(tufts, 3)))
    for _ in range(12):
        # Tutamlar birbirini iter; eşit aralıkla dağılırlar.
        push = ways[:, None] - ways[None]
        ways = unit(ways + 0.02 * (push / (np.linalg.norm(push, axis=2, keepdims=True) ** 3 + 0.02)).sum(axis=1))
    size = rng.uniform(0.94, 1.06, tufts)
    verts, faces = ball((0, 0, 0), (1, 1, 1), 26)
    away = np.arccos(np.clip(verts @ ways.T, -1, 1))
    near = np.sort(away, axis=1)
    lump = np.sqrt(np.clip(1.0 - (near[:, 0] / 0.21) ** 2, 0, 1))
    verts = verts * (radius * (0.86 + 0.14 * lump) * size[away.argmin(axis=1)])[:, None]
    return verts, faces, unit(vertex_normals(verts, faces) + 0.35 * unit(verts)), 1.0 - lump


# --- Şapkalar ---

HAT = np.array((0, 0.183, 0.3065))


def bobble(radius, place, material="ponpon"):
    verts, faces, normals, hollow = pompom(radius)
    return piece((verts, faces, normals), material, "head", place, (verts[:, 0], verts[:, 1], verts[:, 2], radius), shade=hollow * 0.9)


def beanie():
    """Örgü bere: kulaklar deliklerinden çıkar, katlanmış lastiği kulak diplerini örterek başı sarar."""
    up = unit((0, -0.170, 1.0))
    place = Place((0, 0.1855, 0.2844), np.stack([(1, 0, 0), np.cross(up, (1, 0, 0)), up], axis=1))
    head, ears = GROUPS["head"], [GROUPS[f"ear_{tag}"] for tag in SIDES]

    def bag(x, y, z):
        # Tepesi yuvarlak ve bol, biraz arkaya yığılır.
        t = place.into(x, y, z)[2]
        return Ellipsoid((0, 0.1815, 0.2875), (0.0600, 0.0560, 0.0490))(x, y + 0.10 * np.maximum(t - 0.02, 0), z)

    def field(x, y, z):
        total = bag(x, y, z)
        for ear in ears:
            hole = smax(ear(x, y, z) - 0.0016, 0.0035 - ear.local(x, y, z)[2], 0.004)
            total = smax(total, -hole, 0.0030)
        return total

    # Lastiğin her yöndeki uzaklığı: başın, kulak diplerinin ve kubbenin en dışa çıktığı yer.
    angles = np.arange(80) * 2 * math.pi / 80
    ways = np.stack([np.sin(angles), np.cos(angles), 0 * angles], axis=1)
    reach = np.linspace(0.085, 0.030, 276)
    far = np.zeros(len(angles))
    for height in (0.001, 0.006, 0.011):
        x, y, z = np.moveaxis(place.out(ways[:, None] * reach[None, :, None] + (0, 0, height)), 2, 0)
        solid = np.minimum(np.minimum(head(x, y, z), bag(x, y, z)), np.minimum(ears[0](x, y, z), ears[1](x, y, z)) + 0.001)
        far = np.maximum(far, reach[(solid < 0).argmax(axis=1)])
    for _ in range(40):
        far = np.maximum(far, (np.roll(far, 1) + far + np.roll(far, -1)) / 3)
    outline = oval(0.0040, 0.0084, 3.2, 14)
    cuff = hoop(place.out(ways * far[:, None] + (0, 0, 0.0064)), place.way(ways), outline)
    turn = np.repeat(angles, len(outline))

    dome = formed(field, (-0.080, 0.112, 0.276), (0.080, 0.262, 0.350), 0.0010, 5000,
                  lambda x, y, z: np.minimum(head(x, y, z) - 0.001, place.into(x, y, z)[2] - 0.0070), mirror=True)
    x, y, t = place.into(*dome[0].T)
    # İlmek sıraları kubbenin yayı boyunca eşit aralıklıdır.
    rows = (np.arctan2(t - 0.004, np.hypot(x * 0.94, y)) - 0.20) * 0.054
    top = Place(np.array((0, 0.1755, 0.3480)), make_turn(8, 0))
    return {"parts": [piece(cuff, "dokuma_1", "head", chart=(np.sin(turn), np.cos(turn), 0.002, 0.0575), edge=0.001,
                            shade=np.repeat(outline[None, :, 0] < -0.0010, len(angles), axis=0).ravel() * 0.9),
                      piece(dome, "dokuma_1", "head", chart=(x, y, rows, 0.0575), edge=0.02, shade=crowding(field, dome[0], dome[2])),
                      bobble(0.0165, top)],
            "hat": {"at": place.at + up * 0.003, "way": up, "radius": 0.2}}


def straw_hat():
    """Geniş kenarlı hasır şapka; kulaklar kenardaki deliklerden çıkar."""
    place = Place(HAT + (0, -0.001, 0.0045), make_turn(5, 0))
    shift = 0.004

    def ears(x, y, z):
        world = place.out(np.stack([x, y, z], axis=-1))
        return np.minimum(*[GROUPS[f"ear_{tag}"](world[..., 0] - shift * side, world[..., 1], world[..., 2]) for tag, side in SIDES.items()])

    def brim_at(x, y):
        r, a = np.hypot(x, y), np.arctan2(x, y)
        return 0.0020 - 1.35 * r * r + 0.0022 * np.sin(a * 3 + 0.6) * (r / 0.07) ** 2

    def field(x, y, z):
        r = np.hypot(x, y)
        crown = smax(r - 0.0262 + 0.05 * np.maximum(z, 0), z - 0.0265 + 4.0 * r * r, 0.010)
        brim = smax(np.abs(z - brim_at(x, y)) - 0.0011, r - 0.0720, 0.0012)
        total = smin(crown, brim, 0.004)
        total = smax(total, -(ears(x, y, z) - 0.0042), 0.0015)
        return smax(total, -0.012 - z, 0.001)

    shape = formed(field, (-0.076, -0.076, -0.016), (0.076, 0.076, 0.032), 0.0009, 6800)
    x, y, z = shape[0].T
    r = np.hypot(x, y)
    chart = (x, y, r - np.maximum(z - 0.004, 0) * (r > 0.010), 0.050)
    band = hoop([(0.0268 * math.sin(a), 0.0268 * math.cos(a), 0.0072) for a in np.arange(40) * math.pi / 20],
                [(math.sin(a), math.cos(a), 0.05) for a in np.arange(40) * math.pi / 20], oval(0.0011, 0.0038, 4, 10))
    parts = [piece(shape, "dokuma_1", "head", place, chart), piece(band, "dokuma_2", "head", place, (band[0][:, 0], band[0][:, 1], band[0][:, 2], 0.027))]
    # Kurdelenin yandaki fiyongu
    side = Place(place.out((0.0275, 0.004, 0.0072)), place.axes @ np.stack([(0, -1, 0), (1, 0, 0), (0, 0, 1)], axis=1))
    parts.append(piece(bow(0.55), "dokuma_2", "head", side, (0.0, 1.0, 0.0, 1.0)))
    return {"parts": parts, "hat": {"at": place.out((0, 0, -0.010)), "way": place.axes[:, 2], "radius": 0.0265}, "ears": (0, 0, shift)}


def bow(scale=1.0, dimple=True):
    """Fiyonk: iki kanat ve düğüm. +Y öne bakar, kanatlar X boyunca açılır."""
    def field(x, y, z):
        x, y, z = x / scale, y / scale, z / scale
        a = np.abs(x)
        wing = Cone((0.004, 0, 0), (0.0235, 0, 0), 0.0050, 0.0128)(a, y / 0.42, z) * 0.55
        wing = smax(wing, -Ellipsoid((0.0425, 0, 0), (0.0100, 0.02, 0.0090))(a, y, z), 0.003)
        if dimple:
            # Düğümün çevresindeki büzgü
            for turn in (-0.55, 0.0, 0.55):
                wing = smax(wing, -Cone((0.006, 0.0062, turn * 0.004), (0.020, 0.0085, turn * 0.020), 0.0010, 0.0014)(a, y, z), 0.0016)
        knot = Ellipsoid((0, 0.0006, 0), (0.0056, 0.0062, 0.0070))(x, y, z)
        return smin(wing, knot, 0.0012) * scale
    size = 0.040 * scale
    return formed(field, (-size, -0.014 * scale, -0.018 * scale), (size, 0.014 * scale, 0.018 * scale), 0.0007 * scale, 1500, mirror=True)


def party_hat():
    place = Place(HAT + (0, 0.001, 0.0010), make_turn(7, 8))
    cone = Cone((0, 0, -0.006), (0, 0, 0.0640), 0.0268, 0.0016)
    shape = formed(cone, (-0.032, -0.032, -0.012), (0.032, 0.032, 0.070), 0.0010, 1700, lambda x, y, z: z + 0.007)
    x, y, z = shape[0].T
    ring = np.arange(72) * math.pi / 36
    size = 0.0032 * (1.0 + 0.40 * np.cos(ring * 14))
    ruffle = hoop(np.stack([0.0275 * np.sin(ring), 0.0275 * np.cos(ring), np.full(72, 0.0008)], axis=1),
                  np.stack([np.sin(ring), np.cos(ring), np.zeros(72)], axis=1), oval(1, 1, 2, 8))
    grown = np.repeat(np.stack([0.0275 * np.sin(ring), 0.0275 * np.cos(ring), np.full(72, 0.0008)], axis=1), 8, axis=0)
    verts = grown + (ruffle[0] - grown) * np.repeat(size, 8)[:, None]
    ruffle = (verts, ruffle[1], vertex_normals(verts, ruffle[1]) * np.sign((vertex_normals(verts, ruffle[1]) * (verts - grown)).sum()))
    return {"parts": [piece(shape, "dokuma_1", "head", place, (x, y, z, 0.022)), piece(ruffle, "ponpon", "head", place, (verts[:, 0], verts[:, 1], verts[:, 2], 0.027)),
                      bobble(0.0090, Place(place.out((0, 0, 0.0665)), place.axes))],
            "hat": {"at": place.out((0, 0, -0.008)), "way": place.axes[:, 2], "radius": 0.0270}, "ears": (0, 6, 0.0015)}


def chef_hat():
    place = Place(HAT + (0, -0.001, 0.0000), make_turn(6, -6))
    lobes = Shape(Ellipsoid((0, 0, 0.0480), (0.031, 0.031, 0.0165)))
    for i in range(9):
        a = i * 2 * math.pi / 9 + 0.2
        lobes.add(Ellipsoid((0.0245 * math.sin(a), 0.0245 * math.cos(a), 0.0460 + 0.0016 * math.sin(i * 2.4)), (0.0172, 0.0172, 0.0150)), 0.0045)

    def field(x, y, z):
        r, a = np.hypot(x, y), np.arctan2(x, y)
        # Kasnağın üstünde kumaş plilenir.
        skirt = smax(r - 0.0268 - 0.0012 * np.cos(a * 18) * smoothstep(0.022, 0.034, z) - 0.10 * np.maximum(z - 0.026, 0), np.abs(z - 0.022) - 0.026, 0.002)
        cuff = puck(x, y, z, 0.0282, -0.018, 0.0225, 0.0022)
        return smin(smin(skirt, lobes(x, y, z), 0.006), cuff, 0.0012)
    shape = formed(field, (-0.045, -0.045, -0.020), (0.045, 0.045, 0.068), 0.0011, 4600, lambda x, y, z: z + 0.014)
    x, y, z = shape[0].T
    return {"parts": [piece(shape, "dokuma_1", "head", place, (x, y, z, 0.030), shade=crowding(field, shape[0], shape[2]))],
            "hat": {"at": place.out((0, 0, -0.008)), "way": place.axes[:, 2], "radius": 0.0282}, "ears": (0, 14, 0.003)}


def sailor_hat():
    place = Place(HAT + (0, 0.000, 0.0012), make_turn(4, 9))

    def crown(x, y, z):
        r, a = np.hypot(x, y), np.arctan2(x, y)
        d = puck(x, y, z - 0.10 * y * 0, 0.0365 + 0.0005 * np.cos(a * 24), 0.0105, 0.0225, 0.0058)
        return smax(d, z - 0.0225 + 0.0022 * np.exp(-(r / 0.020) ** 2), 0.002)
    top = formed(crown, (-0.040, -0.040, 0.006), (0.040, 0.040, 0.026), 0.0010, 2200)
    band = formed(lambda x, y, z: puck(x, y, z, 0.0280, -0.016, 0.0120, 0.0015), (-0.031, -0.031, -0.018), (0.031, 0.031, 0.014), 0.0010, 1200, lambda x, y, z: z + 0.012)
    # Alnın ortasında küçük çapa
    anchor = Shape(Cone((0, 0.0296, 0.0008), (0, 0.0296, 0.0100), 0.0007, 0.0007)).add(Cone((-0.0020, 0.0296, 0.0084), (0.0020, 0.0296, 0.0084), 0.0006, 0.0006))
    anchor.chain([(0.0040 * math.sin(a), 0.0296, 0.0046 - 0.0040 * math.cos(a)) for a in np.linspace(-1.35, 1.35, 9)], [0.0006] * 9, 0.0002)
    anchor.chain([(0.0011 * math.sin(a), 0.0296, 0.0110 + 0.0011 * math.cos(a)) for a in np.linspace(0, 2 * math.pi, 9)], [0.00045] * 9, 0.0)
    badge = formed(anchor, (-0.006, 0.0275, -0.001), (0.006, 0.0320, 0.014), 0.0003, 700)
    # Arkadan sarkan iki kurdele
    tails = []
    for side in (-1, 1):
        path = np.array(shapes.curve([(side * 0.003, -0.0285, 0.004), (side * 0.007, -0.034, -0.006), (side * 0.011, -0.037, -0.022), (side * 0.016, -0.045, -0.036)], 5))
        ribbon = Shape().chain(path, np.linspace(0.0034, 0.0042, len(path)), 0.0)
        outs = unit(np.array((side * 0.15, -1.0, 0.25)))

        def flat(x, y, z, ribbon=ribbon, path=path, outs=outs):
            at = np.stack([x, y, z], axis=-1)
            height = np.interp(z, path[::-1, 2], path[::-1] @ outs)
            return smax(ribbon(x, y, z), np.abs(at @ outs - height) - 0.0006, 0.0005)
        tails.append(piece(formed(flat, path.min(axis=0) - 0.007, path.max(axis=0) + 0.007, 0.0007, 420), "dokuma_2", "head", place, (0.0, 1.0, 0.0, 1.0)))
    x, y, z = top[0].T
    return {"parts": [piece(top, "dokuma_1", "head", place, (x, y, z, 0.035), shade=smoothstep(0.013, 0.0105, z) * 0.6),
                      piece(band, "dokuma_2", "head", place, (band[0][:, 0], band[0][:, 1], band[0][:, 2], 0.028)), piece(badge, "altin", "head", place), *tails],
            "hat": {"at": place.out((0, 0, -0.008)), "way": place.axes[:, 2], "radius": 0.0278}, "ears": (0, 18, 0.003)}


def crown():
    place = Place(HAT + (0, 0.001, 0.0012), make_turn(5, -7))
    peaks = 6

    def rim(x, y):
        a = np.arctan2(x, y) * peaks / (2 * math.pi)
        tooth = 1.0 - 2.0 * np.abs(a - np.round(a))
        return 0.0100 + 0.0150 * tooth ** 1.25

    def field(x, y, z):
        r = np.hypot(x, y)
        wall = np.abs(r - 0.0262 - 0.16 * z) - 0.0011
        ring = np.hypot(r - 0.0268, z - 0.0005) - 0.0021
        ring = smin(ring, np.hypot(r - 0.0282, z - 0.0098) - 0.0009, 0.0006)
        return smin(smax(smax(wall, (z - rim(x, y)) * 0.55, 0.0012), -0.004 - z, 0.001), ring, 0.0010)
    gold = formed(field, (-0.034, -0.034, -0.006), (0.034, 0.034, 0.028), 0.0007, 4200)
    parts = [piece(gold, "altin", "head", place)]
    beads, gems = [], {"yakut": [], "safir": []}
    for i in range(peaks):
        a = i * 2 * math.pi / peaks
        way = np.array((math.sin(a), math.cos(a), 0))
        beads.append(piece(ball(way * 0.0302 + (0, 0, 0.0262), (0.0027,) * 3, 6), "altin", "head", place))
        a += math.pi / peaks * 0
        axes = np.stack([(math.cos(a), -math.sin(a), 0), (0, 0, 1), way], axis=1)
        gems[("yakut", "safir")[i % 2]].append(piece(ball(way * 0.0282 + (0, 0, 0.0052), (0.0030, 0.0030, 0.0017), 7, axes), ("yakut", "safir")[i % 2], "head", place))
    velvet = Ellipsoid((0, 0, 0.0), (0.0252, 0.0252, 0.0170))
    inside = formed(velvet, (-0.027, -0.027, -0.004), (0.027, 0.027, 0.019), 0.0012, 500)
    parts += [join(beads), join(gems["yakut"]), join(gems["safir"]), piece(inside, "dokuma_1", "head", place, (0.0, 1.0, 0.0, 1.0))]
    return {"parts": parts, "hat": {"at": place.out((0, 0, -0.008)), "way": place.axes[:, 2], "radius": 0.0270}, "ears": (0, 8, 0.002)}


def fedora():
    place = Place(HAT + (0, 0.001, 0.0022), make_turn(3, 7))

    def field(x, y, z):
        lift = np.clip(z / 0.034, 0, 1)
        a, b = 0.0282 - 0.0040 * lift, 0.0330 - 0.0050 * lift
        side = (np.hypot(x / a, y / b) - 1.0) * a
        top = z - 0.0345 + 0.0075 * np.exp(-(x / 0.0085) ** 2) * smoothstep(-0.030, 0.0, y + 0.012) + 0.10 * np.maximum(-y, 0)
        total = smax(side, top, 0.0085)
        for s in (-1, 1):
            total = smax(total, -Ellipsoid((s * 0.0265, 0.0190, 0.0300), (0.0085, 0.0150, 0.0130))(x, y, z), 0.007)
        r = np.hypot(x / 0.0450, y / 0.0530)
        level = 0.0006 + 0.0062 * (np.abs(x) / 0.0450) ** 2.4 - 0.0070 * (np.maximum(y, 0) / 0.053) ** 2 + 0.0055 * (np.maximum(-y, 0) / 0.053) ** 2
        brim = smax(np.abs(z - level) * 0.95 - 0.0011, (r - 1.0) * 0.0450, 0.0014)
        return smax(smin(total, brim, 0.0045), -0.008 - z, 0.001)
    shape = formed(field, (-0.052, -0.060, -0.011), (0.052, 0.060, 0.038), 0.0010, 5200, lambda x, y, z: z + 0.0085)
    x, y, z = shape[0].T
    turn = np.arange(48) * math.pi / 24
    band = hoop(np.stack([0.0284 * np.sin(turn), 0.0333 * np.cos(turn), np.full(48, 0.0078)], axis=1),
                np.stack([np.sin(turn) / 0.0284, np.cos(turn) / 0.0333, np.full(48, 4.0)], axis=1), oval(0.0011, 0.0046, 4, 10))
    side = Place(place.out((-0.0290, -0.002, 0.0080)), place.axes @ np.stack([(0, 1, 0), (-1, 0, 0), (0, 0, 1)], axis=1))
    return {"parts": [piece(shape, "dokuma_1", "head", place, (x, y, z, 0.040), shade=crowding(field, shape[0], shape[2]) * 0.8),
                      piece(band, "dokuma_2", "head", place, (band[0][:, 0], band[0][:, 1], band[0][:, 2], 0.03)),
                      piece(bow(0.42), "dokuma_2", "head", side, (0.0, 1.0, 0.0, 1.0))],
            "hat": {"at": place.out((0, 0, -0.008)), "way": place.axes[:, 2], "radius": 0.0290}, "ears": (6, 30, 0.004)}


def flower_crown():
    """Çiçek tacı: alnın üstünden geçer, kulakların arkasında kapanır."""
    up, center = unit((0, -0.215, 1.0)), np.array((0, 0.186, 0.2823))
    right, ahead = np.array((1.0, 0, 0)), unit(np.cross(up, (1.0, 0, 0)))
    count = 64
    turn = np.arange(count) * 2 * math.pi / count
    ways = np.outer(np.sin(turn), right) + np.outer(np.cos(turn), ahead)

    def scalp(x, y, z):
        return smin(GROUPS["head"](x, y, z), np.minimum(*[GROUPS[f"ear_{tag}"](x, y, z) for tag in SIDES]), 0.009)

    def ring(lift):
        far = np.full(count, 0.045)
        for _ in range(50):
            far += (lift - scalp(*(center + ways * far[:, None]).T)) * 0.6
        return center + ways * far[:, None]
    path = ring(0.0038)
    vine = piece(hoop(path + up * (0.0007 * np.sin(turn * 9))[:, None], ways, oval(0.0016, 0.0016, 2, 6)), "yaprak", "head")
    petals = {"cicek_beyaz": [], "cicek_pembe": [], "cicek_sari": [], "cicek_mor": []}
    hearts, leaves = [], []
    rng = np.random.default_rng(5)

    def facing(i, tilt):
        out = unit(ways[i] + up * tilt)
        side = unit(np.cross(up, out))
        return np.stack([side, np.cross(out, side), out], axis=1)
    layout = [(0, "cicek_pembe", 0.0116), (4, "cicek_beyaz", 0.0098), (-4, "cicek_sari", 0.0094), (8, "cicek_mor", 0.0102), (-8, "cicek_beyaz", 0.0104),
              (12, "cicek_sari", 0.0088), (-12, "cicek_pembe", 0.0092), (16, "cicek_pembe", 0.0082), (-16, "cicek_mor", 0.0084),
              (25, "cicek_beyaz", 0.0084), (-25, "cicek_sari", 0.0080), (29, "cicek_mor", 0.0090), (-29, "cicek_beyaz", 0.0088), (32, "cicek_pembe", 0.0098)]
    for i, kind, size in layout:
        place = Place(path[i % count] + ways[i % count] * 0.0030, facing(i % count, 0.35))
        blades = 5 if kind != "cicek_beyaz" else 7
        for k in range(blades):
            a = k * 2 * math.pi / blades + i
            axis = np.array((math.cos(a), math.sin(a), 0.0))
            axes = np.stack([axis, np.cross((0, 0, 1), axis), (0, 0, 1)], axis=1) @ make_turn(0, -16)
            wide = 0.40 if blades == 5 else 0.27
            petals[kind].append(piece(ball(axis * size * 0.58 + (0, 0, 0.0008), (size * 0.52, size * wide, 0.0013), 4, axes), kind, "head", place))
        hearts.append(piece(ball((0, 0, 0.0016), (size * 0.27, size * 0.27, size * 0.20), 5), "cicek_orta", "head", place))
    for i in range(0, count, 2):
        if i % 6 == 0 and not 18 < i < 46:
            continue
        place = Place(path[i], facing(i, 0.2))
        side = 1 if (i // 2) % 2 else -1
        a = rng.uniform(-0.4, 0.4) + (0.0 if side > 0 else math.pi)
        axis = unit(np.array((math.cos(a), math.sin(a) + 0.35, 0.25)))
        axes = np.stack([axis, unit(np.cross((0, 0, 1), axis)), np.cross(axis, unit(np.cross((0, 0, 1), axis)))], axis=1)
        leaves.append(piece(ball(axis * 0.0055, (0.0058, 0.0027, 0.0009), 4, axes), "yaprak_acik" if i % 4 else "yaprak", "head", place))
    parts = [vine] + [join(made) for made in petals.values()] + [join(hearts)]
    parts += [join([leaf for leaf in leaves if leaf["material"] == name]) for name in ("yaprak", "yaprak_acik")]
    return {"parts": parts}


# --- Boyunluklar ---

NECK, NECK_WAY, THROAT = np.array((0, 0.127, 0.196)), unit((0, 0.066, 0.056)), unit((0, 0.056, -0.066))


class NeckRing:
    """Boynu saran kapalı yol. Açı 0 gırtlakta, artan açı kedinin sağına döner."""

    def __init__(self, lift, slide=0.0, count=72, tilt=0.0):
        """lift deriden, slide boyun boyunca (başa doğru) uzaklık; tilt gırtlak tarafını göğse sarkıtır."""
        self.turn = np.arange(count) * 2 * math.pi / count
        way = unit(NECK_WAY + THROAT * tilt)
        down = unit(np.cross(way, np.cross(THROAT, way)))
        self.outs = np.outer(np.sin(self.turn), (1.0, 0, 0)) + np.outer(np.cos(self.turn), down)
        self.center, self.way = NECK + NECK_WAY * slide, way
        far = np.full(count, 0.040)
        for _ in range(60):
            far += (lift - body(*(self.center + self.outs * far[:, None]).T)) * 0.6
        self.path = self.center + self.outs * far[:, None]

    def at(self, angle):
        """Yolun o açıdaki noktası ve dışa bakan eksenleri (sağ, yukarı, dışa)."""
        i = int(round(angle / (2 * math.pi) * len(self.turn))) % len(self.turn)
        out = unit(gradient(body, self.path[i][None]))[0]
        up = unit(self.way - out * (self.way @ out))
        return self.path[i], np.stack([np.cross(up, out), up, out], axis=1)

    def around(self, verts):
        """Kumaş düzeni: çevredeki yön."""
        q = verts - self.center
        return q @ np.array((1.0, 0, 0)), q @ np.cross((1.0, 0, 0), self.way)


def neck_band(ring, outline, material):
    """Boynu saran kuşak; derinin paylarını aldığı için boyunla birlikte kıvrılır."""
    shape = hoop(ring.path, ring.outs, outline)
    sides = len(outline)
    weights = np.repeat(bone_weights(ring.path), sides, axis=0)
    s, c = ring.around(shape[0])
    across = np.tile(np.asarray(outline)[:, 1], len(ring.path))
    return piece(shape, material, weights, chart=(s, c, across, 0.045), edge=0.01)


NECK_PRESS = {"at": NECK, "way": NECK_WAY, "half": 0.0055, "fur": 0.32, "bib": (0, 0)}


def collar():
    """Çıngıraklı tasma; rengi oyunda değişir."""
    ring = NeckRing(0.0042)
    parts = [neck_band(ring, oval(0.0017, 0.0056, 4, 12), "renkli_mat")]
    for slide in (-0.0040, 0.0040):
        # Kenar dikişi
        path = ring.path + ring.outs * 0.0016 + ring.way * slide
        parts.append(piece(hoop(path, ring.outs, oval(0.0005, 0.0005, 2, 5)), "dikis", np.repeat(bone_weights(ring.path), 5, axis=0)))
    point, axes = ring.at(0.0)
    hold = at_point(point)
    parts.append(piece(formed(Shape().chain([(0.0036 * math.sin(a), 0, 0.0036 * math.cos(a)) for a in np.linspace(0, 2 * math.pi, 17)], [0.0008] * 17, 0.0),
                              (-0.006, -0.002, -0.006), (0.006, 0.002, 0.006), 0.0004, 380), "altin", hold,
                       Place(point + axes @ (0, -0.0050, 0.0030), axes)))
    bell = Place(point + axes @ (0, -0.0155, 0.0050), axes)

    def shell(x, y, z):
        r = np.sqrt(x * x + y * y + z * z)
        total = smin(r - 0.0098, np.hypot(r - 0.0100, y) - 0.0009, 0.0008)
        slit = box(x, y + 0.0070, z, (0.0085, 0.0046, 0.0009), 0.0006)
        for side in (-1, 1):
            slit = np.minimum(slit, np.sqrt((x - side * 0.0072) ** 2 + (y + 0.0034) ** 2 + (z * 0.0) ** 2) - 0.0013)
        return smax(total, -slit, 0.0006)
    parts.append(piece(formed(shell, (-0.012,) * 3, (0.012,) * 3, 0.0005, 1500), "altin", hold, bell))
    parts.append(piece(ball((0, 0, 0), (0.0085,) * 3, 7), "karanlik", hold, bell))
    # Yandaki metal toka
    point, axes = ring.at(math.radians(105))
    frame = [(0.0052 * math.copysign(abs(math.cos(a)) ** 0.5, math.cos(a)), 0.0070 * math.copysign(abs(math.sin(a)) ** 0.5, math.sin(a)), 0) for a in np.linspace(0, 2 * math.pi, 25)]
    buckle = Shape().chain(frame, [0.0009] * 25, 0.0).add(Cone((-0.0050, 0, 0.0004), (0.0055, 0, 0.0008), 0.0006, 0.0006), 0.0005)
    parts.append(piece(formed(buckle, (-0.008, -0.009, -0.002), (0.008, 0.009, 0.003), 0.0005, 700), "altin", at_point(point), Place(point + axes[:, 2] * 0.0022, axes)))
    return {"parts": parts, "neck": NECK_PRESS}


def bow_tie():
    ring = NeckRing(0.0040)
    point, axes = ring.at(0.0)
    lean = np.stack([axes[:, 0], axes[:, 2], axes[:, 1]], axis=1) * (-1, 1, 1)
    place = Place(point + axes[:, 2] * 0.0070, lean * (-1, 1, 1) if np.linalg.det(lean) < 0 else lean)
    shape = bow(1.12)
    x, _, z = shape[0].T
    return {"parts": [neck_band(ring, oval(0.0014, 0.0042, 4, 10), "dokuma_1"),
                      piece(shape, "dokuma_1", at_point(point), place, (x, 1.0, z, 1.0), shade=smoothstep(0.012, 0.004, np.abs(x)) * 0.5)],
            "neck": NECK_PRESS}


def on_neck(points):
    """Boyunluğa göre yer: (boyun boyunca göğse doğru, gırtlak yönünde)."""
    q = np.stack(points, axis=-1) - NECK
    return -(q @ NECK_WAY), q @ THROAT


def soft_body(x, y, z):
    """Üstüne kumaş serilen beden: patisiz, ince ayrıntısız."""
    total = GROUPS["torso"](x, y, z)
    for tag in SIDES:
        total = smin(total, GROUPS[f"front_{tag}"](x, y, z), 0.034)
    return total


BANDANA = 0.070


def bandana_zone(x, y, z):
    """Göğse inen üçgenin içi; artı değer içeridir."""
    down, front = on_neck((x, y, z))
    slope = np.minimum((BANDANA - down) * 0.60 - np.abs(x) * 0.86, down + 0.0075)
    return np.where(front > 0.004, slope, np.minimum(slope, front - 0.004))


def bandana():
    ring = NeckRing(0.0070)

    def field(x, y, z):
        d, down = soft_body(x, y, z), on_neck((x, y, z))[0]
        # Kumaş ucuna doğru göğüsten hafifçe ayrılır, ortasında ince kıvrımlar olur.
        lift = 0.0085 + 0.0016 * np.sin(down * 210 + 0.6 * np.cos(x * 70)) * smoothstep(0.060, 0.0, down) + 0.003 * smoothstep(0.02, 0.07, down)
        sheet = np.abs(d - lift) - 0.0010
        return smax(sheet, -bandana_zone(x, y, z), 0.0010)
    shape = formed(field, (-0.058, 0.060, 0.078), (0.058, 0.165, 0.215), 0.0010, 2600)
    x, y, z = shape[0].T
    down = on_neck((x, y, z))[0]
    parts = [piece(shape, "dokuma_1", bone_weights, chart=(x, 1.0, down, 1.0), edge=np.where(down < 0.001, 0.02, bandana_zone(x, y, z)))]
    # Boyna dolanan kıvrık kısım ve ensedeki düğüm
    twist = hoop(ring.path, ring.outs, oval(0.0034, 0.0074, 2.4, 12))
    wave = 1.0 + 0.16 * np.sin(np.repeat(ring.turn, 12) * 7 + np.tile(np.arange(12), len(ring.path)) * 0.9)
    base = np.repeat(ring.path, 12, axis=0)
    verts = base + (twist[0] - base) * wave[:, None]
    s, c = ring.around(verts)
    parts.append(piece((verts, twist[1], twist[2]), "dokuma_1", np.repeat(bone_weights(ring.path), 12, axis=0), chart=(s, c, (verts - NECK) @ NECK_WAY, 0.045), edge=0.02))
    point, axes = ring.at(math.pi)
    knot = Shape(Ellipsoid((0, 0, 0.0030), (0.0075, 0.0065, 0.0055)))
    for side in (-1, 1):
        ear = Shape(Cone((side * 0.004, -0.002, 0.003), (side * 0.021, -0.0135, 0.004), 0.0035, 0.0062))
        knot.add(ear, 0.002)

    def tied(x, y, z):
        return smax(knot(x, y, z), np.where(np.abs(x) > 0.007, np.abs(z - 0.0035) - 0.0014, -1.0), 0.002)
    shape = formed(tied, (-0.032, -0.024, -0.005), (0.032, 0.010, 0.012), 0.0008, 900)
    parts.append(piece(shape, "dokuma_1", at_point(point), Place(point + axes[:, 2] * 0.001, axes), (shape[0][:, 0], 1.0, shape[0][:, 1], 1.0)))
    return {"parts": parts, "neck": {**NECK_PRESS, "half": 0.0070, "bib": (1, 0)}}


SCARF_ENDS = (((0.006, 0.112), 0.13, 0.076), ((-0.012, 0.108), -0.10, 0.060))


def scarf_strip(x, y, z, which):
    """Atkının göğse inen ucu: (içeride artı uzaklık, uç boyunca yer, enine yer)."""
    (start, _), slant, size = SCARF_ENDS[which]
    down, front = on_neck((x, y, z))
    across = x - start - slant * down
    zone = np.minimum(np.minimum(0.0105 - np.abs(across), size - down), down + 0.004)
    return np.where(front > 0.004, zone, np.minimum(zone, front - 0.004)), down, across


def scarf():
    parts = []
    sides = 14
    # Boyna bir buçuk tur dolanan kalın halka; iki kat birbirine yaslanır.
    for slide, lift, tilt in ((-0.0060, 0.0070, 0.10), (0.0070, 0.0066, -0.04)):
        ring = NeckRing(lift, slide, tilt=tilt)
        shape = hoop(ring.path, ring.outs, oval(0.0082, 0.0104, 2.2, sides))
        angle = np.tile(np.arange(sides) * 2 * math.pi / sides, len(ring.path))
        length = np.repeat(np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(ring.path, axis=0), axis=1))]), sides)
        length = length * round(length[-1] / 0.0496) * 0.0496 / (length[-1] + 0.004)
        # Yolun kapandığı yerde ilmek sayacı başa dönmesin diye son halka ayrı köşelerle yazılır.
        verts = np.concatenate([shape[0], shape[0][:sides]])
        normals = np.concatenate([shape[2], shape[2][:sides]])
        faces = shape[1].copy()
        last = faces.max(axis=1) >= len(shape[0]) - sides
        wrap = last & (faces.min(axis=1) < sides)
        faces[wrap] = np.where(faces[wrap] < sides, faces[wrap] + len(shape[0]), faces[wrap])
        full = np.concatenate([length, np.full(sides, length[-1] * len(ring.path) / (len(ring.path) - 1))])
        turn = np.concatenate([angle, angle[:sides]])
        weights = np.repeat(bone_weights(ring.path), sides, axis=0)
        parts.append(piece((verts, faces, normals), "dokuma_1", np.concatenate([weights, weights[:sides]]),
                           chart=(np.sin(turn), np.cos(turn), full, 0.0098), shade=np.maximum(0, -np.cos(turn)) * 0.8))
    for which in (0, 1):
        def field(x, y, z, which=which):
            zone, down, across = scarf_strip(x, y, z, which)
            lift = (0.0128 if which == 0 else 0.0098) + 0.0012 * np.sin(down * 120 + which)
            sheet = np.abs(soft_body(x, y, z) - lift) - 0.0023 * np.clip(1.15 - (across / 0.0105) ** 4, 0.3, 1)
            return smax(sheet, -zone, 0.0022)
        shape = formed(field, (-0.045, 0.040, 0.070), (0.045, 0.170, 0.215), 0.0010, 1300)
        zone, down, across = scarf_strip(*shape[0].T, which)
        parts.append(piece(shape, "dokuma_1", bone_weights, chart=(across, 1.0, down, 1.0)))
        # Püsküller
        size, start, slant = SCARF_ENDS[which][2], SCARF_ENDS[which][0][0], SCARF_ENDS[which][1]
        for k in range(6):
            side = -0.0085 + k * 0.0034
            line = []
            for step in range(6):
                down = size - 0.002 + step * 0.0030
                x = start + slant * down + side * (1 + 0.04 * step) + 0.0008 * math.sin(k * 2.1 + step)
                point = NECK - NECK_WAY * down + np.array((x, 0, 0))
                far = 0.05
                for _ in range(40):
                    far += ((0.0128 if which == 0 else 0.0098) - soft_body(*(point + THROAT * far))) * 0.6
                line.append(point + THROAT * far)
            parts.append(piece(rope(np.array(line), np.array((1.0, 1.25, 1.2, 1.1, 1.0, 0.7)) * 0.0013, 6), "dokuma_1", bone_weights, chart=(0.0, 1.0, size, 1.0)))
    return {"parts": [join(parts)], "neck": {"at": NECK, "way": NECK_WAY, "half": 0.0180, "fur": 0.12, "bib": (0, 1)}}


def pearls():
    ring = NeckRing(0.0068, -0.006, 360, tilt=0.28)
    lengths = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(ring.path, axis=0), axis=1))])
    total = lengths[-1] + np.linalg.norm(ring.path[0] - ring.path[-1])
    count = int(total / 0.0092)
    beads = []
    for k in range(count):
        i = int(np.searchsorted(lengths, k * total / count))
        i = min(i, 359)
        # Öne doğru irileşen inciler
        size = 0.0040 + 0.0009 * max(0.0, math.cos(ring.turn[i]))
        beads.append(piece(ball(ring.path[i], (size,) * 3, 7), "inci", at_point(ring.path[i])))
    point, axes = ring.at(0.0)
    drop = Shape(Ellipsoid((0, -0.0135, 0.001), (0.0056, 0.0062, 0.0056))).add(Cone((0, -0.0125, 0.001), (0, -0.0060, 0.0005), 0.0042, 0.0010), 0.002)
    parts = [join(beads), piece(formed(drop, (-0.008, -0.022, -0.007), (0.008, -0.003, 0.009), 0.0007, 420), "inci", at_point(point), Place(point, axes)),
             piece(ball(point + axes @ (0, -0.0066, 0.0006), (0.0026, 0.0018, 0.0026), 6, axes), "altin", at_point(point))]
    return {"parts": parts, "neck": {"at": ring.center, "way": ring.way, "half": 0.0035, "fur": 0.45, "bib": (0, 0)}}


# --- Gözlükler ---

def glasses(outline, frame, glass, thick=0.0013, deep=1.0, height=0.0):
    """outline: camın (x, y) köşeleri, göz merkezine göre, x dışa doğru (sağ cam)."""
    parts, corners, inner = [], {}, {}
    outline = np.asarray(outline, float)
    for tag, side in SIDES.items():
        eye = EYES[tag]
        ahead = unit(mix(eye.front, np.array((0, 1.0, 0)), 0.25))
        out = unit(np.cross(ahead, (0, 0, 1))) * side
        up = unit(np.cross(out, ahead) * side)
        # Cam üstten hafifçe öne yatar; yanağa değil buruna yaslanır.
        ahead = unit(ahead - up * 0.06)
        up = unit(up - ahead * (up @ ahead))
        middle = eye.center + ahead * 0.0282 + up * height
        rim = middle + outline[:, :1] * out + outline[:, 1:] * up
        outs = unit(outline[:, :1] * out + outline[:, 1:] * up)
        parts.append(piece(hoop(rim, outs, oval(thick, thick * deep, 3 if deep > 1 else 2, 10)), frame, "head"))
        fan = np.concatenate([rim, [middle]])
        count = len(rim)
        faces = np.array([(i, (i + 1) % count, count) for i in range(count)])
        bulge = fan + ahead * 0.0008
        if np.cross(bulge[faces[0, 1]] - bulge[faces[0, 0]], bulge[faces[0, 2]] - bulge[faces[0, 0]]) @ ahead < 0:
            faces = faces[:, ::-1]
        # Camın normali kenarlara doğru açılır; ışığı bombeli cam gibi yansıtır.
        normals = unit(ahead + np.concatenate([(rim - middle) * 9.0, [[0, 0, 0]]]))
        parts.append(piece((bulge, faces, normals), glass, "head"))
        corners[side] = rim[outline[:, 0].argmax()]
        inner[side] = rim[(outline[:, 0] * -1 + outline[:, 1] * 0.5).argmax()]
        # Sap kulağın dibine uzanır.
        ear = joint(f"ear_{tag}")
        path = np.array(shapes.curve([corners[side], corners[side] + ahead * -0.004 + out * 0.0016,
                                      (side * 0.0680, 0.212, corners[side][2] + 0.006), (side * 0.0675, 0.190, ear[2] - 0.022), (side * 0.0600, 0.168, ear[2] - 0.024)], 6))
        parts.append(piece(rope(path, np.full(len(path), thick * 0.85), 8, max(1.0, deep * 0.8)), frame, "head"))
    bridge = np.array(shapes.curve([inner[-1.0], (0, max(inner[1.0][1], inner[-1.0][1]) + 0.0012, (inner[1.0][2] + inner[-1.0][2]) / 2 + 0.0022), inner[1.0]], 8))
    parts.append(piece(rope(bridge, np.full(len(bridge), thick), 8), frame, "head"))
    frames, lenses = [part for part in parts if part["material"] == frame], [part for part in parts if part["material"] == glass]
    return {"parts": [join(frames), join(lenses)]}


def round_glasses():
    turn = np.arange(44) * 2 * math.pi / 44
    return glasses(np.stack([0.0218 * np.cos(turn), 0.0218 * np.sin(turn)], axis=1), "altin", "gozluk_cam", 0.00125)


def sunglasses():
    turn = np.arange(56) * 2 * math.pi / 56
    c, s = np.cos(turn), np.sin(turn)
    size = (np.abs(c) ** 3.4 + np.abs(s) ** 3.4) ** (-1 / 3.4)
    x, y = c * size, s * size
    # Üstü geniş, altı dar; dış köşesi hafifçe kalkık.
    line = np.stack([0.0208 * x * (1.0 + 0.11 * y), 0.0168 * y + 0.0016 * x * (y > 0) * np.abs(y)], axis=1)
    return glasses(line, "plastik_siyah", "gunes_cami", 0.0019, 1.35, 0.0005)


def heart_glasses():
    t = np.linspace(0, 2 * math.pi, 57)[:-1] + 0.02
    x, y = 16 * np.sin(t) ** 3, 13 * np.cos(t) - 5 * np.cos(2 * t) - 2 * np.cos(3 * t) - np.cos(4 * t)
    return glasses(np.stack([x * 0.00142, y * 0.00136 + 0.0022], axis=1), "plastik_kirmizi", "pembe_cam", 0.0017, 1.3)


# --- Kıyafetler ---

def dressed(x, y, z):
    """Kıyafetin oturduğu beden: koltuk altları ve kasıklar gövdeden dolgun."""
    total = GROUPS["torso"](x, y, z)
    for tag in SIDES:
        total = smin(total, GROUPS[f"front_{tag}"](x, y, z), 0.030)
        total = smin(total, GROUPS[f"back_{tag}"](x, y, z), 0.036)
    return total


class Cut:
    """Kıyafetin bedeni örttüğü yer: kenara uzaklık, içeride artı. Aynı sayılarla oyunda alttaki tüy gizlenir."""

    def __init__(self, *planes, hole=0.0, vee=0.0, fur=0.0):
        """planes: (nokta, içeri bakan yön). hole: kol evinin yarıçapı, vee: V yakanın dibinin yüksekliği."""
        self.planes = [(np.asarray(at, float), unit(way)) for at, way in planes]
        self.hole, self.vee, self.fur = hole, vee, fur

    def __call__(self, x, y, z):
        total = np.minimum.reduce([(x - at[0]) * way[0] + (y - at[1]) * way[1] + (z - at[2]) * way[2] for at, way in self.planes])
        if self.hole:
            total = np.minimum(total, np.sqrt((np.abs(x) - 0.056) ** 2 + (y - 0.086) ** 2 + np.maximum(z - 0.108, 0) ** 2) - self.hole)
        if self.vee:
            # Yalnızca boynun önünde
            front = (y - NECK[1]) * THROAT[1] + (z - NECK[2]) * THROAT[2]
            total = np.minimum(total, np.where(front > 0, np.abs(x) * 0.86 - np.minimum(z - self.vee, 0.045) * 0.51, 1.0))
        return total

    def props(self):
        return {"planes": [gl(way).tolist() + [float(-(at @ way))] for at, way in self.planes], "hole": self.hole, "vee": self.vee, "fur": self.fur}


NECKLINE = ((0, 0.1135, 0.1845), -NECK_WAY)


def waist(y, slant=0.25):
    return (0, y, 0.150), (0, 1.0, slant)


def cuffs(z):
    return (0, 0, z), (0, 0, 1.0)


def cloth_shares(points):
    """Kumaşın kemik payları gövdeninkinden yumuşaktır; kolun ağzı pati bükülünce onunla dönmez."""
    weights = bone_weights(points, soft=0.011)
    for tag in SIDES:
        fore, paw = BONES.index(f"fore_{tag}"), BONES.index(f"paw_{tag}")
        weights[:, fore] += weights[:, paw]
        weights[:, paw] = 0.0
    return weights


def body_chart(points, cut, sleeve):
    """Kazağın ilmek düzeni: gövdede yakadan eteğe, kolda bilekten omza."""
    x, y, z = points.T
    if sleeve:
        side = np.sign(x)
        middle = np.interp(z, [0.034, 0.096, 0.146], [0.094, 0.080, 0.086])
        return x - side * 0.0405, y - middle, 1.0 + z, np.full(len(x), 0.0255)
    (neck, down), (hem, ahead) = cut.planes[0], cut.planes[1]
    a, b = np.maximum((points - neck) @ down, 0), np.maximum((points - hem) @ ahead, 0)
    row = mix(a, 0.165 - b, smoothstep(0.35, 0.85, a / np.maximum(a + b, 1e-6)))
    # Çevrenin ekseni sırttan boyna doğru yükselir.
    axis = 0.150 + 0.62 * np.maximum(y - 0.045, 0)
    return x, z - axis, row, np.full(len(x), 0.0610)


def garment(cut, gap, roll, count, extra=None, puff=0.0, split=True, material="dokuma_1"):
    """Bedeni saran kumaş. gap deriden uzaklığı, roll kıvrık kenarın kalınlığı (0 düz kenar), puff kenarın gerisindeki bolluk."""
    def over(x, y, z, inside):
        wide = gap(x, y, z, inside) if callable(gap) else gap
        return dressed(x, y, z) - wide - puff * smoothstep(0.009, 0.026, inside)

    def field(x, y, z):
        inside = cut(x, y, z)
        d = over(x, y, z, inside)
        if roll:
            total = smin(smax(d, 0.0010 - inside, 0.0015), np.hypot(d + roll * 0.35, inside - roll) - roll, 0.0012)
        else:
            total = smax(d, 0.0004 - inside, 0.0045)
        return extra(x, y, z, total) if extra else total

    verts, faces, _ = formed(field, (-0.105, -0.150, 0.026), (0.105, 0.160, 0.268), 0.0011, count, lambda x, y, z: body(x, y, z) - 0.0012,
                             lambda v: 0.22 + 0.70 * smoothstep(0.010, 0.004, cut(*v.T)), mirror=True)
    parts = []
    share = shares(verts, 0.010)
    level = share["front_r"] + share["front_l"] - 0.5
    halves = [(False, *trim(verts, faces, -level)), (True, *trim(verts, faces, level))] if split else [(False, verts, faces)]
    for sleeve, points, triangles in halves:
        normals = unit(gradient(field, points, 6e-4))
        inside = cut(*points.T)
        # Kenarın iç yüzü karanlıktır; kumaş böyle ince görünür.
        hollow = 2.0 * smoothstep(-0.0016, -0.0040, over(*points.T, inside)) * (inside < 0.006)
        parts.append(piece((points, triangles, normals), material, cloth_shares, chart=body_chart(points, cut, sleeve),
                           edge=inside, shade=np.maximum(crowding(field, points, normals) * smoothstep(0.002, 0.014, inside), hollow)))
    return join(parts), field


def on_front(field, degrees):
    """Göğsün ortasında, önden aşağı doğru verilen açıdaki kumaş noktası ve eksenleri (sağ, yukarı, dışa)."""
    a = math.radians(degrees)
    way = np.array((0, math.cos(a), -math.sin(a)))
    center, far = np.array((0, 0.058, 0.142)), 0.05
    for _ in range(60):
        far -= field(*(center + way * far)) * 0.7
    point = center + way * far
    out = unit(gradient(field, point[None]))[0]
    right = np.array((1.0, 0, 0))
    return point, np.stack([right, np.cross(out, right), out], axis=1)


def buttons(field, angles, radius, material):
    made = []
    outline = [(0, 0.0004), (radius * 0.50, 0.0004), (radius * 0.72, 0.0014, 0.0004), (radius * 0.98, 0.0010, 0.0006), (radius, -0.0012)]
    for angle in angles:
        point, axes = on_front(field, angle)
        made.append(piece(turned(outline[::-1], 14), material, at_point(point, cloth_shares), Place(point + axes[:, 2] * 0.0006, axes)))
    return join(made)


def sweater():
    cut = Cut(NECKLINE, waist(-0.058), cuffs(0.047))
    cloth, _ = garment(cut, 0.0066, 0.0032, 7600, puff=0.0030)
    return {"parts": [cloth], "clothes": cut.props()}


def tee():
    cut = Cut(NECKLINE, waist(-0.052), cuffs(0.074))

    def loose(x, y, z, inside):
        return 0.0056 + 0.0030 * smoothstep(0.045, 0.0, inside) * smoothstep(0.075, 0.105, np.abs(z - 0.180) + 0.02)
    cloth, _ = garment(cut, loose, 0.0, 6600)
    return {"parts": [cloth], "clothes": cut.props()}


def raincoat():
    cut = Cut(NECKLINE, waist(-0.082, 0.62), cuffs(0.050))
    # Arkaya atılmış kapüşon: ensenin gerisinde sırta yaslanan yassı torba, ağzı enseye bakar.
    ring = NeckRing(0.0100, -0.0170, 48)
    collar_roll = Shape().chain(np.concatenate([ring.path, ring.path[:1]]), np.full(49, 0.0036), 0.0)
    lean = make_turn(-24)
    hood = Shape(Ellipsoid((0, 0.0600, 0.2262), (0.0440, 0.0350, 0.0165), lean)).add(Ellipsoid((0, 0.0330, 0.2170), (0.0200, 0.0200, 0.0110), make_turn(-10)), 0.018)
    hood.cut(Ellipsoid((0, 0.0830, 0.2440), (0.0385, 0.0270, 0.0100), make_turn(-34)), 0.004)

    def loose(x, y, z, inside):
        hem = (y + 0.082) * 0.85 + (z - 0.150) * 0.527
        strip = smoothstep(0.0095, 0.0075, np.abs(x)) * smoothstep(0.020, 0.035, y) * smoothstep(0.175, 0.150, z)
        return 0.0084 + 0.0110 * smoothstep(0.075, 0.0, hem) + 0.0022 * smoothstep(0.020, 0.0, z - 0.050) + 0.0012 * strip
    cloth, field = garment(cut, loose, 0.0, 9000, lambda x, y, z, total: smin(smin(total, hood(x, y, z), 0.005), collar_roll(x, y, z), 0.002))
    parts = [cloth, buttons(field, (4, 27, 50, 74), 0.0050, "dugme")]
    for low, high, tall in ((0.1085, 0.1310, 0.0010), (0.1300, 0.1375, 0.0021)):
        # Yan cep ve kapağı
        def pocket(x, y, z, low=low, high=high, tall=tall):
            lift = z + 0.12 * (y - 0.004)
            inside = box(y - 0.004, lift - (low + high) / 2, 0 * x, (0.0165 + 0.0014 * (tall > 0.0015), (high - low) / 2, 1.0), 0.0045)
            return smax(smax(field(x, y, z) - tall, inside, 0.0016), 0.04 - np.abs(x), 0.0)
        for side in SIDES.values():
            shape = formed(pocket, (0.040 if side > 0 else -0.105, -0.018, low - 0.008), (0.105 if side > 0 else -0.040, 0.027, high + 0.008), 0.0008, 420, lambda x, y, z: field(x, y, z) + 0.0006)
            parts.append(piece(shape, "dokuma_1", cloth_shares, chart=(shape[0][:, 1], 1.0, shape[0][:, 2], 1.0), edge=0.05))
    return {"parts": parts, "clothes": cut.props()}


def vest():
    cut = Cut(NECKLINE, waist(-0.050), cuffs(0.060), hole=0.0400, vee=0.1130)
    cloth, field = garment(cut, 0.0060, 0.0, 6400, split=False)
    return {"parts": [cloth, buttons(field, (42, 62, 82), 0.0040, "altin")], "clothes": cut.props()}


def cape():
    front = ((0, 0.092, 0.150), (0, -1.0, 0.62))
    rear = ((0, -0.143, 0.210), (0, 1.0, -0.12))
    bottom = ((0, 0, 0.1080), (0, 0.10, 1.0))
    cut = Cut(front, rear, bottom, fur=0.30)

    def under(x, y, z):
        """Kumaşın yaslandığı biçim: gövdenin en geniş yerinden aşağısı düz iner."""
        low = np.maximum(z, 0.158)
        total = GROUPS["torso"](x, y, low)
        for tag in SIDES:
            total = smin(total, GROUPS[f"front_{tag}"](x, y, low), 0.040)
            total = smin(total, GROUPS[f"back_{tag}"](x, y, low), 0.045)
        return total

    def lift(x, y, z):
        fall = smoothstep(0.205, 0.110, z)
        back = smoothstep(-0.060, -0.140, y)
        fold = np.sin(y * 2 * math.pi / 0.037 + 0.8) * fall * (1 - 0.6 * back) + 0.8 * np.cos(x * 2 * math.pi / 0.034) * back
        return 0.0125 + 0.0125 * fall + 0.0050 * back + 0.0040 * fold * smoothstep(0.0, 0.05, cut(x, y, z) * 0 + 0.05)

    def zone(x, y, z):
        a, b, c = ((x - at[0]) * way[0] + (y - at[1]) * way[1] + (z - at[2]) * way[2] for at, way in cut.planes)
        return -smax(smax(-a, -c - 0.0035 * np.sin(y * 2 * math.pi / 0.037 + 0.8), 0.030), -b, 0.045)

    def field(x, y, z):
        sheet = np.abs(under(x, y, z) - lift(x, y, z)) * 0.95 - 0.0011
        return smax(sheet, -zone(x, y, z), 0.0014)
    verts, faces, normals = formed(field, (-0.118, -0.185, 0.085), (0.118, 0.140, 0.262), 0.0013, 7600, mirror=True)
    x, y, z = verts.T
    place = along(verts, [joint(name) for name in SPINE], 0.02)
    at = stops(SPINE)
    weights = np.zeros((len(verts), len(BONES)))
    for name, amount in zip(SPINE[:5], chain_weights(place, [(at[1], 0.040), (at[2], 0.040), (at[3], 0.040), (at[4] + 0.010, 0.020)])):
        weights[:, BONES.index(name)] = amount
    inner = under(x, y, z) - lift(x, y, z) < 0
    cloth = piece((verts, faces, normals), "dokuma_1", weights, chart=(x, z - 0.150, y, 0.075), edge=zone(x, y, z), shade=np.where(inner, 0.6, 0.0), lining=inner.astype(float))
    ring = NeckRing(0.0090, -0.0150)
    band = neck_band(ring, oval(0.0026, 0.0068, 3, 12), "dokuma_2")
    point, axes = ring.at(0.0)
    pin = Place(point + axes[:, 2] * 0.0030, axes)
    parts = [cloth, band, piece(turned([(0.0088, -0.0020), (0.0090, 0.0010, 0.0008), (0.0062, 0.0030, 0.0008), (0.0050, 0.0022), (0, 0.0022)], 20), "altin", at_point(point), pin),
             piece(ball((0, 0, 0.0020), (0.0050, 0.0050, 0.0026), 8), "safir", at_point(point), pin)]
    return {"parts": parts, "clothes": cut.props()}


def paw_sleeve(folder):
    """Birinci şahıstaki kolun kazağı: pati.glb'nin koluna aynı başlangıç noktasıyla takılır, iskeleti yoktur.

    Lastiği, bilekteki görev saatinin (y = -0.0235 .. -0.0665) hemen arkasında biter; kayış kumaşa gömülmez.
    """
    arm = np.array([(-0.022, 0.004, 0.0142), (-0.060, 0.006, 0.0140), (-0.120, 0.005, 0.0158), (-0.220, 0.000, 0.0190), (-0.340, -0.010, 0.0230), (-0.500, -0.026, 0.0275)])[::-1]
    # (y, tüyün üstünden uzaklık, fitil derinliği)
    line = [(-0.0760, -0.0060, 0.0), (-0.0715, -0.0020, 0.0), (-0.0690, 0.0006, 0.3), (-0.0700, 0.0030, 0.7), (-0.0735, 0.0038, 1.0), (-0.0840, 0.0036, 1.0), (-0.0950, 0.0038, 1.0),
            (-0.1000, 0.0034, 0.9), (-0.1030, 0.0042, 0.6), (-0.1075, 0.0064, 0.5), (-0.1145, 0.0076, 0.5), (-0.1260, 0.0070, 0.5), (-0.1400, 0.0058, 0.5), (-0.1650, 0.0054, 0.5),
            (-0.1900, 0.0052, 0.5), (-0.2400, 0.0050, 0.5), (-0.3000, 0.0050, 0.5), (-0.3700, 0.0050, 0.5), (-0.4400, 0.0050, 0.5), (-0.5050, 0.0050, 0.5)]
    ribs, steps = 26, 4
    turn = np.arange(ribs * steps) * 2 * math.pi / (ribs * steps)
    wave = np.sqrt(np.abs(np.cos(turn * ribs / 2)))
    verts = []
    for y, over, deep in line:
        middle, radius = np.interp(y, arm[:, 0], arm[:, 1]), np.interp(y, arm[:, 0], arm[:, 2]) + 0.0050
        # Bolluk biraz dalgalanır, dirsek altında kumaş yığılır.
        size = radius + over + 0.0022 * deep * (wave - 0.6)
        verts.append(np.stack([size * np.cos(turn), np.full(len(turn), y), middle + size * np.sin(turn)], axis=1))
    count = len(turn)
    model = shapes.Model("kostum_kol")
    made = [[model.bm.verts.new(point) for point in ring] for ring in np.array(verts).tolist()]
    model._finish(model._stitch(made, count), "renkli_mat", None)
    return shapes.write_model(model, folder)


shapes.PALETTE.update({
    # Kumaşların rengi ve dokusu oyunda verilir (CatLook, cloth.gdshader).
    "dokuma_1": ((0.75, 0.30, 0.26), 0.95, 0.0, 1.0),
    "dokuma_2": ((0.93, 0.88, 0.78), 0.95, 0.0, 1.0),
    "ponpon": ((0.96, 0.92, 0.84), 1.0, 0.0, 1.0),
    "altin": ((0.98, 0.74, 0.30), 0.28, 0.75, 1.0),
    "karanlik": ((0.05, 0.03, 0.02), 1.0, 0.0, 1.0),
    "dikis": ((0.97, 0.90, 0.76), 0.95, 0.0, 1.0),
    "dugme": ((0.36, 0.22, 0.14), 0.35, 0.0, 1.0),
    "yakut": ((0.80, 0.07, 0.14), 0.10, 0.0, 1.0),
    "safir": ((0.12, 0.34, 0.78), 0.10, 0.0, 1.0),
    "inci": ((0.90, 0.85, 0.82), 0.16, 0.0, 1.0),
    "cicek_beyaz": ((0.98, 0.96, 0.92), 0.70, 0.0, 1.0),
    "cicek_pembe": ((0.95, 0.52, 0.62), 0.70, 0.0, 1.0),
    "cicek_sari": ((0.99, 0.80, 0.30), 0.70, 0.0, 1.0),
    "cicek_mor": ((0.66, 0.52, 0.86), 0.70, 0.0, 1.0),
    "cicek_orta": ((0.90, 0.55, 0.14), 0.90, 0.0, 1.0),
    "gozluk_cam": ((0.86, 0.94, 0.96), 0.04, 0.0, 0.05),
    "gunes_cami": ((0.07, 0.06, 0.09), 0.06, 0.0, 0.88),
    "pembe_cam": ((0.98, 0.45, 0.60), 0.06, 0.0, 0.42),
    "plastik_siyah": ((0.07, 0.06, 0.07), 0.22, 0.0, 1.0),
    "plastik_kirmizi": ((0.87, 0.14, 0.28), 0.22, 0.0, 1.0),
})

COSTUMES = {
    "bere": beanie, "hasir": straw_hat, "parti": party_hat, "asci": chef_hat, "denizci": sailor_hat, "tac": crown, "cicek": flower_crown, "fotr": fedora,
    "tasma": collar, "papyon": bow_tie, "fular": bandana, "atki": scarf, "inci": pearls,
    "kazak": sweater, "tisort": tee, "yagmurluk": raincoat, "pelerin": cape, "yelek": vest,
    "yuvarlak": round_glasses, "gunes": sunglasses, "kalp": heart_glasses,
}


def make_costume(name, folder):
    made = COSTUMES[name]()
    extras = {}
    if "hat" in made:
        hat = made["hat"]
        extras["hat"] = gl(hat["at"]).tolist() + gl(unit(hat["way"])).tolist() + [hat["radius"]]
    if "ears" in made:
        extras["ears"] = list(map(float, made["ears"]))
    if "neck" in made:
        neck = made["neck"]
        extras["neck"] = gl(neck["at"]).tolist() + gl(unit(neck["way"])).tolist() + [neck["half"], neck["fur"], *map(float, neck["bib"])]
    if "clothes" in made:
        extras["clothes"] = made["clothes"]
    glb = Glb()
    glb.add("kostum", made["parts"], extras)
    glb.write(folder / f"kostum_{name}.glb")
    print(f"kostum_{name}.glb", sum(len(part["faces"]) for part in made["parts"]), "üçgen")


def make_body(folder):
    glb = Glb()
    skin = skin_part()
    glb.add("fur", [skin])
    glb.add("eyes", [join(eye_parts())])
    glb.add("trim", [nose_part(), mouth_part(), whisker_part(), pad_part()])
    glb.write(folder / "govde.glb")
    print("govde.glb", len(skin["verts"]), "köşe,", len(skin["faces"]), "üçgen")


def main():
    """Klasörden sonra ad verilirse yalnızca o modeller üretilir: govde, kol ya da COSTUMES anahtarları."""
    folder, *names = sys.argv[sys.argv.index("--") + 1:]
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for name in names or ["govde", *COSTUMES, "kol"]:
        if name == "govde":
            make_body(folder)
        elif name == "kol":
            print("kostum_kol.glb", paw_sleeve(folder), "üçgen")
        else:
            make_costume(name, folder)


if __name__ == "__main__":
    main()
