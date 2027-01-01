"""Fındık'ı ve duvar dibindeki kalpli kapısını üretir.

findik          Duvarın içinde yaşayan, postacı çantalı, fındık çotanağından şapkalı küçük fare.
findik_kapisi   Evinin duvara yaslanan cephesi: odaların sahnelerine konan sabit eşya (Fixture).
findik_kapagi   O cephenin oynayan parçaları: kapak, fener, paspas ve ünlem balonu. Eşyalar tek parça alındığı için
                (tools/item_import.gd) ayrı modeldedir; game/world/mouse_door.gd ikisini üst üste kurar.

Fındık'ın gövdesi kedininki gibi uzaklık alanından çıkarılır (make_cat_body.py): biçimler yumuşakça kaynaşır, ek yeri
görünmez. Renkler köşelere boyanır; krem göbek kahverengiye, pembe yanak kreme yumuşakça karışır. Tek malzemede çok renk
olduğu için bütün fare altı, kapısı altı malzemeyle çizilir. Köşe renginin saydamlık kanalı tüyün boyudur
(game/world/findik_fur.gdshader).

Her oynar parça ayrı düğümdür ve başlangıç noktası eklemindedir; canlandırma game/world/findik.gd içindedir.
Eksenler öteki eşyalardaki gibi: x sağa, önü -Y'ye bakar, z yukarı. "sag" farenin kendi sağıdır (-x). Bu dosyadaki bütün
ölçüler santimetredir; metreye yazarken çevrilir.

Kullanım: blender --background --factory-startup --python tools/blender/make_findik.py -- assets/house findik findik_kapagi
          blender --background --factory-startup --python tools/blender/make_findik.py -- assets/props findik_kapisi
"""

import math
import sys
from pathlib import Path

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import make_cat_body as cat  # noqa: E402
import shapes  # noqa: E402
from kawaii import kalp_cizgisi  # noqa: E402
from make_cat_body import mix, smax, smoothstep, unit  # noqa: E402
from shapes import PALETTE, clear_scene, curve, write_glb  # noqa: E402

CM = 0.01
SIDES = {"sag": -1.0, "sol": 1.0}

# Renk köşelerdedir; buradakiler yalnızca yüzeyin parlaklığını belirler.
PALETTE.update({
    "findik_tuy": ((1.0, 1.0, 1.0), 1.0, 0.0, 1.0),
    "findik_ten": ((1.0, 1.0, 1.0), 0.50, 0.0, 1.0),
    "findik_kumas": ((1.0, 1.0, 1.0), 0.95, 0.0, 1.0),
    "findik_cila": ((1.0, 1.0, 1.0), 0.32, 0.0, 1.0),
    "findik_goz": ((1.0, 1.0, 1.0), 0.12, 0.0, 1.0),
    "findik_isilti": ((1.0, 1.0, 1.0), 0.40, 0.0, 1.0),
})
# Kapısının malzemeleri: sıva ve kumaş, boya ve sır, içerinin sıcak duvarı, kapağın iç yüzü, fenerin ve kalpli
# pencerenin ışığı.
PALETTE.update({
    "kapi_mat": ((1.0, 1.0, 1.0), 0.88, 0.0, 1.0),
    "kapi_cila": ((1.0, 1.0, 1.0), 0.36, 0.0, 1.0),
    "kapi_ic": ((1.0, 0.72, 0.46), 0.90, 0.0, 1.0),
    "kapi_arka": ((0.74, 0.94, 0.80), 0.55, 0.0, 1.0),
    "kapi_isik": ((1.0, 0.83, 0.52), 0.60, 0.0, 1.0),
})
# Gözdeki ışık noktaları loş odada da sönmesin; Fındık'ın evi içeriden aydınlık dursun. Açık kapağın iç yüzü duvara
# yakın döndüğü için odanın ışığını almaz: içeriden vuran ışık onu biraz aydınlatır.
shapes.GLOWING.update({"findik_isilti": 0.55, "kapi_ic": 0.55, "kapi_arka": 0.16, "kapi_isik": 1.5})


def tone(name):
    return np.array(PALETTE[name][0])


FUR = np.array((0.80, 0.565, 0.41))
FUR_DARK = np.array((0.66, 0.43, 0.30))
FUR_LIGHT = np.array((0.88, 0.67, 0.50))
CREAM = np.array((1.00, 0.945, 0.86))
SKIN = np.array((1.00, 0.72, 0.74))
SKIN_DEEP = np.array((0.96, 0.56, 0.62))
BLUSH = np.array((1.00, 0.56, 0.60))
EYE = np.array((0.105, 0.055, 0.065))
EYE_LOW = np.array((0.50, 0.25, 0.15))
LINE = np.array((0.33, 0.17, 0.16))


# --- Santimetreyle biçimler ---

def egg(center, radii, turn=None):
    return cat.Ellipsoid(np.asarray(center, float) * CM, np.asarray(radii, float) * CM, turn)


def stick(a, b, r1, r2):
    return cat.Cone(np.asarray(a, float) * CM, np.asarray(b, float) * CM, r1 * CM, r2 * CM)


class Blend(cat.Shape):
    """Kaynaşma genişliği de santimetre."""

    def add(self, form, k=0.0):
        return super().add(form, k * CM)

    def cut(self, form, k=0.0):
        return super().cut(form, k * CM)

    def chain(self, points, radii, k):
        for a, b, r1, r2 in zip(points, points[1:], radii, radii[1:]):
            self.add(stick(a, b, r1, r2), k)
        return self


def spin(axis, degrees):
    """Sütunları dönmüş eksenler olan dönüş; sağ el kuralı."""
    a, x, y, z = math.radians(degrees), *unit(np.asarray(axis, float))
    c, s, k = math.cos(a), math.sin(a), 1.0 - math.cos(a)
    return np.array(((c + x * x * k, x * y * k - z * s, x * z * k + y * s),
                     (y * x * k + z * s, c + y * y * k, y * z * k - x * s),
                     (z * x * k - y * s, z * y * k + x * s, c + z * z * k)))


class Frame:
    """Kendi eksenleri olan yer: yerel (x, y, z) -> dünya. at santimetre, axes sütunları yerel eksenler."""

    def __init__(self, at, axes=None):
        self.at, self.axes = np.asarray(at, float), np.eye(3) if axes is None else np.asarray(axes, float)

    def out(self, points):
        return np.asarray(points, float) @ self.axes.T + self.at

    def way(self, ways):
        return np.asarray(ways, float) @ self.axes.T

    def into(self, x, y, z):
        """Metre cinsinden dünya noktası -> metre cinsinden yerel nokta."""
        q = (x - self.at[0] * CM, y - self.at[1] * CM, z - self.at[2] * CM)
        return [q[0] * a[0] + q[1] * a[1] + q[2] * a[2] for a in self.axes.T]


HERE = Frame((0, 0, 0))


# --- Parçalar ---
# Bir parça: köşeler (cm), üçgenler, normaller, renk (sRGB + tüyün boyu) ve malzeme.

def part(verts, faces, normals, color, material):
    count = len(verts)
    color = np.asarray(color, float)
    if color.ndim == 1:
        color = np.tile(color, (count, 1))
    if color.shape[1] == 3:
        color = np.concatenate([color, np.zeros((count, 1))], axis=1)
    return {"verts": np.asarray(verts, float), "faces": np.asarray(faces, int), "normals": normals, "color": color, "material": material}


def grown(field, low, high, voxel, count, color, material, detail=None, hidden=None, mirror=False, rounds=6):
    """Uzaklık alanından parça. color köşe başına renk ya da (köşeler cm, normaller) -> renk işlevi; detail (köşeler cm) -> 0-1."""
    fine = None if detail is None else (lambda v: detail(v / CM))
    keep = None if hidden is None else (lambda x, y, z: hidden(x, y, z))
    verts, faces, normals = cat.formed(field, np.asarray(low, float) * CM, np.asarray(high, float) * CM, voxel * CM, count, keep, fine, mirror, rounds)
    verts = verts / CM
    return part(verts, faces, normals, color(verts, normals) if callable(color) else color, material)


def bead(center, radii, color, material, rows=8, turn=None, frame=HERE):
    verts, faces = cat.ball(center, radii, rows, turn)
    verts = frame.out(verts)
    return part(verts, faces, cat.vertex_normals(verts, faces), color(verts) if callable(color) else color, material)


def cord(path, radii, color, material, sides=6, ends=(True, True)):
    """Yol boyunca uzanan boru. Uçları yarım küreyle kapanır; ends yanlışsa o uç açık kalır."""
    path = np.asarray(path, float)
    radii = np.broadcast_to(radii, len(path)).astype(float)
    ways = unit(np.gradient(path, axis=0))
    across = unit(np.cross(ways[0], (0.3, 0.2, 1.0)))
    angles = np.arange(sides) * 2 * math.pi / sides
    verts, normals = [], []

    def ring(center, way, radius, bend):
        side = np.cross(way, across)
        out = np.outer(np.cos(angles), across) + np.outer(np.sin(angles), side)
        verts.append(center + out * radius)
        normals.append(unit(out * math.cos(bend) + way * math.sin(bend)))
    for i, (point, way, radius) in enumerate(zip(path, ways, radii)):
        across = unit(across - way * (across @ way))
        if i == 0 and ends[0]:
            for bend in (80, 40):
                turn = math.radians(bend)
                ring(point - way * radius * math.sin(turn), way, radius * math.cos(turn), -turn)
        ring(point, way, radius, 0.0)
        if i == len(path) - 1 and ends[1]:
            for bend in (40, 80):
                turn = math.radians(bend)
                ring(point + way * radius * math.sin(turn), way, radius * math.cos(turn), turn)
    count, faces = len(verts), []
    for i in range(count - 1):
        for k in range(sides):
            p, q = i * sides + k, i * sides + (k + 1) % sides
            faces += [(p, q, q + sides), (p, q + sides, p + sides)]
    for i, closed in ((0, ends[0]), (count - 1, ends[1])):
        if closed:
            loop = [i * sides + k for k in range(sides)]
            faces += [(loop[0], loop[k + 1], loop[k]) if i == 0 else (loop[0], loop[k], loop[k + 1]) for k in range(1, sides - 1)]
    verts, normals, faces = np.concatenate(verts), np.concatenate(normals), np.array(faces)
    flat = np.cross(verts[faces[:, 1]] - verts[faces[:, 0]], verts[faces[:, 2]] - verts[faces[:, 0]])
    turned = (flat * normals[faces].sum(axis=1)).sum(axis=1) < 0
    faces[turned] = faces[turned][:, ::-1]
    return part(verts, faces, normals, color(verts) if callable(color) else color, material)


def crisp(made, labels, table):
    """Her üçgene tablodan bir renk verir; renklerin sınırında köşeler ikiye ayrılır, geçiş keskin olur."""
    faces, labels = made["faces"], np.asarray(labels)
    keys = faces * len(table) + labels[:, None]
    used, index = np.unique(keys, return_inverse=True)
    old, label = used // len(table), used % len(table)
    return part(made["verts"][old], index.reshape(-1, 3), made["normals"][old], np.asarray(table, float)[label], made["material"])


def pick(made, chosen, **other):
    """Parçanın seçilen üçgenleri; other ile rengi ya da malzemesi değişir."""
    used, index = np.unique(made["faces"][chosen], return_inverse=True)
    one = {**made, "verts": made["verts"][used], "normals": made["normals"][used], "color": made["color"][used], **other}
    return part(one["verts"], index.reshape(-1, 3), one["normals"], one["color"], one["material"])


