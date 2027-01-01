extends Mission
## Terlik Kaçakçısı: evdeki dört terliği holdeki karton kutuya sakla. Terliksiz kalan Nine evden çıkamaz!

const SLIPPERS: Array[String] = ["banyo/Terlik1", "banyo/Terlik2", "hol/Terlik1", "hol/Terlik2"]
const BOX := "hol/Kutu1"
const NEAR := 0.34

var _hidden := {}


func begin() -> void:
	goal = SLIPPERS.size()
	prepare([BOX] + SLIPPERS)
	every(0.1, _watch)


func _watch() -> void:
	var box := house.item(BOX)
	var place := box.global_position if box else house.home_of(BOX).origin
	for path in SLIPPERS:
		var slipper := house.item(path)
		if slipper == null or slipper.held or _hidden.has(path):
			continue
		var away := slipper.center() - place
		if Vector2(away.x, away.z).length() < NEAR and away.y < 0.45 and slipper.linear_velocity.length() < 1.2:
			_hidden[path] = true
			Effects.hearts(house, slipper.center() + Vector3.UP * 0.2, 4)
			Sfx.play(&"kutu_otur", place, -2.0)
			if nine.state == Nine.CALM and not nine.is_asleep():
				nine.say("N_SLIPPER%d" % clampi(_hidden.size(), 1, 4))
	set_count(_hidden.size())


func focus() -> Vector3:
	var box := house.item(BOX)
	return (box.global_position if box else house.home_of(BOX).origin) + Vector3.UP * 0.2


func where() -> Array[Vector3]:
	if carries(SLIPPERS):
		return [focus()]
	return spots(SLIPPERS.filter(func(path: String) -> bool: return not _hidden.has(path)))
