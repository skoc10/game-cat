class_name Cat
extends CharacterBody3D
## Kedinin gövdesi ve bakışı: yürür, koşar, sinsice yürür, zıplar, kenarlara tutunur, duvara tırmanır (Climb).

signal stepped(speed: float)
signal jumped
signal leaped
signal landed(speed: float)
signal meowed
## Ağzında açık şemsiyeyle bu kadar süzülüp yere indi (saniye).
signal glided(seconds: float)
## Görevde başına bir şapka geçti; ad boşsa çıktı.
signal hat_changed(model: StringName, tint: Color)

const STAND_HEIGHT := 0.28
const SNEAK_HEIGHT := 0.20
const STAND_EYE := 0.25
const SNEAK_EYE := 0.15
const RADIUS := 0.10

@export_group("Yürüme")
@export var walk_speed := 1.5
@export var run_speed := 3.6
@export var sneak_speed := 0.6
@export var acceleration := 16.0
@export var air_acceleration := 7.0
## Zıplamadan aşılabilen basamak (metre).
@export var step_height := 0.09

@export_group("Zıplama")
## Tuş basılı tutulursa çıkılan yükseklik (metre). Masaya ve konsola yeter.
## Erken bırakılırsa sıçrayış kısa kalır; dokunup bırakmak sandalyeye yeter.
@export var leap_height := 1.15
## Yükselirken tuş bırakılınca yer çekimi bu kadar katına çıkar.
@export var release_gravity_scale := 4.0
## Uzağa atlarken yatay hızın çarpanı.
@export var leap_boost := 1.25
@export var gravity := 12.0
## Düşüş yükselişten hızlıdır; zıplama böyle daha çevik hissettirir.
@export var fall_gravity_scale := 1.35
## Kedinin yetişemediği kenara tutunup çekilebildiği pay (metre).
@export var ledge_reach := 0.27

@export_group("Bakış")
## Fare bir birim oynadığında dönülen açı (derece).
@export var mouse_sensitivity := 0.12
## Gamepad çubuğu sonuna kadar itildiğinde dönme hızı (derece/saniye).
@export var stick_speed := 150.0
@export var max_pitch := 80.0

## Bu süreden uzun basılan zıplama uzağa atlamaya döner (saniye).
const LEAP_HOLD := 0.15
## Tuşa ne kadar kısa dokunulursa dokunulsun kedi bu süre yükselir (saniye).
const SHORTEST_RISE := 0.07
## Kenardan düştükten hemen sonra ya da yere değmeden hemen önce basılan zıplama da sayılır.
const COYOTE_TIME := 0.10
const JUMP_BUFFER := 0.12
const FLOOR_SNAP := 0.05
## Yalnızca oyuncunun gördüğü patiler ve yalnızca aynaların, fotoğrafların gördüğü gövde (görünürlük katmanı).
const PAWS_LAYER := 1 << 18
const BODY_LAYER := 1 << 19

## Gövdenin ortası gözün bu kadar gerisindedir (metre).
const BODY_BACK := 0.135
## Duvardayken göz bu kadar geri çekilir; yoksa oyuncu yalnızca duvarın bir karışını görür (metre).
const CLIMB_BACK := 0.17
## Kımıldamadan durunca bu kadar sonra oturur (saniye).
const SIT_AFTER := 5.0
## Una bulanan kedi bu kadar beyaz kalır (saniye).
const FLOUR_SECONDS := 40.0
## Açık şemsiyeyle bundan hızlı düşülmez (metre/saniye).
const GLIDE := 0.62

## Pati uzanırken fareyi pati kullanır, kamera dönmez.
var look_locked := false
var sneaking := false
## Bavul gibi saklanma yerinde çömelmiş mi? Yerini Hideouts değil, görev ya da ev söyler.
var hideout: Node3D
## Kediyi taşıyan (Nine) ya da boş.
var holder: Node3D
## Açılış ve final sahnelerinde oyuncu bakabilir ama yürüyemez.
var frozen := false
## Islak ve sabunlu yerde kayar: 1 normal, 0 hiç tutunamaz.
var footing := 1.0
## Arka ayakları üstünde dikilince göz bu kadar yükselir (metre).
var rear := 0.0
## Koşu tekerinde: tuşlar kediyi götürmez, altındaki zemini kaydırır; patiler treadmill hızıyla koşar (metre/saniye).
var riding := false
var treadmill := 0.0
## Karaokede: miyav daha sık çıkar, sesini şarkıya göre görev çalar.
var singing := false
## Duvara tutunmuşsa hareketi bu yönetir.
var climb := Climb.new(self)
## Havada, çünkü zıpladı; bir yerden düşen kedi kendiliğinden duvara tutunmaz.
var sprung := false

