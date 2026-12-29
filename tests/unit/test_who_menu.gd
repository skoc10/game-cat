extends HouseCase
## Ev arkadaşı seçimi: iki ekran, geri dönüş, kayıt, kişiye göre değişen sözler ve sesler.

const MINA_CSV := "res://game/nine/mina.csv"

var menu: WhoMenu


## Oyunu ana menüde açar; kayıt varsa "Ev arkadaşı" düğmesi de görünür.
func _open(saved := true) -> void:
	Save.wipe()
	Save.opening_seen = saved
	Save.cat_name = "Zeytin"
	open_menu()
	menu = main.who_menu
	await wait(0.2)


func _finish() -> void:
	NineLook.speak_as(&"nine")
	Save.wipe()


func _press(action: StringName) -> void:
	send(action, true)
	send(action, false)
	await tree.process_frame
	await tree.process_frame


func _focused() -> Control:
	return main.get_viewport().gui_get_focus_owner()


## Anahtar -> [Türkçe, İngilizce].
func _rows(path: String) -> Dictionary:
	var rows := {}
	var file := FileAccess.open(path, FileAccess.READ)
	file.get_csv_line()
	while not file.eof_reached():
		var line := file.get_csv_line()
		if line.size() >= 3 and line[0]:
			rows[line[0]] = [line[1], line[2]]
	return rows


# --- Ekranlar ---

func test_a_new_game_asks_who_to_live_with() -> void:
	await _open(false)
	main.title.new_requested.emit()
	await wait(0.3)
	check(menu.visible and not menu.dressing, "yeni oyunda ilk ekran gelmedi")
	check(not main.opening.is_running() and tree.paused, "seçim yapılmadan açılış başladı")
	equal(menu.who, &"nine", "başta öne çıkan kişi")
	menu.pick(&"mina")
	await wait(0.3)
	check(menu._stage._people[&"mina"].mood == &"happy", "üstüne gelinen sevinmedi")
	equal(menu._stage._people[&"mina"]._once, &"wave", "üstüne gelinenin hareketi")
	check(menu._bubble.visible and menu._bubble.words.text.replace("\n", " ") in range(1, WhoMenu.HELLOS + 1).map(func(i: int) -> String: return tr("WHO_MINA_HI%d" % i)), "Mina selam vermedi: %s" % menu._bubble.words.text)
	menu.go_on()
	await wait(0.3)
	check(menu.visible and menu.dressing, "ikinci ekran gelmedi")
	check(not main.opening.is_running() and Save.who == &"nine", "kıyafet seçilmeden kayda geçti")
	menu.wear(3)
	await wait(WhoStage.TWIRL + 0.1)
	equal(menu._stage._people[&"mina"].outfit, 3, "dönüşten sonra üstündeki takım")
	menu.go_on()
	await wait(0.2)
	check(not menu.visible and not tree.paused, "seçim ekranı kapanmadı")
	check(main.opening.is_running(), "seçimden sonra açılış başlamadı")
	equal([Save.who, Save.outfit], [&"mina", 3], "kayıttaki seçim")
	equal([nine.body.who, nine.body.outfit], [&"mina", 3], "evdeki kişi")
	_finish()


func test_going_back_changes_nothing() -> void:
	await _open()
	main.title.mate_requested.emit()
	await wait(0.1)
	menu.pick(&"mina")
	menu.go_on()
	menu.wear(2)
	await wait(0.2)
	await _press(&"ui_cancel")
	check(menu.visible and not menu.dressing, "geri tuşu ilk ekrana dönmedi")
	await _press(&"ui_cancel")
	check(not menu.visible and main.title.visible and not tree.paused, "ikinci geri ana menüye dönmedi")
	equal([Save.who, Save.outfit], [&"nine", 0], "vazgeçilen seçim")
	equal(nine.body.who, &"nine", "evdeki kişi")
	# Yeniden açılınca kayıttaki kişi öne çıkar, denenen kıyafet unutulur.
	main.title.mate_requested.emit()
	await wait(0.1)
	equal(menu.who, &"nine", "yeniden açılınca öne çıkan")
	menu.pick(&"mina")
	equal(menu.outfit, 0, "vazgeçilen kıyafet")
	menu.go_back()
	_finish()


