extends TestCase
## Oyuncunun kedisinin gövdesi ve kıyafet dolabı.

const BODY := "res://game/player/cat_body.tscn"
const SLEEVE := "res://assets/cat/kostum_kol.glb"
const COSTUME_SLOTS: Array[StringName] = [&"hat", &"neck", &"clothes", &"glasses", &"back", &"tail", &"paws"]
const HOUSE_BUTTONS := 40
const DEAREST := 36


func _body() -> CatBody:
	var body: CatBody = (load(BODY) as PackedScene).instantiate()
	world.add_child(body)
	return body


## Kemiğin gövdeye göre yeri.
func _bone(body: CatBody, bone: String) -> Vector3:
	return body.to_local(body.skeleton.global_transform * body.skeleton.get_bone_global_pose(body.skeleton.find_bone(bone)).origin)


func _parts(body: CatBody) -> Array[Node]:
	return body.find_children("*", "MeshInstance3D", true, false)


# --- Görünüş ---

func test_look_starts_with_grey_tabby_and_no_costume() -> void:
	var look := CatLook.new()
	equal(look.picked(&"coat"), &"gri_tekir", "tüy")
	equal(look.picked(&"eyes"), &"yesil", "göz")
	for slot in COSTUME_SLOTS:
		equal(look.picked(slot), CatLook.NONE, slot)


func test_picking_tells_the_listeners() -> void:
	var look := CatLook.new()
	var calls := [0]
	look.changed.connect(func() -> void: calls[0] += 1)
	look.pick(&"hat", &"tac")
	equal(look.picked(&"hat"), &"tac", "seçilen şapka")
	equal(calls[0], 1, "haber sayısı")
	look.pick(&"hat", &"tac")
	equal(calls[0], 1, "aynı seçim yeniden haber vermemeli")


func test_look_survives_saving() -> void:
	for slot in CatLook.SLOTS:
		for id in CatLook.options(slot):
			var look := CatLook.new()
			look.pick(slot, id)
			# Kayıt dosyası JSON'dur; aynı yoldan geçsin.
			var saved: Dictionary = JSON.parse_string(JSON.stringify(look.to_dict()))
			var loaded := CatLook.new()
			loaded.from_dict(saved)
			equal(loaded.to_dict(), look.to_dict(), "%s / %s" % [slot, id])


func test_broken_save_falls_back_to_defaults() -> void:
	var clean := CatLook.new().to_dict()
	var broken: Array[Dictionary] = [
		{}, {"coat": "mor_kedi"}, {"coat": 7, "eyes": null, "hat": ["tac"], "neck": {}, "clothes": 1.5, "glasses": true},
		{"hat": "gri_tekir", "coat": "tac"}, {"bilinmeyen": "deger"}, {"coat": "yok", "eyes": "yok"},
	]
	for data in broken:
		var look := CatLook.new()
		look.pick(&"coat", &"siyam")
		look.pick(&"hat", &"fotr")
		look.from_dict(data)
		equal(look.to_dict(), clean, "bozuk kayıt %s" % data)


func test_there_is_enough_to_choose_from() -> void:
	var least := {&"coat": 24, &"eyes": 12, &"hat": 22, &"neck": 14, &"clothes": 19, &"glasses": 9, &"back": 7, &"tail": 5, &"paws": 6}
	for slot in CatLook.SLOTS:
		var ids := CatLook.options(slot)
		check(ids.size() >= least[slot], "%s için yalnızca %d seçenek var" % [slot, ids.size()])
		equal(ids.has(CatLook.NONE), slot in COSTUME_SLOTS, "%s boş bırakılabilir mi" % slot)
		var free := 0
		for id in ids:
			var cost := CatLook.price(slot, id)
			check(cost >= 0 and cost <= DEAREST and cost < HOUSE_BUTTONS, "%s / %s çok pahalı: %d" % [slot, id, cost])
			free += int(CatLook.is_open(slot, id, Vector2i.ZERO) and id != CatLook.NONE)
		check(free >= 2, "%s için baştan açık yalnızca %d seçenek var" % [slot, free])
	for i in 6:
		equal(CatLook.price(&"coat", CatLook.options(&"coat")[i]), 0, "ilk altı tüy bedava")


func test_every_option_has_a_title() -> void:
	var known := {}
	for path: String in ["res://game/ui/ceviri.csv", "res://game/ui/dolap.csv"]:
		var file := FileAccess.open(path, FileAccess.READ)
		while not file.eof_reached():
			known[file.get_csv_line()[0]] = true
	for slot in CatLook.SLOTS:
		for id in CatLook.options(slot):
			var key := CatLook.title_key(slot, id)
			check(known.has(key), "%s çevrilmemiş" % key)


