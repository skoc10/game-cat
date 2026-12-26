"""game/world/house.tscn dosyasını yazar."""
import math, sys
sys.path.insert(0, "tools/blender"); sys.path.insert(0, "tools")
import house_plan as plan
from oda_diz import transform
out = []
ext = ['[ext_resource type="Script" path="res://game/world/house.gd" id="house"]', '[ext_resource type="Script" path="res://game/world/daylight.gd" id="daylight"]', '[ext_resource type="Script" path="res://game/world/door.gd" id="door"]']
def res(kind, path):
    line = f'[ext_resource type="PackedScene" path="{path}" id="{kind}"]'
    if line not in ext: ext.append(line)
    return kind
def node(name, parent, inst=None, tr=None, type_=None, extra=""):
    head = f'[node name="{name}" ' + (f'type="{type_}" ' if type_ else "") + f'parent="{parent}"' + (f' instance=ExtResource("{inst}")' if inst else "") + "]\n"
    out.append(head + (f"transform = {tr}\n" if tr else "") + extra)
node("Shell", ".", type_="Node3D")
for r in plan.ROOMS: node(f"oda_{r}", "Shell", res(f"oda_{r}", f"res://assets/house/oda_{r}.glb"))
for k in ("cephe", "kasalar", "bahce"): node(k.title(), "Shell", res(k, f"res://assets/house/{k}.glb"))
node("Rooms", ".", type_="Node3D")
for r in plan.ROOMS: node(r.title(), "Rooms", res(r, f"res://game/world/rooms/{r}.tscn"))
node("Doors", ".", type_="Node3D")
half = plan.DOOR[0] / 2 - 0.004
pin, back = 0.098, 0.048
# ad: (x, z, kapalı yaw, açılma açısı, kanadın kaçıklığı, model, renk)
doors = {
 "Salon": (3 + pin, 0.083 - half, -90, 168, back, "kapi", (0.36, 0.55, 0.53)),
 "mutfak": (3 + pin, -4.417 + half, 90, -168, -back, "kapi", (0.87, 0.66, 0.30)),
 "banyo": (5 - pin, -2.75 + half, 90, 168, back, "kapi", (0.50, 0.68, 0.78)),
 "yatak": (5 - pin, 0.417 + half, 90, 168, back, "kapi", (0.70, 0.60, 0.80)),
 "gizli": (5 - 0.03, -5.25 - half, -90, 102, 0.0, "kapi_kilitli", None),
 "Giris": (4 - half, 2.5 - 0.03, 0, 95, 0.0, "kapi_giris", (0.33, 0.50, 0.36)),
}
for name, (x, z, yaw, angle, shift, model, tint) in doors.items():
    node(name, "Doors", tr=transform(x, 0, z, yaw), type_="Node3D", extra=f'script = ExtResource("door")\nopen_angle = {angle}.0\n' + ('sign_text = "SIGN_NO_CATS"\nseconds = 2.2\n' if name == "gizli" else ""))
    node("Leaf", f"Doors/{name}", res(model, f"res://assets/house/{model}.glb"), transform(0, 0, shift), extra=("tint = Color(%g, %g, %g, 1)\n" % tint) if tint else "")
    node("Occluder", f"Doors/{name}/Leaf", type_="OccluderInstance3D", tr=transform(0.412, 1.01, 0), extra='occluder = SubResource("door_occluder")\n')
for name, (axis, line, middle) in plan.PASSAGES.items():
    title = "".join(w.title() for w in name.split("_"))
    node(title, "Doors", tr=transform(middle, 0, line, 0), type_="Node3D", extra='script = ExtResource("door")\nopen_angle = 0.0\nrise = 0.36\nseconds = 0.8\n')
    node("Leaf", f"Doors/{title}", res("gecit_kapagi", "res://assets/house/gecit_kapagi.glb"))
node("Paths", ".", type_="NavigationRegion3D")
node("Daylight", ".", type_="Node3D", extra='script = ExtResource("daylight")\n')
node("WorldEnvironment", "Daylight", type_="WorldEnvironment", extra='environment = SubResource("environment")\n')
node("Sun", "Daylight", type_="DirectionalLight3D", tr=transform(0, 5, 0), extra="light_angular_distance = 0.6\nshadow_enabled = true\ndirectional_shadow_mode = 0\ndirectional_shadow_max_distance = 9.0\n")
subs = '''[sub_resource type="BoxOccluder3D" id="door_occluder"]
size = Vector3(0.8, 1.99, 0.03)

[sub_resource type="ProceduralSkyMaterial" id="sky_material"]
sky_top_color = Color(0.42, 0.66, 0.9, 1)
sky_horizon_color = Color(0.86, 0.91, 0.94, 1)
ground_bottom_color = Color(0.36, 0.45, 0.28, 1)
ground_horizon_color = Color(0.8, 0.86, 0.78, 1)

[sub_resource type="Sky" id="sky"]
sky_material = SubResource("sky_material")

[sub_resource type="Environment" id="environment"]
background_mode = 2
sky = SubResource("sky")
ambient_light_source = 3
ambient_light_sky_contribution = 0.6
ambient_light_energy = 0.6
tonemap_mode = 4
tonemap_exposure = 1.25
ssao_enabled = true
ssao_radius = 0.6
ssao_intensity = 1.6
sdfgi_enabled = true
sdfgi_cascades = 2
sdfgi_min_cell_size = 0.05
sdfgi_use_occlusion = true
sdfgi_bounce_feedback = 0.6
sdfgi_energy = 1.6
'''
open("game/world/house.tscn", "w", encoding="utf-8").write("[gd_scene format=3]\n\n" + "\n".join(ext) + "\n\n" + subs + '\n[node name="House" type="Node3D"]\nscript = ExtResource("house")\n\n' + "\n".join(out))
