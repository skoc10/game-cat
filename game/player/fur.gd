class_name Fur
## Düz bir modeli tüylü yapar: aynı modeli üst üste katmanlar halinde tek seferde çizer.

const SHADER := preload("res://game/player/fur.gdshader")
const LAYERS := 18


## Modelin yerine tüylü kopyasını koyar ve kopyayı döndürür. colors: gölgelendiricinin renk ayarları.
static func grow(skin: MeshInstance3D, colors := {}) -> MultiMeshInstance3D:
	var material := ShaderMaterial.new()
	material.shader = SHADER
	material.set_shader_parameter("layers", float(LAYERS))
	for key: String in colors:
		material.set_shader_parameter(key, colors[key])

	var layers := MultiMesh.new()
	layers.transform_format = MultiMesh.TRANSFORM_3D
	layers.mesh = skin.mesh
	layers.instance_count = LAYERS + 1
	for i in layers.instance_count:
		layers.set_instance_transform(i, Transform3D.IDENTITY)

	var fur := MultiMeshInstance3D.new()
	fur.multimesh = layers
	fur.material_override = material
	fur.transform = skin.transform
	fur.extra_cull_margin = 0.05
	skin.get_parent().add_child(fur)
	skin.queue_free()
	return fur
