extends Mission
## Çamaşır Rodeosu: makinenin düğmesine bas, üstüne zıpla, sıkma bitene kadar düşme.

const TOP := 0.85
const HALF := Vector2(0.34, 0.32)
const SPINS_FOR := 40.0
const FOOTING := 0.30

var _washer: Fixture
var _spin := 0.0
var _safe := 0.0
var _kick := 0.0
var _sway := 0.0
var _voice: AudioStreamPlayer3D
var _said := false


func begin() -> void:
	goal = 12
	ticks = false
	_washer = house.fixture(&"banyo", "CamasirMakinesi")
	_washer.swatted.connect(func(_at: Vector3, normal: Vector3, _direction: Vector3) -> void:
		if normal.y < 0.5:
			_start())
	_sway = randf() * TAU


func _start() -> void:
	if is_done:
		return
	if _spin <= 0.0:
		Sfx.play(&"dugme", _washer.center(), -2.0)
		_voice = AudioStreamPlayer3D.new()
		_voice.stream = Sfx.looped(&"camasir_don")
		_voice.bus = &"Oda"
		_washer.add_child(_voice)
		_voice.play()
	_spin = SPINS_FOR


func is_on_top() -> bool:
	var at := _washer.global_transform.affine_inverse() * cat.global_position
	return cat.holder == null and absf(at.x) < HALF.x and absf(at.z) < HALF.y and at.y > TOP - 0.05 and at.y < TOP + 0.75


func _physics_process(delta: float) -> void:
	if _spin <= 0.0:
		return
	_spin -= delta
	# Uzun kaldıkça daha hızlı sıkar.
	var wild := lerpf(0.55, 1.0, minf(1.0, _safe / goal))
	var model := _washer.get_node("Model") as Node3D
	model.position = Vector3(randf_range(-1, 1), absf(randf_range(-1, 1)), randf_range(-1, 1)) * 0.007 * wild
	model.rotation = Vector3(randf_range(-1, 1), 0.0, randf_range(-1, 1)) * 0.010 * wild
	var on_top := is_on_top()
	cat.footing = FOOTING if on_top and not is_done else 1.0
	_kick -= delta
	if _kick <= 0.0:
		_kick = randf_range(0.42, 0.70) / wild
		_shake(wild, on_top)
	if on_top and not is_done:
		_safe += delta
		if not _said and _safe > 2.0:
			_said = true
			story.remarked.emit("L_SPIN1")
		if int(_safe) != count:
			set_count(int(_safe))
	elif _safe > 0.0 and not is_done:
		if _safe > 1.5:
			story.retry(self)
		_safe = 0.0
		count = 0
		progressed.emit(self)
	if _spin <= 0.0 or is_done:
		_stop()


## Makine bir yana zıplar; üstündeki her şey öbür yana kayar.
func _shake(wild: float, with_cat: bool) -> void:
	_sway += randf_range(-1.1, 1.1)
	var push := Vector3(cos(_sway), 0.0, sin(_sway))
	if with_cat:
		cat.velocity += push * randf_range(0.5, 0.85) * wild
		if cat.is_on_floor():
			cat.velocity.y = 0.55 * wild
	for item in house.items(&"banyo"):
		var at := _washer.global_transform.affine_inverse() * item.center()
		if absf(at.x) < 0.36 and absf(at.z) < 0.34 and at.y > TOP - 0.02 and at.y < TOP + 0.5 and not item.held:
			item.apply_central_impulse((push * 0.35 + Vector3.UP * 0.5) * item.mass * wild)


func _stop() -> void:
	_spin = 0.0
	cat.footing = 1.0
	if is_instance_valid(_voice):
		_voice.queue_free()
	var model := _washer.get_node("Model") as Node3D
	model.position = Vector3.ZERO
	model.rotation = Vector3.ZERO


func hint() -> String:
	return key("_HINT") if _spin <= 0.0 else key("_HINT2")


func end() -> void:
	if is_done:
		story.remarked.emit("L_SPIN2")
		Effects.burst(house, _washer.global_position + Vector3.UP * (TOP + 0.2), &"baloncuk", {
			count = 26, seconds = 2.4, size = 0.09, speed = 0.7, spread = 80.0, gravity = -0.12, damping = 0.3, color = Color(1.0, 1.0, 1.0, 0.9)})
	_stop()


func focus() -> Vector3:
	return _washer.global_position + Vector3.UP * TOP
