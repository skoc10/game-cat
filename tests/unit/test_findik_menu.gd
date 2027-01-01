extends HouseCase
## Duvardaki fare Fındık: tanışma, görev önerme, nasıl yapılacağını anlatma, yer gösterme.


func _frames(count := 3) -> void:
	for i in count:
		await tree.process_frame


func _press(action: StringName) -> void:
	for down: bool in [true, false]:
		send(action, down)
		await _frames(2)


func _finish() -> void:
	main.findik_menu.close()
	main.missions.close()
	tree.paused = false


func _cards() -> Array[Button]:
	var found: Array[Button] = []
	for button: Button in main.findik_menu._body.find_children("*", "Button", true, false):
		if button.has_meta(&"id"):
			found.append(button)
	return found


## İlk sabah: Lokma Fındık'a yollar, Fındık kendini tanıtır, ilk görevi verip nasıl yapılacağını anlatır.
func test_the_first_talk_gives_the_first_mission() -> void:
	Save.wipe()
	Save.opening_seen = true
	Save.mate_chosen = true
	Save.cat_name = "Zeytin"
	open_menu()
	await wait(0.2)
	main.play()
	check(await until(func() -> bool: return main.hud.tasks.shown_text() == tr("FINDIK_MEET_DO"), 30.0), "Lokma Fındık'a yollamadı")
	check(main.hud.findik_button.calling, "köşedeki Fındık hoplamadı")
	check(story.tracked == null, "tanışmadan görev geldi")
	await _press(&"findik")
	check(main.findik_menu.visible and tree.paused, "H tuşu Fındık'ı çağırmadı")
	equal(main.findik_menu.line_text(), tr("FINDIK_HELLO1"), "ilk sözü")
	for i in 8:
		if main.findik_menu.shown():
			break
		await _press(&"ui_accept")
		await _frames(12)
	check(story.tracked != null, "tanışınca ilk görev gelmedi")
	equal(main.findik_menu.shown(), story.tracked.id if story.tracked else &"", "anlattığı görev")
	check(Save.met_findik, "tanışma kaydedilmedi")
	main.findik_menu.close()
	await wait(0.4)
	check(not tree.paused and main.hud.visible, "konuşma bitince oyun sürmedi")
	equal(main.hud.tasks.shown_text() != "", true, "konuşmadan sonra görev kutusu")
	_finish()


## Lokma daha konuşurken Fındık'a gidilirse "bir pati at da tanışın" sözü artık söylenmez.
func test_meeting_early_drops_the_invitation() -> void:
	Save.wipe()
	Save.opening_seen = true
	Save.mate_chosen = true
	Save.cat_name = "Zeytin"
	open_menu()
	await wait(0.2)
	main.play()
	check(await until(func() -> bool: return main.hud.talk.is_talking(), 5.0), "Lokma konuşmadı")
	await _press(&"findik")
	check(main.findik_menu.visible, "H tuşu Fındık'ı çağırmadı")
	main.findik_menu.close()
	var said := {}
	check(await until(func() -> bool:
		said[main.hud.talk.shown_text()] = true
		return not main.hud.talk.is_talking(), 30.0), "Lokma susmadı")
	check(said.has(tr("L_HELLO3")), "Lokma sözünü bitirmedi")
	check(not said.has(tr("L_HELLO4")), "tanışmışken yine tanışmaya yolladı")
	_finish()


## Her odadaki kapısının önünde "pati at" yazısı görünüyorsa, pati kapıya yetişmese de Fındık çıkar.
func test_a_paw_calls_him_as_soon_as_the_prompt_shows() -> void:
	await open_house([&"mutfak", &"banyo", &"yatak", &"gizli"])
	Save.met_findik = true
	for room: StringName in house.mouse_doors:
		var door := house.mouse_doors[room]
		var at := house.findik_at(room)
		var away := 0.30 if room == &"hol" else 0.66
		var aim_at := at + Vector3.UP * 0.08
		await stand(at + door.global_basis.z.normalized() * away + Vector3(0.0, 0.02 - at.y, 0.0), aim_at)
		await wait(0.4)
		equal(main.hud._prompt, "FINDIK_PROMPT", "%s: ipucu" % room)
		await swat(aim_at)
		check(await until(func() -> bool: return main.findik_menu.visible, 2.0), "%s: %.2f metreden atılan pati Fındık'ı çağırmadı" % [room, away])
		equal(door.state, MouseDoor.State.OUT, "%s: Fındık dışarı çıkmadı" % room)
		main.findik_menu.close()
		await wait(0.4)
		equal(main.hud._prompt, "", "%s: el sallarken ipucu yüzünü örtüyor" % room)
	check(await until(func() -> bool: return house.mouse_doors.values().all(func(door: MouseDoor) -> bool: return door.state != MouseDoor.State.OUT), 6.0), "konuşmadan sonra evine girmedi")
	_finish()


