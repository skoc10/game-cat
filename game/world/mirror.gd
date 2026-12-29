class_name Mirror
extends MeshInstance3D
## Gerçekten yansıtan ayna. Kedinin gözünün aynadaki eşinden odaya bakan ikinci bir kamera çizer.
##
## Kedi uzaktayken ya da aynanın arkasındayken çizmez; o zaman donuk bir cam gibi durur.

## Uzaktaki ayna çizilmez (kare süresinin altıda biri); yaklaşınca yansıma yumuşakça belirir.
const RANGE := 2.2
const CLEAR := 1.85
const PIXELS := 640.0
## Tarayıcıda görüntü ham ışık değeri tutamaz: yansıma bu kadar kat koyu çizilir, camda geri açılır.
const DIM := 4.0
## Aynaların camı. Ayna kendi görüntüsünü çizerken camını görmemeli: kart, üstüne çizdiği resmi aynı anda okuyamaz.
const GLASS_LAYER := 1 << 9
## Oyuncunun önündeki patiler de aynada görünmez, yerine kedinin gövdesi görünür.
const MASK := 0xFFFFF & ~(Cat.PAWS_LAYER | GLASS_LAYER)

var cat: Cat
var daylight: Daylight
var size := Vector2.ONE

var _view: SubViewport
var _camera: Camera3D
var _paint := ShaderMaterial.new()
var _on := false


## place: aynanın yerel yeri; +Z odaya bakar. Cam bu ölçüde bir ovaldir.
static func hang(owner_fixture: Node3D, place: Transform3D, glass: Vector2) -> Mirror:
	var mirror := Mirror.new()
	mirror.size = glass
	mirror.transform = place
	var quad := QuadMesh.new()
	quad.size = glass
	mirror.mesh = quad
	mirror.layers = GLASS_LAYER
	mirror.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	owner_fixture.add_child(mirror)
	return mirror


func _ready() -> void:
	# Kedinin başı yerini aldıktan sonra hesaplanır.
	process_priority = 20
	_paint.shader = load("res://game/world/mirror.gdshader")
	material_override = _paint
	if DisplayServer.get_name() == "headless":
		set_process(false)
		return
	_view = SubViewport.new()
	_view.size = Vector2i(PIXELS * size / maxf(size.x, size.y))
	_view.msaa_3d = Viewport.MSAA_2X
	# Görüntü ham ışık değerleriyle saklanır; renk ayarı yalnızca bir kez, asıl ekranda yapılır.
	_view.use_hdr_2d = true
	_view.render_target_update_mode = SubViewport.UPDATE_DISABLED
	add_child(_view)
	_camera = Camera3D.new()
	_camera.cull_mask = MASK
	_view.add_child(_camera)
	_paint.set_shader_parameter("view", _view.get_texture())


func _process(_delta: float) -> void:
	var eye := cat.camera.global_position if cat else Vector3.ZERO
	var out := global_basis.z.normalized()
	var ahead := (eye - global_position).dot(out)
	var wanted := cat != null and ahead > 0.02 and eye.distance_to(global_position) < RANGE and is_visible_in_tree() and _in_view(eye)
	if wanted != _on:
		_switch(wanted)
	if not _on:
		return
	_paint.set_shader_parameter("ready", smoothstep(RANGE, CLEAR, eye.distance_to(global_position)))
	# Gözün aynanın öte yanındaki eşi; kamera camın içinden odaya bakar.
	var twin := eye - out * ahead * 2.0
	var up := global_basis.y.normalized()
	var right := out.cross(up)
	var window := global_position - twin
	# Yakın kesme düzlemi camın hemen önüne gelir, arkadaki duvar çizilmez.
	var near := ahead + 0.012
	var scale := near / ahead
	_camera.global_transform = Transform3D(Basis(right, up, -out), twin)
	_camera.set_frustum(size.y * scale, Vector2(window.dot(right), window.dot(up)) * scale, near, 14.0)


## Aynanın bir ucu bile kedinin görüş alanına giriyor mu? Bakılmayan ayna çizilmez.
func _in_view(eye: Vector3) -> bool:
	var way := global_position - eye
	var away := way.length()
	var reach := maxf(size.x, size.y) * 0.5
	if away <= reach:
		return true
	var window := cat.get_window().size
	var half_height := tan(deg_to_rad(cat.camera.fov) * 0.5)
	var half_view := atan(half_height * Vector2(float(window.x) / window.y, 1.0).length())
	return (-cat.camera.global_basis.z).angle_to(way) < half_view + asin(reach / away) + 0.05


func _switch(on: bool) -> void:
	_on = on
	_view.render_target_update_mode = SubViewport.UPDATE_ALWAYS if on else SubViewport.UPDATE_DISABLED
	_paint.set_shader_parameter("ready", 0.0)
	if on:
		var air := daylight.plain_air()
		if RoomLight.is_needed():
			_view.msaa_3d = WebStage.SMOOTH[Settings.quality]
			air.tonemap_exposure = 1.0 / DIM
			_paint.set_shader_parameter("bright", DIM)
		_camera.environment = air


## Şu an yansıtıyor mu? (testler ve görevler sorar)
func is_reflecting() -> bool:
	return _on
