extends HouseCase
## Oyun yalnızca gamepad'le oynanabiliyor mu? Eylem adı değil, gerçek düğme ve çubuk sinyalleri gönderilir.


func _button(index: JoyButton, seconds := 0.06) -> void:
	for down: bool in [true, false]:
		var event := InputEventJoypadButton.new()
		event.button_index = index
		event.pressed = down
		event.pressure = 1.0 if down else 0.0
		Input.parse_input_event(event)
		await wait(seconds if down else 0.03)


func _axis(axis: JoyAxis, value: float) -> void:
	var event := InputEventJoypadMotion.new()
	event.axis = axis
	event.axis_value = value
	Input.parse_input_event(event)


## Menüler oyun dururken de çalışır; o sırada fizik karesi değil ekran karesi sayılır.
func _press_in_menu(index: JoyButton) -> void:
	for down: bool in [true, false]:
		var event := InputEventJoypadButton.new()
		event.button_index = index
		event.pressed = down
		Input.parse_input_event(event)
		await tree.process_frame
		await tree.process_frame


func _focused() -> Control:
	return main.get_viewport().gui_get_focus_owner()


func test_the_cat_can_be_played_with_a_gamepad() -> void:
	await open_house()
	await stand(Vector3(-0.4, 0.0, 1.2), Vector3(-0.4, 0.25, -2.0))
	var from := cat.global_position
	_axis(JOY_AXIS_LEFT_Y, -1.0)
	await wait(0.5)
	_axis(JOY_AXIS_LEFT_Y, 0.0)
	await wait(0.2)
	var walked := from.z - cat.global_position.z
	check(walked > 0.4, "sol çubukla yürümedi: %.2f m" % walked)
	var yaw := cat.head.rotation_degrees.y
	_axis(JOY_AXIS_RIGHT_X, 1.0)
	await wait(0.3)
	_axis(JOY_AXIS_RIGHT_X, 0.0)
	await wait(0.05)
	between(wrapf(yaw - cat.head.rotation_degrees.y, -180.0, 180.0), 20.0, 70.0, "sağ çubukla sağa dönülen açı")
	var highest := [0.0]
	var watch_height := func() -> void: highest[0] = maxf(highest[0], cat.global_position.y)
	tree.physics_frame.connect(watch_height)
	await _button(JOY_BUTTON_A, 0.3)
	await wait(0.8)
	tree.physics_frame.disconnect(watch_height)
	check(highest[0] > 0.4, "A tuşuyla zıplamadı: %.2f m" % highest[0])
	var meows := [0]
	cat.meowed.connect(func() -> void: meows[0] += 1)
	await _button(JOY_BUTTON_X)
	equal(meows[0], 1, "X tuşuyla miyavlama")
	await _button(JOY_BUTTON_B, 0.2)
	await wait(0.1)
	check(not cat.sneaking, "B tuşu bırakılınca ayağa kalkmadı")
	story.give(&"sangir")
	await _button(JOY_BUTTON_Y)
	await wait(0.2)
	# Yeni görev saati kendiliğinden kaldırmıştı; ilk basış yalnızca saate baktırır, ikincisi listeyi açar.
	check(cat.paws.is_watch_asked() and not main.missions.visible, "Y tuşuyla saate bakmadı")
	await _button(JOY_BUTTON_Y)
	await tree.process_frame
	check(main.missions.visible, "saate ikinci bakış görevler ekranını açmadı")
	await _press_in_menu(JOY_BUTTON_B)
	check(not main.missions.visible and not tree.paused, "B görevler ekranını kapatmadı")


