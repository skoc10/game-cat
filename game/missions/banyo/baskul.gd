extends Mission
## Kaç Miyav Eder?: banyo terazisinin üstüne aynı anda üç eşya koy.

var _scale: WeighScale


func begin() -> void:
	goal = 3
	_scale = house.scale_
	_scale.loaded.connect(func(things: int) -> void: set_count(things))
	set_count(_scale.load_.size())


func end() -> void:
	if is_done:
		nine.say("N_SCALE")


func focus() -> Vector3:
	return _scale.base.center() + Vector3.UP * 0.08
