extends HouseCase
## Banyonun yeni görevleri baştan sona, tuşlarla oynanır.

const ROOMS: Array[StringName] = [&"mutfak", &"banyo"]


func test_camasir_needs_balance() -> void:
	await open_house(ROOMS)
	var mission: Node = story.give(&"camasir")
	var washer := house.fixture(&"banyo", "CamasirMakinesi")
	cat.place(washer.global_position + Vector3(-0.1, 0.87, 0.12))
	await wait(1.0)
	equal(mission.count, 0, "duran makinede saniye sayıldı")
	await stand(washer.global_position + Vector3(0.0, 0.0, 0.62), washer.global_position + Vector3(0.0, 0.40, 0.3))
	await swat(washer.global_position + Vector3(0.0, 0.40, 0.3))
	check(mission._spin > 0.0, "düğme makineyi çalıştırmadı")
	# Hiç kımıldamayan kedi kayıp düşer ya da uca varır; ortaya yürüyen kalır.
	cat.place(washer.global_position + Vector3(0.0, 0.87, 0.10), Vector3.FORWARD)
	for i in 120 * 34:
		if ended(&"camasir"):
			break
		var away := washer.global_position + Vector3(0.0, 0.0, 0.10) - cat.global_position
		cat.head.rotation.y = 0.0
		for pair: Array in [["move_left", -away.x], ["move_right", away.x], ["move_forward", -away.z], ["move_back", away.z]]:
			send(pair[0], pair[1] > 0.045)
		if not mission.is_on_top() and i % 60 == 0:
			cat.place(washer.global_position + Vector3(0.0, 0.87, 0.10), Vector3.FORWARD)
		await tree.physics_frame
	for key: String in ["move_left", "move_right", "move_forward", "move_back"]:
		send(key, false)
	check(ended(&"camasir"), "üstte kalınan saniye: %s" % (mission.count if is_instance_valid(mission) else -1))
	equal(cat.footing, 1.0, "görevden sonra kedinin tutunması")


func test_macun_squirts_under_a_jump() -> void:
	await open_house(ROOMS)
	var mission: Node = story.give(&"macun")
	var tube := house.fixture(&"banyo", "DisMacunu").global_position
	cat.place(tube + Vector3(0.0, 0.06, 0.0))
	await wait(0.6)
	equal(mission.count, 0, "üstünde durmak zıplamak sayıldı")
	for i in 3:
		cat.place(tube + Vector3(0.0, 0.60, 0.02))
		await wait(0.9)
	check(ended(&"macun"), "fışkırma: %s" % (mission.count if is_instance_valid(mission) else -1))


func test_kurutma_fluffs_the_cat() -> void:
	await open_house(ROOMS)
	var mission: Node = story.give(&"kurutma")
	var dryer := house.dryer
	var ahead := dryer.base.global_position + dryer.direction() * 0.45
	cat.place(ahead + Vector3.UP * 0.01, -dryer.direction())
	await wait(1.0)
	equal(mission.count, 0, "kapalı makine ısıttı")
	await swat(dryer.base.to_global(Vector3(0.0, 0.06, 0.07)))
	check(dryer.is_on, "pati makineyi açmadı")
	check(await until(func() -> bool: return ended(&"kurutma"), 7.0), "sıcak havada kalınan: %s" % (mission.count if is_instance_valid(mission) else -1))
	between(cat.paws._furs[0].material_override.get_shader_parameter("fur_length"), 0.015, 0.018, "patilerin kıl boyu")


func test_baskul_weighs_three_things() -> void:
	await open_house(ROOMS)
	var mission: Node = story.give(&"baskul")
	var top := house.scale_.base.global_position + Vector3.UP * 0.06
	cat.place(house.scale_.base.global_position + Vector3(-0.6, 0.02, -0.5))
	var things: Array[Item] = [house.item("banyo/YarisSabunu"), house.item("banyo/Rulo"), house.item("banyo/Ordekler/Ordek5")]
	for i in 3:
		things[i].global_position = top + Vector3(-0.09 + 0.09 * i, 0.0, -0.06 + 0.03 * i)
		things[i].sleeping = false
		await wait(0.6)
	check(ended(&"baskul"), "terazideki eşya: %s" % (mission.count if is_instance_valid(mission) else -1))
	check(house.scale_._face.text != "0.0", "gösterge yazmıyor: %s" % house.scale_._face.text)
	cat.place(top)
	await wait(0.4)
	equal(house.scale_._face.text, tr("SCALE_CAT"), "kedi çıkınca yazan")


func test_terlik_goes_into_the_box() -> void:
	await open_house(ROOMS)
	var mission: Node = story.give(&"terlik")
	var box := house.item("hol/Kutu1")
	for path: String in mission.SLIPPERS:
		cat.place(box.global_position + Vector3(0.0, 0.02, 0.42), Vector3.FORWARD)
		await take(house.item(path))
		aim(box.global_position + Vector3.UP * 0.25)
		await wait(0.2)
		await tap("bite", 0.05)
		await wait(0.7)
	check(ended(&"terlik"), "kutudaki terlik: %s" % (mission.count if is_instance_valid(mission) else -1))


