extends Mission
## Sabun Pisti (mini oyun): sabunlu zeminde hiçbir tuşa basmadan kay.

const AREA := Rect2(6.15, -4.02, 4.45, 1.35)
const FOOTING := 0.035

var _wet: MeshInstance3D
var _slide := 0.0
var _best := 0.0
var _last := Vector3.ZERO
var _foam: Foam
var _mat: Fixture


func begin() -> void:
	# Banyo paspası kaymayı keser; oyun boyunca ortadan kalkar.
	_mat = house.fixture(&"banyo", "BanyoPaspasi")
	_mat.hide()
	_mat.collision_layer = 0
	goal = 2
	ticks = false
	_wet = MeshInstance3D.new()
	var sheet := PlaneMesh.new()
	sheet.size = AREA.size
	var paint := ShaderMaterial.new()
	paint.shader = load("res://game/world/water.gdshader")
	paint.set_shader_parameter("tint", Color(0.78, 0.92, 0.97, 0.45))
	paint.set_shader_parameter("waves", 0.7)
	sheet.material = paint
	_wet.mesh = sheet
	_wet.position = Vector3(AREA.get_center().x, 0.006, AREA.get_center().y)
	_wet.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	house.add_child(_wet)
	_foam = Foam.make(house, Vector3(AREA.size.x * 0.46, 0.02, AREA.size.y * 0.42), 90)
	_foam.position = _wet.position
	_foam.amount = 0.45
	every(1.0 / 60.0, _watch)


func is_on_wet() -> bool:
	return cat.is_on_floor() and cat.global_position.y < 0.08 and AREA.has_point(Vector2(cat.global_position.x, cat.global_position.z))


func _watch() -> void:
	var wet := is_on_wet()
	cat.footing = FOOTING if wet else 1.0
	var pressed := Input.get_vector("move_left", "move_right", "move_forward", "move_back").length() > 0.2
	if wet and not pressed and cat.ground_speed() > 0.35:
		_slide += Vector2(cat.global_position.x - _last.x, cat.global_position.z - _last.z).length()
		if _slide > _best:
			_best = _slide
			set_count(int(_best))
	elif not wet or pressed:
		_slide = 0.0
	_last = cat.global_position


func score() -> String:
	return "%.1f/%d m" % [_best, goal]


func record() -> float:
	return _best


func end() -> void:
	cat.footing = 1.0
	_mat.show()
	_mat.collision_layer = Layers.HOUSE
	_wet.queue_free()
	_foam.queue_free()


func focus() -> Vector3:
	return cat.global_position + Vector3.UP * 0.1


func where() -> Array[Vector3]:
	return [] if is_on_wet() else [_wet.position + Vector3.UP * 0.05]
