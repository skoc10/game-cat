extends HouseCase
## Bütün görevler tek tek: gelir, yarıda bırakılır, yeniden alınır; yerini ve nasıl yapılacağını bilir.

const INSIDE := AABB(Vector3(-9.6, -0.3, -8.4), Vector3(20.9, 3.4, 11.8))


## Kediyi, ev arkadaşını ve ekranı tutan bir şey kalmamalı.
func _is_clean(id: StringName, when: String) -> void:
	check(story.active.is_empty() and story.tracked == null, "%s %s: görev açık kaldı" % [id, when])
	equal(house._kept.keys(), [], "%s %s: evin toplamadığı eşyalar" % [id, when])
	check(not cat.frozen and not cat.riding and cat.holder == null and cat.forced_pose == &"", "%s %s: kedi serbest değil" % [id, when])
	equal(main.hud.notice_text(), "", "%s %s: ekranda kalan yazı" % [id, when])
	equal(nine._requests.size(), 1, "%s %s: Nine'yi çağıranlar" % [id, when])


func _leave(mission: Mission) -> void:
	story.track(null)
	if is_instance_valid(mission) and mission in story.active:
		story.put_away(mission)
	await wait(0.15)


func _try_all(ids: Array) -> void:
	await open_house([&"mutfak", &"banyo", &"yatak"])
	for id: StringName in ids:
		for turn in 2:
			var mission := story.give(id)
			await wait(0.35)
			if not is_instance_valid(mission) or mission.is_done:
				check(false, "%s görevi kendiliğinden bitti" % id)
				continue
			if "{n}" in tr(mission.key("_DO")):
				equal(Mission.GOALS.get(id, 0), mission.goal, "%s kartında yazan sayı" % id)
			var places: Array = mission.where()
			check(not places.is_empty(), "%s görevi yerini bilmiyor" % id)
			for place: Vector3 in places:
				check(place.is_finite() and INSIDE.has_point(place), "%s görevinin yeri evin dışında: %s" % [id, place])
			await _leave(mission)
			_is_clean(id, "bırakılınca")


func test_salon_missions() -> void:
	await _try_all(Story.CHAPTERS[0].missions + [Story.CHAPTERS[0].key])


func test_mutfak_missions() -> void:
	await _try_all(Story.CHAPTERS[1].missions + [Story.CHAPTERS[1].key])


func test_banyo_missions() -> void:
	await _try_all(Story.CHAPTERS[2].missions + [Story.CHAPTERS[2].key])


func test_yatak_missions() -> void:
	await _try_all(Story.CHAPTERS[3].missions + [Story.CHAPTERS[3].key, &"final"])


## Mini oyunun ortasında başka görev seçilebilir; kedi teker ya da mikrofon başında kalmaz.
func test_minis_can_be_left_in_the_middle() -> void:
	await open_house([&"mutfak", &"banyo", &"yatak"])
	for id in Story.all_minis():
		var mission := story.give(id)
		await wait(0.35)
		var places: Array = mission.where()
		check(not places.is_empty(), "%s oyunu yerini bilmiyor" % id)
		if places.is_empty():
			await _leave(mission)
			continue
		var at: Vector3 = places[0]
		check(INSIDE.has_point(at), "%s oyununun yeri evin dışında: %s" % [id, at])
		cat.place(Vector3(at.x, maxf(0.02, at.y - 0.22), at.z))
		await wait(3.4)
		if is_instance_valid(mission):
			for place: Vector3 in mission.where():
				check(place.is_finite() and INSIDE.has_point(place), "%s oynanırken yeri evin dışında: %s" % [id, place])
		await _leave(mission)
		_is_clean(id, "ortasında bırakılınca")
		Input.action_release("jump")


## Görevler ekranı ve Fındık her görevin nasıl yapılacağını iki dilde de anlatabilmeli.
func test_every_mission_tells_how() -> void:
	var before := TranslationServer.get_locale()
	for language: String in ["tr", "en"]:
		TranslationServer.set_locale(language)
		for id in Story.all_missions() + Story.all_minis():
			var steps := Mission.steps_of(id)
			between(steps.size(), 2, 4, "%s (%s) adım sayısı" % [id, language])
			for step in steps:
				for on_gamepad: bool in [false, true]:
					var parts := HowTo.split(step, on_gamepad)
					check(parts[0].length() > 8 and not "{" in parts[0], "%s (%s) adımı okunmuyor: %s" % [id, language, step])
					check(not parts[1].begins_with("HOW_"), "%s (%s) adımının tuşu yok: %s" % [id, language, parts[1]])
			check(not "{" in Mission.task_of(id), "%s (%s) kartında sayı yerine yer tutucu: %s" % [id, language, Mission.task_of(id)])
			check(not Mission.title_of(id).begins_with("M_"), "%s (%s) adı yok" % [id, language])
	TranslationServer.set_locale(before)
