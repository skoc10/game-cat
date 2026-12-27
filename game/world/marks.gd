class_name Marks
## Evde kalan izler: tırnak çizikleri, reçelli pati izleri, su ve reçel birikintileri.
##
## Her iz, yüzeye yansıyan küçük bir resimdir (Decal). Sayıları sınırlıdır; en eskiler silinir.

const LIMITS := {&"tirnak": 26, &"pati_izi": 44, &"leke": 10}

static var _alive := {}


## up, resmin yukarısının baktığı yön. thick, izin yüzeyin içine ne kadar uzandığı.
static func stamp(picture: StringName, parent: Node, at: Vector3, normal: Vector3, up: Vector3, size: float, color := Color.WHITE, thick := 0.05) -> Decal:
	var decal := Decal.new()
	decal.texture_albedo = load("res://assets/textures/%s.png" % picture)
	decal.size = Vector3(size, thick, size)
	decal.modulate = color
	decal.upper_fade = 0.02
	decal.lower_fade = 0.02
	decal.normal_fade = 0.4
	decal.cull_mask = ~(Cat.PAWS_LAYER | Cat.BODY_LAYER)
	parent.add_child(decal)
	WebDecal.back_up(decal)
	var y := normal.normalized()
	var z := -up.slide(y)
	z = z.normalized() if z.length() > 0.01 else y.cross(Vector3.RIGHT).normalized()
	decal.global_transform = Transform3D(Basis(y.cross(z), y, z), at)
	decal.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	var kept: Array = _alive.get_or_add(picture, [])
	kept.assign(kept.filter(is_instance_valid))
	kept.append(decal)
	if kept.size() > LIMITS.get(picture, 20):
		_fade(kept.pop_front())
	return decal


static func _fade(decal: Decal) -> void:
	var tween := decal.create_tween()
	tween.tween_property(decal, "albedo_mix", 0.0, 0.6)
	WebDecal.fade(decal, tween, 0.6)
	tween.tween_callback(decal.queue_free)


static func count(picture: StringName) -> int:
	var kept: Array = _alive.get_or_add(picture, [])
	return kept.filter(is_instance_valid).size()


static func clear() -> void:
	for picture: StringName in _alive:
		for decal: Variant in _alive[picture]:
			if is_instance_valid(decal):
				decal.queue_free()
	_alive.clear()
