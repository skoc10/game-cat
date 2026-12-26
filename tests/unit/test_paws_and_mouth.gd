extends TestCase
## Patiler ve ağız: vurma, yavaşça itme, tutma, bırakma, fırlatma.

const TABLE := 0.75


## Kedi masanın üstünde durur, önünde bir eşya vardır. Masanın kenarı kediden 75 santim ileridedir.
func _cat_at_table(item: String, distance := 0.36) -> Array:
	floor_plane()
	block(Vector3(1.4, 0.04, 1.2), Vector3(0, TABLE, -0.15))
	var cat: Cat = (load(CAT) as PackedScene).instantiate()
	cat.position = Vector3(0, TABLE + 0.02, 0)
	world.add_child(cat)
	var thing: Item = prop(item, Vector3(0, TABLE, -distance))
	await wait(0.25)
	_look_at(cat, thing.center())
	await wait(0.05)
	return [cat, thing]


func _look_at(cat: Cat, at: Vector3) -> void:
	var way := at - cat.camera.global_position
	cat.head.rotation.y = atan2(-way.x, -way.z)
	cat.camera.rotation.x = atan2(way.y, Vector2(way.x, way.z).length())


func test_tap_swats_a_glass_off_the_table_and_it_breaks() -> void:
	var made := await _cat_at_table("bardak")
	var glass: Item = made[1]
	var broken := [false]
	glass.broken.connect(func(_item: Item) -> void: broken[0] = true)
	await tap("paw", 0.06)
	await wait(0.15)
	check(is_instance_valid(glass) and glass.linear_velocity.length() > 0.8, "vuruş bardağı uçurmadı")
	await wait(1.5)
	check(broken[0], "masadan uçan bardak kırılmadı")


func test_a_heavy_vase_moves_less_than_a_glass() -> void:
	var made := await _cat_at_table("vazo_uzun")
	var vase: Item = made[1]
	var fastest := 0.0
	send("paw", true)
	await wait(0.05)
	send("paw", false)
	for i in 30:
		await tree.physics_frame
		if is_instance_valid(vase):
			fastest = maxf(fastest, vase.linear_velocity.length())
	between(fastest, 0.5, 1.8, "ağır vazonun vuruştan sonraki hızı")


func test_swat_does_nothing_when_nothing_is_near() -> void:
	var cat := await cat_on_floor()
	await tap("paw", 0.05)
	await wait(0.4)
	check(not cat.paws.reaching and not cat.look_locked, "boşa vuruş kediyi kilitledi")


func test_paws_take_turns() -> void:
	var cat := await cat_on_floor()
	var first: int = cat.paws._side
	await tap("paw", 0.05)
	await wait(0.4)
	equal(cat.paws._side, -first, "ikinci vuruşun patisi")


## Patiyi her fizik karesinde biraz ilerletir.
func _push(cat: Cat, way: Vector2, seconds: float) -> void:
	for i in roundi(seconds * 120):
		cat.paws.move_hand(way / 120.0)
		await tree.physics_frame


func test_slow_push_slides_a_glass_without_toppling() -> void:
	for name: String in ["bardak", "kupa", "vazo_uzun", "sise"]:
		var made := await _cat_at_table(name, 0.30)
		var cat: Cat = made[0]
		var thing: Item = made[1]
		var start := thing.global_position
		send("paw", true)
		await wait(0.45)
		check(cat.paws.reaching and cat.look_locked, "basılı tutunca pati uzanmadı")
		await _push(cat, Vector2(0.0, -0.22), 0.7)
		var moved := thing.global_position - start
		check(-moved.z > 0.06, "%s ileri kaymadı: %s" % [name, moved])
		check(thing.global_basis.y.y > 0.97, "%s itilirken devrildi" % name)
		send("paw", false)
		await wait(0.1)
		check(not cat.look_locked and not cat.paws.reaching, "bırakınca kamera serbest kalmadı")
		for child in world.get_children():
			child.queue_free()
		await wait(0.02)


func test_glass_pushed_over_the_edge_falls_and_breaks() -> void:
	floor_plane()
	block(Vector3(1.4, 0.04, 0.84), Vector3(0, TABLE, 0.0))
	var cat: Cat = (load(CAT) as PackedScene).instantiate()
	cat.position = Vector3(0, TABLE + 0.02, 0)
	world.add_child(cat)
	var glass: Item = prop("bardak", Vector3(0, TABLE, -0.36))
	var broken := [false]
	glass.broken.connect(func(_item: Item) -> void: broken[0] = true)
	await wait(0.25)
	_look_at(cat, glass.center())
	await wait(0.05)
	send("paw", true)
	await wait(0.4)
	await _push(cat, Vector2(0.0, -0.25), 1.0)
	send("paw", false)
	await wait(0.8)
	check(broken[0], "kenardan itilen bardak düşüp kırılmadı")


