extends SceneTree
## Kedinin üstünde kıyafetlere bakmak için: her kare bir kedi, hepsi tek sayfada.
##
## Kullanım: godot --path . --windowed --resolution 64x64 --script res://tools/kedi_bak.gd -- çıktı.png [--kolon 4] [--boy 400] <kedi> ...
##   <kedi>: yuva.parça[+yuva.parça...][@açı][#çekim][!duruş]
##     hat.tac+coat.krem@30#hat!sit   krem kedi, altın taç, 30 derece dönük, şapka yakından, oturuyor
##   açı: 0 önden, 90 sağ yanından, 180 arkadan. çekim: dolaptaki yakın çekimler ya da "tam". duruş: CatBody.POSES.
##   pati: ile başlarsa kedinin gözünden kendi patileri görünür (pati:paws.eldiven+coat.krem).
## Pencere küçüktür, odağı ve fareyi almaz; işi bitince kapanır.

const SHOTS := {
	"tam": [Vector3(0.0, 0.34, -1.12), Vector3(0.0, 0.165, 0.0), 25.0],
	"coat": [Vector3(0.0, 0.34, -1.02), Vector3(0.0, 0.175, 0.0), 25.0],
	"eyes": [Vector3(0.0, 0.30, -0.92), Vector3(0.0, 0.278, -0.18), 11.0],
	"hat": [Vector3(0.0, 0.40, -0.92), Vector3(0.0, 0.335, -0.18), 21.0],
	"neck": [Vector3(0.0, 0.25, -0.86), Vector3(0.0, 0.195, -0.13), 17.0],
	"clothes": [Vector3(0.0, 0.30, -0.90), Vector3(0.0, 0.140, 0.0), 24.0],
	"glasses": [Vector3(0.0, 0.30, -0.92), Vector3(0.0, 0.278, -0.18), 14.0],
	"back": [Vector3(0.0, 0.42, -0.90), Vector3(0.0, 0.215, 0.0), 24.0],
	"tail": [Vector3(0.0, 0.34, -0.90), Vector3(0.0, 0.180, 0.12), 26.0],
	"paws": [Vector3(0.0, 0.20, -0.80), Vector3(0.0, 0.050, 0.0), 20.0],
	"ust": [Vector3(0.0, 0.95, -0.35), Vector3(0.0, 0.16, 0.0), 24.0],
	"alt": [Vector3(0.0, -0.30, -0.80), Vector3(0.0, 0.14, 0.0), 26.0],
}

var _view: SubViewport
var _camera: Camera3D
var _turn := Node3D.new()
## Türü yazılmadı: yazılsa oyun betikleri Settings hazır olmadan derlenir ve bozuk kalır.
var _body: Variant
var _air: Environment
## Birinci şahıstaki iki pati ve üstleri (PawCoat)
var _arms: Array[Node3D] = []
var _coats: Array = []


func _initialize() -> void:
	DisplayServer.window_set_flag(DisplayServer.WINDOW_FLAG_NO_FOCUS, true)
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	AudioServer.set_bus_mute(0, true)
	seed(3)
	_run.call_deferred()


func _run() -> void:
	var arguments := Array(OS.get_cmdline_user_args())
	var columns := int(_option(arguments, "--kolon", 4))
	var size := int(_option(arguments, "--boy", 400))
	var out: String = arguments.pop_front()
	_build(size)
	var rows := ceili(float(arguments.size()) / columns)
	var sheet := Image.create_empty(columns * size, rows * size, false, Image.FORMAT_RGB8)
	for i in arguments.size():
		await _dress(arguments[i])
		for k in 4:
			await process_frame
			RenderingServer.force_draw(false)
		var picture := _view.get_texture().get_image()
		picture.convert(Image.FORMAT_RGB8)
		sheet.blit_rect(picture, Rect2i(0, 0, size, size), Vector2i(i % columns, i / columns) * size)
	print("RESIM ", out, " ", error_string(sheet.save_png(out)))
	quit()


func _option(arguments: Array, name: String, otherwise: float) -> float:
	var at := arguments.find(name)
	if at < 0:
		return otherwise
	var value := float(arguments[at + 1])
	arguments.remove_at(at + 1)
	arguments.remove_at(at)
	return value


