extends Mission
## Öteki Kedi: makyaj aynasındaki kediye üç kez pati at.

## Aynanın camı masanın bu kadar üstünde başlar (metre).
const GLASS_FROM := 0.80

var _table: Fixture


func begin() -> void:
	goal = 3
	_table = house.fixture(&"yatak", "MakyajMasasi")
	_table.swatted.connect(_on_swat)


func _on_swat(at: Vector3, _normal: Vector3, _direction: Vector3) -> void:
	if _table.to_local(at).y < GLASS_FROM:
		return
	Sfx.play(&"cam_vur", at, -4.0)
	Sfx.play(&"tisla", at, -2.0, 1.0 + 0.08 * count)
	Effects.burst(house, at + _table.global_basis.z * 0.03, &"yildiz", {
		count = 6 + 6 * count, seconds = 0.6, size = 0.05, speed = 1.1, spread = 75.0, gravity = 2.0, color = Color(1.0, 0.86, 0.40), bright = true})
	add()


func focus() -> Vector3:
	return _table.to_global(Vector3(0.0, 1.02, -0.10))
