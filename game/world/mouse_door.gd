class_name MouseDoor
extends Node3D
## Fındık'ın duvar dibindeki kalpli kapısı: kapağı, feneri, ünlem balonu ve kapıdan girip çıkan Fındık.
##
## Evin cephesi odanın sahnesindeki FindikKapisi eşyasıdır; patiyi o duyar, kediyi o durdurur. Oynayan parçalar ayrı
## modeldedir (assets/house/findik_kapagi.glb). Ne söyleneceğini kapı bilmez: pati değince yalnızca poked der, çağıran
## come_out() ve go_home() ile yönetir.

## Kapıya ya da dışarıdaki Fındık'a pati atıldı.
signal poked

enum State {HOME, PEEKING, OUT}

const PARTS := "res://assets/house/findik_kapagi.glb"
const WARM := Color(1.0, 0.76, 0.42)
## Kapağın açıklığı: kapalı, aralık, ardına kadar (menteşe solda, dışa açılır)
const LEAF: Array[float] = [0.0, 1.22, 1.95]
## Fındık'ın durakları (kapının eksenlerinde): içeride, aralıktan bakarken, eşikte, paspasta
const INSIDE := Vector3(0.0, 0.004, 0.030)
const GAP := Vector3(0.010, 0.004, 0.070)
const STEP := Vector3(0.0, 0.004, 0.088)
const MAT := Vector3(0.0, 0.0045, 0.144)
## İçerideyken biraz küçülür: derine gitmiş gibi durur, kapanan kapağa da değmez.
const DEEP := 0.84
## Kedi bu kadar yaklaşınca bakar, bu kadar uzaklaşınca girer.
const NEAR := 1.3
const AWAY := 1.6
## Kediye bu aralıkla bakılır (saniye).
const TICK := 0.25
## İçeri girdikten sonra bir süre kapıyı aralamaz.
const REST := 6.0
const HALO := 0.20
const SPILL := 0.34


## Bir durağa hoplayış
class Hop:
	var to: Vector3
	var height: float
	var seconds: float

	func _init(place: Vector3, arc: float, time: float) -> void:
		to = place
		height = arc
		seconds = time


var state := State.HOME
var findik: Findik
## Söyleyeceği var: fener nabız gibi parlar, kapının üstünde pembe "!" balonu zıplar.
var alert := false:
	set(value):
		alert = value
		if findik:
			_wake()
## Dışarıdayken gözünü kediden ayırmaz. Kapalıyken nereye bakacağını çağıran söyler (findik.look_to).
var follows_cat := true
## Kapıyı şu an yöneten görev (direct). Varken Fındık kediyi görünce kendiliğinden bakmaz.
var _director: Node

var _cat: Node3D
var _area := Rect2()
var _here := false
var _rest := 0.0
var _linger := 0.0

var _leaf: Node3D
var _lantern: Node3D
var _balloon: Node3D
var _balloon_place := Vector3.ZERO
var _halo: Sprite3D
## Çağırırken kalpli pencere de ışır.
var _heart: Sprite3D
var _spill: Sprite3D
var _body: Fixture
var _timer: Timer

var _time := 0.0
var _hops: Array[Hop] = []
var _from := INSIDE
var _at := INSIDE
var _travelled := 0.0
var _crowded := 0.0
var _closing := false
var _swing := Findik.Spring.new(62.0, 8.5)
var _sway := Findik.Spring.new(55.0, 1.6)
var _pop := Findik.Spring.new(150.0, 11.0)


func _init() -> void:
	physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF


func _ready() -> void:
	set_process(false)


