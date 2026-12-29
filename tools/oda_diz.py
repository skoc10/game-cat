#!/usr/bin/env python3
"""Evin odalarını dizer: mobilyalar, eşyalar, ışıklar, Nine'nin durakları ve gizli düğmeler.

Her oda iki sahne olur: game/world/rooms/<oda>.tscn (yerinde duranlar) ve <oda>_items.tscn (oynayanlar).
Yerleşimi değiştirmek için bu dosyayı düzenle; sahneler her çalıştırmada baştan yazılır.

Eksenler Godot'unkidir: x doğu, z güney, y yukarı. yaw 0 iken eşyanın önü güneye (+Z) bakar;
90 doğuya, 180 kuzeye, -90 batıya. Eşyaların birbirine girip girmediği yazarken denetlenir.

Kullanım: python3 tools/oda_diz.py
"""

import json
import math
import random
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools" / "blender"))
import house_plan as plan  # noqa: E402

# Yerleşimin renk adları; oyunda hepsi pastel tonlarıyla görünür.
TINTS = {
    "kirmizi": (0.96, 0.50, 0.55), "lacivert": (0.56, 0.63, 0.90), "yesil": (0.67, 0.84, 0.57), "hardal": (0.99, 0.84, 0.50),
    "erik": (0.76, 0.58, 0.82), "gok": (0.64, 0.83, 0.96), "somon": (1.00, 0.74, 0.62), "kahve": (0.76, 0.57, 0.47),
    "krem": (0.99, 0.94, 0.83), "nane": (0.66, 0.90, 0.79), "pembe": (1.00, 0.70, 0.78), "lila": (0.80, 0.71, 0.95),
    "turkuaz": (0.49, 0.82, 0.83), "gri": (0.84, 0.83, 0.87), "beyaz": (1.00, 0.98, 0.96), "zeytin": (0.78, 0.85, 0.50),
    "kafes": (0.47, 0.67, 0.76),  # taşıma kutusunun ilk rengi; ev değişti, kutu bilerek aynı kaldı
}


def read_box(path):
    """GLB dosyasından modelin kutusunu ve özel alanlarını okur."""
    data = path.read_bytes()
    length = struct.unpack_from("<I", data, 12)[0]
    doc = json.loads(data[20:20 + length])
    for node in doc["nodes"]:
        if "malzeme" in node.get("extras", {}):
            low, high = [9.0] * 3, [-9.0] * 3
            for part in doc["meshes"][node["mesh"]]["primitives"]:
                spot = doc["accessors"][part["attributes"]["POSITION"]]
                low = [min(a, b) for a, b in zip(low, spot["min"])]
                high = [max(a, b) for a, b in zip(high, spot["max"])]
            return low, high, node["extras"]
    raise ValueError(f"{path.name}: özel alanı olan model yok")


BOXES = {path.stem: read_box(path) for path in sorted((ROOT / "assets/props").glob("*.glb")) if not path.stem.endswith("_parcalar")}


def number(value):
    return f"{value:.5f}".rstrip("0").rstrip(".") if abs(value) > 1e-6 else "0"


def basis(yaw, roll=None):
    a = math.radians(yaw)
    c, s = math.cos(a), math.sin(a)
    m = [[c, 0, s], [0, 1, 0], [-s, 0, c]]
    turns = {"yatik": [[0, -1, 0], [1, 0, 0], [0, 0, 1]], "yuzustu": [[1, 0, 0], [0, 0, -1], [0, 1, 0]], "asili": [[0, 0, 1], [1, 0, 0], [0, 1, 0]]}
    if roll:
        r = turns[roll]
        m = [[sum(m[i][k] * r[k][j] for k in range(3)) for j in range(3)] for i in range(3)]
    return m


def transform(x, y, z, yaw=0.0, roll=None):
    return "Transform3D(%s)" % ", ".join([number(v) for row in basis(yaw, roll) for v in row] + [number(x), number(y), number(z)])


