extends HouseCase
## Banyonun görevleri baştan sona, tuşlarla oynanır.


## Eşyayı ağza verir, küvetin üstüne götürüp bırakır; side küvetin ortasından sağa uzaklık.
func _drop_in_tub(item: Item, side := -0.12) -> void:
	cat.place(near(&"banyo", "Kuvet", Vector3(side, 0.61, 0.345)))
	aim(near(&"banyo", "Kuvet", Vector3(side, 0.74, -0.075)))
	await take(item)
	cat.mouth.drop()
	await wait(0.5)


func test_ordek_five_ducks_in_the_tub() -> void:
	await open_house([&"mutfak", &"banyo"])
	var mission := story.give(&"ordek")
	var ducks := house.paths_in("banyo/Ordekler")
	equal(ducks.size(), 5, "ördek sayısı")
	house.tub.turn(true)
	for i in ducks.size():
		await _drop_in_tub(house.item(ducks[i]), -0.47 + 0.14 * i)
		if i == 2:
			equal(mission.count, 3, "üç ördekten sonra sayaç")
	check(ended(&"ordek"), "beş ördek küvette ama görev bitmedi: %s" % [Array(ducks).map(func(path: String) -> Vector3: return house.tub.to_local(house.item(path).center()).snappedf(0.01))])
	await wait(9.0)
	var duck := house.item(ducks[0])
	check(duck.center().y > 0.45, "dolan küvette ördek yüzmedi: %.2f, su %.2f" % [duck.center().y, house.tub.surface().y])
	house.tub.turn(false)


func test_kopuk_overflows() -> void:
	await open_house([&"mutfak", &"banyo"])
	story.give(&"kopuk")
	for path in house.paths_in("banyo/Sampuanlar"):
		await _drop_in_tub(house.item(path), -0.32)
	check(ended(&"kopuk"), "dört şampuan küvette ama görev bitmedi")
	await wait(0.5)


func test_bugu_print_on_the_foggy_mirror() -> void:
	await open_house([&"mutfak", &"banyo"])
	var mission := story.give(&"bugu")
	var tap_at := house.sink.to_global(Vector3(0.0, 0.93, -0.16))
	await stand(near(&"banyo", "Lavabo", Vector3(0.0, 0.86, -0.198)), tap_at)
	check(cat.global_position.y > 0.7, "kedi lavabonun kenarında duramadı: %s" % cat.global_position)
	await swat(tap_at)
	check(house.sink.is_on, "pati musluğu açmadı: bakılan %s" % cat.reach.surface())
	var mirror := house.fixture(&"banyo", "Ayna").global_position + Vector3.DOWN * 0.12
	await swat(mirror)
	check(not mission.is_done, "ayna buğulanmadan görev bitti")
	check(await until(func() -> bool: return mission.is_foggy(), 8.0), "ayna buğulanmadı")
	await swat(mirror)
	check(ended(&"bugu"), "buğulu aynaya pati atıldı ama görev bitmedi: bakılan %s" % cat.reach.surface())
	house.sink.turn(false)


func test_gozluk_nine_cannot_see_without_them() -> void:
	await open_house([&"mutfak", &"banyo"])
	var mission := story.give(&"gozluk")
	check(not nine.glasses, "Nine'nin gözlüğü hâlâ gözünde")
	await stand(mission.lost.global_position + Vector3(0.10, 0.0, 0.30), mission.lost.center())
	await tap("bite", 0.05)
	check(cat.mouth.item == mission.lost, "gözlük yerden alınamadı: %s" % cat.reach.target())
	await nine_settles()
	cat.place(nine.global_position + Vector3(0.7, 0.01, 0.2))
	await wait(0.5)
	check(ended(&"gozluk"), "gözlük götürüldü ama görev bitmedi")
	check(nine.glasses and nine.is_soft(), "Nine gözlüğünü takmadı ya da sevinmedi")


