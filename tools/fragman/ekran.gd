extends SceneTree
## Tanıtım sayfasının ekran görüntüleri; tools/fragman/ekran.sh çağırır.
##
## Kullanım: godot --path . --windowed --fixed-fps 60 --script res://tools/fragman/ekran.gd -- <klasör> <tr|en> <ad>…
## Her ad aşağıdaki işlevlerden biridir. Kayıtlı oyuna dokunmaz: kendi klasöründe çalışır.

## Dışarıdaki kamera kedinin gövdesini görür, oyuncunun önündeki patileri görmez.
const FILM_MASK := 0xFFFFF & ~(1 << 18)
const SIZE := Vector2i(1920, 1080)
## Sekmiş ışığın oturması için geçen süre (saniye).
const SETTLE := 4.5
## Kovalamaca bu kadar kare sürer; o karede süpürge havadadır, yüzünü kapatmaz.
const FRAMES := 41

var main: Node
var save: Node
var settings: Node
var film: Camera3D
var _folder := ""
var _language := ""


## Kareyi, bütün düğümler yerini aldıktan sonra çizer; pencere başka bir pencerenin altındayken de.
class Painter extends Node:
	func _process(delta: float) -> void:
		RenderingServer.force_draw(false, delta)


func _initialize() -> void:
	DisplayServer.window_set_flag(DisplayServer.WINDOW_FLAG_NO_FOCUS, true)
	RenderingServer.render_loop_enabled = false
	AudioServer.set_bus_mute(0, true)
	_run.call_deferred()


func _run() -> void:
	seed(4)
	root.mode = Window.MODE_WINDOWED
	root.size = SIZE
	var args := OS.get_cmdline_user_args()
	_folder = args[0]
	_language = args[1]
	save = root.get_node("Save")
	settings = root.get_node("Settings")
	var own := "user://ekran_%d" % OS.get_process_id()
	save.use(own)
	settings.use_file(own + "/ayar.cfg")
	settings.quality = 2
	settings.language = _language
	var painter := Painter.new()
	painter.process_priority = 4096
	painter.process_mode = Node.PROCESS_MODE_ALWAYS
	root.add_child(painter)
	for i in range(2, args.size()):
		save.wipe()
		await call(args[i])
		main.queue_free()
		main = null
		await go(0.2)
	save.wipe()
	root.get_node("Sfx").silence()
	root.get_node("Music").silence()
	quit()


# --- Araçlar ---

## Oyunu verilen bölümde açar. mate: [kim, kaçıncı takım].
func open(chapter: int, hour: StringName, look: Dictionary, mate := [&"nine", 0]) -> void:
	save.opening_seen = true
	save.cat_name = "Zeytin"
	save.chapter = chapter
	save.look = look
	save.who = mate[0]
	save.outfit = mate[1]
	save.mate_chosen = true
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
	main.house.daylight.set_time(hour, 0.0)


func _start() -> void:
	main = load("res://game/main.tscn").instantiate()
	root.add_child(main)
	current_scene = main
	main.sharpness.set_process(false)
	root.scaling_3d_mode = Viewport.SCALING_3D_MODE_BILINEAR
	root.scaling_3d_scale = 1.5
	root.msaa_3d = Viewport.MSAA_4X
	root.mesh_lod_threshold = 0.0
	film = Camera3D.new()
	film.cull_mask = FILM_MASK
	film.fov = 42.0
	film.attributes = main.cat.camera.attributes
	main.add_child(film)
	await go(0.4)


func go(seconds: float) -> void:
	for i in roundi(seconds * 60.0):
		await process_frame


func shot(name: String) -> void:
	root.get_texture().get_image().save_jpg("%s/%s.jpg" % [_folder, name], 0.93)
	print("RESİM ", name)


func send(name: String, down: bool) -> void:
	var event := InputEventAction.new()
	event.action = name
	event.pressed = down
	Input.parse_input_event(event)


func aim(at: Vector3) -> void:
	var way: Vector3 = at - main.cat.camera.global_position
	main.cat.head.rotation.y = atan2(-way.x, -way.z)
	main.cat.camera.rotation.x = atan2(way.y, Vector2(way.x, way.z).length())


