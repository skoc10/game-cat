class_name House
extends Node3D
## Evin tamamı: odalar, kapılar, geçitler ve eşyaların ilk yerleri.
##
## Eşyaların nerede durduğu game/world/rooms/<oda>_items.tscn sahnelerindedir. Ev bu yerleri aklında
## tutar: kırılan, kaybolan ya da görevde gereken eşyayı restore() yerine geri koyar.

## Bir odanın kapısı oyuncunun gözü önünde açıldı; kayıttan devam ederken gelmez.
signal room_opened(room: StringName)

const NAMES: Array[StringName] = [&"salon", &"mutfak", &"hol", &"banyo", &"yatak", &"gizli"]
## Odaların yatay sınırları (x, z).
const AREAS := {
	&"salon": Rect2(-3.0, -2.5, 6.0, 5.0), &"mutfak": Rect2(-3.0, -6.5, 6.0, 4.0), &"hol": Rect2(3.0, -6.5, 2.0, 9.0),
	&"banyo": Rect2(5.0, -4.0, 4.0, 2.5), &"yatak": Rect2(5.0, -1.5, 4.0, 4.0), &"gizli": Rect2(5.0, -6.5, 4.0, 2.5),
}
## Kapı boşluklarının ortası.
const DOORWAYS := {
	&"salon": Vector3(3.0, 0, 0.083), &"mutfak": Vector3(3.0, 0, -4.417), &"banyo": Vector3(5.0, 0, -2.75),
	&"yatak": Vector3(5.0, 0, 0.417), &"gizli": Vector3(5.0, 0, -5.25),
}
## Kedi geçitleri: hangi odaya açıldığı ve yeri.
const PASSAGES := {
	&"mutfak": [&"salon", Vector3(-1.5, 0, -2.5)], &"salon": [&"mutfak", Vector3(-1.5, 0, -2.5)],
	&"banyo": [&"yatak", Vector3(8.0, 0, -1.5)], &"yatak": [&"banyo", Vector3(8.0, 0, -1.5)],
}
const BOUNDS := AABB(Vector3(-3.35, -0.05, -6.85), Vector3(12.7, 2.75, 9.7))
## oda: [yön, cam merkezi, içeri bakan yön, ölçü]
const WINDOWS := [
	[&"salon", Vector3(-3.0, 1.45, -0.55), Vector3.RIGHT, Vector2(1.50, 1.30)], [&"salon", Vector3(-1.95, 1.45, 2.5), Vector3.FORWARD, Vector2(1.40, 1.30)],
	[&"mutfak", Vector3(-0.55, 1.58, -6.5), Vector3.BACK, Vector2(1.40, 1.00)], [&"mutfak", Vector3(-3.0, 1.50, -4.10), Vector3.RIGHT, Vector2(1.20, 1.20)],
	[&"hol", Vector3(4.0, 1.50, -6.5), Vector3.BACK, Vector2(0.90, 1.10)], [&"banyo", Vector3(9.0, 1.60, -2.45), Vector3.LEFT, Vector2(0.90, 0.80)],
	[&"yatak", Vector3(9.0, 1.45, -0.15), Vector3.LEFT, Vector2(1.20, 1.30)], [&"yatak", Vector3(7.60, 1.625, 2.5), Vector3.FORWARD, Vector2(1.50, 0.95)],
]


class Blueprint:
	## Bir eşyanın evdeki asıl yeri ve ayarları.
	var room: StringName
	var file: String
	var name: String
	var parent: NodePath
	var place: Transform3D
	var tint: Color
	var hung: bool
	var grip: int
	var item: Item


var rooms := {}
var doors := {}
var carrier: Carrier
var hamper: Hamper
var pendulum: Pendulum
var lokma: Lokma
var tub: Tap
var sink: Tap
var mirrors: Array[Mirror] = []
## Kırmızı kapıdaki dört asma kilit, anahtarların sırasıyla.
var locks: Array[Item] = []

## "salon/Vazolar/Vazo1" -> Blueprint
var _blueprints := {}
## Görevlerin kullandığı eşyalar: ev bunları kendiliğinden toplamaz.
var _kept := {}
var _tidy_queue: PackedStringArray = []

