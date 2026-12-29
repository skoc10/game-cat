class_name Piano
extends Toy
## Kedi piyanosu: sekiz tuş, bir gam. Pati atınca da üstünde yürüyünce de çalar.

## by_paw: tuşa patiyle vuruldu; yürürken basılan tuşta yanlıştır.
signal played(key: int, by_paw: bool)

## Majör gamın yarım sesleri.
const SCALE: Array[int] = [0, 2, 4, 5, 7, 9, 11, 12]
const COLORS: Array[Color] = [Color(1.0, 0.45, 0.50), Color(1.0, 0.62, 0.42), Color(1.0, 0.84, 0.38), Color(0.58, 0.85, 0.46), Color(0.42, 0.88, 0.74),
	Color(0.45, 0.76, 1.0), Color(0.52, 0.56, 1.0), Color(0.80, 0.56, 1.0)]
const KEY_SIZE := Vector3(0.114, 0.03, 0.208)
const VOICES := 5

var keys: Array[Fixture] = []

var _glows: Array[MeshInstance3D] = []
var _rests: Array[Transform3D] = []
var _tweens: Array[Tween] = []
var _players: Array[AudioStreamPlayer3D] = []
var _next := 0
var _under := -1


func fit() -> void:
	var folder := house.rooms[&"kedi"].get_node("Tuslar") as Node3D
	for i in SCALE.size():
		var key: Fixture = folder.get_node("Tus%d" % (i + 1))
		keys.append(key)
		_rests.append(key.transform)
		_tweens.append(null)
		key.swatted.connect(func(_at: Vector3, _normal: Vector3, _direction: Vector3) -> void:
			press(i)
			played.emit(i, true))
		_glows.append(_make_glow(key, COLORS[i]))
	for i in VOICES:
		var player := AudioStreamPlayer3D.new()
		player.bus = &"Oda"
		player.unit_size = 3.0
		player.max_polyphony = 1
		player.position = Vector3(0.0, 0.25, 0.0)
		add_child(player)
		_players.append(player)


## Tuşun üstünde yanıp sönen ince ışık.
func _make_glow(key: Fixture, color: Color) -> MeshInstance3D:
	var glow := MeshInstance3D.new()
	var sheet := PlaneMesh.new()
	sheet.size = Vector2(KEY_SIZE.x, KEY_SIZE.z)
	var paint := StandardMaterial3D.new()
	paint.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	paint.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	paint.albedo_color = Color(color.lightened(0.45), 0.0)
	sheet.material = paint
	glow.mesh = sheet
	glow.position = Vector3(0.0, 0.0338, KEY_SIZE.z * 0.5)
	glow.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	glow.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
	glow.hide()
	key.add_child(glow)
	return glow


## Verilen ezgiyi kendi kendine çalar. Her adım bir tuş, birkaç tuş (akor) ya da -1'dir (sus).
func perform(tune: Array, beat := 0.46) -> Tween:
	var show := create_tween()
	for step: Variant in tune:
		for key: int in (step if step is Array else [step]):
			if key >= 0:
				show.tween_callback(press.bind(key, beat * 0.8))
		show.tween_interval(beat)
	return show


## Tuşu çaldırır: çöker, parlar, sesi çıkar.
func press(key: int, seconds := 0.34) -> void:
	var player := _players[_next]
	_next = (_next + 1) % VOICES
	player.stream = Sfx.stream(&"piyano")
	player.pitch_scale = pow(2.0, SCALE[key] / 12.0)
	player.play()
	Effects.burst(house, keys[key].center() + Vector3.UP * 0.05, &"nota", {
		count = 1, seconds = 1.3, size = 0.085, speed = 0.55, spread = 24.0, gravity = -0.15, color = COLORS[key]})
	light(key, seconds, true)


## Tuşu yalnızca parlatır; görev sıradaki tuşu böyle gösterir.
func light(key: int, seconds := 0.6, sink := false) -> void:
	if _tweens[key]:
		_tweens[key].kill()
	var glow := _glows[key]
	var paint: StandardMaterial3D = glow.mesh.material
	keys[key].transform = _rests[key]
	if sink:
		keys[key].transform = _rests[key] * Transform3D(Basis(Vector3.RIGHT, deg_to_rad(3.4)), Vector3(0.0, -0.003, 0.0))
	paint.albedo_color.a = 0.85
	glow.show()
	var tween := create_tween()
	_tweens[key] = tween
	tween.tween_interval(seconds * 0.55)
	tween.tween_property(keys[key], "transform", _rests[key], 0.12)
	tween.parallel().tween_property(paint, "albedo_color:a", 0.0, 0.20)
	tween.tween_callback(glow.hide)


func _physics_process(_delta: float) -> void:
	if cat == null or not is_near(0.85):
		_under = -1
		return
	var now := _key_under_feet()
	if now != _under and now >= 0:
		press(now)
		played.emit(now, false)
	_under = now


func _key_under_feet() -> int:
	if not cat.is_on_floor():
		return -1
	for i in keys.size():
		var at := keys[i].global_transform.affine_inverse() * cat.global_position
		if absf(at.x) < KEY_SIZE.x * 0.5 and at.z > -0.02 and at.z < KEY_SIZE.z + 0.03 and absf(at.y - KEY_SIZE.y) < 0.045:
			return i
	return -1
