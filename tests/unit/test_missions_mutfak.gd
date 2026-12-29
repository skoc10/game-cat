extends HouseCase
## Mutfağın görevleri baştan sona, tuşlarla oynanır.


func test_pasta_is_tasted_twice() -> void:
	await open_house([&"mutfak"])
	var mission := story.give(&"pasta")
	for path: String in ["mutfak/Pasta1", "mutfak/Pasta2"]:
		var cake := house.item(path)
		check(cake.edible and not cake.carriable, "pasta ısırılacak gibi değil")
		await stand(Vector3(cake.global_position.x + 0.02, 0.83, cake.global_position.z + (0.34 if path.ends_with("1") else -0.34)), cake.center())
		await tap("bite", 0.05)
		await wait(0.2)
		check(house.item(path) != null and house.item(path).kind == &"pasta_isirik", "ısırılan pastanın yerinde ısırık izi yok")
		if is_instance_valid(mission):
			await tap("bite", 0.05)
			await wait(0.2)
			equal(mission.count, 1, "aynı pastayı iki kez ısırınca sayaç")
	check(ended(&"pasta"), "iki pasta ısırıldı ama görev bitmedi")


func test_kapak_needs_speed() -> void:
	await open_house([&"mutfak"])
	var mission := story.give(&"kapak")
	var pans := house.paths_in("mutfak/Askidakiler")
	equal(pans.size(), 5, "askıdaki eşya sayısı")
	var drop := func(path: String) -> void:
		var pan := house.item(path)
		pan.shove(Vector3(0.2, 0.2, 0.9), pan.center())
	drop.call(pans[0])
	await wait(1.0)
	equal(mission.count, 1, "bir tava düşünce sayaç")
	await wait(12.5)
	equal(mission.count, 0, "süre geçince sayaç")
	await wait(3.0)
	check(house.item(pans[0]) != null and house.item(pans[0]).hung, "tava yeniden asılmadı")
	for path in pans:
		drop.call(path)
		await wait(0.9)
	check(ended(&"kapak"), "beş tava indi ama görev bitmedi")


## Kedi tezgâhtan askıya pati atabiliyor mu? Her tava ulaşılabilir olmalı.
func test_kapak_pans_are_within_reach() -> void:
	await open_house([&"mutfak"])
	story.give(&"kapak")
	for path in house.paths_in("mutfak/Askidakiler"):
		var pan := house.item(path)
		var x := pan.center().x
		await stand(Vector3(x, 0.93, near(&"mutfak", "TavaAskisi", Vector3(0, 0, 0.315)).z), pan.center())
		await swat(pan.center())
		await wait(0.3)
		check(house.item(path) == null or not house.item(path).hung, "%s tezgâhtan devrilemedi (uzaklık %.2f)" % [path, pan.center().distance_to(cat.eye_position()) if is_instance_valid(pan) else 0.0])


func test_sut_is_poured_into_the_bowl() -> void:
	await open_house([&"mutfak"])
	story.give(&"sut")
	var jug := house.item("mutfak/SutSurahisi")
	await stand(near(&"mutfak", "Masa", Vector3(-0.21, 0.75, 0.18)), jug.center())
	send("paw", true)
	await wait(0.4)
	for i in 240:
		cat.paws.move_hand(Vector2(0.0, -0.0022))
		await tree.physics_frame
		if ended(&"sut"):
			break
	send("paw", false)
	await wait(1.6)
	check(ended(&"sut"), "sürahi kâsenin üstüne itildi ama görev bitmedi")


func test_sut_retries_when_spilled_elsewhere() -> void:
	await open_house([&"mutfak"])
	var mission := story.give(&"sut")
	var retried := [0]
	story.mission_retried.connect(func(_mission: Mission) -> void: retried[0] += 1)
	var jug := house.item("mutfak/SutSurahisi")
	jug.shove(Vector3(0.0, 0.8, 2.6), jug.center())
	await wait(1.6)
	equal(retried[0], 1, "yanlış yere dökülünce yeniden deneme")
	check(not mission.is_done, "süt yere döküldü ama görev bitti")
	await wait(2.5)
	check(house.is_home("mutfak/SutSurahisi"), "sürahi yerine dönmedi")


