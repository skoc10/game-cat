extends HouseCase
## Kendi işini yapan eşyalar: telefon, radyo, gramofon, televizyon, çalar saat, ördek; bir de kaşık şakası.

const ROLES: Array[StringName] = [&"", &"ordek", &"saat", &"telefon", &"radyo", &"gramofon", &"tv", &"tiktak", &"isik"]

var gadgets: Gadgets


func _open() -> void:
	await open_house([&"mutfak", &"banyo", &"yatak"])
	gadgets = main.gadgets


## Eşyanın karşısına geçip pati atar.
func _swat(item: Item) -> void:
	cat.paws.swatted.emit(item)
	await wait(0.1)


func _with_role(role: StringName) -> Item:
	for item in house.items():
		if item.role == role:
			return item
	return null


func test_every_role_in_the_house_is_known() -> void:
	await _open()
	var found := {}
	for item in house.items():
		found[item.role] = true
		check(item.role in ROLES, "%s: bilinmeyen iş %s" % [item.name, item.role])
	for role in ROLES:
		check(found.has(role), "evde %s işi olan eşya yok" % role)


func test_the_phone_calls_her_away() -> void:
	await _open()
	nine.release(self)
	nine.appear(&"salon", "Knit")
	await wait(0.3)
	var phone := _with_role(&"telefon")
	await _swat(phone)
	check(gadgets.is_ringing(), "telefon çalmadı")
	check(await until(func() -> bool: return nine.activity() == &"phone", Gadgets.RINGS_FOR), "Nine telefona gelmedi: %s" % nine.global_position)
	check(not gadgets.is_ringing(), "açtığı telefon hâlâ çalıyor")
	check(nine._handset.is_visible_in_tree(), "ahizeyi eline almadı")
	equal(house.item(Gadgets.PHONE).kind, &"telefon_acik", "konuşurken masadaki telefon")
	check(await until(func() -> bool: return not nine.is_busy(), Gadgets.TALKS_FOR + 1.0), "konuşması bitmedi")
	check(await until(func() -> bool: return nine.activity() != &"phone", 8.0), "telefonun başından ayrılmadı")
	await wait(0.1)
	check(not nine._handset.visible, "ahizeyi yanında götürdü")
	equal(house.item(Gadgets.PHONE).kind, &"telefon", "telefon kapanınca masadaki telefon")


func test_a_second_swat_hangs_up() -> void:
	await _open()
	nine.release(self)
	nine.appear(&"salon", "Knit")
	await wait(0.3)
	var phone := _with_role(&"telefon")
	await _swat(phone)
	check(nine.is_busy(), "Nine telefona çağrılmadı")
	await _swat(phone)
	check(not gadgets.is_ringing() and not nine.is_busy(), "ikinci patide telefon susmadı")


func test_the_phone_does_not_disturb_a_mission() -> void:
	await _open()
	nine.appear(&"salon", "Knit")
	await wait(0.3)
	await _swat(_with_role(&"telefon"))
	check(gadgets.is_ringing(), "telefon çalmadı")
	await wait(3.0)
	equal(nine.activity(), &"knit", "görevdeki Nine'nin işi")
	check(await until(func() -> bool: return not gadgets.is_ringing(), Gadgets.RINGS_FOR), "açılmayan telefon hiç susmadı")
	equal(nine.activity(), &"knit", "telefon susunca Nine'nin işi")


func test_the_radio_replaces_the_music_and_stops() -> void:
	await _open()
	var radio := _with_role(&"radyo")
	cat.place(house.closest_floor(radio.global_position) + Vector3.UP * 0.02)
	await _swat(radio)
	check(gadgets.is_on(radio) and gadgets.is_music_near(), "radyo açılmadı")
	story.running = true
	story.resting = true
	check(await until(func() -> bool: return Music.current == &"", 1.0), "radyo çalarken evin müziği susmadı")
	await _swat(radio)
	check(not gadgets.is_on(radio), "radyo kapanmadı")
	check(await until(func() -> bool: return Music.current == &"ev", 1.0), "radyo kapanınca evin müziği dönmedi")


func test_the_television_shows_a_fish_until_it_breaks() -> void:
	await _open()
	var tv := _with_role(&"tv")
	await _swat(tv)
	check(gadgets.is_on(tv), "televizyon açılmadı")
	await _swat(tv)
	check(not gadgets.is_on(tv), "televizyon kapanmadı")
	await _swat(tv)
	check(gadgets.is_on(tv), "televizyon yeniden açılmadı")
	tv.strike(9.0, Vector3.DOWN)
	await wait(0.3)
	check(not is_instance_valid(tv), "televizyon kırılmadı")


func test_lamps_go_out_and_come_back() -> void:
	await _open()
	var lamp := _with_role(&"isik")
	var glow: Light3D = lamp.get_node(^"Glow")
	check(gadgets.is_on(lamp) and glow.visible, "lamba baştan yanmıyor")
	await _swat(lamp)
	check(not gadgets.is_on(lamp) and not glow.visible, "lamba sönmedi")
	await _swat(lamp)
	check(gadgets.is_on(lamp) and glow.visible, "lamba yeniden yanmadı")


func test_the_alarm_rings_only_when_she_is_free() -> void:
	await _open()
	var clock := _with_role(&"saat")
	await _swat(clock)
	check(not clock.has_node(^"Bell"), "görev sürerken saat zırladı")
	nine.release(self)
	await _swat(clock)
	check(clock.has_node(^"Bell"), "saat zırlamadı")
	await wait(Gadgets.ALARM_FOR + 0.2)
	check(not clock.has_node(^"Bell"), "saat susmadı")
	check(clock.global_position.y > 0.2, "saat zırlarken yerinden düştü")


func test_sometimes_she_grabs_the_spoon() -> void:
	await _open()
	nine.release(self)
	nine.appear(&"salon", "Look")
	cat.place(nine.global_position + nine._facing * 1.8 + Vector3.UP * 0.02)
	Nine.spoon_chance = 1.0
	nine._start_chase()
	check(nine._spoon.is_visible_in_tree() and not nine._broom.visible, "elinde kaşık yok")
	nine._poke_up(0.1)
	nine._swing = 0.0
	nine._poke_up(0.1)
	check(nine._broom.is_visible_in_tree() and not nine._spoon.visible, "yukarıya süpürgeyle uzanmadı")
