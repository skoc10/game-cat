extends HouseCase
## Salonun görevleri baştan sona, tuşlarla oynanır.


func test_sangir_breaks_five_things() -> void:
	await open_house()
	var mission := story.give(&"sangir")
	equal(mission.news(), tr_text("M_SANGIR_NEW", 5), "duyuru")
	# Masanın üstünden aşağı atılan bardaklar.
	for path: String in ["salon/Vazolar/Vazo1", "salon/Vazolar/Vazo2", "salon/Vazolar/Vazo3", "salon/Vazolar/Vazo4"]:
		var vase := house.item(path)
		vase.shove(Vector3(0, 0.6, -2.2), vase.center())
		await wait(0.8)
	between(mission.count, 2, 4, "dört vazodan sonra sayaç")
	for glass in house.items(&"salon").filter(func(item: Item) -> bool: return item.kind == &"bardak"):
		# Her bardak masanın kendine yakın kenarından aşağı gider.
		glass.shove(Vector3(2.6 * signf(glass.center().x - near(&"salon", "Masa", Vector3.ZERO).x), 0.5, 0), glass.center())
		await wait(1.0)
	check(ended(&"sangir"), "beş eşya kırıldı ama görev bitmedi: %s" % mission.score() if is_instance_valid(mission) else "")


func tr_text(key: String, n: int) -> String:
	return String(TranslationServer.translate(key)).format({n = n})


func test_kadife_scratches_three_seats() -> void:
	await open_house()
	var mission := story.give(&"kadife")
	for name: String in ["Kanepe", "Koltuk1", "Koltuk2"]:
		var seat: Fixture = house.fixture(&"salon", name)
		var box := seat.world_box()
		var middle := box.get_center()
		# Koltuğun arkasında ya da yanında yer bulur.
		var from := Vector3(box.position.x - 0.30, 0.0, middle.z)
		if name == "Koltuk1":
			from = Vector3(middle.x, 0.0, box.position.z - 0.30)
		await stand(from, Vector3(middle.x, 0.30, middle.z))
		# İlk vuruşlar koltuğun önündeki mindere gidebilir.
		var before := Marks.count(&"tirnak")
		for i in 6:
			if Marks.count(&"tirnak") < before + 9 and Save.done.is_empty():
				await swat(Vector3(middle.x, 0.26, middle.z))
	check(ended(&"kadife"), "üç koltuk tırmalandı ama görev bitmedi")
	check(Marks.count(&"tirnak") >= 9, "tırnak izi sayısı: %d" % Marks.count(&"tirnak"))
	Marks.clear()


func test_galeri_tilts_the_paintings() -> void:
	await open_house()
	story.give(&"galeri")
	for path in house.paths_in("salon/Tablolar"):
		var painting := house.item(path)
		painting.shove(-painting.global_basis.z * 1.5, painting.center() + painting.global_basis.x * 0.08)
		await wait(0.2)
	check(ended(&"galeri"), "beş tablo yamuldu ama görev bitmedi")


func test_yumak_winds_around_three_chairs() -> void:
	await open_house()
	story.give(&"yumak")
	var yarn := house.item("salon/Yumak")
	yarn.global_position = near(&"salon", "Masa", Vector3(0.78, 0.02, 1.37))
	await wait(0.1)
	cat.place(near(&"salon", "Masa", Vector3(0.78, 0.01, 1.67)))
	cat.mouth.grab(yarn)
	# Masanın çevresinde bir tam tur dört sandalyeyi de sarar.
	for away: Vector3 in [Vector3(1.13, 0, 1.42), Vector3(1.20, 0, 0.02), Vector3(1.13, 0, -1.13), Vector3(0.58, 0, -1.40), Vector3(-0.02, 0, -1.46),
			Vector3(-0.64, 0, -1.28), Vector3(-0.70, 0, 0.02), Vector3(-0.62, 0, 1.17), Vector3(0.0, 0, 1.54), Vector3(0.58, 0, 1.22), Vector3(1.13, 0, 1.12), Vector3(1.20, 0, 0.02)]:
		await walk_to(near(&"salon", "Masa", away), 4.0)
		if ended(&"yumak"):
			break
	check(ended(&"yumak"), "yumak masanın çevresinde dolaştı ama görev bitmedi")


func test_vazo_needs_all_four_quickly() -> void:
	await open_house()
	var mission := story.give(&"vazo")
	var push := func(n: int) -> void:
		var vase := house.item("salon/Vazolar/Vazo%d" % n)
		if vase:
			vase.shove(Vector3(0, 0.6, -2.0), vase.center())
	push.call(1)
	await wait(6.5)
	equal(mission.count, 0, "tek vazo devrilip süre geçince sayaç")
	check(await until(func() -> bool: return house.item("salon/Vazolar/Vazo1") != null, 4.0), "devrilen vazo yeniden dizilmedi")
	await wait(1.5)
	for n in 4:
		push.call(n + 1)
		await wait(0.4)
	await wait(1.2)
	check(ended(&"vazo"), "dört vazo art arda devrildi ama görev bitmedi")


