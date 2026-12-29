class_name Dryer
extends Toy
## Saç kurutma makinesi: pati değince sıcak hava üfler, bir süre sonra susar. Önünde duran kedi kabarır,
## hafif eşyalar uçuşur.

## Kedi sıcak havanın içinde; delta kadar daha kurudu.
signal warmed(delta: float)

const BLOWS_FOR := 14.0
const MOUTH := Vector3(0.0, 0.20, 0.12)
const FAR := 1.25

var is_on := false

var _left := 0.0
var _voice: AudioStreamPlayer3D
var _air: CPUParticles3D


func fit() -> void:
	base.swatted.connect(func(_at: Vector3, _normal: Vector3, _direction: Vector3) -> void: turn(not is_on))
	set_physics_process(false)


func turn(on: bool) -> void:
	if on == is_on:
		return
	is_on = on
	Sfx.play(&"dugme", base.center(), -3.0)
	set_physics_process(on)
	if not on:
		_voice.queue_free()
		_air.emitting = false
		_air.create_tween().tween_callback(_air.queue_free).set_delay(1.5)
		skin().rotation = Vector3.ZERO
		return
	_left = BLOWS_FOR
	_voice = AudioStreamPlayer3D.new()
	_voice.stream = Sfx.looped(&"kurutma")
	_voice.bus = &"Oda"
	_voice.unit_size = 1.4
	add_child(_voice)
	_voice.play()
	_air = Effects.stream(house, base.to_global(MOUTH), &"nokta", {
		count = 34, seconds = 0.75, size = 0.055, speed = 1.9, up = direction(), spread = 13.0, gravity = -0.25, damping = 0.9, color = Color(1.0, 0.93, 0.84, 0.30)})


func direction() -> Vector3:
	return base.global_basis.z.normalized()


## Verilen nokta sıcak havanın içinde mi?
func blows_on(point: Vector3) -> bool:
	var way := point - base.to_global(MOUTH)
	var along := way.dot(direction())
	return is_on and along > 0.02 and along < FAR and (way - direction() * along).length() < 0.16 + along * 0.32


func _physics_process(delta: float) -> void:
	_left -= delta
	if _left <= 0.0:
		turn(false)
		return
	skin().rotation = Vector3(randf_range(-0.012, 0.012), 0.0, randf_range(-0.012, 0.012))
	if cat and cat.holder == null and blows_on(cat.global_position + Vector3.UP * 0.16):
		warmed.emit(delta)
	if Engine.get_physics_frames() % 12 == 0:
		for item in house.items(house.room_at(base.global_position)):
			if item.mass < 0.25 and not item.held and not item.hung and blows_on(item.center()):
				item.apply_central_impulse((direction() + Vector3.UP * 0.25) * item.mass * 0.42)