func test_first_person_paws_match_the_coat() -> void:
	var known := {}
	for uniform: Dictionary in (load("res://game/player/fur.gdshader") as Shader).get_shader_uniform_list():
		known[uniform.name] = true
	for id in CatLook.options(&"coat"):
		var look := CatLook.new()
		look.pick(&"coat", id)
		var colors := look.paw_colors()
		check(colors.base_color is Color, "%s patisinin rengi yok" % id)
		equal(colors.keys(), CatLook.new().paw_colors().keys(), "%s: pati yeniden boyanınca eski tüyden ayar kalır" % id)
		for key: String in colors:
			check(known.has(key), "%s: fur.gdshader'da %s ayarı yok" % [id, key])


func test_only_long_sleeves_reach_the_paws() -> void:
	var look := CatLook.new()
	equal(look.sleeve_color(), null, "çıplak kol")
	for id: StringName in [&"kirmizi_kazak", &"lacivert_kazak", &"yagmurluk"]:
		look.pick(&"clothes", id)
		check(look.sleeve_color() is Color, "%s kolsuz" % id)
	for id: StringName in [&"cizgili_tisort", &"yelek", &"pelerin"]:
		look.pick(&"clothes", id)
		equal(look.sleeve_color(), null, "%s patiye inmez" % id)
	var sleeve := (load(SLEEVE) as PackedScene).instantiate()
	world.add_child(sleeve)
	var mesh: MeshInstance3D = sleeve.find_children("*", "MeshInstance3D", true, false)[0]
	equal(mesh.mesh.surface_get_material(0).resource_name, "renkli_mat", "kazak kolunun malzemesi")
	var box := mesh.get_aabb()
	# Pati ve bilekteki saat açıkta kalır, kol omza kadar örtülür (parmak yönü -Z).
	between(box.position.z, _watch_end(), _watch_end() + 0.010, "kolun ağzı")
	check(box.end.z > 0.45, "kol kısa kalıyor")


## Saatin kolda uzandığı yerin gerideki ucu.
func _watch_end() -> float:
	var end := 0.0
	var watch := (load("res://assets/house/kol_saati.glb") as PackedScene).instantiate()
	world.add_child(watch)
	for part: MeshInstance3D in watch.find_children("*", "MeshInstance3D", true, false):
		end = maxf(end, (part.transform * part.get_aabb()).end.z)
	return end


# --- Giyinme ---

func test_every_option_can_be_worn() -> void:
	var body := _body()
	var look := CatLook.new()
	for slot in CatLook.SLOTS:
		for id in CatLook.options(slot):
			look.pick(slot, id)
			body.wear(look)
			await tree.process_frame
			if slot not in COSTUME_SLOTS:
				continue
			var costume := body.skeleton.get_node_or_null(String(slot).to_pascal_case()) as MeshInstance3D
			equal(costume != null, id != CatLook.NONE, "%s / %s takıldı mı" % [slot, id])
			if costume:
				equal(costume.get_node(costume.skeleton), body.skeleton, "%s kedinin iskeletine bağlı değil" % id)
				_check_paint(costume, slot, id)


## Tabloda adı geçen her malzeme modelde bulunmalı, kumaşların hepsi boyanmış olmalı.
func _check_paint(costume: MeshInstance3D, slot: StringName, id: StringName) -> void:
	var names: Array[String] = []
	for i in costume.mesh.get_surface_count():
		var material_name := costume.mesh.surface_get_material(i).resource_name
		names.append(material_name)
		if material_name.begins_with("dokuma"):
			check(costume.get_active_material(i) is ShaderMaterial, "%s / %s: %s boyanmamış" % [slot, id, material_name])
	for material_name: String in CatLook.entry(slot, id).get("paint", {}):
		check(material_name in names, "%s / %s modelinde %s yok" % [slot, id, material_name])


func test_costumes_only_use_known_shader_settings() -> void:
	var known := {}
	for uniform: Dictionary in CatBody.CLOTH.get_shader_uniform_list():
		known[uniform.name] = true
	for slot in COSTUME_SLOTS:
		for id in CatLook.options(slot):
			var paints: Dictionary = CatLook.entry(slot, id).get("paint", {})
			for paint: Variant in paints.values():
				if paint is Dictionary:
					for key: String in paint.get("base", {}).merged(paint):
						check(key == "base" or known.has(key), "%s: cloth.gdshader'da %s ayarı yok" % [id, key])


