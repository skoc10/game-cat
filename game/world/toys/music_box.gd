class_name MusicBox
extends Toy
## Eski müzik kutusu: kolu pati atıldıkça döner, yayı kurulur. Beş turda ninni başlar, kedi balerin döner.

## Kurulu tur sayısı değişti; yavaş kalınca geri boşalır.
signal wound(turns: int)
signal started
signal ended

const FULL := 5
## Bir tur bu kadar dayanır, sonra yay gevşer (saniye).
const HOLD := 1.5
const NOTES: Array[Color] = [Color(1.0, 0.62, 0.74), Color(0.72, 0.66, 1.0), Color(1.0, 0.84, 0.46)]

var turns := 0
var is_playing := false

var _crank: Fixture
var _dancer: Fixture
var _crank_home: Transform3D
var _dancer_home: Transform3D
var _angle := 0.0
var _wanted := 0.0
var _hold := 0.0
var _spin := 0.0
var _sparkle := 0.0
var _voice: AudioStreamPlayer3D


func fit() -> void:
	_crank = house.fixture(&"yatak", "MuzikKolu")
	_dancer = house.fixture(&"yatak", "Balerin")
	_crank_home = _crank.global_transform
	_dancer_home = _dancer.global_transform
	for part: Fixture in [_crank, base, _dancer]:
		part.swatted.connect(func(_at: Vector3, _normal: Vector3, _direction: Vector3) -> void: wind())
	_voice = AudioStreamPlayer3D.new()
	_voice.bus = &"Oda"
	_voice.unit_size = 3.5
	_voice.position = Vector3(0.0, 0.12, 0.0)
	_voice.stream = Sfx.stream(&"muzik_kutusu")
	_voice.finished.connect(_stop)
	add_child(_voice)


## Kolu bir tur çevirir.
func wind() -> void:
	if is_playing:
		return
	turns += 1
	_hold = HOLD
	_wanted += TAU
	Sfx.play(&"kurma", _crank.global_position, -1.0, 0.85 + 0.09 * turns)
	Effects.burst(house, _crank.global_position, &"parilti", {count = 5, seconds = 0.6, size = 0.035, speed = 0.4, spread = 180.0, gravity = 0.4, color = Color(1.0, 0.86, 0.5), bright = true})
	wound.emit(turns)
	if turns >= FULL:
		_play()


func _play() -> void:
	is_playing = true
	turns = 0
	_voice.play()
	started.emit()


func _stop() -> void:
	if not is_playing:
		return
	is_playing = false
	_voice.stop()
	ended.emit()


func _physics_process(delta: float) -> void:
	if turns > 0 and not is_playing:
		_hold -= delta
		if _hold <= 0.0:
			# Yay gevşer: kol tıkırdayarak bir tur geri döner.
			turns -= 1
			_hold = HOLD * 0.6
			_wanted -= TAU
			Sfx.play(&"tikirda", _crank.global_position, -10.0, 1.4)
			wound.emit(turns)
	if is_playing:
		# Çalarken yay boşalır, kol ağır ağır geri döner.
		_wanted -= TAU * FULL / 16.0 * delta
	if absf(_wanted - _angle) > 0.001:
		_angle = move_toward(_angle, _wanted, maxf(1.5, absf(_wanted - _angle) * 9.0) * delta)
		_crank.global_transform = _crank_home * Transform3D(Basis(Vector3.RIGHT, _angle), Vector3.ZERO)
	_spin = move_toward(_spin, 1.0 if is_playing else 0.0, delta * 1.2)
	if _spin > 0.0:
		var t := Time.get_ticks_msec() * 0.001
		_dancer_home.basis = _dancer_home.basis.rotated(Vector3.UP, _spin * 1.9 * delta)
		_dancer.global_transform = _dancer_home.translated(Vector3.UP * (0.004 + 0.004 * sin(t * 5.0)) * _spin)
		_sparkle -= delta
		if _sparkle <= 0.0 and is_playing:
			_sparkle = 0.55
			Effects.burst(house, base.to_global(Vector3(0.0, 0.24, 0.0)), &"nota", {
				count = 1, seconds = 2.2, size = 0.07, speed = 0.35, spread = 30.0, gravity = -0.08, color = NOTES.pick_random(), bright = true})
