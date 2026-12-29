"""Kedinin kawaii kıyafetleri. Araçlar cat_wear.py, üretim make_cat_costumes.py içindedir."""

import math

import numpy as np

import kawaii
import make_cat_body as cat
from cat_wear import (HERE, Ellipsoid, Place, Shape, Wear, bead, bounds, calm, cloud_line, crowding, even, facing, flower, fluff, formed, gradient, heart_line,
                      hit, hoop, laid, loop_bow, make_turn, mix, oval, path_of, piece, pom, press, puffy, ribbon, slim, smax, smile, smin, smoothstep,
                      sprinkle, spun, star_line, unit)
from make_cat_body import NECK, NECK_WAY, NECKLINE, SIDES, Cut, NeckRing, at_point, cloth_shares, cuffs, dressed, waist

UPPER = (-0.108, -0.150, 0.026), (0.108, 0.162, 0.270)
WHOLE = (-0.108, -0.205, 0.026), (0.108, 0.162, 0.270)
# Tam tulumun arka düzlemi kedinin gerisindedir; hiçbir yeri kesmez.
BEHIND = (0, -0.60, 0.150), (0, 1.0, 0.0)


def suit_shares(points):
    """Kumaşın payları; paçalar parmaklarla kıpırdamaz."""
    weights = cloth_shares(points)
    for tag in SIDES:
        foot, toe = cat.BONES.index(f"foot_{tag}"), cat.BONES.index(f"toe_{tag}")
        weights[:, foot] += weights[:, toe]
        weights[:, toe] = 0.0
    return weights


def seam(x, y, z, kind):
    """Kolun ve paçanın gövdeye dikildiği kemer biçimli çizgi: uzva düşen yer artı."""
    if kind == "front":
        middle, top, low, wide, tall = np.interp(z, [0.034, 0.096, 0.146], [0.094, 0.080, 0.086]), 0.112, (0.092, 0.118), 0.046, 0.060
        inner = mix(-0.020, 0.0170, smoothstep(*low, z))
    else:
        middle, top, low, wide, tall = np.interp(z, [0.040, 0.104, 0.156], [-0.128, -0.092, -0.112]), 0.122, (0.095, 0.125), 0.053, 0.062
        inner = mix(-0.020, 0.0140, smoothstep(*low, z))
    across = np.minimum(np.abs(x) - 0.046, 0) / (0.046 - inner)
    return (1.0 - np.sqrt(across ** 2 + ((y - middle) / wide) ** 2 + (np.maximum(z - top, 0) / tall) ** 2)) * 0.030


def chart_of(points, kind, neck):
    """İlmek düzeni: gövdede yakadan geriye, bacakta aşağıdan yukarı."""
    x, y, z = points.T
    side = np.sign(x)
    if kind == "front":
        return x - side * 0.0405, y - np.interp(z, [0.034, 0.096, 0.146], [0.094, 0.080, 0.086]), 1.0 + z, 0.0255
    if kind == "back":
        return x - side * 0.0435, y - np.interp(z, [0.040, 0.104, 0.156], [-0.128, -0.092, -0.112]), 1.0 + z, 0.0275
    at, down = np.asarray(neck[0], float), unit(neck[1])
    a = np.maximum((points - at) @ down, 0)
    # Yakanın yayı geriye gittikçe gövdeye dik düzlemlere döner.
    row = mix(a, 0.118 - y, smoothstep(0.03, 0.10, a))
    # Sağrı kutba doğru daralır; sıralar da aynı oranda sıklaşınca yıldız yıldız kalır, yalnızca küçülür.
    round_ = np.clip((-0.118 - y) / 0.074, 0, 0.96)
    row = np.where(y < -0.118, 0.236 + 0.061 * np.arctanh(round_), row)
    return x, z - (0.150 + 0.62 * np.maximum(y - 0.045, 0)), row, 0.0610


def suit(wear, cut, gap, count, roll=0.0, puff=0.0, extra=None, limbs=None, whole=False, tail=False, flat=0.0045, split=False):
    """Bedeni saran kumaş. gap deriden uzaklığı, roll kıvrık kenarın kalınlığı, puff kenarın gerisindeki bolluk.

    Desenli kumaş (split) kol ve paça dikişlerinden bölünür, her parçanın deseni kendi çevresinde döner; limbs verilirse
    kollar ve paçalar o malzemededir. whole arka bacakları da örter. Döner: kumaşın uzaklık alanı.
    """
    def over(x, y, z, inside):
        wide = gap(x, y, z, inside) if callable(gap) else gap
        return dressed(x, y, z) - wide - puff * smoothstep(0.009, 0.028, inside)

    def field(x, y, z):
        inside = cut(x, y, z)
        d = over(x, y, z, inside)
        if roll:
            total = smin(smax(d, 0.0010 - inside, 0.0015), np.hypot(d + roll * 0.35, inside - roll) - roll, 0.0030)
        else:
            total = smax(d, 0.0004 - inside, flat)
        return extra(x, y, z, total) if extra else total

    def detail(points):
        fine = smoothstep(0.010, 0.004, cut(*points.T))
        if limbs:
            # Kol ve paça başka renktedir; dikiş çizgisi köşeli görünmesin.
            front, back = seam(*points.T, "front"), seam(*points.T, "back") if whole else -1.0
            fine = np.maximum(fine, smoothstep(0.0040, 0.0012, np.abs(np.maximum(front, back))))
        return 0.24 + 0.50 * fine
    low, high = WHOLE if whole else UPPER
    verts, faces, _ = slim(field, low, high, 0.0012, count, lambda x, y, z: cat.body(x, y, z) - 0.0012, detail, mirror=True)
    halves = [("trunk", None)]
    if split or limbs:
        front = seam(*verts.T, "front")
        back = seam(*verts.T, "back") if whole else np.full(len(verts), -1.0)
        if limbs:
            # Paçanın dikişi kalçanın arkasında yüzeye neredeyse teğettir; yumuşatılmazsa iki rengin sınırı tırtıklanır.
            back = calm(back, faces, 16)
        halves = [("trunk", -np.maximum(front, back)), ("front", front)] + ([("back", back)] if whole else [])
    for kind, level in halves:
        points, triangles = (verts, faces) if level is None else cat.trim(verts, faces, level)
        inside = cut(*points.T)
        # Örgü seyrek olduğundan yönler geniş bir komşuluktan alınır; yoksa kenarın arkasındaki ince oluk leke leke görünür.
        normals = unit(gradient(field, points, 0.0024))
        # Kenarın iç yüzü karanlıktır; kumaş böyle ince görünür.
        hollow = 2.0 * smoothstep(-0.0016, -0.0040, over(*points.T, inside)) * (inside < 0.006)
        shade = np.maximum(calm(crowding(field, points, normals) * smoothstep(0.002, 0.014, inside), triangles) * 0.65, hollow)
        wear.keep(piece((points, triangles, normals), limbs if limbs and kind != "trunk" else "dokuma_1", suit_shares,
                        chart=chart_of(points, kind, cut.planes[0]), edge=inside, shade=shade))
    props = cut.props()
    if whole:
        props["tail"] = tail
    wear.extras["clothes"] = props
    # Sırta takılan parça kumaşın üstüne otursun diye kumaşın sırttaki kalınlığı
    skin, cloth = hit(cat.body, (0, -0.030, 0.150), (0, 0, 1.0)), hit(field, (0, -0.030, 0.150), (0, 0, 1.0))
    if cloth[2] > skin[2]:
        wear.extras["thick"] = float(cloth[2] - skin[2])
    return field


def tail_ring(wear, color, radius=0.0030, along=0.010, lift=0.0125):
    """Tulumun kuyruk deliğini çeviren yumuşak halka."""
    turn = np.arange(16) * 2 * math.pi / 16
    side = np.array((1.0, 0, 0))
    up = np.cross(cat.TAIL_WAY, side)
    outs = np.outer(np.cos(turn), side) + np.outer(np.sin(turn), up)
    center = cat.TAIL_START + cat.TAIL_WAY * along
    far = np.full(16, 0.02)
    for _ in range(50):
        far += (lift - cat.GROUPS["tail"](*(center + outs * far[:, None]).T)) * 0.6
    path = center + outs * far[:, None]
    wear.paint(hoop(path, outs, oval(radius, radius * 1.3, 2.0, 5)), color, np.repeat(cat.bone_weights(path), 5, axis=0))