func test_taking_off_a_costume_restores_the_fur() -> void:
	var body := _body()
	var look := CatLook.new()
	var bare := _parts(body).size()
	for pair: Array in [[&"hat", &"orgu_bere"], [&"neck", &"atki"], [&"clothes", &"yagmurluk"], [&"glasses", &"kalpli_gozluk"]]:
		look.pick(pair[0], pair[1])
	body.wear(look)
	# Her kostümün bir de gölge düşüren eşi vardır.
	equal(_parts(body).size(), bare + 8, "takılan parça")
	var shell: ShaderMaterial = body.fur.material_override
	check(shell.get_shader_parameter("clothed") and shell.get_shader_parameter("hat_radius") > 0.0, "kostümün altındaki tüy bastırılmamış")
	body.wear(CatLook.new())
	equal(_parts(body).size(), bare, "çıkarınca kalan parça")
	check(not shell.get_shader_parameter("clothed") and shell.get_shader_parameter("hat_radius") == 0.0, "tüy bastırılmış kaldı")


func test_layers_and_shadow_cover_every_part() -> void:
	var body := _body()
	body.set_layers(1 << 4)
	body.only_shadow(true)
	var look := CatLook.new()
	look.pick(&"hat", &"hasir_sapka")
	look.pick(&"clothes", &"pelerin")
	body.wear(look)
	var shadows := 0
	for part: MeshInstance3D in _parts(body):
		var casts := part.cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
		equal(part.layers, 1 if casts else 1 << 4, "%s katmanı" % part.name)
		if part.visible:
			check(casts, "%s görünüyor" % part.name)
			shadows += 1
	equal(shadows, 3, "gövde, şapka ve pelerin gölge düşürmeli")
	body.only_shadow(false)
	check(body.fur.visible and body.eyes.visible, "kedi yeniden görünmeli")
	check(_parts(body).any(func(part: MeshInstance3D) -> bool:
			return part.cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY), "görünen kedinin gölgesi yok")


## Kürk pahalıdır: 14 katman ve toplam 350 bin üçgen sınırı en ağır kostümle bile aşılmamalı.
func test_fur_stays_within_budget() -> void:
	var body := _body()
	var layers := 0
	var shell: Material = body.fur.material_override
	while shell:
		layers += 1
		shell = shell.next_pass
	check(layers <= 14, "%d katman" % layers)
	var look := CatLook.new()
	for slot in COSTUME_SLOTS:
		var heaviest := 0
		var pick := CatLook.NONE
		for id in CatLook.options(slot):
			look.pick(slot, id)
			body.wear(look)
			var node := body.skeleton.get_node_or_null(String(slot).to_pascal_case()) as MeshInstance3D
			if node and _triangles(node) > heaviest:
				heaviest = _triangles(node)
				pick = id
		look.pick(slot, pick)
	body.wear(look)
	var total := _triangles(body.fur) * (layers - 1)
	for part: MeshInstance3D in _parts(body):
		if not String(part.name).ends_with("Shadow"):
			total += _triangles(part)
	check(total <= 350_000, "en ağır kedide %d üçgen çiziliyor" % total)


func _triangles(part: MeshInstance3D) -> int:
	var total := 0
	for i in part.mesh.get_surface_count():
		total += (part.mesh as ArrayMesh).surface_get_array_index_len(i) / 3
	return total


# --- Duruşlar ---

func test_proportions() -> void:
	var body := _body()
	await wait(0.1)
	between(_bone(body, "eye_r").y, 0.23, 0.27, "göz yüksekliği")
	var tip := _bone(body, "ear_r").y + 0.050
	between(tip, 0.32, 0.36, "kulak ucu")
	for paw: String in ["paw_r", "paw_l", "toe_r", "toe_l"]:
		check(_bone(body, paw).y < 0.05, "%s yerde değil" % paw)
	check(_bone(body, "head").z < _bone(body, "hips").z, "kedi -Z'ye bakmalı")
	var middle := (_bone(body, "paw_r").z + _bone(body, "toe_r").z) / 2.0
	between(middle, -0.02, 0.02, "kök patilerin ortasında")


func test_every_pose_is_sound() -> void:
	var body := _body()
	for pose: StringName in CatBody.POSES:
		body.pose = pose
		for i in 90:
			await tree.process_frame
			for bone in body.skeleton.get_bone_count():
				var placed := body.skeleton.get_bone_global_pose(bone)
				if not placed.is_finite() or placed.origin.length() > 0.7:
					check(false, "%s duruşunda %s bozuk: %s" % [pose, body.skeleton.get_bone_name(bone), placed.origin])
					return
		_check_joints(body, pose)
		# Havada, kucakta ve duvarda kuyrukla ayaklar aşağı sarkar.
		if pose not in [&"leap", &"held", &"climb"]:
			for bone: String in ["paw_r", "paw_l", "toe_r", "toe_l", "tail4", "tail8", "head"]:
				check(_bone(body, bone).y > 0.0, "%s duruşunda %s yerin altında" % [pose, bone])


