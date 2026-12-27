extends SceneTree
## Mac sürümünün hesapladığı seken ışığı evin her noktasında ölçer, tarayıcı sürümü için assets/web içine yazar.
## Oda düzeni, lambalar ya da pencereler değişince yeniden çalıştırılır: tools/web_isik.sh
##
## Seken ışık kameranın çevresinde hesaplanır; bu yüzden kamera her odanın ortasında durur ve o yerin noktaları okunur.

const SCREEN := Vector2i(1920, 1080)
const SIDE := 4
const LAYER := 1 << 19
## Kameranın durduğu yer ve orada okunan alan (x, z).
const STATIONS := [
	[Vector2(-1.5, 0.0), Rect2(-3.0, -2.5, 3.0, 5.0)], [Vector2(1.5, 0.0), Rect2(0.0, -2.5, 3.0, 5.0)],
	[Vector2(-1.5, -4.5), Rect2(-3.0, -6.5, 3.0, 4.0)], [Vector2(1.5, -4.5), Rect2(0.0, -6.5, 3.0, 4.0)],
	[Vector2(4.0, -5.0), Rect2(3.0, -6.5, 2.0, 3.0)], [Vector2(4.0, -2.0), Rect2(3.0, -3.5, 2.0, 3.0)], [Vector2(4.0, 1.0), Rect2(3.0, -0.5, 2.0, 3.0)],
	[Vector2(7.0, -2.75), Rect2(5.0, -4.0, 4.0, 2.5)], [Vector2(7.0, 0.5), Rect2(5.0, -1.5, 4.0, 4.0)], [Vector2(7.0, -5.25), Rect2(5.0, -6.5, 4.0, 2.5)],
]
## Ölçülen ışığın Mac sürümünün kendi resmine oranı: oda, yön (RoomLight.WAYS sırasıyla) ve renk başına. 36 noktadan iki
## ayrı saatte çekilen resimler karşılaştırılarak bulundu; motor seken ışığı kaba gözlerle hesapladığı için bire bir değildir.
const SHARES := {
	&"banyo": [Vector3(0.91, 0.90, 0.92), Vector3(1.02, 1.00, 0.99), Vector3(0.96, 0.95, 0.95), Vector3(1.05, 1.01, 1.07), Vector3(0.97, 0.95, 0.97), Vector3(1.02, 0.99, 0.98)],
	&"hol": [Vector3(1.05, 1.09, 1.12), Vector3(1.04, 1.06, 1.12), Vector3(1.03, 1.03, 1.05), Vector3(0.89, 0.88, 1.04), Vector3(1.08, 1.05, 1.07), Vector3(0.96, 0.96, 1.00)],
	&"mutfak": [Vector3(0.87, 0.92, 0.96), Vector3(0.93, 0.95, 0.96), Vector3(1.05, 1.05, 1.05), Vector3(0.86, 0.88, 0.91), Vector3(1.09, 1.08, 1.12), Vector3(0.89, 0.91, 0.92)],
	&"salon": [Vector3(1.13, 1.14, 1.13), Vector3(1.06, 1.05, 1.06), Vector3(1.01, 1.02, 1.05), Vector3(0.92, 0.98, 1.07), Vector3(1.06, 1.07, 1.10), Vector3(1.11, 1.14, 1.18)],
	&"yatak": [Vector3(1.07, 1.10, 1.15), Vector3(1.05, 1.06, 1.05), Vector3(0.97, 0.98, 0.99), Vector3(0.98, 0.96, 0.94), Vector3(1.04, 1.01, 1.01), Vector3(1.02, 1.01, 1.00)],
}
## Mutfağın yerine (en alttaki iki göz) yukarıdan gelen ışığın payı.
const KITCHEN_FLOOR := Vector3(0.83, 0.83, 0.82)
## Işık değişince hesabın oturması için beklenen kare.
const SETTLE := 60

var main: Node
var _solid := {}
var _paint := ShaderMaterial.new()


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
	main.hud.hide()
	Engine.max_fps = 0
	for room: StringName in [&"mutfak", &"banyo", &"yatak", &"gizli"]:
		main.house.open_room(room, true)
	main.nine.process_mode = Node.PROCESS_MODE_DISABLED
	main.nine.visible = false
	for part: VisualInstance3D in main.cat.find_children("*", "VisualInstance3D", true, false):
		part.layers = 0
	root.use_hdr_2d = true
	root.scaling_3d_mode = Viewport.SCALING_3D_MODE_BILINEAR
	root.scaling_3d_scale = 1.0
	root.msaa_3d = Viewport.MSAA_DISABLED
	var day: Node = main.house.daylight
	var air: Environment = day.get_node("WorldEnvironment").environment
	air.ssao_enabled = false
	var probes := _make_probes()
	main.add_child(probes)
	var eye_camera := Camera3D.new()
	eye_camera.cull_mask = main.cat.camera.cull_mask | LAYER
	eye_camera.near = 0.02
	main.add_child(eye_camera)
	eye_camera.make_current()
	(day.get_node("Sun") as Light3D).light_cull_mask &= ~LAYER
	for light: Light3D in main.find_children("*", "Light3D", true, false):
		light.light_cull_mask &= ~LAYER
	# Oyun, kedinin görmediği odaların ışığını söndürür; burada hangi odanın yanacağına kamera karar verir.
	main.set_physics_process(false)
	main.cat.process_mode = Node.PROCESS_MODE_DISABLED
	_find_solids()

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
	for name: StringName in times:
		var field: PackedVector3Array = []
		field.resize(RoomLight.GRID.x * RoomLight.GRID.y * RoomLight.GRID.z * 6)
		fields[name] = field
	for station: Array in STATIONS:
		var eye := Vector3(station[0].x, 1.2, station[0].y)
		eye_camera.global_position = eye
		eye_camera.reset_physics_interpolation()
		main.house.light_for(eye)
		await _go(20)
		for name: StringName in times:
			day.set_time(name)
			day._apply(100.0)
			await _go(SETTLE)
			air.tonemap_mode = Environment.TONE_MAPPER_LINEAR
			air.tonemap_exposure = 1.0
			await _go(2)
			_read(root.get_texture().get_image(), station[1], fields[name], air.sdfgi_energy)
	for name: StringName in times:
		_fill_solids(fields[name])
		_write(name, fields[name])
	save.wipe()
	OS.move_to_trash(ProjectSettings.globalize_path(place))
	print("web ışığı: %d saat, %d nokta, %d nokta eşyanın içinde, %.0f sn" % [times.size(), RoomLight.GRID.x * RoomLight.GRID.y * RoomLight.GRID.z, _solid.size(), Time.get_ticks_msec() / 1000.0])
	quit()


