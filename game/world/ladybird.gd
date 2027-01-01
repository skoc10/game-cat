class_name Ladybird
extends Node3D
## Duvarda gezen tombul uğur böceği: küçük bir halka çizerek yürür, arada durup bakınır; uç denince kanatlarını açar.
##
## Gövdesi ve kanat kapağı ayrı modellerdir (tools/blender/items_play.py). Nereye konacağını, ne zaman uçacağını görev söyler.

const STILL := preload("res://game/world/still.gd")
const MODEL := "res://assets/props/%s.glb"
const RED := Color(0.96, 0.30, 0.34)
const SIZE := 1.35
## Kanat kapağının menteşesi: başın arkası, sırtın ortası.
const HINGE := Vector3(0.0015, 0.033, 0.019)
## Çizdiği halkanın yarı eni ile yarı boyu (metre), yürüyüşünün ve adımının hızı.
const RING := Vector2(0.13, 0.085)
const PACE := 0.70
const WADDLE := 13.0
## Uçuşu: kanatlarını açışı ve havada kaldığı süre (saniye).
const OPENING := 0.28
const FLIGHT := 2.5

var is_flying := false

var _body := Node3D.new()
var _wings: Array[Node3D] = []
var _middle := Vector3.ZERO
var _out := Vector3.BACK
var _angle := 0.0
var _time := 0.0
## Yürüyor mu (1), duruyor mu (0)? Arada yumuşakça geçer.
var _gait := 1.0
var _walking := true
var _turn_in := 2.0
var _from := Vector3.ZERO
var _to := Vector3.ZERO


func _init() -> void:
	physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	add_child(_body)
	_body.scale = Vector3.ONE * SIZE
	_body.add_child(_piece("ugur_bocegi"))
	for side: float in [1.0, -1.0]:
		var wing := _piece("ugur_kanadi")
		wing.position = Vector3(HINGE.x * side, HINGE.y, HINGE.z)
		_body.add_child(wing)
		_wings.append(wing)
	open_wings(0.0)


func _piece(model: String) -> Node3D:
	var made: Node3D = STILL.new()
	made.show_model(load(MODEL % model), RED)
	return made


## Kanat kapaklarını aralar: 0 kapalı, 1 iki yana açık. Soldaki, sağdakinin aynadaki eşidir.
func open_wings(amount: float) -> void:
	var turned := Basis(Vector3.UP, -1.15 * amount) * Basis(Vector3.RIGHT, 0.60 * amount)
	_wings[0].basis = turned
	_wings[1].basis = Basis.from_scale(Vector3(-1.0, 1.0, 1.0)) * turned


## Duvara konur. middle gezdiği halkanın ortası, out duvarın odaya bakan yönüdür.
func settle(middle: Vector3, out: Vector3, start := 0.0) -> void:
	_middle = middle
	_out = out
	_angle = start
	_turn_in = 1.0 + fmod(start, 2.0)
	_stand()


## Duvardan kalkar, döne döne to noktasına doğru uçar ve orada gözden kaybolur.
func fly(to: Vector3) -> void:
	if is_flying:
		return
	is_flying = true
	_time = 0.0
	_from = global_position
	_to = to
	Sfx.play(&"pirpir", global_position, 2.0)
	var trail := Effects.stream(self, global_position, &"parilti", {
		count = 16, seconds = 0.9, size = 0.05, speed = 0.15, spread = 180.0, gravity = 0.15, color = Color(1.0, 0.84, 0.48), bright = true})
	trail.local_coords = false


func _process(delta: float) -> void:
	_time += delta
	if is_flying:
		_soar(delta)
	else:
		_stroll(delta)


func _stroll(delta: float) -> void:
	_turn_in -= delta
	if _turn_in <= 0.0:
		_walking = not _walking
		_turn_in = randf_range(2.2, 4.4) if _walking else randf_range(0.7, 1.5)
	_gait = move_toward(_gait, 1.0 if _walking else 0.0, delta * 4.0)
	_angle += PACE * _gait * delta
	_stand()
	# Dururken bir kanadını kıpırdatır.
	open_wings(0.05 + 0.05 * sin(_time * 9.0) if not _walking else 0.0)


func _stand() -> void:
	var across := Vector3.UP.cross(_out).normalized()
	var heading := (-across * sin(_angle) * RING.x + Vector3.UP * cos(_angle) * RING.y).normalized()
	heading = heading.rotated(_out, 0.11 * _gait * sin(_time * WADDLE))
	position = _middle + across * cos(_angle) * RING.x + Vector3.UP * sin(_angle) * RING.y
	basis = Basis(_out.cross(heading), _out, heading)


func _soar(delta: float) -> void:
	open_wings(smoothstep(0.0, OPENING, _time) * (0.86 + 0.22 * sin(_time * 62.0)))
	var along := clampf((_time - OPENING) / FLIGHT, 0.0, 1.0)
	if along <= 0.0:
		return
	# Önce duvardan açılır, sonra sarmal çizerek yükselir.
	var ease_in := along * along * (3.0 - 2.0 * along)
	var ring := 0.20 * sin(along * PI)
	var place := _from.lerp(_to, ease_in) + _out * 0.16 * smoothstep(0.0, 0.2, along) \
			+ Vector3(cos(along * 15.0), 0.45 * sin(along * 11.0), sin(along * 15.0)) * ring
	var way := place - position
	position = place
	if way.length() > 0.0005:
		var ahead := way.normalized()
		var up := Vector3.UP if absf(ahead.y) < 0.95 else _out
		var side := up.cross(ahead).normalized()
		basis = basis.slerp(Basis(side, ahead.cross(side), ahead), 1.0 - exp(-9.0 * delta)).orthonormalized()
	_body.scale = Vector3.ONE * SIZE * (1.0 - smoothstep(0.80, 1.0, along) * 0.98)
	if along >= 1.0:
		Effects.burst(get_parent(), global_position, &"parilti", {
			count = 12, seconds = 0.8, size = 0.06, speed = 0.7, spread = 180.0, gravity = 0.4, color = Color(1.0, 0.86, 0.50), bright = true})
		queue_free()
