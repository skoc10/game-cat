extends HouseCase
## Oyunun baştan sona akışı: ana menü, açılış, görev duyurusu, dolap, müzik, kırmızı kapı ve final.


func _first_button() -> String:
	return main.title._first.text


## Kayıtta ilk chapter bölüm bitmiştir.
func _saved_game(chapter: int) -> void:
	Save.wipe()
	Save.opening_seen = true
	Save.mate_chosen = true
	Save.cat_name = "Zeytin"
	Save.chapter = chapter
	for i in chapter:
		Save.done.append_array(Story.CHAPTERS[i].missions)
		Save.done.append_array(Story.CHAPTERS[i].minis)
		Save.done.append(Story.CHAPTERS[i].key)


func test_first_start_shows_the_menu_with_a_sleeping_cat() -> void:
	Save.wipe()
	open_menu()
	await wait(0.5)
	check(main.title.visible and not main.hud.visible, "oyun ana menüyle açılmadı")
	equal(_first_button(), "TITLE_START", "ilk düğme")
	equal(cat.body.pose, &"sleep", "minderdeki kedinin duruşu")
	equal(Music.current, &"menu", "menünün müziği")
	send("move_forward", true)
	send("jump", true)
	await wait(0.4)
	send("jump", false)
	send("move_forward", false)
	check(cat.global_position.distance_to(house.home_of(main.BED).origin) < 0.2, "menüdeyken kedi yürüdü")
	await tap("pause")
	check(not tree.paused, "menüdeyken Esc oyunu durdurdu")


func test_continue_goes_on_from_the_saved_chapter() -> void:
	_saved_game(2)
	open_menu()
	await wait(0.4)
	equal(_first_button(), "TITLE_CONTINUE", "kayıt varken ilk düğme")
	var news: Array[StringName] = []
	house.room_opened.connect(func(room: StringName) -> void: news.append(room))
	main.title.continue_requested.emit()
	await wait(0.3)
	check(main.playing and not main.title.visible and main.hud.visible, "oyun kaldığı yerden başlamadı")
	check(house.is_open(&"mutfak") and house.is_open(&"banyo") and not house.is_open(&"yatak"), "kayıttaki odalar açık değil")
	check(news.is_empty(), "çoktan açık olan odalar yeniden duyuruldu: %s" % [news])
	var start := cat.global_position
	send("move_forward", true)
	await wait(0.8)
	send("move_forward", false)
	check(cat.global_position.distance_to(start) > 0.3, "kedi uyanınca yürüyemiyor")
	check(await until(func() -> bool: return story.active.size() > 0, 8.0), "sıradaki görev gelmedi")
	equal(Story.room_of(story.active[0].id), &"banyo", "gelen görevin bölümü")


## İlk sürümün kaydında ev arkadaşı seçimi yoktur: devam edince önce o sorulur, ilerleme olduğu gibi kalır.
func test_an_old_save_asks_for_the_mate_once() -> void:
	_saved_game(2)
	Save.mate_chosen = false
	Save.store()
	Save.load_game()
	check(not Save.mate_chosen and Save.has_game(), "eski kayıtta seçim yapılmış sayıldı")
	open_menu()
	await wait(0.2)
	main.title.continue_requested.emit()
	await wait(0.2)
	check(main.who_menu.visible and not main.playing, "eski kayıtla devam edince ev arkadaşı sorulmadı")
	main.who_menu.go_back()
	await wait(0.2)
	check(main.title.visible and not main.playing, "vazgeçince ana menüye dönülmedi")
	main.title.continue_requested.emit()
	await wait(0.2)
	main.who_menu.pick(&"mina")
	main.who_menu.go_on()
	main.who_menu.go_on()
	await wait(0.3)
	check(main.playing and main.hud.visible and not main.title.visible, "seçimden sonra oyun kaldığı yerden sürmedi")
	equal(nine.body.who, &"mina", "evdeki kişi")
	equal([Save.chapter, Save.done.size() > 20], [2, true], "eski ilerleme")
	Save.load_game()
	check(Save.mate_chosen and Save.who == &"mina", "seçim kayda geçmedi")


## Yeni oyunda ev arkadaşını ve kıyafetini seçip açılışa geçer.
func _choose_mate(who: StringName, number: int) -> void:
	check(main.who_menu.visible and not main.opening.is_running(), "yeni oyun ev arkadaşını sormadı")
	main.who_menu.pick(who)
	main.who_menu.go_on()
	main.who_menu.wear(number)
	main.who_menu.go_on()