func test_semsiye_glides() -> void:
	await open_house(ROOMS)
	var mission: Node = story.give(&"semsiye")
	var umbrella := house.item("hol/SemsiyeAcik")
	cat.place(Vector3(4.62, 0.02, 0.4))
	await take(umbrella)
	check(cat.mouth.item == umbrella, "şemsiye ağza alınmadı")
	var shelf := house.fixture(&"hol", "Konsol1").global_position + Vector3(0.0, 0.84, 0.0)
	for i in 3:
		cat.place(Vector3(4.55, 1.05, -1.2), Vector3.BACK)
		umbrella.global_position = cat.eye_position()
		var time := 0.0
		while not cat.is_on_floor() or time < 0.1:
			await tree.physics_frame
			time += 1.0 / 120.0
			if time > 5.0:
				break
		between(time, 1.1, 3.0, "bir metreden süzülme süresi")
		check(cat.mouth.item == umbrella, "süzülürken şemsiye düştü")
		await wait(0.2)
	check(ended(&"semsiye"), "süzülme: %s" % (mission.count if is_instance_valid(mission) else -1))
	check(shelf.y > 0.8, "konsol alçak")


func test_oje_needs_all_three_colours() -> void:
	await open_house(ROOMS)
	var mission: Node = story.give(&"oje")
	await wait(0.3)
	equal(mission._puddles.size(), 0, "şişeler kendiliğinden devrildi")
	for i in 3:
		var bottle: Item = mission._bottles[i]
		var from := bottle.global_position + Vector3(0.0, 0.0, 0.30 if i != 2 else -0.30)
		await stand(from, bottle.center())
		await swat(bottle.center())
		check(await until(func() -> bool: return mission._puddles.has(i), 3.0), "%d. şişe dökülmedi" % (i + 1))
		var spill: Vector3 = mission._puddles[i]
		for lap in 3:
			if mission._prints[i] >= mission.EACH:
				break
			cat.place(spill + Vector3.UP * 0.01)
			await wait(0.15)
			for goal_: Vector3 in [Vector3(8.6, 0.0, -3.9), Vector3(7.4, 0.0, -3.75)]:
				await walk_to(goal_, 3.0)
				if mission.is_done if is_instance_valid(mission) else true:
					break
			if not is_instance_valid(mission):
				break
		if not is_instance_valid(mission):
			break
	check(ended(&"oje"), "izler: %s" % [mission._prints if is_instance_valid(mission) else []])


func test_balonpatlat_pops_bubbles() -> void:
	await open_house(ROOMS)
	var mission: Node = story.give(&"balonpatlat")
	var whale := house.fixture(&"banyo", "BalonMakinesi")
	var ahead := whale.global_position + whale.global_basis.z * 0.42
	await stand(ahead * Vector3(1, 0, 1), whale.to_global(Vector3(0.0, 0.09, 0.08)))
	await swat(whale.to_global(Vector3(0.0, 0.09, 0.08)))
	check(await until(func() -> bool: return mission.playing, 4.0), "pati makineyi çalıştırmadı")
	cat.place(whale.global_position + whale.global_basis.z * 1.3 + Vector3.UP * 0.02)
	mission.left = 14.0
	for i in 900:
		if ended(&"balonpatlat") or not mission.playing:
			break
		var close: Array = mission._bubbles.filter(func(one: RefCounted) -> bool: return one.sheet.global_position.distance_to(cat.eye_position()) < 0.78)
		if close.is_empty():
			var far: Array = mission._bubbles.filter(func(one: RefCounted) -> bool: return one.sheet.global_position.y < 0.8)
			if far.size() > 0:
				var at: Vector3 = far[0].sheet.global_position
				cat.place(Vector3(clampf(at.x - 0.4, 6.8, 10.4), 0.02, clampf(at.z, -3.9, -3.0)))
			await wait(0.05)
			continue
		aim(close[0].sheet.global_position)
		await tap("paw", 0.02)
		await wait(0.17)
	check(await until(func() -> bool: return ended(&"balonpatlat"), 2.0), "puan: %s" % (mission.points if is_instance_valid(mission) else -1))