## Odadaki FindikKapisi eşyasına kurulur.
func fit(base: Fixture) -> void:
	global_transform = base.global_transform
	var middle := to_global(Vector3(0.0, 0.0, 0.3))
	for area: Rect2 in Plan.AREAS.values():
		if area.has_point(Vector2(middle.x, middle.z)):
			_area = area.grow(0.15)
	var parts: Node3D = (load(PARTS) as PackedScene).instantiate()
	add_child(parts)
	for part: MeshInstance3D in parts.find_children("*", "MeshInstance3D", true, false):
		part.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
	_leaf = parts.find_child("kapak")
	_lantern = parts.find_child("fener")
	_balloon = parts.find_child("balon")
	_balloon_place = _balloon.position
	_balloon.hide()
	# Haleler duvara koşut durur: kameraya dönselerdi yandan bakınca cepheyi keserlerdi.
	_halo = _make_glow(0.32, Vector3(_lantern.position.x, _lantern.position.y - 0.030, 0.112))
	_heart = _make_glow(0.20, Vector3(0.0, 0.106, 0.110))
	_heart.hide()
	# Açık kapaktan paspasa vuran ışık
	_spill = _make_glow(0.30, Vector3(0.0, 0.0075, 0.135))
	_spill.axis = Vector3.AXIS_Y
	_spill.scale = Vector3(0.75, 1.0, 1.0)
	_spill.hide()
	findik = Findik.new()
	findik.name = "Findik"
	findik.head_only = true
	findik.position = INSIDE
	findik.hide()
	add_child(findik)
	_body = _make_body()
	add_child(_body)
	base.swatted.connect(_on_swat)
	_body.swatted.connect(_on_swat)
	_timer = Timer.new()
	_timer.wait_time = TICK
	_timer.timeout.connect(_look_around)
	add_child(_timer)
	_glow()
	if alert:
		_wake()


## Gözlediği kedi: yaklaşınca kapağı aralayıp ona bakar, uzaklaşınca içeri girer.
func watch(cat: Node3D) -> void:
	_cat = cat
	if cat:
		_timer.start()
	else:
		_timer.stop()


## Kapağı aralayıp başını uzatır. Kedi yakında değilse az sonra kendiliğinden girer.
func peek(seconds := 3.0) -> void:
	if state != State.HOME:
		return
	state = State.PEEKING
	_linger = seconds
	_open(-9.0)
	findik.head_only = true
	findik.play(&"peek")
	_go([Hop.new(GAP, 0.004, 0.30)])


## Kapak açılır; Fındık hoplaya hoplaya paspasa çıkar, el sallar. go_home() denene kadar dışarıda kalır.
func come_out() -> void:
	if state == State.OUT:
		return
	_open(-4.0)
	state = State.OUT
	findik.play(&"idle")
	_go([Hop.new(STEP, 0.020, 0.22), Hop.new(_porch(), 0.030, 0.27)])


## Geri geri hoplayıp içeri girer, kapak arkasından kapanır.
func go_home() -> void:
	if state == State.HOME:
		return
	var was_out := state == State.OUT
	state = State.HOME
	_rest = REST
	_body.collision_layer = 0
	findik.talking = false
	findik.look_ahead()
	findik.head_only = true
	findik.play(&"idle")
	var inside := Hop.new(INSIDE, 0.004, 0.22)
	if was_out and _at.z > STEP.z + 0.01:
		_go([Hop.new(STEP, 0.024, 0.28), inside])
	else:
		_go([inside])


## Görev kapının yönetimini ister. Başka bir görevdeyse olmaz: saklambaç sürerken defile başlamasın.
func direct(mission: Node) -> bool:
	if is_directed() and _director != mission:
		return false
	_director = mission
	return true


## Görev işini bitirdi; biten görev silinince de kapı kendiliğinden boşa çıkar.
func undirect(mission: Node) -> void:
	if is_directed() and _director == mission:
		_director = null


func is_directed() -> bool:
	return is_instance_valid(_director)


## Dışarı çıktı, hoplamayı bitirdi, paspasta duruyor.
func is_standing() -> bool:
	return state == State.OUT and _hops.is_empty()


## Arkasında biri kıkırdıyormuş gibi kapak titrer, fener sallanır.
func rattle() -> void:
	_swing.speed += 1.5
	_sway.speed += 4.0
	_wake()


# --- Kediyi gözlemek ---

func _look_around() -> void:
	if not is_instance_valid(_cat):
		_timer.stop()
		return
	var at := _cat.global_position
	_here = _area.has_point(Vector2(at.x, at.z))
	_rest = maxf(0.0, _rest - TICK)
	var far := at.distance_to(global_position) if _here else INF
	match state:
		State.HOME:
			if far < NEAR and _rest <= 0.0 and not findik.visible and not is_directed():
				peek()
		State.PEEKING:
			_linger = 0.6 if far < AWAY and not is_directed() else _linger - TICK
			if _linger <= 0.0:
				go_home()
		State.OUT:
			# Gövdesi, kedinin içinde belirip onu itmesin diye ancak araları açılınca katılaşır.
			if _body.collision_layer == Layers.GRANNY and Vector2(at.x, at.z).distance_to(Vector2(_body.global_position.x, _body.global_position.z)) > 0.17:
				_body.collision_layer = Layers.HOUSE
	_wake()