func test_un_ghost_scares_nine() -> void:
	await open_house([&"mutfak"])
	story.give(&"un")
	nine.ask(self, &"mutfak", "Look")
	await nine_settles()
	var sack := house.item("mutfak/UnCuvali")
	cat.place(Vector3(sack.global_position.x, 0.01, sack.global_position.z + 0.88))
	sack.apply_central_impulse(Vector3(0, 0.4, 1.9) * sack.mass)
	await wait(1.4)
	check(cat.is_floury(), "un çuvalı düştü ama kedi beyazlamadı: çuval %s" % sack.center())
	equal(cat.body.fur.material_override.get_shader_parameter("flour"), 1.0, "gövdenin un payı")
	await stand(nine.global_position + nine._facing * 1.1, nine.global_position + Vector3.UP * 1.2)
	await tap("meow", 0.05)
	await wait(0.3)
	check(ended(&"un"), "Nine'nin önünde miyavladı ama görev bitmedi")
	check(not cat.is_floury(), "korkutunca un silkelenmedi")
	nine.release(self)


func test_kasik_is_brought_to_nine() -> void:
	await open_house([&"mutfak"])
	var mission := story.give(&"kasik")
	var spoon: Item = mission.lost
	await stand(spoon.global_position + Vector3(0.30, 0.0, 0.05), spoon.center())
	await tap("bite", 0.05)
	check(cat.mouth.item == spoon, "kaşık masanın altından alınamadı")
	await nine_settles()
	equal(nine.activity(), &"cook", "Nine'nin işi")
	cat.place(nine.global_position + Vector3(0.75, 0.01, 0.55))
	await wait(0.5)
	check(ended(&"kasik"), "kaşık götürüldü ama görev bitmedi")
	check(nine.is_soft(), "Nine sevinmedi")


func test_kruvasan_goes_to_the_cushion() -> void:
	await open_house([&"mutfak"])
	var mission := story.give(&"kruvasan")
	nine.ask(self, &"mutfak", "Look")
	await nine_settles()
	# Nine bakarken ağzında kruvasanla önünde durursa geri alınır.
	var bun := house.item("mutfak/Kruvasan1")
	cat.place(nine.global_position + Vector3(-0.80, 0.01, 0.40))
	await take(bun)
	var retried := [0]
	story.mission_retried.connect(func(_mission: Mission) -> void: retried[0] += 1)
	await wait(2.0)
	equal(retried[0], 1, "Nine görünce geri alma")
	check(house.is_home("mutfak/Kruvasan1"), "kruvasan tabağa dönmedi")
	nine.release(self)
	for n in 3:
		bun = house.item("mutfak/Kruvasan%d" % (n + 1))
		cat.place(house.home_of("salon/KediMinderi").origin + Vector3(-0.23 + 0.2 * n, 0.01, 0.32))
		await take(bun)
		cat.mouth.drop()
		await wait(0.6)
	check(ended(&"kruvasan"), "üç kruvasan mindere geldi ama görev bitmedi: %s" % (mission.score() if is_instance_valid(mission) else ""))


func test_recel_leaves_thirty_prints() -> void:
	await open_house([&"mutfak"])
	story.give(&"recel")
	var jar := house.item("mutfak/Recel")
	jar.shove(Vector3(0.2, 0.8, 2.4), jar.center())
	await wait(1.5)
	var puddle: Decal = story.active[0]._puddle
	check(puddle != null, "kırılan kavanozdan reçel dökülmedi")
	if puddle == null:
		return
	var at := puddle.global_position
	cat.place(Vector3(at.x + 0.6, 0.01, at.z + 0.1))
	for lap in 8:
		await walk_to(at, 3.0)
		await walk_to(Vector3(1.7, 0, -6.6), 4.0)
		await walk_to(Vector3(1.7, 0, -6.0), 3.0)
		if ended(&"recel"):
			break
	check(ended(&"recel"), "dolaştı ama otuz iz çıkmadı: %s" % (story.active[0].score() if story.active else ""))
	Marks.clear()


