extends TestCase
## Evdekilerin bedeni: iskelet, takma yerleri, hareketler, yüz ve ayakların yerle ilişkisi. Her test hem Nine hem Mina
## ile koşar.

const BODY := "res://game/nine/nine_body.tscn"
const TICK := 1.0 / 60.0
const MOST_TRIANGLES := 45000
const MOST_MATERIALS := 14
## Kişiye göre değişen ölçüler: boy, baş takma yerinin ve kucaktaki kedinin gözünün yüksekliği (en az, en çok; metre).
## Boya başa takılanlar da girer: en uzunları Nine'nin tavşan kulağı (1.58 m) ile Mina'nınki (1.66 m).
const TALL: Dictionary[StringName, Vector2] = {&"nine": Vector2(1.44, 1.59), &"mina": Vector2(1.50, 1.67)}
const HEAD: Dictionary[StringName, Vector2] = {&"nine": Vector2(1.15, 1.45), &"mina": Vector2(1.20, 1.50)}
const HELD: Dictionary[StringName, Vector2] = {&"nine": Vector2(0.85, 1.05), &"mina": Vector2(0.92, 1.14)}
## Kapanan göz kapağının döndüğü en az açı (radyan); Mina'nın gözü iri, kapağı kısa yoldan iner.
const SHUT: Dictionary[StringName, float] = {&"nine": 1.0, &"mina": 0.85}
## Hareketlerin denendiği hızlar (m/s).
const SPEEDS: Dictionary[StringName, float] = {&"walk": 0.85, &"run": 2.0, &"chase": 2.35, &"carry": 1.35}


## Denenen kişi; hata iletilerinin başına yazılır.
var _who: StringName = &"nine"


func check(condition: bool, message: String) -> void:
	super(condition, "%s: %s" % [_who, message])


## Bedeni kurar. Zamanı test ilerletir: her adım aynı uzunlukta olur, saniyeler anında geçer.
func _body(who: StringName) -> NineBody:
	_who = who
	var nine: NineBody = (load(BODY) as PackedScene).instantiate()
	nine.who = who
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


## Görünen parçaların, duruşa ve şekil anahtarlarına göre yerini almış bütün köşeleri (kökün uzayında).
func _skin(nine: NineBody) -> PackedVector3Array:
	var bones := _skeleton(nine)
	var place := nine.global_transform.affine_inverse() * bones.global_transform
	var points := PackedVector3Array()
	for part: MeshInstance3D in nine.find_children("*", "MeshInstance3D", true, false):
		if part.skin == null or not part.is_visible_in_tree():
			continue
		var binds: Array[Transform3D] = []
		for i in part.skin.get_bind_count():
			var bone := part.skin.get_bind_bone(i)
			if bone < 0:
				bone = bones.find_bone(part.skin.get_bind_name(i))
			binds.append(place * bones.get_bone_global_pose(bone) * part.skin.get_bind_pose(i))
		for surface in part.mesh.get_surface_count():
			var arrays := part.mesh.surface_get_arrays(surface)
			var rest: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
			var moved := rest.duplicate()
			var shapes := part.mesh.surface_get_blend_shape_arrays(surface)
			for shape in shapes.size():
				var share := part.get_blend_shape_value(shape)
				if absf(share) > 0.001:
					var to: PackedVector3Array = shapes[shape][Mesh.ARRAY_VERTEX]
					var from_rest: bool = (part.mesh as ArrayMesh).blend_shape_mode == Mesh.BLEND_SHAPE_MODE_NORMALIZED
					for i in rest.size():
						moved[i] += (to[i] - (rest[i] if from_rest else Vector3.ZERO)) * share
			var of: PackedInt32Array = arrays[Mesh.ARRAY_BONES]
			var weights: PackedFloat32Array = arrays[Mesh.ARRAY_WEIGHTS]
			var each := of.size() / rest.size()
			for i in rest.size():
				var at := Vector3.ZERO
				for k in range(i * each, (i + 1) * each):
					if weights[k] > 0.0:
						at += binds[of[k]] * moved[i] * weights[k]
				points.append(at)
	return points


func test_skeleton_and_face_are_complete() -> void:
	for who in NineLook.WHO:
		var skeleton := _skeleton(_body(who))
		var names: PackedStringArray = ["root", "hips", "spine", "chest", "neck", "head"]
		for part: String in ["shoulder", "upper_arm", "forearm", "hand", "thigh", "shin", "foot", "eye", "lid", "brow"]:
			names.append_array([part + "_l", part + "_r"])
		for name in names:
			check(skeleton.find_bone(name) >= 0, "%s kemiği yok" % name)
		var face: MeshInstance3D = skeleton.find_child("yuz", true, false)
		for name: String in ["smile", "open", "round", "frown"]:
			check(face.find_blend_shape_by_name(name) >= 0, "%s ağız biçimi yok" % name)


