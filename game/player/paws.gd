class_name Paws
extends Node3D
## Kedinin ön patileri.
##
## Kısa basış: pati atar. Basılı tutma: kamera durur, fare patiyi gezdirir ve eşyayı yavaşça iter.

signal swatted(body: RigidBody3D)
## Vuruşun değdiği an; pati boşa gitse de gelir.
signal swung
signal pushed
## Duvara, mobilyaya ya da Nine'ye vurdu.
signal struck(body: CollisionObject3D, at: Vector3, normal: Vector3)

## Bundan uzun basış vuruş değil uzanmadır (saniye).
const TAP_TIME := 0.15
const SWAT_TIME := 0.27
## Vuruşun eşyaya değdiği an (saniye).
const HIT_AT := 0.05
const COOLDOWN := 0.17
const HAND_RADIUS := 0.028
const ARRIVE_SPEED := 2.6
const SCRATCH_SIZE := 0.13
## Saat kendiliğinden kalkınca bu kadar gösterilir (saniye).
const WATCH_SECONDS := 2.8
## Duvara basan patinin eti yüzeye gömülmesin diye açıkta durduğu pay (metre).
const PALM := 0.016
const CLAW_SIZE := 0.075

@export_group("Vurma")
## 300 gramlık bir eşyanın vuruşla kazandığı hız (metre/saniye).
@export var swat_speed := 2.3

@export_group("İtme")
## Patinin en yüksek hızı (metre/saniye).
@export var push_speed := 1.6
## Farenin bir birimiyle patinin aldığı yol (metre). Bakış hızıyla aynı hissi verir.
@export var push_sensitivity := 0.0010
@export var stick_speed := 0.55
## Bu açıdan yukarı bakarken pati ileri-geri değil aşağı-yukarı gider (derece).
@export var upright_pitch := 14.0

var reaching := false

var _pressed := false
var _pressed_for := 0.0
var _swat_time := -1.0
var _struck := false
var _wait := 0.0
## Sıradaki pati: 1 sağ, -1 sol.
var _side := 1
var _swat_point := Vector3.ZERO
## Uzanan patinin gövdeye göre istenen yeri (kedinin baktığı yöne göre).
var _offset := Vector3.ZERO
## Pati uzanıp yerini alana kadar fareyi dinlemez.
var _arriving := false
var _reach_time := 0.0
var _rest_depth := 0.19
var _tips: Array[Vector3] = [Vector3(0.09, -0.3, 0.0), Vector3(-0.09, -0.3, 0.0)]
var _scrape_target: Item
## Saatli kolun kalkma payı (0 aşağıda, 1 göz önünde) ve ne kadar daha kalkık kalacağı.
var _watch_amount := 0.0
var _watch_time := 0.0
var _watch_asked := false
## Patilerin duvara basma payı: sağ, sol (0 boşta, 1 duvarda).
var _hanging: Array[float] = [0.0, 0.0]
## Duvardaki patinin dünyadaki duruşu; bırakınca kol buradan yerine döner.
var _grip: Array[Transform3D] = [Transform3D.IDENTITY, Transform3D.IDENTITY]

var watch: Watch

var _furs: Array[MultiMeshInstance3D] = []
var _coats: Array[PawCoat] = []

@onready var _cat: Cat = owner
@onready var _camera: Camera3D = get_parent()
@onready var _reach: Reach = $"../Reach"
@onready var _hand: RigidBody3D = $Hand
@onready var _scrape: AudioStreamPlayer3D = $Hand/Scrape
@onready var _arms: Array[Node3D] = [$Right, $Left]


func _ready() -> void:
	for i in 2:
		_furs.append(Fur.grow(_arms[i].find_child("kurk")))
		_coats.append(PawCoat.new(_arms[i], _furs[i], 1 - 2 * i))
	watch = Watch.new()
	_arms[1].add_child(watch)
	# Aynada ve fotoğrafta havada duran patiler görünmesin.
	for arm in _arms:
		for part: VisualInstance3D in arm.find_children("*", "VisualInstance3D", true, false):
			part.layers = Cat.PAWS_LAYER
	_scrape.stream = Sfx.looped(&"surtme")
	_cat.climb.pawed.connect(_leave_claws)
	_show_hand(false)


