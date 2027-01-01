class_name ClosetStudio
extends Node
## Dolabın iki küçük sahnesi: soldaki minderde duran kedi (önizleme) ve kart resimlerinin çekildiği stüdyo.
##
## Kart resimleri birer birer çekilir ve oyun kapanana kadar saklanır; bölüme ikinci girişte yeniden çizilmezler.
## Resimlerde oyuncunun kendi kedisi (tüyü ve gözüyle) üstünde yalnız o parçayla durur.

## Bölümlerin çekimi: kameranın yeri, baktığı yer, görüş açısı (derece), kedinin dönüşü (radyan) ve duruşu.
const SHOTS: Dictionary[StringName, Array] = {
	&"coat": [Vector3(0.56, 0.34, -0.72), Vector3(0.0, 0.180, 0.0), 27.0, 0.0, &"sit"],
	&"eyes": [Vector3(0.10, 0.30, -0.80), Vector3(0.0, 0.278, -0.09), 14.0, 0.0, &"sit"],
	&"hat": [Vector3(0.24, 0.36, -0.80), Vector3(0.0, 0.330, -0.07), 19.0, 0.0, &"sit"],
	&"neck": [Vector3(0.22, 0.25, -0.76), Vector3(0.0, 0.205, -0.07), 17.0, 0.0, &"sit"],
	&"clothes": [Vector3(0.56, 0.30, -0.66), Vector3(0.0, 0.152, 0.0), 26.0, 0.0, &"sit"],
	&"glasses": [Vector3(0.16, 0.30, -0.80), Vector3(0.0, 0.278, -0.09), 16.0, 0.0, &"sit"],
	&"back": [Vector3(0.0, 0.52, -0.80), Vector3(0.034, 0.195, 0.0), 26.5, -0.80, &"stand"],
	&"tail": [Vector3(0.10, 0.40, -0.90), Vector3(0.060, 0.275, -0.06), 19.0, 2.45, &"stand"],
	&"paws": [Vector3(0.34, 0.26, -0.78), Vector3(0.0, 0.066, -0.02), 19.0, 0.0, &"stand"],
}
## Bütün kedi: tüy bölümünde ve ad ekranında önizleme, takım yerlerinde resim. Baş sağdaki kartlara bakar.
const WHOLE: Array = [Vector3(0.0, 0.36, -1.06), Vector3(0.0, 0.176, 0.0), 32.0, -0.30, &"sit"]
const PORTRAIT: Array = [Vector3(0.42, 0.38, -0.94), Vector3(0.0, 0.213, 0.0), 28.0, 0.0, &"sit"]
## Önizlemesi karttakinden farklı olan bölümler.
const STAGE_SHOTS: Dictionary[StringName, Array] = {
	&"paws": [Vector3(0.34, 0.26, -0.78), Vector3(0.0, 0.105, -0.02), 21.0, 0.0, &"stand"],
}
## Küçük ve büyük kartların resim boyu (ClosetMenu.CARD, FEW_CARD).
const PICTURE := Vector2i(272, 206)
const BIG_PICTURE := Vector2i(340, 328)
## Önizleme kartlardan dardır; aynı genişlik sığsın diye görüş açısı bu payla büyür.
const STAGE_ROOM := 1.12
## Önizlemede gölgenin düştüğü yer (WebSun).
const STAGE_COVER := AABB(Vector3(-0.7, -0.04, -0.4), Vector3(1.1, 0.52, 1.4))
const TONED_WALL := Color(0.812, 0.753, 0.678)
## Kart resmi çekilen kedinin yeri: önizlemedekinin gölge haritasının dışında (WebSun).
const STUDIO := Vector3(5.0, 0.0, 0.0)
## Bir kart resminin çizilmesi için beklenen kare.
const SHOT_FRAMES := 2
## Saklanan resim sayısı; aşılınca en eskisi atılır.
const KEPT := 160

static var _pictures: Dictionary[String, Texture2D] = {}

var doll: CatBody
## Kedinin minderde istenen dönüşü (radyan); fareyle ve sağ çubukla değişir.
var spin := 0.0
## Farenin önizlemedeki yeri (-0.5 ile 0.5 arası); kedi ona bakar.
var mouse := Vector2.ZERO