@onready var daylight: Daylight = $Daylight


func _ready() -> void:
	for i in NAMES.size():
		var name := NAMES[i]
		rooms[name] = get_node("Rooms/" + String(name).capitalize())
		for mesh: MeshInstance3D in get_node("Shell/oda_" + name).find_children("*", "MeshInstance3D"):
			mesh.layers = 1 << (Daylight.SHELL_LAYER + i)
		_fill(name)
		for lamp in rooms[name].get_node("Decor").get_children():
			if lamp.name.begins_with("Lamp"):
				daylight.add_lamp(i, lamp.global_position + Vector3.DOWN * 0.56, name == &"hol")
	for window: Array in WINDOWS:
		daylight.add_window(NAMES.find(window[0]), window[1] + window[2] * 0.07, window[2], window[3])
	for door: Door in $Doors.get_children():
		doors[StringName(door.name)] = door
	daylight.set_shell($Shell)
	daylight.set_time(&"sabah")
	_map_paths()
	_furnish()
	Mischief.hush()


## Yakalanan kedi kutuda ya da sepette mi?
func is_cat_locked_in() -> bool:
	return carrier.locked or hamper.locked


## Kendi işleyişi olan parçalar: taşıma kutusu, çamaşır sepeti, sarkaç, Lokma'nın fanusu.
func _furnish() -> void:
	carrier = Carrier.new()
	add_child(carrier)
	carrier.fit(fixture(&"hol", "TasimaKutusu"))
	hamper = Hamper.new()
	hamper.house = self
	add_child(hamper)
	hamper.fit(fixture(&"banyo", "CamasirSepeti"))
	pendulum = Pendulum.new()
	pendulum.add_child((load("res://assets/house/sarkac.glb") as PackedScene).instantiate())
	pendulum.position = fixture(&"salon", "AyakliSaat").global_position + Vector3(0.0, 1.420, 0.0)
	add_child(pendulum)
	tub = Tap.new()
	tub.profile = [Vector3(0.205, 0.52, 0.17), Vector3(0.390, 0.715, 0.305), Vector3(0.545, 0.745, 0.325)]
	tub.power = 3.2
	add_child(tub)
	tub.fit(fixture(&"banyo", "Kuvet"), AABB(Vector3(0.62, 0.595, -0.12), Vector3(0.22, 0.24, 0.24)), Vector3(0.650, 0.745, 0.0))
	sink = Tap.new()
	sink.profile = [Vector3(0.738, 0.105, 0.075), Vector3(0.770, 0.198, 0.138), Vector3(0.832, 0.228, 0.158)]
	sink.power = 2.6
	sink.fill_seconds = 9.0
	sink.drain_seconds = 12.0
	add_child(sink)
	sink.fit(fixture(&"banyo", "Lavabo"), AABB(Vector3(-0.12, 0.850, -0.255), Vector3(0.24, 0.135, 0.18)), Vector3(0.0, 0.915, -0.082))
	mirrors.append(Mirror.hang(fixture(&"banyo", "Ayna"), Transform3D(Basis.IDENTITY, Vector3(0.0, 0.0, 0.0095)), Vector2(0.524, 0.524)))
	var lean := Basis(Vector3.RIGHT, deg_to_rad(-6.0))
	mirrors.append(Mirror.hang(fixture(&"yatak", "MakyajMasasi"), Transform3D(lean, Vector3(0.0, 1.05, -0.150) + lean.z * 0.0085), Vector2(0.484, 0.564)))
	lokma = Lokma.new()
	add_child(lokma)
	move_lokma(&"salon")


## Kırmızı kapının kilitleri. Yerleri kapi_kilitli modelindeki halkalardır.
const LOCKS: Array[Vector3] = [Vector3(0.640, 0.560, 0.043), Vector3(0.755, 0.560, 0.043), Vector3(0.640, 0.330, 0.043), Vector3(0.755, 0.330, 0.043)]


