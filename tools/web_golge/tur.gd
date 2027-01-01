extends Node
## Oyunda görülebilecek her şeyi bir kez çizdirir. tools/web_golge.sh bunu tarayıcıda çalıştırır ve motorun bu
## sırada kurduğu gölgelendiricileri toplar. Sayfa onları oyun inerken kurar (web/isit.js); yoksa oyunda bir şey ilk
## kez göründüğünde görüntü takılır.
##
## Sekiz bölümü vardır. Hangisinin oynanacağını sayfanın adresi söyler (#0 … #7); hepsi aynı anda çalışabilir.

const HOURS: Array[StringName] = [&"sabah", &"ogle", &"ikindi", &"aksam", &"gece", &"yagmur"]
const MIDDLE := Vector3(3.0, 1.0, -1.0)

var main: Node
var house: House
var cat: Cat
var nine: Nine

## Bütün evi gören kamera. Tarayıcı sürümü duvarın arkasındakini de çizer, eşyaların karşısına geçmek gerekmez.
var _eye := Camera3D.new()
## Bütün eve değen, göze görünmeyecek kadar sönük lamba ve pencere.
var _lamp := OmniLight3D.new()
var _window := AreaLight3D.new()


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	# Işıklara oyundan sonra karar verir.
	process_priority = 1000
	seed(4)
	AudioServer.set_bus_mute(0, true)
	Settings.quality = Settings.QUALITY_HIGH
	var part: String = JavaScriptBridge.eval("location.hash", true)
	match part:
		"#0": await _play_opening()
		"#1": await _play_missions([&"salon"])
		"#2": await _play_missions([&"mutfak"])
		"#3": await _play_missions([&"banyo", &"gizli"])
		"#4": await _play_missions([&"yatak"])
		"#5": await _play_things()
		"#6": await _play_closet()
		"#7": await _play_guides()
	print("TUR bitti ", part)
	JavaScriptBridge.eval("window.tur_bitti = true", true)


## Işıksız, lambalı, pencereli ve ikisi birden: her malzemenin dört hâli ayrı birer gölgelendiricidir.
func _process(_delta: float) -> void:
	if not _lamp.is_inside_tree():
		return
	var turn := Engine.get_process_frames() / 2 % 4
	for light: Light3D in main.find_children("*", "Light3D", true, false):
		if light is OmniLight3D:
			light.visible = turn & 1
		elif light is AreaLight3D:
			light.visible = turn & 2


func _frames(count: int) -> void:
	for i in count:
		await get_tree().process_frame


func _seconds(count: float) -> void:
	await get_tree().create_timer(count, true).timeout


func _open() -> void:
	main = (load("res://game/main.tscn") as PackedScene).instantiate()
	get_tree().root.add_child.call_deferred(main)
	await _frames(3)
	get_tree().current_scene = main
	house = main.house
	cat = main.cat
	nine = main.nine


## Bütün kapıları açık evi yukarıdan gösterir.
func _open_house() -> void:
	Save.wipe()
	Save.opening_seen = true
	Save.cat_name = "Zeytin"
	Save.chapter = Story.CHAPTERS.size() - 1
	await _open()
	main.wake_up()
	nine.can_get_angry = false
	for room: StringName in [&"mutfak", &"banyo", &"yatak"]:
		house.open_room(room, true)
	_lamp.omni_range = 40.0
	_lamp.light_energy = 0.01
	_lamp.position = MIDDLE + Vector3.UP * 2.0
	main.add_child(_lamp)
	_window.area_size = Vector2(30.0, 30.0)
	_window.area_range = 40.0
	_window.light_energy = 0.01
	_window.position = MIDDLE + Vector3.UP * 12.0
	_window.rotation.x = -PI / 2.0
	main.add_child(_window)
	_eye.cull_mask = 0xFFFFF
	_eye.fov = 100.0
	_eye.far = 60.0
	main.add_child(_eye)
	_look_from_above()
	await _frames(20)


