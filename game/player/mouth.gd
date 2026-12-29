class_name Mouth
extends Node3D
## Kedinin ağzı: eşya alır, taşır, bırakır. Tuş basılı tutulup bırakılırsa fırlatır.

signal grabbed(item: Item)
signal released(item: Item, thrown: bool)
## Taşınamayan bir yiyecekten ısırık aldı.
signal bitten(item: Item)

## Bundan uzun basış bırakma değil fırlatmadır (saniye).
const THROW_HOLD := 0.22
const FULL_CHARGE := 0.80
## Eşya bir yere takılıp ağızdan bu kadar uzaklaşırsa düşer (metre).
const LOST_DISTANCE := 0.26
const LONG_SIDE := 0.13

@export var throw_speed_low := 2.0
@export var throw_speed_high := 5.5

var item: Item

var _charging := false
var _charge := 0.0
var _lost_time := 0.0
## Eşyanın ağızdaki duruşu ve ortasının kameraya göre yeri.
var _grip := Basis.IDENTITY
var _place := Vector3.ZERO
## Açık şemsiye baş ne yana eğilirse eğilsin dik durur.
var _upright := false

@onready var _cat: Cat = owner
@onready var _camera: Camera3D = get_parent()
@onready var _reach: Reach = $"../Reach"


func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed("bite"):
		if item:
			_charging = true
			_charge = 0.0
		elif _reach.carriable():
			grab(_reach.carriable())
		elif _reach.target() is Item and _reach.target().edible:
			bite(_reach.target())
	elif event.is_action_released("bite") and _charging:
		_charging = false
		if _charge >= THROW_HOLD:
			throw(clampf((_charge - THROW_HOLD) / (FULL_CHARGE - THROW_HOLD), 0.0, 1.0))
		else:
			drop()


func cancel() -> void:
	_charging = false


func bite(food: Item) -> void:
	food.touch()
	Sfx.play(&"isir", _reach.point)
	bitten.emit(food)
	Mischief.report(&"bitten", food, food.center(), 0.15, true)


func grab(target: Item) -> void:
	item = target
	item.touch()
	item.held = true
	item.gravity_scale = 0.0
	item.can_sleep = false
	item.collision_mask &= ~Layers.CAT_PUSH
	_reach.add_exception(item)
	_lost_time = 0.0
	_choose_grip()
	item.tree_exiting.connect(_forget)
	Sfx.play(&"agiz_al", _camera.to_global(Vector3(0, -0.05, -0.1)))
	grabbed.emit(item)


func drop() -> void:
	_release(_cat.velocity, false)


## power 0 ile 1 arasında.
func throw(power: float) -> void:
	if item == null:
		return
	var direction := (-_camera.global_basis.z + Vector3.UP * 0.22).normalized()
	var speed := lerpf(throw_speed_low, throw_speed_high, power) * clampf(sqrt(0.25 / item.mass), 0.65, 1.1)
	Sfx.play(&"pati_savur", _camera.global_position, -9.0, 0.85)
	_release(_cat.velocity + direction * speed, true)


func _release(velocity: Vector3, thrown: bool) -> void:
	if item == null:
		return
	var let_go := item
	_forget()
	let_go.held = false
	let_go.gravity_scale = 1.0
	let_go.can_sleep = true
	let_go.collision_mask |= Layers.CAT_PUSH
	let_go.touch()
	let_go.release(velocity)
	if not thrown:
		Sfx.play(&"agiz_birak", let_go.center())
	released.emit(let_go, thrown)


func _forget() -> void:
	_reach.remove_exception(item)
	item.tree_exiting.disconnect(_forget)
	item = null
	_charging = false


## Uzun eşya enine tutulur, kısa eşya nasıl duruyorsa öyle kalır; ikisi de görüşü kapatmaz.
func _choose_grip() -> void:
	var size := item.box.size
	_upright = item.kind == &"semsiye_acik"
	if _upright:
		# Sapının ucu ağızda, kubbesi başın üstünde.
		_grip = Basis.IDENTITY
		_place = Vector3(0.0, -0.075, -0.115) + item.box.get_center()
		return
	var longest := size.max_axis_index()
	if size[longest] > LONG_SIDE:
		var thinnest := size.min_axis_index()
		var x := Vector3.ZERO
		var y := Vector3.ZERO
		x[longest] = 1.0
		y[thinnest] = 1.0
		# Eşyanın uzun kenarı yana, ince kenarı yukarı gelsin.
		_grip = Basis(x, y, x.cross(y)).transposed()
	else:
		_grip = _yaw().inverse() * item.global_basis.orthonormalized()
	var held_box := Transform3D(_grip, Vector3.ZERO) * AABB(-size / 2.0, size)
	_place = Vector3(0.0, -0.050 - held_box.size.y / 2.0, -0.095 - held_box.size.z / 2.0)


func _yaw() -> Basis:
	return Basis(Vector3.UP, _cat.head.rotation.y)


func _physics_process(delta: float) -> void:
	if item == null:
		return
	if _charging:
		_charge += delta
	# Fırlatmaya hazırlanırken baş geri çekilir.
	var windup := smoothstep(THROW_HOLD * 0.5, FULL_CHARGE, _charge) if _charging else 0.0
	var pitch := 0.0 if _upright else _camera.rotation.x
	var tilt := Basis(Vector3.RIGHT, pitch)
	var basis := _yaw() * Basis(Vector3.RIGHT, pitch * 0.5) * _grip
	var middle := _cat.eye_position() + _yaw() * (tilt * (_place + Vector3(0.0, -0.01, 0.045) * windup))
	var target := middle - basis * item.box.get_center()

	var gap := target - item.global_position
	_lost_time = _lost_time + delta if gap.length() > LOST_DISTANCE else 0.0
	if _lost_time > 0.25:
		drop()
		return
	item.linear_velocity = _cat.velocity + (gap * 30.0).limit_length(5.0)
	var turn := (basis * item.global_basis.orthonormalized().inverse()).get_rotation_quaternion()
	item.angular_velocity = turn.get_axis() * wrapf(turn.get_angle(), -PI, PI) * 25.0 if turn.get_angle() > 0.001 else Vector3.ZERO
