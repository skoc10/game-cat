class_name ClawMachine
extends Toy
## Holün ucundaki kedi suratlı oyuncak makinesi. Kedi rafına oturunca yürüme tuşları kıskacı gezdirir, pati indirir,
## zıplayınca inilir. Yakalanan oyuncak makinenin ağzından gerçekten çıkar.

signal entered
signal left
## Bir deneme bitti. prize yakalanan oyuncağın adı, eli boş çıktıysa boş; slipped: tutmuştu ama yolda kaydı.
signal tried(prize: StringName, slipped: bool)

enum Step {REST, STEER, DOWN, GRIP, UP, CARRY}

## Kedinin oturduğu yer, oyuncakların durduğu taban, kıskacın asıldığı ray (makinenin kendi eksenlerinde).
const SEAT := Vector3(0.0, 0.62, 0.556)
const FLOOR := 0.662
const RAIL := 1.452
## Kıskacın askısı dururken ve en aşağıdayken bu yüksekliktedir; ucu 22 cm daha aşağıdadır.
const HIGH := 1.42
const LOW := 0.945
const RANGE := 0.285
const SPEED := 0.36
## Oyuncağın ortasına bu kadar yakın inen kıskaç hiç kaçırmaz; bu kadar uzağı tutar ama kaydırabilir (metre).
const SURE := 0.07
const MAYBE := 0.115
const PRIZES: Array[StringName] = [&"pelus_tavsan", &"pelus_kurbaga", &"pelus_penguen", &"pelus_civciv", &"pelus_ahtapot", &"pelus_panda", &"ordek", &"oyuncak_balik", &"zilli_top"]
const GRID: Array[Vector2] = [Vector2(-0.24, -0.24), Vector2(0.0, -0.26), Vector2(0.24, -0.23), Vector2(-0.25, 0.0), Vector2(0.01, -0.01),
	Vector2(0.25, 0.01), Vector2(-0.23, 0.23), Vector2(0.01, 0.24), Vector2(0.24, 0.23)]
## Ağızdan çıkan oyuncaklardan evde en çok bu kadarı kalır.
const KEPT := 6
## Oynarken kedi arka ayakları üstünde dikilir, oyuncaklara yukarıdan bakar (metre).
const TIPTOE := 0.25
const GREEN := Color(0.36, 0.95, 0.56)
const WHITE := Color(1.0, 1.0, 1.0)


class Prize:
	var kind: StringName
	var node: Node3D
	var at: Vector2
	## Oyuncağın boyu (metre).
	var tall := 0.0


var is_played := false
## Kıyısından tutulan oyuncağın kayma olasılığı.
var slip_chance := 0.55
var prizes: Array[Prize] = []

var _step := Step.REST
var _time := 0.0
## Kıskacın rayın altındaki yeri ve hızı; sallanması.
var _at := Vector2(0.0, 0.10)
var _pace := Vector2.ZERO
var _sway := Vector2.ZERO
var _sway_speed := Vector2.ZERO
var _height := HIGH
## Halkanın yüksekliği: altındaki oyuncağın hemen üstü, boşlukta yere yakın.
var _halo := FLOOR + 0.05
var _from := Vector2.ZERO
var _grabbed: Prize
var _will_slip := false
var _slipped := false
var _armed := true
var _given: Array[Item] = []

var _claw: Node3D
var _claw_skin: Node3D
var _cable: MeshInstance3D
var _trolley: MeshInstance3D
var _ring: MeshInstance3D
var _beam: MeshInstance3D
var _ring_paint: StandardMaterial3D
var _motor: AudioStreamPlayer3D


func fit() -> void:
	_claw = Node3D.new()
	add_child(_claw)
	_claw_skin = Node3D.new()
	_claw_skin.set_script(load("res://game/world/still.gd"))
	_claw.add_child(_claw_skin)
	_claw_skin.show_model(load("res://assets/props/pence.glb"), Color(0.98, 0.62, 0.74))
	_cable = _rod(0.0045, 1.0, Color(0.86, 0.88, 0.94))
	_trolley = _rod(0.036, 0.030, Color(0.97, 0.66, 0.77))
	_ring = MeshInstance3D.new()
	var sheet := PlaneMesh.new()
	sheet.size = Vector2.ONE * 0.17
	var paint := StandardMaterial3D.new()
	paint.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	paint.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	paint.albedo_texture = _hoop()
	_ring_paint = RoomLight.adapt(paint)
	sheet.material = _ring_paint
	_ring.mesh = sheet
	_ring.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_ring.hide()
	add_child(_ring)
	var beam := StandardMaterial3D.new()
	beam.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	beam.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	beam.albedo_color = Color(1.0, 0.96, 0.82, 0.45)
	_beam = _rod(0.0022, 1.0, Color.WHITE)
	(_beam.mesh as CylinderMesh).material = RoomLight.adapt(beam)
	_beam.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_ring.visibility_changed.connect(func() -> void: _beam.visible = _ring.visible)
	_beam.hide()
	_motor = AudioStreamPlayer3D.new()
	_motor.bus = &"Oda"
	_motor.unit_size = 1.6
	_motor.position = Vector3(0.0, 1.4, 0.0)
	add_child(_motor)
	Glass.clear(base, &"cam_seffaf", Color(0.88, 0.96, 1.0), 0.015, 0.34)
	refill()
	_place()