func test_push_sideways() -> void:
	var made := await _cat_at_table("kupa", 0.32)
	var cat: Cat = made[0]
	var mug: Item = made[1]
	var start := mug.global_position
	send("paw", true)
	await wait(0.4)
	# Kupanın yanına dolan, sonra sola it.
	await _push(cat, Vector2(0.35, 0.10), 0.4)
	await _push(cat, Vector2(0.0, -0.35), 0.3)
	await _push(cat, Vector2(-0.40, 0.0), 0.7)
	send("paw", false)
	check(mug.global_position.x - start.x < -0.05, "kupa yana itilemedi: %s" % (mug.global_position - start))


func _holding(item: String, distance := 0.30) -> Array:
	var made := await _cat_at_table(item, distance)
	await tap("bite", 0.05)
	await wait(0.3)
	return made


func test_mouth_carries_every_light_item_without_losing_it() -> void:
	for name: String in ["bardak", "kupa", "tabak", "kase", "sise", "kitap", "kitap_kalin", "yumak", "top", "teneke", "cerceve", "elma"]:
		var made := await _holding(name)
		var cat: Cat = made[0]
		check(cat.mouth.item == made[1], "%s ağza alınamadı" % name)
		cat.turn(Vector2(150, 20))
		await wait(0.2)
		send("move_forward", true)
		send("run", true)
		await wait(1.2)
		check(cat.mouth.item == made[1], "%s koşarken ağızdan düştü" % name)
		if cat.mouth.item:
			var away: float = made[1].center().distance_to(cat.camera.global_position)
			between(away, 0.08, 0.36, "%s ağızdayken kameraya uzaklık" % name)
			check(_below_view_center(cat, made[1]), "%s görüşün ortasını kapatıyor" % name)
		send("move_forward", false)
		send("run", false)
		for child in world.get_children():
			child.queue_free()
		await wait(0.02)


func _below_view_center(cat: Cat, item: Item) -> bool:
	return cat.camera.to_local(item.center()).y < -0.03


func test_heavy_things_cannot_be_carried() -> void:
	var made := await _holding("vazo_uzun")
	check(made[0].mouth.item == null, "kedi ağır vazoyu ağzına aldı")


func test_short_press_drops_without_breaking() -> void:
	var made := await _holding("bardak")
	var cat: Cat = made[0]
	await tap("bite", 0.05)
	await wait(0.8)
	check(cat.mouth.item == null, "bardak bırakılmadı")
	check(is_instance_valid(made[1]), "ağızdan bırakılan bardak kırıldı")


func test_long_press_throws() -> void:
	var made := await _holding("top")
	var cat: Cat = made[0]
	var ball: Item = made[1]
	cat.turn(Vector2(0, 20))
	send("bite", true)
	await wait(0.8)
	send("bite", false)
	await wait(0.05)
	check(cat.mouth.item == null, "top fırlatılmadı")
	between(ball.linear_velocity.length(), 4.0, 6.5, "fırlatılan topun hızı")
	await wait(0.6)
	check(ball.global_position.z < -1.5, "top uzağa gitmedi: %s" % ball.global_position)


func test_a_stuck_item_is_dropped() -> void:
	var made := await _holding("bardak")
	var cat: Cat = made[0]
	cat.global_position = Vector3(0, 0.02, 2.0)
	block(Vector3(3, 2, 0.05), Vector3(0, 2, 1.2))
	await wait(0.6)
	check(cat.mouth.item == null, "duvarın arkasında kalan eşya hâlâ ağızda sayılıyor")


func test_breaking_the_held_item_frees_the_mouth() -> void:
	var made := await _holding("bardak")
	made[1].queue_free()
	await wait(0.05)
	check(made[0].mouth.item == null, "silinen eşya hâlâ ağızda")
	await tap("bite", 0.05)
	await wait(0.05)


func test_walking_into_items_pushes_them_away() -> void:
	var cat := await cat_on_floor()
	var ball: Item = prop("top", Vector3(0, 0, -0.5))
	send("move_forward", true)
	await wait(0.8)
	check(ball.global_position.z < -1.0, "kedi topu yuvarlamadı")
	check(cat.global_position.z < -1.0, "top kediyi durdurdu")


func test_cat_pushes_a_box_by_leaning_on_it() -> void:
	var cat := await cat_on_floor()
	var carton: Item = prop("kutu", Vector3(0, 0, -0.7))
	send("move_forward", true)
	await wait(1.5)
	between(-carton.global_position.z, 0.95, 2.6, "itilen kutunun yeri")
	check(cat.global_position.y < 0.05, "kedi kutuyu itmek yerine üstüne çıktı")


func test_cat_walks_over_a_cushion_without_hopping() -> void:
	var cat := await cat_on_floor()
	prop("minder", Vector3(0, 0, -0.6))
	send("move_forward", true)
	var highest := 0.0
	for i in 160:
		await tree.physics_frame
		highest = maxf(highest, cat.global_position.y)
	between(highest, 0.08, 0.145, "minderin üstünden geçerken çıkılan yükseklik")
	check(cat.global_position.z < -1.2, "kedi minderi aşamadı")
