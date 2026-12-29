"""Kedinin kawaii kıyafetleri için ortak araçlar. Parçaların tarifi cat_hats.py, cat_necks.py, cat_clothes.py ve
cat_extras.py içindedir; hepsini make_cat_costumes.py üretir.

Biçimler make_cat_body.py'deki uzaklık alanlarından çıkar. Bir kostümde iki tür yüzey olur:
  dokuma_1, dokuma_2  kumaş: ilmeği ve deseni oyunda cloth.gdshader çizer, rengi CatLook tablosundadır.
  boya                süsler: renk, parlaklık ve ışıma köşelere yazılır (charm.gdshader). Kaç renk olursa olsun tek çizimdir.

Eksenler: +Y ileri, +Z yukarı, +X kedinin sağı. Süslerin yerel ekseni: x sağ, y yukarı, z dışa.
"""

import json
import math
import os
import struct

import numpy as np

import make_cat_body as cat
import shapes
from make_cat_body import (BONES, HERE, SIDES, Cone, Ellipsoid, Place, Shape, bone_weights, crowding, formed, gl, gradient, hoop, joint,  # noqa: F401
                           make_turn, mirrored, mix, oval, piece, rigid, smax, smin, smoothstep, strongest, unit, vertex_normals)

PALETTE = shapes.PALETTE
PALETTE.update({
    "boya": ((1.0, 1.0, 1.0), 0.6, 0.0, 1.0),
    # Saydam yüzeyler: kanat zarı (wing.gdshader, rengi köşelerde) ve gözlük camları
    "zar": ((1.0, 1.0, 1.0), 0.18, 0.0, 0.7),
    "cam_seker": ((1.00, 0.45, 0.64), 0.08, 0.0, 0.22),
    "cam_bal": ((1.00, 0.72, 0.20), 0.08, 0.0, 0.18),
    "cam_lila": ((0.52, 0.32, 0.86), 0.08, 0.0, 0.28),
    "cam_acik": ((1.00, 0.80, 0.88), 0.05, 0.0, 0.05),
    # Süslerin kendi renkleri
    "altin_tatli": ((1.00, 0.80, 0.42), 0.26, 0.55, 1.0),
    "gul_altin": ((0.98, 0.72, 0.62), 0.26, 0.60, 1.0),
    "isilti": ((1.00, 0.82, 0.38), 0.35, 0.0, 1.0),
    "ari_sari": ((1.00, 0.80, 0.36), 1.00, 0.0, 1.0),
    "gece": ((0.42, 0.40, 0.68), 0.60, 0.0, 1.0),
    "lacivert": ((0.30, 0.38, 0.66), 0.60, 0.0, 1.0),
    "kurbaga": ((0.62, 0.86, 0.52), 0.95, 0.0, 1.0),
    "yaprak_koyu": ((0.36, 0.66, 0.42), 0.70, 0.0, 1.0),
    "havuc": ((1.00, 0.62, 0.30), 0.80, 0.0, 1.0),
    "mandalina": ((1.00, 0.66, 0.24), 0.42, 0.0, 1.0),
    "gaga": ((1.00, 0.66, 0.26), 0.45, 0.0, 1.0),
    "civciv": ((1.00, 0.82, 0.28), 1.00, 0.0, 1.0),
    "inci_beyaz": ((1.00, 0.97, 0.95), 0.16, 0.0, 1.0),
    "mercan": ((1.00, 0.60, 0.52), 0.55, 0.0, 1.0),
    "yarasa": ((0.46, 0.36, 0.60), 0.80, 0.0, 1.0),
})


# --- Küçük dosya yazıcısı ---

