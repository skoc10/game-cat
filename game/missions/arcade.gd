class_name Arcade
extends Mission
## Puanlı, süreli mini oyunların ortak yanı: geri sayım, seri, havada uçan puanlar.

const GOOD := Color(0.36, 0.78, 0.62)
const GREAT := Color(1.0, 0.70, 0.28)
const BAD := Color(0.96, 0.42, 0.50)

var points := 0
## Art arda kaç kere tutturdu?
var streak := 0
var playing := false
## Süreli oyunda kalan saniye.
var left := 0.0

var _counting := false


func _init() -> void:
	ticks = false


func has_paws() -> bool:
	return playing or _counting


## Süreli oyunun yarısı saklanmaz.
func is_halfway() -> bool:
	return false


## Oyunun başlayacağı yerde dönen altın yıldız; kedi değince kaybolur ve then çağrılır.
func wait_at(place: Vector3, then: Callable) -> void:
	var star := Node3D.new()
	star.set_script(load("res://game/world/still.gd"))
	add_child(star)
	star.show_model(load("res://assets/props/yildiz_para.glb"))
	star.scale = Vector3.ONE * 1.5
	star.global_position = place + Vector3.UP * 0.24
	var spin := star.create_tween().set_loops()
	spin.tween_property(star, "rotation:y", TAU, 2.4).from(0.0)
	var glitter := Effects.stream(star, star.global_position, &"parilti", {
		count = 7, seconds = 1.4, size = 0.055, speed = 0.12, spread = 180.0, gravity = -0.06, box = Vector3(0.10, 0.10, 0.10), color = Color(1.0, 0.86, 0.45), bright = true})
	glitter.local_coords = false
	var watch := every(0.05, func() -> void: pass)
	watch.timeout.connect(func() -> void:
		var away := cat.eye_position() - star.global_position
		if cat.holder == null and Vector2(away.x, away.z).length() < 0.34 and absf(away.y) < 0.45:
			watch.queue_free()
			Sfx.play(&"yildiz", star.global_position, -2.0)
			Effects.burst(house, star.global_position, &"yildiz", {
				count = 10, seconds = 0.8, size = 0.06, speed = 1.1, spread = 180.0, gravity = 0.8, color = Color(1.0, 0.82, 0.38), bright = true})
			star.queue_free()
			then.call())


## "3, 2, 1, Başla!" der, sonra oyunu açar.
func count_in(then: Callable, from := 3) -> void:
	_counting = true
	for i in from:
		after(i * 0.75 + 0.01, func() -> void:
			shout(str(from - i))
			Sfx.play(&"say", cat.eye_position(), -4.0))
	after(from * 0.75, func() -> void:
		shout("GAME_GO", GOOD)
		Sfx.play(&"basla", cat.eye_position(), -4.0)
		_counting = false
		playing = true
		then.call())


## Puan kazandırır; miktar kazanıldığı yerden havalanır.
func gain(amount: int, at: Vector3, color := GREAT) -> void:
	points += amount
	streak += 1
	Effects.words(house, at, "+%d" % amount, color)
	progressed.emit(self)


## Seri bozuldu; varsa ödülü geri alır.
func slip(loss := 0) -> void:
	streak = 0
	points = maxi(0, points - loss)
	progressed.emit(self)


## Süreyi işletir; dolunca true.
func run_clock(delta: float) -> bool:
	var before := ceili(left)
	left = maxf(0.0, left - delta)
	if ceili(left) != before:
		progressed.emit(self)
		if left < 5.0 and left > 0.0:
			Sfx.play(&"say", cat.eye_position(), -8.0, 1.15)
	return left <= 0.0


func score() -> String:
	return tr("GAME_SCORE").format({n = points, left = ceili(left)}) if playing else ""