func stand(at: Vector3, look: Vector3) -> void:
	main.cat.place(at, look - at)
	await go(0.25)
	aim(look)


## Dışarıdaki kamerayı kurar; odanın ışığı ona göre hesaplanır.
func watch(from: Vector3, to: Vector3, fov := 42.0) -> void:
	film.fov = fov
	film.look_at_from_position(from, to)
	film.make_current()
	main.house.light_for(from)
	# Kedi tam çekerken gözünü kırpmasın.
	main.cat.body._blink_wait = 99.0


func nine_at(room: StringName, spot: String) -> void:
	main.nine.release(main)
	main.nine.appear(room, spot)
	main.nine.ask(main, room, spot)


func item(path: String) -> Node3D:
	return main.house.item(path)


## Verilen kutunun içindeki küçük eşyaları kaldırır; görüntüyü kapatanlar için.
func clear(room: String, box: AABB, but: Array[StringName] = []) -> void:
	for path: String in main.house.paths_in(room):
		var thing := item(path)
		if thing and box.has_point(thing.center()) and thing.kind not in but:
			thing.queue_free()


func _put(thing: Node3D, at: Vector3, yaw := 0.0) -> void:
	thing.global_transform = Transform3D(Basis(Vector3.UP, yaw), at)
	thing.linear_velocity = Vector3.ZERO
	thing.angular_velocity = Vector3.ZERO
	thing.reset_physics_interpolation()


# --- Resimler ---

## Baştaki seçim: Pamuk Nine mi, Mina mı?
func arkadas() -> void:
	save.opening_seen = true
	await _start()
	main.who_menu.open()
	await go(2.4)
	shot("01-ev-arkadasi-" + _language)


## Fincanı masadan itmek; arkada Nine örgüsünde.
func fincan() -> void:
	await open(0, &"sabah", {"coat": "gri_tekir"})
	nine_at(&"salon", "Knit")
	clear("salon", AABB(Vector3(1.2, 0.40, 0.75), Vector3(0.9, 0.5, 1.5)), [&"fincan"])
	var cup: Node3D
	for path: String in main.house.paths_in("salon"):
		var thing := item(path)
		if thing and thing.kind == &"fincan" and thing.center().distance_to(Vector3(1.72, 0.47, 1.31)) < 0.15:
			cup = thing
	_put(cup, Vector3(1.80, cup.global_position.y, 1.02), 2.4)
	await stand(Vector3(1.50, 0.46, 1.60), cup.center())
	var low: Vector3 = cup.center()
	aim(low.lerp(Vector3(2.60, 0.80, -1.3), 0.34))
	await go(SETTLE)
	aim(low)
	send("paw", true)
	for i in 34:
		aim(low.lerp(Vector3(2.60, 0.80, -1.3), smoothstep(0.0, 1.0, clampf(i / 30.0, 0.0, 1.0)) * 0.34))
		if i > 14:
			main.cat.paws.move_hand(Vector2(0.0002, -0.0022))
		await process_frame
	shot("02-fincan")
	send("paw", false)


## Kedinin odası: asma köprüde kedi, ortada Mina.
func kedi_odasi() -> void:
	await open(1, &"sabah", {"coat": "pembe_seker", "neck": "kalp_madalyon", "tail": "kuyruk_fiyongu"}, [&"mina", 0])
	nine_at(&"kedi", "Look")
	main.cat.place(Vector3(-6.75, 1.72, -1.98), Vector3(1.0, 0, 0.7))
	watch(Vector3(-4.72, 1.42, 1.98), Vector3(-7.10, 0.92, -1.45), 66.0)
	await go(SETTLE)
	shot("03-kedi-odasi")


## Saat titrer, görev yukarıdaki kutuda belirir.
func saat() -> void:
	await open(0, &"ogle", {"coat": "sarman"})
	nine_at(&"mutfak", "Look")
	await stand(Vector3(2.95, 0.02, 0.35), Vector3(-2.2, 0.80, 0.55))
	main.playing = true
	main.hud.show()
	main.hud._list.modulate.a = 0.0
	await go(SETTLE)
	main.story.give(&"sangir")
	await go(2.7)
	shot("04-gorev-saati-" + _language)


