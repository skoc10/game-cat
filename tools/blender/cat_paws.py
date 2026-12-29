"""Kedinin pati parçaları: çorap, patik, çizme, eldiven. Araçlar cat_wear.py, üretim make_cat_costumes.py içindedir.

Her parça bir ayağı giydiren işlevdir ve iki kez üretilir: gövdenin dört ayağına (COSTUMES, iskeletli) ve oyuncunun
gözünün önündeki patiye (PAWS, iskeletsiz: kostum_<ad>_pati.glb). Foot ikisinin farkını gizler.
"""

import math

import numpy as np

import make_cat_body as cat
from cat_wear import (HERE, Cone, Ellipsoid, Place, Shape, Wear, bead, facing, fluff, gradient, heart_line, hit, hoop, laid, loop_bow, oval, path_of, piece,
                      press, puffy, ribbon, slim, smax, smin, sprinkle, spun, star_line, unit)
from make_cat_body import SIDES, at_point, bone_weights, joint

X = np.array((1.0, 0.0, 0.0))


class Foot:
    """Giydirilecek pati.

    skin derinin uzaklık alanı, center ayağın ortası, size ayağın yarı ölçüleri, line parmak ucundan bileğe giden orta
    çizgi, cut parçanın bittiği düzlem (nokta, bacağa çıkan yön), look ve up üstteki süsün baktığı ve yukarı saydığı yön.
    """

    def __init__(self, skin, center, size, line, cut, look, up, soft=None, hold=None, floor=None, fine=1.0):
        self.skin, self.center, self.size, self.floor, self.fine = skin, np.asarray(center, float), np.asarray(size, float), floor, fine
        self.line = path_of(line, 12)
        self.cut_at, self.cut_way = np.asarray(cut[0], float), unit(cut[1])
        self.look, self.up, self.soft, self.hold = unit(look), unit(up), soft, hold

    def count(self, triangles):
        return int(triangles * self.fine)

    def inside(self, x, y, z):
        """Bileğe giden düzleme uzaklık; parçanın içinde artı."""
        return -sum((v - a) * w for v, a, w in zip((x, y, z), self.cut_at, self.cut_way))

    def shell(self, lift, grow=(0.0, 0.0, 0.0), shift=(0.0, 0.0, 0.0), soft=0.008):
        """Parmak araları dolmuş, tabanı düz ayak kılıfı."""
        mitten = Ellipsoid(self.center + shift, self.size + grow)

        def field(x, y, z):
            d = smin(self.skin(x, y, z) - lift, mitten(x, y, z), soft)
            return d if self.floor is None else smax(d, self.floor - z, 0.0030)
        return field

    def closed(self, field, corner=0.0010):
        return lambda x, y, z: smax(field(x, y, z), -self.inside(x, y, z), corner)

    def mesh(self, field, count, voxel=0.0011, detail=None):
        """Bilekte açık kılıfın örgüsü."""
        reach = self.size + 0.016
        low, high = self.center - reach, self.center + reach
        ends = np.array([self.cut_at + X * 0.028 + np.array((0, 0.0, 0.004)), self.cut_at - X * 0.028 - np.array((0, 0.030, 0.0)), self.cut_at + (0, 0.022, 0.004)])
        low, high = np.minimum(low, ends.min(axis=0)), np.maximum(high, ends.max(axis=0))
        return slim(self.closed(field), low, high, voxel, self.count(count), lambda x, y, z: self.inside(x, y, z) - 0.0004, detail)

    def around(self, points):
        """İlmek düzeni: orta çizginin çevresindeki yön, parmak ucundan bileğe uzaklık, yarıçap."""
        line = self.line
        far = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))])
        ways = unit(np.gradient(line, axis=0))
        apart = np.linalg.norm(points[:, None] - line[None], axis=2)
        near = np.exp(-((apart - apart.min(axis=1, keepdims=True)) / 0.0035))
        near /= near.sum(axis=1, keepdims=True)
        way = unit(near @ ways)
        middle = near @ line
        over = unit(np.cross(way, X))
        # Uçların dışında da uzaklık yürümeye devam eder.
        along = near @ far + np.einsum("ij,ij->i", points - middle, way)
        return points[:, 0] - middle[:, 0], np.einsum("ij,ij->i", points - middle, over), along, 0.0215

    def spot(self, field, lean=0.0, side=0.0, spin=0.0, lift=0.0):
        """Üstteki süs yeri: lean yukarıya (bileğe ya da parmaklara), side sağa kayma payı."""
        way = unit(self.look + self.up * lean + np.cross(self.up, self.look) * side)
        # Uzaktan başlanırsa arka ayakta uyluğa takılır.
        point = hit(field, self.center, way, 0.034)
        out = unit(gradient(field, point[None]))[0]
        return Place(point + out * lift, spun(facing(out, self.up), spin))

    def ring(self, field, back=0.0, lift=0.0, count=20):
        """Kılıfı bilek düzlemine koşut saran yol; back düzlemden geriye (ayağa doğru) uzaklık."""
        center = self.cut_at - self.cut_way * back
        side = unit(np.cross(self.cut_way, X))
        turn = np.arange(count) * 2 * math.pi / count
        outs = np.outer(np.cos(turn), X) + np.outer(np.sin(turn), side)
        path = np.array([hit(field, center, out, 0.045) for out in outs])
        return path + outs * lift, outs

    def cuff(self, wear, field, color, wide=0.0036, thick=0.0021, back=0.0014, lift=0.0002, count=18, sides=7, **more):
        """Bilekteki kıvrık kenar."""
        path, outs = self.ring(field, back, lift, self.count(count) if self.fine > 1 else count)
        shape = hoop(path, outs, oval(thick, wide, 2.4, sides))
        wear.paint(shape, color, self.soft, **more)

    def paint(self, wear, shape, color, place=HERE, **more):
        wear.paint(shape, color, self.hold, place, **more)


