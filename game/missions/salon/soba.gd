extends Mission
## Soba Üstü (anahtar): Nine uyuklarken saatin arkasındaki anahtarı al.

var _key: Key


func begin() -> void:
	prepare(["salon/SobaSaati"])
	_key = Key.place(house, 0, house.mark(&"salon", "Anahtar").global_transform)
	_key.taken.connect(finish)
	_key.watch(cat)
	call_nine("Doze")


func end() -> void:
	_key.vanish()


func focus() -> Vector3:
	return house.mark(&"salon", "Anahtar").global_position
