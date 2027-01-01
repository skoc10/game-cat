class_name Guide
extends Node3D
## Yol gösterici: aranan şeyin üstünde zıplayan kalpli işaret ve oraya uzanan parlak pati izleri.
##
## Yerleri görevin kendisi söyler (Mission.where); kedi yürüdükçe ve görev ilerledikçe izler yenilenir. Görev bitince
## ya da değişince kapanır.

## İki iz arasındaki yol ve izlerin yolun ortasından uzaklığı (metre).
const STEP := 0.24
const SIDE := 0.05
const PRINTS := 30
const PRINT_SIZE := 0.17
## Kediden bu kadar ileride başlar; hedefe bu kadar yaklaşınca yalnız işaret kalır.
const AHEAD := 0.30
const NEAR := 0.75
## Yolun bu kadar ilerisi görüşün dışındaysa ekranın kenarında ok çıkar (metre).
const HEADING := 1.1
## Bu kadar yakındaki hedef ekranın üstünde ya da altında kalırsa ok yukarıyı ya da aşağıyı gösterir (metre).
const CLOSE_BY := 1.6
## Oku açan ve kapatan açı, yarım görüş açısının payı olarak.
const OUT_OF_SIGHT := 0.90
const IN_SIGHT := 0.62
## İzler bu kadar sürede bir yeniden hesaplanır (saniye).
const RENEW := 0.14
## Başka yerdeki hedef, ancak bu kadar daha yakınsa onun yerine geçer (metre).
const STICKY := 0.8
## Kapısından geçilecek odadaki hedef bu kadar daha uzak sayılır.
const OTHER_ROOM := 2.5
const PIN_PIXEL := 0.0009
const PIN_COLOR := Color(1.0, 0.40, 0.60)

var house: House
var cat: Cat

var _spots := Callable()
var _target := Vector3.INF
## Yolun kediden HEADING kadar ilerisi.
var _heading := Vector3.INF
var _side := 0
var _tilt := 0
var _renew := 0.0
var _time := 0.0
var _pin := Sprite3D.new()
var _prints := MultiMeshInstance3D.new()


func _ready() -> void:
	_pin.texture = UiIcon.texture(&"pin", 128.0, PIN_COLOR)
	_pin.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	_pin.fixed_size = true
	_pin.pixel_size = PIN_PIXEL
	# Aranan şey duvarın ardında da olsa işaret görünür.
	_pin.no_depth_test = true
	_pin.ignore_occlusion_culling = true
	_pin.shaded = false
	_pin.render_priority = 4
	_pin.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_pin.hide()
	add_child(_pin)
	var quad := PlaneMesh.new()
	quad.size = Vector2(PRINT_SIZE, PRINT_SIZE)
	var paint := ShaderMaterial.new()
	paint.shader = preload("res://game/world/guide_prints.gdshader")
	paint.set_shader_parameter(&"picture", preload("res://assets/textures/pati_izi.png"))
	paint.render_priority = 2
	quad.material = paint
	var many := MultiMesh.new()
	many.transform_format = MultiMesh.TRANSFORM_3D
	many.use_custom_data = true
	many.mesh = quad
	many.instance_count = PRINTS
	many.visible_instance_count = 0
	_prints.multimesh = many
	_prints.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_prints.custom_aabb = AABB(Plan.EXTENT.position, Plan.EXTENT.size)
	add_child(_prints)
	# İzler kendi yerlerinde yenilenir; iki kare arasında kaydırılmaz.
	physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF


## Görevin gösterdiği yere götürür.
func follow(mission: Mission) -> void:
	lead_to(mission.where)


## spots, gidilebilecek yerleri veren bir işlevdir; her seferinde yeniden sorulur.
func lead_to(spots: Callable) -> void:
	_spots = spots
	_target = Vector3.INF
	_look_again()


func stop() -> void:
	_spots = Callable()
	_pin.hide()
	_prints.multimesh.visible_instance_count = 0


func is_on() -> bool:
	return _spots.is_valid()


## Şu an gösterilen yer; gösterecek yer yoksa Vector3.INF.
func target() -> Vector3:
	return _target


## Aranan şeyi görmek için ekranda ne yana bakmalı: Vector2.LEFT, RIGHT, UP ya da DOWN. Görünüyorsa sıfır.
func turn() -> Vector2:
	if not _pin.visible or not _heading.is_finite():
		_side = 0
		_tilt = 0
		return Vector2.ZERO
	var camera := cat.camera
	var screen := camera.get_viewport().get_visible_rect().size
	var tall := tan(deg_to_rad(camera.fov) * 0.5)
	var away := _flat(_heading) - _flat(cat.global_position)
	var aside := _flat(cat.look_direction()).signed_angle_to(away, Vector3.UP)
	_side = 0 if away.length() < 0.35 else _beyond(-aside, atan(tall * screen.x / screen.y), _side)
	# Tepedeki rafta ya da ayağının dibinde duran şeye iz götürmez; başını kaldırması ya da eğmesi gerekir.
	var way := _pin.global_position - camera.global_position
	var flat := Vector2(way.x, way.z).length()
	_tilt = 0 if _side != 0 or flat > CLOSE_BY else _beyond(atan2(way.y, flat) - camera.global_rotation.x, atan(tall), _tilt)
	return Vector2(_side, -_tilt)


