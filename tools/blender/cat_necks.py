"""Kedinin kawaii boyunlukları. Araçlar cat_wear.py, üretim make_cat_costumes.py içindedir."""

import math

import numpy as np

import make_cat_body as cat
from cat_wear import (Place, Wear, bead, bell, bone_weights, bounds, crowding, facing, feathers, flower, fluff, formed, gradient, heart_line, hit, hoop,
                      leaf, loop_bow, mix, oval, pom, press, puffy, ribbon, smax, smoothstep, spun, star_line, strawberry, unit)
from make_cat_body import NECK, NECK_PRESS, NECK_WAY, THROAT, NeckRing, at_point, on_neck, soft_body


def band(wear, ring, wide, thick, color=None, material=None, sides=8, power=3.0):
    """Boynu saran kuşak; derinin paylarını aldığı için boyunla birlikte kıvrılır."""
    outline = oval(thick, wide, power, sides)
    shape = hoop(ring.path, ring.outs, outline)
    weights = np.repeat(bone_weights(ring.path), sides, axis=0)
    if color:
        wear.paint(shape, color, weights)
    else:
        s, c = ring.around(shape[0])
        wear.cloth(shape, material, weights, chart=(s, c, np.tile(outline[:, 1], len(ring.path)), 0.045), edge=0.01)


def throat(ring, lift=0.0, angle=0.0, drop=0.0):
    """Gırtlaktaki süs yeri: dışa bakan eksenler ve o noktanın kemik payları."""
    point, axes = ring.at(math.radians(angle))
    return Place(point + axes[:, 2] * lift - axes[:, 1] * drop, axes), at_point(point)


def hanging(place, lean):
    """Askıdaki süs yerçekimiyle aşağı bakar: lean 0 göğse yaslı, 1 dik."""
    down = facing(unit(mix(place.axes[:, 2], np.array((0, 1.0, 0.0)), lean)))
    return Place(place.at, down)


def link(wear, place, size, weights, color="altin_tatli"):
    turn = np.arange(12) * 2 * math.pi / 12
    wear.paint(hoop(np.stack([0 * turn, size * np.sin(turn), size * np.cos(turn)], axis=1), np.stack([0 * turn, np.sin(turn), np.cos(turn)], axis=1), oval(size * 0.24, size * 0.24, 2, 5)), color, weights, place)


def bell_ribbon():
    """Çıngıraklı kurdele: gırtlakta kocaman saten fiyonk, altında çıngırak."""
    wear = Wear()
    ring = NeckRing(0.0040, count=56)
    band(wear, ring, 0.0052, 0.0016, material="dokuma_1")
    place, hold = throat(ring, 0.0085)
    seat = hanging(place, 0.45)
    loop_bow(wear, seat, 0.0350, material="dokuma_1", weights=hold, tall=0.60, deep=0.28, tails=0.0400, count=1100)
    drop = Place(seat.out((0, -0.0215, 0.0060)), seat.axes)
    bell(wear, drop, 0.0094, hold)
    return wear.done(neck=NECK_PRESS)


def cloud_collar():
    """Bulut yaka: boynu saran pamuk gibi topaklar, önünde uyuyan minik bir yıldız ve iki damla."""
    wear = Wear()
    ring = NeckRing(0.0062, -0.002, 72, tilt=0.12)
    sizes = [0.0112, 0.0092, 0.0118, 0.0098]
    puffs = fluff(ring.path, sizes, 22, 11)
    low, high = bounds(ring.path, 0.018)
    shape = formed(puffs, low, high, 0.0013, 2600, lambda x, y, z: cat.body(x, y, z) - 0.0012)
    wear.paint(shape, "pelus_beyaz", bone_weights, shade=crowding(puffs, shape[0], shape[2]) * 0.30,
               tint=lambda v: mix(np.array((0.86, 0.93, 1.00)), np.array((1.00, 0.99, 0.985)), smoothstep(-0.018, 0.000, (v - ring.center) @ ring.way)[:, None]))
    place, hold = throat(ring, 0.0125, drop=0.0050)
    seat = hanging(place, 0.4)
    wear.paint(puffy(star_line(0.0128), 0.0054, 0.0012, 3, 0.45), "isilti", hold, seat)
    for side in (-1, 1):
        t = np.linspace(-1, 1, 7)
        wear.paint(ribbon(np.stack([side * 0.0036 + t * 0.0017, 0.0006 - 0.0012 * (1 - t * t), np.full(7, 0.0055)], axis=1), 0.0005, 0.0006, (0, 1, 0), 4), "goz_siyah", hold, seat)
        wear.paint(bead((side * 0.0058, -0.0020, 0.0048), (0.0015, 0.0010, 0.0005), 3, 7), "yanak", hold, seat)
        drop, held = throat(ring, 0.0100, side * 30, 0.0150)
        water = hanging(drop, 0.5)
        line = np.array([(0, 0.0068, 0), (0, 0.0040, 0), (0, 0.0010, 0), (0, -0.0020, 0), (0, -0.0046, 0)])
        wear.paint(ribbon(line, (0.0006, 0.0018, 0.0033, 0.0038, 0.0022), (0.0005, 0.0015, 0.0026, 0.0029, 0.0018), (1, 0, 0), 9), "gok", held, water, plush=0.0)
    return wear.done(neck={"at": ring.center, "way": ring.way, "half": 0.0110, "fur": 0.20, "bib": (0, 0)})