var _stage: SubViewport
var _set: Node3D
var _table: Node3D
var _camera: Camera3D
## Tarayıcı sürümünde lambanın gölgesi (WebSun) ve boyanmış zeminin eşi (RoomLight.adapt).
var _lamp: WebSun
var _shot := WHOLE
var _target: Vector3 = WHOLE[1]
var _idle := 0.0
## Minderin yavaşça dönen yönü ve sevinince attığı tur (radyan).
var _facing := 0.0
var _whirl := 0.0
var _studio: SubViewport
var _studio_camera: Camera3D
var _model: CatBody
## Resmi çekilecekler ve çekilmekte olan: {key, look, shot, picture}.
var _queue: Array[Dictionary] = []
var _shooting := {}
var _shot_wait := 0


func _ready() -> void:
	_build_stage()
	_build_studio()


## Kendi ışığı olan küçük bir sahne. Kamera içeriye -z yönünden bakar.
static func world(size: Vector2i) -> SubViewport:
	var view := SubViewport.new()
	view.size = size
	view.own_world_3d = true
	view.transparent_bg = true
	view.msaa_3d = Viewport.MSAA_4X
	view.render_target_update_mode = SubViewport.UPDATE_DISABLED
	var around := WorldEnvironment.new()
	var air := Environment.new()
	air.background_mode = Environment.BG_COLOR
	air.background_color = Color(0.93, 0.80, 0.64)
	air.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	air.ambient_light_color = Color(1.0, 0.93, 0.85)
	air.ambient_light_energy = 0.75
	air.tonemap_mode = Environment.TONE_MAPPER_AGX
	air.tonemap_exposure = 1.30
	around.environment = air
	view.add_child(around)
	for one: Array in [[Vector3(-38, 152, 0), Color(1.0, 0.92, 0.80), 2.1, true], [Vector3(-18, -120, 0), Color(0.72, 0.84, 1.0), 0.7, false], [Vector3(-30, 20, 0), Color(1.0, 0.80, 0.62), 0.9, false]]:
		var lamp := DirectionalLight3D.new()
		lamp.rotation_degrees = one[0]
		lamp.light_color = one[1]
		lamp.light_energy = one[2]
		lamp.shadow_enabled = one[3]
		lamp.shadow_blur = 1.6
		lamp.directional_shadow_mode = DirectionalLight3D.SHADOW_ORTHOGONAL
		lamp.directional_shadow_max_distance = 3.0
		view.add_child(lamp)
		if RoomLight.is_needed() and one[3]:
			# Gölgeli lambayı gölgelendiriciler hesaplar (WebSun).
			lamp.visible = false
			view.set_meta(&"lamp", lamp)
	if RoomLight.is_needed():
		# Tarayıcıda arka planın rengi ton ayarından geçmez; geçmişi buraya yazılır.
		air.background_color = TONED_WALL
	return view


func _build_stage() -> void:
	_stage = world(Vector2i(372, 420))
	add_child(_stage)
	_set = Node3D.new()
	_stage.add_child(_set)
	# Pembe bulutun üstünde, kenarı inci dizili kabarık minder
	_table = Node3D.new()
	_set.add_child(_table)
	var cushion := MeshInstance3D.new()
	var disc := CylinderMesh.new()
	disc.top_radius = 0.205
	disc.bottom_radius = 0.205
	disc.height = 0.030
	disc.radial_segments = 96
	disc.material = _felt(Color(1.0, 0.44, 0.62))
	cushion.mesh = disc
	cushion.position.y = -0.015
	_table.add_child(cushion)
	var rim := MeshInstance3D.new()
	var ring := TorusMesh.new()
	ring.inner_radius = 0.182
	ring.outer_radius = 0.234
	ring.rings = 72
	ring.ring_segments = 20
	ring.material = _felt(Color(1.0, 0.66, 0.79))
	rim.mesh = ring
	rim.position.y = -0.014
	_table.add_child(rim)
	var pearls: Array[Transform3D] = []
	for i in 24:
		var way := Vector2.from_angle(TAU * i / 24) * 0.236
		pearls.append(Transform3D(Basis.from_scale(Vector3.ONE * 0.0105), Vector3(way.x, -0.014, way.y)))
	_balls(_table, pearls, Color(1.0, 0.90, 0.62), 0.35)
	var puffs: Array[Transform3D] = []
	for i in 15:
		var way := Vector2.from_angle(TAU * i / 15) * (0.205 + 0.020 * (i % 2))
		puffs.append(Transform3D(Basis.from_scale(Vector3(1.0, 0.86, 1.0) * (0.062 + 0.012 * ((i * 7) % 3))), Vector3(way.x, -0.082 - 0.010 * (i % 3), way.y)))
	_balls(_set, puffs, Color(1.0, 0.90, 0.96), 1.0)
	doll = preload("res://game/player/cat_body.tscn").instantiate()
	doll.pose = &"sit"
	_table.add_child(doll)
	_camera = Camera3D.new()
	_camera.near = 0.05
	_camera.cull_mask &= ~RoomLight.HOUSE_LAYER
	_stage.add_child(_camera)
	if RoomLight.is_needed():
		# Gölgeyi kürk değil, tek katmanlı eşi düşürsün (WebSun).
		doll.set_layers(Cat.BODY_LAYER)
		_lamp = WebSun.over_stage(_stage.get_meta(&"lamp"), STAGE_COVER)
		_stage.add_child(_lamp)


