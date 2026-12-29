"""Evin kat planını çizer: docs/ev-plani.svg. Odalar house_plan.py'den, eşyaların yeri ve boyu oyunun kendi sahnelerinden gelir.

Kullanım: python3 tools/kat_plani.py
"""

import json
import math
import re
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools/blender"))
import house_plan as plan  # noqa: E402

M = 58  # bir metre kaç birim
LEFT, TOP = 40, 40
INK, SOFT = "#7A4E63", "#A57F92"
# oda: (zemin, eşya, ad, açıklama, yazının yeri)
LOOK = {
    "kedi": ("#D6ECFB", "#A9D3F0", "Kedi odası", "salonla birlikte açık", (-6.6, 0.95)),
    "salon": ("#FCDDE5", "#F6B4C6", "Salon", "1. bölüm", (-0.9, 0.42)),
    "mutfak": ("#FBE8D8", "#F4C5A8", "Mutfak", "2. bölüm", (0.75, -4.05)),
    "hol": ("#DDF3E6", "#A9DDC2", "Hol", "", (4.72, -0.72)),
    "banyo": ("#DAF1F2", "#A5DADF", "Banyo", "3. bölüm", (8.35, -3.35)),
    "yatak": ("#E9DEF8", "#C7B0EA", "Yatak odası", "4. bölüm", (7.95, 0.55)),
    "gizli": ("#FDEFC8", "#F5D37E", "Kilitli oda", "final", (8.2, -6.0)),
}
FLAT = re.compile(r"hali|paspas|kilim|avize|perde|fanus|lamba_tavan|flama|isik_zinciri|bulut_lamba|neon|raf|tablo|ayna|saat_duvar|askili|poster|basamak")


def size_of(model, known={}):
    """Modelin yatay sınırları: (x0, z0, x1, z1), Godot ekseninde."""
    if model not in known:
        data = (ROOT / model).read_bytes()
        head = json.loads(data[20:20 + struct.unpack("<I", data[12:16])[0]])
        node = next(n for n in head["nodes"] if "mesh" in n and not n.get("name", "").startswith("carpisma"))
        spots = [head["accessors"][part["attributes"]["POSITION"]] for part in head["meshes"][node["mesh"]]["primitives"]]
        known[model] = (min(s["min"][0] for s in spots), min(s["min"][2] for s in spots), max(s["max"][0] for s in spots), max(s["max"][2] for s in spots),
                        min(s["min"][1] for s in spots), max(s["max"][1] for s in spots))
    return known[model]


def things(room):
    """Odadaki yere basan büyük eşyalar: (köşeler, ad)."""
    text = (ROOT / f"game/world/rooms/{room}.tscn").read_text(encoding="utf-8")
    models = dict(re.findall(r'\[ext_resource type="PackedScene"[^\]]*path="res://([^"]+)"[^\]]*id="([^"]+)"', text))
    models = {name: path for path, name in models.items()}
    for name, inst, rest in re.findall(r'\[node name="([^"]+)"[^\]]*instance=ExtResource\("([^"]+)"\)\]\n((?:(?!\[).*\n?)*)', text):
        path = models.get(inst, "")
        if not path.endswith(".glb") or FLAT.search(Path(path).stem):
            continue
        spot = re.search(r"transform = Transform3D\(([^)]+)\)", rest)
        t = [float(v) for v in spot.group(1).split(",")] if spot else [1, 0, 0, 0, 1, 0, 0, 0, 1, 0, 0, 0]
        x0, z0, x1, z1, low, high = size_of(path)
        if t[10] + low > 0.25 or high - low < 0.12 or (x1 - x0) * (z1 - z0) < 0.075:
            continue
        yield [(t[0] * x + t[2] * z + t[9], t[6] * x + t[8] * z + t[11]) for x, z in ((x0, z0), (x1, z0), (x1, z1), (x0, z1))], name


def px(x, z):
    left, top = plan.bounds()[0], plan.bounds()[2]
    return LEFT + (x - left) * M, TOP + (z - top) * M


def rounded(points, r=6):
    """Köşeleri yuvarlak çokgen."""
    path = []
    for k, (x, y) in enumerate(points):
        parts = []
        for other in (points[k - 1], points[(k + 1) % len(points)]):
            far = math.hypot(other[0] - x, other[1] - y) or 1
            t = min(r / far, 0.45)
            parts.append((x + (other[0] - x) * t, y + (other[1] - y) * t))
        path.append(f"{'L' if path else 'M'}{parts[0][0]:.1f} {parts[0][1]:.1f}Q{x:.1f} {y:.1f} {parts[1][0]:.1f} {parts[1][1]:.1f}")
    return "".join(path) + "Z"


def wall(axis, line, a, b):
    (x0, y0), (x1, y1) = (px(line, a), px(line, b)) if axis == "x" else (px(a, line), px(b, line))
    return f'x1="{x0:.1f}" y1="{y0:.1f}" x2="{x1:.1f}" y2="{y1:.1f}"'


