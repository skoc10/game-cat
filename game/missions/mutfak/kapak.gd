extends Mission
## Kapak Orkestrası: ocağın üstündeki askıdan beş tavayı ve kapağı on iki saniyede indir.

const SECONDS := 12.0

var _pans: PackedStringArray
var _left := -1.0
var _rest := 0.0


func begin() -> void:
	_pans = house.paths_in("mutfak/Askidakiler")
	goal = _pans.size()
	_hang()
	every(0.05, _watch)


func _hang() -> void:
	prepare(_pans)
	for path in _pans:
		if not house.item(path).hung:
			house.renew(path)


func _watch() -> void:
	if _rest > 0.0:
		_rest -= 0.05
		if _rest <= 0.0:
			_hang()
		return
	var fallen := 0
	for path in _pans:
		if house.item(path) == null or not house.item(path).hung:
			fallen += 1
	if fallen > 0 and _left < 0.0:
		_left = SECONDS
	set_count(fallen)
	if is_done or _left < 0.0:
		return
	_left -= 0.05
	if _left < 0.0:
		set_count(0)
		story.retry(self)
		_rest = 2.0


## Kalan süre de yazar.
func score() -> String:
	return super() + ("  " + tr("SECONDS_LEFT").format({n = ceili(_left)}) if _left > 0.0 else "")


func focus() -> Vector3:
	return house.home_of(_pans[2]).origin + Vector3(0.0, 0.06, 0.06)


func where() -> Array[Vector3]:
	var found := spots(Array(_pans).filter(func(path: String) -> bool: return house.item(path) and house.item(path).hung))
	return found if found else [focus()]