func test_model_stays_in_budget() -> void:
	for who in NineLook.WHO:
		var nine := _body(who)
		# Takımların ek parçaları aynı modelde durur; o an görünenler sayılır.
		for outfit in NineLook.OUTFITS[who].size():
			nine.outfit = outfit
			var triangles := 0
			var materials := {}
			var box := AABB()
			for mesh: MeshInstance3D in nine.find_children("*", "MeshInstance3D", true, false):
				if not mesh.is_visible_in_tree():
					continue
				box = box.merge(mesh.get_aabb()) if mesh.skin else box
				for i in mesh.mesh.get_surface_count():
					triangles += (mesh.mesh as ArrayMesh).surface_get_array_index_len(i) / 3
					materials[mesh.mesh.surface_get_material(i)] = true
			check(triangles <= MOST_TRIANGLES, "%d. takımda %d üçgen, en çok %d olmalıydı" % [outfit, triangles, MOST_TRIANGLES])
			check(materials.size() <= MOST_MATERIALS, "%d. takımda %d malzeme, en çok %d olmalıydı" % [outfit, materials.size(), MOST_MATERIALS])
			between(box.end.y, TALL[who].x, TALL[who].y, "%d. takımda boy" % outfit)
			check(box.end.y < WhoStage.PORTRAIT_TOP[who], "%d. takımın başındaki kart resmine sığmıyor: %.3f m" % [outfit, box.end.y])


func test_every_action_moves_and_feet_stay_on_the_floor() -> void:
	for who in NineLook.WHO:
		var nine := _body(who)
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
			# Yatakta dayanak zemin değil, durağın 2,7 cm altındaki yorgandır (battaniye.gd).
			var ground := -0.027 if action == &"sleep" else 0.0
			check(low > ground - 0.03, "%s: ayak dayanağının %.1f cm altına iniyor" % [action, 100.0 * (ground - low)])
			check(moved > 0.001, "%s: hareketsiz duruyor" % action)


func test_one_shots_finish_and_return() -> void:
	for who in NineLook.WHO:
		var nine := _body(who)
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
	for who in NineLook.WHO:
		var nine := _body(who)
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
	for who in NineLook.WHO:
		var nine := _body(who)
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
	for who in NineLook.WHO:
		var nine := _body(who)
		for action: StringName in [&"knit", &"doze", &"think"]:
			nine.play(action)
			for height: float in [0.44, 0.46, 0.50]:
				nine.seat_height = height
				_pass(nine, 0.6)
				# Kalça eklemi oturulan yerin on santim üstündedir.
				between(_bone(nine, "hips").origin.y - height, 0.095, 0.105, "%s: kalçanın oturulan yerden yüksekliği" % action)
				between(_lowest_sole(nine), -0.005, 0.03, "%s: tabanın yerden yüksekliği" % action)


func test_lies_on_the_bed() -> void:
	for who in NineLook.WHO:
		var nine := _body(who)
		nine.play(&"sleep")
		_pass(nine, 1.0)
		# Kafanın ortası boyun ekleminin 13 cm üstündedir.
		check((_bone(nine, "head") * Vector3(0, 0.13, 0)).z > 0.4, "başı +Z yönünde değil")
		check(_bone(nine, "foot_r").origin.z < -0.4, "ayakları -Z yönünde değil")
		for name: String in ["head", "chest", "hips", "foot_l"]:
			between(_bone(nine, name).origin.y, 0.03, 0.35, "%s kemiğinin yataktan yüksekliği" % name)
		# Yorganın üstü durağın 2,7 cm altındadır (battaniye.gd); gövde ona değer, havada durmaz.
		var low := INF
		for point in _skin(nine):
			if absf(point.z) < 0.15:
				low = minf(low, point.y)
		between(low, -0.055, -0.020, "gövdenin en alçak yeri")


func test_sockets_follow_the_body() -> void:
	for who in NineLook.WHO:
		var nine := _body(who)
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
		between((place * nine.socket(&"head").global_position).y, HEAD[who].x, HEAD[who].y, "baş takma yerinin yüksekliği")


