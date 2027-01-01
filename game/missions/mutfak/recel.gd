extends Mission
## Reçel İzi: reçel kavanozunu kır, içine bas, yere otuz pati izi bırak.

const JAR := "mutfak/Recel"
const RED := Color(0.62, 0.06, 0.09)
## Bir basışta patide kalan reçel bu kadar iz çıkarır.
const PRINTS := 34

var _puddle: Decal
var _sticky := 0
var _left := false


func begin() -> void:
	goal = 30
	ticks = false
	prepare([JAR])
	var jar := house.item(JAR)
	jar.broken.connect(_on_broken)
	cat.stepped.connect(_on_step)
	every(0.1, func() -> void:
		if _puddle and is_instance_valid(_puddle) and _is_in(_puddle):
			if _sticky < PRINTS / 2:
				Sfx.play(&"vicik", cat.global_position)
			_sticky = PRINTS)


func _on_broken(jar: Item) -> void:
	var at := jar.center()
	var query := PhysicsRayQueryParameters3D.create(at + Vector3.UP * 0.15, at + Vector3.DOWN * 1.5, Layers.HOUSE | Layers.FURNITURE)
	var hit := cat.get_world_3d().direct_space_state.intersect_ray(query)
	var ground: Vector3 = hit.position if hit else Vector3(at.x, 0.0, at.z)
	_puddle = Marks.stamp(&"leke", house, ground, Vector3.UP, Vector3.FORWARD, 0.52, RED, 0.08)
	Effects.splash(house, at, 20, Color(0.70, 0.08, 0.10))


func _is_in(puddle: Decal) -> bool:
	var away := cat.global_position - puddle.global_position
	return Vector2(away.x, away.z).length() < 0.27 and absf(away.y) < 0.12


func _on_step(_speed: float) -> void:
	if _sticky <= 0 or not cat.is_on_floor():
		return
	_sticky -= 1
	_left = not _left
	var forward := cat.look_direction().slide(Vector3.UP).normalized()
	var side := forward.cross(Vector3.UP) * (0.036 if _left else -0.036)
	Marks.stamp(&"pati_izi", house, cat.global_position + side + forward * 0.06, Vector3.UP, forward, 0.062,
			Color(RED.r, RED.g, RED.b, clampf(0.35 + 0.65 * _sticky / PRINTS, 0.4, 1.0)), 0.05)
	Sfx.play(&"vicik", cat.global_position, -14.0)
	add()


func focus() -> Vector3:
	return cat.global_position


## Kavanoz, sonra birikinti; patisi reçelliyse yalnızca yürümesi gerekir.
func where() -> Array[Vector3]:
	if _sticky > 0:
		return []
	return [_puddle.global_position + Vector3.UP * 0.05] if is_instance_valid(_puddle) else spots([JAR])
