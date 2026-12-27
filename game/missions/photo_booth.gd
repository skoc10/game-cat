class_name PhotoBooth
extends Node
## Biten her görevin fotoğrafını çeker. Final odasının duvarını oyuncunun kendi yaramazlıkları süsler.

const SIZE := Vector2i(480, 360)
## Fotoğrafı çeken kameranın gördükleri: oda ve kedinin gövdesi; oyuncunun önündeki patiler görünmez.
const MASK := 0xFFFFF & ~Cat.PAWS_LAYER
const DISTANCES: Array[float] = [1.55, 1.15, 0.80, 0.55]

var cat: Cat

var _view: SubViewport
var _camera: Camera3D
var _busy := false


func _ready() -> void:
	_view = SubViewport.new()
	_view.size = SIZE
	_view.render_target_update_mode = SubViewport.UPDATE_DISABLED
	add_child(_view)
	_camera = Camera3D.new()
	_camera.fov = 52.0
	_camera.near = 0.03
	_camera.cull_mask = MASK
	_view.add_child(_camera)
	if RoomLight.is_needed():
		# Tarayıcıda evin havası her görüntüde aynıdır. Biçim de ekrandakinin aynısı olunca ekran kartı hiçbir
		# malzemeyi bir de fotoğraf için hazırlamaz; yoksa ilk fotoğrafta oyun donar.
		_view.use_hdr_2d = true
		return
	_view.msaa_3d = Viewport.MSAA_4X
	var air := Environment.new()
	air.background_mode = Environment.BG_COLOR
	air.background_color = Color(0.72, 0.84, 0.95)
	air.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	air.ambient_light_color = Color(1.0, 0.93, 0.85)
	air.ambient_light_energy = 0.85
	air.tonemap_mode = Environment.TONE_MAPPER_AGX
	air.tonemap_exposure = 1.25
	_camera.environment = air


static func path_of(id: StringName) -> String:
	return Save.photo_folder.path_join("%s.jpg" % id)


## Kedinin yandan, işin olduğu yere doğru bir karesini çeker.
func snap(id: StringName, focus: Vector3) -> void:
	if _busy or DisplayServer.get_name() == "headless":
		return
	_busy = true
	Sfx.ui(&"deklansor", -12.0)
	_aim(focus)
	if RoomLight.is_needed():
		_view.msaa_3d = WebStage.SMOOTH[Settings.quality]
	_view.render_target_update_mode = SubViewport.UPDATE_ONCE
	RenderingServer.frame_post_draw.connect(_develop.bind(path_of(id)), CONNECT_ONE_SHOT)


func _develop(path: String) -> void:
	_busy = false
	var image := _view.get_texture().get_image()
	if image == null or image.is_empty():
		return
	image.convert(Image.FORMAT_RGB8)
	DirAccess.make_dir_recursive_absolute(path.get_base_dir())
	image.save_jpg(path, 0.86)


## Kediyi ve işi birlikte gören, araya duvar girmeyen bir yer arar.
func _aim(focus: Vector3) -> void:
	var middle := cat.global_position + Vector3.UP * 0.17
	if focus.distance_to(middle) < 1.6:
		middle = middle.lerp(focus, 0.35)
	var forward := cat.look_direction().slide(Vector3.UP).normalized()
	var space := cat.get_world_3d().direct_space_state
	var best := middle + Vector3(0.0, 0.5, 0.8)
	var best_score := -1.0
	for turn: float in [38.0, -38.0, 75.0, -75.0, 110.0, -110.0, 150.0, -150.0]:
		for distance in DISTANCES:
			var way := (forward.rotated(Vector3.UP, deg_to_rad(turn)) + Vector3.UP * 0.42).normalized()
			var query := PhysicsRayQueryParameters3D.create(middle, middle + way * (distance + 0.12), Layers.HOUSE | Layers.FURNITURE)
			if not space.intersect_ray(query).is_empty():
				continue
			var score := distance - absf(turn) * 0.004
			if score > best_score:
				best_score = score
				best = middle + way * distance
			break
	_camera.look_at_from_position(best, middle)
