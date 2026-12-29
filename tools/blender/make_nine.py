"""Pamuk Nine'yi üretir: yüz, saç, elbise, kıyafet takımlarının parçaları, iskelet ve yüz ifadeleri.

Yumuşak yerler (gövde, el, terlik) uzaklık alanlarıyla (SDF) tarif edilip tek yüzeye kaynatılır; yüz, etek ve saç gibi
akışı önemli yerler düzenli ızgaradır. Ağırlıklar konuma göre hesaplanır, bu yüzden üst üste giyilenler birlikte hareket eder.

Kıyafetler aynı gövdede değişir: kumaşların köşelerine yalnızca gölge yazılır, rengi ve deseni oyunda boya kaplarından gelir
(Part.dyed, dress.gdshader); şal, hırka kenarı, kedi yüzlü göğüslük, fiyonk gibi ekler ayrı düğümlerdir ve
game/nine/nine_look.gd'deki tabloya göre açılıp kapanır.

Kullanım: blender --background --factory-startup --python tools/blender/make_nine.py -- assets/nine
"""

import json
import math
import struct
import sys
from functools import lru_cache
from pathlib import Path

import bmesh
import bpy
import numpy as np
import openvdb as vdb
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kawaii  # noqa: E402
import shapes  # noqa: E402

# Renkler köşelere boyanır; malzeme yalnızca parlaklığı belirler. ad -> (sRGB renk, pürüzlülük, metal, saydamlık)
shapes.PALETTE.update({
    "nine_ten": ((0.955, 0.715, 0.585), 0.62, 0.0, 1.0),
    "nine_goz": ((0.985, 0.970, 0.945), 0.10, 0.0, 1.0),
    "nine_agiz": ((0.420, 0.120, 0.130), 0.35, 0.0, 1.0),
    "nine_sac": ((0.970, 0.965, 0.955), 0.85, 0.0, 1.0),
    "nine_koyu": ((0.200, 0.120, 0.090), 0.60, 0.0, 1.0),
    "nine_tel": ((0.860, 0.650, 0.300), 0.30, 0.9, 1.0),
    "nine_cam": ((0.900, 0.960, 0.980), 0.03, 0.0, 0.10),
    "nine_elbise": ((1.000, 0.800, 0.850), 0.90, 0.0, 1.0),
    "nine_ust": ((1.000, 0.800, 0.850), 0.90, 0.0, 1.0),
    "nine_onluk": ((1.000, 0.965, 0.915), 0.92, 0.0, 1.0),
    "nine_sal": ((1.000, 0.690, 0.770), 0.95, 0.0, 1.0),
    "nine_kumas": ((0.930, 0.890, 0.810), 0.95, 0.0, 1.0),
    "nine_orgu": ((1.000, 0.780, 0.420), 0.95, 0.0, 1.0),
    "nine_astar": ((0.400, 0.260, 0.360), 1.00, 0.0, 1.0),
    "nine_inci": ((0.970, 0.950, 0.920), 0.18, 0.0, 1.0),
    "nine_sis": ((0.760, 0.550, 0.330), 0.50, 0.0, 1.0),
})

HEAD = np.array([0.0, 0.030, 1.228])
"""Başın ortası; yüz ve saç bu noktaya göre tarif edilir."""

# Takımla değişen kumaşların boya kapları ve modeldeki (ilk takımın) renkleri. Sıraları nine_look.gd'dekiyle aynıdır.
DYES = {
    "nine_elbise": ((1.000, 0.800, 0.850), (0.970, 0.590, 0.690)),  # elbise, etek ucundaki şerit
    "nine_ust": ((1.000, 0.800, 0.850), (1.000, 0.880, 0.910)),  # kollar ve sırt (elbise ya da hırka), hırkanın kenarı
    "nine_onluk": ((1.000, 0.965, 0.915), (1.000, 0.740, 0.800), (1.000, 0.980, 0.965), (0.960, 0.460, 0.540)),  # önlük, fırfır, yaka ve dantel, kuşak
    "nine_sal": ((1.000, 0.690, 0.770), (1.000, 0.900, 0.910), (0.960, 0.460, 0.540)),  # şal, kenarı, topuzun bağı
    "nine_kumas": ((1.000, 0.970, 0.950), (0.960, 0.520, 0.600), (1.000, 0.975, 0.960), (0.960, 0.420, 0.500)),  # çorap, terlik, tüy, fiyonklar
}


PLAIN = 8.0
"""Deseni olmayan yüzlerin UV değeri; dress.gdshader burayı düz boyar. Desenli yerde UV metredir ve hep bundan küçüktür."""

# İki yüzü de görünen ince kumaşlar.
THIN = ("nine_sal", "nine_onluk", "nine_cam")


def tone(name):
    return np.array(shapes.PALETTE[name][0])


def dye(paint, slot):
    """Kumaşın slot numaralı boya kabının modeldeki rengi."""
    return np.array(DYES[paint][slot - 1])


# --- Küçük matematik ---------------------------------------------------------------

def smooth(low, high, value):
    t = np.clip((np.asarray(value, float) - low) / (high - low), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def mix(a, b, t):
    return np.asarray(a) * (1.0 - t) + np.asarray(b) * t


def unit(vectors):
    vectors = np.asarray(vectors, float)
    return vectors / np.maximum(np.linalg.norm(vectors, axis=-1, keepdims=True), 1e-12)


def spline(points, steps=6):
    """Noktalardan geçen yumuşak eğri (Catmull-Rom); her satır istenen sayıda bileşen taşıyabilir."""
    p = np.asarray(points, float)
    p = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    made = []
    for a, b, c, d in zip(p, p[1:], p[2:], p[3:]):
        for t in np.arange(steps) / steps:
            made.append((2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3) / 2)
    return np.array(made + [p[-2]])


# --- Uzaklık alanları ----------------------------------------------------------------

def ball(p, center, radius):
    return np.linalg.norm(p - np.asarray(center), axis=-1) - radius


def egg(p, center, radii):
    q, r = p - np.asarray(center), np.asarray(radii)
    near, far = np.linalg.norm(q / r, axis=-1), np.linalg.norm(q / (r * r), axis=-1)
    return near * (near - 1.0) / np.maximum(far, 1e-9)


def stick(p, a, b, ra, rb=None):
    """Uçları yuvarlak, incelen çubuk."""
    a, b, rb = np.asarray(a, float), np.asarray(b, float), ra if rb is None else rb
    along = b - a
    t = np.clip(((p - a) @ along) / max(along @ along, 1e-12), 0.0, 1.0)
    return np.linalg.norm(p - a - t[..., None] * along, axis=-1) - (ra + (rb - ra) * t)


def rope(p, points, radii):
    """Bir yol boyunca kalınlığı değişen boru."""
    best = None
    for a, b, ra, rb in zip(points, points[1:], radii, radii[1:]):
        near = stick(p, a, b, ra, rb)
        best = near if best is None else np.minimum(best, near)
    return best


def join(a, b, soft):
    """İki biçimi yumuşak bir geçişle birleştirir."""
    h = np.maximum(soft - np.abs(a - b), 0.0) / soft
    return np.minimum(a, b) - h * h * soft * 0.25


def carve(a, b, soft):
    """a biçiminden b'yi yumuşak kenarla oyar."""
    h = np.maximum(soft - np.abs(a + b), 0.0) / soft
    return np.maximum(a, -b) + h * h * soft * 0.25


# --- Yüzey parçaları -----------------------------------------------------------------

class Part:
    """Tek malzemeli yüzey: noktalar, yüzler, köşe renkleri, UV, kemik ağırlıkları ve biçimler (blend shape)."""

    def __init__(self, points, faces, paint, color=None, uv=None):
        self.points = np.asarray(points, float).reshape(-1, 3)
        self.faces = [tuple(int(i) for i in face) for face in faces]
        self.paint = paint
        count = len(self.points)
        self.color = np.broadcast_to(tone(paint) if color is None else np.asarray(color, float), (count, 3)).copy()
        self.uv = uv  # yüz köşesi başına (toplam köşe, 2)
        self.weights = {}
        self.keys = {}
        # Oyunda kıyafetle değişen renk: hangi boya kabından boyandığı (0: rengi hiç değişmez) ve modeldeki rengi.
        self.slot, self.base = 0, None
        # Elle verilen yüzey yönleri ve kendi biçimindeki yönün payı; verilmezse örgünün kendi yönleri kullanılır.
        self.normals, self.shaded = None, None

    def dyed(self, slot, base=None):
        """Parçanın rengi oyunda slot numaralı boyayla (dress.gdshader, dye_1...) değişir. base boyanın modeldeki karşılığıdır;
        köşe renginin ondan farkı gölge sayılır ve her boyada kalır."""
        self.slot, self.base = slot, np.asarray(tone(self.paint) if base is None else base, float)
        return self

    def pot(self, slot):
        """Parçayı kendi kumaşının slot numaralı kabından boyar."""
        self.color[:] = dye(self.paint, slot)
        return self.dyed(slot, dye(self.paint, slot))

    def on(self, bone):
        """Bütün parçayı tek kemiğe bağlar."""
        self.weights = {bone: np.ones(len(self.points))}
        return self

    def weigh(self, weights):
        """Her noktada en güçlü dört kemik kalır, toplam 1 olur."""
        names = list(weights)
        table = np.stack([np.broadcast_to(weights[name], len(self.points)).astype(float) for name in names])
        if len(names) > 4:
            table = np.where(table >= np.sort(table, 0)[-4], table, 0.0)
        table = np.maximum(table, 0.0) / np.maximum(table.sum(0), 1e-9)
        self.weights = {name: row for name, row in zip(names, table) if row.any()}
        return self

    def tint(self, color, amount):
        self.color = mix(self.color, np.asarray(color, float), np.asarray(amount, float)[:, None])
        return self

    def facing(self, center=None, inward=False):
        """Yüzleri dışarı (ya da oyuklarda içeri) baktırır. center verilmezse parça kapalı sayılır, hacmine bakılır."""
        total = 0.0
        for size in {len(face) for face in self.faces}:
            corners = self.points[[face for face in self.faces if len(face) == size]]
            middle, normal = corners.mean(1), np.zeros((len(corners), 3))
            for k in range(1, size - 1):
                normal += np.cross(corners[:, k] - corners[:, 0], corners[:, k + 1] - corners[:, 0])
            total += np.sum(normal * (middle - (self.points.mean(0) if center is None else np.asarray(center))))
        if (total < 0) != inward:
            if self.uv is not None:
                at, flipped = 0, []
                for face in self.faces:
                    flipped.append(self.uv[at:at + len(face)][::-1])
                    at += len(face)
                self.uv = np.concatenate(flipped)
            self.faces = [face[::-1] for face in self.faces]
        return self

    def moved(self, function):
        """Aynı parçanın noktaları başka yere taşınmış kopyası."""
        made = Part(function(self.points), self.faces, self.paint, self.color, self.uv)
        made.weights = dict(self.weights)
        made.slot, made.base = self.slot, self.base
        made.keys = {name: function(points) for name, points in self.keys.items()}
        return made

    def cut(self, hidden):
        """Bütün köşeleri gizli olan yüzleri atar."""
        stays = [not hidden[list(face)].all() for face in self.faces]
        if self.uv is not None:
            self.uv = self.uv[np.repeat(stays, [len(face) for face in self.faces])]
        self.faces = [face for face, stay in zip(self.faces, stays) if stay]
        return self

    def trim(self):
        """Hiçbir yüzde geçmeyen noktaları atar."""
        used = np.unique(np.concatenate([np.array(face) for face in self.faces]))
        place = np.full(len(self.points), -1)
        place[used] = np.arange(len(used))
        self.points, self.color = self.points[used], self.color[used]
        self.faces = [tuple(int(place[i]) for i in face) for face in self.faces]
        return self

    def triangles(self):
        return sum(len(face) - 2 for face in self.faces)


def mirrored(part, swap=True):
    """Sağdaki parçanın soldaki eşi."""
    flip = np.array([-1.0, 1.0, 1.0])
    made = Part(part.points * flip, [face[::-1] for face in part.faces], part.paint, part.color, None)
    if part.uv is not None:
        parts, at = [], 0
        for face in part.faces:
            parts.append(part.uv[at:at + len(face)][::-1])
            at += len(face)
        made.uv = np.concatenate(parts)
    for bone, value in part.weights.items():
        other = bone[:-2] + "_l" if bone.endswith("_r") else bone[:-2] + "_r" if bone.endswith("_l") else bone
        made.weights[other if swap else bone] = value
    made.keys = {name: points * flip for name, points in part.keys.items()}
    made.slot, made.base, made.shaded = part.slot, part.base, part.shaded
    made.normals = None if part.normals is None else part.normals * flip
    return made


def weave(rows, columns, closed=False, flip=False, start=0):
    """Satır-sütun düzenindeki noktaları dörtgenlerle örer."""
    faces = []
    for r in range(rows - 1):
        for c in range(columns if closed else columns - 1):
            d = (c + 1) % columns
            quad = (r * columns + c, r * columns + d, (r + 1) * columns + d, (r + 1) * columns + c)
            faces.append(tuple(start + i for i in (quad[::-1] if flip else quad)))
    return faces


def weave_uv(u, v, closed=False, flip=False):
    """weave ile aynı sırada yüz köşelerinin UV değerleri. u ve v (satır, sütun) dizisidir; kapalıysa u bir sütun fazladır."""
    rows, columns = v.shape
    made = []
    for r in range(rows - 1):
        for c in range(columns if closed else columns - 1):
            d = (c + 1) % columns
            quad = ((u[r, c], v[r, c]), (u[r, c + 1], v[r, d]), (u[r + 1, c + 1], v[r + 1, d]), (u[r + 1, c], v[r + 1, c]))
            made.extend(quad[::-1] if flip else quad)
    return np.array(made)


def grid_uv(across, along, caps=0):
    """Kapalı ızgaranın (weave closed) UV'si: across sütun sınırlarında (bir fazla), along satır başına. caps: baştaki ve sondaki kapak sayısı."""
    u, v = np.broadcast_to(across, (len(along), len(across))), np.broadcast_to(np.asarray(along)[:, None], (len(along), len(across) - 1))
    made = [weave_uv(u, v, closed=True)]
    for end, flip in ((0, True), (-1, False))[:caps]:
        ring = np.stack([across[:-1], across[1:], (across[:-1] + across[1:]) / 2], 1)[:, ::-1 if flip else 1]
        made.append(np.stack([ring.ravel(), np.full(ring.size, along[end])], -1))
    return np.concatenate(made)


def cap(faces, row, columns, center, flip=False):
    """Bir halkayı ortadaki tek noktayla kapatır."""
    for c in range(columns):
        tri = (row * columns + c, row * columns + (c + 1) % columns, center)
        faces.append(tri[::-1] if flip else tri)


def tube(path, radii, paint, sides=10, flat=1.0, up=None, ridges=0, depth=0.0, color=None, closed=False, grain=0.0):
    """Yol boyunca boru; flat yassılığı, up yassı yüzün baktığı yön (tek yön ya da nokta başına), ridges boyuna oluk sayısıdır.

    grain verilirse UV yazılır: enine açı x grain, boyuna uzunluk (metre). Saç telleri buna göre çizilir."""
    path = np.asarray(path, float)
    count = len(path)
    radii = np.broadcast_to(np.asarray(radii, float), count)
    if closed:
        along = unit(np.roll(path, -1, 0) - np.roll(path, 1, 0))
    else:
        along = unit(np.gradient(path, axis=0))
    if up is None:
        guess = np.eye(3)[np.argmin(np.abs(along[0]))]
        ups = np.zeros_like(path)
        for i in range(count):
            guess = unit(guess - along[i] * (guess @ along[i]))
            ups[i] = guess
    else:
        ups = np.broadcast_to(np.asarray(up, float), path.shape)
        ups = unit(ups - along * np.sum(ups * along, axis=1, keepdims=True))
    side = np.cross(along, ups)
    angle = 2 * np.pi * np.arange(sides) / sides
    swell = 1.0 - depth * np.abs(np.sin(ridges * angle / 2)) ** 6 if ridges else np.ones(sides)
    ring = (np.cos(angle) * swell)[None, :, None] * side[:, None] + (np.sin(angle) * swell * flat)[None, :, None] * ups[:, None]
    points = (path[:, None] + ring * radii[:, None, None]).reshape(-1, 3)
    if closed:
        faces = weave(count, sides, closed=True) + [
            (((count - 1) * sides + s), (count - 1) * sides + (s + 1) % sides, (s + 1) % sides, s) for s in range(sides)]
        return Part(points, faces, paint, color).facing()
    faces = weave(count, sides, closed=True)
    points = np.vstack([points, path[0], path[-1]])
    cap(faces, 0, sides, count * sides, flip=True)
    cap(faces, count - 1, sides, count * sides + 1)
    uv = None
    if grain:
        far = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))])
        uv = grid_uv(np.linspace(0, 2 * np.pi, sides + 1) * grain, far, caps=2)
    return Part(points, faces, paint, color, uv).facing()


