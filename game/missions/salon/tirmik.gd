extends Mission
## Kazı Kazan: dev panodaki folyoyu tırnakla kazı, altındaki resim çıksın. Basılı tutulan pati de gezdikçe kazır.

## Kazınan yüzün ortası (panonun kendi ekseninde) ve boyu (metre).
const MIDDLE := Vector3(0.0, 0.48, 0.0362)
const SIZE := Vector2(1.10, 0.76)
## Kazınan yerlerin resmi; bir piksel yarım santimdir.
const WIDE := 220
const TALL := 152
const PIXEL := 0.005
## Yüzde bu kadarı kazınınca kalan folyo kendiliğinden dökülür.
const ENOUGH := 55
const CLAWS := 4
const CLAW_GAP := 0.044
const CLAW := 0.0155
const SLASH := 0.34
const SLASH_SPEED := 3.4

var _board: Fixture
var _panel: MeshInstance3D
var _paint := ShaderMaterial.new()
var _open := PackedByteArray()
var _sheet: ImageTexture
var _opened := 0
var _fresh := false
## Süren çizikler: [başı, yönü, alınan yol].
var _slashes: Array[Array] = []
var _side := 1.0
## Basılı tutulan patinin bir önceki yeri.
var _last := Vector2.INF
var _quiet := 0.0


func _init() -> void:
	room = &"kedi"


func begin() -> void:
	goal = ENOUGH
	ticks = false
	_open.resize(WIDE * TALL)
	_sheet = ImageTexture.create_from_image(_picture())
	_board = house.fixture(&"kedi", "KaziKazan")
	# Folyonun üstünde tırnak izi değil, altındaki resim kalır.
	_board.scratchable = false
	var old := _board.get_node_or_null(^"Folyo")
	if old:
		old.free()
	_panel = MeshInstance3D.new()
	_panel.name = "Folyo"
	var sheet := QuadMesh.new()
	sheet.size = SIZE
	_paint.shader = load("res://game/world/toys/scratch_card.gdshader")
	_paint.set_shader_parameter("card", load("res://assets/textures/kazi_kazan.jpg"))
	_paint.set_shader_parameter("mask", _sheet)
	sheet.material = _paint
	_panel.mesh = sheet
	_panel.position = MIDDLE
	_panel.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_board.add_child(_panel)
	_board.swatted.connect(_on_swat)


func _picture() -> Image:
	return Image.create_from_data(WIDE, TALL, false, Image.FORMAT_R8, _open)


## Dünyadaki noktanın panodaki yeri: sol üst köşeden metre.
func _spot(at: Vector3) -> Vector2:
	var here := _board.global_transform.affine_inverse() * at - MIDDLE
	return Vector2(here.x + SIZE.x * 0.5, SIZE.y * 0.5 - here.y)


## Her vuruş bir sağa, bir sola yatık dört çizik atar.
func _on_swat(at: Vector3, normal: Vector3, _direction: Vector3) -> void:
	if is_done or normal.dot(_board.global_basis.z) < 0.5:
		return
	_side = -_side
	var way := Vector2(0.50 * _side, 0.866)
	_slashes.append([_spot(at) - way * SLASH * 0.45, way, 0.0])
	_tear(at)


func _tear(at: Vector3) -> void:
	Sfx.play(&"kazima", at, -3.0)
	Effects.burst(house, at + _board.global_basis.z * 0.02, &"nokta", {
		count = 9, seconds = 0.8, size = 0.016, speed = 0.8, spread = 60.0, up = _board.global_basis.z, gravity = 4.0,
		colors = [Color(0.90, 0.84, 0.94), Color(0.96, 0.80, 0.88), Color(1.0, 1.0, 1.0)]})


func _physics_process(delta: float) -> void:
	if is_done:
		return
	for slash: Array in _slashes:
		var from: Vector2 = slash[0] + slash[1] * slash[2]
		slash[2] = minf(SLASH, slash[2] + SLASH_SPEED * delta)
		_scratch(from, slash[0] + slash[1] * slash[2])
	_slashes = _slashes.filter(func(one: Array) -> bool: return one[2] < SLASH)
	_drag(delta)
	if _fresh:
		_fresh = false
		_sheet.update(_picture())
		set_count(mini(goal, _opened * 100 / _open.size()))


## Basılı tutulan pati panoya değiyorsa gezdiği yol kazınır.
func _drag(delta: float) -> void:
	_quiet -= delta
	if not cat.paws.reaching:
		_last = Vector2.INF
		return
	var hand := cat.paws.hand_position()
	var depth := (_board.global_transform.affine_inverse() * hand).z - MIDDLE.z
	var here := _spot(hand)
	if depth > 0.075 or not Rect2(Vector2.ZERO, SIZE).grow(0.03).has_point(here):
		_last = Vector2.INF
	elif _last == Vector2.INF:
		_last = here
	elif here.distance_to(_last) > 0.012:
		_scratch(_last, here)
		_last = here
		if _quiet <= 0.0:
			_quiet = 0.16
			_tear(hand)


## Dört tırnak yan yana, yolun iki yanına dağılarak kazır.
func _scratch(from: Vector2, to: Vector2) -> void:
	var way := (to - from).normalized()
	var across := way.orthogonal()
	for claw in CLAWS:
		var aside := across * (claw - (CLAWS - 1) * 0.5) * CLAW_GAP
		var steps := maxi(1, ceili(from.distance_to(to) / 0.006))
		for i in steps + 1:
			_clear(from.lerp(to, float(i) / steps) + aside)


func _clear(at: Vector2) -> void:
	var x := at.x / PIXEL
	var y := at.y / PIXEL
	var r := CLAW / PIXEL
	for row in range(maxi(0, floori(y - r)), mini(TALL, ceili(y + r) + 1)):
		for column in range(maxi(0, floori(x - r)), mini(WIDE, ceili(x + r) + 1)):
			var i := row * WIDE + column
			if _open[i] == 0 and Vector2(column + 0.5 - x, row + 0.5 - y).length() < r:
				_open[i] = 255
				_opened += 1
				_fresh = true


func score() -> String:
	return tr("PERCENT").format({n = roundi(100.0 * count / goal)})


## Kalan folyo yukarıdan aşağı dökülür; resim panoda kalır.
func end() -> void:
	if not is_done:
		_panel.queue_free()
		return
	var paint := _paint
	var tween := _panel.create_tween()
	tween.tween_method(func(value: float) -> void: paint.set_shader_parameter("fall", value), 0.0, 1.0, 1.6)
	var middle := _board.global_transform * (MIDDLE + Vector3(0.0, 0.0, 0.03))
	Sfx.play(&"yildiz", middle, 0.0)
	Effects.burst(house, middle, &"parilti", {
		count = 46, seconds = 1.7, size = 0.075, speed = 0.7, spread = 80.0, up = _board.global_basis.z, gravity = 0.6,
		box = Vector3(0.5, 0.35, 0.02), color = Color(1.0, 0.86, 0.50), bright = true})


func focus() -> Vector3:
	return _board.global_transform * MIDDLE