def strap(field, points, lift=0.0010, count=10):
    """Verilen kabaca noktalardan geçen, kumaşın üstüne yatmış yol: (yol, dışa yönler)."""
    path = even(path_of(points, 6), count)
    for _ in range(40):
        path = path - unit(gradient(field, path)) * np.clip(field(*path.T) - lift, -0.004, 0.004)[:, None] * 0.7
    return path, unit(gradient(field, path))


def on_back(field, y, x=0.0, lift=0.0, spin=0.0, ahead=(0, 1.0, 0)):
    """Sırtın tepesindeki süs yeri: yerel y başa bakar."""
    point = hit(field, (x * 0.6, y, 0.150), (x, 0, 0.085), 0.12)
    out = unit(gradient(field, point[None]))[0]
    return Place(point + out * lift, spun(facing(out, ahead), spin)), at_point(point, suit_shares)


def on_side(field, side, y, z, lift=0.0, spin=0.0):
    """Böğürdeki süs yeri: yerel y yukarı."""
    point = hit(field, (0, y, z), (side, 0, 0.10), 0.12)
    out = unit(gradient(field, point[None]))[0]
    return Place(point + out * lift, spun(facing(out, (0, 0, 1.0)), spin)), at_point(point, suit_shares)


def on_chest(field, degrees, lift=0.0, x=0.0):
    """Göğüsteki süs yeri: önden aşağı doğru açı; yerel y yukarı bakar."""
    point, axes = cat.on_front(field, degrees)
    out = axes[:, 2]
    if x:
        point = hit(field, point - out * 0.03 + (x, 0, 0), unit(out + np.array((x * 12, 0, 0))), 0.05)
        out = unit(gradient(field, point[None]))[0]
    return Place(point + out * lift, facing(out)), at_point(point, suit_shares)


def ruff(wear, radius, count, color, lift=0.0060, slide=-0.0150, target=760, seed=3, tilt=0.05, shade=0.6):
    """Yakayı saran yumuşak topaklar."""
    ring = NeckRing(lift, slide, 60, tilt=tilt)
    puffs = fluff(ring.path, radius, count, seed)
    low, high = bounds(ring.path, (max(radius) if not np.isscalar(radius) else radius) * 1.5)
    shape = formed(puffs, low, high, 0.0013, target, lambda x, y, z: cat.body(x, y, z) - 0.001)
    wear.paint(shape, color, suit_shares, HERE, crowding(puffs, shape[0], shape[2]) * shade, plush=1.0)


def settled(field, points, lift=0.0, rounds=50):
    """Noktaları kumaşın yüzeyine indirir (lift kadar üstüne)."""
    points = np.asarray(points, float)
    for _ in range(rounds):
        points = points - unit(gradient(field, points)) * np.clip(field(*points.T) - lift, -0.004, 0.004)[:, None] * 0.7
    return points


def opening(field, cut, start, count, step=0.0016, smooth=8):
    """Kumaşın ağzındaki kapalı çizgi (kol evi): start'tan başlayıp kenarı izler. Döner: (noktalar, dışa yönler)."""
    def onto(at, rounds=4):
        for _ in range(rounds):
            spot = at[None]
            ways = np.concatenate([gradient(field, spot), gradient(cut, spot)])
            off = np.array((field(*at), cut(*at)), float)
            at = at - np.clip(ways.T @ np.linalg.solve(ways @ ways.T + 1e-3 * np.eye(2), off), -0.004, 0.004) * 0.9
        return at, unit(np.cross(*ways))
    at, way = onto(np.asarray(start, float), 40)
    path = [at]
    for _ in range(400):
        at, ahead = onto(at + way * step)
        way = ahead if ahead @ way > 0 else -ahead
        path.append(at)
        if len(path) > 30 and np.linalg.norm(at - path[0]) < step * 0.9:
            break
    path = even(np.array(path + path[:1]), count * 3 + 1)[:-1]
    for _ in range(smooth):
        path = path * 0.5 + (np.roll(path, 1, axis=0) + np.roll(path, -1, axis=0)) * 0.25
    # Yumuşatma çizgiyi içeri çeker; seçilen noktalar kenara geri oturtulur.
    path = np.array([onto(at, 8)[0] for at in path[::3]])
    return path, unit(gradient(field, path))


def frill(wear, path, outs, ways, long, waves, color, wave=0.24, turn=0.0, sparkle=0.4, root=None):
    """Kumaşın ağzına dikilmiş dalgalı fırfır. ways fırfırın uzandığı yöndür; dalga ona dik kabarır, yüzü outs yönüne bakar.
    root: kumaşın üstündeki dikiş çizgisi; fırfır oradan başlayınca kumaşın kenarını örter."""
    count = len(path)
    up = unit(np.cross(np.roll(path, -1, axis=0) - np.roll(path, 1, axis=0), ways))
    outs = np.where(((up * outs).sum(axis=1) < 0)[:, None], -up, up)
    around_ = np.arange(count) * 2 * math.pi / count
    long = np.broadcast_to(long, count)
    rows = []
    for t, side in ((0.0, 1), (0.5, 1), (1.0, 1), (0.0, -1)) if root is None else ((-1, 1), (0.0, 1), (1.0, 1), (0.0, -1)):
        if t < 0:
            rows.append(root)
            continue
        bend = np.sin(around_ * waves + turn) * wave * long * t
        rows.append(path + ways * (long * t)[:, None] + outs * (bend + 0.0016 * math.sin(math.pi * min(t, 0.9)) + side * 0.0007)[:, None])
    verts = np.concatenate(rows)
    faces = np.array([f for i in range(3) for s in range(count) for a, b in [(i * count + s, i * count + (s + 1) % count)] for f in ((a, b, b + count), (a, b + count, a + count))])
    normals = cat.vertex_normals(verts, faces)
    if (normals[count:2 * count] * outs).sum() < 0:
        faces, normals = faces[:, ::-1], -normals
    fold = np.tile(0.5 - 0.5 * np.sin(around_ * waves + turn), 4) * np.repeat([0.5, 0.3, 0.12, 0.5], count)
    wear.paint((verts, faces, normals), (cat.shapes.PALETTE[color][0], 0.55, 0.0), suit_shares, HERE, fold, plush=0.25, sparkle=sparkle)


def cuff_rings(wear, z, color, radius=0.0036, front=True, back=False, lift=0.0075, sides=5, wide=None, plush=None, count=20):
    """Kolun ve paçanın ağzındaki halkalar."""
    for tag, side in SIDES.items():
        for name, on in ((f"front_{tag}", front), (f"back_{tag}", back)):
            if not on:
                continue
            limb = cat.GROUPS[name]
            center = np.array((side * (0.0405 if name[0] == "f" else 0.0435), np.interp(z, [0.034, 0.096], [0.094, 0.080]) if name[0] == "f" else np.interp(z, [0.040, 0.104], [-0.128, -0.092]), z))
            turn = np.arange(count) * 2 * math.pi / count
            ways = np.stack([np.cos(turn), np.sin(turn), 0 * turn], axis=1)
            far = np.full(count, 0.02)
            for _ in range(50):
                far += (lift - limb(*(center + ways * far[:, None]).T)) * 0.6
            path = center + ways * far[:, None]
            shape = hoop(path, ways, oval(radius, wide or radius, 2.4, sides))
            wear.paint(shape, color, np.repeat(suit_shares(path), sides, axis=0), HERE, plush=plush)


def hood_down(big=1.0, drop=0.0):
    """Arkaya atılmış kapüşon: ensenin gerisinde sırta yaslanan yassı torba, ağzı enseye bakar."""
    ring = NeckRing(0.0100, -0.0170, 48)
    roll = Shape().chain(np.concatenate([ring.path, ring.path[:1]]), np.full(49, 0.0040), 0.0)
    hood = Shape(Ellipsoid((0, 0.0580 - drop, 0.2275), (0.0460 * big, 0.0360 * big, 0.0185), make_turn(-24)))
    hood.add(Ellipsoid((0, 0.0300 - drop, 0.2180), (0.0230 * big, 0.0230 * big, 0.0125), make_turn(-10)), 0.018)
    hood.cut(Ellipsoid((0, 0.0830, 0.2460), (0.0390, 0.0270, 0.0105), make_turn(-34)), 0.004)
    return hood, roll


