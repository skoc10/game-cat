"""Fındık'ın kıyafetlerini üretir; gövdesi make_findik.py içindedir.

Her kıyafet ayrı bir modeldir. Düğümlerinin adı ve eklemi, üstüne takılacakları parçanınkiyle aynıdır (bas, govde, kol_sag,
ayak_sol...); game/world/findik.gd her düğümü o parçanın çocuğu yapar, kumaş gövdeyle birlikte oynar. "salla_*" adlı
düğümler (ponpon, anten, pelerin) yaylıdır, "kanat_*" çırpılır.

Kumaşlar gövdenin uzaklık alanına ışın yürütülerek dokunur (wrap, drape): satırlar düz durduğu için çizgiler ve kareler
keskin çıkar. Malzemesi findik_tuy olan parçalar (ponpon, arının karnı) oyunda Fındık'ın tüyü gibi kabarır.

"sahne" kıyafet değildir: dolabındaki önizlemede üstünde durduğu dikiş makarası ve çevresindekiler.

Ölçüler ve eksenler make_findik.py'deki gibidir: santimetre, önü -Y'ye bakar, z yukarı, "sag" farenin kendi sağıdır (-x).

Kullanım: blender --background --factory-startup --python tools/blender/findik_wear.py -- assets/house/findik [ad ...]
"""

import math
import sys
from pathlib import Path

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import make_cat_body as cat  # noqa: E402
import make_findik as fare  # noqa: E402
from kawaii import bulut_cizgisi, kalp_cizgisi, yildiz_cizgisi  # noqa: E402
from make_cat_body import mix, smax, smin, smoothstep, unit  # noqa: E402
from make_findik import (ANKLE, ARM, BLUSH, CM, CREAM, EARS, HEAD, SHOULDER, SIDES, SKULL, TRUNK, Blend, Frame, assemble, bead, cord, crisp, egg,  # noqa: E402
                         grown, on_skin, part, pick, pillow, shaded, slab, spin, stick, tone)
from shapes import PALETTE, curve, write_glb  # noqa: E402

PALETTE.update({
    "findik_altin": ((1.0, 1.0, 1.0), 0.30, 0.75, 1.0),
})

CLOTH, GLOSS, SKIN, FUR, GOLD = "findik_kumas", "findik_cila", "findik_ten", "findik_tuy", "findik_altin"

MILK = np.array((1.00, 0.975, 0.935))
WHITE = np.array((0.985, 0.985, 1.00))
YOLK = np.array((1.00, 0.835, 0.40))
COIN = np.array((1.00, 0.78, 0.34))
SCALP = egg(HEAD, (3.55, 3.05, 2.85))
"""Kafatasının kulaksız, yanaksız biçimi: şapkalar buna oturur."""
LEAF, LEAF_PALE = np.array((0.42, 0.72, 0.42)), np.array((0.66, 0.86, 0.50))


# --- Gövdeyi saran kumaş ---

def around(z, field=TRUNK, middle=(0.0, 0.15), far=8.0):
    """z (satır x sütun) yüksekliklerinde gövdenin eksenden uzaklığı. Açı 0 önde, farenin soluna (+x) doğru artar.

    (yönler, uzaklıklar) döner."""
    z = np.asarray(z, float)
    a = np.arange(z.shape[1]) * 2 * math.pi / z.shape[1]
    way = np.stack([np.broadcast_to(np.sin(a), z.shape), np.broadcast_to(-np.cos(a), z.shape)], axis=-1)
    low, high = np.zeros(z.shape), np.full(z.shape, far)
    for _ in range(24):
        r = (low + high) / 2
        inside = field((middle[0] + way[..., 0] * r) * CM, (middle[1] + way[..., 1] * r) * CM, z * CM) < 0
        low, high = np.where(inside, r, low), np.where(inside, high, r)
    return way, (low + high) / 2


def wrap(z, lift, hang=None, field=TRUNK, middle=(0.0, 0.15)):
    """Kumaşın köşeleri (satır x sütun x 3): gövdeden lift kadar açıkta. hang'in altında kumaş gövdeye yapışmaz, düz iner."""
    z = np.asarray(z, float)
    way, r = around(z if hang is None else np.maximum(z, hang), field, middle)
    r = r + lift
    return np.stack([middle[0] + way[..., 0] * r, middle[1] + way[..., 1] * r, z], axis=-1)


def weave(rings, color, material, labels=None, closed=(False, False)):
    """Halkalardan örgü. labels (satır aralığı x sütun) verilirse color bir renk tablosudur. closed: ilk ve son halkanın ağzı."""
    rings = np.asarray(rings, float)
    rows, columns = rings.shape[:2]
    verts, faces, marks = rings.reshape(-1, 3), [], []
    for r in range(rows - 1):
        for c in range(columns):
            a, b = r * columns + c, r * columns + (c + 1) % columns
            faces += [(a, b, b + columns), (a, b + columns, a + columns)]
            marks += [0 if labels is None else labels[r][c]] * 2
    for end, row in ((0, 0), (1, rows - 1)):
        if closed[end]:
            verts = np.concatenate([verts, rings[row].mean(axis=0)[None]])
            for c in range(columns):
                a, b = row * columns + c, row * columns + (c + 1) % columns
                faces.append((b, a, len(verts) - 1) if end == 0 else (a, b, len(verts) - 1))
                marks.append(0 if labels is None else labels[max(0, min(row, rows - 2))][c])
    faces, marks = np.array(faces), np.array(marks)
    area = np.linalg.norm(np.cross(verts[faces[:, 1]] - verts[faces[:, 0]], verts[faces[:, 2]] - verts[faces[:, 0]]), axis=1)
    faces, marks = faces[area > 1e-7], marks[area > 1e-7]
    normals = cat.vertex_normals(verts, faces)
    middle = np.repeat(rings.mean(axis=1), columns, axis=0)
    if ((rings.reshape(-1, 3) - middle) * normals[:rows * columns]).sum() < 0:
        faces, normals = faces[:, ::-1], -normals
    made = part(verts, faces, normals, (1, 1, 1) if labels is not None else color, material)
    return crisp(made, marks, color) if labels is not None else made


def drape(levels, color, material=CLOTH, lift=0.32, columns=40, hang=2.9, flare=0.0, folds=(0, 0.0), paint=None, hem=0.45, field=TRUNK, waves=None):
    """Gövdeyi saran giysi. levels etekten boyna yükseklikler; flare eteğe doğru açılma, folds (kat sayısı, derinliği).

    paint(satır, sütun) -> color tablosundaki sıra. Etek ve boyun içeri kıvrılıp kapanır."""
    levels = np.asarray(levels, float)
    z = np.repeat(levels[:, None], columns, axis=1)
    a = np.arange(columns) * 2 * math.pi / columns
    if waves is not None:
        z = z + waves(a)[None] * smoothstep(levels[0] + 1.0, levels[0], levels)[:, None]
    down = np.zeros((len(levels), 1)) if hang is None else np.clip(hang + 1.0 - levels, 0, None)[:, None]
    wide = lift + flare * down ** 1.3 + folds[1] * np.cos(a * folds[0])[None] * np.clip(down, 0, 2.4) / 2.4
    rings = wrap(z, wide, hang, field)
    middle = np.array((0.0, 0.15, 0.0))
    inner = rings[0] - unit(rings[0] * (1, 1, 0) - middle) * hem + (0, 0, 0.10)
    top = rings[-1] - unit(rings[-1] * (1, 1, 0) - middle) * hem + (0, 0, 0.05)
    rings = np.concatenate([inner[None], rings, top[None]])
    labels = None
    if paint is not None:
        last = len(levels) - 2
        labels = [[paint(min(max(r - 1, 0), last), c) for c in range(columns)] for r in range(len(levels) + 1)]
    return weave(rings, color, material, labels)


def band(z, color, material=CLOTH, lift=0.34, cross=(0.13, 0.20), power=2.4, sides=8, columns=36, hang=None, field=TRUNK, tilt=0.0, ribs=0.0):
    """Gövdeyi saran kuşak: kenar şeridi, kemer, yaka halkası. tilt önünü indirir, ribs örgü boğumudur."""
    a = np.arange(columns) * 2 * math.pi / columns
    path = wrap((z - tilt * np.cos(a))[None], lift, hang, field)[0]
    verts, faces, normals = cat.hoop(path, path * (1, 1, 0) - (0, 0.15, 0), cat.oval(*cross, power, sides))
    if ribs:
        middle = np.repeat(path, sides, axis=0)
        verts = middle + (verts - middle) * (1.0 - ribs * (np.repeat(np.arange(columns), sides) % 2))[:, None]
        normals = cat.vertex_normals(verts, faces)
        normals = normals if (normals * (verts - middle)).sum() > 0 else -normals
    return part(verts, faces, normals, color, material)


def body_field(lift, hang=2.9, flare=0.0):
    """drape'in yüzeyine yakın alan; üstüne düğme, cep, yıldız kondurmak için."""
    def field(x, y, z):
        down = np.clip((hang + 1.0) - z / CM, 0, None)
        grow = lift + flare * down ** 1.3
        # Kalçanın altında kumaş düz iner.
        return TRUNK(x, y, np.maximum(z, hang * CM)) - grow * CM
    return field


def sleeve(tag, color, material=CLOTH, length=2.02, wide=0.26, flare=0.06, sides=14, rows=7, paint=None, puff=0.0):
    """Omuzdan bileğe kol. paint(satır, sütun) color tablosundan seçer."""
    side, top = SIDES[tag], SHOULDER[tag]
    spine = np.array([top, top + (side * 0.10, 0.10, -1.05), top + (side * 0.02, -0.12, -2.02), top + (side * 0.02, -0.16, -2.6)])
    skin = (0.68, 0.58, 0.47, 0.47)
    rings, a = [], np.arange(sides) * 2 * math.pi / sides
    circle = np.stack([np.sin(a), -np.cos(a), np.zeros(sides)], axis=1)
    for bend in (78, 52, 26):
        turn = math.radians(bend)
        r = skin[0] + wide
        rings.append(top + circle * r * math.cos(turn) + (0, 0, r * math.sin(turn)))
    for t in np.linspace(0, 1, rows):
        down = t * length
        k = np.interp(down, (0, 1.05, 2.02, 2.6), (0, 1, 2, 3))
        center = np.array([np.interp(k, range(4), spine[:, i]) for i in range(3)])
        center[2] = top[2] - down
        r = np.interp(k, range(4), skin) + wide + flare * t * t * 2 + puff * math.sin(math.pi * min(1.0, t * 1.15)) ** 0.8
        rings.append(center + circle * r)
    rings.append(rings[-1] * 1.0)
    rings[-1] = center + circle * 0.40 + (0, 0, 0.06)
    labels = None if paint is None else [[paint(r, c) for c in range(sides)] for r in range(len(rings) - 1)]
    return weave(rings, color, material, labels, (True, False))


def cuff(tag, color, material=CLOTH, length=2.02, wide=0.34, cross=(0.13, 0.24), sides=16, ribs=0.0):
    """Kolun ucundaki kalın kenar."""
    side, top = SIDES[tag], SHOULDER[tag]
    center = top + (side * 0.02, -0.12 if length > 1.6 else 0.04, -length + cross[1] * 0.6)
    a = np.arange(sides) * 2 * math.pi / sides
    out = np.stack([np.sin(a), -np.cos(a), np.zeros(sides)], axis=1)
    path = center + out * (np.interp(length, (0, 1.05, 2.02), (0.68, 0.58, 0.47)) + wide)
    verts, faces, normals = cat.hoop(path, out, cat.oval(*cross, 2.4, 8))
    if ribs:
        middle = np.repeat(path, 8, axis=0)
        verts = middle + (verts - middle) * (1.0 - ribs * (np.repeat(np.arange(sides), 8) % 2))[:, None]
    return part(verts, faces, normals, color, material)


