extends Arcade
## Sonsuz Koşu (mini oyun): koşu tekerinde koş, yuvarlanan salatalıkların üstünden atla, balık krakerleri topla.
## Üç salatalığa takılınca koşu biter; koşulan yol rekordur.

const NEEDED := 100
const LIVES := 3
## Bu kadar kraker bir can kazandırır.
const TREAT := 10
const FROM := 118.0
const TO := -70.0
## Salatalığın kalınlığı; ayaklar bundan aşağıdaysa kedi takılır (metre).
const THICK := 0.070
const LOW := 0.11
const HIGH := 0.36

enum Kind {SALATALIK, KRAKER}


class Thing:
	var node: Node3D
	var kind: Kind
	var angle: float
	var lift: float
	var met := false


var lives := LIVES
var treats := 0
var meters := 0.0

var _wheel: CatWheel
var _things: Array[Thing] = []
var _next := 0.0
var _hurt := 0.0
var _best := 0.0
var _models := {}


func _init() -> void:
	super()
	room = &"kedi"


func begin() -> void:
	_wheel = house.wheel
	_models = {Kind.SALATALIK: load("res://assets/props/salatalik.glb"), Kind.KRAKER: load("res://assets/props/balik_kraker.glb")}
	_wheel.entered.connect(_start)
	_wheel.left.connect(_stop)
	if _wheel.is_ridden:
		_start()


func _start() -> void:
	if is_done or playing:
		return
	lives = LIVES
	treats = 0
	meters = 0.0
	_next = 1.6
	playing = true
	note("TEKER_KEYS")
	shout("GAME_GO", GOOD)
	Sfx.play(&"basla", cat.eye_position(), -4.0)
	progressed.emit(self)


## Tekerden inmek de koşuyu bitirir.
func _stop() -> void:
	if playing:
		_game_over()


func _physics_process(delta: float) -> void:
	if not playing or is_done:
		return
	_hurt = maxf(0.0, _hurt - delta)
	var before := int(meters)
	meters += _wheel.speed * delta
	if int(meters) != before:
		if int(meters) == NEEDED:
			shout("TEKER_ENOUGH", GREAT)
			Sfx.play(&"kombo", cat.eye_position(), -2.0, 1.2)
			note()
		progressed.emit(self)
	# Yavaş koşana salatalık da yavaş gelir.
	var pace := clampf(_wheel.speed / CatWheel.RUN, 0.0, 1.0)
	_next -= delta * pace
	if _next <= 0.0 and pace > 0.35:
		_send()
	var turn := lerpf(78.0, 150.0, minf(1.0, meters / 320.0)) * maxf(0.35, pace)
	for thing: Thing in _things.duplicate():
		thing.angle -= turn * delta
		_place(thing)
		_meet(thing)
		if thing.angle < TO:
			_remove(thing)


## Sıradaki engel ya da ödül; koştukça sıklaşır.
func _send() -> void:
	var gap := lerpf(1.75, 0.85, minf(1.0, meters / 320.0))
	var luck := randf()
	if luck < 0.30:
		_add(Kind.KRAKER, 0.0, LOW)
		_add(Kind.KRAKER, 16.0, LOW)
		_next = gap * 0.75
	elif luck < 0.62:
		_add(Kind.SALATALIK, 0.0, THICK * 0.5)
		_next = gap
	elif luck < 0.88 or meters < 60.0:
		# Salatalığın üstünde, zıplayınca yetişilen krakerler.
		_add(Kind.SALATALIK, 0.0, THICK * 0.5)
		_add(Kind.KRAKER, 0.0, HIGH)
		_next = gap
	else:
		_add(Kind.SALATALIK, 0.0, THICK * 0.5)
		_add(Kind.SALATALIK, 62.0, THICK * 0.5)
		_next = gap * 1.5


func _add(kind: Kind, behind: float, lift: float) -> void:
	var thing := Thing.new()
	thing.kind = kind
	thing.angle = FROM + behind
	thing.lift = lift
	thing.node = Node3D.new()
	thing.node.set_script(load("res://game/world/still.gd"))
	_wheel.add_child(thing.node)
	thing.node.show_model(_models[kind])
	thing.node.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_ON
	_place(thing)
	thing.node.reset_physics_interpolation()
	_things.append(thing)


