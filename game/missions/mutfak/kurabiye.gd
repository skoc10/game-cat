extends Mission
## Patili Kurabiye: tepsideki altı kurabiye hamurunun her birine patini bas. Sonra fırın işini yapar.

const DOUGH: Array[Vector3] = [
	Vector3(-0.16, 0.022, -0.085), Vector3(0.0, 0.022, -0.085), Vector3(0.16, 0.022, -0.085),
	Vector3(-0.16, 0.022, 0.085), Vector3(0.0, 0.022, 0.085), Vector3(0.16, 0.022, 0.085)]
const REACH := 0.078

var _tray: Fixture
var _pressed := {}


func begin() -> void:
	goal = DOUGH.size()
	_tray = house.fixture(&"mutfak", "KurabiyeTepsisi")
	_tray.swatted.connect(func(at: Vector3, _normal: Vector3, _direction: Vector3) -> void: _press(at))
	# Tepsinin üstünde yürüyen kedi de iz bırakır.
	cat.stepped.connect(func(_speed: float) -> void: _press(cat.global_position))


func _press(at: Vector3) -> void:
	var local := _tray.global_transform.affine_inverse() * at
	if absf(local.y - DOUGH[0].y) > 0.05:
		return
	for i in DOUGH.size():
		if _pressed.has(i) or Vector2(local.x - DOUGH[i].x, local.z - DOUGH[i].z).length() > REACH:
			continue
		_pressed[i] = true
		var place := _tray.global_transform * DOUGH[i]
		var forward := cat.look_direction().slide(Vector3.UP).normalized()
		Marks.stamp(&"pati_izi", _tray, place, Vector3.UP, forward, 0.078, Color(0.62, 0.36, 0.20, 0.9), 0.02)
		Sfx.play(&"hamur", place, 0.0, 0.95 + 0.05 * _pressed.size())
		Effects.burst(house, place + Vector3.UP * 0.02, &"nokta", {
			count = 8, seconds = 0.7, size = 0.03, speed = 0.5, spread = 70.0, gravity = 1.4, color = Color(1.0, 0.97, 0.90)})
		if _pressed.size() == goal:
			_bake()
		set_count(_pressed.size())
		return


## Hamurlar pembeleşip pişer, üstlerinden kalp tüter.
func _bake() -> void:
	var middle := _tray.center()
	for mesh: MeshInstance3D in _tray.find_children("*", "MeshInstance3D", true, false):
		for i in mesh.mesh.get_surface_count():
			if mesh.mesh.surface_get_material(i).resource_name != "hamur":
				continue
			var golden := StandardMaterial3D.new()
			golden.albedo_color = Color(0.86, 0.58, 0.32)
			golden.roughness = 0.75
			mesh.set_surface_override_material(i, RoomLight.adapt(golden))
	Sfx.play(&"can", middle, 0.0, 1.1)
	Effects.hearts(house, middle + Vector3.UP * 0.12, 9)
	nine.say("N_COOKIE")


func focus() -> Vector3:
	return _tray.center()