func test_satranc_while_nine_thinks() -> void:
	await open_house()
	story.give(&"satranc")
	await nine_settles()
	equal(nine.activity(), &"think", "Nine'nin işi")
	var pushed := 0
	for path in house.paths_in("salon/Taslar"):
		var piece := house.item(path)
		piece.shove(Vector3(1.6, 0.8, 0.2 * (pushed - 4)), piece.center())
		pushed += 1
		await wait(0.25)
		if ended(&"satranc"):
			break
	await wait(0.6)
	check(ended(&"satranc"), "taşlar düştü ama görev bitmedi")
	check(not nine.is_upset(), "Nine dalgınken kızdı")


func test_kucak_purrs_in_the_lap() -> void:
	await open_house()
	var mission := story.give(&"kucak")
	await nine_settles()
	equal(nine.activity(), &"knit", "Nine'nin işi")
	cat.place(nine.global_position + Vector3.UP * 0.75 + nine._facing * 0.25)
	check(await until(func() -> bool: return nine.has_in_lap(cat), 2.0), "kedi kucakta sayılmadı: %s, kucak %s" % [cat.global_position, nine._lap.global_position])
	await wait(10.0)
	between(mission.count, 8, 11, "on saniye sonra sayaç")
	await wait(12.0)
	check(ended(&"kucak"), "yirmi saniye geçti ama görev bitmedi")
	check(nine.is_soft(), "Nine yumuşamadı")


func test_sarkac_is_held_by_the_paw() -> void:
	await open_house()
	story.give(&"sarkac")
	var clock := house.pendulum
	await stand(Vector3(clock.global_position.x, 0, clock.global_position.z + 0.38), clock.bob())
	send("paw", true)
	await wait(0.4)
	check(cat.paws.reaching, "pati uzanmadı")
	for i in 60:
		cat.paws.move_hand(Vector2(0.0, -0.004))
		await tree.physics_frame
	await wait(3.0)
	check(ended(&"sarkac"), "sarkaç tutuldu ama görev bitmedi")
	check(not clock.running, "saat durmadı")
	send("paw", false)


func test_soba_key_opens_the_kitchen() -> void:
	await open_house([], ready_for_key(0))
	main.narrator.start()
	check(await until(func() -> bool: return story.active.any(func(m: Mission) -> bool: return m.id == &"soba"), 8.0), "anahtar görevi gelmedi")
	if story.active.is_empty():
		return
	await nine_settles()
	equal(nine.activity(), &"doze", "Nine'nin işi")
	check(nine.is_asleep(), "Nine uyumuyor")
	var key: Item = story.active[0]._key.item
	await wait(0.3)
	check(key.global_position.distance_to(house.mark(&"salon", "Anahtar").global_position) < 0.05, "anahtar yerinde durmuyor: %s" % key.global_position)
	await stand(near(&"salon", "Soba", Vector3(0.0, 0.66, 0.18)), key.center())
	await tap("bite", 0.05)
	await wait(0.2)
	check(ended(&"soba"), "anahtar alındı ama görev bitmedi")
	equal(Save.chapter, 1, "bölüm")
	await wait(1.5)
	check(house.is_open(&"mutfak"), "mutfak kapısı açılmadı")
	check(house.doors[&"MutfakSalon"].is_open, "salonla mutfak arasındaki geçit açılmadı")
	equal(house.room_at(house.lokma.global_position), &"mutfak", "Lokma'nın odası")
	await wait(5.0)


## Her böceğin altındaki duvara zıplar, tırmanır; burnu değince böcek uçar.
func test_bocek_climbs_to_five_ladybirds() -> void:
	await open_house()
	var mission: Node = story.give(&"bocek")
	await wait(0.2)
	equal(mission._bugs.size(), 5, "duvardaki uğur böceği")
	for turn in 5:
		var bug: Ladybird = mission._bugs[0]
		var out := bug._out
		var at := bug._middle
		check(at.y > 1.2, "böcek tırmanmadan alınacak kadar alçakta: %s" % at)
		await stand(Vector3(at.x, 0.0, at.z) + out * 0.42, at * Vector3(1, 0, 1) + Vector3.UP * 0.3)
		send("move_forward", true)
		send("jump", true)
		var caught := await until(func() -> bool: return bug.is_flying, 6.0)
		send("jump", false)
		send("move_forward", false)
		check(caught, "%d. böceğe tırmanılamadı: kedi %s, böcek %s" % [turn + 1, cat.global_position, at])
		if not caught:
			return
		equal(Save.stats.get("bocek", turn + 1) if ended(&"bocek") else mission.count, turn + 1, "uçan böcek")
		await tap("sneak", 0.1)
		await wait(0.6)
	check(ended(&"bocek"), "beş böcek uçtu ama görev bitmedi")
	await wait(3.0)
	check(house.get_children().filter(func(node: Node) -> bool: return node is Ladybird).is_empty(), "uçan böcekler gözden kaybolmadı")


func test_bocek_can_be_swatted_too() -> void:
	await open_house()
	var mission: Node = story.give(&"bocek")
	await wait(0.2)
	var bug: Ladybird = mission._bugs[0]
	# Zıplayıp tepede pati atan kedi: burnu yetişmez, patisi yetişir.
	cat.place(Vector3(bug.global_position.x, bug.global_position.y - 0.25, bug.global_position.z) + bug._out * 0.47, -bug._out)
	aim(bug.global_position)
	await tap("paw", 0.03)
	await wait(0.12)
	equal(mission.count, 1, "patinin değdiği böcek")
	check(mission.is_halfway(), "yarım kalan böcek avı saklanmıyor")
