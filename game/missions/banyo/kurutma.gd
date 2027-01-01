extends Mission
## Kabarık Kedi: fön makinesini aç, sıcak havanın önünde beş saniye dur. PUF!

const FLUFFY_FOR := 70.0

var _dry := 0.0


func begin() -> void:
	goal = 5
	ticks = false
	house.dryer.warmed.connect(func(delta: float) -> void:
		if is_done:
			return
		_dry += delta
		cat.fluff_up(_dry / goal * 0.55)
		if int(_dry) != count:
			Sfx.play(&"kombo", cat.eye_position(), -8.0, 0.8 + 0.1 * _dry)
			set_count(int(_dry)))


func hint() -> String:
	return key("_HINT") if not house.dryer.is_on else key("_HINT2")


func end() -> void:
	if not is_done:
		cat.fluff_up(0.0)
		return
	cat.fluff_up(1.0)
	Effects.feathers(house, cat.eye_position() + cat.look_direction() * 0.25, 34)
	Effects.hearts(house, cat.eye_position() + cat.look_direction() * 0.4, 6)
	Sfx.play(&"tuy", cat.eye_position(), 0.0)
	shout("DRYER_PUFF", Arcade.GREAT)
	house.dryer.turn(false)
	# Tüyler yavaş yavaş iner.
	var settle := cat.create_tween()
	settle.tween_interval(FLUFFY_FOR)
	settle.tween_method(cat.fluff_up, 1.0, 0.0, 20.0)


func focus() -> Vector3:
	return cat.global_position + Vector3.UP * 0.2


func where() -> Array[Vector3]:
	return [house.dryer.base.center()]
