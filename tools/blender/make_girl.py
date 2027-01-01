"""Mina'yı üretir: 15 yaşında, hafif anime tarzı, kawaii giyimli ev arkadaşı.

Pamuk Nine ile aynı kemikleri ve ağız biçimlerini taşır, bu yüzden ikisini de aynı hareket kodu (nine_body.gd) sürer.
Ortak araçlar (uzaklık alanları, ızgaralar, boru, ağırlık, dışa yazma) make_nine.py'den gelir; burada yalnız Mina'ya
özgü olan vardır. Giysileri her zaman bol ve uzundur.

Kullanım: blender --background --factory-startup --python tools/blender/make_girl.py -- assets/nine
"""

import math
import sys
from functools import lru_cache
from pathlib import Path

import bpy
import numpy as np
from mathutils.geometry import delaunay_2d_cdt

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kawaii  # noqa: E402
import make_nine as nine  # noqa: E402
import shapes  # noqa: E402
from make_nine import (Part, ball, blob, carve, egg, fine, gradient, join, march, mix, rotation, seated_on, smooth, spline, split,  # noqa: E402
                       stick, tone, tube, unit, weave)
from registry import move  # noqa: E402

# Renkler yine köşelere boyanır; malzeme parlaklığı ve oyundaki gölgelendiriciyi belirler. Ten, saç ve göz akı Nine ile ortaktır.
shapes.PALETTE.update({
    "kiz_goz": ((1.000, 0.988, 0.988), 0.45, 0.0, 1.0),
    "kiz_agiz": ((0.720, 0.270, 0.310), 0.90, 0.0, 1.0),
    "kiz_iris": ((0.450, 0.300, 0.700), 0.90, 0.0, 1.0),
    "kiz_kapuson": ((1.000, 0.760, 0.840), 0.95, 0.0, 1.0),
    "kiz_salopet": ((0.800, 0.730, 0.950), 0.90, 0.0, 1.0),
    "kiz_ic": ((1.000, 0.970, 0.950), 0.95, 0.0, 1.0),
    "kiz_corap": ((1.000, 0.960, 0.940), 0.95, 0.0, 1.0),
    "kiz_terlik": ((1.000, 0.970, 0.960), 1.00, 0.0, 1.0),
    "kiz_sus": ((0.950, 0.380, 0.470), 0.25, 0.0, 1.0),
    "toka_sari": ((1.000, 0.850, 0.420), 0.25, 0.0, 1.0),
})

SKIN = np.array([1.000, 0.796, 0.724])
BLUSH = np.array([0.990, 0.505, 0.540])
LASH = np.array([0.235, 0.125, 0.150])

HEAD = np.array([0.0, 0.024, 1.327])
"""Başın ortası; yüz ve saç bu noktaya göre tarif edilir."""
HEAD_SIZE = 1.11
"""Başın bütünü (yüz, saç, tokalar) tarif edildikten sonra bu kadar büyütülür: Nine ile aynı çizgi filmden çıkmış gibi dursun."""


def puffy(outline, high, place, color, rows=4, shrink=0.40, paint="kiz_sus"):
    return nine.puffy(outline, high, place, color, rows, shrink, paint)


def dot(place, at, radii, color, segments=14, paint="kiz_sus"):
    return nine.dot(place, at, radii, color, segments, paint)


def frame(normal):
    """Bir yöne bakan düzlemin sağı ve yukarısı (sağ, yukarı, yön)."""
    n = unit(normal)
    right = unit(np.cross(n, (0, 0, 1)))
    return np.stack([right, np.cross(right, n), n])


def grown(p):
    """Başa ait noktayı başın ortasından HEAD_SIZE kadar büyütür."""
    return HEAD + (np.asarray(p, float) - HEAD) * HEAD_SIZE


def of_head(parts):
    """Başa ait parçalar: tarif edildikleri ölçüden oyundaki ölçüye büyütülür."""
    for part in parts:
        part.points = grown(part.points)
        part.keys = {name: grown(points) for name, points in part.keys.items()}
    return parts


# --- Yüzün biçimi ----------------------------------------------------------------------

MOUTH_Z = -0.0755
MOUTH_W = 0.0165

# İfadeler: çene düşmesi, ağzın yarı eni, köşelerin ve ortanın yükselmesi, üst ve alt dudağın açılması, öne uzama, yanakların yükselmesi, alt göz kapağının yükselmesi
CALM = dict(jaw=0.0, wide=MOUTH_W, corner=0.0042, middle=0.0, top=0.0, bottom=0.0, pout=0.0, cheek=0.0, squint=0.0)
LOOKS = {
    "smile": dict(CALM, wide=0.0240, corner=0.0100, middle=-0.0012, cheek=0.0045, squint=0.0040),
    "open": dict(CALM, jaw=0.0090, wide=0.0170, corner=0.0040, top=0.0030, bottom=0.0165),
    "round": dict(CALM, jaw=0.0040, wide=0.0090, corner=0.0000, top=0.0045, bottom=0.0085, pout=0.0020),
    "frown": dict(CALM, wide=0.0150, corner=-0.0055, middle=0.0020, pout=0.0010),
}


def face_field(p, look=CALM):
    """Yüzün uzaklık alanı; p başın ortasına göredir. Önden kalp gibidir: dolgun yanaklar, küçük yuvarlak çene."""
    p = np.array(p, float)
    # Yumuşatılmış mutlak değer: iki yanağın birleştiği orta çizgide iz kalmaz.
    p[..., 0] = np.sqrt(p[..., 0] ** 2 + 0.010 ** 2)
    jaw = look["jaw"]
    d = egg(p, (0, -0.0140, 0.0260), (0.1080, 0.1200, 0.1140))
    d = join(d, egg(p, (0, 0.0140, -0.0200 - 0.3 * jaw), (0.0916, 0.0840, 0.0765 + 0.3 * jaw)), 0.030)
    d = join(d, ball(p, (0.0443, 0.0480, -0.0477 + look["cheek"]), 0.0400), 0.043)
    d = join(d, ball(p, (0, 0.0628, -0.0906 - jaw), 0.0211), 0.070)
    # Burun kökü belli belirsiz çöker; yandan bakınca alın ile burun ayrılır.
    return carve(d, ball(p, (0, 0.1420, -0.0160), 0.0320), 0.030)


NOSE = np.array([0.0, 0.0985, -0.0490])


def nose_field(p, look=CALM):
    """Yüz ve minik burun."""
    return join(face_field(p, look), ball(p, NOSE, 0.0085), 0.014)


def front(x, z):
    """Yüzün önden bakınca (x, z) noktasındaki yeri."""
    x, z = np.broadcast_arrays(np.asarray(x, float), np.asarray(z, float))
    start = np.stack([x, np.zeros_like(x), z], -1).reshape(-1, 3)
    ahead = np.broadcast_to([0, 1.0, 0], start.shape)
    return (start + ahead * march(lambda q: nose_field(q + start), ahead, 0.0, 0.2)[:, None]).reshape(*x.shape, 3)


# --- Göz yuvası ------------------------------------------------------------------------

EYE_R = 0.0620
"""Göz küresinin yarıçapı."""
EYE_AT = (0.0480, -0.0140)
EYE_AXES = frame((math.sin(math.radians(14)), math.cos(math.radians(14)), 0.0))
"""Gözün baktığı yön yüzün eğimine uyar: (dışa, yukarı, öne)."""
EYE = front(*EYE_AT) + EYE_AXES[2] * (0.0010 - EYE_R)
"""Sağ göz küresinin ortası; göz ve kapak kemiklerinin eklemi."""
IRIS_UP, SPARK_UP, LID_UP, RIM = 0.0003, 0.0006, 0.0010, 0.0016
EYE_SIZE = 1.06
"""Göz küresinin üstündeki katmanlar (m): iris, ışıltı, kapak ve derinin kenarı. İris ile kapak derinin altından kayar."""
SOCKET = 0.0165
"""Derinin yüzün biçiminden göz küresine geçtiği şeridin eni (m)."""
SHELF = 0.0060
"""Dış köşede derinin göz küresini izlemeyi sürdürdüğü pay (m)."""

# Göz açıklığının dış hattı, sağ göz: (dışa, yukarı) metre. Üst kenar açık kapağın üstündeki kıvrımdır.
OUTLINE = np.array([(0.0290, 0.0030), (0.0272, 0.0160), (0.0185, 0.0285), (0.0050, 0.0345), (-0.0085, 0.0335), (-0.0200, 0.0245), (-0.0262, 0.0100),
                    (-0.0268, -0.0050), (-0.0222, -0.0160), (-0.0115, -0.0238), (0.0010, -0.0256), (0.0135, -0.0230), (0.0235, -0.0140)]) * EYE_SIZE


def _round_table(points):
    """Kapalı hattı açı -> uzaklık tablosuna çevirir."""
    closed = spline(np.vstack([points[-2:], points, points[:3]]), 12)
    angle, far = np.unwrap(np.arctan2(closed[:, 1], closed[:, 0])), np.hypot(closed[:, 0], closed[:, 1])
    order = np.argsort(angle)
    return angle[order], far[order]


_OUT_ANGLE, _OUT_FAR = _round_table(OUTLINE)


def outline(angle, look=CALM):
    """Göz açıklığının bu yöndeki yarıçapı; gülünce alt kapak yükselir."""
    angle = np.mod(np.asarray(angle, float) + np.pi, 2 * np.pi) - np.pi
    far = np.interp(angle, _OUT_ANGLE, _OUT_FAR)
    low = np.clip(-np.sin(angle), 0.0, 1.0)
    return far - look["squint"] * low ** 1.5


def eye_spot(u, v, lift=0.0):
    """Sağ göz küresinin üstünde, gözün düzleminde (dışa, yukarı) verilen nokta."""
    u, v = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float))
    deep = np.sqrt(np.maximum((EYE_R + lift) ** 2 - u * u - v * v, 1e-8))
    return EYE + u[..., None] * EYE_AXES[0] + v[..., None] * EYE_AXES[1] + deep[..., None] * EYE_AXES[2]


def eye_flat(aim):
    """Işının sağ göz küresini kestiği yer: (dışa, yukarı, uzaklık). Kesmeyenler çok uzakta sayılır."""
    along = aim @ EYE
    inside = along ** 2 - EYE @ EYE + (EYE_R + RIM) ** 2
    far = along + np.sqrt(np.maximum(inside, 0.0))
    q = aim * far[:, None] - EYE
    hit = (inside > 0) & (q @ EYE_AXES[2] > 0.2 * EYE_R)
    return np.where(hit, q @ EYE_AXES[0], 1.0), np.where(hit, q @ EYE_AXES[1], 1.0), far


def skin(aim, look=CALM, field=nose_field):
    """Işınların deriyi kestiği noktalar. Göz çevresinde deri göz küresine yumuşakça yaklaşır."""
    aim = np.asarray(aim, float)
    far = march(lambda q: field(q, look), aim)
    side = np.abs(aim) * [1, 0, 0] + aim * [0, 1, 1]
    u, v, eye = eye_flat(side)
    beside = np.hypot(u, v) - outline(np.arctan2(v, u), look)
    # Şakakta yüz göz küresinden geridedir; deri orada açılan kapağı örtecek kadar daha küreyi izler.
    held = SHELF * smooth(0.0, -0.0020, far - eye)
    share = 1.0 - smooth(0.0, 1.0, (beside - held) / (SOCKET - held))
    return aim * mix(far, eye, share)[:, None]


# --- Yüz derisi ------------------------------------------------------------------------

def to_flat(p):
    """Yönü, önden bakan düz haritaya açar: ortada burun, uzaklık yönün önden açısıdır (radyan)."""
    aim = unit(p)
    side = np.hypot(aim[..., 0], aim[..., 2])
    turn = np.arctan2(side, aim[..., 1])
    return np.stack([aim[..., 0], aim[..., 2]], -1) * (turn / np.maximum(side, 1e-9))[..., None]


def from_flat(q):
    turn = np.linalg.norm(q, axis=-1)
    share = np.where(turn > 1e-9, np.sin(turn) / np.maximum(turn, 1e-9), 1.0)
    return np.stack([q[..., 0] * share, np.cos(turn), q[..., 1] * share], -1)


def complexion(p, rim=1.0):
    """Yüz derisinin rengi: yanaklar, burun ucu, çene, göz çevresi. Göz kapağı da bundan (rim 0, göz kenarının koyusu olmadan)
    boyanır, kapanınca deriden ayırt edilmez."""
    p = np.asarray(p, float)
    side = np.abs(p) * [1, 0, 0] + p * [0, 1, 1]
    made = np.broadcast_to(SKIN, p.shape)
    u, v, _ = eye_flat(unit(side))
    beside = np.hypot(u, v) - outline(np.arctan2(v, u))
    # Göz kenarı altta sıcak bir pembeyle koyulaşır, üstte yalnız belli belirsiz bir kapak kıvrımı kalır; yanlarda iz yoktur.
    edge = rim * np.exp(-(beside / 0.0028) ** 2) * (0.27 * smooth(0.002, -0.014, v) + 0.20 * smooth(0.014, 0.031, v))
    cheek = np.linalg.norm((side - (0.0680, 0.0850, -0.0530)) / (1.25, 1.2, 0.80), axis=1)
    for color, amount in ((BLUSH, 0.82 * np.exp(-(cheek / 0.0195) ** 2)), (BLUSH, 0.34 * np.exp(-(np.linalg.norm(side - (0, 0.112, -0.0500), axis=1) / 0.0080) ** 2)),
                          (BLUSH, 0.12 * np.exp(-(np.linalg.norm(side - (0, 0.085, -0.1200), axis=1) / 0.016) ** 2)), (np.array([0.940, 0.590, 0.560]), edge)):
        made = mix(made, color, amount[:, None])
    return made


def face_normal(p):
    """Yüzün düz biçiminin bu yöndeki dikmesi; göz yuvasının girintisi sayılmaz."""
    aim = unit(p)
    return gradient(face_field, aim * march(face_field, aim)[:, None])


def mouth_line(x, look):
    t = np.minimum(np.abs(x) / look["wide"], 1.0)
    return MOUTH_Z + look["middle"] + (look["corner"] - look["middle"]) * t * t


class Face:
    """Yüzün üçgen örgüsü. Göz açıklıkları ve ağız yarığı örgünün kenarlarına denk gelir; her ifade aynı noktaları kullanır."""

    EYE_RINGS = ((0.0, 44), (0.0010, 44), (0.0024, 40), (0.0045, 36), (0.0078, 30), (0.0122, 26))
    LIP_RINGS = ((0.0011, 1.0), (0.0026, 1.0), (0.0050, 0.75), (0.0088, 0.6))
    SLIT = 9
    """Ağzın yarısındaki nokta sayısı."""

    def __init__(self):
        self._lay_points()
        self._triangulate()
        self.calm = self.shape(CALM)

    def _lay_points(self):
        """Sağ yarının noktaları: özelliklerin çevresinde sıkı halkalar, aralarında seyrek petek."""
        t = np.sin(np.linspace(0, np.pi / 2, self.SLIT))
        x = MOUTH_W * t
        line = np.stack([x, mouth_line(x, CALM)], -1)
        along = unit(np.gradient(line, axis=0))
        along[0] = (1, 0)
        up = np.stack([-along[:, 1], along[:, 0]], -1)
        rows, features, spacing = [], [], []
        # Yarık haritada ince bir mercek gibi açılır; yüzeyde iki kenarı aynı çizgiye düşer.
        gap = 0.0005 * np.sqrt(np.maximum(1 - t ** 2, 0))[:, None]
        rows += [line + up * gap, (line - up * gap)[:-1]]
        for far, share in self.LIP_RINGS:
            count = max(4, round(self.SLIT * share))
            pick = np.interp(np.linspace(0, 1, count), np.linspace(0, 1, self.SLIT), np.arange(self.SLIT))
            middle = np.stack([np.interp(pick, np.arange(self.SLIT), line[:, i]) for i in range(2)], -1)
            lift = unit(np.stack([np.interp(pick, np.arange(self.SLIT), up[:, i]) for i in range(2)], -1))
            fan = np.linspace(np.pi / 2, -np.pi / 2, max(3, round(np.pi * far / 0.0022)) + 1)[1:-1]
            end = np.cos(fan)[:, None] * along[-1] + np.sin(fan)[:, None] * up[-1]
            rows += [np.vstack([middle + lift * far, line[-1] + end * far, (middle - lift * far)[::-1]])]
        mouth = [front(row[:, 0], row[:, 1]) for row in rows]
        for k, row in enumerate(mouth):
            features.append(to_flat(row))
            spacing.append(np.full(len(row), 0.0028 + 0.0008 * max(0, k - 1)))
        self.counts = [len(row) for row in mouth[:2]]
        for far, count in self.EYE_RINGS:
            angle = 2 * np.pi * (np.arange(count) + (0.0 if far == 0 else 0.5 * (count % 4 == 0))) / count
            size = outline(angle) + far
            features.append(to_flat(eye_spot(size * np.cos(angle), size * np.sin(angle), RIM)))
            spacing.append(np.full(count, 0.0030 + 0.35 * far))
        # Burnun ucu.
        for far, count in ((0.0, 1), (0.0030, 3), (0.0062, 5), (0.0100, 6)):
            angle = np.linspace(np.pi / 2, -np.pi / 2, count) if count > 1 else np.zeros(1)
            spot = front(np.maximum(far * np.cos(angle), 0.0), NOSE[2] + far * np.sin(angle))
            features.append(to_flat(spot))
            spacing.append(np.full(count, 0.0030 + 0.2 * far))
        fixed, room = np.vstack(features), np.concatenate(spacing)
        fixed[np.abs(fixed[:, 0]) < 1e-6, 0] = 0.0

        def limit(angle):
            """Derinin bittiği yer (haritada): yukarıda ve yanlarda saçın, aşağıda boynun altında."""
            return np.interp(angle, np.radians([-90, -60, -30, 0, 30, 60, 90]), np.radians([128, 126, 122, 117, 103, 84, 76]))

        self.limit = limit
        step = 0.0090
        spots = []
        for r in range(-60, 60):
            for c in range(-1, 50):
                q = np.array([(c + 0.5 * (r % 2)) * step, r * step * 0.866]) / 0.105
                q[0] = max(q[0], 0.0)
                spots.append(q)
        spots = np.unique(np.round(np.array(spots), 6), axis=0)
        turn, angle = np.linalg.norm(spots, axis=1), np.arctan2(spots[:, 1], spots[:, 0])
        spots = spots[turn < limit(angle) - 0.05]
        # Seyrekleşme: önden uzaklaştıkça noktaların yarısı atılır.
        turn = np.linalg.norm(spots, axis=1)
        grid = np.round(spots * 0.105 / [step * 0.5, step * 0.866]).astype(int)
        keep = (turn < 1.05) | (spots[:, 1] < 0.25) & (turn < 1.85) | ((grid[:, 1] % 2 == 0) & (grid[:, 0] % 4 == 0))
        spots = spots[keep]
        # Orta çizgi hep doludur; aynadaki eşiyle orada kaynar.
        middle = np.stack([np.zeros(52), np.linspace(-limit(-np.pi / 2) + 0.05, limit(np.pi / 2) - 0.05, 52)], -1)
        spots = np.vstack([spots[spots[:, 0] > 0.62 * step / 0.105], middle])
        away = np.linalg.norm(spots[:, None] - fixed[None], axis=2) * 0.105
        need = room[None] * np.where(spots[:, :1] == 0, 0.45, 1.05) + 0.0012
        spots = spots[(away > need).all(1)]
        # Göz açıklığının içinde nokta olmaz.
        edge = features[2 + len(self.LIP_RINGS)]
        center = edge.mean(0)
        around, size = np.arctan2(*(edge - center).T[::-1]), np.linalg.norm(edge - center, axis=1)
        order = np.argsort(around)
        self.hole = (center, around[order], size[order])
        spots = spots[~self._in_hole(spots)]
        rim = np.linspace(-np.pi / 2, np.pi / 2, 34)
        border = np.stack([np.cos(rim), np.sin(rim)], -1) * limit(rim)[:, None]
        border[[0, -1], 0] = 0.0
        self.flat = np.vstack([fixed, spots, border])
        self.edges = []
        up_count, low_count = self.counts
        self.edges += [(i, i + 1) for i in range(up_count - 1)]
        self.edges += [(up_count + i, up_count + i + 1) for i in range(low_count - 1)] + [(up_count + low_count - 1, up_count - 1)]
        first = sum(len(f) for f in features[:2 + len(self.LIP_RINGS)])
        count = self.EYE_RINGS[0][1]
        self.eye_ring = first + np.arange(count)
        self.edges += [(first + i, first + (i + 1) % count) for i in range(count)]

    def _in_hole(self, spots, slack=1.0):
        center, around, size = self.hole
        away = spots - center
        return np.linalg.norm(away, axis=1) < slack * np.interp(np.arctan2(away[:, 1], away[:, 0]), around, size, period=2 * np.pi)

    def _triangulate(self):
        """Yarı yüzü örer, aynalar ve orta çizgide kaynatır."""
        points, _, faces, origin, _, _ = delaunay_2d_cdt([tuple(q) for q in self.flat], self.edges, [], 0, 1e-7)
        assert len(points) == len(self.flat), "yüz örgüsünde kesişen kenar var"
        back = np.array([ids[0] for ids in origin])
        faces = back[np.array(faces)]
        middle = self.flat[faces].mean(1)
        up_count, low_count = self.counts
        slit = np.arange(up_count + low_count)
        inside = np.isin(faces, slit).all(1) | self._in_hole(middle, 0.9995) & np.isin(faces, self.eye_ring).all(1)
        inside |= self._in_hole(middle, 0.93)
        turn = np.linalg.norm(middle, axis=1)
        inside |= turn > self.limit(np.arctan2(middle[:, 1], middle[:, 0])) * 1.02
        faces = faces[~inside]
        count = len(self.flat)
        seam = self.flat[:, 0] < 1e-7
        # Üç köşesi de orta çizgide olan ezik üçgenler atılır; kalsalar iki yarının gölgesi ayrılırdı.
        faces = faces[~seam[faces].all(1)]
        # Soldaki eşler: orta çizgidekiler sağdakiyle aynı noktadır.
        twin = np.where(seam, np.arange(count), count + np.cumsum(~seam) - 1)
        self.left_of = twin
        self.flat = np.vstack([self.flat, self.flat[~seam] * (-1, 1)])
        self.faces = np.vstack([faces, twin[faces][:, ::-1]])
        self.upper = np.zeros(len(self.flat), int)
        top, low = np.arange(up_count - 1), up_count + np.arange(low_count)
        self.upper[top] = self.upper[twin[top]] = 1
        self.upper[low] = self.upper[twin[low]] = -1
        # Ağız kenarı soldan sağa: üst ve alt.
        corner = up_count - 1
        self.rim_top = np.concatenate([[twin[corner]], twin[top][:0:-1], top, [corner]])
        self.rim_low = np.concatenate([[twin[corner]], twin[low][:0:-1], low, [corner]])

    def shape(self, look):
        """Yüzün bu ifadedeki noktaları."""
        aim = from_flat(self.flat)
        p = skin(aim)
        x, z = p[:, 0], p[:, 2]
        line = mouth_line(x, CALM)
        on_slit = self.upper != 0
        z = np.where(on_slit, line, z)
        beside = np.maximum(np.abs(x) - MOUTH_W, 0.0)
        away = np.where(on_slit, 0.0, np.hypot(beside, z - line))
        face = smooth(0.02, 0.06, p[:, 1])
        upper = np.where(on_slit, self.upper > 0, z > line)
        s = np.clip(x / MOUTH_W, -1.0, 1.0)
        arch = np.sqrt(np.maximum(1.0 - s * s, 0.0))
        near = np.exp(-(away / 0.020) ** 2) * face
        part = np.exp(-(away / np.where(upper, 0.013, 0.024)) ** 2) * face
        x1 = x + s * (look["wide"] - MOUTH_W) * near
        t = np.abs(s)
        shift = look["middle"] + (look["corner"] - look["middle"] - CALM["corner"]) * t * t
        z1 = z + shift * near + np.where(upper, look["top"] * arch, -look["bottom"] * arch ** 0.7) * part
        moved = skin(unit(np.stack([x1, p[:, 1], z1], -1)), look)
        out = gradient(lambda q: face_field(q, look), moved)
        window = smooth(1.25, 0.85, np.abs(x) / MOUTH_W)
        # Dudaklar belli belirsiz kabarır, çizgi içeri kıvrılır.
        lift = 0.0008 * np.exp(-((away - 0.0045) / 0.0030) ** 2) - 0.0022 * np.exp(-(away / 0.0016) ** 2) + look["pout"] * np.exp(-(away / 0.008) ** 2)
        self.away, self.window, self.face = away, window, face
        return moved + out * (lift * window * face)[:, None]

    def sealed(self):
        """Göz kapalıyken yuvanın girintisi dolar: derinin kenarı yüzün düz biçimine çıkar, kapakla aynı yüzeyde birleşir."""
        aim = unit(self.calm)
        deep = march(nose_field, aim) - np.linalg.norm(skin(aim), axis=1)
        return self.calm + aim * np.maximum(deep, 0.0)[:, None]

    def part(self):
        made = Part(self.calm + HEAD, [tuple(face) for face in self.faces], "nine_ten", SKIN)
        self._paint(made, self.calm)
        for name, look in LOOKS.items():
            made.keys[name] = self.shape(look) + HEAD
        self.shape(CALM)
        made.keys["shut"] = self.sealed() + HEAD
        made.on("head").facing(HEAD)
        # Işık, göz yuvasının girintilerine değil yüzün düz biçimine göre düşer; yalnız dudakların kabarıklığı kalır.
        lips = np.exp(-(self.away / 0.0060) ** 2) * self.window * self.face
        nose = np.exp(-(np.linalg.norm(self.calm - NOSE, axis=1) / 0.016) ** 2)
        made.normals = mix(face_normal(self.calm), gradient(nose_field, self.calm), (0.75 * nose)[:, None])
        made.shaded = lips
        return made

    def _paint(self, part, p):
        part.color = complexion(p)
        line = np.exp(-(self.away / 0.0012) ** 2) * self.window * self.face
        part.tint((0.905, 0.480, 0.470), 0.42 * np.exp(-(self.away / 0.0042) ** 2) * self.window * self.face)
        part.tint((0.560, 0.190, 0.220), 0.95 * line)

    def socket(self):
        """Göz açıklığının iç duvarı: deriden göz küresine inen dar şerit."""
        ring = self.eye_ring
        parts = []
        for flip in (False, True):
            index = self.left_of[ring] if flip else ring
            outer = self.calm[index]

            def deep(points, look):
                angle = 2 * np.pi * np.arange(len(ring)) / len(ring)
                size = outline(angle, look) + 0.0006
                spot = eye_spot(size * np.cos(angle), size * np.sin(angle), -0.0006)
                return np.vstack([points, spot * (-1, 1, 1) if flip else spot]) + HEAD
            made = Part(deep(outer, CALM), weave(2, len(ring), closed=True), "nine_ten", SKIN * 0.97)
            low = smooth(0.10, -0.45, np.sin(2 * np.pi * np.arange(len(ring)) / len(ring)))
            made.tint((0.905, 0.570, 0.550), np.tile(low, 2))
            for name, look in LOOKS.items():
                made.keys[name] = deep(self.shape(look)[index], look)
            made.keys["shut"] = deep(self.sealed()[index], CALM)
            parts.append(made.on("head").facing(HEAD + EYE * ((-1, 1, 1) if flip else (1, 1, 1)), inward=True))
        self.shape(CALM)
        return parts

    def mouth(self):
        """Ağzın içi, üst dişler ve dil."""
        rows = 7
        angle = np.linspace(np.pi / 2, -np.pi / 2, rows)

        def bag(look):
            shape = self.shape(look)
            top, bottom = shape[self.rim_top], shape[self.rim_low]
            middle, half = (top + bottom) / 2, (top - bottom) / 2
            s = np.linspace(-1, 1, len(top))
            arch = np.sqrt(np.maximum(1 - s * s, 0.0))[:, None]
            inward = np.stack([-0.25 * s, -np.ones_like(s), np.zeros_like(s)], -1)
            return np.stack([middle + half * math.sin(a) * (1 + 0.2 * math.cos(a)) + inward * arch ** 0.6 * 0.022 * math.cos(a) for a in angle]).reshape(-1, 3)
        count = len(self.rim_top)
        faces = Part(bag(LOOKS["open"]) + HEAD, weave(rows, count), "kiz_agiz").facing(HEAD + (0, 0.090, MOUTH_Z - 0.006), inward=True).faces
        inner = Part(bag(CALM) + HEAD, faces, "kiz_agiz", (0.640, 0.215, 0.265))
        inner.tint((0.400, 0.095, 0.155), np.repeat(smooth(0.1, 0.8, np.cos(angle)), count))
        # İki yan duvar aynı ışığı alır; yoksa ağız bir yanı karanlık, yamuk görünür.
        inner.normals, inner.shaded = np.tile(unit(np.array([0, 1.0, 0.1])), (len(inner.points), 1)), np.zeros(len(inner.points))
        for name, look in LOOKS.items():
            inner.keys[name] = bag(look) + HEAD
        self.shape(CALM)
        lip = front(0.0, MOUTH_Z)[1]
        arc = np.linspace(-1, 1, 9)
        path = np.stack([arc * 0.0110, lip - 0.0065 - 0.005 * arc ** 2, np.full(9, MOUTH_Z + 0.0004) + 0.0022 * arc ** 2], -1)
        hidden = np.array([0, -0.0030, 0.0052])
        teeth = tube(path + hidden + HEAD, 0.0036 * np.sqrt(np.maximum(1 - (arc * 0.93) ** 2, 0.02)), "kiz_agiz", sides=6, flat=0.42, up=(0, 1, 0), color=(1.0, 0.975, 0.950))
        teeth.keys["open"] = teeth.points - hidden
        teeth.keys["round"] = teeth.points + (0, -0.0030, 0.0010)
        tongue = blob((0, lip - 0.0185, MOUTH_Z - 0.0062), (0.0115, 0.0110, 0.0046), "kiz_agiz", segments=12, color=(0.960, 0.520, 0.540))
        rest = tongue.points.copy()
        tongue.points = tongue.points + HEAD
        for name, look in LOOKS.items():
            tongue.keys[name] = rest + HEAD + np.array([0, 0.16 * look["bottom"], -0.36 * look["bottom"] - 0.15 * look["jaw"]])
        return [inner.on("head"), teeth.on("head"), tongue.on("head")]


