#!/usr/bin/env python3
"""Evin duvar, zemin, tavan malzemelerini yazar: game/world/surfaces/*.tres

Doku nerede, rengi ne, ne kadar parlak: hepsi aşağıdaki tabloda. Dokunun kaç metre olduğu
tools/blender/make_textures.py içindeki SIZES tablosundan okunur.

Dokuların içe aktarma ayarı da burada verilir: küçültülmüş kopyaları (mipmap) olmayan desen uzaktan karıncalanır.
Yeni bir dokunun .import dosyası `godot --headless --import` ile bir kez oluştuktan sonra betik yeniden çalıştırılır.

Kullanım (proje klasöründen): python3 tools/yuzeyler.py
"""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SIZES = {name: float(size) for name, size in re.findall(r'"(\w+)": \((\d+\.\d+), \d+\)', (ROOT / "tools/blender/make_textures.py").read_text(encoding="utf-8"))}

WALL, WOOD, PANEL = 0.92, 0.42, 0.50
# ad: (doku, renk, pürüzlülük)
SURFACES = {
    "duvar_salon": ("kagit_salon", (1.0, 1.0, 1.0), WALL), "lambri_salon": ("lambri", (0.995, 0.800, 0.845), PANEL), "zemin_salon": ("parke", (1.0, 1.0, 1.0), WOOD),
    "duvar_kedi": ("kagit_kedi", (1.0, 1.0, 1.0), WALL), "lambri_kedi": ("lambri", (0.720, 0.925, 0.860), PANEL), "zemin_kedi": ("parke", (1.0, 0.985, 0.970), WOOD),
    "duvar_mutfak": ("kagit_mutfak", (1.0, 1.0, 1.0), WALL), "lambri_mutfak": ("fayans_mutfak", (1.0, 1.0, 1.0), 0.18), "zemin_mutfak": ("karo_mutfak", (1.0, 1.0, 1.0), 0.30),
    "duvar_hol": ("kagit_hol", (1.0, 1.0, 1.0), WALL), "lambri_hol": ("lambri", (1.000, 0.955, 0.900), PANEL), "zemin_hol": ("parke", (1.0, 0.970, 0.950), WOOD),
    "duvar_yatak": ("kagit_yatak", (1.0, 1.0, 1.0), WALL), "lambri_yatak": ("lambri", (0.865, 0.790, 0.975), PANEL), "zemin_yatak": ("parke", (1.0, 0.965, 0.975), WOOD),
    "duvar_gizli": ("kagit_gizli", (1.0, 1.0, 1.0), WALL), "lambri_gizli": ("lambri", (1.000, 0.930, 0.760), PANEL), "zemin_gizli": ("parke", (1.0, 0.960, 0.930), WOOD),
    "duvar_banyo": ("kagit_banyo", (1.0, 1.0, 1.0), WALL), "lambri_banyo": ("fayans_banyo", (1.0, 1.0, 1.0), 0.15), "zemin_banyo": ("karo_banyo", (1.0, 1.0, 1.0), 0.28),
    "tavan": ("siva", (1.000, 0.975, 0.960), 0.95), "tavan_kedi": ("tavan_kedi", (1.0, 1.0, 1.0), 0.95), "tavan_yatak": ("tavan_yatak", (1.0, 1.0, 1.0), 0.95),
    "cephe": ("siva", (1.000, 0.880, 0.885), 0.95), "kiremit_cati": ("kiremit", (1.0, 1.0, 1.0), 0.85), "cim": ("cim", (1.0, 1.0, 1.0), 1.0),
}


# Duvarda, zeminde değil bir eşyanın üstünde duran büyük resimler.
PICTURES = ("kazi_kazan",)


def set_import(name):
    """Ekran kartında sıkıştırılmış durur, uzaklaştıkça küçültülmüş kopyası çizilir."""
    path = next((ROOT / "assets/textures").glob(f"{name}.*.import"), None)
    if path is None:
        print(f"!! {name} henüz içe aktarılmamış; godot --headless --path . --import, sonra bu betik")
        return
    wanted = {"compress/mode": 2, "compress/normal_map": int(name.endswith("_n")), "mipmaps/generate": "true", "detect_3d/compress_to": 0}
    text = path.read_text(encoding="utf-8")
    made = text
    for key, value in wanted.items():
        made = re.sub(rf"^{key}=.*$", f"{key}={value}", made, flags=re.M)
    if made != text:
        path.write_text(made, encoding="utf-8")
        print(f"AYAR {name}")


def main():
    folder = ROOT / "game/world/surfaces"
    used = set(PICTURES)
    for name, (texture, tint, roughness) in SURFACES.items():
        size = SIZES[texture]
        # Duvar kâğıtlarının lifi ortak bir normal haritasıdır; desenli tavanlar sıvanın dalgasını kullanır.
        normal = "kagit_n" if texture.startswith("kagit_") else "siva_n" if texture.startswith("tavan_") else f"{texture}_n"
        used |= {texture, normal}
        lines = [
            '[gd_resource type="StandardMaterial3D" format=3]', "",
            f'[ext_resource type="Texture2D" path="res://assets/textures/{texture}.jpg" id="albedo"]',
            f'[ext_resource type="Texture2D" path="res://assets/textures/{normal}.png" id="normal"]', "",
            "[resource]", f'resource_name = "{name}"',
            "albedo_color = Color(%s, 1)" % ", ".join(f"{value:g}" for value in tint),
            'albedo_texture = ExtResource("albedo")', f"roughness = {roughness:g}",
            "normal_enabled = true", "normal_scale = 1.0", 'normal_texture = ExtResource("normal")',
            "uv1_scale = Vector3(%s)" % ", ".join([f"{1 / size:.6f}"] * 3),
            # Resmin alt kenarı yerin (v = 0) hizasına gelir.
            f"uv1_offset = Vector3(0, {1 - 1 / size % 1:.6f}, 0)",
            "texture_filter = 5",
        ]
        if name == "cim":
            lines += ["uv1_triplanar = true", "uv1_world_triplanar = true"]
        (folder / f"{name}.tres").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"YUZEYLER: {len(SURFACES)} malzeme")
    for name in sorted(used):
        set_import(name)


main()
