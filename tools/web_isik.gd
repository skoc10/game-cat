extends SceneTree
## Mac sürümünün hesapladığı seken ışığı evin her noktasında ölçer, tarayıcı sürümü için assets/web içine yazar.
## Oda düzeni, lambalar ya da pencereler değişince yeniden çalıştırılır: tools/web_isik.sh
##
## Seken ışık kameranın çevresinde hesaplanır; bu yüzden kamera her odanın ortasında durur ve o yerin noktaları okunur.
## Bahçe de camdan bakan kedinin yerinden ölçülür: her noktasını kendine en yakın duruş okur.

const SCREEN := Vector2i(1920, 1080)
const SIDE := 3
const LAYER := 1 << 19
## Bir duruştan okunan alanın en büyük kenarı (metre).
const REACH := 3.8
## Kameranın yüksekliği: kedinin gözü. Motor seken ışığı kameranın yerine göre biraz farklı hesaplar; bu yükseklikte
## kayıt, yürüyen kedinin gördüğü ışıkla %5 içinde aynıdır. İnsan boyundan alınırsa odalar soğuk ve fazla parlak çıkar.
const EYE := 0.5
## Seken ışığın oturması için beklenen kare: saat ya da odanın lambaları değişince ve aynı odada ilerleyince. Kalan sapma %0,5'ten azdır.
const SETTLE := 130
const SETTLE_NEAR := 80

var main: Node
## Dolabın ya da kanepenin içinde kalan noktalar.
var _solid := {}
## Bahçe ızgarasının evin, ağaçların ve çalıların içinde kalan noktaları.
var _buried := {}
var _paint := ShaderMaterial.new()
var _probes := MultiMeshInstance3D.new()


func _initialize() -> void:
	DisplayServer.window_set_flag(DisplayServer.WINDOW_FLAG_NO_FOCUS, true)
	DisplayServer.window_set_mode(DisplayServer.WINDOW_MODE_WINDOWED)
	DisplayServer.window_set_size(SCREEN)
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	AudioServer.set_bus_mute(0, true)
	_run.call_deferred()


func _go(frames: int) -> void:
	for i in frames:
		await process_frame
		RenderingServer.force_draw(false)


