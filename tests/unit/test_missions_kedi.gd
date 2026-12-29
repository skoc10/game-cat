extends HouseCase
## Kedi odasının ve oyuncakların görevleri baştan sona, tuşlarla oynanır.


func test_tirmik_scratches_the_card() -> void:
	await open_house()
	var mission := story.give(&"tirmik")
	equal(mission.room, &"kedi", "görevin odası")
	var board := house.fixture(&"kedi", "KaziKazan")
	var swats := 0
	for row: float in [0.62, 0.42, 0.24]:
		for column: float in [-0.42, -0.15, 0.13, 0.40]:
			if ended(&"tirmik"):
				break
			var at := board.global_transform * Vector3(column, row, 0.036)
			await stand(at * Vector3(1, 0, 1) + Vector3(0.0, 0.0, 0.30), at)
			for i in 2:
				if not ended(&"tirmik"):
					await swat(at + Vector3(0.05 * i, 0.0, 0.0))
					swats += 1
	check(ended(&"tirmik"), "%d vuruşta kazınan pay: %d / %d" % [swats, mission.count if is_instance_valid(mission) else -1, 55])
	between(swats, 9, 24, "gereken vuruş")


func test_kutu_sits_in_every_box() -> void:
	await open_house()
	story.give(&"kutu")
	for path: String in ["Kartonlar/KutuKucuk", "Kartonlar/KutuOrta", "Kartonlar/KutuBuyuk"]:
		cat.place(house.fixture(&"kedi", path).global_position + Vector3.UP * 0.05)
		await wait(2.2)
	check(not ended(&"kutu"), "üç kutuyla görev bitti")
	cat.place(house.item("salon/Kutu").global_position + Vector3.UP * 0.05)
	await wait(2.4)
	check(ended(&"kutu"), "dört kutuya da oturuldu ama görev bitmedi")


func test_havuz_counts_only_high_dives() -> void:
	await open_house()
	var mission := story.give(&"havuz")
	var middle := house.pool.global_position
	cat.place(middle + Vector3.UP * 0.8)
	await wait(0.9)
	equal(mission.count, 0, "alçaktan atlayış sayıldı")
	for i in 3:
		cat.place(middle + Vector3(0.1, 1.65, 0.0))
		await wait(1.1)
	check(ended(&"havuz"), "üç yüksek atlayış görevi bitirmedi")


func test_piyano_repeats_the_tune() -> void:
	await open_house()
	var mission: Node = story.give(&"piyano")
	var keys := house.piano.keys
	cat.place(house.piano.base.global_position + Vector3(0.52, 0.02, 0.0), Vector3.LEFT)
	check(await until(func() -> bool: return mission._state == mission.LISTENING, 6.0), "piyano sırayı kediye vermedi")
	# Yanlış tuş cümleyi baştan aldırır.
	keys[6].take_swat(keys[6].center(), Vector3.UP, Vector3.DOWN)
	equal(mission.count, 0, "yanlış tuş sayıldı")
	for round_ in 3:
		check(await until(func() -> bool: return not is_instance_valid(mission) or mission._state == mission.LISTENING, 9.0), "%d. cümlede sıra gelmedi" % round_)
		for key: int in [[0, 0, 4, 4], [5, 5, 4], [3, 3, 2, 2, 1, 1, 0]][round_]:
			keys[key].take_swat(keys[key].center(), Vector3.UP, Vector3.DOWN)
			await wait(0.1)
	check(ended(&"piyano"), "üç cümle doğru çalındı ama görev bitmedi")


func test_zirve_rings_three_bells() -> void:
	await open_house()
	var mission := story.give(&"zirve")
	house.bells[0].ring()
	house.bells[0].ring()
	equal(mission.count, 1, "aynı çan iki kere sayıldı")
	house.bells[1].ring()
	house.bells[2].ring()
	check(ended(&"zirve"), "üç çan çaldı ama görev bitmedi")


func test_supurge_catches_bunnies_only_when_ridden() -> void:
	await open_house()
	var mission: Node = story.give(&"supurge")
	equal(mission._bunnies.size(), 8, "salona yerleşen toz tavşanı")
	var robot := house.robot
	robot.wake(true)
	for i in 8:
		if not is_instance_valid(mission) or mission._bunnies.is_empty():
			break
		# Robot tavşanın yanına konur, kedi üstüne çıkıp ona doğru sürer.
		cat.place(Vector3(3.2, 0.02, -0.2))
		await wait(0.05)
		var bunny: Vector3 = mission._bunnies[0].at
		for turn in 8:
			var from: Vector3 = bunny + Vector3(0.55, 0.0, 0.0).rotated(Vector3.UP, turn * TAU / 8.0)
			if mission._is_free(from, 0.22):
				robot.base.global_position = from
				break
		await wait(0.05)
		cat.place(robot.base.global_position + Vector3.UP * (Robot.TOP + 0.015), bunny - robot.base.global_position)
		var before: int = mission.count
		for step in 360:
			if not is_instance_valid(mission) or mission.count > before or mission._bunnies.is_empty():
				break
			aim(mission._bunnies[0].at)
			await tree.physics_frame
	check(ended(&"supurge"), "toplanan tavşan: %s" % (mission.count if is_instance_valid(mission) else -1))


