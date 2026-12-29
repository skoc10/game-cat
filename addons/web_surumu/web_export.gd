@tool
extends EditorExportPlugin
## Yalnızca tarayıcı sürümünde: modellerin düz renkli yüzeyleri tek yüzeyde birleşir (çizim çağrısı üçte bire iner)
## ve bütün yüzeyler seken ışığı kayıttan okuyan gölgelendiricilere geçer. Mac sürümüne dokunmaz.

const SURFACES := "res://game/world/surfaces/"
const SURFACE_SHADER := "res://game/world/web_surface.gdshader"
const PAINT := "res://game/world/web_paint.tres"
const CAT := "res://assets/cat/govde.glb"
## Bunlardan biri değişince modeller yeniden hazırlanır; yoksa motor önceki dışa aktarmanın sonucunu kullanır.
const USED: Array[String] = ["res://addons/web_surumu/web_export.gd", "res://game/world/room_light.gd", "res://game/world/room_light.gdshaderinc",
	SURFACE_SHADER, PAINT, "res://game/world/web_paint.gdshader", "res://game/world/web_glass.gdshader", "res://game/world/web_body.gdshaderinc"]
## Birleşmiş yüzeyde uzaktan görünüş için en çok bu kadar sade biçim tutulur.
const LEVELS := 5
## Evdeki malzemelerin metal payları (web_paint.gdshader).
const METAL: Array[float] = [0.0, 0.75, 0.9, 1.0]


func _get_name() -> String:
	return "web_surumu"


func _begin_customize_scenes(_platform: EditorExportPlatform, features: PackedStringArray) -> bool:
	return features.has("web")


func _begin_customize_resources(_platform: EditorExportPlatform, features: PackedStringArray) -> bool:
	return features.has("web")


func _get_customization_configuration_hash() -> int:
	return hash(USED.map(FileAccess.get_md5))


## Duvar kâğıdı, parke, fayans: dokulu malzemeler; bir de pencere camı.
func _customize_resource(resource: Resource, path: String) -> Resource:
	var paint := resource as StandardMaterial3D
	if paint == null or not path.begins_with(SURFACES):
		return null
	if paint.transparency != BaseMaterial3D.TRANSPARENCY_DISABLED:
		var pane := RoomLight.twin(paint) as ShaderMaterial
		pane.set_shader_parameter(&"windows", 0.0)
		return pane
	var made := ShaderMaterial.new()
	made.resource_name = paint.resource_name
	made.shader = load(SURFACE_SHADER)
	made.set_shader_parameter(&"albedo", paint.albedo_color)
	made.set_shader_parameter(&"albedo_texture", paint.albedo_texture)
	made.set_shader_parameter(&"normal_texture", paint.normal_texture)
	made.set_shader_parameter(&"roughness", paint.roughness)
	made.set_shader_parameter(&"uv_scale", Vector2(paint.uv1_scale.x, paint.uv1_scale.y))
	made.set_shader_parameter(&"uv_offset", Vector2(paint.uv1_offset.x, paint.uv1_offset.y))
	made.set_shader_parameter(&"lawn", paint.uv1_triplanar)
	return made


func _customize_scene(scene: Node, path: String) -> Node:
	if path == CAT:
		for part_name: String in ["fur", "eyes"]:
			var part: MeshInstance3D = scene.find_child(part_name, true, false)
			part.mesh = _with_lay(part.mesh)
		return scene
	# Mina'nın düşürdüğü toka, bedenlerin yanında dursa da bir eşyadır.
	if not (path.begins_with("res://assets/props/") or path.begins_with("res://assets/house/") or path == "res://assets/nine/toka.glb") or not path.ends_with(".glb"):
		return null
	var changed := false
	var parts := scene.find_children("*", "MeshInstance3D", true, false)
	if scene is MeshInstance3D:
		parts.append(scene)
	for part: MeshInstance3D in parts:
		var made := _merged(part.mesh as ArrayMesh)
		if made:
			part.mesh = made
			changed = true
	return scene if changed else null


