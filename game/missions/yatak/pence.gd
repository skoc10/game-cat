extends Arcade
## Oyuncak Kapmaca (mini oyun): holdeki makinede beş hakla en çok oyuncağı yakala. En az ikisi gerekir.

const NEEDED := 2
const TRIES := 5

var caught := 0
var tries := TRIES

var _machine: ClawMachine


func _init() -> void:
	super()
	room = &"hol"


func begin() -> void:
	_machine = house.claw
	_machine.entered.connect(_start)
	_machine.left.connect(note)
	_machine.tried.connect(_on_tried)
	if _machine.is_played:
		_start()


## Makineden inip çıkmak hakları geri getirmez.
func _start() -> void:
	if is_done:
		return
	note("PENCE_KEYS")
	after(8.0, note)
	if playing:
		return
	playing = true
	caught = 0
	tries = TRIES
	_machine.refill()
	shout("GAME_GO", GOOD)
	Sfx.play(&"basla", cat.eye_position(), -4.0)
	progressed.emit(self)


func _on_tried(prize: StringName, slipped: bool) -> void:
	if not playing or is_done:
		return
	tries -= 1
	if prize:
		caught += 1
		streak += 1
		shout("GAME_NICE" if streak < 2 else tr("GAME_STREAK").format({n = streak}), GREAT)
		if caught == NEEDED:
			Sfx.play(&"kombo", cat.eye_position(), -2.0, 1.2)
	else:
		streak = 0
		shout("PENCE_SLIP" if slipped else "PENCE_MISS", BAD)
		Sfx.play(&"yanlis", cat.eye_position(), -8.0)
	progressed.emit(self)
	if tries <= 0:
		playing = false
		# Son oyuncağın ağızdan çıkması görülsün.
		after(1.3, _close)


func _close() -> void:
	Sfx.play(&"bitti", cat.eye_position(), -4.0)
	if caught >= NEEDED:
		finish()
		return
	shout(tr("PENCE_NEEDED").format({n = NEEDED}), BAD)
	story.retry(self)
	if _machine.is_played:
		after(1.6, _start)


func score() -> String:
	return tr("PENCE_SCORE").format({n = caught, left = tries}) if playing else ""


func record() -> float:
	return maxf(1.0, caught)


func end() -> void:
	playing = false


func focus() -> Vector3:
	return _machine.base.global_position + Vector3.UP * 0.95


func where() -> Array[Vector3]:
	return [] if _machine.is_played else [focus()]
