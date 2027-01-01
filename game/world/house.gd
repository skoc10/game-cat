class_name House
extends Node3D
## Evin tamamı: odalar, kapılar, geçitler ve eşyaların ilk yerleri.
##
## Eşyaların nerede durduğu game/world/rooms/<oda>_items.tscn sahnelerindedir. Ev bu yerleri aklında
## tutar: kırılan, kaybolan ya da görevde gereken eşyayı restore() yerine geri koyar.

## Bir odanın kapısı oyuncunun gözü önünde açıldı; kayıttan devam ederken gelmez.
signal room_opened(room: StringName)

const NAMES := Plan.ROOMS
const AREAS := Plan.AREAS
const DOORWAYS := Plan.DOORWAYS
const PASSAGES := Plan.PASSAGES
## Kapı boşluğunun yarı eni.
const DOOR_HALF := 0.42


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
var piano: Piano
var pool: BallPool
var trampoline: Trampoline
var wheel: CatWheel
var robot: Robot
var fridge: Fridge
var dryer: Dryer
var scale_: WeighScale
var bed: SpringBed
var laptop: Laptop
var music_box: MusicBox
var cuckoo: Cuckoo
var claw: ClawMachine
var bells: Array[Bell] = []
var toys: Array[Toy] = []
var mirrors: Array[Mirror] = []
## Her odadaki kalpli kapı: duvarın içinde yaşayan Fındık'ın evi.
var mouse_doors: Dictionary[StringName, MouseDoor] = {}
## Kırmızı kapıdaki dört asma kilit, anahtarların sırasıyla.
var locks: Array[Item] = []

## "salon/Vazolar/Vazo1" -> Blueprint
var _blueprints := {}
## Görevlerin kullandığı eşyalar: ev bunları kendiliğinden toplamaz.
var _kept := {}
var _tidy_queue: PackedStringArray = []
## Yerinde ev arkadaşı durduğu için bekleyen eşyalar.
var _waiting := {}
## Ayağının altına eşya konmayacak kişi.
var housemate: Node3D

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
	for window: Array in Plan.WINDOWS:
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


## Kendi işleyişi olan parçalar: taşıma kutusu, çamaşır sepeti, sarkaç, oyuncaklar, Lokma'nın fanusu.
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
	piano = _set_up(Piano.new(), &"kedi", "Piyano")
	pool = _set_up(BallPool.new(), &"kedi", "Havuz")
	trampoline = _set_up(Trampoline.new(), &"kedi", "Trambolin")
	wheel = _set_up(CatWheel.new(), &"kedi", "Teker")
	robot = _set_up(Robot.new(), &"salon", "RobotSupurge")
	fridge = _set_up(Fridge.new(), &"mutfak", "Buzdolabi")
	dryer = _set_up(Dryer.new(), &"banyo", "FonMakinesi")
	scale_ = _set_up(WeighScale.new(), &"banyo", "Baskul")
	bed = _set_up(SpringBed.new(), &"yatak", "Yatak")
	laptop = _set_up(Laptop.new(), &"yatak", "Laptop")
	music_box = _set_up(MusicBox.new(), &"yatak", "MuzikKutusu")
	cuckoo = _set_up(Cuckoo.new(), &"yatak", "GugukluSaat")
	claw = _set_up(ClawMachine.new(), &"hol", "PenceMakinesi")
	for i in 3:
		bells.append(_set_up(Bell.new(), &"kedi", "Canlar/Can%d" % (i + 1)))
	for room in NAMES:
		if rooms[room].has_node("FindikKapisi"):
			mouse_doors[room] = _open_mouse_door(room)
	Painting.hang_saved(self)
	lokma = Lokma.new()
	add_child(lokma)
	move_lokma(&"salon")


## Oyuncağı mobilyasının yerine kurar.
func _set_up(toy: Toy, room: StringName, piece: String) -> Toy:
	toy.house = self
	toy.base = fixture(room, piece)
	add_child(toy)
	toy.global_transform = toy.base.global_transform
	toy.fit()
	toys.append(toy)
	return toy


## Fındık'ın kapısını yerine takar. Konuşma ekranı oyunu durdurur, Fındık o sırada da dışarı çıkıp el sallar.
func _open_mouse_door(room: StringName) -> MouseDoor:
	var door := MouseDoor.new()
	door.process_mode = Node.PROCESS_MODE_ALWAYS
	add_child(door)
	door.fit(fixture(room, "FindikKapisi"))
	return door


## Oyuncakları ve Fındık'ın kapılarını kediyle tanıştırır.
func play_with(cat: Cat) -> void:
	for toy in toys:
		toy.cat = cat
		toy.meet()
	for door: MouseDoor in mouse_doors.values():
		door.watch(cat)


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


# --- Fındık ---

## Kapının feneri yanıp söner: Fındık orada oyuncuyu bekliyor.
func call_findik(room: StringName, on: bool) -> void:
	if mouse_doors.has(room):
		mouse_doors[room].alert = on


