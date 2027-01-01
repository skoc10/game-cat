extends Mission
## Guguk!: guguklu saatten fırlayan kuşa, içeri kaçmadan üç kere dokun. Kuş her seferinde daha az bekler.

## Kuşun dışarıda bekleyişi; kaçıncı dokunuşta olunduğuna göre (saniye).
const STAY: Array[float] = [2.5, 2.1, 1.8]
const GAP := Vector2(1.5, 3.0)
## Kedi bundan uzaktayken kuş seyrek çıkar: sesiyle çağırır (metre, saniye).
const NEAR := 3.2
const GAP_AFAR := 6.0

var _clock: Cuckoo
var _next := 1.2


func begin() -> void:
	goal = 3
	_clock = house.cuckoo
	_clock.shy = true
	_clock.tapped.connect(_on_tapped)


func _physics_process(delta: float) -> void:
	if is_done or _clock.is_out():
		return
	_next -= delta
	if _next <= 0.0:
		_next = randf_range(GAP.x, GAP.y) if cat.global_position.distance_to(_clock.global_position) < NEAR else GAP_AFAR
		_clock.call_out(STAY[mini(count, STAY.size() - 1)])


func _on_tapped() -> void:
	if is_done:
		return
	Effects.words(house, _clock.bird_at() + Vector3.UP * 0.05, "%d/%d" % [count + 1, goal], Arcade.GREAT)
	add()
	if is_done:
		nine.say("N_CUCKOO")


func end() -> void:
	_clock.shy = false


func focus() -> Vector3:
	return _clock.bird_at()