var _air_time := 0.0
var _jump_buffer := 0.0
var _jump_time := -1.0
var _ledge_time := 0.0
var _ledge_direction := Vector3.ZERO
var _fall_speed := 0.0
## Yerde gerçekten alınan yolun hızı; duvara dayanan kedinin hızı sıfırdır.
var _ground_speed := 0.0
var _stride := 0.0
var _meow_wait := 0.0

var _eye := STAND_EYE
var _step_offset := 0.0
var _body_height := 0.0
var _dip := 0.0
var _dip_velocity := 0.0
var _run_amount := 0.0
## Tırmanırken gözün duvardan uzaklaşması.
var _pull := Vector3.ZERO
var _flour := 0.0
var _glide := 0.0
var _brim: Node3D
var _purr: AudioStreamPlayer3D
var _still := 0.0
var _body_yaw := 0.0
var _pusher_rest := 0

## Kedinin görünüşü ve tam gövdesi. Oyuncu gövdeyi görmez; aynalar, fotoğraflar ve ana menü görür.
var look := CatLook.new()
var body: CatBody
## Ana menüde ve açılışta gövdenin duruşu buradan verilir; boşsa kendisi seçer.
var forced_pose := &""

@onready var head: Node3D = $Head
@onready var camera: Camera3D = $Head/Camera3D
@onready var paws: Paws = $Head/Camera3D/Paws
@onready var mouth: Mouth = $Head/Camera3D/Mouth
@onready var reach: Reach = $Head/Camera3D/Reach
@onready var _shape: CollisionShape3D = $Body
@onready var _pusher_shape: CollisionShape3D = $Pusher/Body


func _ready() -> void:
	# Baş gövdeyi ekran karesiyle izler; fizik karesine bağlı kalsa bakış takılırdı.
	head.top_level = true
	head.rotation.y = global_rotation.y
	global_rotation = Vector3.ZERO
	body = preload("res://game/player/cat_body.tscn").instantiate()
	body.top_level = true
	body.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	add_child(body)
	body.set_layers(BODY_LAYER)
	_body_yaw = head.rotation.y
	wear(look)
	_body_height = global_position.y
	_follow_body(0.0)


func _unhandled_input(event: InputEvent) -> void:
	var motion := event as InputEventMouseMotion
	if motion and not look_locked and Input.mouse_mode == Input.MOUSE_MODE_CAPTURED:
		turn(-mouse_units(motion) * mouse_sensitivity * Settings.look_speed)
	elif event.is_action_pressed("jump"):
		_jump_buffer = JUMP_BUFFER
	elif event.is_action_pressed("meow") and _meow_wait <= 0.0:
		_meow_wait = 0.12 if singing else 0.45
		if not singing:
			Sfx.play(&"miyav", camera.to_global(Vector3(0, -0.05, -0.1)), -4.0, 1.05)
		meowed.emit()


## Dolaptan seçileni giyer: gövde, önündeki patiler ve kollar birlikte değişir.
func wear(what: CatLook) -> void:
	look.from_dict(what.to_dict())
	body.wear(look)
	paws.wear(look)


## Oyun dururken basılı kalan tuşlar yarım kalmasın.
func cancel_actions() -> void:
	paws.cancel()
	mouth.cancel()


# --- Başına gelenler ---

## Nine ensesinden tuttu.
func be_held(by: Node3D) -> void:
	cancel_actions()
	climb.let_go()
	if mouth.item:
		mouth.drop()
	holder = by
	velocity = Vector3.ZERO
	_shape.disabled = true
	_pusher_shape.disabled = true


