"""Kedinin kawaii gözlükleri, sırt ve kuyruk parçaları. Araçlar cat_wear.py, üretim make_cat_costumes.py içindedir."""

import math

import numpy as np

import kawaii
import make_cat_body as cat
from cat_wear import (HERE, PALETTE, Cone, Place, Wear, bead, bell, bone_weights, caps, even, facing, flower, flower_line, gradient, heart_line, hit, hoop,
                      laid, leaf, loop_bow, mix, oval, path_of, press, puffy, ribbon, smile, smin, smoothstep, spun, star_line, strawberry, unit)
from make_cat_body import EYES, SIDES, TAIL_START, TAIL_WAY, at_point, joint


# --- Gözlükler ---

def closed(points, count):
    """Kapalı hattı eşit aralıklı noktalara böler."""
    points = np.column_stack([np.asarray(points, float)[:, :2], np.zeros(len(points))])
    return even(np.concatenate([points, points[:1]]), count + 1)[:count, :2]


def spectacles(outline, frame, glass, thick=0.0021, deep=1.25, height=0.0, ahead=0.0286, sides=7, temple=True, plush=0.0):
    """Tombul çerçeveli gözlük. outline camın (x dışa, y yukarı) köşeleridir. Döner: (kostüm, sağın ve solun süs yerleri)."""
    wear, places, corners, inner = Wear(), {}, {}, {}
    for tag, side in SIDES.items():
        eye = EYES[tag]
        front = unit(mix(eye.front, np.array((0, 1.0, 0)), 0.30))
        out = unit(np.cross(front, (0, 0, 1))) * side
        up = unit(np.cross(out, front) * side)
        front = unit(front - up * 0.06)
        up = unit(up - front * (up @ front))
        middle = eye.center + front * ahead + up * height
        rim = middle + outline[:, :1] * out + outline[:, 1:] * up
        outs = unit(outline[:, :1] * out + outline[:, 1:] * up)
        wear.paint(hoop(rim, outs, oval(thick, thick * deep, 2.4, sides)), frame, plush=plush)
        fan = np.concatenate([rim, [middle + front * 0.0016]])
        count = len(rim)
        faces = np.array([(i, (i + 1) % count, count) for i in range(count)])
        if np.cross(fan[faces[0, 1]] - fan[faces[0, 0]], fan[faces[0, 2]] - fan[faces[0, 0]]) @ front < 0:
            faces = faces[:, ::-1]
        # Camın normali kenarlara açılır, ışığı bombeli yansıtır.
        normals = unit(front + np.concatenate([(rim - middle) * 9.0, [[0, 0, 0]]]))
        wear.paint((fan, faces, normals), glass, material=glass)
        # Yerel x bakana göre sağa, y yukarı, z öne; dışa giden yön side ile çarpılır (out = -side * x).
        places[side] = Place(middle, np.stack([np.cross(up, front), up, front], axis=1))
        corners[side] = rim[(outline[:, 0] + outline[:, 1] * 0.3).argmax()]
        inner[side] = rim[(-outline[:, 0] + outline[:, 1] * 0.5).argmax()]
        if temple:
            ear = joint(f"ear_{tag}")
            path = path_of([corners[side], corners[side] - front * 0.005 + out * 0.0014, (side * 0.0685, 0.212, corners[side][2] + 0.004),
                            (side * 0.0675, 0.190, ear[2] - 0.022), (side * 0.0600, 0.168, ear[2] - 0.024)], 4)
            wear.paint(ribbon(path, thick * 0.80, thick * 0.80, (0, 0, 1), 6), frame, plush=plush)
    high = max(inner[1][2], inner[-1][2]) + 0.0016
    bridge = path_of([inner[-1], (0, max(inner[1][1], inner[-1][1]) + 0.0016, high), inner[1]], 5)
    wear.paint(ribbon(bridge, thick * 0.95, thick * 0.95, (0, 0, 1), 6), frame, plush=plush)
    return wear, places


def heart_shades():
    """Tombul kalp gözlük: süt beyazı kalın çerçeve, şeker pembesi cam, köşelerinde minik fiyonklar."""
    wear, places = spectacles(closed(heart_line(0.0268, 60), 44) + (0, 0.0012), "sut", "cam_seker", 0.0030, 1.2)
    for side, place in places.items():
        seat = Place(place.out((-side * 0.0215, 0.0190, 0.0022)), spun(place.axes, side * 16))
        loop_bow(wear, seat, 0.0098, "cilek", count=240, deep=0.36)
    return wear.done()


def star_shades():
    """Yıldız gözlük: tombul altın sarısı yıldızlar, bal rengi cam, üstünde sim."""
    line = closed(kawaii.yildiz_cizgisi(0.0610, 0.70, adim=4), 50)
    wear, places = spectacles(line + (0.0004, -0.0006), "isilti", "cam_bal", 0.0029, 1.2)
    for part in wear.parts["boya"]:
        part["touch"][:, 3] = 0.8
    for side, place in places.items():
        wear.paint(puffy(star_line(0.0052, steps=1), 0.0022, 0.0004, 2, 0.45), "sut", None, Place(place.out((-side * 0.0262, 0.0128, 0.0030)), spun(place.axes, side * 14)))
    return wear.done()


