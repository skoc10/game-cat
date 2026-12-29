"""Kedinin kawaii şapkaları. Araçlar cat_wear.py, üretim make_cat_costumes.py içindedir."""

import math

import numpy as np

import make_cat_body as cat
from cat_wear import (Cone, Ellipsoid, Place, Shape, Wear, around, bead, caps, crowding, even, facing, feathers, flower, fluff, formed, gradient, heart_line,
                      hit, hoop, laid, leaf, loop_bow, make_turn, mix, notched, oval, path_of, pom, press, puffy, ribbon, smax, smile, smin, smoothstep, spot,
                      spun, star_line, unit)

HAT = cat.HAT
HEAD, EARS = cat.GROUPS["head"], [cat.GROUPS[f"ear_{tag}"] for tag in cat.SIDES]
UP = unit((0, -0.170, 1.0))
# Başın çevresini kulak diplerinin altından dolanan düzlem; tam boy başlıkların ağzı buradadır.
CROWN = Place((0, 0.1855, 0.2844), np.stack([(1, 0, 0), np.cross(UP, (1, 0, 0)), UP], axis=1))
MIDDLE = np.array((0, 0.186, 0.268))
# Kulaklar başlığın içinde kalır (son sayı kulağın boyu).
TUCKED = (0, 0, 0, 0.02)
FULL = {"at": CROWN.at + UP * 0.003, "way": UP, "radius": 0.2}


def height(x, y, z):
    return CROWN.into(x, y, z)[2]


def ear_holes(field, gap=0.0016, soft=0.0030):
    """Kulakların geçtiği delikler."""
    def cut(x, y, z):
        total = field(x, y, z)
        for ear in EARS:
            hole = smax(ear(x, y, z) - gap, 0.0035 - ear.local(x, y, z)[2], 0.004)
            total = smax(total, -hole, soft)
        return total
    return cut


def near_ears(verts):
    """Kulak deliklerinin kenarında örgü sık kalır."""
    return 0.18 + 0.82 * smoothstep(0.0055, 0.0020, np.minimum(*[np.abs(ear(*verts.T)) for ear in EARS]))


def dome(wear, field, count, material=None, color=None, low=0.0020, mirror=True, reach=0.090, top=0.375, tint=None, detail=None, **chart):
    """Başı saran kubbe: iç yüzü ve ağzın altı atılır."""
    shape = formed(field, (-reach, 0.085, 0.268), (reach, 0.268, top), 0.0012, count,
                   lambda x, y, z: np.minimum(HEAD(x, y, z) - 0.001, height(x, y, z) - low), detail, mirror=mirror)
    shade = crowding(field, shape[0], shape[2])
    if color:
        return wear.paint(shape, color, shade=shade * 0.7, tint=tint)
    x, y, t = CROWN.into(*shape[0].T)
    # İlmek sıraları kubbenin yayı boyunca eşit aralıklıdır.
    rows = (np.arctan2(t - 0.004, np.hypot(x * 0.94, y)) - 0.20) * 0.054
    return wear.cloth(shape, material, chart=(x, y, rows, 0.0575), edge=0.02, shade=shade, **chart)


def cuff(wear, solid, material=None, color=None, wide=0.0088, thick=0.0042, at=0.0064, count=56, sides=10, power=3.0):
    """Başlığın ağzındaki kalın kıvrık kenar."""
    path, outs, angles = around(CROWN, solid, at, count)
    outline = oval(thick, wide, power, sides)
    shape = hoop(path, outs, outline)
    if color:
        wear.paint(shape, color, shade=np.tile(outline[:, 0] < -thick * 0.3, count) * 0.8)
    else:
        turn = np.repeat(angles, sides)
        wear.cloth(shape, material, chart=(np.sin(turn), np.cos(turn), 0.002, 0.0575), edge=0.001, shade=np.tile(outline[:, 0] < -thick * 0.3, count) * 0.9)
    return path, outs