# --- Gözler ----------------------------------------------------------------------------

LID_YAW, LID_TILT = 0.0, 3.0
"""Kapak menteşesinin dönüklüğü (derece)."""
LID_SHUT = 54.0
"""Kapağın tam kapanması için dönmesi gereken açı."""
HINGE = rotation((0, 1, 0), LID_TILT) @ rotation((0, 0, 1), LID_YAW)

IRIS = (0.0000, 0.0004, 0.0226 * EYE_SIZE, 0.0272 * EYE_SIZE)
"""Irisin ortası (dışa, yukarı) ve yarı eni, yarı boyu."""

# Üst kirpik çizgisi, sağ göz: (dışa, yukarı). Açık hâli iskeletin duruşudur, sakin yüzde oyun kapağı birkaç derece indirir.
LASH_OPEN = np.array([(-0.0238, 0.0205), (-0.0180, 0.0272), (-0.0095, 0.0312), (0.0000, 0.0322), (0.0095, 0.0302), (0.0180, 0.0250), (0.0250, 0.0172), (0.0298, 0.0098), (0.0338, 0.0078), (0.0378, 0.0100)]) * EYE_SIZE
# Uyuyan göz: aşağı sarkan yumuşak bir yay. Sevinçten kısılan göz: yukarı kavisli.
LASH_SHUT = np.array([(-0.0245, -0.0095), (-0.0175, -0.0150), (-0.0090, -0.0185), (0.0000, -0.0200), (0.0090, -0.0195), (0.0175, -0.0165), (0.0245, -0.0115), (0.0290, -0.0070), (0.0325, -0.0062), (0.0360, -0.0080)]) * EYE_SIZE
LASH_JOY = np.array([(-0.0250, -0.0170), (-0.0190, -0.0085), (-0.0100, -0.0025), (0.0000, -0.0005), (0.0100, -0.0020), (0.0190, -0.0075), (0.0255, -0.0150), (0.0290, -0.0215), (0.0315, -0.0245), (0.0350, -0.0250)]) * EYE_SIZE
LASH_THICK = np.array([0.0005, 0.0015, 0.0023, 0.0028, 0.0032, 0.0035, 0.0037, 0.0034, 0.0021, 0.0003])


def over(points, lift, closed=False):
    """Noktaları gerekiyorsa derinin lift kadar üstüne çıkarır. closed: göz kapalıdır, deri yuvanın üstünde düzdür."""
    aim, far = unit(points), np.linalg.norm(points, axis=-1)
    flat = aim.reshape(-1, 3)
    ground = march(nose_field, flat) if closed else np.linalg.norm(skin(flat), axis=-1)
    return aim * np.maximum(far, ground.reshape(far.shape) + lift)[..., None]


def on_skin(u, v, out, lift, closed=False):
    """Gözün düzlemindeki nokta: göz küresinin out kadar, derinin lift kadar üstünde; hangisi öndeyse."""
    return over(eye_spot(u, v, out), lift, closed)


def lid_turn(points, degrees, middle=EYE):
    """Noktaları kapağın menteşesinde açılma yönünde döndürür; derece nokta başına da verilebilir. Yönler için middle 0 olur."""
    axis = HINGE @ (1.0, 0.0, 0.0)
    a = np.radians(np.broadcast_to(np.asarray(degrees, float), points.shape[:-1]))[..., None]
    q = points - middle
    return q * np.cos(a) + np.cross(axis, q) * np.sin(a) + axis * (q @ axis)[..., None] * (1 - np.cos(a)) + middle


def unshut(points):
    """Kapak kapalıyken istenen yeri, kapağın dönüşü geri alınmış biçime çevirir."""
    return lid_turn(points, LID_SHUT)


def iris(flip):
    """Göz akı, iris ve ışıltılar. flip sol gözü verir; ışıltılar iki gözde aynı yandadır."""
    turn = np.array([-1.0, 1, 1]) if flip else np.ones(3)
    bone = "eye_l" if flip else "eye_r"
    parts = []
    # Göz akı deriye kadar uzanır; üstü kapağın gölgesinde morarır.
    count = 44
    angle = 2 * np.pi * np.arange(count) / count
    rings = np.array([0.40, 0.70, 0.90, 1.05])
    size = rings[:, None] * outline(angle)
    points = np.vstack([eye_spot(size * np.cos(angle), size * np.sin(angle)).reshape(-1, 3), eye_spot(0, 0)[None]])
    faces = weave(len(rings), count, closed=True)
    nine.cap(faces, 0, count, len(points) - 1, flip=True)
    # UV gözün düzlemindeki yerdir (dışa, yukarı; metre): kirpiğin gölgesini ve irisin renklerini oyunda eye.gdshader buna göre çizer.
    corners = np.concatenate([np.array(face) for face in faces])
    white = Part(points * turn + HEAD, faces, "kiz_goz", (1.0, 0.988, 0.988), ((points - EYE) @ EYE_AXES[:2].T)[corners])
    high = (points - EYE) @ EYE_AXES[1]
    white.tint((0.760, 0.690, 0.830), 0.80 * smooth(0.006, 0.026, high))
    parts.append(white.on("head").facing(HEAD + EYE * turn))

    # İris: üstü koyu, altı ışıklı; göz bebeği dik ve yumuşak. Köşe renkleri yalnız Blender'da görünür.
    u0, v0, a, b = IRIS
    count = 44
    angle = 2 * np.pi * np.arange(count) / count
    rings = np.array([0.40, 0.72, 1.0])
    c, s = np.cos(angle), np.sin(angle)
    spots = [eye_spot(u0 + a * r * c, v0 + b * r * s, IRIS_UP) for r in rings]
    points = np.vstack([np.vstack(spots), eye_spot(u0, v0, IRIS_UP)[None]])
    faces = weave(len(rings), count, closed=True)
    nine.cap(faces, 0, count, len(points) - 1, flip=True)
    corners = np.concatenate([np.array(face) for face in faces])
    made = Part(points * turn + HEAD, faces, "kiz_iris", uv=((points - EYE) @ EYE_AXES[:2].T - (u0, v0))[corners])
    r = np.append(np.repeat(rings, count), 0.0)
    high = np.append((rings[:, None] * s).ravel(), 0.0)
    around = np.append(np.tile(angle, len(rings)), 0.0)
    dark, main, glow = (np.array(tone) for tone in IRIS_TONES)
    color = mix(main, glow, smooth(0.15, -0.95, high)[:, None])
    color = mix(color, dark, (0.92 * smooth(-0.05, 0.80, high))[:, None])
    color = color * (1.0 + 0.07 * np.cos(13 * around) * smooth(0.40, 0.60, r) * smooth(0.95, 0.80, r))[:, None]
    color = mix(color, dark, (0.95 * smooth(0.415, 0.365, r))[:, None])
    color = mix(color, dark, (0.80 * smooth(0.875, 0.930, r))[:, None])
    made.color = np.clip(color, 0, 1)
    parts.append(made.on(bone).facing(HEAD + EYE * turn))

    # Işıltılar: büyüğü bakana göre sol üstte, küçüğü sağ altta. Aynalanan gözde yerleri yeniden aynalanır.
    count = 24
    k = 2 * np.pi * np.arange(count) / count
    for x, z, wide, tall, lean in ((0.0082, 0.0118, 0.0064, 0.0085, -14), (-0.0092, -0.0124, 0.0034, 0.0040, 0)):
        lean = math.radians(lean)
        q = np.stack([np.cos(k) * wide, np.sin(k) * tall], -1) @ np.array([[math.cos(lean), math.sin(lean)], [-math.sin(lean), math.cos(lean)]])
        x, q = (-x, q * (-1, 1)) if flip else (x, q)
        disc = np.vstack([eye_spot(u0 + x + q[:, 0], v0 + z + q[:, 1], SPARK_UP), eye_spot(u0 + x, v0 + z, SPARK_UP)[None]])
        spot = Part(disc * turn + HEAD, [(i, (i + 1) % count, count) for i in range(count)], "nine_inci", (1, 1, 1))
        parts.append(spot.on(bone).facing(HEAD + EYE * turn))
    return parts


IRIS_TONES = ((0.200, 0.105, 0.320), (0.520, 0.350, 0.800), (0.950, 0.780, 1.000))
"""İrisin üstü (gölge, göz bebeği, dış halka), ortası ve alttaki ışığı."""


def lid():
    """Sağ üst kapak: göz küresinin üstünde dönen ten rengi kabuk. Kapanınca yassılıp yüzün yüzeyine oturur; rengini ve
    ışığı alışını deriden aldığı için kenarı seçilmez. Kirpiğin altındaki sıralar açıkken üst üste durur, göz kapanınca
    açıklığın altını deriye kadar örter."""
    columns, under = 23, 4
    pick = np.linspace(0, 1, columns)

    def edge(curve):
        """Kirpik çizgisi; iki ucundan göz açıklığının dışına kadar uzatılır."""
        path = spline(curve[:-2], 6)
        path = np.vstack([path[0] + (path[0] - path[2]) * 2.8, path, path[-1] + (path[-1] - path[-3]) * 0.8])
        far = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))])
        return np.stack([np.interp(pick * far[-1], far, path[:, i]) for i in range(2)], -1)

    def angles(points):
        q = (points - EYE) @ HINGE
        return np.stack([np.arcsin(np.clip(q[..., 0] / np.linalg.norm(q, axis=-1), -1, 1)), np.arctan2(q[..., 2], q[..., 1])], -1)

    def spots(turns, out):
        side, lift = turns[..., 0], turns[..., 1]
        return EYE + np.stack([np.sin(side), np.cos(side) * np.cos(lift), np.cos(side) * np.sin(lift)], -1) @ HINGE.T * (EYE_R + np.asarray(out)[:, None, None])
    rise = np.array([0.0] * (under + 1) + [4.0, 9.0, 16.0, 24.0, 33.0, 42.0, 51.0, 60.0, 69.0, 77.0])
    out = np.array([LID_UP * 0.7] * under + [LID_UP] * (len(rise) - under))
    fade = np.array([1.0] * (under + 1) + [0.97, 0.90, 0.78, 0.62, 0.45, 0.30, 0.17, 0.08, 0.02, 0.0])
    rest = angles(eye_spot(*edge(LASH_OPEN).T))
    rows = rest[None] + np.stack([np.zeros(len(rise)), np.radians(rise)], -1)[:, None]

    def closed(curve):
        """Kapağın kapalı gözdeki yeri; yüzün düz biçiminin üstünde, açıklığın üst kenarında ise derinin altındadır."""
        u, v = edge(curve).T
        shut = lid_turn(spots(rows + (angles(unshut(eye_spot(u, v))) - rest)[None] * fade[:, None, None], out), -LID_SHUT)
        low = np.minimum(v, _floor(u)) - 0.0062
        for k, share in enumerate(np.linspace(0, 1, under, endpoint=False)):
            shut[k] = eye_spot(u, mix(low, v, share), LID_UP)
        high = (shut - EYE) @ EYE_AXES[1]
        return over(shut, mix(0.0005, -0.0008, smooth(0.004, 0.022, high)), closed=True)
    shut, joy = closed(LASH_SHUT), closed(LASH_JOY)
    made = Part(spots(rows, out).reshape(-1, 3) + HEAD, weave(len(rise), columns, flip=True), "nine_ten")
    made.color = complexion(shut.reshape(-1, 3), 0.0)
    made.keys["shut"] = unshut(shut).reshape(-1, 3) + HEAD
    made.keys["joy"] = made.points + (unshut(joy) - unshut(shut)).reshape(-1, 3)
    # Kapalıyken deriyle aynı ışığı alır. Kirpiğe yaklaşan sıralar daha az çevrilir: orada kapak yumuşakça gölgelenir,
    # yarı kapalı gözde de üst sıralar deriye uyar.
    lean = np.array([LID_SHUT] * under + [30.0, 32.0, 35.0, 41.0, 46.0, 50.0, 52.0, 54.0, 54.0, 54.0, 54.0])
    window = smooth(0.02, 0.24, pick) * smooth(0.98, 0.76, pick)
    made.normals = lid_turn(face_normal(shut.reshape(-1, 3)).reshape(shut.shape), LID_SHUT - (LID_SHUT - lean)[:, None] * window, 0.0).reshape(-1, 3)
    made.shaded = np.zeros(len(made.points))
    return made.on("lid_r").facing(HEAD + EYE)


def _floor(u):
    """Göz açıklığının alt kenarının yüksekliği."""
    angle = np.linspace(-np.pi, 0, 200)
    size = outline(angle)
    x, z = size * np.cos(angle), size * np.sin(angle)
    return np.interp(u, x, z)


def lashes():
    """Kalın üst kirpik, ucundaki iki tel ve alt kirpik çizgisi."""
    parts = []
    t = np.linspace(0, 1, 24)

    def line(curve, out=0.0019):
        path = spline(np.column_stack([curve, LASH_THICK]), 6)
        far = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path[:, :2], axis=0), axis=1))])
        path = np.stack([np.interp(t * far[-1], far, path[:, i]) for i in range(3)], -1)
        return on_skin(path[:, 0], path[:, 1], out, 0.0008, closed=curve is not LASH_OPEN), path[:, 2]

    def band(curve):
        spots, thick = line(curve)
        return tube(spots, thick, "nine_koyu", sides=6, flat=0.45, up=unit(spots - EYE), color=LASH)

    def flick(curve, at, away, long, wide):
        """Kirpik teli: çizginin at payındaki noktasından çıkar, away yönüne kıvrılır."""
        spots, _ = line(curve)
        root = np.array([np.interp(at, t, spots[:, i]) for i in range(3)])
        way = unit(EYE_AXES.T @ np.asarray(away, float))
        bend = EYE_AXES[1] * long * (0.16 if away[1] > 0 else 0.10)
        path = spline(np.stack([root, root + way * long * 0.55 - bend * 0.4, root + way * long + bend]), 3)
        return tube(path, np.linspace(wide, 0.0002, len(path)), "nine_koyu", sides=5, color=LASH)

    def posed(shape):
        made = shape(LASH_OPEN, True)
        made.points = made.points + HEAD
        shut, joy = unshut(shape(LASH_SHUT, False).points) + HEAD, unshut(shape(LASH_JOY, False).points) + HEAD
        made.keys["shut"], made.keys["joy"] = shut, made.points + joy - shut
        return made.on("lid_r")
    parts.append(posed(lambda curve, opened: band(curve)))
    for at, opened_way, shut_way, long, wide in ((0.70, (0.62, 0.62, 0.45), (0.45, -0.75, 0.45), 0.0074, 0.0019), (0.82, (0.88, 0.42, 0.40), (0.75, -0.55, 0.40), 0.0084, 0.0020)):
        parts.append(posed(lambda curve, opened: flick(curve, at, opened_way if opened else shut_way, long, wide)))

    # Alt kirpik çizgisi: yalnız dış yarıda, ince ve daha açık.
    angle = np.radians(np.linspace(-96, -16, 13))
    thick = 0.00075 * np.sin(np.linspace(0.12, np.pi - 0.25, 13)) ** 0.7

    def low(look):
        size = outline(angle, look) + 0.0004
        return eye_spot(size * np.cos(angle), size * np.sin(angle), RIM + 0.0003)
    under = tube(low(CALM) + HEAD, thick, "nine_koyu", sides=5, color=(0.560, 0.300, 0.300))
    under.keys["smile"] = tube(low(LOOKS["smile"]) + HEAD, thick, "nine_koyu", sides=5).points
    under.keys["shut"] = under.points - EYE_AXES[2] * 0.0030
    parts.append(under.on("head"))
    return parts


BROW = np.array([0.0470, 0.0, 0.0380])


def brow():
    """Sağ kaş: ince, uçları sivrilen yumuşak bir yay. Oyunda yükselir, alçalır ve eğilir; derinin hep önünde kalacak kadar öne alınır."""
    x = np.array([-0.0190, -0.0120, -0.0030, 0.0070, 0.0160, 0.0220])
    z = np.array([-0.0022, 0.0010, 0.0032, 0.0034, 0.0010, -0.0026])
    path = spline(np.column_stack([x, z]), 3)
    ahead = []
    for tilt, up in ((0, 0), (-7, 0.010), (12, -0.004), (24, -0.007)):
        c, s = math.cos(math.radians(tilt)), math.sin(math.radians(tilt))
        spots = front(BROW[0] + path[:, 0] * c - path[:, 1] * s, BROW[2] + path[:, 0] * s + path[:, 1] * c + up)
        ahead.append(spots[:, 1] - 0.4 * max(up, 0.0))
    line = np.stack([BROW[0] + path[:, 0], mix(ahead[0], np.max(ahead, 0), 0.6), BROW[2] + path[:, 1]], -1)
    thick = np.interp(np.linspace(0, 1, len(line)), [0, 0.15, 0.45, 0.8, 1], [0.0008, 0.0022, 0.0026, 0.0018, 0.0005])
    return tube(line + HEAD, thick, "nine_koyu", sides=6, flat=0.90, up=gradient(face_field, line), color=(0.600, 0.350, 0.350)).on("brow_r")


