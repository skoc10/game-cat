extends Mission
## Büyük Ressam: üç boya kabına bas, yerdeki tuvali pati izleriyle doldur. Biten tablo yatak odasının duvarına asılır.

const CANVAS := Vector3(8.80, 0.0, -0.25)
const TRAYS: Array[Vector3] = [Vector3(8.34, 0.0, 0.46), Vector3(8.80, 0.0, 0.52), Vector3(9.26, 0.0, 0.46)]
const COLORS: Array[Color] = [Color(0.98, 0.42, 0.60), Color(0.30, 0.68, 0.94), Color(1.0, 0.76, 0.22)]
## Bir basışta patide kalan boya bu kadar iz çıkarır; her renkten en az bu kadar iz gerekir.
const WET := 16
const EACH := 5

var painting: Painting

var _trays: Array[Node3D] = []
var _used: Array[int] = [0, 0, 0]
var _color := -1
var _wet := 0
var _left := false
var _told := false


func begin() -> void:
	goal = 30
	ticks = false
	painting = Painting.new()
	house.add_child(painting)
	painting.global_position = CANVAS
	painting.start()
	for i in TRAYS.size():
		var tray := Node3D.new()
		tray.set_script(load("res://game/world/still.gd"))
		house.add_child(tray)
		tray.show_model(load("res://assets/props/boya_kabi.glb"), COLORS[i])
		tray.global_transform = Transform3D(Basis(Vector3.UP, randf_range(-0.5, 0.5)), TRAYS[i])
		_trays.append(tray)
	cat.stepped.connect(_on_step)
	cat.landed.connect(_on_step)
	cat.paws.struck.connect(_on_struck)


func _physics_process(_delta: float) -> void:
	if is_done or cat.global_position.y > 0.12:
		return
	for i in TRAYS.size():
		var away := cat.global_position - TRAYS[i]
		if Vector2(away.x, away.z).length() < 0.19 and (_color != i or _wet < WET - 3):
			_dip(i)


func _dip(which: int) -> void:
	_color = which
	_wet = WET
	Sfx.play(&"vicik", cat.global_position, -3.0, 0.95 + 0.12 * which)
	Effects.splash(house, cat.global_position + Vector3.UP * 0.04, 12, COLORS[which])


## Her adımda bir ön, bir arka pati izi çıkar.
func _on_step(_speed: float) -> void:
	if _wet <= 0 or is_done or not cat.is_on_floor() or cat.global_position.y > 0.12:
		return
	var forward := cat.look_direction().slide(Vector3.UP).normalized()
	var side := forward.cross(Vector3.UP)
	_left = not _left
	var way := 0.040 if _left else -0.040
	_print(cat.global_position + forward * 0.09 + side * way, forward, 0.075)
	_print(cat.global_position - forward * 0.07 - side * way, forward, 0.070)


## Tuvale atılan pati kocaman bir iz bırakır.
func _on_struck(_body: CollisionObject3D, at: Vector3, normal: Vector3) -> void:
	if _wet > 0 and normal.y > 0.7 and at.y < 0.10:
		_print(at, cat.look_direction().slide(Vector3.UP).normalized(), 0.115)


func _print(at: Vector3, forward: Vector3, size: float) -> void:
	if is_done or _wet <= 0:
		return
	var color := COLORS[_color]
	if not painting.stamp(at, forward, size, color, clampf(0.40 + 0.75 * _wet / WET, 0.0, 1.0)):
		# Tuvalin dışına basan patinin izi yerde kalır.
		Marks.stamp(&"pati_izi", house, Vector3(at.x, 0.002, at.z), Vector3.UP, forward, size, Color(color, clampf(0.35 + 0.6 * _wet / WET, 0.0, 1.0)), 0.05)
		_wet -= 1
		return
	_wet -= 1
	_used[_color] += 1
	Sfx.play(&"boya", at, -7.0, 0.95 + 0.1 * _color)
	Effects.burst(house, at + Vector3.UP * 0.03, &"parilti", {count = 2, seconds = 0.6, size = 0.035, speed = 0.3, spread = 60.0, gravity = -0.1, color = color.lightened(0.3), bright = true})
	# Son iz, üç renk de kullanılınca sayılır.
	if count < goal - 1 or _used.min() >= EACH:
		add()
	elif not _told:
		_told = true
		shout("ART_COLORS", Arcade.GREAT)


func hint() -> String:
	return key("_HINT2") if count >= goal - 1 else key("_HINT")


func end() -> void:
	for tray in _trays:
		tray.create_tween().tween_callback(tray.queue_free).set_delay(12.0 if is_done else 0.01)
	if not is_done:
		painting.queue_free()
		return
	painting.store()
	painting.fly_to_wall()
	nine.say("N_ART")


func focus() -> Vector3:
	return CANVAS + Vector3.UP * 0.05


## Patisi boyalıysa tuval, değilse izi eksik renkler.
func where() -> Array[Vector3]:
	if _wet > 0:
		return [focus()]
	var found: Array[Vector3] = []
	for i in TRAYS.size():
		if _used[i] < EACH or _used.min() >= EACH:
			found.append(TRAYS[i] + Vector3.UP * 0.05)
	return found