class Piece:
    """Yerleştirilmiş bir eşyanın kapladığı yer (yatay düzlemde döndürülmüş dikdörtgen)."""

    def __init__(self, name, prop, x, y, z, yaw, roll):
        low, high, self.props = BOXES[prop]
        m = basis(yaw, roll)
        corners = [[sum(m[i][k] * p[k] for k in range(3)) for i in range(3)] for p in [(a, b, c) for a in (low[0], high[0]) for b in (low[1], high[1]) for c in (low[2], high[2])]]
        self.name, self.prop = name, prop
        self.low, self.high = y + min(c[1] for c in corners), y + max(c[1] for c in corners)
        a = math.radians(yaw)
        self.axis = ((math.cos(a), -math.sin(a)), (math.sin(a), math.cos(a)))
        spans = [[c[0] * ax[0] + c[2] * ax[1] for c in corners] for ax in self.axis]
        self.half = [(max(s) - min(s)) / 2 for s in spans]
        middle = [(max(s) + min(s)) / 2 for s in spans]
        self.x = x + middle[0] * self.axis[0][0] + middle[1] * self.axis[1][0]
        self.z = z + middle[0] * self.axis[0][1] + middle[1] * self.axis[1][1]
        self.flat = self.props.get("katman") == "sabit" and high[1] < 0.03

    def reach(self, ax):
        return sum(h * abs(a[0] * ax[0] + a[1] * ax[1]) for h, a in zip(self.half, self.axis))

    def depth_into(self, other):
        """İki eşyanın iç içe geçme payı; eksi ise ayrıklar (metre)."""
        upright = min(self.high, other.high) - max(self.low, other.low)
        flat = min(self.reach(ax) + other.reach(ax) - abs((self.x - other.x) * ax[0] + (self.z - other.z) * ax[1]) for ax in self.axis + other.axis)
        return min(upright, flat)