def flower_shades():
    """Çiçek gözlük: papatya çerçeve, köşesinde yeşil yaprak; ortadaki köprü sarı."""
    wear, places = spectacles(closed(flower_line(0.0288, 6, 90), 54), "sut", "cam_bal", 0.0028, 1.2)
    for side, place in places.items():
        for turn, size in ((62, 0.0125), (22, 0.0105)):
            a = math.radians(turn)
            leaf(wear, (-side * 0.0258, 0.0118, -0.0012), (-side * math.cos(a), math.sin(a), 0.0), (0, 0, 1.0), size, "yaprak_acik", None, place, 0.1, 0.40)
        for k in range(6):
            a = math.radians(60 * k + 30)
            wear.paint(bead((0.0247 * math.sin(a), 0.0247 * math.cos(a), 0.0030), (0.0017, 0.0017, 0.0010), 3, 6), "limonata", None, place)
    return wear.done()


def cat_eye_shades():
    """Kedi gözü gözlük: köşeleri kalkık lila çerçevenin üstünde minik kedi kulakları ve üç inci."""
    turn = np.arange(80) * 2 * math.pi / 80
    c, s = np.cos(turn), np.sin(turn)
    size = (np.abs(c) ** 2.7 + np.abs(s) ** 2.7) ** (-1 / 2.7)
    x, y = c * size, s * size
    line = np.stack([0.0242 * x * (1.0 + 0.08 * y), 0.0178 * y + 0.0095 * np.clip(x, 0, 1) ** 2.4 * np.clip(y + 0.35, 0, 1.35)], axis=1)
    line[:, 0] += 0.0040 * np.clip(x, 0, 1) ** 3 * np.clip(y, 0, 1)
    wear, places = spectacles(closed(line, 44), "lavanta", "cam_lila", 0.0027, 1.3)
    for part in wear.parts["boya"]:
        part["touch"][:, 3] = 0.7
    for side, place in places.items():
        for x, tilt in ((0.0075, -6), (-0.0085, 10)):
            ear = np.array(kawaii.yuvarla([(-0.0048, 0.0), (0.0048, 0.0), (0.0012, 0.0092)], 0.32, 2)) * (-side, 1)
            wear.paint(puffy(ear, 0.0022, 0.0018, 2, 0.45), "lavanta", None, Place(place.out((-side * x, 0.0172 + 0.0016 * (x > 0), 0.0)), spun(place.axes, side * tilt)))
        for k, size in enumerate((0.0019, 0.0024, 0.0019)):
            wear.paint(bead((-side * (0.0252 + 0.0014 * k), 0.0098 + 0.0050 * k, 0.0034), size, 4, 7), "inci_beyaz", None, place)
    return wear.done()


def pink_rounds():
    """Yuvarlak pembe gözlük: kocaman, kalın, parlak çerçeve; camında kalp biçimli ışık."""
    turn = np.arange(40) * 2 * math.pi / 40
    wear, places = spectacles(np.stack([0.0262 * np.cos(turn), 0.0262 * np.sin(turn)], axis=1), "seker", "cam_acik", 0.0034, 1.15)
    for side, place in places.items():
        wear.paint(puffy(heart_line(0.0042, 16), 0.0008, 0.0, 1, 0.4), "sut", None, Place(place.out((0.0125, 0.0128, 0.0022)), spun(place.axes, -24)), glow=0.25)
        wear.paint(bead((0.0172, 0.0056, 0.0018), (0.0013, 0.0013, 0.0004), 3, 7), "sut", None, place, glow=0.25)
        wear.paint(puffy(heart_line(0.0046, 16), 0.0020, 0.0, 2, 0.5), "cilek", None, Place(place.out((-side * 0.0262, 0.0, 0.0034)), place.axes))
    return wear.done()


def pixel_shades():
    """Piksel gözlük: basamak basamak koyu erik camlar, üstünde beyaz ve pembe ışık pikselleri."""
    wear = Wear()
    unit_, dark = 0.0062, ((0.20, 0.15, 0.27), 0.22, 0.0)
    rows, wide = ((0, 9), (0, 9), (0, 9), (0, 9), (1, 8), (2, 7), (3, 6)), 4.5
    inner = {}
    for tag, side in SIDES.items():
        eye = EYES[tag]
        front = unit(mix(eye.front, np.array((0, 1.0, 0)), 0.55))
        out = unit(np.cross(front, (0, 0, 1))) * side
        up = unit(np.cross(out, front) * side)
        place = Place(eye.center + front * 0.0296, np.stack([np.cross(up, front), up, front], axis=1))
        # Basamaklı dış hat: sıraların uçları tek çizgide toplanır.
        right, left = [], []
        for k, (low, high) in enumerate(rows):
            top, bottom = (3.5 - k) * unit_, (2.5 - k) * unit_
            right += [((high - wide) * unit_, top), ((high - wide) * unit_, bottom)]
            left += [((low - wide) * unit_, top), ((low - wide) * unit_, bottom)]
        line = np.array(right + left[::-1]) * (-side, 1)
        wear.paint(slab(line, 0.0052), dark, None, place)
        for x, y, tone in ((-3, 2, "sut"), (-2, 2, "sut"), (-1, 1, "sut"), (0, 0, "sut"), (0, 2, "seker"), (1, 1, "seker"), (2, 0, "seker"), (-3, 0, "seker")):
            wear.paint(slab(np.array([(0, 0), (1, 0), (1, 1), (0, 1)]) * unit_ * 0.999 + ((x - 0.5) * unit_, (y - 0.5) * unit_), 0.0010), tone, None,
                       Place(place.out((0, 0, 0.0026)), place.axes), glow=0.06)
        ear = joint(f"ear_{tag}")
        corner = place.out((-side * 4.4 * unit_, 2.6 * unit_, 0.0))
        inner[side] = place.out((side * 4.3 * unit_, 3.0 * unit_, 0.0))
        path = path_of([corner, corner - front * 0.006 + out * 0.0014, (side * 0.0685, 0.210, corner[2] + 0.002), (side * 0.0675, 0.190, ear[2] - 0.022), (side * 0.0600, 0.168, ear[2] - 0.024)], 4)
        wear.paint(ribbon(path, 0.0026, 0.0017, (0, 0, 1), 6, 4.0), dark)
    middle = (inner[1] + inner[-1]) / 2 + (0, 0.0006, 0)
    half = np.linalg.norm(inner[1] - inner[-1]) / 2 + 0.0012
    wear.paint(slab(np.array([(-half, -0.0031), (half, -0.0031), (half, 0.0031), (-half, 0.0031)]), 0.0046), dark, None, Place(middle, facing((0, 1.0, 0))))
    return wear.done()


