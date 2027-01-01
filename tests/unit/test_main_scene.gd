extends HouseCase
## Oyunun giriş sahnesi: kedi, ev, ipuçları ve menüler birlikte çalışıyor mu?


func test_starts_on_the_floor_with_the_cats_camera() -> void:
	await open_house()
	await stand(Vector3(0.9, 0.0, 0.1), Vector3(2.0, 0.2, 0.1))
	await wait(0.4)
	check(cat.camera.current, "kedinin kamerası etkin değil")
	between(cat.camera.global_position.y, 0.24, 0.27, "göz yüksekliği")
	check(cat.is_on_floor(), "kedi yere basmıyor")
	check(not (cat.camera.cull_mask & Cat.BODY_LAYER), "oyuncu kendi gövdesinin içini görüyor")


func test_pause_stops_the_game_and_resumes() -> void:
	await open_house()
	await stand(Vector3(0.9, 0.0, 0.1), Vector3(2.0, 0.2, 0.1))
	send("paw", true)
	await wait(0.4)
	send("pause", true)
	send("pause", false)
	check(tree.paused and main.menu.visible, "Esc oyunu durdurmadı")
	check(not cat.paws.reaching and not cat.look_locked, "menü açılırken pati uzanmış kaldı")
	send("pause", true)
	send("pause", false)
	check(not tree.paused and not main.menu.visible, "ikinci Esc oyunu sürdürmedi")
	tree.paused = false


## Tuş listesi uzayınca pencere kenarlardan taşar; iki dilde de, iki sayfada da ekrana sığmalı.
func test_the_pause_menu_fits_on_the_screen() -> void:
	var before := TranslationServer.get_locale()
	await open_house()
	for locale: String in ["tr", "en"]:
		TranslationServer.set_locale(locale)
		for page: StringName in [&"keys", &"settings"]:
			main.menu.open(page)
			await tree.process_frame
			await tree.process_frame
			var panel: PanelContainer = main.menu.find_children("*", "PanelContainer", true, false)[0]
			var size := panel.get_combined_minimum_size()
			check(size.x <= 1230.0 and size.y <= 680.0, "%s, %s sayfası ekrana sığmıyor: %s" % [locale, page, size])
			main.menu.close()
	TranslationServer.set_locale(before)
	tree.paused = false


func test_reset_while_carrying() -> void:
	await open_house()
	var ball: Item = house.items(&"salon").filter(func(item: Item) -> bool: return item.kind == &"top")[0]
	await stand(Vector3(0.9, 0.0, 0.1), Vector3(2.0, 0.2, 0.1))
	await take(ball)
	check(cat.mouth.item == ball, "kedi topu ağzına alamadı")
	await tap("reset_room")
	await wait(0.3)
	check(is_instance_valid(ball) and cat.mouth.item == ball, "ev toplanırken kedinin ağzındaki top kayboldu")
	cat.mouth.drop()
	await tap("reset_room")
	await wait(0.3)
	check(cat.mouth.item == null, "bırakılan top hâlâ ağzında")


func test_hints_disappear_when_learned() -> void:
	await open_house()
	await stand(Vector3(0.9, 0.0, 0.1), Vector3(-1.0, 0.2, 0.1))
	var count: int = main.hud.remaining()
	await tap("meow", 0.05)
	cat.mouth.released.emit(null, true)
	equal(main.hud.remaining(), count - 2, "miyavlayıp fırlatınca kalan ipucu")


func test_locale_follows_country_too() -> void:
	for pair: Array in [["tr_TR", "tr"], ["en_TR", "tr"], ["en-TR", "tr"], ["en_US", "en"], ["de_DE", "en"]]:
		equal(Settings.pick_locale(pair[0]), pair[1], "%s için dil" % pair[0])


