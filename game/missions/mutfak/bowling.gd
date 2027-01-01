extends Mission
## Elma Bowlingi (mini oyun): holdeki altı lobutu çizginin gerisinden attığın elmayla devir.

const PINS := 6
const LINE := -2.75
const FIRST := Vector3(4.625, 0.0, -5.35)
## Elmaların durduğu yer; üçü yan yanadır.
const START := Vector3(4.625, 0.0, -2.25)

var throws := 0

var _pins: Array[Item] = []
var _apples: Array[Item] = []
var _line: Node3D


func begin() -> void:
	goal = PINS
	_set_pins()
	for i in 3:
		_apples.append(house.spawn("elma", Transform3D(Basis.IDENTITY, _place(i) + Vector3.UP * 0.002)))
	_line = _draw_line()
	cat.mouth.released.connect(func(item: Item, thrown: bool) -> void:
		if thrown and _apples.has(item):
			throws += 1)
	every(0.1, _watch)


func _place(apple: int) -> Vector3:
	return START + Vector3.RIGHT * 0.28 * (apple - 1)


func _set_pins() -> void:
	for pin in _pins:
		if is_instance_valid(pin):
			pin.queue_free()
	_pins.clear()
	for row in 3:
		for i in row + 1:
			var at := FIRST + Vector3((i - row / 2.0) * 0.20, 0.0, -row * 0.18)
			_pins.append(house.spawn("lobut", Transform3D(Basis.IDENTITY, at), [Color(0.80, 0.30, 0.26), Color(0.28, 0.52, 0.56), Color(0.90, 0.64, 0.24)][row]))


func _draw_line() -> Node3D:
	var line := MeshInstance3D.new()
	var strip := BoxMesh.new()
	strip.size = Vector3(2.08, 0.003, 0.035)
	var chalk := StandardMaterial3D.new()
	chalk.albedo_color = Color(0.97, 0.95, 0.90)
	strip.material = RoomLight.adapt(chalk)
	line.mesh = strip
	line.position = Vector3(FIRST.x, 0.014, LINE)
	house.add_child(line)
	return line


func _watch() -> void:
	var down := 0
	for pin in _pins:
		if not is_instance_valid(pin) or pin.global_basis.y.y < 0.75 or pin.global_position.y > 0.4:
			down += 1
	if down > count and cat.global_position.z < LINE - 0.1 and cat.global_position.distance_to(FIRST) < 1.8:
		# Lobutları patiyle devirmek sayılmaz.
		story.retry(self)
		count = 0
		_set_pins()
		return
	set_count(down)
	for apple in _apples:
		if is_instance_valid(apple) and not apple.held and (not Plan.is_inside(apple.global_position) or apple.global_position.z < LINE and apple.linear_velocity.length() < 0.05):
			apple.global_transform = Transform3D(Basis.IDENTITY, _place(_apples.find(apple)) + Vector3.UP * 0.05)
			apple.linear_velocity = Vector3.ZERO


## Az atış iyidir; rekor büyük sayı olduğu için ters çevrilir.
func record() -> float:
	return maxf(1.0, 20.0 - throws)


func end() -> void:
	for thing: Node in _pins + _apples + [_line]:
		if is_instance_valid(thing):
			thing.create_tween().tween_callback(thing.queue_free).set_delay(6.0)


func focus() -> Vector3:
	return FIRST + Vector3.UP * 0.1


## Ağızda elma varsa çizginin gerisi, yoksa elmalar.
func where() -> Array[Vector3]:
	if cat.mouth.item in _apples:
		return [Vector3(FIRST.x, 0.12, LINE + 0.3)]
	var found: Array[Vector3] = []
	for apple in _apples:
		if is_instance_valid(apple) and not apple.held:
			found.append(apple.center())
	return found
