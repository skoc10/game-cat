extends TestCase
## Tırmanma: duvara zıplayınca tutunur, tuşlarla gezer, tepede kendini çeker, yeniden zıplayınca sıçrar ya da atlar.


## Kedinin önüne bir duvar koyar, tutunana kadar zıplatır, bütün tuşları bırakır. Duvarın yüzü z = -0.6'dadır.
func _on_wall(height := 3.0, wide := 2.0) -> Cat:
	var cat := await cat_on_floor()
	block(Vector3(wide, height, 0.4), Vector3(0, height, -0.8))
	send("move_forward", true)
	await wait(0.35)
	send("jump", true)
	await wait(0.6)
	send("move_forward", false)
	send("jump", false)
	await wait(0.1)
	return cat


## Oyuncuların çoğu zıplama tuşuna dokunup bırakır; bir dokunuş duvara tutunmaya yetmeli.
func test_one_tap_grips_and_stays() -> void:
	var cat := await cat_on_floor()
	block(Vector3(2, 3, 0.4), Vector3(0, 3, -0.8))
	send("move_forward", true)
	await wait(0.35)
	await tap("jump", 0.06)
	await wait(0.5)
	check(cat.climb.on, "bir dokunuş duvara tutunmaya yetmedi")
	await wait(0.6)
	check(cat.global_position.y > 0.9, "ileri basılıyken çıkmadı: %.2f" % cat.global_position.y)
	send("move_forward", false)
	await wait(0.1)
	var from := cat.global_position
	await wait(1.5)
	check(cat.climb.on and cat.global_position.distance_to(from) < 0.01, "tuşlar bırakılınca yerinde durmadı: %s" % cat.global_position)


## Tuşlara ardı ardına dokunan oyuncu da sıçraya sıçraya çıkar.
func test_tapping_hops_up_the_wall() -> void:
	var cat := await _on_wall()
	for i in 3:
		var from := cat.global_position.y
		await tap("jump", 0.05)
		await wait(0.3)
		between(cat.global_position.y - from, 0.25, 0.45, "%d. sıçrayışın boyu" % (i + 1))
		check(cat.climb.on, "%d. sıçrayışta duvardan koptu" % (i + 1))


## Yalnız zıplama tuşu basılı kalınca da çıkar.
func test_holding_only_jump_climbs() -> void:
	var cat := await cat_on_floor()
	block(Vector3(2, 3, 0.4), Vector3(0, 3, -0.45))
	await wait(0.05)
	send("jump", true)
	await wait(2.0)
	check(cat.climb.on and cat.global_position.y > 1.9, "zıplama tuşu basılıyken çıkmadı: %s" % cat.global_position)
	send("jump", false)


func test_sneak_lets_go() -> void:
	var cat := await _on_wall()
	send("move_forward", true)
	await wait(0.3)
	await tap("sneak", 0.1)
	check(not cat.climb.on, "çömelme tuşu bıraktırmadı")
	await wait(1.0)
	check(cat.is_on_floor() and cat.global_position.y < 0.02, "bırakan kedi yere inmedi: %s" % cat.global_position)
	send("move_forward", false)


## Duvarın dibinde durup ona bakarken yalnız zıplama tuşuna dokunmak da yeter.
func test_a_tap_grips_while_standing_at_the_wall() -> void:
	var cat := await cat_on_floor()
	block(Vector3(2, 3, 0.4), Vector3(0, 3, -0.8))
	send("move_forward", true)
	await wait(0.6)
	send("move_forward", false)
	await wait(0.2)
	await tap("jump", 0.06)
	await wait(0.6)
	check(cat.climb.on, "duvara bakarken dokunuş yetmedi: %s" % cat.global_position)
	cat.climb.let_go()
	# Duvar biraz uzaktaysa yerinde zıplar, ona doğru süzülmez.
	cat.place(Vector3(0, 0.02, -0.25), Vector3.FORWARD)
	await wait(0.2)
	await tap("jump", 0.06)
	for i in 100:
		await tree.physics_frame
		if cat.climb.on:
			break
	check(not cat.climb.on, "uzaktaki duvara kendiliğinden yapıştı")


