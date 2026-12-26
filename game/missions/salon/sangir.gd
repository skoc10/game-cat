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
