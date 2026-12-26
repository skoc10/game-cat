extends TestCase
## Nine'nin bedeni: iskelet, takma yerleri, hareketler, yüz ve ayakların yerle ilişkisi.

const BODY := "res://game/nine/nine_body.tscn"
const TICK := 1.0 / 60.0
const MOST_TRIANGLES := 45000
const MOST_MATERIALS := 14
## Hareketlerin denendiği hızlar (m/s).
const SPEEDS: Dictionary[StringName, float] = {&"walk": 0.85, &"run": 2.0, &"chase": 2.35, &"carry": 1.35}


## Bedeni kurar. Zamanı test ilerletir: her adım aynı uzunlukta olur, saniyeler anında geçer.
func _nine() -> NineBody:
	var nine: NineBody = (load(BODY) as PackedScene).instantiate()
	world.add_child(nine)
	nine.set_process(false)
	return nine


func _pass(nine: NineBody, seconds: float) -> void:
	for i in roundi(seconds / TICK):
		nine._advance(TICK)


func _skeleton(nine: NineBody) -> Skeleton3D:
	return nine.find_children("*", "Skeleton3D", true, false)[0]


func _bone(nine: NineBody, name: String) -> Transform3D:
	var skeleton := _skeleton(nine)
	return skeleton.get_bone_global_pose(skeleton.find_bone(name))


func _shape(nine: NineBody, name: String) -> float:
	var face: MeshInstance3D = nine.find_child("yuz", true, false)
	return face.get_blend_shape_value(face.find_blend_shape_by_name(name))


## Terliğin burnu ile topuğundan alçakta olanın yüksekliği.
func _lowest_sole(nine: NineBody) -> float:
	var low := INF
	for name: String in ["foot_r", "foot_l"]:
		var foot := _bone(nine, name)
		for tip: Vector3 in [Vector3(0, -0.085, -0.155), Vector3(0, -0.085, 0.075)]:
			low = minf(low, (foot * tip).y)
	return low


func test_skeleton_and_face_are_complete() -> void:
	var skeleton := _skeleton(_nine())
	var names: PackedStringArray = ["root", "hips", "spine", "chest", "neck", "head"]
	for part: String in ["shoulder", "upper_arm", "forearm", "hand", "thigh", "shin", "foot", "eye", "lid", "brow"]:
		names.append_array([part + "_l", part + "_r"])
	for name in names:
		check(skeleton.find_bone(name) >= 0, "%s kemiği yok" % name)
	var face: MeshInstance3D = skeleton.find_child("yuz", true, false)
	for name: String in ["smile", "open", "round", "frown"]:
		check(face.find_blend_shape_by_name(name) >= 0, "%s ağız biçimi yok" % name)


func test_model_stays_in_budget() -> void:
	var nine := _nine()
	var triangles := 0
	var materials := {}
	var box := AABB()
	for mesh: MeshInstance3D in nine.find_children("*", "MeshInstance3D", true, false):
		box = box.merge(mesh.get_aabb()) if mesh.skin else box
		for i in mesh.mesh.get_surface_count():
			triangles += (mesh.mesh as ArrayMesh).surface_get_array_index_len(i) / 3
			materials[mesh.mesh.surface_get_material(i)] = true
	check(triangles <= MOST_TRIANGLES, "%d üçgen, en çok %d olmalıydı" % [triangles, MOST_TRIANGLES])
	check(materials.size() <= MOST_MATERIALS, "%d malzeme, en çok %d olmalıydı" % [materials.size(), MOST_MATERIALS])
	between(box.end.y, 1.44, 1.56, "boy")


func test_every_action_moves_and_feet_stay_on_the_floor() -> void:
	var nine := _nine()
	for action in NineBody.LOOPS:
		nine.speed = SPEEDS.get(action, 0.0)
		nine.play(action)
		equal(nine.action, action, "süregelen hareket")
		_pass(nine, 0.6)
		var before := _bone(nine, "hand_r")
		var low := INF
		var moved := 0.0
		for i in roundi(6.0 / TICK):
			nine._advance(TICK)
			low = minf(low, _lowest_sole(nine))
			moved = maxf(moved, before.origin.distance_to(_bone(nine, "hand_r").origin))
			if not _bone(nine, "head").is_finite():
				check(false, "%s: %d. karede duruş bozuldu" % [action, i])
				break
		check(low > -0.03, "%s: ayak zeminin %.1f cm altına iniyor" % [action, -100.0 * low])
		check(moved > 0.001, "%s: hareketsiz duruyor" % action)