func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed("paw") and _wait <= 0.0:
		_pressed = true
		_pressed_for = 0.0
	elif event.is_action_released("paw") and _pressed:
		release()
	elif event is InputEventMouseMotion and reaching and Input.mouse_mode == Input.MOUSE_MODE_CAPTURED:
		move_hand(Cat.mouse_units(event) * push_sensitivity * Settings.look_speed)


func cancel() -> void:
	if reaching:
		_stop_reaching()
	_pressed = false


## Saatli kolu göz önüne kaldırır.
func show_watch(seconds := WATCH_SECONDS, asked := false) -> void:
	_watch_asked = asked or is_watch_asked()
	_watch_time = maxf(_watch_time, seconds)


func is_watch_up() -> bool:
	return _watch_time > 0.0


## Oyuncu şu anda kendi isteğiyle mi saatine bakıyor? Görev gelince saat kendiliğinden de kalkar.
func is_watch_asked() -> bool:
	return _watch_asked and is_watch_up()


func hide_watch() -> void:
	_watch_time = 0.0


## Patiler dolapta seçilen tüyü, kolu ve çorabı giyer.
func wear(look: CatLook) -> void:
	for coat in _coats:
		coat.wear(look)


## Tüylerin kabarma payı (0-1).
func set_fluff(amount: float) -> void:
	for fur in _furs:
		var paint := fur.material_override as ShaderMaterial
		paint.set_shader_parameter("fur_length", lerpf(0.0065, 0.0165, amount))
		paint.set_shader_parameter("toe_fur", lerpf(0.30, 0.55, amount))


## Patilerin una bulanma payı (0-1).
func set_flour(amount: float) -> void:
	for arm in _arms:
		for fur: MultiMeshInstance3D in arm.find_children("*", "MultiMeshInstance3D", true, false):
			var paint := fur.material_override as ShaderMaterial
			create_tween().tween_method(func(value: float) -> void: paint.set_shader_parameter("flour", value), 1.0 - amount, amount, 0.5)


## Uzanan patinin dünyadaki yeri (yalnızca reaching doğruyken anlamlı).
func hand_position() -> Vector3:
	return _hand.global_position


func release() -> void:
	if reaching:
		_stop_reaching()
	elif _pressed:
		_start_swat()
	_pressed = false


func _physics_process(delta: float) -> void:
	_wait = maxf(0.0, _wait - delta)
	_watch_time = maxf(0.0, _watch_time - delta)
	_rest_depth = clampf(_reach.distance_to_wall(-_camera.global_basis.z, 0.24) - 0.05, 0.05, 0.19)
	if _swat_time >= 0.0:
		_swat_time += delta
		if not _struck and _swat_time >= HIT_AT:
			_strike()
		if _swat_time >= SWAT_TIME:
			_swat_time = -1.0
			_side = -_side
	if _pressed and not reaching:
		_pressed_for += delta
		if _pressed_for >= TAP_TIME:
			_start_reaching()
	if reaching:
		var stick := Input.get_vector("look_left", "look_right", "look_up", "look_down")
		move_hand(stick * stick_speed * delta)
		_drive_hand(delta)


# --- Vurma ---

func _start_swat() -> void:
	_swat_time = 0.0
	_struck = false
	_wait = COOLDOWN
	_swat_point = _camera.to_global(Vector3(-0.03 * _side, -0.03, -0.40))
	if _reach.target():
		_swat_point = _reach.point
	elif _reach.surface():
		_swat_point = _reach.surface_point
	hide_watch()
	Sfx.play(&"pati_savur", _camera.to_global(Vector3(0, -0.05, -0.2)), -7.0)


