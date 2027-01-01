extends Mission
## Pasta Müfettişi: soğuyan iki pastadan da birer ısırık al.

const CAKES: Array[String] = ["mutfak/Pasta1", "mutfak/Pasta2"]

var _tasted: Array[String] = []


func begin() -> void:
	goal = CAKES.size()
	prepare(CAKES)
	cat.mouth.bitten.connect(_on_bite)
	# Kedi tadına bakmadan pasta düşüp parçalanırsa yenisi soğumaya konur.
	every(2.5, func() -> void:
		for path in CAKES:
			if not _tasted.has(path) and house.item(path) == null and cat.global_position.distance_to(house.home_of(path).origin) > 0.9:
				house.restore(path))


func _on_bite(food: Item) -> void:
	for path in CAKES:
		if house.item(path) == food and not _tasted.has(path):
			_tasted.append(path)
			Effects.burst(house, food.center() + Vector3.UP * 0.05, &"nokta", {
				count = 22, seconds = 0.8, size = 0.018, speed = 1.0, spread = 80.0, gravity = 6.0, color = Color(0.86, 0.62, 0.34)})
			house.swap.call_deferred(path, "pasta_isirik")
			add.call_deferred()


func focus() -> Vector3:
	return house.home_of(_tasted[-1] if _tasted else CAKES[0]).origin + Vector3.UP * 0.1


func where() -> Array[Vector3]:
	return spots(CAKES.filter(func(path: String) -> bool: return not _tasted.has(path)))