func hang_locks() -> void:
	var door: Door = doors[&"gizli"]
	for i in LOCKS.size():
		var lock := spawn("asma_kilit", door.global_transform * Transform3D(Basis.IDENTITY, LOCKS[i]), Key.COLORS[i], "house")
		# Anahtarı olmadan yalnızca sallanır.
		lock.hung = true
		lock.grip = 9999
		lock.freeze_mode = RigidBody3D.FREEZE_MODE_STATIC
		lock.freeze = true
		lock.tilted.connect(func(what: Item) -> void: Sfx.play(&"tikirda", what.center(), -4.0))
		locks.append(lock)


## Aynalar kimin için yansıtacak?
func show_mirrors_to(cat: Cat) -> void:
	for mirror in mirrors:
		mirror.cat = cat
		mirror.daylight = daylight


## Nine fanusu her bölümde başka bir odada bırakır.
func move_lokma(room: StringName) -> void:
	if rooms[room].has_node("Marks/Lokma"):
		lokma.move_to(mark(room, "Lokma").global_transform)


## Henüz bulunmamış parlak düğmeleri yerine koyar.
func place_buttons(cat: Cat, on_found: Callable) -> void:
	for room in NAMES:
		if not rooms[room].has_node("Buttons"):
			continue
		for spot in rooms[room].get_node("Buttons").get_children():
			var id := "%s/%s" % [room, spot.name.trim_prefix("Button")]
			if Save.has_button(id):
				continue
			var button := ButtonPickup.new()
			button.id = id
			button.cat = cat
			button.found.connect(on_found)
			spot.add_child(button)


static func button_total() -> int:
	return 40


## Nine'nin yürüyebildiği yerleri duvarlardan ve mobilyalardan çıkarır. Kapılar sayılmaz.
func _map_paths() -> void:
	var mesh := NavigationMesh.new()
	mesh.geometry_parsed_geometry_type = NavigationMesh.PARSED_GEOMETRY_STATIC_COLLIDERS
	mesh.geometry_collision_mask = Layers.HOUSE
	mesh.agent_radius = 0.20
	mesh.agent_height = 1.50
	mesh.agent_max_climb = 0.05
	mesh.cell_size = 0.05
	mesh.cell_height = 0.05
	mesh.filter_baking_aabb = AABB(Vector3(-2.95, -0.2, -6.45), Vector3(11.9, 2.1, 8.9))
	var source := NavigationMeshSourceGeometryData3D.new()
	for part: Node in [$Shell, $Rooms]:
		var some := NavigationMeshSourceGeometryData3D.new()
		NavigationServer3D.parse_source_geometry_data(mesh, some, part)
		source.merge(some)
	NavigationServer3D.bake_from_source_geometry_data(mesh, source)
	# Masa ve dolap üstleri de düz yüzeydir; Nine onlara çıkmaz.
	var corners := mesh.get_vertices()
	var ground: Array[PackedInt32Array] = []
	for i in mesh.get_polygon_count():
		var polygon := mesh.get_polygon(i)
		if corners[polygon[0]].y < 0.15:
			ground.append(polygon)
	mesh.clear_polygons()
	for polygon in ground:
		mesh.add_polygon(polygon)
	$Paths.navigation_mesh = mesh


## Yol haritası ilk fizik karelerinde hazır olur.
func is_ready_to_walk() -> bool:
	return NavigationServer3D.map_get_iteration_id($Paths.get_navigation_map()) > 0


## Nine'nin yürüyeceği yol; ulaşılamıyorsa en yakın noktada biter.
func path_between(from: Vector3, to: Vector3) -> PackedVector3Array:
	return NavigationServer3D.map_get_path($Paths.get_navigation_map(), from, to, true)


func closest_floor(to: Vector3) -> Vector3:
	return NavigationServer3D.map_get_closest_point($Paths.get_navigation_map(), to)


