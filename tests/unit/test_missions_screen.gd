extends HouseCase
## Görevler ekranı: kartlar, bölümler, başlatma; fareyle, klavyeyle ve gamepad'le.


func _finish() -> void:
	# Yarıda kalan bir test öteki testleri durmuş oyunda bırakmasın.
	main.missions.close()
	tree.paused = false


## Oyun dururken ekran karesi sayılır.
func _frames(count := 3) -> void:
	for i in count:
		await tree.process_frame


func _press(action: StringName) -> void:
	for down: bool in [true, false]:
		send(action, down)
		await _frames(2)


func _pad(index: JoyButton) -> void:
	for down: bool in [true, false]:
		var event := InputEventJoypadButton.new()
		event.button_index = index
		event.pressed = down
		Input.parse_input_event(event)
		await _frames(2)


func _click(what: Control) -> void:
	var at := what.get_global_rect().get_center()
	for down: bool in [true, false]:
		var event := InputEventMouseButton.new()
		event.button_index = MOUSE_BUTTON_LEFT
		event.position = at
		event.global_position = at
		event.pressed = down
		main.get_viewport().push_input(event, true)
		await _frames(1)


func _card(id: StringName) -> Button:
	for card: Button in main.missions._grid.get_children():
		if card.get_meta(&"id") == id:
			return card
	return null


func _focused() -> Control:
	return main.get_viewport().gui_get_focus_owner()


## Köşedeki düğme, G tuşu, görev kutusu, saate ikinci bakış ve duraklatma menüsü aynı ekranı açar.
func test_every_way_opens_the_same_screen() -> void:
	await open_house()
	story.running = true
	story.give(&"kutu")
	await wait(3.0)
	var ways := {
		"köşedeki düğme": func() -> void: main.hud.missions_button.pressed.emit(),
		"G tuşu": func() -> void: await _press(&"missions"),
		"görev kutusu": func() -> void: main.hud.tasks.pressed.emit(),
		"saate ikinci bakış": func() -> void:
			main.look_at_watch()
			main.look_at_watch(),
		"duraklatma menüsü": func() -> void:
			main.pause()
			main.menu.missions_requested.emit(),
	}
	for way: String in ways:
		if way == "duraklatma menüsü":
			main.pause()
			await _frames()
			main.menu.close()
			main.open_missions()
		else:
			await ways[way].call()
		await _frames()
		check(main.missions.visible and tree.paused and not main.hud.visible, "%s görevler ekranını açmadı" % way)
		equal(main.missions.picked(), &"kutu", "%s ile açılınca seçili görev" % way)
		await _press(&"ui_cancel")
		check(not main.missions.visible and not tree.paused and main.hud.visible, "%s: Esc ekranı kapatmadı" % way)
	_finish()


func test_the_cards_show_every_mission_and_its_state() -> void:
	await open_house([&"mutfak"], [&"sangir", &"tirmik"])
	story.running = true
	story.chapter = 1
	story.give(&"galeri").add(2)
	story.give(&"kutu")
	main.open_missions()
	await _frames()
	var seen := 0
	for tab: StringName in MissionsMenu.TABS:
		main.missions._show_tab(tab)
		await _frames()
		equal(main.missions.shown_tab(), tab, "açılan bölüm")
		equal(main.missions._grid.get_child_count(), MissionsMenu.missions_in(tab).size(), "%s kart sayısı" % tab)
		seen += main.missions._grid.get_child_count()
		for card: Button in main.missions._grid.get_children():
			var id: StringName = card.get_meta(&"id")
			main.missions._pick(id)
			var can := story.can_choose(id)
			equal(main.missions._main != null, can, "%s kartında başlatma düğmesi" % id)
	# Dört anahtar hem kendi odasında hem kırmızı kapının sayfasında durur.
	equal(seen, Story.all_missions().size() + Story.all_minis().size() + 4, "bütün kartlar")
	equal([story.state_of(&"sangir"), story.state_of(&"galeri"), story.state_of(&"kutu"), story.state_of(&"ordek")], [&"done", &"started", &"now", &"locked"], "kartların durumu")
	_finish()


func test_a_mission_starts_with_the_mouse() -> void:
	await open_house()
	story.running = true
	main.open_missions()
	await _frames(4)
	var card := _card(&"galeri")
	await _click(card)
	equal(main.missions.picked(), &"galeri", "tıklanan kart")
	check(main.missions.visible, "tek tıklama ekranı kapattı")
	await _frames(2)
	await _click(main.missions._main)
	await _frames()
	check(not main.missions.visible and not tree.paused, "Başla düğmesi ekranı kapatmadı")
	equal(story.tracked.id if story.tracked else &"", &"galeri", "başlayan görev")
	equal(main.hud.tasks.shown_text(), story.tracked.news(), "inen kutu")
	_finish()


func test_a_mission_starts_with_the_keyboard() -> void:
	await open_house()
	story.running = true
	await _press(&"missions")
	check(main.missions.visible, "G görevler ekranını açmadı")
	var first: StringName = main.missions.picked()
	await _press(&"ui_right")
	check(main.missions.picked() != first, "sağ ok başka karta geçmedi")
	var wanted: StringName = main.missions.picked()
	await _press(&"ui_accept")
	check(main.missions.visible and _focused() == main.missions._main, "Enter seçimi Başla düğmesine geçirmedi")
	await _press(&"ui_accept")
	check(not main.missions.visible, "ikinci Enter görevi başlatmadı")
	equal(story.tracked.id if story.tracked else &"", wanted, "başlayan görev")
	_finish()


func test_rooms_and_missions_with_a_gamepad() -> void:
	await open_house([&"mutfak"])
	story.running = true
	story.chapter = 1
	await _pad(JOY_BUTTON_DPAD_UP)
	check(main.missions.visible, "yön tuşu yukarı görevler ekranını açmadı")
	var tab: StringName = main.missions.shown_tab()
	await _pad(JOY_BUTTON_RIGHT_SHOULDER)
	var next: StringName = main.missions.shown_tab()
	check(next != tab, "RB sonraki odaya geçmedi")
	await _pad(JOY_BUTTON_LEFT_SHOULDER)
	equal(main.missions.shown_tab(), tab, "LB ile dönülen oda")
	await _pad(JOY_BUTTON_A)
	await _pad(JOY_BUTTON_A)
	check(not main.missions.visible and story.tracked != null, "iki kez A görevi başlatmadı")
	await _pad(JOY_BUTTON_DPAD_UP)
	await _pad(JOY_BUTTON_B)
	check(not main.missions.visible and not tree.paused, "B ekranı kapatmadı")
	_finish()


## "Yerini göster" görevi seçer, ekranı kapatır ve yolu açar.
func test_the_way_button_shows_the_place() -> void:
	await open_house()
	story.running = true
	main.open_missions()
	await _frames()
	main.missions._pick(&"galeri")
	var row: Control = main.missions._main.get_parent()
	await _click(row.get_child(1))
	await wait(0.3)
	check(not main.missions.visible and main.guide.is_on(), "yer gösterilmedi")
	equal(story.tracked.id if story.tracked else &"", &"galeri", "yeri gösterilen görev")
	_finish()