class SmallGlb(cat.Glb):
    """Aynı düzen, üçte bir boy: kısa sıra numaraları, bayt boyu paylar, hep sıfır olan alanlar dosyaya yazılmaz."""

    def pack(self, values, kind, normalized=False, target=34962):
        """values'u verilen numpy türüyle saklar."""
        flat = np.asarray(values).reshape(len(values), -1).astype(kind)
        while len(self.data) % 4:
            self.data.append(0)
        self.views.append({"buffer": 0, "byteOffset": len(self.data), "byteLength": flat.nbytes, "target": target})
        self.data += flat.tobytes()
        code = {"uint8": 5121, "int16": 5122, "uint16": 5123, "uint32": 5125, "float32": 5126}[np.dtype(kind).name]
        made = {"bufferView": len(self.views) - 1, "componentType": code, "count": len(flat), "type": self.TYPES[flat.shape[1]]}
        if normalized:
            made["normalized"] = True
        self.accessors.append(made)
        return len(self.accessors) - 1

    def pack_normals(self, normals):
        """Yönler iki baytlık üç sayıdır; dördüncü yer boş kalır (dosyada köşeler dört bayta hizalanır)."""
        made = self.pack(np.column_stack([np.round(np.clip(normals, -1, 1) * 32767), np.zeros(len(normals))]), "int16", True)
        self.accessors[made]["type"] = "VEC3"
        self.views[-1]["byteStride"] = 8
        return made

    def zeros(self, count):
        self.accessors.append({"componentType": 5126, "count": count, "type": "VEC2"})
        return len(self.accessors) - 1

    def add(self, name, parts, extras=None, skinned=True):
        primitives = []
        for part in parts:
            count = len(part["verts"])
            used = {"POSITION": self.store(gl(part["verts"]), 34962, True), "NORMAL": self.pack_normals(gl(part["normals"]))}
            if skinned:
                joints, weights = strongest(part["weights"])
                bytes_ = np.floor(weights * 255 + 0.5).astype(int)
                bytes_[:, 0] += 255 - bytes_.sum(axis=1)
                used["JOINTS_0"], used["WEIGHTS_0"] = self.pack(joints, "uint8"), self.pack(bytes_, "uint8", True)
            if "paint" in part:
                used["COLOR_0"] = self.pack(np.clip(np.round(part["paint"] * 255), 0, 255), "uint8", True)
                touch = np.clip(np.round(part["touch"] * 65535), 0, 65535)
                used["TEXCOORD_0"], used["TEXCOORD_1"] = self.pack(touch[:, :2], "uint16", True), self.pack(touch[:, 2:], "uint16", True)
                rest = np.clip(np.round((np.column_stack([gl(part["verts"]), np.zeros(count)]) + 0.5) * 65535), 0, 65535)
                used["TEXCOORD_2"], used["TEXCOORD_3"] = self.pack(rest[:, :2], "uint16", True), self.pack(rest[:, 2:], "uint16", True)
            empty = None
            for i, uv in enumerate(part.get("uvs", [])):
                if np.abs(uv).max() < 1e-9:
                    empty = self.zeros(count) if empty is None else empty
                    used[f"TEXCOORD_{i}"] = empty
                elif i == 0:
                    # Desenin üstündeki yer (sprinkle): -9..9 arası, 0-1'e sığdırılır
                    used["TEXCOORD_0"] = self.pack(np.round((uv / 18 + 0.5) * 65535), "uint16", True)
                else:
                    used[f"TEXCOORD_{i}"] = self.pack(uv, "float32")
            short = "uint16" if count < 65536 else "uint32"
            primitives.append({"attributes": used, "indices": self.pack(part["faces"].reshape(-1, 1), short, target=34963),
                               "material": self.material(part["material"])})
        self.meshes.append({"name": name, "primitives": primitives})
        node = {"name": name, "mesh": len(self.meshes) - 1}
        if skinned:
            node["skin"] = 0
        if extras:
            node["extras"] = extras
        self.extra_nodes.append(node)

    def write(self, path, skinned=True):
        if not skinned:
            self.nodes, self.skin = [], None
        nodes = self.nodes + self.extra_nodes
        roots = ([0] if skinned else []) + list(range(len(self.nodes), len(nodes)))
        tree = {"asset": {"version": "2.0", "generator": "make_cat_costumes.py"}, "scene": 0, "scenes": [{"nodes": roots}],
                "nodes": nodes, "meshes": self.meshes, "materials": self.materials,
                "accessors": self.accessors, "bufferViews": self.views, "buffers": [{"byteLength": len(self.data)}]}
        if skinned:
            tree["skins"] = [self.skin]
        text = json.dumps(tree, separators=(",", ":")).encode()
        text += b" " * (-len(text) % 4)
        data = bytes(self.data) + b"\0" * (-len(self.data) % 4)
        with open(path, "wb") as out:
            out.write(struct.pack("<III", 0x46546C67, 2, 28 + len(text) + len(data)))
            out.write(struct.pack("<II", len(text), 0x4E4F534A) + text)
            out.write(struct.pack("<II", len(data), 0x004E4942) + data)


# --- Kostümün parçaları ---

def slim(field, low, high, voxel, count, hidden=None, detail=None, mirror=False, rounds=6):
    """formed gibi, ama üçgen sayısı istenene iner. mirror: sağ yarı sadeleştirilir, sol yarı onun aynasıdır."""
    verts, faces = cat.polygonize(field, low, high, voxel)
    if hidden is not None:
        seen = hidden(*verts.T) > 0
        verts, faces = cat.compact(verts, faces[seen[faces].any(axis=1)])
    if mirror:
        verts, faces = cat.trim(verts, faces, verts[:, 0])
    verts, faces = cat.thin(verts, faces, count // 2 if mirror else count, detail(verts) if detail else None)
    if mirror:
        middle = verts[:, 0] < voxel * 0.3
        verts[middle, 0] = 0.0
        left = np.cumsum(~middle) - 1 + len(verts)
        other = np.where(middle, np.arange(len(verts)), left)
        faces = np.concatenate([faces, other[faces][:, ::-1]])
        verts = np.concatenate([verts, verts[~middle] * (-1.0, 1.0, 1.0)])
        flat = (faces[:, 0] == faces[:, 1]) | (faces[:, 1] == faces[:, 2]) | (faces[:, 2] == faces[:, 0]) | (verts[faces][:, :, 0] == 0).all(axis=1)
        verts, faces = cat.compact(verts, faces[~flat])
    verts = cat.settle(field, verts, faces, rounds, np.where(cat.on_border(faces, len(verts)), 0.0, 0.4))
    return verts, faces, unit(gradient(field, verts, voxel * 0.4))


SHADOW = np.array((0.42, 0.52, 0.46))
"""Girintilerin gölgesi: renk kararırken biraz sıcak kalır."""


def calm(values, faces, rounds=6):
    """Köşelerdeki değeri komşularınınkiyle yumuşatır; seyrek örgüde gölgeler leke leke görünmez."""
    values = np.asarray(values, float).copy()
    a, b = np.concatenate([faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 0]]]).T
    count = np.maximum(np.bincount(a, minlength=len(values)) + np.bincount(b, minlength=len(values)), 1)
    for _ in range(rounds):
        around_ = np.bincount(a, values[b], len(values)) + np.bincount(b, values[a], len(values))
        values = 0.4 * values + 0.6 * around_ / count
    return values


def rich(color, more=1.62):
    """Oyunun ton eğrisi açık renkleri soldurur; süsler ekranda şeker gibi dursun diye boya baştan doygun yazılır."""
    color = np.asarray(color, float)
    middle = (color @ np.array((0.30, 0.55, 0.15)))[..., None]
    return np.clip((middle + (color - middle) * more) * 0.965, 0.0, 1.0)


