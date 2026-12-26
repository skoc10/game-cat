class_name Pendulum
extends Node3D
## Ayaklı saatin sarkacı: sallanır, tıkır tıkır eder, patiyle tutulunca durur.

## Kaydedilen tik tak sesinin uzunluğuyla aynıdır.
const PERIOD := 2.0
const SWING := 0.080
## Topun asıldığı yere uzaklığı.
const BOB := 0.66

var running := true

var _time := 0.0
var _amount := 1.0
var _hold := 0.0
var _tick := AudioStreamPlayer3D.new()


func _ready() -> void:
	_tick.stream = Sfx.looped(&"tiktak")
	_tick.bus = &"Oda"
	_tick.unit_size = 1.2
	_tick.volume_db = -10.0
	add_child(_tick)


func bob() -> Vector3:
	return global_transform * Vector3(0.0, -BOB, 0.0)


## Kedinin uzanan patisi topun yanında mı?
func is_held_by(cat: Cat) -> bool:
	if not cat.paws.reaching:
		return false
	var hand := cat.paws.hand_position()
	var rest := global_position + Vector3.DOWN * BOB
	var held := Vector2(hand.x - rest.x, hand.y - rest.y).length() < 0.18 and absf(hand.z - rest.z) < 0.30
	if held:
		_hold = 0.25
	return held


func start() -> void:
	running = true


func stop() -> void:
	running = false
	Sfx.play(&"sarkac_dur", global_position)


func _physics_process(delta: float) -> void:
	_hold = maxf(0.0, _hold - delta)
	_amount = move_toward(_amount, 1.0 if running and _hold == 0.0 else 0.0, delta * (4.0 if _hold > 0.0 else 0.9))
	_time += delta
	rotation.z = sin(_time * TAU / PERIOD) * SWING * _amount
	var ticking := _amount > 0.5
	if ticking != _tick.playing:
		_tick.playing = ticking