# --- Kazaklar ve üstlükler ---

def heart_sweater():
    """Kalpli kazak: boğazlı, yumuşacık örgü; sırtında kocaman peluş kalp."""
    wear = Wear()
    cut = Cut(NECKLINE, waist(-0.060), cuffs(0.050))
    ring = NeckRing(0.0088, -0.0085, 48)
    collar = Shape().chain(np.concatenate([ring.path, ring.path[:1]]), np.full(49, 0.0068), 0.0)
    field = suit(wear, cut, 0.0072, 2500, 0.0034, 0.0032, lambda x, y, z, total: smin(total, collar(x, y, z), 0.003), split=True)
    heart = puffy(heart_line(0.0300, 40), 0.0090, 0.0, 4, 0.55, (0, 0.0035))
    place, _ = on_back(field, -0.012)
    seats = [on_side(field, side, 0.020, 0.140, spin=side * 12)[0] for side in (-1, 1)]
    sprinkle(wear.joined(), 0.0250, 0.0072, clear=lambda at: np.min([np.linalg.norm(at - spot.at, axis=1) - wide for spot, wide in
                                                                     ((place, 0.0290), (seats[0], 0.0125), (seats[1], 0.0125))], axis=0))
    wear.paint(laid(field, place, heart), "seker", suit_shares, HERE, plush=1.0)
    for seat in seats:
        wear.paint(laid(field, seat, puffy(heart_line(0.0125, 24), 0.0044, 0.0, 2, 0.5, (0, 0.0015))), "cilek", suit_shares, HERE, plush=1.0)
    return wear.done()


def rainbow_sweater():
    """Gökkuşağı kazak: kalın renkli çizgiler, sırtında gülümseyen pamuk bulut."""
    wear = Wear()
    cut = Cut(NECKLINE, waist(-0.064), cuffs(0.048))
    field = suit(wear, cut, 0.0074, 2500, 0.0036, 0.0050, split=True)
    place, _ = on_back(field, 0.004)
    cloud = puffy(cloud_line(0.0620, 0.0380, 46), 0.0105, 0.0, 4, 0.42)
    wear.paint(laid(field, place, cloud), "pelus_beyaz", suit_shares, HERE)
    puffed = lambda x, y, z: field(x, y, z) - 0.0098  # noqa: E731
    seat = Place(place.out((0, -0.0030, 0)), place.axes)
    smile(wear, puffed, seat, 0.0095, suit_shares)
    return wear.done()


def bunny_hoodie():
    """Tavşan hoodie: arkaya atılmış kapüşonundan iki uzun kulak sarkar, önünde ponponlu ipler, eteğinde pamuk kuyruk."""
    wear = Wear()
    cut = Cut(NECKLINE, waist(-0.066), cuffs(0.049))
    hood, roll = hood_down()
    field = suit(wear, cut, 0.0076, 2900, 0.0036, 0.0034, lambda x, y, z, total: smin(smin(total, hood(x, y, z), 0.006), roll(x, y, z), 0.002))
    for side in (-1, 1):
        line = []
        for y, x in zip(np.linspace(0.056, -0.052, 11), np.interp(np.linspace(0, 1, 11), [0, 0.4, 1], [0.0150, 0.0240, 0.0300])):
            point = hit(field, (side * x * 0.8, y, 0.150), (side * x * 0.2, 0, 0.09), 0.14)
            line.append(point + unit(gradient(field, point[None]))[0] * 0.0032)
        line = even(line, 12)
        t = np.linspace(0, 1, 12)
        size = np.sqrt(np.clip(1 - (np.maximum(t - 0.62, 0) / 0.385) ** 2, 0.004, 1)) * mix(0.62, 1.0, smoothstep(0, 0.6, t))
        wear.paint(ribbon(line, 0.0125 * size, 0.0036 * (0.5 + 0.5 * size), (1, 0, 0), 8), "pelus_beyaz", suit_shares)
        out = unit(gradient(field, line))
        wear.paint(ribbon(line + out * 0.0024, 0.0078 * size * np.clip(t / 0.10, 0.2, 1), 0.0020 * (0.4 + 0.6 * size), (1, 0, 0), 6), "seker", suit_shares, plush=1.0)
        # Önden sarkan kapüşon ipi
        cord = [on_chest(field, degrees, 0.0016, side * x)[0].at for degrees, x in ((4, 0.0120), (12, 0.0135), (20, 0.0145), (28, 0.0150))]
        wear.paint(ribbon(path_of(cord, 2), 0.0014, 0.0014, (1, 0, 0), 5), "sut", suit_shares)
        pom(wear, Place(cord[-1] + (0, 0.0040, -0.0050)), 0.0070, "seker", at_point(cord[-1], suit_shares), rows=7, tufts=22)
    place, hold = on_back(field, -0.074, lift=0.0050)
    pom(wear, place, 0.0170, "pelus_beyaz", hold, rows=11, tufts=48)
    return wear.done()


def sailor_top():
    """Denizci üstlüğü: arkası kare, önü üçgen inen şeritli yaka ve kocaman fiyonk."""
    wear = Wear()
    cut = Cut(NECKLINE, waist(-0.050), cuffs(0.076))

    def loose(x, y, z, inside):
        return 0.0060 + 0.0030 * smoothstep(0.045, 0.0, inside) * smoothstep(0.075, 0.105, np.abs(z - 0.180) + 0.02)
    field = suit(wear, cut, loose, 1900)

    # Yaka ızgara gibi örülür: içte yaka ağzı ve göğüsteki V, dışta omuzların üstünden sırttaki kareye giden kenar.
    def under(x, y, z):
        return dressed(x, y, z) - loose(x, y, z, 1.0)
    across = np.cross((1.0, 0, 0), NECK_WAY)

    def at_neck(turn, down):
        return hit(under, NECK - NECK_WAY * down, np.array((math.sin(turn), 0, 0)) - across * math.cos(turn))

    def line_of(corners, radii):
        """Köşeleri yuvarlanmış, kumaşa inmiş çizgi."""
        made = [corners[0]]
        for before, at, after, radius in zip(corners, corners[1:], corners[2:], radii):
            a, b = at + unit(before - at) * radius, at + unit(after - at) * radius
            made += [(1 - t) ** 2 * a + 2 * t * (1 - t) * at + t * t * b for t in np.linspace(0, 1, 7)]
        return settled(under, even(np.array(made + [corners[-1]]), 160))

    def turn_of(points):
        q = points - NECK
        return np.arctan2(np.maximum(q[:, 0], 0), -(q @ across))
    shoulder, corner = at_neck(1.42, 0.0400), hit(under, (0.032, -0.018, 0.150), (0.021, 0, 0.08), 0.12)
    outer = line_of([at_neck(0.0, 0.0680), shoulder, corner, hit(under, (0, -0.018, 0.150), (0, 0, 1.0), 0.12)], (0.024, 0.009))
    inner = np.concatenate([line_of([at_neck(0.0, 0.0440), at_neck(0.95, 0.0125)], ()), [at_neck(t, 0.0125) for t in np.linspace(0.97, math.pi, 60)]])
    # Sütunlar dış kenarda eşit aralıklıdır; köşede sıklaşır.
    far = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(outer, axis=0), axis=1) + 0.0030 * (np.linalg.norm(outer[1:] - corner, axis=1) < 0.010))])
    picked = np.array([np.interp(np.linspace(0, far[-1], 23), far, outer[:, i]) for i in range(3)]).T
    turns = turn_of(picked)
    starts = np.array([np.interp(turns, turn_of(inner), inner[:, i]) for i in range(3)]).T
    fold = smoothstep(0.90, 1.05, turns)[:, None]
    rows = [settled(under, starts - NECK_WAY * 0.0066 * fold) + 0, settled(under, starts - NECK_WAY * 0.0008 * fold)]
    lifts = [mix(-0.0010, -0.0050, fold), mix(0.0006, -0.0012, fold)]
    for part, high in ((0.04, 0.0020), (0.20, 0.0036), (0.52, 0.0034), (0.78, 0.0034), (0.93, 0.0028), (1.0, 0.0006), (1.0, -0.0010)):
        rows.append(settled(under, mix(starts, picked, part)))
        lifts.append(np.full((len(turns), 1), high))
    points = np.concatenate([row + unit(gradient(under, row)) * lift for row, lift in zip(rows, lifts)])
    border = np.min(np.linalg.norm(points[:, None] - outer[None], axis=2), axis=1)
    columns = len(turns)
    faces = np.array([face for r in range(len(rows) - 1) for c in range(columns - 1) for k in [r * columns + c] for face in ((k, k + 1, k + columns + 1), (k, k + columns + 1, k + columns))])
    for side in (-1, 1):
        wear.cloth((points * (side, 1, 1), faces if side > 0 else faces[:, ::-1]), "dokuma_2", suit_shares, chart=(points[:, 0], 1.0, points[:, 1], 1.0), edge=border)
    place, hold = on_chest(field, 27, 0.0062)
    loop_bow(wear, place, 0.0250, "cilek", hold, tails=0.0280, count=520)
    star, held = on_back(field, 0.018, lift=0.0032)
    wear.paint(puffy(star_line(0.0098), 0.0036, 0.0006, 2, 0.45), "isilti", held, star)
    return wear.done()