class Wear:
    """Üretilen kostüm. Aynı malzemeli parçalar tek yüzeyde toplanır."""

    def __init__(self, bone="head", place=HERE):
        self.bone, self.place, self.parts, self.extras = bone, place, {}, {}

    def cloth(self, shape, material="dokuma_1", weights=None, place=None, chart=(0.0, 1.0, 0.0, 1.0), **more):
        """Kumaş. chart: (çevredeki yön iki sayı, boyunca metre, çevre yarıçapı)."""
        made = piece(shape, material, self.bone if weights is None else weights, place or self.place, chart, **more)
        self.parts.setdefault(material, []).append(made)
        return made

    def joined(self, material="dokuma_1"):
        """O malzemenin şimdiye kadarki parçaları tek parça olur; desen (sprinkle) dikişlerin üstünden kesilmeden geçer."""
        self.parts[material] = [gather(self.parts[material])]
        return self.parts[material][0]

    def keep(self, made):
        """Hazır üretilmiş parça."""
        self.parts.setdefault(made["material"], []).append(made)
        return made

    def paint(self, shape, color, weights=None, place=None, shade=None, glow=0.0, plush=None, sparkle=0.0, tint=None, material="boya"):
        """Boyalı süs. color palet adı ya da (renk, pürüz, metal); tint yerel köşelerden renk hesaplayan işlev."""
        made = piece(shape, material, self.bone if weights is None else weights, place or self.place)
        rgb, rough, metal = PALETTE[color][:3] if isinstance(color, str) else color
        count = len(made["verts"])
        colors = np.tile(np.asarray(rgb, float), (count, 1)) if tint is None else np.broadcast_to(tint(shape[0]), (count, 3)).astype(float)
        colors = rich(colors)
        if shade is not None:
            colors = colors * (1.0 - np.asarray(shade, float)[:, None] * SHADOW)
        # Zarda dördüncü sayı örtücülüktür; gözlük camının rengi malzemesindedir.
        fourth = PALETTE["zar"][3] if material == "zar" else rough
        made["paint"] = np.ones((count, 4)) if material.startswith("cam_") else np.concatenate([colors, np.full((count, 1), fourth)], axis=1)
        plush = (1.0 if rough > 0.9 else 0.0) if plush is None else plush
        made["touch"] = np.tile(np.array((metal, glow, plush, sparkle), float), (count, 1))
        self.parts.setdefault(material, []).append(made)
        return made

    def solid(self, field, low, high, voxel, count, color, hidden=None, place=None, weights=None, mirror=False, detail=None, shade=0.8, rounds=6, **more):
        """Uzaklık alanından boyalı süs; girintileri kendiliğinden gölgelenir."""
        shape = formed(field, low, high, voxel, count, hidden, detail, mirror, rounds)
        return self.paint(shape, color, weights, place, crowding(field, shape[0], shape[2]) * shade if shade else None, **more)

    def done(self, **extras):
        if "KOSTUM_DOKUM" in os.environ:
            # Üçgenler nereye gidiyor: her parçanın sayısı, büyükten küçüğe
            for name, parts in self.parts.items():
                print(f"URETILDI kostum_  {name}:", *sorted((len(part["faces"]) for part in parts), reverse=True))
        return {"parts": [gather(parts) for parts in self.parts.values()], **self.extras, **extras}


def gather(parts):
    made, start, faces = dict(parts[0]), 0, []
    for part in parts:
        faces.append(np.asarray(part["faces"]) + start)
        start += len(part["verts"])
    made["faces"] = np.concatenate(faces)
    for key in ("verts", "normals", "weights", "paint", "touch"):
        if key in made:
            made[key] = np.concatenate([part[key] for part in parts])
    if "uvs" in made:
        made["uvs"] = [np.concatenate([part["uvs"][i] for part in parts]) for i in range(len(made["uvs"]))]
    return made


def halve(made, marked):
    """İşaretli üçgenleri en uzun kenarından ikiye böler; o kenarın öbür yanındaki üçgen de bölünür, arada delik kalmaz."""
    faces, verts = [tuple(face) for face in made["faces"]], made["verts"]
    sides = {}
    for f, (a, b, c) in enumerate(faces):
        for i, j in ((a, b), (b, c), (c, a)):
            sides.setdefault((min(i, j), max(i, j)), []).append(f)
    busy, pairs, count = set(), [], len(verts)
    for f in np.flatnonzero(marked):
        if f in busy:
            continue
        face = faces[f]
        edge = max(((face[k], face[(k + 1) % 3]) for k in range(3)), key=lambda e: np.linalg.norm(verts[e[0]] - verts[e[1]]))
        edge = min(edge), max(edge)
        if busy.intersection(sides[edge]):
            continue
        for g in sides[edge]:
            busy.add(g)
            # Bölünen kenar başa gelir: (i, j, k) -> (i, orta, k), (orta, j, k)
            i, j, k = next(turn for turn in (faces[g], faces[g][1:] + faces[g][:1], faces[g][2:] + faces[g][:2]) if {turn[0], turn[1]} == set(edge))
            faces[g] = (i, count + len(pairs), k)
            faces.append((count + len(pairs), j, k))
        pairs.append(edge)
    ends = np.array(pairs)

    def longer(values):
        return np.concatenate([values, (values[ends[:, 0]] + values[ends[:, 1]]) / 2])
    made.update(faces=np.array(faces), verts=longer(verts), normals=unit(longer(made["normals"])), weights=longer(made["weights"]), uvs=[longer(pair) for pair in made["uvs"]])