# --- Üstüne konanlar ---

def sticker(field, at, outline, color, thick=0.07, material=CLOTH, toward=None, turn=0.0, rows=2, sink=0.03):
    """Yüzeye yapışan yama: yıldız, kalp, cep. at yaklaşık yeri, outline kendi düzlemindeki dış hattı (sağa, yukarı)."""
    at = np.asarray(at, float)
    if toward is None:
        toward = -unit((at - (0, 0.15, at[2])) * (1, 1, 0))
    toward = unit(np.asarray(toward, float))
    spot, normal = on_skin(field, [at], toward, 3.0)
    normal = normal[0]
    up = unit(np.array((0, 0, 1.0)) - normal * normal[2]) if abs(normal[2]) < 0.95 else unit(np.array((0, 1.0, 0)) - normal * normal[1])
    right = np.cross(up, normal)
    right, up = right * math.cos(turn) + up * math.sin(turn), up * math.cos(turn) - right * math.sin(turn)
    line = np.asarray(outline, float)
    middle, count = line.mean(axis=0), len(line)
    shares = [(1.0, -sink), (0.97, thick * 0.62)] + [(1.0 - 0.75 * (k / rows) ** 1.4, thick * (0.62 + 0.38 * k / rows)) for k in range(1, rows + 1)]
    flat = np.concatenate([middle + (line - middle) * share for share, _ in shares] + [middle[None]])
    points, normals = on_skin(field, spot[0] + np.outer(flat[:, 0], right) + np.outer(flat[:, 1], up), -normal, 0.8)
    lifts = np.concatenate([np.full(count, lift) for _, lift in shares] + [[thick]])
    verts = points + normals * lifts[:, None]
    faces = []
    for r in range(len(shares) - 1):
        for i in range(count):
            a, b = r * count + i, r * count + (i + 1) % count
            faces += [(a, b, b + count), (a, b + count, a + count)]
    last = (len(shares) - 1) * count
    faces += [(last + i, last + (i + 1) % count, len(verts) - 1) for i in range(count)]
    faces = np.array(faces)
    shown = cat.vertex_normals(verts, faces)
    if (shown[count * 2:] * normals[count * 2:]).sum() < 0:
        faces, shown = faces[:, ::-1], -shown
    return part(verts, faces, shown, color, material)


def circle(size, count=12):
    return [(size * math.cos(2 * math.pi * k / count), size * math.sin(2 * math.pi * k / count)) for k in range(count)]


def star(size):
    """Köşeleri yuvarlak küçük yıldız; az noktalı, çünkü çok sayıda konur."""
    return yildiz_cizgisi(size, 0.56, 5, 0.34, 1)


def button(field, at, size, color, material=GLOSS, toward=None):
    """Ortası çukur, kenarı kalın düğme."""
    made = [sticker(field, at, circle(size, 14), color, 0.13, material, toward, rows=2)]
    made.append(sticker(field, at, circle(size * 0.52, 10), np.asarray(color) * 0.86, 0.145, material, toward, rows=1))
    return made


def bow(frame, size, color, knot=None, tails=True, material=CLOTH):
    """Tombul fiyonk: iki kulak, düğüm, istenirse iki kuyruk. Yerel -y öne bakar."""
    s = size
    loops = Blend()
    for side in (-1, 1):
        loops.add(cat.Ellipsoid(frame.out((side * 0.62 * s, 0, 0.10 * s)) * CM, np.array((0.56, 0.24, 0.40)) * s * CM, frame.axes @ spin((0, 1, 0), -side * 14)), 0.10 * s)
        if tails:
            loops.add(cat.Cone(frame.out((side * 0.14 * s, 0, -0.10 * s)) * CM, frame.out((side * 0.52 * s, 0.02, -0.86 * s)) * CM, 0.15 * s * CM, 0.24 * s * CM), 0.06 * s)
    low, high = frame.at - 1.9 * s, frame.at + 1.9 * s
    made = [grown(loops, low, high, 0.055 * max(0.7, s), round(300 * min(1.3, s + 0.35)), color, material, rounds=3)]
    made.append(bead((0, -0.05 * s, 0.05 * s), np.array((0.24, 0.28, 0.27)) * s, color * 0.94 if knot is None else knot, material, 7, frame=frame))
    return made


def fluff(center, radius, color, length=1.0, rows=11, frame=fare.HERE, flat=1.0):
    """Tüylü top: ponpon. Oyunda tüyü kabarır."""
    verts, faces = cat.ball(center, (radius, radius, radius * flat), rows)
    verts = frame.out(verts)
    return part(verts, faces, cat.vertex_normals(verts, faces), np.append(np.asarray(color), length), FUR)


def furry(made, length=1.0):
    """Parçayı tüylü yapar."""
    made["color"][:, 3] = length
    made["material"] = FUR
    return made


# --- Başın üstü ---

CROWN = Frame((0.18, 0.0, 10.95), spin((0, 1, 0), 7) @ spin((1, 0, 0), 3))
"""Şapkaların yeri: kulakların arası. Hafif yana ve geriye yatık durur."""


def lathe(rows, color, material=CLOTH, columns=32, frame=CROWN, bend=None, labels=None, closed=(False, True), smooth=0):
    """(yarıçap, yükseklik) satırlarından şapka; bend(açı, yarıçap, yükseklik) -> (yarıçap, yükseklik) yuvarlaklığı bozar.

    smooth, iki satırın arasına eklenen ara satırlardır."""
    a = np.arange(columns) * 2 * math.pi / columns
    rows = np.array(curve(rows, smooth)) if smooth else rows
    rings = []
    for r, z in rows:
        wide, high = (np.full(columns, r), np.full(columns, z)) if bend is None else bend(a, np.full(columns, float(r)), np.full(columns, float(z)))
        rings.append(np.stack([np.sin(a) * wide, -np.cos(a) * wide, high], axis=1))
    made = weave(rings, color, material, labels, closed)
    made["verts"], made["normals"] = frame.out(made["verts"]), frame.way(made["normals"])
    return made


def loop(path, outs, cross, color, material=CLOTH, power=2.3, sides=8, ribs=0.0):
    """Verilen kapalı yolu izleyen kenar."""
    verts, faces, normals = cat.hoop(path, outs, cat.oval(*cross, power, sides))
    if ribs:
        middle = np.repeat(path, sides, axis=0)
        verts = middle + (verts - middle) * (1.0 - ribs * (np.repeat(np.arange(len(path)), sides) % 2))[:, None]
        normals = cat.vertex_normals(verts, faces)
        normals = normals if (normals * (verts - middle)).sum() > 0 else -normals
    return part(verts, faces, normals, color, material)


def hat_ring(radius, height, cross, color, material=CLOTH, frame=CROWN, columns=32, ribs=0.0, bend=None):
    a = np.arange(columns) * 2 * math.pi / columns
    r, z = np.full(columns, float(radius)), np.full(columns, float(height))
    if bend is not None:
        r, z = bend(a, r, z)
    out = np.stack([np.sin(a), -np.cos(a), np.zeros(columns)], axis=1)
    return loop(frame.out(out * r[:, None] + np.stack([0 * a, 0 * a, z], axis=1)), frame.way(out), cross, color, material, ribs=ribs)


def hood(line, lift=0.34, count=900, color=MILK, material=CLOTH):
    """Başı saran başlık: line(y) çizgisinin üstünde kalan kafatası, lift kadar açıkta. Kulaklar içinden çıkar."""
    def field(x, y, z):
        return smax(SKULL(x, y, z) - lift * CM, line(y / CM) * CM - z, 0.10 * CM)
    return field, grown(field, (-4.2, -3.8, 5.6), (4.2, 4.0, 12.4), 0.08, count, color, material, rounds=4, hidden=lambda x, y, z: SKULL(x, y, z) - 0.10 * CM)


def hood_edge(line, lift, count=44):
    """Başlığın kenarının geçtiği yol ve dışa bakan yönleri."""
    spots, ways = [], []
    center = np.array((0, 0.05, 8.9))
    for k in range(count):
        a = 2 * math.pi * k / count
        low, high = math.radians(-50), math.radians(88)
        for _ in range(26):
            e = (low + high) / 2
            ray = np.array((math.cos(e) * math.sin(a), -math.cos(e) * math.cos(a), math.sin(e)))
            point, normal = on_skin(SKULL, [center], -ray, 7.0, lift)
            if point[0][2] > line(point[0][1]):
                high = e
            else:
                low = e
        spots.append(point[0])
        ways.append(normal[0])
    return np.array(spots), np.array(ways)


# --- Postacı: ilk kıyafeti ---

HAT = Frame((0.42, -0.05, 11.20), spin((0, 1, 0), 9) @ spin((1, 0, 0), 2))
LEAVES = 7
NUT = np.array((0.0, 0.0, 0.98))
"""Fındığın ortası, şapkanın kendi eksenlerinde."""
SCARF = np.array((0.52, 0.74, 0.96))
SCARF_PALE = np.array((1.00, 0.97, 0.92))
BAG = np.array((0.985, 0.80, 0.42))
BAG_DARK = np.array((0.90, 0.62, 0.30))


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


