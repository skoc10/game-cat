extends Arcade
## Zıp Zıp Yıldız (mini oyun): trambolinde zıplarken havada dönen yıldızları topla. Yüksekteki yıldız daha değerlidir;
## art arda tam zamanında zıplamak puanı katlar.

const NEEDED := 150
const SECONDS := 45.0
const ALIVE := 3
## Yıldızın gözün geçtiği yükseklikleri (trambolinin yüzünden, metre), puanı ve boyu.
const KINDS: Array[Dictionary] = [
	{low = 0.55, high = 0.95, points = 5, size = 1.15, color = Color(1.0, 0.86, 0.46)},
	{low = 1.15, high = 1.60, points = 10, size = 1.35, color = Color(1.0, 0.66, 0.78)},
	{low = 1.80, high = 2.15, points = 20, size = 1.60, color = Color(0.72, 0.68, 1.0)}]
const CHANCES: Array[float] = [0.30, 0.45, 0.25]
## Yıldız ortadan bu kadar uzakta durur; kedi yanından geçerken ona doğru kayması gerekir (metre).
const ASIDE := Vector2(0.24, 0.33)
const TOUCH := Vector2(0.18, 0.20)
const LIFE := 5.0


class Coin:
	var node: Node3D
	var kind: Dictionary
	var left := LIFE


var _bed: Trampoline
var _coins: Array[Coin] = []
var _rhythm := 0
var _next := 0.0


func _init() -> void:
	super()
	room = &"kedi"


func begin() -> void:
	_bed = house.trampoline
	_bed.bounced.connect(_on_bounced)
	_wait()


func _wait() -> void:
	wait_at(_bed.global_position + Vector3.UP * (Trampoline.SURFACE + 0.02), func() -> void:
		points = 0
		_rhythm = 0
		left = SECONDS
		note("TRAMBOLIN_KEYS")
		count_in(func() -> void: after(5.0, note)))


## Puan çarpanı: her üç vuruşta bir artar.
func factor() -> int:
	return clampi(1 + _rhythm / 3, 1, 3)


func _on_bounced(_height: float, on_time: bool) -> void:
	if not playing:
		return
	var before := factor()
	_rhythm = _rhythm + 1 if on_time else maxi(0, _rhythm - 1)
	if factor() > before:
		shout("x%d" % factor(), GREAT)
		Sfx.play(&"kombo", cat.eye_position(), -4.0, 0.9 + 0.15 * factor())


func _physics_process(delta: float) -> void:
	if not playing or is_done:
		return
	if not _bed.is_near(0.75):
		_rhythm = 0
	_next -= delta
	if _coins.size() < ALIVE and _next <= 0.0:
		_next = 0.6
		_add()
	for coin: Coin in _coins.duplicate():
		coin.left -= delta
		coin.node.rotation.y += delta * 2.6
		if coin.left < 0.6:
			coin.node.scale = Vector3.ONE * coin.kind.size * maxf(0.05, coin.left / 0.6)
		var away := coin.node.global_position - (cat.global_position + Vector3.UP * 0.16)
		if Vector2(away.x, away.z).length() < TOUCH.x and absf(away.y) < TOUCH.y:
			_take(coin)
		elif coin.left <= 0.0:
			_remove(coin)
	if run_clock(delta):
		_close()


func _add() -> void:
	var luck := randf()
	var which := 0
	while which < CHANCES.size() - 1 and luck > CHANCES[which]:
		luck -= CHANCES[which]
		which += 1
	var coin := Coin.new()
	coin.kind = KINDS[which]
	coin.node = Node3D.new()
	coin.node.set_script(load("res://game/world/still.gd"))
	house.add_child(coin.node)
	coin.node.show_model(load("res://assets/props/yildiz_para.glb"))
	var turn := randf() * TAU
	var aside := randf_range(ASIDE.x, ASIDE.y)
	coin.node.global_position = _bed.global_position + Vector3(cos(turn) * aside, Trampoline.SURFACE + randf_range(coin.kind.low, coin.kind.high), sin(turn) * aside)
	coin.node.reset_physics_interpolation()
	coin.node.create_tween().tween_property(coin.node, "scale", Vector3.ONE * coin.kind.size, 0.3).from(Vector3.ONE * 0.05).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	var glitter := Effects.stream(coin.node, coin.node.global_position, &"parilti", {
		count = 5, seconds = 0.9, size = 0.05, speed = 0.12, spread = 180.0, gravity = 0.0, box = Vector3(0.05, 0.05, 0.05), color = coin.kind.color, bright = true})
	glitter.local_coords = false
	_coins.append(coin)


func _take(coin: Coin) -> void:
	var at := coin.node.global_position
	gain(coin.kind.points * factor(), at, coin.kind.color.darkened(0.12))
	Sfx.play(&"yildiz", at, -3.0, 0.9 + 0.025 * minf(streak, 16.0))
	Effects.burst(house, at, &"yildiz", {count = 9, seconds = 0.7, size = 0.055, speed = 1.2, spread = 180.0, gravity = 0.8, color = coin.kind.color, bright = true})
	_remove(coin)


func _remove(coin: Coin) -> void:
	coin.node.queue_free()
	_coins.erase(coin)


func _close() -> void:
	playing = false
	note()
	for coin: Coin in _coins.duplicate():
		_remove(coin)
	Sfx.play(&"bitti", cat.eye_position(), -4.0)
	if points >= NEEDED:
		finish()
		return
	shout(tr("GAME_NEEDED").format({n = NEEDED}), BAD)
	story.retry(self)
	after(2.0, _wait)


func record() -> float:
	return maxf(1.0, points)


func end() -> void:
	playing = false
	for coin: Coin in _coins.duplicate():
		_remove(coin)


func focus() -> Vector3:
	return _bed.global_position + Vector3.UP * 1.1


func where() -> Array[Vector3]:
	return [] if playing else [_bed.global_position + Vector3.UP * (Trampoline.SURFACE + 0.1)]
