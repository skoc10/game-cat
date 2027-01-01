extends HouseCase
## Tuşlara rastgele basan ama eşyalara meraklı bir oyuncu: birkaç saniyede bir rastgele bir eşyaya yönelir,
## arada başka odaya geçer. Olmadık anda görevler ekranını ya da Fındık'ı açar, orada da rastgele düğmelere basar.
## Görevler gelir, Nine dolaşır, kovalar, yakalar. Kedi ve eşyalar evden çıkmamalı, hiçbir hata olmamalı.
## Daha uzun denemek için: RASTGELE_SANIYE=300 RASTGELE_TOHUM=4 godot ... -- test_random

const HOLDABLE: Array[StringName] = [&"move_forward", &"move_back", &"move_left", &"move_right", &"run", &"sneak", &"jump", &"paw", &"bite"]
## Kedi pencere denizliğine de çıkabilir; cam, duvar çizgisinin 17 cm dışındadır.
const SILL := 0.17
## Kedi bu kadar sonra başka bir odada belirir (saniye).
const MOVE_EVERY := 10.0


func test_random_play_in_the_whole_house() -> void:
	await _play(1)


func test_random_play_with_another_seed() -> void:
	await _play(7)


func _play(number: int) -> void:
	var seconds := float(OS.get_environment("RASTGELE_SANIYE")) if OS.has_environment("RASTGELE_SANIYE") else 60.0
	var rng := RandomNumberGenerator.new()
	rng.seed = int(OS.get_environment("RASTGELE_TOHUM")) if OS.has_environment("RASTGELE_TOHUM") else number
	# Kırıkların saçılması da aynı tohumdan gelsin; hata bulunan koşu birebir tekrarlanabilsin.
	seed(rng.seed)
	Save.wipe()
	Save.opening_seen = true
	Save.chapter = 3
	for i in 3:
		Save.done.append_array(Story.CHAPTERS[i].missions)
		Save.done.append(Story.CHAPTERS[i].key)
	open_menu()
	await wait(0.1)
	main.play()
	var highest := 0.0
	var fastest := 0.0
	var fastest_name := ""
	var walked := 0.0
	var last := cat.global_position
	var count := {"try": 0, "touch": 0, "break": 0, "angry": 0, "caught": 0, "menu": 0}
	var watched := {}
	var goal: Variant = null
	var tapped := &""
	cat.paws.swatted.connect(func(_body: RigidBody3D) -> void: count.touch += 1)
	cat.paws.pushed.connect(func() -> void: count.touch += 1)
	cat.mouth.grabbed.connect(func(_item: Item) -> void: count.touch += 1)
	nine.state_changed.connect(func(state: StringName) -> void: count.angry += int(state == Nine.ANGRY))
	nine.caught.connect(func(_who: Cat) -> void: count.caught += 1)
	for screen: CanvasLayer in [main.findik_menu, main.missions, main.findik_closet]:
		screen.visibility_changed.connect(func() -> void: count.menu += int(screen.visible))
	var rooms: Array[StringName] = [&"kedi", &"salon", &"mutfak", &"hol", &"banyo", &"yatak"]

	for step in roundi(seconds * 10.0):
		if step % roundi(MOVE_EVERY * 10.0) == 0 and cat.holder == null and not house.is_cat_locked_in():
			var room: StringName = rooms[step / roundi(MOVE_EVERY * 10.0) % rooms.size()]
			var spots: Array = house.rooms[room].get_node("Spots").get_children()
			var spot: Spot = spots[rng.randi() % spots.size()]
			cat.place(house.closest_floor(spot.global_position + spot.facing() * 0.4) + Vector3.UP * 0.05)
			last = cat.global_position
			goal = null
		for action in HOLDABLE:
			var chance := 0.75 if action == &"move_forward" else 0.25
			if rng.randf() < 0.25:
				send(action, rng.randf() < chance)
		# Yetişebildiği bir şey görünce onunla oynar: çoğunlukla pati atar, bazen ağzına alır.
		if tapped:
			send(tapped, false)
			tapped = &""
		elif (cat.reach.target() or house.is_cat_locked_in()) and rng.randf() < 0.6:
			tapped = &"jump" if house.hamper.locked else &"paw" if rng.randf() < 0.7 else &"bite"
			count["try"] += int(tapped != &"jump")
			send(tapped, true)
		if step % 30 == 0 or not is_instance_valid(goal):
			var near := house.items().filter(func(item: Item) -> bool: return item.global_position.distance_to(cat.global_position) < 3.0)
			goal = near[rng.randi() % near.size()] if near else null
		if is_instance_valid(goal):
			var way: Vector3 = goal.center() - cat.eye_position()
			var yaw := rad_to_deg(angle_difference(cat.head.rotation.y, atan2(-way.x, -way.z)))
			var pitch := rad_to_deg(atan2(way.y, Vector2(way.x, way.z).length())) - cat.camera.rotation_degrees.x
			cat.turn(Vector2(yaw, pitch) * 0.5 + Vector2(rng.randf_range(-25, 25), rng.randf_range(-15, 15)))
		if cat.paws.reaching:
			cat.paws.move_hand(Vector2(rng.randf_range(-0.05, 0.05), rng.randf_range(-0.06, 0.03)))
		if rng.randf() < 0.002:
			main.tidy()
		var called: StringName = [&"missions", &"findik"][rng.randi() % 2] if rng.randf() < 0.012 else &""
		if called:
			send(called, true)
		for tick in 12:
			await tree.physics_frame
		if called:
			send(called, false)
		if main.closet.visible:
			main.closet._finish()
		_press_something(rng, 0.1)
		walked += minf(cat.global_position.distance_to(last), 1.0)
		last = cat.global_position
		highest = maxf(highest, cat.global_position.y)
		if not _is_inside(cat.global_position, SILL) or not cat.global_position.is_finite():
			check(false, "%.1f. saniyede kedi evden çıktı: %s" % [step / 10.0, cat.global_position])
			return
		for item in house.items():
			if not watched.has(item):
				watched[item] = true
				item.broken.connect(func(_item: Item) -> void: count["break"] += 1)
			if not _is_inside(item.global_position, SILL + 0.20):
				check(false, "%.1f. saniyede %s evden çıktı: %s" % [step / 10.0, item.name, item.global_position])
				return
			if item.linear_velocity.length() > fastest:
				fastest = item.linear_velocity.length()
				fastest_name = "%s (%.1f. saniyede %s; kedi %s, Nine %s, %s)" % [item.name, step / 10.0, item.global_position, cat.global_position, nine.global_position, nine.state]
	_press_something(rng, 1.0)
	print("         rastgele oyun: %.0f sn, %.0f m yol, %d denemede %d dokunuş, %d kez menü, %d eşya kırıldı, %d kez kızdırdı, %d kez yakalandı, en yüksek %.2f m, en hızlı eşya %s %.1f m/sn" % [
			seconds, walked, count["try"], count.touch, count.menu, count["break"], count.angry, count.caught, highest, fastest_name, fastest])
	check(walked > seconds * 0.3, "kedi neredeyse hiç yürümedi: %.1f m" % walked)
	# Yakınına kaç eşya düştüğü şanstır; uzandığına dokunabilmesi değildir.
	check(count.touch > count["try"] * 0.15, "kedi uzandığı eşyalara dokunamıyor: %d denemede %d kez" % [count["try"], count.touch])
	check(fastest < 16.0, "bir eşya fırladı: %s %.1f m/sn" % [fastest_name, fastest])


## Açık menüde rastgele bir düğmeye basar ya da menüyü kapatır.
func _press_something(rng: RandomNumberGenerator, closing: float) -> void:
	for screen: CanvasLayer in [main.findik_menu, main.missions, main.findik_closet]:
		if not screen.visible:
			continue
		var buttons := screen.find_children("*", "Button", true, false).filter(func(one: Button) -> bool: return one.is_visible_in_tree() and not one.disabled)
		if buttons.is_empty() or rng.randf() < closing:
			screen.call(&"close" if screen.has_method(&"close") else &"_finish")
		else:
			(buttons[rng.randi() % buttons.size()] as Button).pressed.emit()


func _is_inside(at: Vector3, margin: float) -> bool:
	return Plan.is_inside(at, margin) and at.y > -0.05 - margin * 0.5 and at.y < Plan.HEIGHT + 0.05