## Verilen yere bırakılır, forward yönüne bakar.
func put_down(at: Vector3, forward: Vector3) -> void:
	holder = null
	_shape.disabled = false
	_pusher_shape.disabled = false
	place(at, forward)


## Kediyi başka bir yere götürür (bölüm başı, kutudan çıkış, testler).
func place(at: Vector3, forward := Vector3.ZERO) -> void:
	if mouth.item:
		mouth.item.global_position += at - global_position
	climb.let_go()
	# Eşyaları iten gövde bir an çekilir; yoksa değdiği eşyayı ışınlanmanın hızıyla fırlatır.
	_pusher_shape.disabled = true
	_pusher_rest = 2
	global_position = at
	velocity = Vector3.ZERO
	_jump_time = -1.0
	_jump_buffer = 0.0
	_ledge_time = 0.0
	_step_offset = 0.0
	_pull = Vector3.ZERO
	reset_physics_interpolation()
	_body_height = at.y
	if forward != Vector3.ZERO:
		head.rotation.y = atan2(-forward.x, -forward.z)
		camera.rotation.x = 0.0
		_body_yaw = head.rotation.y


## Nine kediyi göremez: saklanma yerinde çömelmiş.
func is_hidden() -> bool:
	return hideout != null and sneaking


func purr(on: bool) -> void:
	if _purr == null:
		_purr = AudioStreamPlayer3D.new()
		_purr.stream = Sfx.looped(&"mirilti")
		_purr.bus = &"Oda"
		_purr.volume_db = -4.0
		add_child(_purr)
	if _purr.playing != on:
		_purr.playing = on


## Una bulanır; bir süre sonra silkinip temizlenir.
func cover_in_flour(seconds := FLOUR_SECONDS) -> void:
	if _flour <= 0.0:
		paws.set_flour(1.0)
		body.set_flour(1.0)
	_flour = seconds


## Tüyleri fön yemiş gibi kabarır (0-1); bir süre sonra kendiliğinden iner.
func fluff_up(amount: float) -> void:
	paws.set_fluff(amount)
	body.set_fluff(amount)


func is_floury() -> bool:
	return _flour > 0.0


## Başına eşyalardan bir şapka geçirir; boş ad çıkarır. Oyuncu kendi gözünden yalnızca siperliğini görür,
## aynada ve fotoğraflarda bütün şapka görünür.
func put_on_hat(model: StringName, tint := Color.WHITE) -> void:
	if is_instance_valid(_brim):
		_brim.queue_free()
		_brim = null
	hat_changed.emit(model, tint)
	body.borrow_hat(model != &"", tint)
	if model == &"":
		return
	_brim = preload("res://game/world/still.gd").new()
	camera.add_child(_brim)
	_brim.show_model(load("res://assets/props/%s.glb" % model), tint)
	_brim.transform = Transform3D(Basis(Vector3.RIGHT, deg_to_rad(9.0)).scaled(Vector3.ONE * 0.62), Vector3(0.0, 0.052, 0.020))
	for mesh: MeshInstance3D in _brim.find_children("*", "MeshInstance3D", true, false):
		mesh.layers = PAWS_LAYER
		mesh.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF


func shake_off() -> void:
	if _flour > 0.0:
		_flour = 0.0
		paws.set_flour(0.0)
		body.set_flour(0.0)
		Effects.flour(get_parent(), eye_position() + Vector3.DOWN * 0.08, 22)


## Farenin hareketi. Retina ekran aynı el hareketini iki kat piksel olarak bildirir.
static func mouse_units(motion: InputEventMouseMotion) -> Vector2:
	return motion.screen_relative / DisplayServer.screen_get_scale()


func _process(delta: float) -> void:
	if not look_locked:
		var stick := Input.get_vector("look_left", "look_right", "look_up", "look_down")
		turn(-stick * stick_speed * Settings.look_speed * delta)
	_follow_body(delta)


## Bakışı derece cinsinden döndürür: x sağa-sola, y yukarı-aşağı.
func turn(degrees: Vector2) -> void:
	head.rotation_degrees.y = wrapf(head.rotation_degrees.y + degrees.x, -180.0, 180.0)
	camera.rotation_degrees.x = clampf(camera.rotation_degrees.x + degrees.y, -max_pitch, max_pitch)