def slab(outline, thick):
    """Keskin kenarlı levha: dış hattın içi basamaklı olabilir, yüzü sıra sıra dörtgenlerle kapanır."""
    outline = np.asarray(outline, float)
    area = (outline[:, 0] * np.roll(outline[:, 1], -1) - np.roll(outline[:, 0], -1) * outline[:, 1]).sum()
    if area < 0:
        outline = outline[::-1]
    ys = np.unique(np.round(outline[:, 1], 6))
    verts, faces, normals = [], [], []

    def quad(points, normal):
        start = len(verts)
        verts.extend(points)
        normals.extend([normal] * 4)
        faces.extend([(start, start + 1, start + 2), (start, start + 2, start + 3)])
    for low, high in zip(ys[:-1], ys[1:]):
        middle, cross = (low + high) / 2, []
        for a, b in zip(outline, np.roll(outline, -1, axis=0)):
            if (a[1] - middle) * (b[1] - middle) < 0:
                cross.append(a[0] + (b[0] - a[0]) * (middle - a[1]) / (b[1] - a[1]))
        for left, right in zip(sorted(cross)[::2], sorted(cross)[1::2]):
            quad([(left, low, thick / 2), (right, low, thick / 2), (right, high, thick / 2), (left, high, thick / 2)], (0, 0, 1.0))
            quad([(right, low, -thick / 2), (left, low, -thick / 2), (left, high, -thick / 2), (right, high, -thick / 2)], (0, 0, -1.0))
    for a, b in zip(outline, np.roll(outline, -1, axis=0)):
        way = unit(np.array((b[1] - a[1], a[0] - b[0], 0.0)))
        quad([(*a, -thick / 2), (*b, -thick / 2), (*b, thick / 2), (*a, thick / 2)], way)
    return np.array(verts, float), np.array(faces), np.array(normals, float)


# --- Sırt ---

def top(y, lift=0.0):
    """Sırtın tepesinde tüyün üstündeki nokta."""
    return hit(cat.body, (0, y, 0.150), (0, 0, 1.0), 0.13) + (0, 0, 0.0070 + lift)


def belt(wear, center, way, color, lift=0.0062, wide=0.0056, thick=0.0016, count=36, sides=6):
    """Bedeni saran gergin kayış: çukurların üstünden düz geçer. center düzlemin noktası, way düzlemin yönü."""
    way = unit(way)
    right = unit(np.cross((0, 0, 1.0), way)) if abs(way[2]) < 0.99 else np.array((1.0, 0, 0))
    up = np.cross(way, right)
    turn = np.arange(count) * 2 * math.pi / count
    outs = np.outer(np.sin(turn), right) + np.outer(np.cos(turn), up)
    far = np.full(count, 0.13)
    for _ in range(90):
        far -= np.clip(cat.body(*(np.asarray(center) + outs * far[:, None]).T) - lift, -0.004, 0.004) * 0.7
    # Dışbükey örtü: her yöndeki uzaklık, komşu iki noktayı birleştiren doğrudan içeride kalamaz.
    for _ in range(60):
        before, after = np.roll(far, 1), np.roll(far, -1)
        far = np.maximum(far, before * after * math.sin(2 * math.tau / count) / ((before + after) * math.sin(math.tau / count)))
    path = np.asarray(center) + outs * far[:, None]
    wear.paint(hoop(path, outs, oval(thick, wide, 3.0, sides)), color, np.repeat(bone_weights(path), sides, axis=0))
    return path


BACK = at_point((0, -0.012, 0.226))
"""Sırttaki parçalar kürek kemiklerinin arasıyla birlikte, eğilip bükülmeden gider."""


def wing_seat(side, y=-0.010, lean=20, sweep=16):
    """Kanadın kökü: yerel x kedinin sağına, y yukarı ve geriye, z geriye bakar."""
    a, b = math.radians(lean), math.radians(sweep)
    up = np.array((0, -math.sin(a), math.cos(a)))
    right = np.array((math.cos(b), -math.sin(b) * side, 0))
    right = unit(right - up * (right @ up))
    return Place(top(y) + (side * 0.0070, 0, 0.0020), np.stack([right, up, np.cross(right, up)], axis=1))


def knot_bow(wear, color="seker", y=-0.012, size=0.0190):
    """Kanatların kökünü örten saten fiyonk."""
    seat = Place(top(y, 0.0040), facing((0, -0.50, 0.87), (0, 0.87, 0.50)))
    loop_bow(wear, seat, size, color, BACK, tails=size * 1.35, count=380)