def butterfly_vest():
    """Kelebek yelek: kapitone lila yelek, yakası tüylü; sırtına kelebekler konmuş."""
    wear = Wear()
    cut = Cut(NECKLINE, waist(-0.054), cuffs(0.0720), hole=0.0410)
    field = suit(wear, cut, 0.0086, 1560, 0.0030, 0.0020)
    ruff(wear, [0.0074, 0.0060, 0.0070], 33, "pelus_beyaz", 0.0085, -0.0120, 620, 5)
    for side in (-1, 1):
        path, outs = opening(lambda x, y, z: dressed(x, y, z) - 0.0082, lambda x, y, z: cut(x, y, z) - 0.0028, (side * 0.075, 0.086, 0.150), 32)
        wear.paint(hoop(path, outs, oval(0.0034, 0.0038, 2, 5)), "sut", np.repeat(suit_shares(path), 5, axis=0), plush=0.5)
    for y, x, size, spin, colors in ((0.010, 0.012, 0.0230, 24, ("seker", "pudra")), (-0.026, -0.018, 0.0185, -30, ("bebek_mavi", "gok")), (0.036, -0.032, 0.0145, -14, ("limonata", "seftali"))):
        place, hold = on_back(field, y, x, 0.0030, spin)
        butterfly(wear, place, size, colors, hold)
    # Önünde iki kalp düğme
    for degrees in (10, 28):
        place, hold = on_chest(field, degrees, 0.0004)
        wear.paint(puffy(heart_line(0.0066, 18), 0.0030, 0.0, 2, 0.5, (0, 0.0008)), "altin_tatli", hold, place)
    return wear.done()


def butterfly(wear, place, size, colors, weights, raise_=26):
    """Konmuş kelebek: kanatları hafif açık."""
    for side in (-1, 1):
        turn = Place(place.at, place.axes @ make_turn(0, side * -raise_))
        for (x, y, wide, tall, tilt), color in zip(((0.56, 0.36, 0.50, 0.42, 24), (0.44, -0.34, 0.36, 0.32, -30)), colors):
            a = np.arange(10) * 2 * math.pi / 10
            c, s = math.cos(math.radians(tilt)), math.sin(math.radians(tilt))
            u, v = wide * np.cos(a) * size, tall * np.sin(a) * size
            line = np.stack([side * (x * size + u * c - v * s), y * size + u * s + v * c], axis=1)
            wear.paint(puffy(line, size * 0.12, size * 0.03, 2, 0.4), color, weights, turn)
            wear.paint(bead((side * x * size * 1.12, y * size * 1.08, size * 0.115), (size * 0.16, size * 0.14, size * 0.04), 3, 7), "sut", weights, turn)
    wear.paint(bead((0, 0, size * 0.10), (size * 0.10, size * 0.44, size * 0.11), 5, 7), "kakao", weights, place)
    for side in (-1, 1):
        wear.paint(ribbon([(0, size * 0.38, size * 0.12), (side * size * 0.14, size * 0.62, size * 0.20), (side * size * 0.26, size * 0.74, size * 0.20)], size * 0.030, size * 0.030, (0, 0, 1), 4), "kakao", weights, place)


# --- Kostümler ---

def bee_suit():
    """Arı kostümü: tombul sarı kahve çizgili gövde, pamuk yaka, sırtta iki çift zar kanat."""
    wear = Wear()
    cut = Cut(NECKLINE, waist(-0.080, 0.40), cuffs(0.052))
    field = suit(wear, cut, 0.0080, 2220, 0.0036, 0.0075, split=True)
    cuff_rings(wear, 0.0550, ((0.405, 0.300, 0.265), 1.0, 0.0), 0.0034, lift=0.0096, wide=0.0042, sides=4, count=15)
    ruff(wear, [0.0080, 0.0066, 0.0084, 0.0070], 24, "pelus_beyaz", 0.0080, -0.0130, 700, 9)
    for side in (-1, 1):
        for y, long, wide, rise, back in ((0.018, 0.056, 0.0175, 40, 12), (0.000, 0.040, 0.0135, 16, 34)):
            place, hold = on_back(field, y, side * 0.013)
            a, b = math.radians(rise), math.radians(back)
            way = unit(np.array((side * math.cos(a) * math.cos(b), -math.sin(b) * math.cos(a), math.sin(a))))
            t = 1.0 - (1.0 - np.linspace(0, 1, 9)) ** 1.4
            line = place.at - (0, 0, 0.002) + way * long * t[:, None] + np.array((0, 0, 0.006)) * np.sin(math.pi * t)[:, None]
            size = np.sin(math.pi * np.clip(0.05 + 0.93 * t, 0, 1) ** 1.45) ** 0.72
            side_way = unit(np.cross(way, (0, -0.35, 1.0)))
            wear.paint(ribbon(line, wide * size + 0.0008, 0.0015, side_way, 6), ((0.62, 0.86, 1.00), 0.18, 0.0), hold, HERE, material="zar")
            rim = np.concatenate([line + side_way * (wide * size + 0.0008)[:, None], (line - side_way * (wide * size + 0.0008)[:, None])[::-1]])
            wear.paint(ribbon(rim, 0.0011, 0.0011, (0, 0, 1), 4), "bebek_mavi", hold)
    # Göğüste gülümseyen bal damlası
    place, hold = on_chest(field, 24)
    turn = np.arange(26) * 2 * math.pi / 26
    drop = np.stack([0.0124 * np.sin(turn) * np.sin(turn / 2) ** 1.3, 0.0002 + 0.0148 * np.cos(turn)], axis=1)
    wear.paint(laid(field, place, puffy(drop, 0.0050, 0.0, 3, 0.48, (0, -0.0030))), ((1.0, 0.66, 0.20), 0.10, 0.0), suit_shares, HERE)
    smile(wear, lambda x, y, z: field(x, y, z) - 0.0044, Place(place.out((0, -0.0030, 0)), place.axes), 0.0050, suit_shares)
    return wear.done()


def strawberry_romper():
    """Çilek tulumu: çekirdekli tombul gövde, omuzlara dökülen yeşil yapraklar, fırfırlı bilekler."""
    wear = Wear()
    cut = Cut(NECKLINE, waist(-0.074, 0.30), cuffs(0.056))
    field = suit(wear, cut, 0.0080, 2100, 0.0032, 0.0080)
    sprinkle(wear.joined(), 0.0228, 0.0036, lean=8)
    ring = NeckRing(0.0100, -0.0125, 72)
    for k in range(9):
        a = k * 2 * math.pi / 9
        i = int(round(k * 8)) % 72
        front = 0.5 + 0.5 * math.cos(a)
        long = 0.044 - 0.010 * front
        start, out = ring.path[i], ring.outs[i]
        way = unit(-NECK_WAY * 0.9 + out * 0.35)
        line = []
        for t in np.linspace(0, 1, 8):
            at = start + way * long * t
            for _ in range(16):
                at = at - unit(gradient(field, at[None]))[0] * np.clip(field(*at) - 0.0022 - 0.0040 * max(t - 0.7, 0) / 0.3, -0.004, 0.004) * 0.7
            line.append(at)
        line = np.array(line)
        t = np.linspace(0, 1, 8)
        size = np.sin(math.pi * np.clip(0.22 + 0.76 * t, 0, 1) ** 1.15)
        normal = unit(gradient(field, line))
        ways = unit(np.gradient(line, axis=0))
        wear.paint(ribbon(line, 0.0118 * size + 0.0006, 0.0022, np.cross(ways, normal), 6), "yaprak" if k % 2 else "yaprak_acik", suit_shares, plush=0.6)
        wear.paint(ribbon(line[:-1] + normal[:-1] * 0.0018, 0.0007, 0.0007, np.cross(ways, normal)[:-1], 4), "yaprak_koyu", suit_shares)
    # Yakayı kapatan sap rengi halka ve gırtlakta beyaz çiçek
    path = NeckRing(0.0092, -0.0105, 40)
    wear.paint(hoop(path.path, path.outs, oval(0.0036, 0.0036, 2, 6)), "yaprak_acik", np.repeat(suit_shares(path.path), 6, axis=0), plush=0.6)
    point, axes = path.at(0.0)
    flower(wear, Place(point + axes[:, 2] * 0.0034, facing(unit(axes[:, 2] + (0, 0.3, 0)))), 0.0125, "sut", "limonata", weights=at_point(point, suit_shares), count=30)
    cuff_rings(wear, 0.0590, "sut", 0.0030, lift=0.0086)
    return wear.done()


