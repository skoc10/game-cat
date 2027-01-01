extends HouseCase
## Yatak odasının yeni görevleri ve son iki mini oyun baştan sona, tuşlarla oynanır.

const ROOMS: Array[StringName] = [&"mutfak", &"banyo", &"yatak"]


## Havadaki kediyi verilen yatay noktaya doğru yürütür.
func _steer(to: Vector3, slack := 0.05) -> void:
	var way := to - cat.global_position
	cat.head.rotation.y = 0.0
	for pair: Array in [["move_left", -way.x], ["move_right", way.x], ["move_forward", -way.z], ["move_back", way.z]]:
		send(pair[0], pair[1] > slack)


func _let_go() -> void:
	for key: String in ["move_left", "move_right", "move_forward", "move_back", "jump", "run"]:
		send(key, false)


## Yere değmeden hemen önce zıplama tuşuna basar; basılı tutmaz.
func _jump_in_time(surface: float) -> void:
	var above := cat.global_position.y - surface
	var falling := cat.velocity.y < -0.5
	send("jump", (falling and above < -cat.velocity.y * 0.06) or (cat.is_on_floor() and cat.velocity.y < 0.2))


func test_yildiz_lights_all_six() -> void:
	await open_house(ROOMS)
	var mission: Node = story.give(&"yildiz")
	var bed := house.bed
	cat.place(bed.base.global_position + Vector3.UP * (SpringBed.TOP + 0.03))
	await wait(0.4)
	equal(mission.count, 0, "yatakta duran kedi yıldız yaktı")
	var best := [0.0]
	bed.bounced.connect(func(height: float, _on_time: bool) -> void: best[0] = maxf(best[0], height))
	for i in 120 * 60:
		if ended(&"yildiz"):
			break
		var next := bed.stars.filter(func(star: RefCounted) -> bool: return star.left <= 0.0)
		if next:
			var goal: Vector3 = next[0].home.origin
			_steer(Vector3(clampf(goal.x, 7.98, 9.32), 0.0, clampf(goal.z, 1.05, 2.70)))
		_jump_in_time(bed.base.global_position.y + SpringBed.TOP)
		check(cat.global_position.y + Cat.STAND_HEIGHT < Plan.HEIGHT - 0.02, "kedi tavana çarptı")
		await tree.physics_frame
	_let_go()
	check(ended(&"yildiz"), "yanan yıldız: %s" % (mission.count if is_instance_valid(mission) else -1))
	between(best[0], 1.3, 1.65, "yatakta en yüksek sıçrayış")


func test_bed_stays_calm_without_the_key() -> void:
	await open_house(ROOMS)
	cat.place(house.bed.base.global_position + Vector3.UP * (SpringBed.TOP + 1.0))
	var highest := 0.0
	await wait(0.55)
	for i in 240:
		await tree.physics_frame
		highest = maxf(highest, cat.global_position.y - SpringBed.TOP)
	between(highest, 0.03, 0.35, "tuşa basmadan yatakta sekme")
	check(cat.is_on_floor(), "kedi yatakta durulmadı")


func test_klavye_orders_and_opens_the_parcel() -> void:
	await open_house(ROOMS)
	var mission: Node = story.give(&"klavye")
	var laptop := house.laptop
	await wait(0.2)
	equal(laptop.is_typing(), false, "uzaktaki kedi yazıyor")
	cat.place(laptop.base.to_global(Vector3(0.0, 0.04, 0.05)), -laptop.base.global_basis.z)
	await wait(1.0)
	check(laptop.is_typing(), "klavyedeki kedi yazmıyor: %s" % laptop.feet())
	check(laptop._words.text.length() >= 4, "ekranda yazı yok")
	check(await until(func() -> bool: return mission._ordered, 12.0), "sipariş verilmedi: %.1f sn" % mission._typed)
	equal(tr(laptop._words.text), tr("LAPTOP_ORDER"), "ekrandaki yazı")
	check(await until(func() -> bool: return mission._parcels.size() == 3, 5.0), "paketler gelmedi")
	await wait(1.2)
	for parcel: Item in mission._parcels:
		check(parcel.global_basis.y.y > 0.95, "paket devrildi")
	var parcel: Item = mission._parcels[0]
	for i in 6:
		if ended(&"klavye"):
			break
		if is_instance_valid(parcel):
			await stand(parcel.global_position + Vector3(0.0, 0.0, -0.46), parcel.center())
			await swat(parcel.center())
	check(ended(&"klavye"), "paket açılmadı: %s" % (mission._hits if is_instance_valid(mission) else {}))


