"""Evin planından (tools/blender/house_plan.py) oyunun kullandığı dosyaları yazar:

game/world/house.tscn        kabuk, odalar, kapılar, güneş
game/world/plan.gd           ölçüler (oyun kodu buradan okur)
game/world/plan.gdshaderinc  tarayıcı sürümündeki seken ışık kaydının oda sınırları

Kullanım (proje klasöründen): python3 tools/ev_sahne.py
"""
import sys

sys.path.insert(0, "tools/blender")
sys.path.insert(0, "tools")
import house_plan as plan  # noqa: E402
from oda_diz import transform  # noqa: E402


def g(value):
    """Sayıyı kısa ve hep aynı biçimde yazar."""
    text = f"{value:.4f}".rstrip("0").rstrip(".")
    return "0" if text in ("-0", "") else text


def vec(*values):
    return f"Vector{len(values)}({', '.join(map(g, values))})"


def flat(value):
    text = g(value)
    return text if "." in text else text + ".0"


# --- Kapılar ---------------------------------------------------------------------------------------------------------

half = plan.DOOR[0] / 2 - 0.004
pin, back = plan.INNER + 0.028, 0.048


def door(name):
    axis, line, middle = plan.DOORS[name]
    return line, middle


def door_list():
    """ad: (x, z, kapalıyken yönü, açılma açısı, kanadın kaçıklığı, model, renk)"""
    made = {}
    line, middle = door("salon_hol")
    made["Salon"] = (line + pin, middle - half, -90, 168, back, "kapi", (0.97, 0.66, 0.74))
    line, middle = door("mutfak_hol")
    made["mutfak"] = (line + pin, middle + half, 90, -168, -back, "kapi", (0.58, 0.85, 0.75))
    line, middle = door("banyo_hol")
    made["banyo"] = (line - pin, middle + half, 90, 168, back, "kapi", (0.60, 0.80, 0.96))
    line, middle = door("yatak_hol")
    made["yatak"] = (line - pin, middle + half, 90, 168, back, "kapi", (0.76, 0.68, 0.96))
    line, middle = door("gizli_hol")
    made["gizli"] = (line - 0.03, middle - half, -90, 102, 0.0, "kapi_kilitli", None)
    line, middle = door("giris")
    made["Giris"] = (middle - half, line - 0.03, 0, 95, 0.0, "kapi_giris", (0.98, 0.62, 0.68))
    return made


# --- Sahne -----------------------------------------------------------------------------------------------------------

