extends HouseCase
## Yatak odasının görevleri ve iki mini oyun, tuşlarla oynanır.

const ROOMS: Array[StringName] = [&"mutfak", &"banyo", &"yatak"]


func test_tuy_bursts_three_pillows() -> void:
	await open_house(ROOMS)
	var mission := story.give(&"tuy")
	equal(mission.goal, 3, "patlatılacak yastık")
	for path in house.paths_in("yatak/Yastiklar"):
		for i in 6:
			var pillow := house.item(path)
			if pillow == null:
				break
			var at := pillow.center()
			var from := Vector3(at.x - 0.28, maxf(pillow.world_box().position.y, 0.0) + 0.02, at.z - 0.16)
			await stand(from, at)
			await swat(at)
		check(house.item(path) == null, "%s patlamadı" % path)
	check(ended(&"tuy"), "üç yastık patladı ama görev bitmedi")


func test_sapka_tries_all_five_hats() -> void:
	await open_house(ROOMS)
	var mission := story.give(&"sapka")
	var hats := house.paths_in("yatak/Sapkalar")
	equal(hats.size(), 5, "şapka sayısı")
	cat.place(Vector3(6.6, 0.02, 0.3), Vector3(0, 0, -1))
	for i in hats.size():
		var hat := house.item(hats[i])
		check(hat.carriable, "%s ağza alınamıyor" % hats[i])
		await take(hat)
		await wait(0.5)
		check(house.item(hats[i]) == null, "takılan şapka hâlâ yerde")
		check(cat._brim != null, "şapka başında görünmüyor")
		if i == 1:
			equal(mission.count, 2, "iki şapkadan sonra sayaç")
			check(house.item(hats[0]) != null, "eski şapka başından düşmedi")
	check(ended(&"sapka"), "beş şapka denendi ama görev bitmedi")


func test_oteki_cat_in_the_mirror() -> void:
	await open_house(ROOMS)
	story.give(&"oteki")
	var glass := near(&"yatak", "MakyajMasasi", Vector3(0.04, 1.02, -0.14))
	await stand(near(&"yatak", "MakyajMasasi", Vector3(0.06, 0.73, 0.16)), glass)
	for i in 3:
		await swat(glass)
	check(ended(&"oteki"), "aynaya üç kez vuruldu ama görev bitmedi: bakılan %s, kedi %s" % [cat.reach.surface(), cat.global_position])


func test_alarm_rings_under_the_bed() -> void:
	await open_house(ROOMS)
	var mission := story.give(&"alarm")
	await nine_settles()
	equal(nine.activity(), &"sleep", "Nine'nin işi")
	cat.place(near(&"yatak", "Yatak", Vector3(-1.05, 0.01, -0.30)), Vector3(1, 0, 0))
	await take(house.item("yatak/CalarSaat"))
	check(await walk_to(near(&"yatak", "Yatak", Vector3(-0.50, 0, -0.30)), 4.0, &"sneak"), "kedi saatle yatağın altına giremedi: %s" % cat.global_position)
	cat.mouth.drop()
	await wait(3.0)
	check(not mission.is_done, "saat çalmadan görev bitti")
	await wait(5.0)
	check(ended(&"alarm"), "saat yatağın altında ama çalmadı: %s" % (house.item("yatak/CalarSaat").center()))
	check(not nine.is_asleep(), "alarm Nine'yi uyandırmadı")


func test_dolap_boxes_from_the_top() -> void:
	await open_house(ROOMS)
	story.give(&"dolap")
	# Kapının yanındaki raftan dolabın tepesine zıplar.
	cat.place(near(&"yatak", "TirmanmaRafi", Vector3(0.0, 0.02, -0.04)))
	for i in 4:
		await _hop(near(&"yatak", "Gardirop", Vector3(-0.27, 1.97, 0.135)))
		if cat.global_position.y > 1.9:
			break
	between(cat.global_position.y, 1.94, 2.12, "dolabın tepesine zıplayınca yükseklik (yer %s)" % cat.global_position)
	for tries in 12:
		for path in house.paths_in("yatak/Kutular"):
			var box := house.item(path)
			if box == null or box.center().y < 1.6:
				continue
			# Kutunun arkasına geçip odaya doğru iter.
			box.shove(Vector3(0.1, 0.5, 1.6), box.center())
			await wait(0.5)
		if ended(&"dolap"):
			break
	await wait(1.0)
	check(ended(&"dolap"), "kutular aşağıda ama görev bitmedi: %s" % [Array(house.paths_in("yatak/Kutular")).map(func(path: String) -> Vector3: return house.item(path).center().snappedf(0.01))])


func _hop(to: Vector3) -> void:
	send("jump", true)
	send("move_forward", true)
	for i in 140:
		var way := to - cat.global_position
		cat.head.rotation.y = atan2(-way.x, -way.z)
		if Vector2(way.x, way.z).length() < 0.10:
			send("move_forward", false)
		await tree.physics_frame
	send("move_forward", false)
	send("jump", false)
	await wait(0.4)