def dinosaur():
    """Dinozor tulumu: nane yeşili, karnı çizgili; ensesinden kuyruğunun ucuna yumuşacık dikenler."""
    wear = Wear()
    cut = Cut(NECKLINE, BEHIND, cuffs(0.050))
    field = suit(wear, cut, 0.0072, 2560, 0.0034, 0.0030, whole=True, tail=True)
    cuff_rings(wear, 0.0530, "limonata", 0.0034, back=True, lift=0.0088, wide=0.0044, sides=4, plush=0.8, count=15)

    # Kuyruk kılıfı
    t = np.linspace(0, 1, 13)
    line = cat.TAIL_START + cat.TAIL_WAY * (0.004 + 0.290 * t)[:, None]
    size = np.interp(t, [0, 0.12, 0.5, 0.85, 1.0], [0.0295, 0.0255, 0.0205, 0.0165, 0.0085])
    tube = ribbon(line, size, size, (1, 0, 0), 12)
    tail_way = cat.TAIL_WAY
    along = np.concatenate([np.repeat(t * 0.290, 12), [0, 0.290]])
    turn = np.concatenate([np.tile(np.arange(12) * 2 * math.pi / 12, 13), [0, 0]])
    wear.cloth(tube, "dokuma_1", cat.bone_weights, chart=(np.cos(turn), np.sin(turn), along, 0.020), edge=0.03)

    # Dikenler: önce sırtta, sonra kuyrukta; ortadakiler büyük
    colors = ("seker", "seftali")
    for k, (y, size) in enumerate(zip(np.linspace(0.066, -0.142, 8), (0.0130, 0.0170, 0.0205, 0.0225, 0.0225, 0.0210, 0.0185, 0.0160))):
        point = hit(field, (0, y, 0.150), (0, 0, 1.0), 0.13)
        out = unit(gradient(field, point[None]))[0]
        spike(wear, point, out, (0, 1.0, 0), size, colors[k % 2], suit_shares)
    out = unit(np.cross((1.0, 0, 0), tail_way))
    for k, (v, size) in enumerate(zip((0.055, 0.100, 0.143, 0.184, 0.222, 0.256), (0.0150, 0.0138, 0.0126, 0.0112, 0.0098, 0.0084))):
        width = np.interp(v / 0.290, t, np.interp(t, [0, 0.12, 0.5, 0.85, 1.0], [0.0295, 0.0255, 0.0205, 0.0165, 0.0085]))
        spike(wear, cat.TAIL_START + tail_way * (0.004 + v) + out * width * 0.96, out, -tail_way, size, colors[k % 2], cat.bone_weights)

    # Karındaki açık renk: yakadan göğsün altına inen altı boğum
    top = next(a for a in np.arange(-70.0, 30.0, 0.5) if cut(*cat.on_front(field, a)[0]) > 0.0016)
    ribs, steps = 6, 4
    t = np.linspace(0, 1, ribs * steps + 1)
    middle = settled(field, even([cat.on_front(field, a)[0] for a in np.linspace(top, 66, 90)], len(t)))
    wide = 0.0330 * np.sqrt(np.clip(1 - (np.maximum(t - 0.42, 0) / 0.59) ** 2, 0.0, 1)) * mix(0.80, 1.0, np.sqrt(np.clip(1 - (1 - np.minimum(t / 0.10, 1)) ** 2, 0, 1)))
    across = np.array((-1.0, -0.90, -0.58, 0.0, 0.58, 0.90, 1.0))
    bump = np.abs(np.sin(t * ribs * math.pi)) ** 0.6
    points = settled(field, (middle[:, None] + (across[None, :] * wide[:, None])[:, :, None] * (1.0, 0, 0)).reshape(-1, 3))
    high = np.where(np.abs(across)[None, :] > 0.95, -0.0008, 0.0012 + 0.0029 * bump[:, None]).ravel()
    points = points + unit(gradient(field, points)) * high[:, None]
    columns = len(across)
    faces = np.array([face for r in range(len(t) - 1) for c in range(columns - 1) for k in [r * columns + c] for face in ((k, k + 1, k + columns + 1), (k, k + columns + 1, k + columns))])
    wear.paint((points, faces), "limonata", suit_shares, HERE, np.repeat(0.42 * (1 - bump) * smoothstep(0, 0.05, t), columns), plush=0.8)
    # Kuyruk boydan boya kılıfın içindedir.
    return wear.done(press=[press(cat.TAIL_START + tail_way * 0.17, tail_way, 0.168, 0.30, 0.0)])


def spike(wear, root, out, ahead, size, color, weights):
    """Yastık gibi yumuşak diken: geriye doğru yatık."""
    # Yandan görünüş: yerel x geriye, y dışa
    line = np.array(kawaii.yuvarla([(-size * 0.78, -size * 0.30), (size * 0.78, -size * 0.30), (size * 0.34, size * 1.12)], 0.30, 2))
    back = -np.asarray(ahead, float)
    axes = np.stack([unit(back), unit(out), unit(np.cross(back, out))], axis=1)
    if np.linalg.det(axes) < 0:
        axes[:, 2] *= -1
    wear.paint(puffy(line, size * 0.36, size * 0.36, 2, 0.42), color, weights, Place(root, axes), plush=1.0)


