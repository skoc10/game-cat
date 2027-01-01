class_name Opening
extends CanvasLayer
## Açılış: yağmurlu bir gece kapıda miyavlayan kedi, kapıyı açan Nine, ad koyma ve bir yıl sonraki sabah.
##
## Oyuncu kedinin gözünden bakar. Esc sahneyi geçer, ama ad ve desen seçimi hiç atlanmaz.

signal finished

const DOORSTEP := Plan.FRONT_DOOR + Vector3(0.0, 0.0, 1.16)
const BLACK := Color(0.07, 0.04, 0.05)
## Oyuncu kapıyı çalmazsa kedi bu kadar sonra kendisi miyavlar (saniye).
const PATIENCE := 9.0
const WARM := Color(1.0, 0.74, 0.42)

var house: House
var cat: Cat
var nine: Nine
var hud: Hud
var closet: ClosetMenu

var _cover: ColorRect
var _small: Label
var _big: Label
var _hint: Label
var _skip: Label
var _step := 0
var _wait := 0.0
var _outside: Node3D
var _rain_sound := AudioStreamPlayer.new()
var _lantern: OmniLight3D
var _tween: Tween


func _ready() -> void:
	layer = 8
	_cover = Ui.cover(BLACK)
	_cover.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_cover)
	var center := Ui.column(2)
	center.set_anchors_preset(Control.PRESET_FULL_RECT)
	center.alignment = BoxContainer.ALIGNMENT_CENTER
	center.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(center)
	_small = Ui.label("", 26, Color(1.0, 0.86, 0.60))
	_big = Ui.label("", 50, Color(1.0, 0.96, 0.90), true)
	for label: Label in [_small, _big]:
		Ui.shadow(label)
		label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		label.modulate.a = 0.0
		center.add_child(label)
	_hint = Ui.shadow(Ui.label("OPEN_HINT", 26, Color(1.0, 0.95, 0.86)))
	_hint.set_anchors_preset(Control.PRESET_FULL_RECT)
	_hint.anchor_top = 0.74
	_hint.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_hint.hide()
	add_child(_hint)
	_skip = Ui.shadow(Ui.label("CREDIT_SKIP", 15, Color(1.0, 0.95, 0.88, 0.7)))
	_skip.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_RIGHT, Control.PRESET_MODE_MINSIZE, 22)
	_skip.grow_horizontal = Control.GROW_DIRECTION_BEGIN
	_skip.grow_vertical = Control.GROW_DIRECTION_BEGIN
	add_child(_skip)
	_rain_sound.bus = &"Efekt"
	_rain_sound.volume_db = -6.0
	add_child(_rain_sound)
	hide()


func is_running() -> bool:
	return _step > 0


func begin() -> void:
	show()
	_step = 1
	_skip.show()
	hud.cinema(true)
	house.daylight.set_time(&"yagmur")
	house.doors[&"Salon"].close(true)
	_build_doorstep()
	cat.place(DOORSTEP + Vector3.UP * 0.02, Vector3.FORWARD)
	cat.camera.rotation.x = deg_to_rad(23.0)
	cat.frozen = true
	# Saati Nine ona sonradan takacak.
	cat.paws.watch.hide()
	cat.meowed.connect(_knock)
	cat.paws.struck.connect(_on_struck)
	nine.appear(&"hol", "Door")
	nine.ask(self, &"hol", "Door")
	nine.hide()
	_rain_sound.stream = Sfx.looped(&"yagmur")
	_rain_sound.play()
	Music.play(&"opening", 0.4)
	_write("OPEN_NIGHT", "", 3.2)
	_later(1.6, func() -> void: Sfx.ui(&"gok", -4.0))
	_later(4.2, _look_out)


## Bir sonraki adım; sahne geçilirse kalan adımlar unutulur.
func _later(seconds: float, what: Callable) -> void:
	var step := _step
	create_tween().tween_callback(func() -> void:
		if _step == step:
			what.call()).set_delay(seconds)


func _write(small: String, big: String, seconds: float) -> void:
	_small.text = small
	_big.text = big
	for label: Label in [_small, _big]:
		var tween := label.create_tween()
		tween.tween_property(label, "modulate:a", 1.0, 0.8)
		tween.tween_interval(maxf(seconds - 1.6, 0.1))
		tween.tween_property(label, "modulate:a", 0.0, 0.8)


func _fade(to: float, seconds: float) -> void:
	if _tween:
		_tween.kill()
	_tween = create_tween()
	_tween.tween_property(_cover, "color:a", to, seconds)


# --- 1. Kapının önü ---