## Kapının önü; pati izleri oraya götürür.
func findik_at(room: StringName) -> Vector3:
	var door := mouse_doors.get(room) as MouseDoor
	return door.global_transform * Vector3(0.0, 0.16, 0.06) if door else Vector3.INF


## Bu odanın kapısı açılır, Fındık dışarı çıkar; öteki kapılardaki evine girer.
func greet_findik(room: StringName) -> void:
	for other in mouse_doors:
		if other == room:
			mouse_doors[other].come_out()
		elif mouse_doors[other].state == MouseDoor.State.OUT:
			mouse_doors[other].go_home()


## Dışarıdaki Fındık aranan yeri eliyle gösterir.
func point_findik(point: Vector3) -> void:
	for room in mouse_doors:
		if mouse_doors[room].state == MouseDoor.State.OUT and point.is_finite():
			mouse_doors[room].findik.point_to(point)


static func button_total() -> int:
	return 48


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
	# Dış duvarların içinde kalan yer; kat yüksekliğinin üstü sayılmaz.
	mesh.filter_baking_aabb = AABB(Plan.EXTENT.position + Vector3(0.05, -0.2, 0.05), Vector3(Plan.EXTENT.size.x - 0.1, 2.1, Plan.EXTENT.size.z - 0.1))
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
func restore(path: String, slack := 0.05) -> Item:
	var made: Blueprint = _blueprints[path]
	if is_home(path, slack):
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
				or cat.global_position.distance_to(home) < 2.5 or (now and cat.global_position.distance_to(now.global_position) < 3.5) \
				or _is_taken(path):
			continue
		restore(path)


## Evin dışına ya da yerin altına kaçan eşya yerine döner; görev eşyası hiç kaybolmaz.
func rescue() -> void:
	for path: String in _blueprints:
		var now := item(path)
		# Görev bu arada eşyayı aldıysa yerine dönmesi beklenmez.
		if _kept.has(path):
			_waiting.erase(path)
		if (_waiting.has(path) or now and not Plan.is_inside(now.global_position)) and not _is_taken(path):
			_waiting.erase(path)
			restore(path)


## Eşyanın yerinde ev arkadaşı mı duruyor? Oraya konan eşya, ayağıyla döşemenin arasında sıkışır.
func _is_taken(path: String) -> bool:
	if housemate == null or not housemate.is_visible_in_tree():
		return false
	var away := home_of(path).origin - housemate.global_position
	return away.y < 1.5 and Vector2(away.x, away.z).length() < 0.42


## Bütün evi ilk haline getirir.
func reset() -> void:
	Mischief.hush()
	Debris.clear()
	Marks.clear()
	for path: String in _blueprints:
		if _kept.has(path):
			continue
		if _is_taken(path):
			_waiting[path] = true
			continue
		# Biraz kaymış kitap yerinde sayılıp bırakılırsa, yerine dönen komşusunu iter.
		restore(path, 0.006)


## Kedinin bulunduğu yerden görünebilecek odaların ışığını açık tutar.
func light_for(eye: Vector3) -> void:
	var here := room_at(eye)
	var seen: PackedInt32Array = []
	for i in NAMES.size():
		var name := NAMES[i]
		var visible := here == name or here == &""
		if name == &"hol" and here in DOORWAYS:
			visible = visible or is_open(here) and _door_distance(here, eye) < 5.0
		elif here == &"hol" and name in DOORWAYS:
			visible = visible or is_open(name) and _door_distance(name, eye) < 4.0
		if here in PASSAGES and name == PASSAGES[here][0]:
			visible = visible or eye.distance_to(PASSAGES[here][1]) < 1.3
		# Kemerin iki yanı hep birbirini görür; holün kapısı da kemerle aynı hizadadır.
		if here in Plan.ARCHES and name == Plan.ARCHES[here][0]:
			visible = true
		elif name == &"kedi" and here == &"hol":
			visible = visible or _door_distance(&"salon", eye) < 4.0
		elif name == &"hol" and here == &"kedi":
			visible = visible or absf(eye.z - DOORWAYS[&"salon"].z) < 1.1
		if visible or _sees_across(here, name, eye):
			seen.append(i)
	daylight.show_rooms(seen)


## Holün iki yanındaki açık kapılardan, bir odadan karşıdaki odanın içi görünüyor mu?
func _sees_across(here: StringName, name: StringName, eye: Vector3) -> bool:
	if not (here in DOORWAYS and name in DOORWAYS and is_open(here) and is_open(name)):
		return false
	var near: Vector3 = DOORWAYS[here]
	var far: Vector3 = DOORWAYS[name]
	if is_equal_approx(near.x, far.x):
		return false
	# Yakın kapıdan geçen bakış, uzak kapının duvarına varınca ne kadar açılır ve nereye düşer?
	var spread := absf(far.x - eye.x) / maxf(absf(near.x - eye.x), 0.05)
	var middle := eye.z + (near.z - eye.z) * spread
	return absf(middle - far.z) < DOOR_HALF * (spread + 1.0)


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
	return not doors.has(room) or doors[room].is_open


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
