extends Mission
## Vazo Dominosu: raftaki dört vazoyu birkaç saniye içinde devir.

const SHELF := 0.85
const SECONDS := 4.0

var _vases: PackedStringArray
var _left := -1.0


func begin() -> void:
	_vases = house.paths_in("salon/Vazolar")
	goal = _vases.size()
	prepare(_vases)
	every(0.05, _watch)


func _watch() -> void:
	if _left < -1.5:
		# Yeniden diziliyor.
		_left += 0.05
		if _left >= -1.55:
			prepare(_vases)
			_left = -1.0
		return
	var fallen := 0
	for path in _vases:
		var vase := house.item(path)
		if vase == null or vase.center().y < SHELF:
			fallen += 1
	if fallen > 0 and _left < 0.0:
		_left = SECONDS
	set_count(fallen)
	if _left >= 0.0 and not is_done:
		_left -= 0.05
		if _left < 0.0:
			set_count(0)
			story.retry(self)
			_left = -3.5


func focus() -> Vector3:
	return house.home_of(_vases[1]).origin + Vector3.UP * 0.1