## Patinin değdiği an: hafif eşya uçar, ağır eşya kımıldar.
func _strike() -> void:
	_struck = true
	swung.emit()
	var body := _reach.target()
	var forward := -_camera.global_basis.z.slide(Vector3.UP).normalized()
	var across := -_camera.global_basis.x * _side
	var direction := (forward * 0.80 + across * 0.55 + Vector3.UP * 0.22).normalized()
	if body == null:
		_strike_surface(direction)
		return
	var speed := swat_speed * clampf(sqrt(0.3 / body.mass), 0.45, 1.35)
	if body is Item:
		body.shove(direction * speed, _reach.point)
		Sfx.play(body.stuff + "_vur", _reach.point, -8.0)
	else:
		body.apply_impulse(direction * speed * body.mass, _reach.point - body.global_position)
	Sfx.play(&"pati_vur", _reach.point, -3.0)
	swatted.emit(body)


## Duvara ya da mobilyaya vuruş: yumuşak yüzey tırmalanır, kapı ve musluk gibi parçalar haber alır.
func _strike_surface(direction: Vector3) -> void:
	var body := _reach.surface()
	if body == null:
		return
	var at := _reach.surface_point
	var normal := _reach.surface_normal
	Sfx.play(&"pati_vur", at, -6.0)
	if body is Fixture:
		if body.scratchable:
			scratch(body, at, normal)
		else:
			Sfx.play(body.stuff + "_vur", at, -14.0)
		body.take_swat(at, normal, direction)
	elif body is Nine:
		body.take_swat(at, direction)
	struck.emit(body, at, normal)


## Kumaşta dört tırnak izi bırakır.
func scratch(body: Fixture, at: Vector3, normal: Vector3) -> void:
	var up := _camera.global_basis.y.rotated(normal, 0.35 * _side)
	Marks.stamp(&"tirnak", body, at, normal, up, SCRATCH_SIZE)
	Sfx.play(&"tirmala", at, -2.0)
	Mischief.report(&"scratched", body, at, 0.30, true)


## Tırmanan patinin bastığı yerde küçük bir tırnak izi kalır.
func _leave_claws(side: int) -> void:
	var climb := _cat.climb
	if climb.surface:
		Marks.stamp(&"tirnak", climb.surface, climb.paws[0 if side > 0 else 1], climb.normal,
				Vector3.UP.rotated(climb.normal, -0.14 * side), CLAW_SIZE, Color(1.0, 1.0, 1.0, 0.7))


# --- Yavaşça itme ---

func _start_reaching() -> void:
	reaching = true
	hide_watch()
	_arriving = true
	_reach_time = 0.0
	_cat.look_locked = true
	var forward := -_camera.global_basis.z
	var flat := forward.slide(Vector3.UP).normalized()
	var start := _camera.global_position + forward * 0.34
	var item := _reach.target() as Item
	if item:
		# Eşyanın dibine yakın dokunur; yukarıdan itilen bardak kaymaz, devrilir.
		var room := item.world_box()
		start = _reach.point - flat * (HAND_RADIUS + 0.012)
		start.y = minf(_reach.point.y, room.position.y + minf(0.045, room.size.y * 0.5))
	else:
		var free := _reach.distance_to_wall(forward, 0.45) - HAND_RADIUS - 0.01
		start = _camera.global_position + forward * clampf(free, 0.10, 0.34)
	_offset = _yaw().inverse() * (start - _cat.global_position)
	_hand.global_position = _camera.global_position + forward * 0.10 + Vector3.DOWN * 0.03
	_hand.linear_velocity = _cat.velocity
	_hand.reset_physics_interpolation()
	_show_hand(true)


func _stop_reaching() -> void:
	reaching = false
	_cat.look_locked = false
	_side = -_side
	_wait = 0.10
	_show_hand(false)


func _yaw() -> Basis:
	return Basis(Vector3.UP, _cat.head.rotation.y)


