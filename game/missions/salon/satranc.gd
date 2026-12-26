extends Mission
## Şah ve Mat: Nine hamlesini düşünürken sekiz taşı yere it.

var _pieces: PackedStringArray
var _fallen := {}


func begin() -> void:
	goal = 8
	_pieces = house.paths_in("salon/Taslar")
	prepare(_pieces)
	call_nine("Think")
	every(0.1, func() -> void:
		for path in _pieces:
			var piece := house.item(path)
			if piece and is_low(piece) and not _fallen.has(path):
				_fallen[path] = true
				if _fallen.size() == 4:
					nine.say("N_CHESS")
		set_count(_fallen.size()))


func focus() -> Vector3:
	return house.fixture(&"salon", "SatrancSehpasi").global_position + Vector3.UP * 0.5
