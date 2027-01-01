extends Mission
## Pijama Partisi: üç peluşu çadıra taşı, sonra aralarına otur; çadırın ışıkları yanar.

const GUESTS := 3
## Çadırın içi, çadırın kendi eksenlerinde.
const INSIDE := AABB(Vector3(-0.50, -0.02, -0.50), Vector3(1.00, 0.80, 1.04))
const REST := 2.5

var _tent: Fixture
var _plushies: PackedStringArray
var _lamp: OmniLight3D
var _rest := 0.0


func begin() -> void:
	goal = GUESTS + 1
	_tent = house.fixture(&"yatak", "Cadir")
	_plushies = house.paths_in("yatak/Peluslar")
	prepare(_plushies)
	every(0.1, _watch)


func _is_in(at: Vector3) -> bool:
	return INSIDE.has_point(_tent.to_local(at))


func _watch() -> void:
	var guests := 0
	for path in _plushies:
		var plush := house.item(path)
		if plush and not plush.held and _is_in(plush.center()):
			guests += 1
	guests = mini(guests, GUESTS)
	if guests > count:
		Effects.hearts(house, _tent.global_position + Vector3.UP * 0.45, 4)
	set_count(guests)
	if guests == GUESTS and _lamp == null:
		_light_up()
	var resting := guests == GUESTS and _is_in(cat.global_position + Vector3.UP * 0.05) and cat.ground_speed() < 0.12
	cat.purr(resting)
	_rest = _rest + 0.1 if resting else maxf(0.0, _rest - 0.2)
	if _rest >= REST:
		finish()


## Davetliler tamam: içerisi pespembe aydınlanır, yıldızlar uçuşur.
func _light_up() -> void:
	_lamp = OmniLight3D.new()
	_lamp.light_color = Color(1.0, 0.74, 0.66)
	_lamp.light_energy = 0.0
	_lamp.omni_range = 1.7
	_lamp.position = Vector3(0.0, 0.62, 0.0)
	_tent.add_child(_lamp)
	var tween := _lamp.create_tween()
	for power: float in [0.7, 0.1, 0.9]:
		tween.tween_property(_lamp, "light_energy", power, 0.14)
	Sfx.play(&"dugme", _tent.global_position + Vector3.UP * 0.5, -2.0, 1.1)
	Sfx.play(&"yildiz", _tent.global_position + Vector3.UP * 0.5, -4.0)
	var glitter := Effects.stream(_lamp, _tent.global_position + Vector3.UP * 0.35, &"yildiz", {
		count = 16, seconds = 2.6, size = 0.030, speed = 0.12, spread = 180.0, gravity = -0.05, spin = 60.0, box = Vector3(0.32, 0.25, 0.32), bright = true,
		colors = [Color(1.0, 0.84, 0.46), Color(1.0, 0.66, 0.78), Color(0.76, 0.70, 1.0)]})
	glitter.local_coords = false


func hint() -> String:
	return key("_HINT2") if count >= GUESTS else key("_HINT")


func end() -> void:
	cat.purr(false)
	if _lamp:
		var fade := _lamp.create_tween()
		fade.tween_interval(25.0 if is_done else 0.01)
		fade.tween_property(_lamp, "light_energy", 0.0, 1.0)
		fade.tween_callback(_lamp.queue_free)
	if is_done:
		Effects.confetti(house, _tent.global_position + Vector3(0.0, 0.4, -0.2), 60)
		story.remarked.emit("L_SLUMBER")


func focus() -> Vector3:
	return _tent.global_position + Vector3.UP * 0.35


## Peluşlar, ağızda peluş varken ya da davetliler tamamken çadır.
func where() -> Array[Vector3]:
	if count >= GUESTS or carries(_plushies):
		return [focus()]
	return spots(Array(_plushies).filter(func(path: String) -> bool: return house.item(path) and not _is_in(house.item(path).center())))
