class_name Tap
extends Node3D
## Musluk ve haznesi: pati atılınca açılır, su akar ve hazne dolar. Kapanınca su yavaşça iner.
##
## Suyun içine düşen ördek, şampuan ve anahtar yüzer.

signal turned(on: bool)

const SEGMENTS := 40

## Haznenin içi: yükseklik -> (x yarıçapı, z yarıçapı). Yuvarlatılmış dikdörtgendir.
var profile: Array[Vector3] = []
var power := 3.0
var fill_seconds := 14.0
var drain_seconds := 22.0
var foamy := false

var is_on := false
## 0 boş, 1 dolu.
var level := 0.0

var _spout: Vector3
var _water: MeshInstance3D
var _jet: MeshInstance3D
var _handle: Fixture
var _pool: Area3D
var _sound := AudioStreamPlayer3D.new()
var _mist: CPUParticles3D
var _drawn := -1.0


## place, haznenin sahibi olan küvet ya da lavabo. handle musluğun kapladığı kutu, spout suyun aktığı uç (hepsi yerel).
func fit(owner_fixture: Node3D, handle: AABB, spout: Vector3) -> void:
	global_transform = owner_fixture.global_transform
	_spout = spout
	_handle = Fixture.new()
	_handle.collision_layer = Layers.HOUSE
	_handle.collision_mask = 0
	_handle.stuff = &"metal"
	_handle.set_meta(&"stuff", &"metal")
	var shape := CollisionShape3D.new()
	shape.shape = BoxShape3D.new()
	(shape.shape as BoxShape3D).size = handle.size
	shape.position = handle.get_center()
	_handle.add_child(shape)
	add_child(_handle)
	_handle.swatted.connect(func(_at: Vector3, _normal: Vector3, _direction: Vector3) -> void: turn(not is_on))

	var paint := ShaderMaterial.new()
	paint.shader = load("res://game/world/water.gdshader")
	_water = MeshInstance3D.new()
	_water.mesh = ImmediateMesh.new()
	_water.material_override = paint
	_water.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(_water)
	_jet = MeshInstance3D.new()
	var column := CylinderMesh.new()
	column.top_radius = 0.0085
	column.bottom_radius = 0.0115
	column.height = 1.0
	column.radial_segments = 10
	column.rings = 1
	_jet.mesh = column
	_jet.material_override = paint
	_jet.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_jet.hide()
	add_child(_jet)

	_pool = Area3D.new()
	_pool.collision_layer = 0
	_pool.collision_mask = Layers.ITEM | Layers.FURNITURE
	var box := CollisionShape3D.new()
	box.shape = BoxShape3D.new()
	var low := profile[0]
	var high := profile[-1]
	(box.shape as BoxShape3D).size = Vector3(high.y * 2.0, high.x - low.x + 0.10, high.z * 2.0)
	box.position.y = (low.x + high.x) / 2.0
	_pool.add_child(box)
	add_child(_pool)

	_sound.stream = Sfx.looped(&"su_ak")
	_sound.bus = &"Oda"
	_sound.volume_db = -4.0
	_sound.position = spout
	add_child(_sound)
	_mist = Effects.stream(self, to_global(spout + Vector3.DOWN * 0.10), &"nokta", {
		count = 14, seconds = 0.45, size = 0.022, speed = 0.55, spread = 80.0, gravity = 4.0, color = Color(0.85, 0.95, 1.0, 0.6)})
	_mist.emitting = false
	_draw()


## Musluğun kolu, dünyada.
func handle_at() -> Vector3:
	return _handle.global_transform * (_handle.get_child(0) as Node3D).position


func turn(on: bool) -> void:
	if is_on == on:
		return
	is_on = on
	Sfx.play(&"metal_vur", to_global(_spout), -14.0, 1.4)
	_sound.playing = on
	_jet.visible = on
	_mist.emitting = on
	turned.emit(on)


## Suyun yerel yüksekliği.
func height() -> float:
	return lerpf(profile[0].x, profile[-1].x, level)


## Verilen dünya noktası haznenin içinde mi? (kenarlarına taşan pay ile)
func holds(at: Vector3, over := 0.16) -> bool:
	var here := to_local(at)
	var rim := profile[-1]
	return absf(here.x) < rim.y and absf(here.z) < rim.z and here.y > profile[0].x - 0.05 and here.y < rim.x + over


## Haznenin ortası, su yüzeyinde (dünya).
func surface() -> Vector3:
	return to_global(Vector3(0.0, height(), 0.0))


func _physics_process(delta: float) -> void:
	level = clampf(level + (delta / fill_seconds if is_on else -delta / drain_seconds), 0.0, 1.0)
	if absf(level - _drawn) > 0.004:
		_draw()
	if _jet.visible:
		var top := _spout.y
		var bottom := maxf(height(), profile[0].x)
		_jet.position = Vector3(_spout.x, (top + bottom) / 2.0, _spout.z)
		_jet.scale = Vector3(1.0, maxf(top - bottom, 0.01), 1.0)
		_mist.position = Vector3(_spout.x, bottom + 0.012, _spout.z)
	if level > 0.02:
		_float(delta)


## Yüzen eşyalar: suyun kaldırma kuvveti ve sürtünmesi.
func _float(delta: float) -> void:
	var top := surface().y
	for body in _pool.get_overlapping_bodies():
		var item := body as Item
		if item == null or item.held or item.freeze:
			continue
		var box := item.world_box()
		var under := clampf((top - box.position.y) / maxf(box.size.y, 0.02), 0.0, 1.0)
		if under <= 0.0:
			continue
		item.sleeping = false
		item.apply_central_force(Vector3.UP * item.mass * 9.8 * 1.75 * under)
		item.linear_velocity *= 1.0 - minf(3.2 * under * delta, 0.5)
		item.angular_velocity *= 1.0 - minf(4.0 * under * delta, 0.5)
		item.linear_velocity += Vector3(sin(Mischief.now * 0.9 + item.mass * 40.0), 0.0, cos(Mischief.now * 0.7 + item.mass * 31.0)) * 0.05 * delta


func _radii(y: float) -> Vector2:
	for i in range(1, profile.size()):
		if y <= profile[i].x:
			var t := inverse_lerp(profile[i - 1].x, profile[i].x, y)
			return Vector2(lerpf(profile[i - 1].y, profile[i].y, t), lerpf(profile[i - 1].z, profile[i].z, t))
	return Vector2(profile[-1].y, profile[-1].z)


func _draw() -> void:
	_drawn = level
	_water.visible = level > 0.005
	var mesh := _water.mesh as ImmediateMesh
	mesh.clear_surfaces()
	if not _water.visible:
		return
	var y := height()
	var size := _radii(y)
	mesh.surface_begin(Mesh.PRIMITIVE_TRIANGLES)
	var last := Vector3.ZERO
	for i in SEGMENTS + 1:
		var a := TAU * i / SEGMENTS
		var c := cos(a)
		var s := sin(a)
		var at := Vector3(signf(c) * pow(absf(c), 2.0 / power) * size.x, y, signf(s) * pow(absf(s), 2.0 / power) * size.y)
		if i > 0:
			for corner: Vector3 in [Vector3(0, y, 0), last, at]:
				mesh.surface_set_normal(Vector3.UP)
				mesh.surface_add_vertex(corner)
		last = at
	mesh.surface_end()
