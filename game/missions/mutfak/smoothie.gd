extends Mission
## Kedi Smoothie'si: ağzınla taşıdığın üç meyveyi blendere bırak, sonra düğmesine bas.
## Meyve olmayan ne atılırsa blender geri tükürür.

const FRUIT := {
	&"elma": Color(0.90, 0.36, 0.40), &"portakal": Color(1.0, 0.62, 0.26), &"limon": Color(1.0, 0.88, 0.36),
	&"cilek_tane": Color(0.96, 0.32, 0.46), &"muz": Color(1.0, 0.90, 0.52), &"karpuz": Color(0.94, 0.38, 0.42), &"havuc": Color(1.0, 0.56, 0.24)}
const NEEDED := ["mutfak/Limon1", "mutfak/Cilek", "mutfak/Elma4", "mutfak/Portakal3"]
const FRUITS := 3
const MOUTH := Vector3(0.0, 0.34, 0.0)
const NEAR := 0.24
const FLOOR := 0.182
const FULL := 0.300

var _machine: Fixture
var _drink: MeshInstance3D
var _paint: StandardMaterial3D
var _juice := Color.WHITE
var _spinning := false


func begin() -> void:
	goal = FRUITS + 1
	prepare(NEEDED)
	_machine = house.fixture(&"mutfak", "Blender")
	_machine.swatted.connect(func(_at: Vector3, _normal: Vector3, _direction: Vector3) -> void: _press())
	cat.mouth.released.connect(func(item: Item, _thrown: bool) -> void: _offer(item))
	every(0.1, _watch)


## Bardağın içine kendiliğinden düşen de sayılır.
func _watch() -> void:
	for item in house.items(&"mutfak"):
		var at := _machine.global_transform.affine_inverse() * item.center()
		if not item.held and not item.freeze and Vector2(at.x, at.z).length() < 0.10 and at.y > 0.18 and at.y < 0.42:
			_offer(item)


func _offer(item: Item) -> void:
	if _spinning or is_done or item.has_meta(&"busy"):
		return
	var mouth := _machine.global_transform * MOUTH
	if item.center().distance_to(mouth) > NEAR and (_machine.global_transform.affine_inverse() * item.center()).y > 0.42:
		return
	if item.center().distance_to(mouth) > 0.34:
		return
	if not FRUIT.has(item.kind) or count >= FRUITS:
		_spit(item)
		return
	item.set_meta(&"busy", true)
	item.freeze = true
	var fall := create_tween().set_process_mode(Tween.TWEEN_PROCESS_PHYSICS)
	fall.tween_property(item, "global_position", mouth + Vector3.UP * 0.04, 0.14)
	fall.tween_property(item, "global_position", _machine.global_transform * Vector3(0.0, 0.21, 0.0), 0.16).set_ease(Tween.EASE_IN)
	fall.tween_callback(func() -> void:
		_mix_in(FRUIT[item.kind])
		item.queue_free())


## "Bunu içmem!"
func _spit(item: Item) -> void:
	item.set_meta(&"busy", true)
	item.create_tween().tween_callback(item.remove_meta.bind(&"busy")).set_delay(1.2)
	Sfx.play(&"yanlis", _machine.center(), -3.0)
	item.global_position = _machine.global_transform * (MOUTH + Vector3.UP * 0.08)
	item.release(Vector3(randf_range(-0.7, 0.7), 3.2, randf_range(0.6, 1.2)))
	if count < FRUITS:
		story.remarked.emit("L_SMOOTHIE")


func _mix_in(color: Color) -> void:
	Sfx.play(&"su_sicra", _machine.center(), -8.0, 1.3)
	_juice = color if count == 0 else _juice.lerp(color, 0.4)
	if _drink == null:
		_drink = MeshInstance3D.new()
		var disc := CylinderMesh.new()
		disc.top_radius = 0.071
		disc.bottom_radius = 0.071
		disc.height = 1.0
		disc.radial_segments = 24
		_paint = StandardMaterial3D.new()
		_paint.roughness = 0.25
		_drink.mesh = disc
		_machine.get_node("Model").add_child(_drink)
	_paint.albedo_color = _juice
	(_drink.mesh as CylinderMesh).material = RoomLight.adapt(_paint)
	add()
	_level(lerpf(FLOOR, FULL - 0.03, minf(1.0, count / float(FRUITS))))


func _level(top: float) -> void:
	_drink.scale.y = top - FLOOR
	_drink.position.y = (top + FLOOR) * 0.5


func _press() -> void:
	if _spinning or is_done:
		return
	Sfx.play(&"dugme", _machine.center(), -3.0)
	if count < FRUITS:
		note("SMOOTHIE_MORE")
		after(2.0, note)
		return
	_spinning = true
	var hum := AudioStreamPlayer3D.new()
	hum.stream = Sfx.looped(&"blender")
	hum.bus = &"Oda"
	_machine.add_child(hum)
	hum.play()
	var model := _machine.get_node("Model") as Node3D
	var shake := create_tween().set_loops(26)
	shake.tween_callback(func() -> void:
		model.rotation = Vector3(randf_range(-0.03, 0.03), 0.0, randf_range(-0.03, 0.03))
		_level(FULL - 0.03 + randf_range(0.0, 0.03))).set_delay(0.08)
	after(2.2, func() -> void:
		shake.kill()
		hum.queue_free()
		model.rotation = Vector3.ZERO
		_burst_open())


## Kapağı olmayan blender: pembe yağmur.
func _burst_open() -> void:
	var top := _machine.global_transform * (MOUTH + Vector3.UP * 0.05)
	Sfx.play(&"kapak_pat", top, 0.0)
	Sfx.play(&"su_sicra", top, 0.0)
	Effects.splash(house, top, 60, _juice)
	for i in 5:
		var way := Vector3(cos(i * 1.26), 0.0, sin(i * 1.26)) * randf_range(0.45, 0.95)
		Marks.stamp(&"leke", house, Vector3(top.x + way.x, 0.002, top.z + way.z), Vector3.UP, way, randf_range(0.22, 0.42), _juice, 0.06)
	Mischief.report(&"spilled", _machine, top, 0.3, true)
	add()


func hint() -> String:
	return key("_HINT") if count < FRUITS else key("_HINT2")


func end() -> void:
	if is_instance_valid(_drink):
		var last := _drink
		last.create_tween().tween_callback(last.queue_free).set_delay(20.0 if is_done else 0.01)


func focus() -> Vector3:
	return _machine.center()


func where() -> Array[Vector3]:
	var carried := cat.mouth.item
	if count >= FRUITS or carried and FRUIT.has(carried.kind):
		return [focus()]
	var fruit := spots(NEEDED)
	return fruit if fruit else [focus()]