func _physics_process(delta: float) -> void:
	if _flour > 0.0:
		_flour -= delta
		if _flour <= 0.0:
			_flour = 0.01
			shake_off()
	if holder:
		global_position = holder.hold_point() - Vector3.UP * STAND_EYE
		velocity = Vector3.ZERO
		_ground_speed = 0.0
		return
	if _pusher_rest > 0:
		_pusher_rest -= 1
		_pusher_shape.disabled = _pusher_rest > 0
	if not climb.on:
		_update_sneak(delta)
	var wish := _wish_direction()
	var on_floor := is_on_floor()
	_air_time = 0.0 if on_floor else _air_time + delta
	sprung = sprung and not on_floor
	_jump_buffer = maxf(0.0, _jump_buffer - delta)
	_meow_wait = maxf(0.0, _meow_wait - delta)
	if _climb(wish, delta):
		return

	var wanted := _move(wish, on_floor, delta)
	_jump(delta)
	var climbed := on_floor and _climb_step(delta)
	if not on_floor:
		_grab_ledge(wish, delta)

	_fall_speed = -velocity.y
	# Basamağa çıkarken zemine yapışma kediyi geri aşağı çekerdi.
	floor_snap_length = 0.0 if climbed else FLOOR_SNAP
	move_and_slide()
	_push_furniture(wanted, delta)
	_ground_speed = maxf(Vector2(get_real_velocity().x, get_real_velocity().z).length(), treadmill)
	if is_on_floor():
		if not on_floor:
			_land()
		_walk_cycle(delta)


## Tuşların gösterdiği yön; uzunluğu 0 ile 1 arasında.
func _wish_direction() -> Vector3:
	if frozen or riding:
		return Vector3.ZERO
	var input := Input.get_vector("move_left", "move_right", "move_forward", "move_back")
	return Vector3(input.x, 0.0, input.y).rotated(Vector3.UP, head.rotation.y)


## Yatay hızı ayarlar ve oyuncunun istediği hızı döndürür (bir şeye dayanınca gerçek hız bundan azdır).
func _move(wish: Vector3, on_floor: bool, delta: float) -> Vector3:
	var speed := walk_speed
	if sneaking:
		speed = sneak_speed
	elif Input.is_action_pressed("run"):
		speed = run_speed
	var flat := Vector3(velocity.x, 0.0, velocity.z)
	if on_floor:
		flat = flat.move_toward(wish * speed, acceleration * footing * delta)
	elif wish != Vector3.ZERO:
		# Havadaki hız korunur; oyuncu yalnızca yönünü ayarlar.
		flat = flat.move_toward(wish * maxf(speed, flat.length()), air_acceleration * delta)
	velocity.x = flat.x
	velocity.z = flat.z
	return wish * speed


func _jump(delta: float) -> void:
	if frozen:
		_jump_buffer = 0.0
	if _jump_buffer > 0.0 and _air_time <= COYOTE_TIME and _jump_time < 0.0 and _can_stand():
		_jump_buffer = 0.0
		_jump_time = 0.0
		sprung = true
		velocity.y = _speed_for_height(leap_height)
		Sfx.play(&"zipla", global_position)
		jumped.emit()
		return

	var pull := gravity
	if velocity.y < 0.0:
		pull *= fall_gravity_scale
		_jump_time = -1.0
	elif _jump_time >= 0.0:
		var before := _jump_time
		_jump_time += delta
		if _jump_time > SHORTEST_RISE and not Input.is_action_pressed("jump"):
			pull *= release_gravity_scale
		elif before < LEAP_HOLD and _jump_time >= LEAP_HOLD:
			velocity.x *= leap_boost
			velocity.z *= leap_boost
			leaped.emit()
	velocity.y -= pull * delta
	if velocity.y < -GLIDE and mouth.item and mouth.item.kind == &"semsiye_acik":
		velocity.y = move_toward(velocity.y, -GLIDE, 40.0 * delta)
		_glide += delta


