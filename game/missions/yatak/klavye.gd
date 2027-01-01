extends Mission
## İnternetten Alışveriş: bilgisayarın klavyesinde gez, yanlışlıkla sipariş ver, gelen paketi hırpala.

const TYPING := 9.0
## Sokak kapısının önüne bırakılan üç paket: yeri, yönü, rengi.
const PARCELS: Array[Array] = [
	[Vector3(4.34, 0.0, 2.36), 0.25, Color(1.0, 0.62, 0.72)], [Vector3(4.80, 0.0, 2.44), -0.35, Color(0.62, 0.82, 0.98)], [Vector3(4.56, 0.30, 2.40), 0.10, Color(1.0, 0.85, 0.48)]]
const BELL := Vector3(4.62, 1.5, 2.95)
## Bir paket bu kadar vuruşta açılır.
const HITS := 3
const CRACKERS := 9

var _typed := 0.0
var _ordered := false
var _parcels: Array[Item] = []
var _hits := {}


func begin() -> void:
	goal = 2
	house.laptop.typed.connect(_on_typed)
	cat.paws.swatted.connect(func(body: RigidBody3D) -> void:
		if body in _parcels:
			_hit(body))


func _on_typed(seconds: float) -> void:
	if _ordered or is_done:
		return
	var before := int(_typed / TYPING * 20.0)
	_typed += seconds
	if int(_typed / TYPING * 20.0) != before:
		progressed.emit(self)
	if _typed >= TYPING:
		_order()


func _order() -> void:
	_ordered = true
	house.laptop.show_order()
	Effects.burst(house, house.laptop.base.to_global(Vector3(0.0, 0.20, 0.0)), &"yildiz", {
		count = 14, seconds = 1.0, size = 0.05, speed = 1.0, spread = 80.0, gravity = 1.0, color = Color(1.0, 0.84, 0.42), bright = true})
	add()
	after(2.6, func() -> void:
		_ring()
		_deliver()
		nine.say("N_ORDER1")
		nine.ask(self, &"hol", "Door", true)
		tree_exiting.connect(func() -> void:
			if is_instance_valid(nine):
				nine.release(self), CONNECT_ONE_SHOT))


## Ding dong.
func _ring() -> void:
	Sfx.play(&"can", BELL, 5.0, 1.19)
	after(0.55, func() -> void: Sfx.play(&"can", BELL, 5.0, 0.95))


func _deliver() -> void:
	for one: Array in PARCELS:
		var parcel := house.spawn("hediye_buyuk", Transform3D(Basis(Vector3.UP, one[1]), one[0]), one[2])
		parcel.settle_quietly()
		_parcels.append(parcel)
		_hits[parcel] = 0


func _hit(parcel: Item) -> void:
	_hits[parcel] += 1
	var at := parcel.center()
	Sfx.play(&"kagit_vur", at, 0.0, 0.9 + 0.12 * _hits[parcel])
	Effects.burst(house, at, &"nokta", {count = 7, seconds = 0.7, size = 0.035, speed = 1.1, spread = 100.0, gravity = 3.0, color = parcel.tint.lightened(0.3)})
	var skin := parcel.get_node("Model") as Node3D
	var tween := skin.create_tween()
	tween.tween_property(skin, "scale", Vector3(1.10, 0.86, 1.10), 0.06)
	tween.tween_property(skin, "scale", Vector3.ONE, 0.22).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	if _hits[parcel] >= HITS:
		_open(parcel)


func _open(parcel: Item) -> void:
	var at := parcel.center()
	_parcels.erase(parcel)
	Sfx.play(&"kagit_ac", at, 0.0)
	Effects.confetti(house, at + Vector3.UP * 0.15, 70)
	parcel.queue_free()
	for i in CRACKERS:
		var turn := TAU * i / CRACKERS
		var cracker := house.spawn("balik_kraker", Transform3D(Basis.from_euler(Vector3(randf() * TAU, turn, 0.0)), at + Vector3(cos(turn) * 0.06, 0.05 + 0.02 * (i % 3), sin(turn) * 0.06)))
		cracker.settle_quietly()
		cracker.linear_velocity = Vector3(cos(turn) * randf_range(0.4, 1.0), randf_range(1.6, 2.6), sin(turn) * randf_range(0.4, 1.0))
		cracker.angular_velocity = Vector3(randf_range(-8.0, 8.0), randf_range(-8.0, 8.0), randf_range(-8.0, 8.0))
		cracker.create_tween().tween_callback(cracker.queue_free).set_delay(45.0)
	if not is_done:
		nine.say("N_ORDER2")
		story.remarked.emit("L_ORDER")
		add()


func score() -> String:
	if _ordered:
		return "%d/%d" % [count, goal]
	return "%%%d" % int(_typed / TYPING * 100.0) if _typed > 0.0 else ""


func hint() -> String:
	return key("_HINT2") if _ordered else key("_HINT")


func end() -> void:
	# Açılmayan paketler bir süre daha durur.
	for parcel in _parcels:
		if is_instance_valid(parcel):
			parcel.create_tween().tween_callback(parcel.queue_free).set_delay(40.0 if is_done else 0.01)


func focus() -> Vector3:
	return BELL + Vector3(0.0, -1.2, -0.5) if _ordered else house.laptop.base.center()


## Bilgisayar, paketler gelince de paketler.
func where() -> Array[Vector3]:
	if not _ordered:
		return [focus()]
	var found: Array[Vector3] = []
	for parcel in _parcels:
		if is_instance_valid(parcel):
			found.append(parcel.center())
	return found
