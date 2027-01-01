extends Mission
## Toz Tavşanı Avı: robot süpürgenin üstüne çık, baktığın yöne sür, sekiz toz tavşanını topla.

const COUNT := 8
## Robot bu kadar yaklaşınca tavşan içine çekilir; şu kadar yaklaşınca kaçar (metre).
const SUCK := 0.29
const SCARED := 0.80
const HOP_SPEED := 0.46
## Tek başına gezen robottan hep kurtulurlar.
const DASH := 1.1


class Bunny:
	var node: Node3D
	var at: Vector3
	var phase: float
	var facing: float


var _bunnies: Array[Bunny] = []
var _model: PackedScene


func begin() -> void:
	goal = COUNT
	_model = load("res://assets/props/toz_tavsani.glb")
	var luck := RandomNumberGenerator.new()
	luck.seed = 23
	var area: Rect2 = House.AREAS[&"salon"].grow(-0.4)
	var apart := 1.0
	for i in 900:
		if _bunnies.size() == COUNT:
			break
		apart = maxf(0.35, 1.0 - i * 0.0012)
		var at := Vector3(luck.randf_range(area.position.x, area.end.x), 0.0, luck.randf_range(area.position.y, area.end.y))
		if _is_free(at, 0.25) and _bunnies.all(func(one: Bunny) -> bool: return one.at.distance_to(at) > apart):
			_bunnies.append(_make(at, luck))


func _make(at: Vector3, luck: RandomNumberGenerator) -> Bunny:
	var bunny := Bunny.new()
	bunny.node = Node3D.new()
	bunny.node.set_script(load("res://game/world/still.gd"))
	house.add_child(bunny.node)
	bunny.node.show_model(_model)
	bunny.at = at
	bunny.phase = luck.randf() * TAU
	bunny.facing = luck.randf() * TAU
	bunny.node.global_position = at
	bunny.node.scale = Vector3.ONE * luck.randf_range(0.95, 1.25)
	return bunny


## Çevresinde mobilya, duvar ve ağır eşya olmayan yer.
func _is_free(at: Vector3, wide: float) -> bool:
	var query := PhysicsShapeQueryParameters3D.new()
	var ball := SphereShape3D.new()
	ball.radius = wide
	query.shape = ball
	query.transform.origin = at + Vector3.UP * (wide + 0.05)
	query.collision_mask = Layers.HOUSE | Layers.FURNITURE | Layers.ITEM
	query.exclude = [house.robot.base.get_rid()]
	return house.get_world_3d().direct_space_state.intersect_shape(query, 1).is_empty()


func _physics_process(delta: float) -> void:
	if is_done:
		return
	var robot := house.robot
	var there := robot.base.global_position
	for bunny: Bunny in _bunnies.duplicate():
		var away := bunny.at - there
		away.y = 0.0
		var far := away.length()
		bunny.phase += delta
		var fleeing := robot.is_on and far < SCARED
		if fleeing:
			if robot.is_ridden and far < SUCK:
				_suck(bunny)
				continue
			_flee(bunny, away / maxf(far, 0.001), (HOP_SPEED if robot.is_ridden else DASH) * delta)
		var hop := absf(sin(bunny.phase * 9.0)) * 0.055 if fleeing else absf(sin(bunny.phase * 2.2)) * 0.008
		bunny.node.global_position = bunny.at + Vector3.UP * hop
		bunny.node.rotation.y = lerp_angle(bunny.node.rotation.y, bunny.facing, minf(1.0, delta * 9.0))


## Robotun tersine zıplar; önü kapalıysa yana sapar.
func _flee(bunny: Bunny, way: Vector3, step: float) -> void:
	for turn: float in [0.0, 0.7, -0.7, 1.4, -1.4]:
		var there := way.rotated(Vector3.UP, turn)
		var next := bunny.at + there * step
		# Robotun sığmadığı aralığa kaçmaz; yoksa hiç yakalanmazdı.
		if _is_free(next, 0.21) and house.room_at(next) == &"salon":
			bunny.at = next
			bunny.facing = atan2(there.x, there.z)
			return


func _suck(bunny: Bunny) -> void:
	_bunnies.erase(bunny)
	var at := bunny.at + Vector3.UP * 0.06
	Sfx.play(&"toz_tavsani", at, 0.0, 1.0 + 0.04 * count)
	Effects.burst(house, at, &"nokta", {
		count = 10, seconds = 0.7, size = 0.05, speed = 0.6, spread = 80.0, gravity = -0.2, damping = 1.5, color = Color(0.86, 0.82, 0.90, 0.7)})
	Effects.words(house, at + Vector3.UP * 0.18, "%d/%d" % [count + 1, goal], Arcade.GREAT, 0.09)
	var pull := bunny.node.create_tween().set_parallel()
	pull.tween_property(bunny.node, "global_position", house.robot.base.global_position + Vector3.UP * 0.05, 0.16)
	pull.tween_property(bunny.node, "scale", Vector3.ONE * 0.05, 0.16)
	pull.chain().tween_callback(bunny.node.queue_free)
	add()


func hint() -> String:
	return key("_HINT2") if house.robot.is_on and not house.robot.is_ridden else super()


func end() -> void:
	for bunny in _bunnies:
		bunny.node.queue_free()
	_bunnies.clear()


func focus() -> Vector3:
	return house.robot.base.global_position + Vector3.UP * 0.12


## Önce robota binilir, sonra tavşanların peşine düşülür.
func where() -> Array[Vector3]:
	if not house.robot.is_ridden:
		return [focus()]
	var found: Array[Vector3] = []
	for bunny in _bunnies:
		found.append(bunny.at + Vector3.UP * 0.08)
	return found
