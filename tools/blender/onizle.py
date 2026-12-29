"""Üretilen modellerin resmini çeker: hepsi yan yana, tek sayfada.

Modele bakmadan bitti denmez; Godot'u açmadan bakmanın yolu budur. Işık oyundakine benzer (yumuşak gün ışığı).

Kullanım (proje klasöründen):
    blender --background --factory-startup --python tools/blender/onizle.py -- çıktı.png klasör ad [ad ...] [--kolon 4] [--aci 30] [--boy 420] [--egim 18]
    ad yerine ad:180 yazılırsa o model 180 derece döndürülür; ad@0.95,0.56,0.64 renkli parçaları o renge boyar.
"""

import math
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector


def option(arguments, name, default):
    if name not in arguments:
        return default
    at = arguments.index(name)
    value = float(arguments[at + 1])
    del arguments[at:at + 2]
    return value


def main():
    arguments = sys.argv[sys.argv.index("--") + 1:]
    columns, angle = int(option(arguments, "--kolon", 0)), option(arguments, "--aci", 28.0)
    tall, tilt = int(option(arguments, "--boy", 420)), option(arguments, "--egim", 18.0)
    out, folder, names = Path(arguments[0]).resolve(), Path(arguments[1]), arguments[2:]
    columns = columns or min(len(names), max(1, round(math.sqrt(len(names) * 1.6))))
    rows = math.ceil(len(names) / columns)

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    world = bpy.data.worlds.new("gok")
    scene.world = world
    if world.node_tree is None:
        world.use_nodes = True
    back = next(node for node in world.node_tree.nodes if node.type == "BACKGROUND")
    back.inputs["Color"].default_value = (0.90, 0.93, 1.0, 1.0)
    back.inputs["Strength"].default_value = 0.62

    # Her model kendi karesinde aynı boyda görünsün diye ölçeklenir; gerçek boyu altına yazılır.
    look = Matrix.Rotation(math.radians(angle), 4, "Z")
    cell = 1.0
    for k, entry in enumerate(names):
        entry, _, color = entry.partition("@")
        name, _, spin = entry.partition(":")
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=str(folder / f"{name}.glb"))
        made = [o for o in bpy.data.objects if o not in before]
        for o in made:
            if o.name.startswith(("carpisma_", "kati_")):
                bpy.data.objects.remove(o, do_unlink=True)
        made = [o for o in bpy.data.objects if o not in before]
        if color:
            tint = [((c + 0.055) / 1.055) ** 2.4 if c > 0.04045 else c / 12.92 for c in map(float, color.split(","))] + [1.0]
            for o in made:
                for slot in getattr(o, "material_slots", []):
                    if slot.material and slot.material.name.split(".")[0] in ("renkli", "renkli_mat"):
                        slot.material = slot.material.copy()
                        shader = next(n for n in slot.material.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
                        shader.inputs["Base Color"].default_value = tint
        bpy.context.view_layer.update()
        corners = [o.matrix_world @ Vector(c) for o in made if o.type == "MESH" for c in o.bound_box]
        low = Vector([min(c[i] for c in corners) for i in range(3)])
        high = Vector([max(c[i] for c in corners) for i in range(3)])
        size, middle = high - low, (low + high) / 2
        scale = 0.80 / max(size.z + 0.35 * max(size.x, size.y), math.hypot(size.x, size.y) * 0.92, 0.001)
        spot = Vector(((k % columns) * cell, 0, -(k // columns) * cell))
        place = Matrix.Translation(spot) @ Matrix.Rotation(math.radians(tilt), 4, "X") @ look @ Matrix.Rotation(math.radians(float(spin or 0)), 4, "Z") @ Matrix.Scale(scale, 4) @ Matrix.Translation(-middle)
        for o in made:
            if o.parent is None:
                o.matrix_world = place @ o.matrix_world
        text = bpy.data.curves.new("yazi", "FONT")
        text.body, text.size, text.align_x = f"{name}  {size.x * 100:.0f}x{size.y * 100:.0f}x{size.z * 100:.0f}", 0.055, "CENTER"
        label = bpy.data.objects.new("yazi", text)
        label.matrix_world = Matrix.Translation(spot + Vector((0, -0.6, -0.47))) @ Matrix.Rotation(math.radians(90), 4, "X")
        ink = bpy.data.materials.get("murekkep") or bpy.data.materials.new("murekkep")
        if ink.node_tree is None:
            ink.use_nodes = True
        next(n for n in ink.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Base Color"].default_value = (0.05, 0.03, 0.05, 1)
        text.materials.append(ink)
        scene.collection.objects.link(label)

    for direction, power, size_deg, tone in (((-0.55, 0.62, -0.75), 1.75, 12, (1.0, 0.95, 0.88)), ((0.7, 0.5, -0.2), 0.45, 40, (0.88, 0.92, 1.0))):
        light = bpy.data.lights.new("gunes", "SUN")
        light.energy, light.angle, light.color = power, math.radians(size_deg), tone
        lamp = bpy.data.objects.new("gunes", light)
        lamp.rotation_euler = Vector(direction).to_track_quat("-Z", "Y").to_euler()
        scene.collection.objects.link(lamp)
    camera = bpy.data.cameras.new("goz")
    camera.type = "ORTHO"
    camera.ortho_scale = max(columns, rows) * cell
    eye = bpy.data.objects.new("goz", camera)
    eye.location = ((columns - 1) * cell / 2, -30, -(rows - 1) * cell / 2)
    eye.rotation_euler = (math.radians(90), 0, 0)
    camera.clip_end = 100
    scene.collection.objects.link(eye)
    scene.camera = eye
    scene.render.engine = next(e for e in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT") if e in [i.identifier for i in scene.render.bl_rna.properties["engine"].enum_items] or e == "BLENDER_EEVEE")
    scene.render.resolution_x, scene.render.resolution_y = columns * tall, rows * tall
    scene.view_settings.view_transform = "Standard"
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = str(out)
    bpy.ops.render.render(write_still=True)
    print("RESIM", out)


main()
