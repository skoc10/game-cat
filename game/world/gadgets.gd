class_name Gadgets
extends Node
## Patiyle vurulunca kendi işini yapan eşyalar: ördek ciyaklar, çalar saat zırlar, radyo ile gramofon çalıp
## susar, televizyon açılır, lamba söner. Telefon çalınca Nine işini bırakıp açmaya gider; onu oyalamanın kolay
## yolu budur. Saksılar hışırdar, balonlar patlar, soba çıtırdar.

## Telefon açılmazsa bu kadar çaldıktan sonra susar (saniye).
const RINGS_FOR := 24.0
const RING_GAP := 2.6
## Nine'nin telefonda konuştuğu süre.
const TALKS_FOR := 9.0
const ALARM_FOR := 2.2
const PHONE := "hol/Telefon"
const PLANTS: Array[StringName] = [&"saksi", &"saksi_buyuk", &"askili_saksi"]
const TUNES := {&"radyo": &"mini", &"gramofon": &"menu"}
const SILENT := -50.0
## Televizyon camı (modelin kendi ekseninde) ve boyu.
const SCREEN := Vector3(-0.055, 0.255, 0.1845)
const SCREEN_SIZE := Vector2(0.330, 0.262)

var house: House
var cat: Cat
var nine: Nine

## Çalan radyo ve gramofonlar: eşya -> hoparlörü.
var _playing := {}
var _phone: Item
## Nine ahizeyi kaldırdı mı?
var _lifted := false
var _ringing := 0.0
var _next_ring := 0.0
var _talking := 0.0


func begin() -> void:
	cat.paws.swatted.connect(func(body: RigidBody3D) -> void:
		if body is Item:
			use(body))
	cat.paws.struck.connect(func(body: CollisionObject3D, at: Vector3, _normal: Vector3) -> void:
		if body is Fixture and body.kind in PLANTS:
			_rustle(at))
	cat.mouth.grabbed.connect(func(item: Item) -> void:
		if item.role == &"ordek":
			_squeak(item))
	cat.mouth.bitten.connect(func(_item: Item) -> void:
		cat.create_tween().tween_callback(func() -> void: Sfx.play(&"yala", cat.eye_position(), -4.0)).set_delay(0.7))
	nine.settled.connect(_on_settled)
	for item in house.items():
		match item.role:
			&"tiktak": _murmur(item, &"tiktak", -16.0, 0.8, randf_range(1.02, 1.10))
			&"isik": _light(item)
	_murmur(house.fixture(&"salon", "Soba"), &"soba", -8.0, 1.0)


## Eşyanın özel işini yaptırır; sıradan eşyada hiçbir şey olmaz.
func use(item: Item) -> void:
	# Bir görev bu eşyayla oynuyor; kendi işini yapmaz.
	if item.has_meta(&"busy"):
		return
	if item.kind in PLANTS:
		_rustle(item.center())
	elif item.kind == &"balonlar":
		_pop(item)
	match item.role:
		&"ordek": _squeak(item)
		&"saat": _alarm(item)
		&"telefon": _call(item)
		&"radyo", &"gramofon": _toggle_tune(item)
		&"tv": _toggle_screen(item)
		&"isik": _toggle_lamp(item)


## Kedinin bulunduğu yerde radyo ya da gramofon mu çalıyor? Öyleyse oyunun kendi müziği susar.
func is_music_near() -> bool:
	for item: Variant in _playing.keys():
		if not is_instance_valid(item):
			_playing.erase(item)
		elif house.room_at(item.global_position) == house.room_at(cat.global_position):
			return true
	return false


func is_ringing() -> bool:
	return _ringing > 0.0


func is_on(item: Item) -> bool:
	return _playing.has(item) or item.has_node(^"Screen") or item.role == &"isik" and not item.get_meta(&"off", false)


func _process(delta: float) -> void:
	# Kovalamaca ya da mini oyun müziği başlayınca radyo kısılır; ikisi birbirine karışmaz.
	for item: Variant in _playing:
		if is_instance_valid(item):
			var speaker: AudioStreamPlayer3D = _playing[item]
			speaker.volume_db = move_toward(speaker.volume_db, 0.0 if Music.current == &"" else SILENT, delta * 60.0)