## Menülerde, ekranda ve betiklerde geçen her yazı anahtarı iki dilde de dolu olmalı.
func test_every_text_is_translated() -> void:
	await open_house()
	Save.records = {"lav": 700.0, "bowling": 14.0, "pist": 2.4, "isik": 700.0}
	var pattern := RegEx.create_from_string("^[A-Z][A-Z0-9]*(_[A-Z0-9]+)+$")
	var keys := {}
	var look := func() -> void:
		for label in main.find_children("*", "Control", true, false):
			if ("text" in label) and pattern.search(label.text):
				keys[label.text] = true
	look.call()
	for page: StringName in [&"keys", &"settings", &"games"]:
		main.menu.open(page)
		look.call()
	main.menu.close()
	main.open_closet()
	for slot: StringName in ClosetMenu.TABS:
		main.closet._show_tab(slot)
		look.call()
	main.closet._finish()
	Save.opening_seen = true
	main.title.open()
	main.title._ask_new()
	look.call()
	main.title.close()
	main.who_menu.open()
	look.call()
	main.who_menu.go_on()
	look.call()
	main.who_menu.go_on()
	for who in NineLook.WHO:
		keys["WHO_%s_WHAT" % String(who).to_upper()] = true
		for i in WhoMenu.HELLOS:
			keys["WHO_%s_HI%d" % [String(who).to_upper(), i + 1]] = true
		for one: Dictionary in NineLook.OUTFITS[who]:
			keys[one.title] = true
			keys["WHO_%s_%s" % [String(who).to_upper(), String(one.id).to_upper()]] = true
	main.credits.roll(Ending.stats())
	look.call()
	main.credits.stop()
	for hint in Hud.HINTS:
		keys[String(hint) + "_PAD"] = true
	for slot in CatLook.SLOTS:
		for id in CatLook.options(slot):
			keys[CatLook.title_key(slot, id)] = true
	for one: Dictionary in Story.CHAPTERS:
		keys["ROOM_" + String(one.room).to_upper()] = true
		for id: StringName in one.missions + one.minis + [one.key]:
			for ending: String in ["", "_NEW", "_DO", "_HINT"]:
				keys["M_" + String(id).to_upper() + ending] = true
	# Betiklerde tırnak içinde geçenler.
	var quoted := RegEx.create_from_string("\"([A-Z]+_[A-Z0-9_]*[A-Z0-9])\"")
	for file in _scripts("res://game"):
		for found in quoted.search_all(FileAccess.get_file_as_string(file)):
			var key := found.get_string(1)
			if key.get_slice("_", 0) in ["L", "N", "M", "TASK", "CARD", "OPEN", "HINT", "MENU", "TITLE", "CLOSET", "STAT", "RECORD", "BUTTON", "CREDIT", "ROOM", "SETTING", "NAME", "CAT", "WHO", "KIYAFET"]:
				keys[key] = true
	check(keys.size() > 250, "yalnızca %d yazı bulundu" % keys.size())
	for locale: String in ["tr", "en"]:
		var tables := TranslationServer.find_translations(locale, true)
		for key: String in keys:
			check(tables.any(func(table: Translation) -> bool: return table.get_message(key) != &""), "%s: '%s' çevrilmemiş" % [locale, key])


func _scripts(folder: String) -> PackedStringArray:
	var found: PackedStringArray = []
	for file in DirAccess.get_files_at(folder):
		if file.ends_with(".gd"):
			found.append(folder.path_join(file))
	for child in DirAccess.get_directories_at(folder):
		found.append_array(_scripts(folder.path_join(child)))
	return found


func test_settings_are_kept_and_change_the_volume() -> void:
	var before := {}
	for name: String in ["look_speed", "fov", "camera_motion", "master_volume", "music_volume", "sound_volume", "language"]:
		before[name] = Settings.get(name)
	await open_house()
	main.menu.open(&"settings")
	Settings.fov = 78.0
	Settings.music_volume = 0.5
	Settings.language = "en"
	equal(TranslationServer.get_locale(), "en", "seçilen dil")
	main.menu.close()
	var file := ConfigFile.new()
	equal(file.load(Settings.path), OK, "ayar dosyası")
	equal(file.get_value(Settings.SECTION, "fov"), 78.0, "kaydedilen görüş açısı")
	equal(file.get_value(Settings.SECTION, "language"), "en", "kaydedilen dil")
	between(AudioServer.get_bus_volume_db(AudioServer.get_bus_index(&"Muzik")), -12.1, -11.9, "yarıya indirilen müziğin düzeyi")
	Settings.music_volume = 0.0
	check(AudioServer.is_bus_mute(AudioServer.get_bus_index(&"Muzik")), "sıfıra indirilen müzik susmadı")
	for name: String in before:
		Settings.set(name, before[name])
	Settings.save()


