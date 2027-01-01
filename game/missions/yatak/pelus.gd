extends Mission
## Yedinci Peluş: peluş rafındaki boşluğa otur; Nine oyuncaklarını sayarken hiç kıpırdama.

## Boşluğun ortası ve payı, rafın kendi eksenlerinde.
const GAP := Vector3(-0.045, 0.12, 0.09)
const SLACK := Vector2(0.17, 0.13)
const BEAT := 1.25
## Bu kadar kıpırdamadan durunca Nine gelir (saniye).
const COMES_AFTER := 0.8
const COLORS: Array[Color] = [Color(0.96, 0.48, 0.63), Color(1.0, 0.70, 0.28), Color(0.36, 0.78, 0.62), Color(0.42, 0.66, 0.96), Color(0.66, 0.54, 0.95), Color(0.96, 0.56, 0.42)]

var _shelf: Fixture
var _plushies: PackedStringArray
var _still := 0.0
## Sayılan peluşun sırası; sayım başlamadıysa -1.
var _step := -1
var _next := 0.0
## Ödü kopan Nine sakinleşene kadar yeniden saymaz (saniye).
var _calm := 0.0
var _called := false


func begin() -> void:
	ticks = false
	_shelf = house.fixture(&"yatak", "PelusRafi")
	_plushies = house.paths_in("yatak/Peluslar")
	goal = _plushies.size() + 1
	prepare(_plushies)
	cat.meowed.connect(_on_move)
	cat.jumped.connect(_on_move)
	cat.paws.swung.connect(_on_move)


## Kedi boşlukta, peluşların arasında mı?
func is_in_gap() -> bool:
	var at := _shelf.to_local(cat.global_position) - GAP
	return cat.holder == null and cat.is_on_floor() and absf(at.x) < SLACK.x and absf(at.z) < SLACK.y and absf(at.y) < 0.05


func _physics_process(delta: float) -> void:
	if is_done:
		return
	_calm = maxf(0.0, _calm - delta)
	var still := is_in_gap() and cat.ground_speed() < 0.08
	if _step >= 0:
		if still:
			_count_on(delta)
		else:
			_on_move()
		return
	_still = _still + delta if still else 0.0
	if _still > COMES_AFTER and not _called:
		_called = true
		call_nine("Plush")
		note(key("_HINT2"))
	if _still > COMES_AFTER and _calm <= 0.0 and nine.is_settled() and nine.global_position.distance_to(_shelf.global_position) < 1.4:
		_step = 0
		_next = 0.3
		nine.say("N_PLUSH1")


## Nine sayar: her peluşun üstünde sırası belirir, yedincisi kedidir.
func _count_on(delta: float) -> void:
	_next -= delta
	if _next > 0.0:
		return
	_next = BEAT
	if _step < _plushies.size():
		var at := _shelf.global_position + Vector3.UP * 0.5
		var plush := house.item(_plushies[_step])
		if plush:
			at = plush.center() + Vector3.UP * 0.17
		Effects.words(house, at, str(_step + 1), COLORS[_step % COLORS.size()], 0.10, 1.0)
		Sfx.play(&"say", at, -3.0, 0.9 + 0.06 * _step)
		if _step == 3:
			nine.say("N_PLUSH2")
	elif _step == _plushies.size():
		shout("%d?" % (_step + 1), Arcade.GREAT)
		Sfx.play(&"say", cat.eye_position(), -1.0, 1.4)
		_next = 1.5
	else:
		_step = -1
		nine.pet()
		nine.say("N_PLUSH3")
		finish()
		return
	_step += 1
	set_count(mini(_step, goal - 1))


## Peluş kımıldadı!
func _on_move() -> void:
	if _step < 0 or is_done:
		return
	_step = -1
	_still = 0.0
	_calm = 3.5
	count = 0
	progressed.emit(self)
	nine.startle("N_PLUSH4")
	story.retry(self)


func hint() -> String:
	return key("_HINT2") if _called else key("_HINT")


func end() -> void:
	if is_done:
		Effects.hearts(house, cat.eye_position() + cat.look_direction() * 0.5, 8)


func focus() -> Vector3:
	return _shelf.global_position + Vector3.UP * 0.25


func where() -> Array[Vector3]:
	return [] if is_in_gap() else [_shelf.to_global(GAP + Vector3.UP * 0.1)]
