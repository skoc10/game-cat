extends Mission
## Gökkuşağı Patiler: üç oje şişesini devir, her renge bas, yere rengârenk pati izleri bırak.

const EACH := 8
const COLORS: Array[Color] = [Color(1.0, 0.36, 0.58), Color(0.24, 0.76, 0.86), Color(1.0, 0.78, 0.24)]
const PLACES: Array[Vector3] = [Vector3(8.35, 0.0, -3.35), Vector3(9.72, 0.0, -3.42), Vector3(7.02, 0.0, -3.86)]
## Bir basışta patide kalan oje bu kadar iz çıkarır.
const PRINTS := 14

var _bottles: Array[Item] = []
var _puddles := {}
var _prints: Array[int] = [0, 0, 0]
var _color := -1
var _wet := 0
var _left := false


func begin() -> void:
	goal = EACH * COLORS.size()
	ticks = false
	for i in COLORS.size():
		var bottle := house.spawn("oje", Transform3D(Basis(Vector3.UP, i * 2.0), PLACES[i]), COLORS[i])
		bottle.settle_quietly()
		_bottles.append(bottle)
	cat.stepped.connect(_on_step)
	every(0.05, _watch)


func _watch() -> void:
	for i in _bottles.size():
		var bottle := _bottles[i]
		var spilled := bottle == null or not is_instance_valid(bottle) or bottle.global_basis.y.y < 0.6 or bottle.held
		if spilled and not _puddles.has(i):
			_spill(i, bottle.center() if is_instance_valid(bottle) else PLACES[i])
	for i: int in _puddles:
		var away: Vector3 = cat.global_position - _puddles[i]
		if Vector2(away.x, away.z).length() < 0.24 and cat.global_position.y < 0.10 and (_color != i or _wet < PRINTS / 2):
			_color = i
			_wet = PRINTS
			Sfx.play(&"vicik", cat.global_position, -3.0, 1.0 + 0.12 * i)


func _spill(which: int, at: Vector3) -> void:
	var ground := Vector3(at.x, 0.002, at.z)
	_puddles[which] = ground
	var puddle := Marks.stamp(&"leke", house, ground, Vector3.UP, Vector3.FORWARD, 0.46, COLORS[which], 0.06)
	puddle.create_tween().tween_property(puddle, "size", Vector3(0.46, 0.06, 0.46), 0.5).from(Vector3(0.08, 0.06, 0.08))
	Sfx.play(&"su_sicra", ground, -8.0, 1.3)
	Effects.splash(house, ground + Vector3.UP * 0.05, 14, COLORS[which])
	Mischief.report(&"spilled", _bottles[which] if is_instance_valid(_bottles[which]) else house, ground, 0.12, true)


func _on_step(_speed: float) -> void:
	if _wet <= 0 or not cat.is_on_floor() or is_done:
		return
	_wet -= 1
	_left = not _left
	var forward := cat.look_direction().slide(Vector3.UP).normalized()
	var side := forward.cross(Vector3.UP) * (0.036 if _left else -0.036)
	var at := cat.global_position + side + forward * 0.06
	var color := COLORS[_color]
	Marks.stamp(&"pati_izi", house, at, Vector3.UP, forward, 0.066, Color(color, clampf(0.45 + 0.6 * _wet / PRINTS, 0.45, 1.0)), 0.05)
	Sfx.play(&"boya", at, -8.0, 0.95 + 0.1 * _color)
	if _prints[_color] < EACH:
		_prints[_color] += 1
		Effects.burst(house, at + Vector3.UP * 0.03, &"parilti", {count = 2, seconds = 0.6, size = 0.035, speed = 0.3, spread = 60.0, gravity = -0.1, color = color.lightened(0.3), bright = true})
		if _prints[_color] == EACH:
			shout(tr("OJE_ENOUGH"), color)
		add()


func hint() -> String:
	return key("_HINT") if _puddles.is_empty() else key("_HINT2")


func end() -> void:
	for bottle in _bottles:
		if is_instance_valid(bottle):
			bottle.create_tween().tween_callback(bottle.queue_free).set_delay(20.0 if is_done else 0.01)


func focus() -> Vector3:
	return cat.global_position


## Patisi boyalıysa yalnızca yürümesi gerekir; değilse izi eksik renkler.
func where() -> Array[Vector3]:
	if _wet > 0 and _prints[_color] < EACH:
		return []
	var found: Array[Vector3] = []
	for i in COLORS.size():
		if _prints[i] >= EACH:
			continue
		if _puddles.has(i):
			found.append(_puddles[i] + Vector3.UP * 0.05)
		elif is_instance_valid(_bottles[i]):
			found.append(_bottles[i].center())
	return found