## Dışarıda duracağı yer: paspasın ortası. Kedi dibindeyse eşiğe çekilip ona yer açar.
func _porch() -> Vector3:
	if is_instance_valid(_cat):
		var at := to_local(_cat.global_position)
		if absf(at.x) < 0.17 and at.y < 0.3:
			return Vector3(MAT.x, MAT.y, clampf(at.z - 0.165, STEP.z, MAT.z))
	return MAT


func _on_swat(_at: Vector3, _normal: Vector3, _direction: Vector3) -> void:
	_sway.speed += 5.0
	if state == State.HOME:
		_swing.speed += 1.4
	elif findik.visible:
		findik.land(0.6)
		findik.squeak()
	_wake()
	poked.emit()


# --- Hareket ---

## İşlenmesi gereken bir şey varsa uyanır, yoksa uyur: içerideki Fındık hiç işlem harcamaz.
func _wake() -> void:
	var on := _is_moving() or _here and (state != State.HOME or alert)
	set_process(on)
	if findik.visible:
		findik.set_process(on)


func _is_moving() -> bool:
	return not _hops.is_empty() or _closing or absf(_sway.speed) + absf(_sway.at) > 0.02 \
			or absf(_swing.at - _wanted_leaf()) + absf(_swing.speed) > 0.01 or absf(_pop.at - _wanted_pop()) + absf(_pop.speed) > 0.01


func _open(volume: float) -> void:
	_closing = false
	_swing.speed += 2.0
	_sway.speed += 2.6
	if not findik.visible:
		findik.show()
		_place_mouse(0.0)
	Sfx.play(&"findik_kapi", to_global(Vector3(0.0, 0.10, 0.08)), volume)
	set_process(true)


func _go(hops: Array[Hop]) -> void:
	_hops = hops
	_from = _at
	_travelled = 0.0
	set_process(true)


func _process(delta: float) -> void:
	delta = minf(delta, 0.05)
	_time += delta
	if follows_cat and state != State.HOME and is_instance_valid(_cat):
		findik.look_to(_cat.global_position + Vector3.UP * 0.22)
	if not _hops.is_empty():
		_travel(delta)
	elif state == State.OUT:
		_make_room(delta)
	_move_leaf(delta)
	_lantern.rotation = Vector3(0.35 * _sway.at, 0.0, _sway.follow(0.0, delta))
	_bounce(delta)
	_glow()
	_wake()


func _travel(delta: float) -> void:
	# Kapak aralanmadan dışarı uzanmaz.
	if _from.z < GAP.z and state != State.HOME and _swing.at < 0.5:
		return
	var hop := _hops[0]
	_travelled = minf(_travelled + delta / hop.seconds, 1.0)
	_at = _from.lerp(hop.to, _travelled)
	_place_mouse(hop.height * 4.0 * _travelled * (1.0 - _travelled))
	if _travelled < 1.0:
		return
	findik.land(hop.height * 36.0)
	_from = hop.to
	_travelled = 0.0
	_hops.pop_front()
	if _hops.is_empty():
		_arrive()


func _place_mouse(lift: float) -> void:
	findik.position = _at + Vector3.UP * lift
	findik.scale = Vector3.ONE * lerpf(DEEP, 1.0, clampf(inverse_lerp(INSIDE.z, GAP.z, _at.z), 0.0, 1.0))


func _arrive() -> void:
	match state:
		State.HOME:
			_closing = true
			_swing.speed -= 1.0
		State.OUT:
			if findik.head_only:
				findik.head_only = false
				if findik.pose == &"idle":
					findik.play(&"wave", 2.0)
				Sfx.play(&"findik_sevin", findik.global_position, -8.0)
			_body.position = _at
			_body.collision_layer = Layers.GRANNY


## Kedi üstüne gelirse eşiğe çekilir, uzaklaşınca yine paspasa çıkar.
func _make_room(delta: float) -> void:
	var place := _porch()
	_crowded = _crowded + delta if absf(place.z - _at.z) > 0.018 else 0.0
	if _crowded > (0.05 if place.z < _at.z else 0.7):
		_crowded = 0.0
		_go([Hop.new(place, 0.012, 0.20)])