## Kapının önündeki taş basamak, paspas, fener ve yağmur.
func _build_doorstep() -> void:
	_outside = Node3D.new()
	house.add_child(_outside)
	var stone := StaticBody3D.new()
	stone.collision_layer = Layers.HOUSE
	var shape := CollisionShape3D.new()
	shape.shape = BoxShape3D.new()
	(shape.shape as BoxShape3D).size = Vector3(1.9, 0.30, 1.60)
	stone.add_child(shape)
	stone.position = Plan.FRONT_DOOR + Vector3(0.0, -0.152, 0.97)
	var slab := MeshInstance3D.new()
	var block := BoxMesh.new()
	block.size = Vector3(1.9, 0.30, 1.60)
	var paint := StandardMaterial3D.new()
	paint.albedo_color = Color(0.36, 0.37, 0.42)
	paint.roughness = 0.22
	paint.normal_enabled = true
	paint.normal_texture = load("res://assets/textures/siva_n.png")
	paint.uv1_triplanar = true
	paint.uv1_scale = Vector3.ONE * 1.6
	block.material = paint
	slab.mesh = block
	stone.add_child(slab)
	_outside.add_child(stone)
	var mat: Node3D = (load("res://assets/props/paspas.glb") as PackedScene).instantiate()
	mat.tint = Color(0.45, 0.30, 0.22)
	mat.position = Plan.FRONT_DOOR + Vector3(0.0, 0.0, 0.54)
	_outside.add_child(mat)
	_lantern = OmniLight3D.new()
	_lantern.position = Plan.FRONT_DOOR + Vector3(0.62, 1.72, 0.45)
	_lantern.light_color = WARM
	_lantern.light_energy = 0.35
	_lantern.omni_range = 4.2
	_lantern.light_size = 0.05
	_outside.add_child(_lantern)
	# Kapının üstündeki sundurma kediyi korur: yağmur bahçeye ve basamağın iki yanına düşer, gözün dibine değil.
	_rain(Plan.FRONT_DOOR + Vector3(0.0, 3.4, 4.1), Vector3(3.4, 0.2, 2.1), 1000)
	_rain(Plan.FRONT_DOOR + Vector3(-2.4, 3.4, 1.12), Vector3(1.1, 0.2, 0.84), 240)
	_rain(Plan.FRONT_DOOR + Vector3(2.2, 3.4, 1.12), Vector3(1.1, 0.2, 0.84), 240)


func _rain(at: Vector3, box: Vector3, count: int) -> void:
	var rain := CPUParticles3D.new()
	rain.amount = count
	rain.lifetime = 0.62
	rain.preprocess = 1.0
	rain.emission_shape = CPUParticles3D.EMISSION_SHAPE_BOX
	rain.emission_box_extents = box
	rain.direction = Vector3(0.10, -1.0, -0.04)
	rain.spread = 1.5
	rain.gravity = Vector3.ZERO
	rain.initial_velocity_min = 5.6
	rain.initial_velocity_max = 7.0
	rain.particle_flag_align_y = true
	var streak := BoxMesh.new()
	streak.size = Vector3(0.0026, 0.17, 0.0026)
	var water := StandardMaterial3D.new()
	water.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	water.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	water.albedo_color = Color(0.74, 0.84, 1.0, 0.26)
	streak.material = RoomLight.adapt(water)
	rain.mesh = streak
	rain.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	rain.position = at
	_outside.add_child(rain)
	# Taşa düşen damlaların sıçrayışı.
	var drops := Effects.stream(_outside, Plan.FRONT_DOOR + Vector3(0.0, 0.006, 1.62), &"nokta", {
		count = 40, seconds = 0.28, size = 0.016, speed = 0.55, spread = 70.0, gravity = 4.0, box = Vector3(0.90, 0.0, 0.14), color = Color(0.82, 0.90, 1.0, 0.5)})
	drops.emitting = true


func _look_out() -> void:
	_step = 2
	_fade(0.0, 1.4)
	_wait = PATIENCE
	_later(1.6, func() -> void: _hint.show())
	_later(3.4, func() -> void:
		house.daylight.flash()
		Sfx.ui(&"gok", -2.0))


func _on_struck(body: CollisionObject3D, at: Vector3, _normal: Vector3) -> void:
	if _step == 2 and body:
		Sfx.play(&"kapi_tikla", at)
		_knock()


func _process(delta: float) -> void:
	if not visible:
		return
	var keys := "_PAD" if hud.is_on_gamepad() else ""
	_hint.text = "OPEN_HINT" + keys
	_skip.text = "CREDIT_SKIP" + keys
	if _step == 2 and _cover.color.a < 0.05:
		_wait -= delta
		if _wait <= 0.0:
			Sfx.play(&"miyav", cat.eye_position(), -4.0, 1.12)
			_knock()


