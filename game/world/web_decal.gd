class_name WebDecal
extends MeshInstance3D
## Tarayıcı sürümünde yüzeye yansıyan resim. Oradaki çizim motoru Decal düğümünü çizmez; aynı resmi, düğümün altına
## konan bu kutu çizer (web_decal.gdshader).


## Decal'ın eşini altına koyar. Mac sürümünde hiçbir şey yapmaz.
static func back_up(decal: Decal) -> void:
	if not RoomLight.is_needed():
		return
	var made := WebDecal.new()
	made.name = "Web"
	var box := BoxMesh.new()
	box.size = decal.size
	made.mesh = box
	var paint := ShaderMaterial.new()
	paint.shader = preload("res://game/world/web_decal.gdshader")
	paint.set_shader_parameter(&"picture", decal.texture_albedo)
	paint.set_shader_parameter(&"color", decal.modulate)
	paint.set_shader_parameter(&"size", decal.size)
	if decal.texture_emission:
		paint.set_shader_parameter(&"glow_picture", decal.texture_emission)
		paint.set_shader_parameter(&"glow", decal.emission_energy)
	made.material_override = paint
	made.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	made.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	made.set_notify_transform(true)
	decal.add_child(made)


## İz, altındaki duvar ve zemin gibi yalnızca bulunduğu odanın ışığını alır.
func _notification(what: int) -> void:
	if what != NOTIFICATION_TRANSFORM_CHANGED:
		return
	var at := Vector2(global_position.x, global_position.z)
	for room: StringName in House.AREAS:
		if (House.AREAS[room] as Rect2).has_point(at):
			layers = 1 << (Daylight.SHELL_LAYER + House.NAMES.find(room))


## Silinirken Decal ile birlikte solar.
static func fade(decal: Decal, tween: Tween, seconds: float) -> void:
	var made: WebDecal = decal.get_node_or_null(^"Web")
	if made:
		tween.parallel().tween_property(made.material_override, "shader_parameter/shown", 0.0, seconds)