def star_pajamas():
    """Yıldızlı pijama: bebe yakalı, yıldız düğmeli; arkasında iki düğmeli kapak, kuyruğun çevresinde yumuşak halka."""
    wear = Wear()
    cut = Cut(NECKLINE, BEHIND, cuffs(0.049))

    def loose(x, y, z, inside):
        strip = smoothstep(0.0095, 0.0075, np.abs(x)) * smoothstep(0.045, 0.060, y) * smoothstep(0.182, 0.170, z)
        return 0.0080 + 0.0026 * smoothstep(0.030, 0.0, z - 0.050) + 0.0011 * strip
    field = suit(wear, cut, loose, 2150, whole=True)

    # Bebe yaka: önde ve ensede ayrılan iki yuvarlak yaprak. Izgara gibi örülür; kenarı düzgün, ortası yastık gibi olur.
    def share(turn):
        """Yaprağın boyu: gırtlağa ve enseye yaklaşınca yuvarlanarak kısalır."""
        return np.sqrt(np.clip(1.0 - (np.clip(0.62 - turn, 0, 1) / 0.56) ** 2, 0, 1)) * np.sqrt(np.clip(1.0 - (np.clip(turn - 2.45, 0, 1) / 0.62) ** 2, 0, 1))
    across = np.cross((1.0, 0, 0), NECK_WAY)

    def outside(points):
        """Yakanın yapraklarına uzaklık (yaklaşık)."""
        q = points - NECK
        return -(q @ NECK_WAY) - 0.0130 - 0.0230 * share(np.arctan2(np.abs(q[:, 0]), -(q @ across)))

    def under(x, y, z):
        # Kumaşın yakada kesilmemiş hali; yaprak yaka ağzının üstünden içeri kıvrılır.
        return dressed(x, y, z) - loose(x, y, z, 1.0)
    turns = 0.075 + 2.980 * (1 - np.cos(np.linspace(0, math.pi, 19))) / 2
    # Satır: boyun boyunca başladığı yer, yaprağın boyundan aldığı pay, kumaştan yüksekliği
    rows = ((0.0195, 0.0, -0.0050), (0.0132, 0.0, -0.0014), (0.0120, 0.02, 0.0014), (0.0130, 0.14, 0.0034), (0.0130, 0.45, 0.0037), (0.0130, 0.76, 0.0035),
            (0.0130, 0.94, 0.0023), (0.0130, 1.0, -0.0004))
    for side in (-1, 1):
        points = []
        for start, part, high in rows:
            for t in turns:
                spot = hit(under, NECK - NECK_WAY * (start + 0.0230 * share(t) * part), np.array((side * math.sin(t), 0, 0)) - across * math.cos(t))
                points.append(spot + unit(gradient(under, spot[None]))[0] * high * (min(1.0, 0.35 + share(t)) if high > 0 else 1.0))
        columns = len(turns)
        faces = np.array([face for r in range(len(rows) - 1) for c in range(columns - 1) for k in [r * columns + c] for face in ((k, k + 1, k + columns + 1), (k, k + columns + 1, k + columns))])
        wear.paint((np.array(points), faces if side > 0 else faces[:, ::-1]), ((1.00, 0.985, 0.975), 0.88, 0.0), suit_shares, HERE, plush=0.35)
    for degrees in (12, 28, 44):
        place, hold = on_chest(field, degrees, 0.0004)
        wear.paint(puffy(star_line(0.0060, steps=1), 0.0028, 0.0, 2, 0.45), "limonata", hold, place)

    # Arkadaki kapak: kendi düz deseni ve beyaz biyesi var
    out = unit((0, -0.88, -0.24))
    seat = Place(hit(field, (0, -0.120, 0.150), out, 0.12), facing(out))

    def hatch(x, y, z):
        """Köşeleri yuvarlak kapağın içi artı."""
        u, v = ((x - seat.at[0]) * way[0] + (y - seat.at[1]) * way[1] + (z - seat.at[2]) * way[2] for way in seat.axes[:, :2].T)
        return -cat.box(u, v, 0 * u, (0.0335 + 0.06 * v, 0.0270, 1.0), 0.0130)

    def clear(points):
        # Yakaya, düğme sırasına, arkadaki kapağa ve kuyruk halkasına yıldız gelmez.
        x, y, z = points.T
        buttons = np.where((y > 0.045) & (z < 0.185), np.abs(x) - 0.0065, 1.0)
        tail = np.linalg.norm(points - cat.TAIL_START - cat.TAIL_WAY * 0.010, axis=1) - 0.0170
        return np.min([outside(points) - 0.001, buttons, np.where(y < -0.10, -hatch(x, y, z) - 0.002, 1.0), tail], axis=0)
    sprinkle(wear.joined(), 0.0270, 0.0064, clear=clear)
    flap = slim(lambda x, y, z: smax(np.abs(field(x, y, z) - 0.0010) - 0.0012, -hatch(x, y, z), 0.0008), (-0.045, -0.205, 0.085), (0.045, -0.120, 0.190), 0.0011, 280,
                lambda x, y, z: field(x, y, z) - 0.0010, mirror=True)
    local = (flap[0] - seat.at) @ seat.axes
    buttons = [seat.out((side * 0.0225, 0.0150, 0)) for side in (-1, 1)]
    sprinkle(wear.cloth(flap, "dokuma_1", suit_shares, HERE, chart=(local[:, 0], 1.0, -local[:, 1], 1.0), edge=0.03), 0.0200, 0.0058, clear=lambda points:
             np.min([hatch(*points.T) - 0.0015] + [np.linalg.norm(points - at, axis=1) - 0.0070 for at in buttons], axis=0))
    line = np.array(kawaii.yuvarla([(-0.0319, -0.0270), (0.0319, -0.0270), (0.0351, 0.0270), (-0.0351, 0.0270)], 0.0130, 4))
    line = even(np.column_stack([np.concatenate([line, line[:1]]), np.zeros(len(line) + 1)]), 37)[:36] + (0, 0, 0.0022)
    rim = laid(field, seat, (line, np.array([(0, 1, 2)]), None))[0]
    outs = unit(gradient(lambda x, y, z: -hatch(x, y, z), rim))
    wear.paint(hoop(rim, outs, oval(0.0018, 0.0016, 2, 5)), "sut", np.repeat(suit_shares(rim), 5, axis=0))
    for side in (-1, 1):
        star = puffy(star_line(0.0066, steps=1), 0.0032, 0.0, 2, 0.45)
        wear.paint(laid(field, seat, (star[0] + (side * 0.0225, 0.0150, 0.0020), star[1], star[2])), "limonata", suit_shares, HERE)
    tail_ring(wear, "sut")
    return wear.done()


def panda_suit():
    """Panda tulumu: ak gövde, koyu kollar ve paçalar; arkaya atılmış kapüşonunda uyuyan bir panda yüzü."""
    wear = Wear()
    cut = Cut(NECKLINE, BEHIND, cuffs(0.050))
    hood, roll = hood_down(1.06)
    field = suit(wear, cut, 0.0078, 2780, 0.0036, 0.0036, lambda x, y, z, total: smin(smin(total, hood(x, y, z), 0.006), roll(x, y, z), 0.002), "dokuma_2", whole=True)
    tail_ring(wear, "pelus_beyaz")
    dark = ((0.272, 0.238, 0.272), 1.0, 0.0)
    cuff_rings(wear, 0.0530, dark, 0.0036, back=True, lift=0.0092, wide=0.0046, sides=4, plush=1.0, count=15)
    for side in (-1, 1):
        point = hit(field, (side * 0.030, 0.052, 0.200), (side * 0.52, 0.10, 0.80), 0.08)
        out = unit(gradient(field, point[None]))[0]
        wear.paint(bead((0, 0, 0.004), (0.0135, 0.0135, 0.0086), 6, 12), dark, at_point(point, suit_shares), Place(point, facing(out, (0, 0, 1))), plush=1.0)
    # Yüz sırta bakar: kedinin arkasından düz görünür.
    place, _ = on_back(field, 0.030)
    for side in (-1, 1):
        wear.paint(laid(field, Place(place.out((side * 0.0135, 0.0010, 0)), spun(place.axes, side * -24)), bead((0, 0, 0), (0.0070, 0.0092, 0.0016), 4, 14)), dark, suit_shares, HERE)
        t = np.linspace(-1, 1, 7)
        wear.paint(laid(field, place, ribbon(np.stack([side * 0.0130 + t * 0.0034, 0.0014 - 0.0020 * (1 - t * t), np.full(7, 0.0020)], axis=1), 0.0008, 0.0009, (0, 1, 0), 4)), "sut", suit_shares, HERE)
        wear.paint(laid(field, place, bead((side * 0.0225, -0.0085, 0.0), (0.0042, 0.0028, 0.0010), 4, 9)), "yanak", suit_shares, HERE)
    wear.paint(laid(field, place, bead((0, -0.0050, 0.0004), (0.0034, 0.0024, 0.0018), 4, 9)), dark, suit_shares, HERE)
    t = np.linspace(-1, 1, 9)
    wear.paint(laid(field, place, ribbon(np.stack([t * 0.0042, -0.0092 - 0.0018 * np.abs(np.sin(t * math.pi)), np.full(9, 0.0006)], axis=1), 0.0006, 0.0008, (0, 1, 0), 4)), dark, suit_shares, HERE)
    return wear.done()


