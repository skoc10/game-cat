extends Mission
## Buzdolabı Soygunu: dolabın kapısını patinle aç, içindeki dört yiyeceği dışarı at. Kapı bir süre sonra kendi kapanır.

var _food: PackedStringArray


func begin() -> void:
	_food = house.paths_in("mutfak/Buzdolabindakiler")
	goal = _food.size()
	prepare(_food)
	every(0.1, func() -> void: set_count(Array(_food).filter(_is_out).size()))


func _is_out(path: String) -> bool:
	var item := house.item(path)
	if item == null:
		return true
	var at := house.fridge.base.global_transform.affine_inverse() * item.center()
	return not item.held and (absf(at.x) > 0.38 or at.z > 0.40)


func hint() -> String:
	return key("_HINT") if not house.fridge.is_open else key("_HINT2")


func focus() -> Vector3:
	return house.fridge.base.to_global(Vector3(0.0, 0.5, 0.3))


func where() -> Array[Vector3]:
	return spots(Array(_food).filter(func(path: String) -> bool: return not _is_out(path))) if house.fridge.is_open else [focus()]
