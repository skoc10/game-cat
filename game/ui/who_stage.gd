class_name WhoStage
extends SubViewport
## Ev arkadaşı seçiminin sahnesi: peluş kilimin üstünde Nine ile Mina, ayaklarının dibinde kedi.
##
## Burada yalnızca oyunculuk vardır (yürüme, el sallama, dönme, kedinin zıplaması); kartlar, yazılar ve seçimin
## kendisi WhoMenu'dedir. Kamera +Z'dedir, kişiler ona dönük durur; ekranın sağı +X'tir.

const BODY := preload("res://game/nine/nine_body.tscn")
const SPOTS: Dictionary[StringName, Vector3] = {&"nine": Vector3(-0.80, 0.0, 0.0), &"mina": Vector3(0.80, 0.0, 0.0)}
## Kedinin oturduğu yer, yanındaki kişiye göre; iç tarafta ve biraz öndedir.
const CAT_SPOT := Vector3(0.36, 0.0, 0.34)
## Kıyafet ekranında kişiyle yan yana oturur; daha öndeyken patileri kartların arkasında kalıyordu.
const CAT_BESIDE := Vector3(0.46, 0.0, 0.04)
const EYE := Vector3(0.0, 1.70, 6.90)
const AIM := Vector3(0.0, 0.570, 0.0)
const FOV := 21.6
## Kıyafet ekranında kamera bu kadar yükselir (m): kişi aşağı iner, uzun kulaklarla şapkalar yazıların altında kalır.
const RISE := 0.112
## Kişilerin yürüyüş hızı (m/s), dönüşün, takım değiştirirken kendi çevresinde dönmenin ve kedinin zıplayışının süresi.
const WALK := 1.75
const TWIRL := 0.78
const LEAP := 0.46
## Gölgenin düştüğü yer (WebSun).
const COVER := AABB(Vector3(-1.55, -0.06, -1.1), Vector3(3.1, 1.80, 2.4))
## Kart resmi çekilen kişinin yeri, resmin boyu (piksel), resme sığan yükseklik ve resmin üst kenarı (m). En uzun kulak
## ve şapka da sığar; bütün takımlar aynı yerden çekilir ki yüzler kartlarda aynı hizada dursun.
const STUDIO := Vector3(40.0, 0.0, 0.0)
const PICTURE := Vector2i(256, 278)
const PORTRAIT := 0.72
const PORTRAIT_TOP: Dictionary[StringName, float] = {&"nine": 1.590, &"mina": 1.677}
## Albümdeki resimlerin arasında kalan boşluk (piksel): kart küçülürken komşu resmin kenarı karışmaz.
const GAP := 8

var camera := Camera3D.new()
## Bakışların gittiği yer: farenin ekrandaki yeri, ortası (0, 0), kenarları 1.
var pointer := Vector2.ZERO

var _people: Dictionary[StringName, NineBody] = {}
## Kişilerin yürüdüğü yer, elle çevrilme açısı ve kendi çevresinde dönüşünden kalan süre.
var _goals: Dictionary[StringName, Vector3] = {}
var _spins: Dictionary[StringName, float] = {}
var _twirls: Dictionary[StringName, float] = {}
## Dönüşün yarısında giyilecek takım; -1 yok.
var _next: Dictionary[StringName, int] = {}
var _cat: CatBody
var _cat_from := Vector3.ZERO
var _cat_to := Vector3.ZERO
var _leap := 1.0
## Öne çıkan kişi.
var _star: StringName = &"nine"
## Kart resimlerinin yan yana durduğu tek doku, resimlerin çekildiği yer ve çekilen kareyi albüme basan damga.
var _album: SubViewport
var _studio: SubViewport
var _studio_camera: Camera3D
var _stamp: TextureRect
var _model: NineBody
## Çekilecek resimler: [kişi, takım].
var _queue: Array[Array] = []
var _rise := 0.0


## Sahnenin ve kart resimlerinin gösterildiği yerin malzemesi (who_tone.gdshader). small: resim küçültülerek gösterilir.
static func tone(small := false) -> ShaderMaterial:
	var made := ShaderMaterial.new()
	made.shader = preload("res://game/ui/who_tone.gdshader")
	made.set_shader_parameter(&"small", small)
	return made