func test_saklambac_finds_findik_five_times() -> void:
	await open_house([&"mutfak", &"banyo", &"yatak"])
	var mission: Node = story.give(&"saklambac")
	await wait(0.2)
	equal(mission._doors.size(), 6, "saklanabileceği açık odalar: %s" % [mission._doors.keys()])
	cat.place(mission.START + Vector3(-0.9, 0.02, 0.0), Vector3.RIGHT)
	await wait(1.4)
	equal(house.mouse_doors[&"banyo"].state, MouseDoor.State.OUT, "oyun başlamadan Fındık kapısının önünde değil")
	check(await walk_to(mission.START, 4.0), "yıldıza varılamadı")
	check(await until(func() -> bool: return mission.playing, 5.0), "saklambaç başlamadı")
	check(mission.has_paws(), "oyun sırasında atılan pati konuşma açar")
	await wait(0.6)
	for door: MouseDoor in mission._doors.values():
		check(door.state == MouseDoor.State.HOME, "saklanınca kapı açık kaldı")
	var wrong: StringName = mission._doors.keys().filter(func(room: StringName) -> bool: return room != mission._hidden)[0]
	for turn in 5:
		var hidden: StringName = mission._hidden
		if turn == 0:
			await _knock(wrong)
			equal(mission.count, 0, "yanlış kapı sayıldı")
			equal(mission.where().size(), 5, "bakılan kapı yeniden gösteriliyor")
		await _knock(hidden)
		check(mission._party > 0.0 or ended(&"saklambac"), "%s kapısında bulunamadı" % hidden)
		equal(main.hud.notice_text(), "", "bulununca yazı silinmedi")
		check(await counted(&"saklambac", turn + 1), "%d. buluş sayılmadı" % (turn + 1))
		check(ended(&"saklambac") or mission._hidden != hidden, "aynı kapıya yeniden saklandı")
	check(ended(&"saklambac"), "beş kere bulundu ama oyun bitmedi")
	check(not main.findik_menu.visible, "oyun sırasında konuşma ekranı açıldı")
	between(1000.0 - Save.records.get("saklambac", 0.0), 3.0, 60.0, "kaydedilen süre")
	for door: MouseDoor in house.mouse_doors.values():
		check(not door.is_directed(), "kapı saklambaçtan çıkmadı")


## Kapının önüne geçip pati atar.
func _knock(room: StringName) -> void:
	var door := house.mouse_doors[room] as MouseDoor
	await stand(door.to_global(Vector3(0.0, 0.0, 0.55)), door.to_global(Vector3(0.0, 0.10, 0.06)))
	await wait(0.4)
	check(main.hud.notice_text() != "", "%s kapısının önünde sıcaklık yazmıyor" % room)
	await swat(door.to_global(Vector3(0.0, 0.10, 0.06)))


## Saklambaç sürerken yatak odasındaki defile beklemede kalır; oyun bitince başlar.
func test_saklambac_keeps_the_show_waiting() -> void:
	await open_house([&"mutfak", &"banyo", &"yatak"])
	var show: Node = story.give(&"defile")
	# Hiç başlanmamış görev, yenisi gelince kapanır; yarım kalan açık durur.
	show.add()
	var mission: Node = story.give(&"saklambac")
	check(is_instance_valid(show) and story.active.size() == 2, "yarım kalan defile kapandı")
	await wait(0.2)
	cat.place(mission.START + Vector3.UP * 0.02)
	check(await until(func() -> bool: return mission.playing, 5.0), "saklambaç başlamadı")
	mission._hidden = &"salon"
	var door := house.mouse_doors[&"yatak"] as MouseDoor
	await stand(door.to_global(Vector3(0.0, 0.0, 0.9)), door.to_global(Vector3(0.0, 0.1, 0.1)))
	await wait(2.5)
	check(not door.findik.visible and not show.has_paws(), "saklambaç sürerken defile başladı")
	story.put_away(mission)
	check(await until(func() -> bool: return door.findik.visible, 5.0), "saklambaç bitti ama defile başlamadı")


## Yazı yola göre değişir: aynı odada yanıyor, evin öbür ucunda buz gibi.
func test_saklambac_warms_up_along_the_way() -> void:
	await open_house([&"mutfak", &"banyo"])
	var mission: Node = story.give(&"saklambac")
	await wait(0.2)
	cat.place(mission.START + Vector3.UP * 0.02)
	check(await until(func() -> bool: return mission.playing, 5.0), "saklambaç başlamadı")
	mission._hidden = &"salon"
	# Banyodan salona giden yolun üstünde, kapıya kalan uzunluğa göre dört yer.
	var path := house.path_between(cat.global_position, house.mouse_doors[&"salon"].to_global(Vector3(0.0, 0.0, 0.3)))
	path.reverse()
	var seen: Array = []
	for left: float in [9.2, 7.0, 3.8, 1.2]:
		cat.place(_along(path, left) + Vector3.UP * 0.02)
		await wait(0.15)
		seen.append(mission._heat)
	equal(seen, [3, 2, 1, 0], "yaklaştıkça değişen sıcaklık")
	equal(main.hud.notice_text(), main.tr("SEEK_HOT"), "ekrandaki yazı")


## Yolun başından bu kadar uzaktaki nokta (metre).
func _along(path: PackedVector3Array, far: float) -> Vector3:
	for i in range(1, path.size()):
		var step := path[i - 1].distance_to(path[i])
		if far <= step:
			return path[i - 1].lerp(path[i], far / step)
		far -= step
	check(false, "yol kısa kaldı: %.1f m" % far)
	return path[-1]