## Duvara yan duran, duvar boyunca koşan ya da bir yerden düşen kedi duvara yapışmaz.
func test_does_not_stick_by_accident() -> void:
	var cat := await cat_on_floor()
	block(Vector3(8, 3, 0.4), Vector3(0, 3, -0.33))
	await wait(0.05)
	for way: Array in [["duvara yan dururken", -PI / 2.0 + 0.6, false], ["duvar boyunca koşarken", -PI / 2.0, true], ["duvara hafif çapraz koşarken", -PI / 2.0 + 0.45, true]]:
		cat.head.rotation.y = way[1]
		if way[2]:
			send("move_forward", true)
			await wait(0.2)
		await tap("jump", 0.06)
		for i in 90:
			await tree.physics_frame
			if cat.climb.on:
				check(false, "%s duvara yapıştı" % way[0])
				break
		send("move_forward", false)
		await wait(0.3)
		cat.climb.let_go()
		cat.place(Vector3(0, 0.02, 0), Vector3.FORWARD)
		await wait(0.1)
	# Kutunun kenarından yürüyerek düşüyor, tam önünde duvar var.
	block(Vector3(0.6, 1.2, 0.5), Vector3(2.0, 1.2, 0.56))
	cat.place(Vector3(2.0, 1.22, 0.50), Vector3.FORWARD)
	send("move_forward", true)
	for i in 150:
		await tree.physics_frame
		if cat.climb.on:
			check(false, "düşen kedi kendiliğinden duvara tutundu")
			break
	send("move_forward", false)


func test_grips_when_the_jump_ends() -> void:
	var cat := await cat_on_floor()
	block(Vector3(2, 3, 0.4), Vector3(0, 3, -0.8))
	var grips := [0]
	cat.climb.gripped.connect(func() -> void: grips[0] += 1)
	send("move_forward", true)
	await wait(0.35)
	send("jump", true)
	var gripped_at := -1.0
	for i in 90:
		await tree.physics_frame
		if cat.climb.on and gripped_at < 0.0:
			gripped_at = cat.global_position.y
	check(cat.climb.on, "kedi duvara tutunmadı")
	equal(grips[0], 1, "tutunma sayısı")
	between(gripped_at, cat.leap_height - 0.12, cat.leap_height + 0.05, "tutunduğu yükseklik")
	send("move_forward", false)
	send("jump", false)
	await wait(0.2)
	var height := cat.global_position.y
	await wait(0.6)
	between(cat.global_position.y, height - 0.01, height + 0.01, "tuşlar bırakılınca durduğu yer")


func test_keys_move_the_cat_on_the_wall() -> void:
	var cat := await _on_wall()
	var from := cat.global_position
	for way: Array in [["move_forward", Vector3.UP], ["move_back", Vector3.DOWN], ["move_left", Vector3.LEFT], ["move_right", Vector3.RIGHT]]:
		from = cat.global_position
		send(way[0], true)
		await wait(0.4)
		send(way[0], false)
		await wait(0.05)
		var gone: Vector3 = cat.global_position - from
		check(gone.dot(way[1]) > 0.3 and (gone - way[1] * gone.dot(way[1])).length() < 0.05, "%s kediyi yanlış götürdü: %s" % [way[0], gone])
		check(cat.climb.on, "%s kediyi duvardan düşürdü" % way[0])
	between(absf(cat.global_position.z + 0.6), Cat.RADIUS, Cat.RADIUS + 0.03, "gövdenin duvara uzaklığı")
	from = cat.global_position
	send("run", true)
	send("move_forward", true)
	await wait(0.4)
	check(cat.global_position.y - from.y > 0.45, "koşma tuşuyla hızlanmadı")
	send("jump", false)


## Duvar boyunca bakarken ileri tuşu yana götürür.
func test_looking_along_the_wall_crawls_sideways() -> void:
	var cat := await _on_wall()
	cat.head.rotation.y = -PI / 2.0
	var from := cat.global_position
	send("move_forward", true)
	await wait(0.5)
	var gone := cat.global_position - from
	check(gone.x > 0.35 and absf(gone.y) < 0.04, "duvar boyunca gitmedi: %s" % gone)
	send("jump", false)