func _balls(parent: Node3D, places: Array[Transform3D], color: Color, rough: float) -> void:
	var made := MultiMeshInstance3D.new()
	var many := MultiMesh.new()
	var ball := SphereMesh.new()
	ball.radius = 1.0
	ball.height = 2.0
	ball.radial_segments = 24
	ball.rings = 14
	ball.material = _felt(color, rough)
	many.transform_format = MultiMesh.TRANSFORM_3D
	many.mesh = ball
	many.instance_count = places.size()
	for i in places.size():
		many.set_instance_transform(i, places[i])
	made.multimesh = many
	parent.add_child(made)


func _felt(color: Color, rough := 1.0) -> Material:
	var made := StandardMaterial3D.new()
	made.albedo_color = color
	made.roughness = rough
	return RoomLight.adapt(made)


func _build_studio() -> void:
	_studio = world(PICTURE)
	add_child(_studio)
	_model = preload("res://game/player/cat_body.tscn").instantiate()
	_model.position = STUDIO
	_studio.add_child(_model)
	# Kart resminde göz kırpmasın, soluk almasın.
	_model.set_process(false)
	_studio_camera = Camera3D.new()
	_studio_camera.near = 0.05
	_studio_camera.cull_mask &= ~RoomLight.HOUSE_LAYER
	_studio.add_child(_studio_camera)


# --- Önizleme ---

func stage_texture() -> Texture2D:
	return _stage.get_texture()


## Önizlemeyi çalıştırır. pixels: görüntünün ekrandaki gerçek boyu.
func start(pixels: Vector2i) -> void:
	_stage.size = pixels
	_run(true)


## Dolap kapanınca arkada hiçbir şey çizilmez, kedi de kımıldamaz; yarıda kalan resimlerden vazgeçilir.
func stop() -> void:
	_run(false)
	_queue.clear()
	_shooting = {}
	_studio.render_target_update_mode = SubViewport.UPDATE_DISABLED


func _run(on: bool) -> void:
	_stage.render_target_update_mode = SubViewport.UPDATE_ALWAYS if on else SubViewport.UPDATE_DISABLED
	doll.set_process(on)
	if _lamp:
		_lamp.run(on)


## Kamera bölümün baktığı yere yaklaşır, kedi o yanını döner. at_once: geçiş yapmadan.
func show_part(slot: StringName, at_once := false) -> void:
	_shot = WHOLE if slot == &"coat" else STAGE_SHOTS.get(slot, SHOTS[slot])
	spin = _shot[3]
	_idle = 0.0
	doll.pose = _shot[4]
	if at_once:
		doll.settle()
		_facing = spin
		_target = _shot[1]
		_camera.fov = _wide(_shot[2])
		_camera.look_at_from_position(_shot[0], _target)


## Kart çekimindeki görüş açısının önizlemedeki karşılığı.
func _wide(fov: float) -> float:
	if _shot == WHOLE:
		return fov
	var picture := float(PICTURE.x) / PICTURE.y
	var stage := float(_stage.size.x) / _stage.size.y
	return rad_to_deg(2.0 * atan(tan(deg_to_rad(fov) / 2.0) * picture / stage * STAGE_ROOM))


func dress(look: CatLook) -> void:
	doll.wear(look)
	_idle = 0.0


## Yeni parça takılınca kedi hafifçe zıplar; whirl: bir de kendi çevresinde döner.
func cheer(whirl := false) -> void:
	var hop := create_tween()
	hop.tween_property(doll, "position:y", 0.035, 0.12).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT)
	hop.tween_property(doll, "position:y", 0.0, 0.18).set_trans(Tween.TRANS_BOUNCE).set_ease(Tween.EASE_OUT)
	if whirl:
		_whirl = TAU
		create_tween().tween_property(self, "_whirl", 0.0, 0.9).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)