## Kemikler birbirinden kopmamalı, uzayıp kısalmamalı.
func _check_joints(body: CatBody, pose: StringName) -> void:
	for pair: Array in [["arm_r", "fore_r"], ["fore_r", "paw_r"], ["thigh_l", "shin_l"], ["shin_l", "foot_l"], ["neck", "head"], ["tail3", "tail4"]]:
		var a := body.skeleton.find_bone(pair[0])
		var b := body.skeleton.find_bone(pair[1])
		var rest := body.skeleton.get_bone_global_rest(a).origin.distance_to(body.skeleton.get_bone_global_rest(b).origin)
		var now := body.skeleton.get_bone_global_pose(a).origin.distance_to(body.skeleton.get_bone_global_pose(b).origin)
		between(now / rest, 0.97, 1.16, "%s duruşunda %s-%s arası" % [pose, pair[0], pair[1]])


func test_unknown_pose_means_standing() -> void:
	var body := _body()
	body.pose = &"uçan"
	body.settle()
	between(_bone(body, "eye_r").y, 0.23, 0.27, "göz yüksekliği")


func test_poses_blend_smoothly() -> void:
	var body := _body()
	await wait(0.1)
	body.pose = &"sit"
	var last := _bone(body, "chest")
	for i in 120:
		await tree.process_frame
		var now := _bone(body, "chest")
		check(now.distance_to(last) < 0.02, "gövde sıçradı")
		last = now
	check(_bone(body, "hips").y < 0.10, "kedi oturmadı")


## Yere basan pati, kedi ilerlerken kaymamalı.
func test_steps_match_the_speed() -> void:
	for speed: float in [0.6, 1.5, 2.1, 3.6]:
		var body := _body()
		body.speed = speed
		await wait(1.5)
		var step := 1.0 / Engine.physics_ticks_per_second
		var worst := 0.0
		var planted := 0
		var last := {}
		for i in 240:
			await tree.process_frame
			body.position.z -= speed * step
			for paw: String in ["paw_r", "paw_l", "toe_r", "toe_l"]:
				var at := body.to_global(_bone(body, paw))
				var low := at.y < body._rest[StringName(paw)].y + 0.0008
				if low and last.has(paw):
					planted += 1
					worst = maxf(worst, Vector2(at.x - last[paw].x, at.z - last[paw].z).length() / step)
				if low:
					last[paw] = at
				else:
					last.erase(paw)
		check(planted > 100, "%.1f m/s hızda pati yere basmıyor (%d)" % [speed, planted])
		check(worst < maxf(0.25, speed * 0.15), "%.1f m/s hızda pati %.2f m/s kayıyor" % [speed, worst])
		body.free()


func test_head_follows_the_target_within_limits() -> void:
	var body := _body()
	var head := body.skeleton.find_bone("head")
	for way: Vector3 in [Vector3(1, 0.3, -1), Vector3(-1, 0.3, -1), Vector3(0.2, 1.0, -1), Vector3(1, 0.2, 2)]:
		body.look_target = body.to_global(way)
		await wait(1.2)
		var facing := -body.skeleton.get_bone_global_pose(head).basis.z
		var yaw := rad_to_deg(facing.signed_angle_to(Vector3.FORWARD, Vector3.UP))
		check(absf(yaw) < 85.0, "baş çok dönüyor: %.0f" % yaw)
		if way.z < 0.0:
			check(signf(facing.x) == signf(way.x), "baş %s yönüne bakmıyor" % way)
	body.look_target = null
	await wait(1.2)
	var facing := -body.skeleton.get_bone_global_pose(head).basis.z
	check(facing.angle_to(Vector3.FORWARD) < deg_to_rad(12.0), "baş önüne dönmedi")


func test_cat_blinks_and_sleeps_with_closed_eyes() -> void:
	var body := _body()
	var most := 0.0
	for i in 120 * 8:
		await tree.process_frame
		most = maxf(most, body.fur.get("blend_shapes/shut"))
	check(most > 0.8, "sekiz saniyede hiç göz kırpmadı")
	body.pose = &"sleep"
	await wait(1.5)
	check(body.fur.get("blend_shapes/shut") > 0.95, "uyurken gözü açık")