## Açı görüşün dışındaysa hangi yanda: -1, 1 ya da 0. Sınırda durunca ok yanıp sönmesin diye geç kapanır.
func _beyond(angle: float, half_view: float, before: int) -> int:
	return 0 if absf(angle) < half_view * (OUT_OF_SIGHT if before == 0 else IN_SIGHT) else int(signf(angle))


func _process(delta: float) -> void:
	if not _pin.visible:
		return
	_time += delta
	# İşaretin ucu hedefin biraz üstünde durur ve zıplar.
	_pin.offset.y = 64.0 + absf(sin(_time * 3.6)) * 26.0
	_pin.global_position = _pin.global_position.lerp(_target + Vector3.UP * 0.05, 1.0 - exp(-14.0 * delta))


func _physics_process(delta: float) -> void:
	if not _spots.is_valid():
		if _pin.visible:
			stop()
		return
	_renew -= delta
	if _renew <= 0.0:
		_renew = RENEW
		_look_again()


func _look_again() -> void:
	var before := _target
	_target = _closest(_spots.call())
	if not _target.is_finite():
		_pin.hide()
		_prints.multimesh.visible_instance_count = 0
		return
	if not _pin.visible or not before.is_finite():
		_pin.global_position = _target + Vector3.UP * 0.05
	_pin.show()
	_lay_prints()


## Kediye en yakın hedef. Gösterilmekte olan, küçük farklarla değişip durmasın diye korunur.
func _closest(places: Array) -> Vector3:
	var best := Vector3.INF
	var least := INF
	var here := house.room_at(cat.global_position)
	for place: Vector3 in places:
		var far := place.distance_to(cat.global_position)
		if house.room_at(place) != here:
			far += OTHER_ROOM
		if _target.is_finite() and place.distance_to(_target) < 0.35:
			far -= STICKY
		if far < least:
			least = far
			best = place
	return best


## İzler yolun sonundan geriye doğru dizilir; kedi yürürken yerlerinde kalırlar.
func _lay_prints() -> void:
	var many := _prints.multimesh
	var flat := _flat(_target)
	var from := _flat(cat.global_position)
	_heading = flat
	if flat.distance_to(from) < NEAR or not house.is_ready_to_walk():
		many.visible_instance_count = 0
		return
	var path := house.path_between(from, house.closest_floor(flat))
	path.append(flat)
	var whole := 0.0
	for i in path.size() - 1:
		whole += _flat(path[i]).distance_to(_flat(path[i + 1]))
	if whole > HEADING:
		_heading = _along(path, HEADING)[0]
	var space := get_world_3d().direct_space_state
	var laid := 0
	# Yolun sonundan bu kadar geride: önce uzaktakiler atlanır, kedinin önündeki PRINTS kadar iz konur.
	var index := maxi(1, ceili((whole - AHEAD - PRINTS * STEP) / STEP))
	while laid < PRINTS and whole - index * STEP > AHEAD:
		var along := whole - index * STEP
		var spot := _along(path, along)
		var way: Vector3 = spot[1]
		var side := way.cross(Vector3.UP) * SIDE * (1.0 if index % 2 == 0 else -1.0)
		var at: Vector3 = spot[0] + side
		var ray := PhysicsRayQueryParameters3D.create(at + Vector3.UP * 0.30, at + Vector3.DOWN * 0.10, Layers.HOUSE | Layers.FURNITURE)
		var hit := space.intersect_ray(ray)
		var up := Vector3.UP
		if hit and hit.position.y < 0.12:
			at.y = hit.position.y
		many.set_instance_transform(laid, Transform3D(Basis(way.cross(up), up, -way), at + up * 0.012))
		var fade := smoothstep(AHEAD, AHEAD + 0.15, along) * smoothstep(PRINTS * STEP + AHEAD, (PRINTS - 6) * STEP, along)
		many.set_instance_custom_data(laid, Color(along, fade, 0.0, 0.0))
		laid += 1
		index += 1
	many.visible_instance_count = laid


## Yolun başından bu kadar ilerideki nokta ve oradaki yön.
func _along(path: PackedVector3Array, distance: float) -> Array[Vector3]:
	var left := distance
	for i in path.size() - 1:
		var a := _flat(path[i])
		var b := _flat(path[i + 1])
		var length := a.distance_to(b)
		if length > 0.001 and (left <= length or i == path.size() - 2):
			return [a.lerp(b, minf(left / length, 1.0)), (b - a) / length]
		left -= length
	return [_flat(path[-1]), Vector3.FORWARD]


static func _flat(at: Vector3) -> Vector3:
	return Vector3(at.x, 0.0, at.z)