func test_raf_key_falls_out_of_the_jar() -> void:
	await open_house([&"mutfak"])
	story.give(&"raf")
	var jar := house.item("mutfak/AnahtarKavanozu")
	jar.shove(Vector3(-0.2, 0.4, 1.6), jar.center())
	await wait(2.2)
	var key: Key = story.active[0]._key
	check(key != null, "kavanoz kırılmadı")
	if key == null:
		return
	# Anahtarın önünde bir kırık durabilir; oyuncu gibi öbür yanlarından da denenir.
	for k in 4:
		await stand(key.item.global_position + Vector3(0.0, 0.0, 0.32).rotated(Vector3.UP, k * TAU / 4.0), key.item.center())
		await tap("bite", 0.05)
		await wait(0.2)
		if ended(&"raf"):
			break
		if cat.mouth.item:
			await tap("bite", 0.05)
	check(ended(&"raf"), "anahtar alındı ama görev bitmedi")


## En üst rafa zıplayarak çıkılabiliyor mu?
func test_raf_can_be_climbed() -> void:
	await open_house([&"mutfak"])
	cat.place(near(&"mutfak", "EnUstRaf", Vector3(-0.43, -1.13, 0.40)))
	for i in 4:
		await _hop(near(&"mutfak", "EnUstRaf", Vector3(0.32, 0.0, 0.0)), 0.5)
		if cat.global_position.y > 1.99:
			break
	between(cat.global_position.y, 1.99, 2.08, "en üst rafa çıkınca yükseklik (yer %s)" % cat.global_position)


func _hop(to: Vector3, seconds: float) -> void:
	var way := to - cat.global_position
	cat.head.rotation.y = atan2(-way.x, -way.z)
	send("jump", true)
	send("move_forward", true)
	for i in roundi((seconds + 0.6) * 120.0):
		way = to - cat.global_position
		cat.head.rotation.y = atan2(-way.x, -way.z)
		if Vector2(way.x, way.z).length() < 0.10:
			send("move_forward", false)
		await tree.physics_frame
	send("move_forward", false)
	send("jump", false)
	await wait(0.4)


func test_bowling_counts_thrown_apples_only() -> void:
	await open_house()
	var mission := story.give(&"bowling")
	await wait(1.0)
	equal(mission.count, 0, "lobutlar dizilince sayaç")
	var throws := 0
	while not ended(&"bowling") and throws < 14:
		var apple: Item = mission._apples[throws % 3]
		cat.place(mission.START + Vector3(0.05 * sin(throws * 2.0), 0.01, -0.25))
		var standing: Array = mission._pins.filter(func(pin: Item) -> bool: return is_instance_valid(pin) and pin.global_basis.y.y > 0.75)
		aim(Vector3(standing[0].global_position.x, 0.40, standing[0].global_position.z))
		cat.mouth.grab(apple)
		await wait(0.3)
		cat.mouth.throw(1.0)
		throws += 1
		var nearest := 9.0
		for i in 360:
			await tree.physics_frame
			if is_instance_valid(apple) and is_instance_valid(standing[0]):
				nearest = minf(nearest, apple.global_position.distance_to(standing[0].global_position))
		print("         atış %d: en yakın %.2f, sayaç %s" % [throws, nearest, mission.score() if is_instance_valid(mission) else "bitti"])
	print("         bowling: %d atış" % throws)
	check(ended(&"bowling"), "elmalar lobutları deviremedi: %s" % (mission.score() if is_instance_valid(mission) else ""))
	check(Save.records.has("bowling"), "rekor yazılmadı")