static func is_plain(material: Material) -> bool:
	var paint := material as StandardMaterial3D
	return paint != null and paint.resource_path.get_extension() != "tres" and paint.transparency == BaseMaterial3D.TRANSPARENCY_DISABLED \
			and paint.albedo_texture == null and not paint.normal_enabled and not paint.emission_enabled and not paint.vertex_color_use_as_albedo


func _merged(mesh: ArrayMesh) -> ArrayMesh:
	if mesh == null or mesh.get_blend_shape_count() > 0:
		return null
	var plain: Array[int] = []
	for i in mesh.get_surface_count():
		if is_plain(mesh.surface_get_material(i)) and mesh.surface_get_primitive_type(i) == Mesh.PRIMITIVE_TRIANGLES and not mesh.surface_get_format(i) & Mesh.ARRAY_FORMAT_BONES:
			plain.append(i)
	if plain.is_empty():
		return _all_clear(mesh)
	var points: PackedVector3Array = []
	var normals: PackedVector3Array = []
	var tangents: PackedFloat32Array = []
	var colors: PackedColorArray = []
	## Yüzey başına: [kenar boyu, üçgenler], ince olandan sadeye.
	var forms: Array[Array] = []
	var lengths: Array[float] = []
	for i in plain:
		var arrays := mesh.surface_get_arrays(i)
		var paint: StandardMaterial3D = mesh.surface_get_material(i)
		var first := points.size()
		var count: int = arrays[Mesh.ARRAY_VERTEX].size()
		points.append_array(arrays[Mesh.ARRAY_VERTEX])
		normals.append_array(arrays[Mesh.ARRAY_NORMAL])
		tangents.append_array(arrays[Mesh.ARRAY_TANGENT])
		var color: PackedColorArray = []
		color.resize(count)
		color.fill(Color(paint.albedo_color, _kind(paint) / 255.0))
		colors.append_array(color)
		var index: PackedInt32Array = arrays[Mesh.ARRAY_INDEX] if arrays[Mesh.ARRAY_INDEX] else PackedInt32Array(range(count))
		var levels := [[0.0, _shifted(index, first)]]
		for level: Dictionary in RenderingServer.mesh_get_surface(mesh.get_rid(), i).get("lods", []):
			levels.append([level.edge_length, _shifted(_indices(level.index_data, count), first)])
			lengths.append(level.edge_length)
		forms.append(levels)
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = points
	arrays[Mesh.ARRAY_NORMAL] = normals
	arrays[Mesh.ARRAY_COLOR] = colors
	arrays[Mesh.ARRAY_TANGENT] = tangents
	arrays[Mesh.ARRAY_INDEX] = _joined(forms, 0.0)
	var made := ArrayMesh.new()
	made.resource_name = mesh.resource_name
	made.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays, [], _levels(forms, lengths), Mesh.ARRAY_FLAG_COMPRESS_ATTRIBUTES)
	made.surface_set_material(0, load(PAINT))
	for i in mesh.get_surface_count():
		if plain.has(i):
			continue
		made.add_surface_from_arrays(mesh.surface_get_primitive_type(i), mesh.surface_get_arrays(i), [], _lods(mesh, i))
		made.surface_set_material(made.get_surface_count() - 1, _twin(mesh.surface_get_material(i)))
	return made


## Düz renkli yüzeyi olmayan model (su, tek parça cam): yalnızca malzemeleri değişir.
func _all_clear(mesh: ArrayMesh) -> ArrayMesh:
	var changed := false
	for i in mesh.get_surface_count():
		var old := mesh.surface_get_material(i)
		var made := _twin(old)
		if made != old:
			mesh.surface_set_material(i, made)
			changed = true
	return mesh if changed else null


## Parlayan ve saydam yüzeyler birleşmez; her biri tarayıcıdaki eşine geçer. Pencere camı ortak dosyasında geçer.
static func _twin(material: Material) -> Material:
	var paint := material as StandardMaterial3D
	if paint == null or paint.resource_path.get_extension() == "tres" or paint.albedo_texture or paint.normal_enabled:
		return material
	return RoomLight.twin(paint)


