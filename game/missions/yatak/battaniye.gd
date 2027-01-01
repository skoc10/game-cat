extends Mission
## Battaniye (gönül alma): uyuyakalan Nine üşümüş; sandıktaki battaniyeyi yatağa getir.

const BLANKET := "yatak/Battaniye"
## Yatağın üstü, yatağın kendi eksenlerinde.
const BED := Rect2(-0.80, -1.02, 1.60, 2.04)
const NEAR := 0.42
## Yorganın üstü, Nine'nin yattığı durağın bu kadar altındadır (metre).
const QUILT := 0.027


func begin() -> void:
	prepare([BLANKET])
	house.item(BLANKET).carriable = true
	call_nine("Sleep")
	every(0.1, _watch)


func _watch() -> void:
	var blanket := house.item(BLANKET)
	if blanket == null:
		return
	var at := house.fixture(&"yatak", "Yatak").to_local(blanket.center())
	if not BED.grow(NEAR).has_point(Vector2(at.x, at.z)) or blanket.touched_at < 0.0 or not nine.is_asleep():
		return
	if cat.mouth.item == blanket:
		cat.mouth.drop()
	_spread(blanket.tint)
	blanket.queue_free()
	finish()


## Battaniye Nine'nin üstüne serilir; Nine kalkınca kaybolur.
func _spread(tint: Color) -> void:
	var cover: Node3D = preload("res://game/world/still.gd").new()
	house.add_child(cover)
	cover.show_model(load("res://assets/props/battaniye_serili.glb"), tint)
	var place := _place()
	cover.global_position = place + Vector3.UP * 0.35
	cover.scale = Vector3(0.75, 1.0, 0.75)
	var tween := cover.create_tween().set_parallel().set_trans(Tween.TRANS_SINE)
	tween.tween_property(cover, "global_position", place, 0.6)
	tween.tween_property(cover, "scale", Vector3.ONE, 0.6)
	Sfx.play(&"yumusak_vur", place, 0.0, 0.7)
	nine.settled.connect(func(spot: Spot) -> void:
		if spot.action != &"sleep" and is_instance_valid(cover):
			cover.queue_free())


func end() -> void:
	if is_done:
		nine.please("N_SOFT1")
	elif house.item(BLANKET):
		house.item(BLANKET).carriable = false


func _place() -> Vector3:
	return house.spot(&"yatak", "Sleep").global_position + Vector3.DOWN * QUILT


func focus() -> Vector3:
	return _place() + Vector3.UP * 0.25


func where() -> Array[Vector3]:
	return [focus()] if carries([BLANKET]) else spots([BLANKET])
