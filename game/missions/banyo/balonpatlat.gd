extends Arcade
## Köpük Balonu Partisi (mini oyun): balina makinesi köpük balonu üfler; sürede ne kadar çok patlatırsan o kadar puan.
## Küçük balon çok, büyük balon az puandır; altın balon hepsinden değerlidir.

const SECONDS := 40.0
const PASS := 150
const RING := Vector3(0.0, 0.27, 0.0)
const MOST := 26


class Bubble:
	var sheet: Sprite3D
	var size: float
	var golden := false
	var speed: Vector3
	var age := 0.0
	var life := 9.0


var _machine: Fixture
var _bubbles: Array[Bubble] = []
var _next := 0.0
var _time := 0.0
var _voice: AudioStreamPlayer3D


func begin() -> void:
	_machine = house.fixture(&"banyo", "BalonMakinesi")
	_machine.swatted.connect(func(_at: Vector3, _normal: Vector3, _direction: Vector3) -> void: _start())
	cat.paws.swung.connect(_swipe)


func _start() -> void:
	if playing or is_done or left > 0.0:
		return
	points = 0
	streak = 0
	left = SECONDS
	Sfx.play(&"dugme", _machine.center(), -2.0)
	_voice = AudioStreamPlayer3D.new()
	_voice.stream = Sfx.looped(&"kopuk_makinesi")
	_voice.bus = &"Oda"
	_machine.add_child(_voice)
	_voice.play()
	note("BALONPATLAT_KEYS")
	count_in(func() -> void:
		_next = 0.0
		after(3.0, note), 2)


func _physics_process(delta: float) -> void:
	_time += delta
	for bubble: Bubble in _bubbles.duplicate():
		_float(bubble, delta)
	if not playing or is_done:
		return
	if run_clock(delta):
		_finale()
		return
	_next -= delta
	if _next <= 0.0 and _bubbles.size() < MOST:
		_next = randf_range(0.18, 0.42)
		_blow()


## Balon makineden çıkıp odaya yayılır; çoğu kedinin bulunduğu yana süzülür.
func _blow() -> void:
	var bubble := Bubble.new()
	bubble.size = [0.075, 0.075, 0.115, 0.115, 0.165].pick_random()
	bubble.golden = randf() < 0.07
	bubble.sheet = Sprite3D.new()
	bubble.sheet.texture = load(Effects.FOLDER % "baloncuk")
	bubble.sheet.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	bubble.sheet.pixel_size = bubble.size / bubble.sheet.texture.get_width()
	bubble.sheet.modulate = Color(1.0, 0.80, 0.30) if bubble.golden else [Color(1.0, 0.86, 0.95), Color(0.84, 0.94, 1.0), Color(0.92, 1.0, 0.94)].pick_random()
	bubble.sheet.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	house.add_child(bubble.sheet)
	var from := _machine.global_transform * RING
	bubble.sheet.global_position = from
	bubble.sheet.reset_physics_interpolation()
	var to := cat.eye_position() + Vector3(randf_range(-0.9, 0.9), randf_range(-0.1, 0.55), randf_range(-0.6, 0.6))
	bubble.speed = (to - from).limit_length(2.6) * randf_range(0.30, 0.46) + Vector3.UP * randf_range(0.10, 0.28)
	bubble.life = randf_range(6.0, 9.0)
	_bubbles.append(bubble)


func _float(bubble: Bubble, delta: float) -> void:
	bubble.age += delta
	bubble.speed = bubble.speed.lerp(Vector3(sin(_time * 0.7 + bubble.life * 9.0) * 0.10, 0.045, cos(_time * 0.6 + bubble.life * 7.0) * 0.10), delta * 0.55)
	var at := bubble.sheet.global_position + bubble.speed * delta
	var area: Rect2 = House.AREAS[&"banyo"].grow(-0.12)
	at.x = clampf(at.x, area.position.x, area.end.x)
	at.z = clampf(at.z, area.position.y, area.end.y)
	at.y = clampf(at.y, 0.08, 1.9)
	bubble.sheet.global_position = at
	var wobble := 1.0 + 0.05 * sin(_time * 7.0 + bubble.life * 5.0)
	bubble.sheet.scale = Vector3(wobble, 2.0 - wobble, 1.0) * smoothstep(0.0, 0.35, bubble.age)
	if bubble.age > bubble.life:
		_remove(bubble, false)


func _swipe() -> void:
	if not playing:
		return
	var sheets := _bubbles.map(func(one: Bubble) -> Node3D: return one.sheet)
	var hit := under_paw(sheets, 0.85, 17.0)
	if hit.is_empty():
		slip()
		return
	for sheet: Node3D in hit.slice(0, 3):
		var bubble: Bubble = _bubbles.filter(func(one: Bubble) -> bool: return one.sheet == sheet)[0]
		var worth := 30 if bubble.golden else (20 if bubble.size < 0.08 else (10 if bubble.size < 0.13 else 5))
		gain(worth, sheet.global_position, GREAT if bubble.golden else GOOD)
		_remove(bubble, true)
	if streak > 0 and streak % 10 == 0:
		shout(tr("GAME_STREAK").format({n = streak}), GREAT)
		points += 10


func _remove(bubble: Bubble, popped: bool) -> void:
	var at := bubble.sheet.global_position
	if popped:
		Sfx.play(&"kabarcik", at, -3.0, clampf(1.5 - bubble.size * 4.0, 0.8, 1.4))
		if bubble.golden:
			Sfx.play(&"yildiz", at, -4.0)
	Effects.burst(house, at, &"nokta", {
		count = 9 if popped else 4, seconds = 0.45, size = 0.022, speed = 0.9, spread = 180.0, gravity = 1.5, color = Color(bubble.sheet.modulate, 0.9)})
	bubble.sheet.queue_free()
	_bubbles.erase(bubble)


func _finale() -> void:
	playing = false
	_hush()
	Sfx.play(&"bitti", cat.eye_position(), -3.0)
	if points >= PASS:
		finish()
		return
	shout(tr("GAME_NEEDED").format({n = PASS}), BAD)
	story.retry(self)


func _hush() -> void:
	left = 0.0
	note()
	if is_instance_valid(_voice):
		_voice.queue_free()


func record() -> float:
	return maxf(1.0, points)


func end() -> void:
	playing = false
	_hush()
	for bubble: Bubble in _bubbles.duplicate():
		_remove(bubble, true)


func focus() -> Vector3:
	return cat.eye_position() + cat.look_direction() * 0.5


func where() -> Array[Vector3]:
	return [] if playing or left > 0.0 else [_machine.center()]