# --- Saç -------------------------------------------------------------------------------

HAIR_ROOT, HAIR, HAIR_TIP = np.array([0.745, 0.455, 0.485]), np.array([0.890, 0.600, 0.640]), np.array([0.850, 0.690, 0.965])
HAIR_SHADE, HAIR_LIGHT = np.array([0.570, 0.315, 0.390]), np.array([1.000, 0.900, 0.890])
STRAND = 0.45
"""Telin desendeki eni: 1 gerçek ölçüdür, küçüldükçe teller genişler ve saç sakinleşir."""
"""Saçın dibi (gül kurusu), ortası (pembe), ucu (lila); tutam aralarındaki gölge ve tepeyi dolanan ışık halkası."""


def scalp(azimuth, elevation, lift=0.0):
    """Kafanın üstünde, deriden lift kadar yukarıdaki nokta. Azimut önden ölçülür, artısı Mina'nın sağıdır (derece)."""
    aim = np.atleast_2d(nine.ray(np.radians(azimuth), np.radians(elevation)))
    return aim * (march(face_field, aim) + np.atleast_1d(lift))[:, None]


def outward(p):
    """Kafanın dikey ekseninden dışa bakan yön; saçın sırtı oraya bakar."""
    p = np.atleast_2d(p)
    axis = np.stack([np.zeros(len(p)), np.full(len(p), -0.012), np.clip(p[:, 2], -0.030, 0.026)], -1)
    return unit(p - axis)


def hair_tone(t, bright=0.0):
    """Dipten uca renk; t 0 dipte, 1 uçta."""
    t = np.asarray(t, float)
    made = mix(mix(HAIR_ROOT, HAIR, smooth(0.0, 0.40, t)[..., None]), HAIR_TIP, smooth(0.50, 1.0, t)[..., None])
    return mix(made, HAIR_LIGHT, np.asarray(bright)[..., None])


# Tutamın kesiti: (yana, dışa, gölge). Ortasından bir oluk geçer; altı daha yassıdır.
SECTION = np.array([(-1.00, 0.00, 0.55), (-0.74, 0.60, 0.12), (-0.36, 0.92, 0.0), (-0.10, 0.74, 0.60), (0.16, 1.00, 0.0), (0.58, 0.80, 0.05), (0.86, 0.40, 0.25), (1.00, 0.00, 0.60),
                    (0.45, -0.55, 0.90), (-0.45, -0.55, 0.90)])
PLAIN_SECTION = np.array([(-1.00, 0.00, 0.55), (-0.45, 0.88, 0.05), (0.10, 0.92, 0.30), (0.68, 0.68, 0.05), (1.00, 0.00, 0.60), (0.00, -0.55, 0.90)])
"""Altta kalan tutamların sade kesiti."""


def tress(points, wide, thick, lean=0.0, flip=False, steps=4, tones=(0.0, 1.0), ring=None, up=None, section=SECTION):
    """Kalın saç tutamı. points başın ortasına göre yol; wide ve thick yarı en ve yarı kalınlık (yol boyunca eşit aralıklı).

    lean kesitin yana yatışıdır (derece): tutamlar kiremit gibi üst üste biner. tones dibin ve ucun renk payı, ring ışık
    halkasının yoldaki yeri."""
    path = spline(np.asarray(points, float), steps)
    count = len(path)
    s = np.linspace(0, 1, count)
    size = [np.interp(s, np.linspace(0, 1, len(row)), row) for row in (wide, thick)]
    size = [np.convolve(np.pad(row, 1, mode="edge"), [0.25, 0.5, 0.25], "valid") for row in size]
    size[0][-1] = size[1][-1] = 0.0
    along = unit(np.gradient(path, axis=0))
    ups = outward(path) if up is None else np.broadcast_to(up, path.shape)
    ups = unit(ups - along * np.sum(ups * along, 1, keepdims=True))
    side = np.cross(along, ups)
    tilt = np.radians(lean) * np.ones(count)
    side, ups = side * np.cos(tilt)[:, None] + ups * np.sin(tilt)[:, None], ups * np.cos(tilt)[:, None] - side * np.sin(tilt)[:, None]
    cut = section * ((-1, 1, 1) if flip else (1, 1, 1))
    sides = len(cut)
    rows = path[:-1, None] + side[:-1, None] * (cut[:, 0] * size[0][:-1, None])[..., None] + ups[:-1, None] * (cut[:, 1] * size[1][:-1, None])[..., None]
    points = np.vstack([rows.reshape(-1, 3), path[0], path[-1]])
    faces = weave(count - 1, sides, closed=True)
    nine.cap(faces, 0, sides, len(points) - 2, flip=True)
    nine.cap(faces, count - 2, sides, len(points) - 1)
    far = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))])
    t = np.append(np.repeat(s[:-1], sides), [0.0, 1.0])
    shade = np.append(np.tile(cut[:, 2], count - 1), [0.6, 0.0])
    halo = 0.0 if ring is None else 0.62 * np.exp(-((t - ring) / 0.075) ** 2) * (1 - shade) * np.append(np.tile(0.55 + 0.45 * np.abs(np.sin(cut[:, 0] * 5 + 1)), count - 1), [0, 0])
    color = mix(hair_tone(tones[0] + (tones[1] - tones[0]) * t, halo), HAIR_SHADE, (shade * (0.95 - 0.45 * t))[:, None])
    # Teller: enine ve boyuna metre. Tutam daralınca teller sıkışmaz, kenarda biter; her tutam desenin başka yerini kullanır.
    start = np.mod(np.abs(path[0] + path[count // 2]) @ (131.0, 57.0, 23.0), 3.0) + 0.3
    spots = np.column_stack([np.append((cut[:, 0] * size[0][:-1, None]).ravel() * STRAND, [0, 0]) + start, np.append(np.repeat(far[:-1], sides), [0, far[-1]])])
    return Part(points + HEAD, faces, "nine_sac", color, spots[np.concatenate([np.array(face) for face in faces])]).facing()


def swaying(part, bone):
    """Tutamın çenenin hizasından aşağısı kendi kemiğiyle sallanabilir."""
    share = smooth(-0.020, -0.110, part.points[:, 2] - HEAD[2])
    return part.weigh({"head": 1.0 - share, bone: share})


BUN_WAY = np.array([0.55, -0.10, 0.83])
BUN_SIZE = 0.0385
RIM_LINE = ((0, 40, 60, 80, 100, 130, 180), (60, 46, 27, 19, 14, 9, 7))
"""Toplanmış saçın alt sınırı: (azimut, yükseklik) derece. Salık saç bunun altından çıkar."""


def crown():
    """Tepedeki saç: ortadan ayrılıp iki yandaki topuza taranmış. Sağ yarı."""
    columns, rows = 60, 9
    b = unit(BUN_WAY)
    e1 = unit(np.cross((0, 0, 1), b))
    e2 = np.cross(b, e1)
    turn = 2 * np.pi * np.arange(columns) / columns
    way = np.cos(turn)[:, None] * e1 + np.sin(turn)[:, None] * e2
    steps = np.radians(np.arange(8, 150, 0.25))
    paths = np.cos(steps)[:, None, None] * b + np.sin(steps)[:, None, None] * way[None]
    azimuth, elevation = np.degrees(np.arctan2(paths[..., 0], paths[..., 1])), np.degrees(np.arcsin(np.clip(paths[..., 2], -1, 1)))
    parting = paths[..., 0] < 0.0
    out = parting | (elevation < np.interp(np.abs(azimuth), *RIM_LINE))
    last = np.argmax(out, 0)
    end = steps[last]
    at_parting = parting[last, np.arange(columns)]
    # Dıştan içe: sınırın altına kıvrılan ince kenar, sonra topuza doğru.
    t = np.concatenate([[0.0, 0.012, 0.05, 0.13], np.linspace(0.26, 1.0, rows - 4)])[:, None]
    s = end[None] * (1 - t) + math.radians(11) * t
    aim = np.cos(s)[..., None] * b + np.sin(s)[..., None] * way[None]
    aim[0, at_parting, 0] = 0.0
    base = march(face_field, unit(aim).reshape(-1, 3)).reshape(rows, columns)
    shape = nine.lobes(turn[None], 15)
    start = np.where(at_parting, 0.0075, 0.0010)[None]
    rise = np.where(at_parting[None], 1 - np.exp(-t / 0.10), 0.55 * smooth(0.0, 0.012, t) + 0.45 * smooth(0.0, 0.16, t))
    lift = start + (0.0150 - start) * rise - 0.0035 * smooth(0.6, 1.0, t) - 0.0050 * (1 - shape) * smooth(0.0, 0.10, t)
    points = unit(aim) * (base + lift)[..., None]
    uv = nine.grid_uv(np.linspace(0, 2 * np.pi, columns + 1) * 0.075 * STRAND, t[:, 0] * 0.16)
    made = Part(points.reshape(-1, 3) + HEAD, weave(rows, columns, closed=True), "nine_sac", uv=uv)
    glow = 0.55 * np.exp(-((unit(aim)[..., 2] - 0.80) / 0.07) ** 2) * shape * smooth(0.05, 0.2, t)
    made.color = hair_tone(np.full(points.shape[:2], 0.28), glow).reshape(-1, 3)
    made.tint(HAIR_SHADE, (0.80 * (1 - shape) * smooth(0.02, 0.15, t) + 0.60 * np.where(at_parting, 1, 0)[None] * np.exp(-t / 0.05)).clip(0, 1).reshape(-1))
    made.tint(HAIR_SHADE, np.repeat(0.6 * smooth(0.78, 1.0, t[:, 0]), columns))
    return made.on("head").facing(HEAD)


def buns():
    """Sağ topuz ve pofuduk tokası."""
    b = unit(BUN_WAY)
    base = b * (march(face_field, b[None])[0] + 0.0130)
    middle = base + b * BUN_SIZE * 0.70
    axes = frame(b)
    sides, rows = 30, 11
    v = np.pi * np.arange(1, rows) / rows
    a = 2 * np.pi * np.arange(sides) / sides - 1.7 * smooth(0, np.pi, v)[:, None]
    ridge = np.abs(np.cos(3 * 2 * np.pi * np.arange(sides) / sides)) ** 5
    size = BUN_SIZE * (1 - 0.13 * ridge * np.sin(v)[:, None] ** 0.6)
    local = np.stack([size * np.sin(v)[:, None] * np.cos(a), size * np.sin(v)[:, None] * np.sin(a), -size * np.cos(v)[:, None] * 0.90], -1).reshape(-1, 3)
    local = np.vstack([local, (0, 0, -BUN_SIZE * 0.90), (0, 0, BUN_SIZE * 0.86)])
    faces = weave(rows - 1, sides, closed=True)
    nine.cap(faces, 0, sides, len(local) - 2, flip=True)
    nine.cap(faces, rows - 2, sides, len(local) - 1)
    uv = nine.grid_uv(np.linspace(0, 2 * np.pi, sides + 1) * BUN_SIZE * STRAND, v * BUN_SIZE, caps=2)
    knot = Part(local @ axes + middle + HEAD, faces, "nine_sac", uv=uv)
    t = np.append(np.repeat(np.linspace(0.30, 0.78, rows - 1), sides), [0.3, 0.80])
    glow = np.append(np.repeat(0.45 * np.exp(-((v - 2.0) / 0.28) ** 2), sides) * np.tile(1 - ridge, rows - 1), [0, 0])
    knot.color = hair_tone(t, glow)
    knot.tint(HAIR_SHADE, np.append(np.tile(0.75 * ridge, rows - 1), [0, 0]))
    k = 2 * np.pi * np.arange(28) / 28
    ring = np.stack([0.0280 * np.cos(k), 0.0280 * np.sin(k), np.full(28, -BUN_SIZE * 0.70)], -1)
    scrunch = tube(ring @ axes + middle + HEAD, 0.0088 * (1 + 0.16 * np.cos(7 * k)), "kiz_ic", sides=6, closed=True, color=(1.0, 0.960, 0.950))
    return [knot.facing().on("head"), scrunch.dyed(1, (1.0, 0.960, 0.950)).on("head")]


def hang(azimuth, heights, sizes, shift=0.0):
    """Kafadan sarkan saçın yolu: yatay çevre yarıçapı sizes, yükseklik heights; azimut önden ölçülür (derece)."""
    a = np.radians(np.asarray(azimuth, float) + np.linspace(0, 1, len(heights)) ** 2 * shift)
    r = np.asarray(sizes, float)
    return np.stack([np.sin(a) * r, np.cos(a) * r * 1.06 - 0.012, np.asarray(heights, float)], -1)


BACK_Z = [0.050, 0.020, -0.010, -0.045, -0.080, -0.110, -0.135]
BACK_R = [0.0980, 0.1100, 0.1185, 0.1230, 0.1215, 0.1150, 0.1050]


def back_hair():
    """Ensedeki kısa, küt saç: altta gölgeli bir kabuk, üstünde birbirine binen kalın tutamlar."""
    turn = np.linspace(66, 294, 35)
    z = np.array(BACK_Z)
    rows = np.stack([hang(turn, [h] * len(turn), [r - 0.007] * len(turn)) for h, r in zip(z, BACK_R)])
    rows[-1, :, 2] -= 0.0085 * np.abs(np.sin(np.radians(turn) * 13))
    shape = np.ones(len(turn))
    shell = Part(rows.reshape(-1, 3) + HEAD, weave(*rows.shape[:2]), "nine_sac")
    shell.color = mix(hair_tone(np.repeat(np.linspace(0.1, 0.85, len(z)), len(turn))), HAIR_SHADE, (0.35 + 0.25 * (1 - np.tile(shape, len(z))))[:, None])
    inside = Part(shell.points - outward(shell.points - HEAD) * 0.004, shell.faces, "nine_sac")
    inside.color = mix(shell.color, (0.900, 0.690, 0.760), 0.45)
    parts = [shell.facing(HEAD), inside.facing(HEAD, inward=True)]
    # Önce alttakiler, sonra aralarını örten üsttekiler: (azimut, uç yüksekliği, yarı en, ucun kayması, kabarıklık)
    under = [(72, -0.146, 0.0220, 3), (103, -0.158, 0.0290, -5), (147, -0.162, 0.0300, -4), (191, -0.163, 0.0300, 5), (235, -0.160, 0.0300, 4), (259, -0.158, 0.0290, 5), (288, -0.146, 0.0220, -3)]
    over = [(80, -0.153, 0.0285, 7), (125, -0.147, 0.0320, 7), (169, -0.150, 0.0330, 6), (213, -0.148, 0.0330, -6), (251, -0.147, 0.0300, -7), (280, -0.154, 0.0285, -7)]
    for spots, layer in ((under, 0.0), (over, 0.0050)):
        for k, (at, low, wide, shift) in enumerate(spots):
            z = np.array(BACK_Z + [low])
            r = np.array(BACK_R + [0.0900]) + layer * np.array([0, 0, 0.6, 1, 1, 1, 1, 1])
            parts.append(tress(hang(at, z, r, shift), wide * np.array([0.70, 0.92, 1.0, 1.0, 0.96, 0.84, 0.56, 0]), [0.004, 0.0070, 0.0085, 0.0095, 0.0095, 0.0085, 0.0060, 0],
                               lean=5 if shift < 0 else -5, flip=shift < 0, steps=2, tones=(0.10, 1.0), ring=0.30, section=SECTION if layer else PLAIN_SECTION))
    return [swaying(part, "lock_b") for part in parts]


FRINGE = ((18, 14, 17.0, 0.0245, 0.0185, 8, -5, 13), (-15, -17, 20.5, 0.0235, 0.0190, -7, -6, -14), (3, 3, 13.5, 0.0150, 0.0215, 5, -6, 3), (33, 37, 12.5, 0.0205, 0.0160, 8, 3, 34),
          (-31, -35, 14.5, 0.0210, 0.0160, -8, -5, -31), (47, 54, 2.0, 0.0205, 0.0200, 8, 5, 53), (-47, -52, 3.5, 0.0205, 0.0200, -8, -5, -46),
          (25, 26, 8.5, 0.0085, 0.0205, 4, 4, 23), (-7, -8, 15.5, 0.0080, 0.0225, -4, -7, -6), (-24, -25, 11.5, 0.0085, 0.0205, -4, -6, -22))
"""Kâkülün tutamları: kök ve uç azimutu, ucun yüksekliği (derece), yarı en, kabarıklık (m), yatış, ucun yana kıvrılması ve toka çıkınca düştüğü azimut.
Enleri ve boyları bilerek farklıdır; sondaki üçü aralardan sarkan ince tutamlardır."""


def on_scalp(points):
    a, e, up = np.array(points, float).T
    return scalp(a, e, up)


def fringe():
    """Kâkül. fallen biçiminde toka çıkmıştır: bütün kâkül gözlerin üstüne düşer."""
    parts = []
    full = np.array([0.28, 0.66, 0.92, 1.0, 1.0, 0.90, 0.62, 0.0])
    deep = np.array([0.0030, 0.0070, 0.0095, 0.0105, 0.0102, 0.0088, 0.0062, 0.0])
    share = np.array([0, 0.155, 0.325, 0.515, 0.720, 0.885, 1.0])
    for root, tip, low, wide, high, lean, curl, fell in FRINGE:
        thin = wide < 0.012

        def lock(end, floor, out, bend):
            up = np.array([0.0090, high * 0.95, high * 1.10, high * 1.05, high * 0.92, high * 0.72 + out, 0.0065 + out])
            path = np.column_stack([root * 0.55 + (end - root * 0.55) * share ** 0.9 + bend * (share ** 4 - 0.35 * np.sin(np.pi * share)), 80 + (floor - 80) * share, up])
            return tress(on_scalp(path), wide * full, deep * (0.62 if thin else 1.0), lean=lean, flip=root < 0, steps=2 if thin else 3, tones=(0.05, 0.92), ring=0.42, section=PLAIN_SECTION if thin else SECTION)
        made = lock(tip, low, 0.0, curl)
        made.keys["fallen"] = lock(fell, -24.0 - 2.5 * (root % 3), 0.0065, 0.5 * curl).points
        parts.append(made)
    # Tokayla yana tutturulan perçem: ortadan sol şakağa süzülür; toka çıkınca burnun üstüne düşer.
    wide, thick = 0.0170 * np.array([0.3, 0.7, 0.95, 1.0, 0.95, 0.80, 0.50, 0]), [0.003, 0.006, 0.0085, 0.0090, 0.0088, 0.0075, 0.0050, 0]
    held = [(-3, 82, 0.010), (-10, 72, 0.022), (-21, 61, 0.0265), (-33, 50, 0.0275), (-44, 39, 0.0265), (-53, 27, 0.0235), (-59, 14, 0.0190), (-62, 2, 0.0130)]
    loose = [(-3, 82, 0.010), (-6, 70, 0.022), (-8, 57, 0.0265), (-9, 43, 0.0280), (-9, 28, 0.0270), (-8, 10, 0.0260), (-5, -11, 0.0240), (1, -31, 0.0180)]
    made = tress(on_scalp(held), wide, thick, lean=-6, flip=True, steps=3, tones=(0.10, 1.0), ring=0.30)
    made.keys["fallen"] = tress(on_scalp(loose), wide, thick, lean=-4, flip=True, steps=3).points
    return [part.on("head") for part in parts + [made]]


def side_hair():
    """Yüzü çerçeveleyen yan tutamlar."""
    parts = []
    for side in (1, -1):
        flip, bone = side < 0, "lock_r" if side > 0 else "lock_l"
        # Şakaktan çenenin altına inen kalın tutam; yandan bakınca göz ve yanak açıkta kalsın diye geride durur.
        a, e, up = np.array([(51, 68, 0.0080), (58, 49, 0.0152), (64, 30, 0.0162), (67, 12, 0.0152), (68, -6, 0.0142), (67, -23, 0.0150)]).T
        path = np.vstack([scalp(a, e, up), (0.0905, 0.0490, -0.0850), (0.0815, 0.0520, -0.1200), (0.0710, 0.0530, -0.1480), (0.0585, 0.0510, -0.1720)]) * (side, 1, 1)
        parts.append(swaying(tress(path, 0.0198 * np.array([0.5, 0.92, 1.0, 1.0, 1.0, 0.98, 0.92, 0.80, 0.52, 0]), [0.003, 0.007, 0.0095, 0.0105, 0.0105, 0.0100, 0.0095, 0.0085, 0.0060, 0],
                                   lean=-10 * side, flip=flip, steps=3, tones=(0.08, 1.0), ring=0.22), bone))
    return parts


def stray():
    """Asi tel: tepeden fışkırıp öne kıvrılır. Başlığın altında kalmasın diye ayrı bir parçadır."""
    parts = []
    top = march(face_field, np.array([[0.0, 0, 1.0]]))[0]
    for points, wide in (([(0.002, 0.004, 0.004), (0.004, -0.004, 0.024), (0.012, -0.002, 0.042), (0.026, 0.006, 0.050), (0.040, 0.013, 0.044)], 0.0075),
                         ([(-0.002, 0.000, 0.004), (-0.006, -0.010, 0.020), (-0.015, -0.014, 0.030), (-0.026, -0.012, 0.030)], 0.0055)):
        count = len(points)
        parts.append(tress(np.array(points) + (0, 0, top), wide * np.linspace(1, 0.45, count) * np.append(np.ones(count - 1), 0), 0.0042 * np.append(np.ones(count - 1), 0), flip=points[-1][0] < 0,
                           steps=3, tones=(0.30, 0.90), up=(0.1, 1.0, 0.3)).on("head"))
    return parts


def twist():
    """Toplanan saçla salık saçın sınırını saran burgu örgü. Sağ yarı: şakaktan enseye."""
    rows, sides = 34, 8
    s = np.linspace(0, 1, rows)
    azimuth = 68 + 112 * s
    path = scalp(azimuth, np.interp(azimuth, *RIM_LINE) + 0.5, 0.0125)
    size = 0.0098 * np.interp(s, [0, 0.12, 0.8, 1], [0.45, 0.9, 1.0, 0.9])
    along, ups = unit(np.gradient(path, axis=0)), outward(path)
    ups = unit(ups - along * np.sum(ups * along, 1, keepdims=True))
    side = np.cross(along, ups)
    # Oluklar örgünün kendi sütunlarıdır; sütunlar yol boyunca burulur.
    swell = np.array([0.58, 0.92, 1.08, 0.94] * 2)
    angle = 2 * np.pi * np.arange(sides) / sides + (np.radians(45) * np.arange(rows))[:, None]
    ring = np.cos(angle)[..., None] * side[:, None] + np.sin(angle)[..., None] * ups[:, None]
    made = Part((path[:, None] + ring * (size[:, None] * swell)[..., None]).reshape(-1, 3) + HEAD, weave(rows, sides, closed=True), "nine_sac")
    made.uv = nine.grid_uv(np.linspace(0, 2 * np.pi, sides + 1) * 0.012 * STRAND, s * 0.22)
    groove = np.tile([1.0, 0.25, 0.0, 0.15] * 2, rows)
    made.color = mix(hair_tone(np.full(len(groove), 0.45), 0.30 * (1 - groove) * np.clip(np.sin(angle), 0, 1).ravel()), HAIR_SHADE, 0.85 * groove[:, None])
    return made.on("head").facing()


def hair():
    return nine.both([crown(), twist()] + buns()) + back_hair() + side_hair() + [part.on("head") for part in nine.bow(pinned(180, 7, 0.0235), 0.058, (0.985, 0.955, 1.000), (0.800, 0.700, 0.950), paint="kiz_sus")]


# --- Tokalar ---------------------------------------------------------------------------

STAR, HEART = (1.0, 0.850, 0.420), (1.0, 0.560, 0.660)


def pinned(azimuth, elevation, lift, turn=0.0):
    """Saça takılan süsün yeri: süsün (sağ, yukarı, dışa) noktalarını başa taşır. turn bakana göre saat yönünde döner (derece)."""
    spot = scalp(azimuth, elevation, lift)[0]
    out = outward(spot)[0]
    up = unit(np.array([0, 0, 1.0]) - out * out[2])
    right = np.cross(up, out)
    c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
    axes = np.stack([right * c - up * s, up * c + right * s, out])
    return lambda local: np.asarray(local, float) @ axes + spot + HEAD


def star_clip(place):
    """Kâkülü tutan yıldız toka; üstünde uyuyan minik bir yüz var. Gözlüğün oyundaki işini görür."""
    parts = [puffy(kawaii.yildiz_cizgisi(0.050, adim=3), 0.0085, place, STAR)]
    for side in (-1, 1):
        arc = np.linspace(0.15, np.pi - 0.15, 7)
        parts.append(tube(place(np.column_stack([side * 0.0062 + 0.0026 * np.cos(arc), 0.0006 - 0.0020 * np.sin(arc), np.full(7, 0.0086)])), 0.00065, "kiz_sus", sides=5, color=(0.420, 0.230, 0.220)))
        parts.append(dot(place, (side * 0.0098, -0.0032, 0.0074), (0.0019, 0.0013, 0.0008), (1.0, 0.600, 0.600)))
    arc = np.linspace(0.2, np.pi - 0.2, 6)
    parts.append(tube(place(np.column_stack([0.0018 * np.cos(arc), -0.0030 - 0.0014 * np.sin(arc), np.full(6, 0.0086)])), 0.00055, "kiz_sus", sides=5, color=(0.420, 0.230, 0.220)))
    return [part.on("head") for part in parts]


def small_clips():
    """Sağ şakaktaki kalp ve çilek tokalar."""
    place = pinned(46, 36, 0.0285, 14)
    parts = [puffy(kawaii.kalp_cizgisi(0.027, 28), 0.0070, place, HEART), dot(place, (-0.0050, 0.0040, 0.0060), (0.0024, 0.0016, 0.0010), (1.0, 0.900, 0.920))]
    return [part.on("head") for part in parts + nine.berry(pinned(58, 22, 0.0300, 20), paint="kiz_sus")]


def bun_middle():
    """Sağ topuzun ortası."""
    b = unit(BUN_WAY)
    return b * (march(face_field, b[None])[0] + 0.0130 + BUN_SIZE * 0.70) + HEAD


def berry_ties():
    """Çilek takımı: topuzların önünde iri birer çilek, sağ şakakta küçük bir çilek ve beyaz çiçek."""
    parts = []
    for side in (1, -1):
        out = unit((side * 0.42, 1.0, -0.10))
        parts += nine.berry(seated_on(bun_middle() * (side, 1, 1) + out * BUN_SIZE * 0.98 - (0, 0, 0.012), out, (-side * 0.18, 0, 1.0)), 1.45, paint="kiz_sus")
    parts += nine.berry(pinned(58, 22, 0.0300, 20), seeds=4, paint="kiz_sus")
    place = pinned(46, 36, 0.0285, 14)
    parts += [puffy(kawaii.cicek_cizgisi(0.030, 5, 30), 0.0055, place, (1.0, 0.985, 0.970), rows=3), dot(place, (0, 0, 0.0048), (0.0048, 0.0048, 0.0030), STAR, segments=10)]
    return [part.on("head") for part in parts]


# --- Uyku bandı ------------------------------------------------------------------------

NIGHT, MOON = np.array([0.700, 0.690, 0.950]), np.array([1.000, 0.960, 0.800])


def sleep_mask():
    """Tepeye kaldırılmış uyku bandı: kapalı gözlü pofuduk maske ve başı dolanan lastiği."""
    up, ahead = np.array([0, -math.sin(math.radians(64)), math.cos(math.radians(64))]), np.array([0, math.cos(math.radians(64)), math.sin(math.radians(64))])

    def place(local):
        """Maskenin (sağa, yukarı, kabarıklık) noktası; kâkülün üstünde başın eğriliğini izler. Sağ, bakana göredir."""
        local = np.asarray(local, float).reshape(-1, 3)
        aim = unit(ahead * 0.137 - np.outer(local[:, 0], (1.0, 0, 0)) + np.outer(local[:, 1], up))
        return aim * (march(face_field, aim) + 0.0300 + 0.05 * np.maximum(-local[:, 1], 0) + local[:, 2])[:, None] + HEAD
    line = kawaii.yuvarla([(-0.0640, 0.0040), (-0.0530, 0.0270), (0.0, 0.0300), (0.0530, 0.0270), (0.0640, 0.0040), (0.0520, -0.0230), (0.0240, -0.0270), (0.0, -0.0150), (-0.0240, -0.0270), (-0.0520, -0.0230)][::-1], 0.42, 2)
    line = np.array(line)
    parts = [puffy(line, 0.0105, place, NIGHT, rows=4, shrink=0.34, paint="kiz_ic").dyed(3, NIGHT)]
    parts.append(tube(place(np.column_stack([line, np.full(len(line), 0.0020)])), 0.0032, "kiz_ic", sides=5, closed=True, color=MOON).dyed(4, MOON))
    dark = (0.300, 0.230, 0.450)
    for side in (1, -1):
        arc = np.linspace(0.10, np.pi - 0.10, 9)
        curve = np.column_stack([side * 0.0285 + 0.0130 * np.cos(arc), 0.0065 - 0.0095 * np.sin(arc), np.full(9, 0.0112)])
        parts.append(tube(place(curve), 0.0016, "kiz_sus", sides=5, color=dark))
        for k in (1, 3, 5, 7):
            way = np.array([math.cos(arc[k]), -math.sin(arc[k]) - 0.4])
            tip = curve[k] + np.append(unit(way) * 0.0062, 0.0004)
            parts.append(tube(place(np.array([curve[k], tip])), [0.0012, 0.0005], "kiz_sus", sides=4, color=dark))
        parts.append(dot(place, (side * 0.0455, -0.0060, 0.0092), (0.0050, 0.0034, 0.0010), (1.0, 0.640, 0.740), segments=10))
    star = np.array(kawaii.yildiz_cizgisi(0.0130, adim=1))
    parts.append(puffy(star, 0.0030, lambda local: place(np.asarray(local) + (0, 0.0130, 0.0100)), STAR, rows=2))
    for side in (1, -1):
        spots = spline([(side * 45, 55, 0.0300), (side * 60, 45, 0.0270), (side * 84, 34, 0.0215), (side * 115, 30, 0.0205), (side * 150, 29, 0.0205), (side * 180, 29, 0.0205)], 4)
        path = scalp(spots[:, 0], spots[:, 1], spots[:, 2])
        parts.append(tube(path + HEAD, 0.0088, "kiz_ic", sides=6, flat=0.26, up=outward(path), color=NIGHT * 0.94).dyed(3, NIGHT))
    return [part.on("head") for part in parts]


CLIP = (-45, 39, 0.0350, -16)
"""Yıldız tokanın yeri: azimut, yükseklik, kabarıklık, dönüklük."""


# --- İskelet ---------------------------------------------------------------------------

SHOULDER = np.array([0.1040, -0.0050, 1.0980])
ELBOW = nine._limb(SHOULDER, nine.ARM_DIR, 0.216)
WRIST = nine._limb(ELBOW, nine.FORE_DIR, 0.198)
ARM_DIR, FORE_DIR = nine.ARM_DIR, nine.FORE_DIR
NECK = np.array([0.0, 0.0020, 1.1520])
SKULL = np.array([0.0, 0.0140, 1.2000])

# Nine'nin eli ve iskeleti kendi modülündeki ölçüleri okur; onlara Mina'nın bileği verilir.
nine.WRIST = WRIST

JOINTS = {
    "root": (0, 0, 0), "hips": (0, 0, 0.798), "skirt": (0, 0, 0.885), "spine": (0, -0.004, 0.893), "chest": (0, -0.006, 1.005), "neck": NECK, "head": SKULL,
    "eye_r": grown(HEAD + EYE), "lid_r": grown(HEAD + EYE), "brow_r": grown(HEAD + front(BROW[0], BROW[2]) - (0, 0.0100, 0)),
    "shoulder_r": (0.034, -0.006, 1.114), "upper_arm_r": SHOULDER, "forearm_r": ELBOW, "hand_r": WRIST,
    "fingers_r": nine.on_hand(0.074, 0.0, 0.0), "tips_r": nine.on_hand(0.100, 0.0, 0.004), "index_r": nine.on_hand(0.074, 0.0, 0.0), "index_tip_r": nine.on_hand(0.100, 0.0, 0.004),
    "thumb_r": nine.on_hand(0.026, 0.030, 0.007),
    "thigh_r": (0.076, 0, 0.798), "shin_r": (0.079, 0.010, 0.447), "foot_r": (0.082, -0.012, 0.085),
}
# Kemikler Nine ile aynıdır; yalnız eklemlerin yeri değişir. Sona saç tutamlarının kemikleri eklenir.
BONES = {bone: (parent, np.asarray(JOINTS[bone] if bone in JOINTS else np.asarray(JOINTS[bone[:-2] + "_r"]) * (-1, 1, 1), float)) for bone, (parent, _) in nine.BONES.items()}
BONES |= {"lock_" + side: ("head", grown(HEAD + np.array(at))) for side, at in (("r", (0.1050, 0.0500, -0.0200)), ("l", (-0.1050, 0.0500, -0.0200)), ("b", (0, -0.1200, -0.0100)))}
nine.BONES = BONES


# --- Kapüşonlu -------------------------------------------------------------------------

HOODIE, HOODIE_LIGHT = np.array([1.000, 0.735, 0.815]), np.array([1.000, 0.945, 0.940])
DUNGAREE, DUNGAREE_SHADE = np.array([0.795, 0.725, 0.965]), np.array([0.665, 0.580, 0.880])
CREAM = np.array([1.000, 0.965, 0.945])
STRAP, TRIM, PATCH = mix(DUNGAREE, DUNGAREE_SHADE, 0.35), mix(DUNGAREE, CREAM, 0.55), mix(DUNGAREE, CREAM, 0.85)
"""Salopetin ikinci (askı, kuşak), üçüncü (kıvrım, cep ağzı) ve dördüncü (yama, göğüs cebi, dikiş) boyası; birincisi DUNGAREE.
Kapüşonluda sırasıyla kumaş, astar ve iki manşet şeridi."""


def sided(p):
    return np.stack([np.abs(p[..., 0]), p[..., 1], p[..., 2]], -1)


def trunk_field(p):
    """Bol kapüşonlunun gövdesi: yastık gibi düz, vücut hattı yoktur."""
    q = sided(p)
    d = slab(q, 0.1360 - 0.0100 * smooth(0.940, 0.880, q[..., 2]), 0.0980 - 0.0090 * smooth(0.940, 0.880, q[..., 2]), 2.7)
    d = np.maximum(d, 0.840 - q[..., 2])
    d = carve(d, 1.128 - q[..., 2], 0.070)
    d = join(d, stick(q, (0.020, -0.006, 1.098), (0.084, -0.006, 1.086), 0.060, 0.050), 0.040)
    return join(d, egg(q, (0, -0.002, 1.140), (0.060, 0.056, 0.036)), 0.030)


def arm_field(p, extra=0.0):
    q = sided(p)
    path = [SHOULDER - ARM_DIR * 0.020, SHOULDER + ARM_DIR * 0.080, ELBOW, ELBOW + (WRIST - ELBOW) * 0.62, ELBOW + (WRIST - ELBOW) * 0.90]
    return nine.rope(q, path, [r + extra for r in (0.050, 0.053, 0.050, 0.055, 0.037)])


def top_field(p):
    return join(trunk_field(p), arm_field(p), 0.034)


def trunk_weights(p):
    """Gövdenin üstünde duran her şeyin ağırlığı."""
    side = np.where(p[:, 0] >= 0, "r", "l")
    q = sided(p)
    z = q[:, 2]
    hips, chest = 1 - smooth(0.830, 0.915, z), smooth(0.945, 1.045, z)
    arm = smooth(-0.030, 0.045, trunk_field(q) - arm_field(q))
    upper = arm * smooth(-0.030, 0.060, (q - SHOULDER) @ ARM_DIR)
    collar = 0.7 * smooth(0.040, 0.100, q[:, 0]) * smooth(1.050, 1.115, z)
    shoulder = (arm - upper) + (1 - arm) * collar
    fore = upper * smooth(-0.040, 0.040, (q - ELBOW) @ unit(ARM_DIR + FORE_DIR))
    trunk = 1 - upper - shoulder
    made = {"hips": trunk * hips, "spine": trunk * (1 - hips - chest), "chest": trunk * chest}
    for s in "rl":
        here = side == s
        made["shoulder_" + s], made["upper_arm_" + s], made["forearm_" + s] = shoulder * here, (upper - fore) * here, fore * here
    return made


def pattern_uv(part, picks):
    """Bölge bölge silindir sarması; picks: (yüz seçen ağırlık, harita) çiftleri, ilki tabandır. Birim metredir, desen buna dizilir."""
    made = nine.around_uv(part, picks[0][1])
    for share, chart in picks[1:]:
        here = np.repeat([share[list(face)].mean() > 0.5 for face in part.faces], [len(face) for face in part.faces])
        made = np.where(here[:, None], nine.around_uv(part, chart), made)
    return made


def girth(wide, deep, power):
    """Yuvarlak köşeli kesitin çevresi: (önden ölçülen açı, o açıya kadar yay uzunluğu) tablosu. Desen kumaşın yüzünde böyle
    ölçülünce önde de yanda da aynı boyda kalır."""
    turn = np.linspace(-np.pi, np.pi, 721)
    far = reach(turn, wide, deep, power)
    line = np.stack([np.sin(turn) * far, np.cos(turn) * far], -1)
    along = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))])
    return turn, along - along[360]