func test_pelus_must_not_move() -> void:
	await open_house(ROOMS)
	var mission: Node = story.give(&"pelus")
	var shelf := house.fixture(&"yatak", "PelusRafi")
	cat.place(shelf.to_global(mission.GAP + Vector3.UP * 0.02), shelf.global_basis.z)
	await wait(0.5)
	check(mission.is_in_gap(), "kedi boşluğa sığmadı: %s" % shelf.to_local(cat.global_position))
	nine.appear(&"yatak", "Mirror")
	check(await until(func() -> bool: return mission._step >= 2, 20.0), "Nine saymaya başlamadı: adım %d, %s %s" % [mission._step, nine.state, nine.global_position])
	await tap("meow", 0.05)
	await wait(0.1)
	equal(mission._step, -1, "miyavlayan peluş sayıldı")
	check(not ended(&"pelus"), "miyavlayınca görev bitti")
	check(await until(func() -> bool: return ended(&"pelus"), 20.0), "kıpırdamadan beklendi ama bitmedi: adım %s" % (mission._step if is_instance_valid(mission) else -9))


func test_ressam_paints_and_hangs_the_picture() -> void:
	await open_house(ROOMS)
	var mission: Node = story.give(&"ressam")
	var painting: Painting = mission.painting
	await wait(0.2)
	await stand(mission.CANVAS + Vector3(-0.3, 0.0, 0.0), mission.CANVAS)
	await walk_to(mission.CANVAS + Vector3(0.3, 0.0, 0.0))
	equal(mission.count, 0, "boyasız pati iz bıraktı")
	for lap in 4:
		for i in 3:
			if ended(&"ressam"):
				break
			cat.place(mission.TRAYS[i] + Vector3.UP * 0.01)
			await wait(0.1)
			for x: float in [-0.35, 0.35, -0.1]:
				await walk_to(mission.CANVAS + Vector3(x, 0.0, -0.18 + 0.12 * lap), 2.0)
				if ended(&"ressam"):
					break
	check(ended(&"ressam"), "tuvaldeki iz: %s, renkler %s" % [mission.count if is_instance_valid(mission) else -1, mission._used if is_instance_valid(mission) else []])
	check(FileAccess.file_exists(Save.painting), "tablo kaydedilmedi")
	await wait(4.4)
	between(painting.global_position.distance_to(Painting.WALL), 0.0, 0.01, "tablonun duvardaki yerinden uzaklığı")
	between(painting.global_basis.y.dot(Vector3.RIGHT), 0.99, 1.01, "tablonun odaya bakması")
	var saved := Image.load_from_file(Save.painting)
	equal(saved.get_size(), Painting.DOTS, "kayıtlı resmin boyu")
	var colored := 0
	for x in range(0, 800, 8):
		for y in range(0, 560, 8):
			var dot := saved.get_pixel(x, y)
			colored += 1 if maxf(dot.r, maxf(dot.g, dot.b)) - minf(dot.r, minf(dot.g, dot.b)) > 0.15 else 0
	check(colored > 150, "resimde yeterince boya yok: %d nokta" % colored)


func test_saved_painting_hangs_again_and_new_game_forgets_it() -> void:
	Save.wipe()
	var picture := Image.create_empty(Painting.DOTS.x, Painting.DOTS.y, false, Image.FORMAT_RGBA8)
	picture.fill(Color.HOT_PINK)
	picture.save_png(Save.painting)
	open_menu()
	await wait(0.1)
	check(house.has_node("Tablo"), "kayıtlı tablo duvara asılmadı")
	main.queue_free()
	await wait(0.1)
	Save.wipe()
	check(not FileAccess.file_exists(Save.painting), "yeni oyunda eski tablo silinmedi")
	open_menu()
	await wait(0.1)
	check(not house.has_node("Tablo"), "silinen tablo duvarda")


func test_kale_needs_guests_and_the_cat() -> void:
	await open_house(ROOMS)
	var mission: Node = story.give(&"kale")
	var tent := house.fixture(&"yatak", "Cadir")
	for i in 3:
		cat.place(tent.global_position + Vector3(0.0, 0.03, -0.85), Vector3.BACK)
		await take(house.item("yatak/Peluslar/Pelus%d" % (i + 1)))
		check(await walk_to(tent.global_position + Vector3(-0.15 + 0.15 * i, 0.0, 0.0), 3.0), "kedi çadıra giremedi: %s" % tent.to_local(cat.global_position))
		await tap("bite", 0.05)
		await wait(0.5)
		equal(mission.count, i + 1, "çadırdaki davetli")
		if i < 2:
			await walk_to(tent.global_position + Vector3(0.0, 0.0, -0.95), 3.0)
	check(not ended(&"kale"), "kedi oturmadan parti bitti")
	check(await until(func() -> bool: return ended(&"kale"), 6.0), "parti başlamadı: %s" % (mission._rest if is_instance_valid(mission) else -1.0))


