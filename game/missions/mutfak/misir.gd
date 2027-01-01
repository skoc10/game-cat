extends Mission
## Mısır Yağmuru: patlamış mısır makinesinin kalp düğmesine bas, havada süzülen on mısırı patiyle ya da dişle kap.

const POP_FOR := 16.0
const GAP := 0.50
## Mısırlar tüy gibi iner; yoksa yetişilmez.
const LIGHT := 0.20
const MOUTH := Vector3(0.0, 0.25, 0.12)
## Yerde kalan mısır bu kadar durur (saniye).
const STAYS := 7.0

var _machine: Fixture
var _kernels: Array[Item] = []
var _left := 0.0
var _next := 0.0
var _hum: AudioStreamPlayer3D


func begin() -> void:
	goal = 10
	_machine = house.fixture(&"mutfak", "MisirMakinesi")
	_machine.swatted.connect(func(_at: Vector3, _normal: Vector3, _direction: Vector3) -> void: _start())
	cat.paws.swung.connect(func() -> void:
		for kernel: Item in under_paw(_kernels):
			_catch(kernel, false)
			break)
	cat.mouth.grabbed.connect(func(item: Item) -> void:
		if item in _kernels:
			_catch(item, true))


func _start() -> void:
	if _left <= 0.0:
		Sfx.play(&"dugme", _machine.center(), -2.0)
		_hum = AudioStreamPlayer3D.new()
		_hum.stream = Sfx.looped(&"misir_makinesi")
		_hum.bus = &"Oda"
		_machine.add_child(_hum)
		_hum.play()
		_next = 0.5
	_left = POP_FOR


func _physics_process(delta: float) -> void:
	if _left <= 0.0 or is_done:
		return
	_left -= delta
	_next -= delta
	if _next <= 0.0 and not is_done:
		_next = GAP * randf_range(0.6, 1.4)
		_pop()
	if _left <= 0.0:
		_hum.queue_free()


## Mısır, kedinin burnunun önünden geçen yavaş bir yay çizer.
func _pop() -> void:
	var from := _machine.global_transform * MOUTH
	var ahead := cat.look_direction().slide(Vector3.UP).normalized()
	var to := cat.eye_position() + ahead * 0.36 + Vector3(randf_range(-0.24, 0.24), randf_range(0.0, 0.26), randf_range(-0.10, 0.10))
	if to.distance_to(from) > 1.5:
		to = from + _machine.global_basis * Vector3(randf_range(-0.5, 0.5), 0.1, randf_range(0.5, 1.1))
	var seconds := randf_range(0.9, 1.3)
	var kernel := house.spawn("misir_tanesi", Transform3D(Basis.from_euler(Vector3(randf(), randf(), randf()) * TAU), from))
	kernel.gravity_scale = LIGHT
	kernel.linear_damp = 0.0
	kernel.linear_velocity = (to - from) / seconds + Vector3.UP * 9.8 * LIGHT * seconds * 0.5
	kernel.angular_velocity = Vector3(randf_range(-6, 6), randf_range(-6, 6), randf_range(-6, 6))
	_kernels.append(kernel)
	Sfx.play(&"misir_pat", from, -2.0, randf_range(0.9, 1.15))
	Effects.burst(house, from, &"nokta", {count = 3, seconds = 0.4, size = 0.035, speed = 0.9, spread = 60.0, gravity = 2.0, color = Color(1.0, 0.96, 0.84)})
	# Yere konan mısır sayılmaz ama bir süre oynanır.
	kernel.create_tween().tween_callback(kernel.queue_free).set_delay(STAYS)


func _catch(kernel: Item, eaten: bool) -> void:
	if is_done or not _kernels.has(kernel) or kernel.get_contact_count() > 0:
		return
	_kernels.erase(kernel)
	var at := kernel.global_position
	if eaten or kernel.held:
		cat.mouth.drop()
	kernel.queue_free()
	Sfx.play(&"isir", at, -6.0, 1.5)
	Effects.burst(house, at, &"yildiz", {count = 5, seconds = 0.6, size = 0.045, speed = 0.8, spread = 180.0, gravity = 1.0, color = Color(1.0, 0.84, 0.44), bright = true})
	Effects.words(house, at, "%d/%d" % [count + 1, goal], Arcade.GREAT)
	add()


func end() -> void:
	if is_instance_valid(_hum):
		_hum.queue_free()


func hint() -> String:
	return key("_HINT") if _left <= 0.0 else key("_HINT2")


func focus() -> Vector3:
	return _machine.center()


func where() -> Array[Vector3]:
	return [] if _left > 0.0 else [focus()]
