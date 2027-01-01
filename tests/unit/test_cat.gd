extends TestCase
## Kedinin gövdesi: hızlar, zıplama yükseklikleri, basamak, kenara tutunma, sinsice yürüme.


func _flat_speed(cat: Cat) -> float:
	return Vector2(cat.velocity.x, cat.velocity.z).length()


func test_eye_is_at_cat_height() -> void:
	var cat := await cat_on_floor()
	between(cat.camera.global_position.y, 0.24, 0.26, "göz yüksekliği")


func test_walk_run_and_sneak_speeds() -> void:
	var cat := await cat_on_floor()
	send("move_forward", true)
	await wait(0.5)
	between(_flat_speed(cat), cat.walk_speed * 0.97, cat.walk_speed * 1.03, "yürüme hızı")
	check(cat.velocity.z < 0.0, "ileri tuşu kediyi baktığı yöne götürmüyor")
	send("run", true)
	await wait(0.5)
	between(_flat_speed(cat), cat.run_speed * 0.97, cat.run_speed * 1.03, "koşma hızı")
	send("run", false)
	send("sneak", true)
	await wait(0.6)
	between(_flat_speed(cat), cat.sneak_speed * 0.95, cat.sneak_speed * 1.05, "sinsi yürüme hızı")
	send("move_forward", false)
	await wait(0.4)
	between(_flat_speed(cat), 0.0, 0.01, "tuş bırakılınca hız")


func _peak(cat: Cat, hold: float) -> float:
	send("jump", true)
	var peak := 0.0
	for i in 160:
		if i == roundi(hold * 120):
			send("jump", false)
		await tree.physics_frame
		peak = maxf(peak, cat.global_position.y)
	send("jump", false)
	return peak


func test_hop_and_leap_heights() -> void:
	var cat := await cat_on_floor()
	var last := 0.0
	for hold: float in [0.03, 0.08, 0.12, 0.20, 0.30]:
		var peak := await _peak(cat, hold)
		check(peak >= last - 0.01, "daha uzun basınca daha alçak zıpladı: %.2f sn, %.2f m" % [hold, peak])
		if hold < 0.1:
			between(peak, 0.50, 0.62, "dokunup bırakınca zıplama yüksekliği")
		last = peak
		await wait(0.2)
	between(await _peak(cat, 0.6), cat.leap_height - 0.04, cat.leap_height + 0.04, "basılı tut-zıpla yüksekliği")


## Kedi engele doğru yürürken zıplar; sonunda üstünde mi? only_leaping: yan yüzüne tutunup tırmandıysa sayılmaz.
func _gets_onto(height: float, hold: float, only_leaping := true) -> bool:
	var cat := await cat_on_floor()
	var climbed := [false]
	cat.climb.gripped.connect(func() -> void: climbed[0] = true)
	block(Vector3(1.6, height, 1.6), Vector3(0, height, -1.25))
	send("move_forward", true)
	await wait(0.12)
	send("jump", true)
	for i in 170:
		if i == roundi(hold * 120):
			send("jump", false)
		await tree.physics_frame
		if i > 20 and cat.is_on_floor() and cat.global_position.y > height - 0.02:
			return not (only_leaping and climbed[0])
	return false


func test_hop_reaches_a_chair() -> void:
	check(await _gets_onto(0.45, 0.04), "dokun-zıpla sandalyeye çıkarmadı")


func test_hop_does_not_reach_a_table() -> void:
	check(not await _gets_onto(0.90, 0.04), "dokun-zıpla konsola çıkardı; uzağa atlamanın anlamı kalmaz")


func test_leap_reaches_a_table() -> void:
	check(await _gets_onto(0.75, 0.5), "basılı tut-zıpla masaya çıkarmadı")


func test_leap_grabs_a_ledge_slightly_too_high() -> void:
	check(await _gets_onto(1.32, 0.5), "kedi yetişemediği kenara tutunup çıkamadı")


func test_leap_does_not_reach_a_high_shelf() -> void:
	check(not await _gets_onto(1.60, 0.5), "kedi tek atlayışta çok yükseğe çıktı")


func test_walks_over_small_steps() -> void:
	var cat := await cat_on_floor()
	block(Vector3(1.0, 0.07, 0.5), Vector3(0, 0.07, -0.7))
	send("move_forward", true)
	await wait(0.45)
	between(cat.global_position.y, 0.06, 0.08, "alçak basamağın üstünde olmalı")
	await wait(0.6)
	check(cat.global_position.z < -1.2 and cat.global_position.y < 0.01, "basamağı geçip inemedi: %s" % cat.global_position)


func test_a_step_does_not_slow_the_cat_or_jerk_the_camera() -> void:
	var cat := await cat_on_floor()
	Settings.camera_motion = false
	block(Vector3(1.0, 0.07, 0.8), Vector3(0, 0.07, -1.2))
	send("move_forward", true)
	await wait(0.3)
	var slowest := INF
	var biggest_jerk := 0.0
	var height := cat.camera.global_position.y
	for i in 100:
		await tree.process_frame
		slowest = minf(slowest, _flat_speed(cat))
		biggest_jerk = maxf(biggest_jerk, absf(cat.camera.global_position.y - height))
		height = cat.camera.global_position.y
	Settings.camera_motion = true
	check(cat.global_position.y > 0.05, "basamağa çıkmadı")
	check(slowest > cat.walk_speed * 0.8, "basamakta yavaşladı: %.2f m/sn" % slowest)
	check(biggest_jerk < 0.015, "kamera bir karede %.3f m zıpladı" % biggest_jerk)


func test_sneaks_under_low_furniture() -> void:
	var cat := await cat_on_floor()
	# Altında 23 santim boşluk olan bir konsol.
	block(Vector3(1.6, 0.4, 0.6), Vector3(0, 0.63, -0.9))
	send("move_forward", true)
	await wait(1.0)
	check(cat.global_position.z > -0.65, "ayakta giren kedi alçak yerin altına sığdı")
	send("sneak", true)
	await wait(0.9)
	check(cat.global_position.z < -0.75, "sinsice yürüyen kedi alttan giremedi: %s" % cat.global_position)
	send("sneak", false)
	await wait(0.1)
	check(cat.sneaking, "başının üstü kapalıyken ayağa kalktı")
	await wait(0.9)
	check(cat.global_position.z < -1.35 and not cat.sneaking, "alttan çıkınca ayağa kalkmadı: %s" % cat.global_position)


func test_looking_up_and_down_is_limited() -> void:
	var cat := await cat_on_floor()
	cat.turn(Vector2(0, 500))
	check(cat.camera.rotation_degrees.x <= cat.max_pitch + 0.01, "yukarı bakış sınırı aşıldı")
	cat.turn(Vector2(0, -1000))
	check(cat.camera.rotation_degrees.x >= -cat.max_pitch - 0.01, "aşağı bakış sınırı aşıldı")


func test_camera_motion_can_be_turned_off() -> void:
	var cat := await cat_on_floor()
	Settings.camera_motion = false
	send("move_forward", true)
	var low := INF
	var high := -INF
	for i in 120:
		await tree.process_frame
		low = minf(low, cat.camera.global_position.y)
		high = maxf(high, cat.camera.global_position.y)
	Settings.camera_motion = true
	# 2 milimetreye kadarı kedinin zemine yerleşme payı.
	between(high - low, 0.0, 0.003, "ayar kapalıyken kameranın düşey oynaması")