## Kovalamaca: kedi kameraya doğru kaçar, arkasında süpürgeli Mina.
func kovala() -> void:
	await open(1, &"ogle", {"coat": "smokin", "neck": "papyon"}, [&"mina", 2])
	main.nine.release(main)
	main.nine.appear(&"hol", "Door")
	main.nine.global_position = Vector3(4.62, 0.0, 1.0)
	main.nine.reset_physics_interpolation()
	main.cat.place(Vector3(4.60, 0.02, -0.35), Vector3(0, 0, -1))
	watch(Vector3(4.86, 0.32, -4.3), Vector3(4.6, 0.62, 0.2), 36.0)
	await go(SETTLE)
	main.nine.can_get_angry = true
	# Arada bir süpürge yerine kaşık kapar; resimde süpürge olsun.
	main.nine.get_script().set("spoon_chance", 0.0)
	main.nine._start_chase()
	await go(0.55)
	send("run", true)
	send("move_forward", true)
	for i in FRAMES:
		main.cat.head.rotation.y = lerp_angle(main.cat.head.rotation.y, 0.0, 0.2)
		watch(Vector3(4.86, 0.32, -4.3), Vector3(4.62, 0.58, clampf(main.cat.global_position.z + 0.6, -3.0, 0.6)), 36.0)
		await process_frame
	shot("05-kovalamaca")
	send("move_forward", false)
	send("run", false)


## Un çuvalı patlamış, bembeyaz kedi Nine'yi korkutuyor.
func un() -> void:
	await open(1, &"ogle", {"coat": "gri_tekir"}, [&"nine", 0])
	main.story.give(&"un")
	nine_at(&"mutfak", "Look")
	await go(0.6)
	var sack := item("mutfak/UnCuvali")
	sack.apply_central_impulse(Vector3(0, 0.4, 1.9) * sack.mass)
	await go(1.6)
	var nine := Vector3(2.50, 0.0, -5.45)
	var facing := Vector3(-0.95, 0.0, 0.12).normalized()
	main.nine.global_position = nine
	main.nine._facing = facing
	main.nine.rotation.y = atan2(-facing.x, -facing.z)
	main.nine.reset_physics_interpolation()
	main.cat.place(nine + facing * 1.05 + Vector3.UP * 0.02, -facing)
	main.hud.hide()
	watch(Vector3(1.12, 0.50, -3.62), Vector3(1.96, 0.66, -5.50), 52.0)
	await go(SETTLE)
	main.cat.cover_in_flour(60.0)
	await go(0.3)
	send("meow", true)
	await go(0.08)
	send("meow", false)
	# Oyunda kedi miyavlayınca silkinip temizlenir; resimde bembeyaz kalsın.
	main.cat.cover_in_flour(60.0)
	await go(0.72)
	shot("06-un-hayaleti")


## Mini oyun: yer lav olmuş, kedi koltuğun tepesinde.
func lav() -> void:
	await open(1, &"sabah", {"coat": "siyah", "hat": "tac", "clothes": "pelerin"})
	nine_at(&"mutfak", "Look")
	main.story.give(&"lav")
	main.hud.hide()
	main.cat.place(Vector3(1.18, 0.50, -1.32), Vector3(0.9, 0, 0.7))
	watch(Vector3(2.75, 0.88, 0.62), Vector3(0.55, 0.50, -1.05), 54.0)
	await go(SETTLE)
	shot("07-yer-lav")


## Miyavoke sahnesi.
func sahne() -> void:
	await open(2, &"gece", {"coat": "gokkusagi", "glasses": "yildiz_gozluk", "back": "melek_kanadi"}, [&"mina", 0])
	nine_at(&"salon", "Knit")
	var game: Node = main.story.give(&"miyavoke")
	main.hud.hide()
	main.cat.place(Vector3(-8.20, 0.17, 2.48), Vector3(0.25, 0, -1))
	watch(Vector3(-7.86, 0.44, 1.22), Vector3(-8.40, 0.49, 2.62), 43.0)
	await go(SETTLE)
	if game:
		main.cat.forced_pose = &"sit"
	await go(0.5)
	shot("08-miyavoke")


