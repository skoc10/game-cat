class_name WebSun
extends SubViewport
## Tarayıcı sürümünde yönlü bir ışığın gölgesi: ışığın gözünden bakan bir kamera, gördüğü uzaklığı bir haritaya yazar;
## gölgelendiriciler hangi noktanın ışık gördüğünü oradan okur (room_light.gdshaderinc).
##
## Motorun kendi gölgesi tarayıcıda kullanılamaz: gölgeli ışığı ekran rengiyle toplar, vurduğu yer bembeyaz olur.
## Bu görüntü haritanın okunan kopyasıdır (web_sun_copy.gdshader), harita içindeki ikinci görüntüde çizilir.

## Evin güneşi: ev ve çevresindeki bahçe şeridi. Çatının ve ağaçların tepesi de gölge düşürsün diye güneşe doğru
## pay eklenir (metre).
const HOUSE := AABB(Plan.EXTENT.position + Vector3(-1.6, -0.2, -1.6), Plan.EXTENT.size + Vector3(3.2, 0.6, 3.2))
const ABOVE := 4.0
const PIXELS: Array[Vector2i] = [Vector2i(1536, 768), Vector2i(2560, 1280), Vector2i(3072, 1536)]
## Derinliği renge yazan levhanın katmanı. Öteki kameralar ilk yirmi katmana bakar, bunu görmez.
const OWN_LAYER := 1 << 20
## Evin güneşinin gördüğü katman: kabuk, bahçe ve pencerelerden giren ışık demetlerindeki şeyler. Güneş başka yere
## ulaşamaz; evdeki yüzlerce eşyanın hepsini haritaya çizmek kareyi iki katına çıkarırdı.
const LIT_LAYER := 1 << 22
## Demet pencereden bu kadar geniştir ve cama göre bu kadar dışarıdan başlar (metre): pervaz, perde, yumuşak gölge.
const SPARE := 0.12
const OUTSIDE := 0.35
## Açılışta kedinin oturduğu kapı önü.
const DOORSTEP := AABB(Plan.FRONT_DOOR + Vector3(-1.6, -0.4, -0.1), Vector3(3.4, 3.2, 3.0))

var light: DirectionalLight3D
## Genel gölgelendirici değişkenlerinin ön adı: sun_map, sun_view…
var key := "sun"
## Haritaya giren yer ve ışığa doğru eklenen pay.
var cover := HOUSE
var above := ABOVE
## Evin pencereleri; boşsa kamera her şeyi çizer.
var windows: Array[AreaLight3D] = []
## Her zaman gölge düşüren kabuk ve bahçe.
var shell: Node

var _map := SubViewport.new()
var _eye := Camera3D.new()
var _shown := Basis(Vector3.ZERO, Vector3.ZERO, Vector3.ZERO)
var _beams: Array[Array] = []
## Her demette o an bulunan şeyler ve her birinin kaç demette olduğu (nesne numarası → sayı).
var _inside: Array[Dictionary] = []
var _count := {}
var _always := {}
var _next := 0


## Evin güneşi. openings sonradan dolabilir; ilk karede okunur.
static func over_house(sun: DirectionalLight3D, openings: Array[AreaLight3D]) -> WebSun:
	var made := WebSun.new()
	made.light = sun
	made.windows = openings
	made.match_quality(Settings.quality)
	return made


## Küçük bir sahnenin lambası (kıyafet dolabı).
static func over_stage(lamp: DirectionalLight3D, place: AABB) -> WebSun:
	var made := WebSun.new()
	made.light = lamp
	made.key = "lamp"
	made.cover = place
	made.above = 0.2
	made._fit(Vector2i(768, 768))
	return made


func _ready() -> void:
	disable_3d = true
	render_target_update_mode = SubViewport.UPDATE_ALWAYS
	# Harita kopyanın içindedir ki motor önce onu çizsin.
	_map.debug_draw = Viewport.DEBUG_DRAW_UNSHADED
	_map.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	_map.positional_shadow_atlas_size = 0
	add_child(_map)
	_eye.projection = Camera3D.PROJECTION_ORTHOGONAL
	_eye.cull_mask = OWN_LAYER | LIT_LAYER
	if key != "sun":
		_eye.cull_mask |= 0xFFFFF & ~(Cat.PAWS_LAYER | Cat.BODY_LAYER | RoomLight.HOUSE_LAYER)
	_eye.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	var air := Environment.new()
	air.background_mode = Environment.BG_COLOR
	air.background_color = Color.BLACK
	air.tonemap_mode = Environment.TONE_MAPPER_LINEAR
	_eye.environment = air
	_map.add_child(_eye)
	var writer := MeshInstance3D.new()
	var quad := QuadMesh.new()
	quad.size = Vector2(2.0, 2.0)
	writer.mesh = quad
	var paint := ShaderMaterial.new()
	paint.shader = preload("res://game/world/web_sun.gdshader")
	writer.material_override = paint
	writer.layers = OWN_LAYER
	writer.extra_cull_margin = 1000.0
	writer.position.z = -1.0
	_eye.add_child(writer)
	var sheet := TextureRect.new()
	sheet.texture = _map.get_texture()
	sheet.set_anchors_preset(Control.PRESET_FULL_RECT)
	var copier := ShaderMaterial.new()
	copier.shader = preload("res://game/world/web_sun_copy.gdshader")
	sheet.material = copier
	add_child(sheet)
	_tell("map", get_texture())