func meet() -> void:
	cat.paws.swung.connect(func() -> void:
		if is_played:
			drop())


func _rod(thick: float, tall: float, color: Color) -> MeshInstance3D:
	var rod := MeshInstance3D.new()
	var shape := CylinderMesh.new()
	shape.top_radius = thick
	shape.bottom_radius = thick
	shape.height = tall
	shape.radial_segments = 20
	shape.rings = 1
	var paint := StandardMaterial3D.new()
	paint.albedo_color = color
	paint.roughness = 0.45
	shape.material = RoomLight.adapt(paint)
	rod.mesh = shape
	add_child(rod)
	return rod


## Kıskacın nereye ineceğini gösteren halka; altındaki oyuncağın tepesinde, bir ışık çizgisinin ucunda durur.
func _hoop() -> GradientTexture2D:
	var fade := Gradient.new()
	fade.offsets = PackedFloat32Array([0.0, 0.60, 0.70, 0.88, 0.97])
	fade.colors = PackedColorArray([Color(1, 1, 1, 0.14), Color(1, 1, 1, 0.14), Color.WHITE, Color.WHITE, Color(1, 1, 1, 0)])
	var disc := GradientTexture2D.new()
	disc.gradient = fade
	disc.width = 96
	disc.height = 96
	disc.fill = GradientTexture2D.FILL_RADIAL
	disc.fill_from = Vector2(0.5, 0.5)
	disc.fill_to = Vector2(1.0, 0.5)
	return disc


# --- Oyuncaklar ---

## Boş yerlere yeni oyuncak koyar.
func refill() -> void:
	for i in GRID.size():
		if prizes.any(func(prize: Prize) -> bool: return prize.at.distance_to(GRID[i]) < 0.10):
			continue
		var prize := Prize.new()
		prize.kind = PRIZES[(i + randi() % 3 * 3) % PRIZES.size()] if prizes else PRIZES[i]
		prize.at = GRID[i] + Vector2(randf_range(-0.018, 0.018), randf_range(-0.018, 0.018))
		prize.node = Node3D.new()
		prize.node.set_script(load("res://game/world/still.gd"))
		add_child(prize.node)
		prize.node.show_model(load("res://assets/props/%s.glb" % prize.kind), Color(1.0, 0.80, 0.36))
		prize.node.position = Vector3(prize.at.x, FLOOR, prize.at.y)
		prize.node.rotation.y = randf_range(-0.7, 0.7)
		for mesh: MeshInstance3D in prize.node.get_children():
			# Holün öbür ucundan seçilmez; orada boşuna çizilmesin.
			mesh.visibility_range_end = 7.0
			prize.tall = maxf(prize.tall, (mesh.transform * mesh.get_aabb()).end.y)
		prizes.append(prize)


## Kıskacın altına en yakın oyuncak.
func nearest() -> Prize:
	var best: Prize
	for prize in prizes:
		if best == null or prize.at.distance_to(_at) < best.at.distance_to(_at):
			best = prize
	return best


## Yakalanan oyuncak makinenin ağzından fırlar.
func _give(kind: StringName) -> void:
	var out := base.global_transform * Transform3D(Basis(Vector3.UP, randf_range(-0.5, 0.5)), Vector3(0.0, 0.13, 0.42))
	var toy := house.spawn(kind, out, Color(1.0, 0.80, 0.36))
	toy.settle_quietly()
	toy.linear_velocity = base.global_basis * Vector3(randf_range(-0.35, 0.35), 1.1, 1.35)
	Sfx.play(&"odul", out.origin, 0.0)
	Effects.confetti(house, out.origin + Vector3.UP * 0.12, 40)
	_given = _given.filter(is_instance_valid)
	_given.append(toy)
	if _given.size() > KEPT:
		var old: Item = _given.pop_front()
		if not old.held:
			Effects.burst(house, old.center(), &"parilti", {count = 8, seconds = 0.7, size = 0.05, speed = 0.6, spread = 180.0, gravity = 0.2, color = Color(1.0, 0.86, 0.5), bright = true})
			old.queue_free()