def blob(center, radii, paint, segments=16, color=None, turn=None):
    """Kutupları yukarı-aşağı bakan elips küre."""
    rows = segments // 2
    v = np.pi * (np.arange(1, rows) / rows - 0.5)
    a = 2 * np.pi * np.arange(segments) / segments
    ring = np.stack([np.cos(v)[:, None] * np.cos(a), np.cos(v)[:, None] * np.sin(a), np.broadcast_to(np.sin(v)[:, None], (rows - 1, segments))], -1)
    points = np.vstack([ring.reshape(-1, 3), (0, 0, -1), (0, 0, 1)]) * np.asarray(radii, float)
    if turn is not None:
        points = points @ np.asarray(turn).T
    faces = weave(rows - 1, segments, closed=True)
    cap(faces, 0, segments, (rows - 1) * segments, flip=True)
    cap(faces, rows - 2, segments, (rows - 1) * segments + 1)
    return Part(points + np.asarray(center, float), faces, paint, color).facing()


def rotation(axis, degrees):
    a, (x, y, z) = math.radians(degrees), unit(axis)
    c, s, t = math.cos(a), math.sin(a), 1 - math.cos(a)
    return np.array([[t * x * x + c, t * x * y - s * z, t * x * z + s * y],
                     [t * x * y + s * z, t * y * y + c, t * y * z - s * x],
                     [t * x * z - s * y, t * y * z + s * x, t * z * z + c]])


def smooth_normals(part):
    """Örgünün köşe yönleri: çevredeki yüzlerin alan ağırlıklı ortalaması."""
    total = np.zeros_like(part.points)
    for face in part.faces:
        p = part.points[list(face)]
        normal = sum(np.cross(p[k] - p[0], p[k + 1] - p[0]) for k in range(1, len(face) - 1))
        total[list(face)] += normal
    return unit(total)


def split(part, owner, looks):
    """Parçayı yüz yüz boya kaplarına böler; bölünen çizgide gölge kesilmez. owner yüz başına looks'taki sıra,
    looks: (kap, renk) çiftleri; renk None ise parçanın kendi rengi kalır."""
    normals = smooth_normals(part) if part.normals is None else part.normals
    sizes = [len(face) for face in part.faces]
    starts = np.concatenate([[0], np.cumsum(sizes)])
    made = []
    for k, (slot, color) in enumerate(looks):
        mine = np.nonzero(np.asarray(owner) == k)[0]
        if not len(mine):
            continue
        used, place = np.unique(np.concatenate([np.array(part.faces[i]) for i in mine]), return_inverse=True)
        place, at, faces = place.ravel(), 0, []
        for i in mine:
            faces.append(tuple(place[at:at + sizes[i]]))
            at += sizes[i]
        piece = Part(part.points[used], faces, part.paint, part.color[used] if color is None else color)
        if part.uv is not None:
            piece.uv = np.concatenate([part.uv[starts[i]:starts[i + 1]] for i in mine])
        piece.weights = {bone: value[used] for bone, value in part.weights.items()}
        piece.keys = {name: points[used] for name, points in part.keys.items()}
        piece.normals, piece.shaded = normals[used], np.zeros(len(used)) if part.shaded is None else part.shaded[used]
        made.append(piece.dyed(slot, part.base if color is None else color) if slot else piece)
    return made


# --- Süsler ----------------------------------------------------------------------------

BERRY, LEAF = (0.970, 0.360, 0.430), (0.560, 0.800, 0.520)


def seated_on(spot, out, up=(0, 0, 1.0)):
    """Bir yüzeye oturan süsün yeri: (sağ, yukarı, dışa) noktalarını taşır; sağ bakana göredir."""
    out = unit(np.asarray(out, float))
    up = unit(np.asarray(up, float) - out * (np.asarray(up, float) @ out))
    axes = np.stack([np.cross(up, out), up, out])
    return lambda local: np.asarray(local, float) @ axes + spot


def puffy(outline, high, place, color, rows=4, shrink=0.40, paint="nine_kumas"):
    """Bir dış hattı yastık gibi şişirir; arkası açıktır, saça yaslanır."""
    line = np.asarray(outline, float)
    count = len(line)
    a = np.linspace(0, np.pi / 2, rows)
    rings = [np.column_stack([line * (1 - shrink * (1 - math.cos(k))), np.full(count, high * math.sin(k))]) for k in a]
    local = np.vstack(rings + [[[0, 0, high * 1.02]]])
    faces = weave(rows, count, closed=True)
    cap(faces, rows - 1, count, len(local) - 1)
    return Part(place(local), faces, paint, color).facing(place(np.zeros((1, 3)))[0])


def dot(place, at, radii, color, segments=14, paint="nine_kumas"):
    """Yüzeye oturan yassı, yuvarlak düğme: göz, burun, yanak, çilek tanesi."""
    a = 2 * np.pi * np.arange(segments) / segments
    outline = np.stack([radii[0] * np.cos(a), radii[1] * np.sin(a)], -1)
    return puffy(outline, radii[2], lambda local: place(np.asarray(local) + at), color, rows=2 if segments < 12 else 3, shrink=0.45, paint=paint)


def bow(place, wide, color, knot=None, tails=True, paint="nine_kumas"):
    """Tombul fiyonk: iki ilmek, iki uç, bir düğüm. place süsün (sağ, yukarı, dışa) noktalarını yerine taşır."""
    r = wide / 2
    parts = []
    for side in (1, -1):
        loop = kawaii.yuvarla([(0.0, 0.02), (0.30, 0.34), (0.80, 0.52), (1.02, 0.28), (1.02, -0.26), (0.80, -0.46), (0.30, -0.28)], 0.40, 2)
        parts.append(puffy(np.array(loop) * (side * r, r), r * 0.36, place, color, rows=3, shrink=0.42, paint=paint))
        if tails:
            tail = kawaii.yuvarla([(0.02, 0.00), (0.42, -0.92), (0.62, -0.78), (0.84, -0.84), (0.26, 0.04)], 0.16, 1)
            parts.append(puffy(np.array(tail) * (side * r, r), r * 0.14, place, color, rows=2, shrink=0.15, paint=paint))
    parts.append(dot(place, (0, 0.02 * r, r * 0.20), (r * 0.20, r * 0.25, r * 0.22), color if knot is None else knot, segments=12, paint=paint))
    return parts


def ear_shell(place, wide, tall, outer, inner, paint, slots=(1, 2)):
    """Kumaştan kedi kulağı: üçgen koni, içi ayrı renk (ve ayrı boya kabı)."""
    rows = np.array([(0.50, 0.00), (0.47, 0.22), (0.38, 0.50), (0.24, 0.76), (0.10, 0.94)])
    sides = 16
    a = 2 * np.pi * np.arange(sides) / sides
    local = np.vstack([np.stack([wide * w * np.cos(a), np.full(sides, tall * h), wide * (0.10 + 0.34 * w) * np.sin(a)], -1) for w, h in rows] + [[[0, tall, 0], [0, 0, 0]]])
    faces = weave(len(rows), sides, closed=True)
    cap(faces, len(rows) - 1, sides, len(local) - 2)
    cap(faces, 0, sides, len(local) - 1, flip=True)
    made = Part(place(local), faces, paint, outer).facing()
    inside = (local[:, 2] > 0.004) & (np.abs(local[:, 0]) < wide * 0.34 * (1 - local[:, 1] / tall / 0.95) + 0.001)
    return split(made, [int(inside[list(face)].all()) for face in made.faces], [(slots[0], outer), (slots[1], inner)])


def fine(line, step=0.016):
    """Uzun kenarları böler; yuvarlak yüzeye yaslanan parçanın kenarı kumaşın içine girmez."""
    made = []
    for a, b in zip(line, line[1:] + line[:1]):
        count = max(1, math.ceil(math.dist(a, b) / step))
        made += [mix(np.array(a), np.array(b), k / count) for k in range(count)]
    return np.array(made)


def quilt(line, face, deep, out, color, paint, rows=4):
    """Bir kumaşın önüne yaslanan, kenarı kalın parça. line: (x, z) dış hat; face altındaki yüzün öne uzaklığı (y);
    deep kalınlık, out yüzeyden uzaklık."""
    line = np.asarray(line, float)
    middle = line.mean(0)
    count = len(line)
    rings = [(1.0, 0.0), (1.0, 0.75 * deep), (0.965, deep)] + [(k, deep) for k in np.linspace(0.78, 0.30, rows - 1)]
    points = []
    for share, lift in rings:
        spot = middle + (line - middle) * share
        points.append(np.stack([spot[:, 0], face(spot[:, 0], spot[:, 1]) + out + lift, spot[:, 1]], -1))
    points = np.vstack(points + [[(middle[0], float(face(middle[0], middle[1])) + out + deep, middle[1])]])
    faces = weave(len(rings), count, closed=True)
    cap(faces, len(rings) - 1, count, len(points) - 1)
    made = Part(points, faces, paint, color).facing(points.mean(0) - (0, 0.05, 0))
    made.uv = np.array([(points[i, 0], points[i, 2] - 0.90) for f in made.faces for i in f])
    return made


def berry(place, size=1.0, seeds=6, paint="nine_kumas"):
    """Yapraklı çilek; place süsün (sağ, yukarı, dışa) noktalarını yerine taşır."""
    def spot(local):
        return place(np.asarray(local) * size)
    angle = 2 * np.pi * np.arange(22) / 22
    line = np.stack([0.0125 * np.cos(angle) * (1 + 0.16 * np.sin(angle)), 0.0145 * np.sin(angle) - 0.0010 * np.cos(2 * angle)], -1)
    parts = [puffy(line, 0.0078, spot, BERRY, paint=paint)]
    for x, y in ((-0.0052, 0.0050), (0.0052, 0.0050), (0.0, 0.0010), (-0.0050, -0.0036), (0.0050, -0.0036), (0.0, -0.0082))[:seeds]:
        high = 0.0078 * math.sqrt(max(0.0, 1 - (x / 0.0135) ** 2 - (y / 0.0155) ** 2)) + 0.0004
        parts.append(dot(spot, (x, y, high), (0.0007, 0.0012, 0.0006), (1.0, 0.930, 0.660), segments=6, paint=paint))
    leaf = np.array([(0.0, 0.0205), (-0.0035, 0.0165), (-0.0095, 0.0165), (-0.0070, 0.0118), (-0.0035, 0.0085), (0.0, 0.0102), (0.0035, 0.0085), (0.0070, 0.0118), (0.0095, 0.0165), (0.0035, 0.0165)]) - (0, 0.0135)
    return parts + [puffy(leaf, 0.0030, lambda local: spot(np.asarray(local) + (0, 0.0135, 0.0040)), LEAF, rows=3, paint=paint)]


# --- Yüz -----------------------------------------------------------------------------

EYE = np.array([0.0535, 0.0880, 0.0060])
EYE_R = 0.0450
LID_OPEN = 43.0
"""Modeldeki üst kapağın kenarı, göz ortasından yukarı doğru kaç derecede duruyor."""
LID_YAW, LID_TILT = 20.0, 5.0
"""Kapak menteşesinin dış ucu bu kadar öne ve aşağı döner; bakış yumuşar, gözün dışındaki beyazlık azalır."""
MOUTH_Z = -0.0790
MOUTH_W = 0.0360

# İfadeler: çene düşmesi, ağzın yarı eni, köşelerin yükselmesi, ortanın yükselmesi, üst ve alt dudağın açılması, öne uzama, yanakların yükselmesi ve şişmesi
CALM = dict(jaw=0.0, wide=0.0360, corner=0.0135, middle=0.0, top=0.0, bottom=0.0, pout=0.0, cheek=0.0, puff=0.0)
LOOKS = {
    "smile": dict(CALM, wide=0.0500, corner=0.0270, middle=-0.0030, bottom=0.0008, cheek=0.0080, puff=0.0040),
    "open": dict(CALM, jaw=0.0180, wide=0.0365, corner=0.0125, top=0.0050, bottom=0.0240, cheek=0.0020),
    "round": dict(CALM, jaw=0.0070, wide=0.0180, corner=0.0000, top=0.0070, bottom=0.0150, pout=0.0060),
    "frown": dict(CALM, wide=0.0330, corner=-0.0120, middle=0.0040, pout=0.0030, cheek=0.0030, puff=0.0050),
}


def face_field(p, look=CALM):
    """Yüzün uzaklık alanı; p başın ortasına göredir."""
    p = np.array(p, float)
    p[..., 0] = np.abs(p[..., 0])
    jaw = look["jaw"]
    d = egg(p, (0, -0.012, 0.030), (0.143, 0.137, 0.148))
    d = join(d, egg(p, (0, 0.012, -0.050 - 0.35 * jaw), (0.133, 0.117, 0.096 + 0.3 * jaw)), 0.050)
    d = join(d, ball(p, (0.075, 0.064, -0.050 + look["cheek"]), 0.058 + look["puff"]), 0.035)
    d = join(d, egg(p, (0, 0.080, -0.078 - 0.25 * jaw), (0.064, 0.049, 0.038)), 0.030)
    d = join(d, egg(p, (0, 0.084, -0.112 - jaw), (0.034, 0.033, 0.029)), 0.050)
    d = carve(d, ball(p, (0.056, 0.152, 0.014), 0.028), 0.030)
    d = join(d, ball(p, (0, 0.1340, -0.0200), 0.0215), 0.012)
    return d


def march(field, directions, near=0.02, far=0.30, steps=100):
    """Merkezden çıkan her ışının yüzeyi en dışta kestiği uzaklık."""
    r = np.linspace(near, far, steps)
    values = np.stack([field(directions * k) for k in r], 1)
    inside = values < 0
    last = steps - 1 - np.argmax(inside[:, ::-1], 1)
    low, high = r[last], r[np.minimum(last + 1, steps - 1)]
    for _ in range(26):
        middle = (low + high) / 2
        inner = field(directions * middle[:, None]) < 0
        low, high = np.where(inner, middle, low), np.where(inner, high, middle)
    return (low + high) / 2


def gradient(field, p, step=2e-4):
    offsets = np.eye(3) * step
    return unit(np.stack([field(p + o) - field(p - o) for o in offsets], -1))


def ray(azimuth, elevation):
    """Yüzün önünden ölçülen yön; pozitif azimut Nine'nin sağı."""
    return np.stack([np.sin(azimuth) * np.cos(elevation), np.cos(azimuth) * np.cos(elevation), np.sin(elevation)], -1)


def mouth_line(x, look):
    """Ağız çizgisinin orta yüksekliği; köşeler dışında yatay sürer."""
    t = np.minimum(np.abs(x) / look["wide"], 1.0)
    return MOUTH_Z + look["middle"] + (look["corner"] - look["middle"]) * t * t


