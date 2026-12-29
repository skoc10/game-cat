"""Evin eşyalarını üretir: modeller, çarpışma biçimleri ve kırık parçalar.

Her eşya assets/props/<ad>.glb olur; kırılanların bir de <ad>_parcalar.glb dosyası vardır.
Özel alanlar (kütle, malzeme, kırılma hızı) oyuna geçer ve game/world/item_import.gd bunlarla fizik nesnesini kurar.

Eşyaların tarifi items_*.py dosyalarındadır. --modul verilirse yalnızca o dosyadakiler üretilir.

Kullanım (proje klasöründen; ad verilmezse hepsi üretilir):
    blender --background --factory-startup --python tools/blender/make_items.py -- assets/props [--modul items_cat] [ad ...]
"""

import importlib
import sys
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from registry import ITEMS  # noqa: E402
from shapes import Model, shatter, write_model, write_pieces  # noqa: E402

MODULES = ("items_base", "items_living", "items_kitchen", "items_hall", "items_bath", "items_bedroom", "items_extra", "items_cat", "items_play")


def main():
    arguments = sys.argv[sys.argv.index("--") + 1:]
    folder, wanted, modules = Path(arguments[0]), arguments[1:], MODULES
    if "--modul" in wanted:
        at = wanted.index("--modul")
        modules, wanted = (wanted[at + 1],), wanted[:at] + wanted[at + 2:]
    for module in modules:
        importlib.import_module(module)
    wanted = wanted or [name for name, entry in ITEMS.items() if entry[0].__module__ in modules]
    folder.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for name in wanted:
        build, count, seed, whole, props = ITEMS[name]
        model = Model(name)
        build(model)
        pieces, materials = shatter(model.bm, list(model.materials), count, seed) if count else ([], [])
        for extra in whole:
            part = Model(extra.__name__)
            extra(part)
            offset = len(materials)
            for face in part.bm.faces:
                face.material_index += offset
            pieces.append(part.bm)
            materials += part.materials
            extra(model)
        model.props = props
        triangles = write_model(model, folder)
        if pieces:
            write_pieces(model, pieces, materials, folder)
        print(f"URETILDI {name}: {triangles} üçgen, {len(model.hulls)} çarpışma biçimi, {len(pieces)} parça")


main()