def nut_hat():
    """Fındık çotanağı şapka."""
    def color(verts, normals):
        q = (verts - HAT.at) @ HAT.axes
        r = np.hypot(q[:, 0], q[:, 1])
        green = mix(tone("yaprak")[None] * (0.90, 0.98, 0.90), tone("yaprak_acik")[None], smoothstep(1.0, 2.3, r)[:, None])
        green = mix(green, np.array((0.90, 0.94, 0.58))[None], (0.60 * smoothstep(1.9, 2.8, r))[:, None])
        green = mix(green, tone("yaprak_acik")[None], (0.65 * smoothstep(0.35, 1.1, q[:, 2]))[:, None])
        # Yaprakların altı koyu kalır.
        under = smoothstep(0.16, 0.02, SCALP(*(verts * CM).T) / CM)
        return green * (1.0 - 0.25 * under * (r > 1.0))[:, None]
    made = [grown(husk, HAT.at - (3.4, 3.4, 3.2), HAT.at + (3.4, 3.4, 1.9), 0.050, 1000, color, SKIN, rounds=2,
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
    made.append(part(seat.out(verts), faces, seat.way(normals), shell, GLOSS))
    return made


def scarf_ring(color, pale, every=4):
    """Boyna dolanan kalın örgü halka; dilimleri iki renktir."""
    count, sides = 30, 9
    angles = np.arange(count) * 2 * math.pi / count
    ways = np.stack([np.sin(angles), -np.cos(angles), np.zeros(count)], axis=1)
    path = np.array((0, 0.02, 5.52)) + ways * (1.92, 1.86, 0) + np.stack([np.zeros(count), np.zeros(count), 0.16 * np.sin(angles + 0.7) - 0.16 * np.cos(angles)], axis=1)
    verts, faces, normals = cat.hoop(path, ways, cat.oval(0.52, 0.58, 2.3, sides))
    # Örgü dilimleri: yol boyunca hafif boğumlar
    turn = np.repeat(np.arange(count), sides)
    middle = np.repeat(path, sides, axis=0)
    verts = middle + (verts - middle) * (1.0 - 0.09 * (turn % 2))[:, None]
    ring = part(verts, faces, normals, color, CLOTH)
    return crisp(ring, (np.arange(len(faces)) // (sides * 2) // every) % 3 == 0, [color, pale])


def scarf(color=SCARF, pale=SCARF_PALE):
    """Kalın örgü atkı: boyna dolanan halka, düğüm ve göğse inen iki uç."""
    made = [scarf_ring(color, pale)]
    knot = np.array((-0.72, -2.06, 5.06))
    made.append(grown(Blend(egg(knot, (0.60, 0.48, 0.58))), knot - 0.9, knot + 0.9, 0.06, 110, color * 0.97, CLOTH, rounds=2))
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
        light = [r in (rows - 2, rows - 3) for r in range(rows) for _ in range(across * 2)] * 2
        for a, b in zip(border, border[1:] + border[:1]):
            faces += [(b, a, total + a), (b, total + a, total + b)]
            light += [min(a, b) // n in (rows - 2, rows - 3)] * 2
        verts, faces = np.concatenate([front, spots - normals * 0.10]), np.array(faces)
        shown = cat.vertex_normals(verts, faces)
        if (shown[:total] * normals).sum() < 0:
            faces, shown = faces[:, ::-1], -shown
        made.append(crisp(part(verts, faces, shown, color, CLOTH), light, [color, pale]))
        # Püsküller
        for c in range(4):
            u = (c + 0.5) / 4 * 2 - 1
            top = np.array((knot[0] + slant * size + u * wide * 1.0, 0, knot[2] - 0.15 - size))
            line, _ = on_skin(TRUNK, [top + (u * 0.10 * k, 0, 0.06 - 0.17 * k) for k in range(4)], (0, 1, 0), 5.0, 0.24 if slant < 0 else 0.17)
            made.append(cord(line, np.array((0.085, 0.115, 0.11, 0.06)), pale, CLOTH, 4, (False, True)))
    solid = Blend(TRUNK, SKULL, egg((-0.72, -2.06, 5.06), (0.60, 0.48, 0.58)))
    return [shaded(one, solid, 0.6, 0.30) for one in made]


def strap(top, low, color, lift=0.10, cross=(0.075, 0.21), field=TRUNK, center=(0.0, 0.15, 3.9)):
    """Gövdeyi eğik bir düzlemde dolanan askı."""
    top, low, center = np.array(top, float), np.array(low, float), np.array(center, float)
    along = unit(top - low)
    front = unit(np.array((0, -1.0, 0)) - along * -along[1])
    count = 30
    angles = np.arange(count) * 2 * math.pi / count
    spots, ways = [], []
    for ray in np.outer(np.cos(angles), along) + np.outer(np.sin(angles), front):
        point, n = on_skin(field, [center], -ray, 6.0, lift)
        spots.append(point[0])
        ways.append(n[0])
    return part(*cat.hoop(np.array(spots), np.array(ways), cat.oval(*cross, 3.0, 6)), color, CLOTH)


def bag():
    """Postacı çantası: sol omuzdan sağ kalçaya inen askı, kalp tokalı kapak, içinden taşan mektup."""
    made = [strap((1.35, 0.0, 5.55), (-2.35, -0.85, 2.35), BAG_DARK)]
    normal = unit(np.array((-0.86, -0.62, 0.0)))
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
    made.append(grown(pouch, corners.min(axis=0), corners.max(axis=0), 0.055, 220, BAG, CLOTH, rounds=3))
    made.append(grown(flap, corners.min(axis=0), corners.max(axis=0), 0.050, 320, mix(BAG, BAG_DARK, 0.45), CLOTH, rounds=3))
    seal = Frame(place.out((0, -0.50, -0.26)), place.axes)
    made.append(pillow(np.array(kalp_cizgisi(0.62, 22)), 0.16, seal, BLUSH * (0.98, 0.80, 0.86), GLOSS, 2))
    # Mektup: çantanın arkasından başını uzatır, kalp mühürlü
    letter = Frame(place.out((0.22, 0.02, 1.02)), place.axes @ spin((0, 1, 0), -13))
    made.append(slab((0.78, 0.065, 0.58), 0.055, letter, (1.0, 0.985, 0.95), CLOTH, 1))
    made.append(pillow(np.array(kalp_cizgisi(0.40, 16)), 0.07, Frame(letter.out((0, -0.06, 0.16)), letter.axes), BLUSH * (0.98, 0.72, 0.80), GLOSS, 2))
    return made


def postaci():
    return {"govde": scarf() + bag(), "bas": nut_hat()}


# --- Uykucu: ponponlu takke, yıldızlı pijama ---

def pijama():
    main, pale, deep = np.array((0.66, 0.68, 0.98)), MILK, np.array((0.50, 0.52, 0.90))
    field = body_field(0.32, 2.7, 0.05)
    levels = [1.15, 1.35, 1.8, 2.3, 2.9, 3.5, 4.1, 4.6, 5.0, 5.35, 5.7]
    made = [drape(levels, main, hang=2.7, flare=0.05, folds=(7, 0.05)), band(1.22, pale, lift=0.42, cross=(0.14, 0.20), hang=2.7)]
    # Önü: kapatma şeridi, üç düğme, aylı cep
    for z in (4.25, 3.30, 2.35):
        made += button(field, (0.0, -2.4, z), 0.25, YOLK)
    for x, z, size, turn in ((1.35, 3.65, 0.62, 0.3), (-1.30, 4.05, 0.52, -0.2), (-1.55, 2.55, 0.66, 0.1), (0.95, 1.95, 0.46, 0.5), (-0.55, 1.85, 0.40, 0.0), (1.95, 2.60, 0.48, -0.3),
                             (2.5, 3.5, 0.5, 0.2), (-2.5, 3.3, 0.5, 0.4)):
        depth = -2.4 if abs(x) < 2.2 else 0.6
        made.append(sticker(field, (x, depth, z), star(size * 1.25), YOLK if size > 0.5 else pale, 0.06, turn=turn))
    for a, z, size in ((2.2, 3.9, 0.60), (2.8, 2.6, 0.66), (-2.2, 2.4, 0.56), (-2.7, 3.8, 0.60), (3.1, 4.3, 0.5)):
        made.append(sticker(field, (math.sin(a) * 2.6, 0.15 - math.cos(a) * 2.6, z), star(size * 1.25), YOLK, 0.06, turn=a))
    made += collar(pale, 0.42)
    nodes = {"govde": [shaded(one, Blend(TRUNK, SKULL), 0.6, 0.25) for one in made]}
    for tag in SIDES:
        arm = Blend(egg(SHOULDER[tag] + (0, 0, -0.9), (0.92, 0.92, 1.5)))
        nodes[f"kol_{tag}"] = [sleeve(tag, main), cuff(tag, pale), sticker(arm, SHOULDER[tag] + (0.1, -0.9, -0.75), star(0.62), YOLK, 0.06, toward=(0, 1, 0))]

    # Takke: kulakların arasından yükselir, ucu sağa devrilip kulağın önüne sarkar.
    path = [(0.10, 0.25, 10.30), (-0.05, 0.25, 11.5), (-0.45, 0.30, 12.75), (-1.35, 0.20, 13.75), (-2.55, -0.15, 13.95), (-3.55, -0.55, 13.15), (-4.0, -0.75, 12.0)]
    smooth = np.array(curve(path, 3))
    radii = np.interp(np.linspace(0, 1, len(smooth)), (0, 0.18, 0.42, 0.65, 0.85, 1.0), (2.15, 1.95, 1.45, 0.95, 0.58, 0.36))
    cone = Blend().chain(list(smooth), list(radii), 0.35)
    head = [grown(cone, (-5.2, -2.8, 9.4), (2.9, 3.0, 15.4), 0.085, 950, main, CLOTH, rounds=3, hidden=lambda x, y, z: SCALP(x, y, z) - 0.05 * CM)]
    for at, toward, size, turn in (((-0.75, -1.7, 12.0), (0, 1, 0), 0.80, 0.2), ((0.85, -1.8, 11.75), (0, 1, 0), 0.56, -0.3), ((-1.9, -1.2, 13.55), (0, 1, 0), 0.62, 0.5), ((0.2, -1.6, 13.0), (0, 1, 0), 0.50, 0.1),
                                   ((0.3, 1.8, 12.0), (0, -1, 0), 0.80, 0.0), ((-1.2, 1.5, 13.2), (0, -1, 0), 0.60, 0.4)):
        head.append(sticker(cone, at, star(size * 1.2), YOLK, 0.06, toward=toward, turn=turn))
    # Kenarı: başı saran tüylü şerit
    a = np.arange(30) * 2 * math.pi / 30
    out = np.stack([np.sin(a), -np.cos(a), 0 * a], axis=1)
    spots, _ = on_skin(SCALP, np.array((0.08, 0.15, 0)) + out * 2.15 + (0, 0, 13.0), (0, 0, -1), 0.0, 0.34)
    head.append(furry(loop(spots, unit(out + (0, 0, 0.55)), (0.34, 0.46), pale), 0.75))
    nodes["bas"] = head
    nodes["salla_ponpon"] = ("bas", smooth[-1] + (0.15, 0.05, 0.55), [fluff(smooth[-1] + (-0.05, -0.05, -0.30), 0.72, pale)])
    return nodes


def collar(color, lift=0.40, drop=0.62, material=CLOTH, split=0.30):
    """Bebe yaka: önde ve arkada ayrılan iki yuvarlak yaprak."""
    columns, rows = 44, 5
    a = np.arange(columns) * 2 * math.pi / columns
    # Yaprakların ucu önde (a = 0) ve arkada yukarı kıvrılır.
    open_at = np.minimum(np.abs(np.sin(a / 2)), np.abs(np.cos(a / 2)))
    low = 5.15 - drop * smoothstep(0.02, split, open_at) ** 0.7
    rings = []
    for k in range(rows + 1):
        t = k / rows
        z = mix(np.full(columns, 5.95), low, t)
        rings.append(wrap(z[None], lift + 0.10 + 0.06 * math.sin(math.pi * t))[0])
    under = wrap(low[None] + 0.06, lift - 0.06)[0]
    return [weave([under] + rings[::-1], color, material)]


# --- Ayakkabı, eldiven, elde tutulanlar ---

def boot(tag, color, sole=None, material=GLOSS, top=1.35, lift=0.14, toe=0.0):
    """Ayağı saran tombul çizme; top bileğin yüksekliği. sole verilirse altında kalın bir taban olur."""
    side = SIDES[tag]
    center, turn = np.array((side * 1.36, -1.45, 0.50)), spin((0, 0, 1), side * 10)
    form = Blend(egg(center, (0.80 + lift, 1.34 + lift + toe, 0.56 + lift), turn)).add(egg(center + turn @ np.array((0, -0.55, 0.06)), (0.84 + lift, 0.95 + lift + toe, 0.56 + lift), turn), 0.25)
    if top > 0.9:
        form.add(stick((side * 1.34, -0.62, 0.55), (side * 1.36, -0.60, top + 0.6), 0.78 + lift, 0.86 + lift), 0.45)

    def field(x, y, z):
        return smax(smax(form(x, y, z), -z, 0.10 * CM), z - max(top, 1.15) * CM, 0.12 * CM)
    made = [grown(field, center - (1.7, 2.3, 0.7), center + (1.7, 2.5, 2.2), 0.06, 300, color, material, rounds=4)]
    if sole is not None:
        # Taban, çizmenin dış hattını biraz dışarıdan izler.
        a = np.arange(26) * 2 * math.pi / 26
        ways = np.stack([np.cos(a), np.sin(a), 0 * a], axis=1)
        spots = np.array([on_skin(form, [center * (1, 1, 0) + (0, 0, 0.24)], -way, 4.0, 0.02)[0][0] for way in ways])
        made.append(part(*cat.hoop(spots, ways, cat.oval(0.13, 0.22, 2.6, 6)), sole, CLOTH))
    return made


def palm(tag):
    return SHOULDER[tag] + (SIDES[tag] * 0.02, -0.18, -ARM)


def mitten(tag, color, material=CLOTH, edge=None):
    """Tombul eldiven; edge bileğindeki kalın kenarın rengi."""
    side, at = SIDES[tag], palm(tag)
    form = Blend(egg(at + (0, -0.02, -0.14), (0.60, 0.50, 0.74))).add(stick(at + (-side * 0.28, -0.12, 0.02), at + (-side * 0.62, -0.40, -0.18), 0.24, 0.22), 0.14)
    made = [grown(form, at - (1.2, 1.1, 1.2), at + (1.2, 1.0, 0.9), 0.06, 260, color, material, rounds=4)]
    if edge is not None:
        made.append(cuff(tag, edge, CLOTH, 2.06, 0.20, (0.17, 0.25), ribs=0.10))
    return made


def grip(tag="sag"):
    """Elde tutulan şeyin yeri: sapı avucun içinden öne (-y) uzanır; kol öne kalkınca ucu yukarı bakar."""
    return Frame(palm(tag) + (0.0, -0.10, -0.30), spin((1, 0, 0), 14))


# --- Arı ---

def ari():
    sun, cocoa, cream = np.array((1.00, 0.79, 0.30)), np.array((0.40, 0.25, 0.19)), MILK
    levels = np.linspace(0.62, 5.62, 21)
    # Arının karnı: ortası dolgun, çizgili ve tüylü
    lift = 0.24 + 0.36 * np.sin(np.clip((levels - 0.4) / 4.6, 0, 1) * math.pi) ** 0.8
    table = [np.append(sun, 0.85), np.append(cocoa, 0.85)]
    suit = drape(levels, table, FUR, lift[:, None], 40, None, paint=lambda r, c: int((r + 1) % 8 >= 4))
    nodes = {"govde": [suit, furry(band(5.38, cream, lift=0.36, cross=(0.46, 0.46), sides=9, columns=30), 1.0)]}
    # Beyaz manşetin altında kalan uç da beyaz ve kısa tüylüdür; yoksa koyu kıllar manşetin arasından çıkar.
    arm = table + [np.append(cream, 0.0)]
    for tag, side in SIDES.items():
        nodes[f"kol_{tag}"] = [sleeve(tag, arm, FUR, wide=0.20, rows=9, paint=lambda r, c: 2 if r >= 9 else int(r % 6 >= 3)), furry(cuff(tag, cream, wide=0.38, cross=(0.24, 0.24)), 0.8)]
        # Kanatlar: sırtta, iki yuvarlak yaprak; arkası da bombelidir.
        root = np.array((side * 0.70, 2.45, 4.35))
        lobes = []
        for size, lean, away in (((2.35, 3.55), 66, 3.40), ((1.65, 2.35), 108, 2.60)):
            place = Frame(root, spin((0, 0, 1), side * 12) @ spin((0, 1, 0), side * lean))
            line = np.array([(size[0] * 0.5 * math.cos(a) * (1.0 + 0.16 * math.sin(a)), away * 0.62 + size[1] * 0.5 * math.sin(a)) for a in (2 * math.pi * k / 22 for k in range(22))])
            tint = np.array((0.74, 0.90, 1.0))
            for flip in (0, 180):
                lobes.append(pillow(line, 0.13, Frame(place.at, place.axes @ spin((0, 0, 1), flip)), tint, GLOSS, 3, 0.30))
            # Damarları
            lobes.append(cord([place.out((0, -0.10, 0.25)), place.out((0.03, -0.155, away * 0.6)), place.out((0, -0.13, away * 0.62 + size[1] * 0.36))], (0.05, 0.05, 0.035), np.array((0.97, 0.99, 1.0)), GLOSS, 4))
        nodes[f"kanat_{tag}"] = ("govde", root, lobes)

    # Taç ve iki anten
    arc = np.linspace(-62, 62, 15)
    rays = np.array([(math.sin(math.radians(a)), -0.16, math.cos(math.radians(a))) for a in arc])
    line = np.array([on_skin(SKULL, [HEAD], -ray, 7.0, 0.26)[0][0] for ray in rays])
    nodes["bas"] = [cord(line, 0.20, cocoa, CLOTH, 7)]
    for tag, side in SIDES.items():
        root, _ = on_skin(SKULL, [(side * 0.95, -0.50, 12.0)], (0, 0, -1), 2.0, 0.30)
        root = root[0]
        path = curve([tuple(root), tuple(root + (side * 0.10, -0.10, 0.85)), tuple(root + (side * 0.42, -0.42, 1.70)), tuple(root + (side * 0.95, -0.85, 2.15))], 3)
        nodes[f"salla_anten_{tag}"] = ("bas", root, [cord(path, 0.105, cocoa, CLOTH, 6), fluff(np.array(path[-1]) + (side * 0.18, -0.16, 0.10), 0.46, sun, 0.8, 9)])
    return nodes


# --- Aşçı ---

def gingham(main, pale=MILK):
    """Pötikare: iki yönlü şeritler üst üste gelince koyulaşır."""
    return [pale, mix(pale, main, 0.52), main], lambda r, c: int(r % 4 >= 2) + int(c % 4 >= 2)


def asci():
    white, coral, gold = np.array((0.995, 0.985, 0.97)), np.array((0.96, 0.47, 0.47)), YOLK
    field = body_field(0.32, 2.9, 0.02)
    jacket = drape([2.2, 2.6, 3.0, 3.5, 4.0, 4.5, 5.0, 5.35, 5.7], white, flare=0.02)
    made = [jacket]
    for side in SIDES.values():
        for z in (4.35, 3.62):
            made += button(field, (side * 0.62, -2.4, z), 0.24, gold)
    # Önlük: belde bağlı, pötikare; cebinde kalp
    table, check = gingham(coral)
    levels = np.linspace(1.02, 2.98, 13)
    made.append(drape(levels, table, lift=0.44, columns=48, hang=2.6, flare=0.10, paint=check))
    skirt = body_field(0.44, 2.6, 0.10)
    made += [band(3.02, coral, lift=0.46, cross=(0.14, 0.24)), band(1.06, white, lift=0.60, cross=(0.12, 0.13), hang=2.6, columns=40)]
    pocket = [(-0.62, 0.40), (0.62, 0.40), (0.62, -0.10), (0.42, -0.42), (0.0, -0.52), (-0.42, -0.42), (-0.62, -0.10)][::-1]
    made.append(sticker(skirt, (0, -2.9, 2.05), pocket, white, 0.10))
    made.append(sticker(skirt, (0, -2.9, 2.02), kalp_cizgisi(0.50, 18), coral, 0.17))
    spot, _ = on_skin(TRUNK, [(0, 0, 3.0)], (0, -1, 0), 6.0, 0.66)
    made += bow(Frame(spot[0], spin((0, 0, 1), 180)), 0.95, coral)
    # Boynunda bağlı mendil
    made.append(band(5.34, coral, lift=0.30, cross=(0.34, 0.36), sides=9, tilt=0.12))
    made += bow(Frame((0.0, -2.42, 5.02), spin((1, 0, 0), -12)), 0.72, coral)
    nodes = {"govde": [shaded(one, Blend(TRUNK, SKULL), 0.6, 0.25) for one in made]}
    for tag in SIDES:
        nodes[f"kol_{tag}"] = [sleeve(tag, white), cuff(tag, coral)]
    # Sağ elinde tahta kaşık
    hold, wood = grip(), np.array((0.86, 0.63, 0.42))
    nodes["kol_sag"] += [cord([hold.out((0, y, 0)) for y in (0.75, -0.4, -1.5, -2.35)], (0.13, 0.12, 0.11, 0.13), wood, CLOTH, 7),
                         bead((0, -2.85, 0.0), (0.44, 0.60, 0.17), wood * 1.06, CLOTH, 8, frame=hold)]

    def puff(a, r, z):
        high = smoothstep(1.25, 1.75, z)
        return r * (1.0 + 0.065 * high * np.cos(a * 9)), z + 0.10 * high * np.cos(a * 2 + 0.6)
    rows = [(1.70, -0.45), (1.80, -0.15), (1.82, 0.55), (1.80, 1.18), (1.84, 1.34), (2.34, 1.58), (2.66, 2.05), (2.62, 2.55), (2.22, 2.98), (1.45, 3.24), (0.60, 3.32)]
    nodes["bas"] = [lathe(rows, white, columns=54, bend=puff), hat_ring(1.86, 0.12, (0.10, 0.26), coral), hat_ring(1.84, 1.24, (0.08, 0.10), white * 0.96)]
    return nodes


# --- Yağmurluk ---

def rain_hat(color, lining):
    """Balıkçı şapkası: yuvarlak tepe, önde ve arkada uzayan, kulakların yanında kısalan kenar."""
    def brim(a, r, z):
        out = np.clip((r - 1.95) / 0.95, 0, 1)
        long = 0.62 + 0.50 * np.cos(a) ** 2 + 0.16 * np.cos(a)
        return 1.95 * np.minimum(1, r / 1.95) + np.clip(r - 1.95, 0, None) * long, z - 0.10 * out * np.cos(a * 2)
    rows = [(1.84, -0.16), (1.95, -0.10), (2.35, -0.06), (2.90, -0.36), (2.98, -0.31), (2.90, -0.20), (2.35, 0.13), (2.02, 0.22), (1.96, 0.55), (1.78, 1.10), (1.34, 1.56), (0.70, 1.80), (0.20, 1.84)]
    made = lathe(rows, color, GLOSS, 40, bend=brim, smooth=2)
    under = lathe([(1.90, -0.18), (2.35, -0.12), (2.86, -0.40)], lining, CLOTH, 40, bend=brim, closed=(False, False))
    under["faces"], under["normals"] = under["faces"][:, ::-1], -under["normals"]
    return [made, under, hat_ring(1.99, 0.32, (0.05, 0.15), lining, CLOTH)]


def drop_line(size, count=18):
    """Yağmur damlası"""
    line = []
    for k in range(count):
        a = 2 * math.pi * k / count
        line.append((size * 0.40 * math.sin(a) * (1.0 - 0.55 * max(0.0, math.cos(a)) ** 1.5), size * (0.50 * math.cos(a) + (0.22 if math.cos(a) > 0.6 else 0.0) * (math.cos(a) - 0.6) / 0.4)))
    return line


def yagmur():
    yellow, sky, red = np.array((1.00, 0.80, 0.26)), np.array((0.50, 0.76, 0.96)), np.array((0.96, 0.42, 0.42))
    field = body_field(0.34, 3.0, 0.13)
    made = [drape([1.20, 1.45, 1.9, 2.4, 3.0, 3.6, 4.2, 4.7, 5.1, 5.45, 5.75], yellow, GLOSS, 0.34, 40, 3.0, 0.13, (8, 0.04)),
            band(1.28, sky, GLOSS, lift=0.72, cross=(0.11, 0.13), hang=3.0, columns=40)]
    # Önü: kapatma şeridi, üç iri düğme, iki cep
    placket = [(-0.30, 1.75), (0.30, 1.75), (0.30, -1.95), (-0.30, -1.95)][::-1]
    made.append(sticker(field, (0, -2.5, 3.35), [(x, z) for x, z in np.array(curve(placket + placket[:1], 5))[:-1]], yellow * (1.0, 0.94, 0.80), 0.09, GLOSS))
    for z in (4.45, 3.45, 2.45):
        made += button(field, (0, -2.5, z), 0.30, sky)
    for side in SIDES.values():
        flap = [(-0.62, 0.26), (0.62, 0.26), (0.58, -0.14), (0.30, -0.30), (-0.30, -0.30), (-0.58, -0.14)][::-1]
        made.append(sticker(field, (side * 1.42, -2.0, 2.55), flap, yellow * (1.0, 0.93, 0.76), 0.16, GLOSS))
        made.append(sticker(field, (side * 1.55, -2.0, 1.95), drop_line(0.62), sky, 0.09, GLOSS))
    made.append(sticker(field, (-1.15, -2.2, 3.75), drop_line(0.50), sky, 0.09, GLOSS))
    made.append(sticker(field, (1.20, -2.2, 3.95), drop_line(0.42), sky, 0.09, GLOSS))
    for x, z in ((-1.2, 3.4), (0.9, 2.4), (0.2, 3.9), (-0.5, 2.1)):
        made.append(sticker(field, (x, 2.6, z), drop_line(0.56), sky, 0.09, GLOSS))
    made += collar(sky, 0.44, 0.58, CLOTH, 0.26)
    nodes = {"govde": [shaded(one, Blend(TRUNK, SKULL), 0.6, 0.22) for one in made], "bas": rain_hat(yellow, sky)}
    for tag in SIDES:
        nodes[f"kol_{tag}"] = [sleeve(tag, yellow, GLOSS, wide=0.28, flare=0.07), cuff(tag, sky, GLOSS, wide=0.42, cross=(0.10, 0.18))]
        nodes[f"ayak_{tag}"] = boot(tag, red, MILK)
    return nodes


# --- Çilek ---

def leaf_line(long, wide, count=5):
    """Ucu aşağı bakan yaprağın dış hattı: dibi yuvarlak, ucu sivri."""
    side = [(wide / 2 * math.sin(math.pi * t ** 0.72) ** 0.8, -long * t) for t in np.linspace(0.04, 0.97, count)]
    return [(0.0, 0.10)] + [(-x, y) for x, y in side] + [(0.0, -long)] + side[::-1]


def leaves(field, spots, long, wide, color, toward=None, thick=0.16):
    """Kumaşın üstüne yatan, ucu aşağı bakan tombul yapraklar: çileğin yakası ve şapkasının çanağı."""
    return [sticker(field, at, leaf_line(long * (1.0 + 0.10 * math.sin(k * 2.3)), wide), color * (1.0 if k % 2 else 0.95), thick, CLOTH,
                    None if toward is None else toward(at), sink=0.08) for k, at in enumerate(spots)]


def seeds(field, rows, color=YOLK, size=0.34, toward=None):
    """Çilek çekirdekleri: (yükseklik, sayı, kaydırma) satırları."""
    made = []
    for z, count, shift in rows:
        for k in range(count):
            a = 2 * math.pi * (k + shift) / count
            at = (3.0 * math.sin(a), 0.15 - 3.0 * math.cos(a), z)
            made.append(sticker(field, at, [(x, -y) for x, y in drop_line(size, 10)], color, 0.07, GLOSS, rows=1))
    return made


def cilek():
    red, deep = np.array((0.97, 0.36, 0.43)), np.array((0.90, 0.24, 0.34))
    levels = np.linspace(0.62, 5.55, 15)
    # Çilek gibi: omuzda geniş, dibe doğru toplanan balon tulum
    lift = (0.30 + 0.42 * np.sin(np.clip((levels - 0.35) / 5.0, 0, 1) * math.pi) ** 0.8)[:, None]
    made = [drape(levels, red, CLOTH, lift, 40, None)]

    def field(x, y, z):
        k = np.sin(np.clip((z / CM - 0.35) / 5.0, 0, 1) * math.pi) ** 0.8
        return TRUNK(x, y, z) - (0.30 + 0.42 * k) * CM
    made += seeds(field, ((1.25, 10, 0.0), (2.05, 11, 0.5), (2.85, 11, 0.0), (3.65, 10, 0.5), (4.35, 9, 0.0)))
    made += leaves(field, [(3.0 * math.sin(a), 0.15 - 3.0 * math.cos(a), 5.05) for a in (2 * math.pi * k / 10 for k in range(10))], 1.25, 0.95, LEAF)
    made.append(band(5.32, LEAF, lift=0.44, cross=(0.24, 0.26)))
    nodes = {"govde": [shaded(one, Blend(TRUNK, SKULL), 0.6, 0.25) for one in made]}
    for tag in SIDES:
        nodes[f"kol_{tag}"] = [sleeve(tag, red, length=1.15, wide=0.30, puff=0.20, flare=0.0), cuff(tag, LEAF, length=1.20, wide=0.20, cross=(0.14, 0.17))]
        nodes[f"ayak_{tag}"] = boot(tag, LEAF, None, CLOTH, 0.80, 0.16, 0.08)
    # Şapkası da çilek: kırmızı kubbe, çekirdekler, tepesinde çanak ve sap
    rows = [(1.86, -0.50), (2.06, -0.30), (2.12, 0.05), (2.06, 0.62), (1.80, 1.22), (1.30, 1.70), (0.62, 1.98), (0.18, 2.02)]
    cap = [lathe(rows, red, CLOTH, 36), hat_ring(2.02, -0.34, (0.17, 0.20), deep)]
    dome = CROWN.out((0, 0, 0.0))

    def crown(x, y, z):
        x, y, z = CROWN.into(x, y, z)
        return egg((0, 0, 0.05), (2.12, 2.12, 2.0))(x, y, z)
    for up, count, shift in ((18, 9, 0.0), (44, 7, 0.5)):
        for k in range(count):
            a = 2 * math.pi * (k + shift) / count
            e = math.radians(up)
            ray = CROWN.way(np.array([(math.cos(e) * math.sin(a), -math.cos(e) * math.cos(a), math.sin(e))]))[0]
            cap.append(sticker(crown, dome + ray * 2.0, [(x, -y) for x, y in drop_line(0.36, 10)], YOLK, 0.07, GLOSS, toward=-ray, rows=1))
    top = Frame(CROWN.out((0, 0, 1.96)), CROWN.axes)
    for k in range(7):
        a = 2 * math.pi * k / 7
        ray = CROWN.way(np.array([(0.42 * math.sin(a), -0.42 * math.cos(a), 0.91)]))[0]
        cap.append(sticker(crown, dome + ray * 2.0, leaf_line(1.15, 0.78), LEAF if k % 2 else mix(LEAF, LEAF_PALE, 0.35), 0.15, CLOTH, toward=-ray, sink=0.08))
    cap.append(cord([top.out(q) for q in ((0, 0, 0.0), (0.04, 0, 0.45), (0.16, 0, 0.85), (0.40, 0, 1.10))], (0.17, 0.14, 0.13, 0.15), LEAF, CLOTH, 7))
    nodes["bas"] = cap
    return nodes



# --- Pelerin ve yelek: önü açık kumaş ---

def cloak(levels, color, lining, gap=70.0, lift=0.50, flare=0.20, hang=4.2, columns=34, folds=(7, 0.10), material=CLOTH, thick=0.10, paint=None, round_hem=0.0, field=TRUNK):
    """Önünde gap derece (her yana) açıklık kalan, içi astarlı kumaş. round_hem ön köşeleri yuvarlar."""
    levels = np.asarray(levels, float)
    a = np.radians(np.linspace(gap, 360 - gap, columns))
    z = np.repeat(levels[:, None], columns, axis=1)
    edge = np.minimum(a - a[0], a[-1] - a) / math.radians(40)
    z = z + round_hem * np.clip(1 - edge, 0, 1)[None] ** 2 * smoothstep(levels[-1], levels[0], levels)[:, None]
    low, high = np.zeros(z.shape), np.full(z.shape, 9.0)
    top = np.maximum(z, hang)
    way = np.stack([np.broadcast_to(np.sin(a), z.shape), np.broadcast_to(-np.cos(a), z.shape)], axis=-1)
    for _ in range(24):
        r = (low + high) / 2
        inside = field(way[..., 0] * r * CM, (0.15 + way[..., 1] * r) * CM, top * CM) < 0
        low, high = np.where(inside, r, low), np.where(inside, high, r)
    down = np.clip(hang + 1.0 - z, 0, None)
    r = (low + high) / 2 + lift + flare * down ** 1.15 + folds[1] * np.cos(a * folds[0])[None] * np.clip(down, 0, 2.4) / 2.4
    outer = np.stack([way[..., 0] * r, 0.15 + way[..., 1] * r, z], axis=-1)
    inner = np.stack([way[..., 0] * (r - thick), 0.15 + way[..., 1] * (r - thick), z + 0.02], axis=-1)
    rows = len(levels)
    made = []
    for sheet, tint, out in ((outer, color, 1), (inner, lining, -1)):
        verts, faces, marks = sheet.reshape(-1, 3), [], []
        for i in range(rows - 1):
            for c in range(columns - 1):
                p = i * columns + c
                faces += [(p, p + 1, p + columns + 1), (p, p + columns + 1, p + columns)]
                marks += [0 if paint is None else paint(i, c)] * 2
        faces = np.array(faces)
        normals = cat.vertex_normals(verts, faces)
        if (normals * (verts - (0, 0.15, 0)) * (1, 1, 0)).sum() * out < 0:
            faces, normals = faces[:, ::-1], -normals
        one = part(verts, faces, normals, (1, 1, 1) if paint is not None and out > 0 else tint, material)
        made.append(crisp(one, marks, color) if paint is not None and out > 0 else one)
    # Kenarı dönen kalın biye, kalınlığını da kapatır.
    middle = (outer + inner) / 2
    border = np.concatenate([middle[0], middle[1:, -1], middle[-1, -2::-1], middle[-2:0:-1, 0]])
    return made, border


def piping(path, size, color, material=CLOTH, sides=6, closed=True):
    """Kumaşın kenarını izleyen biye."""
    path = np.asarray(path, float)
    if not closed:
        return cord(path, size, color, material, sides)
    middle = path.mean(axis=0)
    return part(*cat.hoop(path, path - middle, cat.oval(size, size, 2.0, sides)), color, material)


# --- Dedektif ---

def tweed():
    """Ekose: geniş kahve şeritler, aralarında ince açık çizgi."""
    base, brown, pale = np.array((0.87, 0.69, 0.47)), np.array((0.64, 0.43, 0.29)), np.array((0.97, 0.87, 0.68))
    table = [base, mix(base, brown, 0.55), brown, pale]

    def paint(r, c):
        across, along = r % 6, c % 6
        if across == 5 or along == 5:
            return 3
        return int(across in (1, 2)) + int(along in (1, 2))
    return table, paint


def dedektif():
    table, check = tweed()
    brown, dark, gold = np.array((0.52, 0.33, 0.22)), np.array((0.38, 0.23, 0.16)), YOLK
    levels = np.linspace(1.10, 5.60, 25)
    field = body_field(0.34, 2.9, 0.09)
    made = [drape(levels, table, lift=0.34, columns=54, hang=2.9, flare=0.09, paint=check), band(1.16, brown, lift=0.60, cross=(0.11, 0.12), hang=2.9, columns=40)]
    belt = body_field(0.34, 2.9, 0.09)
    made.append(band(2.72, brown, lift=0.42, cross=(0.11, 0.22)))
    spot, _ = on_skin(belt, [(0, 0, 2.72)], (0, 1, 0), 6.0, 0.16)
    made.append(buckle(Frame(spot[0]), 0.44, 0.36, gold))
    # Omuz pelerini ve geniş yakası
    cape, edge = cloak(np.linspace(3.45, 5.62, 12), table, brown, 20, 0.66, 0.20, 4.7, 48, (0, 0.0), paint=check, round_hem=0.55)
    made += cape + [piping(edge, 0.085, brown)]
    made.append(band(5.46, brown, lift=0.52, cross=(0.24, 0.34), sides=9, tilt=0.10))
    made += bow(Frame((0.0, -2.72, 5.06), spin((1, 0, 0), -10)), 0.82, np.array((0.90, 0.34, 0.36)), tails=False)
    nodes = {"govde": [shaded(one, Blend(TRUNK, SKULL), 0.6, 0.22) for one in made]}
    for tag in SIDES:
        nodes[f"kol_{tag}"] = [sleeve(tag, table, rows=10, sides=18, paint=check), cuff(tag, brown)]
        nodes[f"ayak_{tag}"] = boot(tag, brown, dark, GLOSS, 0.85, 0.14, 0.06)
    # Sağ elinde büyüteç: altın çember, açık mavi cam, tahta sap
    hold = grip()
    nodes["kol_sag"] += [cord([hold.out((0, y, 0)) for y in (0.70, 0.1, -0.5, -1.05)], (0.17, 0.16, 0.12, 0.10), dark, GLOSS, 7)]
    a = np.arange(26) * 2 * math.pi / 26
    ring = np.stack([0.98 * np.sin(a), -2.05 - 0.98 * np.cos(a), 0 * a], axis=1)
    nodes["kol_sag"].append(part(*cat.hoop(hold.out(ring), hold.way(ring - (0, -2.05, 0)), cat.oval(0.13, 0.13, 2.0, 7)), COIN, GOLD))
    for flip in (1, -1):
        glass = pillow([(0.90 * math.sin(t), 0.90 * math.cos(t)) for t in a[::flip]], 0.16, Frame(hold.out((0, -2.05, 0)), hold.axes @ spin((1, 0, 0), 90 if flip > 0 else -90)), (0.78, 0.92, 0.99), GLOSS, 3)
        nodes["kol_sag"].append(glass)

    # Avcı şapkası: ekose kubbe, önde ve arkada siperlik, tepede bağlanmış kulaklıklar
    def visor(a, r, z):
        out = np.clip((r - 1.95) / 1.0, 0, 1)
        long = np.clip(np.cos(a), 0, 1) ** 1.2 * 1.05 + np.clip(-np.cos(a), 0, 1) ** 1.2 * 0.80
        return np.minimum(r, 1.95) + np.clip(r - 1.95, 0, None) * long, z + 0.02 * out
    dome = [(1.86, -0.34), (1.98, -0.16), (2.02, 0.14), (1.98, 0.50), (1.86, 0.84), (1.66, 1.16), (1.38, 1.44), (1.02, 1.66), (0.60, 1.80), (0.16, 1.85)]
    head = [lathe(dome, table, CLOTH, 42, labels=[[check(r + 1, c) for c in range(42)] for r in range(len(dome) - 1)])]
    brim = [(1.80, -0.02), (2.00, -0.05), (2.45, -0.08), (2.95, -0.30), (3.02, -0.26), (2.95, -0.18), (2.45, 0.06), (1.96, 0.12)]
    head.append(lathe(brim, table[1], CLOTH, 42, bend=visor, closed=(False, False)))
    head.append(hat_ring(2.03, 0.12, (0.06, 0.15), brown))
    for side in SIDES.values():
        head.append(bead((side * 0.98, 0, 1.66), (0.30, 1.00, 0.82), table[2], CLOTH, 10, spin((0, 1, 0), -side * 46), frame=CROWN))
    head += bow(Frame(CROWN.out((0, -0.18, 2.12)), CROWN.axes @ spin((1, 0, 0), -32)), 0.95, np.array((0.90, 0.34, 0.36)), tails=False)
    nodes["bas"] = head
    return nodes


def buckle(frame, wide, tall, color):
    """Kemer tokası: içi boş, köşeleri yuvarlak çerçeve."""
    line = np.array(curve([(-wide, -tall), (wide, -tall), (wide, tall), (-wide, tall), (-wide, -tall)], 4))[:-1]
    path = np.stack([line[:, 0], 0 * line[:, 0], line[:, 1]], axis=1)
    return part(*cat.hoop(frame.out(path), frame.way(path), cat.oval(0.085, 0.10, 2.4, 6)), color, GOLD)


# --- Kış: örgü kazak, ponponlu bere, eldivenler ---

SNOW_KNIT = (
    "....o.....",
    ".o..o..o..",
    "..o.o.o...",
    "...ooo....",
    "ooooooooo.",
    "...ooo....",
    "..o.o.o...",
    ".o..o..o..",
    "....o.....",
)


def kis():
    green, cream, berry = np.array((0.33, 0.66, 0.60)), MILK, np.array((0.95, 0.42, 0.47))
    table = [green, cream, berry]
    levels = np.linspace(1.42, 5.55, 18)

    def motif(r, c):
        if r in (1, 14):
            return 2 if c % 2 else 1
        if 3 <= r < 12:
            return int(SNOW_KNIT[r - 3][(c + 4) % 10] == "o") or (2 if r == 7 and (c + 4) % 10 == 9 else 0)
        return 0
    made = [drape(levels, table, lift=0.36, columns=70, hang=2.5, flare=0.03, paint=motif)]
    made.append(band(1.42, cream, lift=0.40, cross=(0.20, 0.34), hang=2.5, columns=56, ribs=0.12))
    made.append(band(5.34, cream, lift=0.30, cross=(0.42, 0.50), sides=10, columns=44, ribs=0.12))
    nodes = {"govde": [shaded(one, Blend(TRUNK, SKULL), 0.6, 0.25) for one in made]}
    for tag in SIDES:
        rows = 11
        nodes[f"kol_{tag}"] = [sleeve(tag, table, wide=0.30, rows=rows, sides=16, paint=lambda r, c: 1 if r == 6 else 2 if r == 8 and c % 2 else 0)] + mitten(tag, berry, CLOTH, cream)
        nodes[f"ayak_{tag}"] = boot(tag, berry, None, CLOTH, 0.80, 0.16, 0.08)
    dome = [(1.92, 0.24), (2.08, 0.40), (2.15, 0.64), (2.17, 0.90), (2.14, 1.16), (2.06, 1.42), (1.92, 1.66), (1.74, 1.88), (1.50, 2.08), (1.22, 2.25), (0.90, 2.40), (0.52, 2.51), (0.14, 2.56)]
    columns = 48

    def stitch(r, c):
        # Bereyi dolanan testere dişi ve altında iki renkli sıra
        if r == 2:
            return 2 if c % 2 else 1
        return 1 if r in (4, 5, 6) and (c % 6) in ((0, 1, 2, 3, 4), (1, 2, 3), (2,))[r - 4] else 0
    head = [lathe(dome, table, CLOTH, columns, labels=[[stitch(r, c) for c in range(columns)] for r in range(len(dome) - 1)], closed=(False, True)),
            hat_ring(1.98, 0.02, (0.26, 0.48), cream, columns=columns, ribs=0.12)]
    nodes["bas"] = head
    top = CROWN.out((0, 0, 2.50))
    nodes["salla_ponpon"] = ("bas", top, [fluff(CROWN.out((0, 0, 3.05)), 0.80, berry, 1.0, 12)])
    return nodes


# --- Sihirbaz ---

def sihirbaz():
    night, deep, gold, rose = np.array((0.49, 0.40, 0.86)), np.array((0.35, 0.27, 0.68)), YOLK, np.array((0.98, 0.62, 0.78))
    field = body_field(0.34, 2.9, 0.10)
    made = [drape([0.95, 1.2, 1.7, 2.3, 2.9, 3.5, 4.1, 4.7, 5.1, 5.45, 5.7], mix(night, MILK, 0.18), lift=0.34, columns=42, hang=2.9, flare=0.10, folds=(9, 0.05)),
            band(1.02, gold, lift=0.78, cross=(0.13, 0.15), hang=2.9, columns=42), band(2.95, rose, lift=0.40, cross=(0.13, 0.22))]
    made.append(sticker(body_field(0.52, 2.9, 0.0), (0, -2.6, 2.95), star(0.95), gold, 0.16, GLOSS))
    for x, z, size in ((-0.95, 2.05, 0.46), (0.75, 1.65, 0.40), (-0.35, 4.05, 0.42), (1.35, 2.35, 0.44), (-1.70, 1.60, 0.42)):
        made.append(sticker(field, (x, -2.5, z), star(size * 1.2), gold, 0.06))
    nodes = {"govde": [shaded(one, Blend(TRUNK, SKULL), 0.6, 0.22) for one in made]}
    for tag in SIDES:
        nodes[f"kol_{tag}"] = [sleeve(tag, mix(night, MILK, 0.18), wide=0.28, flare=0.13), cuff(tag, gold, wide=0.52, cross=(0.10, 0.13))]
    # Asası: ucunda yıldız
    hold = grip()
    nodes["kol_sag"].append(cord([hold.out((0, y, 0)) for y in (0.95, 0.0, -1.0, -2.0)], (0.11, 0.11, 0.10, 0.09), np.array((0.62, 0.42, 0.34)), GLOSS, 6))
    # Yıldız, kol öne kalkınca bakana döner.
    tip = Frame(hold.out((0, -2.30, 0.10)), hold.axes @ spin((1, 0, 0), 40))
    for flip in (0, 180):
        nodes["kol_sag"].append(pillow(np.array(yildiz_cizgisi(1.45, 0.56, 5, 0.34, 2)), 0.20, Frame(tip.at, tip.axes @ spin((0, 0, 1), flip)), gold, GLOSS, 3))
    # Yıldızlı pelerin: boyundan arkaya iner, geriden gelir
    sheet, edge = cloak(np.linspace(0.85, 5.60, 13), deep, rose, 78, 0.52, 0.30, 4.6, 32, (7, 0.13), round_hem=0.5)
    back = [one for one in sheet] + [piping(edge, 0.085, gold)]

    def outside(x, y, z):
        return TRUNK(x, y, np.maximum(z, 4.6 * CM)) - (0.52 + 0.30 * np.clip(5.6 - z / CM, 0, None) ** 1.15) * CM
    for a, z, size in ((180, 3.9, 0.90), (150, 2.9, 0.66), (214, 2.75, 0.72), (178, 1.85, 0.62), (128, 1.75, 0.58), (236, 1.55, 0.56), (118, 3.6, 0.56), (246, 3.7, 0.60)):
        t = math.radians(a)
        back.append(sticker(outside, (4.5 * math.sin(t), 0.15 - 4.5 * math.cos(t), z), star(size * 1.25), gold, 0.10, sink=0.10))
    nodes["salla_pelerin"] = ("govde", np.array((0, 1.30, 5.40)), back)
    # Boyundaki kalın biye ve taşlı toka
    nodes["govde"].append(band(5.42, deep, lift=0.42, cross=(0.24, 0.30)))
    spot = np.array((0.0, -2.42, 5.28))
    nodes["govde"].append(bead(spot, (0.36, 0.22, 0.36), rose, GLOSS, 9))
    a = np.arange(18) * 2 * math.pi / 18
    ring = np.stack([0.40 * np.sin(a), 0 * a, 0.40 * np.cos(a)], axis=1)
    nodes["govde"].append(part(*cat.hoop(spot + (0, -0.02, 0) + ring, ring, cat.oval(0.08, 0.10, 2.0, 6)), COIN, GOLD))

    # Şapkası: geniş kenar, ucu kırılmış yüksek külah
    def brim(a, r, z):
        out = np.clip((r - 1.95) / 1.0, 0, 1)
        long = 0.62 + 0.62 * np.cos(a) ** 2
        return np.minimum(r, 1.95) + np.clip(r - 1.95, 0, None) * long, z + 0.10 * out * np.sin(a * 2 + 0.5)
    head = [lathe([(1.84, -0.10), (1.98, -0.06), (2.45, 0.02), (2.95, -0.10), (3.05, -0.03), (2.95, 0.06), (2.45, 0.20), (1.94, 0.22)], night, CLOTH, 42, bend=brim, closed=(False, False))]
    path = [CROWN.out(q) for q in ((0, 0, 0.0), (0, 0.02, 0.9), (0.02, 0.10, 1.9), (0.20, 0.24, 2.9), (0.72, 0.36, 3.75), (1.45, 0.30, 4.25))]
    smooth = np.array(curve([tuple(q) for q in path], 3))
    radii = np.interp(np.linspace(0, 1, len(smooth)), (0, 0.2, 0.42, 0.62, 0.82, 1.0), (1.96, 1.66, 1.22, 0.84, 0.48, 0.20))
    cone = Blend().chain(list(smooth), list(radii), 0.30)
    head.append(grown(cone, (-2.6, -2.5, 9.4), (4.2, 2.9, 16.0), 0.085, 800, night, CLOTH, rounds=3, hidden=lambda x, y, z: SCALP(x, y, z) - 0.05 * CM))
    head.append(hat_ring(1.86, 0.42, (0.10, 0.24), rose))
    head.append(buckle(Frame(CROWN.out((0, -2.00, 0.44)), CROWN.axes @ spin((1, 0, 0), -14)), 0.36, 0.33, COIN))
    for (x, z), size, turn in (((-0.55, 1.35), 0.72, 0.2), ((0.62, 1.55), 0.50, -0.3), ((0.10, 2.45), 0.56, 0.1)):
        head.append(sticker(cone, CROWN.out((x, -1.5, z)), star(size * 1.2), gold, 0.08, toward=(0, 1, 0), turn=turn))
    for (x, z), size in (((0.2, 1.5), 0.8), ((-0.6, 2.3), 0.5)):
        head.append(sticker(cone, CROWN.out((x, 1.5, z)), star(size * 1.2), gold, 0.08, toward=(0, -1, 0)))
    nodes["bas"] = head
    return nodes


# --- Korsan ---

def korsan():
    red, navy, gold, leather = np.array((0.93, 0.36, 0.38)), np.array((0.24, 0.27, 0.46)), COIN, np.array((0.50, 0.32, 0.22))
    levels = np.linspace(1.45, 5.62, 19)
    made = [drape(levels, [MILK, red], lift=0.32, columns=42, hang=2.5, flare=0.03, paint=lambda r, c: int(r % 4 >= 2)),
            band(1.50, MILK, lift=0.40, cross=(0.10, 0.13), hang=2.5), band(2.45, leather, lift=0.46, cross=(0.13, 0.28))]
    spot, _ = on_skin(TRUNK, [(0, 0, 2.45)], (0, 1, 0), 6.0, 0.64)
    made.append(buckle(Frame(spot[0]), 0.46, 0.38, gold))
    vest, edge = cloak(np.linspace(1.75, 5.55, 12), navy, red, 34, 0.50, 0.03, 2.6, 36, (0, 0.0), round_hem=0.6)
    made += vest + [piping(edge, 0.085, gold, GLOSS)]
    # Boynunda bağlı fular
    made.append(band(5.34, red, lift=0.34, cross=(0.32, 0.34), sides=9, tilt=0.12))
    made += bow(Frame((0.0, -2.48, 5.00), spin((1, 0, 0), -12)), 0.66, red)
    nodes = {"govde": [shaded(one, Blend(TRUNK, SKULL), 0.6, 0.25) for one in made]}
    for tag in SIDES:
        nodes[f"kol_{tag}"] = [sleeve(tag, [MILK, red], rows=10, paint=lambda r, c: int(r % 4 >= 2)), cuff(tag, MILK, wide=0.36)]
        nodes[f"ayak_{tag}"] = boot(tag, leather, leather * 0.72, GLOSS, 1.05, 0.14, 0.04)

    # Şapkası: önü ve arkası kalkık korsan şapkası, ortasında fare amblemi
    def crescent(x, y, z):
        x, y, z = (v / CM for v in CROWN.into(x, y, z))
        half = 2.62
        t = np.clip(np.abs(x) / half, 0, 1.3)
        # Kalkık kenarın tepesi ortada yüksek, uçlarda alçaktır.
        high = 1.95 - 1.45 * t ** 2.1 + 0.25 * np.cos(t * math.pi * 1.0)
        bow_out = 1.72 * np.sqrt(np.clip(1.0 - (t * 0.96) ** 2, 0.02, 1))
        sheet = np.abs(np.abs(y) - (bow_out + 0.16 * np.clip(z, 0, None))) - 0.14
        body = np.maximum(np.maximum(sheet, z - high), -0.55 - z)
        body = np.maximum(body, np.abs(x) - half)
        dome = egg((0, 0, 0.0), (1.80, 1.70, 1.95))(x * CM, y * CM, z * CM) / CM
        return cat.smin(body, np.maximum(dome, -0.45 - z), 0.12) * CM
    head = [grown(crescent, CROWN.at - (3.3, 3.2, 1.6), CROWN.at + (3.3, 3.2, 3.2), 0.075, 1300, navy, CLOTH, rounds=3, hidden=lambda x, y, z: SCALP(x, y, z) - 0.02 * CM)]
    for face in (-1, 1):
        rim = []
        for x in np.linspace(-2.56, 2.56, 25):
            t = abs(x) / 2.62
            high = 1.95 - 1.45 * t ** 2.1 + 0.25 * math.cos(t * math.pi)
            rim.append(CROWN.out((x, face * (1.72 * math.sqrt(max(0.02, 1 - (t * 0.96) ** 2)) + 0.16 * max(high, 0)), high)))
        head.append(cord(rim, 0.13, gold, GLOSS, 7))
    # Amblem: gülümseyen fare başı ve çapraz iki peynir çubuğu
    def plate(x, y, z):
        return crescent(x, y, z)
    front = CROWN.way(np.array([(0, 1.0, 0.0)]))[0]
    badge = CROWN.out((0, -2.4, 0.95))
    for turn in (0.72, -0.72):
        bone = [(-0.92, 0.10), (-0.92, -0.10), (0.92, -0.10), (0.92, 0.10)]
        head.append(sticker(plate, CROWN.out((0, -2.4, 0.78)), np.array(curve(bone + bone[:1], 4))[:-1], MILK, 0.08, CLOTH, toward=front, turn=turn, rows=1))
        for end in (-0.98, 0.98):
            c, s1 = math.cos(turn), math.sin(turn)
            head.append(sticker(plate, CROWN.out((end * c, -2.4, 0.78 + end * s1)), circle(0.17, 10), MILK, 0.11, CLOTH, toward=front, rows=1))
    for side in SIDES.values():
        head.append(sticker(plate, CROWN.out((side * 0.44, -2.4, 1.38)), circle(0.30, 14), MILK, 0.12, CLOTH, toward=front))
    head.append(sticker(plate, badge, circle(0.56, 18), MILK, 0.17, CLOTH, toward=front))
    for side in SIDES.values():
        head.append(sticker(plate, CROWN.out((side * 0.20, -2.4, 1.00)), [(x * 0.75, y) for x, y in circle(0.115, 10)], navy * 0.7, 0.20, GLOSS, toward=front, rows=1))
    head.append(sticker(plate, CROWN.out((0, -2.4, 0.78)), circle(0.07, 8), BLUSH, 0.21, GLOSS, toward=front, rows=1))
    nodes["bas"] = head
    # Sol kulağında altın halka
    ear = EARS["sol"].frame
    a = np.arange(22) * 2 * math.pi / 22
    at = np.array((1.62, 0.02, 0.62))
    ring = np.stack([0 * a, 0.40 * np.sin(a), 0.40 * np.cos(a)], axis=1)
    nodes["kulak_sol"] = [part(*cat.hoop(ear.out(at + ring), ear.way(ring), cat.oval(0.085, 0.085, 2.0, 6)), COIN, GOLD)]
    return nodes


# --- Süper Fare ---

def super_fare():
    blue, red, gold = np.array((0.36, 0.58, 0.95)), np.array((0.96, 0.36, 0.40)), YOLK

    def suit(x, y, z):
        return TRUNK(x, y, z) - 0.34 * CM
    levels = [0.50, 0.70, 1.0, 1.5, 2.2, 2.8, 3.4, 4.0, 4.6, 5.1, 5.45, 5.7]
    made = [drape(levels, blue, lift=0.34, columns=40, hang=None), band(2.35, gold, GLOSS, lift=0.38, cross=(0.13, 0.25))]
    made.append(sticker(suit, (0, -2.6, 2.35), circle(0.48, 18), gold, 0.34, GLOSS, sink=0.0))
    made.append(sticker(suit, (0, -2.6, 2.35), star(0.66), red, 0.42, GLOSS, sink=0.0))
    shield = [(-0.95, 0.62), (-0.55, 0.78), (0.55, 0.78), (0.95, 0.62), (0.78, -0.05), (0.0, -0.95), (-0.78, -0.05)][::-1]
    shield = np.array(curve(shield + shield[:1], 4))[:-1]
    made.append(sticker(suit, (0, -2.6, 4.05), shield, red, 0.12))
    made.append(sticker(suit, (0, -2.6, 4.05), shield * 0.80, gold, 0.17))
    made.append(sticker(suit, (0, -2.6, 4.08), star(0.98), red, 0.24, GLOSS))
    nodes = {"govde": [shaded(one, Blend(TRUNK, SKULL), 0.6, 0.25) for one in made]}
    nodes["govde"].append(band(5.40, red, lift=0.34, cross=(0.28, 0.32), sides=9))
    for tag in SIDES:
        nodes[f"kol_{tag}"] = [sleeve(tag, blue, wide=0.22)] + mitten(tag, red, CLOTH) + [cuff(tag, gold, GLOSS, 2.0, 0.30, (0.12, 0.13))]
        nodes[f"ayak_{tag}"] = boot(tag, red, None, CLOTH, 1.20, 0.15, 0.06)
    sheet, edge = cloak(np.linspace(0.75, 5.55, 13), red, red * (0.80, 0.72, 0.74), 84, 0.46, 0.36, 4.6, 32, (7, 0.16), round_hem=0.7)
    back = list(sheet) + [piping(edge, 0.085, red * 0.92)]

    def outside(x, y, z):
        return TRUNK(x, y, np.maximum(z, 4.6 * CM)) - (0.46 + 0.36 * np.clip(5.6 - z / CM, 0, None) ** 1.15) * CM
    back.append(sticker(outside, (0, 4.6, 3.1), star(2.1), gold, 0.16, sink=0.16))
    nodes["salla_pelerin"] = ("govde", np.array((0, 1.30, 5.40)), back)

    # Maske: gözler içinden bakar, burnun üstünde incelir, başın arkasında bağlanır.
    eyes = [fare.EYES[tag] for tag in SIDES]

    def mask(x, y, z):
        px, py, pz = np.abs(x / CM), y / CM, z / CM
        side = smoothstep(-1.4, 0.6, py)
        low = 8.42 - 0.80 * smoothstep(0.30, 1.15, px) + 0.85 * side
        high = 9.60 + 0.42 * smoothstep(0.25, 1.50, px) - 0.55 * side
        sheet = np.abs(SKULL(x, y, z) / CM - 0.29) - 0.075
        total = smax(smax(sheet, low - pz, 0.07), pz - high, 0.07)
        hole = np.min([one.shell(np.stack([x, y, z], axis=-1) / CM) for one in eyes], axis=0)
        return smax(total, np.where(py < 0, 0.14 - hole, -1.0), 0.05) * CM
    nodes["bas"] = [grown(mask, (-4.4, -4.0, 7.0), (4.4, 3.9, 10.6), 0.075, 1700, red, CLOTH, rounds=3)]
    knot, _ = on_skin(SKULL, [(0.2, 0, 9.0)], (0, -1, 0), 6.0, 0.42)
    nodes["bas"] += bow(Frame(knot[0], spin((0, 0, 1), 180) @ spin((1, 0, 0), 12)), 1.05, red, red * 0.92)
    return nodes


# --- Kurbağa ---

def kurbaga():
    green, pale, dark = np.array((0.56, 0.83, 0.47)), np.array((0.95, 0.97, 0.78)), np.array((0.40, 0.68, 0.36))
    levels = np.linspace(0.66, 5.60, 14)
    lift = (0.30 + 0.26 * np.sin(np.clip((levels - 0.4) / 5.0, 0, 1) * math.pi) ** 0.8)[:, None]

    def field(x, y, z):
        k = np.sin(np.clip((z / CM - 0.4) / 5.0, 0, 1) * math.pi) ** 0.8
        return TRUNK(x, y, z) - (0.30 + 0.26 * k) * CM
    made = [drape(levels, green, CLOTH, lift, 40, None)]
    belly = [(1.38 * math.cos(t), 1.62 * math.sin(t)) for t in (2 * math.pi * k / 30 for k in range(30))]
    made.append(sticker(field, (0, -3.0, 2.75), belly, pale, 0.12, CLOTH, rows=4, sink=0.05))
    for z in (4.72,):
        made += button(field, (0, -3.0, z), 0.22, YOLK)
    nodes = {"govde": [shaded(one, Blend(TRUNK, SKULL), 0.6, 0.25) for one in made]}
    for tag, side in SIDES.items():
        nodes[f"kol_{tag}"] = [sleeve(tag, green, wide=0.28), cuff(tag, dark)]
        foot = boot(tag, green, None, CLOTH, 0.85, 0.16, 0.06)
        turn = spin((0, 0, 1), side * 10)
        for spread in (-0.62, 0.0, 0.62):
            foot.append(bead(np.array((side * 1.36, -1.45, 0.34)) + turn @ np.array((spread, -1.46 + 0.16 * abs(spread), 0)), (0.33, 0.40, 0.30), green * 1.04, CLOTH, 7))
        nodes[f"ayak_{tag}"] = foot

    # Başlık: yüzü açık bırakır, kulaklar içinden çıkar; tepesinde iki patlak göz
    line = lambda y: 9.95 - 1.55 * smoothstep(-1.6, 1.6, y) - 1.9 * smoothstep(0.6, 2.6, y)  # noqa: E731
    shell, cover = hood(line, 0.36, 1000, green)
    spots, ways = hood_edge(line, 0.38)
    head = [cover, part(*cat.hoop(spots, ways, cat.oval(0.13, 0.19, 2.2, 7)), dark, CLOTH)]
    for side in SIDES.values():
        at = np.array((side * 1.28, -0.95, 11.95))
        head.append(bead(at, (0.98, 0.92, 0.95), green, CLOTH, 12))
        look = Frame(at + (side * 0.06, -0.50, 0.10), spin((0, 0, 1), side * 8) @ spin((1, 0, 0), -8))
        head.append(bead((0, 0, 0), (0.70, 0.56, 0.70), (1.0, 0.995, 0.98), GLOSS, 11, frame=look))
        head.append(bead((side * -0.04, -0.36, -0.02), (0.42, 0.26, 0.46), np.array((0.13, 0.09, 0.11)), GLOSS, 9, frame=look))
        head.append(bead((-0.14, -0.60, 0.17), (0.12, 0.06, 0.13), (1, 1, 1), GLOSS, 6, frame=look))
    smile = [(x, -2.6, 10.55 - 0.20 * (1 - (x / 0.62) ** 2)) for x in np.linspace(-0.62, 0.62, 9)]
    mouth, _ = on_skin(shell, smile, (0, 1, 0), 3.0, 0.02)
    head.append(cord(mouth, 0.075, np.array((0.25, 0.42, 0.25)), CLOTH, 5))
    for side in SIDES.values():
        head.append(sticker(shell, (side * 1.30, -2.6, 10.45), [(x * 1.3, y) for x, y in circle(0.24, 12)], BLUSH, 0.05, CLOTH, toward=(0, 1, 0)))
    nodes["bas"] = head
    return nodes


# --- Dolabının sahnesi ---

def big_button(frame, size, color):
    """İri dikiş düğmesi: kenarı kalın, dört delikli."""
    color = np.asarray(color, float)
    rows = [(0.55, -0.20), (0.90, -0.19), (1.0, -0.08), (1.0, 0.09), (0.93, 0.20), (0.80, 0.21), (0.70, 0.11), (0.62, 0.07), (0.10, 0.06)]
    made = [lathe([(r * size, z * size) for r, z in rows], color, GLOSS, 30, frame=frame, closed=(True, True))]
    for x in (-0.20, 0.20):
        for y in (-0.20, 0.20):
            hole = pillow([(a * size, b * size) for a, b in circle(0.105, 10)], 0.03 * size, Frame(frame.out((x * size, y * size, 0.055 * size)), frame.axes @ spin((1, 0, 0), -90)), color * 0.62, CLOTH, 2)
            made.append(hole)
    return made


def sahne():
    """Önizlemede Fındık'ın üstünde durduğu makara (onunla döner), altındaki pamuk bulutu, çilek iğnelik ve düğmeler."""
    wood, edge, pink, rose = np.array((0.93, 0.64, 0.38)), np.array((1.00, 0.93, 0.84)), np.array((1.00, 0.50, 0.66)), np.array((0.95, 0.34, 0.53))
    stand = Frame((0.0, 0.3, 0.0))
    # Üst ve alt tabla: vernikli tahta, kenarına yakın krem bir halka
    top = [(4.2, -1.05), (5.35, -1.02), (5.72, -0.80), (5.82, -0.52), (5.70, -0.22), (5.36, -0.04), (4.98, 0.0), (4.62, 0.0), (2.2, 0.0), (0.2, 0.0)]
    low = [(4.2, -2.95), (5.55, -2.96), (5.98, -3.14), (6.10, -3.46), (5.98, -3.78), (5.55, -3.95), (4.2, -4.0)][::-1]
    spool = [lathe(top, [wood, edge], GLOSS, 48, frame=stand, labels=[[1 if r == 6 else 0] * 48 for r in range(len(top) - 1)]),
             lathe(low, wood, GLOSS, 48, frame=stand, closed=(False, False))]
    # Sarılı ip: her sarım bir boğum, iki ton pembe
    coils, steps = 6, 4
    rows = [(4.50 + 0.24 * math.sin(math.pi * ((k % steps) / steps)), -3.0 + 2.0 * k / (coils * steps)) for k in range(coils * steps + 1)]
    spool.append(lathe(rows, [pink, rose], CLOTH, 40, frame=stand, closed=(False, False), labels=[[(r // steps) % 2] * 40 for r in range(len(rows) - 1)],
                       bend=lambda a, r, z: (r, z + 0.07 * np.sin(a * 2 + z * 4))))
    nodes = {"makara": (None, (0, 0, 0), None, spool)}

    # Pamuk bulutu: önü ve yanları görünür
    puffs, dice = Blend(), np.random.default_rng(4)
    for k in range(15):
        a = math.radians(-118 + 236 * k / 14)
        r = 6.9 + 0.7 * (k % 2)
        size = 1.55 + 0.55 * dice.random() + (0.35 if k % 3 == 0 else 0.0)
        puffs.add(egg((r * math.sin(a), 0.3 - r * 0.80 * math.cos(a), -5.15 + 0.25 * (k % 2)), (size * 1.12, size, size * 0.86)), 0.55)
    around_it = [grown(puffs, (-11.5, -9.6, -7.6), (11.5, 5.5, -2.4), 0.24, 1700, np.array((1.0, 0.965, 0.985)), CLOTH, rounds=4)]

    # Çilek iğnelik: yaprakları, çekirdekleri, renkli başlı üç iğnesi
    at = np.array((-6.7, -4.0, -2.75))
    berry = egg(at, (1.78, 1.62, 1.66), spin((0, 1, 0), 14))
    around_it.append(grown(berry, at - 2.2, at + 2.2, 0.16, 420, np.array((0.94, 0.20, 0.28)), CLOTH, rounds=3))
    for x, z in ((-0.95, 0.30), (0.0, 0.42), (0.95, 0.20), (-0.50, -0.45), (0.50, -0.50), (-1.30, -0.50), (1.30, -0.55)):
        around_it.append(sticker(berry, at + (x, -3.0, z), [(a * 0.62, b) for a, b in circle(0.17, 8)], YOLK, 0.07, GLOSS, toward=(0, 1, 0), rows=1))
    for k in range(6):
        a = 2 * math.pi * k / 6 + 0.3
        ray = unit(np.array((0.62 * math.sin(a) + 0.22, -0.62 * math.cos(a), 0.86)))
        around_it.append(sticker(berry, at + ray * 2.4, leaf_line(0.95, 0.72), LEAF if k % 2 else mix(LEAF, LEAF_PALE, 0.4), 0.14, CLOTH, toward=-ray, sink=0.06))
    for x, y, tilt, color in ((-0.55, -0.35, -24, (1.0, 0.69, 0.18)), (0.30, -0.60, 6, (0.30, 0.66, 1.0)), (0.95, 0.05, 32, (0.28, 0.80, 0.62))):
        pin = Frame(at + (x, y, 1.15), spin((0, 1, 0), tilt))
        around_it.append(cord([pin.out((0, 0, 0)), pin.out((0, 0, 1.75))], 0.055, np.array((0.84, 0.85, 0.90)), GOLD, 5))
        around_it.append(bead((0, 0, 1.95), (0.27, 0.27, 0.27), color, GLOSS, 8, frame=pin))

    # Düğmeler: ikisi üst üste, biri yaslanmış; yanlarında ipin ucu kıvrılır
    around_it += big_button(Frame((6.75, -4.15, -3.70), spin((1, 0, 0), 12)), 1.75, (0.62, 0.48, 0.98))
    around_it += big_button(Frame((6.45, -4.05, -3.02), spin((1, 0, 0), 16) @ spin((0, 1, 0), -8)), 1.38, (0.28, 0.80, 0.62))
    around_it += big_button(Frame((4.55, -6.35, -3.45), spin((1, 0, 0), 62) @ spin((0, 1, 0), 0)), 1.05, (1.00, 0.69, 0.18))
    thread = [(-2.9, -4.05, -2.3), (-3.3, -5.1, -2.9), (-3.2, -6.3, -3.45), (-2.2, -6.9, -3.60), (-1.0, -6.7, -3.55), (-0.2, -7.2, -3.60), (0.9, -7.5, -3.65), (1.9, -7.0, -3.6)]
    around_it.append(cord(curve(thread, 5), 0.13, rose, CLOTH, 6))
    nodes["cevre"] = (None, (0, 0, 0), None, [shaded(one, Blend(puffs, egg((0, 0.3, -2.0), (5.6, 5.6, 2.2))), 1.2, 0.20) if k else one for k, one in enumerate(around_it)])
    return nodes


OUTFITS = {"postaci": postaci, "pijama": pijama, "ari": ari, "asci": asci, "yagmur": yagmur, "cilek": cilek, "dedektif": dedektif,
           "kis": kis, "sihirbaz": sihirbaz, "korsan": korsan, "super": super_fare, "kurbaga": kurbaga}


def write(name, folder):
    """Düğümlerin eklemleri ve eksenleri gövdeninkilerdir; baş boynun dibinden, kollar omuzdan döner."""
    joints = {"govde": ((0, 0, 0), None), "bas": ((0, 0.10, 6.35), None), "kuyruk": (fare.TAIL[0], None)}
    for tag in SIDES:
        joints[f"kol_{tag}"], joints[f"ayak_{tag}"] = (SHOULDER[tag], None), (ANKLE[tag], None)
        joints[f"kulak_{tag}"] = (EARS[tag].frame.at, EARS[tag].frame.axes)
    if name == "sahne":
        assemble(sahne())
        write_glb(folder / "sahne.glb", True)
        return
    nodes = {}
    for node, made in OUTFITS[name]().items():
        # Sallanan parçanın eklemi kendinindir: (üstünde durduğu düğüm, eklemi, parçalar)
        nodes[node] = (made[0], made[1], None, made[2]) if isinstance(made, tuple) else (None, *joints[node], made)
    assemble(nodes)
    write_glb(folder / f"{name}.glb", True)


def main():
    arguments = sys.argv[sys.argv.index("--") + 1:]
    folder = Path(arguments[0]).resolve()
    folder.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for name in arguments[1:] or [*OUTFITS, "sahne"]:
        write(name, folder)
        print("YAZILDI", folder / f"{name}.glb")


if __name__ == "__main__":
    main()
