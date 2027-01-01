extends Mission
## Çarpık Galeri: duvardaki beş tabloyu yamult.

var _tilted: Array[Node3D] = []


func begin() -> void:
	var paintings := house.paths_in("salon/Tablolar")
	goal = paintings.size()
	# Görevden önce yamultulanlar düzelsin.
	for path in paintings:
		if not house.item(path) or house.item(path).grip == 0:
			house.renew(path)
	listen(func(deed: Mischief.Deed) -> void:
		if deed.kind == &"tilted" and deed.what.get_parent().name == "Tablolar" and not _tilted.has(deed.what):
			_tilted.append(deed.what)
			add())


func focus() -> Vector3:
	return _tilted[-1].global_position if _tilted and is_instance_valid(_tilted[-1]) else super()


func where() -> Array[Vector3]:
	return spots(Array(house.paths_in("salon/Tablolar")).filter(func(path: String) -> bool: return not _tilted.has(house.item(path))))