func test_paw_and_mouth_work_on_the_triggers() -> void:
	await open_house()
	var ball := house.item("salon/Top1") if house.item("salon/Top1") else null
	for item in house.items(&"salon"):
		if item.kind == &"top":
			ball = item
	check(ball != null, "salonda top yok")
	if ball == null:
		return
	ball.global_position = Vector3(-0.4, 0.06, 0.75)
	await stand(Vector3(-0.4, 0.0, 1.2), Vector3(-0.4, 0.04, 0.75))
	await wait(0.3)
	aim(ball.global_position)
	await wait(0.05)
	_axis(JOY_AXIS_TRIGGER_LEFT, 1.0)
	await wait(0.08)
	_axis(JOY_AXIS_TRIGGER_LEFT, 0.0)
	await wait(0.3)
	check(cat.mouth.item == ball, "LT ile topu ağzına almadı")
	_axis(JOY_AXIS_TRIGGER_LEFT, 1.0)
	await wait(0.08)
	_axis(JOY_AXIS_TRIGGER_LEFT, 0.0)
	await wait(0.5)
	check(cat.mouth.item == null, "LT ile topu bırakmadı")
	var hits := [0]
	cat.paws.swatted.connect(func(_body: RigidBody3D) -> void: hits[0] += 1)
	ball.global_position = cat.global_position + Vector3(0.0, 0.06, -0.38)
	ball.linear_velocity = Vector3.ZERO
	await wait(0.1)
	aim(ball.global_position)
	await wait(0.05)
	_axis(JOY_AXIS_TRIGGER_RIGHT, 1.0)
	await wait(0.06)
	_axis(JOY_AXIS_TRIGGER_RIGHT, 0.0)
	await wait(0.4)
	check(hits[0] > 0, "RT ile topa vuramadı")


func test_menus_work_without_a_mouse() -> void:
	Save.wipe()
	Save.opening_seen = true
	Save.mate_chosen = true
	Save.cat_name = "Zeytin"
	open_menu()
	await tree.process_frame
	check(_focused() != null and _focused().is_visible_in_tree(), "ana menüde seçili düğme yok")
	# Ayarlar: dört kez aşağı, A; B ile geri
	for i in 4:
		await _press_in_menu(JOY_BUTTON_DPAD_DOWN)
	await _press_in_menu(JOY_BUTTON_A)
	check(main.title.is_page_open(), "ana menüde ayarlar açılmadı")
	await _press_in_menu(JOY_BUTTON_B)
	check(not main.title.is_page_open(), "B ile ayarlardan çıkılmadı")
	await _press_in_menu(JOY_BUTTON_A)
	check(main.playing, "A ile oyuna devam edilmedi")
	await wait(0.3)
	await _button(JOY_BUTTON_START)
	check(main.menu.visible and tree.paused, "Menu tuşu oyunu durdurmadı")
	# Sıra: Devam, Görevler, Dolap.
	for i in 2:
		await _press_in_menu(JOY_BUTTON_DPAD_DOWN)
	await _press_in_menu(JOY_BUTTON_A)
	await tree.process_frame
	check(main.closet.visible, "menüden dolap açılmadı")
	# Kartların en üst sırasına çıkıp başka bir tüy seçer; alttakiler düğme bulunmadan açılmaz.
	var before: Dictionary = main.closet.look.to_dict()
	for i in 3:
		await _press_in_menu(JOY_BUTTON_DPAD_UP)
	await _press_in_menu(JOY_BUTTON_A)
	check(main.closet.look.to_dict() != before, "gamepad'le tüy seçilemedi, seçili olan: %s" % _focused())
	await _press_in_menu(JOY_BUTTON_B)
	check(not main.closet.visible, "B ile dolaptan çıkılmadı")
	check(not tree.paused, "dolaptan çıkınca oyun durmuş kaldı")
	Save.wipe()


## Ev arkadaşı, takımı ve kedinin adı: yeni oyun fareye ve klavyeye dokunmadan başlar.
func test_a_new_game_starts_with_a_gamepad() -> void:
	Save.wipe()
	open_menu()
	await tree.process_frame
	for i in 8:
		if main.opening.is_running():
			break
		await _press_in_menu(JOY_BUTTON_A)
		await wait(0.7)
	check(main.opening.is_running(), "A'ya basarak açılışa gelinmedi, seçili olan: %s" % _focused())
	for label: Label in [main.opening._hint, main.opening._skip]:
		check(label.text.ends_with("_PAD"), "açılışta klavyenin tuşu yazıyor: %s" % label.text)
	await _button(JOY_BUTTON_START)
	check(await until(func() -> bool: return main.closet.visible, 2.0), "Menu tuşu yağmurlu geceyi geçmedi")
	await _press_in_menu(JOY_BUTTON_A)
	equal(_focused(), main.closet._done, "adın üstünde A'ya basınca seçilen")
	await _press_in_menu(JOY_BUTTON_A)
	check(not main.closet.visible and Save.cat_name != "", "gamepad'le kediye ad verilmedi")
	Save.wipe()