def main():
    x0, x1, z0, z1 = plan.bounds()
    wide, tall = LEFT * 2 + (x1 - x0) * M, TOP + (z1 - z0) * M + 96
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {wide:.0f} {tall:.0f}" width="{wide:.0f}" height="{tall:.0f}" font-family="ui-rounded, -apple-system, \'Segoe UI\', Helvetica, Arial, sans-serif">',
           "  <title>Evin kat planı</title>",
           "  <desc>Tek katlı ev. Solda kedi odası, ortada salon ve mutfak, sonra hol, sağda kilitli oda, banyo ve yatak odası. Odalar sırayla açılır.</desc>",
           f'  <rect width="{wide:.0f}" height="{tall:.0f}" rx="24" fill="#FFF7F9"/>', "  <!-- odalar -->"]
    for room, ((a, b), (c, d), _) in plan.ROOMS.items():
        (left, top), (right, low) = px(a, c), px(b, d)
        out.append(f'  <rect x="{left:.1f}" y="{top:.1f}" width="{right - left:.1f}" height="{low - top:.1f}" fill="{LOOK[room][0]}" stroke="{INK}" stroke-width="7" stroke-linejoin="round"/>')
    out.append("  <!-- büyük eşyalar -->")
    for room in plan.ROOMS:
        shapes = "".join(rounded([px(*corner) for corner in corners]) for corners, _ in things(room))
        out.append(f'  <path d="{shapes}" fill="{LOOK[room][1]}" fill-opacity="0.75" stroke="#FFFFFF" stroke-width="1.5"/>')
    out.append("  <!-- kapılar, kemer, pencereler -->")
    half = plan.DOOR[0] / 2
    for name, (axis, line, middle) in plan.DOORS.items():
        locked = name.startswith("gizli")
        out.append(f'  <line {wall(axis, line, middle - half, middle + half)} stroke="{"#E0405E" if locked else "#FFF7F9"}" stroke-width="{11 if locked else 9}"/>')
    for axis, line, middle, arch, _ in plan.ARCHES.values():
        out.append(f'  <line {wall(axis, line, middle - arch / 2, middle + arch / 2)} stroke="#FFF7F9" stroke-width="9"/>')
    for axis, line, middle, size, _, _ in plan.WINDOWS.values():
        out.append(f'  <line {wall(axis, line, middle - size / 2, middle + size / 2)} stroke="#9AD4F5" stroke-width="5" stroke-linecap="round"/>')
    out.append("  <!-- kediye özel geçitler -->")
    holes = [(axis, line, middle) for axis, line, middle in plan.PASSAGES.values()] + [(axis, line, middle) for axis, line, middle, _, _ in plan.PORTHOLES.values()]
    for axis, line, middle in holes:
        (ax, ay), (bx, by) = (px(line - 0.42, middle), px(line + 0.42, middle)) if axis == "x" else (px(middle, line - 0.42), px(middle, line + 0.42))
        out.append(f'  <path d="M{ax:.1f} {ay:.1f}L{bx:.1f} {by:.1f}" stroke="#EE5C8A" stroke-width="5" stroke-dasharray="1 9" stroke-linecap="round"/>')
        out += [f'  <circle cx="{x:.1f}" cy="{y:.1f}" r="6" fill="#EE5C8A"/>' for x, y in ((ax, ay), (bx, by))]
    out.append("  <!-- adlar -->")
    for room, ((a, b), (c, d), _) in plan.ROOMS.items():
        _, _, title, note, at = LOOK[room]
        x, y = px(*at)
        size = f"{b - a:g} × {d - c:g} m".replace(".", ",")
        halo = 'stroke="#FFFFFF" stroke-opacity="0.85" stroke-width="5" paint-order="stroke" stroke-linejoin="round"'
        out.append(f'  <text x="{x:.1f}" y="{y:.1f}" text-anchor="middle" font-size="21" font-weight="700" fill="{INK}" {halo}>{title}</text>')
        out.append(f'  <text x="{x:.1f}" y="{y + 20:.1f}" text-anchor="middle" font-size="14" fill="{INK}" {halo}>{size}{" · " + note if note else ""}</text>')
    x, y = px(plan.DOORS["giris"][2], z1)
    out.append(f'  <text x="{x:.1f}" y="{y + 25:.1f}" text-anchor="middle" font-size="14" fill="{SOFT}">Sokak kapısı</text>')
    base = tall - 24
    out += [f'  <line x1="{LEFT}" y1="{base - 5:.0f}" x2="{LEFT + 34}" y2="{base - 5:.0f}" stroke="#E0405E" stroke-width="11"/>',
            f'  <text x="{LEFT + 44}" y="{base:.0f}" font-size="14" fill="{INK}">“Kedi giremez” kapısı, dört anahtar ister</text>',
            f'  <path d="M{LEFT + 356} {base - 5:.0f}h34" stroke="#EE5C8A" stroke-width="5" stroke-dasharray="1 9" stroke-linecap="round"/>',
            f'  <text x="{LEFT + 402}" y="{base:.0f}" font-size="14" fill="{INK}">Yalnızca kedinin sığdığı geçitler</text>',
            f'  <line x1="{LEFT + 650}" y1="{base - 5:.0f}" x2="{LEFT + 684}" y2="{base - 5:.0f}" stroke="#9AD4F5" stroke-width="5" stroke-linecap="round"/>',
            f'  <text x="{LEFT + 694}" y="{base:.0f}" font-size="14" fill="{INK}">Pencere</text>', "</svg>"]
    (ROOT / "docs/ev-plani.svg").write_text("\n".join(out) + "\n", encoding="utf-8")
    print(f"KAT PLANI: {x1 - x0:g} × {z1 - z0:g} m, {len(plan.ROOMS)} oda")


main()