## Küvetten taşan köpük.
func kopuk() -> void:
	await open(2, &"ogle", {"coat": "siyam", "neck": "papyon"}, [&"mina", 0])
	main.story.give(&"kopuk")
	main.house.light_for(Vector3(8.6, 0.6, -3.4))
	_stand_mate(&"banyo", "Look", Vector3(7.86, 0.0, -3.98), Vector3(9.0, 0.0, -3.5))
	main.cat.place(Vector3(9.44, 0.02, -3.86), Vector3(0.15, 0, 1))
	watch(Vector3(9.30, 0.78, -2.16), Vector3(8.62, 0.58, -4.40), 60.0)
	await go(SETTLE - 1.5)
	var tub: Node3D = main.house.tub
	var along := 0
	for path: String in main.house.paths_in("banyo/Sampuanlar"):
		_put(item(path), tub.surface() + Vector3(-0.42 + 0.26 * along, 0.02, 0.0), along * 1.1)
		along += 1
		await go(0.3)
	await go(2.4)
	main.nine.startle("N_BOO1")
	await go(0.75)
	shot("09-kopuk")


## Patlayan yastıklar: tüyler odanın her yerinde.
func tuy() -> void:
	await open(3, &"ogle", {"coat": "sarman", "hat": "tac"}, [&"nine", 1])
	main.story.give(&"tuy")
	_stand_mate(&"yatak", "Wardrobe", Vector3(7.12, 0.0, 0.92), Vector3(8.7, 0.0, 1.2))
	main.cat.place(Vector3(8.72, 0.62, 1.16), Vector3(0.10, 0, -1))
	watch(Vector3(9.10, 0.98, -1.02), Vector3(8.06, 0.80, 1.60), 60.0)
	await go(SETTLE)
	var mission: Object = main.story.tracked
	for path: String in main.house.paths_in("yatak/Yastiklar"):
		mission._burst(path)
		await go(0.12)
	main.nine.startle("N_BOO1")
	await go(0.80)
	shot("10-tuy-firtinasi")


## Ev arkadaşını verilen yere, verilen yöne bakarak diker.
func _stand_mate(room: StringName, spot: String, at: Vector3, look: Vector3) -> void:
	nine_at(room, spot)
	main.nine.global_position = at
	main.nine._facing = (Vector3(look.x, at.y, look.z) - at).normalized()
	main.nine.rotation.y = atan2(-main.nine._facing.x, -main.nine._facing.z)
	main.nine.reset_physics_interpolation()


## Dolabın önünde süslenmiş kedi.
func dolap() -> void:
	await open(1, &"sabah", {"coat": "lila", "hat": "kurbaga_sapka", "clothes": "cilek_tulumu", "neck": "kalp_madalyon", "paws": "pembe_patik", "back": "peri_kanadi"})
	nine_at(&"mutfak", "Look")
	clear("salon", AABB(Vector3(-1.9, -0.1, 1.2), Vector3(1.7, 0.45, 1.3)))
	main.cat.place(Vector3(-1.02, 0.02, 2.02), Vector3(-0.05, 0, -1.0))
	main.cat.forced_pose = &"sit"
	watch(Vector3(-1.24, 0.42, 0.74), Vector3(-0.94, 0.34, 2.10), 34.0)
	await go(SETTLE)
	shot("11-dolap")


## Barış: kedi Nine'nin kucağında.
func kucak() -> void:
	await open(0, &"aksam", {"coat": "krem", "neck": "papyon"}, [&"nine", 0])
	nine_at(&"salon", "Knit")
	await go(0.8)
	var lap: Vector3 = main.nine._lap.global_position
	var facing: Vector3 = main.nine._facing
	var side: Vector3 = facing.cross(Vector3.UP)
	var nine: Vector3 = main.nine.global_position
	main.cat.place(lap + Vector3.UP * 0.04, side)
	main.cat.forced_pose = &"loaf"
	watch(nine + facing * 1.65 + side * 0.55 + Vector3.UP * 0.92, nine + facing * 0.15 + Vector3.UP * 0.76, 40.0)
	await go(SETTLE)
	main.cat.purr(true)
	main.nine.pet()
	load("res://game/world/effects.gd").hearts(main, lap + Vector3.UP * 0.46 + side * 0.52, 8)
	await go(0.55)
	shot("12-kucak")


