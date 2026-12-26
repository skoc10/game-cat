class_name Hamper
extends Node3D
## Çamaşır sepeti: yakalanan kedi bazen taşıma kutusu yerine buraya konur. İçeride zıpladıkça kapak aralanır,
## sonunda kedi çoraplarla birlikte dışarı fırlar.
##
## Kedi sepetin içindeyken fizikle uğraşmaz; yeri hold_point() ile buradan verilir.

signal shut
signal escaped

const JUMPS := 4
## Kedi uğraşmazsa kapak yine de bu kadar sonra açılır (saniye).
const LET_GO := 20.0
const HEIGHT := 0.500
## Menteşenin sepetin ortasından geride kalışı.
const BACK := 0.203
## İçerideki kedinin gözü (sepetin kendi eksenlerinde).
const INSIDE := Vector3(0.0, 0.335, -0.02)
const PUT_SECONDS := 0.55
const LEAP_SECONDS := 0.34
const HOP_SECONDS := 0.36
const SOCK_COLORS := [Color(0.80, 0.26, 0.22), Color(0.27, 0.62, 0.62), Color(0.88, 0.63, 0.24), Color(0.66, 0.56, 0.78), Color(0.42, 0.62, 0.38)]
## Evde aynı anda en çok bu kadar kaçak çorap durur.
const MOST_SOCKS := 4

enum {EMPTY, GOING_IN, INSIDE_IT, LEAPING}

var locked := false
var house: House

var _cat: Cat
var _hinge: Node3D
var _lid: Fixture
var _phase := EMPTY
var _phase_time := 0.0
var _time := 0.0
var _jumps := 0
var _hop := 0.0
var _from := Vector3.ZERO
var _lid_tween: Tween
var _loose: Array[Item] = []


## basket: banyodaki sepetin modeli.
func fit(basket: Node3D) -> void:
	global_transform = basket.global_transform
	_hinge = Node3D.new()
	_hinge.position = Vector3(0.0, HEIGHT, -BACK)
	add_child(_hinge)
	_lid = (load("res://assets/props/sepet_kapagi.glb") as PackedScene).instantiate()
	_hinge.add_child(_lid)
	_lid.swatted.connect(func(_at: Vector3, _normal: Vector3, _direction: Vector3) -> void:
		if locked:
			_bump()
		else:
			_rattle(14.0))


## Nine'nin kediyi koymak için durduğu yer: kapıya bakan yan.
func front() -> Vector3:
	return global_transform * Vector3(0.62, 0.0, 0.16)


func lock_in(cat: Cat) -> void:
	_cat = cat
	_jumps = 0
	_time = 0.0
	_hop = 0.0
	locked = true
	_from = cat.eye_position()
	_enter(GOING_IN)
	cat.be_held(self)
	_turn_lid(112.0, 0.18)
	Sfx.play(&"gicirda", _hinge.global_position, -8.0, 1.5)
	shut.emit()


## Kedinin gözünün yeri; kedi tutulduğu sürece her fizik karesinde sorar.
func hold_point() -> Vector3:
	var inside := global_transform * INSIDE
	match _phase:
		GOING_IN:
			var share := smoothstep(0.0, 1.0, _phase_time / PUT_SECONDS)
			var over := global_transform * Vector3(0.0, HEIGHT + 0.55, 0.0)
			return _from.bezier_interpolate(_from.lerp(over, 0.8), over, inside, share)
		LEAPING:
			return inside.lerp(_brink(), ease(_phase_time / LEAP_SECONDS, 0.6))
	return inside + Vector3.UP * 0.10 * sin(PI * clampf(_hop / HOP_SECONDS, 0.0, 1.0))


## Fırlarken kedinin gözünün sepetin ağzındaki yeri.
func _brink() -> Vector3:
	return global_transform * Vector3(0.0, HEIGHT + Cat.STAND_EYE + 0.05, 0.02)


func swats_left() -> int:
	return maxi(0, JUMPS - _jumps) if locked else 0


func free_cat() -> void:
	if not locked:
		return
	locked = false
	_enter(LEAPING)
	_turn_lid(118.0, 0.14)
	Sfx.play(&"balon", _hinge.global_position, -4.0, 0.7)
	Sfx.play(&"yumusak_vur", _hinge.global_position)
	_throw_socks()
	escaped.emit()


