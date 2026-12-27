class_name Tint
## Aynı modelin farklı renklileri: adı "renkli" ile başlayan malzemeleri istenen renge boyar.

const MATERIAL_NAME := "renkli"

static var _materials := {}


static func apply(root: Node, color: Color) -> void:
	for mesh: MeshInstance3D in root.find_children("*", "MeshInstance3D", true, false):
		if mesh.mesh == null:
			continue
		for i in mesh.mesh.get_surface_count():
			var original := mesh.mesh.surface_get_material(i) as StandardMaterial3D
			if original and original.resource_name.begins_with(MATERIAL_NAME):
				mesh.set_surface_override_material(i, _tinted(original, color))
			elif mesh.mesh.surface_get_material(i) == RoomLight.PAINT:
				mesh.set_surface_override_material(i, _mixed(color))


static func _tinted(original: StandardMaterial3D, color: Color) -> StandardMaterial3D:
	var key := "%s %s" % [original.resource_name, color.to_html()]
	if not _materials.has(key):
		var made: StandardMaterial3D = original.duplicate()
		made.albedo_color = color
		_materials[key] = made
	return _materials[key]


## Tarayıcı sürümünde eşyanın bütün renkleri tek malzemededir; yalnızca "renkli" köşelerin rengi değişir.
static func _mixed(color: Color) -> ShaderMaterial:
	var key := "web " + color.to_html()
	if not _materials.has(key):
		var made: ShaderMaterial = RoomLight.PAINT.duplicate()
		made.set_shader_parameter(&"tint", Color(color, 1.0))
		_materials[key] = made
	return _materials[key]