func test_domino_falls_from_one_end_to_the_other() -> void:
	await open_house()
	var mission: Node = story.give(&"domino")
	await wait(1.0)
	equal(mission._down, 0, "taşlar kendiliğinden devrildi")
	var stones: Array[Item] = mission._stones
	# Ortadan alınan taş zinciri koparır; taşlar yeniden dizilir.
	stones[12].global_position += Vector3(0.0, 0.0, 0.45)
	stones[0].shove(stones[0].global_basis.z * 0.9, stones[0].center() + Vector3.UP * 0.08)
	check(await until(func() -> bool: return mission._broken, 8.0), "kopan zincir fark edilmedi: %d" % mission._down)
	check(await until(func() -> bool: return not mission._broken, 4.0), "taşlar yeniden dizilmedi")
	await wait(0.8)
	equal(mission._down, 0, "yeniden dizilen taşlar devrildi")
	await stand(mission._places[0].origin - mission._places[0].basis.z * 0.34, stones[0].center() + Vector3.UP * 0.06)
	await swat(stones[0].center() + Vector3.UP * 0.06)
	check(await until(func() -> bool: return ended(&"domino"), 9.0), "zincir sona ulaşmadı: %d" % (mission._down if is_instance_valid(mission) else -1))


func test_balon_pops_all() -> void:
	await open_house()
	var mission: Node = story.give(&"balon")
	await wait(1.5)
	for balloon: Item in mission._balloons:
		between(balloon.global_position.distance_to(mission._anchors[balloon]), 0.0, 0.25, "balonun yerinden uzaklığı")
	for i in 8:
		var balloon: Item = mission._balloons[0]
		cat.place(balloon.global_position + Vector3(0.36, -0.25, 0.0), Vector3.LEFT)
		aim(balloon.global_position)
		await tap("paw", 0.05)
		await wait(0.30)
	check(ended(&"balon"), "patlayan balon: %s" % (mission.count if is_instance_valid(mission) else -1))


func test_balikekran_catches_ten_fish() -> void:
	await open_house()
	var mission: Node = story.give(&"balikekran")
	var pouf := house.fixture(&"salon", "AyiPuf1")
	cat.place(Vector3(pouf.global_position.x + 0.03, pouf.world_box().end.y + 0.02, pouf.global_position.z), Vector3.RIGHT)
	var tv: Item = mission._tv
	var before := tv.global_position
	for i in 100:
		if ended(&"balikekran"):
			break
		var best := -1
		for k in 3:
			if mission._gone[k] <= 0.0 and absf(mission._at[k].x) < 0.9 and (best < 0 or absf(mission._at[k].x) < absf(mission._at[best].x)):
				best = k
		if best < 0:
			await wait(0.1)
			continue
		var ahead: Vector2 = mission._at[best] + mission._way[best] * 0.05
		var spot: Vector3 = mission._screen.global_transform * Vector3(ahead.x / 1.26 * 0.165, ahead.y * 0.131, 0.0)
		aim(spot)
		await tap("paw", 0.05)
		await wait(0.20)
	check(ended(&"balikekran"), "yakalanan balık: %s" % (mission.count if is_instance_valid(mission) else -1))
	check(tv.global_position.distance_to(before) < 0.01, "televizyon kaydı")
	check(not tv.freeze and not tv.has_meta(&"busy"), "televizyon görevden sonra serbest kalmadı")


func test_teker_runs_a_hundred_meters() -> void:
	await open_house()
	seed(4)
	var mission: Node = story.give(&"teker")
	var wheel := house.wheel
	cat.place(wheel.bottom() + Vector3.UP * 0.02, wheel.base.global_basis.x)
	await wait(0.2)
	send("move_forward", true)
	send("run", true)
	check(await until(func() -> bool: return mission.playing, 2.0), "tekere girince oyun başlamadı")
	var jumping := false
	for i in 120 * 75:
		if not is_instance_valid(mission) or mission.meters > 112.0:
			break
		# Salatalık dibe varmadan az önce zıplar.
		var near: bool = mission._things.any(func(thing: RefCounted) -> bool: return thing.kind == 0 and thing.angle < 24.0 and thing.angle > 0.0)
		if near != jumping:
			jumping = near
			send("jump", near)
		await tree.physics_frame
	send("jump", false)
	check(is_instance_valid(mission) and mission.meters > 100.0, "yüz metre koşulamadı: %s" % (mission.meters if is_instance_valid(mission) else -1.0))
	check(is_instance_valid(mission) and mission.lives >= 2, "zıplayan kedi takıldı")
	send("move_forward", false)
	send("run", false)
	send("move_back", true)
	await wait(1.0)
	send("move_back", false)
	check(ended(&"teker"), "tekerden inince görev bitmedi")
	between(Save.records.get("teker", Save.records.get(&"teker", 0.0)), 100.0, 130.0, "rekor")


func test_miyavoke_sings_the_song() -> void:
	await open_house()
	var mission: Node = story.give(&"miyavoke")
	var stage := house.fixture(&"kedi", "Sahne").global_position
	cat.place(Vector3(stage.x + 0.05, 0.16, stage.z - 0.10), Vector3.BACK)
	check(await until(func() -> bool: return mission.playing, 2.0), "sahneye çıkınca şarkı başlamadı")
	check(cat.singing, "kedi şarkı söylemiyor")
	for i in 120 * 70:
		if not is_instance_valid(mission) or not mission.playing:
			break
		for one: RefCounted in mission._notes:
			if not one.done and absf(one.at - mission._time) < 0.03:
				mission._on_sung(one.kind)
		await tree.physics_frame
	check(ended(&"miyavoke"), "şarkı bitti ama görev bitmedi")
	check(not cat.singing, "şarkıdan sonra kedi normal miyavlamıyor")
