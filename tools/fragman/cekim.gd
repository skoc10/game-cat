extends SceneTree
## Tanıtım videosunun çekimleri. Her çekim ayrı bir film olarak oyunun içinden kaydedilir; tools/fragman/cek.sh çağırır.
##
## Müzik kaydedilmez, kurguda eklenir. Betik "KADRAJ ad bas son" satırıyla hangi karelerin
## kullanılacağını bildirir; öncesi sahnenin hazırlanmasıdır.
##
## Prova: PROVA=klasör verilirse film yerine her 20 karede bir küçük resim saklanır.

## Kuş bakışı kamera kedinin gövdesini görür, oyuncunun önündeki patileri görmez.
const FILM_MASK := 0xFFFFF & ~(1 << 18)

var main: Node
var save: Node
var settings: Node
var film: Camera3D
var _rolling := false
var _from := 0
var _shot := ""
var _rehearsal := ""


## Kareyi, bütün düğümler yerini aldıktan sonra çizer; pencere başka bir pencerenin altındayken de.
class Painter extends Node:
	func _process(delta: float) -> void:
		# Adım süresi verilmezse parçacıklar ve dalgalar donar.
		RenderingServer.force_draw(false, delta)


func _initialize() -> void:
	DisplayServer.window_set_flag(DisplayServer.WINDOW_FLAG_NO_FOCUS, true)
	RenderingServer.render_loop_enabled = false
	_rehearsal = OS.get_environment("PROVA")
	var started := Time.get_ticks_msec()
	process_frame.connect(func() -> void:
		if Time.get_ticks_msec() - started > 240000:
			print("BEKÇİ: süre doldu")
			quit(3))
	process_frame.connect(_keep_still)
	_run.call_deferred()


func _run() -> void:
	seed(4)
	_shot = OS.get_cmdline_user_args()[0]
	var folder := "user://fragman_%s_%s" % [_shot, OS.get_environment("DIL")]
	save = root.get_node("Save")
	save.use(folder)
	save.wipe()
	settings = root.get_node("Settings")
	settings.use_file(folder + "/ayar.cfg")
	settings.quality = 2
	settings.language = OS.get_environment("DIL") if OS.has_environment("DIL") else "tr"
	AudioServer.set_bus_mute(AudioServer.get_bus_index(&"Muzik"), true)
	var painter := Painter.new()
	painter.process_priority = 4096
	painter.process_mode = Node.PROCESS_MODE_ALWAYS
	root.add_child(painter)
	await call(_shot)
	save.wipe()
	root.get_node("Sfx").silence()
	root.get_node("Music").silence()
	quit()


# --- Araçlar ---

## Oyunu verilen bölümde açar.
func open(chapter := 0, hour := &"", look := {}) -> void:
	save.opening_seen = true
	save.cat_name = "Zeytin"
	save.chapter = chapter
	if look:
		save.look = look
	var chapters: Array = load("res://game/missions/story.gd").CHAPTERS
	for i in chapter:
		for id: StringName in chapters[i].missions:
			save.done.append(id)
		save.done.append(chapters[i].key)
	await _start()
	main.wake_up()
	main.playing = false
	main.hud.hide()
	main.nine.can_get_angry = false
	for room: StringName in [&"mutfak", &"banyo", &"yatak"]:
		main.house.open_room(room, true)
	if hour:
		main.house.daylight.set_time(hour)


func _start() -> void:
	main = load("res://game/main.tscn").instantiate()
	root.add_child(main)
	current_scene = main
	# Film ağır ağır kaydedildiği için ekran kartı en keskin hâliyle çizebilir.
	main.sharpness.set_process(false)
	if not _rehearsal:
		root.scaling_3d_mode = Viewport.SCALING_3D_MODE_BILINEAR
		root.scaling_3d_scale = 1.5
		root.msaa_3d = Viewport.MSAA_4X
	film = Camera3D.new()
	film.cull_mask = FILM_MASK
	film.fov = 42.0
	film.attributes = main.cat.camera.attributes
	main.add_child(film)
	await go(0.4)


func go(seconds: float) -> void:
	for i in roundi(seconds * 60.0):
		await process_frame


func action() -> void:
	_from = Engine.get_process_frames()
	_rolling = true


func cut() -> void:
	print("KADRAJ %s %d %d" % [_shot, _from, Engine.get_process_frames()])
	_rolling = false


