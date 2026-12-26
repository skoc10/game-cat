extends Mission
## Sarkaç Sörfü: sallanan sarkacı patiyle tutup saati durdur.

const HOLD := 2.0

var _clock: Pendulum
var _held := 0.0


func begin() -> void:
	_clock = house.pendulum
	_clock.start()
	every(0.05, func() -> void:
		_held = _held + 0.05 if _clock.is_held_by(cat) else maxf(0.0, _held - 0.1)
		if _held >= HOLD:
			_clock.stop()
			nine.say("N_CLOCK")
			finish())


func focus() -> Vector3:
	return _clock.global_position + Vector3.DOWN * 0.5