func _look_from_above() -> void:
	_eye.look_at_from_position(MIDDLE + Vector3.UP * 11.0, MIDDLE, Vector3.FORWARD)
	_eye.make_current()


## Güneşin haritası yalnızca ışık huzmesindekileri çizer; burada hepsi huzmededir.
func _put_in_sun() -> void:
	for thing: VisualInstance3D in main.find_children("*", "VisualInstance3D", true, false):
		thing.layers |= WebSun.LIT_LAYER


# --- Bölümler ---

func _play_opening() -> void:
	Save.wipe()
	await _open()
	await _seconds(1.5)
	main.title._show_settings()
	await _frames(10)
	main.title._close_page()
	main.title.new_requested.emit()
	await _choose_mate()
	await _seconds(6.4)
	main.opening._knock()
	await _seconds(12.5)
	await _wait_for_cards()
	main.closet._finish()
	await _seconds(1.0)
	main.opening._wake_up()
	await _seconds(4.0)
	main.pause()
	await _frames(20)


func _play_missions(rooms: Array[StringName]) -> void:
	await _open_house()
	for chapter: Dictionary in Story.CHAPTERS:
		if chapter.room not in rooms:
			continue
		for id: StringName in chapter.missions + chapter.minis + [chapter.key]:
			if id:
				await _play_mission(id)
	if &"gizli" in rooms:
		cat.place(house.spot(&"gizli", "Party").global_position, Vector3.FORWARD)
		await _seconds(6.0)


func _play_mission(id: StringName) -> void:
	var mission: Mission = main.story.give(id)
	await _frames(8)
	_put_in_sun()
	await _frames(24)
	match id:
		&"bocek":
			mission._send_off(mission._bugs[0])
			await _frames(70)
		&"guguk":
			house.cuckoo.call_out()
			await _frames(40)
			house.cuckoo._tap()
			await _frames(20)
		&"defile":
			mission._door.come_out()
			await _frames(40)
			mission._ask()
			await _frames(16)
			mission._on_meowed()
			await _frames(16)
	if is_instance_valid(mission) and not mission.is_done:
		mission.finish()
	await _frames(12)


func _play_things() -> void:
	await _open_house()
	for hour in HOURS:
		house.daylight.set_time(hour)
		await _frames(14)
	_scatter()
	for tap: Tap in main.find_children("*", "Tap", true, false):
		tap.turn(true)
	await _frames(8)
	_put_in_sun()
	await _frames(40)
	await _use_things()
	await _show_nine()
	await _break_things()


func _play_closet() -> void:
	await _open_house()
	await _dress_cat()
	await _look_in_mirrors()
	main.open_closet()
	for slot in CatLook.SLOTS:
		main.closet._show_tab(slot)
		await _wait_for_cards()
	main.closet._finish()
	await _frames(10)


## Duvardaki fare Fındık, görevler ekranı ve aranan yere giden pati izleri.
func _play_guides() -> void:
	await _open_house()
	Save.met_findik = true
	var clothes := FindikLook.OUTFITS.keys()
	for room in house.mouse_doors:
		get_tree().call_group(Findik.GROUP, &"wear", clothes.pop_back())
		house.greet_findik(room)
		await _frames(40)
		_put_in_sun()
		await _frames(24)
	main.open_missions()
	for tab in MissionsMenu.TABS:
		main.missions._show_tab(tab)
		await _frames(4)
		while main.missions.is_drawing():
			await _frames(1)
	main.missions.close()
	await _frames(4)
	main.ask_findik()
	await _seconds(2.5)
	main.findik_menu.close()
	main.findik_closet.open()
	for outfit in FindikLook.OUTFITS:
		main.findik_closet._put_on(outfit)
		main.findik_closet._dye(FindikLook.COATS.keys().pick_random())
		await _frames(8)
	while main.findik_closet.is_drawing():
		await _frames(1)
	main.findik_closet._visit_cat()
	await _frames(10)
	main.closet._finish()
	for id: StringName in [&"galeri", &"pasta", &"ordek", &"tuy"]:
		main.show_way(id)
		await _seconds(1.5)


# --- Ayrıntılar ---

