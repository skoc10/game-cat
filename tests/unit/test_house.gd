extends TestCase
## Ev: eşyalar yerinde duruyor mu, toplanınca geri geliyor mu, Nine ve kedi her yere ulaşabiliyor mu?


func _house() -> House:
	var house: House = (load("res://game/world/house.tscn") as PackedScene).instantiate()
	world.add_child(house)
	return house


func test_nothing_falls_or_moves_by_itself() -> void:
	var house := _house()
	var starts := {}
	for path: String in house._blueprints:
		starts[path] = house.item(path).global_transform
	check(starts.size() > 350, "evde yalnızca %d eşya var" % starts.size())
	await wait(3.0)
	for path: String in starts:
		var item := house.item(path)
		if item == null:
			check(false, "%s kendiliğinden kırıldı" % path)
			continue
		var moved: float = item.global_position.distance_to(starts[path].origin)
		var tilt := rad_to_deg(item.global_basis.y.angle_to(starts[path].basis.y))
		check(moved < 0.03 and tilt < 6.0, "%s kendiliğinden oynadı: %.0f mm, %.0f derece" % [path, moved * 1000, tilt])
		check(item.sleeping or item.freeze, "%s üç saniye sonra hâlâ kımıldıyor" % path)


func test_reset_brings_everything_back() -> void:
	var house := _house()
	var count := house.items().size()
	await wait(0.1)
	for item in house.items(&"salon") + house.items(&"mutfak"):
		item.unhook()
		item.shove(Vector3(randf_range(-2, 2), 2.5, randf_range(-2, 2)), item.center())
	await wait(2.0)
	check(Debris.count() > 0, "ortalık dağıldı ama hiçbir şey kırılmadı")
	house.reset()
	await wait(0.1)
	equal(house.items().size(), count, "toplandıktan sonraki eşya sayısı")
	equal(Debris.count(), 0, "toplandıktan sonra kalan kırık parça")
	for path: String in house._blueprints:
		check(house.is_home(path), "%s toplandıktan sonra yerinde değil" % path)


## Kedi başka odadayken dağınık oda kendiliğinden toplanır.
func test_unseen_mess_is_tidied() -> void:
	var house := _house()
	var cat: Cat = (load(CAT) as PackedScene).instantiate()
	cat.position = Vector3(7.0, 0.02, 0.5)
	world.add_child(cat)
	await wait(0.2)
	var path := house.paths_in("salon/Vazolar")[0]
	house.item(path)._shatter(Vector3.ZERO, Vector3.UP)
	await wait(0.1)
	check(house.item(path) == null, "vazo kırılmadı, test bir şey denemiyor")
	for i in 30:
		house.tidy_unseen(cat)
		await wait(0.02)
	check(house.item(path) != null, "kedi uzaktayken kırılan vazo yerine gelmedi")


## Nine'nin her durağına holden yürüyerek gidilir.
func test_nine_can_walk_to_every_spot() -> void:
	var house := _house()
	await wait(0.1)
	var start := Vector3(4.0, 0.0, 1.5)
	var count := 0
	for room: StringName in house.rooms:
		for spot: Spot in house.rooms[room].get_node("Spots").get_children():
			count += 1
			var goal := house.closest_floor(spot.global_position + (spot.facing() * 0.35 if spot.seat_height > 0.0 else Vector3.ZERO))
			for way: Array in [[start, goal], [goal, start]]:
				var path := house.path_between(way[0], way[1])
				var miss := Vector2(path[-1].x - way[1].x, path[-1].z - way[1].z).length() if path else INF
				check(miss < 0.12, "%s/%s yolu kapalı: %.2f m kalıyor (%s)" % [room, spot.name, miss, "gidiş" if way[0] == start else "dönüş"])
	check(count >= 24, "yalnızca %d durak var" % count)


func test_every_room_has_what_the_story_needs() -> void:
	var house := _house()
	for one: Dictionary in Story.CHAPTERS:
		check(house.rooms[one.room].has_node("Marks/Lokma"), "%s odasında fanusun yeri yok" % one.room)
		for id: StringName in one.missions + [one.key, one.mini]:
			if id != &"":
				check(ResourceLoader.exists(Story.FOLDER % [one.room, id]), "%s görevinin betiği yok" % id)
	var buttons := 0
	for room: StringName in house.rooms:
		if house.rooms[room].has_node("Buttons"):
			buttons += house.rooms[room].get_node("Buttons").get_child_count()
	equal(buttons, House.button_total(), "evdeki parlak düğme sayısı")
	var dearest: Dictionary = Closet.prizes()[-1]
	check(dearest.price <= House.button_total(), "en pahalı kıyafet için %d düğme gerek ama evde %d var" % [dearest.price, House.button_total()])


## Kediyi bir noktadan ötekine zıplatır; hedefin üstüne varıyor mu?
func _jump_between(house: House, cat: Cat, from: Vector3, to: Vector3, hold: float) -> bool:
	house.reset()
	cat.place(from + Vector3.UP * 0.02)
	await wait(0.2)
	var way := to - from
	cat.head.rotation.y = atan2(-way.x, -way.z)
	send("move_forward", true)
	await wait(0.05)
	send("jump", true)
	var flat := Vector2(way.x, way.z).length()
	for i in 150:
		if i == roundi(hold * 120):
			send("jump", false)
		if Vector2(cat.global_position.x - from.x, cat.global_position.z - from.z).length() > flat:
			send("move_forward", false)
		await tree.physics_frame
	send("move_forward", false)
	send("jump", false)
	await wait(0.2)
	return cat.global_position.y > to.y - 0.06


func test_cat_can_climb_the_furniture() -> void:
	var house := _house()
	var cat: Cat = (load(CAT) as PackedScene).instantiate()
	world.add_child(cat)
	var hops := {
		"yemek masası": [Vector3(-1.10, 0, 0.35), Vector3(-1.70, 0.75, -0.55), 0.5],
		"konsol": [Vector3(-2.00, 0, 1.20), Vector3(-2.68, 0.82, 1.20), 0.5],
		"kanepe": [Vector3(0.70, 0, 0.30), Vector3(0.30, 0.42, 0.70), 0.3],
		"sehpa": [Vector3(0.95, 0, 0.10), Vector3(1.28, 0.42, 0.95), 0.2],
		"mutfak masası": [Vector3(0.0, 0, -3.15), Vector3(0.0, 0.75, -4.3), 0.5],
		"yatak": [Vector3(5.9, 0, 0.9), Vector3(6.75, 0.55, 0.9), 0.3],
	}
	for name: String in hops:
		var hop: Array = hops[name]
		check(await _jump_between(house, cat, hop[0], hop[1], hop[2]), "kedi çıkamadı: %s (%s)" % [name, cat.global_position])