func _keep_still() -> void:
	if _rolling and _rehearsal and (Engine.get_process_frames() - _from) % 20 == 1:
		root.get_texture().get_image().save_png("%s/%s_%03d.png" % [_rehearsal, _shot, Engine.get_process_frames() - _from])


func send(name: String, down: bool) -> void:
	var event := InputEventAction.new()
	event.action = name
	event.pressed = down
	Input.parse_input_event(event)


func press(name: String, seconds := 0.08) -> void:
	send(name, true)
	await go(seconds)
	send(name, false)


## Kedinin gözünü bir noktaya çevirir.
func aim(at: Vector3) -> void:
	var way: Vector3 = at - main.cat.camera.global_position
	main.cat.head.rotation.y = atan2(-way.x, -way.z)
	main.cat.camera.rotation.x = atan2(way.y, Vector2(way.x, way.z).length())


func stand(at: Vector3, look: Vector3) -> void:
	main.cat.place(at, look - at)
	await go(0.25)
	aim(look)


## Göz iki nokta arasında yumuşakça gezinir.
func glide(from: Vector3, to: Vector3, seconds: float) -> void:
	for i in roundi(seconds * 60.0):
		aim(from.lerp(to, smoothstep(0.0, 1.0, float(i) / (seconds * 60.0))))
		await process_frame


## Kuş bakışı kamera iki yer arasında kayar.
func dolly(from: Vector3, look_from: Vector3, to: Vector3, look_to: Vector3, seconds: float) -> void:
	film.make_current()
	for i in roundi(seconds * 60.0):
		var share := smoothstep(0.0, 1.0, float(i) / (seconds * 60.0)) * 0.6 + float(i) / (seconds * 60.0) * 0.4
		film.look_at_from_position(from.lerp(to, share), look_from.lerp(look_to, share))
		await process_frame


func nine_at(room: StringName, spot: String) -> void:
	main.nine.release(main)
	main.nine.appear(room, spot)
	main.nine.ask(main, room, spot)


func item(path: String) -> Node3D:
	return main.house.item(path)


func shove(path: String, push: Vector3) -> void:
	var thing := item(path)
	if thing:
		thing.shove(push, thing.center())


# --- Çekimler ---

## Yağmurlu gece: kapı çalınır, ışık yanar, Nine kapıyı açar.
func yagmur() -> void:
	await _start()
	main.title.new_requested.emit()
	# Ev arkadaşı seçiminin iki ekranı çekime girmez; ilk seçenek (Nine) olduğu gibi kabul edilir.
	main.who_menu.go_on()
	main.who_menu.go_on()
	await go(6.4)
	main.opening._skip.modulate.a = 0.0
	main.opening._hint.modulate.a = 0.0
	main.hud.hide()
	aim(Vector3(4.0, 0.62, 2.5))
	await go(0.2)
	action()
	await glide(Vector3(4.0, 0.62, 2.5), Vector3(4.0, 0.74, 2.5), 0.9)
	await press("meow")
	await glide(Vector3(4.0, 0.74, 2.5), Vector3(4.0, 0.95, 2.5), 5.6)
	cut()


## Sabah: Nine örgü örer; kedi sehpanın üstünden onu süzer.
func sabah() -> void:
	await open(0, &"sabah")
	nine_at(&"salon", "Knit")
	main.cat.place(Vector3(1.26, 0.45, 0.56), Vector3(1.0, 0, -1.9))
	main.cat.forced_pose = &"sit"
	film.fov = 40.0
	film.make_current()
	film.look_at_from_position(Vector3(1.02, 0.86, 1.62), Vector3(1.86, 0.70, -0.9))
	await go(1.6)
	aim(Vector3(2.36, 0.95, -1.55))
	await go(0.4)
	action()
	await dolly(Vector3(1.02, 0.86, 1.62), Vector3(1.86, 0.70, -0.9), Vector3(1.10, 0.76, 1.32), Vector3(1.88, 0.68, -0.9), 4.2)
	cut()