func test_pulls_itself_up_at_the_top() -> void:
	var cat := await _on_wall(2.0)
	send("move_forward", true)
	for i in 300:
		await tree.physics_frame
		if cat.is_on_floor() and cat.global_position.y > 1.9:
			break
	send("move_forward", false)
	send("jump", false)
	await wait(0.4)
	between(cat.global_position.y, 1.98, 2.02, "duvarın tepesinde durduğu yükseklik")


func test_stops_at_the_ceiling_and_at_the_sides() -> void:
	var cat := await _on_wall(3.0, 1.0)
	block(Vector3(4, 0.2, 4), Vector3(0, 2.4, 0))
	send("move_forward", true)
	await wait(1.8)
	check(cat.climb.on, "tavana değince düştü")
	between(cat.global_position.y, 1.8, 1.93, "tavanın altında durduğu yer")
	send("move_forward", false)
	send("move_right", true)
	await wait(1.5)
	send("move_right", false)
	check(cat.climb.on, "duvarın kenarında düştü")
	between(cat.global_position.x, 0.38, 0.52, "duvarın kenarında durduğu yer")
	send("jump", false)


func test_climbs_down_to_the_floor() -> void:
	var cat := await _on_wall()
	send("move_back", true)
	await wait(2.0)
	check(cat.is_on_floor() and not cat.climb.on, "aşağı inen kedi yere basmadı: %s" % cat.global_position)
	send("jump", false)


func test_leaps_away_when_looking_away() -> void:
	var cat := await _on_wall()
	cat.head.rotation.y = PI
	await wait(0.05)
	var from := cat.global_position
	await tap("jump", 0.05)
	await wait(0.25)
	check(cat.global_position.z - from.z > 0.7, "sırtı dönükken zıplayınca ileri atlamadı: %s" % (cat.global_position - from))
	check(cat.global_position.y > from.y + 0.15, "atlarken yükselmedi")


## Atlarken karşı duvara yeniden tutunabilir.
func test_leaps_from_wall_to_wall() -> void:
	var cat := await _on_wall()
	block(Vector3(2, 3, 0.4), Vector3(0, 3, 1.2))
	cat.head.rotation.y = PI
	await wait(0.05)
	send("move_forward", true)
	await tap("jump", 0.05)
	await wait(0.65)
	send("move_forward", false)
	check(cat.climb.on, "karşı duvara tutunamadı: %s" % cat.global_position)
	check(cat.climb.normal.z < -0.9, "tutunduğu duvarın yönü: %s" % cat.climb.normal)
	send("jump", false)


## İç köşede yandaki duvara geçer, patisi boşta kalmaz.
func test_goes_round_an_inner_corner() -> void:
	var cat := await _on_wall()
	block(Vector3(0.4, 3, 3), Vector3(0.7, 3, 0))
	send("move_right", true)
	await wait(1.2)
	send("move_right", false)
	check(cat.climb.on and cat.climb.normal.x < -0.9, "köşede yandaki duvara geçmedi: %s" % cat.climb.normal)
	send("jump", false)


func test_thin_edges_do_not_hold_the_cat() -> void:
	var cat := await cat_on_floor()
	# Karşısında yalnızca iki santim kalınlığında bir raf kenarı.
	block(Vector3(2, 0.02, 0.4), Vector3(0, 1.36, -0.8))
	send("move_forward", true)
	await wait(0.35)
	send("jump", true)
	await wait(0.02)
	for i in 100:
		await tree.physics_frame
		if cat.climb.on:
			check(false, "kedi ince rafın kenarına yapıştı")
			break
	send("jump", false)
	send("move_forward", false)


