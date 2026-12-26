class_name Lokma
extends Node3D
## Fanustaki balık: görevleri o verir, fanusa pati atılınca paniğe kapılıp ipucu söyler.
##
## Fanus kırılmaz. Her bölümde başka bir odadadır.

signal poked

const CENTER := Vector3(0.0, 0.135, 0.0)
const SWIM := 0.050
const FISH_SIZE := 1.25
const GLASS := preload("res://game/world/bowl.gdshader")
## İki kabarcık arası (saniye).
const BUBBLES: Array[float] = [3.0, 9.0]

var _fish: Node3D
var _tail: Node3D
var _fins: Array[Node3D] = []
var _water: Node3D
var _bowl: Fixture
var _time := 0.0
var _panic := 0.0
var _bubble := 4.0
var _heading := 0.0
var _watching: Node3D


func _ready() -> void:
	_bowl = (load("res://assets/house/fanus.glb") as PackedScene).instantiate()
	add_child(_bowl)
	_water = (load("res://assets/house/su.glb") as PackedScene).instantiate()
	add_child(_water)
	_fish = (load("res://assets/house/lokma.glb") as PackedScene).instantiate()
	add_child(_fish)
	_fish.scale = Vector3.ONE * FISH_SIZE
	_clear(_bowl, &"cam_seffaf", Color(0.84, 0.94, 0.97), 0.03, 0.62)
	_clear(_water, &"su", Color(0.42, 0.74, 0.86), 0.10, 0.34)
	_tail = _fish.find_child("kuyruk")
	for name: String in ["yuzgec_sag", "yuzgec_sol"]:
		_fins.append(_fish.find_child(name))
	_bowl.swatted.connect(func(_at: Vector3, _normal: Vector3, _direction: Vector3) -> void:
		panic()
		poked.emit())


## Modelin düz saydam boyasının yerine ortası berrak camı koyar; yoksa balık pusun arkasında kalır.
func _clear(model: Node, paint: StringName, tint: Color, middle: float, edge: float) -> void:
	var glass := ShaderMaterial.new()
	glass.shader = GLASS
	glass.set_shader_parameter(&"tint", tint)
	glass.set_shader_parameter(&"middle", middle)
	glass.set_shader_parameter(&"edge", edge)
	for part: MeshInstance3D in model.find_children("*", "MeshInstance3D", true, false):
		for i in part.mesh.get_surface_count():
			if part.mesh.surface_get_material(i).resource_name == paint:
				part.set_surface_override_material(i, glass)


## Balığın gözlediği kedi.
func watch(cat: Node3D) -> void:
	_watching = cat


func panic(seconds := 1.6) -> void:
	_panic = seconds
	Sfx.play(&"lokma_panik", global_position + CENTER, -2.0)
	Sfx.play(&"su_sicra", global_position + CENTER, -9.0)
	Effects.splash(get_parent(), global_position + Vector3.UP * 0.26, 14)


func move_to(place: Transform3D) -> void:
	global_transform = place
	reset_physics_interpolation()


func _process(delta: float) -> void:
	_panic = maxf(0.0, _panic - delta)
	_time += delta * (6.0 if _panic > 0.0 else 1.0)
	var at := CENTER + Vector3(cos(_time * 0.7) * SWIM, sin(_time * 1.3) * 0.018, sin(_time * 0.7) * SWIM)
	var heading := atan2(-sin(_time * 0.7), cos(_time * 0.7))
	var near := is_instance_valid(_watching) and _panic <= 0.0 and _watching.global_position.distance_to(global_position) < 1.6
	if near:
		# Kedi yaklaşınca durup ona bakar.
		var look := global_transform.affine_inverse() * (_watching.global_position + Vector3.UP * 0.2)
		heading = atan2(look.x, look.z)
		at = CENTER + Vector3(sin(heading) * 0.035, sin(_time * 1.6) * 0.008, cos(heading) * 0.035)
	_heading = lerp_angle(_heading, heading, 1.0 - exp(-5.0 * delta))
	_fish.position = _fish.position.lerp(at, 1.0 - exp(-(9.0 if _panic > 0.0 else 3.0) * delta))
	_fish.rotation = Vector3(sin(_time * 1.1) * 0.08, _heading, 0.0)
	var beat := _time * (9.0 if _panic > 0.0 else 7.0)
	if _tail:
		_tail.rotation.y = sin(beat) * (0.75 if _panic > 0.0 else 0.38)
	for i in _fins.size():
		if _fins[i]:
			_fins[i].rotation.z = sin(beat * 0.8 + i * PI) * 0.35
	_bubble -= delta * (5.0 if _panic > 0.0 else 1.0)
	if _bubble <= 0.0:
		_bubble = randf_range(BUBBLES[0], BUBBLES[1])
		Sfx.play(&"kabarcik", global_position + CENTER, -12.0)
		Effects.burst(self, _fish.global_position + Vector3.UP * 0.02, &"baloncuk", {
			count = 4, seconds = 0.7, size = 0.011, speed = 0.05, spread = 25.0, gravity = -0.10, delay = 0.6})
	_water.scale.y = 1.0 + sin(_time * 2.1) * (0.03 if _panic > 0.0 else 0.006)