# --- Oyun ---

func _physics_process(delta: float) -> void:
	if cat == null:
		return
	if is_played:
		_hold_cat()
	else:
		_try_enter()
	if _step == Step.REST and _sway_speed.length() < 0.01:
		_hum(0.0)
		return
	_time += delta
	match _step:
		Step.STEER: _steer(delta)
		Step.DOWN: _lower()
		Step.GRIP: _grip()
		Step.UP: _lift()
		Step.CARRY: _carry()
	_swing(delta)
	_place()


func _is_seated() -> bool:
	var at := feet()
	return cat.holder == null and cat.is_on_floor() and absf(at.x) < 0.38 and at.z > 0.43 and at.z < 0.70 and absf(at.y - SEAT.y) < 0.06


func _try_enter() -> void:
	var at := feet()
	if not _armed:
		_armed = at.y < 0.42 or Vector2(at.x, at.z - SEAT.z).length() > 0.62
	elif _is_seated() and not cat.frozen:
		is_played = true
		cat.riding = true
		cat.rear = TIPTOE
		_ring.show()
		if prizes.size() < 4:
			refill()
		if _step == Step.REST:
			_step = Step.STEER
		entered.emit()


## Kedi rafın ortasında oturur; zıplarsa ya da Nine alırsa oyun kapanır.
func _hold_cat() -> void:
	if cat.holder or not cat.riding:
		leave()
		return
	if Input.is_action_just_pressed("jump") and not cat.frozen:
		leave()
		return
	var seat := base.global_transform * SEAT
	cat.velocity.x = (seat.x - cat.global_position.x) * 8.0
	cat.velocity.z = (seat.z - cat.global_position.z) * 8.0


func leave() -> void:
	if not is_played:
		return
	is_played = false
	_armed = false
	cat.riding = false
	cat.rear = 0.0
	_ring.hide()
	if _step == Step.STEER:
		_step = Step.REST
	left.emit()


func _steer(delta: float) -> void:
	var wish := Vector2.ZERO
	if is_played and not cat.frozen:
		var keys := Input.get_vector("move_left", "move_right", "move_forward", "move_back")
		var way := base.global_basis.inverse() * Vector3(keys.x, 0.0, keys.y).rotated(Vector3.UP, cat.head.rotation.y)
		wish = Vector2(way.x, way.z) * SPEED
	var before := _pace
	_pace = _pace.move_toward(wish, 1.9 * delta)
	_at += _pace * delta
	for axis in 2:
		if absf(_at[axis]) > RANGE:
			_at[axis] = signf(_at[axis]) * RANGE
			_pace[axis] = 0.0
	_sway_speed -= (_pace - before) * 5.0
	_hum(_pace.length() / SPEED)
	var close := nearest()
	var tone := GREEN if close and close.at.distance_to(_at) < SURE else WHITE
	_ring_paint.albedo_color = Color(tone, 0.95)
	var wanted := FLOOR + (close.tall + 0.012 if close and close.at.distance_to(_at) < MAYBE else 0.05)
	_halo = lerpf(_halo, wanted, 1.0 - exp(-14.0 * delta))
	# Tam altındaki oyuncak "beni al" der gibi hoplar.
	for prize in prizes:
		var bob := absf(sin(_time * 7.0)) if prize == close and tone == GREEN else 0.0
		prize.node.scale = Vector3(1.0 - 0.03 * bob, 1.0 + 0.07 * bob, 1.0 - 0.03 * bob)


## Kıskacı indirir.
func drop() -> void:
	if _step != Step.STEER:
		return
	_step = Step.DOWN
	_time = 0.0
	_pace = Vector2.ZERO
	for prize in prizes:
		prize.node.scale = Vector3.ONE
	_slipped = false
	_grabbed = null
	var close := nearest()
	if close and close.at.distance_to(_at) < MAYBE:
		_grabbed = close
		_will_slip = close.at.distance_to(_at) > SURE and randf() < slip_chance
	Sfx.play(&"dugme", base.to_global(Vector3(0.16, 0.66, 0.52)), -4.0, 1.2)


func _lower() -> void:
	var t := minf(1.0, _time / 0.85)
	_height = lerpf(HIGH, LOW, smoothstep(0.0, 1.0, t))
	_hum(0.9)
	if t >= 1.0:
		_next(Step.GRIP)
		Sfx.play(&"pence_kapan", _claw.global_position, 0.0)