func test_paws_alternate_and_stay_on_the_wall() -> void:
	var cat := await _on_wall()
	var steps: Array[int] = []
	cat.climb.pawed.connect(func(side: int) -> void: steps.append(side))
	send("move_forward", true)
	await wait(1.0)
	send("move_forward", false)
	send("jump", false)
	check(steps.size() >= 6, "bir saniyelik tırmanışta pati adımı: %d" % steps.size())
	for i in range(1, steps.size()):
		check(steps[i] != steps[i - 1], "patiler sırayla basmıyor: %s" % [steps])
	for paw in cat.climb.paws:
		between(paw.z, -0.61, -0.55, "patinin duvara yeri")


func test_knocked_off_the_wall() -> void:
	var cat := await _on_wall()
	cat.knock_off(Vector3(0, 1.0, 2.0))
	await wait(0.4)
	check(not cat.climb.on, "süpürge kediyi duvardan düşürmedi")
	send("jump", false)
	await wait(1.0)
	check(cat.is_on_floor(), "düşen kedi yere inmedi")


## Yarıçapı verilen bir direk; tepesi tavana kadar.
func _post(radius: float, at: Vector3) -> void:
	var body := StaticBody3D.new()
	var shape := CollisionShape3D.new()
	shape.shape = CylinderShape3D.new()
	(shape.shape as CylinderShape3D).radius = radius
	(shape.shape as CylinderShape3D).height = 3.0
	body.add_child(shape)
	body.position = at + Vector3.UP * 1.5
	world.add_child(body)


## Kedi ağacının direği gibi ince şeylere de tutunur; tam ortasından gelmese de.
func test_climbs_a_thin_post() -> void:
	for radius: float in [0.03, 0.05, 0.09]:
		for shift: float in [0.0, 0.035]:
			var cat := await cat_on_floor()
			_post(radius, Vector3(shift, 0, -0.17 - radius))
			await wait(0.05)
			send("jump", true)
			await wait(0.7)
			check(cat.climb.on, "%.2f'lik direğe tutunamadı (%.3f kayık)" % [radius, shift])
			send("move_forward", true)
			var from := cat.global_position.y
			await wait(0.8)
			check(cat.climb.on and cat.global_position.y > from + 0.6, "%.2f'lik direkte çıkamadı (%.3f kayık): %s" % [radius, shift, cat.global_position])
			send("move_forward", false)
			send("jump", false)
			await wait(0.1)
			for child in world.get_children():
				child.free()


func test_goes_round_a_post() -> void:
	var cat := await cat_on_floor()
	_post(0.06, Vector3(0, 0, -0.23))
	await wait(0.05)
	send("jump", true)
	await wait(0.7)
	check(cat.climb.on, "direğe tutunamadı")
	send("move_right", true)
	await wait(0.22)
	send("move_right", false)
	check(cat.climb.on, "direğin çevresinde dönerken düştü")
	check(cat.climb.normal.x > 0.5, "direğin çevresinde dönmedi: %s" % cat.climb.normal)
	var away := Vector2(cat.global_position.x, cat.global_position.z + 0.23).length()
	between(away, 0.06 + Cat.RADIUS, 0.06 + Cat.RADIUS + 0.04, "direğin ortasına uzaklığı")
	send("jump", false)


## Duvardaki rafın, dolabın altına gelince önünden dolanıp üstüne çıkar.
func test_swings_over_a_shelf_and_a_cabinet() -> void:
	for tall: float in [0.04, 0.60]:
		var cat := await _on_wall()
		var top := 1.75 + tall
		block(Vector3(1.6, tall, 0.35), Vector3(0, top, -0.425))
		send("move_forward", true)
		var landed := false
		for i in 480:
			await tree.physics_frame
			if cat.is_on_floor() and cat.global_position.y > top - 0.03:
				landed = true
				break
		check(landed, "%.2f kalınlığındaki rafın üstüne çıkamadı: %s, tutunuyor %s" % [tall, cat.global_position, cat.climb.on])
		send("move_forward", false)
		send("jump", false)
		await wait(0.3)
		between(cat.global_position.y, top - 0.01, top + 0.02, "rafın üstünde durduğu yükseklik")
		for child in world.get_children():
			child.free()