def feet():
    """Gövdenin dört ayağı."""
    made = []
    for tag in SIDES:
        w, t = joint(f"paw_{tag}"), joint(f"toe_{tag}")
        for center, cut, line in (
                (w + (0, 0.0125, -0.0175), ((w[0], 0.0925, 0.0425), (0, -0.12, 1.0)), [(0, 0.0300, -0.0040), (0, 0.0080, -0.0010), (0, -0.0110, 0.0070), (0, -0.0140, 0.0290)]),
                (t + (0, 0.0140, 0.0005), ((t[0], -0.1290, 0.0425), (0, -0.30, 1.0)), [(0, 0.0300, -0.0040), (0, 0.0080, -0.0010), (0, -0.0120, 0.0060), (0, -0.0290, 0.0270)])):
            made.append(Foot(cat.body, center, (0.0222, 0.0268, 0.0158), [center + np.array(p) for p in line], cut, (0, 0.72, 0.69), (0, -0.69, 0.72),
                             bone_weights, at_point(center + (0, 0.006, 0)), 0.0005))
    return made


def hand():
    """Birinci şahıstaki pati (make_cat.py): parmaklar +Y'yi gösterir. Süslerin yukarısı oyuncuya göredir."""
    skin = Shape(Ellipsoid((0, 0, 0), (0.0200, 0.0215, 0.0135)))
    for x, y, spread in ((-0.0140, 0.0125, 0.244), (-0.0049, 0.0190, 0.07), (0.0049, 0.0190, -0.07), (0.0140, 0.0125, -0.244)):
        turn = np.array(((math.cos(spread), -math.sin(spread), 0), (math.sin(spread), math.cos(spread), 0), (0, 0, 1)))
        skin.add(Ellipsoid((x, y, -0.0015), (0.0064, 0.0108, 0.0086), turn), 0.0040)
    skin.add(Cone((0, -0.022, 0.004), (0, 0.0, 0.001), 0.0142, 0.0125), 0.006)
    skin.add(Cone((0, -0.060, 0.006), (0, -0.022, 0.004), 0.0140, 0.0142), 0.002)
    line = [(0, 0.0290, -0.0010), (0, 0.0060, 0.0), (0, -0.0200, 0.0040), (0, -0.0420, 0.0050)]
    return Foot(skin, (0, 0.0020, 0.0), (0.0208, 0.0268, 0.0140), line, ((0, -0.0200, 0.0040), (0, -1.0, 0.10)), (0, -0.14, 0.99), (0, 0.99, 0.14), fine=2.0)