func test_opening_leads_to_the_first_morning() -> void:
	Save.wipe()
	open_menu()
	await wait(0.2)
	main.title.new_requested.emit()
	await wait(0.2)
	_choose_mate(&"mina", 1)
	await wait(0.2)
	check(main.opening.is_running(), "açılış başlamadı")
	equal(nine.body.who, &"mina", "kapıyı açacak kişi")
	check(cat.global_position.z > 2.6, "kedi kapının önünde değil: %s" % cat.global_position)
	check(await until(func() -> bool: return main.opening._step == 2 and main.opening._cover.color.a < 0.05, 10.0), "kapının önü görünmedi")
	await tap("meow", 0.05)
	check(await until(func() -> bool: return house.doors[&"Giris"].is_open, 6.0), "miyavlayınca Nine kapıyı açmadı")
	check(nine.visible and nine.room() == &"hol", "Nine kapıda değil")
	check(await until(func() -> bool: return main.closet.visible, 15.0), "ad ekranı gelmedi")
	await tap("pause")
	check(main.closet.visible, "ad seçmeden Esc ile geçildi")
	main.closet._suggest("Tarçın")
	main.closet._choose(&"coat", &"sarman")
	main.closet._finish()
	equal(Save.cat_name, "Tarçın", "kaydedilen ad")
	check(await until(func() -> bool: return main.playing, 25.0), "bir yıl sonraki sabah başlamadı")
	check(Save.opening_seen and house.room_at(cat.global_position) == &"salon", "kedi salonda uyanmadı")
	equal(cat.look.picked(&"coat"), &"sarman", "kedinin tüyü")
	check(not house.doors[&"Giris"].is_open and house.doors[&"Salon"].is_open, "sabah kapılar yanlış duruyor")
	check(cat.paws.watch.visible and not cat.frozen, "sabah kedi oynanabilir değil")
	check(await until(func() -> bool: return main.hud.talk.speaker() == &"NAME_LOKMA", 5.0), "Lokma kendini tanıtmadı")
	# Lokma oyuncuyu duvardaki fareye yollar; gitmezse görevler yine de başlar.
	check(await until(func() -> bool: return main.hud.tasks.shown_text() == tr("FINDIK_MEET_DO"), 25.0), "kutuda Fındık'ın kapısı yazmadı")
	check(main.guide.is_on() or house.findik_at(&"salon") == Vector3.INF, "Fındık'ın kapısına pati izi uzanmadı")
	check(await until(func() -> bool: return story.active.size() > 0, 25.0), "ilk görev gelmedi")
	equal([nine.body.who, nine.body.outfit, Save.who, Save.outfit], [&"mina", 1, &"mina", 1], "sabah evdeki kişi ve kıyafeti")


func test_opening_can_be_skipped() -> void:
	Save.wipe()
	open_menu()
	await wait(0.2)
	main.title.new_requested.emit()
	await wait(0.2)
	_choose_mate(&"nine", 0)
	await wait(0.3)
	await tap("pause")
	check(await until(func() -> bool: return main.closet.visible, 2.0), "Esc yağmurlu geceyi geçmedi")
	main.closet._finish()
	check(Save.cat_name != "", "ad yazmadan geçince kediye ad verilmedi")
	await wait(0.2)
	await tap("pause")
	check(await until(func() -> bool: return main.playing, 4.0), "Esc yazıları geçmedi")


## Oyuncunun istediği: saat titrer ve "dıt" der, görev saatte görünür, sonra kutu yukarıdan iner.
func test_a_new_mission_rings_the_watch_then_drops_the_box() -> void:
	await open_house()
	check(not cat.paws.is_watch_up(), "görev yokken saat havada")
	story.give(&"sangir")
	await wait(0.1)
	check(cat.paws.watch.is_buzzing() and cat.paws.is_watch_up(), "görev gelince saat titreyip kalkmadı")
	equal(cat.paws.watch.shown_text(), story.tracked.task(), "saatteki görev")
	equal(main.hud.tasks.shown_text(), "", "kutu saatten önce indi")
	await wait(main.narrator.BOX_AFTER + 0.2)
	equal(main.hud.tasks.shown_text(), story.tracked.news(), "kutudaki duyuru")
	await wait(TaskBox.NEWS_SECONDS + 0.3)
	equal(main.hud.tasks.shown_text(), story.tracked.task(), "duyurudan sonra kutuda kalan görev")
	check(not cat.paws.is_watch_up(), "saat inmedi")
	await tap("task_list")
	check(cat.paws.is_watch_up(), "Tab saati kaldırmadı")