def trunk_chart(p):
    turn, along = girth(0.1360, 0.0980, 2.7)
    whole = along[-1] - along[0]
    return np.interp(np.arctan2(p[:, 0], p[:, 1]), turn, along) / whole * 2 * np.pi, np.full(len(p), whole / (2 * np.pi)), p[:, 2] - 0.90


def hoodie():
    part = nine.solid(top_field, (-0.46, -0.16, 0.76), (0.46, 0.16, 1.20), 0.0065, 3200, "kiz_kapuson")
    part = nine.even(part, top_field, lambda p: 0.0290 - 0.0065 * smooth(-0.010, 0.020, trunk_field(p) - arm_field(p)))
    q = sided(part.points)
    arm = trunk_field(q) > arm_field(q)
    # Etek ucu salopetin, yaka kapüşonun, kol ucu manşetin içinde kalır; oralardaki yüzler atılır.
    fore = (q - ELBOW) @ FORE_DIR / np.linalg.norm(WRIST - ELBOW)
    part.cut((q[:, 2] < 0.868) & ~arm | (np.hypot(q[:, 0], part.points[:, 1]) < 0.040) & (q[:, 2] > 1.10) | arm & (fore > 0.88)).trim()
    p, q = part.points, sided(part.points)
    arm = (trunk_field(q) > arm_field(q)).astype(float)
    part.weigh(trunk_weights(p))
    part.color[:] = HOODIE
    part.tint(HOODIE * (0.93, 0.84, 0.90), 0.55 * np.exp(-((trunk_field(q) - arm_field(q)) / 0.020) ** 2) * smooth(1.10, 1.02, p[:, 2]))

    def arm_chart(p):
        q = sided(p) - SHOULDER
        along = q @ ARM_DIR
        out = q - along[:, None] * ARM_DIR
        return np.arctan2(out @ np.cross(ARM_DIR, (0, 1.0, 0)), out[:, 1]) + 9.0 * np.sign(p[:, 0]), np.full(len(p), 0.052), along
    part.uv = pattern_uv(part, [(None, trunk_chart), (arm, arm_chart)])
    return part.dyed(1, HOODIE)