def sprinkle(made, spacing, size, up=(0, 0.45, 1.0), lean=14, clear=None, hem=0.0010, seed=2):
    """Kumaşa kalp, yıldız, çekirdek serper; aralıkları eşittir, dikişte kesilmez, kenara değmezler.

    Her köşe en yakın desenin üstündeki yerini UV'sinde taşır (desenin yarıçapı 1, yukarısı +y; cloth.gdshader). İki desenin
    arasındaki köşeler bu yüzden iki kez yazılır. clear(noktalar): desenin uzak duracağı süslere uzaklık.
    """
    verts, faces, normals = made["verts"], made["faces"], made["normals"]
    dice = np.random.default_rng(seed)
    corners = verts[faces]
    area = np.linalg.norm(np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0]), axis=1)
    pick, share = dice.choice(len(faces), 9000, p=area / area.sum()), dice.dirichlet((1, 1, 1), 9000)

    def at(values):
        return np.einsum("ij,ij...->i...", share, values[faces[pick]])
    spots, outs = at(verts), unit(at(normals))
    # Kenara uzaklık; kumaşın iç yüzünde (gölgesi 1'den büyük) desen olmaz.
    room = np.where(at(made["uvs"][6][:, 0]) < 0.8, at(made["uvs"][3][:, 1]) - size - hem, -1.0)
    room = room if clear is None else np.minimum(room, clear(spots) - size)
    spots, outs = spots[room > 0], outs[room > 0]
    chosen, far = [int(spots[:, 1].argmax())], np.full(len(spots), np.inf)
    while True:
        far = np.minimum(far, np.linalg.norm(spots - spots[chosen[-1]], axis=1))
        if far.max() < spacing:
            break
        chosen.append(int(far.argmax()))
    for _ in range(14):
        # Her desen çevresindeki boşluğun ortasına kayar; komşusuna fazla sokulmaz.
        near = np.linalg.norm(spots[:, None] - spots[chosen][None], axis=2).argmin(axis=1)
        for i in range(len(chosen)):
            mine = np.flatnonzero(near == i)
            if len(mine):
                move = int(mine[np.linalg.norm(spots[mine] - spots[mine].mean(axis=0), axis=1).argmin()])
                if len(chosen) < 2 or np.linalg.norm(spots[chosen[:i] + chosen[i + 1:]] - spots[move], axis=1).min() > spacing * 0.86:
                    chosen[i] = move
    centers = spots[chosen]
    axes = np.stack([spun(facing(out, up), dice.uniform(-lean, lean)) for out in outs[chosen]])
    # Üçgen, kendisine en yakın desenindir; o yana bakmıyorsa (kumaşın öbür katı) hiçbirinin. İki desene değen üçgen bölünür.
    probe = np.array([(i, j, 5 - i - j) for i in range(6) for j in range(6 - i)]) / 5
    for step in range(9):
        corners = made["verts"][made["faces"]]
        flat = np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0])
        gaps = np.min([np.linalg.norm((share[:, None] * corners).sum(axis=1)[:, None] - centers[None], axis=2) for share in probe], axis=0)
        gaps = np.where(flat @ axes[:, :, 2].T > 0, gaps, np.inf)
        shared = (gaps < size * 1.03).sum(axis=1) > 1
        if step == 8 or not shared.any():
            break
        halve(made, shared)
    verts, faces = made["verts"], made["faces"]
    owner = np.where(np.isfinite(gaps.min(axis=1)), gaps.argmin(axis=1), len(centers))
    keys, place = np.unique(faces * (len(centers) + 1) + owner[:, None], return_inverse=True)
    old, who = np.divmod(keys, len(centers) + 1)
    here = np.minimum(who, len(centers) - 1)
    away = verts[old] - centers[here]
    on = np.einsum("ij,ijk->ik", away, axes[here][:, :, :2])
    # Eğri yüzeyde uzaklık korunur; desen yanlardan basılmaz.
    on *= np.clip(np.linalg.norm(away, axis=1) / np.maximum(np.linalg.norm(on, axis=1), 1e-9), 1.0, 1.6)[:, None] / size
    on[who == len(centers)] = 9.0
    for key in ("verts", "normals", "weights"):
        made[key] = made[key][old]
    made["uvs"] = [np.clip(on, -9, 9)] + [pair[old] for pair in made["uvs"][1:]]
    made["faces"] = place.reshape(-1, 3)


# --- Biçimler ---

def bead(center, radii, rows=5, columns=8, turn=None):
    """Az üçgenli elips top: kutuplarında tek köşe vardır."""
    v = np.linspace(0, math.pi, rows + 1)[1:-1]
    u = np.arange(columns) * 2 * math.pi / columns
    grid = np.stack([np.outer(np.sin(v), np.cos(u)), np.outer(np.sin(v), np.sin(u)), np.outer(np.cos(v), np.ones(columns))], axis=-1).reshape(-1, 3)
    points = np.concatenate([grid, [(0, 0, 1), (0, 0, -1)]])
    radii = np.broadcast_to(np.asarray(radii, float), 3)
    normals = unit(points / radii)
    points = points * radii
    if turn is not None:
        points, normals = points @ np.asarray(turn).T, normals @ np.asarray(turn).T
    faces, top, low = [], len(grid), len(grid) + 1
    for c in range(columns):
        d = (c + 1) % columns
        faces.append((top, c, d))
        faces.append((low, (rows - 2) * columns + d, (rows - 2) * columns + c))
        for r in range(rows - 2):
            a, b = r * columns + c, r * columns + d
            faces += [(a, a + columns, b + columns), (a, b + columns, b)]
    return points + np.asarray(center, float), np.array(faces), normals


def outward(verts, faces, center=None):
    """Üçgenlerin yönünü dışa çevirir."""
    center = verts.mean(axis=0) if center is None else center
    a, b, c = (verts[faces[:, i]] - center for i in range(3))
    return faces[:, ::-1] if np.einsum("ij,ij->", a, np.cross(b, c)) < 0 else faces