## Oyunun imzası: fincanı masanın kenarından santim santim itmek. Arkada Nine örgüsünde.
func fincan() -> void:
	await open(0, &"sabah")
	nine_at(&"salon", "Knit")
	for path in main.house.paths_in("salon"):
		var thing := item(path)
		if thing and AABB(Vector3(1.0, 0.40, 0.40), Vector3(0.56, 0.5, 1.1)).has_point(thing.center()) and thing.kind != &"fincan":
			thing.queue_free()
	var cup := _cup()
	cup.global_transform = Transform3D(Basis(Vector3.UP, 2.4), Vector3(1.42, 0.430, 0.66))
	cup.reset_physics_interpolation()
	await stand(Vector3(1.27, 0.45, 1.06), cup.center())
	await go(0.8)
	action()
	await go(0.35)
	send("paw", true)
	var low: Vector3 = cup.center()
	var high := Vector3(1.85, 0.62, -0.45)
	for i in roundi(4.7 * 60.0):
		if i > 14 and i < 130:
			main.cat.paws.move_hand(Vector2(0.0002, -0.0036))
		aim(low.lerp(high, smoothstep(0.0, 1.0, clampf(i / 70.0, 0.0, 1.0)) * 0.62))
		if i == 135:
			send("paw", false)
		if i == 116:
			main.nine.startle()
		await process_frame
	cut()


func _cup() -> Node3D:
	for path in main.house.paths_in("salon"):
		var thing := item(path)
		if thing and thing.kind == &"fincan" and thing.global_position.distance_to(Vector3(1.40, 0.43, 0.80)) < 0.2:
			return thing
	return null


## Raftaki dört vazo art arda; kedi kanepenin kolundan uzanır.
func vazolar() -> void:
	await open(0, &"sabah")
	nine_at(&"mutfak", "Look")
	await stand(Vector3(0.10, 0.80, 1.74), Vector3(-0.21, 1.17, 2.31))
	await go(1.0)
	print("vazolar kedi ", main.cat.global_position)
	action()
	await go(0.2)
	for n in 4:
		var vase := item("salon/Vazolar/Vazo%d" % (n + 1))
		var at: Vector3 = vase.center()
		for i in 9:
			aim((main.cat.camera.global_position + main.cat.look_direction() * 0.7).lerp(at, 0.35))
			await process_frame
		send("paw", true)
		await go(0.06)
		send("paw", false)
		vase.shove(Vector3(0.15 - 0.1 * n, 0.55, -1.15), vase.center())
		await go(0.14)
	await glide(Vector3(0.37, 1.05, 2.31), Vector3(0.10, 0.0, 2.12), 1.0)
	await go(0.5)
	cut()


## Mutfakta tencere tava orkestrası.
func tencere() -> void:
	await open(1, &"ogle")
	nine_at(&"salon", "Knit")
	var pans: Array = main.house.paths_in("mutfak/Askidakiler")
	var middle: Vector3 = (item(pans[0]).center() + item(pans[-1]).center()) * 0.5
	await stand(Vector3(middle.x - 0.3, 0.02, middle.z + 1.7), middle + Vector3.DOWN * 0.25)
	main.cat.paws.hide_watch()
	await go(1.0)
	action()
	glide(middle + Vector3.DOWN * 0.2, middle + Vector3.DOWN * 0.75, 2.8)
	await go(0.2)
	for path: String in pans:
		shove(path, Vector3(0.25, 0.3, 1.5))
		await go(0.22)
	await go(1.6)
	cut()


## Un çuvalı patlar, bembeyaz kedi Nine'yi korkutur.
func un() -> void:
	await open(1, &"ogle")
	main.story.give(&"un")
	nine_at(&"mutfak", "Look")
	await go(0.6)
	var sack := item("mutfak/UnCuvali")
	main.cat.place(Vector3(1.55, 0.01, -5.25), Vector3(0, 0, -1))
	await go(0.2)
	sack.apply_central_impulse(Vector3(0, 0.4, 1.9) * sack.mass)
	await go(1.6)
	var nine := Vector3(1.10, 0.0, -3.30)
	var facing := Vector3(0.75, 0.0, -0.66).normalized()
	main.nine.global_position = nine
	main.nine._facing = facing
	main.nine.rotation.y = atan2(-facing.x, -facing.z)
	main.nine.reset_physics_interpolation()
	main.cat.place(nine + facing * 1.05 + Vector3.UP * 0.02, -facing)
	main.cat.cover_in_flour(60.0)
	main.hud.hide()
	film.fov = 54.0
	film.make_current()
	film.look_at_from_position(Vector3(2.66, 0.66, -2.74), Vector3(1.55, 0.66, -3.68))
	await go(1.0)
	action()
	dolly(Vector3(2.66, 0.66, -2.74), Vector3(1.55, 0.66, -3.68), Vector3(2.58, 0.62, -2.80), Vector3(1.52, 0.68, -3.66), 3.2)
	await go(0.55)
	await press("meow")
	await go(2.6)
	cut()