def cuff():
    """Kabarık yenin ucundaki fitilli lastik; elin dibine kadar iner. İçinde bileğin gölgeli teni görünür."""
    sides = 28
    angle = 2 * np.pi * np.arange(sides) / sides
    valley = np.where(np.arange(sides) % 2, 1.0, 0.0)
    around = np.cos(angle)[:, None] * nine.HAND[1] + np.sin(angle)[:, None] * nine.HAND[2]

    def sleeve(along, size, deep, paint, color):
        along, size, deep = (np.asarray(row, float) for row in (along, size, deep))
        # Elin başparmak yanı daha geniştir; lastik o yana kayar ki el fitillerin arasından çıkmasın.
        aside = np.interp(along, [0.90, 1.00], [0.0, 0.0072])
        middle = ELBOW + (WRIST - ELBOW) * along[:, None] + nine.HAND[1] * aside[:, None]
        points = middle[:, None] + around[None] * (size[:, None] - 0.0030 * deep[:, None] * valley)[..., None]
        return Part(points.reshape(-1, 3), weave(len(along), sides, closed=True), paint, color)
    deep = np.array([0.0, 0.0, 0.5, 1.0, 1.0, 1.0, 0.8, 0.0, 0.0, 0.0])
    made = sleeve([0.850, 0.885, 0.918, 0.950, 0.980, 1.012, 1.040, 1.056, 1.050, 1.034],
                  [0.0300, 0.0400, 0.0400, 0.0388, 0.0386, 0.0392, 0.0410, 0.0396, 0.0356, 0.0338], deep, "kiz_kapuson", (1.0, 1.0, 1.0))
    shade = 0.62 * deep[:, None] * valley
    made.tint((0.900, 0.800, 0.860), shade.ravel())
    # İki renk şerit: manşetin ortasında açık, onun altında kendi rengi, sonra ikinci şerit.
    made.weights = {"forearm_r": np.ones(len(made.points))}
    made.facing()
    owner = np.array([0, 0, 1, 0, 2, 0, 0, 0, 0])[[min(face) // sides for face in made.faces]]
    made = split(made, owner, [(1, None), (3, None), (4, None)])
    for part, color in zip(made, (HOODIE, CREAM, DUNGAREE)):
        part.color, part.base = part.color * color, color
    # Elin kumaşa değdiği çizgi belli olmasın diye yenin içi ten rengidir; giysi değişse de böyle kalır.
    skin_in = sleeve([1.042, 1.028, 1.008], [0.0352, 0.0290, 0.0110], [0, 0, 0], "nine_ten", SKIN)
    skin_in.color[:] = np.repeat([SKIN * (0.80, 0.62, 0.62), SKIN * (0.93, 0.84, 0.82), SKIN * 0.95], sides, axis=0)
    return made + [skin_in.facing(WRIST + FORE_DIR * 0.2, inward=True).on("forearm_r")]


def hand():
    """Nine'nin elinden daha ince, genç bir el."""
    solid = nine.solid
    # Aynı el, biraz daha az üçgenle.
    nine.solid = lambda *field, **more: solid(*field[:4], 1350, *field[5:], **more)
    made = nine.hand()
    nine.solid = solid
    q = (made.points - WRIST) @ nine.HAND.T
    q[:, 1] = 0.90 * (q[:, 1] - 0.004) + 0.004
    q[:, 2] *= 0.90
    made.points = WRIST + q @ nine.HAND
    made.color = np.clip(made.color + SKIN - tone("nine_ten"), 0, 1)
    return made


def neck():
    k = np.linspace(0, 1, 6)[:, None]
    path = np.array([0, -0.002, 1.105]) * (1 - k) + np.array([0, 0.0220, 1.2500]) * k
    part = tube(path, np.interp(k[:, 0], [0, 0.35, 0.65, 1], [0.044, 0.0290, 0.0280, 0.0360]), "nine_ten", sides=16, color=SKIN)
    z = part.points[:, 2]
    part.tint((0.930, 0.650, 0.595), 0.45 * smooth(1.165, 1.215, z))
    head, chest = smooth(1.178, 1.212, z), 1 - smooth(1.128, 1.160, z)
    return part.weigh({"head": head, "chest": chest, "neck": 1 - head - chest})


# --- Sırttaki kapüşon ------------------------------------------------------------------

def hood_shell(p):
    """Boynu saran kalın yaka ve sırta yatmış kapüşon, dolu hâliyle."""
    q = sided(p)
    ring = [(0.0, 0.0560, 1.1440), (0.0330, 0.0480, 1.1520), (0.0580, 0.0190, 1.1670), (0.0660, -0.0230, 1.1790), (0.0530, -0.0660, 1.1810), (0.0, -0.0830, 1.1810)]
    d = nine.rope(q, ring, [0.0220, 0.0225, 0.0240, 0.0255, 0.0270, 0.0280])
    return join(d, egg(q, (0, -0.1080, 1.0980), (0.1020, 0.0520, 0.0820)), 0.030)


def hood_field(p):
    """İçi oyulmuş kapüşon; ağzı yukarı bakar."""
    return carve(hood_shell(p), egg(sided(p), (0, -0.0950, 1.1900), (0.0600, 0.0330, 0.0800)), 0.010)


def hood():
    part = nine.solid(hood_field, (-0.14, -0.19, 0.98), (0.14, 0.11, 1.23), 0.0055, 2600, "kiz_kapuson")
    part = nine.even(part, hood_field, lambda p: np.full(len(p), 0.0205))
    inner = smooth(-0.0015, -0.0055, hood_shell(part.points))
    part.uv = pattern_uv(part, [(None, trunk_chart)])
    part.on("chest")
    # Renk sınırı biyenin altında kalır.
    outside, lining = split(part, [int(inner[list(face)].mean() > 0.5) for face in part.faces], [(1, HOODIE), (2, HOODIE_LIGHT)])
    lining.tint(HOODIE_LIGHT * (0.86, 0.76, 0.80), 0.6 * smooth(1.165, 1.110, lining.points[:, 2]))
    # Ağzının çevresindeki biye: oyuğun kumaşın dış yüzünü kestiği çizgi.
    turn = 2 * np.pi * np.arange(30) / 30
    lift = np.radians(np.linspace(-89, 40, 400))
    way = np.stack([np.cos(lift)[:, None] * np.sin(turn), np.cos(lift)[:, None] * np.cos(turn), np.broadcast_to(np.sin(lift)[:, None], (400, 30))], -1)
    spots = np.array([0, -0.0950, 1.1900]) + way * (0.0600, 0.0330, 0.0800)
    first = np.argmax(hood_shell(spots) > -0.0010, 0)
    rim = spots[first, np.arange(30)]
    for _ in range(3):
        rim = 0.25 * np.roll(rim, 1, 0) + 0.5 * rim + 0.25 * np.roll(rim, -1, 0)
    piping = tube(rim, 0.0062, "kiz_kapuson", sides=6, closed=True, color=HOODIE_LIGHT)
    return [outside, lining, piping.dyed(2, HOODIE_LIGHT).on("chest")]


def on_hood(x, z, lift=0.0):
    """Kapüşonun sırt yüzündeki yer ve oradan dışa bakan yön."""
    start = np.array([x, -0.1080, z])
    ahead = np.array([[0, -1.0, 0]])
    spot = start + ahead[0] * march(lambda q: hood_field(q + start), ahead, 0.0, 0.12)[0]
    out = unit(gradient(hood_field, spot[None]))[0]
    return spot + out * lift, out


def hood_face():
    """Kapüşonun sırtı uyuyan bir kedi yüzüdür: kulaklar, kapalı gözler, burun, bıyık."""
    parts = []
    dark = (0.560, 0.290, 0.360)
    for side in (1, -1):
        spot = np.array([side * 0.0660, -0.1200, 1.1500])
        up = unit((side * 0.42, -0.28, 1.0))
        parts += nine.ear_shell(seated_on(spot, (0, -1.0, 0.1), up), 0.0560, 0.0560, HOODIE, HOODIE_LIGHT, "kiz_kapuson")
        place = seated_on(*on_hood(side * 0.0360, 1.0850))
        arc = np.linspace(0.15, np.pi - 0.15, 7)
        parts.append(tube(place(np.column_stack([0.0110 * np.cos(arc), 0.0040 - 0.0085 * np.sin(arc), np.full(7, 0.0008)])), 0.0017, "kiz_sus", sides=5, color=dark))
        place = seated_on(*on_hood(side * 0.0560, 1.0640))
        parts.append(dot(place, (0, 0, 0), (0.0105, 0.0070, 0.0022), (1.0, 0.560, 0.640), segments=16, paint="kiz_kapuson"))
        for k, lean in ((0, 0.12), (1, -0.16)):
            place = seated_on(*on_hood(side * 0.0740, 1.0790 - 0.0120 * k))
            parts.append(tube(place(np.array([(-0.0085, -side * lean * 0.0085, 0.0008), (0.0085, side * lean * 0.0085, 0.0008)])), 0.0011, "kiz_sus", sides=4, color=dark))
    place = seated_on(*on_hood(0.0, 1.0700))
    parts.append(dot(place, (0, 0.0020, 0.0010), (0.0052, 0.0038, 0.0030), (0.950, 0.450, 0.540), segments=14))
    for side in (1, -1):
        arc = np.linspace(0, np.pi, 6)
        parts.append(tube(place(np.column_stack([side * 0.0045 + 0.0045 * np.cos(arc), -0.0035 - 0.0045 * np.sin(arc), np.full(6, 0.0008)])), 0.0013, "kiz_sus", sides=5, color=dark))
    return [part.on("chest") for part in parts]


def cords():
    """Yakadan sarkan iki ip ve uçlarındaki ponponlar; önlüğün üstünde dururlar."""
    parts = []
    for side in (1, -1):
        # İp yakadaki kuş gözünden çıkar.
        z = np.linspace(1.1400, 1.0760 if side > 0 else 1.0660, 7)
        x = side * np.linspace(0.0250, 0.0330, 7)
        path = np.stack([x, np.zeros(7), z], -1)
        path[:, 1] = bib_front(path[:, 0], path[:, 2]) + np.array([-0.0010, 0.0060, 0.0080, 0.0100, 0.0110, 0.0120, 0.0120])
        spot = np.array([x[0], float(bib_front(x[0], z[0])) - 0.0004, z[0]])
        parts.append(dot(seated_on(spot, gradient(hood_field, spot[None])[0]), (0, 0, 0), (0.0052, 0.0052, 0.0020), STAR, segments=10))
        parts.append(tube(path, 0.0026, "kiz_ic", sides=5, color=CREAM).dyed(1, CREAM))
        parts.append(blob(path[-1] + (0, 0.0020, -0.0090), (0.0105, 0.0105, 0.0105), "kiz_ic", 12, CREAM).dyed(1, CREAM))
    return [part.weigh(trunk_weights(part.points)) for part in parts]


# --- Salopet ---------------------------------------------------------------------------

WAIST, HEM = 0.892, 0.158
CROTCH = 0.590
"""Paçaların ayrıldığı yükseklik; bilerek alçaktır, kumaş bacakların arasında dümdüz sarkar."""


def slab(q, wide, deep, power=2.6):
    """Yükseklikle değişen yuvarlak köşeli dikdörtgen kesit; wide ve deep yarı ölçülerdir."""
    x, y = np.abs(q[..., 0]) / wide, np.abs(q[..., 1]) / deep
    return ((x ** power + y ** power + 1e-12) ** (1 / power) - 1.0) * np.minimum(wide, deep)


def reach(turn, wide, deep, power):
    """Yuvarlak köşeli kesitin ortadan bu yöndeki uzaklığı; turn önden dışa ölçülür (radyan)."""
    return ((np.abs(np.sin(turn)) / wide) ** power + (np.abs(np.cos(turn)) / deep) ** power) ** (-1 / power)


def pants_size(z):
    """Belden paçaya dümdüz inen çuval: (yarı en, yarı boy). Belde lastikle büzülüp kazağa oturur."""
    down, held = (WAIST - z) / (WAIST - HEM), smooth(0.790, 0.874, z)
    return mix(0.1360 + 0.0440 * down, 0.1296, held), mix(0.1010 + 0.0040 * down, 0.0926, held)


def leg_shape(z):
    """Paçanın kesiti: (orta, yarı en, yarı boy). İki paçanın arası açıktır, etek gibi durmaz."""
    wide, deep = pants_size(z)
    inner = np.interp(z, [HEM, 0.50, CROTCH], [0.0110, 0.0065, 0.0035])
    return (inner + wide) / 2, (wide - inner) / 2, deep


def leg_power(z):
    """Paça kesitinin köşeliliği: ağın yakınında önü dümdüzdür, aşağı indikçe yuvarlanır."""
    return np.interp(z, [0.34, 0.50, CROTCH], [2.4, 2.9, 4.2])


LEG_TURNS = np.radians(np.concatenate([np.linspace(-35, 215, 23), np.linspace(215, 325, 9)[1:-1]]))
"""Paça sütunlarının yönleri: önce ön ortadan arka ortaya dış yan, sonra içten geri."""
OUTER = 23
"""Dış yandaki sütun sayısı."""
HIP_STEPS = (0.0, 0.10, 0.21, 0.33, 0.44, 0.55, 0.66, 0.82)
"""Belden bölünmeye inen sıraların payı."""


def _split_line():
    """Paçaların ayrıldığı yükseklikteki halka (x, y): dışta belin kesiti, içte orta çizgi."""
    wide, deep = pants_size(CROTCH)
    middle = np.array([leg_shape(CROTCH)[0], 0.0])
    way = np.stack([np.sin(LEG_TURNS), np.cos(LEG_TURNS)], -1)
    ray = np.linspace(0, 0.25, 2000)
    spots = middle + way[:, None] * ray[None, :, None]
    inside = (slab(spots, wide, deep) < 0) & (spots[..., 0] >= 0)
    line = middle + way * ray[inside.shape[1] - 1 - np.argmax(inside[:, ::-1], 1)][:, None]
    line[[0, OUTER - 1], 0] = line[OUTER:, 0] = 0.0
    line[[0, OUTER - 1], 1] = deep, -deep
    return line


SPLIT = _split_line()


def leg_ring(z, out=0.0):
    """Sağ paçanın verilen yükseklikteki halkası; aşağı indikçe kumaş dalgalanır."""
    z = np.broadcast_to(np.asarray(z, float), LEG_TURNS.shape)
    middle, wide, deep = leg_shape(z)
    way = np.stack([np.sin(LEG_TURNS), np.cos(LEG_TURNS)], -1)
    far = reach(LEG_TURNS, wide, deep, leg_power(z)) * (1 + 0.034 * smooth(0.50, 0.17, z) * np.cos(5 * LEG_TURNS + 0.9) + 0.014 * np.sin(2 * LEG_TURNS + 21 * z))
    line = np.stack([middle, 0 * z], -1) + way * far[:, None]
    # İç yan hemen paçanın kendi kesitine geçer; dış yan yavaşça geçer ki kenarda basamak kalmasın.
    quick, slow = np.interp(z, [0.500, 0.530, 0.565, CROTCH], [1.0, 0.96, 0.70, 0.0]), smooth(CROTCH, 0.425, z)
    share = mix(quick, slow, smooth(-0.15, 0.70, way[:, 0]))
    line = mix(SPLIT / pants_size(CROTCH) * np.stack(pants_size(z), -1), line, share[:, None])
    return np.column_stack([line + way * out, z])


def pants_weights(p):
    z = p[:, 2]
    # Paçaların arasındaki kumaş iki bacağa birden bağlıdır; ayrıldıkları yerin altında her paça kendi bacağını izler.
    share = np.interp(z, [0.500, CROTCH, 0.680], [0.004, 0.026, 0.060])
    right = smooth(-1.0, 1.0, p[:, 0] / share)
    leg, low, spine = smooth(0.850, 0.680, z), smooth(0.515, 0.380, z), smooth(0.830, 0.915, z)
    made = {"hips": (1 - leg) * (1 - spine), "spine": (1 - leg) * spine}
    for s, share in (("r", right), ("l", 1 - right)):
        made["thigh_" + s], made["shin_" + s] = leg * share * (1 - low), leg * share * low
    return made


def pants_shade(part):
    """Kumaşın gölgesi kesitin kendi biçiminden gelir; önü iki bacağın arasında lekesiz, düz bir yüzey gibi ışık alır."""
    q = sided(part.points)

    def whole(p):
        return slab(p, *pants_size(p[..., 2]))

    def leg(p):
        middle, wide, deep = leg_shape(p[..., 2])
        return slab(np.stack([p[..., 0] - middle, p[..., 1], p[..., 2]], -1), wide, deep, leg_power(p[..., 2]))
    deep = pants_size(q[:, 2])[1]
    inside = smooth(0.030, 0.010, q[:, 0]) * smooth(0.92, 0.70, np.abs(q[:, 1]) / deep)
    share = np.maximum(smooth(CROTCH + 0.010, CROTCH - 0.190, q[:, 2]), inside)
    part.normals = unit(mix(gradient(whole, q), gradient(leg, q), share[:, None])) * np.where(part.points[:, :1] < 0, (-1, 1, 1), (1, 1, 1))
    part.shaded = np.maximum(smooth(0.500, 0.380, q[:, 2]), inside)
    return part


def pants():
    """Bol salopetin altı: tek bel, ağın altında ikiye ayrılan iki düz paça."""
    outer, columns, split_ring = OUTER, len(LEG_TURNS), SPLIT
    wide, deep = pants_size(CROTCH)
    # Ortada önü ve arkası biraz yukarı kalkar.
    floor = CROTCH + 0.010 * np.exp(-(split_ring[:, 0] / 0.030) ** 2) * (split_ring[:, 1] / deep) ** 2
    rows = []
    for t in HIP_STEPS:
        z = WAIST + (floor[:outer] - WAIST) * t
        w, d = pants_size(z)
        rows.append(np.stack([split_ring[:outer, 0] / wide * w, split_ring[:outer, 1] / deep * d, z], -1))
    hips = np.vstack(rows)
    first = len(hips)
    rings = [np.column_stack([split_ring, floor])]
    for k, z in enumerate((0.565, 0.530, 0.487, 0.447, 0.407, 0.355, 0.300, 0.245, 0.195, HEM)):
        ring = leg_ring(z)
        ring[:, 2] += (floor - CROTCH) * (0.55, 0.15)[k] if k < 2 else 0.0
        rings.append(ring)
    points = np.vstack([hips] + rings)
    last = first - outer
    faces = weave(len(rows), outer) + weave(len(rings), columns, closed=True, start=first)
    faces += [(last + c, last + c + 1, first + c + 1, first + c) for c in range(outer - 1)]
    # Desen sütunlar boyunca yay uzunluğuyla akar: ön ortadan dış yana, arkaya, sonra içten geri. Belden paçaya hiç kesilmez.
    along = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(np.vstack([split_ring, split_ring[:1]]), axis=0), axis=1))])
    corners = [(c, c + 1, c + 1, c) for r in range(len(rows) - 1) for c in range(outer - 1)]
    corners += [(c, c + 1, c + 1, c) for r in range(len(rings) - 1) for c in range(columns)] + [(c, c + 1, c + 1, c) for c in range(outer - 1)]
    uv = np.stack([along[np.array(corners).ravel()], points[np.array(faces).ravel(), 2] - 0.90], -1)
    # Aynalanır ve orta çizgide kaynar.
    points = np.vstack([points, points * (-1, 1, 1)])
    faces += [tuple(i + len(points) // 2 for i in face[::-1]) for face in faces]
    uv = np.vstack([uv, (uv * (-1, 1)).reshape(-1, 4, 2)[:, ::-1].reshape(-1, 2)])
    _, keep, place = np.unique(np.round(points, 6), axis=0, return_index=True, return_inverse=True)
    part = Part(points[keep], [tuple(place.ravel()[list(face)]) for face in faces], "kiz_salopet", DUNGAREE, uv).facing()
    p = part.points
    part.weigh(pants_weights(p))
    part.tint(DUNGAREE_SHADE, 0.45 * smooth(0.022, 0.006, np.abs(p[:, 0])) * smooth(CROTCH + 0.004, CROTCH - 0.050, p[:, 2]))
    return pants_shade(part).dyed(1, DUNGAREE)


def belt():
    """Bel lastiği: kazağın üstüne oturan yassı kuşak."""
    a = 2 * np.pi * np.arange(36) / 36
    way = np.stack([np.sin(a), np.cos(a), np.zeros(36)], -1)
    middle = np.array([0, 0, WAIST - 0.013])
    path = middle + way * reach(a, *pants_size(middle[2]), 2.6)[:, None]
    made = tube(path, 0.0175, "kiz_salopet", sides=8, flat=0.27, up=way, closed=True, color=STRAP)
    return made.weigh(trunk_weights(made.points)).dyed(2, STRAP)


def hems():
    """Kıvrılmış iki renk paça ve paçanın gölgeli içi."""
    ring = leg_ring(HEM + 0.012, 0.001)
    roll = tube(ring, 0.0165, "kiz_salopet", sides=8, flat=0.50, up=unit((ring - ring.mean(0)) * (1, 1, 0)), closed=True, color=(1, 1, 1))
    high = roll.points[:, 2] - np.repeat(ring[:, 2], 8)
    roll = split(roll, [int(high[list(face)].mean() < 0) for face in roll.faces], [(3, TRIM), (4, PATCH)])
    top = leg_ring(HEM + 0.060, -0.014)
    points = np.vstack([leg_ring(HEM + 0.004, -0.002), top, top.mean(0)])
    faces = weave(2, len(ring), closed=True)
    nine.cap(faces, 1, len(ring), len(points) - 1)
    inside = Part(points, faces, "kiz_salopet", DUNGAREE * 0.66).facing(points.mean(0) - (0, 0, 0.04), inward=True).dyed(1, DUNGAREE)
    return [part.on("shin_r") for part in roll + [inside]]


def pants_front(x, z):
    """Bölünmenin üstünde salopetin ön yüzü (y)."""
    wide, deep = pants_size(np.asarray(z, float))
    return deep * (1.0 - np.minimum(np.abs(x) / wide, 0.999) ** 2.6) ** (1 / 2.6)


def stitches(line, face, lift, inset=0.0052, long=0.0066, gap=0.0052, wide=0.0009, closed=True):
    """Kumaşın kenarını dolanan dikiş; her ilmek iki üçgenlik ince bir şerittir. line (x, z) dış hat, face kumaşın yüzü (y),
    lift dikişin yüzden yüksekliği."""
    line = np.asarray(line, float)
    ring = np.vstack([line[-1:], line, line[:2]]) if closed else np.vstack([line[:1], line, line[-1:]])
    along = unit(ring[2:] - ring[:-2])[:len(line) + 1 if closed else None]
    ring = ring[1:len(line) + 2] if closed else line
    side = np.stack([-along[:, 1], along[:, 0]], -1)
    middle = line.mean(0)
    side *= np.sign(np.sum(side * (middle - ring), 1).sum())
    ring = ring + side * inset
    far = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(ring, axis=0), axis=1))])
    count = max(1, round(far[-1] / (long + gap)))
    points = []
    for k in range(count):
        ends = (np.array([-0.5, 0.5]) * long + (k + 0.5) * far[-1] / count)
        a, b = (np.array([np.interp(e, far, ring[:, i]) for i in range(2)]) for e in ends)
        across = unit(np.array([a[1] - b[1], b[0] - a[0]])) * wide
        points += [a - across, b - across, b + across, a + across]
    points = np.array(points)
    spots = np.stack([points[:, 0], face(points[:, 0], points[:, 1]) + lift, points[:, 1]], -1)
    made = Part(spots, [tuple(range(4 * k, 4 * k + 4)) for k in range(count)], "kiz_salopet", CREAM)
    return made.facing(spots.mean(0) - (0, 0.2, 0)).dyed(4, PATCH)


def pockets():
    """İki yandaki yama cepler; ağızları paça gibi kıvrıktır. Otururken kalça kıvrımına girmesinler diye uyluktadırlar."""
    parts = []
    rows = WAIST + (CROTCH - WAIST) * np.array(HIP_STEPS + (1.0,))[::-1]
    for side in (1, -1):
        middle = np.array([side * 0.0860, 0.6640])
        bag = kawaii.yuvarla([(-0.0270, -0.0370), (0.0270, -0.0370), (0.0360, -0.0060), (0.0370, 0.0340), (-0.0370, 0.0340), (-0.0360, -0.0060)], 0.36, 3)
        band = kawaii.yuvarla([(-0.0395, 0.0300), (0.0395, 0.0300), (0.0395, 0.0430), (-0.0395, 0.0430)], 0.40, 2)
        cloth = [quilt(fine(bag) + middle, 0.0050, 0.0010, mix(DUNGAREE, DUNGAREE_SHADE, 0.22), rows=2, face=pants_front).dyed(1, DUNGAREE),
                 quilt(fine(band) + middle, 0.0085, 0.0010, TRIM, rows=2, face=pants_front).dyed(3, TRIM),
                 stitches(np.array(bag) + middle, pants_front, 0.0068)]
        cloth[1].uv = None
        for part in cloth:
            # Ağırlık kumaşın sıralarından okunur: bacak bükülünce cep kumaşla birlikte bükülür.
            held = pants_weights(np.column_stack([np.full(len(rows), side * 0.09), np.zeros(len(rows)), rows]))
            parts.append(part.weigh({bone: np.interp(part.points[:, 2], rows, share) for bone, share in held.items()}))
    return parts


def leg_front(x, z):
    """Paçanın önünde kumaşın yüzü (y)."""
    x, z = np.broadcast_arrays(np.asarray(x, float), np.asarray(z, float))
    made = [np.interp(abs(a), ring[order, 0], ring[order, 1]) for a, b in zip(x.ravel(), z.ravel()) for ring in [leg_ring(b)[:14]] for order in [np.argsort(ring[:14, 0])]]
    return np.array(made).reshape(x.shape)


def patch():
    """Sol paçada, kedinin göz hizasına yakın duran kedi yüzü yama."""
    middle = np.array([-0.0980, 0.4300])
    head = np.array(kawaii.yuvarla([(-0.0250, -0.0230), (0.0250, -0.0230), (0.0355, -0.0020), (0.0330, 0.0330), (0.0140, 0.0205), (-0.0140, 0.0205), (-0.0330, 0.0330), (-0.0355, -0.0020)], 0.36, 3))
    parts = [quilt(head + middle, 0.0045, 0.0012, PATCH, rows=3, face=leg_front).dyed(4, PATCH)]
    parts[0].uv = None
    # Yamayı paçaya tutturan dikişler dışından dolanır.
    parts.append(stitches(head + middle, leg_front, 0.0010, inset=-0.0042))

    def place(x, z):
        spot = np.array([middle[0] + x, float(leg_front(middle[0] + x, middle[1] + z)) + 0.0056, middle[1] + z])
        return seated_on(spot, (x * 4 - 0.10, 1.0, 0.0))
    dark = (0.560, 0.290, 0.360)
    for side in (1, -1):
        parts.append(dot(place(side * 0.0130, 0.0010), (0, 0, 0), (0.0028, 0.0040, 0.0012), dark, segments=10))
        parts.append(dot(place(side * 0.0210, -0.0085), (0, 0, 0), (0.0052, 0.0034, 0.0008), (1.0, 0.640, 0.700), segments=10, paint="kiz_kapuson"))
    parts.append(dot(place(0.0, -0.0060), (0, 0, 0), (0.0030, 0.0022, 0.0012), (0.950, 0.450, 0.540), segments=10))
    return [part.weigh(pants_weights(part.points)) for part in parts]


def bib_front(x, z):
    """Göğsün önünde kumaşın yüzü (y); salopet önlüğü ve ipler buna yaslanır."""
    x, z = np.broadcast_arrays(np.asarray(x, float), np.asarray(z, float))
    start = np.stack([x, np.zeros_like(x), z], -1).reshape(-1, 3)
    ahead = np.broadcast_to([0, 1.0, 0], start.shape)
    field = lambda q: np.minimum(top_field(q + start), hood_field(q + start))  # noqa: E731
    return march(field, ahead, 0.0, 0.2).reshape(x.shape)


def quilt(line, deep, out, color, paint="kiz_salopet", rows=4, face=None):
    """Gövdenin önüne yaslanan, kenarı kalın kumaş parçası; face verilmezse göğse oturur."""
    return nine.quilt(line, bib_front if face is None else face, deep, out, color, paint, rows)


def bib():
    """Salopetin önlüğü, askıları ve kalp düğmeleri."""
    parts = []
    outline = kawaii.yuvarla([(-0.0900, 0.874), (0.0900, 0.874), (0.0730, 1.0520), (-0.0730, 1.0520)], 0.16, 3)
    outline = np.array([mix(np.array(a), np.array(b), t) for a, b in zip(outline, outline[1:] + outline[:1]) for t in ((0.0, 0.25, 0.5, 0.75) if math.dist(a, b) > 0.05 else (0.0,))])
    parts += [quilt(outline, 0.0055, 0.0010, DUNGAREE).dyed(1, DUNGAREE), stitches(outline, bib_front, 0.0072)]
    # Askılar: önlüğün köşesinden omzun üstünden sırttaki kuşağa; sırtta çaprazlaşır.
    for side in (1, -1):
        chart = [(0.0600, 0.10, 1.0340), (0.0640, 0.09, 1.0800), (0.0660, 0.055, 1.1350), (0.0650, 0.0, 1.1700), (0.0560, -0.055, 1.1450), (0.0380, -0.09, 1.0900), (0.0060, -0.10, 0.9950), (-0.0420, -0.10, 0.8820)]
        path = spline(np.array(chart) * (side, 1, 1), 3)
        for _ in range(5):
            path -= gradient(top_field, path) * (top_field(path) - 0.0035)[:, None]
        parts.append(tube(path, 0.0135, "kiz_salopet", sides=6, flat=0.30, up=gradient(top_field, path), color=STRAP).dyed(2, STRAP))
        spot = np.array([side * 0.0600, float(bib_front(side * 0.0600, 1.0330)) + 0.0085, 1.0330])
        place = seated_on(spot, (side * 0.15, 1.0, 0.1))
        parts.append(puffy(kawaii.kalp_cizgisi(0.0290, 20), 0.0060, place, STAR, rows=3))
    return [part.weigh(trunk_weights(part.points)) for part in parts]


def on_bib(x, z):
    """Önlüğün dikili yüzü (y); göğüs cepleri buna oturur."""
    return bib_front(x, z) + 0.0062


