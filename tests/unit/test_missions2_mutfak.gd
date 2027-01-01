extends HouseCase
## Mutfağın ve holün yeni görevleri baştan sona, tuşlarla oynanır.


func test_misir_counts_only_flying_popcorn() -> void:
	await open_house([&"mutfak"])
	var mission: Node = story.give(&"misir")
	var machine := house.fixture(&"mutfak", "MisirMakinesi")
	await stand(machine.global_position + Vector3(-0.02, 0.0, 0.29), machine.to_global(Vector3(0.0, 0.075, 0.16)))
	await swat(machine.to_global(Vector3(0.0, 0.075, 0.16)))
	check(mission._left > 0.0, "düğmeye basıldı ama makine çalışmadı")
	for i in 200:
		if ended(&"misir"):
			break
		if mission._left <= 0.0:
			await swat(machine.to_global(Vector3(0.0, 0.075, 0.16)))
		var near_: Array = mission._kernels.filter(func(one: Variant) -> bool:
			return is_instance_valid(one) and one.get_contact_count() == 0 and one.global_position.distance_to(cat.eye_position()) < 0.6)
		if near_.is_empty():
			await wait(0.1)
		else:
			aim(near_[0].global_position)
			await tap("paw", 0.03)
			await wait(0.20)
	check(ended(&"misir"), "havada kapılan mısır: %s" % (mission.count if is_instance_valid(mission) else -1))


func test_buzdolabi_opens_and_is_robbed() -> void:
	await open_house([&"mutfak"])
	var mission := story.give(&"buzdolabi")
	var fridge := house.fridge
	check(not fridge.is_open, "dolap baştan açık")
	equal(mission.count, 0, "kapalı dolapta sayılan yiyecek")
	var front := fridge.base.to_global(Vector3(0.05, 0.0, 0.70))
	await stand(front, fridge.base.to_global(Vector3(0.05, 0.45, 0.36)))
	await swat(fridge.base.to_global(Vector3(0.05, 0.45, 0.36)))
	check(fridge.is_open, "pati kapıyı açmadı")
	await wait(1.0)
	equal(mission.count, 0, "kapı açılınca kendiliğinden düşen yiyecek")
	for path in house.paths_in("mutfak/Buzdolabindakiler"):
		var item := house.item(path)
		await take(item)
		cat.place(front + Vector3(0.6, 0.02, 0.5))
		await wait(0.1)
		await tap("bite", 0.05)
		await wait(0.2)
	check(ended(&"buzdolabi"), "dört yiyecek çıktı ama görev bitmedi")
	check(await until(func() -> bool: return not fridge.is_open, 20.0), "unutulan kapı kapanmadı")


func test_fridge_waits_for_the_cat() -> void:
	await open_house([&"mutfak"])
	var fridge := house.fridge
	fridge.open()
	await wait(0.9)
	cat.place(fridge.base.to_global(Vector3(0.0, 0.02, 0.55)))
	fridge.shut()
	check(fridge.is_open, "önünde kedi varken kapandı")
	cat.place(fridge.base.to_global(Vector3(0.0, 0.02, 2.0)))
	fridge.shut()
	check(not fridge.is_open, "önü boşken kapanmadı")


func test_kurabiye_takes_a_paw_print_each() -> void:
	await open_house([&"mutfak"])
	var mission: Node = story.give(&"kurabiye")
	var tray := house.fixture(&"mutfak", "KurabiyeTepsisi")
	for spot: Vector3 in mission.DOUGH:
		var at: Vector3 = tray.to_global(spot)
		await stand(at + Vector3(0.0, 0.0, 0.17) if spot.z > 0.0 else at + Vector3(0.0, 0.02, 0.17), at)
		await swat(at)
	check(ended(&"kurabiye"), "basılan kurabiye: %s" % (mission.count if is_instance_valid(mission) else -1))


func test_hapsu_needs_nine_at_the_stove() -> void:
	await open_house([&"mutfak"])
	var mission: Node = story.give(&"hapsu")
	var pepper := house.item("mutfak/Karabiber")
	cat.paws.swatted.emit(pepper)
	await wait(1.6)
	equal(mission.count, 0, "Nine ocakta değilken hapşırık sayıldı")
	await nine_settles()
	equal(nine.activity(), &"cook", "Nine'nin işi")
	for i in 3:
		check(await until(func() -> bool: return not is_instance_valid(mission) or not mission._busy, 6.0), "biberlik hazır olmadı")
		pepper = house.item("mutfak/Karabiber")
		await stand(pepper.global_position * Vector3(1, 0, 1) + Vector3(0.0, 0.88, 0.26), pepper.center())
		await swat(pepper.center())
		await wait(1.6)
	check(ended(&"hapsu"), "hapşırık: %s" % (mission.count if is_instance_valid(mission) else -1))