def angel_wings():
    """Melek kanadı: kalın yumuşak üst kenardan üç kat tombul tüy sarkar; en alttakilerin ucu pembe, kökünde fiyonk."""
    wear, size = Wear(), 0.112
    for side in (-1, 1):
        seat = wing_seat(side, lean=14, sweep=12)
        edge = even(path_of([(0, 0.02, 0), (0.16, 0.34, 0), (0.44, 0.52, 0), (0.74, 0.44, 0), (0.92, 0.26, 0)], 5), 21) * size * (side, 1, 1)
        # Her kat: tüy sayısı, üst kenarda ilk ve son yer, ilk ve son açı, boylar, en, derinlik, renk
        for count, start, end, first, last, low, high, wide, deep, color in (
                (6, 0.26, 0.94, -98, -26, 0.50, 0.36, 0.112, 0.000, "pudra"), (5, 0.22, 0.88, -96, -30, 0.36, 0.27, 0.104, 0.007, "sut"), (4, 0.24, 0.80, -94, -40, 0.23, 0.18, 0.094, 0.014, "sut")):
            for i in range(count):
                share = i / (count - 1)
                root = edge[int(round((start + (end - start) * share) * 20))]
                a, long = math.radians(first + (last - first) * share), size * (low + (high - low) * share)
                t = 1.0 - (1.0 - np.linspace(0, 1, 7)) ** 1.5
                bend = np.stack([side * math.cos(a) * long * t, math.sin(a) * long * t + long * 0.10 * t * t * math.cos(a), deep + size * 0.030 * np.sin(math.pi * t) - 0.0012 * (i % 2)], axis=1)
                shape = np.sqrt(np.clip(1 - (np.maximum(t - 0.55, 0) / 0.455) ** 2, 0.004, 1)) * mix(0.62, 1.0, smoothstep(0, 0.5, t))
                wear.paint(ribbon(root + bend, size * wide * shape, size * 0.046 * (0.4 + 0.6 * shape), (math.sin(a), -side * math.cos(a), 0), 6), color, BACK, seat, plush=0.5,
                           tint=None if color == "sut" else lambda v, root=root, long=long: mix(np.asarray(PALETTE["sut"][0]), np.array((1.0, 0.70, 0.82)), smoothstep(0.35, 0.95, np.linalg.norm(v[:, :2] - root[:2], axis=1) / long)[:, None]))
        thick = caps(11, 0.30, 0.40)
        wear.paint(ribbon(edge[::2] + (0, 0, 0.0080), size * 0.074 * thick, size * 0.082 * thick, (0, 0, 1), 8), "pelus_beyaz", BACK, seat)
    knot_bow(wear, "seker")
    return wear.done()


def wing_panel(wear, seat, side, points, tint, rim, dots, thick=0.0010, count=30):
    """Zar kanat: kenarı renkli, üstünde benekler."""
    line = closed(np.array(kawaii.yuvarla([(x * side, y) for x, y in points], 0.42, 5)), count)
    root = np.array(points[0]) * (side, 1)
    wear.paint(puffy(line, thick, thick, 1, 0.55, root * 0.4 + line.mean(axis=0) * 0.6), "sut", BACK, seat, material="zar", tint=tint)
    ring = np.column_stack([line, np.zeros(len(line))])
    outs = np.column_stack([unit(line - line.mean(axis=0)), np.zeros(len(line))])
    wear.paint(hoop(ring, outs, oval(0.0015, 0.0015, 2, 5)), rim, BACK, seat)
    for x, y, size, tone in dots:
        for face in (-1, 1):
            wear.paint(bead((x * side, y, face * thick * 0.9), (size, size, 0.0009), 3, 9), tone, BACK, seat)


def fairy_wings():
    """Peri kanadı: pembeden laciverde dönen iki çift zar kanat, kenarları şeker, üstünde inci benekler."""
    wear = Wear()

    def tint(v):
        t = np.clip(np.hypot(v[:, 0], v[:, 1]) / 0.105, 0, 1)[:, None]
        return mix(np.array((1.00, 0.55, 0.82)), np.array((0.46, 0.76, 1.00)), smoothstep(0.15, 0.95, t))
    for side in (-1, 1):
        seat = wing_seat(side, lean=22)
        wing_panel(wear, seat, side, [(0.0, 0.004), (0.020, 0.052), (0.062, 0.094), (0.100, 0.082), (0.098, 0.040), (0.052, 0.010)], tint, "seker",
                   [(0.078, 0.066, 0.0085, "sut"), (0.057, 0.066, 0.0055, "limonata"), (0.080, 0.044, 0.0050, "limonata")])
        low = Place(seat.out((0, 0, 0.0040)), seat.axes)
        wing_panel(wear, low, side, [(0.0, 0.004), (0.044, 0.004), (0.076, -0.012), (0.068, -0.040), (0.038, -0.038), (0.012, -0.012)], tint, "lavanta",
                   [(0.055, -0.016, 0.0070, "sut"), (0.038, -0.020, 0.0042, "limonata")], count=24)
    knot_bow(wear, "lavanta", size=0.0165)
    return wear.done()