func _make_probes() -> MultiMeshInstance3D:
	_paint.shader = load("res://tools/web_isik.gdshader")
	_paint.set_shader_parameter("from", RoomLight.FROM)
	_paint.set_shader_parameter("cell", RoomLight.CELL)
	_paint.set_shader_parameter("grid", RoomLight.GRID)
	_paint.set_shader_parameter("screen", Vector2(SCREEN))
	_paint.set_shader_parameter("side", float(SIDE))
	_paint.render_priority = 100
	var many := MultiMesh.new()
	many.transform_format = MultiMesh.TRANSFORM_3D
	many.mesh = QuadMesh.new()
	many.instance_count = RoomLight.GRID.x * RoomLight.GRID.y * RoomLight.GRID.z * 6
	many.custom_aabb = AABB(Vector3(-50, -50, -50), Vector3(100, 100, 100))
	var made := MultiMeshInstance3D.new()
	made.multimesh = many
	made.material_override = _paint
	made.layers = LAYER
	made.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	made.gi_mode = GeometryInstance3D.GI_MODE_DYNAMIC
	made.ignore_occlusion_culling = true
	return made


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
			var seen := _pixel(image, _index(cell) + way)
			var away := (Vector3(seen.r, seen.g, seen.b) - Vector3(cell) / 64.0 - Vector3.ONE * way / 512.0).length()
			if away > 0.0015:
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
				var spot := _index(Vector3i(x, y, z))
				for way in 6:
					var color := _pixel(image, spot + way)
					field[spot + way] = Vector3(color.r, color.g, color.b) * power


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


func _fill_solids(field: PackedVector3Array) -> void:
	var left := _solid.duplicate()
	while not left.is_empty():
		var done := {}
		for cell: Vector3i in left:
			var room: StringName = _room(cell)
			var sum: Array[Vector3] = [Vector3.ZERO, Vector3.ZERO, Vector3.ZERO, Vector3.ZERO, Vector3.ZERO, Vector3.ZERO]
			var count := 0
			for step: Vector3i in [Vector3i(1, 0, 0), Vector3i(-1, 0, 0), Vector3i(0, 1, 0), Vector3i(0, -1, 0), Vector3i(0, 0, 1), Vector3i(0, 0, -1)]:
				var next := cell + step
				if left.has(next) or next.y < 0 or next.y >= RoomLight.GRID.y or _room(next) != room:
					continue
				count += 1
				for way in 6:
					sum[way] += field[_index(next) + way]
			if count > 0:
				done[cell] = true
				for way in 6:
					field[_index(cell) + way] = sum[way] / count
		if done.is_empty():
			break
		for cell: Vector3i in done:
			left.erase(cell)


func _room(cell: Vector3i) -> StringName:
	return main.house.room_at(RoomLight.place(cell))


static func _index(cell: Vector3i) -> int:
	return (cell.x + RoomLight.GRID.x * (cell.y + RoomLight.GRID.y * cell.z)) * 6


func _write(name: StringName, field: PackedVector3Array) -> void:
	var made := RoomLight.new()
	for z in RoomLight.GRID.z:
		var slice := Image.create(RoomLight.GRID.x, RoomLight.GRID.y * 6, false, RoomLight.FORMAT)
		for y in RoomLight.GRID.y:
			for x in RoomLight.GRID.x:
				var room := _room(Vector3i(x, y, z))
				for way in 6:
					var light := field[_index(Vector3i(x, y, z)) + way]
					if SHARES.has(room):
						light *= KITCHEN_FLOOR if room == &"mutfak" and way == 2 and y < 2 else SHARES[room][way]
					slice.set_pixel(x, y + way * RoomLight.GRID.y, Color(light.x, light.y, light.z))
		made.data.append_array(slice.get_data())
	ResourceSaver.save(made, "res://assets/web/isik_%s.res" % name, ResourceSaver.FLAG_COMPRESS)
