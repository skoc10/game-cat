extends Mission
## Kruvasan Kaçakçılığı: üç kruvasanı salondaki minderine taşı. Nine görürse geri alır.

const BUNS: Array[String] = ["mutfak/Kruvasan1", "mutfak/Kruvasan2", "mutfak/Kruvasan3"]
const PLATE := "mutfak/KruvasanTabagi"
const CUSHION := "salon/KediMinderi"
const NEAR := 0.50
const SEEN_SECONDS := 1.0

var _saved := {}
var _seen := 0.0


func begin() -> void:
	goal = BUNS.size()
	prepare([PLATE, CUSHION] + BUNS)
	every(0.1, _watch)


func _watch() -> void:
	var cushion := house.item(CUSHION)
	var place := cushion.center() if cushion else house.home_of(CUSHION).origin
	for path in BUNS:
		var bun := house.item(path)
		if bun == null or _saved.has(path):
			continue
		if not bun.held and bun.center().distance_to(place) < NEAR:
			_saved[path] = true
			set_count(_saved.size())
	var carried := cat.mouth.item
	if carried and _path_of(carried) != "" and nine.sees_cat() and nine.global_position.distance_to(cat.global_position) < 4.5 and not nine.is_soft():
		_seen += 0.1
		if _seen >= SEEN_SECONDS:
			_seen = 0.0
			_take_back(_path_of(carried))
	else:
		_seen = maxf(0.0, _seen - 0.05)


func _path_of(item: Item) -> String:
	for path in BUNS:
		if house.item(path) == item:
			return path
	return ""


func _take_back(path: String) -> void:
	cat.mouth.drop()
	house.renew(path)
	nine.scold("N_CROISSANT")
	story.retry(self)


func focus() -> Vector3:
	return house.home_of(CUSHION).origin + Vector3.UP * 0.1


## Ağızda kruvasan varsa minder, yoksa tabaktakiler.
func where() -> Array[Vector3]:
	if carries(BUNS):
		return [focus()]
	return spots(BUNS.filter(func(path: String) -> bool: return not _saved.has(path)))