def ribbon(path, wide, thick, side, sides=10, power=2.0):
    """Yol boyunca uzanan yassı şerit: kulak, yaprak, bukle, kurdele. wide ve thick yarı ölçülerdir, side enin yönüdür."""
    path = np.asarray(path, float)
    count = len(path)
    wide, thick = np.broadcast_to(wide, count).astype(float), np.broadcast_to(thick, count).astype(float)
    ways = unit(np.gradient(path, axis=0))
    side = np.broadcast_to(np.asarray(side, float), (count, 3))
    side = unit(side - ways * np.einsum("ij,ij->i", side, ways)[:, None])
    face = np.cross(ways, side)
    outline = oval(1.0, 1.0, power, sides)
    rings = path[:, None] + outline[None, :, :1] * (side * wide[:, None])[:, None] + outline[None, :, 1:] * (face * thick[:, None])[:, None]
    verts = np.concatenate([rings.reshape(-1, 3), path[:1] - ways[:1] * thick[0] * 0.7, path[-1:] + ways[-1:] * thick[-1] * 0.7])
    faces, first, last = [], count * sides, count * sides + 1
    for i in range(count - 1):
        for s in range(sides):
            a, b = i * sides + s, i * sides + (s + 1) % sides
            faces += [(a, b, b + sides), (a, b + sides, a + sides)]
    for s in range(sides):
        t = (s + 1) % sides
        faces += [(first, t, s), (last, (count - 1) * sides + s, (count - 1) * sides + t)]
    faces = outward(verts, np.array(faces))
    return verts, faces, vertex_normals(verts, faces)


def caps(count, start=0.35, end=0.35):
    """İki ucu yuvarlanan şeridin en payları; start ve end ucun yolda tuttuğu paydır (0 küt)."""
    t = np.linspace(0, 1, count)
    made = np.ones(count)
    if start:
        made = np.minimum(made, np.sqrt(np.clip(1 - (1 - np.minimum(t / start, 1)) ** 2, 0.03, 1)))
    if end:
        made = np.minimum(made, np.sqrt(np.clip(1 - (1 - np.minimum((1 - t) / end, 1)) ** 2, 0.03, 1)))
    return made


def path_of(points, steps=4):
    return np.array(shapes.curve([tuple(map(float, point)) for point in points], steps))


def even(path, count):
    """Yolu eşit aralıklı noktalara böler."""
    path = np.asarray(path, float)
    far = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))])
    at = np.linspace(0, far[-1], count)
    return np.stack([np.interp(at, far, path[:, i]) for i in range(3)], axis=1)


def puffy(outline, high, low=0.0, rings=3, shrink=0.62, center=None):
    """Bir dış hattı yastık gibi şişirir: önü bombeli, arkası düz (low verilirse arkası da bombeli)."""
    outline = np.asarray(outline, float)[:, :2]
    if signed(outline) < 0:
        outline = outline[::-1]
    center = np.asarray(outline.mean(axis=0) if center is None else center, float)
    count, verts, faces = len(outline), [], []
    levels = [(math.pi / 2 * k / rings, high) for k in range(rings + 1)]
    if low:
        levels = [(math.pi / 2 * k / 2, -low) for k in (2, 1)] + levels
    for a, tall in levels:
        share = 1 - shrink * (1 - math.cos(a))
        verts.append(np.column_stack([center + (outline - center) * share, np.full(count, tall * math.sin(a))]))
    verts = np.concatenate(verts + [[(*center, high * 1.03), (*center, -low)]])
    for r in range(len(levels) - 1):
        for s in range(count):
            a, b = r * count + s, r * count + (s + 1) % count
            faces += [(a, b, b + count), (a, b + count, a + count)]
    top, end = (len(levels) - 1) * count, len(levels) * count
    for s in range(count):
        t = (s + 1) % count
        faces += [(end, top + s, top + t), (end + 1, t, s)]
    faces = np.array(faces)
    return verts, faces, vertex_normals(verts, faces)


def signed(outline):
    x, y = outline[:, 0], outline[:, 1]
    return float((x * np.roll(y, -1) - np.roll(x, -1) * y).sum())


def laid(field, place, shape, reach=0.03):
    """Süsü yüzeyin üstüne yatırır: yerel (x, y) yüzeyde yürür, z yüzeyden dışa uzaklık olur. Döner: kedi eksenlerinde biçim."""
    verts, faces = shape[0], shape[1]
    way = place.axes[:, 2]
    points = place.at + verts[:, :1] * place.axes[:, 0] + verts[:, 1:2] * place.axes[:, 1] + way * reach
    for _ in range(80):
        points = points - way * np.clip(field(*points.T), -0.004, 0.004)[:, None] * 0.7
    normal = unit(gradient(field, points))
    points = points + normal * verts[:, 2:]
    return points, faces, vertex_normals(points, faces)


def facing(out, up=(0, 0, 1)):
    """Dışa bakan yönden süsün eksenleri (sağ, yukarı, dışa)."""
    out = unit(out)
    up = np.asarray(up, float)
    up = unit(up - out * (up @ out))
    return np.stack([np.cross(up, out), up, out], axis=1)


def spun(axes, degrees):
    """Eksenleri dışa bakan yön çevresinde döndürür."""
    a = math.radians(degrees)
    c, s = math.cos(a), math.sin(a)
    return axes @ np.array(((c, -s, 0), (s, c, 0), (0, 0, 1)))


def hit(field, center, way, far=0.09):
    """center'dan way yönündeki yüzey noktası (dışarıdan içeri yürür)."""
    way = unit(way)
    for _ in range(120):
        far -= np.clip(field(*(np.asarray(center) + way * far)), -0.004, 0.004) * 0.7
    return np.asarray(center) + way * far


def spot(field, center, way, spin=0.0, up=(0, 0, 1), lift=0.0):
    """Yüzeyin üstünde süs yeri: way yönündeki nokta, dışa bakan eksenleriyle."""
    point = hit(field, center, way)
    out = unit(gradient(field, point[None]))[0]
    return Place(point + out * lift, spun(facing(out, up), spin))