func _physics_process(delta: float) -> void:
	if _lifted and nine.activity() != &"phone":
		_lifted = false
		nine.hold_handset(false)
		house.renew(PHONE)
		Sfx.play(&"dugme", house.home_of(PHONE).origin, -8.0, 0.7)
	if _talking > 0.0:
		_talking -= delta
		if _talking <= 0.0 or nine.is_upset():
			_talking = 0.0
			nine.release(self)
	if _ringing <= 0.0:
		return
	_ringing -= delta
	_next_ring -= delta
	if not is_instance_valid(_phone) or _ringing <= 0.0:
		_hang_up()
	elif _next_ring <= 0.0:
		_next_ring = RING_GAP
		Sfx.play(&"telefon", _phone.center())
		_hop(_phone, 8, 0.11, 0.26)


# --- Ses çıkaranlar ---

func _squeak(duck: Item) -> void:
	Sfx.play(&"ordek", duck.center(), -2.0)


func _rustle(at: Vector3) -> void:
	Sfx.play(&"yaprak", at, -2.0)


## Balonlar patlar; ev toplanınca yenileri gelir.
func _pop(balloons: Item) -> void:
	var at := balloons.global_position + Vector3.UP * balloons.box.end.y * 0.75
	Sfx.play(&"balon", at, -2.0)
	Effects.burst(house, at, &"nokta", {
		count = 40, seconds = 0.9, size = 0.045, speed = 2.4, spread = 180.0, gravity = 3.0, damping = 1.2, bright = true,
		colors = [Color(0.93, 0.38, 0.34), Color(0.98, 0.76, 0.28), Color(0.38, 0.68, 0.62), Color(0.78, 0.52, 0.80)]})
	Mischief.report(&"popped", balloons, at, 0.6, true)
	balloons.queue_free()


## Yakından duyulan, hiç susmayan bir ses: duvar saatinin tik takı, sobanın çıtırtısı.
func _murmur(thing: Node3D, sound: StringName, volume_db: float, reach: float, pitch := 1.0) -> void:
	var voice := AudioStreamPlayer3D.new()
	voice.stream = Sfx.looped(sound)
	voice.bus = &"Oda"
	voice.unit_size = reach
	voice.volume_db = volume_db
	voice.pitch_scale = pitch
	thing.add_child(voice)
	voice.play(randf() * 1.8)


## Çalar saat kısaca zırlar. Görev Nine'yi bir yerde tutarken yalnızca zembereği döner; yoksa onu uyandırıp
## görevi bozar.
func _alarm(clock: Item) -> void:
	if clock.has_node(^"Bell"):
		return
	if nine.is_busy():
		Sfx.play(&"zemberek", clock.center(), -8.0)
		return
	var bell := AudioStreamPlayer3D.new()
	bell.name = "Bell"
	bell.stream = Sfx.looped(&"alarm")
	bell.bus = &"Oda"
	clock.add_child(bell)
	bell.play()
	bell.create_tween().tween_callback(bell.queue_free).set_delay(ALARM_FOR)
	_hop(clock, int(ALARM_FOR / 0.13), 0.13, 0.20)
	Mischief.report(&"rang", clock, clock.center(), 0.7, true)


## Eşyayı olduğu yerde zıplatır; Nine bunu kedinin yaptığını sanmasın diye dokunulmuş sayılmaz.
func _hop(item: Item, times: int, gap: float, power: float) -> void:
	var hops := item.create_tween().set_loops(times)
	hops.tween_callback(func() -> void:
		if not item.held and not item.freeze:
			item.apply_central_impulse(Vector3(randf_range(-0.02, 0.02), power, randf_range(-0.02, 0.02)) * item.mass)).set_delay(gap)


# --- Telefon ---

func _call(phone: Item) -> void:
	if _ringing > 0.0:
		_hang_up()
		return
	if _talking > 0.0:
		return
	_phone = phone
	_ringing = RINGS_FOR
	_next_ring = 0.0
	Mischief.report(&"rang", phone, phone.center(), 0.45, true)
	if nine.state == Nine.CALM and not nine.is_busy() and not nine.is_asleep():
		nine.say("N_PHONE1")
		nine.ask(self, &"hol", "Phone", true)


func _hang_up() -> void:
	_ringing = 0.0
	if _talking <= 0.0:
		nine.release(self)