class Face:
    """Ağız yarığı satırlardan birine denk gelen yüz ızgarası. Bütün ifadelerde aynı noktalar kullanılır."""

    def __init__(self):
        corner = 0.268  # ağız köşesinin azimutu
        half = list(np.linspace(0, corner, 9))
        step = 0.034
        while half[-1] < math.radians(125):
            step = min(step * 1.12, 0.135)
            half.append(half[-1] + step)
        self.azimuth = np.array([-a for a in half[:0:-1]] + half)
        self.middle = len(half) - 1
        self.slit = np.arange(self.middle - 8, self.middle + 9)

        up, down, step = [0.0], [0.0], 0.016
        while up[-1] < math.radians(96):
            step = min(step * 1.06, 0.080) if up[-1] < 0.62 else min(step * 1.25, 0.150)
            up.append(up[-1] + step)
        step = 0.016
        while down[-1] > math.radians(-50):
            step = min(step * 1.16, 0.100)
            down.append(down[-1] - step)
        self.above, self.below = len(up), len(down)
        self.rows = self.above + self.below
        self.columns = len(self.azimuth)
        # Satırlar üstten alta: üst dudak satırı ile alt dudak satırı başta üst üste durur.
        self.offsets = np.array(up[::-1] + down)
        self.lip = self.above - 1
        self.directions = self._rows_along_the_mouth()
        self.calm = self._shape(CALM)

    def _rows_along_the_mouth(self):
        base = math.atan2(MOUTH_Z, 0.135)
        mouth = np.full(self.columns, base)
        for _ in range(12):
            d = ray(self.azimuth, mouth)
            p = d * march(face_field, d)[:, None]
            mouth += np.clip((mouth_line(p[:, 0], CALM) - p[:, 2]) * 5.0, -0.05, 0.05)
        near = np.exp(-(self.offsets / 0.42) ** 2)[:, None]
        # Yanlara gidildikçe satırlar düzleşir.
        settle = smooth(1.9, 0.5, np.abs(self.azimuth))
        elevation = base + self.offsets[:, None] + (mouth - base)[None, :] * near * settle
        return ray(np.broadcast_to(self.azimuth, elevation.shape), elevation)

    def _shape(self, look):
        """Yüzün bu ifadedeki noktaları (satır, sütun, 3)."""
        flat = self.directions.reshape(-1, 3)
        p = flat * march(face_field, flat)[:, None]
        rows = np.repeat(np.arange(self.rows), self.columns)
        upper = rows < self.above
        x, z = p[:, 0], p[:, 2]
        line = mouth_line(x, CALM)
        # Dudak çizgisine olan uzaklık.
        beside = np.maximum(np.abs(x) - MOUTH_W, 0.0)
        away = np.hypot(beside, z - line)
        front = smooth(0.02, 0.07, p[:, 1])
        s = np.clip(x / MOUTH_W, -1.0, 1.0)
        arch = np.sqrt(np.maximum(1.0 - s * s, 0.0))
        near = np.exp(-(away / 0.032) ** 2) * front
        part = np.exp(-(away / np.where(upper, 0.024, 0.042)) ** 2) * front
        x1 = x + s * (look["wide"] - MOUTH_W) * near
        t = np.abs(s)
        shift = look["middle"] + (look["corner"] - look["middle"]) * t * t - CALM["corner"] * t * t
        opening = np.where(upper, look["top"] * arch, -look["bottom"] * arch)
        z1 = z + shift * near + opening * part
        aim = unit(np.stack([x1, p[:, 1], z1], -1))
        moved = aim * march(lambda q: face_field(q, look), aim)[:, None]
        # Dudaklar hafifçe kabarır, ağız çizgisi içeri kıvrılır.
        out = gradient(lambda q: face_field(q, look), moved)
        window = smooth(1.30, 0.80, np.abs(x) / MOUTH_W)
        lift = 0.0026 * np.exp(-((away - 0.0065) / 0.0045) ** 2) - 0.0052 * np.exp(-(away / 0.0030) ** 2)
        lift += look["pout"] * np.exp(-(away / 0.012) ** 2)
        # Köşelerdeki küçük gamze.
        dimple = np.exp(-(np.hypot(np.abs(x) - MOUTH_W - 0.002, z - line) / 0.0050) ** 2)
        moved = moved + out * (lift * window * front - 0.0016 * dimple * front)[:, None]
        self.away, self.front, self.window = away, front, window
        return moved.reshape(self.rows, self.columns, 3)

    def skin(self):
        points = self.calm.reshape(-1, 3)
        faces = []
        for r in range(self.rows - 1):
            for c in range(self.columns - 1):
                here = r * self.columns
                a, b, d, e = here + c, here + c + 1, here + self.columns + c + 1, here + self.columns + c
                if r == self.lip:
                    # Ağzın iki yanında üst ve alt satır aynı noktadır; ağız boyunca yarık açık kalır.
                    continue
                faces.append((a, e, d, b))
        # Yarığın dışındaki sütunlarda alt satır üst satırla birleştirilir.
        same = {}
        for c in range(self.columns):
            if c <= self.slit[0] or c >= self.slit[-1]:
                same[(self.lip + 1) * self.columns + c] = self.lip * self.columns + c
        faces = [tuple(same.get(i, i) for i in face) for face in faces]
        part = Part(points + HEAD, faces, "nine_ten")
        self._blush(part, points)
        for name, look in LOOKS.items():
            part.keys[name] = self._shape(look).reshape(-1, 3) + HEAD
        self._shape(CALM)
        return part.on("head").facing(HEAD)

    def nape(self):
        """Çenenin altından enseye uzanan yama; saçın altında yüzün kenarıyla birleşir."""
        turn, lift = np.meshgrid(np.radians(np.linspace(-262, -98, 19)), np.radians([-88, -74, -60, -46, -32, -18]))
        aim = ray(turn, lift).reshape(-1, 3)
        points = aim * (march(face_field, aim) - 0.0012)[:, None]
        return Part(points + HEAD, weave(6, 19), "nine_ten").on("head").facing(HEAD)

    def _blush(self, part, p):
        side = np.stack([np.abs(p[:, 0]), p[:, 1], p[:, 2]], -1)
        pink, rose = np.array([0.920, 0.370, 0.350]), np.array([0.800, 0.330, 0.330])
        cheek = np.exp(-(np.linalg.norm((side - (0.086, 0.104, -0.046)) / (1.15, 1.0, 0.95), axis=1) / 0.034) ** 2)
        part.tint(pink, 0.70 * cheek)
        part.tint(pink, 0.42 * np.exp(-(np.linalg.norm(side - (0, 0.158, -0.022), axis=1) / 0.017) ** 2))
        part.tint(pink, 0.16 * np.exp(-(np.linalg.norm(side - (0, 0.115, -0.135), axis=1) / 0.024) ** 2))
        lips = np.exp(-(self.away / 0.0070) ** 4) * self.window * self.front
        part.tint(rose, 0.70 * lips)
        part.tint((0.450, 0.140, 0.150), 0.92 * np.exp(-(self.away / 0.0022) ** 2) * self.window * self.front)

    def _rim(self, look):
        shape = self._shape(look)
        return shape[self.lip, self.slit], shape[self.lip + 1, self.slit]

    def mouth(self):
        """Ağzın içi, üst dişler ve dil."""
        rows = 9
        angle = np.linspace(np.pi / 2, -np.pi / 2, rows)

        def bag(look):
            top, bottom = self._rim(look)
            middle, half = (top + bottom) / 2, (top - bottom) / 2
            s = np.linspace(-1, 1, len(self.slit))
            arch = np.sqrt(np.maximum(1 - s * s, 0.0))[:, None]
            inward = np.stack([-0.25 * s, -np.ones_like(s), np.zeros_like(s)], -1)
            swell = 1.0 + 0.25 * np.cos(angle)
            return np.stack([middle + half * math.sin(a) * w + inward * arch ** 0.6 * 0.036 * math.cos(a) for a, w in zip(angle, swell)])

        calm = bag(CALM)
        wide = Part(bag(LOOKS["open"]).reshape(-1, 3) + HEAD, weave(rows, len(self.slit)), "nine_agiz").facing(HEAD + (0, 0.125, MOUTH_Z - 0.008), inward=True)
        inner = Part(calm.reshape(-1, 3) + HEAD, wide.faces, "nine_agiz")
        deep = np.repeat(np.cos(angle), len(self.slit))
        inner.tint((0.260, 0.050, 0.070), smooth(0.2, 0.9, deep))
        for name, look in LOOKS.items():
            inner.keys[name] = bag(look).reshape(-1, 3) + HEAD
        parts = [inner.on("head")]

        arc = np.linspace(-1, 1, 11)
        path = np.stack([arc * 0.0240, 0.1190 - 0.012 * arc ** 2, np.full(11, MOUTH_Z + 0.0002) + 0.0055 * arc ** 2], -1)
        teeth = tube(path + HEAD, 0.0068 * np.sqrt(np.maximum(1 - (arc * 0.93) ** 2, 0.02)), "nine_agiz", sides=8, flat=0.42, up=(0, 1, 0), color=(0.985, 0.955, 0.900))
        # Şaşkın "o" ağzında dişler dudağın arkasına çekilir.
        teeth.keys["round"] = teeth.points * (0.75, 1, 1) + (0, -0.006, 0.0070)
        parts.append(teeth.on("head"))
        tongue = blob((0, 0.098, MOUTH_Z - 0.0060), (0.0220, 0.0250, 0.0085), "nine_agiz", segments=14, color=(0.850, 0.360, 0.370))
        rest = tongue.points.copy()
        tongue.points = tongue.points + HEAD
        for name, look in LOOKS.items():
            tongue.keys[name] = rest + HEAD + np.array([0, 0.30 * look["bottom"], -0.46 * look["bottom"] - 0.12 * look["jaw"]])
        parts.append(tongue.on("head"))
        return parts


def eyes():
    """Göz küresi, ışık noktaları, kapak ve kirpikler; sağ taraf, sol taraf aynalanır."""
    middle = HEAD + EYE
    parts = []
    # Halkalar bakış ekseninin (+Y) çevresinde döner; renk sınırlarında halka iki kez yazılır.
    white, rim = tone("nine_goz"), np.array([0.150, 0.075, 0.045])
    rings = [(0.0, (0.050, 0.025, 0.020)), (15.5, (0.050, 0.025, 0.020)), (16.5, (0.300, 0.140, 0.070)), (22.0, (0.450, 0.235, 0.110)), (28.0, (0.400, 0.200, 0.095)),
             (31.0, rim), (33.0, rim), (34.5, white), (50.0, white), (68.0, white), (88.0, white), (112.0, white)]
    sides = 24
    a = 2 * np.pi * np.arange(sides) / sides
    points, colors = [], []
    for degrees, color in rings[1:]:
        t = math.radians(degrees)
        ring = np.stack([np.cos(a) * math.sin(t), np.full(sides, math.cos(t)), np.sin(a) * math.sin(t)], -1)
        # İrisin altı aydınlık, üstü kapağın gölgesinde koyudur.
        shade = np.ones((sides, 1))
        if 16 < degrees < 31:
            shade = (1.0 - 0.42 * np.sin(a))[:, None]
        points.append(ring * EYE_R)
        colors.append(np.clip(np.asarray(color) * shade, 0, 1))
    points = np.vstack(points + [[(0, EYE_R, 0)]])
    faces = weave(len(rings) - 1, sides, closed=True, flip=True)
    cap(faces, 0, sides, len(points) - 1)
    ball_part = Part(points + middle, faces, "nine_goz", np.vstack(colors + [[rings[0][1]]]))
    parts.append(ball_part.on("eye_r").facing(middle))
    for x, z, size in ((-9.5, 11.5, 0.0068), (8.0, -9.0, 0.0030)):
        spot = unit(np.array([math.sin(math.radians(x)), 1.0, math.sin(math.radians(z))]))
        side = unit(np.cross(spot, (0, 0, 1)))
        up = np.cross(side, spot)
        k = 2 * np.pi * np.arange(14) / 14
        disc = spot * (EYE_R + 0.0004) + (np.cos(k)[:, None] * side + np.sin(k)[:, None] * up) * size
        disc = unit(disc) * (EYE_R + 0.0005)
        parts.append(Part(np.vstack([disc, spot * (EYE_R + 0.0006)]) + middle, [(i, (i + 1) % 14, 14) for i in range(14)], "nine_inci", (1, 1, 1)).on("eye_r").facing(middle))

    # Üst kapak, gözün yatay ekseni çevresinde döner; model açık haliyle yazılır.
    hinge = rotation((0, 1, 0), LID_TILT) @ rotation((0, 0, 1), LID_YAW)

    def shell(low, high, radius, rows, columns=17, reach=86, inner=None):
        side = np.radians(np.linspace(-(inner or reach), reach, columns))
        lift = np.radians(np.linspace(low, high, rows))
        return np.stack([np.stack([np.sin(side), np.cos(side) * math.cos(t), np.cos(side) * math.sin(t)], -1) for t in lift]) @ hinge.T * radius

    edge = LID_OPEN
    lid = np.concatenate([shell(edge - 0.6, edge - 0.6, EYE_R + 0.0002, 1), shell(edge - 1.8, edge - 1.8, EYE_R + 0.0016, 1), shell(edge, 148, EYE_R + 0.0024, 8)])
    lid_part = Part(lid.reshape(-1, 3) + middle, weave(len(lid), lid.shape[1], flip=True), "nine_ten")
    lid_part.tint((0.905, 0.560, 0.500), np.repeat(np.concatenate([[0.55, 0.55], np.linspace(0.45, 0.0, 8) ** 1.5]), lid.shape[1]))
    parts.append(lid_part.on("lid_r").facing(middle))
    low = shell(-40, -104, EYE_R + 0.0016, 6)
    lower = Part(low.reshape(-1, 3) + middle, weave(6, low.shape[1]), "nine_ten")
    lower.tint((0.930, 0.560, 0.500), np.repeat(np.linspace(0.38, 0.1, 6), low.shape[1]))
    lower.keys["smile"] = shell(-25, -96, EYE_R + 0.0024, 6).reshape(-1, 3) + middle
    parts.append(lower.on("head").facing(middle))
    line = shell(edge - 1.6, edge - 1.6, EYE_R + 0.0022, 1, 17, 74, 38)[0]
    thick = 0.0016 * np.sqrt(np.maximum(1 - np.linspace(-1, 1, 17) ** 2, 0.04))
    parts.append(tube(line + middle, thick, "nine_koyu", sides=5).on("lid_r"))
    for side, size in ((22, 0.0075), (36, 0.0090), (50, 0.0085)):
        root = shell(edge - 1.6, edge - 1.6, EYE_R + 0.0020, 1, 2, side)[0, 1]
        out = unit(root * np.array([1.3, 1.0, 0.4]))
        path = np.stack([root, root + out * size * 0.55 + (0, 0, size * 0.18), root + out * size * 0.95 + (0, 0, size * 0.62)])
        parts.append(tube(spline(path, 2) + middle, np.linspace(0.0015, 0.0003, 5), "nine_koyu", sides=5).on("lid_r"))
    return parts


def brow():
    """Sağ kaş: yüzün üstünde duran, uçları incelen beyaz tutam."""
    across = spline([(0.0270, 0.0660), (0.0420, 0.0760), (0.0590, 0.0790), (0.0750, 0.0745), (0.0890, 0.0630)], 3)
    aim = unit(np.stack([across[:, 0], np.full(len(across), 0.112), across[:, 1]], -1))
    skin = aim * march(face_field, aim)[:, None]
    out = gradient(face_field, skin)
    thick = np.interp(np.linspace(0, 1, len(across)), [0, 0.12, 0.45, 0.8, 1], [0.0022, 0.0050, 0.0058, 0.0042, 0.0012])
    part = tube(skin + out * 0.0012 + HEAD, thick, "nine_sac", sides=10, flat=0.75, up=out, ridges=5, depth=0.10, grain=0.007)
    return part.on("brow_r")


def ear():
    """Sağ kulak ve küpesi."""
    turn = rotation((0, 0, 1), -18) @ rotation((1, 0, 0), 8)
    shell_part = blob(HEAD + (0.1400, -0.0060, -0.0120), (0.0125, 0.0240, 0.0325), "nine_ten", 14, turn=turn)
    inner = blob(HEAD + (0.1475, -0.0030, -0.0100), (0.0070, 0.0150, 0.0225), "nine_ten", 10, color=(0.930, 0.620, 0.540), turn=turn)
    pearl = blob(HEAD + (0.1490, 0.0030, -0.0480), (0.0078, 0.0078, 0.0078), "nine_inci", 12)
    return [part.on("head") for part in (shell_part, inner, pearl)]


# --- Saç -----------------------------------------------------------------------------

BUN = np.array([0.0, -0.0400, 0.2190])
# Saç çizgisi: (azimut, yükseklik) derece; önden arkaya, iki yanda aynı.
HAIRLINE = [(0, 47), (22, 46), (42, 40), (60, 28), (76, 10), (90, -4), (110, -22), (135, -38), (160, -45), (180, -46)]
SHADE = (0.740, 0.715, 0.745)
"""Saç oluklarının gölge rengi."""


def scalp(azimuth, elevation, lift):
    """Kafanın üstünde, deriden lift kadar yukarıdaki nokta."""
    aim = np.atleast_2d(ray(np.radians(azimuth), np.radians(elevation)))
    return aim * (march(face_field, aim) + np.atleast_1d(lift))[:, None]


def lobes(phase, count):
    """Yan yana duran saç tutamlarının sırtı: 0 vadide, 1 tepede."""
    return 1.0 - np.abs(np.cos(phase * count / 2)) ** 5


def hair_cap():
    """Saç çizgisinden topuza taranmış saç."""
    columns, rows = 88, 12
    line = np.array(HAIRLINE + [(360 - a, e) for a, e in HAIRLINE[-2:0:-1]] + [(360, 47)], float)
    turn = np.arange(columns) / columns * 360
    start = ray(np.radians(turn), np.radians(np.interp(turn, line[:, 0], line[:, 1])))
    end = unit(BUN - (0, 0.004, 0.034))
    t = np.concatenate([[0.0, 0.025, 0.065], np.linspace(0.13, 0.91, rows - 3)])[:, None]
    gap = np.arccos(np.clip(start @ end, -1, 1))
    aims = (np.sin((1 - t) * gap)[..., None] * start[None] + np.sin(t * gap)[..., None] * end) / np.sin(gap)[None, :, None]
    base = march(face_field, unit(aims.reshape(-1, 3))).reshape(rows, columns)
    front = np.maximum(np.cos(np.radians(turn)), 0.0)[None]
    lift = -0.004 + 0.022 * (1 - np.exp(-t / 0.045)) + 0.010 * front * np.exp(-((t - 0.32) / 0.22) ** 2)
    shape = lobes(np.radians(turn)[None] + 0.10 * np.sin(t * 7 + 0.5), 22)
    points = unit(aims) * (base + lift - 0.0046 * (1 - shape) * smooth(0.0, 0.10, t))[..., None]
    uv = grid_uv(np.linspace(0, 2 * np.pi, columns + 1) * 0.130, t[:, 0] * 0.24)
    part = Part(points.reshape(-1, 3) + HEAD, weave(rows, columns, closed=True), "nine_sac", uv=uv)
    part.tint(SHADE, 0.60 * (1 - shape.reshape(-1)))
    # Topuzun dibi gölgede kalır.
    part.tint(SHADE, np.repeat(0.55 * smooth(0.70, 0.91, t[:, 0]), columns))
    return part.on("head").facing(HEAD)


def lock(points, radii, ridges=6, flat=0.62, sides=18, steps=4, wave=0.0, phase=0.0):
    """Kafanın üstünde akan kalın saç tutamı: (azimut, yükseklik, kabarıklık) noktaları. wave derece cinsinden dalganın boyu."""
    path = spline(points, steps)
    thick = spline(np.array(radii)[:, None], steps)[:, 0]
    s = np.linspace(0, 1, len(path))
    ripple = np.sin(2 * np.pi * 2.4 * s + phase) * smooth(0, 0.25, s) * smooth(1.0, 0.75, s)
    spots = scalp(path[:, 0], path[:, 1] + wave * ripple, path[:, 2])
    thick = thick * (1 + 0.035 * wave * np.cos(2 * np.pi * 2.4 * s + phase) * smooth(0, 0.25, s))
    part = tube(spots + HEAD, thick, "nine_sac", sides=sides, flat=flat, up=unit(spots), ridges=ridges, depth=0.13, grain=0.030)
    valley = np.abs(np.sin(ridges * np.pi * np.arange(sides) / sides)) ** 6
    part.tint(SHADE, np.concatenate([np.tile(valley, len(path)) * 0.45, [0, 0]]))
    return part.on("head")