def around(place, solid, height, count=56, low=0.030, high=0.090, smooth=40):
    """place düzleminin height yüksekliğinde, solid'in en dışını saran kapalı yol: (noktalar, dışa yönler, açılar)."""
    angles = np.arange(count) * 2 * math.pi / count
    ways = np.stack([np.sin(angles), np.cos(angles), 0 * angles], axis=1)
    reach = np.linspace(high, low, 300)
    far = np.zeros(count)
    for level in (height - 0.005, height, height + 0.005):
        x, y, z = np.moveaxis(place.out(ways[:, None] * reach[None, :, None] + (0, 0, level)), 2, 0)
        far = np.maximum(far, reach[(solid(x, y, z) < 0).argmax(axis=1)])
    for _ in range(smooth):
        far = np.maximum(far, (np.roll(far, 1) + far + np.roll(far, -1)) / 3)
    return place.out(ways * far[:, None] + (0, 0, height)), place.way(ways), angles


def fluff(path, radius, count, seed=1, closed=True, jitter=0.12, bumps=None):
    """Yol boyunca dizilen yumuşak topaklar: pelüş kenar, bulut."""
    rng = np.random.default_rng(seed)
    path = np.asarray(path, float)
    ring = even(np.concatenate([path, path[:1]]) if closed else path, count + 1)[:count] if closed else even(path, count)
    made = Shape()
    for i, point in enumerate(ring):
        size = (radius if np.isscalar(radius) else radius[i % len(radius)]) * rng.uniform(1 - jitter, 1 + jitter)
        made.add(Ellipsoid(point + rng.normal(size=3) * size * 0.06, (size, size, size)), radius * 0.35 if np.isscalar(radius) else size * 0.35)
    return made


def bounds(points, pad):
    points = np.asarray(points, float)
    return points.min(axis=0) - pad, points.max(axis=0) + pad


def tufted(radius, tufts=70, rows=16, seed=3, deep=0.16):
    """Az üçgenli yün ponpon: (köşeler, üçgenler, normaller), çukurların gölgesi."""
    rng = np.random.default_rng(seed)
    ways = unit(rng.normal(size=(tufts, 3)))
    for _ in range(14):
        push = ways[:, None] - ways[None]
        ways = unit(ways + 0.02 * (push / (np.linalg.norm(push, axis=2, keepdims=True) ** 3 + 0.02)).sum(axis=1))
    verts, faces, _ = bead((0, 0, 0), 1.0, rows, rows * 2)
    near = np.sort(np.arccos(np.clip(verts @ ways.T, -1, 1)), axis=1)[:, 0]
    lump = np.sqrt(np.clip(1.0 - (near / (1.75 / math.sqrt(tufts))) ** 2, 0, 1))
    verts = verts * (radius * (1.0 - deep + deep * lump))[:, None]
    return (verts, faces, unit(vertex_normals(verts, faces) + 0.35 * unit(verts))), 1.0 - lump


# --- Hazır süsler ---

def pom(wear, place, radius, color="pelus_beyaz", weights=None, rows=12, tufts=46, seed=3):
    shape, hollow = tufted(radius, tufts, rows, seed)
    wear.paint(shape, (PALETTE[color][0], 1.0, 0.0), weights, place, hollow * 0.55, plush=1.0)


def bell(wear, place, size, weights=None, color="altin_tatli"):
    """Çıngırak: yerel +y yukarı, ağzı aşağıda."""
    wear.paint(bead((0, 0, 0), size, 8, 14, make_turn(90)), color, weights, place)
    turn = np.arange(18) * 2 * math.pi / 18
    ring = np.stack([size * 1.01 * np.cos(turn), 0 * turn, size * 1.01 * np.sin(turn)], axis=1)
    shape = hoop(ring, np.stack([np.cos(turn), 0 * turn, np.sin(turn)], axis=1), oval(size * 0.10, size * 0.13, 2, 5))
    wear.paint(shape, color, weights, place)
    wear.paint(ribbon([(-size * 0.62, -size * 0.62, size * 0.40), (0, -size * 0.80, size * 0.62), (size * 0.62, -size * 0.62, size * 0.40)], size * 0.09, size * 0.10, (0, 1, 1), 6),
               "goz_siyah", weights, place)
    wear.paint(bead((0, -size * 0.34, size * 0.93), (size * 0.17, size * 0.17, size * 0.10), 4, 8), "goz_siyah", weights, place)
    wear.paint(hoop(np.stack([size * 0.24 * np.cos(turn[::2]), size * 1.14 + size * 0.24 * np.sin(turn[::2]), 0 * turn[::2]], axis=1),
                    np.stack([np.cos(turn[::2]), np.sin(turn[::2]), 0 * turn[::2]], axis=1), oval(size * 0.08, size * 0.08, 2, 5)), color, weights, place)


def star_line(size, sharp=0.56, steps=3):
    import kawaii
    return np.array(kawaii.yildiz_cizgisi(size * 2, sharp, adim=steps))


def heart_line(size, count=30):
    import kawaii
    return np.array(kawaii.kalp_cizgisi(size * 2, count))


def flower_line(size, petals=5, count=40):
    import kawaii
    return np.array(kawaii.cicek_cizgisi(size * 2, petals, count))


def cloud_line(wide, tall, count=44):
    import kawaii
    return np.array(kawaii.bulut_cizgisi(wide, tall, count))


def flower(wear, place, size, color, heart="limonata", petals=5, weights=None, high=0.30, count=None):
    """Tombul çiçek: tek parça yapraklar, ortasında göbek."""
    wear.paint(puffy(flower_line(size, petals, count or petals * 7), size * high, size * 0.12, 2, 0.75), color, weights, place,
               tint=lambda v: fade(v, size, PALETTE[color][0]))
    wear.paint(bead((0, 0, size * high * 0.86), (size * 0.30, size * 0.30, size * 0.17), 4, 9), heart, weights, place)


