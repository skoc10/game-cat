class_name Thread3D
extends MeshInstance3D
## Yerde uzayan ip ya da kâğıt şerit: bir şeyin geçtiği yolu çizer.

## İpin kalınlığı; şeritte eni.
var width := 0.007
## Şerit yere yatar, ip yuvarlaktır.
var flat := false
var color := Color(0.80, 0.30, 0.26)
## Noktalar arası en az yol (metre).
var step := 0.045
var height := 0.006

var length := 0.0

var _points := PackedVector3Array()
var _drawn := ImmediateMesh.new()
var _paint: Material


func _ready() -> void:
	mesh = _drawn
	var paint := StandardMaterial3D.new()
	paint.albedo_color = color
	paint.roughness = 0.95
	paint.cull_mode = BaseMaterial3D.CULL_DISABLED
	_paint = RoomLight.adapt(paint)
	physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF


## Ucu verilen yere götürür. Altındaki yüzeye oturur.
func reach_to(at: Vector3) -> void:
	var ground := at
	var query := PhysicsRayQueryParameters3D.create(at + Vector3.UP * 0.05, at + Vector3.DOWN * 3.0, Layers.HOUSE | Layers.FURNITURE)
	var hit := get_world_3d().direct_space_state.intersect_ray(query)
	if hit:
		ground = hit.position
	ground.y += height + 0.0004 * (_points.size() % 5)
	if _points.is_empty():
		_points.append(ground)
		return
	var gone := _points[-1].distance_to(ground)
	if gone < step:
		return
	length += Vector2(ground.x - _points[-1].x, ground.z - _points[-1].z).length()
	_points.append(ground)
	if _points.size() > 900:
		_points.remove_at(0)
	_draw()


func point_count() -> int:
	return _points.size()


func _draw() -> void:
	_drawn.clear_surfaces()
	if _points.size() < 2:
		return
	_drawn.surface_begin(Mesh.PRIMITIVE_TRIANGLES, _paint)
	var sides := 1 if flat else 4
	var last: Array[PackedVector3Array] = []
	for i in _points.size():
		var ahead := (_points[mini(i + 1, _points.size() - 1)] - _points[maxi(i - 1, 0)]).normalized()
		var across := ahead.cross(Vector3.UP)
		across = across.normalized() if across.length() > 0.01 else Vector3.RIGHT
		var ring := PackedVector3Array()
		if flat:
			ring = PackedVector3Array([_points[i] - across * width / 2.0, _points[i] + across * width / 2.0])
		else:
			var up := across.cross(ahead)
			for k in sides + 1:
				var a := TAU * k / sides + PI / 4.0
				ring.append(_points[i] + (across * cos(a) + up * sin(a)) * width / 2.0)
		if last:
			for k in sides:
				_quad(last[0][k], last[0][k + 1], ring[k + 1], ring[k], _points[i])
		last = [ring]
	_drawn.surface_end()


func _quad(a: Vector3, b: Vector3, c: Vector3, d: Vector3, middle: Vector3) -> void:
	var normal := Vector3.UP if flat else ((a + b) / 2.0 - middle).normalized()
	for corner: Vector3 in [a, b, c, a, c, d]:
		_drawn.surface_set_normal(normal)
		_drawn.surface_add_vertex(corner)