func _run() -> void:
	var save := root.get_node("Save")
	# Aynı anda birkaç kayıt çalışabilir; her birinin deneme kaydı ayrı yerdedir.
	var place := "user://web_isik_%d" % OS.get_process_id()
	save.use(place)
	save.wipe()
	save.opening_seen = true
	save.chapter = 4
	var settings := root.get_node("Settings")
	settings.use_file(place + "/ayar.cfg")
	settings.quality = 2
	main = load("res://game/main.tscn").instantiate()
	root.add_child(main)
	current_scene = main
	await _go(30)
	main.wake_up()
	# Ölçüm ekrandan okunur; üstüne yazı, kutucuk ya da kalp binmesin.
	for layer: CanvasLayer in root.find_children("*", "CanvasLayer", true, false):
		layer.process_mode = Node.PROCESS_MODE_DISABLED
		layer.hide()
	Engine.max_fps = 0
	for room: StringName in [&"mutfak", &"banyo", &"yatak", &"gizli"]:
		main.house.open_room(room, true)
	main.nine.process_mode = Node.PROCESS_MODE_DISABLED
	main.nine.visible = false
	for part: VisualInstance3D in main.cat.find_children("*", "VisualInstance3D", true, false):
		part.layers = 0
	# Yoğun makinede oyun çözünürlüğü kendiliğinden düşürür; kareler birbirine karışır.
	main.sharpness.set_process(false)
	root.use_hdr_2d = true
	root.scaling_3d_mode = Viewport.SCALING_3D_MODE_BILINEAR
	root.scaling_3d_scale = 1.0
	root.msaa_3d = Viewport.MSAA_DISABLED
	var day: Node = main.house.daylight
	var air: Environment = day.get_node("WorldEnvironment").environment
	air.ssao_enabled = false
	air.adjustment_enabled = false
	_make_probes()
	main.add_child(_probes)
	var eye_camera := Camera3D.new()
	eye_camera.cull_mask = main.cat.camera.cull_mask | LAYER
	eye_camera.near = 0.02
	# Seken ışık kameranın çevresinde hesaplanır ama evin kendisinin çizilmesi gerekmez.
	eye_camera.far = 0.06
	main.add_child(eye_camera)
	eye_camera.make_current()
	(day.get_node("Sun") as Light3D).light_cull_mask &= ~LAYER
	for light: Light3D in main.find_children("*", "Light3D", true, false):
		light.light_cull_mask &= ~LAYER
	# Oyun, kedinin görmediği odaların ışığını söndürür; burada hangi odanın yanacağına kamera karar verir.
	main.set_physics_process(false)
	main.cat.process_mode = Node.PROCESS_MODE_DISABLED
	_find_solids()
	_find_buried()

	var times: Array = day.TIMES.keys()
	var wanted := OS.get_cmdline_user_args()
	if not wanted.is_empty():
		times = times.filter(func(name: StringName) -> bool: return wanted.has(String(name)))
	air.tonemap_mode = Environment.TONE_MAPPER_LINEAR
	air.tonemap_exposure = 1.0
	if not await _aim_is_right():
		push_error("kareler ekranda beklenen yerde değil; kayıt yapılmadı")
		quit(1)
		return
	var fields := {}
	var yards := {}
	for name: StringName in times:
		fields[name] = _empty(RoomLight.GRID)
		yards[name] = _empty(RoomLight.YARD_GRID)
	var stations := _stations()
	for name: StringName in times:
		day.set_time(name)
		day._apply(100.0)
		air.tonemap_mode = Environment.TONE_MAPPER_LINEAR
		air.tonemap_exposure = 1.0
		var room: StringName = &""
		for station: Array in stations:
			var eye := Vector3(station[0].x, EYE, station[0].y)
			eye_camera.global_position = eye
			eye_camera.reset_physics_interpolation()
			main.house.light_for(eye)
			_probes.hide()
			await _go(SETTLE if station[2] != room else SETTLE_NEAR)
			room = station[2]
			_probes.show()
			await _go(2)
			_read(root.get_texture().get_image(), station[1], fields[name], air.sdfgi_energy)
			_lay(RoomLight.YARD_FROM, RoomLight.YARD_CELL, RoomLight.YARD_GRID)
			await _go(2)
			_read_yard(root.get_texture().get_image(), station, stations, yards[name], air.sdfgi_energy)
			_lay(RoomLight.FROM, RoomLight.CELL, RoomLight.GRID)
	for name: StringName in times:
		_fill(fields[name], RoomLight.GRID, _solid, func(a: Vector3i, b: Vector3i) -> bool: return _room(a) == _room(b))
		_fill(yards[name], RoomLight.YARD_GRID, _buried, func(_a: Vector3i, _b: Vector3i) -> bool: return true)
		_write(name, fields[name], yards[name])
	save.wipe()
	OS.move_to_trash(ProjectSettings.globalize_path(place))
	print("web ışığı: %d saat, evde %d nokta (%d tanesi eşyanın içinde), bahçede %d nokta (%d tanesi evin ya da ağacın içinde), %.0f sn" % [times.size(),
			_empty(RoomLight.GRID).size() / 6, _solid.size(), _empty(RoomLight.YARD_GRID).size() / 6, _buried.size(), Time.get_ticks_msec() / 1000.0])
	quit()


## Kameranın durduğu yerler, her birinde okunan alan (x, z) ve odası: büyük odalar parçalara bölünür.
static func _stations() -> Array:
	var made := []
	for room: StringName in Plan.AREAS:
		var area: Rect2 = Plan.AREAS[room]
		var count := Vector2i((area.size / REACH).ceil())
		var part := area.size / Vector2(count)
		for i in count.x:
			for j in count.y:
				var corner := area.position + Vector2(i, j) * part
				made.append([corner + part * 0.5, Rect2(corner, part), room])
	return made


static func _empty(grid: Vector3i) -> PackedVector3Array:
	var field: PackedVector3Array = []
	field.resize(grid.x * grid.y * grid.z * 6)
	return field


## Kareleri evin ya da bahçenin ızgarasına dizer.
func _lay(from: Vector3, cell: Vector3, grid: Vector3i) -> void:
	_paint.set_shader_parameter("from", from)
	_paint.set_shader_parameter("cell", cell)
	_paint.set_shader_parameter("grid", grid)
	_probes.multimesh.visible_instance_count = grid.x * grid.y * grid.z * 6