def bun():
    """Tepedeki burgu topuz, tokası ve tel iğneleri."""
    sides, rows = 42, 15
    radius, tilt = 0.0620, rotation((1, 0, 0), 14)
    v = np.pi * (np.arange(1, rows) / rows)
    # Sütunlar burguyla birlikte döner, böylece oluklar tırtıksız akar.
    a = 2 * np.pi * np.arange(sides) / sides - 1.9 * smooth(0, np.pi, v)[:, None]
    ridge = np.abs(np.cos(3 * 2 * np.pi * np.arange(sides) / sides)) ** 4
    size = radius * (1 - 0.115 * ridge * np.sin(v)[:, None] ** 0.6)
    points = np.stack([size * np.sin(v)[:, None] * np.cos(a), size * np.sin(v)[:, None] * np.sin(a), -size * np.cos(v)[:, None] * 0.86], -1).reshape(-1, 3)
    points = np.vstack([points, (0, 0, -radius * 0.86), (0, 0, radius * 0.80)])
    faces = weave(rows - 1, sides, closed=True)
    cap(faces, 0, sides, (rows - 1) * sides, flip=True)
    cap(faces, rows - 2, sides, (rows - 1) * sides + 1)
    uv = grid_uv(np.linspace(0, 2 * np.pi, sides + 1) * 0.055, v * radius, caps=2)
    knot = Part(points @ tilt.T + HEAD + BUN, faces, "nine_sac", uv=uv)
    knot.tint(SHADE, np.concatenate([np.tile(0.62 * ridge, rows - 1), [0, 0]]))
    parts = [knot.facing()]
    k = 2 * np.pi * np.arange(36) / 36
    ring = np.stack([0.0430 * np.cos(k), 0.0430 * np.sin(k), np.full(36, -0.0330)], -1)
    parts.append(tube(ring @ tilt.T + HEAD + BUN, 0.0120 * (1 + 0.12 * np.sin(9 * k)), "nine_sal", sides=7, closed=True).pot(3))
    for azimuth, height, lean in ((62, -0.004, 25), (-48, 0.012, -30), (158, 0.008, 15)):
        out = np.array([math.sin(math.radians(azimuth)), math.cos(math.radians(azimuth)), 0.35])
        root = out * 0.050 + (0, 0, height)
        side = rotation(out, lean) @ unit(np.cross(out, (0, 0, 1)))
        bend = np.linspace(-np.pi / 2, np.pi / 2, 6)
        loop = [root + unit(out) * 0.020 + side * 0.0042 * math.sin(b) + unit(out) * 0.0042 * math.cos(b) for b in bend]
        path = np.array([root - side * 0.0042] + loop + [root + side * 0.0042])
        parts.append(tube(path @ tilt.T + HEAD + BUN, 0.0014, "nine_tel", sides=5))
    return [part.on("head") for part in parts]


def hair():
    parts = [hair_cap()]
    # Alnın üstünde ortadan biraz sağda ayrılıp iki yana dalgalanan tutamlar.
    parts.append(lock([(8, 70, 0.006), (-10, 65, 0.020), (-36, 58, 0.027), (-62, 44, 0.026), (-86, 24, 0.020), (-104, 10, 0.008)], [0.010, 0.022, 0.028, 0.026, 0.020, 0.006], wave=2.4, phase=0.6))
    parts.append(lock([(8, 70, 0.006), (26, 64, 0.020), (48, 55, 0.026), (70, 40, 0.025), (90, 22, 0.019), (106, 10, 0.008)], [0.010, 0.021, 0.026, 0.024, 0.018, 0.006], wave=2.4, phase=0.2))
    parts.append(lock([(9, 60, 0.008), (-6, 53, 0.022), (-28, 47, 0.027), (-50, 37, 0.026), (-70, 19, 0.022), (-86, 3, 0.017), (-100, -6, 0.006)], [0.009, 0.021, 0.027, 0.026, 0.021, 0.015, 0.005], wave=2.8, phase=2.4))
    parts.append(lock([(7, 60, 0.008), (20, 53, 0.021), (38, 45, 0.025), (57, 33, 0.024), (74, 15, 0.020), (88, 1, 0.016), (100, -7, 0.006)], [0.009, 0.019, 0.024, 0.023, 0.019, 0.014, 0.005], wave=2.8, phase=2.0))
    for side in (-1, 1):
        # Kulağın önünden yanağa inen ince tutam.
        parts.append(lock([(side * 86, 12, 0.008), (side * 83, 2, 0.008), (side * 80, -7, 0.006), (side * 75, -14, 0.004), (side * 69, -18, 0.002)],
                          [0.013, 0.0120, 0.0085, 0.0052, 0.0018], ridges=3, sides=11, steps=3, flat=0.6))
    return parts + bun()


# --- Gözlük ----------------------------------------------------------------------------

def glasses():
    """Yuvarlak tel gözlük; ayrı nesnedir, çıkarılabilir."""
    middle, radius = HEAD + (0.0625, 0.1440, 0.0030), 0.0455
    turn = rotation((0, 0, 1), -10) @ rotation((1, 0, 0), -6)
    k = 2 * np.pi * np.arange(32) / 32
    ring = np.stack([np.cos(k), np.zeros(32), np.sin(k)], -1) * radius @ turn.T + middle
    rim = tube(ring, 0.0024, "nine_tel", sides=7, closed=True)
    lens = Part(np.vstack([(ring - middle) * 0.975 + middle, middle + turn @ (0, 0.0035, 0)]), [(i, (i + 1) % 32, 32) for i in range(32)], "nine_cam")
    outer = ring[1]
    temple = tube(spline([outer, HEAD + (0.1275, 0.1020, 0.0150), HEAD + (0.1520, 0.0300, 0.0130), HEAD + (0.1560, -0.0200, 0.0080)], 4), 0.0019, "nine_tel", sides=5)
    parts = [rim, lens, temple]
    parts += [mirrored(part) for part in parts]
    inner = ring[15]
    bridge = np.array([inner, inner * (0.55, 1, 1) + (0, 0.0050, 0.0055), (0, inner[1] + 0.0065, inner[2] + 0.0075), inner * (-0.55, 1, 1) + (0, 0.0050, 0.0055), inner * (-1, 1, 1)])
    parts.append(tube(spline(bridge, 3), 0.0023, "nine_tel", sides=6))
    return [part.on("head") for part in parts]


def neck():
    k = np.linspace(0, 1, 9)[:, None]
    path = np.array([0, 0.002, 0.985]) * (1 - k) + np.array([0, 0.030, 1.123]) * k
    part = tube(path, np.interp(k[:, 0], [0, 0.35, 0.7, 1], [0.070, 0.052, 0.052, 0.060]), "nine_ten", sides=20)
    z = part.points[:, 2]
    head, chest = smooth(1.055, 1.095, z), 1 - smooth(1.005, 1.040, z)
    return part.weigh({"head": head, "chest": chest, "neck": 1 - head - chest})


# --- İskelet -------------------------------------------------------------------------

def _limb(start, direction, length):
    return np.asarray(start) + unit(direction) * length


SHOULDER = np.array([0.1220, -0.0050, 0.9680])
ARM_DIR, FORE_DIR = unit([0.70, 0.0, -0.70]), unit([0.66, 0.20, -0.72])
ELBOW = _limb(SHOULDER, ARM_DIR, 0.195)
WRIST = _limb(ELBOW, FORE_DIR, 0.180)
# Elin ekseni: parmaklar, başparmak yanı, avuç içi.
HAND = np.stack([FORE_DIR, unit(np.array([0, 1.0, 0]) - FORE_DIR * FORE_DIR[1])])
HAND = np.vstack([HAND, np.cross(HAND[1], HAND[0])])


def on_hand(*spot):
    """Elin kendi ölçülerindeki nokta: parmaklara doğru, başparmağa doğru, avuç içine doğru."""
    return WRIST + np.asarray(spot, float) @ HAND


# ad -> (üst kemik, eklem)
BONES = {
    "root": (None, (0, 0, 0)),
    "hips": ("root", (0, 0, 0.700)),
    "skirt": ("hips", (0, 0, 0.780)),
    "spine": ("hips", (0, -0.004, 0.785)),
    "chest": ("spine", (0, -0.006, 0.885)),
    "neck": ("chest", (0, 0.004, 1.030)),
    "head": ("neck", (0, 0.020, 1.083)),
    "eye_r": ("head", HEAD + EYE),
    "lid_r": ("head", HEAD + EYE),
    "brow_r": ("head", HEAD + (0.0580, 0.1120, 0.0740)),
    "shoulder_r": ("chest", (0.040, -0.006, 0.985)),
    "upper_arm_r": ("shoulder_r", SHOULDER),
    "forearm_r": ("upper_arm_r", ELBOW),
    "hand_r": ("forearm_r", WRIST),
    "fingers_r": ("hand_r", on_hand(0.074, 0.0, 0.0)),
    "tips_r": ("fingers_r", on_hand(0.100, 0.0, 0.004)),
    # İşaret parmağının eklemleri öbürleriyle aynı yerdedir; aynı bükülürse el tek parça davranır.
    "index_r": ("hand_r", on_hand(0.074, 0.0, 0.0)),
    "index_tip_r": ("index_r", on_hand(0.100, 0.0, 0.004)),
    "thumb_r": ("hand_r", on_hand(0.026, 0.030, 0.007)),
    "thigh_r": ("hips", (0.078, 0.0, 0.700)),
    "shin_r": ("thigh_r", (0.080, 0.010, 0.392)),
    "foot_r": ("shin_r", (0.082, -0.012, 0.085)),
}
for _bone, (_parent, _joint) in list(BONES.items()):
    if _bone.endswith("_r"):
        BONES[_bone[:-2] + "_l"] = (_parent[:-2] + "_l" if _parent.endswith("_r") else _parent, np.asarray(_joint) * (-1, 1, 1))


def joint(bone):
    return np.asarray(BONES[bone][1], float)


# --- Elbisenin üstü --------------------------------------------------------------------

def trunk_field(p):
    p = np.stack([np.abs(p[..., 0]), p[..., 1], p[..., 2]], -1)
    d = egg(p, (0, -0.010, 0.920), (0.124, 0.096, 0.128))
    d = join(d, egg(p, (0, 0.010, 0.775), (0.148, 0.130, 0.125)), 0.060)
    d = join(d, egg(p, (0.046, 0.056, 0.892), (0.058, 0.046, 0.050)), 0.045)
    return join(d, egg(p, (0, -0.002, 1.015), (0.066, 0.062, 0.040)), 0.030)


def arm_field(p, extra=0.0):
    p = np.stack([np.abs(p[..., 0]), p[..., 1], p[..., 2]], -1)
    near_wrist = ELBOW + (WRIST - ELBOW) * 0.62
    end = ELBOW + (WRIST - ELBOW) * 0.76  # manşetin içinde biter
    path = [SHOULDER - ARM_DIR * 0.012, SHOULDER + ARM_DIR * 0.075, ELBOW, near_wrist, end]
    return rope(p, path, [r + extra for r in (0.056, 0.055, 0.050, 0.051, 0.035)])


def top_field(p):
    return join(trunk_field(p), arm_field(p), 0.030)


def trunk_weights(p):
    """Gövdenin üstünde duran her şeyin ağırlığı; elbise, önlük ve şal aynısını kullandığı için birbirine girmez."""
    side = np.where(p[:, 0] >= 0, "r", "l")
    q = np.stack([np.abs(p[:, 0]), p[:, 1], p[:, 2]], -1)
    z = q[:, 2]
    hips, chest = 1 - smooth(0.735, 0.815, z), smooth(0.840, 0.925, z)
    arm = smooth(-0.030, 0.045, trunk_field(q) - arm_field(q))
    upper = arm * smooth(-0.030, 0.055, (q - SHOULDER) @ ARM_DIR)
    collar = 0.7 * smooth(0.045, 0.110, q[:, 0]) * smooth(0.925, 0.985, z)
    shoulder = (arm - upper) + (1 - arm) * collar
    fore = upper * smooth(-0.036, 0.036, (q - ELBOW) @ unit(ARM_DIR + FORE_DIR))
    trunk = 1 - upper - shoulder
    made = {"hips": trunk * hips, "spine": trunk * (1 - hips - chest), "chest": trunk * chest}
    for s in "rl":
        here = side == s
        made["shoulder_" + s] = shoulder * here
        made["upper_arm_" + s] = (upper - fore) * here
        made["forearm_" + s] = fore * here
    return made


def over_dress(p, grid=None, slope=0.14):
    """Elbisenin üstünde duran kumaşın ağırlığı: altına düşen elbise noktasınınki. Kol kalkınca kumaş yenle birlikte gider.

    grid (satır, sütun) verilirse kolun payı gövdeye doğru sütun sütun azalır: kalkan kolla göğüs arasında kumaş tek
    yerden gerilmez, çadır gibi açılır."""
    p = p.copy()
    for _ in range(4):
        p -= gradient(top_field, p) * top_field(p)[:, None]
    made = trunk_weights(p)
    for side in "rl" if grid else "":
        upper, fore = "upper_arm_" + side, "forearm_" + side
        arm = made[upper] + made[fore]
        wide = arm.reshape(grid).copy()
        for _ in range(int(1 / slope) + 1):
            wide[:, 1:] = np.maximum(wide[:, 1:], wide[:, :-1] - slope)
            wide[:, :-1] = np.maximum(wide[:, :-1], wide[:, 1:] - slope)
        wide = np.maximum(arm, smooth(0, 1, wide.ravel()))
        for bone in made:
            if bone not in (upper, fore):
                made[bone] = made[bone] * (1 - wide) / np.maximum(1 - arm, 1e-6)
        made[upper] = made[upper] + wide - arm
    return made


