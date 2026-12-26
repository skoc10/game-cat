extends Mission
## Kucak Nöbeti (gönül alma): ören Nine'nin kucağında yirmi saniye mırla.

var _time := 0.0


func begin() -> void:
	goal = 20
	ticks = false
	call_nine("Knit")
	every(0.1, _purring)


func _purring() -> void:
	var resting := nine.has_in_lap(cat) and cat.ground_speed() < 0.15
	if resting:
		_time += 0.1
		if is_equal_approx(fmod(_time, 6.0), 3.0) or absf(fmod(_time, 6.0) - 3.0) < 0.05:
			nine.pet()
	elif not nine.has_in_lap(cat):
		_time = maxf(0.0, _time - 0.05)
	cat.purr(resting)
	set_count(int(_time))


func end() -> void:
	cat.purr(false)
	if is_done:
		nine.please("N_SOFT2")


func focus() -> Vector3:
	return nine.global_position + Vector3.UP * 0.9