def fade(verts, size, color, deep=0.16):
    """Yaprağın ortası biraz koyudur."""
    near = smoothstep(0.75, 0.15, np.hypot(verts[:, 0], verts[:, 1]) / size)[:, None]
    return np.asarray(color) * (1 - near * deep * np.array((0.4, 1.0, 0.8)))


def leaf(wear, start, way, up, size, color="yaprak_acik", weights=None, place=None, bend=0.35, wide=0.42):
    """Başlangıcı ve yönü verilen tombul yaprak; ucu aşağı kıvrılır."""
    t = np.linspace(0, 1, 6)[:, None]
    way, up = unit(way), unit(up)
    path = np.asarray(start) + way * size * t + up * size * (0.25 * t - (0.25 + bend) * t * t)
    widths = size * wide * np.sin(math.pi * np.clip(t[:, 0] * 0.94 + 0.06, 0, 1) ** 0.80)
    wear.paint(ribbon(path, np.maximum(widths, size * 0.03), size * 0.07, np.cross(way, up), 6), color, weights, place)


def loop_bow(wear, place, wide, color=None, weights=None, material=None, tails=0.0, knot=None, tall=0.62, deep=0.30, chart=None, tilt=0.0, count=800):
    """Dolgun fiyonk: iki ilmek, ortada büzgü ve düğüm; tails verilirse iki kurdele ucu sarkar.

    wide bir kanadın boyu. color boyalı, material kumaş fiyonk demektir.
    """
    def field(x, y, z):
        a = np.abs(x) / wide
        # İlmeğin boyu düğümden dışa açılır, ucunda yuvarlanır.
        end = np.sqrt(np.clip(1.0 - np.maximum(a - 0.60, 0) ** 2 / 0.162, 0.0, 1))
        size = tall * wide * (0.26 + 0.74 * smoothstep(0.05, 0.62, a)) * end
        thick = deep * wide * (0.42 + 0.58 * smoothstep(0.03, 0.50, a)) * end
        y = y - tilt * np.abs(x)
        r = np.sqrt(y ** 2 / np.maximum(size, 1e-5) ** 2 + z ** 2 / np.maximum(thick, 1e-5) ** 2)
        body = np.maximum((r - 1.0) * np.minimum(size, thick) * 0.62, (a - 0.995) * wide * 0.5)
        # Düğümden açılan üç kıvrım
        for turn in (-0.5, 0.0, 0.5):
            line = np.abs(y - turn * size * 0.95)
            body = body + wide * 0.020 * np.exp(-(line / (wide * 0.035)) ** 2) * smoothstep(0.62, 0.22, a)
        return body
    pad = wide * 1.04
    shape = formed(field, (-pad, -pad * 0.9, -wide * 0.42), (pad, pad * 0.9, wide * 0.42), wide / 36, count, mirror=not tilt)
    shade = crowding(field, shape[0], shape[2]) * 0.5 + 0.55 * smoothstep(0.30, 0.10, np.abs(shape[0][:, 0]) / wide)
    pieces = [(shape, np.clip(shade, 0, 1))]
    if tails:
        for side in (-1, 1):
            path = path_of([(side * wide * 0.06, -wide * 0.06, wide * 0.02), (side * wide * 0.22, -tails * 0.45, wide * 0.10), (side * wide * 0.42, -tails, wide * 0.04)], 5)
            pieces.append((notched(path, wide * 0.15, wide * 0.27, wide * 0.035), None))
    middle = bead((0, 0, wide * 0.05), (wide * 0.165, wide * 0.205, wide * deep * 0.92), 7, 12)
    for shape, shade in pieces:
        if material:
            x, y, z = shape[0].T
            wear.cloth(shape, material, weights, place, (x, 1.0, y, 1.0) if chart is None else chart, shade=shade)
        else:
            wear.paint(shape, color, weights, place, shade)
    if material:
        wear.cloth(middle, material, weights, place, (middle[0][:, 0], 1.0, middle[0][:, 1], 1.0))
    else:
        wear.paint(middle, knot or color, weights, place)


def notched(path, start, end, thick, sides=8):
    """Ucu V kesik kurdele."""
    path = even(path, 9)
    ways = unit(np.gradient(path, axis=0))
    wide = np.linspace(start, end, len(path))
    side = unit(np.cross(ways, (0, 0, 1.0)))
    # Kesit beş noktayla yazılır; ortası uçta içeri çekilir.
    across = np.array((-1.0, -0.5, 0.0, 0.5, 1.0))
    rows = []
    for face in (1, -1):
        for i, point in enumerate(path):
            cut = np.zeros(5) if i < len(path) - 1 else np.array((0.0, -0.32, -0.75, -0.32, 0.0)) * end
            rows.append(point + across[:, None] * side[i] * wide[i] + cut[:, None] * ways[i] + (0, 0, face * thick * 0.5) * np.ones((5, 1)))
    verts, faces, count = np.concatenate(rows), [], len(path)
    for face in (0, 1):
        for i in range(count - 1):
            for s in range(4):
                a = (face * count + i) * 5 + s
                quad = [(a, a + 1, a + 6), (a, a + 6, a + 5)]
                faces += quad if face == 0 else [q[::-1] for q in quad]
    rim = [i * 5 for i in range(count)] + [(count - 1) * 5 + s for s in range(1, 5)] + [i * 5 + 4 for i in range(count - 2, -1, -1)] + [3, 2, 1]
    for a, b in zip(rim, rim[1:] + rim[:1]):
        c, d = a + count * 5, b + count * 5
        faces += [(a, b, d), (a, d, c)]
    faces = np.array(faces)
    a, b, c = (verts[faces[:, i]] for i in range(3))
    if (np.cross(b - a, c - a)[: (count - 1) * 8, 2]).sum() < 0:
        faces = faces[:, ::-1]
    # Kenarlar keskin kalsın diye her yüz kendi köşeleriyle yazılır; yan yüzler de öyle.
    flat = (count - 1) * 8
    used = np.concatenate([faces[:flat], faces[flat:flat * 2]])
    extra, edge = np.unique(faces[flat * 2:], return_inverse=True)
    total = np.concatenate([verts, verts[extra]])
    faces = np.concatenate([used, edge.reshape(-1, 3) + len(verts)])
    return total, faces, vertex_normals(total, faces)


