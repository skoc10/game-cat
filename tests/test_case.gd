class_name TestCase
extends RefCounted
## Bütün test dosyalarının temeli. Hatalar burada toplanır, koşucu okur.

const CAT := "res://game/player/cat.tscn"

var tree: SceneTree
var errors: PackedStringArray = []
## Testin sahneye eklediği her şey bunun altındadır; koşucu test bitince siler.
var world: Node3D


func check(condition: bool, message: String) -> void:
	if not condition:
		errors.append(message)


func equal(actual: Variant, expected: Variant, message: String) -> void:
	check(actual == expected, "%s: beklenen %s, gelen %s" % [message, expected, actual])


func between(actual: float, low: float, high: float, message: String) -> void:
	check(actual >= low and actual <= high, "%s: %.3f, %.3f ile %.3f arasında olmalıydı" % [message, actual, low, high])


## Verilen süre kadar oyun zamanı geçirir.
func wait(seconds: float) -> void:
	for i in roundi(seconds * Engine.physics_ticks_per_second):
		await tree.physics_frame


## Üst yüzeyi verilen yükseklikte duran, kımıldamayan bir kutu koyar.
func block(size: Vector3, top_center: Vector3) -> StaticBody3D:
	var body := StaticBody3D.new()
	var shape := CollisionShape3D.new()
	shape.shape = BoxShape3D.new()
	(shape.shape as BoxShape3D).size = size
	body.add_child(shape)
	body.position = top_center - Vector3.UP * size.y / 2.0
	world.add_child(body)
	return body


func floor_plane() -> StaticBody3D:
	return block(Vector3(40, 1, 40), Vector3.ZERO)


## assets/props içindeki bir eşyayı, altı verilen noktaya değecek biçimde koyar.
func prop(name: String, at: Vector3) -> Node3D:
	var made: Node3D = (load("res://assets/props/%s.glb" % name) as PackedScene).instantiate()
	made.position = at
	world.add_child(made)
	return made


## Geniş bir zemin ve ortasında, -Z yönüne bakan bir kedi hazırlar.
func cat_on_floor(at := Vector3.ZERO) -> Cat:
	floor_plane()
	var cat: Cat = (load(CAT) as PackedScene).instantiate()
	cat.position = at + Vector3.UP * 0.02
	world.add_child(cat)
	await wait(0.2)
	return cat


func release_all() -> void:
	for action in InputMap.get_actions():
		if Input.is_action_pressed(action):
			Input.action_release(action)


## Tuşa basılmış gibi yapar; süre bitince bırakır.
func tap(action: StringName, seconds := 0.04) -> void:
	send(action, true)
	await wait(seconds)
	send(action, false)


## Input.action_press olay üretmez; _unhandled_input dinleyenler için olay da yollanır.
func send(action: StringName, pressed: bool) -> void:
	var event := InputEventAction.new()
	event.action = action
	event.pressed = pressed
	event.strength = 1.0 if pressed else 0.0
	Input.parse_input_event(event)
	Input.flush_buffered_events()
