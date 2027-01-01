extends Mission
## Havlu Dağı: temiz havluların üçünü de yere at, birinin üstüne çıkıp kıpırdamadan otur.

const NAP := 5.0
const FLOOR := 0.12

var _towels: PackedStringArray
var _rest := 0.0


func begin() -> void:
	_towels = house.paths_in("banyo/Havlular")
	# Son adım havlunun üstünde uyumaktır.
	goal = _towels.size() + 1
	prepare(_towels)
	every(0.1, _watch)


func _watch() -> void:
	var down := 0
	var on_towel := false
	for path in _towels:
		var towel := house.item(path)
		if towel and not towel.held and towel.world_box().position.y < FLOOR:
			down += 1
			var box := towel.world_box().grow(0.08)
			on_towel = on_towel or (box.has_point(cat.global_position) and cat.is_on_floor())
	if down < _towels.size():
		set_count(mini(down, _towels.size()))
		_rest = 0.0
		cat.purr(false)
		return
	set_count(_towels.size())
	var resting := on_towel and cat.ground_speed() < 0.12
	cat.purr(resting)
	_rest = _rest + 0.1 if resting else maxf(0.0, _rest - 0.3)
	if resting:
		progressed.emit(self)
	if _rest >= NAP:
		finish()


func task() -> String:
	return tr(key("_DO")).format({n = _towels.size()})


func score() -> String:
	if count < _towels.size():
		return "%d/%d" % [count, _towels.size()]
	return tr("SECONDS_LEFT").format({n = ceili(NAP - _rest)})


func end() -> void:
	cat.purr(false)


func focus() -> Vector3:
	return cat.global_position + Vector3.UP * 0.1


## Rafta kalan havlular; hepsi yerdeyse üstüne yatılacak havlu.
func where() -> Array[Vector3]:
	var up: Array[Vector3] = []
	var down: Array[Vector3] = []
	for path in _towels:
		var towel := house.item(path)
		if towel and not towel.held:
			(down if towel.world_box().position.y < FLOOR else up).append(towel.center())
	return up if up else down
