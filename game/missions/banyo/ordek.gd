extends Mission
## Ördek Donanması: odaya dağılmış beş lastik ördeği küvete indir.

var _ducks: PackedStringArray
var _afloat := {}


func begin() -> void:
	_ducks = house.paths_in("banyo/Ordekler")
	goal = _ducks.size()
	prepare(_ducks)
	every(0.1, func() -> void:
		for path in _ducks:
			var duck := house.item(path)
			if duck and not duck.held and not _afloat.has(path) and house.tub.holds(duck.center(), 0.02):
				_afloat[path] = true
				Sfx.play(&"ordek", duck.center())
				if house.tub.level > 0.1:
					Effects.splash(house, duck.center(), 12)
		set_count(_afloat.size()))


func focus() -> Vector3:
	return house.tub.surface()


func where() -> Array[Vector3]:
	if carries(_ducks):
		return [focus()]
	return spots(Array(_ducks).filter(func(path: String) -> bool: return not _afloat.has(path)))