## Aynanın önündeki gibi sıcak bir oda ışığı; dolabın kendi sahnesi ClosetStudio içindedir.
func _build(size: int) -> void:
	_view = SubViewport.new()
	_view.size = Vector2i(size, size)
	_view.own_world_3d = true
	_view.msaa_3d = Viewport.MSAA_4X
	_view.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	root.add_child(_view)
	var world := WorldEnvironment.new()
	_air = Environment.new()
	_air.background_mode = Environment.BG_COLOR
	_air.background_color = Color(0.93, 0.80, 0.64)
	_air.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	_air.ambient_light_color = Color(1.0, 0.93, 0.85)
	_air.ambient_light_energy = 0.75
	_air.tonemap_mode = Environment.TONE_MAPPER_AGX
	_air.tonemap_exposure = 1.30
	world.environment = _air
	_view.add_child(world)
	for one: Array in [[Vector3(-38, 152, 0), Color(1.0, 0.92, 0.80), 2.1, true], [Vector3(-18, -120, 0), Color(0.72, 0.84, 1.0), 0.7, false], [Vector3(-30, 20, 0), Color(1.0, 0.80, 0.62), 0.9, false]]:
		var lamp := DirectionalLight3D.new()
		lamp.rotation_degrees = one[0]
		lamp.light_color = one[1]
		lamp.light_energy = one[2]
		lamp.shadow_enabled = one[3]
		lamp.light_angular_distance = 2.0
		lamp.directional_shadow_mode = DirectionalLight3D.SHADOW_ORTHOGONAL
		lamp.directional_shadow_max_distance = 3.0
		_view.add_child(lamp)
	var ground := MeshInstance3D.new()
	var plane := PlaneMesh.new()
	plane.size = Vector2(8, 8)
	var wood := StandardMaterial3D.new()
	wood.albedo_color = Color(0.93, 0.80, 0.70)
	wood.roughness = 0.9
	plane.material = wood
	ground.mesh = plane
	_view.add_child(ground)
	_view.add_child(_turn)
	_body = load("res://game/player/cat_body.tscn").instantiate()
	_turn.add_child(_body)
	_body.set_process(false)
	for side: int in [1, -1]:
		var arm: Node3D = load("res://assets/cat/pati.glb").instantiate()
		_view.add_child(arm)
		_arms.append(arm)
		var fur: MultiMeshInstance3D = load("res://game/player/fur.gd").grow(arm.find_child("kurk"))
		_coats.append(load("res://game/player/paw_coat.gd").new(arm, fur, side))
		# Paws._pose ile aynı: omuzdan patinin ucuna
		var tip := Vector3(0.078 * side, 0.5 - 0.108, -0.19)
		var back := (Vector3(0.062 * side, 0.5 - 0.185, 0.06) - tip).normalized()
		var right := Vector3.UP.cross(back).normalized()
		arm.transform = Transform3D(Basis(right, back.cross(right), back), tip)
	_camera = Camera3D.new()
	_camera.near = 0.02
	_view.add_child(_camera)


func _dress(what: String) -> void:
	var own := what.begins_with("pati:")
	what = what.trim_prefix("pati:")
	_turn.visible = not own
	for arm in _arms:
		arm.visible = own
	var pose := "stand"
	var shot := "tam"
	var yaw := 0.0
	if what.contains("!"):
		pose = what.get_slice("!", 1)
		what = what.get_slice("!", 0)
	if what.contains("#"):
		shot = what.get_slice("#", 1)
		what = what.get_slice("#", 0)
	if what.contains("@"):
		yaw = float(what.get_slice("@", 1))
		what = what.get_slice("@", 0)
	var look: Variant = load("res://game/player/cat_look.gd").new()
	for part in what.split("+", false):
		look.pick(StringName(part.get_slice(".", 0)), StringName(part.get_slice(".", 1)))
	if own:
		for coat in _coats:
			coat.wear(look)
		_camera.look_at_from_position(Vector3(0, 0.5, 0), Vector3(0, 0.5 - 0.10, -0.20))
		_camera.fov = 62.0
		return
	_body.wear(look)
	_body.pose = StringName(pose)
	_body.settle()
	var view: Array = SHOTS[shot]
	# Kedi, bakılan yerin çevresinde döner; kare hep ona bakar.
	var spin := Basis(Vector3.UP, deg_to_rad(yaw))
	_turn.transform = Transform3D(spin, (view[1] - spin * view[1]) * Vector3(1, 0, 1))
	_camera.look_at_from_position(view[0], view[1])
	_camera.fov = view[2]