HAND_END = 0.0200
"""Birinci şahıstaki parçanın bittiği yer (Godot z'si): saatin kayışı hemen arkasındadır."""


def worn(dress, toes=False):
    """Bir ayağı giydiren işlevden dört ayaklı kostüm ve birinci şahıs modeli."""
    def body():
        wear = Wear()
        for foot in feet():
            dress(wear, foot)
        strips = [press(foot.center + (0, 0.002, 0.004), (0, 0, 1.0), 0.0235, 0.041, 0.30 if toes else 0.0) for foot in feet()]
        return wear.done(press=strips, sole=not toes)

    def paw():
        wear = Wear()
        dress(wear, hand())
        return wear.done(cover=[-0.0105 if toes else -1.0, HAND_END], sole=not toes)
    return body, paw


def tiny_face(wear, foot, field, seat, size, beak=False):
    """Az üçgenli yüz: iki göz, yanaklar, burun ve ağız. size gözler arasının yarısı."""
    def put(shape, color, **more):
        foot.paint(wear, laid(field, seat, shape), color, **more)
    round_ = 1 if foot.fine > 1 else 0
    big = size * 0.36
    for side in (-1, 1):
        put(bead((side * size, 0, 0.0002), (big, big * 1.16, big * 0.55), 4 + round_, 8 + 2 * round_), "goz_siyah")
        put(bead((side * size - big * 0.28, big * 0.42, big * 0.52), (big * 0.36, big * 0.36, big * 0.20), 3, 6), "sut", glow=0.35)
        put(bead((side * size * 1.62, -size * 0.50, 0.0), (big * 0.92, big * 0.60, big * 0.22), 3, 8), "yanak")
    if beak:
        return
    put(bead((0, -size * 0.18, 0.0), (big * 0.52, big * 0.38, big * 0.50), 3, 7), "seker")
    t = np.linspace(-1, 1, 7)
    put(ribbon(np.stack([t * size * 0.44, -size * 0.46 - size * 0.16 * np.abs(np.sin(t * math.pi)), np.full(7, big * 0.12)], axis=1), big * 0.17, big * 0.20, (0, 1, 0), 4), "kakao")


def sock(wear, foot, field, count, toe=None, deep=0.0040):
    """Örgü çorap; toe verilirse parmak ucu o renkte dikilir."""
    verts, faces, normals = foot.mesh(field, count)
    if toe:
        level = foot.around(verts)[2] - deep
        points, triangles = cat.trim(verts, faces, -level)
        wear.paint((points, triangles, unit(gradient(field, points))), toe, foot.soft, plush=1.0)
        verts, faces = cat.trim(verts, faces, level)
        normals = unit(gradient(field, verts))
    return wear.keep(piece((verts, faces, normals), "dokuma_1", foot.soft or "head", chart=foot.around(verts), edge=0.03, shade=0.0))