def solid(field, low, high, voxel, faces, paint, relax=2):
    """Uzaklık alanından kapalı yüzey üretir, sadeleştirir ve noktaları yeniden yüzeye oturtur."""
    low, high = np.asarray(low, float), np.asarray(high, float)
    counts = np.ceil((high - low) / voxel).astype(int) + 1
    axes = [low[i] + voxel * np.arange(counts[i]) for i in range(3)]
    grid = np.stack(np.meshgrid(*axes, indexing="ij"), -1)
    volume = vdb.FloatGrid(1.0)
    volume.copyFromArray(field(grid).astype(np.float32))
    points, quads = volume.convertToQuads(0.0)
    mesh = bpy.data.meshes.new("ham")
    mesh.from_pydata((points * voxel + low).tolist(), [], quads[:, ::-1].tolist())
    thing = bpy.data.objects.new("ham", mesh)
    bpy.context.collection.objects.link(thing)
    thin = thing.modifiers.new("DECIMATE", "DECIMATE")
    thin.ratio = min(1.0, faces / (2 * len(quads)))
    bpy.context.view_layer.update()
    ready = bpy.data.meshes.new_from_object(thing.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    made = np.empty(len(ready.vertices) * 3)
    ready.vertices.foreach_get("co", made)
    made = made.reshape(-1, 3)
    polygons = [tuple(polygon.vertices) for polygon in ready.polygons]
    bpy.data.objects.remove(thing, do_unlink=True)
    for _ in range(relax):
        made -= gradient(field, made) * field(made)[:, None]
    # Dönüş yönü dışa baksın.
    a, b, c = (made[[face[i] for face in polygons]] for i in range(3))
    outward = np.sum(np.cross(b - a, c - a) * gradient(field, (a + b + c) / 3), 1).sum()
    return Part(made, polygons if outward > 0 else [face[::-1] for face in polygons], paint)


def even(part, field, size, rounds=6):
    """Yüzeyi hemen hemen eş kenarlı üçgenlerle yeniden örer. Sadeleştiricinin bıraktığı ince uzun üçgenler eklem
    bükülünce ters döner ve delik gibi görünür. size: noktalara göre istenen kenar boyu."""
    mesh = bmesh.new()
    corners = [mesh.verts.new(point) for point in part.points]
    for face in part.faces:
        mesh.faces.new([corners[i] for i in face])
    bmesh.ops.triangulate(mesh, faces=mesh.faces[:])

    def measured():
        middle = np.array([(edge.verts[0].co + edge.verts[1].co) / 2 for edge in mesh.edges])
        return list(zip(mesh.edges[:], np.array([edge.calc_length() for edge in mesh.edges]) / size(middle)))

    for _ in range(rounds):
        for _ in range(4):
            long = [edge for edge, length in measured() if length > 1.40]
            if not long:
                break
            bmesh.ops.subdivide_edges(mesh, edges=long, cuts=1)
            bmesh.ops.triangulate(mesh, faces=[face for face in mesh.faces if len(face.verts) > 3])
        short, touched = [], set()
        for edge, length in sorted(measured(), key=lambda pair: pair[1]):
            if length > 0.72:
                break
            rings = [{other.other_vert(end) for other in end.link_edges} for end in edge.verts]
            around = rings[0] | rings[1]
            if len(rings[0] & rings[1]) == 2 and not around & touched:
                touched |= around
                short.append(edge)
        bmesh.ops.collapse(mesh, edges=short)
        for method in ("AREA", "ANGLE", "AREA"):
            bmesh.ops.beautify_fill(mesh, faces=mesh.faces[:], edges=mesh.edges[:], method=method)
        # Noktalar yüzey üstünde komşularının ortasına kayar.
        mesh.verts.index_update()
        points = np.array([vertex.co for vertex in mesh.verts])
        ends = np.array([[vertex.index for vertex in edge.verts] for edge in mesh.edges])
        total, count = np.zeros_like(points), np.zeros(len(points))
        for a, b in (ends.T, ends.T[::-1]):
            np.add.at(total, a, points[b])
            np.add.at(count, a, 1)
        away = unit(gradient(field, points))
        move = total / np.maximum(count, 1)[:, None] - points
        points += 0.7 * (move - np.sum(move * away, 1)[:, None] * away)
        for _ in range(2):
            points -= gradient(field, points) * field(points)[:, None]
        for vertex, point in zip(mesh.verts, points):
            vertex.co = point
    mesh.verts.index_update()
    made = Part([vertex.co[:] for vertex in mesh.verts], [[vertex.index for vertex in face.verts] for face in mesh.faces], part.paint)
    mesh.free()
    return made


def around_uv(part, chart):
    """Silindir sarması: chart noktaları (açı, yarıçap, boy) olarak verir; ek yerindeki yüzler tek yana toplanır."""
    angle, radius, height = chart(part.points)
    made = []
    for face in part.faces:
        turn = angle[list(face)]
        turn = np.where(turn < turn.max() - math.pi, turn + 2 * math.pi, turn)
        made += [(a * r, h) for a, r, h in zip(turn, radius[list(face)], height[list(face)])]
    return np.array(made)


PANEL_Z, PANEL_X = (0.780, 0.860, 0.930, 0.990), (0.044, 0.053, 0.052, 0.040)
"""Elbisenin önünde, hırka açıkken görünen dilimin yarı eni (yüksekliğe göre)."""


@lru_cache(None)
def dress_top():
    """Elbisenin üstü iki kez ikiye ayrılır: hep görünen yer ile yalnızca şalsız takımlarda görünen yer; kollar ve sırt (hırka
    olabilir) ile öndeki dilim (hep elbise). Sırası: açık yanlar, açık ön, örtülü yanlar, örtülü ön."""
    part = solid(top_field, (-0.42, -0.16, 0.66), (0.42, 0.18, 1.07), 0.0060, 5000, "nine_ust")
    part = even(part, top_field, lambda p: 0.0195 - 0.0042 * smooth(-0.010, 0.020, trunk_field(p) - arm_field(p)))
    # Dilimin kenarına yakın noktalar kenarın üstüne çekilir; sınır tırtıksız iner.
    p = part.points
    away = np.abs(p[:, 0]) - np.interp(p[:, 2], PANEL_Z, PANEL_X)
    near = (np.abs(away) < 0.0085) & (p[:, 1] > 0.02) & (p[:, 2] > 0.76)
    p[near, 0] -= np.sign(p[near, 0]) * away[near]
    for _ in range(3):
        slope = gradient(top_field, p[near])
        slope[:, 0] = 0
        p[near] -= unit(slope) * top_field(p[near])[:, None]

    def low(p):
        """Eteğin içinde kalan, hiç görünmeyen yer."""
        return (p[:, 2] < WAIST - 0.050) & (trunk_field(p) < arm_field(p))

    def under_shawl(p):
        """Şalın altında kalan yer; kol kalkınca altı görünen göğüs yanı ve koltuk altı bunun dışındadır."""
        away = p - CAPE
        turn, lift = np.degrees(np.arctan2(np.abs(away[:, 0]), away[:, 1])), np.degrees(np.arctan2(away[:, 2], np.hypot(away[:, 0], away[:, 1])))
        outside = np.stack([np.abs(p[:, 0]), p[:, 1], p[:, 2]], -1) - SHOULDER
        outside -= (outside @ ARM_DIR)[:, None] * ARM_DIR
        margin = np.where((arm_field(p) < trunk_field(p)) & (outside @ (0.8, 0, 0.6) > 0.005), 18, 34)
        return (turn > shawl_opening(np.clip((70 - lift) / (70 - shawl_hem(turn)), 0, 1)) + 27 / np.cos(np.radians(np.clip(lift, 0, 68)))) & (lift > shawl_hem(turn) + margin) & (lift < 66)
    part.cut(low(part.points)).trim()
    part.weigh(trunk_weights(part.points))
    arm = trunk_field(part.points) > arm_field(part.points)

    def trunk_chart(p):
        return np.arctan2(p[:, 0], p[:, 1]), np.full(len(p), 0.130), p[:, 2] - 0.80

    def arm_chart(p):
        q = np.stack([np.abs(p[:, 0]), p[:, 1], p[:, 2]], -1) - SHOULDER
        along = q @ ARM_DIR
        out = q - along[:, None] * ARM_DIR
        lift = np.cross(ARM_DIR, (0, 1.0, 0))
        return np.arctan2(out @ lift, out[:, 1]) + 9.0 * np.sign(p[:, 0]), np.full(len(p), 0.052), -along
    trunk_uv, arm_uv = around_uv(part, trunk_chart), around_uv(part, arm_chart)
    pick = np.repeat([arm[list(face)].mean() > 0.5 for face in part.faces], [len(face) for face in part.faces])
    part.uv = np.where(pick[:, None], arm_uv, trunk_uv)
    hidden = under_shawl(part.points) | low(part.points)
    ahead = (np.abs(part.points[:, 0]) < np.interp(part.points[:, 2], PANEL_Z, PANEL_X) + 0.0005) & (part.points[:, 1] > 0.02)
    owner = [2 * int(hidden[list(face)].all()) + int(ahead[list(face)].all()) for face in part.faces]
    made = split(part, owner, [(1, None)] * 4)
    for piece in made[1::2]:
        piece.paint = "nine_elbise"
    return made


def chest_front(x, z):
    """Gövdenin önünün y'si; göğüslük, hırka kenarı ve göğüsteki süsler buna yaslanır."""
    x, z = np.broadcast_arrays(np.asarray(x, float), np.asarray(z, float))
    origin = np.stack([x.ravel(), np.zeros(x.size), z.ravel()], -1)
    return march(lambda q: trunk_field(q + origin), np.broadcast_to([0, 1.0, 0], origin.shape), 0.0, 0.25).reshape(x.shape)


def cuff():
    """Bileği saran krem manşet ve büzgüsü."""
    along = np.array([0.77, 0.79, 0.83, 0.90, 0.95, 1.00, 1.045, 1.035, 0.97, 0.90])
    size = np.array([0.0375, 0.0408, 0.0405, 0.0350, 0.0342, 0.0368, 0.0408, 0.0392, 0.0310, 0.0255])
    sides = 48
    angle = 2 * np.pi * np.arange(sides) / sides
    wave = 1 + np.outer(np.interp(along, [0.77, 0.90, 1.045], [0, 0, 0.060]), np.cos(8 * angle))
    ring = (np.cos(angle)[:, None] * HAND[1] + np.sin(angle)[:, None] * HAND[2])[None] * (size[:, None] * wave)[..., None]
    points = (ELBOW + (WRIST - ELBOW) * along[:, None])[:, None] + ring
    part = Part(points.reshape(-1, 3), weave(len(along), sides, closed=True), "nine_onluk").pot(3)
    return part.on("forearm_r").facing()


def hand():
    """Tombul sağ el; parmaklar bitişik ama ayrı seçilir. İşaret parmağı ayrıktır, tek başına da kalkar."""
    def field(p):
        q = (p - WRIST) @ HAND.T
        d = egg(q, (0.044, 0.001, 0.000), (0.046, 0.042, 0.021))
        d = join(d, stick(q, (-0.050, 0, 0), (0.016, 0, 0), 0.0225, 0.0245), 0.022)
        tips = None
        for y, long, thick in ((0.0088, 0.053, 0.0114), (-0.0098, 0.049, 0.0112), (-0.0272, 0.038, 0.0102)):
            finger = rope(q, [(0.066, y * 0.94, 0.000), (0.074 + long * 0.42, y, 0.003), (0.074 + long, y * 0.98, 0.013)], [thick, thick, thick * 0.92])
            tips = finger if tips is None else join(tips, finger, 0.0030)
        index = rope(q, [(0.066, 0.0275, 0.000), (0.092, 0.0335, 0.003), (0.120, 0.0355, 0.013)], [0.0110, 0.0110, 0.0102])
        d = join(d, np.minimum(tips, index), 0.010)
        thumb = rope(q, [(0.016, 0.022, 0.006), (0.040, 0.047, 0.012), (0.066, 0.055, 0.017)], [0.0150, 0.0132, 0.0112])
        return join(d, thumb, 0.012)
    middle = on_hand(0.04, 0, 0)
    part = solid(field, middle - 0.115, middle + 0.115, 0.0014, 1700, "nine_ten")
    q = (part.points - WRIST) @ HAND.T
    thumb = smooth(0.026, 0.040, q[:, 1]) * smooth(0.088, 0.070, q[:, 0] - np.maximum(q[:, 1] - 0.045, 0) * 2)
    fingers = smooth(0.062, 0.084, q[:, 0]) * (1 - thumb)
    tips = fingers * smooth(0.090, 0.110, q[:, 0])
    fore = 1 - smooth(-0.022, 0.006, q[:, 0])
    first = smooth(-0.0012, 0.0012, q[:, 1] - np.interp(q[:, 0], [0.070, 0.092, 0.120], [0.0185, 0.0213, 0.0230]))
    part.weigh({"forearm_r": fore, "thumb_r": thumb * (1 - fore), "hand_r": (1 - fore) * (1 - thumb) - fingers,
                "tips_r": tips * (1 - first), "fingers_r": (fingers - tips) * (1 - first), "index_tip_r": tips * first, "index_r": (fingers - tips) * first})
    pink = np.array([0.930, 0.480, 0.430])
    part.tint(pink, 0.26 * smooth(0.112, 0.128, q[:, 0]) + 0.16 * np.exp(-((q[:, 0] - 0.074) / 0.012) ** 2) * smooth(0.0, -0.012, q[:, 2]))
    return part


# --- Etek --------------------------------------------------------------------------------

def flow(x, xs, ys):
    """Noktalardan geçen yumuşak fonksiyon; uçlarda doğrusal sürer."""
    xs, ys = np.asarray(xs, float), np.asarray(ys, float)
    slope = np.gradient(ys, xs, axis=0)
    x = np.asarray(x, float)
    i = np.clip(np.searchsorted(xs, x) - 1, 0, len(xs) - 2)
    h = xs[i + 1] - xs[i]
    t = (x - xs[i]) / h
    inside = np.clip(t, 0, 1)
    a, b, c, d = 2 * inside ** 3 - 3 * inside ** 2 + 1, inside ** 3 - 2 * inside ** 2 + inside, 3 * inside ** 2 - 2 * inside ** 3, inside ** 3 - inside ** 2
    made = a * ys[i] + b * h * slope[i] + c * ys[i + 1] + d * h * slope[i + 1]
    return made + np.where(t < 0, t * h * slope[i], 0) + np.where(t > 1, (t - 1) * h * slope[i + 1], 0)


WAIST, HEM = 0.800, 0.110
# Ayakta: v (0 bel, 1 etek ucu) -> yarı en, yarı derinlik, öne kayma
STAND = np.array([(0.00, 0.137, 0.118, 0.008), (0.06, 0.158, 0.140, 0.008), (0.14, 0.181, 0.163, 0.006), (0.28, 0.205, 0.187, 0.003), (0.50, 0.224, 0.208, 0.001),
                  (0.72, 0.241, 0.226, 0.002), (0.88, 0.255, 0.240, 0.003), (1.00, 0.264, 0.249, 0.004)])
# Otururken: v -> yarı en, ön çizgi (y, z), arka çizgi (y, z). Ön yüz kucağa yatar, dizden aşağı dökülür.
SIT = np.array([(0.00, 0.137, 0.126, 0.660, -0.110, 0.660), (0.08, 0.166, 0.160, 0.612, -0.150, 0.600), (0.15, 0.186, 0.186, 0.592, -0.166, 0.548), (0.26, 0.202, 0.246, 0.574, -0.140, 0.488),
                (0.37, 0.207, 0.304, 0.549, -0.050, 0.466), (0.47, 0.206, 0.347, 0.512, 0.062, 0.458), (0.57, 0.203, 0.370, 0.447, 0.165, 0.430), (0.71, 0.206, 0.382, 0.332, 0.200, 0.322),
                (0.86, 0.213, 0.394, 0.214, 0.192, 0.212), (1.00, 0.222, 0.404, 0.106, 0.180, 0.112)])


PLEATS = 13


def pleat(phi):
    """Kıvrımların evresi; her 2 pi bir kıvrımdır, araları eşit değildir."""
    return PLEATS * phi + 0.55 * np.sin(3 * phi + 0.6) + 0.35 * np.sin(2 * phi)


def pleat_columns(each):
    """Her kıvrıma eşit sayıda düşen sütun açıları (bir tam tur, son sütun ilkinin eşi): sırtlar ve vadiler hep yakalanır."""
    dense = np.linspace(-np.pi - 0.5, np.pi + 0.5, 4000)
    step = 2 * np.pi / each
    first = math.ceil(pleat(-np.pi) / step) * step
    return np.interp(first + step * np.arange(PLEATS * each + 1), pleat(dense), dense)


def folds(phi, v):
    """Eteğin yumuşak kıvrımları; belde kaybolur, uca doğru açılır."""
    wave = np.cos(pleat(phi))
    return wave * (1 + 0.32 * np.sin(5 * phi + 1.1)) * smooth(0.02, 0.95, v)


def drape(phi, v, pose="stand", out=0.0):
    """Eteğin üstündeki nokta. phi 0 önde, pozitif Nine'nin sağında; out yüzeyden dışarı pay."""
    phi, v = np.broadcast_arrays(np.asarray(phi, float), np.asarray(v, float))

    def base(phi, v):
        s, c = np.sin(phi), np.cos(phi)
        fold = folds(phi, v)
        if pose == "sit":
            row = [flow(v, SIT[:, 0], SIT[:, i]) for i in range(1, 6)]
            wide, fy, fz, by, bz = row
            calm = 1 - 0.55 * smooth(0.10, 0.25, v) * smooth(0.62, 0.45, v)
            # Kesit köşeleri hafif dolgun: kumaş kucakta düz, yanlarda dik iner.
            size = (np.abs(s) ** 2.5 + np.abs(c) ** 2.5) ** (-1 / 2.5)
            ease = 1 + 0.050 * fold * calm
            x = wide * s * size * ease
            half = c * size * ease
            y, z = (fy + by) / 2 + (fy - by) / 2 * half, (fz + bz) / 2 + (fz - bz) / 2 * half
            # İki bacağın arasında kumaş hafifçe çöker.
            valley = np.exp(-(x / 0.050) ** 2) * smooth(0.2, 0.9, c)
            z = z - 0.014 * valley * smooth(0.18, 0.32, v) * smooth(0.60, 0.48, v)
            y = y - 0.016 * valley * smooth(0.50, 0.66, v)
            return np.stack([x, y, z], -1)
        wide, deep, shift = (flow(v, STAND[:, 0], STAND[:, i]) for i in range(1, 4))
        ease = 1 + 0.075 * fold
        z = WAIST + (HEM - WAIST) * v + 0.005 * fold * smooth(0.8, 1.0, v)
        x, y = wide * s * ease, shift + deep * c * ease
        if pose == "lie":
            # Sırtüstü yatarken arkası yatağa yaslanır, önü bacakların üstüne iner.
            down = smooth(0.02, 0.22, v)
            y = np.where(c > 0, y * (1 - down) + (0.128 * c * (1 + 0.03 * fold)) * down, y * (1 - down) + (0.106 * c) * down)
            x = x * (1 + 0.03 * down)
        if pose == "lift":
            # Koşarken etek iki yandan tutulup kaldırılır.
            up = np.clip(v, 0, 1.2) ** 1.4
            z = z + up * (0.052 + 0.075 * s * s)
            x, y = x * (1 - 0.06 * up), y * (1 - 0.05 * up)
        return np.stack([x, y, z], -1)

    made = base(phi, v)
    if np.any(np.asarray(out) != 0):
        e = 1e-3
        n = unit(np.cross(base(phi + e, v) - base(phi - e, v), base(phi, v + e) - base(phi, v - e)))
        made = made + n * np.asarray(out, float)[..., None]
    return made


def drape_weights(phi, v):
    """Yürürken etek bacakları yarı yarıya izler; geri kalanı kalçadan sallanır."""
    phi, v = np.broadcast_arrays(np.asarray(phi, float), np.asarray(v, float))
    phi, v = phi.ravel(), v.ravel()
    hips = 1 - smooth(0.02, 0.20, v)
    leg = 0.56 * smooth(0.10, 0.52, v)
    right = smooth(-0.62, 0.62, np.sin(phi))
    low = smooth(0.50, 0.68, v)
    loose = 1 - leg
    made = {"hips": loose * hips, "skirt": loose * (1 - hips)}
    for s, share in (("r", right), ("l", 1 - right)):
        made["thigh_" + s] = leg * share * (1 - low)
        made["shin_" + s] = leg * share * low
    return made


SEAT = 0.460
SIT_HIPS = np.array([0.0, 0.0, SEAT + 0.100])
SIT_ANKLE = np.array([0.0860, 0.3000, 0.1250])


def two_bones(start, end, first, second, pole):
    """İki kemikli kol ya da bacağın orta eklemi."""
    line = end - start
    far = min(np.linalg.norm(line), (first + second) * 0.999)
    along = unit(line)
    side = unit(pole - along * (pole @ along))
    a = (first ** 2 - second ** 2 + far ** 2) / (2 * far)
    return start + along * a + side * math.sqrt(max(first ** 2 - a ** 2, 0.0)), start + along * far


def shortest_turn(a, b):
    a, b = unit(a), unit(b)
    axis = np.cross(a, b)
    if np.linalg.norm(axis) < 1e-9:
        return np.eye(3)
    return rotation(axis, math.degrees(math.atan2(np.linalg.norm(axis), a @ b)))


def sit_moves():
    """Oturma duruşunda her kemiğin noktaya yaptığı iş: p -> R p + t. Oyundaki oturuşla aynıdır."""
    moves = {}
    slide = SIT_HIPS - joint("hips")
    for bone in ("hips", "skirt", "spine", "chest"):
        moves[bone] = (np.eye(3), slide)
    for s, sign in (("r", 1), ("l", -1)):
        hip, knee, ankle = joint("thigh_" + s), joint("shin_" + s), joint("foot_" + s)
        start, goal = hip + slide, SIT_ANKLE * (sign, 1, 1)
        bend, end = two_bones(start, goal, np.linalg.norm(knee - hip), np.linalg.norm(ankle - knee), np.array([0.10 * sign, 1.0, 0.35]))
        thigh, shin = shortest_turn(knee - hip, bend - start), shortest_turn(ankle - knee, end - bend)
        moves["thigh_" + s] = (thigh, start - thigh @ hip)
        moves["shin_" + s] = (shin, bend - shin @ knee)
    return moves


def unsit(part, seated):
    """Otururken istenen yeri, kemiklerin etkisi geri alınmış biçime (blend shape) çevirir."""
    moves = sit_moves()
    turn, slide = np.zeros((len(part.points), 3, 3)), np.zeros((len(part.points), 3))
    for bone, weight in part.weights.items():
        r, t = moves[bone]
        turn += weight[:, None, None] * r
        slide += weight[:, None] * t
    part.keys["sit"] = np.linalg.solve(turn, (np.asarray(seated).reshape(-1, 3) - slide)[..., None])[..., 0]
    return part


def draped(phi, v, out, faces, paint, uv=None, color=None):
    """Etek yüzeyine yatan parça: ayakta, otururken ve koşarkenki biçimleriyle."""
    part = Part(drape(phi, v, "stand", out).reshape(-1, 3), faces, paint, color, uv)
    part.weigh(drape_weights(phi, v))
    unsit(part, drape(phi, v, "sit", out))
    for pose in ("lift", "lie"):
        part.keys[pose] = drape(phi, v, pose, out).reshape(-1, 3)
    return part


def cone_uv(phi, v):
    """Eteğin açılımı (yukarısı artı); motifler belde de uçta da yuvarlak ve dik kalır."""
    k = 0.17
    far = flow(v, STAND[:, 0], STAND[:, 1]) / k
    return far * np.sin(k * phi), -far * np.cos(k * phi)


def skirt():
    turn = pleat_columns(8)
    columns = len(turn) - 1

    def sheet(rows, slot, plain):
        """Eteğin satır satır bir bölümü; vadileri hafif koyudur ki kıvrımlar uzaktan da seçilsin."""
        phi, v = np.meshgrid(turn[:-1], rows)
        u, w = cone_uv(*np.meshgrid(turn, rows))
        uv = None if plain else weave_uv(u, w[:, :-1], closed=True)
        part = draped(phi, v, np.zeros_like(phi), weave(len(rows), columns, closed=True), "nine_elbise", uv).facing((0, 0, 0.4)).pot(slot)
        part.tint(part.base * (0.70, 0.62, 0.76), 0.42 * smooth(0.1, -1.0, folds(phi, v).ravel()) * smooth(0.05, 0.5, v.ravel()))
        # Önlüğün altında kalan yüzler hiç görünmez; bırakılsa bacak bükülünce önlüğü delip çıkarlardı.
        wide, end = apron_edge(v.ravel(), np.abs(np.arctan2(np.sin(phi), np.cos(phi))).ravel())
        return part.cut((wide > 0.034) & (v.ravel() < end - 0.034 / SKIRT_LONG))
    outer = [sheet(np.append(np.linspace(0.0, 0.93, 16), 0.955), 1, False), sheet(np.array([0.955, 1.0]), 2, True)]

    # Koyu iç etek: dantelin arkasından başlar, dizlerin üstünde kapanır.
    inner_v = np.array([0.985, 0.90, 0.78, 0.66, 0.56])
    out = np.array([-0.007, -0.010, -0.012, -0.014, -0.016])
    phi2, rows2 = np.meshgrid(pleat_columns(4)[:-1], inner_v)
    count = phi2.shape[1]
    outs = np.broadcast_to(out[:, None], phi2.shape)

    def closed(pose, *lift):
        sheet = drape(phi2, rows2, pose, outs)
        return np.vstack([sheet.reshape(-1, 3), sheet[-1].mean(0) + lift])
    lining = Part(closed("stand", 0, 0, 0.03), weave(len(inner_v), count, closed=True), "nine_astar")
    cap(lining.faces, len(inner_v) - 1, count, len(lining.points) - 1)
    lining.weigh({bone: np.append(w, w[-count:].mean()) for bone, w in drape_weights(phi2, rows2).items()})
    unsit(lining, closed("sit", 0, -0.01, 0.02))
    lining.keys["lift"], lining.keys["lie"] = closed("lift", 0, 0, 0.03), closed("lie", 0, 0, 0.03)
    lining.facing((0, 0, 0.2), inward=True)

    # Etek ucundan bir parmak görünen dantel; ucun hemen arkasına dikilidir, arada boşluk kalmaz.
    waves, sides = 26, 130
    phi3, rows3 = np.meshgrid(np.linspace(-np.pi, np.pi, sides + 1)[:-1], [0.965, 0.999, 1.036])
    grow = np.array([0, 0.0, 1.0])[:, None]
    behind = np.array([-0.0060, -0.0012, 0.0010])[:, None]
    lace = draped(phi3, rows3 + 0.007 * np.abs(np.cos(waves / 2 * phi3)) * grow, behind + 0.0040 * np.cos(waves * phi3) * grow, weave(3, sides, closed=True), "nine_onluk").pot(3)
    return outer + [lining, lace.facing((0, 0, 0.1))]


# --- Önlük, kuşak, cep ----------------------------------------------------------------

SKIRT_LONG = WAIST - HEM


def beside(phi, v, sideways, down):
    """Etek yüzeyinde metre cinsinden kaydırılmış (phi, v)."""
    return phi + sideways / flow(v, STAND[:, 0], STAND[:, 1]), v + down / SKIRT_LONG


def apron_width(v):
    """Önlüğün yarı eni (açı)."""
    return np.radians(76 - 14 * smooth(0.030, 0.400, v))


def apron_end(c):
    """Önlüğün ucu (v); köşeleri yuvarlaktır. c ortada 0, kenarda 1."""
    return 0.780 - 0.150 * smooth(0.55, 1.0, np.abs(c)) ** 1.4


def apron_edge(v, phi):
    """Etekteki noktanın önlüğün yan kenarından içeride kalma payı (m) ve orada önlüğün bittiği v."""
    return (apron_width(v) - phi) * flow(v, STAND[:, 0], STAND[:, 1]), apron_end(phi / apron_width(v))


def apron():
    parts = []
    columns, rows = 39, 13
    c, t = np.meshgrid(np.linspace(-1, 1, columns), np.linspace(0, 1, rows))
    v = 0.030 + (apron_end(c) - 0.030) * t
    phi = c * apron_width(v)
    out = 0.0080 + 0.0028 * np.cos(c * 34) * np.exp(-t / 0.22)
    u, w = cone_uv(phi, v)
    cloth = draped(phi, v, out, weave(rows, columns), "nine_onluk", weave_uv(u, w)).pot(1)
    parts.append(cloth)

    # Kenar fırfırı: iki yandan iner, altı dolaşır.
    edge_phi = np.concatenate([phi[:, 0], phi[-1, 1:-1], phi[::-1, -1]])
    edge_v = np.concatenate([v[:, 0], v[-1, 1:-1], v[::-1, -1]])
    line = np.stack([edge_phi * flow(edge_v, STAND[:, 0], STAND[:, 1]), edge_v * SKIRT_LONG], -1)
    far = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))])
    k = np.linspace(0, far[-1], 133)
    line = np.stack([np.interp(k, far, line[:, 0]), np.interp(k, far, line[:, 1])], -1)
    away = unit(np.gradient(line, axis=0)) @ np.array([[0, 1.0], [-1.0, 0]])
    wave = np.cos(np.arange(133) * 2 * np.pi / 4)
    reach = np.array([-0.004, 0.012, 0.027])[:, None] * smooth(0, 0.05, k) * smooth(far[-1], far[-1] - 0.05, k)
    spot = line[None] + away[None] * reach[..., None]
    rv = spot[..., 1] / SKIRT_LONG
    rphi = spot[..., 0] / flow(rv, STAND[:, 0], STAND[:, 1])
    frill = np.array([0.0095, 0.0105, 0.0090])[:, None] + np.array([0.0, 0.0026, 0.0060])[:, None] * wave
    ruffle = draped(rphi, rv, frill, weave(3, 133), "nine_onluk").pot(2)
    parts.append(ruffle)

    # Kuşak ve arkada fiyonk.
    ribbon = dye("nine_onluk", 4)
    phi, v = np.meshgrid(np.linspace(-np.pi, np.pi, 53)[:-1], [-0.022, -0.016, 0.022, 0.050, 0.056])
    out = np.array([0.004, 0.011, 0.012, 0.011, 0.004])[:, None]
    parts.append(draped(phi, v, np.broadcast_to(out, phi.shape), weave(5, 52, closed=True), "nine_onluk").pot(4).facing((0, 0, 0.8)))
    knot = np.array([0, -0.134, 0.784])
    for side in (-1, 1):
        petal = blob((0, 0, 0), (1, 1, 1), "nine_onluk", 14, ribbon, rotation((0, 1, 0), 90))
        k = (petal.points[:, 0] + 1) / 2
        # Düğümde büzülen, uçta dolgunlaşan yaprak; ortasından hafifçe katlanır.
        tall = 0.010 + 0.030 * smooth(0.0, 0.85, k)
        crease = np.exp(-(petal.points[:, 2] / 0.45) ** 2) * smooth(0.0, 0.3, k) * smooth(1.0, 0.6, k)
        x, y, z = k * 0.094, petal.points[:, 1] * 0.017 * (1 - 0.55 * crease), petal.points[:, 2] * tall
        petal.points = np.stack([side * x, y - 0.010 * np.sin(np.pi * k), z + 0.012 * k ** 2], -1) + knot
        petal.tint(ribbon * 0.70, 0.55 * smooth(0.30, 0.05, k) + 0.25 * crease)
        parts.append(petal.facing().on("hips").dyed(4, ribbon))
        t = np.linspace(0, 1, 8)[:, None]
        wide = np.array([-1.0, 0, 1.0]) * (0.010 + 0.014 * t)
        tail_phi, tail_v = beside(np.pi - side * (0.03 + 0.22 * t), 0.02 + 0.34 * t, wide, 0.012 * np.array([1.0, 0, 1.0]) * t ** 4)
        parts.append(draped(tail_phi, tail_v, 0.010 + 0.005 * np.sin(5 * t + side), weave(8, 3), "nine_onluk").pot(4))
    parts.append(blob(knot + (0, -0.010, 0), (0.016, 0.014, 0.018), "nine_onluk", 12).pot(4).on("hips"))
    return parts + pocket()


