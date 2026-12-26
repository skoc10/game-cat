"""Kedinin birinci şahıstan görünen ön patisini üretir. Bütün gövde make_cat_body.py betiğindedir.

Pati önce basit biçimlerle kurulur, sonra tek yüzeye kaynatılıp yumuşatılır; köşeli yer kalmaz.
Tüyler modelde değil, game/player/fur.gdshader içindedir.

Kullanım: blender --background --factory-startup --python tools/blender/make_cat.py -- assets/cat
"""

import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix

sys.path.insert(0, str(Path(__file__).resolve().parent))
import shapes  # noqa: E402
from shapes import Model, clear_scene, write_glb  # noqa: E402

shapes.PALETTE.update({
    "kurk": ((0.60, 0.60, 0.62), 1.0, 0.0, 1.0),
    "yastik": ((0.93, 0.62, 0.62), 0.55, 0.0, 1.0),
})


def melt(model, name, voxel, smooth, faces):
    """Üst üste binen biçimleri tek ve yumuşak bir yüzeye çevirir."""
    source = model.to_object()
    for kind, settings in (("REMESH", {"mode": "VOXEL", "voxel_size": voxel}),
                           ("SMOOTH", {"factor": 0.5, "iterations": smooth})):
        modifier = source.modifiers.new(kind, kind)
        for key, value in settings.items():
            setattr(modifier, key, value)
    mesh = _baked(source)
    thin = source.modifiers.new("DECIMATE", "DECIMATE")
    thin.ratio = min(1.0, faces / len(mesh.polygons))
    mesh = _baked(source)
    bpy.data.objects.remove(source, do_unlink=True)
    mesh.materials.clear()
    mesh.materials.append(shapes.material("kurk"))
    for polygon in mesh.polygons:
        polygon.material_index = 0
        polygon.use_smooth = True
    made = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(made)
    return made


def _baked(source):
    bpy.context.view_layer.update()
    return bpy.data.meshes.new_from_object(source.evaluated_get(bpy.context.evaluated_depsgraph_get()))


def paw(folder):
    """Parmaklar ileriyi (+Y) gösterir; başlangıç noktası patinin ortasıdır."""
    clear_scene()
    fur = Model("ham")
    fur.ball(1.0, (0, 0, 0), "kurk", scale=(0.0200, 0.0215, 0.0135))
    for x, y, spread in ((-0.0140, 0.0125, 14), (-0.0049, 0.0190, 4), (0.0049, 0.0190, -4), (0.0140, 0.0125, -14)):
        fur.ball(1.0, (0, 0, 0), "kurk", scale=(0.0064, 0.0108, 0.0086),
                 matrix=Matrix.Translation((x, y, -0.0015)) @ Matrix.Rotation(spread * 0.01745, 4, "Z"))
    fur.tube([(0, -0.002, 0.001), (0, -0.022, 0.004), (0, -0.060, 0.006), (0, -0.120, 0.005), (0, -0.220, 0.000), (0, -0.340, -0.010),
              (0, -0.500, -0.026)], [0.0125, 0.0142, 0.0140, 0.0158, 0.0190, 0.0230, 0.0275], "kurk", sides=24)
    melt(fur, "kurk", 0.0016, 14, 5200)

    pads = Model("yastik")
    for x, y in ((-0.0144, 0.0160), (-0.0050, 0.0225), (0.0050, 0.0225), (0.0144, 0.0160)):
        pads.ball(1.0, (x, y, -0.0092), "yastik", scale=(0.0044, 0.0056, 0.0036), segments=16)
    pads.ball(1.0, (0, 0.0015, -0.0118), "yastik", scale=(0.0098, 0.0078, 0.0042), segments=20)
    for x in (-0.0066, 0.0066):
        pads.ball(1.0, (x, -0.0040, -0.0112), "yastik", scale=(0.0062, 0.0060, 0.0040), segments=16)
    pads.to_object()
    write_glb(folder / "pati.glb")


def main():
    folder = Path(sys.argv[sys.argv.index("--") + 1])
    folder.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    paw(folder)
    print("KEDI tamam")


main()
