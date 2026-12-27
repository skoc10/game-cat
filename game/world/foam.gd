class_name Foam
extends MultiMeshInstance3D
## Köpük yığını: birbirine yapışık yüzlerce kabarcık. amount arttıkça kabarır.

var amount := 0.0:
	set(value):
		amount = value
		_arrange()

var _places: Array[Vector3] = []
var _sizes: PackedFloat32Array = []


## area: köpüğün yayıldığı yarı ölçüler (x, yükseklik, z).
static func make(parent: Node3D, area: Vector3, count := 260) -> Foam:
	var foam := Foam.new()
	var ball := SphereMesh.new()
	ball.radius = 0.5
	ball.height = 1.0
	ball.radial_segments = 14
	ball.rings = 7
	var paint := StandardMaterial3D.new()
	paint.albedo_color = Color(0.97, 0.985, 1.0)
	paint.roughness = 0.35
	paint.rim_enabled = true
	paint.rim = 0.5
	paint.subsurf_scatter_enabled = true
	paint.subsurf_scatter_strength = 0.35
	ball.material = RoomLight.adapt(paint)
	foam.multimesh = MultiMesh.new()
	foam.multimesh.transform_format = MultiMesh.TRANSFORM_3D
	foam.multimesh.mesh = ball
	foam.multimesh.instance_count = count
	var rng := RandomNumberGenerator.new()
	rng.seed = 5
	for i in count:
		var way := rng.randf() * TAU
		var out := sqrt(rng.randf())
		var tall := (1.0 - out * out) * (0.55 + 0.45 * rng.randf())
		foam._places.append(Vector3(cos(way) * out * area.x, tall * area.y, sin(way) * out * area.z))
		foam._sizes.append(rng.randf_range(0.045, 0.115))
	parent.add_child(foam)
	foam._arrange()
	return foam


func _arrange() -> void:
	visible = amount > 0.01
	for i in _places.size():
		var share := clampf(amount * 1.6 - 0.6 * i / _places.size(), 0.0, 1.0)
		var size := _sizes[i] * share
		multimesh.set_instance_transform(i, Transform3D(Basis.from_scale(Vector3.ONE * maxf(size, 0.0001)), _places[i] * Vector3(0.4 + 0.6 * share, share, 0.4 + 0.6 * share)))


## Yavaşça bu miktara gelir.
func grow_to(value: float, seconds := 0.8) -> void:
	create_tween().tween_property(self, "amount", value, seconds).set_trans(Tween.TRANS_SINE)