def pillow(line, thick, frame, color, material, rows=4, shrink=0.36):
    """Dış hattı (x, y) verilen, önü (yerel -y) bombeli kabartma: kalp, mühür."""
    line = np.asarray(line, float)
    middle, count = line.mean(axis=0), len(line)
    rings = []
    for k in range(rows + 1):
        a = math.pi / 2 * k / rows
        flat = middle + (line - middle) * (1 - shrink * (1 - math.cos(a)))
        rings.append(np.stack([flat[:, 0], np.full(count, -thick * math.sin(a)), flat[:, 1]], axis=1))
    verts = np.concatenate(rings + [np.array([[middle[0], -thick, middle[1]]])])
    faces = []
    for r in range(rows):
        for i in range(count):
            a, b = r * count + i, r * count + (i + 1) % count
            faces += [(a, b, b + count), (a, b + count, a + count)]
    top = rows * count
    faces += [(top + i, top + (i + 1) % count, len(verts) - 1) for i in range(count)]
    faces = np.array(faces)
    normals = cat.vertex_normals(verts, faces)
    if normals[-1][1] > 0:
        faces, normals = faces[:, ::-1], -normals
    return part(frame.out(verts), faces, frame.way(normals), color, material)


def slab(size, corner, frame, color, material, steps=2):
    """Bütün köşeleri yuvarlak ince kutu; size yarı ölçülerdir. Normalleri tamdır, az üçgenle de yumuşak durur.

    steps sıfırsa köşeler keskindir."""
    size, corner = np.asarray(size, float), min(corner, min(size) * 0.999)
    turn = np.sin(np.linspace(0, math.pi / 4, steps + 1)) / math.sin(math.pi / 4) if steps else np.zeros(1)
    line = np.concatenate([[(-1, -t) for t in turn[::-1]], [(1, t) for t in turn]])
    n = len(line)
    verts, normals, faces = [], [], []
    for axis in range(3):
        u, v = (axis + 1) % 3, (axis + 2) % 3
        for way in (-1, 1):
            start = len(verts)
            for a, da in line:
                for b, db in line:
                    out = np.zeros(3)
                    out[axis], out[u], out[v] = way, da, db
                    core = np.zeros(3)
                    core[axis], core[u], core[v] = way, a, b
                    out = unit(out)
                    verts.append(core * (size - corner) + out * corner)
                    normals.append(out)
            for i in range(n - 1):
                for k in range(n - 1):
                    a = start + i * n + k
                    quad = (a, a + n, a + n + 1, a + 1) if way > 0 else (a, a + 1, a + n + 1, a + n)
                    faces += [(quad[0], quad[1], quad[2]), (quad[0], quad[2], quad[3])]
    verts, normals = np.array(verts), np.array(normals)
    return part(frame.out(verts), faces, frame.way(normals), color(verts) if callable(color) else color, material)


# --- Gövdenin biçimi ---

def trunk():
    s = Blend(egg((0, 0.20, 2.80), (2.62, 2.35, 2.30)))
    s.add(egg((0, 0.05, 4.55), (1.95, 1.75, 1.55)), 1.3)
    for side in SIDES.values():
        # Oturaklı kalçalar
        s.add(egg((side * 1.45, -0.45, 1.45), (1.25, 1.45, 1.10)), 0.6)
        s.add(egg((side * 1.55, -0.05, 4.75), (0.80, 0.80, 0.75)), 0.7)
    s.add(stick((0, 0.05, 5.0), (0, 0.05, 6.6), 1.35, 1.25), 0.6)
    return s


HEAD = np.array((0.0, 0.05, 8.60))


def skull():
    s = Blend(egg(HEAD, (3.55, 3.05, 2.85)))
    for side in SIDES.values():
        s.add(egg((side * 1.95, -0.62, 7.45), (1.95, 1.95, 1.62)), 1.3)
    # Kısa, ucu hafif kalkık burun
    s.add(stick((0, -2.15, 7.55), (0, -3.42, 7.72), 1.18, 0.52), 0.9)
    for side in SIDES.values():
        s.add(egg((side * 0.50, -3.02, 7.22), (0.68, 0.62, 0.52)), 0.28)
    s.add(egg((0, -2.62, 6.72), (0.62, 0.55, 0.42)), 0.35)
    # Yanakların kabarık tüy tutamları: dışa ve aşağıya, yelpaze gibi
    for side in SIDES.values():
        for a, b, r in (((2.75, -0.50, 7.30), (4.30, -0.35, 6.92), 0.98), ((2.45, -0.55, 6.95), (3.62, -0.35, 6.14), 0.88), ((1.80, -0.60, 6.70), (2.50, -0.45, 5.68), 0.72)):
            s.add(stick((side * a[0], *a[1:]), (side * b[0], *b[1:]), r, 0.20), 0.60)
    return s


TRUNK, SKULL = trunk(), skull()


def on_skin(field, points, toward, far=3.0, lift=0.0):
    """Noktaları toward yönünün tersinden gelip deriye indirir; lift kadar üstünde bırakır (cm). (noktalar, normaller) döner."""
    toward = unit(np.asarray(toward, float))
    points = np.asarray(points, float) * CM - toward * far * CM
    for _ in range(90):
        points = points + toward * np.clip(field(*points.T), -0.002, 0.004)[:, None] * 0.75
    normals = unit(cat.gradient(field, points))
    return points / CM + normals * lift, normals


# --- Gözler ---

class Eye:
    """Göz, yerel x ekseni çevresinde döner bir elipstir; kapak aynı eksende döndüğü için yüzeyinden hiç ayrılmaz."""

    WIDE, TALL, DEEP = 0.93, 1.20, 0.66

    def __init__(self, side):
        self.side = side
        axes = spin((0, 0, 1), side * 19) @ spin((1, 0, 0), -4)
        spot, _ = on_skin(SKULL, [(side * 1.62, 0, 8.42)], (0, 1, 0), 6.0)
        self.frame = Frame(spot[0] + axes @ np.array((0, self.DEEP, 0)), axes)

    def shell(self, points):
        """Köşelerin göz yüzeyine uzaklığı (cm); içeride eksi."""
        q = (np.asarray(points) - self.frame.at) @ self.frame.axes
        r = np.sqrt((q[:, 0] / self.WIDE) ** 2 + (q[:, 1] / self.TALL) ** 2 + (q[:, 2] / self.TALL) ** 2)
        return (r - 1.0) * self.WIDE

    def at(self, right, up, lift=0.0):
        """Gözün önünden bakınca (sağa, yukarı) payındaki yüzey noktası ve normali; ±1 gözün kenarıdır."""
        front = math.sqrt(max(0.0, 1 - right * right - up * up))
        p = np.array((right * self.WIDE, -front * self.TALL, up * self.TALL))
        n = unit(p / np.array((self.WIDE, self.TALL, self.TALL)) ** 2)
        return self.frame.out(p + n * lift), self.frame.way(n)


EYES = {tag: Eye(side) for tag, side in SIDES.items()}


# --- Renkler ---

def fur_color(verts, normals, head):
    """Tüyün rengi ve boyu. Sınırlar yumuşaktır; tüy zaten kenarı dağıtır."""
    x, y, z = np.abs(verts[:, 0]), verts[:, 1], verts[:, 2]
    # Sırt ve tepe koyuca, yanlar açık
    rise = (z - (8.6 if head else 3.0)) / (2.9 if head else 2.6)
    color = mix(FUR[None], FUR_LIGHT[None], (0.55 * smoothstep(0.2, -0.9, rise))[:, None])
    color = mix(color, FUR_DARK[None], (0.42 * smoothstep(0.35, 1.0, rise))[:, None])
    length = np.full(len(verts), 0.8)
    if head:
        # Yüzün altı krem: burun, yanaklar ve gözlerin altı
        front = smoothstep(1.1, -0.4, y)
        cheek = 1.0 - np.hypot((x - 1.75) / 2.35, (z - 6.85) / 1.52)
        snout = 1.0 - np.hypot(x / 1.28, (z - 7.35) / 1.30)
        flame = 1.0 - np.hypot(x / 0.44, (z - 8.6) / 1.25)
        jaw = smoothstep(7.35, 6.35, z) * smoothstep(2.0, 0.6, y)
        cream = np.maximum(smoothstep(-0.10, 0.16, np.maximum(np.maximum(cheek, snout), flame)) * front, jaw)
        color = mix(color, CREAM[None], cream[:, None])
        blush = np.exp(-(((x - 2.78) / 0.78) ** 2 + ((z - 7.32) / 0.58) ** 2)) * front
        color = mix(color, BLUSH[None], (0.80 * blush)[:, None])
        eye = np.min([one.shell(verts) for one in EYES.values()], axis=0)
        length *= mix(0.22, 1.0, smoothstep(0.02, 0.75, eye))
        muzzle = np.hypot(np.hypot(x / 1.35, (z - 7.35) / 1.15), (y + 3.3) / 1.5)
        length *= mix(0.25, 1.0, smoothstep(0.65, 1.35, muzzle))
        length *= smoothstep(0.95, 1.45, np.hypot(np.hypot(x / 0.58, (z - 6.72) / 0.50), np.clip(y + 2.0, 0, 9)))
        length *= 1.0 + 0.25 * smoothstep(2.9, 3.9, x)
        color *= (1.0 - 0.30 * smoothstep(0.16, 0.0, eye))[:, None]
    else:
        belly = 1.0 - np.hypot(x / 1.90, (z - 2.75) / 2.35)
        chest = 1.0 - np.hypot(x / 1.25, (z - 5.0) / 1.45)
        cream = smoothstep(-0.10, 0.18, np.maximum(belly, chest)) * smoothstep(0.35, -0.55, y)
        color = mix(color, CREAM[None], cream[:, None])
    return np.concatenate([color, np.clip(length, 0, 1)[:, None]], axis=1)


def shaded(made, solid, near=0.9, strength=0.42):
    """Girintilere yumuşak gölge boyar: normal yönünde yürürken çevredeki biçimlere ne kadar yaklaşıldığına bakar."""
    verts, normals = made["verts"] * CM, made["normals"]
    dark = np.zeros(len(verts))
    for step, weight in ((0.18, 0.40), (0.42, 0.33), (near, 0.27)):
        gap = solid(*(verts + normals * step * CM).T) / CM
        dark += weight * np.clip(1.0 - gap / step, 0.0, 1.0)
    tint = np.array((1.0, 0.80, 0.74))
    share = (strength * smoothstep(0.08, 1.0, dark))[:, None]
    made["color"][:, :3] *= 1.0 - share * (1.0 - tint * 0.35)
    return made


# --- Baş ---

def head_part():
    def detail(v):
        eye = np.min([np.abs(one.shell(v)) for one in EYES.values()], axis=0)
        x, y, z = np.abs(v[:, 0]), v[:, 1], v[:, 2]
        face = smoothstep(-1.2, -2.6, y)
        muzzle = smoothstep(1.9, 0.6, np.hypot(np.hypot(x, z - 7.3), (y + 3.2) * 0.6))
        locks = smoothstep(3.2, 4.0, x) * (z < 8.2)
        return np.clip(0.18 + 0.42 * smoothstep(0.35, 0.05, eye) * face + 0.55 * muzzle + 0.40 * locks + 0.10 * face, 0, 1)

    return grown(SKULL, (-5.2, -4.6, 5.2), (5.2, 3.7, 11.9), 0.075, 2150, lambda v, n: fur_color(v, n, True), "findik_tuy", detail)


