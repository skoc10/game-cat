class_name Trampoline
extends Toy
## Minik trambolin: üstüne düşen kediyi geri fırlatır. Tam değdiği anda zıplama tuşuna basılırsa daha yükseğe.

## height: bu sıçrayışın varacağı yükseklik (trambolinin yüzünden, metre).
signal bounced(height: float, on_time: bool)

const RADIUS := 0.44
const SURFACE := 0.22
## Tuşa bastıktan sonra bu kadar içinde değerse tam zamanında sayılır (saniye).
const TIMING := 0.17
const KEEP := 0.86
const KICK := 2.1
## Kedi tavana değmesin.
const FASTEST := 7.0
const SLOWEST := 1.1

## Geri fırlatan yüzün yüksekliği; düşüş hızının geri verilen payı (kendiliğinden ve tam zamanında basınca);
## tam zamanında basınca eklenen hız; en büyük hız; yüzün ne kadar çöktüğü. Yaylı yatak bunları değiştirir.
var surface := SURFACE
var keep := KEEP
var keep_on_time := KEEP
var kick := KICK
var fastest := FASTEST
var softness := 1.0

var _pressed_ago := 9.0
var _fall := 0.0
var _squash := 0.0
var _squash_speed := 0.0


func _physics_process(delta: float) -> void:
	if cat == null:
		return
	_pressed_ago += delta
	if Input.is_action_just_pressed("jump"):
		_pressed_ago = 0.0
	_wobble(delta)
	if not _is_over() or cat.global_position.y > base.global_position.y + 3.0:
		_fall = 0.0
		return
	if cat.is_on_floor() and absf(feet().y - surface) < 0.05:
		if _fall > SLOWEST:
			_throw_up(_fall)
		_fall = 0.0
	else:
		_fall = maxf(0.0, -cat.velocity.y)


## Kedi, geri fırlatan yüzün üstünde ya da havada onun üzerinde mi?
func _is_over() -> bool:
	return is_near(RADIUS)


func _throw_up(fall: float) -> void:
	var on_time := _pressed_ago < TIMING
	var speed := clampf(fall * keep_on_time + kick if on_time else fall * keep, 0.0, fastest)
	if speed < SLOWEST:
		return
	cat.bounce(speed)
	_squash_speed -= speed * 0.55 * softness
	Sfx.play(&"trambolin", global_position + Vector3.UP * surface, linear_to_db(clampf(speed / fastest, 0.2, 1.0)), 0.85 + 0.35 * speed / fastest)
	bounced.emit(speed * speed / (2.0 * cat.gravity), on_time)


## Gergin yüz çöker ve titreyerek düzelir.
func _wobble(delta: float) -> void:
	if absf(_squash) < 0.0005 and absf(_squash_speed) < 0.005:
		return
	_squash_speed -= (_squash * 420.0 + _squash_speed * 11.0) * delta
	_squash += _squash_speed * delta
	skin().scale = Vector3(1.0, 1.0 + clampf(_squash, -0.4, 0.25), 1.0)