func test_wardrobe_dresses_the_cat_and_keeps_prizes_locked() -> void:
	await open_house()
	Save.buttons.assign(["a", "b", "c"])
	main.open_closet()
	check(tree.paused and main.closet.visible and not main.hud.visible, "dolap açılınca oyun durmadı")
	for slot: StringName in ClosetMenu.TABS:
		main.closet._show_tab(slot)
		check(main.closet._grid.get_child_count() >= 3, "%s sekmesi boş" % slot)
	main.closet._choose(&"coat", &"siyah")
	equal(cat.look.picked(&"coat"), &"siyah", "seçince kedinin tüyü")
	var dearest: Dictionary = Closet.prizes()[-1]
	main.closet._choose(dearest.slot, dearest.id)
	check(main.closet.look.picked(dearest.slot) != dearest.id, "kilitli parça giyildi")
	for i in 40:
		Save.buttons.append("x%d" % i)
	main.closet._choose(dearest.slot, dearest.id)
	equal(cat.look.picked(dearest.slot), dearest.id, "düğmeler bulununca açılan parça")
	await wait(0.05)
	main.closet.dress_randomly()
	await wait(0.05)
	main.closet._finish()
	check(not tree.paused and main.hud.visible, "dolap kapanınca oyun sürmedi")
	equal(Save.look.get("coat"), String(cat.look.picked(&"coat")), "kaydedilen tüy")


func test_a_finished_mission_brings_a_gift_to_the_wardrobe() -> void:
	open_house([])
	await wait(0.2)
	Save.done.clear()
	check(not Closet.is_unlocked(&"hat", &"civciv"), "ilk görevin hediyesi baştan açık")
	var gifts: Array[String] = []
	main.story.unlocked.connect(func(text: String) -> void: gifts.append(text))
	main.story.give(&"sangir").finish()
	await wait(0.1)
	check(Closet.is_unlocked(&"hat", &"civciv"), "ilk görev bitti, hediyesi açılmadı")
	equal(gifts.size(), 1, "hediye haberi")
	check(gifts and tr("KOSTUM_CIVCIV") in gifts[0], "haberde parçanın adı yok: %s" % [gifts])
	var seen := false
	for i in 80:
		await wait(0.1)
		seen = seen or (gifts and gifts[0] == main.hud.tasks.toast_text())
	check(seen, "hediye haber şeridinde görünmedi")
	# Aynı görev yeniden bitince (mini oyun) hediye yeniden duyurulmaz.
	main.story.give(&"sangir").finish()
	await wait(0.1)
	equal(gifts.size(), 1, "ikinci bitişte hediye haberi")


func test_swatting_the_wardrobe_opens_it() -> void:
	await open_house()
	var wardrobe := house.fixture(&"salon", "KediDolabi")
	var at := wardrobe.global_position + Vector3.UP * 0.25
	await stand(wardrobe.global_position + Vector3(0.0, 0.0, -0.62), at)
	await wait(0.3)
	check(main.hud._prompt == "CLOSET_PROMPT", "dolabın önünde ipucu yok")
	await swat(at)
	check(main.closet.visible, "dolaba pati atınca açılmadı")
	main.closet._finish()
	# "Pati at" yazısı görünüyorsa pati dolaba yetişmese de açılır.
	await stand(wardrobe.global_position + Vector3(0.0, 0.0, -0.94), at + Vector3.UP * 0.1)
	await wait(0.3)
	check(main.hud._prompt == "CLOSET_PROMPT", "az uzakta ipucu yok")
	check(cat.reach.surface() != wardrobe, "deneme noktası dolaba çok yakın")
	await swat(at + Vector3.UP * 0.1)
	check(main.closet.visible, "yazı görünürken uzaktan atılan pati dolabı açmadı")
	main.closet._finish()


func test_music_follows_the_mood() -> void:
	await open_house()
	story.running = true
	main.narrator._choose_music()
	equal(Music.current, &"ev", "evdeki müzik")
	nine.state = Nine.ANGRY
	main.narrator._choose_music()
	equal(Music.current, &"kovalama", "Nine kızınca müzik")
	nine.state = Nine.CALM
	await wait(main.narrator.CHASE_TAIL + 0.3)
	main.narrator._choose_music()
	equal(Music.current, &"ev", "Nine yatışınca müzik")
	story.chapter = 3
	main.narrator._choose_music()
	equal(Music.current, &"gece", "akşam olunca müzik")
	for name: StringName in Music.LEVELS:
		check(Music.has(name), "%s müziği yok" % name)