func test_one_shots_finish_and_return() -> void:
	var nine := _nine()
	var done: Array[StringName] = []
	nine.finished.connect(func(action: StringName) -> void: done.append(action))
	for base: StringName in [&"idle", &"knit", &"walk"]:
		nine.speed = SPEEDS.get(base, 0.0)
		nine.play(base)
		_pass(nine, 0.6)
		for action in NineBody.ONCES:
			done.clear()
			nine.once(action)
			var low := INF
			for i in roundi(NineBody.ONCES[action] / TICK) - 2:
				nine._advance(TICK)
				low = minf(low, _lowest_sole(nine))
			check(done.is_empty(), "%s erken bitti" % action)
			_pass(nine, 0.1)
			equal(done, [action] as Array[StringName], "%s bitince gelen haber" % action)
			equal(nine.action, base, "%s sonrası süregelen hareket" % action)
			check(low > -0.03, "%s (%s): ayak zeminin %.1f cm altına iniyor" % [action, base, -100.0 * low])
			check(_bone(nine, "head").is_finite(), "%s: duruş bozuldu" % action)
			_pass(nine, 0.3)


## Yerdeki ayak, beden ilerlerken dünyada olduğu yerde kalmalı.
func test_planted_feet_do_not_slide() -> void:
	var nine := _nine()
	for case: Array in [[&"walk", 0.4], [&"walk", 0.85], [&"walk", 1.35], [&"carry", 1.35], [&"run", 2.0], [&"chase", 2.35], [&"chase", 2.6]]:
		nine.play(case[0])
		nine.speed = case[1]
		_pass(nine, 1.0)
		var last := {}
		var slid := 0.0
		var planted := 0
		for i in roundi(3.0 / TICK):
			nine._advance(TICK)
			for name: String in ["foot_r", "foot_l"]:
				var foot := _bone(nine, name)
				# Tabanı yere yatık basan ayak.
				var flat := foot.origin.y < 0.0855 and foot.basis.y.y > 0.99995
				if flat and last.has(name):
					slid = maxf(slid, absf(foot.origin.z - last[name] - nine.speed * TICK))
					planted += 1
				if flat:
					last[name] = foot.origin.z
				else:
					last.erase(name)
		check(planted > 20, "%s %.2f m/s: ayak yere hiç tam basmıyor" % case)
		check(slid < 0.0006, "%s %.2f m/s: ayak karede %.1f mm kayıyor" % (case + [slid * 1000.0]))


func test_steps_are_heard() -> void:
	var nine := _nine()
	var steps := [0]
	nine.stepped.connect(func() -> void: steps[0] += 1)
	nine.play(&"walk")
	nine.speed = 0.85
	_pass(nine, 4.0)
	# 3.4 metrede, yaklaşık 30 cm'lik adımlarla.
	between(steps[0], 9, 14, "yürürken duyulan adım")
	nine.speed = 0.0
	steps[0] = 0
	_pass(nine, 1.0)
	equal(steps[0], 0, "dururken duyulan adım")
	nine.play(&"idle")
	nine.once(&"stomp")
	_pass(nine, 1.2)
	equal(steps[0], 1, "ayağını yere vurunca duyulan adım")


func test_sits_on_the_given_height() -> void:
	var nine := _nine()
	for action: StringName in [&"knit", &"doze", &"think"]:
		nine.play(action)
		for height: float in [0.44, 0.46, 0.50]:
			nine.seat_height = height
			_pass(nine, 0.6)
			# Kalça eklemi oturulan yerin on santim üstündedir.
			between(_bone(nine, "hips").origin.y - height, 0.095, 0.105, "%s: kalçanın oturulan yerden yüksekliği" % action)
			between(_lowest_sole(nine), -0.005, 0.03, "%s: tabanın yerden yüksekliği" % action)