## Trambolin gibi bir şey kediyi bu hızla yukarı fırlatır (metre/saniye).
func bounce(speed: float) -> void:
	velocity.y = speed
	_jump_time = -1.0
	_jump_buffer = 0.0


## Zıplama tuşuna az önce basıldıysa o basışı alır; bir basış iki kez sayılmaz.
func take_jump() -> bool:
	var pressed := _jump_buffer > 0.0
	_jump_buffer = 0.0
	return pressed


## Duvardaki kediyi yürütür. Dönüş değeri, bu karede yapılacak başka hareket kalmadığıdır.
func _climb(wish: Vector3, delta: float) -> bool:
	if _ledge_time > 0.0 or not climb.holds(wish, delta):
		return false
	_jump_time = -1.0
	if climb.wants_up(wish) and not climb.is_swinging():
		_grab_ledge(-climb.normal, delta)
		if _ledge_time > 0.0:
			# Üste vardı: ön patileri kenarda, gerisi bildik çekiliş.
			climb.let_go()
			return false
	velocity = climb.velocity(wish, delta)
	_fall_speed = 0.0
	_ground_speed = 0.0
	floor_snap_length = 0.0
	move_and_slide()
	return true


## Süpürge gibi bir şey kediyi tutunduğu yerden düşürür; bir süre yeniden tutunamaz.
func knock_off(push: Vector3) -> void:
	climb.let_go(1.2)
	velocity += push


func _speed_for_height(height: float) -> float:
	return sqrt(2.0 * gravity * maxf(height, 0.0))


## Halı kenarı, kitap, minder gibi alçak engellere zıplamadan, hız kaybetmeden çıkar.
func _climb_step(delta: float) -> bool:
	var motion := Vector3(velocity.x, 0.0, velocity.z) * delta
	if motion.length() < 0.0005 or velocity.y > 0.5:
		return false
	var direction := motion.normalized()
	var up := Vector3.UP * step_height
	if not test_move(global_transform, direction * maxf(motion.length(), 0.01)):
		return false
	# Kedinin altı yuvarlak olduğu için basamağın ucuna değil biraz içine bakılır.
	var ahead := direction * 0.06
	var raised := global_transform.translated(up)
	var top := KinematicCollision3D.new()
	if test_move(global_transform, up) or test_move(raised, ahead) \
			or not test_move(raised.translated(ahead), -up, top) or top.get_normal().y < 0.7:
		return false
	var rise := step_height - top.get_travel().length()
	if rise < 0.002:
		return false
	global_position.y += rise + 0.002
	velocity.y = 0.0
	return true


## Havadayken ön patilerin yetiştiği kenarı bulur ve kediyi yukarı çeker.
func _grab_ledge(wish: Vector3, delta: float) -> void:
	if _ledge_time > 0.0:
		_ledge_time -= delta
		var push := _ledge_direction * 1.5
		velocity.x = push.x
		velocity.z = push.z
		return
	if wish.length() < 0.3 or velocity.y > 1.5 or _air_time < 0.06:
		return
	var direction := wish.normalized()
	var feet := global_position
	var over := feet + direction * (RADIUS + 0.09) + Vector3.UP * (ledge_reach + 0.03)
	var hit := _ray(over, over + Vector3.DOWN * ledge_reach)
	if hit.is_empty() or hit.normal.y < 0.7:
		return
	var rise: float = hit.position.y - feet.y
	if rise < 0.03 or not _fits(hit.position + Vector3.UP * 0.02, SNEAK_HEIGHT):
		return
	# Kedi ile kenar arasında başka bir şey varsa (sandalye arkası gibi) tutunamaz.
	var chest := feet + Vector3.UP * (rise + 0.06)
	if not _ray(chest, chest + direction * (RADIUS + 0.09)).is_empty():
		return
	# Duvardan çıkarken başının üstü de açık olmalı; değilse çıkıntının önünden dolanır (Climb).
	if climb.on and test_move(global_transform, Vector3.UP * (rise + 0.02)):
		return
	velocity.y = _speed_for_height(rise + 0.05)
	_ledge_direction = direction
	_ledge_time = velocity.y / gravity + 0.05


