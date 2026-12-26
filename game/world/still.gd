extends Node3D
## Bir eşyanın yalnızca görüntüsü: çarpışması ve ağırlığı yok (Nine'nin elindeki süpürge, kedinin başındaki şapka).

@export var model: PackedScene
@export var tint := Color(0.80, 0.33, 0.27)


func _ready() -> void:
	if model:
		show_model(model, tint)


func show_model(scene: PackedScene, color := tint) -> void:
	for child in get_children():
		child.queue_free()
	var source := scene.instantiate()
	for mesh: MeshInstance3D in source.find_children("*", "MeshInstance3D", true, false):
		var copy := MeshInstance3D.new()
		copy.mesh = mesh.mesh
		copy.transform = _relative(mesh, source)
		add_child(copy)
	source.free()
	Tint.apply(self, color)


static func _relative(node: Node3D, root: Node) -> Transform3D:
	var place := node.transform
	var parent := node.get_parent()
	while parent != root and parent is Node3D:
		place = parent.transform * place
		parent = parent.get_parent()
	return place