def striped_sock(wear, foot):
    """Çizgili çorap: pembe beyaz örgü, kalın süt beyazı kenar, bileğinde minik fiyonk."""
    field = foot.shell(0.0020, (0.0022, 0.0040, 0.0018), (0, 0.0030, 0.0004))
    sock(wear, foot, field, 560)
    foot.cuff(wear, field, "sut", 0.0046, 0.0026, 0.0026, plush=1.0)
    seat = foot.spot(field, 0.62 if foot.fine == 1 else -0.62, lift=0.0024)
    if foot.fine > 1:
        # Oyuncunun baktığı yanda, bileğin üstünde
        point = hit(field, foot.cut_at - foot.cut_way * 0.0085, (0, 0, 1.0), 0.05)
        seat = Place(point + (0, 0, 0.0030), facing((0, -0.30, 0.95), (0, 1.0, 0.3)))
    loop_bow(wear, seat, 0.0098, "cilek", foot.hold, count=foot.count(150), deep=0.40)


def bunny_slipper(wear, foot):
    """Tavşanlı pembe patik: pelüş, bileği kabarık beyaz kürk, burnunda uyanık bir tavşan yüzü ve iki kulak."""
    field = foot.shell(0.0030, (0.0044, 0.0074, 0.0040), (0, 0.0040, 0.0014), 0.010)
    wear.paint(foot.mesh(field, 430), "pelus_pembe", foot.soft, plush=1.0)
    # Bileğin çevresinde bulut gibi kürk
    path, _ = foot.ring(foot.shell(0.0020), 0.0006, 0.0014, 24)
    long = np.linalg.norm(np.roll(path, -1, axis=0) - path, axis=1).sum()
    tuft = fluff(path, 0.0056, round(long / 0.0100), seed=4, jitter=0.06)
    low, high = path.min(axis=0) - 0.0080, path.max(axis=0) + 0.0080
    wear.solid(tuft, low, high, 0.0011, foot.count(250), "sut", weights=foot.soft, plush=1.0, shade=0.6, hidden=lambda x, y, z: foot.skin(x, y, z) + 0.0004)
    seat = foot.spot(field, -0.06)
    tiny_face(wear, foot, field, seat, 0.0078)
    right = np.cross(foot.up, foot.look)
    # Gövdede kulaklar öne eğiktir; dik dursalar uzun paçanın içinden geçerlerdi.
    seat_up, lean = (0.62, (0.62, 0.70)) if foot.fine > 1 else (0.24, (0.34, 0.92))
    for side in (-1, 1):
        root = hit(field, foot.center, foot.look * 0.80 + foot.up * seat_up + right * side * 0.36, 0.036)
        way = unit(foot.up * lean[0] + foot.look * lean[1] + right * side * 0.34)

        def along(t):
            t = np.asarray(t, float)[:, None]
            return root - way * 0.0030 + way * 0.0270 * t + right * side * 0.0050 * t * t
        foot.paint(wear, ribbon(along((0, 0.22, 0.44, 0.66, 0.86, 1)), (0.0040, 0.0055, 0.0063, 0.0060, 0.0044, 0.0018), 0.0030, right, 7), "pelus_pembe", plush=1.0)
        # İç kulak yaprak gibidir: iki ucu incelip yuvarlanır.
        toward = unit(np.cross(right, way))
        toward = toward if toward @ foot.look > 0 else -toward
        foot.paint(wear, ribbon(along((0.20, 0.30, 0.50, 0.74, 0.86)) + toward * 0.0022, (0.0010, 0.0026, 0.0036, 0.0028, 0.0008), 0.0014, right, 5), "seker", plush=1.0)


class Moon:
    """Tombul hilal: ortası kalın, uçları yuvarlak bir yay. Yüzü üstüne top() ile oturur."""
    RADIUS, FAT, SPAN = 0.0080, 0.0044, 2.0

    def width(self, t):
        return self.FAT * np.sqrt(np.clip(1 - np.abs(t) ** 2.2, 0.02, 1))

    def shape(self, steps, sides):
        t = np.linspace(-1, 1, steps)
        out = np.stack([-np.cos(t * self.SPAN), np.sin(t * self.SPAN), 0 * t], axis=1)
        wide = self.width(t)
        return ribbon(out * self.RADIUS + np.outer(wide, (0, 0, 0.40)), wide, wide * 0.66, out, sides)

    def top(self, x, y):
        """(x, y) noktasında ayın yüzünün yüksekliği."""
        wide = self.width(np.arctan2(y, -x) / self.SPAN)
        off = (np.hypot(x, y) - self.RADIUS) / wide
        return wide * (0.40 + 0.66 * np.sqrt(np.clip(1 - off * off, 0, 1)))