## Parmaklar kapanır, oyuncağı sıkar.
func _grip() -> void:
	var t := minf(1.0, _time / 0.30)
	_claw_skin.scale = Vector3.ONE.lerp(Vector3(0.80, 1.04, 0.80), smoothstep(0.0, 1.0, t))
	_hum(0.0)
	if t >= 1.0:
		if _grabbed:
			_grabbed.node.reparent(_claw)
		_next(Step.UP)


func _lift() -> void:
	var t := minf(1.0, _time / 0.90)
	_height = lerpf(LOW, HIGH, smoothstep(0.0, 1.0, t))
	_hum(1.0)
	if _grabbed and _will_slip and t > 0.42:
		_let_slip()
	if t < 1.0:
		return
	if _grabbed:
		_from = _at
		_next(Step.CARRY)
	else:
		_finish_try(&"")


## Oyuncak kıskaçtan kayıp yerine düşer.
func _let_slip() -> void:
	var prize := _grabbed
	_grabbed = null
	_slipped = true
	prize.node.reparent(self)
	prize.at = _at
	var fall := prize.node.create_tween()
	fall.tween_property(prize.node, "position", Vector3(_at.x, FLOOR, _at.y), 0.28).set_ease(Tween.EASE_IN).set_trans(Tween.TRANS_QUAD)
	fall.parallel().tween_property(prize.node, "rotation", Vector3(0.0, prize.node.rotation.y + 0.8, 0.0), 0.28)
	fall.tween_callback(func() -> void: Sfx.play(&"yumusak_vur", prize.node.global_position, -2.0))
	_sway_speed += Vector2(randf_range(-0.6, 0.6), 0.5)


## Yakalanan oyuncak öne taşınır ve makinenin ağzına bırakılır.
func _carry() -> void:
	var t := minf(1.0, _time / 0.70)
	var before := _at
	_at = _from.lerp(Vector2(0.0, 0.26), smoothstep(0.0, 1.0, t))
	_sway_speed -= (_at - before) * 1.2
	_hum(0.8)
	if t < 1.0:
		return
	var prize := _grabbed
	_grabbed = null
	prizes.erase(prize)
	prize.node.reparent(self)
	var gone := prize.node.create_tween()
	gone.tween_property(prize.node, "position", Vector3(0.0, FLOOR, 0.26), 0.26).set_ease(Tween.EASE_IN).set_trans(Tween.TRANS_QUAD)
	gone.tween_property(prize.node, "scale", Vector3.ONE * 0.05, 0.16)
	gone.tween_callback(func() -> void:
		Effects.burst(house, prize.node.global_position + Vector3.UP * 0.05, &"yildiz", {count = 8, seconds = 0.6, size = 0.05, speed = 0.8, spread = 180.0, gravity = 0.4, color = Color(1.0, 0.82, 0.40), bright = true})
		prize.node.queue_free()
		_give(prize.kind))
	_finish_try(prize.kind)


func _finish_try(prize: StringName) -> void:
	_claw_skin.create_tween().tween_property(_claw_skin, "scale", Vector3.ONE, 0.25).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	_step = Step.STEER if is_played else Step.REST
	_time = 0.0
	tried.emit(prize, _slipped)


func _next(step: Step) -> void:
	_step = step
	_time = 0.0


# --- Görünüş ---

## Kıskaç halatının ucunda sarkaç gibi salınır.
func _swing(delta: float) -> void:
	_sway_speed -= (_sway * 62.0 + _sway_speed * 2.6) * delta
	_sway += _sway_speed * delta
	_sway = _sway.limit_length(0.30)


func _place() -> void:
	var top := Vector3(_at.x, RAIL, _at.y)
	var lean := Basis(Vector3.RIGHT, _sway.y * 0.6) * Basis(Vector3.BACK, -_sway.x * 0.6)
	var down := lean * Vector3.DOWN
	var long := RAIL - _height
	_claw.transform = Transform3D(lean, top + down * long)
	_trolley.position = top
	_cable.transform = Transform3D(lean * Basis.from_scale(Vector3(1.0, maxf(long, 0.01), 1.0)), top + down * long * 0.5)
	_ring.position = Vector3(_at.x, _halo, _at.y)
	var tip := _height - 0.20
	_beam.transform = Transform3D(Basis.from_scale(Vector3(1.0, maxf(tip - _halo, 0.01), 1.0)), Vector3(_at.x, (tip + _halo) * 0.5, _at.y))


func _hum(amount: float) -> void:
	if amount < 0.05:
		if _motor.playing:
			_motor.stop()
		return
	if not _motor.playing:
		_motor.stream = Sfx.looped(&"pence_motor")
		_motor.play()
	_motor.volume_db = linear_to_db(clampf(amount, 0.05, 1.0)) - 9.0
	_motor.pitch_scale = 0.85 + 0.3 * amount