## Miyavladı ya da kapıyı tırmaladı: içeride ışık yanar, Nine kapıyı açar.
func _knock() -> void:
	if _step != 2:
		return
	_step = 3
	_hint.hide()
	_later(0.7, func() -> void:
		_lantern.create_tween().tween_property(_lantern, "light_energy", 1.0, 0.25)
		Sfx.play(&"dugme", Plan.FRONT_DOOR + Vector3(0.0, 1.0, -0.3), -8.0, 0.8))
	for i in 4:
		_later(1.1 + 0.42 * i, func() -> void: Sfx.play(nine.voice(&"nine_adim"), Plan.FRONT_DOOR + Vector3(0.0, 0.1, -1.3 + 0.25 * i), -4.0))
	_later(2.9, func() -> void:
		nine.show()
		house.doors[&"Giris"].open()
		var glow := OmniLight3D.new()
		glow.position = Plan.FRONT_DOOR + Vector3(0.0, 1.9, -1.1)
		glow.light_color = WARM
		glow.omni_range = 5.0
		_outside.add_child(glow)
		glow.light_energy = 0.0
		glow.create_tween().tween_property(glow, "light_energy", 0.8, 0.9))
	_later(3.9, func() -> void:
		Sfx.play(nine.voice(&"nine_sasir"), nine.global_position + Vector3.UP * 1.3, -3.0)
		nine.say("OPEN_NINE1")
		nine.say("OPEN_NINE2"))
	_later(5.2, func() -> void: Effects.hearts(house, nine.global_position + Vector3(0.0, 1.5, 0.25)))
	_later(9.6, func() -> void: _fade(1.0, 1.2))
	_later(10.9, _ask_name)


# --- 2. Ad ve desen ---

func _ask_name() -> void:
	_step = 4
	_cover.color.a = 1.0
	_hint.hide()
	_skip.hide()
	hud.talk.hush()
	_rain_sound.create_tween().tween_property(_rain_sound, "volume_db", -22.0, 1.0)
	closet.chosen.connect(_welcome, CONNECT_ONE_SHOT)
	closet.open_for_naming()


func _welcome() -> void:
	_step = 5
	Save.store()
	nine.hide()
	_write("", tr("OPEN_WELCOME").format({name = Save.cat_name}), 3.0)
	Sfx.ui(nine.voice(&"nine_gul"), -6.0)
	_later(3.6, func() -> void:
		_write("OPEN_YEAR1", "OPEN_YEAR2", 4.2))
	_later(8.4, func() -> void:
		_write("OPEN_MORNING1", "OPEN_MORNING2", 4.0))
	# Dört kapı arka arkaya kapanır.
	for i in 4:
		_later(9.4 + 0.55 * i, func() -> void:
			Sfx.ui(&"kapi_kapan", -5.0 - i))
	_later(11.8, func() -> void: Sfx.ui(&"kilit", -3.0))
	_later(13.0, _wake_up)


# --- 3. Bir yıl sonra, sabah ---

func _wake_up() -> void:
	_step = 6
	_leave_doorstep()
	Save.opening_seen = true
	Save.store()
	house.daylight.set_time(&"sabah")
	cat.place(house.home_of("salon/KediMinderi").origin + Vector3.UP * 0.10, Vector3(0.35, 0.0, -1.0))
	cat.camera.rotation.x = deg_to_rad(-12.0)
	Music.play(&"ev", 3.0)
	_fade(0.0, 1.8)
	_later(1.9, func() -> void:
		_step = 0
		hide()
		cat.frozen = false
		hud.cinema(false)
		finished.emit())


func _leave_doorstep() -> void:
	if is_instance_valid(_outside):
		_outside.queue_free()
	_rain_sound.stop()
	cat.meowed.disconnect(_knock)
	cat.paws.struck.disconnect(_on_struck)
	cat.paws.watch.show()
	nine.show()
	nine.release(self)
	nine.appear(&"salon", "Knit")
	house.doors[&"Giris"].close(true)
	house.doors[&"Salon"].open(true)


func _input(event: InputEvent) -> void:
	if not visible or not event.is_action_pressed("pause"):
		return
	get_viewport().set_input_as_handled()
	if _step in [1, 2, 3]:
		_step = 3
		_fade(1.0, 0.25)
		_later(0.3, _ask_name)
	elif _step == 5:
		for label: Label in [_small, _big]:
			label.hide()
		_wake_up()
