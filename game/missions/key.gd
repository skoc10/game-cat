class_name Key
extends Node
## Parlayan oda anahtarı. Kedi ağzına alınca görev biter.

signal taken

## Anahtarların ve kırmızı kapıdaki kilitlerin rengi, bölüm sırasıyla.
const COLORS: Array[Color] = [Color(0.86, 0.26, 0.22), Color(0.95, 0.70, 0.22), Color(0.28, 0.58, 0.82), Color(0.62, 0.42, 0.78)]

var item: Item

var _sparkle: CPUParticles3D
var _home: Transform3D


static func place(house: House, index: int, at: Transform3D) -> Key:
	var key := Key.new()
	house.add_child(key)
	key._home = at
	key.item = house.spawn("anahtar", at, COLORS[index], "house")
	key._sparkle = Effects.stream(key.item, at.origin + Vector3.UP * 0.02, &"parilti", {
		count = 5, seconds = 1.1, size = 0.045, speed = 0.12, spread = 90.0, gravity = -0.05, box = Vector3(0.06, 0.01, 0.03), color = Color(1.0, 0.90, 0.55), bright = true})
	return key


func watch(cat: Cat) -> void:
	var on_grab := func(what: Item) -> void:
		if what == item:
			item.freeze = false
			Sfx.play(&"anahtar", item.center())
			Effects.confetti(item.get_parent(), item.center() + Vector3.UP * 0.1, 40)
			taken.emit()
	cat.mouth.grabbed.connect(on_grab)
	tree_exiting.connect(func() -> void:
		if is_instance_valid(cat):
			cat.mouth.grabbed.disconnect(on_grab))


func _physics_process(_delta: float) -> void:
	# Anahtar bir yerin altına kaçarsa ya da evden çıkarsa yerine döner.
	if is_instance_valid(item) and not item.held and (item.global_position.y < -0.5 or not House.BOUNDS.has_point(item.global_position)):
		item.global_transform = _home
		item.linear_velocity = Vector3.ZERO


## Alınan anahtar birazdan kendi kilidine gitmek üzere kaybolur.
func vanish() -> void:
	var gone := item
	queue_free()
	if is_instance_valid(gone):
		gone.create_tween().tween_callback(gone.queue_free).set_delay(1.6)
