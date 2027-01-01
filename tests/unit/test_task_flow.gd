extends HouseCase
## Oyuncunun görevi: seçilen iş bitene ya da oyuncu değiştirene kadar ekranda kalır, yarım kalan sayısını saklar.


func _box() -> String:
	return main.hud.tasks.shown_text()


## Oyuncunun yakındığı şey: görev bir süre sonra kendiliğinden gidiyordu.
func test_the_mission_stays_until_it_is_done() -> void:
	await open_house()
	story.running = true
	var mission := story.give(&"kutu")
	await wait(8.0)
	for i in 12:
		await wait(10.0)
		check(is_instance_valid(mission) and story.tracked == mission, "%d. saniyede görev değişti: %s" % [18 + i * 10, story.tracked])
		equal(_box(), mission.task(), "%d. saniyede kutudaki yazı" % [18 + i * 10])
		if story.tracked != mission:
			return
	equal(story.active.size(), 1, "beklerken gelen görevler")
	check(main.hud.findik_button.calling, "uzun süre ilerlemeyen oyuncuya Fındık el etmedi")
	mission.finish()
	check(await until(func() -> bool: return story.tracked != null, Story.NEXT_AFTER + 1.0), "görev bitince sıradaki gelmedi")
	check(story.tracked != null and story.tracked.id != &"kutu", "biten görev yeniden geldi")


func test_choosing_another_mission_replaces_the_box() -> void:
	await open_house()
	story.running = true
	var first := story.choose(&"sangir")
	await wait(0.2)
	equal(_box(), first.news(), "seçilen görevin duyurusu beklemeden inmeli")
	first.add(2)
	var second := story.choose(&"kutu")
	await wait(TaskBox.NEWS_SECONDS + 0.6)
	equal(story.tracked, second, "kutudaki görev")
	equal(_box(), second.task(), "kutudaki yazı")
	equal(story.state_of(&"sangir"), &"started", "yarım bırakılan görevin durumu")
	# Arka planda ilerleyen görev kutuyu ele geçirmez, haberi alttaki şeritte görünür.
	first.add(1)
	await wait(0.4)
	equal(_box(), second.task(), "yarım görev ilerleyince kutudaki yazı")
	equal(main.hud.tasks.toast_text(), "3/5", "yarım görevin haberi")
	var back := story.choose(&"sangir")
	equal(back, first, "yarım görev baştan kuruldu")
	await wait(TaskBox.NEWS_SECONDS + 0.6)
	equal([_box(), back.score()], [back.task(), "3/5"], "dönülen görevin kutusu ve sayısı")
	equal(story.state_of(&"kutu"), &"open", "hiç başlanmamış görevin durumu")
	check(not is_instance_valid(second), "hiç başlanmamış görev açık kaldı")


## Yarım bırakılanlar birikmez; en eskisi baştan başlamak üzere kapanır.
func test_only_a_few_missions_stay_open() -> void:
	await open_house()
	story.running = true
	for id: StringName in [&"sangir", &"kutu", &"galeri", &"havuz", &"kadife"]:
		story.choose(id).add(1)
	equal(story.active.map(func(one: Mission) -> StringName: return one.id), [&"galeri", &"havuz", &"kadife"], "açık kalan görevler")
	equal(story.tracked.id, &"kadife", "kutudaki görev")


## Oyunu kapatıp açan oyuncu aynı görevle sürdürür.
func test_the_last_mission_comes_back_with_the_save() -> void:
	await open_house()
	story.running = true
	story.choose(&"galeri")
	equal(Save.last_mission, &"galeri", "kayda geçen görev")
	story.stop()
	story.start()
	await wait(0.2)
	equal(_box(), story.tracked.news() if story.tracked else "görev", "devam edince beklemeden görünen kutu")
	equal([story.tracked.id, story.tracked.why], [&"galeri", &"back"], "devam edince gelen görev")
	# Biten görev geri gelmez.
	story.tracked.finish()
	equal(Save.last_mission, &"", "görev bitince kayıttaki görev")


## Kapalı odanın görevi ve sırası gelmemiş anahtar seçilemez.
func test_closed_missions_cannot_be_chosen() -> void:
	await open_house()
	story.running = true
	equal(story.choose(&"pasta"), null, "mutfak kapalıyken seçilen görev")
	equal(story.choose(&"soba"), null, "sırası gelmemiş anahtar")
	equal([story.state_of(&"pasta"), story.state_of(&"soba"), story.state_of(&"sangir")], [&"locked", &"waiting", &"open"], "kartların durumu")
	equal(story.missions_to_key(), Story.KEY_AFTER, "anahtara kalan görev")
	Save.done.assign(ready_for_key(0))
	equal(story.missions_to_key(), 0, "anahtar hazırken kalan görev")
	check(story.is_key_waiting() and story.next_mission() == &"soba", "sıra anahtara gelmedi")
	check(story.offers()[0] == &"soba", "Fındık önce anahtarı önermedi")
	check(story.choose(&"soba") != null, "sırası gelen anahtar seçilemedi")


## Fındık her sorulduğunda başka görevler önerir; üçünden biri mini oyundur.
func test_offers_change_every_time() -> void:
	await open_house()
	story.running = true
	var seen: Array[StringName] = []
	for i in 5:
		var now := story.offers()
		equal(now.size(), Story.OFFERS, "%d. öneri sayısı" % (i + 1))
		for id in now:
			check(story.can_choose(id), "%s önerildi ama seçilemez" % id)
			check(not seen.has(id), "%s iki kere önerildi" % id)
		seen.append_array(now)
	check(seen.any(Story.is_mini), "önerilerde mini oyun yok")
