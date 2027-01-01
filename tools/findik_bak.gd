extends SceneTree
## Fındık'ın üstünde kıyafetlere bakmak için: her kare bir Fındık, hepsi tek sayfada.
##
## Kullanım: godot --path . --windowed --resolution 64x64 --script res://tools/findik_bak.gd -- çıktı.png [--kolon 4] [--boy 400] [--klasor /yol] <fare> ...
##   <fare>: kıyafet[+tüy][@açı][!duruş][#çekim]
##     ari+kar@30!cheer#bas   kar beyazı Fındık, arı kıyafeti, 30 derece dönük, sevinirken, başı yakından
##   açı: 0 önden, 90 sağ yanından, 180 arkadan. duruş: Findik.POSES. çekim: tam, bas, govde, ust.
##   --klasor: kıyafetler projedeki yerine bu klasördeki .glb dosyalarından okunur (içe aktarmadan bakmak için).
##   Kıyafetin yerine "ciplak" yazılırsa yalnız kendisi görünür.
## Pencere küçüktür, odağı ve fareyi almaz; işi bitince kapanır.

const SHOTS := {
	"tam": [Vector3(0.0, 0.115, 0.62), Vector3(0.0, 0.070, 0.0), 16.5],
	"bas": [Vector3(0.0, 0.130, 0.55), Vector3(0.0, 0.108, 0.0), 11.0],
	"govde": [Vector3(0.0, 0.070, 0.55), Vector3(0.0, 0.034, 0.0), 9.0],
	"ust": [Vector3(0.0, 0.50, 0.38), Vector3(0.0, 0.075, 0.0), 16.5],
}

var _view: SubViewport
var _camera: Camera3D
## Türü yazılmadı: yazılsa oyun betikleri Settings hazır olmadan derlenir ve bozuk kalır.
var _mouse: Variant
var _folder := ""


func _initialize() -> void:
	DisplayServer.window_set_flag(DisplayServer.WINDOW_FLAG_NO_FOCUS, true)
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	AudioServer.set_bus_mute(0, true)
	seed(3)
	_run.call_deferred()


func _run() -> void:
	var arguments := Array(OS.get_cmdline_user_args())
	var columns := int(_option(arguments, "--kolon", "4"))
	var size := int(_option(arguments, "--boy", "400"))
	_folder = _option(arguments, "--klasor", "")
	var out: String = arguments.pop_front()
	_view = load("res://game/ui/closet_studio.gd").world(Vector2i(size, size))
	_view.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	_view.transparent_bg = false
	root.add_child(_view)
	_camera = Camera3D.new()
	_camera.near = 0.02
	_view.add_child(_camera)
	var ground := MeshInstance3D.new()
	var plane := PlaneMesh.new()
	plane.size = Vector2(4, 4)
	var wood := StandardMaterial3D.new()
	wood.albedo_color = Color(0.93, 0.80, 0.70)
	plane.material = wood
	ground.mesh = plane
	_view.add_child(ground)
	var rows := ceili(float(arguments.size()) / columns)
	var sheet := Image.create_empty(columns * size, rows * size, false, Image.FORMAT_RGB8)
	for i in arguments.size():
		_dress(arguments[i])
		for k in 24:
			await process_frame
			RenderingServer.force_draw(false)
		var picture := _view.get_texture().get_image()
		picture.convert(Image.FORMAT_RGB8)
		sheet.blit_rect(picture, Rect2i(0, 0, size, size), Vector2i(i % columns, i / columns) * size)
	print("RESIM ", out, " ", error_string(sheet.save_png(out)))
	quit()


func _option(arguments: Array, name: String, otherwise: String) -> String:
	var at := arguments.find(name)
	if at < 0:
		return otherwise
	var value: String = arguments[at + 1]
	arguments.remove_at(at + 1)
	arguments.remove_at(at)
	return value


func _dress(what: String) -> void:
	var shot := "tam"
	var pose := "idle"
	var yaw := 0.0
	if what.contains("#"):
		shot = what.get_slice("#", 1)
		what = what.get_slice("#", 0)
	if what.contains("!"):
		pose = what.get_slice("!", 1)
		what = what.get_slice("!", 0)
	if what.contains("@"):
		yaw = float(what.get_slice("@", 1))
		what = what.get_slice("@", 0)
	if _mouse:
		_mouse.free()
	_mouse = load("res://game/world/findik.gd").new()
	_mouse.follows_save = false
	_mouse.rotation.y = deg_to_rad(-yaw)
	_view.add_child(_mouse)
	var outfit := what.get_slice("+", 0)
	if _folder and outfit != "ciplak":
		_mouse.put_on(_read(_folder.path_join(outfit + ".glb")))
	elif outfit != "ciplak":
		_mouse.wear(StringName(outfit))
	_mouse.dye(StringName(what.get_slice("+", 1) if what.contains("+") else "findik"))
	_mouse.play(StringName(pose))
	_mouse._settle()
	var view: Array = SHOTS[shot]
	_camera.look_at_from_position(view[0], view[1])
	_camera.fov = view[2]


## İçe aktarılmamış modeli okur; köşe rengini kullanmayı oyunda item_import.gd açar.
func _read(path: String) -> Node:
	var file := GLTFDocument.new()
	var state := GLTFState.new()
	file.append_from_file(path, state)
	var scene := file.generate_scene(state)
	for part: MeshInstance3D in scene.find_children("*", "MeshInstance3D", true, false):
		for i in part.mesh.get_surface_count():
			part.mesh.surface_get_material(i).vertex_color_use_as_albedo = true
	return scene
