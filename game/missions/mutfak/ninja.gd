extends Arcade
## Pati Ninjası (mini oyun): kedinin önüne fırlayan meyveleri havada patiyle ikiye böl. Acı bibere dokunma!

const SECONDS := 45.0
const PASS := 150
const START := Vector3(1.75, 0.0, -5.15)
const GRAVITY := 3.4
## Meyvelerin boyu evdekilerden büyüktür; oyunda iyi görünsün.
const SIZE := 1.45
const FRUIT := {
	"karpuz": [15, Color(0.94, 0.36, 0.42)], "portakal": [10, Color(1.0, 0.62, 0.24)], "limon": [10, Color(1.0, 0.90, 0.36)],
	"elma": [10, Color(0.98, 0.92, 0.70)], "cilek_tane": [20, Color(0.96, 0.30, 0.44)]}
const HALF := {"karpuz": "karpuz_yari", "portakal": "portakal_yari", "limon": "limon_yari", "elma": "elma_yari", "cilek_tane": "cilek_yari"}


class Flyer:
	var node: Node3D
	var kind: String
	var speed: Vector3
	var spin: Vector3
	var alive := true


var _flyers: Array[Flyer] = []
var _next := 0.0
var _wave := 0
var _models := {}


func begin() -> void:
	for kind: String in FRUIT:
		_models[kind] = load("res://assets/props/%s.glb" % kind)
		_models[HALF[kind]] = load("res://assets/props/%s.glb" % HALF[kind])
	for kind: String in ["aci_biber", "yildiz_para"]:
		_models[kind] = load("res://assets/props/%s.glb" % kind)
	cat.paws.swung.connect(_slash)
	_wait()


func _wait() -> void:
	wait_at(START, func() -> void:
		points = 0
		streak = 0
		_wave = 0
		_next = 0.0
		left = SECONDS
		note("NINJA_KEYS")
		count_in(func() -> void: note()))


func _physics_process(delta: float) -> void:
	for flyer: Flyer in _flyers.duplicate():
		flyer.speed.y -= GRAVITY * delta
		flyer.node.global_position += flyer.speed * delta
		flyer.node.rotation += flyer.spin * delta
		if flyer.node.global_position.y < -0.05 and flyer.speed.y < 0.0:
			if flyer.alive and FRUIT.has(flyer.kind) and playing:
				slip()
			_drop(flyer)
	if not playing or is_done:
		return
	if run_clock(delta):
		_finale()
		return
	_next -= delta
	if _next <= 0.0:
		_send_wave()


## Dalga dalga gelirler; süre ilerledikçe çoğalır, araya biber karışır.
func _send_wave() -> void:
	_wave += 1
	var share := 1.0 - left / SECONDS
	_next = lerpf(1.9, 1.15, share)
	var kinds := FRUIT.keys()
	for i in 1 + int(share * 2.4 + randf()):
		_throw(kinds.pick_random(), i * 0.10)
	if _wave > 3 and randf() < 0.45:
		_throw("aci_biber", 0.15)
	if _wave % 9 == 0:
		_throw("yildiz_para", 0.2)


## Kedinin baktığı yanda, yerden yukarı fırlar; göz hizasının üstüne çıkıp düşer.
func _throw(kind: String, late: float) -> void:
	after(late, func() -> void:
		if not playing:
			return
		var ahead := cat.look_direction().slide(Vector3.UP).normalized()
		var side := ahead.cross(Vector3.UP)
		var across := randf_range(-0.30, 0.30)
		var from := cat.global_position + ahead * randf_range(0.46, 0.60) + side * across
		var peak := randf_range(0.42, 0.68)
		var flyer := _make(kind, from, SIZE)
		flyer.speed = Vector3.UP * sqrt(2.0 * GRAVITY * peak) - side * across * randf_range(0.2, 0.9)
		flyer.spin = Vector3(randf_range(-3, 3), randf_range(-3, 3), randf_range(-3, 3))
		Sfx.play(&"pati_savur", from, -10.0, 0.7))


func _make(kind: String, at: Vector3, size: float) -> Flyer:
	var flyer := Flyer.new()
	flyer.kind = kind
	flyer.node = Node3D.new()
	flyer.node.set_script(load("res://game/world/still.gd"))
	house.add_child(flyer.node)
	flyer.node.show_model(_models[kind])
	flyer.node.scale = Vector3.ONE * size
	flyer.node.global_position = at
	flyer.node.reset_physics_interpolation()
	_flyers.append(flyer)
	return flyer