func test_bavul_ambush() -> void:
	await open_house(ROOMS)
	var mission := story.give(&"bavul")
	cat.place(near(&"yatak", "Bavul", Vector3(0.0, 0.20, 0.06)), Vector3(0, 0, 1))
	await wait(0.4)
	check(mission.is_in_case(), "kedi bavulun içinde sayılmadı: %s" % cat.global_position)
	send("sneak", true)
	await wait(0.3)
	check(cat.is_hidden(), "bavulda çömelen kedi saklanmış sayılmadı")
	check(not nine.sees_cat(), "Nine bavuldaki kediyi gördü")
	await wait(1.0)
	await nine_settles(40.0)
	between(nine.global_position.distance_to(cat.global_position), 0.3, 1.45, "Nine'nin bavula uzaklığı")
	await tap("jump", 0.1)
	await wait(0.3)
	send("sneak", false)
	check(ended(&"bavul"), "Nine'nin önünde fırladı ama görev bitmedi")


func test_battaniye_covers_nine() -> void:
	await open_house(ROOMS)
	story.give(&"battaniye")
	await nine_settles()
	cat.place(near(&"yatak", "Yatak", Vector3(-1.60, 0.01, -0.55)), Vector3(1, 0, 0))
	await take(house.item("yatak/Battaniye"))
	check(cat.mouth.item != null, "battaniye ağza alınamadı")
	await walk_to(near(&"yatak", "Yatak", Vector3(-0.95, 0, -0.45)), 3.0)
	await wait(0.4)
	check(ended(&"battaniye"), "battaniye yatağın yanında ama görev bitmedi: %s" % [house.item("yatak/Battaniye")])
	check(nine.is_soft(), "Nine'nin gönlü alınmadı")


func test_yastik_key_is_taken_quietly() -> void:
	await open_house(ROOMS)
	story.give(&"yastik")
	await nine_settles()
	send("sneak", true)
	cat.place(near(&"yatak", "Yatak", Vector3(-0.47, 0.62, 0.26)))
	await wait(0.4)
	var key: Item = story.active[0]._key.item
	aim(key.center())
	await wait(0.1)
	check(nine.is_asleep(), "sinsice gelen kedi Nine'yi uyandırdı")
	await tap("bite", 0.05)
	await wait(0.2)
	send("sneak", false)
	check(ended(&"yastik"), "anahtar alınamadı: bakılan %s, kedi %s" % [cat.reach.target(), cat.global_position])


func test_yastik_running_wakes_nine() -> void:
	await open_house(ROOMS)
	var mission := story.give(&"yastik")
	await nine_settles()
	var retried := [0]
	story.mission_retried.connect(func(_mission: Mission) -> void: retried[0] += 1)
	cat.place(Vector3(6.9, 0.01, 0.6))
	for lap in 4:
		await walk_to(Vector3(7.5, 0, -0.55), 2.0, &"run")
		await walk_to(Vector3(6.9, 0, 0.6), 2.0, &"run")
	check(retried[0] >= 1, "koşan kedi Nine'yi uyandırmadı: %.2f" % nine.wakefulness())
	check(not mission.is_done, "Nine uyanıkken görev bitti")


func test_isik_is_caught_eight_times() -> void:
	await open_house(ROOMS)
	var mission := story.give(&"isik")
	for i in 40:
		if ended(&"isik"):
			break
		var at: Vector3 = mission.light_position()
		var away := (Vector3(mission._lamp.x, at.y, mission._lamp.z) - at).normalized() * 0.24
		cat.place(Vector3(at.x + away.x, maxf(at.y - 0.02, 0.01), at.z + away.z))
		aim(mission.light_position())
		await wait(0.03)
		aim(mission.light_position())
		await tap("paw", 0.03)
		await wait(0.30)
	check(ended(&"isik"), "leke sekiz kez yakalanmadı: %s" % (mission.score() if is_instance_valid(mission) else ""))
	check(Save.records.has("isik"), "rekor yazılmadı")


func test_lav_counts_only_moving_above_the_floor() -> void:
	await open_house()
	var mission := story.give(&"lav")
	cat.place(house.closest_floor(Vector3(0.4, 0.0, 0.2)) + Vector3.UP * 0.02)
	await wait(0.3)
	check(cat.global_position.y > 0.05, "lava değen kedi sıçramadı")
	var sofa := house.fixture(&"salon", "Kanepe")
	var perches: Array[Vector3] = [sofa.to_global(Vector3(-0.4, 0.62, 0.05)), sofa.to_global(Vector3(0.4, 0.62, 0.05))]
	cat.place(perches[0])
	await wait(4.6)
	var idle: int = mission.count
	between(idle, 2, 3, "kıpırdamadan dururken sayılan saniye")
	for i in 20:
		if ended(&"lav"):
			break
		cat.place(perches[i % 2])
		await wait(1.6)
	check(ended(&"lav"), "yirmi beş saniye yere değmedi ama oyun bitmedi: %s" % (mission.score() if is_instance_valid(mission) else ""))
