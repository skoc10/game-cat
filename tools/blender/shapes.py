"""Eşya betiklerinin ortak araçları: yuvarlak biçimler, malzemeler, kırma ve GLB yazma."""

import functools
import math
import random

import bmesh
import bpy
from mathutils import Matrix, Vector

# Oyunun ortak paleti: ad -> (sRGB renk, pürüzlülük, metal, saydamlık)
PALETTE = {
    "krem": ((1.00, 0.95, 0.86), 0.35, 0.0, 1.0),
    "mavi": ((0.58, 0.74, 0.95), 0.35, 0.0, 1.0),
    "turkuaz": ((0.50, 0.82, 0.83), 0.30, 0.0, 1.0),
    "hardal": ((0.99, 0.83, 0.48), 0.35, 0.0, 1.0),
    "kiremit": ((0.97, 0.70, 0.60), 0.80, 0.0, 1.0),
    "gul": ((0.93, 0.53, 0.66), 0.90, 0.0, 1.0),
    "renkli": ((0.95, 0.56, 0.64), 0.35, 0.0, 1.0),  # rengi oyunda eşya başına değişir
    "renkli_mat": ((0.95, 0.56, 0.64), 0.95, 0.0, 1.0),  # aynısının kumaşı
    "kirik": ((0.98, 0.94, 0.91), 0.90, 0.0, 1.0),
    "yaprak": ((0.44, 0.70, 0.46), 0.55, 0.0, 1.0),
    "yaprak_acik": ((0.66, 0.85, 0.52), 0.55, 0.0, 1.0),
    "toprak": ((0.45, 0.31, 0.28), 1.0, 0.0, 1.0),
    "kagit": ((1.00, 0.96, 0.89), 0.95, 0.0, 1.0),
    "karton": ((0.88, 0.70, 0.52), 0.95, 0.0, 1.0),
    "bant": ((0.99, 0.75, 0.82), 0.40, 0.0, 1.0),
    "mantar": ((0.91, 0.74, 0.57), 0.95, 0.0, 1.0),
    "metal": ((0.78, 0.78, 0.76), 0.32, 1.0, 1.0),
    "pirinc": ((0.96, 0.74, 0.58), 0.32, 0.9, 1.0),
    "kece": ((0.80, 0.86, 0.30), 1.0, 0.0, 1.0),
    "elma": ((0.93, 0.34, 0.40), 0.28, 0.0, 1.0),
    "sap": ((0.55, 0.38, 0.30), 0.90, 0.0, 1.0),
    "gok": ((0.68, 0.87, 0.98), 0.50, 0.0, 1.0),
    "cam_seffaf": ((0.86, 0.95, 0.99), 0.05, 0.0, 0.30),
    "cam_yesil": ((0.20, 0.42, 0.26), 0.08, 0.0, 0.70),
    "ahsap_koyu": ((0.80, 0.58, 0.46), 0.55, 0.0, 1.0),
    "ahsap_acik": ((0.96, 0.84, 0.70), 0.55, 0.0, 1.0),
    "boya_yesil": ((0.74, 0.92, 0.83), 0.50, 0.0, 1.0),
    "boya_krem": ((1.00, 0.96, 0.90), 0.50, 0.0, 1.0),
    "hali_koyu": ((0.95, 0.66, 0.76), 1.0, 0.0, 1.0),
    "hali_acik": ((1.00, 0.95, 0.90), 1.0, 0.0, 1.0),
    "hali_mavi": ((0.74, 0.86, 0.97), 1.0, 0.0, 1.0),
    "beyaz": ((1.00, 0.98, 0.97), 0.40, 0.0, 1.0),
    "siyah": ((0.24, 0.17, 0.21), 0.45, 0.0, 1.0),
    "emaye": ((1.00, 0.97, 0.96), 0.18, 0.0, 1.0),
    "nane": ((0.70, 0.92, 0.82), 0.25, 0.0, 1.0),
    "pembe": ((0.99, 0.74, 0.82), 0.35, 0.0, 1.0),
    "lila": ((0.82, 0.74, 0.96), 0.55, 0.0, 1.0),
    "turuncu": ((1.00, 0.70, 0.42), 0.45, 0.0, 1.0),
    "ordek": ((1.00, 0.86, 0.38), 0.35, 0.0, 1.0),
    "demir": ((0.42, 0.35, 0.44), 0.50, 0.6, 1.0),
    "krom": ((0.86, 0.87, 0.88), 0.14, 1.0, 1.0),
    "ayna": ((0.92, 0.94, 0.95), 0.02, 1.0, 1.0),
    "ahsap_orta": ((0.90, 0.71, 0.56), 0.55, 0.0, 1.0),
    "boya_mavi": ((0.71, 0.86, 0.97), 0.50, 0.0, 1.0),
    "boya_beyaz": ((1.00, 0.98, 0.96), 0.45, 0.0, 1.0),
    "hasir": ((0.96, 0.83, 0.62), 0.90, 0.0, 1.0),
    "hasir_koyu": ((0.88, 0.70, 0.50), 0.90, 0.0, 1.0),
    "deri": ((0.86, 0.62, 0.52), 0.55, 0.0, 1.0),
    "cuval": ((0.98, 0.92, 0.82), 1.0, 0.0, 1.0),
    "kumas": ((1.00, 0.96, 0.93), 0.95, 0.0, 1.0),
    "abajur": ((1.00, 0.90, 0.84), 0.90, 0.0, 1.0),
    "ekmek": ((0.76, 0.47, 0.22), 0.85, 0.0, 1.0),
    "hamur": ((0.95, 0.82, 0.58), 0.90, 0.0, 1.0),
    "kruvasan": ((0.84, 0.55, 0.24), 0.60, 0.0, 1.0),
    "cikolata": ((0.52, 0.33, 0.27), 0.50, 0.0, 1.0),
    "krema": ((0.98, 0.94, 0.88), 0.60, 0.0, 1.0),
    "peynir": ((0.97, 0.78, 0.33), 0.55, 0.0, 1.0),
    "peynir_koyu": ((0.86, 0.62, 0.20), 0.60, 0.0, 1.0),
    "muz": ((0.96, 0.80, 0.26), 0.50, 0.0, 1.0),
    "domates": ((0.95, 0.38, 0.34), 0.25, 0.0, 1.0),
    "yumurta": ((0.93, 0.80, 0.67), 0.60, 0.0, 1.0),
    "ayi": ((0.90, 0.72, 0.56), 1.0, 0.0, 1.0),
    "kaktus": ((0.58, 0.80, 0.60), 0.70, 0.0, 1.0),
    "cam_pembe": ((0.93, 0.62, 0.70), 0.06, 0.0, 0.55),
    "cam_koyu": ((0.20, 0.26, 0.30), 0.06, 0.0, 0.75),
    "su": ((0.55, 0.82, 0.90), 0.04, 0.0, 0.32),
    "kor": ((1.00, 0.45, 0.14), 0.80, 0.0, 1.0),
    "isik": ((1.00, 0.90, 0.68), 0.80, 0.0, 1.0),
    # Kawaii sürümün şeker renkleri
    "seker": ((0.98, 0.58, 0.72), 0.35, 0.0, 1.0),
    "pudra": ((1.00, 0.84, 0.89), 0.45, 0.0, 1.0),
    "cilek": ((0.95, 0.38, 0.47), 0.32, 0.0, 1.0),
    "seftali": ((1.00, 0.80, 0.68), 0.45, 0.0, 1.0),
    "limonata": ((1.00, 0.92, 0.62), 0.40, 0.0, 1.0),
    "fistik": ((0.80, 0.93, 0.70), 0.45, 0.0, 1.0),
    "bebek_mavi": ((0.76, 0.89, 0.99), 0.40, 0.0, 1.0),
    "lavanta": ((0.72, 0.62, 0.92), 0.45, 0.0, 1.0),
    "vanilya": ((1.00, 0.95, 0.84), 0.45, 0.0, 1.0),
    "sut": ((1.00, 0.985, 0.975), 0.35, 0.0, 1.0),
    "kakao": ((0.66, 0.46, 0.38), 0.60, 0.0, 1.0),
    "sisal": ((0.95, 0.85, 0.68), 1.0, 0.0, 1.0),
    "sisal_koyu": ((0.87, 0.73, 0.54), 1.0, 0.0, 1.0),
    "yanak": ((1.00, 0.62, 0.68), 0.80, 0.0, 1.0),
    "goz_siyah": ((0.17, 0.10, 0.14), 0.12, 0.0, 1.0),
    "neon_pembe": ((1.00, 0.45, 0.70), 0.60, 0.0, 1.0),
    "neon_mavi": ((0.45, 0.80, 1.00), 0.60, 0.0, 1.0),
    "neon_sari": ((1.00, 0.88, 0.45), 0.60, 0.0, 1.0),
    # Peluş ve kumaş: aynı renklerin mat hâli
    "pelus_pembe": ((1.00, 0.76, 0.84), 1.0, 0.0, 1.0),
    "pelus_beyaz": ((1.00, 0.97, 0.95), 1.0, 0.0, 1.0),
    "pelus_mavi": ((0.72, 0.86, 0.98), 1.0, 0.0, 1.0),
    "pelus_lila": ((0.82, 0.74, 0.96), 1.0, 0.0, 1.0),
    "pelus_nane": ((0.74, 0.93, 0.84), 1.0, 0.0, 1.0),
    "pelus_sari": ((1.00, 0.89, 0.58), 1.0, 0.0, 1.0),
    "pelus_kahve": ((0.80, 0.60, 0.48), 1.0, 0.0, 1.0),
}