func test_looks_at_the_target() -> void:
	for who in NineLook.WHO:
		var nine := _body(who)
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
	for who in NineLook.WHO:
		var nine := _body(who)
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
		check(closed[&"asleep"] > SHUT[who], "uyurken gözleri kapanmıyor: %.2f" % closed[&"asleep"])
		check(closed[&"sleepy"] > closed[&"calm"] + 0.28 * SHUT[who], "uykuluyken göz kapakları inmiyor: %.2f, sakinken %.2f" % [closed[&"sleepy"], closed[&"calm"]])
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
	for who in NineLook.WHO:
		var nine := _body(who)
		var widest := 0.0
		var narrowest := INF
		for i in roundi(8.0 / TICK):
			nine._advance(TICK)
			var lid := _bone(nine, "head").basis.get_rotation_quaternion().angle_to(_bone(nine, "lid_l").basis.get_rotation_quaternion())
			widest = maxf(widest, lid)
			narrowest = minf(narrowest, lid)
		check(widest - narrowest > 0.8 * SHUT[who], "sekiz saniyede hiç göz kırpmadı: %.2f" % (widest - narrowest))


func test_glasses_can_be_taken() -> void:
	for who in NineLook.WHO:
		var nine := _body(who)
		var glasses: MeshInstance3D = nine.find_child("gozluk", true, false)
		check(glasses.visible, "gözlüğü yok")
		nine.wear_glasses(false)
		check(not glasses.visible, "gözlük alınınca görünmeye devam ediyor")
		nine.wear_glasses(true)
		check(glasses.visible, "gözlük geri gelmedi")


## Yakalanan kedi oyuncunun gözüdür: yerden kucağa kalkarken Nine'nin yüzünün içinden geçmemeli.
func test_caught_cat_stays_clear_of_the_face() -> void:
	for who in NineLook.WHO:
		var nine := _body(who)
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
			between(eye.y, HELD[who].x, HELD[who].y, "kucaktaki kedinin göz yüksekliği")
			between(eye.z, -0.42, -0.28, "kucaktaki kedinin göğüsten uzaklığı")


## Elinde süpürge yoksa dürtecek şey de yoktur: işaret parmağını sallar.
func test_poke_without_a_broom_wags_a_finger() -> void:
	for who in NineLook.WHO:
		var nine := _body(who)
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


## Her takım yalnızca kendi parçalarını gösterir ve kumaşları kendi renklerine boyar.
func test_outfits_show_their_own_parts_and_colors() -> void:
	for who in NineLook.WHO:
		var nine := _body(who)
		var colors := {}
		for number in NineLook.OUTFITS[who].size():
			nine.outfit = number
			var worn := NineLook.outfit(who, number)
			for name in NineLook.parts(who):
				equal(nine.part(name).visible, name in worn.parts, "%s takımında %s görünüyor" % [worn.id, name])
			var dyes := []
			for name: String in worn.cloths:
				equal(nine.cloth(name).get_shader_parameter(&"dye_1"), worn.cloths[name].dyes[0], "%s takımında %s kumaşının rengi" % [worn.id, name])
				equal(nine.cloth(name).get_shader_parameter(&"pattern"), worn.cloths[name].get("print", NineLook.PLAIN), "%s takımında %s kumaşının deseni" % [worn.id, name])
				dyes.append(worn.cloths[name].dyes[0])
			check(not colors.has(dyes), "%s takımı bir başkasıyla aynı renkte" % worn.id)
			colors[dyes] = true
		equal(colors.size(), 10, "takım sayısı")


## Yastığa sığmayan şapkalar yatınca çıkar, altından topuz görünür; kalkınca geri gelir. Yumuşak olanlar başta kalır.
func test_stiff_hats_come_off_in_bed() -> void:
	var stiff := 0
	for who in NineLook.WHO:
		var nine := _body(who)
		for number in NineLook.OUTFITS[who].size():
			var worn := NineLook.outfit(who, number)
			nine.outfit = number
			nine.play(&"idle")
			_pass(nine, 1.5)
			var hats: Array = worn.parts.filter(func(name: String) -> bool: return name in NineLook.OFF_IN_BED)
			stiff += hats.size()
			for pose: StringName in [&"idle", &"sleep", &"idle"]:
				nine.play(pose)
				_pass(nine, 2.5)
				for name in NineLook.parts(who):
					var wanted: bool = name in worn.parts
					if pose == &"sleep" and hats:
						wanted = name == "topuz" or (wanted and name not in hats)
					equal(nine.part(name).visible, wanted, "%s takımında, %s sırasında %s" % [worn.id, pose, name])
		# Yatarken üstü değişse de kural bozulmaz.
		nine.play(&"sleep")
		_pass(nine, 2.5)
		for number in NineLook.OUTFITS[who].size():
			nine.outfit = number
			for name: String in NineLook.outfit(who, number).parts:
				equal(nine.part(name).visible, name not in NineLook.OFF_IN_BED, "yatarken giyilen %d. takımda %s" % [number, name])
	equal(stiff, NineLook.OFF_IN_BED.size(), "yatınca çıkan şapka sayısı")