func _ray(from: Vector3, to: Vector3) -> Dictionary:
	return get_world_3d().direct_space_state.intersect_ray(
			PhysicsRayQueryParameters3D.create(from, to, collision_mask, [get_rid()]))


## Verilen noktada bu boyda bir kedi durabilir mi?
func _fits(feet: Vector3, height: float) -> bool:
	var capsule := CapsuleShape3D.new()
	capsule.radius = RADIUS - 0.01
	capsule.height = height
	var query := PhysicsShapeQueryParameters3D.new()
	query.shape = capsule
	query.transform = Transform3D(Basis.IDENTITY, feet + Vector3.UP * height / 2.0)
	query.collision_mask = collision_mask
	query.exclude = [get_rid()]
	return get_world_3d().direct_space_state.intersect_shape(query, 1).is_empty()


func _can_stand() -> bool:
	return not sneaking or _fits(global_position + Vector3.UP * 0.012, STAND_HEIGHT)


## Alçak bir yerin altındayken tuş bırakılsa bile ayağa kalkmaz.
func _update_sneak(_delta: float) -> void:
	var wants := Input.is_action_pressed("sneak")
	if wants == sneaking or (sneaking and not _can_stand()):
		return
	sneaking = wants
	var height := SNEAK_HEIGHT if sneaking else STAND_HEIGHT
	(_shape.shape as CapsuleShape3D).height = height
	_shape.position.y = height / 2.0
	_pusher_shape.position.y = height / 2.0


## Minder, kutu gibi büyük eşyaya yaslanınca onu yavaşça iter.
func _push_furniture(wanted: Vector3, delta: float) -> void:
	for i in get_slide_collision_count():
		var hit := get_slide_collision(i)
		var body := hit.get_collider() as RigidBody3D
		if body == null or hit.get_normal().y > 0.6:
			continue
		var into := -hit.get_normal().slide(Vector3.UP).normalized()
		var pace := minf(wanted.dot(into), walk_speed) * 0.7
		var missing := pace - body.linear_velocity.dot(into)
		if missing > 0.0:
			body.apply_impulse(into * missing * body.mass * minf(20.0 * delta, 1.0), hit.get_position() - body.global_position)
		# Çarpma kedinin hızını sıfırlar; eşyayla birlikte yürümeyi sürdürsün.
		velocity += into * maxf(0.0, pace - velocity.dot(into))


func _land() -> void:
	_jump_time = -1.0
	_ledge_time = 0.0
	if _glide > 0.0:
		glided.emit(_glide)
		_glide = 0.0
	if _fall_speed < 0.8:
		return
	_dip_velocity -= minf(_fall_speed, 6.0) * 0.11
	Sfx.play(&"inis", global_position, linear_to_db(clampf(_fall_speed / 6.0, 0.05, 0.8)))
	landed.emit(_fall_speed)


func _walk_cycle(delta: float) -> void:
	var speed := _ground_speed
	var before := floori(_stride * 2.0)
	# Hızlandıkça adım açılır.
	_stride += speed * delta / lerpf(0.26, 0.62, clampf(speed / run_speed, 0.0, 1.0))
	if speed > 0.2 and floori(_stride * 2.0) != before:
		Sfx.play(&"adim_yumusak" if _floor_is_soft() or sneaking else &"adim", global_position,
				linear_to_db(clampf(speed / run_speed, 0.25, 0.9)))
		stepped.emit(speed)


func _floor_is_soft() -> bool:
	for i in get_slide_collision_count():
		var hit := get_slide_collision(i)
		if hit.get_normal().y > 0.6 and hit.get_collider().get_meta(&"stuff", &"") == &"yumusak":
			return true
	return false


## Gözün fizik karesindeki yeri (sallanma katılmaz).
func eye_position() -> Vector3:
	return global_position + Vector3.UP * _eye


## Kameranın baktığı yön.
func look_direction() -> Vector3:
	return -camera.global_basis.z


func ground_speed() -> float:
	return _ground_speed


## Yürüyüşün neresinde olduğu; patilerin adımları bununla eşleşir (tam sayı = bir tam adım).
func stride() -> float:
	return _stride


