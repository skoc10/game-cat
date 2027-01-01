extends Mission
## Şangır Şungur: evde beş eşya kır.

var _at := Vector3.ZERO


func begin() -> void:
	goal = 5
	listen(func(deed: Mischief.Deed) -> void:
		if deed.kind == &"broken" and deed.by_cat:
			_at = deed.at
			add())


func focus() -> Vector3:
	return _at


## Kırılabilecek ne varsa; kapalı odadakiler sayılmaz.
func where() -> Array[Vector3]:
	var found: Array[Vector3] = []
	for item in house.items():
		if item.break_speed > 0.0 and not item.held and house.is_open(house.room_at(item.global_position)):
			found.append(item.center())
	return found
