extends Mission
## Alarm Sabotajı: çalar saati yatağın altına sakla; Nine uyurken çalsın.

const CLOCK := "yatak/CalarSaat"
## Yatağın altı, yatağın kendi eksenlerinde.
const UNDER := Rect2(-0.73, -0.98, 1.46, 1.96)
const RINGS_AFTER := 5.0
const RINGS_FOR := 3.2

var _wait := RINGS_AFTER
var _ringing := false


func begin() -> void:
	prepare([CLOCK])
	call_nine("Sleep")
	every(0.1, _watch)


func _watch() -> void:
	if _ringing:
		return
	var clock := house.item(CLOCK)
	if clock == null:
		story.retry(self)
		house.restore(CLOCK)
		return
	var at := clock.center()
	var inside := house.fixture(&"yatak", "Yatak").to_local(at)
	if clock.held or at.y > 0.26 or not UNDER.has_point(Vector2(inside.x, inside.z)):
		_wait = RINGS_AFTER
		return
	_wait -= 0.1
	if roundi(_wait * 10.0) % 10 == 0:
		Sfx.play(&"tikirda", at, -14.0, 1.6)
	if _wait <= 0.0:
		_ring(clock)


func _ring(clock: Item) -> void:
	_ringing = true
	var bell := AudioStreamPlayer3D.new()
	bell.stream = Sfx.looped(&"alarm")
	bell.bus = &"Oda"
	bell.volume_db = 2.0
	clock.add_child(bell)
	bell.play()
	bell.create_tween().tween_callback(bell.queue_free).set_delay(RINGS_FOR)
	# Saat çalarken yerinde zıplar.
	var shake := clock.create_tween().set_loops(int(RINGS_FOR / 0.14))
	shake.tween_callback(func() -> void: clock.shove(Vector3(randf_range(-0.2, 0.2), 0.35, randf_range(-0.2, 0.2)), clock.center())).set_delay(0.14)
	Mischief.report(&"rang", clock, clock.center(), 1.0, true)
	if nine.is_asleep():
		nine.disturb(2.0)
	else:
		nine.startle("N_WAKE")
	after(1.6, finish)


func focus() -> Vector3:
	return house.item(CLOCK).center() if house.item(CLOCK) else cat.eye_position()


func where() -> Array[Vector3]:
	return [house.fixture(&"yatak", "Yatak").global_position + Vector3.UP * 0.1] if carries([CLOCK]) else spots([CLOCK])