def bat_wings():
    """Yarasa kanadı: üç parmaklı yumuşak erik kanatlar, içi leylak; uçlarında minik tırnak."""
    wear = Wear()
    for side in (-1, 1):
        seat = wing_seat(side, lean=18)
        # Üst kenar parmak ucuna gider, alt kenar üç kavisle döner.
        tips = [(0.094, 0.040), (0.078, -0.006), (0.044, -0.020), (0.010, -0.012)]
        outline = [(0.0, 0.006), (0.018, 0.040), (0.042, 0.068), (0.060, 0.070), (0.080, 0.060)]
        for a, b in zip(tips, tips[1:]):
            a, b = np.array(a), np.array(b)
            for t in np.linspace(0, 1, 6)[:-1]:
                middle = (a + b) / 2 + np.array((-0.004, 0.017))
                outline.append(tuple((1 - t) ** 2 * a + 2 * t * (1 - t) * middle + t * t * b))
        outline.append(tips[-1])
        line = np.array(outline) * (side, 1)
        root = np.array((side * 0.034, 0.030))
        wear.paint(puffy(line, 0.0034, 0.0030, 2, 0.45, root), "yarasa", BACK, seat, plush=1.0,
                   tint=lambda v: mix(np.array((0.62, 0.50, 0.80)), np.array(PALETTE["yarasa"][0]), smoothstep(0.022, 0.060, np.hypot(v[:, 0] - root[0], v[:, 1] - root[1]))[:, None]))
        # Parmak kemikleri iki yüzde de kabarık
        elbow = np.array((side * 0.050, 0.064))
        for tip in tips[:3]:
            end = np.array(tip) * (side, 1)
            t = np.linspace(0, 1, 6)
            path = elbow + (end - elbow) * t[:, None] * 0.96
            bend = np.outer(np.sin(math.pi * t) * 0.004, np.array((side, 0.4)))
            wear.paint(ribbon(np.column_stack([path + bend, np.zeros(6)]), 0.0026 * caps(6, 0.2, 0.6), 0.0056 * np.linspace(1, 0.72, 6), (1, -1, 0), 6), "yarasa", BACK, seat, plush=1.0)
        arm = path_of([(0, 0.004, 0), (side * 0.016, 0.040, 0), (side * 0.036, 0.062, 0), (side * 0.052, 0.068, 0)], 3)
        wear.paint(ribbon(arm, np.linspace(0.0052, 0.0044, len(arm)), np.linspace(0.0062, 0.0056, len(arm)), (0, 0, 1), 8), "yarasa", BACK, seat, plush=1.0)
        wear.paint(ribbon([(side * 0.050, 0.068, 0), (side * 0.053, 0.076, 0), (side * 0.0585, 0.0815, 0)], (0.0030, 0.0022, 0.0006), (0.0030, 0.0022, 0.0006), (0, 0, 1), 6), "krem", BACK, seat)
    seat = Place(top(-0.012, 0.0030), facing((0, -0.50, 0.87), (0, 0.87, 0.50)))
    wear.paint(puffy(heart_line(0.0130, 24), 0.0068, 0.0030, 3, 0.45, (0, 0.001)), "cilek", BACK, seat, plush=1.0)
    return wear.done()


def straps(wear, color):
    """Kedi göğüslüğü: biri kol altından, biri göğsün önünden dolanan iki kayış."""
    belt(wear, (0, 0.024, 0.150), (0, 1.0, 0.05), color)
    belt(wear, (0, 0.070, 0.190), (0, 0.62, 0.78), color)
    return [press((0, 0.024, 0.150), (0, 1.0, 0.05), 0.0060, 0.085, 0.10), press((0, 0.070, 0.190), (0, 0.62, 0.78), 0.0060, 0.095, 0.10)]


