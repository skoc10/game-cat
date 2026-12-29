extends HouseCase
## Evdekinin huyu: duyar, merak eder, uyarır, kovalar, unutur, yakalar ve gönlü alınır. Pamuk Nine de Mina da aynı
## davranır; her test ikisiyle de koşar.

const ROOMS: Array[StringName] = [&"mutfak", &"banyo", &"yatak"]


func check(condition: bool, message: String) -> void:
	super(condition, "%s: %s" % [mate, message])


## Evde bu kişi yaşarken oyunu açar; bir önceki kişinin evi kapanır.
func _live_with(who: StringName, rooms := ROOMS) -> void:
	if is_instance_valid(main):
		main.queue_free()
		await wait(0.05)
	mate = who
	await open_house(rooms)
	equal(nine.body.who, who, "evdeki kişi")


## Salonda ayakta, oyuncunun karşısında; kendi hâline bırakılmış.
func _alone_with(who: StringName) -> void:
	await _live_with(who)
	nine.release(self)
	nine.appear(&"salon", "Look")
	await wait(0.1)


## Nine'nin gördüğü bir yer: önünde, away metre uzakta.
func _in_front(away: float) -> Vector3:
	var at := nine.global_position + nine._facing * away
	return Vector3(at.x, 0.0, at.z)


## Kedi, Nine'nin gözü önünde bir şey kırmış gibi.
func _break_something() -> void:
	Mischief.report(&"broken", null, cat.global_position + Vector3.UP * 0.1, 1.0, true)


func test_a_noise_makes_her_come_and_look() -> void:
	for who in NineLook.WHO:
		await _alone_with(who)
		cat.place(Vector3(7.5, 0.02, 0.6))
		var at := Vector3(0.0, 0.5, -3.8)
		Mischief.report(&"broken", null, at, 1.0)
		equal(nine.state, Nine.CALM, "Nine gürültüyü hemen fark etti; biraz geç anlamalıydı")
		check(await until(func() -> bool: return nine.state == Nine.CURIOUS, 3.5), "Nine gürültüyü merak etmedi")
		check(await until(func() -> bool: return Vector2(nine.global_position.x - at.x, nine.global_position.z - at.z).length() < 1.5, 20.0), "Nine gürültünün geldiği yere gitmedi")
		check(await until(func() -> bool: return nine.state == Nine.CALM, 12.0), "Nine bakındıktan sonra işine dönmedi")


func test_a_small_tap_does_not_disturb_her() -> void:
	for who in NineLook.WHO:
		await _alone_with(who)
		cat.place(Vector3(7.5, 0.02, 0.6))
		Mischief.report(&"bumped", null, Vector3(7.5, 0.5, 0.6), 0.2)
		await wait(4.0)
		check(nine.state == Nine.CALM and nine._notice < 0.0, "Nine uzaktaki hafif bir tıkırtıya kalktı")


func test_she_always_warns_before_she_chases() -> void:
	for who in NineLook.WHO:
		await _alone_with(who)
		cat.place(_in_front(1.6), -nine._facing)
		await wait(0.2)
		check(nine.sees_cat(), "Nine önündeki kediyi görmüyor, test bir şey denemiyor")
		for i in 3:
			_break_something()
			if nine.state == Nine.ANGRY:
				break
			await wait(0.3)
			if i == 0:
				equal(nine.state, Nine.CALM, "ilk yaramazlıkta kovaladı")
		check(nine._warned or nine.state == Nine.ANGRY, "Nine hiç uyarmadı")
		for i in 4:
			if nine.state != Nine.ANGRY:
				_break_something()
				await wait(0.2)
		equal(nine.state, Nine.ANGRY, "üst üste yaramazlıktan sonra")
		check(nine._broom.visible, "kovalarken elinde süpürge yok")


func test_she_does_not_blame_a_cat_she_cannot_see() -> void:
	for who in NineLook.WHO:
		await _alone_with(who)
		cat.place(Vector3(7.5, 0.02, 0.6))
		for i in 6:
			Mischief.report(&"broken", null, Vector3(7.5, 0.1, 0.6), 1.0, true)
			await wait(0.1)
		equal(nine.anger, 0.0, "başka odadaki yaramazlıktan sonra siniri")