## Üstü kapalı ve sığacak yer yoksa rafın altında bekler, titremez.
func test_waits_under_a_shelf_without_room() -> void:
	var cat := await _on_wall()
	block(Vector3(1.6, 0.04, 0.35), Vector3(0, 1.8, -0.425))
	block(Vector3(4, 0.2, 4), Vector3(0, 2.15, 0))
	send("move_forward", true)
	await wait(1.2)
	var from := cat.global_position
	await wait(0.4)
	check(cat.climb.on and cat.global_position.distance_to(from) < 0.01, "sığmayan rafın altında durmadı: %s" % cat.global_position)
	send("move_forward", false)
	send("jump", false)


## Duvara değmeden, bir adım geriden zıplayan kedi de havada duvara süzülüp tutunur; kısa zıplayış yerinde kalır.
func test_drifts_to_a_near_wall() -> void:
	for away: float in [0.14, 0.24]:
		var cat := await cat_on_floor()
		block(Vector3(3, 3, 0.2), Vector3(0, 3, -0.1 - Cat.RADIUS - away))
		await wait(0.05)
		send("jump", true)
		await wait(0.9)
		check(cat.climb.on, "%.2f m geriden zıplayınca duvara tutunamadı: %s" % [away, cat.global_position])
		check(cat.global_position.y > 0.5, "duvara çok aşağıda tutundu: %.2f" % cat.global_position.y)
		send("jump", false)
		await wait(0.1)
		for child in world.get_children():
			child.free()
	var cat := await cat_on_floor()
	block(Vector3(3, 3, 0.2), Vector3(0, 3, -0.45))
	await wait(0.05)
	await tap("jump", 0.05)
	await wait(0.8)
	between(cat.global_position.z, -0.01, 0.01, "kısa zıplayışta duvara kayma")


## Karton şatonun içi, yatağın altı gibi basık yerde duvara yapışıp kalmaz; tavan biraz yüksekse yine tutunur.
func test_does_not_cling_where_there_is_no_room() -> void:
	for room: Array in [[0.50, false], [0.34, false], [1.10, true]]:
		var cat := await cat_on_floor()
		block(Vector3(2, 3, 0.4), Vector3(0, 3, -0.8))
		var ceiling := block(Vector3(4, 0.2, 4), Vector3(0, room[0] + 0.2, 0))
		var gripped := [false]
		cat.climb.gripped.connect(func() -> void: gripped[0] = true)
		send("move_forward", true)
		await wait(0.35)
		await tap("jump", 0.06)
		await wait(1.0)
		equal(gripped[0], room[1], "tavan %.2f m'deyken duvara tutunma" % room[0])
		send("move_forward", false)
		cat.queue_free()
		ceiling.queue_free()
		await wait(0.05)
	# Duvarda asılı bornozun altı kapalı sayılmaz.
	var cat := await cat_on_floor()
	block(Vector3(0.5, 0.9, 0.12), Vector3(0, 1.6, -0.54))
	send("move_forward", true)
	await wait(0.35)
	await tap("jump", 0.06)
	await wait(0.6)
	check(cat.climb.on, "asılı bir şeyin altında duvara tutunmadı: %s" % cat.global_position)
	send("move_forward", false)


## Duvarın önündeki tezgâha zıplayan kedi tezgâha konar; oradan yeniden zıplayınca duvara tutunur.
func test_lands_on_a_counter_before_the_wall() -> void:
	var cat := await cat_on_floor()
	block(Vector3(2, 0.7, 0.35), Vector3(0, 0.7, -0.95))
	block(Vector3(2, 3, 0.4), Vector3(0, 3, -1.325))
	send("move_forward", true)
	send("jump", true)
	await wait(0.45)
	send("jump", false)
	await wait(0.9)
	check(not cat.climb.on, "tezgâha konmadan duvara yapıştı: %s" % cat.global_position)
	between(cat.global_position.y, 0.68, 0.74, "tezgâhın üstü")
	send("move_forward", false)
	await wait(0.2)
	send("move_forward", true)
	await tap("jump", 0.06)
	await wait(0.5)
	check(cat.climb.on, "tezgâhtan duvara tutunamadı: %s" % cat.global_position)
	send("move_forward", false)