## Odanın hareketli eşyalarını kurar ve yerlerini kaydeder.
func _fill(room: StringName) -> void:
	var items: Node3D = (load("res://game/world/rooms/%s_items.tscn" % room) as PackedScene).instantiate()
	rooms[room].add_child(items)
	for item: Item in items.find_children("*", "Item", true, false):
		var made := Blueprint.new()
		made.room = room
		made.file = item.scene_file_path
		made.name = item.name
		made.parent = rooms[room].get_path_to(item.get_parent())
		made.place = item.transform
		made.tint = item.tint
		made.hung = item.hung
		made.grip = item.grip
		made.item = item
		_blueprints[_key(room, items.get_path_to(item))] = made


func _key(room: StringName, path: String) -> String:
	return "%s/%s" % [room, path]


## Verilen noktanın odası; evin dışındaysa boş.
func room_at(position: Vector3) -> StringName:
	for name: StringName in AREAS:
		if (AREAS[name] as Rect2).has_point(Vector2(position.x, position.z)):
			return name
	return &""


## Evdeki sağlam eşyalar; oda verilirse yalnızca o odaya ait olanlar.
func items(room := &"") -> Array[Item]:
	var found: Array[Item] = []
	for made: Blueprint in _blueprints.values():
		if is_instance_valid(made.item) and not made.item.is_queued_for_deletion() and (room == &"" or made.room == room):
			found.append(made.item)
	return found


## "salon/Vazolar/Vazo1" gibi bir yoldaki eşya; kırıldıysa null.
func item(path: String) -> Item:
	var made: Blueprint = _blueprints[path]
	return made.item if is_instance_valid(made.item) and not made.item.is_queued_for_deletion() else null


## Bir gruptaki (ör. "salon/Vazolar") bütün eşyaların yolları.
func paths_in(group: String) -> PackedStringArray:
	var found: PackedStringArray = []
	for path: String in _blueprints:
		if path.begins_with(group + "/"):
			found.append(path)
	return found


## Eşyanın evdeki asıl yeri (dünya eksenlerinde).
func home_of(path: String) -> Transform3D:
	var made: Blueprint = _blueprints[path]
	return (rooms[made.room].get_node(made.parent) as Node3D).global_transform * made.place


func is_home(path: String, slack := 0.05) -> bool:
	var now := item(path)
	if now == null or now.held:
		return false
	var home := home_of(path)
	return now.global_position.distance_to(home.origin) < slack and now.global_basis.y.angle_to(home.basis.y) < 0.15 \
			and now.global_basis.x.angle_to(home.basis.x) < 0.5


## Eşyayı ilk yerine koyar; kırıldıysa yenisini getirir. Kedinin ağzındakine dokunmaz.
func restore(path: String) -> Item:
	var made: Blueprint = _blueprints[path]
	if is_home(path):
		return made.item
	var old := item(path)
	if old:
		if old.held:
			return old
		old.name = "Eski"
		old.queue_free()
	var fresh: Item = (load(made.file) as PackedScene).instantiate()
	fresh.name = made.name
	fresh.transform = made.place
	fresh.tint = made.tint
	fresh.hung = made.hung
	fresh.grip = made.grip
	fresh.settle_quietly()
	made.item = fresh
	rooms[made.room].get_node(made.parent).add_child(fresh, true)
	return fresh


## Eşyanın yerine başka bir model koyar (ısırılmış pasta gibi). Ev toplanınca eskisi döner.
func swap(path: String, model: String) -> Item:
	var made: Blueprint = _blueprints[path]
	var old := item(path)
	var place := old.global_transform if old else home_of(path)
	if old:
		old.name = "Eski"
		old.queue_free()
	var fresh: Item = (load("res://assets/props/%s.glb" % model) as PackedScene).instantiate()
	fresh.name = made.name
	fresh.tint = made.tint
	rooms[made.room].get_node(made.parent).add_child(fresh, true)
	fresh.global_transform = place
	made.item = fresh
	return fresh


## Eşyayı yerinde olsa bile yenisiyle değiştirir (yamuk tablo düzelir).
func renew(path: String) -> Item:
	var old := item(path)
	if old and old.held:
		return old
	if old:
		old.name = "Eski"
		old.queue_free()
	_blueprints[path].item = null
	return restore(path)


