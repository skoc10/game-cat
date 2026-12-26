class_name Fixture
extends StaticBody3D
## Yerinden oynamayan eşya: mobilya, kapı kanadı, musluk. Pati değebilir, bazıları tırmalanır.
##
## Modeller Blender'da üretilir, bu düğümü game/world/item_import.gd kurar.

## Kedi patisiyle vurdu. direction vuruşun yönü.
signal swatted(at: Vector3, normal: Vector3, direction: Vector3)

@export var stuff: StringName = &"ahsap"
## Modelin adı: koltuk, ayna, soba... Görevler ve oda betikleri eşyayı bununla tanır.
@export var kind: StringName = &""
## Oyundaki özel işi: ses, ayna, dolap... Boşsa sıradan bir mobilyadır.
@export var role: StringName = &""
@export var scratchable := false
@export var edible := false
## "renkli" malzemelerin rengi.
@export var tint := Color(0.80, 0.33, 0.27)
## Modelin kapladığı kutu (kendi eksenlerinde).
@export var box := AABB()


func _ready() -> void:
	Tint.apply(self, tint)


## Pati atmanın bir işe yaradığı mobilya: ekrandaki nokta bunda büyür.
func is_interesting() -> bool:
	return scratchable or not swatted.get_connections().is_empty()


func world_box() -> AABB:
	return global_transform * box


func center() -> Vector3:
	return global_transform * box.get_center()


## Patiler çağırır.
func take_swat(at: Vector3, normal: Vector3, direction: Vector3) -> void:
	swatted.emit(at, normal, direction)