def night_sock(wear, foot):
    """Ay yıldızlı çorap: gece mavisi kumaşta yıldızlar, üstünde uyuyan sarı bir ay; kenarı limon sarısı, burnu lavanta."""
    field = foot.shell(0.0020, (0.0022, 0.0040, 0.0018), (0, 0.0030, 0.0004))
    cloth = sock(wear, foot, field, 560, "lavanta")
    foot.cuff(wear, field, "limonata", 0.0036, 0.0023, 0.0018, plush=1.0)
    moon, close = Moon(), foot.fine > 1
    seat = foot.spot(field, -0.04, spin=-18)
    sprinkle(cloth, 0.0125, 0.0036, up=foot.up, clear=lambda points: np.min([
        np.linalg.norm(points - seat.at, axis=1) - 0.0125, foot.inside(*points.T) - 0.0045, foot.around(points)[2] - 0.0045], axis=0))
    foot.paint(wear, laid(field, seat, moon.shape(17 if close else 9, 10 if close else 6)), "isilti", plush=0.4, glow=0.08)
    star = puffy(star_line(0.0044, steps=2 if close else 1) + (0.0058, 0.0004), 0.0026, 0.0008 if close else 0.0, 2 if close else 1, 0.45)
    if close:
        star[0][:, 2] += 0.0007
    foot.paint(wear, laid(field, seat, star), "isilti", plush=0.4, glow=0.08)
    # Uyuyan yüzü: kapalı göz ve pembe yanak
    t = np.linspace(-1, 1, 5)
    x, y = -0.0082 + t * 0.0018, 0.0016 - 0.0010 * (1 - t * t)
    foot.paint(wear, laid(field, seat, ribbon(np.stack([x, y, moon.top(x, y) + 0.0001], axis=1), 0.0004, 0.0004, (0, 1, 0), 4)), "kakao")
    foot.paint(wear, laid(field, seat, bead((-0.0064, -0.0022, moon.top(-0.0064, -0.0022)), (0.0014, 0.0010, 0.0004), 3, 6)), "yanak")


