extends Arcade
## Kedi Parkuru (mini oyun): on iki bayrağa sırayla koş. Tezgâhtan masaya, salondan duvardaki delikten kedi odasına.
## Az süre iyidir.

const START := Vector3(-2.25, 0.0, -6.15)
## Bayrakların yeri: x, aramaya başlanan yükseklik, z. Bayrak altındaki ilk yüzeyin boş bir noktasına dikilir.
const FLAGS: Array[Vector3] = [
	Vector3(-1.55, 1.10, -7.45), Vector3(2.15, 1.10, -7.42), Vector3(-0.10, 1.00, -5.35), Vector3(0.35, 0.70, -3.04),
	Vector3(-1.78, 1.00, -0.92), Vector3(0.62, 0.72, 1.46), Vector3(-3.60, 0.80, -0.55), Vector3(-3.78, 1.80, -1.45),
	Vector3(-6.35, 1.90, -2.04), Vector3(-8.30, 1.70, -2.03), Vector3(-9.00, 1.32, -0.95), Vector3(-8.10, 0.40, 2.46)]
const REACH := 0.33
const NOW := Color(1.0, 0.45, 0.60)
const SOON := Color(0.62, 0.80, 0.98)

var time := 0.0

var _at: Array[Vector3] = []
var _flag: Node3D
var _next_flag: Node3D
var _arrow: Sprite3D


func begin() -> void:
	goal = FLAGS.size()
	_wait()


func _wait() -> void:
	wait_at(START, func() -> void:
		_at.assign(FLAGS.map(_free_spot))
		count = 0
		time = 0.0
		note("PARKUR_KEYS")
		_show_flags()
		count_in(func() -> void: after(4.0, note)))


## Verilen yerin altındaki yüzeyde, eşyaların arasında kalan ilk boş nokta.
func _free_spot(near: Vector3) -> Vector3:
	var space := house.get_world_3d().direct_space_state
	var solid := Layers.HOUSE | Layers.FURNITURE
	var ball := PhysicsShapeQueryParameters3D.new()
	var shape := SphereShape3D.new()
	shape.radius = 0.075
	ball.shape = shape
	ball.collision_mask = solid | Layers.ITEM
	var found := near
	for ring in 5:
		for step in (1 if ring == 0 else 8):
			var from := near + Vector3(cos(step * TAU / 8.0), 0.0, sin(step * TAU / 8.0)) * ring * 0.075
			var hit := space.intersect_ray(PhysicsRayQueryParameters3D.create(from, from + Vector3.DOWN * 1.2, solid))
			if hit.is_empty() or hit.normal.y < 0.8:
				continue
			if found == near:
				found = hit.position
			ball.transform.origin = hit.position + Vector3.UP * 0.10
			if absf(hit.position.y - found.y) < 0.08 and space.intersect_shape(ball, 1).is_empty():
				return hit.position
	return found


func _show_flags() -> void:
	for old: Node3D in [_flag, _next_flag]:
		if is_instance_valid(old):
			old.queue_free()
	_flag = _plant(_at[count], NOW, 1.35)
	_next_flag = _plant(_at[count + 1], SOON, 0.9) if count + 1 < goal else null
	var glitter := Effects.stream(_flag, _at[count] + Vector3.UP * 0.16, &"parilti", {
		count = 14, seconds = 1.2, size = 0.07, speed = 0.2, spread = 40.0, gravity = -0.10, box = Vector3(0.09, 0.12, 0.09), color = Color(1.0, 0.82, 0.45), bright = true})
	glitter.local_coords = false
	# Duvarların ardından da görünen küçük ok.
	_arrow = Sprite3D.new()
	_arrow.texture = load(Effects.FOLDER % "yildiz")
	_arrow.pixel_size = 0.00016
	_arrow.fixed_size = true
	_arrow.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	_arrow.no_depth_test = true
	_arrow.modulate = Color(1.0, 0.80, 0.34, 0.95)
	_flag.add_child(_arrow)
	_arrow.global_position = _at[count] + Vector3.UP * 0.40


func _plant(at: Vector3, color: Color, size: float) -> Node3D:
	var flag := Node3D.new()
	flag.set_script(load("res://game/world/still.gd"))
	house.add_child(flag)
	flag.show_model(load("res://assets/props/bayrak.glb"), color)
	flag.global_position = at
	flag.scale = Vector3.ONE * size
	flag.rotation.y = randf_range(-0.6, 0.6)
	flag.reset_physics_interpolation()
	return flag


func _physics_process(delta: float) -> void:
	if not playing or is_done:
		return
	var before := int(time)
	time += delta
	if int(time) != before:
		progressed.emit(self)
	if is_instance_valid(_flag):
		_flag.rotation.y += delta * 1.6
	var away := cat.global_position + Vector3.UP * 0.12 - (_at[count] + Vector3.UP * 0.12)
	if Vector2(away.x, away.z).length() < REACH and absf(away.y) < 0.38:
		_take()


func _take() -> void:
	var at := _at[count] + Vector3.UP * 0.2
	Sfx.play(&"bayrak", at, -1.0, 0.85 + 0.03 * count)
	Sfx.play(&"kombo", at, -6.0, 0.8 + 0.06 * count)
	Effects.burst(house, at, &"yildiz", {count = 9, seconds = 0.7, size = 0.06, speed = 1.2, spread = 180.0, gravity = 1.0, color = Color(1.0, 0.82, 0.40), bright = true})
	if count + 1 < goal:
		count += 1
		shout("%d/%d" % [count, goal], GOOD)
		_show_flags()
		progressed.emit(self)
		return
	playing = false
	Effects.confetti(house, at + Vector3.UP * 0.3, 80)
	shout(tr("RECORD_SECONDS").format({n = roundi(time)}), GREAT)
	finish()


func score() -> String:
	return tr("PARKUR_SCORE").format({n = count, of = goal, time = int(time)}) if playing else ""


func record() -> float:
	return maxf(1.0, 1000.0 - time)


func end() -> void:
	playing = false
	for old: Node3D in [_flag, _next_flag]:
		if is_instance_valid(old):
			old.queue_free()


func focus() -> Vector3:
	return _at[mini(count, goal - 1)] if _at else START


## Bayrakların kendi işaretleri vardır; koşudan önce başlangıç gösterilir.
func where() -> Array[Vector3]:
	return [] if _at else [START + Vector3.UP * 0.24]
