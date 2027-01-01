extends HouseCase
## Fındık'ın dolabı: konuşurken açılması, giyinmesi, kilitli kıyafetler, kedinin dolabına geçiş, tuşlar.


func _frames(count := 3) -> void:
	for i in count:
		await tree.process_frame


func _press(action: StringName) -> void:
	for down: bool in [true, false]:
		send(action, down)
		await _frames(2)


func _key(event: InputEvent) -> void:
	for down: bool in [true, false]:
		event = event.duplicate()
		event.set(&"pressed", down)
		Input.parse_input_event(event)
		await _frames(2)


func _closet() -> FindikCloset:
	return main.findik_closet


func _card(id: StringName) -> Button:
	return _closet()._grid.get_child(FindikLook.OUTFITS.keys().find(id))


func _finish_missions(count: int) -> void:
	Save.done.assign(range(count).map(func(i: int) -> StringName: return StringName("deneme_%d" % i)))


func _open() -> void:
	await open_house()
	Save.met_findik = true
	main.ask_findik()
	await _frames()
	main.findik_menu._dress.pressed.emit()
	await _frames()


func _end() -> void:
	_closet()._finish()
	main.closet._finish()
	main.findik_menu.close()
	tree.paused = false
	Save.wipe()


## Konuşurken "Beni giydir" denir; seçilen kıyafeti evdeki bütün Fındık'lar giyer, sonra konuşma kaldığı yerden sürer.
func test_he_is_dressed_while_talking() -> void:
	await _open()
	check(_closet().visible and not main.findik_menu.visible and not main.hud.visible, "dolabı açılmadı")
	check(tree.paused, "dolap açıkken oyun durmadı")
	equal(_closet()._line.text, tr("FINDIK_CLOSET_HELLO"), "ilk sözü")
	_card(&"cilek").pressed.emit()
	await _frames()
	equal(_closet().outfit, &"cilek", "seçilen kıyafet")
	equal(_closet()._stage.findik.outfit, &"cilek", "önizlemedeki kıyafeti")
	equal(_closet()._line.text, tr("FINDIK_CILEK_SAY"), "giyince söylediği")
	for button: Button in _closet()._coats.get_children():
		if button.get_meta(&"id") == &"kar":
			button.pressed.emit()
	await _frames()
	equal(_closet()._stage.findik.coat, &"kar", "önizlemedeki tüyü")
	_closet()._done.pressed.emit()
	await _frames()
	check(main.findik_menu.visible and tree.paused, "dolap kapanınca konuşmaya dönmedi")
	equal([Save.findik_outfit, Save.findik_coat], [&"cilek", &"kar"], "kayıttaki görünüşü")
	var everyone := tree.get_nodes_in_group(Findik.GROUP)
	check(everyone.size() > House.NAMES.size(), "evde yalnız %d Fındık var" % everyone.size())
	for findik: Findik in everyone:
		equal([findik.outfit, findik.coat], [&"cilek", &"kar"], "%s yolundaki Fındık" % findik.get_path())
	main.findik_menu.close()
	await wait(0.3)
	check(not tree.paused and main.hud.visible, "konuşma bitince oyun sürmedi")
	_end()


## İki dolabın birinden öbürüne geçilir; hangisinden çıkılırsa çıkılsın açıldığı yere dönülür.
func test_the_closets_lead_to_each_other() -> void:
	await open_house()
	main.open_closet()
	await _frames()
	main.closet._choose(&"coat", &"sarman")
	(main.closet._doors.get_child(1) as Button).pressed.emit()
	await _frames()
	check(_closet().visible and not main.closet.visible and tree.paused, "kedinin dolabından Fındık'ınkine geçilmedi")
	equal(Save.look.get("coat"), "sarman", "geçerken kedinin seçimi")
	_card(&"ari").pressed.emit()
	_closet()._visit_cat()
	await _frames()
	check(main.closet.visible and not _closet().visible and tree.paused, "Fındık'ın dolabından kedininkine geçilmedi")
	equal(Save.findik_outfit, &"ari", "geçerken Fındık'ın seçimi")
	main.closet._finish()
	await _frames()
	check(not tree.paused and main.hud.visible and not main.findik_menu.visible, "dolap kapanınca oyuna dönülmedi")
	_end()


func test_the_closets_open_from_the_main_menu() -> void:
	Save.wipe()
	Save.opening_seen = true
	Save.mate_chosen = true
	open_menu()
	await _frames()
	main.open_closet()
	main.closet._visit_findik()
	await _frames()
	check(_closet().visible and not main.title.visible, "ana menüden Fındık'ın dolabına gidilmedi")
	await _press(&"ui_cancel")
	check(not _closet().visible and main.title.visible and not main.hud.visible, "dolap kapanınca ana menüye dönülmedi")
	_end()


func test_locked_outfits_wait_for_missions() -> void:
	await open_house()
	_finish_missions(2)
	_closet().open()
	await _frames()
	_closet()._choose(&"kis")
	equal(_closet().outfit, FindikLook.first_outfit(), "kilitli kıyafet giyildi")
	equal(_closet()._line.text, tr("FINDIK_CLOSET_LOCKED").format({what = Closet.counted(&"CLOSET_MISSIONS", 4)}), "kilitliyken söylediği")
	_closet()._choose(&"kurbaga")
	equal(_closet().outfit, &"kurbaga", "açılan kıyafet giyilmedi")
	_end()
	_finish_missions(6)
	_closet().open()
	_closet()._choose(&"kis")
	equal(_closet().outfit, &"kis", "görevler bitince kilit açılmadı")
	_end()