def lace_zone(x, y, z, long=0.036, waves=22):
    """Dantel yakanın içi (artı): boyundan aşağı long kadar iner, kenarı dilimlidir."""
    down, _ = on_neck((x, y, z))
    q = np.stack([x, y, z], axis=-1) - NECK
    side = np.cross((1.0, 0, 0), NECK_WAY)
    turn = np.arctan2(q @ np.array((1.0, 0, 0)), -(q @ side))
    scallop = np.abs(np.cos(turn * waves / 2)) ** 0.7
    edge = long + 0.0055 * scallop - 0.0055 - down
    return np.minimum(edge, down + 0.004), turn, edge


def lace_collar():
    """Dantel yaka: iki kat dilimli dantel, inci düğme ve ince saten fiyonk."""
    wear = Wear()
    ring = NeckRing(0.0050, count=64)
    for layer, (long, lift, waves, count) in enumerate(((0.0400, 0.0100, 20, 1750), (0.0235, 0.0132, 16, 1100))):
        def middle(x, y, z):
            return soft_body(x, y, z) - lift - 0.0030 * smoothstep(0.012, long, on_neck((x, y, z))[0])

        def field(x, y, z):
            return smax(np.abs(middle(x, y, z)) - 0.0012, -lace_zone(x, y, z, long=long, waves=waves)[0], 0.0010)
        # Altı görünmeyen yerde üçgen harcanmaz; kenar iki yüzlü kalır.
        shape = formed(field, (-0.080, 0.035, 0.100), (0.080, 0.172, 0.266), 0.0011, count,
                       lambda x, y, z: np.maximum(middle(x, y, z) + 0.0002, 0.0040 - lace_zone(x, y, z, long=long, waves=waves)[0]),
                       lambda v: 0.30 + 0.70 * smoothstep(0.007, 0.002, lace_zone(*v.T, long=long, waves=waves)[0]), mirror=True)
        _, turn, edge = lace_zone(*shape[0].T, long=long, waves=waves)
        down = on_neck(shape[0].T)[0]
        # Dantelin gözlerini gölgelendirici kenara uzaklıktan (edge) çizer.
        wear.cloth(shape, "dokuma_1", bone_weights, chart=(np.sin(turn), np.cos(turn), down, 0.0500), edge=edge, shade=np.full(len(shape[0]), 0.10 * (1 - layer)))
    band(wear, ring, 0.0050, 0.0022, color="seker")
    place, hold = throat(ring, 0.0088)
    seat = hanging(place, 0.35)
    loop_bow(wear, seat, 0.0170, "seker", hold, tails=0.0200, count=420)
    wear.paint(bead((0, 0, 0.0050), 0.0040, 6, 10), "inci_beyaz", hold, seat)
    return wear.done(neck={**NECK_PRESS, "half": 0.0060, "bib": (0, 0)}, press=[press(NECK - NECK_WAY * 0.016, NECK_WAY, 0.020, 0.085, 0.16)])