## Önizleme kapalıyken harita çizilmez.
func run(on: bool) -> void:
	render_target_update_mode = SubViewport.UPDATE_ALWAYS if on else SubViewport.UPDATE_DISABLED
	_map.render_target_update_mode = render_target_update_mode
	set_process(on)
	if on:
		# Aynı lambanın değerlerini bu arada başka bir küçük sahne yazmış olabilir.
		_tell("map", get_texture())
		_shown = Basis(Vector3.ZERO, Vector3.ZERO, Vector3.ZERO)


func match_quality(quality: int) -> void:
	_fit(PIXELS[quality])
	_shown = Basis(Vector3.ZERO, Vector3.ZERO, Vector3.ZERO)


func _fit(pixels: Vector2i) -> void:
	size = pixels
	_map.size = pixels


func _tell(name: String, value: Variant) -> void:
	RenderingServer.global_shader_parameter_set(StringName("%s_%s" % [key, name]), value)


func _process(_delta: float) -> void:
	var color := light.light_color.srgb_to_linear() * light.light_energy
	_tell("light", Vector3(color.r, color.g, color.b))
	if light.global_basis != _shown:
		_shown = light.global_basis
		_aim()
	elif _beams:
		# Her karede bir demete bakılır; fırlayan bir şey en geç sekizinci karede gölge düşürmeye başlar.
		_next = (_next + 1) % _beams.size()
		_look_into(_next)


## Kamerayı ışığın yönüne çevirir ve görüşünü yere sığdırır.
func _aim() -> void:
	var basis := _shown.orthonormalized()
	var low := Vector3.INF
	var high := -Vector3.INF
	for i in 8:
		var corner := cover.get_endpoint(i) * basis
		low = low.min(corner)
		high = high.max(corner)
	high.z += above
	var shape := float(size.x) / size.y
	var tall := maxf(high.y - low.y, (high.x - low.x) / shape)
	var deep := high.z - low.z
	_eye.size = tall
	_eye.near = 0.05
	_eye.far = deep + 0.05
	_eye.global_transform = Transform3D(basis, basis * Vector3((low.x + high.x) * 0.5, (low.y + high.y) * 0.5, high.z + 0.05))
	var to_map := Projection(Vector4(1.0 / (tall * shape), 0.0, 0.0, 0.0), Vector4(0.0, -1.0 / tall, 0.0, 0.0), Vector4(0.0, 0.0, 1.0 / deep, 0.0),
			Vector4(0.5, 0.5, 1.0 + 0.05 / deep, 1.0))
	_tell("view", to_map * Projection(_eye.global_transform.affine_inverse()))
	_tell("way", Vector4(basis.z.x, basis.z.y, basis.z.z, tan(deg_to_rad(light.light_angular_distance))))
	_tell("scale", Vector4(size.x, size.y, tall / size.y, deep))
	if shell:
		_mark_shell()
		_find_beams(basis.z)


func _mark_shell() -> void:
	for part: GeometryInstance3D in shell.find_children("*", "GeometryInstance3D", true, false):
		if part.cast_shadow != GeometryInstance3D.SHADOW_CASTING_SETTING_OFF:
			part.layers |= LIT_LAYER
			_always[part.get_instance_id()] = true


# --- Işık demetleri ---

## Her pencereden giren ışığın dolaştığı yeri düzlemlerle çevirir. way: güneşe bakan yön.
func _find_beams(way: Vector3) -> void:
	_beams = [Geometry3D.build_box_planes(DOORSTEP.size * 0.5)]
	for i in _beams[0].size():
		var side: Plane = _beams[0][i]
		_beams[0][i] = Plane(side.normal, side.d + side.normal.dot(DOORSTEP.get_center()))
	for window in windows:
		var out := window.global_basis.z
		if out.dot(way) < 0.03:
			continue
		var at := window.global_position
		var half := window.area_size * 0.5 + Vector2.ONE * SPARE
		var beam: Array[Plane] = [Plane(out, out.dot(at) + OUTSIDE), Plane(Vector3.DOWN, 0.3), Plane(-out, 7.0 - out.dot(at))]
		for edge: Array in [[window.global_basis.x, half.x, window.global_basis.y], [window.global_basis.y, half.y, window.global_basis.x]]:
			var normal: Vector3 = edge[2].cross(way).normalized()
			if normal.dot(edge[0]) < 0.0:
				normal = -normal
			beam.append(Plane(normal, normal.dot(at + edge[0] * edge[1])))
			beam.append(Plane(-normal, -normal.dot(at - edge[0] * edge[1])))
		_beams.append(beam)
	while _inside.size() < _beams.size():
		_inside.append({})
	for i in _inside.size():
		_look_into(i)


func _look_into(which: int) -> void:
	var now := {}
	if which < _beams.size():
		for id in RenderingServer.instances_cull_convex(_beams[which], find_world_3d().scenario):
			now[id] = true
	var before := _inside[which]
	for id: int in now:
		if not before.has(id):
			_count[id] = _count.get(id, 0) + 1
			if _count[id] == 1:
				_light(id, true)
	for id: int in before:
		if not now.has(id):
			_count[id] -= 1
			if _count[id] == 0:
				_count.erase(id)
				_light(id, false)
	_inside[which] = now


func _light(id: int, on: bool) -> void:
	var one := instance_from_id(id) as GeometryInstance3D
	if one and one.cast_shadow != GeometryInstance3D.SHADOW_CASTING_SETTING_OFF and one.layers != LIT_LAYER and not _always.has(id):
		one.layers = one.layers | LIT_LAYER if on else one.layers & ~LIT_LAYER