POCKET = (math.radians(27), 0.350)
"""Cebin ortası (phi, v)."""


def pocket():
    """Cebin içinden bir yumak taşar."""
    middle = POCKET
    x, y = np.meshgrid(np.linspace(-1, 1, 11), np.linspace(-1, 1, 9))
    # Alt köşeler yuvarlak, üst kenar düz.
    narrow = 1 - 0.30 * smooth(0.1, 1.0, y) ** 1.6
    dome = (1 - np.abs(x) ** 4) * (1 - np.clip(y, 0, 1) ** 4)
    phi, v = beside(middle[0], middle[1], x * 0.060 * narrow, y * 0.054)
    out = 0.0090 + 0.0110 * dome * (1 + 0.5 * smooth(-0.2, -1.0, y))
    out = np.where((np.abs(x) > 0.99) | (y > 0.99), 0.0070, out)
    cloth = draped(phi, v, out, weave(9, 11), "nine_onluk").pot(3)
    trim = np.stack([phi[0], v[0]], -1)
    edge = [draped(trim[:, 0][None] * np.ones((3, 1)), trim[:, 1][None] + np.array([-0.012, -0.004, 0.016])[:, None], np.stack([out[0] + 0.001, out[0] + 0.0045, out[0] + 0.002]), weave(3, 11), "nine_onluk").pot(4)]
    ball_phi, ball_v = beside(middle[0], middle[1], -0.010, -0.058)
    yarn = blob((0, 0, 0), (0.0270, 0.0270, 0.0270), "nine_kumas", 16, YARN, rotation((1, 0.3, 0.2), 50))
    turn = np.arctan2(yarn.points[:, 0], yarn.points[:, 2])
    yarn.tint(YARN * 0.72, 0.8 * np.abs(np.sin(turn * 4.5)) ** 6)
    spots = {pose: drape(ball_phi, ball_v, pose, 0.012) for pose in ("stand", "sit", "lift", "lie")}
    rest = yarn.points
    yarn.points = rest + spots["stand"]
    yarn.weigh({bone: np.full(len(rest), w[0]) for bone, w in drape_weights(ball_phi, ball_v).items()})
    unsit(yarn, rest + spots["sit"])
    for pose in ("lift", "lie"):
        yarn.keys[pose] = rest + spots[pose]
    return [cloth, yarn] + edge


# --- Şal, yaka, broş --------------------------------------------------------------------

CAPE = np.array([0, -0.008, 0.900])


def cape_field(p):
    """Şalın üstüne serildiği omuz biçimi."""
    p = np.stack([np.abs(p[..., 0]), p[..., 1], p[..., 2]], -1)
    d = egg(p, (0, -0.010, 0.920), (0.131, 0.105, 0.136))
    d = join(d, egg(p, (0, 0.006, 0.785), (0.150, 0.136, 0.120)), 0.050)
    d = join(d, stick(p, (0.092, -0.006, 0.980), (0.196, -0.006, 0.892), 0.070, 0.070), 0.050)
    d = join(d, egg(p, (0.046, 0.056, 0.892), (0.062, 0.050, 0.054)), 0.045)
    return join(d, egg(p, (0, -0.002, 1.018), (0.064, 0.060, 0.044)), 0.030)


def on_cape(turn, lift, out):
    """Omuzların üstünde, önden ölçülen açı ve yükseklikteki (derece) nokta."""
    aim = ray(np.radians(turn), np.radians(lift))
    flat = aim.reshape(-1, 3)
    spots = flat * march(lambda q: cape_field(q + CAPE), flat)[:, None]
    away = gradient(lambda q: cape_field(q + CAPE), spots)
    return (spots + away * np.broadcast_to(out, turn.shape).reshape(-1, 1) + CAPE).reshape(*turn.shape, 3)


def shawl_opening(t):
    """Şalın ön açıklığı (yarım açı, derece); t 0 boyunda, 1 eteğinde. Göğüste broşun altında birleşir."""
    return np.interp(t, [0, 0.30, 0.52, 0.62, 0.80, 1.0], [46, 30, 7, 5, 12, 32])


def shawl_hem(fold):
    """Şalın eteğinin yüksekliği (derece); fold önden ölçülen açı. Arkada sivri iner."""
    return flow(fold, [0, 22, 44, 66, 90, 114, 138, 160, 180], [-24, -25, -16, -4, 0, -5, -19, -34, -42])