## Kıyafetini seçip öbür kişiye bakan, dönünce seçtiğini yerinde bulur.
func test_each_person_keeps_the_chosen_outfit() -> void:
	await _open()
	menu.open()
	menu.pick(&"mina")
	menu.go_on()
	menu.wear(1)
	menu.go_back()
	menu.pick(&"nine")
	equal(menu.outfit, 0, "Nine'nin takımı")
	menu.pick(&"mina")
	equal(menu.outfit, 1, "Mina'nın takımı")
	await wait(WhoStage.TWIRL + 0.1)
	equal(menu._stage._people[&"mina"].outfit, 1, "sahnedeki Mina'nın üstü")
	equal(menu._stage._people[&"nine"].outfit, 0, "sahnedeki Nine'nin üstü")
	menu.go_back()
	_finish()


func test_the_mate_can_be_changed_later() -> void:
	await _open()
	var button: Button = main.title._buttons.get_children().filter(func(one: Button) -> bool: return one.text == "MENU_MATE")[0]
	for who: StringName in [&"mina", &"nine"]:
		button = main.title._buttons.get_children().filter(func(one: Button) -> bool: return one.text == "MENU_MATE")[0]
		button.pressed.emit()
		await wait(0.1)
		menu.pick(who)
		menu.go_on()
		menu.wear(2)
		menu.go_on()
		await wait(0.1)
		check(main.title.visible and not main.opening.is_running() and not main.playing, "ana menüye dönülmedi")
		equal([nine.body.who, nine.body.outfit], [who, 2], "evdeki kişi")
	main.title.mate_requested.emit()
	await wait(0.1)
	menu.pick(&"mina")
	menu.go_on()
	menu.go_on()
	main.title.continue_requested.emit()
	await wait(0.3)
	check(main.playing and nine.body.who == &"mina", "Mina ile oyuna devam edilmedi")
	_finish()


## "Ev arkadaşı" ile yedi düğme olan başlık menüsü ekrana sığmalı.
func test_every_title_button_fits_on_the_screen() -> void:
	await _open()
	equal(main.title._buttons.get_child_count(), 7, "kayıtlı oyunda düğme sayısı")
	# Penceresiz koşuda ekran karedir; ölçü bu yüzden tasarımın yüksekliğidir.
	var column: Control = main.title._buttons.get_parent()
	var screen: int = ProjectSettings.get_setting("display/window/size/viewport_height")
	between(column.get_combined_minimum_size().y, 300.0, screen - 8.0, "başlık menüsünün boyu")
	_finish()


## Solmakta olan ilk ekranın düğmesi tıklanmaz: "Devam"a çift basan kıyafet ekranını atlamaz.
func test_a_double_press_does_not_skip_the_wardrobe() -> void:
	await _open()
	menu.open()
	await wait(0.1)
	menu._go_on.pressed.emit()
	check(menu.dressing, "Devam ikinci ekrana geçmedi")
	equal(menu._go_on.get_mouse_filter_with_override(), Control.MOUSE_FILTER_IGNORE, "solan Devam'ın fareye karşılığı")
	equal(menu._done.get_mouse_filter_with_override(), Control.MOUSE_FILTER_STOP, "gelen Devam'ın fareye karşılığı")
	check(menu._outfits[0].has_focus(), "seçili takımın kartına geçilmedi")
	menu.go_back()
	menu.go_back()
	_finish()


# --- Klavye, oyun kolu ve fare ---

func test_the_arrows_reach_every_button() -> void:
	await _open()
	menu.open()
	await wait(0.1)
	check(_focused() == menu._people[&"nine"], "ilk ekranda seçili kart yok")
	await _press(&"ui_right")
	check(_focused() == menu._people[&"mina"] and menu.who == &"mina", "sağ ok Mina'ya geçmedi")
	await _press(&"ui_down")
	check(_focused() == menu._go_on, "aşağı ok Devam'a inmedi")
	equal(menu.who, &"mina", "Devam'dayken seçili kişi")
	await _press(&"ui_left")
	await _press(&"ui_up")
	check(_focused() is Button and menu.visible, "Geri'den yukarı çıkılmadı")
	menu._people[&"mina"].grab_focus()
	await _press(&"ui_accept")
	check(menu.dressing, "kartın üstünde onaylayınca ikinci ekrana geçilmedi")
	await wait(0.3)
	check(_focused() == menu._outfits[0], "ikinci ekranda seçili kart yok")
	for number: int in [1, 2, 3]:
		await _press(&"ui_right")
		check(_focused() == menu._outfits[number], "sağ ok %d. takıma geçmedi" % number)
		equal(menu.outfit, 0 if number == 1 else number - 1, "yalnızca gezinirken üstündeki takım")
		await _press(&"ui_accept")
		equal(menu.outfit, number, "onaylanan takım")
	await _press(&"ui_right")
	check(_focused() == menu._done, "son takımdan Devam'a geçilmedi")
	await _press(&"ui_accept")
	check(not menu.visible, "Devam ekranı kapatmadı")
	equal([Save.who, Save.outfit], [&"mina", 3], "klavyeyle yapılan seçim")
	_finish()