def duck_boot(wear, foot):
    """Ördekli yağmur botu: parlak sarı lastik, turuncu kalın taban ve gaga, arkasında çekme halkası."""
    slope = foot.cut_way
    shaft = Cone(foot.cut_at - slope * 0.016, foot.cut_at + slope * 0.006, 0.0212 if foot.fine == 1 else 0.0180, 0.0232 if foot.fine == 1 else 0.0192)
    base = foot.shell(0.0024, (0.0048, 0.0084, 0.0044), (0, 0.0046, 0.0022), 0.010)
    field = lambda x, y, z: smin(base(x, y, z), shaft(x, y, z), 0.008)  # noqa: E731
    yellow, orange = ((1.00, 0.84, 0.30), 0.20, 0.0), ((1.00, 0.62, 0.26), 0.32, 0.0)
    floored = field if foot.floor is None else lambda x, y, z: smax(field(x, y, z), foot.floor + 0.0030 - z, 0.0020)
    wear.paint(foot.mesh(floored, 430), yellow, foot.soft, plush=0.0)
    foot.cuff(wear, floored, "sut", 0.0026, 0.0024, 0.0010, count=16, sides=5, plush=0.0)
    # Taban: ayağın dış hattını izleyen kalın lastik
    turn = np.arange(foot.count(18)) * 2 * math.pi / foot.count(18)
    outs = np.stack([np.sin(turn), np.cos(turn), 0 * turn], axis=1)
    level = foot.center + (0, 0.0040, -foot.size[2] * 0.62)
    path = np.array([hit(field, level, out, 0.044) for out in outs])
    foot.paint(wear, hoop(path + outs * 0.0002, outs, oval(0.0026, 0.0044, 3.0, 6)), orange, plush=0.0)
    seat = foot.spot(field, -0.02)
    tiny_face(wear, foot, field, seat, 0.0086, beak=True)
    # Gaga: iki yassı dudak, üstteki öne taşar
    for y, wide, tall, deep in ((-0.0040, 0.0066, 0.0030, 0.0054), (-0.0066, 0.0050, 0.0022, 0.0038)):
        foot.paint(wear, laid(field, seat, bead((0, y, 0.0006), (wide, tall, deep), 4 + 2 * (foot.fine > 1), 9)), orange, plush=0.0)
    # Çekme halkası: bileğin arkasında
    down = unit(np.cross(X, slope))
    down = down if down[1] < 0 or abs(down[1]) < 0.2 else -down
    if foot.fine == 1:
        root = hit(field, foot.cut_at - slope * 0.0050, (0, -1.0, 0), 0.05)
        line = path_of([root + (0, 0.0010, -0.0040), root + (0, -0.0050, 0.0010), root + (0, -0.0046, 0.0070), root + (0, 0.0012, 0.0080)], 2)
        wear.paint(ribbon(line, 0.0026, 0.0011, X, 5), orange, foot.soft, plush=0.0)


def mitten(wear, foot):
    """Parmaksız örgü eldiven: parmaklar açıkta, iki kenarı kabarık lastik, üstünde kalp."""
    field = foot.shell(0.0024, (0.0006, -0.0040, 0.0012), (0, -0.0030, 0.0002), 0.006)
    front = foot.center + ((0, 0.0150, 0) if foot.fine == 1 else (0, 0.0005, 0))
    open_ = lambda x, y, z: smax(field(x, y, z), (y - front[1]) + 0.10 * (z - front[2]), 0.0010)  # noqa: E731
    verts, faces, normals = foot.mesh(open_, 420)
    seen = (verts[:, 1] - front[1]) + 0.10 * (verts[:, 2] - front[2]) < -0.0004
    verts, faces, normals = cat.compact(verts, faces[seen[faces].any(axis=1)], normals)
    wear.keep(piece((verts, faces, normals), "dokuma_1", foot.soft or "head", chart=foot.around(verts), edge=0.03, shade=0.0))
    foot.cuff(wear, field, "sut", 0.0042, 0.0025, 0.0024, plush=1.0)
    # Parmakların çıktığı kenar
    turn = np.arange(foot.count(20)) * 2 * math.pi / foot.count(20)
    way = unit((0, 1.0, 0.10))
    outs = np.outer(np.cos(turn), X) + np.outer(np.sin(turn), np.cross(X, way))
    path = np.array([hit(field, front, out, 0.028) for out in outs])
    if foot.floor is not None:
        path[:, 2] = np.maximum(path[:, 2], foot.floor + 0.0020)
    wear.paint(hoop(path, outs, oval(0.0020, 0.0030, 2.4, 6)), "sut", foot.soft, plush=1.0)
    seat = foot.spot(field, 0.30 if foot.fine == 1 else -0.72)
    foot.paint(wear, laid(field, seat, puffy(heart_line(0.0074 if foot.fine == 1 else 0.0062, 22) + (0, 0.0004), 0.0036, 0.0, 2, 0.45)), "cilek", plush=0.8)


COSTUMES, PAWS = {}, {}
for _name, _dress, _toes in (("cizgili_corap", striped_sock, False), ("pembe_patik", bunny_slipper, False), ("ay_yildiz_corap", night_sock, False),
                             ("yagmur_botu", duck_boot, False), ("eldiven", mitten, True)):
    COSTUMES[_name], PAWS[_name] = worn(_dress, _toes)