func test_havlu_nap_on_the_pile() -> void:
	await open_house([&"mutfak", &"banyo"])
	var mission := story.give(&"havlu")
	for path in ["banyo/Havlular/Havlu3", "banyo/Havlular/Havlu2", "banyo/Havlular/Havlu1"]:
		var towel := house.item(path)
		towel.shove(Vector3(0.3, 0.5, 2.2), towel.center())
		await wait(0.9)
	equal(mission.count, 3, "üç havlu yerdeyken sayaç")
	# En düz duran havlunun üstüne konur; ötekine yaslanmış olandan kedi kayar.
	var last := house.item("banyo/Havlular/Havlu1")
	for path in ["banyo/Havlular/Havlu2", "banyo/Havlular/Havlu3"]:
		if house.item(path).global_basis.y.y > last.global_basis.y.y:
			last = house.item(path)
	cat.place(last.center() + Vector3.UP * 0.06)
	await wait(6.5)
	check(ended(&"havlu"), "havlunun üstünde uyudu ama görev bitmedi: %s, kedi %s havlu %s" % [mission.score() if is_instance_valid(mission) else "", cat.global_position, last.world_box()])


func test_kagit_reaches_the_living_room() -> void:
	await open_house([&"mutfak", &"banyo"])
	var mission := story.give(&"kagit")
	await wait(0.2)
	cat.place(Vector3(8.0, 0.01, -3.4))
	cat.mouth.grab(house.item("banyo/Rulo"))
	for at: Vector3 in [Vector3(6.3, 0, -3.5), Vector3(4.9, 0, -3.5), Vector3(4.6, 0, -0.1), Vector3(3.4, 0, 0.25), Vector3(2.6, 0, 0.25)]:
		check(await walk_to(at, 5.0), "kedi ruloyla %s noktasına varamadı: %s" % [at, cat.global_position])
	await wait(0.3)
	check(ended(&"kagit"), "rulo salona geldi ama görev bitmedi: %.1f m" % (mission._paper.length if is_instance_valid(mission) else 0.0))


func test_dus_when_nine_wipes_the_tub() -> void:
	await open_house([&"mutfak", &"banyo"])
	story.give(&"dus")
	var tap_at := house.tub.to_global(Vector3(0.73, 0.72, 0.0))
	await nine_settles()
	equal(nine.activity(), &"wipe", "Nine'nin işi")
	await stand(near(&"banyo", "Kuvet", Vector3(0.48, 0.61, 0.325)), tap_at)
	await swat(tap_at)
	check(house.tub.is_on, "küvetin musluğu açılmadı: kedi %s bakılan %s" % [cat.global_position, cat.reach.surface()])
	check(ended(&"dus"), "Nine ıslandı ama görev bitmedi")
	house.tub.turn(false)


func test_lavabo_water_lifts_the_key() -> void:
	await open_house([&"mutfak", &"banyo"])
	var mission := story.give(&"lavabo")
	var key: Item = mission._key.item
	await stand(near(&"banyo", "Lavabo", Vector3(0.0, 0.86, -0.198)), house.sink.to_global(Vector3(0.0, 0.74, 0.0)))
	await tap("bite", 0.05)
	check(cat.mouth.item == null, "anahtar su gelmeden alındı")
	house.sink.turn(true)
	check(await until(func() -> bool: return house.sink.level > 0.9, 12.0), "lavabo dolmadı")
	aim(key.center())
	await wait(0.05)
	await tap("bite", 0.05)
	await wait(0.2)
	check(ended(&"lavabo"), "anahtar yükseldi ama alınamadı: %s, bakılan %s" % [key.global_position if is_instance_valid(key) else Vector3.ZERO, cat.reach.target()])


func test_pist_slides_two_metres() -> void:
	await open_house([&"mutfak", &"banyo"])
	var mission := story.give(&"pist")
	cat.place(Vector3(5.85, 0.01, -3.50), Vector3(1.0, 0.0, 0.0))
	# Koşarak başlar, ıslak zemine girince tuşları bırakır.
	send("run", true)
	send("move_forward", true)
	await until(func() -> bool: return cat.global_position.x > 6.45, 3.0)
	send("move_forward", false)
	send("run", false)
	await wait(3.0)
	print("         sabun pisti: %.2f m" % (mission._best if is_instance_valid(mission) else Save.records.get("pist", 0.0)))
	check(ended(&"pist"), "kedi yeterince kayamadı")
	equal(cat.footing, 1.0, "görevden sonra zemin kaygan kaldı")