def nose_part():
    middle = np.array((0, -3.93, 7.90))
    s = Blend(egg(middle, (0.41, 0.31, 0.28))).add(egg(middle + (0, 0.02, -0.16), (0.23, 0.25, 0.23)), 0.25)
    return grown(s, middle - 0.7, middle + 0.7, 0.035, 170, mix(SKIN_DEEP, BLUSH, 0.35), "findik_cila", rounds=3)


def smile_part():
    """Kapalı ağzın çizgisi: burnun altından inen kısa çizgi ve iki yay."""
    made = []
    lines = [[(0, 7.55), (0, 7.30), (0, 7.10)]]
    lines += [[(0, 7.10), (s * 0.17, 6.95), (s * 0.40, 6.91), (s * 0.62, 7.01), (s * 0.74, 7.19)] for s in SIDES.values()]
    for line in lines:
        smooth = np.array(curve([(x, 0, z) for x, z in line], 3))
        points, _ = on_skin(SKULL, smooth, (0, 1, 0), 6.0, 0.012)
        taper = 1.0 - 0.45 * np.linspace(0, 1, len(points)) ** 2 if len(line) > 3 else np.ones(len(points))
        made.append(cord(points, 0.060 * taper, LINE, "findik_ten", 4))
    return made


def teeth_part():
    made = []
    for side in SIDES.values():
        spot, _ = on_skin(SKULL, [(side * 0.135, 0, 6.90)], (0, 1, 0), 6.0, 0.05)
        verts, faces = cat.ball((0, 0, 0), (1, 1, 1), 5)
        # Köşeleri yuvarlak dikdörtgen diş
        size = (np.abs(verts) ** 3.4).sum(axis=1) ** (-1 / 3.4)
        verts = verts * size[:, None] * (0.128, 0.075, 0.205) + spot[0] + (0, 0.0, -0.06)
        made.append(part(verts, faces, cat.vertex_normals(verts, faces), (1.0, 0.99, 0.95), "findik_cila"))
    return made


def whisker_part():
    made = []
    for side in SIDES.values():
        for x, z, way, size in ((0.95, 7.48, (1.0, -0.10, 0.20), 2.5), (1.02, 7.24, (1.0, -0.06, -0.02), 2.7), (0.92, 7.02, (1.0, -0.02, -0.26), 2.4)):
            root, _ = on_skin(SKULL, [(side * x, 0, z)], (0, 1, 0), 6.0, -0.02)
            way = unit(np.array(way) * (side, 1, 1))
            t = np.linspace(0, 1, 6)[:, None]
            points = root + way * size * t + np.array((0, 0.35, -0.42)) * t * t
            made.append(cord(points, 0.034 * (1 - 0.70 * t[:, 0]), mix(CREAM, FUR_DARK, 0.18), "findik_ten", 3, (False, False)))
    return made


def eye_grid(eye, columns, rows, reach, lift=0.0):
    """Gözün ön yüzü: yerel x ekseni çevresinde dönen ızgara. (köşeler, üçgenler, normaller), hepsi yerel eksenlerde."""
    verts = []
    for a in np.radians(np.linspace(-reach, reach, rows + 1)):
        for one in np.linspace(-1, 1, columns + 1) * math.pi / 2:
            ring = max(0.0, math.cos(one)) * (eye.TALL + lift)
            verts.append((math.sin(one) * (eye.WIDE + lift), -ring * math.cos(a), ring * math.sin(a)))
    verts, faces = np.array(verts), []
    for r in range(rows):
        for c in range(columns):
            a = r * (columns + 1) + c
            faces += [(a, a + 1, a + columns + 2), (a, a + columns + 2, a + columns + 1)]
    faces = np.array(faces)
    flat = np.cross(verts[faces[:, 1]] - verts[faces[:, 0]], verts[faces[:, 2]] - verts[faces[:, 0]])
    normals = unit(verts / (eye.WIDE, eye.TALL, eye.TALL))
    if (flat * normals[faces[:, 0]]).sum() < 0:
        faces = faces[:, ::-1]
    return verts, faces[np.linalg.norm(flat, axis=1) > 1e-7], normals


def eye_part(eye):
    """Koyu, parlak göz: altta fındık renkli bir parıltı, üstte iki ışık noktası."""
    verts, faces, normals = eye_grid(eye, 12, 13, 80)
    q = verts / (eye.WIDE, eye.TALL, eye.TALL)
    glow = np.exp(-((q[:, 0] / 0.62) ** 2 + ((q[:, 2] + 0.62) / 0.34) ** 2))
    color = mix(EYE[None], EYE_LOW[None], (0.95 * glow)[:, None])
    made = [part(eye.frame.out(verts), faces, eye.frame.way(normals), color, "findik_goz")]
    # Işık iki gözde de aynı yandan gelir (bakana göre sol üst). Nokta göze yatar: kapak kapanınca altında kalır.
    ring = np.arange(14) * 2 * math.pi / 14
    for right, up, wide, tall in ((-0.29, 0.31, 0.25, 0.245), (0.27, -0.24, 0.125, 0.105)):
        spots, ways = zip(*[eye.at(right + math.cos(a) * wide * share, up + math.sin(a) * tall * share, lift)
                            for share, lift in ((1.0, 0.004), (0.86, 0.020)) for a in ring], eye.at(right, up, 0.024))
        faces = [(14 * k + i, 14 * k + (i + 1) % 14, 14 * k + 14 + (i + 1) % 14) for k in (0,) for i in range(14)]
        faces += [(i, 14 + (i + 1) % 14, 14 + i) for i in range(14)] + [(14 + i, 14 + (i + 1) % 14, 28) for i in range(14)]
        made.append(part(spots, faces, np.array(ways), (1, 1, 1), "findik_isilti"))
    return made


LID = np.append(mix(FUR, FUR_LIGHT, 0.15), 0.30)


def lid_part(eye):
    """Göz kapağı: gözün hemen üstündeki kabuk dilimi. Açıkken başın içindedir, yerel x ekseninde dönünce gözü örter.

    Düğümün duruşu kapalı hâlidir; oyun açmak için geriye çevirir."""
    lift = 0.055
    verts, faces, normals = eye_grid(eye, 10, 8, 66, lift)
    color = LID
    made = [part(eye.frame.out(verts), faces, eye.frame.way(normals), color, "findik_tuy")]
    # Kirpik çizgisi kapağın alt kenarındadır.
    line = []
    for one in np.linspace(-0.86, 0.86, 9):
        a = math.radians(-47)
        ring = math.cos(one * math.pi / 2)
        line.append((math.sin(one * math.pi / 2) * (eye.WIDE + lift), -ring * (eye.TALL + lift) * math.cos(a), ring * (eye.TALL + lift) * math.sin(a)))
    taper = 1.0 - 0.55 * np.abs(np.linspace(-1, 1, 9)) ** 2
    made.append(cord(eye.frame.out(np.array(line)), 0.085 * taper, LINE, "findik_ten", 4))
    return made


def beam_part(eye):
    """Sevinçten kısılmış göz: gözün üstünü örten tüylü yüz ve ortasında yukarı bombeli yay. Oyunda kapakların yerine görünür."""
    verts, faces, normals = eye_grid(eye, 8, 8, 66, 0.066)
    t = np.linspace(-1, 1, 11)
    line = [eye.at(0.74 * one, 0.36 - 0.52 * abs(one) ** 2.2, 0.088)[0] for one in t]
    return [part(eye.frame.out(verts), faces, eye.frame.way(normals), LID, "findik_tuy"),
            cord(line, 0.115 * (1.0 - 0.45 * np.abs(t) ** 3), LINE, "findik_ten", 5)]


MOUTH = np.array((0.0, 0.0, 6.93))


def mouth_part():
    """Açık ağız: yüzeye oturan koyu bir yama, altında dil. Oyunda y ve z birlikte küçülünce kapanır."""
    rows, columns = 5, 16
    points, color = [(0.0, 0.0, -0.36)], [0.0]
    for r in range(1, rows + 1):
        for c in range(columns):
            a, s = 2 * math.pi * c / columns, r / rows
            x, z = math.cos(a), math.sin(a)
            # Üstü düz, altı yuvarlak
            z = z * 0.22 if z > 0 else z * 0.52
            points.append((x * 0.50 * s * (1.0 if z > 0 else 0.98), 0, z * s - 0.30 * (1 - s) * 0.6))
            color.append(s)
    points = np.array(points)
    spots, normals = on_skin(SKULL, points + MOUTH + (0, 0, -0.06), (0, 1, 0), 6.0, 0.035)
    faces = [(0, 1 + (c + 1) % columns, 1 + c) for c in range(columns)]
    for r in range(rows - 1):
        for c in range(columns):
            a, b = 1 + r * columns + c, 1 + r * columns + (c + 1) % columns
            faces += [(a, b, b + columns), (a, b + columns, a + columns)]
    faces = np.array(faces)
    flat = np.cross(spots[faces[:, 1]] - spots[faces[:, 0]], spots[faces[:, 2]] - spots[faces[:, 0]])
    turned = (flat * normals[faces[:, 0]]).sum(axis=1) < 0
    faces[turned] = faces[turned][:, ::-1]
    z = points[:, 2]
    tongue = smoothstep(1.0, 0.72, np.hypot(points[:, 0] / 0.36, (z + 0.47) / 0.26))
    paint = mix(np.array((0.47, 0.13, 0.17))[None], np.array((0.98, 0.50, 0.55))[None], tongue[:, None])
    return [part(spots, faces, normals, paint, "findik_ten")]


# --- Kulaklar ---

class Ear:
    """Önü çanak gibi oyuk, kenarı dolgun yuvarlak kulak. Çevresi ızgarayla örülür, silueti pürüzsüz kalır."""

    WIDE, MIDDLE = 1.92, 1.66
    # Merkezden kenara, sonra arkadan merkeze: (yarıçap payı, öne derinlik)
    PROFILE = [(0.0, 0.30), (0.34, 0.27), (0.62, 0.14), (0.80, -0.07), (0.90, -0.20), (0.965, -0.21), (1.0, -0.09), (0.985, 0.06), (0.90, 0.22), (0.70, 0.40), (0.40, 0.53), (0.0, 0.58)]

    def __init__(self, side):
        self.side = side
        axes = spin((0, 1, 0), side * 40) @ spin((0, 0, 1), side * 16) @ spin((1, 0, 0), 6)
        self.frame = Frame((side * 2.72, 0.45, 10.05), axes)

    def __call__(self, x, y, z):
        """Gölge hesabı için kabaca biçimi."""
        x, y, z = self.frame.into(x, y, z)
        return egg((0, 0.20, self.MIDDLE), (self.WIDE, 0.42, self.WIDE))(x, y, z)


EARS = {tag: Ear(side) for tag, side in SIDES.items()}