func _ready() -> void:
	own_world_3d = true
	transparent_bg = true
	msaa_3d = Viewport.MSAA_4X
	render_target_update_mode = SubViewport.UPDATE_ALWAYS
	physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	_light()
	add_child(_rug())
	camera.fov = FOV
	camera.near = 0.5
	camera.far = 60.0
	camera.cull_mask &= ~RoomLight.HOUSE_LAYER
	add_child(camera)
	camera.look_at_from_position(EYE, AIM)
	for who in NineLook.WHO:
		var body: NineBody = BODY.instantiate()
		body.who = who
		add_child(body)
		body.position = SPOTS[who] * 1.9
		body.rotation.y = PI
		_people[who] = body
		_goals[who] = SPOTS[who]
		_spins[who] = 0.0
		_twirls[who] = 0.0
		_next[who] = -1
	_cat = preload("res://game/player/cat_body.tscn").instantiate()
	_cat.pose = &"sit"
	_cat.rotation.y = PI
	add_child(_cat)
	var look := CatLook.new()
	look.from_dict(Save.look)
	_cat.wear(look)
	if RoomLight.is_needed():
		_cat.set_layers(Cat.BODY_LAYER)


## Tarayıcıda gölgeli lambanın değerleri (lamp_*) kıyafet dolabının önizlemesiyle ortaktır: sahne giderken dolabınki
## kendi haritasını geri alır, yönünü ve yerini de açıldığı ilk karede yeniden yazar.
func _exit_tree() -> void:
	if not RoomLight.is_needed():
		return
	for other: WebSun in get_tree().root.find_children("*", "WebSun", true, false):
		if other.key == "lamp" and not is_ancestor_of(other):
			other._tell("map", other.get_texture())
			other._shown = Basis(Vector3.ZERO, Vector3.ZERO, Vector3.ZERO)


# --- Oyunculuk ---

func body(who: StringName) -> NineBody:
	return _people[who]


## İkisi de kilimin üstünde yan yana.
func gather() -> void:
	_rise = 0.0
	for who in NineLook.WHO:
		_people[who].visible = true
		_goals[who] = SPOTS[who]
		_spins[who] = 0.0


## Seçilen ortaya gelir, öbürü el sallayıp çıkar.
func leave_only(who: StringName) -> void:
	_rise = RISE
	for one in NineLook.WHO:
		_spins[one] = 0.0
		if one == who:
			_goals[one] = Vector3.ZERO
		else:
			var side := signf(SPOTS[one].x)
			_goals[one] = Vector3(side * (1.55 * float(size.x) / size.y + 0.6), 0.0, 0.0)
			_people[one].once(&"wave")


## Kedi bu kişinin ayağının dibine zıplar, herkes ona döner.
func turn_to(who: StringName) -> void:
	_star = who
	var spot := CAT_BESIDE if _rise > 0.0 else CAT_SPOT
	var beside := _goals[who] + spot * Vector3(1.0 if _goals[who].x <= 0.0 else -1.0, 1.0, 1.0)
	if beside.distance_to(_cat_to) < 0.05:
		return
	_cat_from = _cat.position
	_cat_to = beside
	_leap = 0.0


## Sevinip el sallar ve konuşur; başından kalpler çıkar.
func greet(who: StringName, how: StringName = &"wave") -> void:
	var one := _people[who]
	one.once(how)
	one.talk(1.5)
	Effects.burst(self, one.position + Vector3(0.0, 1.45, 0.12), &"kalp", {count = 7, seconds = 1.9, size = 0.085, speed = 0.62, spread = 48.0, gravity = -0.25,
			box = Vector3(0.16, 0.05, 0.05), color = Color(1.60, 0.78, 1.02), bright = true, delay = 0.7})


func dress(who: StringName, number: int) -> void:
	_next[who] = -1
	_people[who].outfit = number


## Kendi çevresinde bir kez döner; sırtı dönükken üstü değişir, yıldızlar saçılır.
func twirl(who: StringName, number: int) -> void:
	_spins[who] = 0.0
	_twirls[who] = TWIRL
	_next[who] = number


## Oyuncu fareyle ya da sağ çubukla çevirir (radyan).
func spin(who: StringName, by: float) -> void:
	_spins[who] += by


## Kişinin başının ve ayağının ekrandaki yeri; sol üst (0, 0), sağ alt (1, 1).
func head(who: StringName) -> Vector2:
	return on_screen(_people[who].socket(&"head").global_position)