func _place(thing: Thing) -> void:
	var turn := deg_to_rad(thing.angle) * _wheel.side
	var out := Vector3(sin(turn), -cos(turn), 0.0)
	var basis := Basis(Vector3.BACK, turn)
	if thing.kind == Kind.SALATALIK:
		# Enine yatar, bize doğru yuvarlanır.
		basis = basis * Basis(Vector3.BACK, deg_to_rad(thing.angle) * 5.0 * _wheel.side) * Basis(Vector3.UP, PI / 2.0)
		thing.node.transform = Transform3D(basis, CatWheel.AXLE + out * (CatWheel.INNER - thing.lift) - basis.y * THICK * 0.5)
	else:
		basis = basis * Basis(Vector3.UP, PI / 2.0 + sin(thing.angle * 0.08) * 0.6)
		thing.node.transform = Transform3D(basis.scaled_local(Vector3.ONE * 1.35), CatWheel.AXLE + out * (CatWheel.INNER - thing.lift))
	var shown := smoothstep(FROM, FROM - 14.0, thing.angle)
	thing.node.visible = shown > 0.02


func _meet(thing: Thing) -> void:
	if thing.met:
		return
	var lift := cat.global_position.y - _wheel.bottom().y
	if thing.kind == Kind.SALATALIK:
		if absf(thing.angle) < 8.0 and lift < THICK - 0.012 and _hurt <= 0.0:
			thing.met = true
			_trip()
		elif thing.angle < -12.0:
			thing.met = true
			streak += 1
			if streak % 5 == 0:
				shout(tr("GAME_STREAK").format({n = streak}), GREAT)
				Sfx.play(&"kombo", cat.eye_position(), -4.0, 0.9 + 0.04 * minf(streak, 20.0))
	elif absf(thing.angle) < 13.0 and absf(lift + 0.13 - thing.lift) < 0.17:
		thing.met = true
		_eat(thing)


func _trip() -> void:
	lives -= 1
	streak = 0
	_hurt = 1.2
	_wheel.stumble()
	Sfx.play(&"vicik", cat.eye_position(), -2.0)
	Sfx.play(&"tisla", cat.eye_position(), -8.0, 1.3)
	shout(tr("GAME_LIVES").format({n = lives}) if lives > 0 else "GAME_OVER", BAD)
	progressed.emit(self)
	if lives <= 0:
		_game_over()


func _eat(thing: Thing) -> void:
	treats += 1
	Sfx.play(&"isir", cat.eye_position(), -5.0, 1.3)
	var at := cat.eye_position() + cat.look_direction() * 0.35
	Effects.burst(house, at, &"yildiz", {count = 5, seconds = 0.6, size = 0.035, speed = 0.7, spread = 90.0, gravity = 1.0, color = Color(1.0, 0.82, 0.40), bright = true})
	_remove(thing)
	if treats % TREAT == 0 and lives < LIVES:
		lives += 1
		shout("GAME_LIFE", GOOD)
		Sfx.play(&"dogru", at, -4.0)


func _remove(thing: Thing) -> void:
	thing.node.queue_free()
	_things.erase(thing)


func _game_over() -> void:
	playing = false
	note()
	for thing: Thing in _things.duplicate():
		_remove(thing)
	Sfx.play(&"bitti", cat.eye_position(), -4.0)
	_best = maxf(_best, meters)
	if meters >= NEEDED:
		if _wheel.is_ridden:
			_wheel.leave()
		finish()
		return
	story.retry(self)
	shout(tr("RECORD_METERS").format({n = roundi(meters)}), BAD)
	if _wheel.is_ridden:
		_wheel.stumble(0.0)
		_wheel.leave()


func score() -> String:
	return "%s   %s" % [tr("RECORD_METERS").format({n = int(meters)}), tr("GAME_LIVES").format({n = lives})] if playing else ""


func record() -> float:
	return maxf(1.0, meters)


func end() -> void:
	playing = false
	for thing: Thing in _things.duplicate():
		_remove(thing)


func focus() -> Vector3:
	return _wheel.base.global_transform * CatWheel.AXLE


func where() -> Array[Vector3]:
	return [] if _wheel.is_ridden else [focus()]