## Balon patlatırken savrulan pati kapıya çarpsa da oyunu bölmez; oyun bitince kapı yine çalışır.
func test_a_mini_game_keeps_the_paws() -> void:
	await open_house([&"mutfak", &"banyo"])
	story.running = true
	Save.met_findik = true
	var mission: Node = story.give(&"balonpatlat")
	mission.left = 30.0
	mission.playing = true
	var door := house.mouse_doors[&"banyo"]
	var at := house.findik_at(&"banyo")
	var aim_at := at + Vector3.UP * 0.04
	await stand(at + door.global_basis.z.normalized() * 0.42 + Vector3(0.0, 0.02 - at.y, 0.0), aim_at)
	await wait(0.4)
	equal(main.hud._prompt, "", "mini oyunda ipucu")
	await swat(aim_at)
	await wait(1.2)
	check(not main.findik_menu.visible and not tree.paused, "mini oyunun ortasında Fındık'ın ekranı açıldı")
	mission.playing = false
	await wait(0.4)
	equal(main.hud._prompt, "FINDIK_PROMPT", "mini oyundan sonra ipucu")
	await swat(aim_at)
	check(await until(func() -> bool: return main.findik_menu.visible, 2.0), "mini oyundan sonra kapı çalışmadı")
	_finish()


func test_he_offers_and_explains_missions() -> void:
	await open_house()
	story.running = true
	Save.met_findik = true
	main.ask_findik()
	await _frames()
	check(main.findik_menu.visible, "Fındık açılmadı")
	equal(_cards().size(), Story.OFFERS, "önerilen görev sayısı")
	equal(main.findik_menu.shown(), &"", "görev yokken anlatılan")
	var before := _cards().map(func(card: Button) -> StringName: return card.get_meta(&"id"))
	main.findik_menu._offer()
	await _frames()
	var after := _cards().map(func(card: Button) -> StringName: return card.get_meta(&"id"))
	check(before != after, "başka görev istenince aynıları geldi")
	var wanted: StringName = after[0]
	_cards()[0].pressed.emit()
	await _frames()
	equal(story.tracked.id if story.tracked else &"", wanted, "seçilen öneri")
	check(main.findik_menu.visible and main.findik_menu.shown() == wanted, "seçilen görevi anlatmadı")
	check(main.findik_menu._body.find_children("*", "HowTo", true, false).size() == 1, "adımlar yazmadı")
	main.findik_menu._show_way(wanted)
	await wait(0.3)
	check(not main.findik_menu.visible and main.guide.is_on(), "yerini göstermedi")
	_finish()


func test_he_opens_the_whole_list() -> void:
	await open_house()
	story.running = true
	Save.met_findik = true
	story.give(&"kutu")
	main.ask_findik()
	await _frames()
	equal(main.findik_menu.shown(), &"kutu", "sorulunca anlattığı görev")
	await _press(&"missions")
	check(main.missions.visible and not main.findik_menu.visible and tree.paused, "bütün görevler açılmadı")
	await _press(&"ui_cancel")
	check(not main.missions.visible and not tree.paused, "görevler ekranı kapanınca oyun sürmedi")
	_finish()


## Kedi yanına gelip kapısına pati atınca konuşur.
func test_pawing_his_door_calls_him() -> void:
	await open_house([&"mutfak", &"banyo", &"yatak", &"gizli"])
	story.running = true
	Save.met_findik = true
	for room: StringName in house.mouse_doors:
		var at := house.findik_at(room)
		check(at.is_finite(), "%s odasında Fındık'ın kapısı yok" % room)
		house.mouse_doors[room].poked.emit()
		check(await until(func() -> bool: return main.findik_menu.visible, 2.0), "%s kapısına pati atınca Fındık çıkmadı" % room)
		equal(house.mouse_doors[room].state, MouseDoor.State.OUT, "%s kapısının durumu" % room)
		main.findik_menu.close()
		await wait(0.2)
	_finish()