## Sallanan sandalyede Nine örgü örer, Mina konsoluyla oynar; başka işte elleri boştur.
func test_hands_are_busy_only_in_the_rocking_chair() -> void:
	for who in NineLook.WHO:
		var nine := _body(who)
		nine.play(&"knit")
		_pass(nine, 1.0)
		check(nine._knitting.all(func(one: MeshInstance3D) -> bool: return one.visible), "otururken eli boş")
		var hands := (_bone(nine, "hand_r").origin + _bone(nine, "hand_l").origin) / 2.0
		check(nine._knitting[-1].position.distance_to(hands) < 0.16, "elindeki şey ellerinden uzakta: %.2f m" % nine._knitting[-1].position.distance_to(hands))
		if who == &"mina":
			# Ekran (+Z) yüzüne dönük durur.
			var toy := nine._knitting[-1].transform
			var way := _bone(nine, "head") * Vector3(0.0, 0.11, -0.1) - toy.origin
			check(toy.basis.z.angle_to(way) < 0.35, "konsolun ekranı yüzüne bakmıyor")
		nine.play(&"idle")
		_pass(nine, 1.0)
		check(not nine._knitting.any(func(one: MeshInstance3D) -> bool: return one.visible), "ayaktayken elinde kaldı")


## Mina'nın tokası düşünce kâkülü gözünün önüne iner, geri takılınca kalkar.
func test_a_lost_clip_drops_the_fringe() -> void:
	var mina := _body(&"mina")
	var fringe: MeshInstance3D = mina.find_child("kakul", true, false)
	var fallen := fringe.find_blend_shape_by_name("fallen")
	check(fallen >= 0, "kâkülün düşmüş biçimi yok")
	_pass(mina, 0.2)
	equal(fringe.get_blend_shape_value(fallen), 0.0, "tokalıyken düşen kâkül")
	mina.wear_glasses(false)
	_pass(mina, 0.2)
	equal(fringe.get_blend_shape_value(fallen), 1.0, "tokasızken düşen kâkül")
	mina.wear_glasses(true)
	_pass(mina, 0.2)
	equal(fringe.get_blend_shape_value(fallen), 0.0, "toka geri takılınca düşen kâkül")


## Kişi değişince elindeki süpürge, takma yerleri ve tokasızlığı yeni bedene geçer.
func test_the_other_person_takes_over_what_was_held() -> void:
	var nine := _body(&"nine")
	var broom := Node3D.new()
	var hand := nine.socket(&"right_hand")
	hand.add_child(broom)
	nine.play(&"sweep")
	nine.wear_glasses(false)
	_pass(nine, 0.5)
	for who: StringName in [&"mina", &"nine"]:
		_who = who
		nine.who = who
		nine.outfit = 2
		_pass(nine, 0.5)
		check(nine.socket(&"right_hand") == hand and broom.get_parent() == hand, "süpürge elinden düştü")
		check(_skeleton(nine).is_ancestor_of(hand), "takma yeri eski bedende kaldı")
		equal(nine.find_children("*", "Skeleton3D", true, false).size(), 1, "bedendeki iskelet")
		equal(nine.action, &"sweep", "süregelen hareket")
		check(not nine.part("gozluk").visible, "kayıp gözlük kendiliğinden geri geldi")
		for part: String in NineLook.outfit(who, 2).parts:
			check(nine.part(part).visible, "takımın %s parçası yeni bedende görünmüyor" % part)


## Nine öne eğik ve ağırdır; Mina dik durur, yürürken yaylanır.
func test_mina_stands_straight_and_walks_with_a_spring() -> void:
	var lean := {}
	var bounce := {}
	for who in NineLook.WHO:
		var nine := _body(who)
		_pass(nine, 1.0)
		var back := _bone(nine, "head").origin - _bone(nine, "hips").origin
		lean[who] = rad_to_deg(atan2(-back.z, back.y))
		nine.play(&"walk")
		nine.speed = 0.85
		_pass(nine, 1.0)
		var low := INF
		var high := -INF
		for i in roundi(3.0 / TICK):
			nine._advance(TICK)
			low = minf(low, _bone(nine, "hips").origin.y)
			high = maxf(high, _bone(nine, "hips").origin.y)
		bounce[who] = high - low
	check(lean[&"mina"] < lean[&"nine"] - 3.0, "Mina dik durmuyor: %.1f derece, Nine %.1f" % [lean[&"mina"], lean[&"nine"]])
	check(bounce[&"mina"] > bounce[&"nine"] * 1.2, "Mina yürürken sekmiyor: %.1f cm, Nine %.1f" % [bounce[&"mina"] * 100.0, bounce[&"nine"] * 100.0])
