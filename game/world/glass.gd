class_name Glass
## Ortası berrak, yalnızca kenarında beliren cam: fanus, oyuncak makinesi.

const SHADER := preload("res://game/world/bowl.gdshader")


## Modeldeki düz saydam boyanın yerine berrak camı koyar. middle ve edge, cama dik ve yandan bakınca örtücülüğüdür.
static func clear(model: Node, paint: StringName, tint: Color, middle: float, edge: float) -> void:
	var glass := ShaderMaterial.new()
	glass.shader = SHADER
	glass.set_shader_parameter(&"tint", tint)
	glass.set_shader_parameter(&"middle", middle)
	glass.set_shader_parameter(&"edge", edge)
	for part: MeshInstance3D in model.find_children("*", "MeshInstance3D", true, false):
		for i in part.mesh.get_surface_count():
			if part.mesh.surface_get_material(i).resource_name == paint:
				part.set_surface_override_material(i, glass)
