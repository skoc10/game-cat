extends Mission
## Şapka Defilesi: beş şapkanın hepsini dene. Yenisi takılınca eskisi başından düşer.

const GROUP := "yatak/Sapkalar"
## Son şapka görev bittikten sonra da bu kadar başında kalır (saniye).
const SHOW_OFF := 14.0

var _hats: PackedStringArray
var _tried := {}
var _on := ""


func begin() -> void:
	_hats = house.paths_in(GROUP)
	goal = _hats.size()
	prepare(_hats)
	cat.mouth.grabbed.connect(func(item: Item) -> void:
		for path in _hats:
			if house.item(path) == item:
				after(0.30, _put_on.bind(path)))


func _put_on(path: String) -> void:
	var hat := house.item(path)
	if hat == null or cat.mouth.item != hat:
		return
	cat.mouth.drop()
	cat.put_on_hat(hat.kind, hat.tint)
	hat.queue_free()
	Sfx.play(&"yumusak_vur", cat.eye_position(), -4.0, 1.3)
	Effects.burst(house, cat.eye_position() + cat.look_direction() * 0.35, &"parilti", {
		count = 10, seconds = 0.7, size = 0.05, speed = 0.6, spread = 90.0, gravity = 0.0, color = Color(1.0, 0.9, 0.6), bright = true})
	if _on != "" and _on != path:
		_fall(house, cat, _on)
	_on = path
	if not _tried.has(path):
		_tried[path] = true
		add()


## Çıkan şapka kedinin arkasına düşer.
static func _fall(home: House, from: Cat, path: String) -> void:
	var hat := home.restore(path)
	var back := -from.look_direction().slide(Vector3.UP).normalized()
	hat.global_position = from.global_position + back * 0.20 + Vector3.UP * 0.26
	hat.reset_physics_interpolation()


func end() -> void:
	if _on == "":
		return
	var home := house
	var from := cat
	var path := _on
	from.create_tween().tween_callback(func() -> void:
		from.put_on_hat(&"")
		_fall(home, from, path)).set_delay(SHOW_OFF if is_done else 0.01)


func focus() -> Vector3:
	return cat.eye_position()


func where() -> Array[Vector3]:
	return spots(Array(_hats).filter(func(path: String) -> bool: return not _tried.has(path)))