## Görevler geldikçe bitirilir ve hikâye ilk sabahtan kırmızı kapıya kadar kesintisiz yürür.
func test_the_story_runs_from_the_first_morning_to_the_red_door() -> void:
	Save.wipe()
	Save.opening_seen = true
	Save.cat_name = "Zeytin"
	open_menu()
	await wait(0.2)
	main.play()
	var arrived: Array[StringName] = []
	story.mission_arrived.connect(func(one: Mission) -> void: arrived.append(one.id))
	check(await until(func() -> bool: return story.tracked != null, 60.0), "ilk görev gelmedi")
	for i in Story.all_missions().size() + Story.all_minis().size() + 6:
		story._next_in = minf(story._next_in, 0.05)
		if not await until(func() -> bool: return story.tracked != null, 1.0):
			break
		if story.tracked.id == &"final":
			# Kırmızı kapı beklerken kalan görevler görevler ekranından seçilip yapılır.
			var left := (Story.all_missions() + Story.all_minis()).filter(func(id: StringName) -> bool: return id != &"final" and not Save.is_done(id))
			if left.is_empty():
				break
			story.choose(left[0])
		await wait(0.3)
		var now := story.chapter
		var mission := story.tracked
		var id := mission.id
		check(mission.task() != "" and not mission.task().begins_with("M_"), "%s görevinin yazısı yok" % id)
		equal(story.active.size(), 1, "%s sürerken açık görev" % id)
		mission.finish()
		await wait(0.2)
		if story.chapter == now:
			continue
		equal(id, StringName(Story.CHAPTERS[now].key), "bölümü bitiren görev")
		equal(Save.chapter, story.chapter, "kayıttaki bölüm")
		equal(house.locks.filter(func(lock: Item) -> bool: return is_instance_valid(lock) and lock.hung).size(), 4, "kırmızı kapıdaki kilitler")
		if story.chapter < 4:
			check(house.is_open(Story.CHAPTERS[story.chapter].room), "%s açılmadı" % Story.CHAPTERS[story.chapter].room)
	equal(story.chapter, 4, "varılan bölüm")
	for id in Story.all_missions() + Story.all_minis():
		if id == &"final":
			check(arrived.has(id), "kırmızı kapı görevi gelmedi")
			continue
		equal(arrived.count(id), 1, "%s görevinin geliş sayısı" % id)
		check(Save.is_done(id), "%s bitmemiş görünüyor" % id)


func test_red_door_and_the_surprise() -> void:
	_saved_game(4)
	open_menu()
	await wait(0.4)
	main.play()
	await wait(0.2)
	var lock := house.locks[0]
	await stand(Vector3(lock.center().x - 0.28, 0.0, lock.center().z), lock.center())
	await swat(lock.center())
	check(lock.hung and not house.is_open(&"gizli"), "anahtar görevi gelmeden kilit düştü")
	check(await until(func() -> bool: return story.tracked != null and story.tracked.id == &"final", 10.0), "final görevi gelmedi")
	for one in house.locks.duplicate():
		await stand(Vector3(one.center().x - 0.28, 0.0, one.center().z), one.center())
		await swat(one.center())
		check(not one.hung, "kilide pati attı ama düşmedi")
	check(await until(func() -> bool: return house.is_open(&"gizli"), 5.0), "dört kilit düştü ama kapı açılmadı")
	check(Save.finished and Save.is_done(&"final"), "final kaydedilmedi")
	check(not main.ending.is_partying(), "kedi girmeden kutlama başladı")
	cat.place(Vector3(6.4, 0.02, -6.6), Vector3(1, 0, 0))
	check(await until(func() -> bool: return main.ending.is_partying(), 5.0), "kedi girince kutlama başlamadı")
	var wall: PhotoWall = house.rooms[&"gizli"].get_node("PhotoWall")
	equal(wall.find_children("*", "Label3D", true, false).size(), Save.done.size() - 1, "duvardaki fotoğraf sayısı")
	equal(house.rooms[&"gizli"].get_node("CakeName").text, "Zeytin", "pastadaki ad")
	check(await until(func() -> bool: return main.credits.is_rolling(), 60.0), "kapanış yazıları gelmedi")
	check(story.active.is_empty(), "kutlamanın ortasında görev geldi")
	main.credits.stop()
	await wait(0.2)
	check(not story.resting and not main.ending.is_partying(), "yazılardan sonra ev oyuncuya kalmadı")
	check(await until(func() -> bool: return story.active.size() > 0, 20.0), "finalden sonra mini oyunlar gelmedi")


func test_finished_game_keeps_the_party_room() -> void:
	_saved_game(4)
	Save.done.append(&"final")
	Save.finished = true
	open_menu()
	await wait(0.4)
	main.play()
	await wait(0.2)
	check(house.is_open(&"gizli") and house.locks.is_empty(), "biten oyunda kırmızı kapı kapalı")
	check(house.rooms[&"gizli"].has_node("PhotoWall"), "biten oyunda fotoğraf duvarı yok")
	check(not main.ending.is_partying(), "kutlama yeniden başladı")
