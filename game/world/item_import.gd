@tool
extends EditorScenePostImport
## Blender'dan gelen modelleri fizik nesnesine çevirir.
##
## tools/blender/make_items.py modele özel alanlar (kutle, malzeme, kirilma...) ve "carpisma_*" adlı
## dışbükey çarpışma biçimleri koyar. make_house.py'nin odalarında "kati_*" adlı kutular vardır; duvar
## kutuları arkalarındaki odayı çizdirmeyen perde de olur. Bu alanları taşımayan modeller olduğu gibi kalır.
## Adı game/world/surfaces içindeki bir dosyayla aynı olan malzemenin yerine o dosya kullanılır.

const ITEM_SCRIPT := "res://game/world/item.gd"
const FIXTURE_SCRIPT := "res://game/world/fixture.gd"
const SURFACE_FILES := "res://game/world/surfaces/%s.tres"
## Bahçenin ötesi: ışığını kendi gölgelendiricisi hesaplar; gölge düşürmez, seken ışığa girmez.
const FAR := "ufuk.glb"
## Fındık'ın kıyafetlerinin rengi köşelerindedir. Motorun okuyucusu düğümün ilk malzemesini köşe renkli yapmaz; burada yapılır.
const PAINTED := "findik_"

## Malzeme -> (sürtünme, sekme). Motor iki yüzeyden sürtünmesi küçük olanı kullanır.
const SURFACES := {
	"cam": [0.35, 0.12], "seramik": [0.40, 0.08], "ahsap": [0.50, 0.12],
	"yumusak": [0.80, 0.0], "metal": [0.35, 0.18], "kagit": [0.55, 0.03], "plastik": [0.40, 0.22],
}


func _post_import(scene: Node) -> Object:
	if get_source_file().ends_with("_parcalar.glb"):
		return _build_pieces(scene)
	for node in scene.get_children():
		if node.has_meta("extras") and "malzeme" in node.get_meta("extras"):
			return _build_item(scene, node, node.get_meta("extras"))
	_use_surfaces(scene)
	if get_source_file().get_file() == FAR:
		for model: MeshInstance3D in scene.find_children("*", "MeshInstance3D", true, false):
			model.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			model.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
	if scene.get_children().any(func(node: Node) -> bool: return node.name.begins_with("kati_")):
		_build_solids(scene)
	return scene


func _build_item(scene: Node, model: MeshInstance3D, props: Dictionary) -> Node:
	var layer: String = props.get("katman", "")
	var body: PhysicsBody3D
	match layer:
		"sabit": body = StaticBody3D.new()
		"kapi": body = AnimatableBody3D.new()
		_: body = RigidBody3D.new()
	body.name = model.name.to_pascal_case()
	body.collision_layer = Layers.HOUSE
	body.set_meta("stuff", StringName(props.malzeme))
	if body is StaticBody3D:
		body.collision_mask = 0
		if body is AnimatableBody3D:
			body.sync_to_physics = false
		body.set_script(load(FIXTURE_SCRIPT))
		body.stuff = StringName(props.malzeme)
		body.box = model.mesh.get_aabb()
	else:
		_setup_rigid(body, props, model.mesh.get_aabb())
	body.kind = StringName(get_source_file().get_file().get_basename())
	body.role = StringName(props.get("islev", props.get("ses", "isik" if props.get("isik", false) else "")))
	body.scratchable = props.get("tirmala", false)
	body.edible = props.get("yenir", false)

	model.name = "Model"
	_adopt(body, model, scene)
	if "kure" in props:
		var ball := SphereShape3D.new()
		ball.radius = props.kure
		_add_shape(body, ball, Vector3.UP * ball.radius)
	for node in scene.get_children():
		if node.name.begins_with("carpisma"):
			_add_shape(body, _hull(node.mesh, Vector3.ZERO), Vector3.ZERO)
	scene.free()
	return body


func _setup_rigid(body: RigidBody3D, props: Dictionary, box: AABB) -> void:
	var heavy: bool = props.get("katman", "") == "mobilya"
	body.collision_layer = Layers.FURNITURE if heavy else Layers.ITEM
	body.collision_mask = Layers.HOUSE | Layers.ITEM | Layers.FURNITURE | Layers.CAT_PUSH
	body.mass = props.kutle
	body.continuous_cd = not heavy
	body.contact_monitor = true
	# Halının üstündeki eşya altındaki zemine de değer sayılır; az olursa halı listeye giremez.
	body.max_contacts_reported = 8
	body.physics_material_override = _surface(props.malzeme, props.get("sekme", -1.0), props.get("surtunme", -1.0))
	# Yuvarlak eşya sonsuza dek yuvarlanmasın.
	body.angular_damp = 1.2 if "kure" in props else 0.4
	body.linear_damp = 0.25 if "kure" in props else 0.05
	body.set_script(load(ITEM_SCRIPT))
	body.stuff = StringName(props.malzeme)
	body.box = box
	body.carriable = props.get("tasinir", false)
	body.break_speed = props.get("kirilma", 0.0)
	body.hung = props.get("asili", false)
	if body.break_speed > 0.0:
		body.pieces_path = get_source_file().get_basename() + "_parcalar.glb"


