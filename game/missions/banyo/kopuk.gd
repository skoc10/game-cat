extends Mission
## Köpük Taşkını: dört şampuanı küvete devir; köpük taşsın.

var _bottles: PackedStringArray
var _poured := {}
var _foam: Foam


func begin() -> void:
	_bottles = house.paths_in("banyo/Sampuanlar")
	goal = _bottles.size()
	prepare(_bottles)
	_foam = Foam.make(house, Vector3(0.62, 0.42, 0.26))
	_foam.global_transform = house.tub.global_transform.translated_local(Vector3(0.0, 0.40, 0.0))
	every(0.1, func() -> void:
		for path in _bottles:
			var bottle := house.item(path)
			if bottle and not bottle.held and not _poured.has(path) and house.tub.holds(bottle.center(), 0.02):
				_poured[path] = true
				Sfx.play(&"kopuk", bottle.center())
				_foam.grow_to(0.25 * _poured.size())
		set_count(_poured.size()))


func end() -> void:
	if not is_done:
		_foam.queue_free()
		return
	# Köpük kenardan taşıp yere yayılır, bir süre sonra söner.
	Mischief.report(&"spilled", house.fixture(&"banyo", "Kuvet"), house.tub.surface(), 0.3, true)
	var spill := Foam.make(house, Vector3(0.75, 0.16, 0.42), 200)
	spill.global_position = house.fixture(&"banyo", "Kuvet").global_position + Vector3(-0.17, 0.0, 0.68)
	spill.grow_to(1.0, 2.2)
	for heap: Foam in [_foam, spill]:
		var tween := heap.create_tween()
		tween.tween_interval(40.0)
		tween.tween_property(heap, "amount", 0.0, 6.0)
		tween.tween_callback(heap.queue_free)


func focus() -> Vector3:
	return house.tub.surface() + Vector3.UP * 0.2


func where() -> Array[Vector3]:
	if carries(_bottles):
		return [focus()]
	return spots(Array(_bottles).filter(func(path: String) -> bool: return not _poured.has(path)))