## Nine telefonun başına geldi: ahizeyi kaldırır, masada ahizesiz telefon kalır.
func _on_settled(spot: Spot) -> void:
	if spot.action != &"phone":
		return
	var phone := house.item(PHONE)
	if phone == null or not house.is_home(PHONE, 0.15):
		phone = house.restore(PHONE)
	nine.hold_handset(true, phone.tint)
	house.swap(PHONE, "telefon_acik")
	_lifted = true
	Sfx.play(&"dugme", spot.global_position + Vector3.UP * 0.9, -6.0, 0.7)
	if _ringing > 0.0:
		_ringing = 0.0
		_talking = TALKS_FOR
		nine.say(["N_PHONE2", "N_PHONE3", "N_PHONE4"].pick_random())


# --- Lamba, müzik ve televizyon ---

## Lambanın çevresine düşen sıcak ışık.
func _light(lamp: Item) -> void:
	var glow := OmniLight3D.new()
	glow.name = "Glow"
	glow.position = Vector3(0.0, lamp.box.end.y * 0.86, 0.0)
	glow.light_color = Color(1.0, 0.80, 0.52)
	glow.light_energy = 0.35
	glow.omni_range = 1.7
	lamp.add_child(glow)


func _toggle_lamp(lamp: Item) -> void:
	Sfx.play(&"dugme", lamp.center(), -6.0, 0.9)
	var off: bool = not lamp.get_meta(&"off", false)
	lamp.set_meta(&"off", off)
	if not lamp.has_node(^"Glow"):
		_light(lamp)
	(lamp.get_node(^"Glow") as Light3D).visible = not off
	for mesh: MeshInstance3D in lamp.find_children("*", "MeshInstance3D", true, false):
		for i in mesh.mesh.get_surface_count():
			if mesh.mesh.surface_get_material(i).resource_name != "isik":
				continue
			var dark: StandardMaterial3D = null
			if off:
				dark = StandardMaterial3D.new()
				dark.albedo_color = Color(0.78, 0.70, 0.57)
				dark.roughness = 0.8
				dark.cull_mode = BaseMaterial3D.CULL_DISABLED
			mesh.set_surface_override_material(i, RoomLight.adapt(dark) if dark else null)


func _toggle_tune(item: Item) -> void:
	Sfx.play(&"dugme", item.center(), -6.0, 0.8)
	if _playing.has(item):
		_playing[item].queue_free()
		_playing.erase(item)
		item.get_node(^"Notes").queue_free()
		return
	if item.role == &"radyo":
		Sfx.play(&"radyo", item.center(), -10.0)
	var speaker := AudioStreamPlayer3D.new()
	speaker.stream = Music.track(TUNES[item.role])
	speaker.bus = &"Radyo"
	speaker.unit_size = 2.4
	speaker.volume_db = SILENT
	item.add_child(speaker)
	speaker.play(randf_range(0.0, 20.0))
	_playing[item] = speaker
	var notes := Effects.stream(item, item.center() + Vector3.UP * item.box.size.y * 0.5, &"nota", {
		count = 5, seconds = 2.4, size = 0.075, speed = 0.36, spread = 26.0, gravity = -0.02, damping = 0.03, color = Color(0.20, 0.38, 0.40)})
	notes.name = "Notes"


## Ekranda küçük bir balık yüzer; camı kırılırsa ekran da onunla gider.
func _toggle_screen(tv: Item) -> void:
	Sfx.play(&"dugme", tv.center(), -6.0, 0.8)
	var old := tv.get_node_or_null(^"Screen")
	if old:
		old.name = "OldScreen"
		old.queue_free()
		return
	var screen := MeshInstance3D.new()
	screen.name = "Screen"
	var glass := QuadMesh.new()
	glass.size = SCREEN_SIZE
	var paint := ShaderMaterial.new()
	paint.shader = preload("res://game/world/tv.gdshader")
	glass.material = paint
	screen.mesh = glass
	screen.position = SCREEN
	screen.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	screen.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
	tv.add_child(screen)
	var glow := OmniLight3D.new()
	glow.position = Vector3(0.0, 0.0, 0.22)
	glow.light_color = Color(0.45, 0.85, 0.95)
	glow.light_energy = 0.0
	glow.omni_range = 1.9
	screen.add_child(glow)
	var warm := screen.create_tween().set_parallel()
	warm.tween_method(func(power: float) -> void: paint.set_shader_parameter("power", power), 0.0, 1.0, 0.45)
	warm.tween_property(glow, "light_energy", 0.45, 0.6)
	Sfx.play(&"radyo", tv.center(), -16.0, 1.4)
