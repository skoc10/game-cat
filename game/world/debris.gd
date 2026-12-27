class_name Debris
## Kırık parçaları saçar ve sayılarını sınırda tutar; en eskiler küçülerek kaybolur.

const LIMIT := 130
const DUST := Color(0.93, 0.90, 0.85)
const PUFF := preload("res://game/world/puff.tscn")

static var _alive: Array[RigidBody3D] = []


## Kırılan eşyanın yerine parçalarını koyar. velocity çarpmadan önceki hız, normal çarptığı yüzeyin yönü.
static func scatter(item: Item, pieces: PackedScene, velocity: Vector3, normal: Vector3) -> void:
	var parent := item.get_parent()
	var place := item.global_transform
	if parent is Node3D:
		place = parent.global_transform.affine_inverse() * place
	var group: Node3D = pieces.instantiate()
	group.transform = place
	Tint.apply(group, item.tint)

	var along := velocity.slide(normal) * 0.7
	var strength := clampf(velocity.length() / 4.0, 0.4, 1.3)
	var middle := item.box.get_center()
	for piece: RigidBody3D in group.get_children():
		var away := (item.global_basis * (piece.position - middle)).slide(normal).normalized()
		piece.linear_velocity = along + (away * randf_range(0.3, 1.5) + normal * randf_range(0.3, 1.6)) * strength
		piece.angular_velocity = Vector3(randf_range(-9, 9), randf_range(-9, 9), randf_range(-9, 9)) * strength
		_alive.append(piece)
	parent.add_child(group)

	var puff: GPUParticles3D = PUFF.instantiate()
	parent.add_child(puff)
	puff.global_position = item.center()
	puff.reset_physics_interpolation()
	var dust: StandardMaterial3D = (puff.draw_pass_1 as QuadMesh).material
	dust.albedo_color = Color(DUST * Effects.air, 0.35)
	puff.material_override = RoomLight.adapt(dust)
	puff.emitting = true
	puff.finished.connect(puff.queue_free)
	_trim()


static func count() -> int:
	_alive.assign(_alive.filter(is_instance_valid))
	return _alive.size()


static func clear() -> void:
	for piece in _alive:
		if is_instance_valid(piece):
			piece.queue_free()
	_alive.clear()


static func _trim() -> void:
	for i in count() - LIMIT:
		var piece: RigidBody3D = _alive.pop_front()
		var tween := piece.create_tween()
		tween.tween_property(piece.get_child(0), "scale", Vector3.ONE * 0.01, 0.5)
		tween.tween_callback(piece.queue_free)