func _make_probes() -> void:
	_paint.shader = load("res://tools/web_isik.gdshader")
	_paint.set_shader_parameter("screen", Vector2(SCREEN))
	_paint.set_shader_parameter("side", float(SIDE))
	_paint.render_priority = 100
	var many := MultiMesh.new()
	many.transform_format = MultiMesh.TRANSFORM_3D
	many.mesh = QuadMesh.new()
	many.instance_count = _empty(RoomLight.GRID).size()
	many.custom_aabb = AABB(Vector3(-50, -50, -50), Vector3(100, 100, 100))
	_probes.multimesh = many
	_probes.material_override = _paint
	_probes.layers = LAYER
	_probes.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_probes.gi_mode = GeometryInstance3D.GI_MODE_DYNAMIC
	_probes.ignore_occlusion_culling = true
	_lay(RoomLight.FROM, RoomLight.CELL, RoomLight.GRID)


## Ekrandan okunan karenin gerçekten istenen nokta ve yön olduğunu sınar: her kare kendi yerini yazar.
## Pencerenin açılması birkaç kare sürebilir; o yüzden bir süre denenir.
func _aim_is_right() -> bool:
	_paint.set_shader_parameter("testing", true)
	var right := false
	for attempt in 40:
		await _go(5)
		var image := root.get_texture().get_image()
		right = image.get_size() == SCREEN
		for i in 400 if right else 0:
			var cell := Vector3i(randi() % RoomLight.GRID.x, randi() % RoomLight.GRID.y, randi() % RoomLight.GRID.z)
			var way := randi() % 6
			var seen := _pixel(image, _index(cell, RoomLight.GRID) + way)
			var away := (Vector3(seen.r, seen.g, seen.b) - Vector3(cell) / 128.0 - Vector3.ONE * way / 1024.0).length()
			if away > 0.0008:
				right = false
				if attempt == 39:
					print("web ışığı: %s noktası, %d yönü yerine %s okundu, ekran %s" % [cell, way, seen, image.get_size()])
				break
		if right:
			break
	_paint.set_shader_parameter("testing", false)
	return right


func _pixel(image: Image, index: int) -> Color:
	var columns := SCREEN.x / SIDE
	return image.get_pixel(index % columns * SIDE + SIDE / 2, index / columns * SIDE + SIDE / 2)


## power: motor saydam yüzeylerde seken ışığın güç çarpanını uygulamaz, burada eklenir.
func _read(image: Image, area: Rect2, field: PackedVector3Array, power: float) -> void:
	for z in RoomLight.GRID.z:
		for x in RoomLight.GRID.x:
			var at := RoomLight.place(Vector3i(x, 0, z))
			if not area.has_point(Vector2(at.x, at.z)):
				continue
			for y in RoomLight.GRID.y:
				var spot := _index(Vector3i(x, y, z), RoomLight.GRID)
				for way in 6:
					var color := _pixel(image, spot + way)
					field[spot + way] = Vector3(color.r, color.g, color.b) * power


## Bahçenin, en yakın duruşu station olan noktaları.
func _read_yard(image: Image, station: Array, stations: Array, field: PackedVector3Array, power: float) -> void:
	for z in RoomLight.YARD_GRID.z:
		for x in RoomLight.YARD_GRID.x:
			var at := _in_yard(Vector3i(x, 0, z))
			var here := Vector2(at.x, at.z)
			if stations.any(func(other: Array) -> bool: return here.distance_squared_to(other[0]) < here.distance_squared_to(station[0])):
				continue
			for y in RoomLight.YARD_GRID.y:
				var spot := _index(Vector3i(x, y, z), RoomLight.YARD_GRID)
				for way in 6:
					var color := _pixel(image, spot + way)
					field[spot + way] = Vector3(color.r, color.g, color.b) * power


static func _in_yard(cell: Vector3i) -> Vector3:
	return RoomLight.YARD_FROM + (Vector3(cell) + Vector3.ONE * 0.5) * RoomLight.YARD_CELL


