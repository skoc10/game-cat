class_name Reach
extends ShapeCast3D
## Kedinin baktığı ve yetişebildiği eşyayı bulur. Patiler, ağız ve ekrandaki nokta buna sorar.

## Önce tam bakılan noktaya, bulamazsa giderek genişleyerek çevresine bakar.
const WIDTHS: Array[float] = [0.012, 0.045, 0.085]

@export var reach := 0.60

## Bakılan yerin dünyadaki konumu; yalnızca target() doluyken anlamlıdır.
var point := Vector3.ZERO

## Bakılan duvar ya da mobilyanın değilen noktası ve yüzünün yönü; yalnızca surface() doluyken anlamlıdır.
var surface_point := Vector3.ZERO
var surface_normal := Vector3.UP

var _found: RigidBody3D
var _surface: CollisionObject3D


func _ready() -> void:
	shape = SphereShape3D.new()
	target_position = Vector3.FORWARD * reach
	collision_mask = Layers.ITEM | Layers.FURNITURE | Layers.SHARD
	max_results = 6
	enabled = false


func _physics_process(_delta: float) -> void:
	_found = null
	_look_at_surface()
	for width in WIDTHS:
		(shape as SphereShape3D).radius = width
		force_shapecast_update()
		for i in get_collision_count():
			if _is_visible(get_collision_point(i)):
				_found = get_collider(i)
				point = get_collision_point(i)
				return


## Tam karşıdaki duvar, mobilya ya da Nine.
func _look_at_surface() -> void:
	var query := PhysicsRayQueryParameters3D.create(global_position, global_position - global_basis.z * (reach - 0.06), Layers.HOUSE | Layers.FURNITURE | Layers.GRANNY)
	var hit := get_world_3d().direct_space_state.intersect_ray(query)
	_surface = null if hit.is_empty() else hit.collider as CollisionObject3D
	if _surface:
		surface_point = hit.position
		surface_normal = hit.normal


## Bakılan duvar, mobilya ya da Nine; yoksa null.
func surface() -> CollisionObject3D:
	return _surface if is_instance_valid(_surface) else null


## Pati atılınca bir şey olacak mı?
func is_useful() -> bool:
	if target():
		return true
	var body := surface()
	return body is Fixture and body.is_interesting() or body is Nine


## Bulunan eşya, kedinin itebildiği büyük eşya ya da kırık parça; yoksa null.
func target() -> RigidBody3D:
	return _found if is_instance_valid(_found) and not _found.is_queued_for_deletion() else null


## Ağza alınabilecek eşya; ortada alınamayan bir şey varsa null.
func carriable() -> Item:
	var found := target() as Item
	return found if found and found.carriable else null


## Bakış yönündeki en yakın yüzeye uzaklık; bir şey yoksa erişim mesafesi.
func distance_to_wall(direction: Vector3, limit: float) -> float:
	var hit := _ray(global_position, global_position + direction * limit)
	return limit if hit.is_empty() else global_position.distance_to(hit.position)


func _is_visible(at: Vector3) -> bool:
	var hit := _ray(global_position, at)
	return hit.is_empty() or hit.position.distance_to(at) < 0.03


func _ray(from: Vector3, to: Vector3) -> Dictionary:
	return get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(from, to, Layers.HOUSE))
