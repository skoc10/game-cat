class_name Bell
extends Toy
## Kurdelesinden sarkan çan: pati değince çınlar ve sallanır.

signal rung(bell: Bell)

const STIFF := 52.0
const DRAG := 2.4

var _tilt := Vector2.ZERO
var _speed := Vector2.ZERO
var _rest: Basis


func fit() -> void:
	_rest = base.global_basis
	base.swatted.connect(func(_at: Vector3, _normal: Vector3, direction: Vector3) -> void:
		ring(Vector2(direction.x, direction.z).normalized() * 4.4))
	set_physics_process(false)


func ring(push := Vector2(3.0, 1.0)) -> void:
	_speed += push
	set_physics_process(true)
	Sfx.play(&"can", base.center(), -2.0)
	Effects.burst(house, base.center(), &"nota", {
		count = 3, seconds = 1.2, size = 0.07, speed = 0.5, spread = 50.0, gravity = -0.25, color = Color(0.98, 0.72, 0.30)})
	rung.emit(self)


func _physics_process(delta: float) -> void:
	_speed -= (_tilt * STIFF + _speed * DRAG) * delta
	_tilt += _speed * delta
	base.global_basis = Basis(Vector3.RIGHT, _tilt.y) * Basis(Vector3.BACK, -_tilt.x) * _rest
	if _speed.length() < 0.02 and _tilt.length() < 0.002:
		base.global_basis = _rest
		set_physics_process(false)