## Görev süresince ev bu eşyaları toplamaz.
func keep(paths: Array, on: bool) -> void:
	for path: String in paths:
		if on:
			_kept[path] = true
		else:
			_kept.erase(path)


## Göreve özel eşya getirir (kaşık, gözlük, anahtar). Evin düzeninde yeri yoktur, toplanırken kaybolmaz.
func spawn(model: String, place: Transform3D, tint := Color(0.98, 0.78, 0.30), folder := "props") -> Item:
	var made: Item = (load("res://assets/%s/%s.glb" % [folder, model]) as PackedScene).instantiate()
	made.tint = tint
	made.transform = place
	add_child(made, true)
	return made


## Kedinin uzağındaki dağınıklığı toplar. Oyuncu görmeden, her seferinde birkaç eşya.
func tidy_unseen(cat: Cat) -> void:
	if _tidy_queue.is_empty():
		var here := room_at(cat.global_position)
		for path: String in _blueprints:
			var made: Blueprint = _blueprints[path]
			if made.room != here and not _kept.has(path) and not is_home(path):
				_tidy_queue.append(path)
		return
	for i in mini(3, _tidy_queue.size()):
		var path := _tidy_queue[-1]
		_tidy_queue.remove_at(_tidy_queue.size() - 1)
		var now := item(path)
		var home := home_of(path).origin
		if _kept.has(path) or (now and now.held) or room_at(cat.global_position) == _blueprints[path].room \
				or cat.global_position.distance_to(home) < 2.5 or (now and cat.global_position.distance_to(now.global_position) < 3.5):
			continue
		restore(path)


## Evin dışına ya da yerin altına kaçan eşya yerine döner; görev eşyası hiç kaybolmaz.
func rescue() -> void:
	for path: String in _blueprints:
		var now := item(path)
		if now and not BOUNDS.has_point(now.global_position):
			restore(path)


## Bütün evi ilk haline getirir.
func reset() -> void:
	Mischief.hush()
	Debris.clear()
	Marks.clear()
	for path: String in _blueprints:
		if not _kept.has(path):
			restore(path)


## Kedinin bulunduğu yerden görünebilecek odaların ışığını açık tutar.
func light_for(eye: Vector3) -> void:
	var here := room_at(eye)
	var seen: PackedInt32Array = []
	for i in NAMES.size():
		var name := NAMES[i]
		var visible := here == name or here == &""
		if name == &"hol" and here != &"":
			visible = visible or is_open(here) and _door_distance(here, eye) < 4.0
		elif here == &"hol":
			visible = visible or is_open(name) and _door_distance(name, eye) < 3.6
		if here in PASSAGES and name == PASSAGES[here][0]:
			visible = visible or eye.distance_to(PASSAGES[here][1]) < 1.3
		if visible:
			seen.append(i)
	daylight.show_rooms(seen)


func _door_distance(room: StringName, from: Vector3) -> float:
	return DOORWAYS[room].distance_to(Vector3(from.x, 0.0, from.z)) if DOORWAYS.has(room) else 0.0


func spot(room: StringName, name: String) -> Spot:
	return rooms[room].get_node("Spots/" + name)


func has_spot(room: StringName, name: String) -> bool:
	return rooms[room].has_node("Spots/" + name)


func mark(room: StringName, name: String) -> Marker3D:
	return rooms[room].get_node("Marks/" + name)


## Yerinde duran eşya: house.fixture(&"salon", "Kanepe")
func fixture(room: StringName, name: String) -> Node3D:
	return rooms[room].get_node(name)


# --- Kapılar ---

func is_open(room: StringName) -> bool:
	return room == &"salon" or room == &"hol" or doors[room].is_open


## Odanın kapısını açar. İki yanı da açık olan kedi geçitleri de açılır.
func open_room(room: StringName, instantly := false) -> void:
	if is_open(room):
		return
	doors[room].open(instantly)
	if room == &"mutfak":
		doors[&"MutfakSalon"].open(instantly)
	if is_open(&"banyo") and is_open(&"yatak"):
		doors[&"BanyoYatak"].open(instantly)
	if not instantly:
		room_opened.emit(room)