def cat_backpack():
    """Mini sırt çantası: kapağı uyuyan bir kedi yüzü, iki kulağı, yıldız anahtarlığı ve göğüs kayışları var."""
    wear = Wear()
    presses = straps(wear, "seker")
    seat = Place(top(-0.012, 0.0100), facing((0, -0.64, 0.77), (0, 0.77, 0.64)))

    def bag(x, y, z):
        # Sırtı kedinin sırtına oturan takoz: altı kalın, üstü ince
        return smin(cat.box(x, y, z - 0.0100, (0.0330, 0.0330, 0.0170), 0.0150), cat.box(x, y + 0.0050, z + 0.0110, (0.0285, 0.0250, 0.0200), 0.0140), 0.012)

    def ears(x, y, z):
        return smin(Cone((0.0200, 0.0255, 0.0110), (0.0245, 0.0415, 0.0110), 0.0105, 0.0042)(x, y, z), Cone((-0.0200, 0.0255, 0.0110), (-0.0245, 0.0415, 0.0110), 0.0105, 0.0042)(x, y, z), 0.001)

    def whole(x, y, z):
        return smin(bag(x, y, z), ears(x, y, z), 0.0050)
    wear.solid(whole, (-0.042, -0.042, -0.032), (0.042, 0.052, 0.036), 0.0012, 1300, "krem", place=seat, weights=BACK, plush=1.0)
    # Yüz çantanın üstüne (arkaya) bakar.
    face = Place((0, 0.0040, 0.020), np.eye(3))

    def put(shape, color, **more):
        wear.paint(laid(whole, face, shape), color, BACK, seat, **more)
    for side in (-1, 1):
        t = np.linspace(-1, 1, 7)
        put(ribbon(np.stack([side * 0.0128 + t * 0.0050, 0.0030 - 0.0030 * (1 - t * t), np.full(7, 0.0006)], axis=1), 0.0010, 0.0010, (0, 1, 0), 5), "goz_siyah")
        put(bead((side * 0.0205, -0.0066, 0.0), (0.0044, 0.0029, 0.0010), 4, 9), "yanak")
        wear.paint(puffy(np.array(kawaii.yuvarla([(-0.0046, 0), (0.0046, 0), (side * 0.0010, 0.0086)], 0.34, 2)), 0.0016, 0.0, 1, 0.5), "seker", BACK,
                   Place(seat.out((side * 0.0222, 0.0305, 0.0190)), seat.axes @ cat.make_turn(-22)))
    put(puffy(np.array(kawaii.yuvarla([(-0.0024, 0.0014), (0.0024, 0.0014), (0, -0.0016)], 0.45, 2)) + (0, -0.0040), 0.0014, 0.0, 1, 0.4), "seker")
    t = np.linspace(-1, 1, 9)
    put(ribbon(np.stack([t * 0.0048, -0.0070 - 0.0022 * np.abs(np.sin(t * math.pi)), np.full(9, 0.0005)], axis=1), 0.0007, 0.0008, (0, 1, 0), 4), "goz_siyah")
    # Çenesinin altında cep ve kalp düğmesi
    pocket = lambda x, y, z: cat.box(x, y + 0.0205, z - 0.0270, (0.0215, 0.0095, 0.0046), 0.0042)  # noqa: E731
    wear.solid(pocket, (-0.026, -0.034, 0.018), (0.026, -0.006, 0.036), 0.0011, 260, "seker", place=seat, weights=BACK, plush=1.0, shade=0, hidden=lambda x, y, z: whole(x, y, z) + 0.0005)
    wear.paint(puffy(heart_line(0.0046, 16), 0.0020, 0.0, 2, 0.5), "cilek", BACK, Place(seat.out((0, -0.0195, 0.0314)), seat.axes))
    # Çevresini dolanan biye ve tutma kulpu
    turn = np.arange(32) * 2 * math.pi / 32
    ways = np.stack([np.sin(turn), np.cos(turn), 0 * turn], axis=1)
    far = np.full(32, 0.06)
    for _ in range(70):
        far -= np.clip(whole(*(ways * far[:, None] + (0, 0, 0.0100)).T), -0.004, 0.004) * 0.7
    wear.paint(hoop(ways * far[:, None] + (0, 0, 0.0100), ways, oval(0.0017, 0.0017, 2, 5)), "seker", BACK, seat, plush=0.0)
    grip = path_of([(-0.0085, 0.0300, 0.0040), (-0.0075, 0.0420, 0.0040), (0.0, 0.0465, 0.0040), (0.0075, 0.0420, 0.0040), (0.0085, 0.0300, 0.0040)], 3)
    wear.paint(ribbon(grip, 0.0024, 0.0018, (0, 0, 1), 6), "seker", BACK, seat, plush=0.0)
    # Yandan sallanan yıldız
    side_at = seat.out((0.0325, -0.0060, 0.0110))
    wear.paint(ribbon([side_at, side_at + (0.0040, 0, -0.0030), side_at + (0.0052, 0, -0.0090)], 0.0008, 0.0008, (0, 1, 0), 5), "altin_tatli", BACK)
    wear.paint(puffy(star_line(0.0082, steps=1), 0.0034, 0.0024, 2, 0.45), "isilti", BACK, Place(side_at + (0.0060, 0, -0.0165), facing((1.0, 0, 0.1))))
    return wear.done(press=presses)


def strawberry_bag():
    """Çilek çanta: çapraz askılı, böğürde duran kocaman çilek; üstünde yaprak kapak, çiçek düğme ve çilek yüzü."""
    wear = Wear()
    slope = (-0.20, 1.0, 0.10)
    belt(wear, (0, -0.004, 0.160), slope, "yaprak_acik")
    out = unit((-1.0, -0.05, 0.12))
    size = 0.0320
    side_at = hit(cat.body, (0, -0.008, 0.156), out, 0.13)
    seat = Place(side_at + out * size * 0.70, spun(facing(out), -6))
    berry = strawberry(wear, seat, size, BACK, seeds=18, leaves=0, stem=False, count=620)
    for k in range(6):
        a = k * 2 * math.pi / 6 + 0.26
        ahead = np.array((math.sin(a), 0, math.cos(a)))
        line = []
        for t in np.linspace(0, 1, 7):
            # Tepeden yanlara inen yol: yön yavaş yavaş dışa döner.
            lean = t * 1.12
            line.append(hit(berry, (0, size * 0.10, 0), unit(ahead * math.sin(lean) + np.array((0, math.cos(lean), 0))), size * 1.5))
        line = np.array(line)
        normal = unit(gradient(berry, line))
        t = np.linspace(0, 1, 7)
        wide = size * 0.30 * np.sin(math.pi * np.clip(0.16 + 0.82 * t, 0, 1) ** 1.1)
        wear.paint(ribbon(line + normal * 0.0016, wide + 0.0004, 0.0018, np.cross(np.gradient(line, axis=0), normal), 6), "yaprak" if k % 2 else "yaprak_acik", BACK, seat, plush=0.5)
    wear.paint(bead((0, size * 0.93, 0), (size * 0.20, size * 0.12, size * 0.20), 5, 9), "yaprak_koyu", BACK, seat)
    smile(wear, berry, Place((0, -size * 0.02, size * 0.5), np.eye(3)), size * 0.26, BACK, seat=seat)
    top_ = hit(berry, (0, size * 0.10, 0), unit((0, 0.66, 0.75)), size * 1.5)
    flower(wear, Place(seat.out(top_ + unit((0, 0.66, 0.75)) * 0.0022), seat.axes @ facing((0, 0.66, 0.75), (0, 1, 0))), 0.0092, "sut", "limonata", weights=BACK, count=30)
    # Askının çantaya bağlandığı iki halka
    turn = np.arange(12) * 2 * math.pi / 12
    ring = hoop(np.stack([0.0040 * np.cos(turn), 0.0040 * np.sin(turn), 0 * turn], axis=1), np.stack([np.cos(turn), np.sin(turn), 0 * turn], axis=1), oval(0.0012, 0.0012, 2, 5))
    wear.paint(ring, "altin_tatli", BACK, Place(seat.out((0, size * 1.06, -size * 0.10)), seat.axes))
    return wear.done(press=[press((0, -0.004, 0.160), slope, 0.0060, 0.085, 0.10)])


