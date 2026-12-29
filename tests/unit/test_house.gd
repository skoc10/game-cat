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


## Ev arkadaşının tam durduğu yere eşya konursa ayağıyla döşemenin arasında sıkışır.
func test_tidying_waits_until_the_housemate_steps_aside() -> void:
	var house := _house()
	house.housemate = Node3D.new()
	world.add_child(house.housemate)
	await wait(0.1)
	var path := "yatak/Sapkalar/Sapka3"
	var home := house.home_of(path).origin
	house.housemate.global_position = Vector3(home.x + 0.1, 0.0, home.z)
	house.item(path).shove(Vector3(-1.6, 1.2, 0.0), house.item(path).center())
	await wait(0.8)
	check(not house.is_home(path), "şapka yerinden oynamadı, test bir şey denemiyor")
	house.reset()
	house.rescue()
	await wait(0.1)
	check(not house.is_home(path), "şapka ev arkadaşının ayağının altına kondu")
	house.housemate.global_position.x += 1.0
	house.rescue()
	await wait(0.1)
	check(house.is_home(path), "ev arkadaşı çekildi ama şapka yerine dönmedi")


## Durakların dibine eşya konmamış; ev arkadaşı her geldiğinde onu tekmelemesin.
func test_nothing_lies_where_the_housemate_stands() -> void:
	var house := _house()
	await wait(0.1)
	var feet := CylinderShape3D.new()
	feet.radius = 0.19
	feet.height = 0.30
	for room: StringName in house.rooms:
		for spot: Spot in house.rooms[room].get_node("Spots").get_children():
			if spot.seat_height > 0.0:
				continue
			var ask := PhysicsShapeQueryParameters3D.new()
			ask.shape = feet
			ask.transform.origin = spot.global_position + Vector3.UP * 0.18
			ask.collision_mask = Layers.ITEM
			for hit in house.get_world_3d().direct_space_state.intersect_shape(ask, 4):
				check(false, "%s odasında %s durağının dibinde %s var" % [room, spot.name, hit.collider.name])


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
	var start := Vector3(4.625, 0.0, 1.5)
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
		for id: StringName in one.missions + one.minis + [one.key]:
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
		"yemek masası": [Vector3(-0.90, 0, 0.05), Vector3(-1.50, 0.75, -0.85), 0.5],
		"konsol": [Vector3(-3.02, 0, 2.02), Vector3(-3.70, 0.82, 2.02), 0.5],
		"kanepe": [Vector3(1.05, 0, 0.85), Vector3(0.65, 0.42, 1.25), 0.3],
		"sehpa": [Vector3(1.27, 0, 0.61), Vector3(1.60, 0.42, 1.46), 0.2],
		"mutfak masası": [Vector3(0.0, 0, -4.30), Vector3(0.0, 0.75, -5.45), 0.5],
		"yatak": [Vector3(7.12, 0, 1.15), Vector3(7.95, 0.55, 1.15), 0.3],
	}
	for name: String in hops:
		var hop: Array = hops[name]
		check(await _jump_between(house, cat, hop[0], hop[1], hop[2]), "kedi çıkamadı: %s (%s)" % [name, cat.global_position])


## Holün karşısında, iki açık kapıdan görünen odanın ışığı da yanar.
func test_a_room_seen_across_the_hall_is_lit() -> void:
	var house := _house()
	var salon := 1 << House.NAMES.find(&"salon")
	var bedroom := 1 << House.NAMES.find(&"yatak")
	var by_the_door := Vector3(6.5, 0.27, 1.3)
	house.light_for(by_the_door)
	check(not house.daylight._seen & salon, "kapı kapalıyken salonun ışığı yanıyor")
	house.open_room(&"yatak", true)
	house.light_for(by_the_door)
	check(house.daylight._seen & salon, "yatak odasının kapısından bakınca salon karanlık")
	house.light_for(Vector3(6.2, 0.27, -1.8))
	check(not house.daylight._seen & salon, "salon görünmediği hâlde ışığı yanıyor")
	house.light_for(Vector3(2.0, 0.27, -0.2))
	check(house.daylight._seen & bedroom, "salondan bakınca yatak odası karanlık")