## Baştan seçili takımla yetinen oyuncu yalnızca Enter'a (A'ya) basarak ilerleyebilmeli.
func test_only_enter_is_enough_to_start() -> void:
	await _open()
	menu.open()
	await wait(0.1)
	await _press(&"ui_accept")
	await wait(0.3)
	check(menu.dressing and _focused() == menu._outfits[0], "ilk basış ikinci ekrana geçmedi")
	await _press(&"ui_accept")
	check(menu.visible and _focused() == menu._done, "seçili takıma basınca Devam'a geçilmedi")
	await _press(&"ui_accept")
	check(not menu.visible, "üçüncü basış ekranı kapatmadı")
	equal([Save.who, Save.outfit], [&"nine", 0], "yalnızca Enter ile yapılan seçim")
	_finish()


func test_the_person_turns_by_dragging_and_with_the_stick() -> void:
	await _open()
	menu.open()
	menu.go_on()
	await wait(1.5)
	var body := menu._stage.body(&"nine")
	var before := body.rotation.y
	var press := InputEventMouseButton.new()
	press.button_index = MOUSE_BUTTON_LEFT
	press.pressed = true
	menu._on_picture_input(press)
	var move := InputEventMouseMotion.new()
	move.relative = Vector2(90.0, 0.0)
	menu._on_picture_input(move)
	press.pressed = false
	menu._on_picture_input(press)
	menu._on_picture_input(move)
	await wait(1.0)
	between(absf(angle_difference(before, body.rotation.y)), 0.9, 1.1, "sürükleyince dönülen açı")
	equal(menu._hint.modulate.a, 0.0, "öğrenilen ipucunun görünürlüğü")
	before = body.rotation.y
	var stick := InputEventJoypadMotion.new()
	stick.axis = JOY_AXIS_RIGHT_X
	stick.axis_value = 1.0
	Input.parse_input_event(stick)
	await wait(0.4)
	equal(menu._hint.text, "WHO_TURN_PAD", "oyun koluyla yazan ipucu")
	stick.axis_value = 0.0
	Input.parse_input_event(stick)
	await wait(0.6)
	check(absf(angle_difference(before, body.rotation.y)) > 0.4, "sağ çubuk çevirmedi")
	menu.go_back()
	menu.go_back()
	_finish()


## Seçim ekranı kendi dünyasındadır; kapanınca iki model de bellekten çıkar, evdeki ışığa dokunmaz.
func test_the_stage_is_built_and_thrown_away() -> void:
	await _open()
	var before := main.find_children("*", "NineBody", true, false).size()
	for i in 2:
		menu.open()
		await wait(0.1)
		equal(menu.find_children("*", "NineBody", true, false).size(), 2, "sahnedeki kişi sayısı")
		check(menu._stage.own_world_3d, "sahne evin dünyasında")
		# Tarayıcının çizicisi, renk düzeltmesi açıkken 1'den parlak her yeri griye kırpar; doygunluk resimde verilir.
		for world: WorldEnvironment in menu._stage.find_children("*", "WorldEnvironment", true, false):
			check(not world.environment.adjustment_enabled, "sahnede motorun renk düzeltmesi açık")
		check(menu._picture.material != null, "sahnenin resmine doygunluk verilmiyor")
		menu.go_back()
		await wait(0.1)
		equal(menu.get_child_count(), 0, "kapanınca kalan düğüm")
	equal(main.find_children("*", "NineBody", true, false).size(), before, "evde kalan beden")
	_finish()