def paw_pocket():
    """Önlüğün patili cebi."""
    pocket = np.array(kawaii.yuvarla([(-0.0460, 0.9300), (-0.0320, 0.9130), (0.0320, 0.9130), (0.0460, 0.9300), (0.0500, 0.9930), (-0.0500, 0.9930)], 0.34, 3))
    parts = [quilt(pocket, 0.0050, 0.0, PATCH, rows=3, face=on_bib).dyed(4, PATCH), stitches(pocket, on_bib, 0.0056).dyed(3, TRIM)]
    parts[-2].uv, parts[-1].color[:] = None, TRIM
    y = float(on_bib(0.0, 0.9510)) + 0.0045
    place = seated_on(np.array([0.0, y, 0.9510]), (0, 1.0, 0.02))
    pink = (1.0, 0.600, 0.700)
    pad = kawaii.birlesik_cizgi([(0, -0.0012, 0.0076), (-0.0060, -0.0052, 0.0058), (0.0060, -0.0052, 0.0058)], 20, (0, -0.0030))
    parts.append(puffy(pad, 0.0042, place, pink, rows=3))
    for x, z, lean in ((-0.0135, 0.0058, 24), (-0.0050, 0.0120, 8), (0.0050, 0.0120, -8), (0.0135, 0.0058, -24)):
        c, s = math.cos(math.radians(lean)), math.sin(math.radians(lean))
        parts.append(dot(lambda local, c=c, s=s, x=x, z=z: place(np.column_stack([local[:, 0] * c - local[:, 1] * s + x, local[:, 0] * s + local[:, 1] * c + z, local[:, 2]])), (0, 0, 0), (0.0036, 0.0049, 0.0040), pink))
    return [part.weigh(trunk_weights(part.points)) for part in parts]


# --- Ayaklar ---------------------------------------------------------------------------

def sock():
    """Çizgili kalın çorap; renk sınırında satırlar üst üste gelir, çizgi keskin kalır."""
    ankle, knee = np.asarray(BONES["foot_r"][1]), np.asarray(BONES["shin_r"][1])
    tones = [(1.0, 0.965, 0.950), (1.0, 0.720, 0.790), (1.0, 0.965, 0.950), (0.800, 0.740, 0.965)]
    edges = np.arange(0.056, 0.225, 0.0165)
    rows, radii, colors = [], [], []
    for k, (low, high) in enumerate(zip(edges, edges[1:])):
        for z in (low, high):
            rows.append(z)
            radii.append(np.interp(z, [0.05, 0.07, 0.085, 0.10, 0.12, 0.15, 0.20, 0.27], [0.0360, 0.0385, 0.0410, 0.0390, 0.0395, 0.0400, 0.0415, 0.0430]))
            colors.append(tones[k % 4])
    rows = np.array(rows)
    share = (rows - ankle[2]) / (knee[2] - ankle[2])
    path = np.stack([ankle[0] + (knee[0] - ankle[0]) * share, ankle[1] + (knee[1] - ankle[1]) * share, rows], -1)
    sides = 20
    a = 2 * np.pi * np.arange(sides) / sides
    ring = np.stack([np.sin(a), np.cos(a), np.zeros(sides)], -1)
    parts = []
    for slot, tone_at in ((1, 0), (2, 1), (3, 3)):
        # Boya kapları: 1 krem, 2 ve 3 şeritler.
        mine = [r for r in range(0, len(rows), 2) if colors[r] == tones[tone_at]]
        points = np.vstack([(path[r:r + 2, None] + ring * np.array(radii)[r:r + 2, None, None]).reshape(-1, 3) for r in mine])
        faces = [face for k in range(len(mine)) for face in weave(2, sides, closed=True, start=2 * k * sides)]
        made = Part(points, faces, "kiz_corap", tones[tone_at]).facing(points.mean(0)).dyed(slot, tones[tone_at])
        foot = smooth(0.112, 0.070, points[:, 2])
        # Yönler boruya göre verilir; şeritler arasında gölge kesilmez.
        middle = np.stack([np.interp(points[:, 2], rows, path[:, i]) for i in range(3)], -1)
        made.normals, made.shaded = unit(points - middle), np.zeros(len(points))
        parts.append(made.weigh({"foot_r": foot, "shin_r": 1 - foot}))
    return parts


def slipper():
    """Tavşan yüzlü pofuduk terlik."""
    white, blush, dark = np.array([1.0, 0.975, 0.965]), (1.0, 0.640, 0.700), (0.330, 0.190, 0.230)
    place = np.array([0.0835, 0.0320, 0.0])
    pink = (1.0, 0.740, 0.800)
    toes = blob(place + (0, -0.022, 0.040), (0.0330, 0.0780, 0.0300), "kiz_corap", 11, (1.0, 0.965, 0.950)).dyed(1, (1.0, 0.965, 0.950))
    sole = nine.loft([(0.0390, 0.108, 0.0, 0), (0.0455, 0.117, 0.004, 0), (0.0465, 0.118, 0.014, 0), (0.0420, 0.112, 0.0200, 0)], 2.2, "kiz_terlik", 24, pink).dyed(2, pink)
    rings = []
    for k in (0, 0.30, 0.55, 0.75, 0.88, 0.96):
        size = (1 - k ** 2.5) ** (1 / 2.5)
        rings.append((0.0510 * size, 0.0690 * size, 0.0110 + 0.0660 * k, 0.0510 - 0.0110 * k))
    upper = nine.loft(rings, 2.1, "kiz_terlik", 22, white).dyed(1, white)
    a = np.linspace(-np.pi * 0.97, -np.pi * 0.03, 13)
    rim = np.stack([0.0430 * np.cos(a), 0.0130 + 0.0150 * np.sin(a), 0.0650 - 0.0420 * np.abs(np.cos(a)) ** 2.5], -1)
    fluff = tube(rim, 0.0088 * (1 + 0.12 * np.cos(np.arange(13) * np.pi)), "kiz_terlik", sides=6, color=pink).dyed(2, pink)
    parts = [toes] + [made.moved(lambda p: p + place) for made in (sole, upper, fluff)]
    # Kulaklar geriye yatar, içleri pembedir.
    for side in (1, -1):
        ear = spline([(side * 0.0170, 0.0560, 0.0660), (side * 0.0230, 0.0420, 0.0950), (side * 0.0310, 0.0180, 0.1130), (side * 0.0370, -0.0060, 0.1140)], 3)
        size = np.interp(np.linspace(0, 1, len(ear)), [0, 0.25, 0.65, 0.9, 1], [0.0095, 0.0125, 0.0145, 0.0100, 0.0030])
        up = unit((side * 0.25, 0.65, 0.75))
        outer = tube(ear, size, "kiz_terlik", sides=8, flat=0.42, up=up, color=white).dyed(1, white)
        along = unit(np.gradient(ear, axis=0))
        ahead = unit(up - along * (along @ up)[:, None])
        across = np.linspace(-1, 1, 7)[None, :, None] * (0.60 * size * np.sin(np.linspace(0.02, np.pi - 0.10, len(ear))) ** 0.5)[:, None, None]
        high = 0.42 * np.sqrt(np.maximum(size[:, None, None] ** 2 - across ** 2, 0)) + 0.0009
        strip = ear[:, None] + np.cross(along, ahead)[:, None] * across + ahead[:, None] * high
        lining = Part(strip.reshape(-1, 3), weave(len(ear), 7), "kiz_terlik", blush).facing(ear.mean(0) - up * 0.05)
        parts += [made.moved(lambda p: p + place) for made in (outer, lining)]

    def on_toe(x, z):
        """Terliğin burnundaki yer ve dışa bakan yön."""
        k = (z - 0.0110) / 0.0660
        size = (1 - k ** 2.5) ** (1 / 2.5)
        wide, long, middle = 0.0510 * size, 0.0690 * size, 0.0510 - 0.0110 * k
        y = long * (1 - (abs(x) / wide) ** 2.1) ** (1 / 2.1)
        out = unit((x / wide ** 2, y / long ** 2, 9.0 * (z - 0.0110) / 0.0660 ** 2 / 4))
        return seated_on(place + (x, y + middle, z), out)
    # Yüz.
    for side in (1, -1):
        parts.append(dot(on_toe(side * 0.0175, 0.0480), (0, 0, -0.0006), (0.0046, 0.0060, 0.0030), dark))
        parts.append(dot(on_toe(side * 0.0163, 0.0502), (0, 0, 0.0018), (0.0014, 0.0016, 0.0010), (1, 1, 1), segments=8))
        parts.append(dot(on_toe(side * 0.0300, 0.0370), (0, 0, -0.0006), (0.0075, 0.0052, 0.0016), blush, paint="kiz_terlik"))
    parts.append(dot(on_toe(0.0, 0.0420), (0, 0, -0.0006), (0.0044, 0.0032, 0.0028), (0.960, 0.470, 0.560)))
    return [part.on("foot_r") for part in parts]


# --- Kıyafetin açılıp kapanan ekleri ----------------------------------------------------

NAPE = np.array([0.0, -0.0040, 1.0850])
"""Yakanın çevresinde döndüğü nokta."""


def on_shoulder(turn, lift, out):
    """Omuzların üstünde, önden ölçülen açı ve yükseklikteki (derece) nokta; out kumaştan yüksekliği."""
    flat = nine.ray(np.radians(turn), np.radians(lift)).reshape(-1, 3)
    spots = flat * march(lambda q: trunk_field(q + NAPE), flat)[:, None] + NAPE
    return (spots + gradient(trunk_field, spots) * np.broadcast_to(out, np.shape(turn)).reshape(-1, 1)).reshape(*np.shape(turn), 3)


def collar():
    """Yuvarlak bebe yaka (sağ yarısı) ve kenarındaki biye. Kapüşon giyilmeyen takımlarda boynu kapatır."""
    columns, rows = 21, 5
    c, t = np.meshgrid(np.linspace(0, 1, columns), np.linspace(0, 1, rows))
    turn = 4 + 176 * c
    low = 33 - 9 * smooth(0.0, 0.22, c) + 26 * np.exp(-(c / 0.050) ** 2) + 7 * smooth(0.45, 1.0, c)
    points = on_shoulder(turn, 66 + (low - 66) * t, np.interp(t, [0, 0.25, 0.7, 1.0], [0.0050, 0.0090, 0.0090, 0.0065]))
    cloth = Part(points.reshape(-1, 3), weave(rows, columns), "kiz_ic", CREAM).facing(NAPE).dyed(1, CREAM)
    edge = tube(np.concatenate([points[:, 0], points[-1, 1:]]), 0.0027, "kiz_ic", sides=5, color=HOODIE).dyed(2, HOODIE)
    # Boyunla yaka arasındaki dik bant.
    a = np.radians(np.linspace(0, 180, 13))
    ring = np.stack([np.sin(a), np.cos(a), np.zeros(13)], -1)
    band = np.vstack([ring * 0.0365 + (0, 0.0015, 1.1560), ring * 0.0350 + (0, 0.0030, 1.1760), ring * 0.0290 + (0, 0.0030, 1.1770)])
    stand = Part(band, weave(3, 13), "kiz_ic", CREAM).facing((0, 0, 1.10)).dyed(1, CREAM)
    return [part.weigh(trunk_weights(part.points)) for part in (cloth, edge, stand)]


def chest_front(x, z):
    """Göğsün önünde kazağın yüzü (y)."""
    x, z = np.broadcast_arrays(np.asarray(x, float), np.asarray(z, float))
    start = np.stack([x, np.zeros_like(x), z], -1).reshape(-1, 3)
    return march(lambda q: trunk_field(q + start), np.broadcast_to([0, 1.0, 0], start.shape), 0.0, 0.2).reshape(x.shape)


def button(x, z, lift, size=0.0068):
    place = seated_on(np.array([x, float(chest_front(x, z)) + lift, z]), gradient(trunk_field, np.array([[x, float(chest_front(x, z)), z]]))[0])
    return [dot(place, (0, 0, 0), (size, size, 0.0032), (1.0, 0.850, 0.480), segments=12), dot(place, (0, 0, 0.0030), (size * 0.42, size * 0.42, 0.0006), (0.930, 0.680, 0.330), segments=8)]


def cardigan():
    """Önü düğmeli üstlerin ortası: düğme şeridi ve göğsün üstündeki iki düğme."""
    # Şerit göğsün eğimini adım adım izler; yoksa gövde bükülünce kazak altından çıkar.
    x, high = np.array([-0.0126, -0.0120, -0.0098, 0.0098, 0.0120, 0.0126]), np.array([-0.0010, 0.0020, 0.0034, 0.0034, 0.0020, -0.0010])
    z = np.linspace(0.8980, 1.1200, 12)
    spots = np.stack([np.tile(x, len(z)), chest_front(np.tile(x, len(z)), np.repeat(z, len(x))) + np.tile(high, len(z)), np.repeat(z, len(x))], -1)
    tint = mix(HOODIE, HOODIE_LIGHT, 0.5)
    strip = Part(spots, weave(len(z), len(x)), "kiz_kapuson", tint).facing(spots.mean(0) - (0, 0.2, 0)).dyed(3, tint)
    return [part.weigh(trunk_weights(part.points)) for part in [strip] + button(0.0, 1.1000, 0.0026) + button(0.0, 1.0680, 0.0026)]


def pyjama():
    """Uykucu takımının alt düğmeleri ve aylı göğüs cebi."""
    parts = sum((button(0.0, z, 0.0026) for z in (1.0240, 0.9800, 0.9360)), [])
    bag = np.array(kawaii.yuvarla([(-0.0260, -0.0260), (0.0260, -0.0260), (0.0290, 0.0270), (-0.0290, 0.0270)], 0.34, 3)) + (-0.0640, 1.0050)
    parts.append(quilt(bag, 0.0036, 0.0006, HOODIE, paint="kiz_kapuson", rows=2, face=chest_front).dyed(1, HOODIE))
    band = np.array(kawaii.yuvarla([(-0.0300, 0.0230), (0.0300, 0.0230), (0.0300, 0.0320), (-0.0300, 0.0320)], 0.40, 2)) + (-0.0640, 1.0050)
    parts.append(quilt(band, 0.0052, 0.0006, CREAM, paint="kiz_kapuson", rows=1, face=chest_front).dyed(3, CREAM))
    spot = np.array([-0.0640, float(chest_front(-0.0640, 1.0000)) + 0.0036, 1.0000])
    place = seated_on(spot, gradient(trunk_field, spot[None])[0])
    a = np.concatenate([np.linspace(0.95, 5.33, 13), np.linspace(4.75, 1.53, 9)])
    moon = np.stack([np.cos(a) * 0.0135, np.sin(a) * 0.0135], -1)
    moon[13:] = np.stack([np.cos(a[13:]) * 0.0110 + 0.0072, np.sin(a[13:]) * 0.0110], -1)
    count = len(moon)
    core = np.vstack([moon[:13] * 0.86, moon[13:]])
    sheet = np.vstack([np.column_stack([moon, np.zeros(count)]), np.column_stack([mix(moon, core, 1.0), np.full(count, 0.0026)])])
    faces = weave(2, count, closed=True)
    inner = [count + i for i in range(count)]
    faces += [(inner[i], inner[i + 1], inner[count - 1 - round((i + 0.5) * 8 / 12)]) for i in range(12)]
    parts.append(Part(place(sheet), faces, "kiz_sus", STAR).facing(place(np.zeros((1, 3)))[0]))
    return [part.weigh(trunk_weights(part.points)) for part in parts]


def bear_ears():
    """Ayıcık takımı: topuzlara geçirilmiş yuvarlak, içi açık renk peluş kulaklar."""
    parts = []
    out = unit((0.16, 1.0, 0.16))
    middle = bun_middle()
    pad = blob(middle, (BUN_SIZE * 1.16, BUN_SIZE * 1.06, BUN_SIZE * 1.16), "kiz_kapuson", 20, HOODIE)
    parts.append(pad.dyed(1, HOODIE))
    a = 2 * np.pi * np.arange(16) / 16
    line = np.stack([np.cos(a), np.sin(a)], -1) * BUN_SIZE * 0.70
    parts.append(puffy(line, 0.0125, seated_on(middle + out * BUN_SIZE * 0.86, out), HOODIE_LIGHT, rows=3, shrink=0.5, paint="kiz_kapuson").dyed(2, HOODIE_LIGHT))
    return [part.on("head") for part in parts]


def bear_face():
    """Sırttaki kapüşonun ayı yüzü: yuvarlak kulaklar, uyuyan gözler, kabarık burunluk."""
    parts = []
    dark = (0.300, 0.170, 0.130)
    for side in (1, -1):
        spot = np.array([side * 0.0680, -0.1240, 1.1600])
        out = unit((side * 0.10, -1.0, 0.25))
        parts.append(blob(spot, (0.0270, 0.0165, 0.0270), "kiz_kapuson", 14, HOODIE).dyed(1, HOODIE))
        a = 2 * np.pi * np.arange(12) / 12
        parts.append(puffy(np.stack([np.cos(a), np.sin(a)], -1) * 0.0170, 0.0030, seated_on(spot + out * 0.0150, out), HOODIE_LIGHT, rows=2, shrink=0.5, paint="kiz_kapuson").dyed(2, HOODIE_LIGHT))
        place = seated_on(*on_hood(side * 0.0400, 1.0930))
        arc = np.linspace(0.15, np.pi - 0.15, 7)
        parts.append(tube(place(np.column_stack([0.0100 * np.cos(arc), 0.0040 - 0.0080 * np.sin(arc), np.full(7, 0.0008)])), 0.0018, "kiz_sus", sides=5, color=dark))
        parts.append(dot(seated_on(*on_hood(side * 0.0620, 1.0700)), (0, 0, 0), (0.0105, 0.0072, 0.0022), (1.0, 0.600, 0.600), segments=14, paint="kiz_kapuson"))
    place = seated_on(*on_hood(0.0, 1.0680))
    a = 2 * np.pi * np.arange(20) / 20
    parts.append(puffy(np.stack([0.0250 * np.cos(a), 0.0185 * np.sin(a)], -1), 0.0100, place, HOODIE_LIGHT, rows=4, shrink=0.45, paint="kiz_kapuson").dyed(2, HOODIE_LIGHT))
    parts.append(dot(place, (0, 0.0060, 0.0088), (0.0068, 0.0050, 0.0036), dark, segments=14))
    for side in (1, -1):
        arc = np.linspace(0, np.pi, 6)
        parts.append(tube(place(np.column_stack([side * 0.0042 + 0.0042 * np.cos(arc), -0.0015 - 0.0044 * np.sin(arc), np.full(6, 0.0098)])), 0.0012, "kiz_sus", sides=5, color=dark))
    return [part.on("chest") for part in parts]


# --- Başa takılanlar ve arkadaşları: tavşan, kurbağa, arı, gökkuşağı, tekboynuz, kar tanesi -------------------------------

PLUSH, ROSE = np.array([1.000, 0.975, 0.965]), np.array([1.000, 0.690, 0.760])
"""Peluş beyazı ve içinin pembesi. Başa takılanların kumaşı kiz_ic'tir: 3. kap asıl renk, 4. kap ikinci renk."""
DARK = (0.330, 0.190, 0.230)
PASTELS = ((1.000, 0.640, 0.720), (1.000, 0.775, 0.610), (1.000, 0.905, 0.560), (0.620, 0.890, 0.700), (0.600, 0.805, 1.000), (0.775, 0.690, 0.985))
"""Gökkuşağının şeker renkleri, dıştan içe."""


@lru_cache(None)
def _hair_tree():
    """Bantların ve başlıkların oturduğu saç; topuzlar ve asi tel sayılmaz."""
    return nine.tree_of(nine.both([crown(), twist()]) + fringe() + side_hair() + back_hair())


def on_hair(aim):
    return nine.outermost(_hair_tree(), HEAD, aim)


def band_over(rise, angles, lift, sink=0.030):
    """Kulaktan kulağa saçın üstünden geçen yay; 72 derecelik yay topuzların önünden geçer."""
    return nine.hair_arc(rise, angles, lift, on_hair, HEAD, sink)


def head_band(rise, radius, color, slot, first=5, sink=0.030):
    path, aim = band_over(rise, np.linspace(first, 180 - first, 31), 0.0024, sink)
    return tube(path, radius, "kiz_ic", sides=7, flat=0.5, up=aim, color=color).dyed(slot, color)


def softened(parts, others, key="lie"):
    """others aynı parçaların yumuşamış hâlidir: yatınca parça o biçime geçer."""
    for part, other in zip(parts, others):
        part.keys[key] = other.points
    return parts


def bunny_ears():
    """Tavşan kulaklı peluş bant: sağ kulak dimdik, sol kulak yarısından öne kırılmış. Yatınca ikisi de yastığa serilir."""
    (right, left), _ = band_over(72, [66, 114], -0.0050)

    def pair(up, fold):
        return [part for root, line, rows in ((right, up, 9), (left, fold, 17)) for part in nine.long_ear(root + np.array(line), 0.0290, (0, 1.0, 0.1), "kiz_ic", PLUSH, ROSE, (3, 4), rows=rows)]
    stands = pair([(0, 0, 0), (0.0050, 0.0010, 0.0450), (0.0130, -0.0030, 0.0950), (0.0190, -0.0120, 0.1400), (0.0190, -0.0230, 0.1780)],
                  [(0, 0, 0), (-0.0050, 0.0010, 0.0440), (-0.0130, 0.0060, 0.0830), (-0.0270, 0.0260, 0.1040), (-0.0430, 0.0500, 0.0930), (-0.0520, 0.0620, 0.0620), (-0.0550, 0.0660, 0.0260)])
    rests = pair([(0, 0, 0), (0.0060, -0.0140, 0.0420), (0.0200, -0.0460, 0.0760), (0.0360, -0.0820, 0.0960), (0.0520, -0.1160, 0.1060)],
                 [(0, 0, 0), (-0.0080, -0.0140, 0.0400), (-0.0260, -0.0440, 0.0660), (-0.0480, -0.0720, 0.0760), (-0.0720, -0.0940, 0.0700), (-0.0940, -0.1080, 0.0520), (-0.1100, -0.1160, 0.0280)])
    return [part.on("head") for part in [head_band(72, 0.0085, PLUSH, 3)] + softened(stands, rests)]


def leaves(root, up, tall, color=(0.560, 0.800, 0.480), paint="kiz_ic"):
    """Havucun üç yapraklı tepesi; up yaprakların uzandığı yön."""
    up = unit(up)
    aside = unit(np.cross(up, (0, 1.0, 0)))
    parts = []
    for lean, share in ((-0.55, 0.82), (0.55, 0.82), (0.0, 1.0)):
        path = spline([root, root + (up + aside * lean * 0.6) * tall * share * 0.5, root + (up + aside * lean) * tall * share], 3)
        parts.append(tube(path, np.interp(np.linspace(0, 1, len(path)), [0, 0.6, 0.9, 1], [0.0024, 0.0052, 0.0040, 0.0012]) * tall / 0.032, paint, sides=6, flat=0.55, up=(0, 1.0, 0), color=color))
    return parts


def carrot_badge(place, tall):
    """Kumaşa dikili havuç: gövdesi, çizgileri, yaprakları."""
    line = np.array(kawaii.yuvarla([(-0.30, 0.34), (-0.20, -0.10), (0.0, -0.62), (0.20, -0.10), (0.30, 0.34)], 0.40, 3)) * tall
    parts = [puffy(line, tall * 0.11, place, (1.000, 0.600, 0.330), rows=3, paint="kiz_kapuson")]
    for x, y, wide in ((-0.10, 0.16, 0.10), (0.09, -0.02, 0.08), (-0.04, -0.20, 0.06)):
        parts.append(tube(place(np.array([(x - wide, y, 0.108), (x + wide, y, 0.108)]) * tall), 0.022 * tall, "kiz_kapuson", sides=4, color=(0.900, 0.440, 0.230)))
    for x, y, lean in ((-0.13, 0.52, 0.5), (0.13, 0.52, -0.5), (0.0, 0.60, 0.0)):
        leaf = np.array([(0, 0.20), (-0.075, 0.06), (-0.055, -0.14), (0.055, -0.14), (0.075, 0.06)])
        leaf = np.array(kawaii.yuvarla([(a * math.cos(lean) - b * math.sin(lean) + x, a * math.sin(lean) + b * math.cos(lean) + y) for a, b in leaf], 0.40, 1)) * tall
        middle = np.append(leaf.mean(0), 0.0)
        parts.append(puffy(leaf - middle[:2], tall * 0.07, lambda local, middle=middle: place(np.asarray(local) + middle), (0.560, 0.800, 0.480), rows=2, paint="kiz_kapuson"))
    return parts