## Küvetten taşan köpüğün içinde kedi ve ördekler.
func kopuk() -> void:
	await open(2, &"ikindi")
	nine_at(&"salon", "Knit")
	var foam: Node = main.story.give(&"kopuk")
	main.hud.hide()
	await go(0.5)
	foam._foam.grow_to(1.0)
	var spots := [Vector3(7.05, 0.10, -2.52), Vector3(8.05, 0.10, -2.42), Vector3(7.62, 0.12, -2.42)]
	var ducks: Array = main.house.paths_in("banyo/Ordekler")
	for i in mini(3, ducks.size()):
		var duck := item(ducks[i])
		duck.global_transform = Transform3D(Basis(Vector3.UP, 2.6 + i * 0.7), spots[i])
		duck.reset_physics_interpolation()
	main.cat.place(Vector3(7.42, 0.02, -2.66), Vector3(-0.9, 0, 0.75))
	main.cat.forced_pose = &"sit"
	film.fov = 44.0
	film.make_current()
	film.look_at_from_position(Vector3(6.48, 0.44, -1.96), Vector3(7.60, 0.34, -3.02))
	await go(1.4)
	action()
	foam.finish()
	await dolly(Vector3(6.48, 0.44, -1.96), Vector3(7.60, 0.34, -3.02), Vector3(6.62, 0.36, -2.04), Vector3(7.55, 0.28, -2.95), 3.2)
	cut()


## Yastıklar patlar, oda tüye boğulur.
func tuy() -> void:
	await open(3, &"aksam")
	nine_at(&"salon", "Knit")
	var mission: Node = main.story.give(&"tuy")
	main.hud.hide()
	await go(0.5)
	var paths: Array = main.house.paths_in("yatak/Yastiklar")
	await stand(Vector3(7.55, 0.80, 1.55), Vector3(7.55, 0.80, 0.0))
	var bed: float = main.cat.global_position.y
	var spots := [Vector3(7.28, bed + 0.02, 0.98), Vector3(7.80, bed + 0.02, 0.94), Vector3(7.55, bed + 0.02, 0.62)]
	for i in 3:
		var pillow := item(paths[i])
		pillow.global_transform = Transform3D(Basis(Vector3.UP, 0.4 * i), spots[i])
		pillow.linear_velocity = Vector3.ZERO
		pillow.reset_physics_interpolation()
	main.cat.paws.hide_watch()
	await go(1.0)
	aim(item(paths[0]).center())
	action()
	await go(0.15)
	for path: String in paths:
		var at: Vector3 = item(path).center()
		for i in 8:
			aim((main.cat.camera.global_position + main.cat.look_direction() * 0.7).lerp(at, 0.4))
			await process_frame
		send("paw", true)
		await go(0.07)
		send("paw", false)
		mission._burst(path)
		await go(0.24)
	await glide(Vector3(7.55, bed + 0.1, 0.62), Vector3(7.75, bed + 0.75, -0.6), 1.7)
	cut()


## Saat titrer, görev yukarıdaki kutuda belirir.
func gorev() -> void:
	await open(0, &"sabah")
	nine_at(&"salon", "Knit")
	await stand(Vector3(2.35, 0.02, 0.25), Vector3(-2.0, 0.72, 0.1))
	main.playing = true
	main.hud.show()
	main.hud._list.modulate.a = 0.0
	await go(0.6)
	action()
	main.story.give(&"sangir")
	await go(4.4)
	cut()


## Mini oyun: yer lav olmuş; kedi mobilyadan mobilyaya atlar.
func lav() -> void:
	await open(1, &"sabah")
	nine_at(&"mutfak", "Look")
	main.story.give(&"lav")
	main.hud.hide()
	main.cat.place(Vector3(1.24, 0.46, 0.62), Vector3(-0.42, 0, -1.0))
	film.fov = 48.0
	film.make_current()
	var from := Vector3(2.46, 0.80, 0.30)
	film.look_at_from_position(from, Vector3(1.05, 0.52, -0.05))
	await go(4.0)
	action()
	dolly(from, Vector3(1.05, 0.52, -0.05), from + Vector3(-0.05, 0, -0.35), Vector3(0.72, 0.55, -0.75), 2.9)
	await go(0.35)
	main.cat.head.rotation.y = atan2(0.55, 1.55)
	main.cat.run_speed = 2.35
	send("move_forward", true)
	send("run", true)
	await go(0.10)
	await press("jump", 0.12)
	await go(0.50)
	send("move_forward", false)
	send("run", false)
	await go(2.0)
	cut()


