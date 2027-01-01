extends Mission
## Pat Pat Balon: salonda ve kedi odasında süzülen sekiz balonu patiyle ya da dişle patlat.

const PLACES: Array[Vector3] = [
	Vector3(-6.00, 1.05, 1.30), Vector3(-7.45, 1.85, 1.18), Vector3(-6.10, 1.10, -1.25), Vector3(-8.30, 0.85, 0.40),
	Vector3(-3.20, 1.30, -0.55), Vector3(0.54, 1.25, 1.46), Vector3(-1.78, 1.40, -0.92), Vector3(1.85, 1.15, -0.55),
]
const COLORS: Array[Color] = [Color(1.0, 0.52, 0.62), Color(1.0, 0.80, 0.40), Color(0.52, 0.82, 0.70), Color(0.50, 0.74, 1.0), Color(0.76, 0.62, 0.98)]

var _balloons: Array[Item] = []
var _anchors := {}
var _time := 0.0


func begin() -> void:
	goal = PLACES.size()
	for i in PLACES.size():
		var balloon := house.spawn("balon", Transform3D(Basis(Vector3.UP, i * 1.7), PLACES[i]), COLORS[i % COLORS.size()])
		balloon.gravity_scale = 0.0
		balloon.linear_damp = 1.8
		balloon.angular_damp = 3.0
		balloon.can_sleep = false
		_balloons.append(balloon)
		_anchors[balloon] = PLACES[i]
	cat.paws.swatted.connect(_on_touched)
	cat.mouth.grabbed.connect(_on_touched)


## Balonlar yerlerinin çevresinde yavaşça süzülür; itilen balon geri gelir.
func _physics_process(delta: float) -> void:
	_time += delta
	for i in _balloons.size():
		var balloon := _balloons[i]
		if not is_instance_valid(balloon) or balloon.held:
			continue
		var home: Vector3 = _anchors[balloon] + Vector3(sin(_time * 0.7 + i) * 0.07, sin(_time * 1.1 + i * 2.0) * 0.06, cos(_time * 0.6 + i) * 0.07)
		var pull := (home - balloon.global_position) * 2.6 - balloon.linear_velocity * 0.6
		balloon.apply_central_force(pull.limit_length(3.0) * balloon.mass)
		# İp aşağıda kalır.
		balloon.apply_torque(balloon.global_basis.y.cross(Vector3.UP) * 0.004)


func _on_touched(body: RigidBody3D) -> void:
	if body in _balloons:
		_pop.call_deferred(body)


func _pop(balloon: Item) -> void:
	if not is_instance_valid(balloon) or not balloon in _balloons or is_done:
		return
	_balloons.erase(balloon)
	if balloon.held:
		cat.mouth.drop()
	var at := balloon.global_position
	Sfx.play(&"balon", at, -1.0, 0.9 + 0.06 * count)
	Effects.burst(house, at, &"nokta", {
		count = 34, seconds = 0.9, size = 0.045, speed = 2.2, spread = 180.0, gravity = 3.0, damping = 1.2, bright = true,
		colors = [balloon.tint, balloon.tint.lightened(0.4), Color(1.0, 0.98, 0.92)]})
	Effects.burst(house, at, &"yildiz", {
		count = 6, seconds = 0.9, size = 0.07, speed = 1.0, spread = 180.0, gravity = 0.4, color = Color(1.0, 0.84, 0.42), bright = true})
	Mischief.report(&"popped", balloon, at, 0.5, true)
	balloon.queue_free()
	add()


func end() -> void:
	for balloon in _balloons:
		if is_instance_valid(balloon):
			balloon.queue_free()


func focus() -> Vector3:
	return cat.eye_position() + cat.look_direction() * 0.6


func where() -> Array[Vector3]:
	var found: Array[Vector3] = []
	for balloon in _balloons:
		if is_instance_valid(balloon):
			found.append(balloon.global_position)
	return found
