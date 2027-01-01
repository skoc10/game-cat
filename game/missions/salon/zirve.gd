extends Mission
## Üç Çan Zirvesi: kedi odasında tavana yakın üç çanı da çal. Raflardan, köprüden, hamaktan geçilir.

var _rung: Array[Bell] = []


func _init() -> void:
	room = &"kedi"


func begin() -> void:
	goal = house.bells.size()
	for bell in house.bells:
		bell.rung.connect(_on_rung)


func _on_rung(bell: Bell) -> void:
	if _rung.has(bell):
		return
	_rung.append(bell)
	var at := bell.base.center()
	Effects.burst(house, at, &"yildiz", {
		count = 14, seconds = 1.1, size = 0.06, speed = 1.0, spread = 180.0, gravity = 0.8, color = Color(1.0, 0.80, 0.36), bright = true})
	# Her çan bir öncekinden ince çalar.
	Sfx.play(&"kombo", at, 0.0, 0.9 + 0.2 * count)
	add()


func focus() -> Vector3:
	return _rung[-1].base.center() if _rung else super()


func where() -> Array[Vector3]:
	var found: Array[Vector3] = []
	for bell in house.bells:
		if not _rung.has(bell):
			found.append(bell.base.center())
	return found
