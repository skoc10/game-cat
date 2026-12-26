class_name Carrier
extends Node3D
## Taşıma kutusu: yakalanan kedi buraya konur, kapağa pati ata ata kaçar.

signal shut
signal escaped

const SWATS := 6
## Kedi uğraşmazsa kapak yine de bu kadar sonra açılır (saniye).
const LET_GO := 20.0

var locked := false

var _cat: Cat
var _swats := 0
var _time := 0.0
var _door: Door
var _leaf: Fixture


## box: holdeki taşıma kutusunun modeli.
func fit(box: Node3D) -> void:
	global_transform = box.global_transform
	_door = Door.new()
	# Kapak kutunun yanına tam katlanır; yoksa holün ortasına uzanıp yolu keser.
	_door.open_angle = -172.0
	_door.seconds = 0.35
	_door.position = Vector3(-0.150, 0.058, 0.268)
	_leaf = (load("res://assets/props/tasima_kapisi.glb") as PackedScene).instantiate()
	_door.add_child(_leaf)
	add_child(_door)
	_leaf.swatted.connect(func(_at: Vector3, _normal: Vector3, _direction: Vector3) -> void: _on_swat())
	_door.open(true)


## Nine'nin kediyi koymak için durduğu yer.
func front() -> Vector3:
	return global_transform * Vector3(0.0, 0.0, 0.72)


func lock_in(cat: Cat) -> void:
	_cat = cat
	_swats = 0
	_time = 0.0
	locked = true
	cat.put_down(global_transform * Vector3(0.0, 0.066, -0.06), global_basis.z)
	_door.close()
	shut.emit()


func _on_swat() -> void:
	if not locked:
		return
	_swats += 1
	Sfx.play(&"tikirda", _leaf.global_position, -2.0)
	var tween := create_tween()
	tween.tween_property(_leaf, "position:z", 0.012, 0.04)
	tween.tween_property(_leaf, "position:z", 0.0, 0.10)
	if _swats >= SWATS:
		free_cat()


func swats_left() -> int:
	return maxi(0, SWATS - _swats) if locked else 0


func free_cat() -> void:
	if not locked:
		return
	locked = false
	_door.open()
	Sfx.play(&"kilit", _leaf.global_position)
	escaped.emit()


func _physics_process(delta: float) -> void:
	if locked:
		_time += delta
		if _time > LET_GO:
			free_cat()