## Mini oyun: holde kedi lobutlarla bowling.
func bowling() -> void:
	await open(2, &"ogle")
	nine_at(&"salon", "Knit")
	var game: Node = main.story.give(&"bowling")
	main.hud.hide()
	await go(1.0)
	main.cat.place(Vector3(4.0, 0.02, -1.80), Vector3(0, 0, -1))
	film.fov = 40.0
	film.make_current()
	film.look_at_from_position(Vector3(3.44, 0.34, -3.98), Vector3(4.10, 0.13, -5.10))
	await go(0.6)
	var apple: Node3D = game._apples[1]
	apple.global_position = Vector3(4.03, 0.24, -2.2)
	apple.reset_physics_interpolation()
	action()
	apple.sleeping = false
	apple.apply_central_impulse(Vector3(0.0, 1.5, -7.2) * apple.mass)
	dolly(Vector3(3.44, 0.34, -3.98), Vector3(4.10, 0.13, -5.10), Vector3(3.50, 0.30, -4.10), Vector3(4.08, 0.13, -5.16), 1.9)
	await go(1.9)
	cut()


## Kovalamaca: kedi holden kameraya doğru kaçar, arkasında süpürgeli Nine.
func kovala() -> void:
	await open(1, &"ogle", {"coat": "gri_tekir"})
	nine_at(&"hol", "Door")
	main.nine.release(main)
	main.nine.global_position = Vector3(4.05, 0.0, 1.9)
	main.nine.reset_physics_interpolation()
	main.cat.place(Vector3(4.0, 0.02, 0.35), Vector3(0, 0, -1))
	film.fov = 34.0
	film.make_current()
	film.look_at_from_position(Vector3(4.12, 0.34, -5.2), Vector3(4.0, 0.62, 0.5))
	await go(0.5)
	main.nine.can_get_angry = true
	main.nine._start_chase()
	await go(0.55)
	action()
	send("run", true)
	send("move_forward", true)
	for i in roundi(1.75 * 60.0):
		main.cat.head.rotation.y = lerp_angle(main.cat.head.rotation.y, 0.0, 0.2)
		var cat: Vector3 = main.cat.global_position
		film.look_at_from_position(Vector3(4.12, 0.34, -5.2), Vector3(4.0, 0.60, clampf(cat.z + 0.5, -4.2, 0.5)))
		await process_frame
	send("move_forward", false)
	send("run", false)
	cut()


## Yakalandı: Nine kediyi çamaşır sepetine koyar, kedi çoraplarla dışarı fırlar.
func sepet() -> void:
	await open(2, &"ikindi")
	nine_at(&"salon", "Knit")
	var hamper: Node3D = main.house.hamper
	await stand(Vector3(6.35, 0.02, -2.45), Vector3(5.38, 0.30, -1.83))
	hamper.lock_in(main.cat)
	await go(1.4)
	for i in 3:
		await press("jump")
		await go(0.45)
	film.fov = 48.0
	film.make_current()
	film.look_at_from_position(Vector3(6.75, 0.36, -2.95), Vector3(5.50, 0.36, -1.95))
	await go(0.2)
	action()
	dolly(Vector3(6.75, 0.36, -2.95), Vector3(5.50, 0.40, -1.95), Vector3(6.62, 0.33, -2.88), Vector3(5.75, 0.30, -2.15), 3.0)
	await go(0.45)
	await press("jump")
	await go(2.45)
	cut()


## Dolap: aynı kedi, sekiz ayrı kılık.
func dolap() -> void:
	await open(1, &"sabah")
	nine_at(&"mutfak", "Look")
	for path in main.house.paths_in("salon"):
		var thing := item(path)
		if thing and Vector2(thing.center().x + 0.78, thing.center().z - 1.55).length() < 0.55 and thing.center().y < 0.3:
			thing.queue_free()
	main.cat.place(Vector3(-0.93, 0.02, 1.72), Vector3(-0.05, 0, -1.0))
	main.cat.forced_pose = &"sit"
	film.fov = 31.0
	film.make_current()
	film.look_at_from_position(Vector3(-1.02, 0.29, 0.78), Vector3(-0.90, 0.205, 1.72))
	await go(1.4)
	var looks := [
		{"coat": "gri_tekir", "neck": "kirmizi_tasma"},
		{"coat": "sarman", "hat": "asci_sapkasi", "neck": "papyon"},
		{"coat": "smokin", "hat": "fotr", "glasses": "yuvarlak_gozluk", "neck": "atki"},
		{"coat": "uc_renkli", "hat": "cicek_taci", "clothes": "cizgili_tisort"},
		{"coat": "siyah", "hat": "tac", "clothes": "pelerin", "eyes": "kehribar"},
		{"coat": "krem", "hat": "denizci_kepi", "clothes": "yagmurluk"},
		{"coat": "lila", "hat": "hasir_sapka", "glasses": "gunes_gozlugu", "neck": "fular"},
		{"coat": "nane", "hat": "orgu_bere", "glasses": "kalpli_gozluk", "clothes": "lacivert_kazak"},
	]
	action()
	# Her kılık bir vuruş sürer: bu sahnenin müziği dakikada 104 vuruş.
	var shown := 0
	for n in looks.size():
		var worn: RefCounted = load("res://game/player/cat_look.gd").new()
		worn.from_dict(looks[n])
		main.cat.body.wear(worn)
		while shown < roundi((n + 1) * 3600.0 / 104.0):
			shown += 1
			await process_frame
	await go(0.4)
	cut()


