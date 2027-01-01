extends Mission
## Işık Avı (mini oyun): duvarda, yerde ve yatakta gezen ışık lekesine pati at.

## Lekeyi yansıtan nokta, tavandaki lambadan bu kadar aşağıdadır.
const BELOW := 0.95
const NEAR := 0.24
## Leke bu kadar yakındaysa pati onadır (metre).
const CHASE := 1.0

var _light: Decal
var _lamp: Vector3
var _way := Vector3.DOWN
var _to := Vector3.DOWN
var _rest := 1.0
var _pace := 0.36
var _time := 0.0


func begin() -> void:
	goal = 8
	_lamp = house.rooms[&"yatak"].get_node("Decor/Lamp").global_position + Vector3.DOWN * BELOW
	_light = Decal.new()
	_light.size = Vector3(0.36, 0.20, 0.36)
	# Kenarı turuncu bir halka: açık renk kilimde de, koyu ahşapta da seçilir.
	_light.texture_albedo = _disc([Color(1.0, 0.92, 0.55), Color(1.0, 0.78, 0.22), Color(0.88, 0.38, 0.04), Color(0.88, 0.38, 0.04, 0.0)])
	# Çıkartmanın ışıması saydamlığa bakmaz, bu yüzden dışı siyahtır.
	_light.texture_emission = _disc([Color(1.0, 0.90, 0.52), Color(1.0, 0.72, 0.18), Color(0.42, 0.13, 0.0), Color.BLACK])
	_light.emission_energy = 1.5
	_light.cull_mask = ~Cat.BODY_LAYER
	_light.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	house.add_child(_light)
	WebDecal.back_up(_light)
	var glow := OmniLight3D.new()
	glow.position = Vector3.UP * 0.16
	glow.light_color = Color(1.0, 0.78, 0.36)
	glow.light_energy = 0.5
	glow.omni_range = 0.8
	_light.add_child(glow)
	# Yatağın üstündeyken yerden de görülsün diye pırıltı saçar.
	Effects.stream(_light, _light.global_position, &"parilti", {
		count = 12, seconds = 1.1, size = 0.040, speed = 0.45, spread = 30.0, gravity = -0.10, color = Color(1.0, 0.84, 0.42), bright = true, box = Vector3(0.12, 0.0, 0.12)})
	_way = _pick(Vector3.ZERO)
	_to = _pick(_way)
	cat.paws.struck.connect(func(_body: CollisionObject3D, at: Vector3, _normal: Vector3) -> void: _try(at))
	cat.paws.swatted.connect(func(_body: RigidBody3D) -> void: _try(cat.reach.point))


## Ortadan kenara doğru bu renklere geçen daire.
func _disc(colors: Array[Color]) -> GradientTexture2D:
	var fade := Gradient.new()
	fade.offsets = PackedFloat32Array([0.0, 0.62, 0.86, 0.98])
	fade.colors = PackedColorArray(colors)
	var disc := GradientTexture2D.new()
	disc.gradient = fade
	disc.width = 128
	disc.height = 128
	disc.fill = GradientTexture2D.FILL_RADIAL
	disc.fill_from = Vector2(0.5, 0.5)
	disc.fill_to = Vector2(1.0, 0.5)
	return disc


## Yatak odasında kedinin yetişebileceği bir yere bakan rastgele yön.
func _pick(far_from: Vector3) -> Vector3:
	for i in 20:
		var turn := randf() * TAU
		var down := deg_to_rad(randf_range(32.0, 76.0))
		var way := Vector3(cos(turn) * cos(down), -sin(down), sin(turn) * cos(down))
		var hit := _hit(way)
		if hit and hit.position.y < 0.95 and house.room_at(hit.position) == &"yatak" and (far_from == Vector3.ZERO or way.angle_to(far_from) > 0.45):
			return way
	return Vector3(0.3, -1.0, 0.2).normalized()


func _hit(way: Vector3) -> Dictionary:
	return cat.get_world_3d().direct_space_state.intersect_ray(
			PhysicsRayQueryParameters3D.create(_lamp, _lamp + way * 6.0, Layers.HOUSE | Layers.FURNITURE | Layers.ITEM))


func _physics_process(delta: float) -> void:
	_time += delta
	if _rest > 0.0:
		_rest -= delta
	else:
		var left := _way.angle_to(_to)
		if left < 0.01:
			_to = _pick(_way)
			_rest = randf_range(0.7, 1.5)
		else:
			_way = _way.slerp(_to, minf(1.0, _pace * delta / left)).normalized()
	var hit := _hit(_way)
	if hit:
		var normal: Vector3 = hit.normal
		var side := normal.cross(Vector3.RIGHT if absf(normal.x) < 0.8 else Vector3.BACK).normalized()
		_light.global_transform = Transform3D(Basis(side, normal, side.cross(normal)), hit.position)


func light_position() -> Vector3:
	return _light.global_position


func _try(at: Vector3) -> void:
	if is_done or at.distance_to(_light.global_position) > NEAR:
		return
	Effects.burst(house, _light.global_position + _light.global_basis.y * 0.03, &"parilti", {
		count = 14, seconds = 0.6, size = 0.05, speed = 0.9, spread = 85.0, gravity = 1.0, color = Color(1.0, 0.92, 0.6), bright = true})
	Sfx.play(&"dugme", at, -4.0, 1.0 + 0.05 * count)
	_way = _pick(_way)
	_to = _pick(_way)
	_rest = 0.6
	_pace *= 1.07
	add()


func has_paws() -> bool:
	return is_instance_valid(_light) and _light.global_position.distance_to(cat.eye_position()) < CHASE


func record() -> float:
	return maxf(1.0, 1000.0 - _time)


func end() -> void:
	_light.queue_free()


func focus() -> Vector3:
	return _light.global_position