## Fareyi yukarı itmek patiyi ileri götürür; yukarı bakarken yukarı.
func move_hand(motion: Vector2) -> void:
	if _camera.rotation_degrees.x > upright_pitch:
		_offset += Vector3(motion.x, -motion.y, 0.0)
	else:
		_offset += Vector3(motion.x, 0.0, motion.y)
	_offset.x = clampf(_offset.x, -0.36, 0.36)
	_offset.y = clampf(_offset.y, HAND_RADIUS, 0.75)
	_offset.z = clampf(_offset.z, -0.62, -0.13)


func _drive_hand(delta: float) -> void:
	var target := _cat.global_position + _yaw() * _offset
	var under := _surface_under(target)
	target.y = maxf(target.y, under + HAND_RADIUS + 0.004)
	var gap := target - _hand.global_position
	_arriving = _arriving and gap.length() > 0.012 and _reach_time < 0.35
	_reach_time += delta
	if not _arriving and gap.length() > 0.10:
		# Pati bir yere dayandıysa istenen yer ondan uzaklaşmaz; fare geri çekilince hemen döner.
		target = _hand.global_position + gap.limit_length(0.10)
		_offset = _yaw().inverse() * (target - _cat.global_position)
		gap = target - _hand.global_position
	var wanted := _cat.velocity + (gap * 24.0).limit_length(ARRIVE_SPEED if _arriving else push_speed)
	_hand.linear_velocity = _hand.linear_velocity.move_toward(wanted, 80.0 * delta)
	_scrape_sound(delta)


## Patinin altındaki masa ya da zemin yüksekliği.
func _surface_under(at: Vector3) -> float:
	var query := PhysicsRayQueryParameters3D.create(at + Vector3.UP * 0.10, at + Vector3.DOWN * 0.12,
			Layers.HOUSE | Layers.FURNITURE, [_hand.get_rid()])
	var hit := get_world_3d().direct_space_state.intersect_ray(query)
	return -INF if hit.is_empty() else hit.position.y


## Yüzeyde kayan eşyanın hışırtısı hızıyla yükselir.
func _scrape_sound(delta: float) -> void:
	for body in _hand.get_colliding_bodies():
		if body is Item:
			if _scrape_target == null:
				pushed.emit()
			_scrape_target = body
	var speed := 0.0
	if is_instance_valid(_scrape_target) and _scrape_target.get_contact_count() > 1:
		speed = _scrape_target.linear_velocity.slide(Vector3.UP).length()
	var loudness := clampf(speed / 0.8, 0.0, 1.0)
	var target := linear_to_db(maxf(loudness * 0.55, 0.001))
	_scrape.volume_db = lerpf(_scrape.volume_db, target, 1.0 - exp(-25.0 * delta))
	_scrape.pitch_scale = 0.85 + 0.4 * loudness


func _show_hand(on: bool) -> void:
	_hand.freeze = not on
	_hand.collision_layer = Layers.CAT_PUSH if on else 0
	_hand.collision_mask = Layers.HOUSE | Layers.ITEM | Layers.FURNITURE | Layers.SHARD if on else 0
	_scrape_target = null
	_scrape.volume_db = -60.0
	_scrape.playing = on


# --- Görünüş ---

## Bileğindeki saate bakan kolun duruşu: kol ekranın soluna uzanır, ekran göze döner.
func _watch_pose() -> Transform3D:
	var back := Vector3(-0.965, -0.255, 0.060).normalized()
	var face := Vector3(0.0, 0.20, 0.98)
	face = face.slide(back).normalized()
	var basis := Basis(face.cross(back), face, back)
	var middle := Vector3(-0.004, -0.016, -0.108)
	return Transform3D(basis, middle - basis * Watch.PLACE)