def heart_locket():
    """Kalp madalyon: altın zincirin ucunda pembe mineli, kanatlı kalp."""
    wear = Wear()
    ring = NeckRing(0.0060, -0.004, 240, tilt=0.32)
    # Zincir: birbirine geçen baklalar yerine inci dizisi kadar sık oval halkalar
    lengths = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(ring.path, axis=0), axis=1))])
    total, count = lengths[-1], 54
    for k in range(count):
        i = min(int(np.searchsorted(lengths, k * total / count)), 239)
        ahead = unit(ring.path[(i + 1) % 240] - ring.path[i - 1])
        out = unit(ring.outs[i])
        axes = np.stack([ahead, np.cross(out, ahead), out], axis=1)
        wear.paint(bead(ring.path[i], (0.0031, 0.0017, 0.0017) if k % 2 else (0.0024, 0.0024, 0.0011), 4, 6, axes), "altin_tatli", at_point(ring.path[i]))
    place, hold = throat(ring, 0.0030)
    seat = hanging(place, 0.35)
    link(wear, Place(seat.out((0, -0.0030, 0.0004)), seat.axes), 0.0032, hold)
    heart = Place(seat.out((0, -0.0185, 0.0010)), seat.axes)
    wear.paint(puffy(heart_line(0.0150, 34), 0.0050, 0.0034, 3, 0.42, (0, 0.0016)), "altin_tatli", hold, heart)
    wear.paint(puffy(heart_line(0.0118, 32), 0.0040, 0.0, 3, 0.55, (0, 0.0014)), ((0.98, 0.50, 0.66), 0.10, 0.0), hold, Place(heart.out((0, 0.0002, 0.0034)), heart.axes))
    wear.paint(bead((-0.0040, 0.0052, 0.0066), (0.0020, 0.0013, 0.0008), 4, 7), "sut", hold, heart, glow=0.4)
    for side in (-1, 1):
        wing = Place(heart.out((side * 0.0120, 0.0030, -0.0006)), heart.axes)
        feathers(wear, wing, 0.0170, side, [(3, 44, -18, 1.0, 0.18)], "sut", hold)
    return wear.done(neck={"at": ring.center, "way": ring.way, "half": 0.0026, "fur": 0.45, "bib": (0, 0)})


def flower_lei():
    """Çiçek kolye: boynu saran tombul çiçekler ve yapraklar."""
    wear = Wear()
    ring = NeckRing(0.0095, -0.004, 72, tilt=0.26)
    colors = [("seker", "limonata"), ("sut", "ordek"), ("limonata", "turuncu"), ("lavanta", "limonata"), ("seftali", "sut"), ("bebek_mavi", "limonata")]
    count = 14
    rng = np.random.default_rng(4)
    for k in range(count):
        i = int(round(k * 72 / count)) % 72
        point, axes = ring.at(ring.turn[i])
        front = 0.5 + 0.5 * math.cos(ring.turn[i])
        size = 0.0118 + 0.0034 * front
        axes = spun(axes, rng.uniform(0, 72))
        out = axes[:, 2]
        up = ring.way * (1 if k % 2 else -1)
        seat = Place(point + up * 0.0026, facing(unit(out + up * 0.30), axes[:, 1]))
        color, heart = colors[k % len(colors)]
        flower(wear, seat, size, color, heart, 5, at_point(ring.path[i]), high=0.34, count=20)
    for k in range(count):
        i = int(round((k + 0.5) * 72 / count)) % 72
        point, axes = ring.at(ring.turn[i])
        for way in (-1, 1):
            if (k + way) % 3:
                continue
            leaf(wear, point - axes[:, 2] * 0.0030, unit(axes[:, 1] * way + axes[:, 0] * 0.4), axes[:, 2], 0.0150, "yaprak_acik" if k % 2 else "yaprak", at_point(ring.path[i]), bend=0.2)
    return wear.done(neck={"at": ring.center, "way": ring.way, "half": 0.0080, "fur": 0.25, "bib": (0, 0)})


