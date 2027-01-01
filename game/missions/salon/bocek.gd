extends Mission
## Uç Uç Böceğim: salonun duvarlarında gezen beş uğur böceğine tırman; burnunla ya da patinle dokununca uçup gider.

## Gezdikleri halkaların ortası ve duvarın yönü. Duvarın yüzü ışınla bulunur, çünkü alt yarısı kaplamalı ve çıkıntılıdır.
## İlki zıplayınca da yetişilecek yüksekliktedir, ötekiler tırmanmak ister.
const PLACES: Array[Array] = [
	[Vector3(-0.75, 1.30, -2.35), Vector3.FORWARD], [Vector3(-1.95, 1.90, -2.35), Vector3.FORWARD],
	[Vector3(2.85, 1.66, -2.35), Vector3.FORWARD], [Vector3(3.05, 2.05, -1.90), Vector3.RIGHT], [Vector3(3.05, 1.90, 2.30), Vector3.RIGHT],
]
## Kedinin gözü bu kadar yaklaşınca burnu değmiş, patisi bu kadar uzaktakine yetişmiş sayılır (metre).
const NOSE := 0.36
const PAW := 0.62
## Uçup gittikleri yer: odanın ortası, tavana yakın.
const AWAY := Vector3(-0.3, 2.45, 0.2)

var _bugs: Array[Ladybird] = []


func begin() -> void:
	goal = PLACES.size()
	for i in PLACES.size():
		var from: Vector3 = PLACES[i][0]
		var way: Vector3 = PLACES[i][1]
		var hit := cat.get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(from, from + way * 0.8, Layers.HOUSE))
		var bug := Ladybird.new()
		house.add_child(bug)
		bug.settle(hit.position if hit else from + way * 0.33, -way, i * 1.7)
		_bugs.append(bug)
	cat.paws.swung.connect(func() -> void:
		for bug: Ladybird in under_paw(_bugs, PAW, 24.0):
			_send_off(bug)
			break)
	every(0.05, func() -> void:
		for bug in _bugs:
			if bug.global_position.distance_to(cat.eye_position()) < NOSE:
				_send_off(bug)
				break)


func _send_off(bug: Ladybird) -> void:
	if is_done or not bug in _bugs:
		return
	_bugs.erase(bug)
	var at := bug.global_position
	bug.fly(AWAY + Vector3(randf_range(-0.7, 0.7), 0.0, randf_range(-0.7, 0.7)))
	Effects.hearts(house, at, 3)
	Effects.words(house, at, "%d/%d" % [count + 1, goal], Arcade.GREAT)
	add()
	if is_done:
		nine.say("N_LADYBIRD")


func end() -> void:
	for bug in _bugs:
		bug.queue_free()
	_bugs.clear()


func focus() -> Vector3:
	return _bugs[0].global_position if _bugs else cat.eye_position()


func where() -> Array[Vector3]:
	var found: Array[Vector3] = []
	for bug in _bugs:
		found.append(bug.global_position)
	return found