def ear_part(ear):
    columns = 28
    a = np.arange(columns) * 2 * math.pi / columns
    # Dibine doğru daralır, tepesi hafif basık: kusursuz bir daire değil, etli bir kulak
    wide = ear.WIDE * (1.0 + 0.03 * np.cos(2 * a) - 0.13 * np.clip(-np.sin(a), 0, 1) ** 2)
    rows = np.array(ear.PROFILE)
    verts, share = [], []
    for r, y in rows:
        ring = np.stack([np.cos(a) * wide * r, np.full(columns, y), ear.MIDDLE + np.sin(a) * wide * r], axis=1)
        # Çanağın içi dibine doğru derinleşir.
        ring[:, 1] += 0.16 * r * np.sin(a) * (1 if y > 0 else 0.6)
        verts.append(ring)
        share.append(np.full(columns, r))
    verts, share = np.concatenate(verts), np.concatenate(share)
    faces = []
    for i in range(len(rows) - 1):
        for c in range(columns):
            p, q = i * columns + c, i * columns + (c + 1) % columns
            faces += [(p, q, q + columns), (p, q + columns, p + columns)]
    faces = np.array(faces)
    size = np.linalg.norm(np.cross(verts[faces[:, 1]] - verts[faces[:, 0]], verts[faces[:, 2]] - verts[faces[:, 0]]), axis=1)
    faces = faces[size > 1e-6]
    normals = cat.vertex_normals(verts, faces)
    row = np.repeat(np.arange(len(rows)), columns)
    normals[row == 0], normals[row == len(rows) - 1] = (0, -1, 0), (0, 1, 0)
    if normals[row == 3][:, 1].mean() > 0:
        faces, normals = faces[:, ::-1], np.where((row == 0)[:, None] | (row == len(rows) - 1)[:, None], normals, -normals)
    inner = np.where(row <= 5, smoothstep(0.94, 0.80, share), 0.0)
    pink = mix(SKIN_DEEP[None], SKIN[None], smoothstep(0.0, 0.85, share)[:, None])
    color = mix(np.tile(mix(FUR, FUR_DARK, 0.12), (len(verts), 1)), pink, inner[:, None])
    # Dibinde krem tutamlar varmış gibi açılır.
    low = smoothstep(-0.2, -1.3, verts[:, 2] - ear.MIDDLE)
    color = mix(color, CREAM[None], (0.60 * inner * low)[:, None])
    return part(ear.frame.out(verts), faces, ear.frame.way(normals), np.concatenate([color, (0.60 * (1 - 0.9 * inner))[:, None]], axis=1), "findik_tuy")


# --- Kollar, bacaklar, kuyruk ---

SHOULDER = {tag: np.array((side * 1.95, -0.10, 4.95)) for tag, side in SIDES.items()}
ARM = 2.55
"""Omuzdan avuca. Kol düz aşağı sarkar biçimde yapılır; duruşları oyun verir."""


def arm_part(tag):
    side, top = SIDES[tag], SHOULDER[tag]
    elbow, wrist = top + (side * 0.10, 0.10, -1.05), top + (side * 0.02, -0.12, -2.02)
    sleeve = Blend(egg(top, (0.72, 0.72, 0.74)))
    sleeve.chain([top, elbow, wrist], [0.68, 0.58, 0.47], 0.3)

    def color(verts, normals):
        made = np.tile(FUR, (len(verts), 1))
        made = mix(made, CREAM[None], (0.55 * smoothstep(-1.35, -2.15, verts[:, 2] - top[2]))[:, None])
        return np.concatenate([made, np.full((len(verts), 1), 0.55)], axis=1)
    made = [grown(sleeve, top + (-1.0, -1.0, -2.8), top + (1.0, 1.0, 1.0), 0.055, 270, color, "findik_tuy", rounds=4)]

    palm = top + (side * 0.02, -0.18, -ARM)
    hand = Blend(egg(palm, (0.43, 0.34, 0.47)))
    for spread, size, long in ((-0.24, 0.150, 0.52), (0.0, 0.160, 0.60), (0.24, 0.150, 0.52)):
        hand.add(stick(palm + (spread * 0.8, -0.04, -0.22), palm + (spread * 1.25, -0.10, -long), size, size * 0.92), 0.07)
    # Başparmak öne ve içe bakar.
    hand.add(stick(palm + (-side * 0.22, -0.10, 0.02), palm + (-side * 0.46, -0.34, -0.14), 0.150, 0.135), 0.10)
    paint = lambda v, n: mix(SKIN[None], SKIN_DEEP[None], (0.35 * smoothstep(palm[2] - 0.25, palm[2] - 0.75, v[:, 2]))[:, None])  # noqa: E731
    made.append(grown(hand, palm - (0.95, 0.95, 1.0), palm + (0.95, 0.95, 0.8), 0.040, 290, paint, "findik_ten", rounds=4))
    return made


ANKLE = {tag: np.array((side * 1.30, -0.55, 0.62)) for tag, side in SIDES.items()}


def foot_part(tag):
    side = SIDES[tag]
    sole = np.array((side * 1.36, -1.45, 0.44))
    turn = spin((0, 0, 1), side * 10)
    s = Blend(egg(sole, (0.80, 1.28, 0.50), turn)).add(egg(sole + (0, 0.75, 0.15), (0.70, 0.75, 0.55)), 0.4)
    for spread, ahead in ((-0.46, 0.98), (0.0, 1.16), (0.46, 0.98)):
        s.add(egg(sole + turn @ np.array((spread, -ahead, -0.02)), (0.30, 0.36, 0.33)), 0.10)

    def field(x, y, z):
        return smax(s(x, y, z), -z, 0.10 * CM)
    paint = lambda v, n: mix(SKIN[None], SKIN_DEEP[None], (0.40 * smoothstep(-2.0, -2.8, v[:, 1]))[:, None])  # noqa: E731
    return [grown(field, sole - (1.4, 1.9, 0.6), sole + (1.4, 1.9, 0.9), 0.050, 290, paint, "findik_ten", rounds=4)]


TAIL = [(0.0, 1.95, 1.35), (0.55, 2.95, 0.80), (1.60, 3.65, 0.62), (2.85, 3.70, 1.15), (3.75, 3.35, 2.15), (4.20, 3.05, 3.30), (4.05, 2.95, 4.35), (3.35, 2.95, 4.85), (2.70, 3.00, 4.45), (2.80, 3.02, 3.85), (3.20, 3.04, 3.80)]
TAIL_JOINT = 4


def tail_parts():
    path = np.array(curve(TAIL, 4))
    t = np.linspace(0, 1, len(path))
    radii = mix(0.30, 0.125, t ** 0.8)
    paint = lambda v: mix(SKIN[None], SKIN_DEEP[None], (0.30 + 0.25 * np.sin(v[:, 2] * 9.0) * 0.4)[:, None] * np.ones((len(v), 1)))  # noqa: E731
    cut = TAIL_JOINT * 4
    first = cord(path[:cut + 1], radii[:cut + 1], paint, "findik_ten", 8, (False, True))
    last = cord(path[cut:], radii[cut:], paint, "findik_ten", 6)
    return [first], [last], path[cut]


# --- Giysiler ---

HAT = Frame((0.42, -0.05, 11.20), spin((0, 1, 0), 9) @ spin((1, 0, 0), 2))
SCALP = egg(HEAD, (3.55, 3.05, 2.85))
LEAVES = 7
NUT = np.array((0.0, 0.0, 0.98))
"""Fındığın ortası, şapkanın kendi eksenlerinde."""


def husk(x, y, z):
    """Çotanak: fındığı saran, ağzı tırtıklı kâse ve başa yatan, uçları kalkık, parçalı yapraklar."""
    over = SCALP(x, y, z) / CM
    x, y, z = (v / CM for v in HAT.into(x, y, z))
    a = np.arctan2(y, x)
    # Kâse fındığın yüzeyini izler; ağzı sivri dişlidir.
    nut = (np.sqrt((x / 1.06) ** 2 + (y / 1.06) ** 2 + ((z - NUT[2]) / 1.04) ** 2) - 1.0) * 1.05
    teeth = NUT[2] - 0.34 + 0.52 * (1.0 - np.abs(2.0 * np.mod(a * 6 / (2 * math.pi) + 0.2, 1.0) - 1.0)) ** 1.2 + 0.08 * np.sin(a * 2 + 1)
    flare = 0.10 + 0.16 * smoothstep(-0.55, 0.10, z - NUT[2])
    total = smax(np.abs(nut - flare) - 0.075, (z - teeth) * 0.75, 0.07)
    total = cat.smin(total, egg((0, 0, 0.02), (1.05, 1.05, 0.36))(x * CM, y * CM, z * CM) / CM, 0.18)
    far = np.hypot(x, y)
    for k in range(LEAVES):
        for turn, size, wide in ((0.0, 2.95 + 0.14 * math.sin(k * 2.6), 0.50), (0.27, 2.34 + 0.12 * math.cos(k * 1.9), 0.40), (-0.27, 2.28 + 0.12 * math.sin(k * 3.1), 0.40)):
            b = 2 * math.pi * (k + 0.10 * math.sin(k * 2.3)) / LEAVES - 0.35 + turn
            along, across = x * math.cos(b) + y * math.sin(b), -x * math.sin(b) + y * math.cos(b)
            r = np.clip(along / size, 0.0, 1.0)
            lift = 0.13 + 0.34 * smoothstep(0.55, 1.0, r) * (1.0 + 0.4 * math.sin(k * 1.7 + turn * 9)) + 0.06 * np.exp(-(across / 0.09) ** 2)
            half = wide * (1.0 - r) ** 0.72 * (0.85 + 0.5 * r)
            edge = np.maximum(np.maximum(np.abs(across) - half, along - size), 0.45 - along)
            leaf = np.where(far < 3.4, smax(np.abs(over - lift) - 0.080, edge * 0.75, 0.09), 1.0)
            total = cat.smin(total, leaf, 0.09)
    return total * CM


def hat_parts():
    def color(verts, normals):
        q = (verts - HAT.at) @ HAT.axes
        r = np.hypot(q[:, 0], q[:, 1])
        green = mix(tone("yaprak")[None] * (0.90, 0.98, 0.90), tone("yaprak_acik")[None], smoothstep(1.0, 2.3, r)[:, None])
        green = mix(green, np.array((0.90, 0.94, 0.58))[None], (0.60 * smoothstep(1.9, 2.8, r))[:, None])
        green = mix(green, tone("yaprak_acik")[None], (0.65 * smoothstep(0.35, 1.1, q[:, 2]))[:, None])
        # Yaprakların altı koyu kalır.
        under = smoothstep(0.16, 0.02, SCALP(*(verts * CM).T) / CM)
        return green * (1.0 - 0.25 * under * (r > 1.0))[:, None]
    made = [grown(husk, HAT.at - (3.4, 3.4, 3.2), HAT.at + (3.4, 3.4, 1.9), 0.050, 1000, color, "findik_ten", rounds=2,
                  hidden=lambda x, y, z: SCALP(x, y, z) + 0.02 * CM)]
    # Fındığın kendisi: tombul, ucu hafif sivri; ince boyuna çizgiler, tepesinde açık bir leke
    outline = curve([(0.80, -0.62), (1.00, -0.12), (0.98, 0.32), (0.72, 0.76), (0.34, 1.00), (0.12, 1.10), (0.0, 1.13)], 2)
    verts, faces = cat.turned([(max(0.0, r), z) for r, z in outline], 20)
    z = verts[:, 2]
    shell = mix(np.array((0.575, 0.325, 0.185))[None], np.array((0.625, 0.365, 0.215))[None], (np.arange(len(verts)) % 2)[:, None] * np.ones((1, 1)))
    shell = mix(shell, np.array((0.93, 0.76, 0.55))[None], (0.85 * smoothstep(0.90, 1.08, z))[:, None])
    shell = mix(shell, np.array((0.74, 0.47, 0.29))[None], (0.55 * smoothstep(0.35, 0.90, z))[:, None])
    normals = cat.vertex_normals(verts, faces)
    if (normals * verts).sum() < 0:
        faces, normals = faces[:, ::-1], -normals
    # Tepede üst üste binen köşelerin normali yukarı bakar.
    normals[np.hypot(verts[:, 0], verts[:, 1]) < 0.02] = (0, 0, 1)
    seat = Frame(HAT.out(NUT), HAT.axes)
    made.append(part(seat.out(verts), faces, seat.way(normals), shell, "findik_cila"))
    return made