def fish_tag():
    """Balık künyeli tasma: nane yeşili tasmada gülümseyen balık ve minik bir çıngırak."""
    wear = Wear()
    ring = NeckRing(0.0042, count=64)
    band(wear, ring, 0.0058, 0.0019, material="dokuma_1")
    for slide in (-1, 1):
        path = ring.path + ring.outs * 0.0012 + ring.way * slide * 0.0056
        wear.paint(hoop(path, ring.outs, oval(0.0010, 0.0010, 2, 5)), "sut", np.repeat(bone_weights(ring.path), 5, axis=0))
    for k in range(10):
        a = 48 + k * 29.3
        seat, hold = throat(ring, 0.0018, a)
        wear.paint(puffy(heart_line(0.0033, 14), 0.0012, 0.0, 1, 0.5, (0, 0.0004)), "sut", hold, seat)
    place, hold = throat(ring, 0.0024)
    seat = hanging(place, 0.30)
    link(wear, Place(seat.out((0, -0.0050, 0.0010)), seat.axes), 0.0034, hold)
    fish = Place(seat.out((0, -0.0195, 0.0014)), spun(seat.axes, 8))
    # Gövde ve kuyruk tek dış hat
    t = np.linspace(0.42, 2 * math.pi - 0.42, 26)
    outline = np.concatenate([np.stack([-0.0026 - 0.0142 * -np.cos(t) * -1, 0.0098 * np.sin(t)], axis=1), [(0.0195, -0.0088), (0.0212, -0.0060), (0.0178, 0.0), (0.0212, 0.0060), (0.0195, 0.0088)]])
    outline[:26, 0] = -0.0030 + 0.0142 * np.cos(t)
    wear.paint(puffy(outline, 0.0046, 0.0036, 3, 0.42, (-0.0030, 0)), "altin_tatli", hold, fish)
    inner = np.stack([-0.0036 + 0.0106 * np.cos(np.linspace(0, 2 * math.pi, 25)[:-1]), 0.0070 * np.sin(np.linspace(0, 2 * math.pi, 25)[:-1])], axis=1)
    wear.paint(puffy(inner, 0.0032, 0.0, 2, 0.5), ((0.98, 0.62, 0.66), 0.12, 0.0), hold, Place(fish.out((0, 0, 0.0030)), fish.axes))
    wear.paint(bead((-0.0082, 0.0018, 0.0058), (0.0016, 0.0018, 0.0008), 4, 8), "goz_siyah", hold, fish)
    wear.paint(bead((-0.0086, 0.0024, 0.0065), (0.0006, 0.0006, 0.0003), 3, 5), "sut", hold, fish, glow=0.4)
    for x in (-0.0016, 0.0022):
        s = np.linspace(-1, 1, 6)
        wear.paint(ribbon(np.stack([x + 0.0014 * (1 - s * s), 0.0036 * s, 0.0062 - 0.0014 * s * s], axis=1), 0.0004, 0.0005, (1, 0, 0), 4), "sut", hold, fish)
    return wear.done(neck=NECK_PRESS)


def pompom_scarf():
    """Ponponlu atkı: iki kat kalın örgü, önünden sarkan iki kocaman ponpon."""
    wear = Wear()
    sides = 10
    for slide, lift, tilt in ((-0.0070, 0.0080, 0.12), (0.0065, 0.0072, -0.04)):
        ring = NeckRing(lift, slide, 56, tilt=tilt)
        # Kalın burgu: kesit yol boyunca hafifçe nefes alır.
        shape = hoop(ring.path, ring.outs, oval(0.0092, 0.0112, 2.2, sides))
        angle = np.tile(np.arange(sides) * 2 * math.pi / sides, 56)
        base = np.repeat(ring.path, sides, axis=0)
        twist = np.repeat(ring.turn, sides) * 9
        verts = base + (shape[0] - base) * (1.0 + 0.07 * np.cos(angle * 2 - twist))[:, None]
        length = np.repeat(np.arange(56) / 56 * 0.248, sides)
        verts = np.concatenate([verts, verts[:sides]])
        faces = shape[1].copy()
        wrap = (faces.max(axis=1) >= 55 * sides) & (faces.min(axis=1) < sides)
        faces[wrap] = np.where(faces[wrap] < sides, faces[wrap] + 56 * sides, faces[wrap])
        normals = cat.vertex_normals(verts, faces)
        turn = np.concatenate([angle, angle[:sides]])
        weights = np.repeat(bone_weights(ring.path), sides, axis=0)
        wear.cloth((verts, faces, normals), "dokuma_1", np.concatenate([weights, weights[:sides]]),
                   chart=(np.sin(turn), np.cos(turn), np.concatenate([length, np.full(sides, 0.248)]), 0.0102), shade=np.maximum(0, -np.cos(turn)) * 0.8)
    ring = NeckRing(0.0080, -0.0070, 56, tilt=0.12)
    for side, long in ((1, 0.030), (-1, 0.018)):
        point, axes = ring.at(math.radians(side * 14))
        start = point + axes[:, 2] * 0.0040
        # İp göğsün üstünden iner.
        line = []
        for t in np.linspace(0, 1, 8):
            at = start + np.array((side * 0.006 * t, 0.010 * t, -(0.006 + long) * t))
            for _ in range(20):
                at = at + np.array((0, 1.0, 0)) * np.clip(0.0125 - soft_body(*at), 0, 0.004)
            line.append(at)
        line = np.array(line)
        hold = at_point(line[2])
        wear.paint(ribbon(line, 0.0040, 0.0040, (1, 0, 0), 7), "sut", hold, plush=1.0)
        pom(wear, Place(line[-1] + (0, 0.0035, -0.0110)), 0.0160, "sut", hold, rows=15, tufts=60, seed=5 + side)
    return wear.done(neck={"at": NECK, "way": NECK_WAY, "half": 0.0190, "fur": 0.12, "bib": (0, 0)})