func test_muzik_unwinds_and_plays() -> void:
	await open_house(ROOMS)
	var mission: Node = story.give(&"muzik")
	var box := house.music_box
	var crank: Fixture = house.fixture(&"yatak", "MuzikKolu")
	await stand(Vector3(8.36, 0.73, -1.50), crank.center())
	check(cat.global_position.y > 0.68, "kedi makyaj masasında duramadı: %s" % cat.global_position)
	await swat(crank.center())
	await swat(crank.center())
	equal(mission.count, 2, "iki vuruştan sonra kurulu tur")
	await wait(4.5)
	equal(mission.count, 0, "yay gevşemedi")
	for i in 9:
		if box.is_playing:
			break
		await swat(crank.center())
	check(box.is_playing, "müzik kutusu çalmadı: %d tur" % box.turns)
	check(ended(&"muzik"), "görev bitmedi")
	check(nine.is_soft(), "Nine'nin gönlü alınmadı")


func test_pence_catches_toys() -> void:
	await open_house(ROOMS)
	seed(11)
	var mission: Node = story.give(&"pence")
	var machine := house.claw
	machine.slip_chance = 1.0
	# Yerden rafa zıplanır.
	await stand(machine.base.global_position + Vector3(0.0, 0.0, 1.05), machine.base.global_position + Vector3(0.0, 0.62, 0.0))
	send("move_forward", true)
	send("jump", true)
	await wait(0.45)
	send("jump", false)
	check(await until(func() -> bool: return machine.is_played, 2.0), "kedi rafa çıkıp oynayamadı: %s" % machine.feet())
	send("move_forward", false)
	await wait(0.4)
	check(mission.playing, "oyun başlamadı")
	var before := house.get_children().filter(func(node: Node) -> bool: return node is Item).size()
	for round_ in 5:
		if ended(&"pence"):
			break
		# İlk deneme boşa, ikincisi kıyıdan; öbürleri tam ortasına.
		var goal: Vector2 = machine.prizes[0].at
		if round_ == 0:
			goal = Vector2(0.13, 0.12)
		elif round_ == 1:
			goal = machine.prizes[0].at + Vector2(0.092, 0.0)
		for i in 120 * 6:
			var way: Vector2 = goal - machine._at
			if way.length() < 0.012 and machine._pace.length() < 0.05:
				break
			cat.head.rotation.y = 0.0
			for pair: Array in [["move_left", -way.x], ["move_right", way.x], ["move_forward", -way.y], ["move_back", way.y]]:
				send(pair[0], pair[1] > 0.008)
			await tree.physics_frame
		_let_go()
		await wait(0.2)
		var tries: int = mission.tries
		await tap("paw", 0.05)
		check(await until(func() -> bool: return not is_instance_valid(mission) or mission.tries < tries, 5.0), "deneme bitmedi")
		await wait(0.3)
		if round_ == 0:
			equal(mission.caught, 0, "boşluğa inen kıskaç oyuncak yakaladı")
		elif round_ == 1:
			equal(mission.caught, 0, "kıyısından tutulan oyuncak kaymadı")
	check(await until(func() -> bool: return ended(&"pence"), 5.0), "yakalanan: %s" % (mission.caught if is_instance_valid(mission) else -1))
	equal(Save.records.get("pence", Save.records.get(&"pence", 0.0)), 3.0, "rekor")
	var after_ := house.get_children().filter(func(node: Node) -> bool: return node is Item).size()
	equal(after_ - before, 3, "makineden çıkan oyuncak")
	await tap("jump", 0.05)
	await wait(0.6)
	check(not machine.is_played and not cat.riding, "zıplayınca makineden inilmedi")


func test_trambolin_collects_stars() -> void:
	await open_house(ROOMS)
	seed(5)
	var mission: Node = story.give(&"trambolin")
	var middle := house.trampoline.global_position
	cat.place(middle + Vector3.UP * 0.26)
	check(await until(func() -> bool: return mission.playing, 6.0), "oyun başlamadı")
	for i in 120 * 47:
		if not is_instance_valid(mission) or not mission.playing:
			break
		var goal := middle
		if mission._coins:
			goal = mission._coins[0].node.global_position
		_steer(goal, 0.06)
		_jump_in_time(middle.y + Trampoline.SURFACE)
		check(cat.global_position.y + Cat.STAND_HEIGHT < Plan.HEIGHT, "kedi tavana çarptı")
		await tree.physics_frame
	_let_go()
	print("         trambolin: %s puan" % (mission.points if is_instance_valid(mission) else Save.records))
	check(ended(&"trambolin"), "puan: %s" % (mission.points if is_instance_valid(mission) else -1))