func on_screen(point: Vector3) -> Vector2:
	return camera.unproject_position(point) / Vector2(size)


func _process(delta: float) -> void:
	# Modeller yüklenirken geçen uzun karede kimse yerinden fırlamasın.
	delta = minf(delta, 0.05)
	camera.position.y = lerpf(camera.position.y, EYE.y + _rise, 1.0 - exp(-7.0 * delta))
	for who in _people:
		_move(who, delta)
	_move_cat(delta)
	_take_pictures()


func _move(who: StringName, delta: float) -> void:
	var one := _people[who]
	var away := (_goals[who] - one.position) * Vector3(1.0, 0.0, 1.0)
	var facing := PI + _spins[who]
	if away.length() > 0.02:
		one.position += away.limit_length(WALK * delta)
		one.speed = WALK
		one.play(&"walk")
		facing = atan2(-away.x, -away.z)
	else:
		one.speed = 0.0
		one.play(&"idle")
		one.visible = absf(_goals[who].x) < 1.5
	one.position.y = 0.0
	if _twirls[who] > 0.0:
		_twirls[who] = maxf(0.0, _twirls[who] - delta)
		var share := 1.0 - _twirls[who] / TWIRL
		facing += TAU * smoothstep(0.0, 1.0, share)
		one.rotation.y = facing
		one.position.y = 0.075 * sin(PI * share)
		if share >= 0.5 and _next[who] >= 0:
			_change(who)
		if _twirls[who] == 0.0:
			one.once(&"clap" if randf() < 0.5 else &"wave")
	else:
		one.rotation.y = lerp_angle(one.rotation.y, facing, 1.0 - exp(-9.0 * delta))
	# Öne çıkan oyuncuya bakar, öteki ona.
	one.mood = &"happy" if who == _star else &"calm"
	one.look_target = _eye_contact() if who == _star else _people[_star].socket(&"head").global_position


func _change(who: StringName) -> void:
	_people[who].outfit = _next[who]
	_next[who] = -1
	var middle := _people[who].position + Vector3(0.0, 0.85, 0.1)
	Effects.burst(self, middle, &"parilti", {count = 26, seconds = 1.1, size = 0.11, speed = 1.5, spread = 180.0, gravity = 0.5, damping = 1.4, bright = true,
			box = Vector3(0.18, 0.5, 0.1), colors = [Color(1.8, 1.75, 1.6), Color(1.8, 1.45, 0.75), Color(1.8, 1.15, 1.45)]})
	Effects.burst(self, middle, &"yildiz", {count = 14, seconds = 1.3, size = 0.075, speed = 1.7, spread = 180.0, gravity = 0.9, damping = 1.2, spin = 160.0, bright = true,
			box = Vector3(0.15, 0.45, 0.1), colors = [Color(1.8, 1.40, 0.62), Color(1.35, 1.15, 1.8), Color(1.0, 1.6, 1.4)]})


func _eye_contact() -> Vector3:
	return camera.global_position + Vector3(pointer.x * 3.2, -pointer.y * 1.6 - 0.15, -1.6)


func _move_cat(delta: float) -> void:
	var facing := PI
	if _leap < 1.0:
		_leap = minf(1.0, _leap + delta / LEAP)
		_cat.position = _cat_from.lerp(_cat_to, _leap) + Vector3.UP * 1.15 * _leap * (1.0 - _leap)
		_cat.pose = &"leap" if _leap < 0.9 else &"sit"
		facing = atan2(_cat_from.x - _cat_to.x, _cat_from.z - _cat_to.z)
	else:
		_cat.pose = &"sit"
		facing += 0.30 * signf(_goals[_star].x - _cat.position.x)
	_cat.rotation.y = lerp_angle(_cat.rotation.y, facing, 1.0 - exp(-10.0 * delta))
	var one := _people[_star]
	# Kedi arada bir yukarıya, ev arkadaşına bakar.
	var up := sin(Time.get_ticks_msec() * 0.0009) > 0.35
	_cat.look_target = one.socket(&"head").global_position if up else _eye_contact()


# --- Kart resimleri ---