KNEE = np.array([-0.0980, 0.4300])
"""Diz yamasının yeri (x, z): kedinin göz hizasına yakın."""


def knee_patch(line, color=None):
    """Sol dizdeki yama ve çevresindeki dikiş; color verilmezse takımın yama boyasıdır."""
    line = np.asarray(line, float)
    cloth = quilt(line + KNEE, 0.0045, 0.0012, PATCH if color is None else np.array(color), rows=3, face=leg_front)
    cloth.uv = None
    if color is None:
        cloth.dyed(4, PATCH)
    return [cloth, stitches(line + KNEE, leg_front, 0.0010, inset=-0.0042)]


def on_knee(x=0.0, z=0.0, lift=0.0054):
    spot = np.array([KNEE[0] + x, float(leg_front(KNEE[0] + x, KNEE[1] + z)) + lift, KNEE[1] + z])
    return seated_on(spot, (x * 4 - 0.10, 1.0, 0.0))


def round_line(wide, tall, count=24):
    a = 2 * np.pi * np.arange(count) / count
    return np.stack([np.cos(a) * wide / 2, np.sin(a) * tall / 2], -1)


def carrot_pocket():
    """Göğüs cebinden başını uzatan havuç ve havuçlu diz yaması."""
    bag = np.array(kawaii.yuvarla([(-0.0420, 0.9290), (-0.0290, 0.9130), (0.0290, 0.9130), (0.0420, 0.9290), (0.0450, 0.9880), (-0.0450, 0.9880)], 0.34, 3))
    band = fine(kawaii.yuvarla([(-0.0480, 0.9750), (0.0480, 0.9750), (0.0480, 0.9920), (-0.0480, 0.9920)], 0.42, 2))
    parts = [quilt(bag, 0.0062, 0.0, PATCH, rows=3, face=on_bib).dyed(4, PATCH), quilt(band, 0.0062, 0.0088, TRIM, rows=2, face=on_bib).dyed(3, TRIM)]
    for part in parts:
        part.uv = None
    parts.append(stitches(bag[bag[:, 1] < 0.974], on_bib, 0.0068, closed=False).dyed(3, TRIM))
    parts[-1].color[:] = TRIM
    root = np.array([-0.0030, float(on_bib(-0.0030, 0.9850)) + 0.0004, 0.9800])
    way = unit((-0.07, 0.12, 1.0))
    body = root + np.linspace(0, 0.0340, 8)[:, None] * way
    parts.append(tube(body, [0.0140, 0.0146, 0.0150, 0.0153, 0.0152, 0.0140, 0.0108, 0.0050], "kiz_ic", sides=12, flat=0.66, up=(0, 1.0, 0), color=(1.000, 0.600, 0.330)))
    for k, wide in ((3.9, 0.0056), (5.1, 0.0042)):
        spot = body[0] + way * 0.0340 * k / 7 + (0.0040 * (-1) ** int(k), 0.0100, 0)
        parts.append(tube(np.array([spot - (wide, 0, 0), spot + (wide, 0, 0)]), 0.0011, "kiz_ic", sides=4, color=(0.900, 0.440, 0.230)))
    parts += leaves(body[-1] - way * 0.0030, way, 0.0370)
    place = seated_on(np.array([-0.0180, float(on_bib(-0.0180, 0.9440)) + 0.0058, 0.9440]), (0, 1.0, 0.02))
    parts.append(puffy(kawaii.kalp_cizgisi(0.0200, 20), 0.0036, place, ROSE, rows=3, paint="kiz_kapuson"))
    parts = [part.weigh(trunk_weights(part.points)) for part in parts]
    knee = knee_patch(round_line(0.0720, 0.0720))
    c, d = math.cos(-0.45), math.sin(-0.45)
    lean = on_knee(0.0, -0.0010)
    knee += carrot_badge(lambda local: lean(np.asarray(local, float).reshape(-1, 3) @ np.array([[c, d, 0], [-d, c, 0], [0, 0, 1.0]])), 0.0440)
    return parts + [part.weigh(pants_weights(part.points)) for part in knee]


def lily_line(wide, turn=0.9, count=34):
    """Nilüfer yaprağının hattı: kenarından ince bir dilim eksik yuvarlak."""
    a = np.linspace(0.20, 2 * np.pi - 0.20, count)
    r = wide / 2 * (1 - 0.13 * np.exp(-((np.minimum(a, 2 * np.pi - a) - 0.20) / 0.13) ** 2))
    line = np.vstack([np.stack([np.cos(a) * r, np.sin(a) * r], -1), [(wide * 0.17, 0.0)]])
    return line @ np.array([[math.cos(turn), math.sin(turn)], [-math.sin(turn), math.cos(turn)]])


def lily_pocket():
    """Önlükte nilüfer yaprağı cep ve üstünde pembe çiçeği; dizde kalp yama."""
    pad, green = lily_line(0.0980), np.array([0.560, 0.810, 0.500])
    cloth = quilt(fine([tuple(q) for q in pad], 0.012) + (0, 0.9540), 0.0060, 0.0, green, rows=4, face=on_bib)
    cloth.uv = None
    # Yaprağın damarları.
    middle = np.array([0.0, 0.9540])
    cloth.tint(green * 1.16, 0.55 * smooth(0.55, 1.0, np.linalg.norm((cloth.points[:, [0, 2]] - middle), axis=1) / 0.049))
    parts = [cloth, stitches(pad + middle, on_bib, 0.0066, inset=0.0062)]
    for k in range(5):
        a = 0.9 + 2 * np.pi * (k + 1) / 6
        ends = np.array([(0.0060, 0.0), (0.0330, 0.0)]) @ np.array([[math.cos(a), math.sin(a)], [-math.sin(a), math.cos(a)]]) + middle
        parts.append(tube(np.stack([ends[:, 0], on_bib(ends[:, 0], ends[:, 1]) + 0.0060, ends[:, 1]], -1), [0.0014, 0.0008], "kiz_salopet", sides=4, color=green * 0.82))
    place = seated_on(np.array([-0.0200, float(on_bib(-0.0200, 0.9400)) + 0.0070, 0.9400]), (-0.1, 1.0, 0.05))
    parts += [puffy(kawaii.cicek_cizgisi(0.0360, 6, 30), 0.0050, place, (1.0, 0.735, 0.810), rows=3, paint="kiz_kapuson"),
              puffy(kawaii.cicek_cizgisi(0.0220, 6, 24), 0.0040, lambda local: place(np.asarray(local) + (0, 0, 0.0036)), (1.0, 0.880, 0.920), rows=2, paint="kiz_kapuson"),
              dot(place, (0, 0, 0.0070), (0.0036, 0.0036, 0.0022), STAR, segments=10)]
    parts = [part.weigh(trunk_weights(part.points)) for part in parts]
    heart = np.array(kawaii.kalp_cizgisi(0.0760, 30))
    return parts + [part.weigh(pants_weights(part.points)) for part in knee_patch(heart, (1.0, 0.735, 0.800))]


@lru_cache(None)
def _cap_grid():
    """Kurbağa başlığının saçtan yüksekliği: (azimut, yükseklik) ızgarasında ortadan uzaklık. Tutamların üstünden pürüzsüz geçer."""
    turn, share = np.arange(0, 360, 8.0), np.linspace(0, 1, 10)
    edge = np.interp(np.minimum(turn, 360 - turn), [0, 24, 50, 74, 100, 140, 180], [57, 56, 53, 44, 37, 29, 26])
    lift = edge + (89.5 - edge) * share[:, None]
    aim = nine.ray(np.radians(turn)[None], np.radians(lift))
    far = np.array([[np.linalg.norm(on_hair(way) - HEAD) for way in row] for row in aim])
    for _ in range(2):
        wide = np.max([np.roll(far, k, 1) for k in (-1, 0, 1)], 0)
        far = np.max([wide, np.vstack([wide[1:], wide[-1:]]), np.vstack([wide[:1], wide[:-1]])], 0)
    for _ in range(4):
        far = 0.5 * far + 0.25 * (np.roll(far, 1, 1) + np.roll(far, -1, 1))
        far = 0.5 * far + 0.25 * (np.vstack([far[1:], far[-1:]]) + np.vstack([far[:1], far[:-1]]))
    return turn, lift, aim, far


def frog_cap():
    """Kurbağa başlığı: tepeyi örten peluş takke, topuzların yerinde iri gözler, önünde gülen ağız ve al yanaklar."""
    green, pale = np.array([0.590, 0.840, 0.510]), np.array([0.930, 0.985, 0.830])
    turn, lift, aim, far = _cap_grid()
    rows, columns = far.shape
    puff = np.interp(np.arange(rows), [0, 1, 2, rows - 1], [0.0010, 0.0065, 0.0085, 0.0095])
    points = np.vstack([(aim * (far + puff[:, None])[..., None]).reshape(-1, 3), [(0, 0, far[-1].mean() + 0.0097)]]) + HEAD
    faces = weave(rows, columns, closed=True)
    nine.cap(faces, rows - 1, columns, len(points) - 1)
    uv = nine.grid_uv(np.linspace(0, 2 * np.pi, columns + 1) * 0.130, np.linspace(0, 0.16, rows))
    uv = np.concatenate([uv, np.stack([np.repeat(np.arange(columns) * 0.018, 3), np.tile([0.16, 0.16, 0.17], columns)], -1)])
    cap = Part(points, faces, "kiz_ic", green, uv).facing(HEAD).dyed(3, green)
    cap.tint(green * (0.80, 0.86, 0.80), 0.55 * np.append(np.repeat(np.interp(np.arange(rows), [0, 1, 2], [1.0, 0.55, 0.0]), columns), 0))
    tree = nine.tree_of([cap])
    edge = aim[0] * (far[0] + 0.0040)[:, None] + HEAD
    parts = [cap, tube(edge, 0.0092, "kiz_ic", sides=8, flat=0.80, up=aim[0], closed=True, color=green * 1.06).dyed(3, green)]

    def on_cap(azimuth, elevation):
        way = nine.ray(math.radians(azimuth), math.radians(elevation))
        spot = nine.outermost(tree, HEAD, way)
        return seated_on(spot, unit(way + (0, 0.25, 0)))
    for side in (1, -1):
        middle, out = bun_middle() * (side, 1, 1), unit((side * 0.15, 1.0, 0.10))
        size = BUN_SIZE * 1.36
        ball = blob(middle, (size, size, size), "kiz_ic", 22, green).dyed(3, green)
        ball.tint(green * (0.80, 0.86, 0.80), 0.6 * smooth(-0.35 * size, -0.95 * size, (ball.points - middle) @ unit(BUN_WAY * (side, 1, 1))))
        parts.append(ball)
        place = seated_on(middle + out * size * 0.66, out)
        parts.append(puffy(round_line(size * 1.46, size * 1.46, 26), size * 0.46, place, (1.0, 0.995, 0.985), rows=5, shrink=0.55))
        parts.append(dot(place, (-side * 0.0030, 0.0, size * 0.355), (size * 0.42, size * 0.47, size * 0.14), DARK, segments=20))
        parts.append(dot(place, (-0.0080 - side * 0.0030, 0.0095, size * 0.455), (0.0066, 0.0070, 0.0024), (1, 1, 1), segments=12))
        parts.append(dot(place, (0.0075 - side * 0.0030, -0.0085, size * 0.455), (0.0034, 0.0036, 0.0016), (1, 1, 1), segments=8))
        parts.append(dot(on_cap(side * 29, 63), (0, 0, -0.0006), (0.0150, 0.0105, 0.0030), (1.0, 0.620, 0.660), segments=16, paint="kiz_kapuson"))
        parts.append(dot(on_cap(side * 5, 76), (0, 0, -0.0004), (0.0026, 0.0034, 0.0016), DARK, segments=8))
    smile = [nine.outermost(tree, HEAD, nine.ray(math.radians(20 * t), math.radians(70 - 6.0 * (1 - t * t)))) for t in np.linspace(-1, 1, 13)]
    parts.append(tube(np.array(smile), np.interp(np.abs(np.linspace(-1, 1, 13)), [0, 0.85, 1], [0.0024, 0.0022, 0.0012]), "kiz_sus", sides=6, color=DARK))
    return [part.on("head") for part in parts]


def antennae():
    """Arının taçlı antenleri: ince bant, iki kıvrık tel, uçlarında tombul kalpler. Yatınca geriye yatar."""
    parts = [head_band(72, 0.0066, STAR, 3)]
    roots, _ = band_over(72, [73, 107], -0.0010)

    def wire(root, side, line):
        path = spline(root + np.array(line) * (side, 1, 1), 4)
        tip = path[-1]
        way = unit(path[-1] - path[-3])
        place = seated_on(tip + way * 0.0130, (side * 0.18, 1.0, 0.12), way + (0, 0, 1.2))
        return [tube(path, np.linspace(0.0044, 0.0036, len(path)), "kiz_ic", sides=6, color=DARK).dyed(4, DARK)] + nine.cushion(kawaii.kalp_cizgisi(0.0440, 26), 0.0105, place, (1.0, 0.560, 0.640), rows=4, shrink=0.45, paint="kiz_sus")
    for root, side in zip(roots, (1, -1)):
        parts += softened(wire(root, side, [(0, 0, 0), (0.0020, 0.0020, 0.0330), (0.0110, 0.0060, 0.0650), (0.0310, 0.0110, 0.0880)]),
                          wire(root, side, [(0, 0, 0), (0.0040, -0.0060, 0.0300), (0.0160, -0.0260, 0.0540), (0.0360, -0.0500, 0.0680)]))
    return [part.on("head") for part in parts]


def wings():
    """Arının sırtındaki yumuşacık dört kanat. Oturunca arkalığa yaslanıp yassılır, yatınca sırtın altında kaybolur."""
    white, rim = np.array([0.975, 0.985, 1.000]), np.array([0.720, 0.870, 1.000])
    line = np.array(kawaii.birlesik_cizgi([(0.0, 0.66, 0.33), (0.0, 0.45, 0.27), (0.0, 0.25, 0.17), (0.0, 0.08, 0.09)], 32, (0.0, 0.5)))

    def lobe(side, root, way, out, long, wide, deep):
        place = seated_on(np.array(root) * (side, 1, 1), np.array(out) * (side, 1, 1), np.array(way) * (side, 1, 1))
        shape = line * (wide / 0.66, long)
        middle = np.array([0.0, 0.52 * long, 0.0])

        def seat(local):
            return place(np.asarray(local, float) + middle)
        parts = nine.cushion(shape - middle[:2], deep, seat, white, rows=4, shrink=0.50, paint="kiz_ic")
        for part in parts:
            # Ortası beyaz, kenarı gök mavisi; damarları belli belirsiz.
            local = np.linalg.norm((part.points - seat(np.zeros((1, 3)))[0]), axis=1) / (0.5 * long)
            part.tint(rim, 0.85 * smooth(0.62, 1.02, local))
        parts.append(tube(seat(np.column_stack([shape - middle[:2], np.zeros(len(shape))])), 0.0040, "kiz_ic", sides=5, closed=True, color=rim))
        return parts
    parts = []
    for side in (1, -1):
        for low in (False, True):
            root = (0.0150, -0.1010, 1.0330) if low else (0.0150, -0.1060, 1.0560)
            if low:
                open_, sat, flat = ((0.86, -0.30, -0.30), (0.10, -1.0, 0.0), 0.150, 0.098, 0.0110), ((0.72, -0.04, -0.60), (0.0, -1.0, 0.0), 0.120, 0.080, 0.0050), ((0.5, 0.0, -0.6), (0.0, -1.0, 0.0), 0.050, 0.034, 0.0040)
            else:
                open_, sat, flat = ((0.80, -0.26, 0.62), (0.16, -1.0, 0.0), 0.262, 0.158, 0.0130), ((0.80, -0.04, 0.62), (0.0, -1.0, 0.0), 0.235, 0.140, 0.0055), ((0.5, 0.0, 0.5), (0.0, -1.0, 0.0), 0.055, 0.038, 0.0040)
            made = lobe(side, root, *open_)
            softened(made, lobe(side, (root[0], root[1] + 0.0060, root[2]), *sat), "sit")
            parts += softened(made, lobe(side, (0.0150, -0.0600, root[2]), *flat))
    return [part.on("chest") for part in parts]


def cloud_puffs(place, wide, color, paint="kiz_ic"):
    """Üst üste binen yumuşak toplardan bulut; place (sağ, yukarı, dışa) noktalarını taşır."""
    parts = []
    for x, y, z, r in ((0.0, 0.05, 0.0, 0.33), (-0.30, -0.03, 0.02, 0.24), (0.30, -0.03, 0.02, 0.25), (-0.12, 0.00, 0.17, 0.24), (0.15, -0.02, 0.17, 0.22)):
        ball = blob(place(np.array([(x, y, z)]) * wide)[0], np.array([r, r * 0.92, r * 0.92]) * wide, paint, 12, color)
        ball.tint(np.array(color) * (0.84, 0.88, 0.98), 0.55 * smooth(0.0, -0.9, (ball.points[:, 2] - ball.points[:, 2].mean()) / (r * wide)))
        parts.append(ball)
    return parts


def rainbow_tiara():
    """Başın tepesinde duran gökkuşağı; iki ayağı da bulutta."""
    parts = [head_band(72, 0.0066, PLUSH, 3)]
    (top,), _ = band_over(72, [90], 0.0)
    place = seated_on(top - (0, 0.0040, 0.0130), (0, 1.0, 0.12))
    for k, color in enumerate(PASTELS[:5]):
        a = np.linspace(-0.10, np.pi + 0.10, 21)
        r = 0.0770 - 0.0104 * k
        parts.append(tube(place(np.column_stack([np.cos(a) * r, np.sin(a) * r, np.zeros(21)])), 0.0063, "kiz_ic", sides=7, color=color))
    for side in (1, -1):
        parts += cloud_puffs(lambda local, side=side: place(np.asarray(local) * (side, 1, 1) + (side * 0.0570, -0.0040, 0.0040)), 0.0640, (1.0, 0.995, 1.0))
    return [part.on("head") for part in parts]


def cloud_pocket():
    """Önlükte gökkuşağının üstünde uyuyan bulut cep; dizde yıldız yama."""
    middle = np.array([0.0, 0.9470])
    cloud = np.array(kawaii.bulut_cizgisi(0.1080, 0.0660, 44))
    white = np.array([1.0, 0.995, 1.0])
    parts = []
    for k, color in enumerate((PASTELS[0], PASTELS[2], PASTELS[4])):
        a = np.linspace(0.05, np.pi - 0.05, 13)
        x, z = np.cos(a) * (0.0370 - 0.0085 * k), 0.9640 + np.sin(a) * (0.0370 - 0.0085 * k)
        parts.append(tube(np.stack([x, on_bib(x, z) + 0.0020, z], -1), 0.0045, "kiz_kapuson", sides=6, color=color))
    cloth = quilt(cloud + middle, 0.0085, 0.0, white, rows=4, face=on_bib)
    cloth.uv = None
    cloth.tint((0.820, 0.880, 1.0), 0.5 * smooth(0.940, 0.914, cloth.points[:, 2]))
    parts.append(cloth)
    place = seated_on(np.array([0.0, float(on_bib(0.0, 0.9420)) + 0.0086, 0.9420]), (0, 1.0, 0.02))
    for side in (1, -1):
        arc = np.linspace(0.15, np.pi - 0.15, 7)
        parts.append(tube(place(np.column_stack([side * 0.0170 + 0.0058 * np.cos(arc), 0.0020 - 0.0046 * np.sin(arc), np.full(7, 0.0002)])), 0.0013, "kiz_sus", sides=5, color=DARK))
        parts.append(dot(place, (side * 0.0290, -0.0070, -0.0006), (0.0064, 0.0042, 0.0014), (1.0, 0.660, 0.730), segments=12, paint="kiz_kapuson"))
        arc = np.linspace(0, np.pi, 5)
        parts.append(tube(place(np.column_stack([side * 0.0030 + 0.0030 * np.cos(arc), -0.0050 - 0.0030 * np.sin(arc), np.full(5, 0.0002)])), 0.0010, "kiz_sus", sides=5, color=DARK))
    parts = [part.weigh(trunk_weights(part.points)) for part in parts]
    star = np.array(kawaii.yildiz_cizgisi(0.0840, adim=3))
    knee = knee_patch(star, (1.0, 0.875, 0.520))
    for side in (1, -1):
        knee += [dot(on_knee(side * 0.0095, 0.0010), (0, 0, 0), (0.0022, 0.0030, 0.0012), DARK, segments=8), dot(on_knee(side * 0.0160, -0.0060), (0, 0, 0), (0.0042, 0.0028, 0.0008), (1.0, 0.640, 0.640), segments=10, paint="kiz_kapuson")]
    arc = np.linspace(0.2, np.pi - 0.2, 6)
    knee.append(tube(on_knee(0, 0)(np.column_stack([0.0038 * np.cos(arc), -0.0040 - 0.0030 * np.sin(arc), np.full(6, 0.0004)])), 0.0009, "kiz_sus", sides=5, color=DARK))
    return parts + [part.weigh(pants_weights(part.points)) for part in knee]