func test_posta_letters_are_caught_in_the_air() -> void:
	await open_house([&"mutfak"])
	var mission: Node = story.give(&"posta")
	equal(mission.room, &"hol", "görevin odası")
	var box := house.fixture(&"hol", "PostaKutusu")
	cat.place(Vector3(box.global_position.x - 1.0, 0.02, box.global_position.z), Vector3.RIGHT)
	await wait(3.6)
	check(mission._letters.size() > 0, "mektup düşmedi")
	equal(mission.count, 0, "dokunulmadan sayıldı")
	for i in 120:
		if ended(&"posta"):
			break
		var low: Array = mission._letters.filter(func(one: Variant) -> bool: return is_instance_valid(one) and one.global_position.y < 0.75)
		if low.is_empty():
			await wait(0.1)
			continue
		var letter: Item = low[0]
		cat.place(letter.global_position * Vector3(1, 0, 1) + Vector3(-0.32, 0.01, 0.0), Vector3.RIGHT)
		aim(letter.center())
		await tap("paw", 0.03)
		await wait(0.2)
	check(ended(&"posta"), "kapılan mektup: %s" % (mission.count if is_instance_valid(mission) else -1))


func test_smoothie_spits_out_socks() -> void:
	await open_house([&"mutfak", &"banyo"])
	var mission: Node = story.give(&"smoothie")
	var blender := house.fixture(&"mutfak", "Blender")
	var front := blender.global_position + Vector3(0.0, 0.0, 0.22)
	var bad := house.item("banyo/Corap1")
	cat.place(front, Vector3.FORWARD)
	await take(bad)
	aim(blender.to_global(mission.MOUTH) + Vector3.UP * 0.1)
	await wait(0.2)
	await tap("bite", 0.05)
	await wait(0.8)
	equal(mission.count, 0, "çorap meyve sayıldı")
	for path: String in ["mutfak/Limon1", "mutfak/Cilek", "mutfak/Elma4"]:
		cat.place(front, Vector3.FORWARD)
		await take(house.item(path))
		aim(blender.to_global(mission.MOUTH) + Vector3.UP * 0.1)
		await wait(0.2)
		await tap("bite", 0.05)
		await wait(0.7)
	equal(mission.count, 3, "blendere giren meyve")
	await stand(front + Vector3(0.0, 0.0, 0.10), blender.to_global(Vector3(0.0, 0.06, 0.118)))
	await swat(blender.to_global(Vector3(0.0, 0.06, 0.118)))
	check(await until(func() -> bool: return ended(&"smoothie"), 5.0), "blender karıştırdı ama görev bitmedi")


func test_ninja_slices_fruit_and_avoids_pepper() -> void:
	await open_house([&"mutfak"])
	var mission: Node = story.give(&"ninja")
	cat.place(mission.START + Vector3(0.0, 0.02, 0.0), Vector3.FORWARD)
	check(await until(func() -> bool: return mission.playing, 6.0), "yıldıza dokunuldu ama oyun başlamadı")
	mission.left = 16.0
	mission._throw("aci_biber", 0.0)
	mission.points = 50
	await wait(0.35)
	for flyer: RefCounted in mission._flyers.filter(func(one: RefCounted) -> bool: return one.kind == "aci_biber"):
		aim(flyer.node.global_position)
		await tap("paw", 0.03)
	await wait(0.2)
	check(mission.points < 50, "biber puan götürmedi: %d" % mission.points)
	for i in 900:
		if ended(&"ninja") or not mission.playing:
			break
		var fruit: Array = mission._flyers.filter(func(one: RefCounted) -> bool: return one.alive and one.kind != "aci_biber" and one.node.global_position.y > 0.15)
		if fruit.is_empty():
			await wait(0.05)
			continue
		aim(fruit[0].node.global_position)
		await tap("paw", 0.02)
		await wait(0.17)
	check(await until(func() -> bool: return ended(&"ninja"), 3.0), "oyun bitti ama görev sayılmadı: %s" % (mission.points if is_instance_valid(mission) else -1))
	between(Save.records.get(&"ninja", 0.0), 150.0, 4000.0, "rekor")