# Kendi ışığını yayan malzemeler: ad -> güç
GLOWING = {"kor": 3.0, "isik": 1.6, "neon_pembe": 2.2, "neon_mavi": 2.0, "neon_sari": 2.0}


def linear(color):
    """sRGB renkleri Blender'ın beklediği doğrusal değerlere çevirir."""
    return [((c + 0.055) / 1.055) ** 2.4 if c > 0.04045 else c / 12.92 for c in color] + [1.0]


def material(name):
    found = bpy.data.materials.get(name)
    if found:
        return found
    color, roughness, metallic, alpha = PALETTE[name]
    made = bpy.data.materials.new(name)
    if made.node_tree is None:
        made.use_nodes = True
    shader = next(node for node in made.node_tree.nodes if node.type == "BSDF_PRINCIPLED")
    shader.inputs["Base Color"].default_value = linear(color)
    shader.inputs["Roughness"].default_value = roughness
    shader.inputs["Metallic"].default_value = metallic
    shader.inputs["Alpha"].default_value = alpha
    if name in GLOWING:
        shader.inputs["Emission Color"].default_value = linear(color)
        shader.inputs["Emission Strength"].default_value = GLOWING[name]
    return made


def apart(build):
    """Parçayı boş bir ağda kurar, sonra modele ekler. bmesh işlemleri her çağrıda bütün ağı tarar;
    doğrudan modelin üstünde çalışsalar yüzlerce parçalı bir modelin üretimi dakikalar tutar."""
    @functools.wraps(build)
    def run(self, *args, **kwargs):
        whole, part = self.bm, bmesh.new()
        self.bm = part
        try:
            build(self, *args, **kwargs)
            made = {vert: whole.verts.new(vert.co) for vert in part.verts}
            for face in part.faces:
                copy = whole.faces.new([made[vert] for vert in face.verts])
                copy.material_index, copy.smooth = face.material_index, face.smooth
                copy.normal_update()
        finally:
            self.bm = whole
            part.free()
    return run


