extends Mission
## Ekrandaki Balık: televizyonda yüzen balıkları patiyle yakala. Lokma akrabalarını tanır.

const TV := "salon/Televizyon"
const FISH := 3
## Ekranın kendi ekseni: yarı eni ve yarı boyu.
const EDGE := Vector2(1.26, 1.0)
const CATCH := 0.46
const TONES: Array[Color] = [Color(1.0, 0.56, 0.24), Color(1.0, 0.46, 0.60), Color(0.58, 0.48, 0.98), Color(0.28, 0.80, 0.60), Color(1.0, 0.80, 0.26)]
const COUSINS: Array[String] = ["L_COUSIN1", "L_COUSIN2", "L_COUSIN3"]

var _tv: Item
var _screen: MeshInstance3D
var _paint := ShaderMaterial.new()
var _at := PackedVector2Array()
var _way := PackedVector2Array()
## 0 yüzüyor; yakalanınca 1'e kadar artar, sonra yenisi gelir.
var _gone := PackedFloat32Array()
var _tones: Array[Color] = []
var _ripple := Vector3(0.0, 0.0, 9.0)


func begin() -> void:
	goal = 10
	prepare([TV])
	_tv = house.item(TV)
	_tv.set_meta(&"busy", true)
	_tv.freeze = true
	var old := _tv.get_node_or_null(^"Screen")
	if old:
		old.free()
	_screen = MeshInstance3D.new()
	_screen.name = "Screen"
	var glass := QuadMesh.new()
	glass.size = Gadgets.SCREEN_SIZE
	_paint.shader = load("res://game/world/fish_game.gdshader")
	glass.material = _paint
	_screen.mesh = glass
	_screen.position = Gadgets.SCREEN
	_screen.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_screen.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
	_tv.add_child(_screen)
	var glow := OmniLight3D.new()
	glow.position = Vector3(0.0, 0.0, 0.22)
	glow.light_color = Color(0.45, 0.85, 0.95)
	glow.light_energy = 0.45
	glow.omni_range = 1.9
	_screen.add_child(glow)
	for i in FISH:
		_at.append(Vector2.ZERO)
		_way.append(Vector2.ZERO)
		_gone.append(0.0)
		_tones.append(TONES[i])
		_swim_in(i)
	_paint.set_shader_parameter("tones", _tones)
	# Ekran görevden uzun yaşar; canlandırma göreve değil boyaya tutunur.
	var paint := _paint
	_screen.create_tween().tween_method(func(value: float) -> void: paint.set_shader_parameter("power", value), 0.0, 1.0, 0.5)
	Sfx.play(&"radyo", _tv.center(), -16.0, 1.4)
	cat.paws.swatted.connect(func(body: RigidBody3D) -> void:
		if body == _tv:
			_touch(_aimed_at()))


## Yeni balık kenardan girer; sayı arttıkça hızlanır.
func _swim_in(i: int) -> void:
	var side := 1.0 if randf() < 0.5 else -1.0
	_at[i] = Vector2(side * (EDGE.x + 0.4), randf_range(-0.45, 0.62))
	_way[i] = Vector2(-side * randf_range(0.42, 0.70) * (1.0 + 0.07 * count), 0.0)
	_gone[i] = 0.0


func _physics_process(delta: float) -> void:
	_ripple.z += delta
	var shown := PackedVector4Array()
	for i in FISH:
		if _gone[i] > 0.0:
			_gone[i] += delta * 0.9
			_at[i].y += delta * 1.5
			if _gone[i] >= 1.0:
				_tones[i] = TONES[randi() % TONES.size()]
				_paint.set_shader_parameter("tones", _tones)
				_swim_in(i)
		else:
			_at[i] += _way[i] * delta
			_at[i].y += sin(_ripple.z * 1.7 + i * 2.1) * 0.10 * delta
			if absf(_at[i].x) > EDGE.x + 0.45:
				_swim_in(i)
		shown.append(Vector4(_at[i].x, _at[i].y, signf(_way[i].x), minf(_gone[i], 1.0)))
	_paint.set_shader_parameter("fish", shown)
	_paint.set_shader_parameter("ripple", _ripple)


## Kedinin baktığı yerin ekrandaki karşılığı.
func _aimed_at() -> Vector2:
	var to_screen := _screen.global_transform.affine_inverse()
	var eye := to_screen * cat.eye_position()
	var way := to_screen.basis * cat.look_direction()
	if way.z > -0.05:
		return Vector2.INF
	var hit := eye - way * (eye.z / way.z)
	return Vector2(hit.x / Gadgets.SCREEN_SIZE.x * 2.0 * EDGE.x, hit.y / Gadgets.SCREEN_SIZE.y * 2.0)


func _touch(at: Vector2) -> void:
	if is_done or absf(at.x) > EDGE.x * 1.1 or absf(at.y) > EDGE.y * 1.1:
		return
	_ripple = Vector3(at.x, at.y, 0.0)
	var best := -1
	for i in FISH:
		var gap := (_at[i] - at) * Vector2(0.85, 1.0)
		if _gone[i] <= 0.0 and gap.length() < CATCH and (best < 0 or _at[i].distance_to(at) < _at[best].distance_to(at)):
			best = i
	if best < 0:
		Sfx.play(&"cam_vur", _screen.global_position, -12.0, 1.4)
		# Iska geçince balıklar ürküp hızlanır.
		for i in FISH:
			_way[i].x *= 1.12
		return
	_gone[best] = 0.001
	Sfx.play(&"su_sicra", _screen.global_position, -4.0, 1.25)
	Sfx.play(&"kabarcik", _screen.global_position, -3.0)
	var spot := _screen.global_transform * Vector3(at.x / EDGE.x * Gadgets.SCREEN_SIZE.x * 0.5, at.y * Gadgets.SCREEN_SIZE.y * 0.5, 0.06)
	Effects.burst(house, spot, &"baloncuk", {count = 8, seconds = 1.0, size = 0.035, speed = 0.5, spread = 60.0, up = _screen.global_basis.z, gravity = -0.8})
	Effects.words(house, spot + Vector3.UP * 0.05, "+1", _tones[best], 0.06)
	if count in [0, 3, 7]:
		story.remarked.emit(COUSINS[[0, 3, 7].find(count)])
	add()


func end() -> void:
	if not is_instance_valid(_tv):
		return
	_tv.remove_meta(&"busy")
	_tv.freeze = false
	var screen := _screen
	var paint := _paint
	var tween := screen.create_tween()
	tween.tween_interval(2.0 if is_done else 0.01)
	tween.tween_method(func(value: float) -> void: paint.set_shader_parameter("power", value), 1.0, 0.0, 0.4)
	tween.tween_callback(screen.queue_free)


func focus() -> Vector3:
	return _tv.center() if is_instance_valid(_tv) else super()