## Ev arkadaşı seçimi: iki kişi, kart resimleri, takım değiştirmenin dönüşü ve parıltısı.
func _choose_mate() -> void:
	var menu: WhoMenu = main.who_menu
	await _frames(20)
	for who: StringName in [&"mina", &"nine"]:
		menu.pick(who)
		await _seconds(0.8)
		menu.go_on()
		await _seconds(0.6)
		for number in NineLook.OUTFITS[who].size():
			menu.wear(number)
			await _seconds(1.0)
		if who == &"mina":
			menu.go_back()
			await _seconds(0.6)
	menu.go_on()


## Dolaptaki kartların resimleri sırayla çekilir.
func _wait_for_cards() -> void:
	await _frames(20)
	while main.closet.is_drawing():
		await _frames(1)


func _scatter() -> void:
	var at := Vector3(1.0, 1.0, 0.0)
	Effects.confetti(house, at)
	Effects.hearts(house, at)
	Effects.flour(house, at)
	Effects.feathers(house, at)
	Effects.splash(house, at)
	Effects.stream(house, at, &"parilti")
	Effects.stream(house, at, &"nota")
	Effects.stream(house, at, &"baloncuk")
	for picture: StringName in [&"leke", &"pati_izi", &"tirnak", &"tuy"]:
		Marks.stamp(picture, house, Vector3(1.0, 0.0, 0.0), Vector3.UP, Vector3.FORWARD, 0.4)
	Foam.make(house, Vector3(0.5, 0.3, 0.3)).grow_to(1.0)


## Her eşyadan bir tane kırılır.
func _break_things() -> void:
	var seen := {}
	# Eşyalar bu arada kendiliğinden de kırılır; yayın sürümü yok olmuş eşyaya dokununca çöker.
	for item in house.items():
		if is_instance_valid(item) and item.pieces_path and not seen.has(item.pieces_path):
			seen[item.pieces_path] = true
			item._shatter(Vector3.DOWN, Vector3.UP)
			await _frames(1)
			_put_in_sun()
			await _frames(8)


func _use_things() -> void:
	var seen := {}
	for item in house.items():
		var what := "%s %s" % [item.kind, item.role] if is_instance_valid(item) else ""
		if what and not seen.has(what):
			seen[what] = true
			main.gadgets.use(item)
	await _frames(40)
	_put_in_sun()
	await _frames(12)


## Evdeki iki kişi, bütün takımlarıyla. Işıkların dört hâli sekiz karede bir döner.
func _show_nine() -> void:
	nine.appear(&"mutfak", "Look")
	for who in NineLook.WHO:
		for number in NineLook.OUTFITS[who].size():
			nine.become(who, number)
			_put_in_sun()
			await _frames(9)
	for picture: StringName in [&"unlem", &"soru"]:
		nine._show_sign(picture, 2.0)
		await _frames(10)
	nine._hold_broom(true)
	await _frames(12)
	nine._hold_broom(true, true)
	await _frames(12)
	nine._hold_broom(false)
	nine.hold_handset(true)
	await _frames(12)
	house.hamper._throw_socks()
	_put_in_sun()
	await _frames(20)


## Her tüy, şapka ve giysi kedinin üstünde.
func _dress_cat() -> void:
	for slot in CatLook.SLOTS:
		for id in CatLook.options(slot):
			var look := CatLook.new()
			look.pick(slot, id)
			cat.wear(look)
			await _frames(2)
			_put_in_sun()
			await _frames(8)


func _look_in_mirrors() -> void:
	cat.camera.make_current()
	for mirror: Mirror in main.find_children("*", "Mirror", true, false):
		var out := mirror.global_basis.z.slide(Vector3.UP).normalized()
		cat.place(Vector3(mirror.global_position.x, 0.02, mirror.global_position.z) + out, -out)
		await _frames(4)
		var way := mirror.global_position - cat.camera.global_position
		cat.camera.rotation.x = atan2(way.y, Vector2(way.x, way.z).length())
		await _frames(24)
	_look_from_above()