## Bir nokta ağacın içindeyse yukarı giden ışın önce bir yüzeyin iç yanına çarpar.
func _find_buried() -> void:
	var yard: MeshInstance3D = main.house.find_child("bahce", true, false)
	var faces := yard.mesh.get_faces()
	var shape := yard.mesh.generate_triangle_mesh()
	for z in RoomLight.YARD_GRID.z:
		for x in RoomLight.YARD_GRID.x:
			for y in RoomLight.YARD_GRID.y:
				var at := _in_yard(Vector3i(x, y, z))
				var hidden := Plan.is_inside(Vector3(at.x, 0.0, at.z), 0.12)
				if not hidden:
					var hit := shape.intersect_ray(yard.global_transform.affine_inverse() * at, Vector3.UP)
					if not hit.is_empty():
						var k: int = hit.face_index * 3
						hidden = (faces[k] - faces[k + 2]).cross(faces[k] - faces[k + 1]).y > 0.0
				if hidden:
					_buried[Vector3i(x, y, z)] = true


## Dolabın ya da kanepenin içinde kalan noktalar karanlıktır; onların yerine çevrelerindeki ışık yazılır.
func _find_solids() -> void:
	var space: PhysicsDirectSpaceState3D = main.get_world_3d().direct_space_state
	var ball := SphereShape3D.new()
	ball.radius = 0.02
	var query := PhysicsShapeQueryParameters3D.new()
	query.shape = ball
	query.collision_mask = Layers.HOUSE | Layers.FURNITURE
	for z in RoomLight.GRID.z:
		for y in RoomLight.GRID.y:
			for x in RoomLight.GRID.x:
				query.transform.origin = RoomLight.place(Vector3i(x, y, z))
				if not space.intersect_shape(query, 1).is_empty():
					_solid[Vector3i(x, y, z)] = true


## blind içindeki noktalar karanlıktır; onların yerine çevrelerindeki ışık yazılır. near(a, b): b'nin ışığı a'ya geçer mi?
func _fill(field: PackedVector3Array, grid: Vector3i, blind: Dictionary, near: Callable) -> void:
	var left := blind.duplicate()
	while not left.is_empty():
		var done := {}
		for cell: Vector3i in left:
			var sum: Array[Vector3] = [Vector3.ZERO, Vector3.ZERO, Vector3.ZERO, Vector3.ZERO, Vector3.ZERO, Vector3.ZERO]
			var count := 0
			for step: Vector3i in [Vector3i(1, 0, 0), Vector3i(-1, 0, 0), Vector3i(0, 1, 0), Vector3i(0, -1, 0), Vector3i(0, 0, 1), Vector3i(0, 0, -1)]:
				var next := cell + step
				if left.has(next) or next != next.clamp(Vector3i.ZERO, grid - Vector3i.ONE) or not near.call(cell, next):
					continue
				count += 1
				for way in 6:
					sum[way] += field[_index(next, grid) + way]
			if count > 0:
				done[cell] = true
				for way in 6:
					field[_index(cell, grid) + way] = sum[way] / count
		if done.is_empty():
			break
		for cell: Vector3i in done:
			left.erase(cell)


func _room(cell: Vector3i) -> StringName:
	return main.house.room_at(RoomLight.place(cell))


static func _index(cell: Vector3i, grid: Vector3i) -> int:
	return (cell.x + grid.x * (cell.y + grid.y * cell.z)) * 6


func _write(name: StringName, field: PackedVector3Array, yard: PackedVector3Array) -> void:
	var made := RoomLight.new()
	for z in RoomLight.GRID.z:
		var slice := Image.create(RoomLight.GRID.x, RoomLight.ROWS, false, RoomLight.FORMAT)
		_draw(slice, z, field, RoomLight.GRID, 0)
		_draw(slice, z, yard, RoomLight.YARD_GRID, RoomLight.GRID.y * 6)
		made.data.append_array(slice.get_data())
	ResourceSaver.save(made, "res://assets/web/isik_%s.res" % name, ResourceSaver.FLAG_COMPRESS)


static func _draw(slice: Image, z: int, field: PackedVector3Array, grid: Vector3i, row: int) -> void:
	for y in grid.y:
		for x in grid.x:
			for way in 6:
				var light := field[_index(Vector3i(x, y, z), grid) + way]
				slice.set_pixel(x, row + y + way * grid.y, Color(light.x, light.y, light.z))