def smile(wear, field, center, size, weights=None, blush=True, mood="w", tone="goz_siyah", seat=HERE):
    """Küçük yüz: center, yüzün ortasındaki süs yeri (Place), size gözler arasının yarısı. seat: field'in yerel eksenleri."""
    def put(shape, color, **more):
        wear.paint(laid(field, center, shape), color, weights, seat, **more)
    big = size * 0.30
    for side in (-1, 1):
        put(bead((side * size, 0, 0.0), (big, big * 1.18, big * 0.55), 5, 10), tone)
        put(bead((side * size - big * 0.28, big * 0.42, big * 0.42), (big * 0.34, big * 0.34, big * 0.20), 4, 7), "sut", glow=0.35)
        if blush:
            put(bead((side * size * 1.62, -size * 0.42, 0.0), (big * 0.92, big * 0.58, big * 0.18), 4, 10), "yanak")
    t = np.linspace(-1, 1, 9)
    if mood == "w":
        line = np.stack([t * size * 0.42, -size * 0.40 - size * 0.17 * np.abs(np.sin(t * math.pi)), np.full(9, big * 0.10)], axis=1)
    else:
        line = np.stack([t * size * 0.38, -size * 0.34 - size * 0.24 * (1 - t * t), np.full(9, big * 0.10)], axis=1)
    put(ribbon(line, big * 0.17, big * 0.20, (0, 1, 0), 5), tone)


def feathers(wear, place, size, side, rows, color="sut", weights=None, thick=0.10):
    """Tombul tüylerden kanat: kökü yerel başlangıçta, side yönüne açılır, yüzü yerel z'ye bakar.

    rows: her sıra (tüy sayısı, ilk açı, son açı, boy, en, renk); açılar yatayın üstüne doğru derecedir.
    """
    for layer, (count, first, last, long, wide, *paint) in enumerate(rows):
        for i in range(count):
            share = i / max(count - 1, 1)
            a = math.radians(first + (last - first) * share)
            reach = size * long * (1.0 - 0.34 * share ** 1.3)
            t = np.linspace(0, 1, 9)
            t = 1.0 - (1.0 - t) ** 1.5
            # Tüyün ucu aşağı kıvrılır.
            line = np.stack([side * (math.cos(a) * reach * t), math.sin(a) * reach * t - reach * 0.20 * t * t, np.full(9, size * thick * (0.9 * layer - 0.10 * i)) + size * 0.05 * np.sin(math.pi * t)], axis=1)
            shape = np.sqrt(np.clip(1 - (np.maximum(t - 0.60, 0) / 0.405) ** 2, 0.004, 1)) * mix(0.42, 1.0, smoothstep(0, 0.55, t))
            wear.paint(ribbon(line, size * wide * shape, size * thick * (0.35 + 0.65 * shape), (0, 1, 0), 8), paint[0] if paint else color, weights, place)


def strawberry(wear, place, size, weights=None, seeds=9, leaves=5, color="cilek", stem=True, count=300):
    """Çilek: yerel +y sapa doğru, z dışa. Döner: yerel eksenlerde uzaklık alanı."""
    def berry(x, y, z):
        t = np.clip((y / size + 1.0) / 1.9, 0, 1)
        r = np.hypot(x, z)
        wide = size * 0.84 * np.sqrt(np.clip(1 - (1 - np.clip(t / 0.62, 0, 1)) ** 1.9, 0, 1)) * np.where(t > 0.62, np.sqrt(np.clip(1 - ((t - 0.62) / 0.40) ** 2, 0, 1)), 1.0)
        return smax((r - wide) * 0.72, np.abs(y + size * 0.05) - size * 0.95, size * 0.2)
    wear.solid(berry, (-size, -size * 1.1, -size), (size, size * 1.05, size), size / 13, count, color, place=place, weights=weights, shade=0.0)
    for i in range(seeds):
        a, y = i * 2.4, size * (0.52 - 1.15 * (i + 0.5) / seeds)
        way = np.array((math.sin(a), 0, math.cos(a)))
        point = hit(berry, (0, y, 0), way, size * 1.4)
        wear.paint(bead((0, 0, 0), (size * 0.055, size * 0.090, size * 0.035), 3, 5), "limonata", weights, Place(place.out(point), place.axes @ facing(unit(gradient(berry, point[None]))[0], (0, 1, 0))))
    for i in range(leaves):
        a = i * 2 * math.pi / leaves + 0.3
        leaf(wear, (0, size * 0.80, 0), (math.sin(a), 0.10, math.cos(a)), (0, 1, 0), size * 0.80, "yaprak", weights, place, 0.42, 0.34)
    if stem:
        wear.paint(ribbon(path_of([(0, size * 0.78, 0), (size * 0.05, size * 1.10, 0), (size * 0.18, size * 1.34, 0)], 3), size * 0.085, size * 0.085, (0, 0, 1), 6), "yaprak", weights, place)
    return berry


# --- Tüyü bastıran yerler ---

def press(at, way, half, reach=0.075, fur=0.0):
    """Kemerin, bandın, çorabın altındaki tüy: at'tan geçen way yönündeki dilim. reach dilimin yarıçapı, fur kalan kıl boyu."""
    return gl(at).tolist() + gl(unit(way)).tolist() + [half, reach, fur]