func test_sharpness_drops_when_slow_and_returns_carefully() -> void:
	var sharpness := Sharpness.new()
	world.add_child(sharpness)
	sharpness.judge(0.1)
	equal(sharpness.step, 0, "tek tük geciken karede kademe")
	sharpness.judge(0.4)
	equal(sharpness.step, 1, "kareler geç kalınca kademe")
	for i in roundi(Sharpness.RETRY_AFTER / Sharpness.SLICE):
		sharpness.judge(0.0)
	equal(sharpness.step, 0, "yirmi akıcı saniyeden sonra kademe")
	sharpness.judge(0.5)
	for i in roundi(Sharpness.RETRY_AFTER * 1.5 / Sharpness.SLICE):
		sharpness.judge(0.0)
	equal(sharpness.step, 1, "başarısız denemeden sonra daha uzun beklemeli")
	for i in 12:
		sharpness.judge(0.9)
	equal(sharpness.step, Sharpness.STEPS[Settings.quality].size() - 1, "en düşük kademe")


func test_picture_quality_is_chosen_by_the_graphics_card() -> void:
	for pair: Array in [["Apple M3 Pro", Settings.QUALITY_HIGH], ["Apple M4 Max", Settings.QUALITY_HIGH], ["Apple M1", Settings.QUALITY_MEDIUM],
			["Apple M4", Settings.QUALITY_MEDIUM], ["Intel(R) Iris(TM) Plus Graphics", Settings.QUALITY_LOW], ["AMD Radeon Pro 5500M", Settings.QUALITY_HIGH]]:
		equal(Settings.quality_for(pair[0]), pair[1], "%s için kalite" % pair[0])


func test_picture_quality_changes_the_light_right_away() -> void:
	await open_house()
	var before := Settings.quality
	var air: Environment = main.house.daylight.get_node("WorldEnvironment").environment
	Settings.quality = Settings.QUALITY_LOW
	check(not air.sdfgi_enabled, "düşük kalitede seken ışık hâlâ hesaplanıyor")
	equal(main.get_viewport().msaa_3d, Viewport.MSAA_DISABLED, "düşük kalitede kenar yumuşatma")
	between(air.ambient_light_energy, 0.36, 0.38, "düşük kalitede sabahın ortam ışığı")
	Settings.quality = Settings.QUALITY_HIGH
	check(air.sdfgi_enabled, "yüksek kalitede seken ışık açılmadı")
	equal(main.get_viewport().msaa_3d, Viewport.MSAA_2X, "yüksek kalitede kenar yumuşatma")
	# Seken ışığın ulaşmadığı uzak oda gökten değil, odaların ortalamasından aydınlanır.
	equal(air.ambient_light_sky_contribution, 0.0, "gökten gelen ortam ışığı")
	between(air.ambient_light_energy, 0.63, 0.65, "sabahın ortam ışığı")
	Settings.quality = before


func test_frames_divide_the_screen_evenly() -> void:
	for pair: Array in [[60.0, 0], [75.0, 0], [100.0, 0], [119.88, 60], [120.0, 60], [144.0, 72], [240.0, 60]]:
		equal(Settings.frame_limit(pair[0]), pair[1], "%s Hz ekranda kare sınırı" % pair[0])


func test_the_house_is_blurred_only_behind_the_wardrobe() -> void:
	await open_house()
	var sharpness: Sharpness = main.sharpness
	check(not sharpness.blurred, "oyun bulanık başladı")
	main.open_closet()
	check(sharpness.blurred, "dolap açıkken arka plan bulanık değil")
	main.closet._finish()
	check(not sharpness.blurred, "dolap kapandı ama ev bulanık kaldı")


func test_a_mirror_draws_only_while_the_cat_looks_that_way() -> void:
	await open_house([&"banyo"])
	var mirror: Mirror = main.house.fixture(&"banyo", "Ayna").find_children("*", "Mirror", true, false)[0]
	var glass := mirror.global_position
	var out := mirror.global_basis.z
	await stand(Vector3(glass.x, 0.02, glass.z) + out * 1.2, glass)
	aim(glass)
	await wait(0.05)
	var eye: Vector3 = main.cat.camera.global_position
	check(mirror._in_view(eye), "bakılan ayna görüş alanında sayılmadı")
	aim(eye + out * 2.0)
	await wait(0.05)
	check(not mirror._in_view(eye), "sırt dönülen ayna hâlâ görüş alanında")
