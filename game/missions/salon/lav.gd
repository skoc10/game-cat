extends Mission
## Yer Lav (mini oyun): salonda yere değmeden, durmadan dolaş.

## Kedi son bu kadar saniyede bu kadar yer değiştirmediyse sayaç durur.
const LAZY_SECONDS := 3.0
const LAZY_DISTANCE := 0.28
const LEVEL := 0.024

var _lava: MeshInstance3D
var _paint := ShaderMaterial.new()
var _safe := 0.0
var _time := 0.0
var _stay := 0.0
var _stood := Vector3.ZERO
var _started := false


func begin() -> void:
	goal = 25
	ticks = false
	var area: Rect2 = House.AREAS[&"salon"]
	_lava = MeshInstance3D.new()
	var sheet := PlaneMesh.new()
	sheet.size = area.size - Vector2(0.16, 0.16)
	sheet.subdivide_width = 40
	sheet.subdivide_depth = 34
	_paint.shader = load("res://game/world/lava.gdshader")
	_paint.set_shader_parameter("amount", 0.0)
	sheet.material = _paint
	_lava.mesh = sheet
	_lava.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_lava.position = Vector3(area.get_center().x, LEVEL, area.get_center().y)
	house.add_child(_lava)
	# Lav görevden uzun yaşar; canlandırma göreve değil boyaya tutunur.
	var paint := _paint
	_lava.create_tween().tween_method(func(value: float) -> void: paint.set_shader_parameter("amount", value), 0.0, 1.0, 1.2)


func _physics_process(delta: float) -> void:
	if is_done or house.room_at(cat.global_position) != &"salon":
		return
	_time += delta
	if cat.is_on_floor() and cat.global_position.y < 0.10:
		_burn()
		return
	# Duvara tutunmak serbest ama süre kazandırmaz.
	if not _started or cat.climb.on:
		return
	if cat.global_position.distance_to(_stood) > LAZY_DISTANCE:
		_stood = cat.global_position
		_stay = 0.0
	_stay += delta
	if _stay < LAZY_SECONDS:
		_safe += delta
		set_count(int(_safe))


## Lava değen kedi yukarı sıçrar; sayaç başa döner.
func _burn() -> void:
	if _started and _safe > 1.0:
		story.retry(self)
		count = 0
	_started = true
	_safe = 0.0
	_stay = 0.0
	cat.velocity.y = 3.6
	Sfx.play(&"tisla", cat.global_position, -6.0, 1.3)
	Effects.burst(house, cat.global_position + Vector3.UP * 0.03, &"nokta", {
		count = 18, seconds = 0.7, size = 0.03, speed = 1.6, spread = 60.0, gravity = 5.0, color = Color(1.0, 0.55, 0.15), bright = true})


func record() -> float:
	return maxf(1.0, 1000.0 - _time)


func end() -> void:
	var lava := _lava
	var paint := _paint
	var tween := lava.create_tween()
	tween.tween_method(func(value: float) -> void: paint.set_shader_parameter("amount", value), 1.0, 0.0, 1.0)
	tween.tween_callback(lava.queue_free)


func focus() -> Vector3:
	return cat.global_position + Vector3.UP * 0.1


## Yerden kalkıp üstünden üstüne atlanacak mobilyalar; şimdi üstünde durduğu sayılmaz.
func where() -> Array[Vector3]:
	if house.room_at(cat.global_position) != &"salon":
		return [Plan.DOORWAYS[&"salon"] + Vector3(-0.8, 0.3, 0.0)]
	var found: Array[Vector3] = []
	for name: String in ["Kanepe", "Koltuk1", "Koltuk2", "SatrancSehpasi", "Masa"]:
		var box := (house.fixture(&"salon", name) as Fixture).world_box()
		var top := Vector3(box.get_center().x, minf(box.end.y, 0.8), box.get_center().z)
		if Vector2(top.x - cat.global_position.x, top.z - cat.global_position.z).length() > 0.5:
			found.append(top)
	return found