func test_she_forgets_when_the_cat_is_gone() -> void:
	for who in NineLook.WHO:
		await _alone_with(who)
		cat.place(_in_front(2.0))
		nine._start_chase()
		await wait(1.05)
		check(nine.global_position.distance_to(house.spot(&"salon", "Look").global_position) > 0.05, "kızdı ama yerinden kımıldamadı")
		# Kapısı kilitli odadaki kediyi ne görebilir ne de yanına gidebilir.
		cat.place(Vector3(9.9, 0.02, -5.9))
		check(await until(func() -> bool: return nine.state == Nine.FORGOT, Nine.LOSE_SECONDS + 2.0), "kediyi göremeyince unutmadı: %s" % nine.state)
		check(await until(func() -> bool: return nine.state == Nine.CALM, 6.0), "unuttuktan sonra sakinleşmedi")
		check(not nine._broom.visible, "süpürgeyi bırakmadı")


func test_caught_cat_goes_into_the_box_and_breaks_out() -> void:
	for who in NineLook.WHO:
		await _alone_with(who)
		cat.place(_in_front(1.4))
		var caught := [0]
		nine.caught.connect(func(_who: Cat) -> void: caught[0] += 1)
		nine._start_chase()
		check(await until(func() -> bool: return caught[0] > 0, 12.0), "duran kediyi yakalayamadı")
		check(cat.holder == nine, "yakalanan kedi Nine'nin elinde değil")
		check(await until(func() -> bool: return house.carrier.locked, 30.0), "kedi kutuya konmadı")
		await wait(0.6)
		check(cat.global_position.distance_to(house.carrier.global_position) < 0.35, "kedi kutunun içinde değil")
		send("move_forward", true)
		await wait(0.8)
		send("move_forward", false)
		check(cat.global_position.distance_to(house.carrier.global_position) < 0.45, "kapalı kapaktan geçti")
		for i in 12:
			if not house.carrier.locked:
				break
			await tap("paw", 0.05)
			await wait(0.35)
		check(not house.carrier.locked, "pati ata ata kapak açılmadı")
		await wait(0.5)
		send("move_forward", true)
		await wait(1.2)
		send("move_forward", false)
		check(cat.global_position.distance_to(house.carrier.global_position) > 0.6, "kedi açılan kutudan çıkamadı: %s" % cat.global_position)
		check(nine.state == Nine.CALM and nine.is_soft(), "Nine kediyi kutuya koyunca yatışmadı")


func test_caught_cat_may_go_into_the_laundry_and_pops_out() -> void:
	for who in NineLook.WHO:
		await _alone_with(who)
		Nine.hamper_chance = 1.0
		cat.place(_in_front(1.4))
		nine._start_chase()
		check(await until(func() -> bool: return house.hamper.locked, 45.0), "kedi çamaşır sepetine konmadı")
		check(main.hud.notice_text() == tr("ESCAPE_HINT_BASKET"), "sepette nasıl çıkılacağı yazmıyor: %s" % main.hud.notice_text())
		var basket: Vector3 = house.hamper.global_position
		await wait(1.0)
		var eye := cat.eye_position()
		check(Vector2(eye.x - basket.x, eye.z - basket.z).length() < 0.06 and eye.y < basket.y + Hamper.HEIGHT, "kedi sepetin içinde değil: %s" % (eye - basket))
		send("move_forward", true)
		await wait(0.5)
		send("move_forward", false)
		check(cat.eye_position().distance_to(eye) < 0.02, "kedi sepetin duvarından geçti")
		for i in Hamper.JUMPS:
			check(house.hamper.locked, "kapak %d zıplamada açıldı" % i)
			await tap("jump", 0.05)
			await wait(0.45)
		check(not house.hamper.locked, "zıplaya zıplaya kapak açılmadı")
		equal(main.hud.notice_text(), "", "sepetten çıkınca ekranda kalan yazı")
		await wait(0.9)
		check(cat.holder == null and cat.is_on_floor(), "kedi sepetten çıkıp yere inmedi: %s" % (cat.global_position - basket))
		check(cat.global_position.y < 0.1 and house.room_at(cat.global_position) == &"banyo", "kedi banyonun zemininde değil: %s" % cat.global_position)
		equal(house.find_children("*", "Item", false, false).filter(func(item: Item) -> bool: return item.kind == &"corap").size(), 2, "havaya fırlayan çorap")
		check(nine.state == Nine.CALM and nine.is_soft(), "Nine kediyi sepete koyunca yatışmadı")


