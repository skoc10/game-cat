extends HouseCase
## Evin içinde tırmanma: perde, kedi ağacı, duvar; Nine'nin süpürgesi.

## Holün önü boş duvarı.
const WALL := Vector3(5.68, 0.0, -2.0)


## Kediyi yere koyar, duvara doğru koşar gibi zıplatır; tutunana kadar bekler. Tuş basılı kalır.
func _grip(at: Vector3, look: Vector3) -> bool:
	await stand(at, look)
	send("move_forward", true)
	send("jump", true)
	var held := await until(func() -> bool: return cat.climb.on, 1.0)
	send("move_forward", false)
	return held


func _drop() -> void:
	send("move_forward", false)
	send("jump", false)


func test_curtains_are_soft_but_hold_the_claws() -> void:
	await open_house()
	var curtain: Node3D = house.rooms[&"salon"].find_children("Curtain*", "", true, false)[0]
	var panel: Vector3 = curtain.global_transform * Vector3(0.70, 0.0, 0.0)
	var before := Vector3(panel.x, 0.0, panel.z - 0.24)
	# Yürüyen kedi perdenin arkasına geçer.
	await stand(before, Vector3(panel.x, 0.25, panel.z + 1.0))
	send("move_forward", true)
	await wait(0.4)
	send("move_forward", false)
	check(cat.global_position.z > panel.z - 0.04, "perde yürüyen kediyi durdurdu: %.2f, perde %.2f" % [cat.global_position.z, panel.z])
	check(await _grip(before, Vector3(panel.x, 0.3, panel.z + 1.0)), "perdeye tutunamadı")
	check(cat.climb.surface != null and cat.climb.surface.has_meta(&"cloth"), "perdeye değil şuna tutundu: %s" % cat.climb.surface)
	send("move_forward", true)
	await wait(1.4)
	check(cat.climb.on and cat.global_position.y > 1.9, "perdeden yukarı çıkamadı: %s" % cat.global_position)
	_drop()


## Direğe zıplar, sepetin önünden dolanıp tepeye çıkar.
func test_the_cat_tree_is_climbed_to_the_top() -> void:
	await open_house()
	var foot := house.fixture(&"kedi", "KediAgaci").global_position
	var post := foot + Vector3(0.27, 0.0, -0.10)
	await stand(foot + Vector3(0.32, 0.0, 0.47), post + Vector3.UP * 0.3)
	for turn in 3:
		aim(Vector3(post.x, cat.global_position.y + 0.3, post.z))
		send("jump", true)
		send("move_forward", true)
		await wait(0.3)
		await until(func() -> bool: return cat.is_on_floor(), 4.0)
		_drop()
		await wait(0.3)
		if cat.global_position.y > 1.6:
			break
	between(cat.global_position.y, 1.6, 1.8, "ağacın tepesi")


func test_the_broom_knocks_the_cat_off_the_wall() -> void:
	await open_house()
	check(await _grip(WALL + Vector3(-0.4, 0.0, 0.0), WALL + Vector3.UP * 0.3), "duvara tutunamadı")
	send("move_forward", true)
	await wait(0.4)
	send("move_forward", false)
	check(cat.global_position.y > 0.9, "duvarda yükselmedi: %s" % cat.global_position)
	nine.release(self)
	nine.global_position = WALL + Vector3(-1.1, 0.0, 0.0)
	nine._start_chase()
	check(await until(func() -> bool: return not cat.climb.on, 9.0), "Nine kediyi duvardan indiremedi")
	_drop()


## Duvardayken pati atar; hangi tuşun ne yaptığı yazar, ipucu tırmanınca kapanır.
func test_swatting_while_climbing() -> void:
	await open_house()
	check(main.hud._labels.has(&"HINT_CLIMB"), "tırmanma ipucu yok")
	check(await _grip(WALL + Vector3(-0.4, 0.0, 0.0), WALL + Vector3.UP * 0.3), "duvara tutunamadı")
	check(main.hud._labels.has(&"HINT_CLIMB"), "tırmanma ipucu daha yükselmeden kapandı")
	check(await until(func() -> bool: return main.hud._prompt == "CLIMB_LESSON", 0.5), "duvarda tuşlar yazmıyor: %s" % main.hud._prompt)
	send("move_forward", true)
	check(await until(func() -> bool: return not main.hud._labels.has(&"HINT_CLIMB"), 2.0), "öğrenilen tırmanma ipucu kapanmadı")
	send("move_forward", false)
	var hits := [0]
	cat.paws.struck.connect(func(_body: CollisionObject3D, _at: Vector3, _normal: Vector3) -> void: hits[0] += 1)
	await wait(0.4)
	await tap("paw", 0.05)
	await wait(0.4)
	check(hits[0] > 0, "duvardayken pati duvara değmedi")
	check(cat.climb.on, "pati atınca duvardan düştü")
	_drop()


## Büyük dolapların önünden tırmanınca tepesine çıkılır.
func test_tall_furniture_is_climbed_to_the_top() -> void:
	await open_house([&"mutfak", &"banyo", &"yatak"])
	for one: Array in [[&"yatak", "Gardirop"], [&"mutfak", "Buzdolabi"]]:
		var piece := house.fixture(one[0], one[1])
		var front := piece.global_basis.z.normalized()
		var box: AABB = piece.box
		var top := piece.global_position.y + box.end.y
		var at := piece.global_position + piece.global_basis * Vector3(box.get_center().x, 0.0, box.end.z) + front * 0.22
		var look := Vector3(at.x, 0.3, at.z) - front
		await stand(Vector3(at.x, 0.0, at.z), look)
		var highest := 0.0
		for turn in 4:
			aim(Vector3(at.x, cat.global_position.y + 0.3, at.z) - front)
			send("jump", true)
			send("move_forward", true)
			for i in 420:
				await tree.physics_frame
				if i > 40 and cat.is_on_floor():
					break
			_drop()
			await wait(0.3)
			highest = maxf(highest, cat.global_position.y)
			if highest > top - 0.06:
				break
		check(highest > top - 0.06, "%s: tepesi %.2f, çıkılan %.2f, şimdi %s" % [one[1], top, highest, cat.global_position])