func test_parkur_flags_stand_on_solid_places() -> void:
	await open_house([&"mutfak"])
	var mission: Node = story.give(&"parkur")
	cat.place(mission.START + Vector3(0.0, 0.02, 0.0), Vector3.FORWARD)
	check(await until(func() -> bool: return mission.playing, 6.0), "yıldıza dokunuldu ama parkur başlamadı")
	print("   bayraklar ", mission._at.map(func(at: Vector3) -> Vector3: return at.snappedf(0.01)))
	for i in mission.goal:
		var at: Vector3 = mission._at[i]
		check(cat._fits(at + Vector3.UP * 0.02, Cat.SNEAK_HEIGHT), "%d. bayrağın yanına kedi sığmıyor: %s" % [i + 1, at])
	for i in range(1, 12):
		cat.place(mission._at[i] + Vector3.UP * 0.03)
		await wait(0.1)
	equal(mission.count, 0, "sırası gelmeyen bayrak sayıldı")
	for i in 12:
		if is_instance_valid(mission) and not mission.is_done:
			cat.place(mission._at[i] + Vector3.UP * 0.03)
			await wait(0.2)
	check(ended(&"parkur"), "on iki bayrak alındı ama görev bitmedi")
	between(1000.0 - Save.records.get(&"parkur", 0.0), 1.0, 30.0, "süre")


func test_ziyafet_feeds_findik_three_times() -> void:
	await open_house([&"mutfak"])
	var mission: Node = story.give(&"ziyafet")
	var door := house.mouse_doors[&"mutfak"] as MouseDoor
	await wait(0.6)
	for cheese: Item in mission._cheeses:
		check(cheese.carriable, "peynir ağza alınamıyor")
		between(cheese.linear_velocity.length(), 0.0, 0.1, "peynirin yerinde durması (%s)" % cheese.center())
	var heights: Array = mission._cheeses.map(func(cheese: Item) -> float: return cheese.center().y)
	check(heights[0] < 0.1 and heights[1] > 0.45 and heights[2] > 0.88, "yerde, alçak dolapta, tezgâhta durması gereken peynirler: %s" % [heights])
	equal(door.state, MouseDoor.State.HOME, "peynir gelmeden kapı")
	for turn in 3:
		# Sonuncusu görevin değil, mutfağın kendi peyniridir; Fındık onu da yer.
		var cheese: Item = mission._cheeses.filter(func(one: Variant) -> bool: return is_instance_valid(one))[0] if turn < 2 else house.item("mutfak/Peynir2")
		cat.place(door.to_global(Vector3(0.1, 0.02, 1.9)), -door.global_basis.z)
		await take(cheese)
		check(mission.has_paws(), "peynir ağızdayken atılan pati konuşma açar")
		equal(mission.where().size(), 1, "peynir ağızdayken gidilecek yer")
		await walk_to(door.to_global(Vector3(0.0, 0.0, 0.50)), 4.0)
		check(door.state == MouseDoor.State.OUT, "Fındık peynirin kokusuna çıkmadı")
		check(await until(func() -> bool: return cat.mouth.item == null, 3.0), "Fındık %d. peyniri almadı" % (turn + 1))
		check(mission._busy > 0.0, "peynir ağızdan düştü ama Fındık yemiyor")
		check(await counted(&"ziyafet", turn + 1), "%d. peynir bitmedi" % (turn + 1))
	check(ended(&"ziyafet"), "üç peynir yendi ama görev bitmedi")
	await wait(1.5)
	equal(door.state, MouseDoor.State.HOME, "doyan Fındık evine girmedi")
	check(house.get_children().filter(func(node: Node) -> bool: return node is Item and node.kind == &"peynir").is_empty(), "ortada peynir kaldı")
	check(house.item("mutfak/Peynir2") == null, "yenen peynir hâlâ duruyor")
	# Kedi mutfaktan çıkınca masaya yenisi konur.
	cat.place(Vector3(-1.0, 0.02, 0.5))
	check(await until(func() -> bool: return house.item("mutfak/Peynir2") != null, 20.0), "masadaki peynir yerine gelmedi")