def sewn_stars(wear, field, shape, room, color="limonata", first=(0, 1, 0), apart=4.3, least=0.0030, seed=4, glow=0.0):
    """Kumaşa dikilmiş tombul minik yıldızlar, birbirine eşit uzaklıkta. room(noktalar, yönler): oraya sığan yıldızın yarıçapı."""
    verts, outs = shape[0], shape[2]
    sizes = room(verts, outs)
    fits = np.flatnonzero(sizes > least)
    verts, outs, sizes = verts[fits], outs[fits], sizes[fits]
    dice = np.random.default_rng(seed)
    # Küt uçlu beş kol: kol başına ucun iki yanı ve bir girinti
    count = 15
    turn = np.arange(count)
    ways = (turn // 3) * 2 * math.pi / 5 + np.array((-0.20, 0.20, math.pi / 5))[turn % 3]
    star = np.stack([-np.sin(ways), np.cos(ways)], axis=1) * np.array((1.0, 1.0, 0.56))[turn % 3][:, None]
    star = star[::-1] if star[0, 0] * star[1, 1] < star[0, 1] * star[1, 0] else star
    faces = np.concatenate([np.stack([turn, np.roll(turn, -1), np.roll(turn, -1) + count], axis=1), np.stack([turn, np.roll(turn, -1) + count, turn + count], axis=1),
                            np.stack([np.full(count, 2 * count), turn + count, np.roll(turn, -1) + count], axis=1)])
    k, far, made = int(np.linalg.norm(verts - first, axis=1).argmin()), np.full(len(verts), np.inf), 0
    while far[k] > apart:
        size = sizes[k] * dice.uniform(0.86, 1.0)
        flat = np.concatenate([np.column_stack([star * size, np.full(count, -0.0005)]), np.column_stack([star * size * 0.76, np.full(count, 0.0008 + size * 0.05)]),
                               [(0, 0, 0.0009 + size * 0.10)]])
        seat = Place(verts[k], spun(facing(outs[k]), dice.uniform(-20, 20)))
        wear.paint(laid(field, seat, (flat, faces), 0.004), color, plush=0.4, glow=glow)
        far = np.minimum(far, np.linalg.norm(verts - verts[k], axis=1) / (0.5 * (sizes + sizes[k])))
        k, made = int(far.argmax()), made + 1
    print(f"yıldız: {made} tane, {made * len(faces)} üçgen")


def rest_on(points, lift=0.0, field=HEAD):
    """Noktaları yüzeyin lift kadar üstüne oturtur."""
    points = np.array(points, float)
    for _ in range(20):
        slope = gradient(field, points)
        points -= slope * ((field(*points.T) - lift) / np.maximum((slope ** 2).sum(axis=1), 0.2))[:, None] * 0.8
    return points


def lobe(wear, path, wide, thick, side, color, inner=None, sides=8, share=0.62):
    """Uzun kulak: dışı peluş, öne bakan içi açık renk."""
    t = 1.0 - (1.0 - np.linspace(0, 1, 13)) ** 1.75
    dense = even(path, 80)
    path = np.stack([np.interp(t, np.linspace(0, 1, 80), dense[:, i]) for i in range(3)], axis=1)
    side = np.broadcast_to(side, path.shape) if np.ndim(side) == 1 else np.array([np.interp(t, np.linspace(0, 1, len(side)), np.asarray(side, float)[:, i]) for i in range(3)]).T
    size = np.sqrt(np.clip(1 - (np.maximum(t - 0.62, 0) / 0.385) ** 2, 0.004, 1)) * mix(0.68, 1.0, smoothstep(0, 0.62, t))
    wear.paint(ribbon(path, wide * size, thick * (0.5 + 0.5 * size), side, sides), color)
    if inner:
        ways = unit(np.gradient(path, axis=0))
        front = unit(np.cross(side, ways))
        front = front * np.sign(front[2, 1])
        sizes = size * np.clip(t / 0.10, 0.2, 1)
        wear.paint(ribbon(path + front * thick * 0.62, wide * share * sizes, thick * 0.62 * (0.4 + 0.6 * sizes), side, 6), inner)


def headband(wear, y=0.1975, lift=0.0052, wide=0.0044, thick=0.0023, color="pelus_beyaz", reach=1.72, count=40, sides=8, material=None):
    """Kulakların önünden geçen taç bandı: (yol, dışa yönler)."""
    place = Place((0, y, 0.262), np.stack([(1, 0, 0), (0, 0, 1), (0, -1, 0)], axis=1))
    path, outs, angles = around(place, lambda *at: HEAD(*at) - lift, 0.0, 96)
    angles = (angles + math.pi) % (2 * math.pi) - math.pi
    order = np.argsort(angles)
    keep = order[np.abs(angles[order]) < reach]
    path, outs = even(path[keep], count), outs[keep]
    outs = unit(gradient(HEAD, path))
    shape = ribbon(path, wide * caps(count, 0.05, 0.05), thick, (0, 1, 0), sides, 2.6)
    if material:
        along = np.linalg.norm(np.diff(path, axis=0), axis=1).cumsum()
        v = np.concatenate([np.repeat(np.concatenate([[0], along]), sides), [0, along[-1]]])
        wear.cloth(shape, material, chart=(0.0, 1.0, v, 1.0))
    else:
        wear.paint(shape, color)
    wear.extras.setdefault("press", []).append(press((0, y, 0.262), (0, 1.0, 0), wide + 0.0012, 0.085, 0.10))
    return path, outs


def carrot(wear, place, size):
    path = np.array([(0, size * v, 0) for v in (0.95, 0.70, 0.30, -0.20, -0.65, -1.0)])
    wide = size * np.array((0.20, 0.42, 0.46, 0.36, 0.20, 0.06))
    wear.paint(ribbon(path, wide, wide * 0.72, (1, 0, 0), 7), "havuc", place=place)
    for turn in (-0.55, 0.0, 0.55):
        leaf(wear, (0, size * 0.85, 0), (math.sin(turn), math.cos(turn), 0.15), (0, 0, 1), size * 0.85, "yaprak_acik", place=place, wide=0.24, bend=-0.1)


def tiny_crown(wear, place, size, color="altin_tatli", peaks=5):
    """Oyuncak taç: yerel z yukarı."""
    turn = np.arange(peaks * 4) * 2 * math.pi / (peaks * 4)
    tooth = np.array([1.0, 0.62, 0.34, 0.62] * peaks)
    rows = [(0.94, 0 * tooth), (1.06, 0 * tooth), (1.10, 0.30 + 0 * tooth), (1.18, 0.40 + 0.75 * tooth), (1.06, 0.40 + 0.75 * tooth), (0.94, 0.30 + 0 * tooth)]
    verts = np.concatenate([np.stack([size * r * np.sin(turn), size * r * np.cos(turn), size * tall], axis=1) for r, tall in rows])
    n, faces = len(turn), []
    for i in range(len(rows)):
        for k in range(n):
            a, b, c, d = i * n + k, i * n + (k + 1) % n, ((i + 1) % len(rows)) * n + k, ((i + 1) % len(rows)) * n + (k + 1) % n
            faces += [(a, d, b), (a, c, d)]
    faces = np.array(faces)
    normals = cat.vertex_normals(verts, faces)
    outer = slice(2 * n, 3 * n)
    if (normals[outer] * verts[outer] * (1, 1, 0)).sum() < 0:
        faces, normals = faces[:, ::-1], -normals
    wear.paint((verts, faces, normals), color, place=place)
    for k in range(peaks):
        a = k * 2 * math.pi / peaks
        wear.paint(bead((size * 1.13 * math.sin(a), size * 1.13 * math.cos(a), size * 1.20), size * 0.17, 4, 6), "inci_beyaz", place=place)
        a += math.pi / peaks
        wear.paint(bead((size * 1.10 * math.sin(a), size * 1.10 * math.cos(a), size * 0.20), size * 0.12, 3, 6), "cilek", place=place)


# --- Başlıklar ---

def bunny_beanie():
    """Tavşan kulaklı bere: bir kulağı dimdik, öteki öne düşmüş."""
    wear = Wear()

    def bag(x, y, z):
        return Ellipsoid((0, 0.1815, 0.2875), (0.0605, 0.0565, 0.0470))(x, y + 0.08 * np.maximum(height(x, y, z) - 0.02, 0), z)
    dome(wear, bag, 1300, "dokuma_1")
    path, outs = cuff(wear, lambda *at: np.minimum(HEAD(*at), bag(*at)), "dokuma_2", wide=0.0098, thick=0.0050, count=52)
    lobe(wear, path_of([(0.023, 0.178, 0.322), (0.028, 0.177, 0.352), (0.034, 0.172, 0.384), (0.036, 0.166, 0.412)]), 0.0150, 0.0062, (1, 0, 0), "pelus_pembe", "sut")
    lobe(wear, path_of([(-0.023, 0.178, 0.322), (-0.030, 0.180, 0.352), (-0.042, 0.192, 0.374), (-0.058, 0.208, 0.366), (-0.066, 0.217, 0.342)]), 0.0150, 0.0062,
         [(1, 0, 0), (0.95, 0.25, 0), (0.72, 0.70, 0)], "pelus_pembe", "sut")
    k = 6
    carrot(wear, Place(path[k] + outs[k] * 0.0072, spun(facing(outs[k], UP), -28)), 0.0105)
    return wear.done(hat=FULL, ears=TUCKED)


def bear_bonnet():
    """Ayıcık başlığı: yüzü çevreleyen peluş kapüşon, çenede ponponlu bağ."""
    wear = Wear()
    ahead = unit((0, 1.0, -0.16))
    ring = Place((0, 0.2115, 0.2600), np.stack([(-1, 0, 0), unit(np.cross(ahead, (-1, 0, 0))), ahead], axis=1))

    def solid(x, y, z):
        q = ring.into(x, y, z)[2]
        low = (z - cat.NECK[2]) * cat.NECK_WAY[2] + (y - cat.NECK[1]) * cat.NECK_WAY[1] - 0.0150
        total = smax(smax(HEAD(x, y, z) - 0.0098, q, 0.005), -low, 0.005)
        for side in (-1, 1):
            total = smin(total, Ellipsoid((side * 0.0430, 0.180, 0.3200), (0.0195, 0.0195, 0.0085), facing((side * 0.30, 0.95, 0.10)))(x, y, z), 0.004)
        return total
    wear.solid(solid, (-0.080, 0.110, 0.196), (0.080, 0.222, 0.342), 0.0012, 2100, "ayi", lambda x, y, z: HEAD(x, y, z) - 0.0015, mirror=True)
    path, _, _ = around(ring, lambda *at: HEAD(*at) - 0.0050, 0.0, 72, 0.02, 0.09)
    path = path + ahead * 0.0012
    edge = fluff(path, 0.0060, 34, 4)
    low, high = path.min(axis=0) - 0.010, path.max(axis=0) + 0.010
    wear.solid(edge, low, high, 0.0012, 1100, "pelus_beyaz", shade=0.5)
    for side in (-1, 1):
        axes = facing((side * 0.30, 0.95, 0.10))
        wear.paint(bead(np.array((side * 0.0430, 0.180, 0.3205)) + axes[:, 2] * 0.0062, (0.0122, 0.0122, 0.0044), 5, 12, axes), "vanilya")
    # Alındaki küçük ayı yüzü
    face = spot(solid, (0, 0.186, 0.268), (0, 0.36, 0.93))
    wear.paint(laid(solid, Place(face.out((0, -0.0035, 0)), face.axes), bead((0, 0, 0.0014), (0.0092, 0.0070, 0.0056), 6, 12)), "vanilya", place=Place((0, 0, 0)))
    wear.paint(laid(solid, Place(face.out((0, -0.0026, 0)), face.axes), bead((0, 0, 0.0070), (0.0036, 0.0026, 0.0020), 4, 9)), "goz_siyah", place=Place((0, 0, 0)))
    for side in (-1, 1):
        wear.paint(laid(solid, face, bead((side * 0.0136, 0.0020, 0.0004), (0.0028, 0.0033, 0.0020), 5, 10)), "goz_siyah", place=Place((0, 0, 0)))
        wear.paint(laid(solid, face, bead((side * 0.0178, -0.0050, 0.0003), (0.0040, 0.0026, 0.0011), 4, 9)), "yanak", place=Place((0, 0, 0)))
    # Çenedeki bağ
    chin = path[np.argmin(path[:, 2])]
    loop_bow(wear, Place(chin + (0, 0.0075, -0.0010), facing((0, 1.0, -0.2))), 0.0150, "vanilya", count=360)
    for side in (-1, 1):
        cord = path_of([chin + (0, 0.007, 0), chin + (side * 0.006, 0.0085, -0.010), chin + (side * 0.0125, 0.0070, -0.0210)], 3)
        wear.paint(ribbon(cord, 0.0011, 0.0011, (1, 0, 0), 5), "vanilya")
        pom(wear, Place(cord[-1] + (0, 0, -0.0045)), 0.0068, "ayi", rows=8, tufts=26)
    return wear.done(hat={"at": ring.at - ahead * 0.002, "way": -ahead, "radius": 0.2, "floor": (cat.NECK + cat.NECK_WAY * 0.0165, cat.NECK_WAY)}, ears=TUCKED)


def strawberry_hat():
    """Çilek şapka: kulaklar çileğin iki yanından çıkar, tepesinde yapraklar. Gövde dolgundur; kulağa delik açılmaz, yoksa yandan çukur görünür."""
    wear = Wear()
    place = CROWN

    def berry(x, y, z):
        a, b, t = place.into(x, y, z)
        low = Ellipsoid((0, -0.002, 0.0060), (0.0610, 0.0575, 0.0400))(a, b, t)
        return smin(low, Ellipsoid((0, -0.005, 0.0330), (0.0390, 0.0375, 0.0330))(a, b, t), 0.030)
    dome(wear, berry, 1700, color="cilek", top=0.372, tint=lambda v: mix(np.array((1.00, 0.56, 0.58)), np.array((0.95, 0.36, 0.45)), smoothstep(0.004, 0.034, height(*v.T))[:, None]))
    cuff(wear, lambda *at: np.minimum(HEAD(*at), berry(*at)), color="sut", wide=0.0062, thick=0.0040, at=0.0050, count=48, sides=8, power=2.0)
    for row, (tall, count) in enumerate(((0.0155, 11), (0.0290, 9), (0.0430, 6))):
        for i in range(count):
            a = (i + 0.5 * (row % 2)) * 2 * math.pi / count
            seat = spot(berry, place.out((0, -0.002, tall)), place.way((math.sin(a), math.cos(a), 0.12)), up=UP)
            if min(ear(*seat.at) for ear in EARS) < 0.0060:
                continue
            wear.paint(bead((0, 0, 0.0002), (0.0015, 0.0024, 0.0010), 4, 6), "limonata", place=seat)
    top = place.out((0, -0.005, 0.0650))
    for i in range(6):
        a = i * math.pi / 3 + 0.25
        start = np.array((math.sin(a) * 0.003, math.cos(a) * 0.003, 0))
        t = np.linspace(0, 1, 7)[:, None]
        way = np.array((math.sin(a), math.cos(a), 0))
        line = rest_on(top + way * (0.004 + 0.027 * t), 0.0028, berry) + UP * (0.0045 * np.maximum(t - 0.72, 0) / 0.28)
        line[0] = top + start
        size = np.sin(math.pi * np.clip(t[:, 0] * 0.93 + 0.07, 0, 1) ** 0.72)
        wear.paint(ribbon(line, 0.0088 * size + 0.0004, 0.0019, np.cross(way, (0, 0, 1)), 6), "yaprak")
    stem = path_of([top + UP * 0.000, top + UP * 0.008, top + UP * 0.0145 + (0.0035, 0, 0), top + UP * 0.0185 + (0.0085, 0, 0)], 3)
    wear.paint(ribbon(stem, 0.0024, 0.0024, (1, 0, 0), 7), "yaprak_acik")
    return wear.done(hat=FULL)


def frog_hat():
    """Kurbağa şapka: tepedeki iki patlak göz kedinin kulaklarının yerindedir."""
    wear = Wear()

    def cap(x, y, z):
        total = Ellipsoid((0, 0.1820, 0.2850), (0.0625, 0.0585, 0.0420))(x, y, z)
        for side in (-1, 1):
            total = smin(total, Ellipsoid((side * 0.0300, 0.1860, 0.3270), (0.0172, 0.0160, 0.0165))(x, y, z), 0.010)
        return total
    dome(wear, cap, 1700, color="kurbaga", top=0.350)
    cuff(wear, lambda *at: np.minimum(HEAD(*at), cap(*at)), color="fistik", wide=0.0056, thick=0.0042, at=0.0050, count=48, sides=8, power=2.0)
    for side in (-1, 1):
        middle = np.array((side * 0.0300, 0.1860, 0.3270))
        axes = facing((side * 0.12, 0.97, 0.16))
        eye = Place(middle + axes[:, 2] * 0.0078, axes)
        wear.paint(bead((0, 0, 0), (0.0128, 0.0128, 0.0106), 8, 16), "sut", place=eye)
        wear.paint(bead((-side * 0.0014, 0.0002, 0.0062), (0.0072, 0.0082, 0.0054), 6, 14), "goz_siyah", place=eye)
        wear.paint(bead((-0.0030, 0.0036, 0.0105), (0.0025, 0.0025, 0.0014), 4, 8), "sut", place=eye, glow=0.35)
        wear.paint(bead((0.0026, -0.0034, 0.0104), (0.0012, 0.0012, 0.0009), 4, 6), "sut", place=eye, glow=0.35)
        cheek = spot(cap, MIDDLE, (side * 0.56, 0.68, 0.62))
        wear.paint(laid(cap, cheek, bead((0, 0, 0.0004), (0.0062, 0.0040, 0.0014), 4, 12)), "yanak")
    face = spot(cap, MIDDLE, (0, 0.72, 0.70))
    t = np.linspace(-1, 1, 15)
    wear.paint(laid(cap, face, ribbon(np.stack([t * 0.0150, -0.0020 - 0.0050 * (1 - t * t), np.full(15, 0.0010)], axis=1), 0.0009, 0.0012, (0, 1, 0), 5)), "goz_siyah")
    for side in (-1, 1):
        wear.paint(laid(cap, face, bead((side * 0.0024, 0.0046, 0.0004), (0.0008, 0.0010, 0.0008), 3, 5)), "yaprak_koyu")
    tiny_crown(wear, spot(cap, MIDDLE, (0, 0.12, 0.99), up=(0, -1, 0), spin=12), 0.0100)
    return wear.done(hat=FULL, ears=TUCKED)


def mushroom_hat():
    """Mantar şapka: benekli geniş başlık, altında pembe solungaçlar, üstünde bir uğur böceği."""
    wear = Wear()

    def cap(x, y, z):
        a, b, t = CROWN.into(x, y, z)
        total = Ellipsoid((0, -0.002, 0.0110), (0.0730, 0.0700, 0.0480))(a, b, t)
        r = np.hypot(a, b)
        return smax(total, 0.0088 - t + 0.0040 * smoothstep(0.055, 0.072, r), 0.0070)
    shape = formed(cap, (-0.080, 0.095, 0.270), (0.080, 0.275, 0.360), 0.0012, 1700, lambda x, y, z: np.where(np.hypot(*CROWN.into(x, y, z)[:2]) < 0.054, height(x, y, z) - 0.020, 1.0), mirror=True)
    wear.paint(shape, "cilek", shade=crowding(cap, shape[0], shape[2]) * 0.4, tint=lambda v: mix(np.array((1.00, 0.52, 0.56)), np.array((0.95, 0.38, 0.47)), smoothstep(0.012, 0.045, height(*v.T))[:, None]))
    # Solungaçlar
    turn = np.arange(60) * 2 * math.pi / 60
    rings = [np.stack([r * np.sin(turn), r * np.cos(turn) - 0.002, tall + deep * np.cos(turn * 30)], axis=1) for r, tall, deep in ((0.0640, 0.0100, 0.0), (0.0590, 0.0094, 0.0010), (0.0500, 0.0100, 0.0010))]
    faces = [face for i in range(2) for s in range(60) for a, b in [(i * 60 + s, i * 60 + (s + 1) % 60)] for face in ((a, b, b + 60), (a, b + 60, a + 60))]
    verts, faces = CROWN.out(np.concatenate(rings)), np.array(faces)
    normals = cat.vertex_normals(verts, faces)
    if (normals @ UP).mean() > 0:
        faces, normals = faces[:, ::-1], -normals
    wear.paint((verts, faces, normals), "pudra")
    # Başı saran sap
    cuff(wear, HEAD, color="vanilya", wide=0.0064, thick=0.0040, at=0.0036, count=44, sides=8, power=2.4)
    for way, size in (((0.10, 0.84, 0.62), 0.0118), ((-0.62, 0.62, 0.55), 0.0088), ((0.74, 0.46, 0.50), 0.0092), ((-0.22, 0.30, 0.95), 0.0112), ((0.40, 0.02, 0.92), 0.0082),
                      ((-0.72, -0.10, 0.66), 0.0105), ((0.70, -0.42, 0.52), 0.0100), ((0.02, -0.62, 0.78), 0.0112), ((-0.50, -0.72, 0.42), 0.0082), ((-0.30, 0.92, 0.26), 0.0056),
                      ((0.42, 0.86, 0.24), 0.0050)):
        wear.paint(laid(cap, spot(cap, CROWN.out((0, 0, 0.012)), CROWN.way(way)), bead((0, 0, 0), (size, size, 0.0020), 5, 14)), "sut")
    # Uğur böceği
    bug = spot(cap, CROWN.out((0, 0, 0.012)), CROWN.way((-0.24, 0.42, 0.90)), spin=30, lift=0.0014)
    wear.paint(bead((0, 0, 0.0008), (0.0046, 0.0054, 0.0036), 5, 10), "elma", place=bug)
    wear.paint(bead((0, 0.0050, 0.0010), (0.0028, 0.0024, 0.0024), 4, 8), "goz_siyah", place=bug)
    for x, y in ((0.0018, 0.0016), (-0.0018, 0.0016), (0.0019, -0.0020), (-0.0019, -0.0020)):
        wear.paint(bead((x, y, 0.0036), (0.0009, 0.0009, 0.0007), 3, 6), "goz_siyah", place=bug)
    return wear.done(hat=FULL, ears=TUCKED)


def sleep_cap():
    """Uyku başlığı: yıldızlı kumaş, ucu bir kulağın arkasından sarkar ve ponponla biter."""
    wear = Wear()
    points = path_of([(0, 0.176, 0.316), (0.010, 0.160, 0.342), (0.034, 0.146, 0.356), (0.060, 0.140, 0.344), (0.076, 0.141, 0.318), (0.083, 0.146, 0.288)], 4)
    sizes = np.interp(np.linspace(0, 1, len(points)), [0, 0.18, 0.40, 0.62, 0.82, 1.0], [0.0400, 0.0330, 0.0230, 0.0155, 0.0105, 0.0072])

    def cap(x, y, z):
        total = Ellipsoid((0, 0.1815, 0.2875), (0.0600, 0.0560, 0.0440))(x, y, z)
        return smin(total, Shape().chain(points, sizes, 0.0)(x, y, z), 0.016)
    holed = ear_holes(cap)
    half = len(points) * 5 // 8

    def hangs(x, y, z):
        # Kulağın arkasından sarkan uç: kenarın altına indiği halde atılmaz.
        return (x > 0.050) & (Shape().chain(points[half:], sizes[half:], 0.0)(x, y, z) < 0.0015)
    shape = formed(holed, (-0.066, 0.110, 0.270), (0.096, 0.248, 0.385), 0.0012, 2100,
                   lambda x, y, z: np.where(hangs(x, y, z), 1.0, np.minimum(HEAD(x, y, z) - 0.001, height(x, y, z) - 0.0020)), near_ears)
    x, y, t = CROWN.into(*shape[0].T)
    # Desen önce kubbeyi, sonra sarkan ucu izler.
    far = np.linalg.norm(shape[0][:, None] - points[None], axis=2)
    along = np.linspace(0, 1, len(points))[far.argmin(axis=1)]
    rows = np.where(along > 0.25, 0.050 + 0.130 * (along - 0.25), np.arctan2(t - 0.004, np.hypot(x, y)) * 0.054)
    wear.cloth(shape, "dokuma_1", chart=(x, y, rows, 0.0500), edge=0.02, shade=crowding(holed, shape[0], shape[2]) * 0.8)
    seat = spot(cap, MIDDLE, (-0.30, 0.66, 0.70), spin=14)
    ball = points[-1] + (0.0010, 0.0010, -0.0100)

    def room(spots, outs):
        # Kubbede iri, sarkan uçta küçük; kulak deliklerine, peluş kenara, aya ve ponpona değmez.
        tail = np.linalg.norm(spots[:, None] - points[None], axis=2).argmin(axis=1)
        wide = np.minimum(np.interp(np.linspace(0, 1, len(points)), [0.0, 0.35, 0.7, 1.0], [0.0094, 0.0090, 0.0064, 0.0042])[tail], 0.0094)
        x, y, z = spots.T
        away = np.minimum(np.minimum(*[ear(x, y, z) for ear in EARS]) - 0.0030, np.where(hangs(x, y, z), 1.0, height(x, y, z) - 0.0110))
        moon = np.linalg.norm(spots - seat.at, axis=1) - 0.0150
        return np.minimum(np.minimum(wide, away), np.minimum(moon, np.linalg.norm(spots - ball, axis=1) - 0.0140))
    sewn_stars(wear, holed, shape, room, first=(0.020, 0.235, 0.325), apart=4.8, color="isilti", glow=0.12)
    path, _, _ = around(CROWN, lambda *at: np.minimum(HEAD(*at), cap(*at)), 0.0050, 72)
    edge = fluff(path, 0.0068, 32, 8)
    wear.solid(edge, path.min(axis=0) - 0.011, path.max(axis=0) + 0.011, 0.0013, 1200, "pelus_beyaz", shade=0.5)
    pom(wear, Place(ball), 0.0140, "ari_sari")
    moon = np.array([(math.cos(a) * 0.0115, math.sin(a) * 0.0115) for a in np.linspace(0.95, 5.35, 18)] + [(0.0050 + math.cos(a) * 0.0088, math.sin(a) * 0.0088) for a in np.linspace(4.75, 1.55, 14)])
    wear.paint(laid(cap, seat, puffy(moon, 0.0030, 0.0, 2, 0.30, (-0.0086, 0.0))), "isilti", glow=0.12)
    return wear.done(hat=FULL)


# --- Kulakların arasında duran şapkalar ---

def tangerine():
    """Mandalina: gülümseyen mandalinanın tepesinde minik bir mandalina daha."""
    wear = Wear(place=Place(HAT + (0, 0.002, 0.0010), make_turn(6, -5)))

    def fruit(size, tall, at):
        def field(x, y, z):
            z = z - at
            r, a = np.hypot(x, y), np.arctan2(x, y)
            total = Ellipsoid((0, 0, 0), (size, size, size * tall))(x, y, z)
            # Sapın ve dibin çukuru, hafif dilimler
            total = total + size * 0.10 * np.exp(-(r / (size * 0.26)) ** 2) - size * 0.012 * np.cos(a * 9) * smoothstep(0.15, 0.7, r / size)
            return total
        return field
    big, small = fruit(0.0300, 0.80, 0.0170), fruit(0.0148, 0.80, 0.0500)
    skin = np.array(((1.00, 0.70, 0.28), (1.00, 0.58, 0.20)))
    wear.solid(big, (-0.033, -0.033, -0.010), (0.033, 0.033, 0.044), 0.0010, 1100, "mandalina", shade=0.0, tint=lambda v: mix(skin[1], skin[0], smoothstep(-0.006, 0.034, v[:, 2])[:, None]))
    wear.solid(small, (-0.017, -0.017, 0.036), (0.017, 0.017, 0.064), 0.0007, 520, "mandalina", shade=0.0, tint=lambda v: mix(skin[1], skin[0], smoothstep(0.038, 0.056, v[:, 2])[:, None]))
    field = lambda x, y, z: big(*wear.place.into(x, y, z))  # noqa: E731
    seat = spot(field, wear.place.out((0, 0, 0.0170)), wear.place.way((0, 0.97, -0.10)))
    smile(wear, field, seat, 0.0088)
    # Sap ve yapraklar
    for tall, size, turns in ((0.0400, 0.0170, (0.9, 2.5)), (0.0600, 0.0120, (-0.7, 1.4))):
        for turn in turns:
            leaf(wear, (0, 0, tall), (math.sin(turn), math.cos(turn), 0.42), (0, 0, 1), size, "yaprak", bend=0.5, wide=0.36)
    wear.paint(ribbon([(0, 0, 0.0590), (0.0006, 0, 0.0640), (0.0020, 0, 0.0680)], (0.0016, 0.0014, 0.0017), (0.0016, 0.0014, 0.0017), (1, 0, 0), 6), "yaprak_koyu")
    return wear.done(hat={"at": wear.place.out((0, 0, -0.008)), "way": wear.place.axes[:, 2], "radius": 0.0262}, ears=(0, 12, 0.003))


def chick():
    """Yuvasında oturan civciv."""
    wear = Wear(place=Place(HAT + (0, 0.001, 0.0015), make_turn(5, 4)))

    def fluffy(x, y, z):
        total = Ellipsoid((0, 0, 0.0205), (0.0238, 0.0228, 0.0215))(x, y, z)
        total = smin(total, Ellipsoid((0, 0.0030, 0.0330), (0.0188, 0.0180, 0.0165))(x, y, z), 0.010)
        return smin(total, Cone((0, -0.016, 0.0180), (0, -0.0290, 0.0270), 0.0085, 0.0030)(x, y, z), 0.008)
    wear.solid(fluffy, (-0.028, -0.034, -0.004), (0.028, 0.028, 0.054), 0.0010, 1100, "civciv", shade=0.0, tint=lambda v: mix(np.array((1.00, 0.72, 0.20)), np.array((1.00, 0.86, 0.34)), smoothstep(0.004, 0.036, v[:, 2])[:, None]))
    for side in (-1, 1):
        wear.paint(bead((side * 0.0228, -0.0020, 0.0190), (0.0052, 0.0110, 0.0078), 6, 10, make_turn(18, side * -14)), "civciv")
    for x, tall in ((-0.0030, 0.0070), (0.0, 0.0095), (0.0032, 0.0072)):
        wear.paint(ribbon(path_of([(0, 0.002, 0.0480), (x * 0.6, 0.0005, 0.0480 + tall * 0.6), (x * 1.7, -0.0020, 0.0480 + tall)], 2), 0.0014 * caps(5, 0, 0.5), 0.0010, (1, 0, 0), 5), "civciv")
    field = lambda x, y, z: fluffy(*wear.place.into(x, y, z))  # noqa: E731
    seat = spot(field, wear.place.out((0, 0.003, 0.0330)), wear.place.way((0, 1.0, 0.10)))
    for side in (-1, 1):
        wear.paint(laid(field, seat, bead((side * 0.0088, 0.0014, 0.0), (0.0025, 0.0029, 0.0015), 5, 10)), "goz_siyah", place=Place((0, 0, 0)))
        wear.paint(laid(field, seat, bead((side * 0.0088 - 0.0007, 0.0025, 0.0012), (0.0009, 0.0009, 0.0005), 3, 6)), "sut", place=Place((0, 0, 0)), glow=0.35)
        wear.paint(laid(field, seat, bead((side * 0.0132, -0.0036, 0.0), (0.0029, 0.0019, 0.0007), 4, 9)), "yanak", place=Place((0, 0, 0)))
    wear.paint(ribbon([(0, 0.0180, 0.0318), (0, 0.0225, 0.0312), (0, 0.0262, 0.0302)], (0.0046, 0.0034, 0.0007), (0.0030, 0.0024, 0.0006), (1, 0, 0), 8), "gaga")
    # Yuva: birbirine dolanan samanlar
    turn = np.linspace(0, 2 * math.pi, 41)[:-1]
    for k, (size, tall, color) in enumerate(((0.0268, 0.0010, "hasir"), (0.0280, 0.0058, "hasir_koyu"), (0.0262, 0.0098, "hasir"))):
        wave = turn * 7 + k * 2.1
        ring = np.stack([(size + 0.0011 * np.cos(wave)) * np.sin(turn), (size + 0.0011 * np.cos(wave)) * np.cos(turn), tall + 0.0013 * np.sin(wave)], axis=1)
        wear.paint(hoop(ring, np.stack([np.sin(turn), np.cos(turn), 0 * turn], axis=1), oval(0.0036, 0.0033, 2, 6)), color, plush=0.4)
    rng = np.random.default_rng(6)
    for i in range(9):
        a = i * 0.70 + rng.uniform(-0.2, 0.2)
        start = np.array((0.0285 * math.sin(a), 0.0285 * math.cos(a), rng.uniform(0.001, 0.010)))
        way = unit((math.sin(a + rng.uniform(0.6, 1.3)), math.cos(a + rng.uniform(0.6, 1.3)), rng.uniform(-0.2, 0.7)))
        wear.paint(ribbon([start - way * 0.004, start + way * 0.004, start + way * 0.012], (0.0009, 0.0009, 0.0004), (0.0009, 0.0009, 0.0004), (0.3, 0.2, 1), 4), "hasir_koyu" if i % 2 else "hasir")
    flower(wear, Place((-0.0230, 0.0205, 0.0100), facing((-0.70, 0.68, 0.35))), 0.0080, "pudra")
    return wear.done(hat={"at": wear.place.out((0, 0, -0.008)), "way": wear.place.axes[:, 2], "radius": 0.0275}, ears=(0, 14, 0.004))


def witch_hat():
    """Cadı şapkası: lila, yıldızlı, ucu kıvrık; kulaklar geniş kenarın deliklerinden çıkar."""
    place = Place(HAT + (0, -0.001, 0.0045), make_turn(6, 0))
    wear = Wear(place=place)
    shift = 0.004

    def ears(x, y, z):
        world = place.out(np.stack([x, y, z], axis=-1))
        return np.minimum(*[ear(world[..., 0] - shift * side, world[..., 1], world[..., 2]) for ear, side in zip(EARS, (1, -1))])
    spine = path_of([(0, 0, 0.002), (0, -0.001, 0.020), (0.0015, -0.004, 0.040), (0.0080, -0.008, 0.057), (0.0200, -0.010, 0.066), (0.0310, -0.008, 0.060)], 4)
    sizes = np.interp(np.linspace(0, 1, len(spine)), [0, 0.2, 0.4, 0.6, 0.8, 1.0], [0.0285, 0.0235, 0.0170, 0.0110, 0.0065, 0.0036])

    def field(x, y, z):
        r, a = np.hypot(x, y), np.arctan2(x, y)
        crown = smax(Shape().chain(spine, sizes, 0.004)(x, y, z), 0.0004 - z, 0.002)
        # Kumaştaki iki yumuşak kırışık
        crown = crown + 0.0012 * np.exp(-((z - 0.030) / 0.0024) ** 2) + 0.0010 * np.exp(-((z - 0.047) / 0.0022) ** 2)
        level = 0.0010 - 0.90 * r * r + 0.0034 * np.sin(a * 3 + 0.9) * (r / 0.07) ** 2
        brim = smax(np.abs(z - level) - 0.0015, r - 0.0720 - 0.0014 * np.sin(a * 5), 0.0016)
        return smax(smin(crown, brim, 0.006), -(ears(x, y, z) - 0.0042), 0.0015)
    shape = formed(field, (-0.078, -0.078, -0.014), (0.078, 0.078, 0.076), 0.0011, 2500)
    x, y, z = shape[0].T
    r = np.hypot(x, y)
    wear.cloth(shape, "dokuma_1", chart=(x, y, r + np.maximum(z - 0.004, 0) * 1.0, 0.040), edge=0.02, shade=crowding(field, shape[0], shape[2]) * 0.7)

    def room(points, outs):
        # Koninin ucuna doğru küçülür; kuşağa, kulak deliklerine, kenara ve tokaya değmez.
        x, y, z = points.T
        r = np.hypot(x, y)
        cone = np.minimum(sizes[np.linalg.norm(points[:, None] - spine[None], axis=2).argmin(axis=1)] * 0.50, 0.0070)
        cone = np.where(z - 0.0160 > cone * 0.9, cone, 0.0)
        brim = np.minimum(np.minimum(0.0700 - r, r - 0.0310), np.minimum(ears(x, y, z) - 0.0050, 0.0076))
        brim = np.where(outs[:, 2] > 0.5, brim, 0.0)
        free = np.linalg.norm(points - (0, 0.0300, 0.0088), axis=1) - 0.0105
        return np.minimum(np.where((r < 0.0300) | (z > 0.0150), cone, brim), free)
    sewn_stars(wear, field, shape, room, first=(0.006, 0.026, 0.028), apart=4.7)
    turn = np.arange(32) * 2 * math.pi / 32
    ways = np.stack([np.sin(turn), np.cos(turn), np.full(32, 0.22)], axis=1)
    band = hoop(np.stack([0.0272 * np.sin(turn), 0.0272 * np.cos(turn), np.full(32, 0.0088)], axis=1), ways, oval(0.0013, 0.0046, 4, 8))
    wear.paint(band, "seker")
    front = Place((0, 0.0290, 0.0088), facing((0, 1.0, 0.20), (0, 0, 1)))
    star = Place(place.out(front.at), place.axes @ front.axes)
    wear.paint(puffy(star_line(0.0092), 0.0036, 0.0008, 2, 0.45), "altin_tatli", place=star)
    # Uçtan sarkan minik ay
    tip = spine[-1] + (0.0006, 0.0, -0.0030)
    wear.paint(ribbon([tip, tip + (0.0004, 0, -0.0045), tip + (0.0004, 0, -0.0090)], 0.0005, 0.0005, (0, 1, 0), 4), "altin_tatli")
    hang = tip + np.array((0.0004, 0, -0.0145))
    wear.paint(puffy(star_line(0.0062), 0.0022, 0.0018, 2, 0.45), "isilti", place=Place(place.out(hang), place.axes @ facing((0.25, 1.0, 0))), glow=0.15)
    return wear.done(hat={"at": place.out((0, 0, -0.010)), "way": place.axes[:, 2], "radius": 0.0268}, ears=(0, 0, shift))


# --- Taçlar ve bantlar ---

def halo():
    """Melek halesi: tüylü bandın iki yanında minik kanatlar, iki ince telin taşıdığı ışıltılı halka."""
    wear = Wear()
    path, _ = headband(wear, color="pelus_beyaz", wide=0.0050, thick=0.0030, reach=1.45)
    center = np.array((0, 0.176, 0.3640))
    tilt = make_turn(-12, 6)
    turn = np.arange(40) * 2 * math.pi / 40
    ring = np.stack([0.0350 * np.sin(turn), 0.0350 * np.cos(turn), 0 * turn], axis=1) @ tilt.T + center
    wear.paint(hoop(ring, np.stack([np.sin(turn), np.cos(turn), 0 * turn], axis=1) @ tilt.T, oval(0.0040, 0.0040, 2, 9)), "isilti", glow=0.16, plush=0.0)
    for side in (-1, 1):
        # Teller bandın içinden çıkar, halkanın arka yanına kavuşur.
        i = int(len(path) * (0.5 + side * 0.11))
        goal = ring[int(round((0.5 - side * 0.13) * 40)) % 40]
        wire = path_of([path[i], path[i] + (side * 0.003, -0.010, 0.014), mix(path[i], goal, 0.62) + (side * 0.004, -0.010, 0.004), goal], 4)
        wear.paint(ribbon(wire, 0.0010, 0.0010, (1, 0, 0), 5), "altin_tatli")
        # Şakaktaki minik kanat öne bakar.
        k = 6 if side < 0 else len(path) - 7
        seat = Place(path[k] + (side * 0.0010, 0.0010, 0.0), facing((side * 0.16, 0.97, 0.10)))
        feathers(wear, seat, 0.0290, side, [(4, 58, -22, 1.0, 0.17), (3, 46, -6, 0.62, 0.15, "pudra")])
    top = path[len(path) // 2]
    wear.paint(puffy(star_line(0.0085), 0.0034, 0.0010, 2, 0.45), "altin_tatli", place=Place(top + (0, 0.0040, 0.0014), facing((0, 0.86, 0.50))))
    return wear.done()


def unicorn():
    """Tek boynuz: burgulu boynuz, dibinde çiçekler, arkaya dökülen şeker renkli yele."""
    wear = Wear()
    root = hit(HEAD, MIDDLE, (0, 0.52, 0.86))
    axis = unit((0, 0.34, 0.94))
    seat = Place(root - axis * 0.004, np.stack([(1, 0, 0), np.cross(axis, (1, 0, 0)), axis], axis=1))
    rows, sides = 23, 12
    t, turn = np.linspace(0, 1, rows), np.arange(sides) * 2 * math.pi / sides
    verts = []
    for v in t:
        size = 0.0118 * (1 - v) ** 0.86 + 0.0011
        lump = 1.0 + 0.13 * np.cos(turn * 2 - v * 2 * math.pi * 3.6)
        verts.append(np.stack([size * lump * np.cos(turn), size * lump * np.sin(turn), np.full(sides, 0.066 * v)], axis=1))
    verts = np.concatenate(verts + [[(0, 0, 0.0672)]])
    faces = [f for i in range(rows - 1) for s in range(sides) for a, b in [(i * sides + s, i * sides + (s + 1) % sides)] for f in ((a, b, b + sides), (a, b + sides, a + sides))]
    faces = np.array(faces + [((rows - 1) * sides + s, (rows - 1) * sides + (s + 1) % sides, rows * sides) for s in range(sides)])
    pearl = np.array(((1.00, 0.80, 0.52), (1.00, 0.93, 0.80), (1.00, 0.84, 0.90)))
    wear.paint((verts, faces, cat.vertex_normals(verts, faces)), ((1, 1, 1), 0.24, 0.25), place=seat, sparkle=0.35,
               tint=lambda v: np.stack([np.interp(v[:, 2], [0, 0.034, 0.067], pearl[:, i]) for i in range(3)], axis=1))
    # Yele: her bukle başın üstünde yürür, ucu kıvrılır.
    locks = [("seker", 0.0092, [(0.000, 0.204, 0.316), (0.005, 0.184, 0.322), (0.008, 0.160, 0.316), (0.008, 0.138, 0.292), (0.016, 0.124, 0.262), (0.030, 0.122, 0.244), (0.038, 0.130, 0.252)]),
             ("lavanta", 0.0088, [(-0.006, 0.204, 0.316), (-0.008, 0.184, 0.322), (-0.009, 0.160, 0.316), (-0.010, 0.138, 0.294), (-0.016, 0.126, 0.264), (-0.030, 0.120, 0.246), (-0.040, 0.127, 0.256)]),
             ("bebek_mavi", 0.0080, [(0.008, 0.200, 0.316), (0.015, 0.180, 0.318), (0.019, 0.158, 0.308), (0.022, 0.140, 0.288), (0.034, 0.132, 0.270), (0.046, 0.134, 0.270)]),
             ("limonata", 0.0080, [(-0.012, 0.200, 0.315), (-0.018, 0.180, 0.316), (-0.022, 0.158, 0.306), (-0.025, 0.142, 0.286), (-0.036, 0.134, 0.268), (-0.048, 0.137, 0.270)]),
             ("nane", 0.0072, [(0.001, 0.196, 0.320), (-0.001, 0.170, 0.324), (-0.002, 0.146, 0.306), (-0.001, 0.130, 0.280), (0.002, 0.118, 0.254), (-0.004, 0.110, 0.240)])]
    for k, (color, size, points) in enumerate(locks):
        size *= 1.16
        line = even(rest_on(path_of(points[:-1], 4), size * (0.52 + 0.20 * (k == 4))), 12)
        line = np.concatenate([line, [line[-1] + (np.array(points[-1]) - np.array(points[-2])) * 0.55, line[-1] + (np.array(points[-1]) - np.array(points[-2])) * 0.9 + (0, 0, 0.004)]])
        out = unit(gradient(HEAD, line))
        ways = unit(np.gradient(line, axis=0))
        shape = ribbon(line, size * caps(len(line), 0.25, 0.75), size * 0.72 * caps(len(line), 0.25, 0.75), np.cross(ways, out), 8)
        base = np.array(cat.shapes.PALETTE[color][0])
        wear.paint(shape, color, tint=lambda v, base=base: base)
    # Kâkül
    for color, points in (("seker", [(0.004, 0.204, 0.314), (0.014, 0.216, 0.311), (0.026, 0.225, 0.299), (0.038, 0.224, 0.291), (0.047, 0.216, 0.294), (0.050, 0.211, 0.302)]),
                          ("bebek_mavi", [(-0.004, 0.204, 0.314), (-0.014, 0.216, 0.311), (-0.025, 0.225, 0.300), (-0.037, 0.225, 0.291), (-0.046, 0.217, 0.292), (-0.050, 0.211, 0.300)])):
        line = rest_on(path_of(points, 4), 0.0040)
        out, ways = unit(gradient(HEAD, line)), unit(np.gradient(line, axis=0))
        wear.paint(ribbon(line, 0.0066 * caps(len(line), 0.3, 0.8), 0.0050 * caps(len(line), 0.3, 0.8), np.cross(ways, out), 7), color)
    for way, size, color, heart in (((0.30, 0.66, 0.70), 0.0110, "sut", "limonata"), ((-0.30, 0.68, 0.70), 0.0098, "seftali", "limonata"), ((0.02, 0.86, 0.52), 0.0088, "pudra", "ordek")):
        seat = spot(HEAD, MIDDLE, way, lift=0.0060)
        flower(wear, seat, size, color, heart)
        for turn in (-1, 1):
            leaf(wear, seat.out((turn * size * 0.6, 0, -0.0015)), seat.way((turn, 0.35, 0.0)), seat.axes[:, 2], size * 0.85, "yaprak_acik", bend=0.1)
    wear.extras["press"] = [press((0, 0.165, 0.312), (0, 0.05, 1.0), 0.016, 0.052, 0.45)]
    return wear.done(hat={"at": root - axis * 0.012, "way": axis, "radius": 0.0110})


def bee_antennae():
    """Arı anteni: çizgili bant, iki yaylı anten, uçlarında sarı ponpon; yanında minik bir arı."""
    wear = Wear()
    path, outs = headband(wear, wide=0.0058, thick=0.0030, reach=1.55, material="dokuma_1")
    for side in (-1, 1):
        i = int(round((len(path) - 1) * (0.5 + side * 0.125)))
        start, out = path[i], outs[i]
        goal = start + np.array((side * 0.0200, 0.010, 0.0440))
        line = path_of([start, start + (side * 0.0010, -0.002, 0.0200), mix(start, goal, 0.72) + (side * 0.0010, -0.0010, 0.0060), goal], 5)
        # Dipteki yay
        t = np.linspace(0, 1, 30)
        coil = start + out * 0.0020 + np.outer(t * 0.0130, unit(line[4] - line[0])) + 0.0031 * np.stack([np.cos(t * 8 * math.pi), np.sin(t * 8 * math.pi), 0 * t], axis=1)
        wear.paint(ribbon(coil, 0.0009, 0.0009, (0, 0, 1), 4), "kakao")
        wear.paint(ribbon(line, 0.0013, 0.0013, (0, 1, 0), 6), "kakao")
        pom(wear, Place(goal + (side * 0.0020, 0.0010, 0.0065)), 0.0108, "ari_sari", rows=10, tufts=34)
        wear.paint(bead(start + out * 0.0024, (0.0050, 0.0050, 0.0026), 4, 10, facing(out)), "ari_sari")
    # Tacın yanına konmuş minik arı
    i = int(len(path) * 0.80)
    seat = Place(path[i] + outs[i] * 0.0062, spun(facing(outs[i], (0, 0, 1)), 62))
    wear.paint(bead((0, 0, 0), (0.0060, 0.0062, 0.0088), 8, 12, make_turn(0, 90)), "ari_sari", place=seat,
               tint=lambda v: np.where((np.abs(((v[:, 0] + 0.0010) / 0.0048) % 1.0 - 0.5) < 0.22)[:, None], np.array((0.52, 0.35, 0.30)), np.array((1.00, 0.80, 0.36))))
    for side in (-1, 1):
        wear.paint(bead((0.0070, side * 0.0024, 0.0036), (0.0010, 0.0010, 0.0008), 3, 6), "goz_siyah", place=seat)
        wear.paint(ribbon([(0.0010, side * 0.0030, 0.0045), (-0.0010, side * 0.0075, 0.0080), (-0.0030, side * 0.0108, 0.0090)], np.array((0.45, 1.0, 0.55)) * 0.0040, 0.0009, (1, 0, 0), 7), "gok", place=seat)
    return wear.done()


def giant_bow():
    """Kocaman puantiyeli fiyonk."""
    wear = Wear()
    headband(wear, y=0.2000, color="seker", wide=0.0034, thick=0.0022, reach=1.16)
    seat = Place((0, 0.2060, 0.3270), facing((0, 0.94, 0.34)) @ make_turn(0, 0, 7))
    loop_bow(wear, seat, 0.0660, material="dokuma_1", tall=0.56, deep=0.24, count=1700)
    for side in (-1, 1):
        # Arkadan omuza doğru açılan uçlar
        path = path_of([(side * 0.006, -0.006, -0.006), (side * 0.024, -0.020, -0.004), (side * 0.044, -0.030, 0.000), (side * 0.058, -0.045, -0.002)], 4)
        shape = notched(path, 0.0075, 0.0125, 0.0024)
        wear.cloth(shape, "dokuma_1", place=seat, chart=(shape[0][:, 0], 1.0, shape[0][:, 1], 1.0))
    heart = Place(seat.out((0, 0, 0.0180)), seat.axes)
    wear.paint(puffy(heart_line(0.0082), 0.0036, 0.0004, 3, 0.55, (0, 0.0010)), "cilek", place=heart)
    return wear.done()


def cat_headphones():
    """Kedi kulaklı kulaklık: bandın üstünde içi ışıklı iki kulak, yanlarda kalpli kapaklar."""
    wear = Wear()
    place = Place((0, 0.1880, 0.2600), np.stack([(1, 0, 0), (0, 0, 1), (0, -1, 0)], axis=1))
    path, _, angles = around(place, lambda *at: HEAD(*at) - 0.0065, 0.0, 96)
    angles = (angles + math.pi) % (2 * math.pi) - math.pi
    order = np.argsort(angles)
    line = even(path[order[np.abs(angles[order]) < 1.50]], 36)
    wear.paint(ribbon(line, 0.0088, 0.0042, (0, 1, 0), 10, 2.8), "pudra")
    soft = line[7:-7]
    wear.paint(ribbon(soft - unit(gradient(HEAD, soft)) * 0.0026, 0.0074 * caps(len(soft), 0.08, 0.08), 0.0040, (0, 1, 0), 8), "lila")
    for side in (-1, 1):
        cup = Place(hit(HEAD, (0, 0.1865, 0.2560), (side, 0, 0)), facing((side, 0.06, 0.02), (0, 0, 1)))
        for low, high, size, corner, color in ((-0.0030, 0.0085, 0.0215, 0.0056, "pelus_pembe"), (0.0070, 0.0170, 0.0196, 0.0060, "sut")):
            wear.solid(lambda x, y, z, low=low, high=high, size=size, corner=corner: cat.puck(x, y, z, size, low, high, corner), (-0.024, -0.024, low - 0.002), (0.024, 0.024, high + 0.002), 0.0012, 330, color,
                       place=cup, shade=0)
        turn = np.arange(28) * 2 * math.pi / 28
        wear.paint(hoop(np.stack([0.0140 * np.cos(turn), 0.0140 * np.sin(turn), np.full(28, 0.0166)], axis=1), np.stack([np.cos(turn), np.sin(turn), 0 * turn], axis=1), oval(0.0011, 0.0012, 2, 5)), "seker", place=cup)
        wear.paint(puffy(heart_line(0.0082, 26), 0.0034, 0.0004, 2, 0.5, (0, 0.0010)), "neon_pembe", place=Place(cup.out((0, 0, 0.0166)), cup.axes), glow=0.45)
        # Bandın üstündeki kulak
        k = int(len(line) * (0.5 + side * 0.185))
        out = unit(gradient(HEAD, line[k][None]))[0]
        ear = Place(line[k] + out * 0.0010, facing((side * 0.24, 0.95, 0.06), unit(out + (0, -0.2, 0.35))))
        import kawaii
        shape = np.array(kawaii.yuvarla([(-0.0205, -0.004), (0.0205, -0.004), (side * 0.0040, 0.0400)], 0.24, 4))
        wear.paint(puffy(shape, 0.0062, 0.0056, 3, 0.42, (side * 0.0010, 0.0100)), "sut", place=ear)
        inner = np.array(kawaii.yuvarla([(-0.0125, 0.0020), (0.0125, 0.0020), (side * 0.0030, 0.0300)], 0.24, 3))
        wear.paint(puffy(inner, 0.0024, 0.0, 2, 0.5, (side * 0.0008, 0.0105)), "neon_pembe", place=Place(ear.out((0, 0, 0.0052)), ear.axes), glow=0.35)
    # Mikrofon
    start = hit(HEAD, (0, 0.1865, 0.2560), (-1, 0, 0)) + (-0.0100, 0.012, -0.014)
    boom = path_of([start, start + (0.0040, 0.0180, -0.0110), start + (0.0170, 0.0340, -0.0150)], 5)
    wear.paint(ribbon(boom, 0.0014, 0.0014, (0, 0, 1), 6), "lila")
    pom(wear, Place(boom[-1] + (0.0030, 0.0020, 0)), 0.0052, "seker", rows=8, tufts=20)
    wear.extras["press"] = [press((0, 0.188, 0.262), (0, 1.0, 0), 0.0100, 0.085, 0.0)]
    return wear.done(ears=TUCKED)


def sea_crown():
    """Deniz tacı: ortada istiridye, iki yanında denizyıldızı, inciler ve mercan dalları."""
    wear = Wear()
    up, center = unit((0, -0.215, 1.0)), np.array((0, 0.186, 0.2823))
    count = 64
    turn = np.arange(count) * 2 * math.pi / count
    ways = np.outer(np.sin(turn), (1.0, 0, 0)) + np.outer(np.cos(turn), unit(np.cross(up, (1.0, 0, 0))))

    def scalp(x, y, z):
        return smin(HEAD(x, y, z), np.minimum(EARS[0](x, y, z), EARS[1](x, y, z)), 0.009)
    far = np.full(count, 0.045)
    for _ in range(50):
        far += (0.0046 - scalp(*(center + ways * far[:, None]).T)) * 0.6
    path = center + ways * far[:, None]
    wear.paint(hoop(path, ways, oval(0.0017, 0.0028, 2.4, 6)), "altin_tatli")
    # Öndeki inciler
    for i in (*range(10, 27, 2), *range(-26, -9, 2)):
        wear.paint(bead(path[i % count] + ways[i % count] * 0.0022, 0.0034, 4, 7), "inci_beyaz")

    def seat(i, lift, tilt=0.30, spin=0.0):
        out = unit(ways[i % count] + up * tilt)
        return Place(path[i % count] + ways[i % count] * lift, spun(facing(out, up), spin))
    # İstiridye: yelpaze dilimler menteşede toplanır.
    a = np.linspace(-1.30, 1.30, 41)
    edge = 0.0250 * (1.0 + 0.045 * np.cos(a / 1.30 * math.pi * 7))
    outline = np.concatenate([np.stack([edge * np.sin(a), edge * np.cos(a)], axis=1), [(0.0050, -0.0030), (0.0, -0.0042), (-0.0050, -0.0030)]])
    shell = puffy(outline, 0.0078, 0.0008, 4, 0.92, (0.0, 0.0008))
    way = np.arctan2(shell[0][:, 0], shell[0][:, 1])
    rib = np.cos(way / 1.30 * math.pi * 7) * smoothstep(0.003, 0.012, np.hypot(shell[0][:, 0], shell[0][:, 1])) * (shell[0][:, 2] > 0.0005)
    verts = shell[0] + np.outer(rib * 0.0008, (0, 0, 1))
    first = seat(0, 0.0030, 0.10)
    wear.paint((verts, shell[1], cat.vertex_normals(verts, shell[1])), ((1, 1, 1), 0.22, 0.0), place=first, sparkle=0.25, shade=np.clip(-rib, 0, 1) * 0.35,
               tint=lambda v: mix(np.array((1.00, 0.66, 0.74)), np.array((1.00, 0.90, 0.88)), smoothstep(0.004, 0.019, np.hypot(v[:, 0], v[:, 1]))[:, None]))
    wear.paint(bead((0, 0.0002, 0.0058), (0.0050, 0.0050, 0.0046), 6, 10), "inci_beyaz", place=first)
    for i, size, color, spin in ((7, 0.0165, "seftali", 12), (-7, 0.0165, "limonata", -12)):
        star = seat(i, 0.0034, 0.20, spin)
        wear.paint(puffy(star_line(size, 0.50, 4), 0.0046, 0.0008, 3, 0.55), color, place=star, plush=0.5)
        for k in range(5):
            b = math.pi / 2 + k * 2 * math.pi / 5
            for r in (0.44,):
                wear.paint(bead((math.cos(b) * size * r, math.sin(b) * size * r, 0.0050 - 0.0034 * r), 0.0009, 3, 5), "sut", place=star)
    for i, color, size in ((12, "lavanta", 0.0110), (-12, "pudra", 0.0110)):
        # Minik deniz kabuğu: burgulu külah
        t = np.linspace(0, 1, 26)
        place = seat(i, 0.0040, 0.25, 24 if i > 0 else -24)
        coil = np.stack([size * 0.36 * (1 - t) * np.cos(t * 6 * math.pi), size * (1.5 * t - 0.5), size * 0.36 * (1 - t) * np.sin(t * 6 * math.pi)], axis=1)
        wear.paint(ribbon(coil, size * (0.34 * (1 - t) + 0.04), size * (0.30 * (1 - t) + 0.04), (0, 1, 0), 6), color, place=place)
    for i, side in ((3, 1), (-3, -1)):
        base = seat(i, 0.0018, 0.0)
        for points in ([(0, 0, 0), (side * 0.002, 0.009, 0), (side * 0.0045, 0.0180, 0.001)], [(side * 0.0018, 0.008, 0), (side * 0.0070, 0.0120, 0.001), (side * 0.0095, 0.0165, 0.001)],
                       [(side * 0.0030, 0.0125, 0), (side * -0.0010, 0.0160, 0.002), (side * -0.0015, 0.0210, 0.002)]):
            line = path_of(points, 3)
            wear.paint(ribbon(line, np.linspace(0.0017, 0.0013, len(line)), np.linspace(0.0017, 0.0013, len(line)), (1, 0, 0), 5), "mercan", place=base)
    return wear.done()


COSTUMES = {
    "tavsan_bere": bunny_beanie, "ayicik_baslik": bear_bonnet, "cilek_sapka": strawberry_hat, "kurbaga_sapka": frog_hat, "mantar_sapka": mushroom_hat,
    "melek_halesi": halo, "tek_boynuz": unicorn, "ari_anteni": bee_antennae, "cadi_sapkasi": witch_hat, "kocaman_fiyonk": giant_bow,
    "kedi_kulaklik": cat_headphones, "civciv": chick, "mandalina": tangerine, "uyku_basligi": sleep_cap, "deniz_taci": sea_crown,
}