class Room:
    # Dış kutusu dolu görünse de içine eşya giren mobilyalar; bunlarla çakışma sorulmaz.
    HOLLOW = {"kitaplik", "kitaplik_ev", "banyo_rafi", "sehpa", "masa", "makyaj_masasi", "calisma_masasi", "ayakkabilik", "lavabo", "tezgah_evye", "kuvet", "sepet", "semsiyelik", "tava_askisi", "portmanto", "gardirop",
              "kedi_dolabi", "kedi_evi", "sallanan_sandalye", "sandalye", "koltuk", "oyuncu_koltugu", "kanepe", "yatak", "muzik_kutusu", "ayakli_saat", "bavul_acik", "tasima_kutusu", "meyve_kasasi", "kutu", "kase", "ocak", "saksi_buyuk",
              "bitki_buyuk", "balonlar", "soba", "battaniye_serili", "yuvarlak_sehpa", "klozet", "raf", "raf_bulut", "tabak", "mama_kabi", "sapka_kutusu", "buzdolabi", "misir_makinesi", "kurabiye_tepsisi", "pelus_rafi", "cadir",
              "bornoz", "kedi_agaci", "kedi_tuneli", "kedi_tekeri", "top_havuzu", "yatak_donut", "yatak_cilek", "karton_kucuk", "karton_orta", "karton_buyuk", "karton_sato", "piyano", "kedi_sahnesi", "pence_makinesi"}
    # Başka mobilyaya takılı duranlar: aralarında örtüşme aranmaz.
    FITTED = {"raf", "raf_bulut", "tava_askisi", "buzdolabi_kapi", "piyano_tusu", "kedi_cani", "balerin_kedi", "muzik_kolu", "muzik_kutusu"}

    def __init__(self, name):
        self.name = name
        self.fixed, self.moving, self.lines = [], [], {"fixed": [], "moving": []}
        self.used, self.external = {"fixed": {}, "moving": {}}, {"fixed": {}, "moving": {}}
        self.groups = {"fixed": [], "moving": []}
        self.rng = random.Random(sum(map(ord, name)))

    def put(self, prop, x, y, z, yaw=0.0, tint=None, roll=None, name=None, group=None, **fields):
        """Eşyayı koyar; hareketli mi sabit mi olduğunu modelin kendisi söyler. name verilirse görevler onu adıyla bulur."""
        fixed = BOXES[prop][2].get("katman") in ("sabit", "kapi")
        side = "fixed" if fixed else "moving"
        title = name or "".join(part.title() for part in prop.split("_"))
        if not name:
            self.used[side][title] = self.used[side].get(title, 0) + 1
            title += str(self.used[side][title])
        self.external[side][prop] = f"res://assets/props/{prop}.glb"
        parent = "."
        if group:
            if group not in self.groups[side]:
                self.groups[side].append(group)
            parent = group
        low = BOXES[prop][0]
        lift = 0.0 if fixed or fields.get("hung") or BOXES[prop][2].get("asili") else 0.001
        line = f'[node name="{title}" parent="{parent}" instance=ExtResource("{prop}")]\ntransform = {transform(x, y + lift, z, yaw, roll)}\n'
        if tint:
            line += "tint = Color(%g, %g, %g, 1)\n" % TINTS[tint]
        for key, value in fields.items():
            line += f"{key} = {json.dumps(value) if not isinstance(value, bool) else str(value).lower()}\n"
        self.lines[side].append(line)
        piece = Piece(title, prop, x, y + lift, z, yaw, roll)
        (self.fixed if fixed else self.moving).append(piece)
        return piece

    @staticmethod
    def fixed_top(prop):
        """Bir eşyanın üst yüzünün yüksekliği; üst üste konan kutular için."""
        return BOXES[prop][1][1]

    def node(self, text):
        self.lines["fixed"].append(text)

    def row(self, props, start, end, y, yaw=0.0, tints=(), wobble=0.0, turn=0.0):
        """Eşyaları start ile end arasında eşit aralıklarla dizer."""
        for k, prop in enumerate(props):
            t = (k + 0.5) / len(props)
            x, z = (a + (b - a) * t + self.rng.uniform(-wobble, wobble) for a, b in zip(start, end))
            if prop:
                self.put(prop, x, y, z, yaw + self.rng.uniform(-turn, turn), tints[k % len(tints)] if tints else None)

    def books(self, origin, yaw, y, start, end, depth=0.055):
        """Rafa dik duran kitaplar. origin mobilyanın yeri, start-end onun kendi x ekseninde aralık."""
        m, side, last = basis(yaw), start, None
        while True:
            prop, thick = ("kitap_kalin", 0.0485) if self.rng.random() < 0.36 else ("kitap", 0.0322)
            if side + thick > end:
                return side
            at = (side + thick / 2, depth + self.rng.uniform(-0.006, 0.006))
            tint = self.rng.choice([name for name in TINTS if name not in (last, "beyaz", "gri", "kafes")])
            last = tint
            self.put(prop, origin[0] + m[0][0] * at[0] + m[0][2] * at[1], y, origin[1] + m[2][0] * at[0] + m[2][2] * at[1], yaw, tint)
            side += thick + 0.0016

    def on(self, origin, yaw, prop, side, y, depth, turn=0.0, tint=None, **more):
        """Mobilyanın kendi eksenlerine göre koyar: side sağa, depth öne."""
        m = basis(yaw)
        return self.put(prop, origin[0] + m[0][0] * side + m[0][2] * depth, y, origin[1] + m[2][0] * side + m[2][2] * depth, yaw + turn, tint, **more)

    def spot(self, name, action, x, z, look, seat=0.0, y=0.0):
        """Nine'nin durağı; look baktığı yön (dx, dz)."""
        yaw = math.degrees(math.atan2(-look[0], -look[1]))
        self.node(f'[node name="{name}" type="Marker3D" parent="Spots"]\ntransform = {transform(x, y, z, yaw)}\nscript = ExtResource("spot")\naction = &"{action}"\nseat_height = {number(seat)}\n')

    def mark(self, name, x, y, z, yaw=0.0):
        self.node(f'[node name="{name}" type="Marker3D" parent="Marks"]\ntransform = {transform(x, y, z, yaw)}\n')

    def button(self, x, y, z):
        """Gizli parlak düğme; sırası kayıttaki kimliğidir, sona eklenir."""
        self.count = getattr(self, "count", 0) + 1
        self.node(f'[node name="Button{self.count}" type="Marker3D" parent="Buttons"]\ntransform = {transform(x, y, z)}\n')

    def curtain(self, kind, window, scale=1.0, tint=None, rise=0.0, drop=1.0):
        axis, line, middle, wide, low, tall = plan.WINDOWS[window]
        inward = plan.facing_of(axis, line, middle)
        gap = inward * (plan.INNER + 0.095)
        x, z = (line + gap, middle) if axis == "x" else (middle, line + gap)
        yaw = {("z", 1): 0, ("z", -1): 180, ("x", 1): 90, ("x", -1): -90}[(axis, inward)]
        m = basis(yaw)
        scaled = ", ".join(number(m[i][j] * (scale, drop, 1)[j]) for i in range(3) for j in range(3))
        self.external["fixed"][kind] = f"res://assets/house/{kind}.glb"
        color = TINTS[tint or "kirmizi"]
        self.node(f'[node name="Curtain{len(self.lines["fixed"])}" parent="Decor" instance=ExtResource("{kind}")]\ntransform = Transform3D({scaled}, {number(x)}, {number(low + tall + 0.10 + rise)}, {number(z)})\nscript = ExtResource("tinted")\ntint = Color({color[0]}, {color[1]}, {color[2]}, 1)\n')

    def decor(self, kind, x, y, z, yaw=0.0, tint=None, name=None, scale=None):
        """Çarpışması olmayan süs (assets/house)."""
        self.external["fixed"][kind] = f"res://assets/house/{kind}.glb"
        line = f'[node name="{name or kind.title().replace("_", "") + str(len(self.lines["fixed"]))}" parent="Decor" instance=ExtResource("{kind}")]\ntransform = {transform(x, y, z, yaw)}\n'
        if tint:
            line += 'script = ExtResource("tinted")\ntint = Color(%g, %g, %g, 1)\n' % TINTS[tint]
        self.node(line)

    def check(self):
        """İç içe geçen ya da duvara giren eşyaları yazar."""
        problems = 0
        (x0, x1), (z0, z1), _ = plan.ROOMS[self.name]
        everything = self.fixed + self.moving
        for i, a in enumerate(everything):
            for b in everything[i + 1:]:
                if a.prop in self.HOLLOW or b.prop in self.HOLLOW or a.flat or b.flat:
                    if not (a in self.fixed and b in self.fixed and not a.flat and not b.flat and a.prop not in self.FITTED and b.prop not in self.FITTED):
                        continue
                deep = a.depth_into(b)
                if deep > 0.004:
                    problems += 1
                    print(f"  {self.name}: {a.name} ile {b.name} {deep * 100:.1f} cm iç içe")
            sill = a.low > 0.55 and (a in self.moving)
            for ax, low, high, at in (((1, 0), x0, x1, a.x), ((0, 1), z0, z1, a.z)):
                over = max(low + plan.INNER - (at - a.reach(ax)), (at + a.reach(ax)) - (high - plan.INNER))
                if over > (0.30 if sill else 0.012):
                    problems += 1
                    print(f"  {self.name}: {a.name} duvara {over * 100:.1f} cm giriyor")
        return problems

    def write(self, extra_ext=""):
        folder = ROOT / "game/world/rooms"
        for side, path in (("fixed", folder / f"{self.name}.tscn"), ("moving", folder / f"{self.name}_items.tscn")):
            ext = "".join(f'[ext_resource type="PackedScene" path="{p}" id="{k}"]\n' for k, p in self.external[side].items())
            groups = "".join(f'[node name="{g}" type="Node3D" parent="."]\n\n' for g in self.groups[side])
            if side == "fixed":
                ext += '[ext_resource type="Script" path="res://game/world/spot.gd" id="spot"]\n[ext_resource type="Script" path="res://game/world/tinted.gd" id="tinted"]\n'
                groups += "".join(f'[node name="{g}" type="Node3D" parent="."]\n\n' for g in ("Spots", "Marks", "Buttons", "Decor"))
            title = self.name.title() if side == "fixed" else "Items"
            path.write_text(f'[gd_scene format=3]\n\n{ext}\n[node name="{title}" type="Node3D"]\n\n{groups}' + "\n".join(self.lines[side]), encoding="utf-8")
        print(f"{self.name}: {len(self.fixed)} mobilya, {len(self.moving)} eşya, {getattr(self, 'count', 0)} düğme, {self.check()} çakışma")


if __name__ == "__main__":
    import odalar
    odalar.build(Room)
