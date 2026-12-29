"""Kedinin kawaii kıyafetlerini üretir: şapka, boyunluk, kıyafet, gözlük, sırt, kuyruk ve pati parçaları.

Bedenin biçimi ve kemikleri make_cat_body.py'den gelir. Parçaların tarifi cat_hats.py, cat_necks.py, cat_clothes.py,
cat_extras.py ve cat_paws.py dosyalarındadır; ortak araçlar cat_wear.py içindedir. Pati parçalarının bir de birinci
şahıstaki patiye oturan iskeletsiz modeli vardır (kostum_<ad>_pati.glb).

Kullanım (ad verilmezse hepsi üretilir):
    blender --background --factory-startup --python tools/blender/make_cat_costumes.py -- assets/cat [ad ...]
"""

import sys
from pathlib import Path

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cat_clothes  # noqa: E402
import cat_extras  # noqa: E402
import cat_hats  # noqa: E402
import cat_necks  # noqa: E402
import cat_paws  # noqa: E402
from cat_wear import SmallGlb, gl, unit  # noqa: E402

COSTUMES, PAWS = {}, cat_paws.PAWS
for _module in (cat_hats, cat_necks, cat_clothes, cat_extras, cat_paws):
    COSTUMES.update(_module.COSTUMES)

LIMIT_TRIANGLES, LIMIT_BYTES = 5000, 250 * 1024


def extras_of(made):
    """Oyunun modelden okuyacağı sayılar (CatBody)."""
    extras = {key: made[key] for key in ("press", "thick", "clothes", "sole", "cover") if key in made}
    if "hat" in made:
        hat = made["hat"]
        extras["hat"] = gl(hat["at"]).tolist() + gl(unit(hat["way"])).tolist() + [hat["radius"]]
        if "floor" in hat:
            # Ensede biten başlığın alt düzlemi: nokta, yukarı bakan yön
            at, way = np.asarray(hat["floor"][0], float), unit(hat["floor"][1])
            extras["hat"] += gl(way).tolist() + [float(-(at @ way))]
    if "ears" in made:
        extras["ears"] = list(map(float, made["ears"]))
    if "neck" in made:
        neck = made["neck"]
        extras["neck"] = gl(neck["at"]).tolist() + gl(unit(neck["way"])).tolist() + [neck["half"], neck["fur"], *map(float, neck["bib"])]
    return extras


def write(name, made, folder, skinned=True):
    glb = SmallGlb()
    if not skinned:
        glb = SmallGlb.__new__(SmallGlb)
        glb.data, glb.views, glb.accessors, glb.meshes, glb.materials, glb.nodes, glb.extra_nodes = bytearray(), [], [], [], [], [], []
    glb.add("kostum", made["parts"], extras_of(made), skinned)
    path = folder / f"kostum_{name}.glb"
    glb.write(path, skinned)
    triangles, size = sum(len(part["faces"]) for part in made["parts"]), path.stat().st_size
    warning = " SINIR AŞILDI" if triangles > LIMIT_TRIANGLES or size > LIMIT_BYTES else ""
    print(f"URETILDI kostum_{name}.glb {triangles} üçgen, {size // 1024} KB, {len(made['parts'])} yüzey{warning}")


def main():
    folder, *names = sys.argv[sys.argv.index("--") + 1:]
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for name in names or COSTUMES:
        if name in COSTUMES:
            write(name, COSTUMES[name](), folder)
        if name in PAWS:
            write(f"{name}_pati", PAWS[name](), folder, False)


if __name__ == "__main__":
    main()
