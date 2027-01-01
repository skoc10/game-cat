extends Mission
## Yumak Felaketi: yumağı üç sandalyenin çevresinde dolaştır. İp yumağın geçtiği yolda kalır.

const YARN := "salon/Yumak"
const CHAIRS := ["Sandalye1", "Sandalye2", "Sandalye3", "Sandalye4"]
## Sandalyeye bundan uzakta dönmek sayılmaz (metre). Masanın çevresindeki bir tur sandalyeleri de sarar.
const NEAR := 2.7
const FULL_TURN := TAU * 0.86

var _thread: Thread3D
var _angles := {}
var _turned := {}
var _wound: Array[String] = []


func begin() -> void:
	goal = 3
	prepare([YARN])
	_thread = Thread3D.new()
	_thread.color = house.item(YARN).tint
	house.add_child(_thread)
	every(0.05, _follow)


func end() -> void:
	# İp bir süre yerde kalır, sonra toplanır.
	_thread.create_tween().tween_callback(_thread.queue_free).set_delay(45.0)


func _follow() -> void:
	var yarn := house.item(YARN)
	if yarn == null:
		prepare([YARN])
		return
	var at := yarn.center()
	_thread.reach_to(at)
	for name: String in CHAIRS:
		var away := at - house.fixture(&"salon", name).global_position
		var flat := Vector2(away.x, away.z)
		if flat.length() > NEAR:
			_angles.erase(name)
			_turned[name] = 0.0
			continue
		var angle := flat.angle()
		if _angles.has(name):
			_turned[name] = _turned.get(name, 0.0) + wrapf(angle - _angles[name], -PI, PI)
		_angles[name] = angle
		if absf(_turned.get(name, 0.0)) >= FULL_TURN and not _wound.has(name):
			_wound.append(name)
			Sfx.play(&"kagit_vur", at, -6.0, 0.8)
			add()


## Yumağın yanındaysa sıradaki sandalyeler, değilse yumak.
func where() -> Array[Vector3]:
	var yarn := house.item(YARN)
	if yarn and cat.global_position.distance_to(yarn.center()) > 0.8:
		return [yarn.center()]
	var found: Array[Vector3] = []
	for name: String in CHAIRS:
		if not _wound.has(name):
			found.append(house.fixture(&"salon", name).global_position + Vector3.UP * 0.25)
	return found