func _process(delta: float) -> void:
	_watch_amount = move_toward(_watch_amount, 1.0 if _watch_time > 0.0 else 0.0, delta / 0.26)
	for i in 2:
		var side := 1 - 2 * i
		var active := side == _side
		var tip := _rest_tip(side)
		var speed := 16.0
		if active and reaching:
			tip = _camera.to_local(_hand.get_global_transform_interpolated().origin)
			# Parmak uçları ittiği eşyaya değsin, içine girmesin.
			tip -= (tip - _shoulder(side)).normalized() * 0.010
			speed = 40.0
		elif active and _swat_time >= 0.0:
			tip = _swat_tip(side, _swat_time)
			speed = 45.0
		elif active and _pressed:
			# Vurmaya hazırlanırken pati havaya kalkar.
			tip = Vector3(0.105 * side, -0.045, -_rest_depth * 0.95)
			speed = 26.0
		_tips[i] = _tips[i].lerp(tip, 1.0 - exp(-speed * delta))
		_pose(_arms[i], side, _tips[i])
		var free := not _cat.climb.on or active and (reaching or _swat_time >= 0.0 or _pressed) or not side > 0 and _watch_amount > 0.0
		_hanging[i] = move_toward(_hanging[i], 0.0 if free else 1.0, delta / 0.12)
		if _hanging[i] > 0.0:
			_hang(i, side)
	if _watch_amount > 0.0:
		_arms[1].transform = _arms[1].transform.interpolate_with(_watch_pose(), smoothstep(0.0, 1.0, _watch_amount))


## Boştaki pati ekranın altında durur, yürürken sırayla adım atar.
func _rest_tip(side: int) -> Vector3:
	var tip := Vector3(0.078 * side, -0.108, -_rest_depth)
	if not _cat.is_on_floor():
		# Havada patiler öne uzanır.
		return tip + Vector3(-0.012 * side, 0.026, -0.03 if _rest_depth > 0.15 else 0.0)
	var pace := clampf(_cat.ground_speed() / _cat.walk_speed, 0.0, 1.6)
	var phase := _cat.stride() * TAU + (0.0 if side > 0 else PI)
	return tip + Vector3(0.0, maxf(0.0, sin(phase)) * 0.016 - 0.006, cos(phase) * 0.022) * pace


## Vuruşun izlediği yol: kalkar, eşyaya iner, karşı yana savrulur, geri döner.
func _swat_tip(side: int, time: float) -> Vector3:
	var hit := _camera.to_local(_swat_point) + Vector3(0.0, 0.0, 0.02)
	hit = hit.limit_length(0.55)
	var ready := Vector3(0.12 * side, -0.02, -minf(_rest_depth, 0.19))
	var past := hit + Vector3(-0.17 * side, -0.035, 0.05)
	if time < HIT_AT:
		return ready.lerp(hit, ease(time / HIT_AT, 0.6))
	if time < 0.12:
		return hit.lerp(past, ease((time - HIT_AT) / 0.07, 0.5))
	return past.lerp(_rest_tip(side), smoothstep(0.12, SWAT_TIME, time))


## Pati duvarda: tabanı yüzeye yaslı, kol aşağıdan uzanır. Yeri dünyada durur, kamera dönse de kaymaz.
func _hang(index: int, side: int) -> void:
	var climb := _cat.climb
	if climb.on:
		var tip := climb.paws[index] + climb.normal * PALM
		var back := (Vector3.DOWN * 0.86 + climb.normal * 0.62 + climb.right() * side * 0.10).normalized()
		var top := climb.normal.slide(back).normalized()
		_grip[index] = Transform3D(Basis(top.cross(back), top, back), tip)
	var place := _camera.global_transform.affine_inverse() * _grip[index]
	_arms[index].transform = _arms[index].transform.interpolate_with(place, smoothstep(0.0, 1.0, _hanging[index]))


func _shoulder(side: int) -> Vector3:
	return Vector3(0.062 * side, -0.185, 0.06)


## Kolu omuzdan patinin ucuna uzatır.
func _pose(arm: Node3D, side: int, tip: Vector3) -> void:
	var back := (_shoulder(side) - tip).normalized()
	var right := Vector3.UP.cross(back).normalized()
	arm.transform = Transform3D(Basis(right, back.cross(right), back), tip)