## "Kedi giremez" yazan kapı.
func kapi() -> void:
	await open(3, &"sabah", {"coat": "gri_tekir"})
	nine_at(&"yatak", "Sleep")
	await stand(Vector3(4.30, 0.02, -5.62), Vector3(5.75, 0.86, -6.45))
	main.cat.paws.hide_watch()
	await go(SETTLE)
	shot("13-kirmizi-kapi-" + _language)


## Duvardaki fare Fındık, salondaki kapısının önünde kediye görev verirken.
func findik() -> void:
	await open(0, &"sabah", {"coat": "sarman", "neck": "kalp_madalyon"})
	nine_at(&"mutfak", "Look")
	var door: Node3D = main.house.mouse_doors[&"salon"]
	var front := door.global_basis.z.normalized()
	var side := front.cross(Vector3.UP)
	main.cat.place(door.global_position + front * 0.46 + side * 0.04 + Vector3.UP * 0.02, -front - side * 0.25)
	main.cat.forced_pose = &"sit"
	watch(door.global_position + front * 0.36 - side * 0.86 + Vector3.UP * 0.21, door.global_position + front * 0.24 + Vector3.UP * 0.155, 38.0)
	await go(SETTLE)
	door.come_out()
	await go(1.6)
	door.findik.play(&"wave", 1.4)
	await go(0.5)
	shot("14-findik")


## Bütün görevlerin dizildiği ekran.
func gorevler() -> void:
	await open(1, &"sabah", {"coat": "gri_tekir"})
	for id: StringName in [&"tirmik", &"havuz", &"zirve", &"domino", &"sarkac", &"soba"]:
		save.done.erase(id)
	save.done.append_array([&"pasta", &"lav"])
	main.playing = true
	main.story.running = true
	main.story.chapter = 1
	main.story.give(&"zirve").add(1)
	await go(SETTLE)
	main.open_missions()
	for i in 600:
		if not main.missions.is_drawing():
			break
		await process_frame
	await go(0.4)
	shot("15-gorevler-" + _language)
	main.missions.close()


## Duvardaki uğur böceğine tırmanan kedi; Mina ağzı açık bakıyor.
func tirman() -> void:
	await open(0, &"sabah", {"coat": "sarman"}, [&"mina", 0])
	main.story.give(&"bocek")
	_stand_mate(&"salon", "Look", Vector3(2.62, 0.0, -2.22), Vector3(3.5, 0.0, -1.55))
	await stand(Vector3(3.10, 0.02, -1.62), Vector3(3.5, 0.3, -1.62))
	watch(Vector3(1.72, 1.24, 0.02), Vector3(2.98, 1.34, -1.80), 46.0)
	await go(SETTLE)
	send("move_forward", true)
	await go(0.1)
	send("jump", true)
	await go(0.06)
	send("jump", false)
	for i in 240:
		if main.cat.global_position.y > 1.38:
			break
		await process_frame
	send("move_forward", false)
	main.cat.camera.rotation.x = deg_to_rad(24.0)
	main.nine.startle("N_BOO1")
	await go(0.5)
	shot("16-tirman")


## Fındık'ın dolabı: makarasının üstünde sihirbaz kılığında, yanında kıyafetlerinin kartları.
func findik_dolabi() -> void:
	await open(2, &"sabah", {"coat": "sarman"})
	main.findik_closet.open()
	for i in 600:
		if not main.findik_closet.is_drawing():
			break
		await process_frame
	await go(0.4)
	main.findik_closet._choose(&"sihirbaz")
	main.findik_closet._picked_card().grab_focus()
	await go(1.1)
	shot("18-findik-dolabi-" + _language)
	main.findik_closet._finish()


## Kıyafet ekranı: on takımın kartları, üstünde tekboynuz giymiş Mina.
func takimlar() -> void:
	save.opening_seen = true
	await _start()
	main.who_menu.open()
	await go(1.0)
	main.who_menu.pick(&"mina")
	await go(1.0)
	main.who_menu.go_on()
	await go(1.4)
	main.who_menu._outfits[8].grab_focus()
	main.who_menu.wear(8)
	await go(1.7)
	shot("17-takimlar-" + _language)