def astronaut():
    """Astronot: boğum boğum şişme tulum, yakasında halka, göğsünde düğmeli pano, böğründe gezegen, sırtında oksijen çantası."""
    wear = Wear()
    cut = Cut(NECKLINE, BEHIND, cuffs(0.050))

    def padded(x, y, z, inside):
        """Dikişler 3 cm arayla: rengini kumaş gölgelendiricisi aynı yere çizer (CatLook: period, start)."""
        points = np.stack([np.ravel(v) for v in np.broadcast_arrays(x, y, z)], axis=1)
        limb = np.maximum(seam(*points.T, "front"), seam(*points.T, "back"))
        row = np.where(limb > 0, points[:, 2] - 0.050, chart_of(points, "trunk", cut.planes[0])[2])
        # Kolun dikişinde iki düzen buluşur; şişkinlik orada söner.
        return (0.0088 + (0.0038 * np.abs(np.sin(row * math.pi / 0.030)) ** 0.7 - 0.0014) * smoothstep(0.0, 0.007, np.abs(limb))).reshape(np.shape(x))
    field = suit(wear, cut, padded, 1560, 0.0034, 0.0, whole=True, split=True)
    ring = NeckRing(0.0104, -0.0110, 32)
    wear.paint(hoop(ring.path, ring.outs, oval(0.0048, 0.0054, 2.0, 5)), "lavanta", np.repeat(suit_shares(ring.path), 5, axis=0), plush=0.0)
    inner = ring.path + ring.outs * 0.0044 + ring.way * 0.0012
    wear.paint(hoop(inner, ring.outs, oval(0.0014, 0.0014, 2, 3)), "altin_tatli", np.repeat(suit_shares(ring.path), 3, axis=0))
    cuff_rings(wear, 0.0545, "seker", 0.0036, back=True, lift=0.0098, wide=0.0046, sides=4, plush=0.0, count=15)
    tail_ring(wear, "lavanta", 0.0034)
    # Göğüs panosu
    place, hold = on_chest(field, 17, -0.0006)
    board = lambda x, y, z: cat.box(x, y, z - 0.0020, (0.0205, 0.0135, 0.0052), 0.0045)  # noqa: E731
    wear.solid(board, (-0.024, -0.017, -0.005), (0.024, 0.017, 0.009), 0.0010, 170, "bebek_mavi", place=place, weights=hold, shade=0, hidden=lambda x, y, z: z + 0.001)
    wear.paint(puffy(heart_line(0.0060, 16), 0.0026, 0.0, 2, 0.5, (0, 0.0006)), "cilek", hold, Place(place.out((-0.0110, 0.0036, 0.0068)), place.axes))
    wear.paint(puffy(star_line(0.0062, steps=1), 0.0026, 0.0, 2, 0.45), "isilti", hold, Place(place.out((0.0014, 0.0036, 0.0068)), place.axes), glow=0.12)
    wear.paint(bead((0.0126, 0.0036, 0.0072), (0.0040, 0.0040, 0.0026), 4, 9), "nane", hold, place, plush=0.0)
    for x, color in ((-0.0110, "limonata"), (-0.0037, "seker"), (0.0037, "sut"), (0.0110, "lavanta")):
        wear.paint(bead((x, -0.0066, 0.0070), (0.0026, 0.0019, 0.0016), 3, 6), color, hold, place, plush=0.0)
    # Askılar panodan omuzlara, oradan sırt çantasına gider.
    for side in (-1, 1):
        path, outs = strap(field, [(side * 0.0170, 0.132, 0.126), (side * 0.0330, 0.116, 0.165), (side * 0.0370, 0.076, 0.206), (side * 0.0270, 0.034, 0.222), (side * 0.0210, 0.010, 0.222)])
        wear.paint(ribbon(path, 0.0046, 0.0016, np.cross(np.gradient(path, axis=0), outs), 5, 2.0), "seker", suit_shares, HERE, plush=0.0)
        # Böğürde halkalı gezegen
        seat, held = on_side(field, side, -0.030, 0.162, 0.0004, side * -16)
        planet = lambda v: mix(np.array((0.99, 0.66, 0.76)), np.array((1.00, 0.86, 0.62)), smoothstep(-0.25, 0.25, np.sin(v[:, 1] * 520))[:, None])  # noqa: E731
        wear.paint(bead((0, 0, 0), (0.0118, 0.0118, 0.0044), 5, 14), "seker", held, seat, tint=planet, plush=0.6)
        turn = np.arange(16) * 2 * math.pi / 16
        ring_ = np.stack([0.0182 * np.cos(turn), 0.0052 * np.sin(turn), 0.0030 + 0.0030 * -np.sin(turn)], axis=1)
        wear.paint(hoop(ring_, np.stack([np.cos(turn), np.sin(turn) * 0.4, 0 * turn], axis=1), oval(0.0014, 0.0012, 2, 3)), "limonata", held, seat)
    # Sırt çantası: iki yuvarlak tüp, ortada yıldızlı kapak
    seat, held = on_back(field, -0.010)
    pack = lambda x, y, z: cat.box(x, y, z - 0.0085, (0.0225, 0.0290, 0.0135), 0.0090)  # noqa: E731
    wear.solid(pack, (-0.028, -0.034, -0.006), (0.028, 0.034, 0.026), 0.0013, 220, "bebek_mavi", place=seat, weights=held, plush=0.0, shade=0, hidden=lambda x, y, z: z + 0.001)
    for side in (-1, 1):
        tube = np.stack([np.full(6, side * 0.0262), np.array((-0.0270, -0.0250, -0.0170, 0.0150, 0.0230, 0.0250)), np.full(6, 0.0130)], axis=1)
        wear.paint(ribbon(tube, (0.0040, 0.0084, 0.0106, 0.0106, 0.0084, 0.0040), (0.0040, 0.0084, 0.0106, 0.0106, 0.0084, 0.0040), (1, 0, 0), 9), "sut", held, seat, plush=0.0)
        wear.paint(bead((side * 0.0262, 0.0260, 0.0130), (0.0052, 0.0050, 0.0052), 4, 8), "cilek", held, seat, plush=0.0)
        band = np.stack([side * 0.0262 + 0.0110 * np.cos(turn[::2]), np.full(8, 0.0040), 0.0130 + 0.0110 * np.sin(turn[::2])], axis=1)
        wear.paint(hoop(band, np.stack([np.cos(turn[::2]), 0 * turn[::2], np.sin(turn[::2])], axis=1), oval(0.0010, 0.0026, 3, 4)), "seker", held, seat, plush=0.0)
    wear.paint(puffy(star_line(0.0125, steps=2), 0.0042, 0.0, 2, 0.45), "isilti", held, Place(seat.out((0, 0.0, 0.0218)), seat.axes), glow=0.10)
    return wear.done()


def tutu():
    """Balerin tütüsü: saten korsaj, üç kat fırfırlı tül etek, sırtında fiyonk."""
    wear = Wear()
    cut = Cut(NECKLINE, waist(-0.020, 0.12), cuffs(0.0765), hole=0.0420)
    field = suit(wear, cut, 0.0058, 1160, 0.0022)
    # Kol evinde küçük fırfır kollar: omuzda uzun, koltuk altında kısa
    for side in (-1, 1):
        path, outs = opening(lambda x, y, z: dressed(x, y, z) - 0.0074, lambda x, y, z: cut(x, y, z) - 0.0030, (side * 0.075, 0.086, 0.150), 40)
        inward = gradient(cut, path)
        root = settled(lambda x, y, z: dressed(x, y, z) - 0.0072, path + unit(inward - outs * (inward * outs).sum(axis=1)[:, None]) * 0.0062)
        ahead = unit(np.roll(path, -1, axis=0) - np.roll(path, 1, axis=0))
        ways = unit(np.cross(ahead, outs))
        ways = ways if (ways * -gradient(cut, path)).sum() > 0 else -ways
        top = smoothstep(0.105, 0.145, path[:, 2]) * smoothstep(0.030, 0.050, np.abs(path[:, 0]))
        frill(wear, path, outs, unit(ways + outs * (0.12 + 0.55 * top)[:, None]), mix(0.0080, 0.0200, top), 10, "sut", 0.30, root=root)
    # Yakadan korsajın üstüne dökülen fırfır
    ring = NeckRing(0.0070, -0.0100, 56)
    frill(wear, ring.path, ring.outs, unit(ring.outs - NECK_WAY * 0.75), 0.0120, 14, "sut")
    # Etek: her kat gövdeyi saran bir halkadan dışa ve geriye açılır.
    count = 66
    turn = np.arange(count) * 2 * math.pi / count
    # Kuşak bedenin eteğiyle aynı eğimdedir.
    ways = np.stack([np.sin(turn), -0.12 * np.cos(turn), np.cos(turn)], axis=1)

    def girdle(y, lift):
        center = np.array((0, y, 0.150))
        far = np.full(count, 0.06)
        for _ in range(60):
            far += (lift - dressed(*(center + ways * far[:, None]).T)) * 0.6
        return center + ways * far[:, None]
    for k, (y, long, back, waves, color) in enumerate(((-0.0260, 0.0370, 0.55, 14, "seker"), (-0.0215, 0.0350, 0.28, 13, "pudra"), (-0.0170, 0.0310, 0.02, 12, "sut"))):
        base = girdle(y, 0.0050)
        rows = []
        for face in (1, -1):
            for t in ((0.0, 0.45, 1.0) if face > 0 else (1.0, 0.0)):
                wave = np.sin(turn * waves + k) * (0.0010 + 0.0070 * t)
                out = unit(ways + np.array((0, -back, 0)))
                # Karnın altında etek kısalır, yere değmez.
                size = long * (0.86 + 0.14 * np.cos(turn))
                rows.append(base + out * (size * t)[:, None] + np.array((0, 1.0, 0)) * (wave + face * 0.0006)[:, None] + ways * (0.0016 * np.cos(turn * waves + k) * t)[:, None])
        faces = [f for i in range(4) for s in range(count) for a, b in [(i * count + s, i * count + (s + 1) % count)] for f in ((a, b, b + count), (a, b + count, a + count))]
        verts, faces = np.concatenate(rows), np.array(faces)
        normals = cat.vertex_normals(verts, faces)
        if normals[count, 1] < 0:
            faces, normals = faces[:, ::-1], -normals
        fold = np.tile(0.5 - 0.5 * np.sin(turn * waves + k), 5)
        wear.paint((verts, faces, normals), (cat.shapes.PALETTE[color][0], 0.55, 0.0), suit_shares, HERE, fold * np.repeat([0.5, 0.34, 0.16, 0.16, 0.5], count), plush=0.25, sparkle=0.5)
    sash = girdle(-0.0195, 0.0088)
    wear.paint(hoop(sash[::2], ways[::2], oval(0.0026, 0.0062, 3, 4)), "cilek", np.repeat(suit_shares(sash[::2]), 4, axis=0), plush=0.0)
    place, hold = on_back(lambda x, y, z: dressed(x, y, z) - 0.0110, -0.0195)
    loop_bow(wear, Place(place.at + (0, 0, 0.0040), facing((0, -0.55, 0.85))), 0.0260, "cilek", hold, tails=0.0300, count=420)
    for degrees in (30, 46, 62):
        seat, held = on_chest(field, degrees, 0.0006)
        wear.paint(bead((0, 0, 0.0006), (0.0028, 0.0028, 0.0022), 4, 8), "inci_beyaz", held, seat)
    return wear.done()