def shawl():
    columns, rows = 91, 11
    c, t = np.meshgrid(np.linspace(0, 1, columns), np.linspace(0, 1, rows))
    opening = shawl_opening(t)
    turn = opening + c * (360 - 2 * opening)
    fold = np.minimum(turn, 360 - turn)
    scallop = np.abs(np.sin(c * np.pi * 18))
    lift = 70 + (shawl_hem(fold) - 70) * t - 3.2 * scallop * smooth(0.90, 1.0, t)
    wave = np.cos(np.radians(fold) * 13 + 0.8 * np.sin(np.radians(turn) * 3))
    out = 0.0060 + 0.0045 * wave * smooth(0.25, 1.0, t) + (0.0050 + 0.0030 * np.exp(-((fold - 90) / 38) ** 2)) * smooth(0.6, 1.0, t)
    points = on_cape(turn, lift, out)
    down = np.concatenate([np.zeros((1, columns)), np.cumsum(np.linalg.norm(np.diff(points, axis=0), axis=2), 0)])
    cloth = Part(points.reshape(-1, 3), weave(rows, columns), "nine_sal", uv=weave_uv(np.radians(turn) * 0.170, -down)).pot(1)
    cloth.tint(cloth.base * (0.72, 0.60, 0.70), 0.35 * (smooth(0.2, -1.0, wave) * smooth(0.25, 1.0, t)).ravel())
    cloth.weigh(over_dress(cloth.points, (rows, columns)))
    # Tığ işi açık renk kenar; kumaşın kenar noktalarıyla aynı ağırlığı taşır.
    order = np.arange(rows * columns).reshape(rows, columns)
    order = np.concatenate([order[:, 0], order[-1, 1:-1], order[::-1, -1]])
    order = order[np.concatenate([[True], np.linalg.norm(np.diff(cloth.points[order], axis=0), axis=1) > 0.002])]
    sides = 5
    border = tube(cloth.points[order], 0.0045, "nine_sal", sides=sides).pot(2)
    order = np.concatenate([np.repeat(order, sides), order[[0, -1]]])
    border.weigh({bone: weight[order] for bone, weight in cloth.weights.items()})
    return [cloth, border]


def collar():
    """Yuvarlak uçlu krem yaka; boynu elbiseyle birleştirir."""
    columns, rows = 29, 5
    c, t = np.meshgrid(np.linspace(0, 1, columns), np.linspace(0, 1, rows))
    turn = 5 + 175 * c
    low = 52 - 9 * smooth(0.0, 0.18, c) + 13 * np.exp(-(c / 0.050) ** 2)
    lift = 78 + (low - 78) * t - 1.8 * np.abs(np.sin(c * np.pi * 7)) * smooth(0.7, 1.0, t)
    out = np.interp(t, [0, 0.2, 0.7, 1.0], [0.010, 0.0150, 0.0165, 0.0130])
    points = on_cape(turn, lift, out)
    cloth = Part(points.reshape(-1, 3), weave(rows, columns), "nine_onluk").pot(3)
    path = np.concatenate([points[:, 0], points[-1, 1:]])
    edge = tube(path, 0.0030, "nine_onluk", sides=5).pot(3)
    return [part.weigh(over_dress(part.points)) for part in (cloth, edge)]


def brooch():
    """Şalı tutan pati biçimli broş."""
    center = on_cape(np.array([0.0]), np.array([3.0]), 0.0150)[0]
    turn = rotation((1, 0, 0), 4)
    plate = blob(center, (0.0200, 0.0050, 0.0200), "nine_tel", 16)
    pads = [blob(center + turn @ (0, 0.0048, -0.0045), (0.0078, 0.0030, 0.0064), "nine_inci", 10)]
    for x, z in ((-0.0112, 0.0020), (-0.0040, 0.0078), (0.0040, 0.0078), (0.0112, 0.0020)):
        pads.append(blob(center + turn @ (x, 0.0044, z), (0.0031, 0.0024, 0.0040), "nine_inci", 8))
    spine = trunk_weights(center[None])
    return [part.weigh({bone: np.full(len(part.points), w[0]) for bone, w in spine.items()}) for part in [plate] + pads]


# --- Bacak ve terlik ----------------------------------------------------------------------

def loft(rings, power, paint, sides=28, color=None):
    """Üst üste oval kesitler: (yarı en, yarı boy, yükseklik, öne kayma)."""
    a = 2 * np.pi * np.arange(sides) / sides
    c, s = np.cos(a), np.sin(a)
    size = (np.abs(c) ** power + np.abs(s) ** power) ** (-1 / power)
    points = np.vstack([np.stack([w * c * size, y + d * s * size, np.full(sides, z)], -1) for w, d, z, y in rings])
    faces = weave(len(rings), sides, closed=True)
    points = np.vstack([points, (0, rings[0][3], rings[0][2]), (0, rings[-1][3], rings[-1][2])])
    cap(faces, 0, sides, len(points) - 2, flip=True)
    cap(faces, len(rings) - 1, sides, len(points) - 1)
    return Part(points, faces, paint, color).facing()


def leg():
    """Sağ bacak: gevşek çorap, terlik ve ponpon."""
    ankle, knee = joint("foot_r"), joint("shin_r")
    z = np.array([0.050, 0.070, 0.086, 0.100, 0.114, 0.128, 0.150, 0.200, 0.270, 0.340, 0.392, 0.440, 0.480])
    size = np.array([0.0340, 0.0360, 0.0420, 0.0365, 0.0425, 0.0370, 0.0385, 0.0440, 0.0490, 0.0480, 0.0480, 0.0500, 0.0480])
    share = (z - ankle[2]) / (knee[2] - ankle[2])
    path = np.stack([ankle[0] + (knee[0] - ankle[0]) * share, ankle[1] + (knee[1] - ankle[1]) * share, z], -1)
    sock = tube(path, size, "nine_kumas", sides=14).pot(1)
    sock.tint(sock.base * (0.82, 0.76, 0.78), 0.5 * smooth(0.040, 0.036, np.append(np.repeat(size, 14), [0.04, 0.04])) * smooth(0.16, 0.13, sock.points[:, 2]))
    height = sock.points[:, 2]
    foot, thigh = smooth(0.112, 0.070, height), smooth(0.360, 0.424, height)
    sock.weigh({"foot_r": foot, "shin_r": 1 - foot - thigh, "thigh_r": thigh})
    place = np.array([0.0835, 0.0320, 0.0])
    toes = blob(place + (0, -0.020, 0.040), (0.0340, 0.0800, 0.0300), "nine_kumas", 14).pot(1)
    sole = loft([(0.0380, 0.110, 0.0, 0), (0.0440, 0.119, 0.004, 0), (0.0450, 0.120, 0.013, 0), (0.0400, 0.113, 0.0190, 0)], 2.2, "nine_kumas", 26, (0.930, 0.850, 0.720))
    # Terliğin yüzü: önü yuvarlak, sırtı yumuşak bir kubbe.
    rings = []
    for k in np.linspace(0, 0.97, 9):
        size = (1 - k ** 2.5) ** (1 / 2.5)
        rings.append((0.0485 * size, 0.0700 * size, 0.0100 + 0.0620 * k, 0.0510 - 0.0100 * k))
    upper = loft(rings, 2.1, "nine_kumas", 26).pot(2)
    # Ağzındaki yumuşak tüylü kenar.
    a = np.linspace(-np.pi * 0.97, -np.pi * 0.03, 13)
    rim = np.stack([0.0410 * np.cos(a), 0.0130 + 0.0150 * np.sin(a), 0.0620 - 0.0400 * np.abs(np.cos(a)) ** 2.5], -1)
    fluff = tube(rim, 0.0075 * (1 + 0.10 * np.cos(np.arange(13) * np.pi)), "nine_kumas", sides=6).pot(3)
    pom = blob(place + (0, 0.0800, 0.0690), (0.0205, 0.0205, 0.0190), "nine_kumas", 14).pot(3)
    lump = pom.points - (place + (0, 0.0800, 0.0690))
    pom.points += lump * (0.13 * np.sin(lump[:, :1] * 620) * np.sin(lump[:, 1:2] * 620 + 1) * np.sin(lump[:, 2:] * 620 + 2))
    return [sock] + [part.on("foot_r") for part in [toes, pom] + [made.moved(lambda p: p + place) for made in (sole, upper, fluff)]]


# --- Örgü -------------------------------------------------------------------------------

YARN = tone("nine_orgu")


def needle():
    """Şiş. Elin takma yerine göre yazılır: ucu aşağıda (oyunda -Y), topuzu yukarıda."""
    z = np.array([-0.170, -0.166, -0.150, -0.130, 0.0, 0.105])
    path = np.stack([np.zeros(6), np.zeros(6), z], -1)
    rod = tube(path, [0.0006, 0.0014, 0.0030, 0.0034, 0.0034, 0.0034], "nine_sis", sides=8)
    return [rod, blob((0, 0, 0.110), (0.0085, 0.0085, 0.0085), "nine_sis", 12, (0.800, 0.360, 0.420))]


def knitting():
    """Sol şişten sarkan yarım atkı ve cepteki yumağa inen ip; başlangıcı sol elin takma yeridir, dünyaya göre dik durur."""
    columns, rows = 15, 10
    c, t = np.meshgrid(np.linspace(0, 1, columns), np.linspace(0, 1, rows))
    slope, start, wide, long = 0.42, 0.020, 0.105, 0.120
    x = start + c * wide
    sag = 0.010 * np.sin(np.pi * c) * (1 - t)
    # Örgünün ucu kucağa doğru kıvrılır, kenarları hafifçe büzülür.
    roll = smooth(0.72, 1.0, t)
    points = np.stack([x + 0.010 * (0.5 - c) * t + 0.004 * np.sin(5 * t + 1), 0.030 * c + 0.010 * np.sin(2.2 * t) + 0.020 * roll + 0.004 * np.cos(9 * c) * t, slope * (start + c * wide) * (1 - 0.35 * t) - sag - long * t + 0.006 * roll], -1)
    uv = weave_uv(c * wide, t * long)
    cloth = Part(points.reshape(-1, 3), weave(rows, columns), "nine_orgu", uv=uv)
    cloth.tint(YARN * 0.70, 0.35 * (smooth(0.5, 1.0, np.abs(np.cos(9 * c))) * t).ravel())
    # Şişin üstündeki ilmekler.
    loops = np.linspace(0, 1, 40)
    spiral = np.stack([start + loops * wide, 0.030 * loops + 0.0055 * np.cos(2 * np.pi * 9.5 * loops), slope * (start + loops * wide) + 0.0055 * np.sin(2 * np.pi * 9.5 * loops)], -1)
    stitches = tube(spiral, 0.0022, "nine_orgu", sides=5)
    phi, v = beside(*POCKET, -0.010, -0.058)
    goal = drape(phi, v, "sit", 0.012) - np.array([-0.070, 0.262, 0.695])
    first = points[0, -1]
    yarn = spline([first, first + (0.030, 0.020, -0.030), mix(first, goal, 0.55) + (0.012, 0.030, -0.035), goal + (0, 0, 0.020), goal], 5)
    return [cloth, stitches, tube(yarn, 0.0018, "nine_orgu", sides=5)]


# --- Takımların ek parçaları (game/nine/nine_look.gd açıp kapar) ---------------------------

def bib():
    """Önlüğün gövdenin önüne yaslanan göğüslüğü; şallı takımda üst kenarı şalın altında kalır."""
    x, z = np.meshgrid(np.linspace(-1, 1, 11), np.linspace(0.790, 0.952, 7))
    x = x * np.interp(z, [0.790, 0.935, 0.952], [0.098, 0.072, 0.068])
    cloth = Part(np.stack([x, chest_front(x, z) + 0.0050, z], -1).reshape(-1, 3), weave(7, 11, flip=True), "nine_onluk", uv=weave_uv(x, z - 0.80, flip=True)).pot(1)
    rim = np.concatenate([np.arange(7) * 11, 66 + np.arange(1, 11), (np.arange(6) * 11 + 10)[::-1]])
    edge = tube(cloth.points[rim] + (0, 0.0010, 0), 0.0036, "nine_onluk", sides=6).pot(2)
    return [part.weigh(trunk_weights(part.points)) for part in (cloth, edge)]