func _follow_body(delta: float) -> void:
	var speed := _ground_speed
	var running := clampf((speed - walk_speed) / (run_speed - walk_speed), 0.0, 1.0)
	_run_amount = lerpf(_run_amount, running, 1.0 - exp(-8.0 * delta))
	_eye = lerpf(_eye, (SNEAK_EYE if sneaking else STAND_EYE) + rear, 1.0 - exp(-14.0 * delta))
	var feet := get_global_transform_interpolated().origin
	var rise := feet.y - _body_height
	_body_height = feet.y
	# Yürürken basamakların keskinliği kameraya yansımaz, göz yumuşakça yetişir.
	var walking := _air_time <= COYOTE_TIME and velocity.y < 0.5
	if walking and absf(rise) < step_height * 2.0:
		_step_offset -= rise
	_step_offset = lerpf(_step_offset, 0.0, 1.0 - exp(-16.0 * delta))
	var pull := climb.normal * _room_behind() if climb.on else Vector3.ZERO
	_pull = _pull.lerp(pull, 1.0 - exp(-9.0 * delta))
	_dip_velocity += (-_dip * 260.0 - _dip_velocity * 22.0) * minf(delta, 0.03)
	_dip += _dip_velocity * minf(delta, 0.03)

	var height := _eye + _step_offset
	var sway := 0.0
	if Settings.camera_motion:
		var amount := clampf(speed / walk_speed, 0.0, 1.0) if walking else 0.0
		height += sin(_stride * TAU * 2.0) * lerpf(0.0035, 0.009, _run_amount) * amount + _dip
		sway = sin(_stride * TAU) * 0.25 * amount
		if climb.on:
			# Bir pati uzanırken gövde öteki yana yüklenir.
			sway = lerpf(camera.rotation_degrees.z, climb.lifted() * 0.9, 1.0 - exp(-12.0 * delta))
	head.global_position = feet + Vector3.UP * maxf(height, 0.06) + _pull
	camera.rotation_degrees.z = sway
	camera.fov = Settings.fov + 6.0 * _run_amount
	_place_body(feet + Vector3.UP * _step_offset, speed, delta)


## Duvardayken gözün geri çekilebileceği yer; arkada dolap varsa içine girmez.
func _room_behind() -> float:
	var from := global_position + Vector3.UP * _eye
	var hit := _ray(from, from + climb.normal * (CLIMB_BACK + 0.06))
	return CLIMB_BACK if hit.is_empty() else maxf(0.0, from.distance_to(hit.position) - 0.06)


## Gövde gözün arkasından gelir. Baş serbestçe döner, gövde ancak çok dönünce ya da yürüyünce ona uyar.
func _place_body(feet: Vector3, speed: float, delta: float) -> void:
	_still = 0.0 if speed > 0.15 or not is_on_floor() or sneaking else _still + delta
	if climb.on and not forced_pose:
		_body_yaw = lerp_angle(_body_yaw, atan2(climb.normal.x, climb.normal.z), 1.0 - exp(-14.0 * delta))
		body.global_transform = Transform3D(Basis(Vector3.UP, _body_yaw), feet)
		body.speed = velocity.length()
		body.look_target = head.global_position + look_direction() * 2.0
		body.pose = &"climb"
		return
	var turn_left := wrapf(head.rotation.y - _body_yaw, -PI, PI)
	var slack := deg_to_rad(50.0) if speed < 0.15 else 0.0
	if absf(turn_left) > slack:
		_body_yaw += (turn_left - signf(turn_left) * slack) * (1.0 - exp(-9.0 * delta))
	var turned := Basis(Vector3.UP, _body_yaw)
	body.global_transform = Transform3D(turned, feet + turned.z * BODY_BACK)
	body.speed = speed
	body.look_target = head.global_position + look_direction() * 2.0
	if forced_pose:
		body.pose = forced_pose
	elif holder:
		body.pose = &"held"
	elif not is_on_floor() and _air_time > 0.12:
		body.pose = &"leap"
	elif speed > 0.12:
		body.pose = &"stand"
	elif sneaking:
		body.pose = &"loaf"
	else:
		body.pose = &"sit" if _still > SIT_AFTER else &"stand"