## Her parça kendi ortasında duran ayrı bir katı cisim olur.
func _build_pieces(scene: Node) -> Node:
	var root := Node3D.new()
	root.name = "Pieces"
	for model: MeshInstance3D in scene.get_children():
		var middle: Vector3 = model.mesh.get_aabb().get_center()
		var body := RigidBody3D.new()
		body.name = model.name.to_pascal_case()
		body.position = middle
		body.collision_layer = Layers.SHARD
		body.collision_mask = Layers.HOUSE | Layers.ITEM | Layers.FURNITURE | Layers.CAT_PUSH
		body.mass = clampf(_volume(model.mesh) * 2400.0, 0.006, 0.5)
		body.physics_material_override = _surface("cam", 0.1)
		body.angular_damp = 1.0
		body.linear_damp = 0.2
		root.add_child(body)
		body.owner = root
		_add_shape(body, _hull(model.mesh, middle), Vector3.ZERO, root)
		model.name = "Model"
		_adopt(body, model, scene, root)
		model.position = Vector3.ZERO
		model.mesh = _recentered(model.mesh, middle)
		body.move_child(model, 0)
	scene.free()
	return root


## Odaların duvar ve zemin kutuları: çarpışma ve görüş perdesi.
func _build_solids(scene: Node) -> void:
	var body := StaticBody3D.new()
	body.name = "Body"
	body.collision_layer = Layers.HOUSE
	body.collision_mask = 0
	var walls: PackedVector3Array = []
	var faces: PackedInt32Array = []
	for node: Node in scene.get_children():
		if not node.name.begins_with("kati_"):
			continue
		var bounds: AABB = node.mesh.get_aabb()
		var shape := CollisionShape3D.new()
		shape.name = node.name.trim_prefix("kati_").to_pascal_case()
		shape.shape = BoxShape3D.new()
		shape.shape.size = bounds.size
		shape.position = bounds.get_center()
		body.add_child(shape, true)
		if not (node.name.begins_with("kati_cam") or node.name.begins_with("kati_pervaz")):
			for triangle: int in [0, 1, 3, 0, 3, 2, 4, 6, 7, 4, 7, 5, 0, 4, 5, 0, 5, 1, 2, 3, 7, 2, 7, 6, 0, 2, 6, 0, 6, 4, 1, 5, 7, 1, 7, 3]:
				faces.append(walls.size() + triangle)
			for i in 8:
				walls.append(bounds.get_endpoint(i))
		scene.remove_child(node)
		node.free()
	scene.add_child(body)
	body.owner = scene
	for shape in body.get_children():
		shape.owner = scene
	var occluder := OccluderInstance3D.new()
	occluder.name = "Occluder"
	occluder.occluder = ArrayOccluder3D.new()
	occluder.occluder.set_arrays(walls, faces)
	scene.add_child(occluder)
	occluder.owner = scene


func _use_surfaces(scene: Node) -> void:
	for node: MeshInstance3D in scene.find_children("*", "MeshInstance3D", true, false):
		for i in node.mesh.get_surface_count():
			var material := node.mesh.surface_get_material(i)
			if material and ResourceLoader.exists(SURFACE_FILES % material.resource_name):
				node.mesh.surface_set_material(i, load(SURFACE_FILES % material.resource_name))
			elif material is BaseMaterial3D and material.resource_name.begins_with(PAINTED):
				material.vertex_color_use_as_albedo = true


func _adopt(body: Node, model: Node, scene: Node, root: Node = body) -> void:
	scene.remove_child(model)
	model.owner = null
	model.remove_meta("extras")
	body.add_child(model)
	model.owner = root


func _add_shape(body: Node, shape: Shape3D, at: Vector3, root: Node = body) -> void:
	var node := CollisionShape3D.new()
	node.name = "Shape"
	node.shape = shape
	node.position = at
	body.add_child(node, true)
	node.owner = root


func _surface(stuff: String, bounce := -1.0, friction := -1.0) -> PhysicsMaterial:
	var made := PhysicsMaterial.new()
	made.friction = SURFACES[stuff][0] if friction < 0.0 else friction
	made.bounce = SURFACES[stuff][1] if bounce < 0.0 else bounce
	return made


func _hull(mesh: Mesh, middle: Vector3) -> ConvexPolygonShape3D:
	var shape := ConvexPolygonShape3D.new()
	var points := {}
	for point in mesh.create_convex_shape(true, false).points:
		points[(point - middle).snappedf(0.0001)] = true
	shape.points = PackedVector3Array(points.keys())
	return shape


func _volume(mesh: Mesh) -> float:
	var total := 0.0
	var faces := mesh.get_faces()
	for i in range(0, faces.size(), 3):
		total += faces[i].dot(faces[i + 1].cross(faces[i + 2])) / 6.0
	return absf(total)


## Küçülerek kaybolurken yerinden kaymasın diye modeli kendi ortasına taşır.
func _recentered(mesh: ArrayMesh, middle: Vector3) -> ArrayMesh:
	var made := ArrayMesh.new()
	for i in mesh.get_surface_count():
		var arrays := mesh.surface_get_arrays(i)
		var points: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
		for k in points.size():
			points[k] -= middle
		arrays[Mesh.ARRAY_VERTEX] = points
		made.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
		made.surface_set_material(i, mesh.surface_get_material(i))
	return made