def strawberry_bib():
    """Çilekli mendil: fırfırlı kenarlı pembe pötikare önlük, üstünde üç kabarık çilek."""
    wear = Wear()
    ring = NeckRing(0.0064, count=44)

    def bib(x, y, z):
        """Yuvarlak uçlu önlük; içeride artı. Yanlarda boynun çevresini dolandığı için genişliği yay boyunca ölçülür."""
        down, front = on_neck((x, y, z))
        across = np.arctan2(x, np.maximum(front, 1e-4)) * 0.046
        below, above = np.maximum(down - 0.008, 0), np.minimum(down - 0.008, 0)
        round_ = 0.0520 - np.sqrt((across * 1.12) ** 2 + below ** 2 * 0.92 + above ** 2 * 0.2)
        # Üst köşeleri de yuvarlaktır; şeridin altında biter.
        return np.where(front > 0, -smax(-round_, -(down + 0.0060), 0.0080), -1.0), down

    def lift(x, y, z):
        return 0.0098 + 0.0032 * smoothstep(0.004, 0.030, on_neck((x, y, z))[0])

    def sheet(x, y, z):
        return smax(np.abs(soft_body(x, y, z) - lift(x, y, z)) - 0.0010, -bib(x, y, z)[0], 0.0010)

    def frill(x, y, z):
        zone, down = bib(x, y, z)
        along = np.arctan2(x, down - 0.008)
        wave = 0.0022 * np.sin(along * 30) * smoothstep(0.004, -0.006, zone)
        edge = smax(zone - 0.0030, -zone - 0.0078 - 0.0010 * np.cos(along * 30), 0.0008)
        return smax(np.abs(soft_body(x, y, z) - lift(x, y, z) + 0.0002 - wave) - 0.0009, smax(edge, 0.0040 - down, 0.0020), 0.0008)
    low, high = (-0.066, 0.045, 0.082), (0.066, 0.172, 0.215)
    shape = formed(sheet, low, high, 0.0011, 850, lambda x, y, z: soft_body(x, y, z) - lift(x, y, z) + 0.0004, mirror=True)
    zone, down = bib(*shape[0].T)
    wear.cloth(shape, "dokuma_1", bone_weights, chart=(shape[0][:, 0], 1.0, down, 1.0), edge=0.02)
    shape = formed(frill, low, high, 0.0010, 1300)
    along = np.arctan2(shape[0][:, 0], on_neck(shape[0].T)[0] - 0.008)
    wear.paint(shape, "sut", bone_weights, shade=0.35 * (0.5 - 0.5 * np.sin(along * 30)))
    band(wear, ring, 0.0056, 0.0026, color="cilek", sides=8, power=2.4)
    surface = lambda x, y, z: soft_body(x, y, z) - lift(x, y, z) - 0.0010  # noqa: E731
    for x, down, size, spin in ((0.0, 0.0400, 0.0082, 0), (0.0195, 0.0225, 0.0068, -14), (-0.0195, 0.0225, 0.0068, 14)):
        start = NECK - NECK_WAY * down + (x, 0, 0)
        point = hit(surface, start, THROAT, 0.08)
        out = unit(gradient(surface, point[None]))[0]
        seat = Place(point + out * size * 0.05, spun(facing(out, NECK_WAY), spin) @ np.diag((1, 1, 0.55)))
        strawberry(wear, seat, size, at_point(point), seeds=4, leaves=3, stem=False, count=230)
    # Ensede minik fiyonk
    place, hold = throat(ring, 0.0055, 180)
    loop_bow(wear, place, 0.0190, "cilek", hold, count=340)
    return wear.done(neck={**NECK_PRESS, "half": 0.0065, "bib": (0, 0)}, press=[press((0, 0.150, 0.150), (0, 0.72, 0.42), 0.060, 0.054, 0.10)])


COSTUMES = {
    "cingirakli_kurdele": bell_ribbon, "bulut_yaka": cloud_collar, "dantel_yaka": lace_collar, "kalp_madalyon": heart_locket,
    "cicek_kolye": flower_lei, "balik_kunye": fish_tag, "ponpon_atki": pompom_scarf, "cilek_mendil": strawberry_bib,
}