func test_lies_on_the_bed() -> void:
	var nine := _nine()
	nine.play(&"sleep")
	_pass(nine, 1.0)
	# Kafanın ortası boyun ekleminin 13 cm üstündedir.
	check((_bone(nine, "head") * Vector3(0, 0.13, 0)).z > 0.4, "başı +Z yönünde değil")
	check(_bone(nine, "foot_r").origin.z < -0.4, "ayakları -Z yönünde değil")
	for name: String in ["head", "chest", "hips", "foot_l"]:
		between(_bone(nine, name).origin.y, 0.03, 0.35, "%s kemiğinin yataktan yüksekliği" % name)


func test_sockets_follow_the_body() -> void:
	var nine := _nine()
	nine.position = Vector3(1.0, 0.0, 2.0)
	nine.play(&"chase")
	nine.speed = 2.35
	_pass(nine, 0.6)
	await tree.process_frame
	await tree.process_frame
	for name: StringName in [&"right_hand", &"left_hand", &"lap", &"chest", &"head"]:
		check(nine.socket(name) != null, "%s takma yeri yok" % name)
	var place := nine.global_transform.affine_inverse()
	var hand := place * nine.socket(&"right_hand").global_position
	check(hand.distance_to(_bone(nine, "hand_r").origin) < 0.09, "sağ el takma yeri elde değil")
	check(hand.y > 0.9, "kovalarken süpürge kalkık değil: %.2f m" % hand.y)
	# Süpürgenin fırçası (-Y) yukarıda ve öndedir.
	var brush := -(place.basis * nine.socket(&"right_hand").global_basis.y)
	check(brush.y > 0.7 and brush.z < 0.0, "süpürgenin fırçası yukarı ve öne bakmıyor: %s" % brush)
	between((place * nine.socket(&"head").global_position).y, 1.15, 1.45, "baş takma yerinin yüksekliği")


func test_looks_at_the_target() -> void:
	var nine := _nine()
	_pass(nine, 0.5)
	# Sağında, yerdeki kedi.
	nine.look_target = Vector3(1.0, 0.25, -1.2)
	_pass(nine, 1.5)
	var way := -_bone(nine, "head").basis.z
	check(way.x > 0.35 and way.y < -0.15, "başını kediye çevirmedi: %s" % way)
	var gaze := -_bone(nine, "eye_r").basis.z
	check(gaze.angle_to(nine.look_target - _bone(nine, "eye_r").origin) < 0.25, "gözleri kediye bakmıyor")
	# Arkasındakine bakmak için boynunu burkmaz.
	nine.look_target = Vector3(0.1, 0.25, 2.0)
	_pass(nine, 2.0)
	var turn := _bone(nine, "chest").basis.get_rotation_quaternion().angle_to(_bone(nine, "head").basis.get_rotation_quaternion())
	check(turn < 1.3, "boynu %.0f derece dönüyor" % rad_to_deg(turn))
	nine.look_target = null
	_pass(nine, 1.5)
	check(_bone(nine, "head").basis.z.z > 0.9, "hedef kalkınca önüne dönmedi")


func test_face_follows_the_mood() -> void:
	var nine := _nine()
	var closed := {}
	for mood in NineBody.MOODS:
		nine.mood = mood
		_pass(nine, 1.5)
		# Göz kırpma ölçüyü bozmasın.
		nine._blink_in = 5.0
		_pass(nine, 0.4)
		closed[mood] = _bone(nine, "head").basis.get_rotation_quaternion().angle_to(_bone(nine, "lid_r").basis.get_rotation_quaternion())
		match mood:
			&"happy":
				check(_shape(nine, "smile") > 0.9, "mutluyken gülmüyor")
			&"angry":
				check(_shape(nine, "frown") > 0.9, "kızınca ağzı bükülmüyor")
			&"surprised":
				check(_shape(nine, "round") > 0.9, "şaşırınca ağzı açılmıyor")
	check(closed[&"asleep"] > 1.0, "uyurken gözleri kapanmıyor")
	check(closed[&"sleepy"] > closed[&"calm"] + 0.3, "uykuluyken göz kapakları inmiyor")
	nine.mood = &"calm"
	_pass(nine, 1.0)
	var widest := 0.0
	nine.talk(1.0)
	for i in roundi(1.0 / TICK):
		nine._advance(TICK)
		widest = maxf(widest, _shape(nine, "open"))
	check(widest > 0.4, "konuşurken ağzı açılmıyor")
	_pass(nine, 0.5)
	check(_shape(nine, "open") < 0.1, "susunca ağzı kapanmıyor")