## Tarayıcıdaki motor iskeletli modellerin teğetini göndermez: teğet CUSTOM3 kanalına da yazılır (lay.gdshaderinc).
func _with_lay(mesh: ArrayMesh) -> ArrayMesh:
	var made := ArrayMesh.new()
	made.resource_name = mesh.resource_name
	made.blend_shape_mode = mesh.blend_shape_mode
	for i in mesh.get_blend_shape_count():
		made.add_blend_shape(mesh.get_blend_shape_name(i))
	var kept := Mesh.ARRAY_FORMAT_CUSTOM_MASK << Mesh.ARRAY_FORMAT_CUSTOM0_SHIFT | Mesh.ARRAY_FORMAT_CUSTOM_MASK << Mesh.ARRAY_FORMAT_CUSTOM1_SHIFT \
			| Mesh.ARRAY_FORMAT_CUSTOM_MASK << Mesh.ARRAY_FORMAT_CUSTOM2_SHIFT
	for i in mesh.get_surface_count():
		var arrays := mesh.surface_get_arrays(i)
		arrays[Mesh.ARRAY_CUSTOM3] = arrays[Mesh.ARRAY_TANGENT]
		made.add_surface_from_arrays(mesh.surface_get_primitive_type(i), arrays, mesh.surface_get_blend_shape_arrays(i), _lods(mesh, i),
				mesh.surface_get_format(i) & kept | Mesh.ARRAY_CUSTOM_RGBA_FLOAT << Mesh.ARRAY_FORMAT_CUSTOM3_SHIFT)
		made.surface_set_material(i, mesh.surface_get_material(i))
	return made


static func _lods(mesh: ArrayMesh, surface: int) -> Dictionary:
	var found := {}
	for level: Dictionary in RenderingServer.mesh_get_surface(mesh.get_rid(), surface).get("lods", []):
		found[level.edge_length] = _indices(level.index_data, mesh.surface_get_array_len(surface))
	return found


## Malzemenin pürüzü, metal payı ve rengin eşyadan gelip gelmediği (Tint) tek baytta.
static func _kind(paint: StandardMaterial3D) -> int:
	var metal := 0
	for i in METAL.size():
		if absf(METAL[i] - paint.metallic) < absf(METAL[metal] - paint.metallic):
			metal = i
	return roundi(paint.roughness * 31.0) | metal << 5 | (128 if paint.resource_name.begins_with(Tint.MATERIAL_NAME) else 0)


## Uzaktan görünüşler: her kademede her yüzeyin o kenar boyuna uyan en sade biçimi.
func _levels(forms: Array[Array], lengths: Array[float]) -> Dictionary:
	var found := {}
	if lengths.is_empty():
		return found
	lengths.sort()
	var low := maxf(lengths[0], 0.0001)
	var high := maxf(lengths[-1], low)
	for i in LEVELS:
		var length := low * pow(high / low, float(i) / (LEVELS - 1))
		var index := _joined(forms, length * 1.0001)
		if index.size() >= 3:
			found[length] = index
	return found


static func _joined(forms: Array[Array], length: float) -> PackedInt32Array:
	var all: PackedInt32Array = []
	for levels: Array in forms:
		var best: PackedInt32Array = levels[0][1]
		for level: Array in levels:
			if level[0] <= length:
				best = level[1]
		all.append_array(best)
	return all


static func _indices(data: PackedByteArray, vertices: int) -> PackedInt32Array:
	if vertices > 65536:
		return data.to_int32_array()
	var made: PackedInt32Array = []
	made.resize(data.size() / 2)
	for i in made.size():
		made[i] = data.decode_u16(i * 2)
	return made


static func _shifted(index: PackedInt32Array, by: int) -> PackedInt32Array:
	if by == 0:
		return index
	var made := index.duplicate()
	for i in made.size():
		made[i] += by
	return made