def rocket():
    """Roket: süt beyazı gövde, çilek burun, üç kanatçık, yuvarlak pencerede bakan yıldız ve yumuşak alev."""
    wear = Wear()
    belt(wear, (0, -0.010, 0.150), (0, 1.0, 0.0), "lavanta", wide=0.0066)
    base = top(-0.014)
    ahead = unit((0, 1.0, 0.20))
    up = unit(np.cross((1.0, 0, 0), ahead))
    # Yerel y burna, z yukarı
    # Bütün roket tek ölçekle büyür.
    seat = Place(base + up * 0.0265, np.stack([(1.0, 0, 0), ahead, up], axis=1) * 1.24)
    t = np.linspace(0, 1, 15)
    long = np.interp(t, [0, 1], [-0.036, 0.052])
    size = np.interp(t, [0, 0.10, 0.35, 0.55, 0.75, 0.90, 0.97, 1.0], [0.0150, 0.0185, 0.0215, 0.0208, 0.0160, 0.0092, 0.0045, 0.0010])
    body = ribbon(np.stack([0 * t, long, 0 * t], axis=1), size, size, (1, 0, 0), 18)
    wear.paint(body, "sut", BACK, seat, tint=lambda v: np.where((v[:, 1] > 0.0225)[:, None], PALETTE["cilek"][0], PALETTE["sut"][0]))
    for y, color, r in ((0.0205, "seker", 0.0196), (-0.0290, "lavanta", 0.0176)):
        turn = np.arange(20) * 2 * math.pi / 20
        ring = np.stack([r * np.cos(turn), np.full(20, y), r * np.sin(turn)], axis=1)
        wear.paint(hoop(ring, np.stack([np.cos(turn), 0 * turn, np.sin(turn)], axis=1), oval(0.0018, 0.0028, 2.4, 6)), color, BACK, seat)
    # Pencere yukarı bakar
    port = Place(seat.out((0, 0.0010, 0.0205)), seat.axes)
    turn = np.arange(18) * 2 * math.pi / 18
    wear.paint(bead((0, 0, 0), (0.0088, 0.0088, 0.0030), 5, 16), "gok", BACK, port)
    wear.paint(hoop(np.stack([0.0094 * np.cos(turn), 0.0094 * np.sin(turn), 0 * turn + 0.0008], axis=1), np.stack([np.cos(turn), np.sin(turn), 0 * turn], axis=1), oval(0.0022, 0.0022, 2, 6)), "altin_tatli", BACK, port)
    wear.paint(puffy(star_line(0.0056, steps=1), 0.0022, 0.0, 2, 0.45), "isilti", BACK, Place(port.out((0, 0, 0.0026)), port.axes), glow=0.14)
    # Kanatçıklar: iki yanda ve üstte
    fin = np.array(kawaii.yuvarla([(0.0, 0.0140), (0.0190, -0.0050), (0.0200, -0.0220), (0.0, -0.0130)], 0.34, 3))
    for angle in (0, 90, 180):
        a = math.radians(angle)
        across = np.array((math.cos(a), 0, math.sin(a)))
        axes = np.stack([across, (0, 1.0, 0), np.cross(across, (0, 1.0, 0))], axis=1)
        wear.paint(puffy(fin, 0.0034, 0.0034, 2, 0.45), "cilek", BACK, Place(seat.out(across * 0.0150 + (0, -0.0180, 0)), seat.axes @ axes), plush=0.0)
    # Alev iki kat: içi açık
    for shift, scale, color, light in ((0.0, 1.0, "turuncu", 0.16), (0.0040, 0.62, "limonata", 0.30)):
        s = np.linspace(0, 1, 7)
        line = np.stack([0 * s, -0.0345 + shift - 0.0300 * scale * s, 0 * s], axis=1)
        wide = 0.0132 * scale * np.interp(s, [0, 0.2, 0.45, 0.75, 1.0], [0.86, 1.05, 0.92, 0.50, 0.05])
        wear.paint(ribbon(line, wide * (1.0 if scale == 1 else 1.0), wide, (1, 0, 0), 10), color, BACK, Place(seat.out((0, 0, 0.0 if scale == 1 else 0.0056)), seat.axes), glow=light, plush=0.6)
    return wear.done(press=[press((0, -0.010, 0.150), (0, 1.0, 0.0), 0.0066, 0.085, 0.10)])


# --- Kuyruk ---

def tail_at(v):
    """Kuyruğun v metresindeki yer: yerel z kuyruğun ucuna, y kedinin arkasına-yukarısına bakar. Döner: (yer, kemik payları, yarıçap)."""
    point = TAIL_START + TAIL_WAY * v
    size = float(np.interp(v / cat.TAIL_STEP, np.arange(9), [0.0175, 0.0150, 0.0140, 0.0136, 0.0133, 0.0130, 0.0124, 0.0112, 0.0085]))
    up = unit(np.cross((1.0, 0, 0), TAIL_WAY))
    return Place(point, np.stack([np.cross(up, TAIL_WAY), up, TAIL_WAY], axis=1)), at_point(point), size