## Açılan kıyafeti ekrandaki şerit haber verir. Kedinin yeni parçasıyla aynı göreve denk gelmez.
func test_a_new_outfit_is_announced() -> void:
	for outfit in FindikLook.OUTFITS:
		var price := FindikLook.price(outfit)
		if price == 0:
			continue
		equal(FindikLook.news(price - 1, price), tr("FINDIK_CLOSET_NEW").format({what = FindikLook.title(outfit)}), "%s haberi" % outfit)
		equal(FindikLook.news(price, price + 1), "", "%d. görevden sonraki haber" % price)
		for slot in CatLook.SLOTS:
			for id in CatLook.options(slot):
				check(CatLook.after(slot, id) != price, "%s ile %s aynı görevde açılıyor" % [outfit, id])
	await open_house()
	var heard: Array[String] = []
	story.unlocked.connect(func(text: String) -> void: heard.append(text))
	_finish_missions(1)
	story.give(&"kutu").finish()
	check(tr("FINDIK_CLOSET_NEW").format({what = tr("FINDIK_KURBAGA")}) in heard, "ikinci görevden sonra haber: %s" % [heard])
	_end()


## Yarısı baştan açıktır; rastgele giyinince açık ve üstündekinden başka biri seçilir.
func test_surprise_picks_something_new_and_open() -> void:
	var open := FindikLook.OUTFITS.keys().filter(func(id: StringName) -> bool: return FindikLook.is_open(id, 0))
	check(open.size() * 2 >= FindikLook.OUTFITS.size(), "baştan yalnız %d kıyafet açık" % open.size())
	await open_house()
	_closet().open()
	await _frames()
	var seen := {}
	for i in 40:
		var before := _closet().outfit
		_closet().dress_randomly()
		check(_closet().outfit != before, "aynı kıyafeti giydi")
		check(_closet().outfit in open, "%s kilitliydi" % _closet().outfit)
		seen[_closet().outfit] = true
	check(seen.size() >= 4, "kırk denemede yalnız %d kıyafet geldi" % seen.size())
	_end()


func test_keys_and_shoulder_buttons() -> void:
	await open_house()
	_closet().open()
	await _frames()
	await _press(&"ui_right")
	await _press(&"ui_accept")
	equal(_closet().outfit, FindikLook.OUTFITS.keys()[1], "sağdaki kart")
	var coats := FindikLook.COATS.keys()
	var key := InputEventKey.new()
	key.physical_keycode = KEY_E
	await _key(key)
	equal(_closet().coat, coats[1], "E'ye basınca tüyü")
	var shoulder := InputEventJoypadButton.new()
	shoulder.button_index = JOY_BUTTON_LEFT_SHOULDER
	await _key(shoulder)
	await _key(shoulder)
	equal(_closet().coat, coats[-1], "iki kez LB'ye basınca tüyü")
	# Kartlardan tüy renklerine ve alttaki düğmelere okla gidilir.
	await _press(&"ui_left")
	await _press(&"ui_down")
	await _press(&"ui_down")
	await _press(&"ui_left")
	check(main.get_viewport().gui_get_focus_owner() in _closet()._coats.get_children(), "okla tüy renklerine gidilmedi: %s" % main.get_viewport().gui_get_focus_owner())
	await _press(&"ui_cancel")
	check(not _closet().visible and not tree.paused, "Esc dolabı kapatmadı")
	_end()


## Pano, en uzun sayılarla da iki dilde ekrana sığar; yazılar kartlardan ve düğmelerden taşmaz.
func test_everything_fits() -> void:
	var before := TranslationServer.get_locale()
	await open_house()
	_finish_missions(78)
	Save.buttons.assign(range(House.button_total()).map(func(i: int) -> String: return "deneme/%d" % i))
	for locale: String in ["tr", "en"]:
		TranslationServer.set_locale(locale)
		for closet: CanvasLayer in [main.closet, _closet()]:
			closet.call(&"open")
			await _frames(4)
			var board := closet._halves.get_parent() as Control
			check(board.size.x <= 1240.0 and board.size.y <= 680.0, "%s, %s: pano %s" % [locale, closet.name, board.size])
			closet.call(&"_finish")
		_closet().open()
		await _frames(4)
		for button: Button in _closet()._grid.get_children() + _closet()._coats.get_children():
			for words: Label in button.find_children("*", "Label", true, false):
				var wide := words.get_theme_font(&"font").get_string_size(tr(words.text), HORIZONTAL_ALIGNMENT_LEFT, -1, words.get_theme_font_size(&"font_size")).x
				check(wide <= button.custom_minimum_size.x - 12.0, "%s: \"%s\" taşıyor" % [locale, tr(words.text)])
		# Söz balonu en çok iki satırdır.
		for outfit in FindikLook.OUTFITS:
			_closet()._say(tr(FindikLook.OUTFITS[outfit][0] + "_SAY"))
			await _frames(2)
			check(_closet()._line.get_line_count() <= 2, "%s: %s sözü %d satır" % [locale, outfit, _closet()._line.get_line_count()])
			check(_closet()._bubble.size.x <= FindikCloset.STAGE.x - 20.0, "%s: %s balonu %s" % [locale, outfit, _closet()._bubble.size])
		_closet()._finish()
	TranslationServer.set_locale(before)
	_end()
