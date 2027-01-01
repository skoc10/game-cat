extends Mission
## Top Havuzu Şampiyonu: yüksekten top havuzuna üç kere atla.

const HEIGHT := 1.2


func _init() -> void:
	room = &"kedi"


func begin() -> void:
	goal = 3
	house.pool.dived.connect(_on_dive)


func _on_dive(height: float) -> void:
	if is_done:
		return
	var at := house.pool.global_position + Vector3.UP * 0.75
	if height < HEIGHT:
		shout("HAVUZ_LOW", Arcade.BAD)
		return
	Effects.words(house, at, tr("METERS").format({n = "%.1f" % height}), Arcade.GREAT, 0.13, 1.4)
	Sfx.play(&"dogru", at, -4.0, 0.9 + 0.12 * count)
	add()


func focus() -> Vector3:
	return house.pool.global_position + Vector3.UP * 0.3


## Önce kedi ağacının tepesine, oradan havuza.
func where() -> Array[Vector3]:
	if cat.global_position.y > HEIGHT:
		return [focus()]
	var tree := (house.fixture(&"kedi", "KediAgaci") as Fixture).world_box()
	return [Vector3(tree.get_center().x, tree.end.y, tree.get_center().z)]