func test_the_laundry_lets_a_lazy_cat_go() -> void:
	for who in NineLook.WHO:
		await _live_with(who)
		cat.place(Vector3(7.0, 0.02, -3.6))
		house.hamper.lock_in(cat)
		check(await until(func() -> bool: return not house.hamper.locked, Hamper.LET_GO + 3.0), "uğraşmayan kedi sepette unutuldu")
		check(await until(func() -> bool: return cat.holder == null, 2.0), "kapak açıldı ama kedi sepette kaldı")


func test_she_pokes_a_cat_down_from_the_top() -> void:
	for who in NineLook.WHO:
		await _alone_with(who)
		# Kitaplığın tepesi: eli yetişmez.
		var shelf := house.fixture(&"salon", "Kitaplik1")
		cat.place(shelf.global_position + Vector3(0.0, 2.1, 0.0))
		await wait(0.4)
		var top := cat.global_position.y
		check(top > Nine.REACH_HEIGHT, "kedi kitaplığın üstünde değil: %.2f" % top)
		nine.can_get_angry = true
		nine._start_chase()
		check(await until(func() -> bool: return cat.global_position.y < top - 0.5 or cat.holder != null, 22.0), "süpürgeyle dürtülen kedi tepeden inmedi")


func test_an_asleep_nine_sees_nothing_and_wakes_from_noise() -> void:
	for who in NineLook.WHO:
		await _live_with(who)
		nine.appear(&"salon", "Doze")
		nine.ask(self, &"salon", "Doze")
		await wait(0.4)
		check(nine.is_asleep(), "koltukta kestirmiyor")
		cat.place(Vector3(1.0, 0.02, -0.4))
		await wait(0.2)
		check(not nine.sees_cat(), "uyurken görüyor")
		for i in 3:
			Mischief.report(&"broken", null, Vector3(1.0, 0.1, -0.6), 1.0)
			await wait(0.1)
		check(not nine.is_asleep(), "üç gürültüye uyanmadı")


func test_a_pleased_nine_overlooks_mischief() -> void:
	for who in NineLook.WHO:
		await _alone_with(who)
		cat.place(_in_front(1.6))
		await wait(0.1)
		nine.please()
		for i in 5:
			_break_something()
			await wait(0.1)
		check(nine.state == Nine.CALM and nine.anger == 0.0, "gönlü alınmışken kızdı: %.2f" % nine.anger)


## Görev isteyince yürüyerek oraya gider, bırakınca kendi işine döner.
func test_she_walks_where_a_mission_asks() -> void:
	for who in NineLook.WHO:
		await _live_with(who)
		nine.appear(&"salon", "Look")
		for want: Array in [[&"mutfak", "Cook"], [&"yatak", "Sleep"], [&"banyo", "Wipe"], [&"salon", "Knit"]]:
			nine.ask(self, want[0], want[1])
			await wait(0.2)
			check(await until(func() -> bool: return nine.is_settled() and nine._spot == house.spot(want[0], want[1]), 45.0), "%s/%s durağına varamadı: %s" % [want[0], want[1], nine.global_position])


func test_party_guest_can_leave_the_room() -> void:
	for who in NineLook.WHO:
		await _live_with(who, [&"mutfak", &"banyo", &"yatak", &"gizli"])
		nine.appear(&"gizli", "Party")
		nine.ask(self, &"hol", "Sweep")
		check(await until(func() -> bool: return nine.room() == &"hol" and nine.is_settled(), 40.0), "Nine partiden çıkamadı: %s" % nine.global_position)
