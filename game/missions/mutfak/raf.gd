extends Mission
## En Üst Raf (anahtar): anahtarlı kavanozu en üst raftan düşür, içinden çıkan anahtarı al.

const JAR := "mutfak/AnahtarKavanozu"

var _key: Key
var _copy: Node3D


func begin() -> void:
	prepare([JAR])
	var jar := house.item(JAR)
	# Kavanozun içinde parlayan anahtar.
	_copy = preload("res://game/world/still.gd").new()
	jar.add_child(_copy)
	_copy.show_model(load("res://assets/house/anahtar.glb"), Key.COLORS[1])
	_copy.transform = Transform3D(Basis(Vector3.BACK, 1.25).scaled(Vector3.ONE * 0.62), Vector3(0.004, 0.056, 0.0))
	Effects.stream(jar, jar.center(), &"parilti", {count = 4, seconds = 1.1, size = 0.04, speed = 0.08, spread = 90.0, gravity = -0.04, box = Vector3.ONE * 0.04, color = Color(1.0, 0.9, 0.55), bright = true})
	jar.broken.connect(func(broken: Item) -> void:
		var at := broken.center() + Vector3.UP * 0.04
		_key = Key.place(house, 1, Transform3D(Basis.IDENTITY, at))
		_key.taken.connect(finish)
		_key.watch(cat))


func end() -> void:
	if _key:
		_key.vanish()


func hint() -> String:
	return key("_HINT")


func focus() -> Vector3:
	return _key.item.global_position if _key and is_instance_valid(_key.item) else house.home_of(JAR).origin