def unicorn_horn():
    """Tekboynuz: burgulu altın boynuz, peluş kulaklar, boynuzun dibinde perçem ve tepeden saçın ucuna dökülen gökkuşağı yele."""
    gold = np.array([1.000, 0.835, 0.420])
    root = on_hair(nine.ray(0.0, math.radians(71)))
    way = unit((0, 0.34, 0.94))
    rows, sides = 20, 12
    s = np.linspace(0, 1, rows)
    axes = frame(way)
    angle = 2 * np.pi * np.arange(sides) / sides
    groove = 0.5 + 0.5 * np.cos(angle[None] - 2 * np.pi * 3.6 * s[:, None])
    size = 0.0208 * (1 - 0.86 * s ** 1.15)[:, None] * (0.86 + 0.16 * groove ** 0.7)
    local = np.stack([size * np.cos(angle), size * np.sin(angle), np.broadcast_to((-0.0100 + 0.1120 * s)[:, None], (rows, sides))], -1)
    points = np.vstack([local.reshape(-1, 3) @ axes, [way * 0.1040]]) + root
    faces = weave(rows, sides, closed=True)
    nine.cap(faces, rows - 1, sides, len(points) - 1)
    horn = Part(points, faces, "kiz_sus", gold).facing(root + way * 0.03)
    horn.tint(gold * (0.86, 0.66, 0.55), np.append(0.75 * (1 - groove).ravel(), 0))
    parts = [horn]
    for spot, side in zip(band_over(72, [62, 118], -0.0050)[0], (1, -1)):
        line = np.array([(0, 0, 0), (0.0070, 0.0030, 0.0300), (0.0150, 0.0020, 0.0600), (0.0190, -0.0020, 0.0840)]) * (side, 1, 1)
        parts += nine.long_ear(spot + line, 0.0265, (side * 0.30, 1.0, 0.1), "kiz_kapuson", HOODIE, HOODIE_LIGHT, (1, 2), flat=0.55, sides=9)
    parts = [part.on("head") for part in parts]

    def lock(azimuth, elevation, wide, thick, color, lean, lift, flick, taper):
        """azimuth ve elevation (derece, yol boyunca eşit aralıklı) yönlerinde saçın üstünden inen tutam; ucu dışa kıvrılır."""
        t = np.linspace(0, 1, len(azimuth))
        aims = nine.ray(np.radians(azimuth), np.radians(elevation))
        path = np.array([on_hair(aim) - HEAD for aim in aims]) + aims * (lift * np.sin(np.pi * np.minimum(0.12 + t, 1.0)) ** 0.5 + flick * t ** 4)[:, None]
        path[1:-1] = 0.25 * path[:-2] + 0.5 * path[1:-1] + 0.25 * path[2:]
        made = tress(path, wide * np.interp(t, np.linspace(0, 1, len(taper)), taper), thick * np.interp(t, [0, 0.2, 0.75, 1], [0.6, 1.0, 0.9, 0]), lean=lean, flip=lean < 0, steps=1)
        cut = len(SECTION)
        valley = np.append(np.tile(SECTION[:, 2], (len(made.points) - 2) // cut), [0.6, 0.0])
        made.color = mix(np.array(color), np.array(color) * (0.80, 0.70, 0.80), (0.85 * valley)[:, None])
        return made
    # Perçem: boynuzun dibinden bir yana savrulan üç sivri tutam.
    t = np.linspace(0, 1, 11)
    for start, end, low, wide, color in ((60, 27, 38, 0.0150, PASTELS[3]), (300, -25, 37, 0.0165, PASTELS[4]), (330, 4, 33, 0.0175, PASTELS[2])):
        start = start if start < 180 else start - 360
        parts.append(lock(start + (end - start) * t ** 0.7 + 9 * np.sin(np.pi * t) * (-1 if end < 0 else 1), 82 + (low - 82) * t ** 0.9, wide, 0.0100, color, 8 if end > 0 else -8, 0.0075, 0.0100, [0.45, 0.95, 1.0, 0.80, 0.46, 0]).on("head"))
    # Yele: arkadaki kurdelenin iki yanından dalga dalga inen altı tutam, soldan sağa gökkuşağı sırasıyla.
    t = np.linspace(0, 1, 14)
    for side in (1, -1):
        for j, (top, spread, low) in enumerate(((60, 15, -46), (76, 38, -47), (87, 61, -46))):
            color = PASTELS[2 - j if side > 0 else 3 + j]
            away = spread * smooth(-0.05, 0.42, t) + 5.5 * np.sin(2 * np.pi * (1.15 * t + 0.02 + 0.10 * j)) * smooth(0.10, 0.45, t)
            parts.append(swaying(lock(180 - side * (away + 3), top + (low - top) * (0.35 * t ** 2 + 0.65 * t), 0.0205, 0.0120, color, side * 6, 0.0060, 0.0240, [0.45, 0.90, 1.0, 1.0, 0.95, 0.66, 0]), "lock_b"))
    return parts


def unicorn_hood():
    """Sırttaki kapüşonda uyuyan tekboynuz: kirpikli gözler, al yanaklar, altın boynuz ve şeker renkli kâkül."""
    parts = []
    for side in (1, -1):
        place = seated_on(*on_hood(side * 0.0400, 1.0810))
        arc = np.linspace(0.12, np.pi - 0.12, 8)
        curve = np.column_stack([0.0118 * np.cos(arc), 0.0040 - 0.0088 * np.sin(arc), np.full(8, 0.0008)])
        parts.append(tube(place(curve), 0.0017, "kiz_sus", sides=5, color=DARK))
        for k in ((1, 2) if side < 0 else (6, 5)):
            way = unit((math.cos(arc[k]) * 1.2, -math.sin(arc[k]) - 0.1))
            parts.append(tube(place(np.array([curve[k], curve[k] + np.append(way * 0.0062, 0.0002)])), [0.0013, 0.0006], "kiz_sus", sides=4, color=DARK))
        parts.append(dot(seated_on(*on_hood(side * 0.0620, 1.0590)), (0, 0, 0), (0.0110, 0.0074, 0.0022), (1.0, 0.640, 0.740), segments=14, paint="kiz_kapuson"))
        parts.append(dot(seated_on(*on_hood(side * 0.0095, 1.0480)), (0, 0, 0), (0.0022, 0.0030, 0.0012), (0.880, 0.560, 0.680), segments=8))
    for k, (x, z, lean, size) in enumerate(((-0.0330, 1.1350, 24, 1.0), (0.0350, 1.1340, -26, 1.0), (-0.0120, 1.1300, 8, 1.15), (0.0130, 1.1310, -10, 1.1))):
        place = seated_on(*on_hood(x, z, -0.0010))
        c, d = math.cos(math.radians(lean)), math.sin(math.radians(lean))
        lock = np.array(kawaii.yuvarla([(-0.0110, 0.0190), (-0.0125, -0.0040), (0.0010, -0.0240), (0.0120, -0.0030), (0.0110, 0.0190)], 0.42, 3)) * size @ np.array([[c, d], [-d, c]])
        parts.append(puffy(lock, 0.0080, place, PASTELS[(5, 3, 0, 4)[k]], rows=3, paint="kiz_kapuson"))
    return [part.on("chest") for part in parts] + star_pouch()


def star_pouch():
    """Kapüşonlunun önündeki kanguru cep: ağızları biyeli, ortasında uyuyan yıldız."""
    bag = np.array(kawaii.yuvarla([(-0.0800, 0.9130), (0.0800, 0.9130), (0.0800, 0.9390), (0.0480, 0.9880), (-0.0480, 0.9880), (-0.0800, 0.9390)], 0.20, 3))
    parts = [quilt(fine([tuple(q) for q in bag], 0.012), 0.0068, 0.0, HOODIE_LIGHT, "kiz_kapuson", rows=4, face=chest_front).dyed(2, HOODIE_LIGHT)]
    for side in (1, -1):
        edge = np.array([(0.0772, 0.9400), (0.0640, 0.9610), (0.0490, 0.9850)]) * (side, 1)
        line = spline(np.column_stack([edge, [0, 0, 0]]), 3)[:, :2]
        y = chest_front(line[:, 0], line[:, 1])
        parts.append(tube(np.stack([line[:, 0], y + 0.0062, line[:, 1]], -1), 0.0046, "kiz_kapuson", sides=7, color=TRIM).dyed(3, TRIM))
    place = seated_on(np.array([0.0, float(chest_front(0.0, 0.9480)) + 0.0064, 0.9480]), (0, 1.0, 0.03))
    parts.append(puffy(kawaii.yildiz_cizgisi(0.0560, adim=3), 0.0080, place, STAR, rows=4, shrink=0.45))
    for side in (1, -1):
        arc = np.linspace(0.15, np.pi - 0.15, 6)
        parts.append(tube(place(np.column_stack([side * 0.0070 + 0.0034 * np.cos(arc), 0.0008 - 0.0028 * np.sin(arc), np.full(6, 0.0078)])), 0.0009, "kiz_sus", sides=5, color=DARK))
        parts.append(dot(place, (side * 0.0118, -0.0040, 0.0060), (0.0030, 0.0021, 0.0012), (1.0, 0.640, 0.640), segments=10, paint="kiz_kapuson"))
    arc = np.linspace(0.2, np.pi - 0.2, 5)
    parts.append(tube(place(np.column_stack([0.0022 * np.cos(arc), -0.0036 - 0.0018 * np.sin(arc), np.full(5, 0.0080)])), 0.0008, "kiz_sus", sides=5, color=DARK))
    return [part.weigh(trunk_weights(part.points)) for part in parts]


def earmuffs():
    """Kocaman pofuduk kulaklıklar; dışlarında buz mavisi kar yıldızı. Tüyleri terliklerin peluşundandır."""
    ice = np.array([0.640, 0.825, 0.985])
    parts = [head_band(74, 0.0088, ice, 4, first=1, sink=0.0)]
    for side in (1, -1):
        out = unit((side, 0.05, 0.02))
        spot = on_hair(out)
        parts.append(blob(spot + out * 0.0010, (0.0130, 0.0340, 0.0340), "kiz_ic", 14, ice).dyed(4, ice))
        middle = spot + out * 0.0200
        parts.append(nine.pompom(middle, 0.0470, "kiz_terlik", PLUSH, 84, squash=(0.58, 1.0, 1.0)).dyed(1, PLUSH))
        place = seated_on(middle + out * 0.0268, out)
        parts.append(puffy(kawaii.yildiz_cizgisi(0.0430, 0.50, 6, 0.44, 2), 0.0065, place, ice, rows=3, shrink=0.45))
        parts.append(dot(place, (0, 0, 0.0054), (0.0044, 0.0044, 0.0024), (1, 1, 1), segments=10))
    return [part.on("head") for part in parts]


def scarf():
    """Boyna iki kez dolanmış kalın örgü atkı; bir ucu önde uzun, öbürü kısa sarkar, uçları püsküllü."""
    cream, ice = np.array([1.0, 0.985, 0.975]), np.array([0.640, 0.825, 0.985])
    parts = []
    half = np.array([(0.0, 0.0640, 1.1270), (0.0400, 0.0540, 1.1360), (0.0680, 0.0190, 1.1520), (0.0760, -0.0250, 1.1640), (0.0600, -0.0690, 1.1690), (0.0, -0.0860, 1.1700)])
    ring = np.vstack([half, (half * (-1, 1, 1))[-2:0:-1]])
    for lift, size, lean in ((0.0, 0.0310, 0.0070), (0.0300, 0.0250, -0.0070)):
        loop = ring * ((1.0, 1.0, 1.0) if lift == 0 else (0.88, 0.88, 1.0)) + np.column_stack([np.zeros(len(ring)), np.zeros(len(ring)), lift + lean * ring[:, 0] / 0.076])
        path = spline(np.vstack([loop[-1:], loop, loop[:2]]), 4)[4:-4]
        fold = 1 + 0.050 * np.cos(np.arange(len(path)) * 2 * np.pi / 7 + lift * 99)
        fold[-1] = fold[0]
        # Halka açık örülür, iki ucu üst üste gelir; örgünün deseni kesilmesin diye.
        parts.append(tube(path, size * fold, "kiz_ic", sides=11, flat=0.86, up=unit(path - path.mean(0) + (0, 0, 0.02)), color=cream, grain=size * 0.95).dyed(3, cream).on("chest"))

    def end(x, low, lean, high):
        z = np.linspace(1.1150, low, 12)
        spine = np.stack([x + lean * np.linspace(0, 1, 12) ** 1.4, np.zeros(12), z], -1)
        spine[:, 1] = bib_front(spine[:, 0], spine[:, 2]) + np.interp(np.arange(12), [0, 1, 3, 11], [0.0190, 0.0180, 0.0125, 0.0095]) + high
        out = gradient(trunk_field, spine)
        strip = tube(spine, np.interp(np.arange(12), [0, 1, 3, 11], [0.0200, 0.0270, 0.0330, 0.0345]), "kiz_ic", sides=10, flat=0.33, up=out, color=cream, grain=0.0260)
        # Ucuna yakın iki buz mavisi şerit.
        rows = np.array([min(min(face) // 10, 11) for face in strip.faces])
        made = nine.split(strip, [1 if row in (6, 8) else 0 for row in rows], [(3, None), (4, None)])
        for part, tone_ in zip(made, (cream, ice)):
            part.color, part.base = part.color / cream * tone_, tone_
        across = unit(np.cross(unit(spine[-1] - spine[-2]), out[-1]))
        for k in np.linspace(-1, 1, 6):
            start = spine[-1] + across * k * 0.0285
            tassel = np.array([start + (0, 0.0010, 0.0050), start + (0.0010 * k, 0.0020, -0.0110), start + (0.0030 * k, 0.0016, -0.0300)])
            made.append(tube(tassel, [0.0046, 0.0058, 0.0066], "kiz_ic", sides=6, color=ice).dyed(4, ice))
        return [part.weigh(trunk_weights(part.points)) for part in made]
    parts += end(-0.0320, 0.9180, -0.0130, 0.0) + end(0.0100, 0.9860, 0.0330, 0.0030)
    knot = blob((-0.0100, 0.0860, 1.1200), (0.0340, 0.0220, 0.0280), "kiz_ic", 14, cream)
    parts.append(knot.dyed(3, cream).on("chest"))
    return parts


# --- El konsolu ve yerdeki toka -----------------------------------------------------------

def console():
    """El konsolu. Başlangıcı ortasıdır, ekranı arkaya (-Y) bakar: oyunda Mina'nın önünde dik durunca ekran ona dönüktür."""
    lilac, pink, mint, white = (0.800, 0.740, 0.980), (1.0, 0.640, 0.740), (0.620, 0.900, 0.800), (1.0, 0.985, 0.980)
    parts = []

    def place(local):
        """(sağa, yukarı, oynayana doğru)"""
        local = np.asarray(local, float)
        return np.stack([local[..., 0], -local[..., 2], local[..., 1]], -1)
    line = np.array(kawaii.yuvarla([(-0.0880, -0.0400), (0.0880, -0.0400), (0.0880, 0.0400), (-0.0880, 0.0400)], 0.40, 4))
    line = fine([tuple(p) for p in line], 0.022)
    count = len(line)
    shell = [(0.90, -0.0110), (0.985, -0.0080), (1.0, 0.0), (0.985, 0.0080), (0.93, 0.0108)]
    points = np.vstack([np.column_stack([line * k, np.full(count, h)]) for k, h in shell] + [[(0, 0, -0.0112), (0, 0, 0.0110)]])
    faces = weave(len(shell), count, closed=True)
    nine.cap(faces, 0, count, len(points) - 2, flip=True)
    nine.cap(faces, len(shell) - 1, count, len(points) - 1)
    body = Part(place(points), faces, "kiz_sus", lilac).facing()
    x = body.points[:, 0]
    grips = [0 if abs(x[list(face)].mean()) < 0.0560 else 1 if x[list(face)].mean() < 0 else 2 for face in body.faces]
    parts += split(body, grips, [(0, lilac), (0, pink), (0, mint)])
    # Ekran: gökyüzü, tepe, zıplayan kedi ve kalpler. Işığı kendinden gelir.

    def flat(outline, at, high, color, paint="nine_inci"):
        outline = np.asarray(outline, float) + at
        ring = np.column_stack([outline, np.full(len(outline), high)])
        spot = np.append(outline.mean(0), high)
        return Part(place(np.vstack([ring, spot])), [(i, (i + 1) % len(ring), len(ring)) for i in range(len(ring))], paint, color).facing(place(np.array([[at[0], at[1], 0.0]]))[0])
    frame_line = kawaii.yuvarla([(-0.0500, -0.0310), (0.0500, -0.0310), (0.0500, 0.0310), (-0.0500, 0.0310)], 0.16, 2)
    parts.append(puffy(frame_line, 0.0016, lambda local: place(np.asarray(local) + (0, 0, 0.0106)), (0.300, 0.250, 0.420), rows=2, shrink=0.04))
    parts.append(flat([(-0.0450, -0.0260), (0.0450, -0.0260), (0.0450, 0.0260), (-0.0450, 0.0260)], (0, 0), 0.0126, (0.640, 0.850, 1.000)))
    parts.append(flat([(-0.0450, -0.0260), (0.0450, -0.0260), (0.0450, -0.0120), (0.0200, -0.0080), (-0.0100, -0.0130), (-0.0450, -0.0070)], (0, 0), 0.0129, (0.620, 0.900, 0.640)))
    parts.append(flat(kawaii.kedi_cizgisi(0.0200, 0.0180, 20), (-0.0120, 0.0020), 0.0132, (1.0, 0.760, 0.480)))
    for side in (-1, 1):
        parts.append(flat([(0.0014, 0), (0, 0.0020), (-0.0014, 0), (0, -0.0020)], (-0.0120 + side * 0.0042, 0.0010), 0.0135, (0.250, 0.150, 0.150)))
    for x, y, wide in ((0.0140, 0.0060, 0.0095), (0.0300, 0.0130, 0.0070)):
        parts.append(flat(kawaii.kalp_cizgisi(wide, 14), (x, y), 0.0132, (1.0, 0.480, 0.600)))
    # Tuşlar.
    cross = [(-0.0035, -0.0105), (0.0035, -0.0105), (0.0035, -0.0035), (0.0105, -0.0035), (0.0105, 0.0035), (0.0035, 0.0035), (0.0035, 0.0105), (-0.0035, 0.0105), (-0.0035, 0.0035), (-0.0105, 0.0035), (-0.0105, -0.0035), (-0.0035, -0.0035)]
    parts.append(puffy(cross, 0.0034, lambda local: place(np.asarray(local) + (-0.0690, 0.0100, 0.0106)), white, rows=2, shrink=0.10))
    parts.append(dot(place, (-0.0690, -0.0170, 0.0106), (0.0080, 0.0080, 0.0050), white, segments=12))
    for x, y, color in ((0.0, 0.0085, (1.0, 0.850, 0.480)), (0.0085, 0.0, (1.0, 0.560, 0.660)), (0.0, -0.0085, (0.560, 0.780, 1.0)), (-0.0085, 0.0, white)):
        parts.append(dot(place, (0.0690 + x, 0.0100 + y, 0.0106), (0.0040, 0.0040, 0.0030), color, segments=10))
    parts.append(puffy(kawaii.kalp_cizgisi(0.0130, 14), 0.0036, lambda local: place(np.asarray(local) + (0.0690, -0.0170, 0.0106)), (1.0, 0.470, 0.580), rows=2, shrink=0.2))
    # Kedi kulakları.
    for side in (1, -1):
        ear = kawaii.yuvarla([(-0.0150, 0.0), (0.0150, 0.0), (side * 0.0040, 0.0240)][::side], 0.30, 3)
        for flip in (1, -1):
            parts.append(puffy(ear, 0.0070, lambda local, flip=flip, side=side: place(np.asarray(local) * (1, 1, flip) + (side * 0.0560, 0.0360, 0)), lilac, rows=3, shrink=0.5))
        parts.append(puffy(np.array(ear) * 0.55 + (0, 0.0030), 0.0014, lambda local, side=side: place(np.asarray(local) + (side * 0.0560, 0.0360, 0.0068)), pink, rows=2, shrink=0.3))
    # Arkasında kocaman bir pati.
    back = lambda local: place(np.asarray(local, float) * (1, 1, -1) - (0, 0, 0.0108))  # noqa: E731
    pad = kawaii.birlesik_cizgi([(0, -0.0060, 0.0130), (-0.0100, -0.0120, 0.0095), (0.0100, -0.0120, 0.0095)], 18, (0, -0.0080))
    parts.append(puffy(pad, 0.0026, back, white, rows=2, shrink=0.25))
    for x, y in ((-0.0220, 0.0050), (-0.0080, 0.0150), (0.0080, 0.0150), (0.0220, 0.0050)):
        parts.append(dot(back, (x, y, 0), (0.0062, 0.0080, 0.0026), white, segments=10))
    return parts


def write_clip(folder):
    """Yere düşmüş yıldız toka: oyunda gözlüğün yerini tutan, ağızda taşınabilen eşya. Saçtakinden iridir ki yerde görülsün."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    m = shapes.Model("toka")
    line = kawaii.yildiz_cizgisi(0.092, adim=4)
    kawaii.sisir(m, line, 0.0135, "toka_sari", move(0, 0, 0.0062) @ kawaii.YUKARI)
    kawaii.sisir(m, [(x, -y) for x, y in line][::-1], 0.0036, "toka_sari", move(0, 0, 0.0066) @ kawaii.ON, daralma=0.12)
    kawaii.yuz(m, 0.046, move(0, 0.0010, 0.0196) @ kawaii.YUKARI, "uykulu")
    # Altındaki madeni maşa bir yandan taşar.
    m.tube([(-0.0300, 0.0040, 0.0020), (0.0420, 0.0040, 0.0020), (0.0500, 0.0040, 0.0034), (0.0420, 0.0040, 0.0048), (0.0100, 0.0040, 0.0048)], 0.0016, "pirinc", sides=8)
    m.hull_rings([(0.043, 0.0004), (0.045, 0.0080), (0.030, 0.0190)], sides=10)
    m.props = {"kutle": 0.03, "malzeme": "plastik", "tasinir": True}
    return shapes.write_model(m, folder)


def build(only=None):
    """Bütün nesneleri kurar; only verilirse yalnızca adı geçenleri."""
    face = Face()
    groups = {
        "yuz": lambda: of_head([face.part()] + face.socket() + face.mouth() + iris(False) + iris(True) + nine.both([lid()] + lashes()) + nine.both([brow()])),
        "sac": lambda: of_head(hair()),
        "kakul": lambda: of_head(fringe()),
        "gozluk": lambda: of_head(star_clip(pinned(*CLIP))),
        "govde": lambda: [neck(), hoodie()] + nine.both(cuff() + [hand()]),
        "pantolon": lambda: [pants(), belt()] + nine.both(hems() + sock() + slipper()),
        # Kıyafetle açılıp kapananlar (game/nine/nine_look.gd).
        "asi_tel": lambda: of_head(stray()),
        "tokalar": lambda: of_head(small_clips()),
        "cilekler": lambda: of_head(berry_ties()),
        "uyku_bandi": lambda: of_head(sleep_mask()),
        "kapuson": lambda: hood() + cords(),
        "kedi": hood_face,
        "ayi": lambda: of_head(nine.both(bear_ears())) + bear_face(),
        "yaka": lambda: nine.both(collar()),
        "dugme": cardigan,
        "pijama": pyjama,
        "salopet": bib,
        "pati_cep": paw_pocket,
        "kedi_yama": patch,
        "cepler": pockets,
        "tavsan_kulak": lambda: of_head(bunny_ears()),
        "havuc_cep": carrot_pocket,
        "kurbaga_baslik": lambda: of_head(frog_cap()),
        "nilufer_cep": lily_pocket,
        "anten": lambda: of_head(antennae()),
        "kanat": wings,
        "gokkusagi_tac": lambda: of_head(rainbow_tiara()),
        "bulut_cep": cloud_pocket,
        "boynuz": lambda: of_head(unicorn_horn()),
        "tekboynuz_yuz": unicorn_hood,
        "kulaklik": lambda: of_head(earmuffs()),
        "atki": scarf,
        # Elde tutulan; iskelete bağlı değildir.
        "konsol": console,
    }
    return [nine.make_object(name, make()) for name, make in groups.items() if only is None or name in only]


def main():
    folder = Path(sys.argv[sys.argv.index("--") + 1])
    folder.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    nine.SHADES = True
    objects = build()
    rig = nine.skeleton()
    for thing in objects:
        if thing.vertex_groups:
            thing.parent = rig
            thing.modifiers.new("Iskelet", "ARMATURE").object = rig
    bpy.ops.export_scene.gltf(filepath=str(folder / "kiz.glb"), export_format="GLB", export_animations=False, export_morph_normal=False,
                              export_try_sparse_sk=False, export_skins=True, export_influence_nb=4)
    nine.slim(folder / "kiz.glb")
    triangles = {thing.name: sum(len(face.vertices) - 2 for face in thing.data.polygons) for thing in objects}
    print("KIZ", sum(triangles.values()), "üçgen", triangles, len({slot.name for thing in objects for slot in thing.data.materials}), "malzeme",
          round((folder / "kiz.glb").stat().st_size / 1e6, 2), "MB")
    print("TOKA", write_clip(folder), "üçgen")


if __name__ == "__main__":
    main()