## Lokma fanusta paniğe kapılır.
func lokma() -> void:
	await open(0, &"sabah")
	nine_at(&"mutfak", "Look")
	var bowl: Vector3 = main.house.lokma.global_position
	main.cat.place(Vector3(bowl.x + 0.62, 0.02, bowl.z + 0.40), Vector3(-1, 0, -0.5))
	film.fov = 34.0
	film.make_current()
	film.look_at_from_position(bowl + Vector3(0.44, 0.19, 0.60), bowl + Vector3.UP * 0.13)
	await go(1.4)
	action()
	dolly(bowl + Vector3(0.44, 0.19, 0.60), bowl + Vector3.UP * 0.13, bowl + Vector3(0.33, 0.17, 0.47), bowl + Vector3.UP * 0.14, 2.6)
	await go(0.9)
	main.house.lokma.panic(1.8)
	await go(1.7)
	cut()


## Barış: kedi Nine'nin kucağında, Nine örgüyü bırakıp onu sever.
func kucak() -> void:
	await open(0, &"aksam")
	nine_at(&"salon", "Knit")
	await go(0.8)
	var lap: Vector3 = main.nine._lap.global_position
	print("kucak ", lap)
	main.cat.place(lap + Vector3.UP * 0.04, main.nine._facing.cross(Vector3.UP))
	main.cat.forced_pose = &"loaf"
	var facing: Vector3 = main.nine._facing
	var side: Vector3 = facing.cross(Vector3.UP)
	var nine: Vector3 = main.nine.global_position
	film.fov = 40.0
	film.make_current()
	var from := nine + facing * 1.75 + side * 0.65 + Vector3.UP * 0.92
	film.look_at_from_position(from, nine + facing * 0.15 + Vector3.UP * 0.74)
	await go(0.8)
	action()
	dolly(from, nine + facing * 0.15 + Vector3.UP * 0.74, from - facing * 0.25, nine + facing * 0.15 + Vector3.UP * 0.76, 5.0)
	await go(0.3)
	main.cat.purr(true)
	main.nine.pet()
	load("res://game/world/effects.gd").hearts(main, lap + Vector3.UP * 0.34 + facing * 0.05, 8)
	await go(4.7)
	cut()


## "Kedi giremez" yazan kapı: holün ucunda, kilitli.
func kapi() -> void:
	await open(3, &"gece")
	nine_at(&"yatak", "Sleep")
	await stand(Vector3(3.62, 0.02, -4.62), Vector3(4.98, 0.30, -5.25))
	main.cat.paws.hide_watch()
	await go(1.2)
	action()
	await glide(Vector3(4.98, 0.30, -5.25), Vector3(4.98, 1.10, -5.25), 3.4)
	cut()


## Ana menü görüntüsü: uyuyan kedi, üstünde oyunun adı (düğmeler gizli).
func ad() -> void:
	save.opening_seen = true
	save.cat_name = "Zeytin"
	await _start()
	# Düğmeler gidince ad ortaya iner; filmde biraz da büyür.
	main.title._buttons.hide()
	var column: Control = main.title._buttons.get_parent()
	column.get_child(0).add_theme_font_size_override("font_size", 100)
	column.get_child(0).add_theme_constant_override("line_spacing", -24)
	column.get_child(1).add_theme_font_size_override("font_size", 26)
	for label in main.title._root.get_children():
		if label is Label:
			label.modulate.a = 0.0
	await go(1.2)
	action()
	await go(7.0)
	cut()