## Kişilerin bütün takımlarını sırayla resimler, her karede bir tane. Resimler albümde, ekran kartının belleğinde yan
## yana durur; işlemciye hiç uğramadıkları için ekran takılmaz.
func shoot(people: Array[StringName]) -> void:
	if DisplayServer.get_name() == "headless":
		return
	_album = _booth(Vector2i((PICTURE.x + GAP) * NineLook.OUTFITS[people[0]].size(), (PICTURE.y + GAP) * NineLook.WHO.size()))
	_album.disable_3d = true
	_album.render_target_clear_mode = SubViewport.CLEAR_MODE_ONCE
	add_child(_album)
	# Stüdyo albümün içindedir: içteki görüntü önce çizilir, aynı karede albüme basılır.
	_studio = _booth(PICTURE)
	_studio.msaa_3d = Viewport.MSAA_4X
	_album.add_child(_studio)
	_studio_camera = Camera3D.new()
	_studio_camera.fov = rad_to_deg(2.0 * atan(PORTRAIT / 6.0))
	_studio_camera.cull_mask &= ~RoomLight.HOUSE_LAYER
	_studio.add_child(_studio_camera)
	_stamp = TextureRect.new()
	_stamp.texture = _studio.get_texture()
	# Boş göze, saydamlığıyla birlikte olduğu gibi basılır.
	var ink := CanvasItemMaterial.new()
	ink.blend_mode = CanvasItemMaterial.BLEND_MODE_PREMULT_ALPHA
	_stamp.material = ink
	_album.add_child(_stamp)
	for who in people:
		for number in NineLook.OUTFITS[who].size():
			_queue.append([who, number])


## Takımın kart resmi; sırası gelene kadar boş durur. Penceresiz koşuda resim yoktur (null).
func picture(who: StringName, number: int) -> Texture2D:
	if _album == null:
		return null
	var made := AtlasTexture.new()
	made.atlas = _album.get_texture()
	made.region = Rect2(_cell(who, number), Vector2(PICTURE))
	return made


## Resmin albümdeki yeri: her kişi bir satır.
func _cell(who: StringName, number: int) -> Vector2:
	return Vector2(Vector2i(number, NineLook.WHO.find(who)) * (PICTURE + Vector2i(GAP, GAP)))


func _booth(pixels: Vector2i) -> SubViewport:
	var made := SubViewport.new()
	made.size = pixels
	made.transparent_bg = true
	made.render_target_update_mode = SubViewport.UPDATE_DISABLED
	return made


func _take_pictures() -> void:
	if _studio == null:
		return
	if _queue.is_empty():
		# Çekim bitti; stüdyo ve içindeki beden boşuna bellekte durmaz, albüm kalır.
		_stamp.queue_free()
		_studio.queue_free()
		_studio = null
		_model = null
		return
	var who: StringName = _queue[0][0]
	if _model == null or _model.who != who:
		# Beden bir karede kurulur, ilk resmi sonraki karede çekilir.
		_seat(who)
		return
	var number: int = _queue.pop_front()[1]
	_model.outfit = number
	_stamp.position = _cell(who, number)
	_studio.render_target_update_mode = SubViewport.UPDATE_ONCE
	_album.render_target_update_mode = SubViewport.UPDATE_ONCE


## Kişiyi stüdyoya oturtur.
func _seat(who: StringName) -> void:
	if _model:
		_model.queue_free()
	_model = BODY.instantiate()
	_model.who = who
	_model.mood = &"happy"
	_studio.add_child(_model)
	_model.position = STUDIO
	_model.rotation.y = PI + 0.32
	_model.set_process(false)
	_model.pose_for_picture()
	var aim := STUDIO + Vector3(0.0, PORTRAIT_TOP[who] - PORTRAIT / 2.0, 0.0)
	_studio_camera.look_at_from_position(aim + Vector3(0.0, 0.14, 3.0), aim)


# --- Sahnenin kuruluşu ---