def write_scene():
    out = []
    ext = [f'[ext_resource type="Script" path="res://game/world/{name}.gd" id="{name}"]' for name in ("house", "daylight", "door")]

    def res(kind, path):
        line = f'[ext_resource type="PackedScene" path="{path}" id="{kind}"]'
        if line not in ext:
            ext.append(line)
        return kind

    def node(name, parent, inst=None, tr=None, type_=None, extra=""):
        head = f'[node name="{name}" ' + (f'type="{type_}" ' if type_ else "") + f'parent="{parent}"' + (f' instance=ExtResource("{inst}")' if inst else "") + "]\n"
        out.append(head + (f"transform = {tr}\n" if tr else "") + extra)

    node("Shell", ".", type_="Node3D")
    for room in plan.ROOMS:
        node(f"oda_{room}", "Shell", res(f"oda_{room}", f"res://assets/house/oda_{room}.glb"))
    for part in ("cephe", "kasalar", "bahce"):
        node(part.title(), "Shell", res(part, f"res://assets/house/{part}.glb"))
    # Kabuğun dışında durur: ne gölge düşürür ne de tarayıcı sürümündeki güneş haritasına girer.
    node("Ufuk", ".", res("ufuk", "res://assets/house/ufuk.glb"))
    node("Rooms", ".", type_="Node3D")
    for room in plan.ROOMS:
        node(room.title(), "Rooms", res(room, f"res://game/world/rooms/{room}.tscn"))
    node("Doors", ".", type_="Node3D")
    for name, (x, z, yaw, angle, shift, model, tint) in door_list().items():
        node(name, "Doors", tr=transform(x, 0, z, yaw), type_="Node3D", extra=f'script = ExtResource("door")\nopen_angle = {angle}.0\n' + ('sign_text = "SIGN_NO_CATS"\nseconds = 2.2\n' if name == "gizli" else ""))
        node("Leaf", f"Doors/{name}", res(model, f"res://assets/house/{model}.glb"), transform(0, 0, shift), extra=("tint = Color(%g, %g, %g, 1)\n" % tint) if tint else "")
        node("Occluder", f"Doors/{name}/Leaf", type_="OccluderInstance3D", tr=transform(0.412, 1.01, 0), extra='occluder = SubResource("door_occluder")\n')
    for name, (axis, line, middle) in plan.PASSAGES.items():
        title = "".join(word.title() for word in name.split("_"))
        node(title, "Doors", tr=transform(middle, 0, line, 0), type_="Node3D", extra='script = ExtResource("door")\nopen_angle = 0.0\nrise = 0.36\nseconds = 0.8\n')
        node("Leaf", f"Doors/{title}", res("gecit_kapagi", "res://assets/house/gecit_kapagi.glb"))
    node("Paths", ".", type_="NavigationRegion3D")
    node("Daylight", ".", type_="Node3D", extra='script = ExtResource("daylight")\n')
    node("WorldEnvironment", "Daylight", type_="WorldEnvironment", extra='environment = SubResource("environment")\n')
    node("Sun", "Daylight", type_="DirectionalLight3D", tr=transform(0, 5, 0), extra="light_angular_distance = 0.6\nshadow_enabled = true\ndirectional_shadow_mode = 0\ndirectional_shadow_max_distance = 21.0\n")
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
sdfgi_cascades = 3
sdfgi_min_cell_size = 0.05
sdfgi_use_occlusion = true
sdfgi_bounce_feedback = 0.7
sdfgi_energy = 1.6
adjustment_enabled = true
adjustment_saturation = 1.1
'''
    text = "[gd_scene format=3]\n\n" + "\n".join(ext) + "\n\n" + subs + '\n[node name="House" type="Node3D"]\nscript = ExtResource("house")\n\n' + "\n".join(out)
    open("game/world/house.tscn", "w", encoding="utf-8").write(text)


# --- Ölçüler ---------------------------------------------------------------------------------------------------------

def light_grid():
    x0, x1, z0, z1 = plan.bounds()
    cx, cy, cz = plan.LIGHT_CELL
    return (x0, 0.0, z0), (round((x1 - x0) / cx), round(plan.HEIGHT / cy), round((z1 - z0) / cz))


def yard_grid():
    """Bahçenin ışık kaydı: köşe, göz boyu, göz sayısı."""
    _, count = light_grid()
    count = (count[0], plan.YARD_FLOORS, count[2])
    low, high = plan.YARD
    return low, tuple((b - a) / n for a, b, n in zip(low, high, count)), count


def write_plan():
    ways = {("x", 1): "Vector3.RIGHT", ("x", -1): "Vector3.LEFT", ("z", 1): "Vector3.BACK", ("z", -1): "Vector3.FORWARD"}

    def at(axis, line, middle, y=0.0):
        return vec(line, y, middle) if axis == "x" else vec(middle, y, line)

    def pairs(table):
        """Duvarın iki yanındaki odalar: oda -> [öteki oda, yer]"""
        rows = []
        for axis, line, middle, *_ in table.values():
            one, other = plan.beyond(axis, line, 1, middle), plan.beyond(axis, line, -1, middle)
            rows += [f'\t&"{one}": [&"{other}", {at(axis, line, middle)}],', f'\t&"{other}": [&"{one}", {at(axis, line, middle)}],']
        return rows
    x0, x1, z0, z1 = plan.bounds()
    start, count = light_grid()
    rooms = ", ".join(f'&"{room}"' for room in plan.ROOMS)
    lines = [
        "class_name Plan",
        "## Evin ölçüleri. Elle değiştirilmez: tools/ev_sahne.py bu dosyayı tools/blender/house_plan.py'den yazar.",
        "", f"const HEIGHT := {flat(plan.HEIGHT)}",
        "## Kayıtlardaki ve görünürlük katmanlarındaki sırayla; yeni oda sona eklenir.",
        f"const ROOMS: Array[StringName] = [{rooms}]",
        "## Odaların yatay sınırları (x, z).", "const AREAS := {",
        *[f'\t&"{room}": Rect2({g(a)}, {g(c)}, {g(b - a)}, {g(d - c)}),' for room, ((a, b), (c, d), _) in plan.ROOMS.items()], "}",
        "## Kapı boşluklarının ortası; kapı holdedir.", "const DOORWAYS := {",
        *[f'\t&"{name.split("_")[0]}": {at(*plan.DOORS[name])},' for name in plan.DOORS if name != "giris"], "}",
        f"const FRONT_DOOR := {at(*plan.DOORS['giris'])}",
        "## Yerdeki kedi geçitleri: hangi odaya açıldığı ve yeri.", "const PASSAGES := {", *pairs(plan.PASSAGES), "}",
        "## Kapısız kemerler: hangi odaya açıldığı ve yeri.", "const ARCHES := {", *pairs(plan.ARCHES), "}",
        "## Kedi raflarının ucundaki yuvarlak delik.",
        *[f"const PORTHOLE := {at(axis, line, middle, low + wide / 2)}" for axis, line, middle, low, wide in plan.PORTHOLES.values()],
        "## oda: [yön, cam merkezi, içeri bakan yön, ölçü]", "const WINDOWS := [",
        *[f'\t[&"{plan.window_room(name)}", {at(axis, line, middle, low + tall / 2)}, {ways[(axis, plan.facing_of(axis, line, middle))]}, {vec(wide, tall)}],'
          for name, (axis, line, middle, wide, low, tall) in plan.WINDOWS.items() if name not in plan.CURTAINED], "]",
        "## Bütün odaları çevreleyen kutu (duvar çizgileri arası).",
        f"const EXTENT := AABB({vec(x0, 0, z0)}, {vec(x1 - x0, plan.HEIGHT, z1 - z0)})",
        "## Tarayıcı sürümündeki seken ışık kaydının köşesi, göz boyu ve göz sayısı.",
        f"const LIGHT_FROM := {vec(*start)}", f"const LIGHT_CELL := {vec(*plan.LIGHT_CELL)}", f"const LIGHT_GRID := Vector3i({', '.join(map(str, count))})",
        "## Aynı kaydın bahçe bölümü.",
        f"const YARD_FROM := {vec(*yard_grid()[0])}", f"const YARD_CELL := {vec(*yard_grid()[1])}", f"const YARD_GRID := Vector3i({', '.join(map(str, yard_grid()[2]))})",
        "", "", "## Nokta evin içinde ya da duvarların kalınlığında mı?",
        "static func is_inside(at: Vector3, margin := 0.35) -> bool:",
        "\tif at.y < -0.05 or at.y > HEIGHT:", "\t\treturn false",
        "\tfor area: Rect2 in AREAS.values():", "\t\tif area.grow(margin).has_point(Vector2(at.x, at.z)):", "\t\t\treturn true", "\treturn false",
    ]
    open("game/world/plan.gd", "w", encoding="utf-8").write("\n".join(lines) + "\n")


def cut(rooms):
    """Odaları ikiye ayıran, hiçbirini bölmeyen düz çizgi: (eksen, yer, küçük yandakiler, büyük yandakiler)"""
    for axis in (0, 1):
        for line in sorted({edge for room in rooms for edge in plan.ROOMS[room][axis]}):
            low = [room for room in rooms if plan.ROOMS[room][axis][1] <= line]
            high = [room for room in rooms if plan.ROOMS[room][axis][0] >= line]
            if low and high and len(low) + len(high) == len(rooms):
                return axis, line, low, high
    raise ValueError(rooms)


def blocks(rooms):
    """Odaların kapladığı dikdörtgenler; bitişikler birleşir."""
    x0, x1 = min(plan.ROOMS[r][0][0] for r in rooms), max(plan.ROOMS[r][0][1] for r in rooms)
    z0, z1 = min(plan.ROOMS[r][1][0] for r in rooms), max(plan.ROOMS[r][1][1] for r in rooms)
    area = sum((plan.ROOMS[r][0][1] - plan.ROOMS[r][0][0]) * (plan.ROOMS[r][1][1] - plan.ROOMS[r][1][0]) for r in rooms)
    if abs((x1 - x0) * (z1 - z0) - area) < 1e-6:
        return [(x0, x1, z0, z1)]
    _, _, low, high = cut(rooms)
    return blocks(low) + blocks(high)


def write_shader():
    start, count = light_grid()
    cx, _, cz = plan.LIGHT_CELL

    def cells(room):
        (a, b), (c, d), _ = plan.ROOMS[room]
        return "vec4(%s)" % ", ".join(flat(value) for value in ((a - start[0]) / cx, (c - start[2]) / cz, (b - start[0]) / cx, (d - start[2]) / cz))

    def choose(rooms, depth):
        tab = "\t" * depth
        if len(rooms) == 1:
            return [f"{tab}return {cells(rooms[0])}; // {rooms[0]}"]
        axis, line, low, high = cut(rooms)
        test = f"at.{'xy'[axis]} < {flat(line)}"
        # Küçük yan öteki yandan kısaysa, onun hizasından taşan dış duvar büyük yana aittir.
        ends = [[pick(plan.ROOMS[room][1 - axis][end] for room in some) for end, pick in ((0, min), (1, max))] for some in (low, high)]
        if ends[0][0] > ends[1][0]:
            test += f" && at.{'yx'[axis]} > {flat(ends[0][0] - margin)}"
        if ends[0][1] < ends[1][1]:
            test += f" && at.{'yx'[axis]} < {flat(ends[0][1] + margin)}"
        return [f"{tab}if ({test}) {{", *choose(low, depth + 1), f"{tab}}}", *choose(high, depth)]
    margin = 0.12
    inside = [f"at.x > {flat(a - margin)} && at.x < {flat(b + margin)} && at.y > {flat(c - margin)} && at.y < {flat(d + margin)}" for a, b, c, d in blocks(list(plan.ROOMS))]
    lines = [
        "// Evin ölçüleri. Elle değiştirilmez: tools/ev_sahne.py bu dosyayı tools/blender/house_plan.py'den yazar.", "",
        f"const vec3 ROOM_FROM = vec3({', '.join(map(flat, start))});", f"const vec3 ROOM_CELL = vec3({', '.join(map(flat, plan.LIGHT_CELL))});",
        f"const vec3 ROOM_GRID = vec3({', '.join(map(flat, count))});",
        "// Kaydın bahçe bölümü.",
        *[f"const vec3 YARD_{name} = vec3({', '.join(map(flat, row))});" for name, row in zip(("FROM", "CELL", "GRID"), yard_grid())], "",
        "// Noktanın içinde bulunduğu odanın göz sınırları (x, z). Işık duvarın öte yanına bulaşmasın diye okuma odada kalır.",
        "vec4 room_cells(vec2 at) {", *choose(list(plan.ROOMS), 1), "}", "",
        "// Nokta evin dışında mı? Duvarın yarı kalınlığı içeriden sayılır.",
        "bool is_garden(vec2 at) {", "\treturn !(" + "\n\t\t\t|| ".join(f"({test})" for test in inside) + ");", "}",
    ]
    open("game/world/plan.gdshaderinc", "w", encoding="utf-8").write("\n".join(lines) + "\n")


if __name__ == "__main__":
    write_scene()
    write_plan()
    write_shader()
    print(f"EV: {len(plan.ROOMS)} oda, {len(plan.WINDOWS)} pencere, ışık kaydı {light_grid()[1]}")
