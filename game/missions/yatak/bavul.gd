extends Mission
## Bavul Pususu: açık bavula girip çömel; Nine bavulu toplamaya gelince fırla.

const INSIDE := AABB(Vector3(-0.32, -0.02, -0.24), Vector3(0.64, 0.42, 0.48))
const SCARE := 1.45
## Bu kadar süre saklanınca Nine gelir (saniye).
const COMES_AFTER := 0.8

var _case: Fixture
var _hidden := 0.0
var _coming := false


func begin() -> void:
	_case = house.fixture(&"yatak", "Bavul")
	cat.jumped.connect(_on_jump)
	every(0.1, _watch)


func is_in_case() -> bool:
	return INSIDE.has_point(_case.to_local(cat.global_position))


func _watch() -> void:
	cat.hideout = _case if is_in_case() else null
	if cat.is_hidden():
		_hidden += 0.1
		if _hidden > COMES_AFTER and not _coming:
			_coming = true
			call_nine("Pack")
			nine.say("N_LOOK3")
	else:
		_hidden = 0.0
		if _coming and not is_in_case():
			_coming = false
			nine.release(self)


func _on_jump() -> void:
	if not is_in_case() or nine.global_position.distance_to(cat.global_position) > SCARE or nine.is_asleep():
		return
	nine.startle("N_BOO2")
	finish()


func end() -> void:
	if cat.hideout == _case:
		cat.hideout = null


func hint() -> String:
	return key("_HINT")


func focus() -> Vector3:
	return nine.global_position + Vector3.UP * 0.9


func where() -> Array[Vector3]:
	return [] if is_in_case() else [_case.global_position + Vector3.UP * 0.15]