def rain_cloud():
    """Yağmur bulutu: pamuk gibi panço, eteğinden damlalar sallanır, sırtında küçük bir gökkuşağı."""
    wear = Wear()
    cut = Cut(NECKLINE, waist(-0.050, 0.10), ((0, 0, 0.1360), (0, 0.10, 1.0)), fur=0.30)

    def under(x, y, z):
        low = np.maximum(z, 0.158)
        total = cat.GROUPS["torso"](x, y, low)
        for tag in SIDES:
            total = smin(total, cat.GROUPS[f"front_{tag}"](x, y, low), 0.040)
        return total
    # Etek ucunu saran topaklar: önde ve yanlarda yatay, arkada sırtın üstünden dolanır.
    puffs, ends = Shape(), []
    rng = np.random.default_rng(12)

    def seated(center, way, lift):
        far = 0.14
        for _ in range(80):
            far += (lift - under(*(center + way * far))) * 0.5
        return center + way * far
    for k in range(17):
        a = math.radians(-146 + 292 * k / 16)
        way = np.array((math.sin(a), math.cos(a), 0.0))
        point = seated(np.array((0, 0.036, 0.1370 + 0.0080 * max(0.0, math.cos(a)) ** 3)), way, 0.0125)
        size = (0.0205, 0.0165)[k % 2] * rng.uniform(0.94, 1.08)
        puffs.add(Ellipsoid(point, (size, size, size * 0.94)), 0.007)
        ends.append(point)
        # Üst sıra araları doldurur.
        if k % 2:
            puffs.add(Ellipsoid(point + (0, 0, 0.0195) - way * 0.0050, (0.0165, 0.0165, 0.0150)), 0.008)
    for k in range(7):
        a = math.radians(-78 + 156 * k / 6)
        size = (0.0150, 0.0175)[k % 2] * rng.uniform(0.94, 1.06)
        puffs.add(Ellipsoid(seated(np.array((0, -0.042, 0.150)), np.array((math.sin(a), 0, math.cos(a))), 0.0090), (size, size, size)), 0.007)
    for x, y, size in ((0.0, -0.008, 0.021), (0.026, 0.004, 0.020), (-0.026, 0.004, 0.020), (0.018, 0.036, 0.019), (-0.018, 0.036, 0.019), (0.044, 0.030, 0.019), (-0.044, 0.030, 0.019), (0.0, 0.020, 0.020)):
        point = hit(lambda a, b, c: under(a, b, c) - 0.0060, (x * 0.6, y, 0.150), (x * 0.9, 0, 0.09), 0.12)
        puffs.add(Ellipsoid(point, (size, size, size * 0.85)), 0.007)
    ring_ = NeckRing(0.0085, -0.0160, 40)
    collar = Shape().chain(np.concatenate([ring_.path, ring_.path[:1]]), np.full(41, 0.0072), 0.0)

    def field(x, y, z):
        d = under(x, y, z)
        a, b, c = ((x - at[0]) * way[0] + (y - at[1]) * way[1] + (z - at[2]) * way[2] for at, way in cut.planes)
        cape = smax(np.abs(d - 0.0095) - 0.0040, -np.minimum(np.minimum(a, b), c), 0.004)
        return smin(smin(cape, puffs(x, y, z), 0.005), collar(x, y, z), 0.004)
    shape = formed(field, (-0.118, -0.085, 0.100), (0.118, 0.165, 0.268), 0.0014, 2900, lambda x, y, z: under(x, y, z) - 0.0052)
    wear.paint(shape, "pelus_beyaz", suit_shares, HERE, crowding(field, shape[0], shape[2]) * 0.40,
               tint=lambda v: mix(np.array((0.76, 0.87, 1.00)), np.array((1.00, 0.985, 0.98)), smoothstep(0.128, 0.190, v[:, 2])[:, None]))
    for k, point in enumerate(ends[::2]):
        root = point + (0, 0, -0.030)
        for _ in range(60):
            root = root + (0, 0, float(np.clip(field(*root), -0.003, 0.003)) * 0.7)
        hold = at_point(point, suit_shares)
        long = 0.0060 + 0.0050 * (k % 2)
        wear.paint(ribbon([root + (0, 0, 0.003), root - (0, 0, long)], 0.0006, 0.0006, (1, 0, 0), 4), "sut", hold)
        line = root - np.outer(np.array((0.0, 0.0030, 0.0062, 0.0092, 0.0114)) + long, (0, 0, 1.0))
        wear.paint(ribbon(line, (0.0006, 0.0021, 0.0036, 0.0038, 0.0020), (0.0006, 0.0021, 0.0036, 0.0038, 0.0020), (1, 0, 0), 7), ("gok", "bebek_mavi", "mavi")[k % 3], hold, plush=0.0)
    # Gökkuşağı: iki ucu bulutta
    seat, hold = on_back(field, 0.004)
    a = np.linspace(0, math.pi, 13)
    for k, color in enumerate(("cilek", "turuncu", "limonata", "nane", "lavanta")):
        r = 0.0310 - k * 0.0042
        line = np.stack([r * np.cos(a), np.full(13, 0.0), r * np.sin(a) - 0.0040], axis=1)
        wear.paint(ribbon(line, 0.0022, 0.0040, np.stack([np.cos(a), 0 * a, np.sin(a)], axis=1), 6, 2.6), color, hold, seat, plush=0.9)
    skin, cloth = hit(cat.body, (0, -0.030, 0.150), (0, 0, 1.0)), hit(field, (0, -0.030, 0.150), (0, 0, 1.0))
    return wear.done(clothes=cut.props(), thick=float(cloth[2] - skin[2]))


COSTUMES = {
    "ari_kostumu": bee_suit, "cilek_tulumu": strawberry_romper, "tavsan_hoodie": bunny_hoodie, "dinozor": dinosaur, "yildizli_pijama": star_pajamas,
    "denizci_ustlugu": sailor_top, "kalpli_kazak": heart_sweater, "gokkusagi_kazak": rainbow_sweater, "tutu": tutu, "panda_tulumu": panda_suit,
    "astronot": astronaut, "kelebek_yelek": butterfly_vest, "yagmur_bulutu": rain_cloud,
}