func _process(delta: float) -> void:
	if _stage.render_target_update_mode == SubViewport.UPDATE_DISABLED:
		return
	_idle += delta
	var soft := 1.0 - exp(-6.0 * delta)
	_facing = lerp_angle(_facing, spin + (0.22 * sin(_idle * 0.5) if _idle > 1.0 else 0.0), soft)
	_table.rotation.y = _facing + _whirl
	_target = _target.lerp(_shot[1], soft)
	_camera.fov = lerpf(_camera.fov, _wide(_shot[2]), soft)
	_camera.look_at_from_position(_camera.position.lerp(_shot[0], soft), _target)
	# Kedi fare imlecine bakar; kartlara bakarken de yüzü görünsün diye başını çok çevirmez. Sırtı dönükse önüne bakar.
	var turned := absf(angle_difference(_facing, 0.0)) > 1.3
	# Yakın çekimde takılan şey görünsün diye gözüyle bakar, başını az çevirir.
	var sway := 1.0 if _shot == WHOLE else 0.40
	doll.look_target = null if turned else _camera.global_position + _camera.global_basis * Vector3(mouse.x * 0.9 * sway, 0.06 - mouse.y * 0.7 * sway, -0.35)
	_take_pictures()


## Kedi döndürülürken kendiliğinden salınmaz.
func touch() -> void:
	_idle = 0.0


# --- Kart resimleri ---

func is_drawing() -> bool:
	return not _queue.is_empty() or not _shooting.is_empty()


## Bölüm ya da kedinin tüyü değişince kartların bekleyen resimlerinden vazgeçer; takımların resmi sırada kalır.
func forget_cards() -> void:
	_queue = _queue.filter(func(one: Dictionary) -> bool: return one.shot == PORTRAIT)


## Kartın resmini isteyen yere koyar; saklanan varsa hemen, yoksa sırası gelince.
func portray(slot: StringName, id: StringName, look: CatLook, picture: ClosetPhoto, big := false) -> void:
	var worn := CatLook.new()
	worn.pick(&"coat", look.picked(&"coat"))
	worn.pick(&"eyes", look.picked(&"eyes"))
	worn.pick(slot, id)
	_ask("%s/%s/%s/%s" % [slot, id, worn.picked(&"coat"), worn.picked(&"eyes")], worn, SHOTS[slot], picture, BIG_PICTURE if big else PICTURE)


## Bütün bir kılığın resmi; oyuncu onu az önce sakladığı için kartların önüne geçer.
func portray_outfit(look: CatLook, picture: ClosetPhoto) -> void:
	_ask(JSON.stringify(look.to_dict()), look, PORTRAIT, picture, PICTURE)


func _ask(key: String, look: CatLook, shot: Array, picture: ClosetPhoto, pixels: Vector2i) -> void:
	if _pictures.has(key):
		picture.texture = _pictures[key]
	else:
		var job := {key = key, look = look, shot = shot, picture = picture, pixels = pixels}
		if shot == PORTRAIT:
			_queue.push_front(job)
		else:
			_queue.append(job)


## Resimler birer birer çekilir: kedi giyinir, iki kare sonra resmi alınır.
func _take_pictures() -> void:
	if DisplayServer.get_name() == "headless":
		_queue.clear()
		return
	if _shooting:
		_shot_wait -= 1
		if _shot_wait > 0:
			return
		var made := ImageTexture.create_from_image(_studio.get_texture().get_image())
		if _pictures.size() >= KEPT:
			_pictures.erase(_pictures.keys()[0])
		_pictures[_shooting.key] = made
		if is_instance_valid(_shooting.picture):
			_shooting.picture.texture = made
		_shooting = {}
	if _queue.is_empty():
		_studio.render_target_update_mode = SubViewport.UPDATE_DISABLED
		return
	_shot_wait = SHOT_FRAMES
	_shooting = _queue.pop_front()
	var shot: Array = _shooting.shot
	_model.pose = shot[4]
	_model.wear(_shooting.look)
	_model.settle()
	_model.rotation.y = shot[3]
	_studio_camera.look_at_from_position(STUDIO + shot[0], STUDIO + shot[1])
	_studio_camera.fov = shot[2]
	if _studio.size != _shooting.pixels:
		_studio.size = _shooting.pixels
	_studio.render_target_update_mode = SubViewport.UPDATE_ALWAYS
