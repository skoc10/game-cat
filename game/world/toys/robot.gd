class_name Robot
extends Toy
## Robot süpürge: pati atınca uyanır, odada kendi kendine gezer. Üstüne çıkan kedi onu sürer: baktığı yöne gider.

signal woke(on: bool)
## Üstünde kedi varken her karede; yolun uzunluğu metredir.
signal driven(way: float)

const RADIUS := 0.19
const TOP := 0.10
const CRUISE := 0.55
const RIDDEN := 1.15
const TURN := 2.6
## Halı kenarına takılmasın diye gövde yerden bu kadar yukarıda yoklanır.
const CLEARANCE := 0.016
## Binen olmazsa bu kadar sonra yuvasına döner (saniye).
const TIRED_AFTER := 45.0

var is_on := false
var is_ridden := false
var speed := 0.0

var _home: Transform3D
var _yaw := 0.0
var _goal := 0.0
var _bored := 0.0
var _backing := 0.0
var _hum: AudioStreamPlayer3D


func fit() -> void:
	_home = base.global_transform
	_yaw = base.global_rotation.y
	base.collision_mask = Layers.HOUSE | Layers.FURNITURE | Layers.GRANNY
	base.swatted.connect(func(_at: Vector3, _normal: Vector3, _direction: Vector3) -> void:
		if not is_ridden:
			wake(not is_on))
	_hum = AudioStreamPlayer3D.new()
	_hum.bus = &"Oda"
	_hum.unit_size = 1.6
	_hum.volume_db = -13.0
	add_child(_hum)


func wake(on: bool) -> void:
	if on == is_on:
		return
	is_on = on
	_bored = 0.0
	Sfx.play(&"robot", base.center(), -4.0, 1.0 if on else 0.75)
	if on:
		_hum.stream = Sfx.looped(&"robot_motor")
		_hum.play()
	else:
		_hum.stop()
		speed = 0.0
	woke.emit(on)


## Önü (modelin yüzü) nereye bakıyor?
func forward() -> Vector3:
	return Vector3(sin(_yaw), 0.0, cos(_yaw))


func _physics_process(delta: float) -> void:
	if cat == null:
		return
	if is_ridden != _is_cat_on_top():
		is_ridden = not is_ridden
		# Kediyi başka hiçbir eşya taşımaz; robotun üstündeyken onunla birlikte gider.
		cat.platform_floor_layers = base.collision_layer if is_ridden else 0
	if not is_on:
		return
	_hum.global_position = base.global_position
	_hum.pitch_scale = 0.9 + 0.35 * speed
	if is_ridden:
		_bored = 0.0
		var look := cat.look_direction()
		_goal = atan2(look.x, look.z)
	else:
		_bored += delta
		if _bored > TIRED_AFTER:
			_go_home()
			return
	var turn := wrapf(_goal - _yaw, -PI, PI)
	_yaw += clampf(turn, -TURN * delta, TURN * delta)
	# Keskin dönerken yavaşlar.
	var wanted := (RIDDEN if is_ridden else CRUISE) * clampf(1.2 - absf(turn), 0.25, 1.0)
	speed = move_toward(speed, wanted, 1.8 * delta)
	_drive(delta)


func _is_cat_on_top() -> bool:
	return is_near(RADIUS + 0.03) and cat.is_on_floor() and absf(feet().y - TOP) < 0.05


func _drive(delta: float) -> void:
	var way := forward() * speed * delta
	var here := base.global_transform
	here.basis = Basis(Vector3.UP, _yaw)
	if _backing > 0.0:
		_backing -= delta
		way = -way * 0.6
	if base.test_move(here.translated(Vector3.UP * CLEARANCE), way):
		# Önü kapalı: binen varsa durur, yoksa biraz geri gidip başka yöne döner.
		var slide := _slide_along(here, way)
		if slide != Vector3.ZERO:
			way = slide
		else:
			way = Vector3.ZERO
			if _backing <= 0.0:
				Sfx.play(&"plastik_vur", base.center(), -16.0, 1.3)
				_backing = 0.25
				speed = 0.2
				if not is_ridden:
					_goal = _yaw + (PI * randf_range(0.45, 1.1)) * (1.0 if randf() < 0.5 else -1.0)
	here.origin += way
	here.origin.y = lerpf(here.origin.y, _ground(here.origin), 0.2)
	base.global_transform = here
	if is_ridden and way != Vector3.ZERO:
		driven.emit(way.length())


## Duvara eğik gelince duvar boyunca kayar.
func _slide_along(here: Transform3D, way: Vector3) -> Vector3:
	for axis: Vector3 in [Vector3.RIGHT, Vector3.BACK]:
		var part := axis * way.dot(axis)
		if part.length() > way.length() * 0.35 and not base.test_move(here.translated(Vector3.UP * CLEARANCE), part):
			return part
	return Vector3.ZERO


## Altındaki zeminin ya da halının yüksekliği.
func _ground(at: Vector3) -> float:
	var query := PhysicsRayQueryParameters3D.create(at + Vector3.UP * 0.05, at + Vector3.DOWN * 0.10, Layers.HOUSE | Layers.FURNITURE, [base.get_rid()])
	var hit := get_world_3d().direct_space_state.intersect_ray(query)
	return hit.position.y if hit else 0.0


## Kedi görmüyorken yuvasına döner; görüyorsa olduğu yerde uyur.
func _go_home() -> void:
	wake(false)
	if cat.global_position.distance_to(base.global_position) > 3.0 and cat.global_position.distance_to(_home.origin) > 2.5:
		send_home()


func send_home() -> void:
	wake(false)
	base.global_transform = _home
	base.reset_physics_interpolation()
	_yaw = _home.basis.get_euler().y
