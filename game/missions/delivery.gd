class_name Delivery
extends Mission
## Nine'nin kaybettiği bir şeyi bulup ona götürme görevlerinin ortak yanı.

const HAND_OVER := 1.05

var lost: Item

var _home: Transform3D
var _next_words := 0.0


## Aranan eşyayı yerine koyar; words Nine'nin ararken söylediği sözdür.
func hide_item(model: String, at: Transform3D, words: String, tint := Color(0.98, 0.78, 0.30), folder := "props") -> void:
	_home = at
	lost = house.spawn(model, at, tint, folder)
	every(0.1, func() -> void:
		_look_for_it(words))


func _look_for_it(words: String) -> void:
	if not is_instance_valid(lost):
		return
	if not lost.held and not Plan.is_inside(lost.global_position):
		lost.global_transform = _home
		lost.linear_velocity = Vector3.ZERO
	_next_words -= 0.1
	if _next_words <= 0.0 and nine.is_settled() and nine.global_position.distance_to(cat.global_position) < 6.0:
		_next_words = randf_range(14.0, 22.0)
		nine.say(words)
	var away := lost.center() - nine.global_position
	# Ağzındaki eşyayla yanına gelmesi ya da ayağının dibine bırakması yeter.
	if Vector2(away.x, away.z).length() < HAND_OVER and away.y < 1.2 and not nine.is_upset() and lost.touched_at > 0.0:
		_give()


func _give() -> void:
	if cat.mouth.item == lost:
		cat.mouth.drop()
	lost.queue_free()
	finish()


func end() -> void:
	if is_instance_valid(lost):
		lost.queue_free()


func focus() -> Vector3:
	return nine.global_position + Vector3.UP * 0.8


## Önce kayıp eşya; kedi onu ağzına alınca Nine.
func where() -> Array[Vector3]:
	if not is_instance_valid(lost):
		return []
	return [focus()] if lost.held else [lost.center()]