func _light() -> void:
	var world := WorldEnvironment.new()
	var air := Environment.new()
	air.background_mode = Environment.BG_COLOR
	# Arka plan saydamdır; bu renk yalnızca kenar piksellerine karışır.
	air.background_color = Color(0.93, 0.85, 0.89) if RoomLight.is_needed() else Color(1.0, 0.93, 0.95)
	air.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	# Tarayıcıda ortam ışığı kıyafet dolabınınkidir (room_light.gdshaderinc, STUDIO_LIGHT); burada da aynısı kullanılır.
	air.ambient_light_color = Color(1.0, 0.93, 0.85)
	air.ambient_light_energy = 0.75
	air.tonemap_mode = Environment.TONE_MAPPER_AGX
	air.tonemap_exposure = 1.08
	world.environment = air
	add_child(world)
	for one: Array in [[Vector3(-40, -30, 0), Color(1.0, 0.94, 0.88), 1.5, true], [Vector3(-12, 48, 0), Color(0.86, 0.84, 1.0), 0.55, false], [Vector3(-32, 162, 0), Color(1.0, 0.82, 0.90), 1.0, false]]:
		var lamp := DirectionalLight3D.new()
		lamp.rotation_degrees = one[0]
		lamp.light_color = one[1]
		lamp.light_energy = one[2]
		lamp.shadow_enabled = one[3]
		lamp.light_angular_distance = 0.0 if one[3] and not RoomLight.is_needed() else 2.5
		lamp.shadow_blur = 1.6
		lamp.directional_shadow_mode = DirectionalLight3D.SHADOW_ORTHOGONAL
		lamp.directional_shadow_max_distance = 10.0
		add_child(lamp)
		if RoomLight.is_needed() and one[3]:
			# Gölgeli lambayı gölgelendiriciler hesaplar (WebSun).
			lamp.visible = false
			add_child(WebSun.over_stage(lamp, COVER))


## Peluş kilim: ortası kalpli, kenarı tırtıklı, üstü zeminde. Kumaşı kişilerinkiyle aynıdır (dress.gdshader).
func _rug() -> MeshInstance3D:
	const AROUND := 144
	# Halkalar: yarıçap, yükseklik, boya kabı, desenli mi, tırtığın payı, yüzeyin dışa eğimi (derece).
	const RINGS: Array[Array] = [[0.0, 0.0, 1, 1.0, 0.0, 0.0], [1.13, 0.0, 1, 1.0, 0.0, 0.0], [1.13, 0.0, 2, 0.0, 0.0, -20.0], [1.19, 0.004, 2, 0.0, 0.0, 0.0],
			[1.25, 0.0, 2, 0.0, 0.0, 20.0], [1.25, 0.0, 3, 0.0, 0.0, -14.0], [1.34, 0.006, 3, 0.0, 0.5, 0.0], [1.41, -0.004, 3, 0.0, 1.0, 24.0], [1.425, -0.030, 3, 0.0, 1.0, 60.0]]
	var points: PackedVector3Array = []
	var normals: PackedVector3Array = []
	var grain: PackedVector2Array = []
	var pots: PackedVector2Array = []
	var index: PackedInt32Array = []
	for ring in RINGS.size():
		for i in AROUND:
			var turn := TAU * i / AROUND
			var far: float = RINGS[ring][0] + RINGS[ring][4] * 0.035 * absf(sin(turn * 18.0))
			var at := Vector2(cos(turn), sin(turn)) * far
			points.append(Vector3(at.x, RINGS[ring][1], at.y))
			normals.append(Vector3.UP.rotated(Vector3(sin(turn), 0.0, -cos(turn)), deg_to_rad(RINGS[ring][5])))
			grain.append(Vector2(at.x, at.y + 1.0) if RINGS[ring][3] > 0.0 else Vector2(8.0, 8.0))
			pots.append(Vector2(RINGS[ring][2], 0.0))
			if ring > 0:
				var a := (ring - 1) * AROUND + i
				var b := (ring - 1) * AROUND + (i + 1) % AROUND
				index.append_array([a, a + AROUND, b, b, a + AROUND, b + AROUND])
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = points
	arrays[Mesh.ARRAY_NORMAL] = normals
	arrays[Mesh.ARRAY_TEX_UV] = grain
	arrays[Mesh.ARRAY_TEX_UV2] = pots
	arrays[Mesh.ARRAY_INDEX] = index
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	var paint := ShaderMaterial.new()
	paint.shader = preload("res://game/nine/dress.gdshader")
	for one: Array in [["dye_1", Color(1.0, 0.770, 0.850)], ["dye_2", Color(0.800, 0.700, 1.0)], ["dye_3", Color(1.0, 0.860, 0.915)],
			["motif_1", Color(1.0, 0.975, 0.985)], ["motif_2", Color(1.0, 0.600, 0.720)], ["pattern", NineLook.HEART], ["spacing", 0.235], ["size", 0.048], ["nap", 1.0], ["glow", 0.26]]:
		paint.set_shader_parameter(one[0], one[1])
	var rug := MeshInstance3D.new()
	rug.mesh = mesh
	rug.material_override = paint
	rug.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return rug
