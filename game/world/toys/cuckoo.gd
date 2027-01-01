class_name Cuckoo
extends Toy
## Guguklu saat: sarkacı sallanır; ara sıra kapağı açılır, guguk kuşu yayının ucunda fırlayıp öter. Saate pati atılınca
## da kuş bakmaya çıkar. Dışarıdaki kuşa pati değerse şaşırıp içeri kaçar.

## Dışarıdaki kuşa pati değdi.
signal tapped

const STILL := preload("res://game/world/still.gd")
const MODEL := "res://assets/props/%s.glb"
## Kuşun deliği ile sarkacın asıldığı yer, saatin eksenlerinde.
const HOLE := Vector3(0.0, 0.076, 0.1165)
const HANG := Vector3(0.0, -0.140, 0.060)
const LEAF := 0.047
## Kuşun deliğe göre yeri: içeride, dışarıda. Kapağın açıklığı (radyan).
const INSIDE := -0.088
const OUTSIDE := 0.052
const WIDE := 2.05
## "Gu" ile "guk": seste kaç saniye arayla geldiği.
const NOTES: Array[float] = [0.0, 0.34]
const STAY := 1.9
## Patinin yetiştiği uzaklık (metre) ve kuşun tutulmuş sayıldığı açı (derece).
const REACH := 0.74
const ANGLE := 21.0
## Kedi odadayken kendiliğinden bu aralıkla öter (saniye).
const EVERY := Vector2(28.0, 50.0)
const SWING := 0.20
## Kedi bundan uzaktayken sarkaç durur, kuş çıkmaz (metre).
const AWAY := 6.5

## Görev sırasında kuş ancak görev çağırınca çıkar; saate vurmak işe yaramaz.
var shy := false

var _leaf: Node3D
var _bird: Node3D
var _heart: Node3D
var _open := Findik.Spring.new(170.0, 13.0)
var _slide := Findik.Spring.new(240.0, 13.0)
var _spin := Findik.Spring.new(46.0, 2.6)
## Dışarıda kalacağı süre ve fırladığından beri geçen süre.
var _stay := 0.0
var _since := 0.0
var _sung := NOTES.size()
var _next := 12.0
var _time := 0.0


func fit() -> void:
	physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	_leaf = _part("guguk_kapagi", HOLE + Vector3(-LEAF, 0.0, 0.003))
	_bird = _part("guguk_kusu", HOLE + Vector3.BACK * INSIDE)
	_heart = _part("guguk_sarkaci", HANG)
	_bird.hide()
	base.swatted.connect(_on_clock_swatted)


func meet() -> void:
	cat.paws.swung.connect(_on_swung)


func _part(model: String, at: Vector3) -> Node3D:
	var made: Node3D = STILL.new()
	add_child(made)
	made.show_model(load(MODEL % model), base.tint)
	made.position = at
	return made


func is_out() -> bool:
	return _stay > 0.0


## Kuşun gövdesinin ortası; içerideyken deliğin önü.
func bird_at() -> Vector3:
	return to_global(HOLE + Vector3(0.0, 0.0, OUTSIDE + 0.033))


## Kapak açılır, kuş fırlayıp "gu-guk!" der; seconds kadar dışarıda bekler.
func call_out(seconds := STAY) -> void:
	if is_out():
		return
	_stay = seconds
	_since = 0.0
	_sung = 0
	_open.speed += 9.0
	_bird.show()
	Sfx.play(&"guguk", bird_at(), 1.0)


func _on_clock_swatted(_at: Vector3, _normal: Vector3, _direction: Vector3) -> void:
	_spin.speed += 1.5
	if not is_out() and not shy:
		call_out()


func _on_swung() -> void:
	if not is_out() or _since < 0.10:
		return
	var way := bird_at() - cat.eye_position()
	if way.length() < REACH and cat.look_direction().angle_to(way) - asin(minf(1.0, 0.07 / maxf(way.length(), 0.01))) < deg_to_rad(ANGLE):
		_tap()


## Kuş fırıl fırıl döner, tepesinde yıldızlarla içeri kaçar.
func _tap() -> void:
	_stay = minf(_stay, 0.34)
	_since = -1.0
	_spin.speed += 34.0
	_slide.speed += 2.2
	Sfx.play(&"guguk", bird_at(), -1.0, 1.75)
	Effects.burst(house, bird_at(), &"yildiz", {
		count = 9, seconds = 0.9, size = 0.06, speed = 0.9, spread = 180.0, gravity = 0.6, color = Color(1.0, 0.84, 0.42), bright = true})
	Effects.burst(house, bird_at(), &"tuy", {count = 5, seconds = 1.3, size = 0.06, speed = 0.5, spread = 180.0, gravity = 0.5, color = Color(0.72, 0.86, 1.0)})
	tapped.emit()


func _process(delta: float) -> void:
	if cat == null or cat.global_position.distance_to(base.global_position) > AWAY:
		return
	delta = minf(delta, 0.05)
	_time += delta
	_heart.rotation.z = SWING * sin(_time * PI)
	if is_out():
		_since += delta
		_stay -= delta
		if _sung < NOTES.size() and _since >= NOTES[_sung]:
			# Her notada öne doğru bir kez daha uzanır.
			_slide.speed += 2.6
			_sung += 1
	elif not shy:
		_next -= delta
		if _next <= 0.0:
			_next = randf_range(EVERY.x, EVERY.y)
			if house.room_at(cat.global_position) == house.room_at(base.center()):
				call_out()
	var steps := ceili(delta / 0.012)
	for i in steps:
		_animate(delta / steps)


func _animate(delta: float) -> void:
	var out := is_out()
	# Kapak kuştan önce açılır, o girmeden kapanmaz.
	_open.follow(WIDE if out or _slide.at > 0.25 else 0.0, delta)
	if _open.at < 0.0:
		_open.at = 0.0
		_open.speed *= -0.25
	_leaf.rotation.y = -_open.at
	_slide.follow(1.0 if out and _open.at > 0.5 else 0.0, delta)
	_spin.follow(0.0, delta)
	_bird.visible = out or _slide.at > 0.03
	_bird.position = HOLE + Vector3.BACK * lerpf(INSIDE, OUTSIDE, clampf(_slide.at, 0.0, 1.35))
	_bird.rotation = Vector3(0.10 * sin(_time * 9.0) * clampf(_slide.at, 0.0, 1.0), 0.0, _spin.at)
