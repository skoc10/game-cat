extends Mission
## Pati Konçertosu: kedi piyanosu bir cümle çalar, kedi patiyle tekrarlar. Üç cümle bitince parça baştan sona çalar.

enum {WAITING, SHOWING, LISTENING}

## "Daha dün annemizin" (Fransız halk ezgisi, 1761). Tuşlar pes sestir: 0 do, 7 ince do.
const ROUNDS: Array[Array] = [[0, 0, 4, 4], [5, 5, 4], [3, 3, 2, 2, 1, 1, 0]]
const FINALE := [[0, 2, 4], 0, [2, 4, 7], 4, [3, 5, 7], 5, [2, 4, 7], -1, [3, 5, 0], 3, [2, 4, 0], 2, [1, 4, 6], 1, [0, 2, 4, 7], -1]
const BEAT := 0.46
## Kedi bu kadar duraksarsa sıradaki tuş ışığıyla yol gösterir (saniye).
const HELP_AFTER := 3.2

var _state := WAITING
var _step := 0
var _waited := 0.0


func _init() -> void:
	room = &"kedi"


func begin() -> void:
	goal = ROUNDS.size()
	house.piano.played.connect(_on_played)


func _physics_process(delta: float) -> void:
	if is_done:
		return
	var near := house.piano.is_near(1.15)
	if _state == WAITING:
		if near:
			_demonstrate(0.6)
	elif _state == LISTENING:
		if not near:
			_state = WAITING
			note()
			return
		_waited += delta
		if _waited > HELP_AFTER:
			_waited = HELP_AFTER - 1.4
			house.piano.light(ROUNDS[count][_step])


## Piyano cümleyi çalar, sonra sıra kediye geçer.
func _demonstrate(wait: float) -> void:
	_state = SHOWING
	_step = 0
	note("PIYANO_LISTEN")
	after(wait, func() -> void:
		var phrase := ROUNDS[count]
		house.piano.perform(phrase, BEAT)
		after(phrase.size() * BEAT + 0.15, func() -> void:
			_state = LISTENING
			_waited = 0.0
			shout("PIYANO_YOU", Arcade.GOOD)
			note("PIYANO_REPEAT")))


func _on_played(key: int, by_paw: bool) -> void:
	# Üstünde yürürken çalan tuşlar sayılmaz, ceza da getirmez.
	if is_done or _state != LISTENING or not by_paw:
		return
	_waited = 0.0
	if key != ROUNDS[count][_step]:
		_state = SHOWING
		Sfx.play(&"yanlis", cat.eye_position(), -5.0)
		shout("PIYANO_AGAIN", Arcade.BAD)
		_demonstrate(1.1)
		return
	_step += 1
	if _step < ROUNDS[count].size():
		return
	_state = SHOWING
	var at := focus()
	Effects.burst(house, at, &"nota", {
		count = 14, seconds = 1.6, size = 0.10, speed = 0.9, spread = 80.0, gravity = -0.3, colors = Piano.COLORS})
	Sfx.play(&"dogru", at, -5.0)
	add()
	if not is_done:
		shout("GAME_NICE")
		_demonstrate(1.5)


## Parça baştan sona, akorlarla; görev bittikten sonra da sürer.
func end() -> void:
	if is_done:
		var piano := house.piano
		piano.create_tween().tween_callback(piano.perform.bind(FINALE, 0.40)).set_delay(1.4)


func focus() -> Vector3:
	return house.piano.base.global_position + Vector3.UP * 0.25