class Model:
    """Birkaç parçadan oluşan tek bir eşya. Her parça kendi malzemesiyle eklenir."""

    def __init__(self, name):
        self.name = name
        self.bm = bmesh.new()
        self.materials = []
        self.hulls = []
        self.props = {}

    def slot(self, name):
        if name not in self.materials:
            self.materials.append(name)
        return self.materials.index(name)

    def _paint(self, faces, paint):
        """paint bir malzeme adı ya da (yüz merkezi, yüz normali) -> malzeme adı işlevidir."""
        for face in faces:
            name = paint(face.calc_center_median(), face.normal) if callable(paint) else paint
            face.material_index = self.slot(name)
            face.smooth = True

    def _finish(self, faces, paint, matrix):
        verts = {vert for face in faces for vert in face.verts}
        if matrix is not None:
            bmesh.ops.transform(self.bm, matrix=matrix, verts=list(verts))
        bmesh.ops.recalc_face_normals(self.bm, faces=faces)
        self._paint(faces, paint)

    @apart
    def lathe(self, outline, paint, segments=40, matrix=None):
        """(yarıçap, yükseklik[, köşe yuvarlaklığı]) noktalarını dikey eksende çevirir."""
        rings = []
        for r, z in rounded(outline):
            if r < 1e-5:
                rings.append([self.bm.verts.new((0, 0, z))])
            else:
                rings.append([self.bm.verts.new((r * math.cos(a), r * math.sin(a), z))
                              for a in (2 * math.pi * s / segments for s in range(segments))])
        self._finish(self._stitch(rings, segments), paint, matrix)

    def _stitch(self, rings, segments):
        """Üst üste duran halkaların arasını yüzle doldurur; tek noktalık halka uçtur."""
        faces = []
        for low, high in zip(rings, rings[1:]):
            for s in range(segments):
                corners = [low[s % len(low)], low[(s + 1) % len(low)], high[(s + 1) % len(high)], high[s % len(high)]]
                corners = list(dict.fromkeys(corners))
                if len(corners) > 2:
                    faces.append(self.bm.faces.new(corners))
        return faces

    @apart
    def loft(self, rings, paint, power=2.0, segments=40, matrix=None):
        """Oval kesitleri üst üste dizer: (yarı en, yarı boy, yükseklik[, x, y]). power büyüdükçe kesit kutuya yaklaşır."""
        made = []
        for a, b, z, *shift in rings:
            x, y = shift or (0.0, 0.0)
            if a < 1e-5:
                made.append([self.bm.verts.new((x, y, z))])
                continue
            ring = []
            for s in range(segments):
                c, d = math.cos(2 * math.pi * s / segments), math.sin(2 * math.pi * s / segments)
                size = (abs(c) ** power + abs(d) ** power) ** (-1 / power)
                ring.append(self.bm.verts.new((x + a * c * size, y + b * d * size, z)))
            made.append(ring)
        faces = self._stitch(made, segments)
        faces += [self.bm.faces.new(ring) for ring in (made[0], made[-1]) if len(ring) > 2]
        self._finish(faces, paint, matrix)

    def puff(self, size, center, paint, square=0.35, segments=28, matrix=None):
        """Şişkin kutu (yastık, ekmek, sabun). square 0'a yaklaştıkça kutuya, 1'e yaklaştıkça küreye benzer; (dikey, yatay) verilebilir."""
        tall, flat = square if isinstance(square, tuple) else (square, square)
        rings, rows = [], segments // 2
        for i in range(rows + 1):
            v = math.pi * (i / rows - 0.5)
            z = math.copysign(abs(math.sin(v)) ** tall, v)
            wide = abs(math.cos(v)) ** tall if 0 < i < rows else 0.0
            rings.append((size[0] / 2 * wide, size[1] / 2 * wide, size[2] / 2 * z))
        move = Matrix.Translation(center)
        self.loft(rings, paint, 2.0 / flat, segments, matrix @ move if matrix else move)

    @apart
    def prism(self, outline, low, high, paint, radius=0.003, steps=2, matrix=None):
        """(x, y) köşeleri verilen levha; z boyunca uzar, kenarları yuvarlanır."""
        others = set(self.bm.faces)
        bottom = [self.bm.verts.new((x, y, low)) for x, y in outline]
        top = [self.bm.verts.new((x, y, high)) for x, y in outline]
        count = len(outline)
        made = [self.bm.faces.new(bottom[::-1]), self.bm.faces.new(top)]
        made += [self.bm.faces.new((bottom[i], bottom[(i + 1) % count], top[(i + 1) % count], top[i])) for i in range(count)]
        curved = set()
        if radius > 0:
            edges = list({edge for face in made for edge in face.edges})
            curved = set(bmesh.ops.bevel(self.bm, geom=edges, offset=radius, segments=steps, profile=0.5, affect="EDGES")["faces"])
        faces = [face for face in self.bm.faces if face not in others]
        self._finish(faces, paint, matrix)
        for face in faces:
            face.smooth = face in curved

    @apart
    def box(self, size, center, paint, radius=0.004, steps=3, matrix=None):
        """Kenarları yuvarlatılmış kutu."""
        others = set(self.bm.faces)
        made = bmesh.ops.create_cube(self.bm, size=1.0)["verts"]
        bmesh.ops.scale(self.bm, vec=size, verts=made)
        radius = min(radius, min(size) * 0.49)
        curved = set()
        if radius > 0:
            edges = list({edge for vert in made for edge in vert.link_edges})
            curved = set(bmesh.ops.bevel(self.bm, geom=edges, offset=radius, segments=steps, profile=0.5, affect="EDGES")["faces"])
        faces = [face for face in self.bm.faces if face not in others]
        move = Matrix.Translation(center)
        self._finish(faces, paint, matrix @ move if matrix else move)
        for face in faces:
            face.smooth = face in curved

    @apart
    def tube(self, path, radius, paint, sides=10, closed=False, flat=1.0, wide=None, matrix=None):
        """Bir yol boyunca uzanan boru. radius tek sayı ya da nokta başına liste olabilir.

        flat boruyu yassıltır; wide yassı borunun geniş yüzünün baktığı yöndür.
        """
        points = [Vector(point) for point in path]
        count = len(points)
        radii = radius if isinstance(radius, (list, tuple)) else [radius] * count
        normal, rings = Vector(wide) if wide else None, []
        for i, point in enumerate(points):
            after = points[(i + 1) % count] if closed or i < count - 1 else point
            before = points[i - 1] if closed or i > 0 else point
            tangent = (after - before).normalized()
            if normal is None:
                normal = tangent.orthogonal().normalized()
            normal = (normal - tangent * normal.dot(tangent)).normalized()
            side = tangent.cross(normal)
            rings.append([self.bm.verts.new(point + radii[i] * (normal * math.cos(a) + side * math.sin(a) * flat))
                          for a in (2 * math.pi * s / sides for s in range(sides))])
        faces = []
        for i in range(count if closed else count - 1):
            low, high = rings[i], rings[(i + 1) % count]
            for s in range(sides):
                faces.append(self.bm.faces.new((low[s], low[(s + 1) % sides], high[(s + 1) % sides], high[s])))
        if not closed:
            faces += [self.bm.faces.new(rings[0]), self.bm.faces.new(rings[-1])]
        self._finish(faces, paint, matrix)

    @apart
    def ball(self, radius, center, paint, scale=(1, 1, 1), segments=24, matrix=None):
        made = bmesh.ops.create_uvsphere(self.bm, u_segments=segments, v_segments=segments // 2, radius=radius)["verts"]
        faces = list({face for vert in made for face in vert.link_faces})
        move = Matrix.Translation(center) @ Matrix.Diagonal((*scale, 1))
        self._finish(faces, paint, matrix @ move if matrix else move)

    # Çarpışma biçimleri: hepsi dışbükey, çünkü hareketli eşyada fizik yalnızca bunu kaldırır.

    def hull(self, points):
        self.hulls.append([Vector(point) for point in points])

    def hull_rings(self, rings, sides=16, center=(0, 0), matrix=None):
        points = [Vector((center[0] + r * math.cos(2 * math.pi * s / sides), center[1] + r * math.sin(2 * math.pi * s / sides), z))
                  for r, z in rings for s in range(sides)]
        self.hull([matrix @ point for point in points] if matrix else points)

    def hull_box(self, size, center, matrix=None):
        corners = [Vector((center[0] + x * size[0] / 2, center[1] + y * size[1] / 2, center[2] + z * size[2] / 2))
                   for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]
        self.hull([matrix @ corner for corner in corners] if matrix else corners)

    def hull_tub(self, size, low, high, wall=0.02, floor=0.02, center=(0, 0)):
        """İçine eşya girebilen kap: taban ve dört duvar."""
        w, d = size
        x, y = center
        self.hull_box((w, d, floor), (x, y, low + floor / 2))
        for side in (-1, 1):
            self.hull_box((wall, d, high - low), (x + side * (w - wall) / 2, y, (low + high) / 2))
            self.hull_box((w, wall, high - low), (x, y + side * (d - wall) / 2, (low + high) / 2))

    def to_object(self):
        return bmesh_to_object(self.name, self.bm, self.materials)


def curve(points, steps=5):
    """Noktalardan geçen yumuşak bir eğri (Catmull-Rom)."""
    points = [Vector(point) for point in points]
    ends = [points[0] * 2 - points[1]] + points + [points[-1] * 2 - points[-2]]
    made = []
    for a, b, c, d in zip(ends, ends[1:], ends[2:], ends[3:]):
        for k in range(steps):
            t = k / steps
            made.append((b * 2 + (c - a) * t + (a * 2 - b * 5 + c * 4 - d) * t * t + (b * 3 - a - c * 3 + d) * t ** 3) / 2)
    return [tuple(point) for point in made + [points[-1]]]


def vessel(side, wall, cuts=(), foot=0.0025):
    """Kalın cidarlı kap: side alttan ağza dış eğri, cuts renk değişecek yükseklikler."""
    outer = curve(side)
    for z in cuts:
        i = next(i for i in range(1, len(outer)) if outer[i][1] > z)
        (r0, z0), (r1, z1) = outer[i - 1], outer[i]
        outer.insert(i, (r0 + (r1 - r0) * (z - z0) / (z1 - z0), z))
    inner = []
    for i, (r, z) in enumerate(outer):
        ahead = Vector(outer[min(i + 1, len(outer) - 1)]) - Vector(outer[max(i - 1, 0)])
        away = Vector((-ahead.y, ahead.x)).normalized() * wall
        if z + away.y > wall * 1.6:
            inner.append((r + away.x, z + away.y))
    base, lip = outer[0][0], Vector(outer[-1])
    inside = Vector(inner[-1])
    middle, up = (lip + inside) / 2, (lip - Vector(outer[-2])).normalized() * wall * 0.5
    rim = [tuple(middle + (lip - inside) / 2 * math.cos(a) + up * math.sin(a)) for a in (math.radians(d) for d in (45, 90, 135))]
    return ([(0, foot), (base - 0.007, foot, 0.001), (base - 0.004, 0, 0.0015)] + outer + rim
            + inner[::-1] + [(inner[0][0] * 0.6, wall * 1.3), (0, wall * 1.2)])


def rounded(outline, steps=4):
    """Köşe yuvarlaklığı verilmiş noktaları küçük eğrilere çevirir."""
    points = []
    for i, corner in enumerate(outline):
        here = Vector(corner[:2])
        radius = corner[2] if len(corner) > 2 else 0.0
        if radius <= 0 or i in (0, len(outline) - 1):
            points.append(tuple(here))
            continue
        before, after = Vector(outline[i - 1][:2]) - here, Vector(outline[i + 1][:2]) - here
        half = before.angle(after) / 2
        cut = min(radius / max(math.tan(half), 0.05), before.length * 0.49, after.length * 0.49)
        start, end = here + before.normalized() * cut, here + after.normalized() * cut
        for k in range(steps + 1):
            t = k / steps
            points.append(tuple(start * (1 - t) ** 2 + here * 2 * t * (1 - t) + end * t ** 2))
    return points


def bmesh_to_object(name, bm, materials, sharp_angle=math.radians(38)):
    for edge in bm.edges:
        if len(edge.link_faces) == 2 and edge.calc_face_angle(0.0) > sharp_angle:
            edge.smooth = False
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    if mesh.color_attributes:
        mesh.color_attributes.active_color_index = mesh.color_attributes.render_color_index = 0
    for used in materials:
        mesh.materials.append(material(used))
    made = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(made)
    return made


def shatter(source, materials, count, seed, broken="kirik"):
    """Kapalı bir modeli rastgele hücrelere böler; her kırık parça ayrı bir bmesh olarak döner."""
    rng = random.Random(seed)
    corners = [vert.co.copy() for vert in source.verts]
    # Noktalar yüzeye yayılır; aksi halde ince cidarlı eşyalar tek yandan parçalanır.
    seeds = [rng.choice(corners)]
    while len(seeds) < count:
        options = [rng.choice(corners) for _ in range(24)]
        seeds.append(max(options, key=lambda p: min((p - q).length for q in seeds) * rng.uniform(0.55, 1.0)))
    inside = len(materials)
    pieces = []
    for i, center in enumerate(seeds):
        cell = source.copy()
        for j, other in enumerate(seeds):
            if i == j or not cell.verts:
                continue
            normal = (other - center).normalized()
            cut = bmesh.ops.bisect_plane(cell, geom=cell.verts[:] + cell.edges[:] + cell.faces[:], dist=1e-6,
                                         plane_co=(center + other) / 2, plane_no=normal, clear_outer=True)
            rim = [edge for edge in cut["geom_cut"] if isinstance(edge, bmesh.types.BMEdge) and edge.is_boundary]
            if rim:
                filled = bmesh.ops.triangle_fill(cell, edges=rim, use_beauty=True, use_dissolve=False, normal=normal)
                for face in filled["geom"]:
                    if isinstance(face, bmesh.types.BMFace):
                        face.material_index, face.smooth = inside, False
                for edge in rim:
                    edge.smooth = False
        pieces += [part for part in split_islands(cell) if abs(part.calc_volume()) > 1.5e-8]
    return pieces, materials + [broken]


def split_islands(bm):
    """Birbirine değmeyen adaları ayrı bmesh'lere ayırır."""
    left, islands = set(bm.faces), []
    while left:
        stack, island = [next(iter(left))], set()
        while stack:
            face = stack.pop()
            if face in island:
                continue
            island.add(face)
            stack += [near for edge in face.edges for near in edge.link_faces if near not in island]
        left -= island
        islands.append(island)
    parts = []
    bm.faces.index_update()
    for island in islands:
        keep = {face.index for face in island}
        part = bm.copy()
        part.faces.ensure_lookup_table()
        bmesh.ops.delete(part, geom=[face for face in part.faces if face.index not in keep], context="FACES")
        bmesh.ops.recalc_face_normals(part, faces=part.faces)
        parts.append(part)
    return parts


def clear_scene():
    for item in list(bpy.data.objects):
        bpy.data.objects.remove(item, do_unlink=True)
    for mesh in list(bpy.data.meshes):
        bpy.data.meshes.remove(mesh)


def write_glb(path, colored=False):
    """colored: köşe renkleri de yazılır."""
    bpy.ops.export_scene.gltf(filepath=str(path), export_format="GLB", export_extras=True, export_apply=True, export_vertex_color="ACTIVE" if colored else "MATERIAL", export_all_vertex_colors=False)


def write_model(model, folder):
    """Eşyayı ve çarpışma biçimlerini tek GLB'ye yazar; özel alanlar eşyanın üstünde durur."""
    clear_scene()
    body = model.to_object()
    for key, value in model.props.items():
        body[key] = value
    for i, points in enumerate(model.hulls):
        bm = bmesh.new()
        for point in points:
            bm.verts.new(point)
        bmesh.ops.convex_hull(bm, input=bm.verts)
        bmesh_to_object(f"carpisma_{i}", bm, [])
    write_glb(folder / f"{model.name}.glb", bool(model.bm.loops.layers.float_color))
    return sum(len(face.verts) - 2 for face in model.bm.faces)


def write_pieces(model, pieces, materials, folder):
    clear_scene()
    for i, piece in enumerate(pieces):
        bmesh_to_object(f"parca_{i:02d}", piece, materials)
    write_glb(folder / f"{model.name}_parcalar.glb")
