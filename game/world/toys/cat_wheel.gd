class_name CatWheel
extends Toy
## Koşu tekeri: içine giren kedi ileri tuşuyla koşar, teker döner. Geri ya da yana basınca dışarı çıkar.

signal entered
signal left

const AXLE := Vector3(0.0, 0.64, 0.0)
## Koşulan yüzün yarıçapı ve genişliğinin yarısı.
const INNER := 0.54
const HALF := 0.17
const WALK := 1.5
const RUN := 3.4
const SPEED_UP := 2.4
const SLOW_DOWN := 1.5
## Tekerin içindeyken tavana değmeden zıplanan yükseklik.
const HOP := 0.34
## Çıkmak için geri ya da yan tuşa bu kadar basılır (saniye).
const LEAVE_AFTER := 0.22

var drum: Node3D
## Tekerin çevre hızı ve bugüne kadar koşulan yol.
var speed := 0.0
var distance := 0.0
var is_ridden := false
## Kedi tekerin +X yönüne bakıyorsa 1, tersine bakıyorsa -1.
var side := 1.0

var _leaving := 0.0
var _leap := 0.0
var _hum: AudioStreamPlayer3D


func fit() -> void:
	drum = (load("res://assets/props/kedi_tekeri_cark.glb") as PackedScene).instantiate()
	(drum as CollisionObject3D).collision_layer = 0
	drum.position = AXLE
	add_child(drum)
	# Teker yuvarlaktır, dönerken çarpışması değişmez: altına duran bir oluk yeter.
	var trough := StaticBody3D.new()
	trough.collision_layer = Layers.HOUSE
	trough.collision_mask = 0
	trough.set_meta(&"stuff", &"yumusak")
	for i in 9:
		var turn := deg_to_rad((i - 4) * 18.0)
		var plate := CollisionShape3D.new()
		var box := BoxShape3D.new()
		box.size = Vector3(0.18, 0.03, HALF * 2.0 + 0.02)
		plate.shape = box
		plate.transform = Transform3D(Basis(Vector3.BACK, turn), AXLE + Vector3(sin(turn), -cos(turn), 0.0) * (INNER + 0.015))
		trough.add_child(plate)
	add_child(trough)
	_hum = AudioStreamPlayer3D.new()
	_hum.bus = &"Oda"
	_hum.unit_size = 2.0
	_hum.position = AXLE
	add_child(_hum)


## Koşulan en alttaki nokta (dünya eksenlerinde).
func bottom() -> Vector3:
	return base.global_transform * (AXLE + Vector3.DOWN * INNER)


## Kedinin baktığı yönün dünyadaki karşılığı.
func forward() -> Vector3:
	return base.global_basis.x * side


func _physics_process(delta: float) -> void:
	if cat == null:
		return
	if is_ridden:
		_ride(delta)
	else:
		speed = move_toward(speed, 0.0, SLOW_DOWN * delta)
		_try_enter()
	if speed > 0.0:
		drum.rotate_z(-side * speed / INNER * delta)
		distance += speed * delta if is_ridden else 0.0
	_listen_to_hum()


func _try_enter() -> void:
	if not is_near(0.40) or not cat.is_on_floor() or cat.frozen:
		return
	var at := feet()
	if absf(at.x) > 0.24 or absf(at.z) > HALF - 0.05 or at.y < 0.06 or at.y > 0.30 or not Input.is_action_pressed("move_forward"):
		return
	var facing := base.global_basis.inverse() * cat.look_direction()
	if absf(facing.x) < 0.45:
		return
	side = signf(facing.x)
	is_ridden = true
	_leaving = 0.0
	_leap = cat.leap_height
	cat.leap_height = HOP
	cat.riding = true
	entered.emit()


func _ride(delta: float) -> void:
	if cat.holder or not cat.riding:
		leave(false)
		return
	var wanted := 0.0
	if not cat.frozen and Input.is_action_pressed("move_forward"):
		wanted = RUN if Input.is_action_pressed("run") else WALK
	speed = move_toward(speed, wanted, (SPEED_UP if wanted > speed else SLOW_DOWN) * delta)
	cat.treadmill = speed
	var low := bottom()
	cat.velocity.x = (low.x - cat.global_position.x) * 8.0
	cat.velocity.z = (low.z - cat.global_position.z) * 8.0
	var out := maxf(Input.get_action_strength("move_back"), maxf(Input.get_action_strength("move_left"), Input.get_action_strength("move_right")))
	_leaving = _leaving + delta if out > 0.5 and wanted == 0.0 else 0.0
	if _leaving > LEAVE_AFTER:
		leave()


## Hızı bir anda keser (engele takılınca).
func stumble(share := 0.35) -> void:
	speed *= share


func leave(walk_out := true) -> void:
	if not is_ridden:
		return
	is_ridden = false
	cat.riding = false
	cat.treadmill = 0.0
	cat.leap_height = _leap
	if walk_out:
		cat.place(base.global_transform * Vector3(0.0, 0.03, 0.46))
	left.emit()


func _listen_to_hum() -> void:
	if speed > 0.15:
		if not _hum.playing:
			_hum.stream = Sfx.looped(&"teker")
			_hum.play()
		_hum.pitch_scale = 0.6 + 0.35 * speed
		_hum.volume_db = linear_to_db(clampf(speed / RUN, 0.05, 1.0)) - 8.0
	elif _hum.playing:
		_hum.stop()