SCARF = np.array((0.52, 0.74, 0.96))
SCARF_PALE = np.array((1.00, 0.97, 0.92))


def scarf_parts():
    """Kalın örgü atkı: boyna dolanan halka, düğüm ve göğse inen iki uç."""
    count, sides, made = 30, 9, []
    angles = np.arange(count) * 2 * math.pi / count
    ways = np.stack([np.sin(angles), -np.cos(angles), np.zeros(count)], axis=1)
    path = np.array((0, 0.02, 5.52)) + ways * (1.92, 1.86, 0) + np.stack([np.zeros(count), np.zeros(count), 0.16 * np.sin(angles + 0.7) - 0.16 * np.cos(angles)], axis=1)
    verts, faces, normals = cat.hoop(path, ways, cat.oval(0.52, 0.58, 2.3, sides))
    # Örgü dilimleri: yol boyunca hafif boğumlar
    turn = np.repeat(np.arange(count), sides)
    middle = np.repeat(path, sides, axis=0)
    verts = middle + (verts - middle) * (1.0 - 0.09 * (turn % 2))[:, None]
    ring = part(verts, faces, normals, SCARF, "findik_kumas")
    made.append(crisp(ring, (np.arange(len(faces)) // (sides * 2) // 4) % 3 == 0, [SCARF, SCARF_PALE]))
    knot = np.array((-0.72, -2.06, 5.06))
    made.append(grown(Blend(egg(knot, (0.60, 0.48, 0.58))), knot - 0.9, knot + 0.9, 0.06, 110, SCARF * 0.97, "findik_kumas", rounds=2))
    for slant, size, wide in ((-0.20, 2.10, 0.52), (0.30, 1.50, 0.48)):
        rows, across = 8, 4
        points = []
        for r in range(rows + 1):
            t = r / rows
            for c in range(across + 1):
                u = c / across * 2 - 1
                points.append((knot[0] + slant * size * t + u * wide * (0.78 + 0.30 * t), 0, knot[2] - 0.15 - size * t))
        spots, normals = on_skin(TRUNK, points, (0, 1, 0), 5.0, 0.20 if slant < 0 else 0.13)
        n = across + 1
        flat = np.tile(np.linspace(-1, 1, n), rows + 1)
        front = spots + normals * (0.15 * np.sqrt(np.clip(1.0 - flat ** 2 * 0.8, 0, 1)))[:, None]
        faces = []
        for r in range(rows):
            for c in range(across):
                a = r * n + c
                faces += [(a, a + 1, a + n + 1), (a, a + n + 1, a + n)]
        total = len(front)
        faces += [tuple(total + i for i in f[::-1]) for f in faces]
        border = [c for c in range(n)] + [r * n + across for r in range(1, rows + 1)] + [rows * n + c for c in range(across - 1, -1, -1)] + [r * n for r in range(rows - 1, 0, -1)]
        # Ucun üstünde açık renkli bir kuşak
        pale = [r in (rows - 2, rows - 3) for r in range(rows) for _ in range(across * 2)] * 2
        for a, b in zip(border, border[1:] + border[:1]):
            faces += [(b, a, total + a), (b, total + a, total + b)]
            pale += [min(a, b) // n in (rows - 2, rows - 3)] * 2
        verts, faces = np.concatenate([front, spots - normals * 0.10]), np.array(faces)
        shown = cat.vertex_normals(verts, faces)
        if (shown[:total] * normals).sum() < 0:
            faces, shown = faces[:, ::-1], -shown
        made.append(crisp(part(verts, faces, shown, SCARF, "findik_kumas"), pale, [SCARF, SCARF_PALE]))
        # Püsküller
        for c in range(4):
            u = (c + 0.5) / 4 * 2 - 1
            top = np.array((knot[0] + slant * size + u * wide * 1.0, 0, knot[2] - 0.15 - size))
            line, _ = on_skin(TRUNK, [top + (u * 0.10 * k, 0, 0.06 - 0.17 * k) for k in range(4)], (0, 1, 0), 5.0, 0.24 if slant < 0 else 0.17)
            made.append(cord(line, np.array((0.085, 0.115, 0.11, 0.06)), SCARF_PALE, "findik_kumas", 4, (False, True)))
    return made


BAG = np.array((0.985, 0.80, 0.42))
BAG_DARK = np.array((0.90, 0.62, 0.30))


def soft_scarf():
    """Atkı; başın altında, düğümün çevresinde ve kıvrımlarında hafif gölgeyle."""
    solid = Blend(TRUNK, SKULL, egg((-0.72, -2.06, 5.06), (0.60, 0.48, 0.58)))
    return [shaded(one, solid, 0.6, 0.30) for one in scarf_parts()]


def bag_parts():
    """Postacı çantası: sol omuzdan sağ kalçaya inen askı, kalp tokalı kapak, içinden taşan mektup."""
    made = []
    normal = unit(np.array((-0.86, -0.62, 0.0)))
    # Askı: gövdeyi eğik bir düzlemde dolanır.
    top, low = np.array((1.35, 0.0, 5.55)), np.array((-2.35, -0.85, 2.35))
    center = np.array((0.0, 0.15, 3.9))
    along = unit(top - low)
    front = unit(np.array((0, -1.0, 0)) - along * -along[1])
    count = 30
    angles = np.arange(count) * 2 * math.pi / count
    rays = np.outer(np.cos(angles), along) + np.outer(np.sin(angles), front)
    spots, ways = [], []
    for ray in rays:
        point, n = on_skin(TRUNK, [center], -ray, 6.0, 0.10)
        spots.append(point[0])
        ways.append(n[0])
    spots, ways = np.array(spots), np.array(ways)
    band = cat.hoop(spots, ways, cat.oval(0.075, 0.21, 3.0, 6))
    made.append(part(*band, BAG_DARK, "findik_kumas"))

    spot, out = on_skin(TRUNK, [(0, 0, 2.45)], -normal, 7.0, 0.42)
    out = unit(out[0] * (1, 1, 0.2))
    right = unit(np.cross(-out, (0, 0, 1.0)))
    place = Frame(spot[0], np.stack([right, -out, np.cross(right, -out)], axis=1))

    def pouch(x, y, z):
        x, y, z = place.into(x, y, z)
        # Dibi bolca, ağzı dar
        wide = 1.0 + 0.10 * np.clip(-z / CM, -1, 1)
        return cat.box(x / wide, y, z, np.array((1.12, 0.40, 0.86)) * CM, 0.36 * CM)

    def flap(x, y, z):
        x, y, z = place.into(x, y, z)
        drop = np.sqrt(np.clip(1.0 - (x / CM / 1.32) ** 2, 0, 1))
        low = (0.30 - 0.62 * drop) * CM
        shell = np.abs(cat.box(x, y, z, np.array((1.20, 0.48, 0.94)) * CM, 0.40 * CM)) - 0.07 * CM
        shell = smax(shell, low - z, 0.06 * CM)
        return smax(shell, y - 0.30 * CM, 0.05 * CM)

    corners = place.out(np.array([(sx * 1.5, sy * 0.8, sz * 1.25) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]))
    made.append(grown(pouch, corners.min(axis=0), corners.max(axis=0), 0.055, 220, BAG, "findik_kumas", rounds=3))
    made.append(grown(flap, corners.min(axis=0), corners.max(axis=0), 0.050, 320, mix(BAG, BAG_DARK, 0.45), "findik_kumas", rounds=3))
    seal = Frame(place.out((0, -0.50, -0.26)), place.axes)
    made.append(pillow(np.array(kalp_cizgisi(0.62, 22)), 0.16, seal, BLUSH * (0.98, 0.80, 0.86), "findik_cila", 2))
    # Mektup: çantanın arkasından başını uzatır, kalp mühürlü
    letter = Frame(place.out((0.22, 0.02, 1.02)), place.axes @ spin((0, 1, 0), -13))
    made.append(slab((0.78, 0.065, 0.58), 0.055, letter, (1.0, 0.985, 0.95), "findik_kumas", 1))
    made.append(pillow(np.array(kalp_cizgisi(0.40, 16)), 0.07, Frame(letter.out((0, -0.06, 0.16)), letter.axes), BLUSH * (0.98, 0.72, 0.80), "findik_cila", 2))
    return made


def book_parts(palm):
    """Görev defteri: pembe kapağında kalp, krem sayfalar, sayfaların üstünde işaretli satırlar.

    Avucun içinde, kol düz sarkarken dik durur: kapağı öne (-y), sayfaları farenin kendine bakar."""
    made = []
    place = Frame(palm + (0.0, -0.36, -0.42), spin((1, 0, 0), 0))
    pink = tone("seker")
    for y in (-0.155, 0.155):
        made.append(slab((0.98, 0.050, 1.26), 0.049, Frame(place.out((0, y, 0)), place.axes), pink, "findik_kumas", 1))
    made.append(slab((0.10, 0.205, 1.26), 0.095, Frame(place.out((-0.93, 0, 0)), place.axes), pink * 0.94, "findik_kumas", 1))
    made.append(slab((0.88, 0.125, 1.17), 0.0, Frame(place.out((0.02, 0, 0)), place.axes), (1.0, 0.975, 0.91), "findik_kumas", 0))
    made.append(pillow(np.array(kalp_cizgisi(0.98, 24)), 0.11, Frame(place.out((0.06, -0.19, 0.06)), place.axes), (1.0, 0.965, 0.93), "findik_kumas", 2))
    # Kapağı bağlayan lastik ve arasındaki kalem
    made.append(cord([place.out((-0.62, -0.225, 1.27 * s)) for s in (-1, -0.5, 0, 0.5, 1)], 0.055, tone("limonata"), "findik_kumas", 5))
    return made


# --- Düğümler ---

def build():
    """ad -> (üst düğüm, eklem yeri cm, eksenler, parçalar)"""
    ears = [EARS[tag] for tag in SIDES]
    everything = Blend(TRUNK, SKULL, husk, *ears)
    nodes = {"govde": (None, (0, 0, 0), None, [shaded(grown(TRUNK, (-3.4, -3.0, 0.1), (3.4, 3.2, 7.2), 0.075, 1050, lambda v, n: fur_color(v, n, False), "findik_tuy",
                                                           hidden=lambda x, y, z: SKULL(x, y, z) + 0.25 * CM), everything)]
                       + soft_scarf() + bag_parts())}
    face = [shaded(head_part(), everything)] + smile_part() + teeth_part() + hat_parts()
    for eye in EYES.values():
        face += eye_part(eye)
    nodes["bas"] = ("govde", (0, 0.10, 6.35), None, face)
    for tag in SIDES:
        nodes[f"kulak_{tag}"] = ("bas", EARS[tag].frame.at, EARS[tag].frame.axes, [shaded(ear_part(EARS[tag]), Blend(SKULL, EARS[tag]), strength=0.30)])
        nodes[f"kapak_{tag}"] = ("bas", EYES[tag].frame.at, EYES[tag].frame.axes, lid_part(EYES[tag]))
        nodes[f"gulus_{tag}"] = ("bas", EYES[tag].frame.at, EYES[tag].frame.axes, beam_part(EYES[tag]))
    # Burnu bıyıklarıyla birlikte titrer.
    nodes["burun"] = ("bas", (0, -3.55, 7.80), None, [nose_part()] + whisker_part())
    pivot, _ = on_skin(SKULL, [MOUTH + (0, 0, 0.10)], (0, 1, 0), 6.0, 0.035)
    nodes["agiz"] = ("bas", pivot[0], None, mouth_part())
    for tag in SIDES:
        nodes[f"kol_{tag}"] = ("govde", SHOULDER[tag], None, arm_part(tag))
        nodes[f"ayak_{tag}"] = ("govde", ANKLE[tag], None, foot_part(tag))
    palm = SHOULDER["sol"] + (0.02, -0.18, -ARM)
    nodes["defter"] = ("kol_sol", palm, None, book_parts(palm))
    first, last, joint = tail_parts()
    nodes["kuyruk"] = ("govde", TAIL[0], None, first)
    nodes["kuyruk_uc"] = ("kuyruk", joint, None, last)
    return nodes


FIRST = {"bas": "findik_ten", "paspas": "kapi_cila", "balon": "kapi_cila", "findik_kapisi": "pirinc", "kapak": "pirinc", "fener": "pirinc"}
"""Düğümün ilk yüzeyi. Godot'un okuyucusu bir modelin ilk yüzeyine bakıp malzemeyi köşe renkli yapmaz; köşe renkli her
malzeme dosyanın en az bir düğümünde ilk sıranın dışında olmalı (denetimi tests/unit/test_findik.gd). Yazmayanlarda tüy önde."""


def to_object(name, at, axes, parts):
    """Parçaları, başlangıç noktası eklemde olan tek bir nesnede toplar; metreye burada çevrilir."""
    axes = np.eye(3) if axes is None else axes
    names = list(dict.fromkeys(one["material"] for one in parts))
    names.sort(key=lambda one: one != FIRST.get(name, "findik_tuy"))
    verts = np.concatenate([(one["verts"] - at) @ axes for one in parts]) * CM
    normals = np.concatenate([one["normals"] @ axes for one in parts])
    color = np.concatenate([one["color"] for one in parts])
    start = np.cumsum([0] + [len(one["verts"]) for one in parts])
    faces = np.concatenate([one["faces"] + first for one, first in zip(parts, start)])
    slots = np.concatenate([np.full(len(one["faces"]), names.index(one["material"])) for one in parts])
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts.tolist(), [], faces.tolist())
    mesh.polygons.foreach_set("use_smooth", np.ones(len(faces), dtype=bool))
    mesh.polygons.foreach_set("material_index", slots.astype(np.int32))
    for one in names:
        mesh.materials.append(shapes.material(one))
    layer = mesh.color_attributes.new("Color", "FLOAT_COLOR", "POINT")
    light = np.where(color[:, :3] <= 0.04045, color[:, :3] / 12.92, ((np.maximum(color[:, :3], 0) + 0.055) / 1.055) ** 2.4)
    layer.data.foreach_set("color", np.concatenate([np.clip(light, 0, 1), color[:, 3:4]], axis=1).astype(np.float32).ravel())
    mesh.color_attributes.active_color_index = mesh.color_attributes.render_color_index = 0
    mesh.normals_split_custom_set_from_vertices(unit(normals).tolist())
    made = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(made)
    return made


def assemble(nodes):
    """ad -> (üst düğüm, eklem yeri cm, eksenler, parçalar) sözlüğünü sahneye kurar."""
    from mathutils import Matrix
    clear_scene()
    made, total = {}, 0
    for name, (_, at, axes, parts) in nodes.items():
        made[name] = to_object(name, np.asarray(at, float), axes, parts)
        count = sum(len(one["faces"]) for one in parts)
        total += count
        print(f"  {name:14s} {count:5d} üçgen")
    world = {name: Matrix.Translation(np.asarray(at, float) * CM) @ (Matrix(np.eye(3) if axes is None else axes).to_4x4()) for name, (_, at, axes, _) in nodes.items()}
    for name, (parent, _, _, _) in nodes.items():
        if parent:
            made[name].parent = made[parent]
            made[name].matrix_local = world[parent].inverted() @ world[name]
        else:
            made[name].matrix_local = world[name]
    used = {slot.name for item in made.values() for slot in item.data.materials}
    print(f"  toplam {total} üçgen, {len(used)} malzeme: {' '.join(sorted(used))}")
    return made


# --- Kapısı ---
# Duvara yaslanan minik ev cephesi. Duvar y = 0'dadır, oda -y yanındadır. Süpürgelik duvardan 2,4 cm çıkar; evin arkası onu
# içine alır, içerinin arka duvarı da önünde durur.

FRONT, BACK = -7.6, -2.75
"""Cephenin yüzü ve içerinin arka duvarı."""
DOOR_WIDE, DOOR_RISE = 6.3, 10.1
"""Boşluğun yarı eni ve yuvarlak üstünün başladığı yükseklik; tepesi ikisinin toplamıdır."""
HINGE = np.array((-6.05, FRONT - 0.35, 0.0))
PLASTER, PLASTER_LOW = np.array((1.00, 0.945, 0.83)), np.array((1.00, 0.82, 0.78))
ROOF, ROOF_DARK, ICING = np.array((0.97, 0.52, 0.60)), np.array((0.86, 0.36, 0.47)), np.array((1.00, 0.965, 0.92))
WOOD, WOOD_DARK = np.array((0.90, 0.69, 0.51)), np.array((0.74, 0.50, 0.36))
MINT, MINT_DARK = np.array((0.70, 0.94, 0.85)), np.array((0.54, 0.84, 0.74))


def outline_field(line):
    """Kapalı çokgene düzlemdeki uzaklık (cm); içeride eksi."""
    line = np.asarray(line, float)

    def far(u, v):
        best, inside = np.full(np.shape(u), 1e9), np.zeros(np.shape(u), bool)
        for a, b in zip(line, np.roll(line, -1, axis=0)):
            way = b - a
            t = np.clip(((u - a[0]) * way[0] + (v - a[1]) * way[1]) / max(way @ way, 1e-9), 0, 1)
            best = np.minimum(best, np.hypot(u - a[0] - way[0] * t, v - a[1] - way[1] * t))
            if a[1] != b[1]:
                inside ^= ((a[1] > v) != (b[1] > v)) & (u < (b[0] - a[0]) * (v - a[1]) / (b[1] - a[1]) + a[0])
        return np.where(inside, -best, best)
    return far


def plate(line, low, high, corner, frame=HERE):
    """(x, z) dış hattı y boyunca low-high arası uzatılmış, bütün kenarları yuvarlak levha."""
    far, middle, half = outline_field(line), (low + high) / 2, (high - low) / 2

    def field(x, y, z):
        u, v, w = (one / CM for one in frame.into(x, y, z))
        a, b = far(u, w) + corner, np.abs(v - middle) - half + corner
        return (np.minimum(np.maximum(a, b), 0) + np.hypot(np.maximum(a, 0), np.maximum(b, 0)) - corner) * CM
    return field


def arch_line(wide, rise, low=0.0, steps=14):
    """Üstü yarım daire kapı dış hattı: sağ alttan başlar, tepeden dolanıp sol alta iner."""
    turn = np.linspace(0, math.pi, steps + 1)
    return [(wide, low)] + [(wide * math.cos(a), rise + wide * math.sin(a)) for a in turn] + [(-wide, low)]


def heart_line(size, count=24):
    return np.array(kalp_cizgisi(size, count))


def mesh_of(verts, faces, normals, color, material):
    """Üçgenlerin yönünü normallere uydurup parça yapar."""
    verts, faces, normals = np.asarray(verts, float), np.asarray(faces, int), np.asarray(normals, float)
    flat = np.cross(verts[faces[:, 1]] - verts[faces[:, 0]], verts[faces[:, 2]] - verts[faces[:, 0]])
    turned = (flat * normals[faces].sum(axis=1)).sum(axis=1) < 0
    faces[turned] = faces[turned][:, ::-1]
    return part(verts, faces, unit(normals), color(verts) if callable(color) else color, material)


def sheet(rows, columns, closed=False):
    """rows x columns köşeli ızgaranın üçgenleri."""
    faces = []
    for r in range(rows - 1):
        for c in range(columns if closed else columns - 1):
            a, b = r * columns + c, r * columns + (c + 1) % columns
            faces += [(a, b, b + columns), (a, b + columns, a + columns)]
    return faces


def outward(line):
    """Kapalı dış hattın her köşesinde dışa bakan yön; köşede iki kenara da eşit uzaklık kalacak boyda."""
    line = np.asarray(line, float)
    ahead, behind = unit(np.roll(line, -1, axis=0) - line), unit(line - np.roll(line, 1, axis=0))
    area = (line[:, 0] * np.roll(line[:, 1], -1) - np.roll(line[:, 0], -1) * line[:, 1]).sum()
    side = 1.0 if area > 0 else -1.0
    a, b = np.stack([ahead[:, 1], -ahead[:, 0]], axis=1) * side, np.stack([behind[:, 1], -behind[:, 0]], axis=1) * side
    return (a + b) / np.maximum(1.0 + (a * b).sum(axis=1), 0.35)[:, None]


def board(line, low, high, corner, color, material):
    """Dışbükey (x, z) dış hattından, kenarları yuvarlak tahta; y boyunca low-high arası."""
    line = np.asarray(line, float)
    n, out = len(line), outward(line)
    inner = line - out * corner
    rows = [(inner, low, None), (line, low + corner, out), (line, high - corner, out), (inner, high, None)]
    verts = np.concatenate([np.stack([flat[:, 0], np.full(n, y), flat[:, 1]], axis=1) for flat, y, _ in rows])
    normals = np.concatenate([np.tile((0.0, -1.0 if y == low else 1.0, 0.0), (n, 1)) if way is None else np.stack([way[:, 0], np.zeros(n), way[:, 1]], axis=1) for _, y, way in rows])
    faces = sheet(4, n, True) + [(first, first + k, first + k + 1) for first in (0, 3 * n) for k in range(1, n - 1)]
    return mesh_of(verts, faces, unit(normals), color, material)


OPENING = plate(arch_line(DOOR_WIDE, DOOR_RISE, -3.0), FRONT - 4.0, 3.0, 0.4)
STONES = [(side * x, FRONT + 0.15, z, r) for side in (-1, 1) for x, z, r in ((10.0, 0.8, 1.20), (8.6, 0.6, 0.95), (9.7, 2.4, 0.90))]
STONE_TONES = np.array(((0.86, 0.80, 0.94), (1.00, 0.80, 0.72), (0.96, 0.88, 0.80), (0.80, 0.88, 0.96), (0.99, 0.74, 0.80), (0.84, 0.82, 0.95)))


def pebbles(x, y, z):
    return np.min([egg(one[:3], (one[3], 0.62, one[3] * 0.80))(x, y, z) for one in STONES], axis=0)


def house_field():
    line = [(-10.3, -0.5), (-10.75, 4.0), (-10.75, 9.0), (-10.4, 16.4), (0.0, 24.2), (10.4, 16.4), (10.75, 9.0), (10.75, 4.0), (10.3, -0.5)]
    s = Blend(plate(line, FRONT, 1.5, 1.15))
    s.cut(OPENING, 0.5)
    return s.add(pebbles, 0.20)


SLOPE = np.array((12.35, 9.35))
RIDGE = np.array((0.0, 25.3))
"""Çatının tepesi ve saçağa inişi (x, z)."""


def roof_field(x, y, z):
    """Tombul çatı: iki yana inen, üst üste binmiş üç sıra kiremit basamağı; tepesi ve saçakları yuvarlak."""
    u, v, w = np.abs(x) / CM, y / CM, z / CM
    size = math.hypot(*SLOPE)
    way = SLOPE * (1, -1) / size
    along = u * way[0] + (w - RIDGE[1]) * way[1]
    over = u * -way[1] + (w - RIDGE[1]) * way[0]
    t = np.clip(along, 0, size)
    step = np.mod(t / size * 3.0, 1.0)
    thick = 0.86 + 0.52 * smoothstep(0.0, 0.88, step) * smoothstep(1.0, 0.94, step)
    # Tepenin ve saçağın ötesinde uzaklık uçtan ölçülür: iki uç da yuvarlanır.
    flat = np.where((along > 0) & (along < size), np.abs(over) - thick, np.hypot(along - t, over) - thick)
    low = np.hypot(np.maximum(flat + 0.75, 0), np.maximum(np.abs(v + 3.2) - 5.75 + 0.75, 0)) + np.minimum(np.maximum(flat + 0.75, np.abs(v + 3.2) - 5.75 + 0.75), 0) - 0.75
    return low * CM


def wall_only(x, y, z):
    """Duvarın içinde kalan yüzler atılır."""
    return -y - 0.02 * CM


def wall_part():
    """Sıvalı ön yüz: kapı boşluğundan dış hatta doğru hafif bombeli, kenarları yuvarlak; yanları duvara kadar iner."""
    arch = np.array(arch_line(DOOR_WIDE + 0.30, DOOR_RISE, -0.2, 14))
    half = [(10.3, -0.2), (10.75, 3.6), (10.85, 8.0), (10.7, 12.4), (10.4, 16.3), (7.8, 18.25), (5.2, 20.2), (2.6, 22.15), (0.0, 24.1)]
    line = np.array(half + [(-x, z) for x, z in half[-2::-1]])
    ahead = np.gradient(line, axis=0)
    out = unit(np.stack([ahead[:, 1], -ahead[:, 0]], axis=1))
    inner, n = line - out * 1.1, len(line)
    rows = [(arch, FRONT, None), (arch * 0.45 + inner * 0.55, FRONT - 0.30, None), (inner, FRONT, None), (line, FRONT + 1.1, out), (line, 0.0, out)]
    verts = np.concatenate([np.stack([flat[:, 0], np.full(n, y), flat[:, 1]], axis=1) for flat, y, _ in rows])
    normals = np.concatenate([np.tile((0.0, -1.0, 0.0), (n, 1)) if way is None else np.stack([way[:, 0], np.zeros(n), way[:, 1]], axis=1) for _, _, way in rows])
    normals[2 * n:3 * n, (0, 2)] = out * 0.35
    return mesh_of(verts, sheet(5, n), normals, lambda v: mix(PLASTER_LOW[None], PLASTER[None], smoothstep(-1.0, 9.0, v[:, 2])[:, None]), "kapi_mat")


def icing_part(side):
    """Çatının önündeki krem fırfır: üstü düz, altı yan yana tombul damlalar."""
    size, way = math.hypot(*SLOPE), SLOPE * (1, -1) / math.hypot(*SLOPE)
    down, waves, steps = np.array((way[1], -way[0])), 7, 5
    t = np.linspace(0, 1, waves * steps + 1)
    drop = np.abs(np.sin(np.pi * waves * t)) ** 0.75
    rows = [(np.full(len(t), -0.25), -8.95, 0.5), (0.42 + 0.35 * drop, -9.28, 0.0), (0.72 + 0.66 * drop, -9.16, -0.7), (0.80 + 0.72 * drop, -8.80, -1.6)]
    verts, normals = [], []
    for under, y, lean in rows:
        flat = RIDGE + way * (t * (size + 0.5))[:, None] + down * under[:, None]
        verts.append(np.stack([side * flat[:, 0], np.full(len(t), y), flat[:, 1]], axis=1))
        normals.append(np.tile((-side * down[0] * lean, -1.0, -down[1] * lean), (len(t), 1)))
    return mesh_of(np.concatenate(verts), sheet(4, len(t)), unit(np.concatenate(normals)), ICING, "kapi_cila")


def facade_parts():
    """Yerinde duran cephe: duvar, taşlar, çatı ve fırfırı, kapı kasası, içerisi, posta kutusu, saksı, fenerin kolu."""
    house = house_field()
    solid = Blend(house, roof_field)
    made = [shaded(wall_part(), solid, 1.6, 0.34)]
    for one, color in zip(STONES, STONE_TONES):
        made.append(shaded(bead(one[:3], (one[3], 0.62, one[3] * 0.80), color, "kapi_mat", 4), house, 0.5, 0.25))

    def roof_color(v, n):
        size = math.hypot(*SLOPE)
        along = (np.abs(v[:, 0]) * SLOPE[0] - (v[:, 2] - RIDGE[1]) * SLOPE[1]) / size
        step = np.mod(np.clip(along / size, 0, 0.999) * 3.0, 1.0)
        return mix(ROOF_DARK[None], ROOF[None], (0.35 + 0.65 * smoothstep(0.0, 0.45, step))[:, None])
    made.append(shaded(grown(roof_field, (-14.6, -9.4, 13.4), (14.6, 1.0, 27.6), 0.17, 440, roof_color, "kapi_cila", hidden=wall_only, mirror=True, rounds=3), solid, 1.2, 0.25))
    made += [shaded(icing_part(side), roof_field, 0.6, 0.15) for side in SIDES.values()]

    # Kapı kasası: kalın ahşap kemer, altında eşik
    arch = np.array([(x * 1.105, FRONT - 0.22, z) for x, z in arch_line(DOOR_WIDE, DOOR_RISE, -0.4, 16)])
    grain = lambda v: mix(WOOD_DARK[None], WOOD[None], (0.62 + 0.38 * np.sin(v[:, 2] * 1.9 + v[:, 0] * 0.8))[:, None])  # noqa: E731
    made.append(cord(arch, 0.88, grain, "kapi_cila", 8, (False, False)))
    made.append(slab((7.3, 0.95, 0.42), 0.30, Frame((0, FRONT - 0.35, 0.40)), WOOD * 0.95, "kapi_cila", 1))

    # İçerisi: sıcak ışıklı minik oda
    line = np.array(arch_line(DOOR_WIDE + 0.12, DOOR_RISE, 0.55, 12))
    deep = np.array((FRONT + 0.25, (FRONT + BACK) / 2, BACK))
    n = len(line)
    verts = np.concatenate([np.stack([line[:, 0], np.full(n, y), line[:, 1]], axis=1) for y in deep] + [np.array([[0.0, BACK, 8.2]])])
    faces = [f for r in range(2) for i in range(n) for f in ((r * n + i, r * n + (i + 1) % n, r * n + n + (i + 1) % n), (r * n + i, r * n + n + (i + 1) % n, r * n + n + i))]
    faces += [(2 * n + i, 2 * n + (i + 1) % n, 3 * n) for i in range(n)]
    faces = np.array(faces)
    inward = np.cross(verts[faces[:, 1]] - verts[faces[:, 0]], verts[faces[:, 2]] - verts[faces[:, 0]])
    turned = (inward * (np.array((0.0, FRONT, 8.0)) - verts[faces[:, 0]])).sum(axis=1) < 0
    faces[turned] = faces[turned][:, ::-1]
    glow = np.exp(-((verts[:, 0] / 5.5) ** 2 + ((verts[:, 2] - 9.0) / 6.5) ** 2)) * smoothstep(FRONT, BACK, verts[:, 1])
    made.append(part(verts, faces, cat.vertex_normals(verts, faces), mix(np.array((0.72, 0.40, 0.30))[None], np.array((1.00, 0.86, 0.62))[None], glow[:, None]), "kapi_ic"))
    # Arka duvarında kalp biçiminde gece lambası, çevresinde yıldız ışıklar
    made.append(pillow(heart_line(2.3, 16), 0.30, Frame((0, BACK - 0.02, 12.7)), (1, 1, 1), "kapi_isik", 2))
    star = np.array([((0.52 if k % 2 == 0 else 0.26) * math.sin(math.pi * k / 5), (0.52 if k % 2 == 0 else 0.26) * math.cos(math.pi * k / 5)) for k in range(10)])
    for x, z in ((-4.3, 11.6), (-2.7, 14.1), (0.0, 15.3), (2.7, 14.1), (4.3, 11.6)):
        made.append(pillow(star, 0.20, Frame((x, BACK - 0.02, z)), (1, 1, 1), "kapi_isik", 1, 0.6))

    # Kapının üstünde kabartma kalp
    made.append(pillow(heart_line(3.4, 22), 0.85, Frame((0, FRONT - 0.10, 19.9)), (0.96, 0.42, 0.52), "kapi_cila", 3))

    # Posta kutusu: gök mavisi, yuvarlak üstlü; ağzından mektup taşar
    box = Frame((-9.55, FRONT - 0.75, 6.4))
    made.append(shaded(grown(plate(arch_line(1.30, 0.55, -1.5, 10), -1.05, 0.9, 0.34, box), box.at - (1.9, 1.5, 2.1), box.at + (1.9, 1.3, 2.5), 0.09, 190, lambda v, n: SCARF * (0.98, 0.99, 0.99), "kapi_cila", rounds=3), house, 0.6, 0.3))
    made.append(slab((0.80, 0.07, 0.62), 0.06, Frame(box.out((0.12, -0.35, 1.85)), spin((0, 1, 0), 12)), (1.0, 0.985, 0.95), "kapi_mat", 0))
    made.append(slab((0.86, 0.10, 0.14), 0.09, Frame(box.out((0, -1.04, 0.72))), SCARF_PALE, "kapi_cila", 0))
    made.append(pillow(heart_line(1.15, 14), 0.22, Frame(box.out((0, -1.0, -0.42))), (0.97, 0.52, 0.60), "kapi_cila", 2))

    # Saksı: pembe, dolgun kenarlı; içinde küçük bir çiçek kümesi
    pot = np.array((9.55, FRONT - 1.0, 0.0))
    verts, faces = cat.turned([(0.0, 0.02), (0.80, 0.02, 0.10), (1.05, 1.45, 0.10), (1.25, 1.50), (1.25, 1.95), (0.95, 1.95), (0.0, 1.75)], 11)
    normals = cat.vertex_normals(verts, faces)
    if (normals * (verts - (0, 0, 1.0))).sum() < 0:
        faces, normals = faces[:, ::-1], -normals
    made.append(part(verts + pot, faces, normals, (0.98, 0.66, 0.58), "kapi_cila"))
    bush = Blend(*[egg(pot + one[:3], np.full(3, one[3])) for one in ((0, 0, 2.5, 1.15), (-0.75, -0.25, 2.9, 0.80), (0.75, -0.20, 2.8, 0.85), (0.1, 0.15, 3.5, 0.85))])
    made.append(grown(bush, pot + (-2.2, -1.9, 1.5), pot + (2.2, 1.9, 5.0), 0.12, 160, lambda v, n: mix(tone("yaprak")[None], tone("yaprak_acik")[None], smoothstep(1.8, 4.0, v[:, 2])[:, None]), "kapi_mat", rounds=2))
    for x, y, z, r, color in ((-0.85, -0.95, 3.25, 0.40, (1.0, 0.98, 0.95)), (0.65, -1.02, 2.95, 0.42, (0.99, 0.62, 0.72)), (0.05, -0.80, 3.95, 0.44, (1.0, 0.90, 0.55)), (-0.1, -1.18, 2.60, 0.36, (0.99, 0.62, 0.72))):
        made.append(bead(pot + (x, y, z), (r, r * 0.75, r), color, "kapi_mat", 3))

    # Fenerin kıvrık kolu
    hook = LANTERN
    made.append(cord([(hook[0], FRONT + 0.1, hook[2] - 0.6), (hook[0], FRONT - 0.65, hook[2] + 0.1), (hook[0], FRONT - 1.05, hook[2] + 0.75), (hook[0], hook[1], hook[2] + 0.55), (hook[0], hook[1] - 0.02, hook[2])],
                     0.17, (1, 1, 1), "pirinc", 6))
    made.append(bead((hook[0], FRONT + 0.05, hook[2] - 0.6), (0.52, 0.22, 0.52), (1, 1, 1), "pirinc", 4))
    # Çatının tepesinde fındık süsü
    made.append(bead((0, -8.0, 27.25), (0.95, 0.90, 1.05), lambda v: mix(np.array((0.60, 0.34, 0.20))[None], np.array((0.86, 0.62, 0.40))[None], smoothstep(27.4, 28.3, v[:, 2])[:, None]), "kapi_cila", 5))
    for k in range(5):
        a = 2 * math.pi * k / 5 - math.pi / 2
        root = np.array((0, -8.0, 26.55))
        out = np.array((math.cos(a), math.sin(a), 0.0))
        made.append(bead(root + out * 0.80, (0.62, 0.26, 0.40), tone("yaprak_acik") * (0.92, 0.98, 0.90), "kapi_cila", 3, spin((0, 0, 1), math.degrees(a)) @ spin((0, 1, 0), 18)))
    return made


LANTERN = np.array((9.55, FRONT - 1.35, 14.3))
"""Fenerin asıldığı çengel."""


def leaf_parts():
    """Kapak: dört tahtadan yuvarlak üstlü kapı, ortasında ışıklı kalp pencere, pirinç tokmak ve menteşeler."""
    low, high, wide = FRONT - 0.80, FRONT + 0.15, DOOR_WIDE - 0.18
    edges, made = (-wide, -3.05, 0.0, 3.05, wide), []
    for k, (a, b) in enumerate(zip(edges, edges[1:])):
        turn = np.linspace(math.acos(np.clip(b / wide, -1, 1)), math.acos(np.clip(a / wide, -1, 1)), 6 if k in (0, 3) else 4)
        line = [(a, 0.62), (b, 0.62)] + [(wide * math.cos(t), DOOR_RISE + wide * math.sin(t)) for t in turn]
        tint = MINT * (1.0, 0.97, 1.03, 0.99)[k]
        plank = board(line, low, high, 0.24, lambda v, tint=tint: mix(MINT_DARK[None], tint[None], (0.55 + 0.45 * smoothstep(0.0, 6.0, v[:, 2]))[:, None]), "kapi_cila")
        behind = plank["verts"][plank["faces"]][:, :, 1].mean(axis=1) > high - 0.20
        made += [pick(plank, ~behind), pick(plank, behind, color=np.array((1.0, 1.0, 1.0)), material="kapi_arka")]
    # Pencerenin dolgun krem çerçevesi ve camı iki yüzde de vardır.
    middle = np.array((0.0, 0.0, 10.4))
    for y, way, count in ((low, 0, 26), (high, 180, 14)):
        heart = heart_line(4.9, count)
        out = unit(outward(heart))
        loop = np.stack([heart[:, 0], np.full(len(heart), y), heart[:, 1]], axis=1) + middle
        verts, faces, normals = cat.hoop(loop, np.stack([out[:, 0], np.zeros(len(out)), out[:, 1]], axis=1), cat.oval(0.50, 0.40, 2.0, 5))
        made.append(part(verts, faces, normals, ICING, "kapi_cila"))
        made.append(pillow(heart * 0.97, 0.30, Frame(middle + (0, y, 0), spin((0, 0, 1), way)), (1, 1, 1), "kapi_isik", 2))
    # Tokmak iki yanda da vardır.
    for y, way, rows in ((low, -1, 6), (high, 1, 4)):
        made.append(bead((4.55, y + way * 0.50, 6.6), (0.74, 0.70, 0.74), (1, 1, 1), "pirinc", rows))
    # Menteşeler: ucu yuvarlak kuşaklar
    for z, size in ((3.4, 2.9), (13.2, 1.9)):
        made.append(cord([(-6.0, low - 0.02, z), (-6.0 + size, low - 0.05, z)], 0.25, (1, 1, 1), "pirinc", 6, (True, False)))
        made.append(bead((-5.8 + size, low, z), (0.52, 0.30, 0.52), (1, 1, 1), "pirinc", 5))
    return made


def lantern_parts():
    """Asılı fener: pirinç kapak ve taban, arasında ışık saçan tombul cam."""
    x, y, z = LANTERN
    made = [bead((x, y, z - 2.15), (1.12, 1.12, 1.35), (1, 1, 1), "kapi_isik", 6)]
    for outline in ([(0.0, 0.02), (0.30, 0.0), (0.42, -0.35), (1.32, -1.00), (1.34, -1.18), (0.0, -1.12)], [(0.0, -3.00), (1.02, -3.04), (1.00, -3.32), (0.36, -3.50), (0.0, -3.80)]):
        verts, faces = cat.turned(outline, 11)
        normals = cat.vertex_normals(verts, faces)
        middle = np.array((0, 0, np.mean([one[1] for one in outline])))
        if (normals * (verts - middle)).sum() < 0:
            faces, normals = faces[:, ::-1], -normals
        made.append(part(verts + LANTERN, faces, normals, (1, 1, 1), "pirinc"))
    made.append(cord([(x + 0.22 * math.cos(a), y, z + 0.10 + 0.24 * math.sin(a)) for a in np.linspace(-0.5, math.pi + 0.5, 6)], 0.09, (1, 1, 1), "pirinc", 4, (False, False)))
    return made


MAT = np.array((0.0, -14.4, 0.0))


def mat_parts():
    """Paspas: tarak kenarlı oval, ortasında kalp."""
    up = spin((1, 0, 0), -90)

    def ring(wide, deep, waves, size, count):
        a = np.arange(count) * 2 * math.pi / count
        r = 1.0 + size * np.abs(np.sin(a * waves / 2)) if waves else np.ones(count)
        return np.stack([np.cos(a) * wide * r, np.sin(a) * deep * r], axis=1)
    return [pillow(ring(6.6, 4.05, 12, 0.080, 36), 0.42, Frame(MAT, up), (0.98, 0.66, 0.74), "kapi_mat", 2, 0.10),
            pillow(ring(5.5, 3.15, 0, 0, 24), 0.17, Frame(MAT + (0, 0, 0.36), up), (1.0, 0.95, 0.88), "kapi_mat", 1, 0.06),
            pillow(heart_line(3.5, 18), 0.18, Frame(MAT + (0, 0, 0.50), up), (0.97, 0.50, 0.58), "kapi_cila", 2, 0.25)]


BALLOON = np.array((0.0, -6.4, 30.2))
"""Söyleyeceği olduğunu haber veren balonun sivri ucu."""


def balloon_parts():
    """Pembe konuşma balonu ve içinde krem ünlem; noktası kalptir."""
    middle = BALLOON + (0, 0, 4.0)
    bubble = Blend(egg(middle, (3.35, 1.25, 2.95))).add(stick(middle + (-0.2, 0, -2.0), BALLOON, 1.0, 0.16), 0.7)
    made = [grown(bubble, middle - (4, 2, 4.6), middle + (4, 2, 3.6), 0.16, 250, lambda v, n: mix(np.array((0.95, 0.40, 0.54))[None], np.array((1.0, 0.58, 0.68))[None], smoothstep(-3.0, 2.0, v[:, 2] - middle[2])[:, None]), "kapi_cila", rounds=2)]
    made.append(cord([middle + (0, -1.18, 1.75), middle + (0, -1.30, 0.6), middle + (0, -1.26, -0.45)], np.array((0.58, 0.50, 0.36)), (1.0, 0.985, 0.95), "kapi_mat", 7))
    made.append(pillow(heart_line(1.25, 14), 0.30, Frame(middle + (0, -1.08, -1.55)), (1.0, 0.985, 0.95), "kapi_mat", 2))
    return made


# --- Dosyalar ---

def findik(folder):
    assemble(build())
    write_glb(folder / "findik.glb", True)


def findik_kapagi(folder):
    """Kapının oynayan parçaları. Başlangıç noktası cephenin başlangıcıyla aynıdır: duvarın dibi, kapının ortası."""
    house = Blend(house_field(), roof_field)
    assemble({
        "kapak": (None, HINGE, None, leaf_parts()),
        "fener": (None, LANTERN, None, lantern_parts()),
        "paspas": (None, MAT, None, [shaded(one, house, 1.0, 0.2) for one in mat_parts()]),
        "balon": (None, BALLOON, None, balloon_parts()),
    })
    write_glb(folder / "findik_kapagi.glb", True)


def findik_kapisi(folder):
    """Duvara yaslanan sabit cephe (Fixture). Çarpışmasının tepesi eğiktir: üstüne sıçrayan kedi önüne kayar, takılmaz."""
    made = assemble({"findik_kapisi": (None, (0, 0, 0), None, facade_parts())})["findik_kapisi"]
    for key, value in {"malzeme": "ahsap", "katman": "sabit"}.items():
        made[key] = value
    corners = [(x * 11.4, y, z) for x in (-1, 1) for y, z in ((0, 0), (0, 27.0), (FRONT - 0.9, 0), (FRONT - 0.9, 15.5))]
    faces = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (1, 5, 7, 3), (0, 2, 6, 4)]
    mesh = bpy.data.meshes.new("carpisma_0")
    mesh.from_pydata([tuple(v * CM for v in one) for one in corners], [], faces)
    bpy.context.collection.objects.link(bpy.data.objects.new("carpisma_0", mesh))
    write_glb(folder / "findik_kapisi.glb", True)


BUILDS = {"findik": findik, "findik_kapagi": findik_kapagi, "findik_kapisi": findik_kapisi}


def main():
    arguments = sys.argv[sys.argv.index("--") + 1:]
    folder = Path(arguments[0]).resolve()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for name in arguments[1:] or BUILDS:
        BUILDS[name](folder)
        print("YAZILDI", folder / f"{name}.glb")


if __name__ == "__main__":
    main()
