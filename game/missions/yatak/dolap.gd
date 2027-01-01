extends Mission
## Dolap Dağcısı: gardırobun tepesindeki dört şapka kutusunu aşağı at.

const GROUP := "yatak/Kutular"
const FALLEN := 1.0

var _boxes: PackedStringArray


func begin() -> void:
	_boxes = house.paths_in(GROUP)
	goal = _boxes.size()
	prepare(_boxes)
	every(0.1, func() -> void:
		var down := 0
		for path in _boxes:
			var box := house.item(path)
			if box == null or box.center().y < FALLEN:
				down += 1
		if down > count:
			set_count(down))


func focus() -> Vector3:
	return house.fixture(&"yatak", "Gardirop").global_position + Vector3(0.0, 1.5, 0.3)


func where() -> Array[Vector3]:
	return spots(Array(_boxes).filter(func(path: String) -> bool: return house.item(path) and house.item(path).center().y >= FALLEN))
