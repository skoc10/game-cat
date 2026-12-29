extends HouseCase
## Kedinin oyuncakları görev olmadan da çalışır: top havuzu, trambolin, koşu tekeri, robot süpürge, piyano, çanlar.


func test_dive_into_the_ball_pool() -> void:
	await open_house()
	var heights: Array[float] = []
	house.pool.dived.connect(func(height: float) -> void: heights.append(height))
	var middle := house.pool.global_position
	cat.place(middle + Vector3(0.10, 1.40, 0.0))
	await wait(1.0)
	equal(heights.size(), 1, "havuza atlama sayısı")
	if heights:
		between(heights[0], 1.25, 1.42, "atlanan yükseklik")
	check(house.pool.is_cat_in(), "kedi havuzun içinde sayılmadı: %s" % (cat.global_position - middle))
	cat.place(middle + Vector3(1.2, 0.02, 0.0))
	await wait(0.2)
	check(not house.pool.is_cat_in(), "dışarıdaki kedi havuzda sayıldı")


func test_trampoline_throws_the_cat_higher_when_timed() -> void:
	await open_house()
	var heights: Array[float] = []
	house.trampoline.bounced.connect(func(height: float, _on_time: bool) -> void: heights.append(height))
	cat.place(house.trampoline.global_position + Vector3.UP * 0.9)
	await wait(1.6)
	check(heights.size() >= 2, "trambolin zıplatmadı: %s" % [heights])
	if heights.size() >= 2:
		check(heights[1] < heights[0], "tuşa basmadan sıçrayış büyüdü: %s" % [heights])
	heights.clear()
	cat.place(house.trampoline.global_position + Vector3.UP * 0.9)
	for i in 600:
		# Yüze değmeden az önce zıplama tuşuna basar.
		var height := cat.global_position.y - house.trampoline.global_position.y - Trampoline.SURFACE
		if cat.velocity.y < -0.5 and height < -cat.velocity.y * 0.10:
			send("jump", true)
		elif cat.velocity.y > 0.0:
			send("jump", false)
		await tree.physics_frame
	send("jump", false)
	check(heights.size() >= 3 and heights[-1] > heights[0] + 0.4, "zamanında basınca sıçrayış büyümedi: %s" % [heights])
	check(heights.max() < 2.1, "kedi tavana çarpacak: %s" % [heights])


func test_running_in_the_wheel() -> void:
	await open_house()
	var wheel := house.wheel
	cat.place(wheel.bottom() + Vector3.UP * 0.02, wheel.base.global_basis.x)
	await wait(0.2)
	send("move_forward", true)
	send("run", true)
	await wait(3.0)
	check(wheel.is_ridden, "kedi tekere girmedi: %s" % wheel.feet())
	between(wheel.speed, 3.0, 3.5, "koşarken tekerin hızı")
	between(wheel.distance, 5.0, 10.0, "üç saniyede koşulan yol")
	check(cat.global_position.distance_to(wheel.bottom()) < 0.08, "kedi tekerin dibinde durmuyor: %s" % (cat.global_position - wheel.bottom()))
	var before := cat.global_position.y
	await tap("jump", 0.2)
	between(cat.global_position.y - before, 0.12, 0.45, "tekerin içinde zıplama")
	send("move_forward", false)
	send("run", false)
	send("move_back", true)
	await wait(0.6)
	send("move_back", false)
	check(not wheel.is_ridden and not cat.riding, "geri tuşu tekerden çıkarmadı")
	equal(cat.leap_height, 1.15, "tekerden çıkınca zıplama yüksekliği")


func test_robot_goes_where_the_rider_looks() -> void:
	await open_house()
	var robot := house.robot
	var start := robot.base.global_position
	await stand(start + Vector3(0.0, 0.0, 0.42), start + Vector3.UP * 0.08)
	await swat(start + Vector3.UP * 0.08)
	check(robot.is_on, "pati robotu uyandırmadı")
	await wait(2.0)
	check(robot.base.global_position.distance_to(start) > 0.3, "robot kendi kendine gezmedi: %s" % robot.base.global_position)
	# Boş zemine götürülür: üstündeki kedi doğuya bakınca robot doğuya gider.
	robot.base.global_position = Vector3(-0.9, 0.0, 0.35)
	cat.place(Vector3(-0.9, Robot.TOP + 0.02, 0.35), Vector3(1.0, 0.0, 0.0))
	await wait(2.0)
	check(robot.is_ridden, "kedi robotun üstünde kalamadı: %s" % robot.feet())
	check(robot.base.global_position.x > 0.4, "robot kedinin baktığı yöne gitmedi: %s" % robot.base.global_position)
	between(cat.global_position.distance_to(robot.base.global_position), 0.0, 0.2, "kedinin robota uzaklığı")


func test_piano_plays_under_the_paws() -> void:
	await open_house()
	var heard: Array = []
	house.piano.played.connect(func(key: int, by_paw: bool) -> void: heard.append([key, by_paw]))
	var key := house.piano.keys[3]
	await stand(key.global_position + Vector3(0.42, 0.0, 0.0), key.center())
	await swat(key.center())
	check([3, true] in heard, "pati atınca çalan: %s" % [heard])
	heard.clear()
	cat.place(house.piano.keys[0].center() + Vector3.UP * 0.03)
	await wait(0.15)
	var last := house.piano.keys[7].center()
	await walk_to(last, 3.0)
	check(heard.size() >= 6 and heard.all(func(one: Array) -> bool: return not one[1]), "üstünde yürüyünce çalan tuşlar: %s" % [heard])


func test_bells_ring_and_swing() -> void:
	await open_house()
	var rung := [0]
	for bell in house.bells:
		bell.rung.connect(func(_one: Bell) -> void: rung[0] += 1)
	var bell := house.bells[1]
	var rest := bell.base.global_basis
	bell.base.take_swat(bell.base.center(), Vector3.BACK, Vector3(0.6, 0.0, -0.8))
	await wait(0.12)
	equal(rung[0], 1, "çalan çan")
	check(bell.base.global_basis.y.angle_to(rest.y) > 0.05, "çan sallanmadı")
	await wait(6.0)
	check(bell.base.global_basis.is_equal_approx(rest), "çan durulmadı")
