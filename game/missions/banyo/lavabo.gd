extends Mission
## Lavabo Asansörü (anahtar): gidere düşen anahtarı suyla yukarı kaldır.

const LIFTED := 0.80

var _key: Key


func begin() -> void:
	house.sink.turn(false)
	_key = Key.place(house, 2, Transform3D(Basis(Vector3.UP, 0.5), house.sink.to_global(Vector3(0.0, 0.70, 0.0))))
	_key.taken.connect(finish)
	_key.watch(cat)
	_key.item.freeze = true
	_key.item.collision_layer = 0
	every(0.02, _lift)


## Su yükselene kadar anahtar gidere sıkışıktır; dolunca yüzer ve alınabilir.
func _lift() -> void:
	var item := _key.item
	if not is_instance_valid(item) or item.held:
		return
	var up := house.sink.level
	item.collision_layer = Layers.ITEM if up >= LIFTED else 0
	var y := lerpf(0.700, 0.838, smoothstep(0.05, LIFTED, up))
	item.global_position = house.sink.to_global(Vector3(0.02 * sin(Mischief.now * 0.8), y + 0.003 * sin(Mischief.now * 2.0), 0.02))
	item.global_rotation.y = 0.5 + 0.25 * sin(Mischief.now * 0.5)


func end() -> void:
	_key.vanish()
	house.sink.turn(false)


func hint() -> String:
	return key("_HINT")


func focus() -> Vector3:
	return house.sink.surface()


## Önce musluk; su dolarken yüzen anahtar.
func where() -> Array[Vector3]:
	if house.sink.is_on or house.sink.level >= LIFTED:
		return [_key.item.global_position] if is_instance_valid(_key.item) else [focus()]
	return [house.sink.handle_at()]
