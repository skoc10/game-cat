extends Mission
## Sığarsam Otururum: evdeki dört kutunun her birine gir, kıpırdamadan otur.

const SIT := 1.7
## Kutular ve içlerinin yarısı (metre): x, z.
const BOXES := {
	"kedi/Kartonlar/KutuKucuk": Vector2(0.155, 0.125),
	"kedi/Kartonlar/KutuOrta": Vector2(0.205, 0.165),
	"kedi/Kartonlar/KutuBuyuk": Vector2(0.295, 0.245),
	"salon/Kutu": Vector2(0.24, 0.19),
}

var _sat := {}
var _in := ""
var _rest := 0.0


func _init() -> void:
	room = &"kedi"


func begin() -> void:
	goal = BOXES.size()
	house.restore("salon/Kutu")
	every(0.05, _watch)


## Kedi odasındakiler yerinde durur; salondaki itilebilen bir eşyadır.
func _box(path: String) -> Node3D:
	if path.begins_with("salon/"):
		return house.item(path)
	return house.fixture(&"kedi", path.trim_prefix("kedi/"))


func _box_around() -> String:
	if cat.holder:
		return ""
	for path: String in BOXES:
		var box := _box(path)
		if box == null or not box.is_inside_tree() or box.global_basis.y.y < 0.9:
			continue
		var at := box.global_transform.affine_inverse() * cat.global_position
		var half: Vector2 = BOXES[path]
		if absf(at.x) < half.x and absf(at.z) < half.y and at.y > -0.03 and at.y < 0.08:
			return path
	return ""


func _watch() -> void:
	var now := _box_around()
	if now != _in:
		_in = now
		_rest = 0.0
		cat.purr(false)
		if now:
			Sfx.play(&"kutu_otur", cat.global_position, -2.0)
	if now == "" or _sat.has(now):
		return
	var resting := cat.ground_speed() < 0.12 and cat.is_on_floor()
	cat.purr(resting)
	_rest = _rest + 0.05 if resting else 0.0
	if _rest < SIT:
		return
	_sat[now] = true
	cat.purr(false)
	Effects.hearts(house, cat.eye_position() + cat.look_direction() * 0.45 + Vector3.UP * 0.05, 7)
	Sfx.play(&"dogru", cat.eye_position(), -4.0)
	add()


func hint() -> String:
	return key("_HINT2") if count == BOXES.size() - 1 and not _sat.has("salon/Kutu") else super()


func end() -> void:
	cat.purr(false)


func focus() -> Vector3:
	return cat.global_position + Vector3.UP * 0.12


func where() -> Array[Vector3]:
	var found: Array[Vector3] = []
	for path: String in BOXES:
		var box := _box(path)
		if box and box.is_inside_tree() and not _sat.has(path):
			found.append(box.global_position + Vector3.UP * 0.12)
	return found