def straps():
    """Göğüslükten omuzları aşıp sırtta kuşağa inen askılar; dış kenarları omuzda fırfırlıdır."""
    path = spline([(36, 22), (44, 34), (62, 47), (88, 53), (114, 48), (138, 30), (152, 6), (161, -18), (167, -42)], 5)
    aim = ray(np.radians(path[:, 0]), np.radians(path[:, 1]))
    line = aim * march(lambda q: top_field(q + CAPE), aim)[:, None] + CAPE
    far = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))])
    count = 45
    line = np.stack([np.interp(np.linspace(0, far[-1], count), far, line[:, i]) for i in range(3)], -1)
    along = unit(np.gradient(line, axis=0))
    away = unit(np.cross(gradient(top_field, line), along))
    away *= np.sign(away[count // 2, 0])  # boyundan dışarı
    k = np.linspace(0, 1, count)
    full = smooth(0.02, 0.22, k) * smooth(0.86, 0.60, k)
    wave = np.cos(np.arange(count) * 2 * np.pi / 4)
    rows = []
    for beside, lift in ((-0.0125, 0.0045), (-0.0100, 0.0085), (0.0100, 0.0085), (0.0125, 0.0055)):
        rows.append(line + away * beside + gradient(top_field, line) * lift)
    band = Part(np.stack(rows, 1).reshape(-1, 3), weave(count, 4), "nine_onluk").pot(4)
    frill = []
    for share, lift, wavy in ((0.0, 0.0062, 0.0), (0.5, 0.0105, 0.0022), (1.0, 0.0125, 0.0058)):
        spot = line + away * (0.0110 + 0.0260 * share * full)[:, None]
        for _ in range(3):
            spot = spot - gradient(top_field, spot) * top_field(spot)[:, None]
        frill.append(spot + gradient(top_field, line) * (0.0050 + (lift - 0.0050 + wavy * wave) * full)[:, None])
    ruffle = Part(np.stack(frill, 1).reshape(-1, 3), weave(count, 3), "nine_onluk").pot(3)
    seat = over_dress(line)
    for part, columns in ((band, 4), (ruffle, 3)):
        part.weigh({bone: np.repeat(weight, columns) for bone, weight in seat.items()})
    return [band, ruffle]


def cat_bib():
    """Göğüslüğün üstüne dikili pofuduk kedi başı: renkli kenarı, kulakları, gözleri, burnu, bıyıkları, yanakları vardır."""
    middle, wide, tall = 0.8780, 0.172, 0.146

    def place(local):
        """(bakanın sağı, yukarı, dışa)"""
        local = np.asarray(local, float).reshape(-1, 3)
        x, z = -local[:, 0], local[:, 1] + middle
        return np.stack([x, chest_front(x, z) + 0.0118 + local[:, 2], z], -1)
    a, b = wide / 2, tall / 2
    # Alnı geniş ve yuvarlak, kulakları kenarda ve dik: kulaklar ortaya yaklaşınca yüz kaşlarını çatmış gibi duruyordu.
    turn = 2 * np.pi * np.arange(40) / 40
    skull = np.stack([a * np.sign(np.cos(turn)) * np.abs(np.cos(turn)) ** 0.84, b * (0.80 * np.sign(np.sin(turn)) * np.abs(np.sin(turn)) ** 0.84 - 0.20)], -1)
    ears = [kawaii.yuvarla([(s * a * 0.965, b * 0.10), (s * a * 0.865, b * 1.00), (s * a * 0.440, b * 0.46)][::s], 0.18, 3) for s in (-1, 1)]
    line = np.array(kawaii.birlesik_cizgi([[tuple(q) for q in skull]] + ears, 56))
    head = quilt(line + (0, middle), chest_front, 0.0065, 0.0052, dye("nine_onluk", 3), "nine_onluk", rows=3).pot(3)
    head.uv = None
    rim = tube(place(np.column_stack([line, np.full(len(line), -0.0036)])), 0.0030, "nine_onluk", sides=5, closed=True).pot(2)
    dark, pink = (0.330, 0.200, 0.190), (1.000, 0.600, 0.670)
    parts = [head, rim]
    for side in (-1, 1):
        ear = [(side * a * 0.880, b * 0.44), (side * a * 0.835, b * 0.84), (side * a * 0.690, b * 0.52)]
        core = np.append(np.mean(ear, 0), 0.0)
        parts.append(puffy(np.array(kawaii.yuvarla(ear[::side], 0.25, 2)) - core[:2], 0.0018, lambda q, core=core: place(np.asarray(q, float).reshape(-1, 3) + core), pink, rows=2, shrink=0.15))
        parts.append(dot(place, (side * 0.0330, -0.0040, 0), (0.0088, 0.0112, 0.0034), dark, segments=14))
        parts.append(dot(place, (side * 0.0330 + 0.0028, 0.0000, 0.0028), (0.0032, 0.0034, 0.0012), (1.0, 1.0, 1.0), segments=8))
        parts.append(dot(place, (side * 0.0520, -0.0230, 0), (0.0115, 0.0072, 0.0018), (1.000, 0.700, 0.740), segments=12))
        arc = np.linspace(0.1, np.pi - 0.1, 7)
        parts.append(tube(place(np.column_stack([side * 0.0072 + 0.0072 * np.cos(arc), -0.0240 - 0.0070 * np.sin(arc), np.full(7, 0.0008)])), 0.0015, "nine_kumas", sides=5, color=dark))
        for lift, lean in ((-0.0110, 0.0030), (-0.0200, -0.0010)):
            parts.append(tube(place(np.array([(side * 0.0655, lift, 0.0006), (side * 0.0800, lift + lean, 0.0010)])), 0.0012, "nine_kumas", sides=4, color=dark))
    parts.append(dot(place, (0, -0.0190, 0), (0.0066, 0.0048, 0.0034), pink, segments=12))
    return [part.weigh(trunk_weights(part.points)) for part in parts]


def cardigan():
    """Önü açık hırkanın iki yandan inen örgü kenarı ve çiçek düğmeleri."""
    parts = []
    for side in (1, -1):
        z = np.linspace(0.998, 0.786, 14)
        x = side * np.interp(z, PANEL_Z, PANEL_X)
        spot = np.stack([x, chest_front(x, z), z], -1)
        out = gradient(trunk_field, spot)
        parts.append(tube(spot + out * 0.0030, 0.0125, "nine_ust", sides=8, flat=0.42, up=out).pot(2))
        if side > 0:
            for k in (3, 7, 11):
                place = seated_on(spot[k] + out[k] * 0.0076, out[k])
                parts.append(puffy(kawaii.cicek_cizgisi(0.0185, 5, 25), 0.0030, place, (1.0, 0.985, 0.970), rows=2))
                parts.append(dot(place, (0, 0, 0.0026), (0.0032, 0.0032, 0.0018), DAISY[1], segments=8))
    return [part.weigh(trunk_weights(part.points)) for part in parts]


DAISY = ((1.000, 0.990, 0.975), (1.000, 0.810, 0.360))
"""Papatyanın yaprağı ve göbeği."""


def daisy(place, size, petals=DAISY[0], middle=DAISY[1], count=8):
    line = kawaii.cicek_cizgisi(size, count, count * 4)
    return [puffy(line, size * 0.13, place, petals, rows=3, shrink=0.55), dot(place, (0, 0, size * 0.11), (size * 0.17, size * 0.17, size * 0.09), middle, segments=10)]


def at_collar(lift=54.0, out=0.0165):
    """Yakanın önündeki süsün yeri ve ağırlıkları."""
    spot = on_cape(np.array([0.0]), np.array([lift]), out)[0]
    return seated_on(spot, (0, 1.0, 0.45)), {bone: weight[0] for bone, weight in over_dress(spot[None]).items()}


def worn(parts, seat):
    """Süsün bütün noktaları aynı ağırlığı taşır; eğilip bükülmez."""
    return [part.weigh({bone: np.full(len(part.points), weight) for bone, weight in seat.items()}) for part in parts]


def neck_bow():
    """Yakadaki fiyonk; rengi terlikteki gibi takımdan gelir."""
    place, seat = at_collar()
    return worn([part.pot(4) for part in bow(place, 0.084, dye("nine_kumas", 4))], seat)


@lru_cache(None)
def _hair_tree():
    parts = hair()
    faces, at = [], 0
    for part in parts:
        faces += [tuple(i + at for i in face) for face in part.faces]
        at += len(part.points)
    return BVHTree.FromPolygons(np.vstack([part.points for part in parts]).tolist(), faces)


def on_hair(aim):
    """Başın ortasından aim yönünde, saçın en dış noktası."""
    aim = unit(aim)
    return np.array(_hair_tree().ray_cast((HEAD + aim * 0.5).tolist(), (-aim).tolist())[0])


def hair_arc(rise, angles, lift):
    """Kulaktan kulağa saçın üstünden geçen yay: noktalar ve dışarı yönler. rise yayın önden yüksekliği, angles yaydaki yerler (derece)."""
    up = np.array([0, math.cos(math.radians(rise)), math.sin(math.radians(rise))])
    fine_turn = np.arange(0, 181, 2.0)
    aims = np.outer(np.cos(np.radians(fine_turn)), (1.0, 0, 0)) + np.outer(np.sin(np.radians(fine_turn)), up)
    far = np.array([np.linalg.norm(on_hair(aim) - HEAD) for aim in aims])
    # Tutamların arasına çökmesin: önce çevredeki en yüksek yer, sonra ortalaması.
    high = np.array([far[max(0, i - 2):i + 3].max() for i in range(len(far))])
    high = np.array([high[max(0, i - 3):i + 4].mean() for i in range(len(high))])
    high -= 0.030 * smooth(42, 8, np.minimum(fine_turn, 180 - fine_turn))
    turn = np.asarray(angles, float)
    aim = np.outer(np.cos(np.radians(turn)), (1.0, 0, 0)) + np.outer(np.sin(np.radians(turn)), up)
    return HEAD + aim * (np.interp(turn, fine_turn, high) + lift)[:, None], aim


def berries():
    """Yakadaki fiyonğun ortasında bir, topuzun dibinde iki çilek."""
    place, seat = at_collar()
    parts = worn(berry(lambda local: place(np.asarray(local) + (0, -0.0010, 0.0100)), 1.25), seat)
    for azimuth, elevation, turn in ((-34, 64, 0.35), (-56, 56, -0.25)):
        aim = ray(math.radians(azimuth), math.radians(elevation))
        parts += [part.on("head") for part in berry(seated_on(on_hair(aim) - aim * 0.0010, unit(aim + (0, 0.45, 0)), (turn, 0, 1.0)), 1.55)]
    return parts


def big_bow():
    """Topuzun önünde kocaman fiyonk; arkası da dolgundur."""
    middle = HEAD + BUN + (0, 0.0540, -0.0230)
    place = seated_on(middle, (0, 0.92, 0.40))
    parts = [part.pot(4) for part in bow(place, 0.190, dye("nine_kumas", 4))]
    back = [part.pot(4) for part in bow(lambda local: place(np.asarray(local, float) * (1, 1, -0.55)), 0.190, dye("nine_kumas", 4), tails=False)[:2]]
    # İlmeklerin ortasındaki kırışık.
    for part in parts[:1] + parts[2:3] + back:
        away = np.linalg.norm(part.points - middle, axis=1)
        part.tint(part.base * 0.72, 0.65 * smooth(0.045, 0.012, away))
    return [part.on("head") for part in parts + back]


def flower_crown():
    """Papatyalardan taç ve yakada bir papatya."""
    vine, _ = hair_arc(66, np.linspace(14, 166, 27), 0.0010)
    parts = [tube(vine, 0.0042, "nine_kumas", sides=5, color=(0.560, 0.780, 0.520))]
    angles = np.linspace(24, 156, 11)
    spots, aims = hair_arc(66, angles, 0.0040)
    for i, (spot, aim) in enumerate(zip(spots, aims)):
        place = seated_on(spot, unit(aim + (0, 0.55, 0)), (0.2 * (-1) ** i, 0, 1.0))
        if i % 2 == 1:
            parts += daisy(place, 0.0290, (1.000, 0.690, 0.760), (1.000, 0.930, 0.700), 5)
        else:
            parts += daisy(place, 0.0440 - 0.0025 * abs(i - 5) / 2.5)
        if i < len(angles) - 1:
            here, way = hair_arc(66, [angles[i] + 6.6], 0.0035)
            leaf = np.array([(0, 0.0130), (-0.0050, 0.0040), (-0.0040, -0.0060), (0, -0.0110), (0.0040, -0.0060), (0.0050, 0.0040)])
            for lean in (0.9, -0.9):
                parts.append(puffy(leaf, 0.0022, seated_on(here[0] + (0, 0, 0.0080 * lean), unit(way[0] + (0, 0.3, 0)), (lean * 0.8, 0, lean)), LEAF, rows=2))
    parts = [part.on("head") for part in parts]
    place, seat = at_collar()
    return parts + worn(daisy(place, 0.0420), seat)


def cat_ears():
    """Kedi kulaklı saç bandı."""
    path, aim = hair_arc(70, np.linspace(6, 174, 29), 0.0020)
    parts = [tube(path, 0.0085, "nine_kumas", sides=7, flat=0.50, up=aim).pot(4)]
    spots, aims = hair_arc(70, [57, 123], -0.0040)
    for spot, way in zip(spots, aims):
        parts += [part for part in ear_shell(seated_on(spot, (way[0] * 0.25, 1.0, 0.05), unit(way + (0, 0, 0.55))), 0.0760, 0.0800, dye("nine_kumas", 4), dye("nine_kumas", 3), "nine_kumas", (4, 3))]
    return [part.on("head") for part in parts]


# --- Dışa yazma ------------------------------------------------------------------------

SHADES = False
"""Dışa yazarken doğru olur: boyanan parçaların köşelerine renk yerine yalnızca gölge yazılır, rengi oyun verir."""


def linear(srgb):
    srgb = np.clip(srgb, 0, 1)
    return np.where(srgb > 0.04045, ((srgb + 0.055) / 1.055) ** 2.4, srgb / 12.92)


def make_object(name, parts):
    """Parçaları tek nesnede toplar: malzeme, renk, UV, ağırlık ve biçimleriyle."""
    points = np.vstack([part.points for part in parts])
    faces, slots, paints, uvs, at = [], [], [], [], 0
    for part in parts:
        if part.paint not in paints:
            paints.append(part.paint)
        faces += [tuple(i + at for i in face) for face in part.faces]
        slots += [paints.index(part.paint)] * len(part.faces)
        corners = sum(len(face) for face in part.faces)
        uvs.append(part.uv if part.uv is not None else np.full((corners, 2), PLAIN))
        at += len(part.points)
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(points.tolist(), [], faces)
    for paint in paints:
        mesh.materials.append(material(paint))
    mesh.polygons.foreach_set("material_index", slots)
    mesh.polygons.foreach_set("use_smooth", [True] * len(faces))
    mesh.uv_layers.new(name="UVMap").data.foreach_set("uv", np.vstack(uvs).astype(np.float32).ravel())
    if any(part.slot for part in parts):
        # İkinci UV'nin x'i boya kabının numarasıdır.
        pots = np.concatenate([np.full(sum(len(face) for face in part.faces), float(part.slot)) for part in parts])
        mesh.uv_layers.new(name="Boya").data.foreach_set("uv", np.stack([pots, np.zeros(len(pots))], -1).astype(np.float32).ravel())
    colors = mesh.color_attributes.new("Color", "FLOAT_COLOR", "POINT")
    light = np.vstack([np.clip(linear(part.color) / linear(part.base), 0, 1) if SHADES and part.slot else linear(part.color) for part in parts])
    colors.data.foreach_set("color", np.hstack([light, np.ones((len(light), 1))]).astype(np.float32).ravel())
    if any(part.normals is not None for part in parts):
        made = np.empty(3 * len(mesh.vertices))
        mesh.vertices.foreach_get("normal", made)
        made, at = made.reshape(-1, 3), 0
        for part in parts:
            here = slice(at, at + len(part.points))
            if part.normals is not None:
                made[here] = unit(mix(part.normals, made[here], part.shaded[:, None]))
            at += len(part.points)
        mesh.normals_split_custom_set_from_vertices(made.tolist())
    made = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(made)

    at = 0
    for part in parts:
        for bone, weights in part.weights.items():
            group = made.vertex_groups.get(bone) or made.vertex_groups.new(name=bone)
            for i in np.nonzero(weights > 1e-4)[0]:
                group.add([at + int(i)], float(weights[i]), "REPLACE")
        at += len(part.points)

    names = list(dict.fromkeys(key for part in parts for key in part.keys))
    if names:
        made.shape_key_add(name="Basis")
        for key in names:
            shape = made.shape_key_add(name=key)
            shape.data.foreach_set("co", np.vstack([part.keys.get(key, part.points) for part in parts]).astype(np.float32).ravel())
    return made


def material(name):
    """Rengi köşelerden, parlaklığı paletten alan malzeme."""
    found = bpy.data.materials.get(name)
    if found:
        return found
    made = shapes.material(name)
    made.use_backface_culling = name not in THIN
    tree = made.node_tree
    shader = next(node for node in tree.nodes if node.type == "BSDF_PRINCIPLED")
    paint = tree.nodes.new("ShaderNodeVertexColor")
    paint.layer_name = "Color"
    tree.links.new(paint.outputs["Color"], shader.inputs["Base Color"])
    return made


def both(parts):
    return parts + [mirrored(part) for part in parts]


def build(only=None):
    """Bütün nesneleri kurar; only verilirse yalnızca adı geçenleri."""
    face = Face()
    groups = {
        "yuz": lambda: [face.skin(), face.nape()] + face.mouth() + [neck()] + both(eyes()) + both([brow()]) + both(ear()),
        "sac": hair,
        "gozluk": glasses,
        "govde": lambda: dress_top()[:2] + both([cuff(), hand()] + collar() + leg()),
        "etek": lambda: skirt() + apron(),
        # Kıyafetle açılıp kapananlar (game/nine/nine_look.gd).
        "ust": lambda: dress_top()[2:],
        "sal": lambda: shawl() + brooch(),
        "hirka": cardigan,
        "gogusluk": bib,
        "askilar": lambda: both(straps()),
        "kedi": cat_bib,
        "boyun": neck_bow,
        "cilekler": berries,
        "fiyonk": big_bow,
        "tac": flower_crown,
        "kulaklar": cat_ears,
        # Elde tutulanlar.
        "sis": needle,
        "orgu": knitting,
    }
    return [make_object(name, make()) for name, make in groups.items() if only is None or name in only]


def skeleton():
    """Kemiklerin hepsi yukarı bakar; Godot'a dönüşsüz, yani dünya eksenlerine hizalı geçerler. Boylarının anlamı yok."""
    data = bpy.data.armatures.new("Iskelet")
    rig = bpy.data.objects.new("Iskelet", data)
    bpy.context.collection.objects.link(rig)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode="EDIT")
    for name, (parent, _) in BONES.items():
        bone = data.edit_bones.new(name)
        bone.head = joint(name)
        bone.tail = joint(name) + (0, 0, 0.04)
        bone.roll = 0.0
        if parent:
            bone.parent = data.edit_bones[parent]
    bpy.ops.object.mode_set(mode="OBJECT")
    return rig


def write_seated_normals(path, name="etek"):
    """Oturma biçiminin yüzey yönlerini GLB'nin içinde düzeltir.

    Dışa yazıcı yönleri kemik etkisi geri alınmış, katlanmış biçimden hesaplar; bunlar kucakta ters döner ve dizlerin
    önünde kara bir şerit görünür. Burada oturmuş eteğin kendi yönleri bulunur ve kemik etkisi geri alınarak yazılır."""
    raw = bytearray(path.read_bytes())
    size = struct.unpack_from("<I", raw, 12)[0]
    data = json.loads(raw[20:20 + size])

    def read(index):
        accessor = data["accessors"][index]
        view = data["bufferViews"][accessor["bufferView"]]
        kind = {5121: np.uint8, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}[accessor["componentType"]]
        width = {"SCALAR": 1, "VEC3": 3, "VEC4": 4}[accessor["type"]]
        at = 20 + size + 8 + view.get("byteOffset", 0) + accessor.get("byteOffset", 0)
        return np.frombuffer(raw, kind, accessor["count"] * width, at).reshape(-1, width)

    # Blender (x, y, z) -> glTF (x, z, -y)
    axes = np.array([[1.0, 0, 0], [0, 0, 1.0], [0, -1.0, 0]])
    bones = [data["nodes"][i]["name"] for i in data["skins"][0]["joints"]]
    moves = sit_moves()
    turns = np.stack([axes @ moves[bone][0] @ axes.T if bone in moves else np.eye(3) for bone in bones])
    slides = np.stack([axes @ moves[bone][1] if bone in moves else np.zeros(3) for bone in bones])
    mesh = next(mesh for mesh in data["meshes"] if mesh["name"] == name)
    sit = mesh["extras"]["targetNames"].index("sit")
    pieces, at = [], 0
    for primitive in mesh["primitives"]:
        parts, target = primitive["attributes"], primitive["targets"][sit]
        rest = read(parts["POSITION"]).astype(float)
        share = read(parts["WEIGHTS_0"]).astype(float)
        joints = read(parts["JOINTS_0"])
        turn = np.einsum("vk,vkij->vij", share, turns[joints])
        seated = np.einsum("vij,vj->vi", turn, rest + read(target["POSITION"])) + np.einsum("vk,vki->vi", share, slides[joints])
        pieces.append((rest, turn, seated, read(primitive["indices"]).reshape(-1, 3).astype(int), read(parts["NORMAL"]), read(target["NORMAL"])))
    # Desen ve malzeme sınırlarında çoğaltılan noktalar tek nokta sayılır; ek yeri görünmez.
    rests = np.vstack([piece[0] for piece in pieces])
    _, group = np.unique(np.round(rests, 6), axis=0, return_inverse=True)
    group = group.ravel()
    total = np.zeros((group.max() + 1, 3))
    for rest, _, seated, faces, _, _ in pieces:
        a, b, c = (seated[faces[:, i]] for i in range(3))
        for i in range(3):
            np.add.at(total, group[at + faces[:, i]], np.cross(b - a, c - a))
        at += len(rest)
    at = 0
    for rest, turn, _, _, normal, change in pieces:
        wanted = unit(total[group[at:at + len(rest)]])
        change[:] = unit(np.linalg.solve(turn, wanted[..., None])[..., 0]) - normal
        at += len(rest)
    path.write_bytes(raw)


def main():
    global SHADES
    folder = Path(sys.argv[sys.argv.index("--") + 1])
    folder.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    SHADES = True
    objects = build()
    rig = skeleton()
    for thing in objects:
        # Şiş ve örgü iskelete bağlı değildir, oyunda ellere takılır.
        if thing.vertex_groups:
            thing.parent = rig
            thing.modifiers.new("Iskelet", "ARMATURE").object = rig
    bpy.ops.export_scene.gltf(filepath=str(folder / "nine.glb"), export_format="GLB", export_animations=False, export_morph_normal=True,
                              export_try_sparse_sk=False, export_skins=True, export_influence_nb=4)
    write_seated_normals(folder / "nine.glb")
    triangles = {thing.name: sum(len(face.vertices) - 2 for face in thing.data.polygons) for thing in objects}
    print("NINE", sum(triangles.values()), "üçgen", triangles, len({slot.name for thing in objects for slot in thing.data.materials}), "malzeme")


if __name__ == "__main__":
    main()