func test_blinks_by_itself() -> void:
	var nine := _nine()
	var widest := 0.0
	var narrowest := INF
	for i in roundi(8.0 / TICK):
		nine._advance(TICK)
		var lid := _bone(nine, "head").basis.get_rotation_quaternion().angle_to(_bone(nine, "lid_l").basis.get_rotation_quaternion())
		widest = maxf(widest, lid)
		narrowest = minf(narrowest, lid)
	check(widest - narrowest > 0.8, "sekiz saniyede hiç göz kırpmadı")


func test_glasses_can_be_taken() -> void:
	var nine := _nine()
	var glasses: MeshInstance3D = nine.find_child("gozluk", true, false)
	check(glasses.visible, "gözlüğü yok")
	nine.wear_glasses(false)
	check(not glasses.visible, "gözlük alınınca görünmeye devam ediyor")
	nine.wear_glasses(true)
	check(glasses.visible, "gözlük geri gelmedi")


## Yakalanan kedi oyuncunun gözüdür: yerden kucağa kalkarken Nine'nin yüzünün içinden geçmemeli.
func test_caught_cat_stays_clear_of_the_face() -> void:
	var nine := _nine()
	for height: float in [0.0, 0.45, 0.88]:
		nine.play(&"idle")
		_pass(nine, 1.0)
		nine.reach_height = height
		nine.play(&"carry")
		nine.once(&"grab")
		nine._advance(TICK)
		var eye := nine.socket(&"chest").position
		between(eye.y - height, 0.15, 0.30, "%.2f m yükseklikteki kedinin ilk göz yüksekliği" % height)
		var nearest := INF
		var leap := 0.0
		for i in roundi(2.5 / TICK):
			nine._advance(TICK)
			var now := nine.socket(&"chest").position
			leap = maxf(leap, now.distance_to(eye))
			nearest = minf(nearest, now.distance_to(_bone(nine, "head") * Vector3(0.0, 0.145, -0.010)))
			eye = now
		check(nearest > 0.26, "%.2f m yükseklikten alırken kedi başın ortasına %.0f cm yaklaşıyor" % [height, nearest * 100.0])
		check(leap < 0.06, "%.2f m yükseklikten alırken kedi bir karede %.1f cm sıçrıyor" % [height, leap * 100.0])
		between(eye.y, 0.85, 1.05, "kucaktaki kedinin göz yüksekliği")
		between(eye.z, -0.42, -0.28, "kucaktaki kedinin göğüsten uzaklığı")


## Elinde süpürge yoksa dürtecek şey de yoktur: işaret parmağını sallar.
func test_poke_without_a_broom_wags_a_finger() -> void:
	var nine := _nine()
	var broom := Node3D.new()
	nine.socket(&"right_hand").add_child(broom)
	for holds: bool in [false, true]:
		broom.visible = holds
		nine.once(&"poke")
		_pass(nine, 0.5)
		var hand := _bone(nine, "hand_r").basis.get_rotation_quaternion()
		var index := hand.angle_to(_bone(nine, "index_tip_r").basis.get_rotation_quaternion())
		var others := hand.angle_to(_bone(nine, "tips_r").basis.get_rotation_quaternion())
		check(others > 1.5, "dürterken yumruğu kapalı değil")
		check(index > 1.5 if holds else index < 0.2, "süpürge %s: işaret parmağı %.0f derece bükülü" % ["varken" if holds else "yokken", rad_to_deg(index)])
		_pass(nine, 1.5)