func _wanted_leaf() -> float:
	if state == State.PEEKING and is_instance_valid(_cat):
		# Kedi menteşe tarafındaysa kapak Fındık'ı örtmesin diye daha çok açılır.
		var at := to_local(_cat.global_position)
		return lerpf(LEAF[State.PEEKING], LEAF[State.OUT] + 0.15, smoothstep(0.05, 0.50, -at.x / maxf(at.z, 0.05)))
	# İçeri giren Fındık eşikten çekilmeden kapak kapanmaz.
	if state == State.HOME and not _closing and findik.visible:
		return LEAF[State.PEEKING]
	return LEAF[state]


func _move_leaf(delta: float) -> void:
	_swing.follow(_wanted_leaf(), delta)
	if _swing.at < 0.0:
		# Kasaya değdi: hafifçe seker.
		_swing.at = 0.0
		_swing.speed *= -0.22
	if _closing and _swing.at < 0.16:
		_closing = false
		findik.hide()
		_sway.speed += 1.6
		Sfx.play(&"findik_kapi", to_global(Vector3(0.0, 0.10, 0.08)), -12.0, 0.88)
	_leaf.rotation.y = -_swing.at


func _wanted_pop() -> float:
	return 1.0 if alert and state != State.OUT else 0.0


## Ünlem balonu: yerinde zıplar, konarken yayılır, hep kediye döner.
func _bounce(delta: float) -> void:
	var size := maxf(_pop.follow(_wanted_pop(), delta), 0.0)
	_balloon.visible = size > 0.02
	if not _balloon.visible:
		return
	var beat := fmod(_time * 1.5, 1.0)
	var up := 4.0 * beat * (1.0 - beat)
	var flat := 0.16 * maxf(0.0, 1.0 - up * 4.0)
	_balloon.position = _balloon_place + Vector3.UP * up * 0.028
	_balloon.scale = Vector3(1.0 + flat, 1.0 - flat, 1.0 + flat) * size
	if is_instance_valid(_cat):
		var way := to_local(_cat.global_position) - _balloon_place
		_balloon.rotation.y = clampf(atan2(way.x, maxf(way.z, 0.01)), -1.1, 1.1)


## Fenerin halesi ve kapıdan vuran ışık. Gerçek ışık değildir; tarayıcı sürümünde de bedavadır.
func _glow() -> void:
	var beat := 0.5 + 0.5 * sin(_time * 4.4)
	var pulse := beat * beat if alert else 0.0
	_halo.modulate.a = RoomLight.cover(HALO + 0.50 * pulse)
	_halo.scale = Vector3.ONE * (1.0 + 0.30 * pulse)
	_lantern.scale = Vector3.ONE * (1.0 + 0.12 * pulse)
	_heart.visible = pulse > 0.02 and _swing.at < 0.1
	_heart.modulate.a = RoomLight.cover(0.34 * pulse)
	var open := clampf(_swing.at / LEAF[State.OUT], 0.0, 1.0)
	_spill.visible = open > 0.03
	_spill.modulate.a = RoomLight.cover(SPILL * open)


# --- Kurulum ---

func _make_glow(size: float, at: Vector3) -> Sprite3D:
	var glow := Sprite3D.new()
	glow.texture = load(Effects.FOLDER % "nokta")
	glow.pixel_size = size / glow.texture.get_width()
	glow.shaded = false
	glow.modulate = Color(WARM, 0.0)
	glow.position = at
	glow.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	glow.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
	add_child(glow)
	return glow


## Dışarıdaki Fındık'a da pati atılabilsin.
func _make_body() -> Fixture:
	var body := Fixture.new()
	body.name = "Govde"
	body.stuff = &"yumusak"
	body.kind = &"findik"
	body.box = AABB(Vector3(-0.055, 0.0, -0.045), Vector3(0.110, 0.135, 0.090))
	body.collision_layer = 0
	body.collision_mask = 0
	var shape := CollisionShape3D.new()
	var capsule := CapsuleShape3D.new()
	capsule.radius = 0.043
	capsule.height = 0.130
	shape.shape = capsule
	shape.position.y = 0.065
	body.add_child(shape)
	return body
