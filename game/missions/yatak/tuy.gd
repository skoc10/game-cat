extends Mission
## Tüy Fırtınası: renkli yastıklara art arda pati at, patlasınlar.

const GROUP := "yatak/Yastiklar"
const SWATS := 3

var _pillows: PackedStringArray
var _hits := {}


func begin() -> void:
	_pillows = house.paths_in(GROUP)
	goal = _pillows.size()
	prepare(_pillows)
	cat.paws.swatted.connect(_on_swat)


func _on_swat(body: RigidBody3D) -> void:
	for path in _pillows:
		var pillow := house.item(path)
		if pillow == null or pillow != body:
			continue
		_hits[path] = _hits.get(path, 0) + 1
		Effects.feathers(house, pillow.center(), 12)
		Sfx.play(&"tuy", pillow.center(), -6.0)
		if _hits[path] >= SWATS:
			_burst.call_deferred(path)
		return


func _burst(path: String) -> void:
	var pillow := house.item(path)
	if pillow == null:
		return
	var at := pillow.center()
	Effects.feathers(house, at, 110)
	Sfx.play(&"tuy", at, 3.0, 0.85)
	Mischief.report(&"feathers", pillow, at, 0.45, true)
	pillow.queue_free()
	# Birkaç tüy yerde kalır.
	for i in 5:
		var away := Vector2.from_angle(TAU * (i + randf()) / 5.0) * randf_range(0.15, 0.55)
		Marks.stamp(&"tuy", house, Vector3(at.x + away.x, 0.012, at.z + away.y), Vector3.UP, Vector3(away.y, 0.0, away.x), 0.09, Color(1.0, 0.99, 0.97), 0.06)
	add()


func focus() -> Vector3:
	return cat.eye_position() + cat.look_direction() * 0.4


func where() -> Array[Vector3]:
	return spots(_pillows)