func _slash() -> void:
	if not playing:
		return
	Sfx.play(&"kilic", cat.eye_position() + cat.look_direction() * 0.3, -5.0)
	var nodes := _flyers.filter(func(one: Flyer) -> bool: return one.alive).map(func(one: Flyer) -> Node3D: return one.node)
	var hit := under_paw(nodes, 0.95, 22.0)
	var cut := 0
	for node: Node3D in hit:
		var flyer: Flyer = _flyers.filter(func(one: Flyer) -> bool: return one.node == node)[0]
		if flyer.kind == "aci_biber":
			_burn(flyer)
			return
		if flyer.kind == "yildiz_para":
			_shine(flyer)
		else:
			_cut(flyer)
			cut += 1
	if cut > 1:
		shout(tr("NINJA_COMBO").format({n = cut}), GREAT)
		Sfx.play(&"kombo", cat.eye_position(), -3.0, 0.8 + 0.12 * cut)
		points += cut * 5


func _cut(flyer: Flyer) -> void:
	flyer.alive = false
	var at := flyer.node.global_position
	var color: Color = FRUIT[flyer.kind][1]
	var across := cat.look_direction().cross(Vector3.UP).normalized()
	for side: float in [1.0, -1.0]:
		var half := _make(HALF[flyer.kind], at + across * side * 0.02, SIZE)
		half.alive = false
		# Kesik yüzleri birbirine bakar.
		half.node.global_basis = Basis.looking_at(-cat.look_direction().slide(Vector3.UP).normalized()) * Basis(Vector3.UP, PI if side > 0.0 else 0.0) * Basis.from_scale(Vector3.ONE * SIZE)
		half.speed = flyer.speed * 0.4 + across * side * randf_range(0.7, 1.1) + Vector3.UP * 0.5
		half.spin = Vector3(randf_range(-4, 4), 0.0, side * randf_range(3, 7))
	Effects.burst(house, at, &"nokta", {
		count = 22, seconds = 0.8, size = 0.035, speed = 1.5, spread = 180.0, gravity = 4.0, colors = [color, color.lightened(0.35)]})
	Effects.burst(house, at, &"leke", {count = 1, seconds = 0.35, size = 0.30, speed = 0.0, gravity = 0.0, color = Color(color, 0.75)})
	Sfx.play(&"meyve", at, 0.0, randf_range(0.9, 1.15))
	gain(int(FRUIT[flyer.kind][0]) + (5 if streak >= 5 else 0), at + Vector3.UP * 0.08, color.darkened(0.1))
	if streak > 0 and streak % 10 == 0:
		shout(tr("GAME_STREAK").format({n = streak}), GREAT)
	_drop(flyer)


func _burn(flyer: Flyer) -> void:
	flyer.alive = false
	var at := flyer.node.global_position
	Effects.burst(house, at, &"nokta", {
		count = 40, seconds = 0.8, size = 0.06, speed = 1.7, spread = 180.0, gravity = -0.6, damping = 1.0, bright = true,
		colors = [Color(1.0, 0.42, 0.20), Color(1.0, 0.75, 0.25), Color(0.95, 0.25, 0.22)]})
	Sfx.play(&"tisla", at, -4.0, 1.2)
	shout("NINJA_HOT", BAD)
	slip(20)
	_drop(flyer)


## Altın yıldız süre kazandırır.
func _shine(flyer: Flyer) -> void:
	flyer.alive = false
	var at := flyer.node.global_position
	left += 3.0
	Sfx.play(&"yildiz", at, 0.0)
	Effects.burst(house, at, &"yildiz", {count = 12, seconds = 0.8, size = 0.06, speed = 1.3, spread = 180.0, gravity = 1.0, color = Color(1.0, 0.82, 0.38), bright = true})
	Effects.words(house, at, tr("GAME_TIME").format({n = 3}), GOOD, 0.09)
	_drop(flyer)


func _drop(flyer: Flyer) -> void:
	flyer.node.queue_free()
	_flyers.erase(flyer)


func _finale() -> void:
	playing = false
	note()
	Sfx.play(&"bitti", cat.eye_position(), -3.0)
	if points >= PASS:
		finish()
		return
	shout(tr("GAME_NEEDED").format({n = PASS}), BAD)
	story.retry(self)
	after(2.0, _wait)


func record() -> float:
	return maxf(1.0, points)


func end() -> void:
	playing = false
	for flyer: Flyer in _flyers.duplicate():
		_drop(flyer)


func focus() -> Vector3:
	return cat.eye_position() + cat.look_direction() * 0.5


func where() -> Array[Vector3]:
	return [] if playing else [START + Vector3.UP * 0.24]