func _enter(phase: int) -> void:
	_phase = phase
	_phase_time = 0.0


func _physics_process(delta: float) -> void:
	if _phase == EMPTY:
		return
	_phase_time += delta
	_hop = maxf(0.0, _hop - delta)
	match _phase:
		GOING_IN:
			if _phase_time >= PUT_SECONDS:
				_enter(INSIDE_IT)
				_turn_lid(0.0, 0.16)
				Sfx.play(&"ahsap_vur", _hinge.global_position, -6.0, 0.8)
		INSIDE_IT:
			_time += delta
			if Input.is_action_just_pressed("jump") and _hop <= 0.0:
				_bump()
			elif _time > LET_GO:
				free_cat()
		LEAPING:
			if _phase_time >= LEAP_SECONDS:
				_let_out()


## Kedi kapağa kafa atar.
func _bump() -> void:
	if _phase != INSIDE_IT:
		return
	_hop = HOP_SECONDS
	_jumps += 1
	Sfx.play(&"zipla", global_position, -4.0)
	Sfx.play(&"ahsap_vur", _hinge.global_position, -8.0, 1.2)
	if _jumps >= JUMPS:
		free_cat()
	else:
		_rattle(12.0 + 9.0 * _jumps)


func _rattle(degrees: float) -> void:
	if _lid_tween:
		_lid_tween.kill()
	_lid_tween = create_tween().set_process_mode(Tween.TWEEN_PROCESS_PHYSICS)
	_lid_tween.tween_property(_hinge, "rotation:x", -deg_to_rad(degrees), 0.09).set_ease(Tween.EASE_OUT).set_trans(Tween.TRANS_QUAD)
	_lid_tween.tween_property(_hinge, "rotation:x", 0.0, 0.17).set_ease(Tween.EASE_IN).set_trans(Tween.TRANS_QUAD)


func _turn_lid(degrees: float, seconds: float) -> void:
	if _lid_tween:
		_lid_tween.kill()
	# Açık kapağa kimse takılmaz.
	for shape: CollisionShape3D in _lid.find_children("*", "CollisionShape3D", true, false):
		shape.set_deferred("disabled", degrees > 0.0)
	_lid_tween = create_tween().set_process_mode(Tween.TWEEN_PROCESS_PHYSICS)
	_lid_tween.tween_property(_hinge, "rotation:x", -deg_to_rad(degrees), seconds).set_ease(Tween.EASE_OUT).set_trans(Tween.TRANS_QUAD)


## Kedi sepetin ağzından odaya atlar, kapak arkasından düşer.
func _let_out() -> void:
	_enter(EMPTY)
	# Tam karşıda lavabo durur; kedi odanın boş ortasına doğru atlar.
	var out := (global_basis * Vector3(0.75, 0.0, 1.0)).normalized()
	_cat.put_down(_brink() - Vector3.UP * Cat.STAND_EYE, out)
	_cat.velocity = out * 1.9 + Vector3.UP * 1.3
	var tween := create_tween()
	tween.tween_interval(1.1)
	tween.tween_callback(func() -> void:
		if not locked:
			_turn_lid(0.0, 0.25)
			Sfx.play(&"ahsap_vur", _hinge.global_position, -8.0, 0.9))


func _throw_socks() -> void:
	for i in 2:
		var tint: Color = SOCK_COLORS.pick_random()
		var at := global_transform * Vector3(0.10 * (i * 2 - 1), HEIGHT + 0.10 + 0.06 * i, 0.0)
		var sock := house.spawn("corap", Transform3D(Basis.from_euler(Vector3(randf() * TAU, randf() * TAU, 0.0)), at), tint)
		sock.linear_velocity = global_basis * Vector3(randf_range(-0.7, 0.7), randf_range(2.4, 3.0), randf_range(0.9, 1.7))
		sock.angular_velocity = Vector3(randf_range(-9, 9), randf_range(-9, 9), randf_range(-9, 9))
		_loose.append(sock)
	_loose = _loose.filter(func(sock: Variant) -> bool: return is_instance_valid(sock))
	while _loose.size() > MOST_SOCKS:
		_loose.pop_front().queue_free()