# --- Sözler ve sesler ---

func test_words_follow_the_person() -> void:
	var before := TranslationServer.get_locale()
	for locale: String in ["tr", "en"]:
		TranslationServer.set_locale(locale)
		NineLook.speak_as(&"nine")
		var name := tr("NAME_NINE")
		var words := tr("N_WARN1")
		check(name != "Mina" and words != "N_WARN1", "%s: Nine'nin sözleri yok" % locale)
		var label := Label.new()
		label.text = "NAME_NINE"
		world.add_child(label)
		NineLook.speak_as(&"mina")
		equal(tr("NAME_NINE"), "Mina", "%s: Mina'nın adı" % locale)
		check(tr("N_WARN1") != words and tr("N_WARN1") != "N_WARN1", "%s: Mina, Nine gibi konuşuyor: %s" % [locale, words])
		check(tr("MENU_BACK") != "MENU_BACK", "%s: ortak yazılar kayboldu" % locale)
		equal(label.atr(label.text), "Mina", "%s: ekrandaki yazı" % locale)
		NineLook.speak_as(&"mina")
		NineLook.speak_as(&"nine")
		equal([tr("NAME_NINE"), tr("N_WARN1")], [name, words], "%s: Nine'ye dönünce sözler" % locale)
	TranslationServer.set_locale(before)


## Projenin çeviri dosyalarında Nine'nin ağzından çıkan (N_...) ya da onu anan her satırın mina.csv'de karşılığı olmalı.
func test_every_line_about_nine_is_adapted_for_mina() -> void:
	var own := _rows(MINA_CSV)
	var shared := {}
	for path: String in ProjectSettings.get_setting("internationalization/locale/translations"):
		shared.merge(_rows(path.get_basename().get_basename() + ".csv"))
	check(own.size() > 60 and shared.size() > 300, "csv dosyaları okunamadı: %d ve %d satır" % [own.size(), shared.size()])
	var nine_name := RegEx.create_from_string("\\b(Nine|Nana|Ninen|Nine'\\w+)\\b")
	var hole := RegEx.create_from_string("\\{\\w+\\}")
	for key: String in shared:
		if key.begins_with("WHO_") or key.begins_with("KIYAFET_"):
			continue
		var names_her := nine_name.search(shared[key][0]) != null or nine_name.search(shared[key][1]) != null
		if key.begins_with("N_") or names_her:
			check(own.has(key), "%s satırının Mina'ya uyarlanmışı yok: %s" % [key, shared[key][0]])
	for key: String in own:
		check(shared.has(key), "%s mina.csv'de var ama oyunda yok" % key)
		for i in 2:
			check(own[key][i] != "", "%s: boş çeviri" % key)
			check(nine_name.search(own[key][i]) == null, "%s: Mina'nın sözünde Nine geçiyor: %s" % [key, own[key][i]])
			if shared.has(key):
				var holes := func(text: String) -> Array: return hole.search_all(text).map(func(one: RegExMatch) -> String: return one.get_string())
				var wanted: Array = holes.call(shared[key][i])
				var given: Array = holes.call(own[key][i])
				wanted.sort()
				given.sort()
				equal(given, wanted, "%s: yer tutucular" % key)


## Mina'nın sesi kaydedilmemişse Nine'ninki, biraz incelerek çalar.
func test_a_missing_voice_falls_back_to_nine() -> void:
	for sound: StringName in [&"nine_kizgin", &"nine_hmm", &"nine_gul", &"nine_sasir", &"nine_horla", &"nine_mirilda", &"nine_adim", &"nine_hapsu", &"nine_konus"]:
		check(Sfx.has(sound), "%s sesi yok" % sound)
		equal(NineLook.voice(&"nine", sound), sound, "Nine'nin sesi")
		var own := StringName(String(sound).replace("nine_", "mina_"))
		equal(NineLook.voice(&"mina", sound), own if Sfx.has(own) else sound, "Mina'nın sesi")
		equal(NineLook.pitch(&"nine", sound), 1.0, "Nine'nin perdesi")
		equal(NineLook.pitch(&"mina", sound) > 1.0, not Sfx.has(own), "Mina'nın ödünç sesi incelir")
	equal(NineLook.pitch(&"mina", &"lokma_konus"), 1.0, "Lokma'nın perdesi")
