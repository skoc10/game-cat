class_name Fridge
extends Toy
## Buzdolabının alt kapısı: pati değince açılır, içi aydınlanır. Açık unutulursa bip bip deyip kendi kapanır.

signal opened

const ANGLE := -112.0
const OPEN_FOR := 16.0
const BEEPS_FROM := 4.0

var is_open := false

var _leaf: Fixture
var _shut: Basis
var _left := 0.0
var _turn: Tween
var _glow: OmniLight3D


func fit() -> void:
	_leaf = house.fixture(&"mutfak", "BuzdolabiKapi")
	_shut = _leaf.global_basis
	for part: Fixture in [_leaf, base]:
		part.swatted.connect(func(at: Vector3, _normal: Vector3, _direction: Vector3) -> void:
			# Açık dolabın içine atılan pati kapıyı kapatmaz.
			if not is_open and at.y < 1.16:
				open()
			elif is_open and part == _leaf:
				shut())
	_glow = OmniLight3D.new()
	_glow.position = Vector3(0.0, 0.98, 0.10)
	_glow.light_color = Color(0.92, 0.97, 1.0)
	_glow.light_energy = 0.0
	_glow.omni_range = 1.1
	_glow.visible = false
	add_child(_glow)
	set_physics_process(false)


func open() -> void:
	if is_open:
		return
	is_open = true
	_left = OPEN_FOR
	Sfx.play(&"buzdolabi_ac", _leaf.global_position + Vector3.UP * 0.5, 0.0)
	_glow.visible = true
	_swing(ANGLE, 0.7)
	Effects.burst(house, base.to_global(Vector3(0.0, 0.45, 0.42)), &"nokta", {
		count = 16, seconds = 1.6, size = 0.10, speed = 0.35, spread = 60.0, gravity = -0.05, damping = 0.4, color = Color(0.94, 0.98, 1.0, 0.35), delay = 0.6})
	set_physics_process(true)
	opened.emit()


func shut() -> void:
	if not is_open or _is_blocked():
		return
	is_open = false
	set_physics_process(false)
	_swing(0.0, 0.5)
	_turn.tween_callback(func() -> void:
		_glow.visible = false
		Sfx.play(&"buzdolabi_kapan", _leaf.global_position + Vector3.UP * 0.5, 0.0))


func _swing(angle: float, seconds: float) -> void:
	if _turn:
		_turn.kill()
	var from := rad_to_deg(wrapf(_leaf.global_basis.get_euler().y - _shut.get_euler().y, -PI, PI))
	_turn = create_tween().set_process_mode(Tween.TWEEN_PROCESS_PHYSICS).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_IN_OUT)
	_turn.tween_method(func(value: float) -> void:
		_leaf.global_basis = _shut * Basis(Vector3.UP, deg_to_rad(value))
		_glow.light_energy = 0.55 * clampf(value / ANGLE * 3.0, 0.0, 1.0), from, angle, seconds)


## Kapının süpüreceği yerde ya da dolabın içinde kedi varken kapanmaz.
func _is_blocked() -> bool:
	if cat == null:
		return false
	var at := feet()
	return at.y < 1.1 and absf(at.x) < 0.62 and at.z > -0.3 and at.z < 1.05


func _physics_process(delta: float) -> void:
	var before := ceili(_left)
	_left -= delta
	if _left < BEEPS_FROM and ceili(_left) != before:
		Sfx.play(&"say", base.center(), -6.0, 1.6)
	if _left <= 0.0:
		shut()
		_left = 1.0