func test_guguk_taps_the_bird_three_times() -> void:
	await open_house(ROOMS)
	var mission: Node = story.give(&"guguk")
	var clock := house.cuckoo
	# Komodinin üstünde bekler.
	var stand_at := near(&"yatak", "Komodin2", Vector3(0.10, 0.525, -0.06))
	for turn in 3:
		await stand(stand_at, clock.bird_at())
		check(await until(clock.is_out, 6.0), "%d. kez beklenen kuş çıkmadı" % (turn + 1))
		await wait(0.25)
		await tap("jump", 0.1)
		await until(func() -> bool: return clock.bird_at().distance_to(cat.eye_position()) < 0.62, 0.5)
		aim(clock.bird_at())
		await tap("paw", 0.05)
		await wait(0.3)
		if ended(&"guguk"):
			break
		equal(mission.count, turn + 1, "kuşa dokunuş: kedi %s, kuş %s" % [cat.eye_position(), clock.bird_at()])
		await until(func() -> bool: return not clock.is_out(), 3.0)
	check(ended(&"guguk"), "kuşa üç kez dokunuldu ama görev bitmedi")
	check(not clock.shy, "görev bitti ama saat hâlâ çekingen")


## Görev yokken saate vurunca kuş bir kere bakar, sonra içeri girip kapağını kapatır.
func test_the_cuckoo_answers_a_swat() -> void:
	await open_house(ROOMS)
	var clock := house.cuckoo
	cat.place(near(&"yatak", "Komodin2", Vector3(0.10, 0.53, -0.06)), Vector3.BACK)
	await wait(0.3)
	check(not clock._bird.visible, "kuş çağrılmadan dışarıda")
	clock.base.take_swat(clock.base.center(), Vector3.FORWARD, Vector3.BACK)
	await wait(0.6)
	check(clock.is_out() and clock._bird.visible, "saate vuruldu ama kuş çıkmadı")
	between(clock._slide.at, 0.7, 1.4, "kuşun uzandığı yer")
	between(clock._leaf.rotation.y, -2.5, -1.5, "kapağın açıklığı")
	check(await until(func() -> bool: return not clock._bird.visible, 5.0), "kuş içeri girmedi")
	await wait(1.0)
	between(clock._leaf.rotation.y, -0.1, 0.01, "kapanan kapak")


func test_defile_claps_for_five_outfits() -> void:
	await open_house(ROOMS)
	var mission: Node = story.give(&"defile")
	var door := house.mouse_doors[&"yatak"] as MouseDoor
	var findik := door.findik
	var own := findik.outfit
	var heart: Sprite3D = mission._heart
	equal(mission._outfits.size(), 5, "defiledeki kıyafet")
	check(not own in mission._outfits, "üstündeki kıyafetle sahneye çıkıyor")
	await wait(1.5)
	check(not findik.visible, "seyirci gelmeden defile başladı")
	await stand(door.to_global(Vector3(0.0, 0.0, 0.95)), door.to_global(Vector3(0.0, 0.1, 0.1)))
	var seen: Array[StringName] = []
	# İlk kıyafette geç kalır: küser, aynı kıyafetle yeniden çıkar.
	check(await until(func() -> bool: return heart.visible, 8.0), "kalp yanmadı")
	var first := findik.outfit
	check(await until(func() -> bool: return not heart.visible, 6.0), "kalp hiç sönmedi")
	equal(mission.count, 0, "miyavlamadan alkışlanan kıyafet")
	for turn in 5:
		check(await until(func() -> bool: return heart.visible, 10.0), "%d. kıyafette kalp yanmadı" % (turn + 1))
		if turn == 0:
			equal(findik.outfit, first, "küsünce aynı kıyafetle çıkmadı")
		seen.append(findik.outfit)
		check(findik.visible and door.is_standing(), "kalp yanarken Fındık sahnede değil")
		await wait(0.4)
		await tap("meow", 0.05)
		await wait(0.2)
		check(not is_instance_valid(heart) or not heart.visible, "miyavlayınca kalp sönmedi")
		check(await counted(&"defile", turn + 1), "%d. alkış sayılmadı" % (turn + 1))
	check(ended(&"defile"), "beş kıyafet alkışlandı ama görev bitmedi")
	for outfit in seen:
		equal(seen.count(outfit), 1, "%s iki kez çıktı" % outfit)
	await wait(2.5)
	equal(findik.outfit, own, "defileden sonra üstündeki kıyafet")
	check(not findik.visible and not door.is_directed() and door.follows_cat, "defile bitti ama kapı eski hâline dönmedi")