def tail_band(wear, v, color, wide=0.0042, lift=0.0056, thick=0.0016, count=20, sides=6):
    """Kuyruğu saran kuşak; altındaki tüy basılır. Döner: (yer, paylar, kuşağın yarıçapı, bastırma)."""
    place, hold, size = tail_at(v)
    reach = size + lift
    turn = np.arange(count) * 2 * math.pi / count
    ways = np.stack([np.sin(turn), np.cos(turn), 0 * turn], axis=1)
    wear.paint(hoop(ways * reach, ways, oval(thick, wide, 3.0, sides)), color, hold, place)
    return place, hold, reach, press(place.at, TAIL_WAY, wide + 0.0010, 0.045, 0.16)


def tail_side(place, reach, angle, lean=0.0):
    """Kuşağın üstündeki süs yeri: açı 0 arkaya-yukarı, yerel y kuyruğun ucuna."""
    a = math.radians(angle)
    way = np.array((math.sin(a), math.cos(a), 0.0))
    out = place.way(way[None])[0]
    return Place(place.out(way * reach), facing(out, TAIL_WAY) @ cat.make_turn(lean))


def tail_bow():
    """Kuyruk fiyongu: iki yandan da görünen kocaman saten fiyonk, uçları dalgalı."""
    wear = Wear()
    place, hold, reach, held = tail_band(wear, 0.112, "cilek")
    loop_bow(wear, tail_side(place, reach + 0.0040, 0), 0.0330, "cilek", hold, tails=0.0390, count=760, tall=0.66, deep=0.34)
    return wear.done(press=[held])


def tail_bell():
    """Kuyruk çıngırağı: kurdeleli bilezikten sallanan üç renkli çıngırak."""
    wear = Wear()
    place, hold, reach, held = tail_band(wear, 0.118, "lavanta")
    for angle, size, color in ((0, 0.0112, "altin_tatli"), (118, 0.0088, "gul_altin"), (-118, 0.0088, "altin_tatli")):
        seat = tail_side(place, reach + size * 0.62, angle)
        bell(wear, Place(seat.out((0, -size * 0.90, size * 0.30)), seat.axes), size, hold, color)
    loop_bow(wear, tail_side(place, reach + 0.0034, 0), 0.0135, "seker", hold, count=280)
    return wear.done(press=[held])


def tail_flowers():
    """Kuyruk çiçeği: kuyruğu saran mini çelenk; pembe, sarı ve beyaz çiçekler, aralarında yapraklar."""
    wear = Wear()
    place, hold, reach, held = tail_band(wear, 0.112, "yaprak", 0.0024, 0.0060, 0.0022)
    kinds = (("seker", "limonata", 0.0160), ("sut", "ordek", 0.0125), ("lavanta", "limonata", 0.0140), ("limonata", "turuncu", 0.0118), ("seftali", "sut", 0.0135))
    for k, (color, heart, size) in enumerate(kinds):
        angle = k * 72 + 4
        seat = tail_side(place, reach + 0.0012, angle)
        flower(wear, Place(seat.out((0, 0.0024 * (-1) ** k, 0)), spun(seat.axes, 25 * k)), size, color, heart, weights=hold, count=30, high=0.34)
        gap = tail_side(place, reach, angle + 36)
        for way in (-1, 1):
            leaf(wear, gap.at, unit(gap.axes[:, 1] * way + gap.axes[:, 2] * 0.55), gap.axes[:, 2], 0.0165, "yaprak_acik" if way > 0 else "yaprak", hold, HERE, 0.3)
    return wear.done(press=[held])


def star_ring():
    """Yıldız halka: kuyruğun ucuna yakın ışıltılı altın halka, çevresinde dönen beş yıldız."""
    wear = Wear()
    place, hold, size = tail_at(0.182)
    turn = np.arange(36) * 2 * math.pi / 36
    tilt = cat.make_turn(20, 10)
    ways = np.stack([np.sin(turn), np.cos(turn), 0 * turn], axis=1) @ tilt.T
    reach = size + 0.0200
    wear.paint(hoop(ways * reach, ways, oval(0.0034, 0.0034, 2, 8)), "isilti", hold, place, glow=0.12, sparkle=0.6)
    for k, (tone, big) in enumerate((("isilti", 0.0170), ("sut", 0.0115), ("seker", 0.0142), ("bebek_mavi", 0.0115), ("lavanta", 0.0142))):
        a = math.radians(72 * k)
        way = np.array((math.sin(a), math.cos(a), 0.0)) @ tilt.T
        out = place.way(way[None])[0]
        seat = Place(place.out(way * (reach + 0.0010)), spun(facing(out, TAIL_WAY), 12 * (-1) ** k))
        wear.paint(puffy(star_line(big, steps=2), big * 0.42, big * 0.42, 2, 0.45), tone, hold, seat, glow=0.10 if tone == "isilti" else 0.03)
    return wear.done()


COSTUMES = {
    "tombul_kalp_gozluk": heart_shades, "yildiz_gozluk": star_shades, "cicek_gozluk": flower_shades, "kedi_gozu_gozluk": cat_eye_shades,
    "pembe_yuvarlak_gozluk": pink_rounds, "piksel_gozluk": pixel_shades,
    "melek_kanadi": angel_wings, "peri_kanadi": fairy_wings, "yarasa_kanadi": bat_wings, "sirt_cantasi": cat_backpack, "cilek_canta": strawberry_bag,
    "roket": rocket,
    "kuyruk_fiyongu": tail_bow, "kuyruk_cingiragi": tail_bell, "kuyruk_cicegi": tail_flowers, "yildiz_halka": star_ring,
}
