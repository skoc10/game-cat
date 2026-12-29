extends Mission
## Havada Posta: kapıdaki posta kutusundan süzülen mektuplardan beşini yere değmeden kap.

const SLOT := Vector3(0.0, -0.14, 0.17)
const GAP := 1.9
const NEAR := 3.2
## Zarf yaprak gibi iner (metre/saniye).
const SINK := 0.42

var _box: Fixture
var _letters: Array[Item] = []
var _time := 0.0
var _next := 0.6


func _init() -> void:
	room = &"hol"


func begin() -> void:
	goal = 5
	_box = house.fixture(&"hol", "PostaKutusu")
	cat.paws.swung.connect(func() -> void:
		for letter: Item in under_paw(_letters):
			_catch(letter)
			break)
	cat.mouth.grabbed.connect(func(item: Item) -> void:
		if item in _letters:
			_catch(item))


func _physics_process(delta: float) -> void:
	if is_done:
		return
	_time += delta
	if cat.global_position.distance_to(_box.global_position) < NEAR:
		_next -= delta
		if _next <= 0.0:
			_next = GAP
			_post()
	for letter: Item in _letters.duplicate():
		if not is_instance_valid(letter):
			_letters.erase(letter)
		elif letter.get_contact_count() > 0 and letter.global_position.y < 0.9 and not letter.held:
			# Yere değen mektup kaçtı.
			letter.gravity_scale = 1.0
			_letters.erase(letter)
			letter.create_tween().tween_callback(letter.queue_free).set_delay(20.0)
		else:
			_flutter(letter)


func _post() -> void:
	var from := _box.global_transform * SLOT
	var letter := house.spawn("mektup", Transform3D(Basis(Vector3.UP, randf() * TAU), from))
	letter.gravity_scale = 0.0
	letter.can_sleep = false
	letter.set_meta(&"phase", randf() * TAU)
	letter.linear_velocity = _box.global_basis * Vector3(randf_range(-0.35, 0.35), 0.35, randf_range(0.7, 1.15))
	letter.angular_velocity = Vector3(0.0, randf_range(-2.0, 2.0), 0.0)
	_letters.append(letter)
	Sfx.play(&"mektup", from, -2.0)
	# Kutunun kulakları sallanır.
	var shake := _box.create_tween()
	for angle: float in [4.0, -3.0, 0.0]:
		shake.tween_property(_box.get_node("Model"), "rotation_degrees:z", angle, 0.07)


## Zarf bir o yana bir bu yana kayarak iner.
func _flutter(letter: Item) -> void:
	var phase: float = letter.get_meta(&"phase") + _time * 2.6
	var side := Vector3(cos(phase * 0.31), 0.0, sin(phase * 0.31))
	var wanted := side * sin(phase) * 0.55 + Vector3.DOWN * (SINK * (0.6 + 0.8 * absf(cos(phase))))
	letter.linear_velocity = letter.linear_velocity.lerp(wanted, 0.035)
	var lean := Basis(side.cross(Vector3.UP).normalized(), sin(phase) * 0.55) * Vector3.UP
	letter.angular_velocity = letter.angular_velocity.lerp(letter.global_basis.y.cross(lean) * 7.0 + Vector3.UP * 0.8, 0.15)


func _catch(letter: Item) -> void:
	if is_done or not letter in _letters:
		return
	_letters.erase(letter)
	var at := letter.center()
	if letter.held:
		cat.mouth.drop()
	letter.queue_free()
	Sfx.play(&"kagit_ac", at, -2.0, 1.2)
	Effects.hearts(house, at, 4)
	Effects.words(house, at, "%d/%d" % [count + 1, goal], Arcade.GREAT)
	add()
	if is_done:
		nine.say("N_POST")


func end() -> void:
	for letter in _letters:
		if is_instance_valid(letter):
			letter.queue_free()


func focus() -> Vector3:
	return _box.global_transform * Vector3(0.0, -0.35, 0.5)
