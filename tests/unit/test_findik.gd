extends HouseCase
## Fındık ve kalpli kapısı: her odadaki yeri, patiyle çalınması, girip çıkması, kediyi gözetlemesi, duruşları, modelleri.

const CLOSED_ROOMS: Array[StringName] = [&"mutfak", &"banyo", &"yatak", &"gizli"]
## Yürünebilen zemin bu aralıkla yoklanır (metre).
const PACE := 0.10


## Kapının önünden (kapının eksenlerinde) dünyadaki nokta.
func _before(door: MouseDoor, away: float, aside := 0.0, height := 0.0) -> Vector3:
	return door.to_global(Vector3(aside, height, away))


## Yalnız kapıyı sınar: pati atılınca konuşma ekranı açılıp oyunu durdurmaz.
func _open_without_talk(rooms: Array[StringName] = []) -> void:
	await open_house(rooms)
	main.playing = false


func _part(owner: Node, name: String) -> Node3D:
	return owner.find_child(name, true, false)


## Kedinin zıplamadan, yerden varabildiği kareler; başlangıçtan dört yana yayılır.
func _floor_from(start: Vector3) -> Dictionary:
	var body := SphereShape3D.new()
	body.radius = 0.10
	var ask := PhysicsShapeQueryParameters3D.new()
	ask.shape = body
	ask.collision_mask = cat.collision_mask
	ask.exclude = [cat.get_rid()]
	var space := world.get_world_3d().direct_space_state
	var first := Vector2i(roundi(start.x / PACE), roundi(start.z / PACE))
	var free := {first: true}
	var edge: Array[Vector2i] = [first]
	var yard := Rect2i(-100, -90, 220, 130)
	while not edge.is_empty():
		var here: Vector2i = edge.pop_back()
		for way: Vector2i in [Vector2i.LEFT, Vector2i.RIGHT, Vector2i.UP, Vector2i.DOWN]:
			var next := here + way
			if free.has(next) or not yard.has_point(next):
				continue
			ask.transform = Transform3D(Basis(), Vector3(next.x * PACE, 0.135, next.y * PACE))
			free[next] = space.intersect_shape(ask, 1).is_empty()
			if free[next]:
				edge.append(next)
	return free


func test_every_room_has_his_door() -> void:
	await open_house(CLOSED_ROOMS)
	equal(house.mouse_doors.size(), House.NAMES.size(), "kalpli kapı sayısı")
	var space := world.get_world_3d().direct_space_state
	# Kedi minderinde uyanır; yürüyüş önünden başlar.
	var free := _floor_from(cat.global_position + Vector3(0.0, 0.0, -0.5))
	for room: StringName in House.NAMES:
		check(house.mouse_doors.has(room), "%s: kalpli kapı yok" % room)
		if not house.mouse_doors.has(room):
			continue
		var door := house.mouse_doors[room]
		equal(house.room_at(_before(door, 0.4)), room, "%s: kapı odaya bakmıyor" % room)
		equal(door.state, MouseDoor.State.HOME, "%s: başlangıçtaki durum" % room)
		check(not door.findik.visible, "%s: içerideki Fındık görünüyor" % room)

		# Sırtı duvara yaslı
		var ray := PhysicsRayQueryParameters3D.create(_before(door, 0.4, 0.0, 0.45), _before(door, -0.2, 0.0, 0.45), Layers.HOUSE)
		var wall := space.intersect_ray(ray)
		check(not wall.is_empty(), "%s: kapının arkasında duvar yok" % room)
		if wall:
			between(door.to_local(wall.position).z, -0.03, 0.03, "%s: duvarla arası" % room)

		# Önünde yarım metreye yarım metre boş zemin
		var box := BoxShape3D.new()
		box.size = Vector3(0.50, 0.22, 0.50)
		var ask := PhysicsShapeQueryParameters3D.new()
		ask.shape = box
		ask.transform = door.global_transform * Transform3D(Basis(), Vector3(0.0, 0.15, 0.36))
		ask.collision_mask = Layers.HOUSE | Layers.FURNITURE | Layers.ITEM | Layers.GRANNY
		ask.exclude = [cat.get_rid(), house.fixture(room, "FindikKapisi").get_rid()]
		for hit in space.intersect_shape(ask, 4):
			check(false, "%s: kapının önünde %s duruyor" % [room, (hit.collider as Node).name])

		# Kedi salondan yürüyerek önüne gelebilir
		var at := _before(door, 0.32)
		check(free.get(Vector2i(roundi(at.x / PACE), roundi(at.z / PACE)), false), "%s: kapının önüne yürünemiyor" % room)
		for spot: Node3D in house.rooms[room].get_node("Spots").get_children() if house.rooms[room].has_node("Spots") else []:
			var gap := (spot.global_position - _before(door, 0.1)) * Vector3(1, 0, 1)
			check(gap.length() > 0.6, "%s: Nine'nin %s durağına %.2f m" % [room, spot.name, gap.length()])


func test_a_paw_on_any_door_is_a_poke() -> void:
	await _open_without_talk(CLOSED_ROOMS)
	for room: StringName in House.NAMES:
		var door := house.mouse_doors[room]
		var pokes: Array[int] = [0]
		door.poked.connect(func() -> void: pokes[0] += 1)
		await stand(_before(door, 0.62), _before(door, 0.08, 0.0, 0.10))
		check(await walk_to(_before(door, 0.34), 2.0), "%s: kedi kapının dibine yürüyemedi: %s" % [room, door.to_local(cat.global_position)])
		await swat(_before(door, 0.08, 0.0, 0.10))
		equal(pokes[0], 1, "%s: kapıya bir pati" % room)
		check(door.state != MouseDoor.State.OUT, "%s: kapı çağrılmadan Fındık'ı çıkardı" % room)


func test_out_to_the_mat_and_home_again() -> void:
	await _open_without_talk()
	var door := house.mouse_doors[&"salon"]
	var findik := door.findik
	var leaf := _part(door, "kapak")
	var pokes: Array[int] = [0]
	door.poked.connect(func() -> void: pokes[0] += 1)
	await stand(_before(door, 0.42), _before(door, 0.1, 0.0, 0.1))
	door.come_out()
	equal(door.state, MouseDoor.State.OUT, "çağrılınca durum")
	await wait(0.9)
	check(findik.visible and findik.is_processing(), "çağrılan Fındık görünmüyor")
	between(door.to_local(findik.global_position).z, 0.13, 0.16, "paspastaki yeri")
	check(leaf.rotation.y < -1.5, "kapak açılmadı: %.2f" % leaf.rotation.y)
	equal(findik.pose, &"wave", "çıkınca duruşu")
	await wait(2.2)
	equal(findik.pose, &"idle", "el salladıktan sonra duruşu")

	# Dışarıdaki Fındık'a da pati atılır, kaçmaz.
	await swat(findik.global_position + Vector3.UP * 0.07)
	equal(pokes[0], 1, "Fındık'a bir pati")
	equal(door.state, MouseDoor.State.OUT, "patiden sonra durum")

	door.go_home()
	equal(door.state, MouseDoor.State.HOME, "gönderilince durum")
	check(await until(func() -> bool: return not findik.visible, 2.0), "Fındık içeri girmedi")
	await wait(1.2)
	between(leaf.rotation.y, -0.02, 0.0, "kapanan kapak")
	equal(door.state, MouseDoor.State.HOME, "girer girmez yine baktı")
	await stand(_before(door, 0.20, 0.0), _before(door, 0.1, 0.0, 0.1))
	check(not findik.visible, "içerideki Fındık görünüyor")

	# Yarı yolda söz değişse de sonuncusu olur.
	door.come_out()
	await wait(0.15)
	door.go_home()
	await wait(0.15)
	door.come_out()
	await wait(1.2)
	check(findik.visible, "geri çağrılan Fındık görünmüyor")
	check(leaf.rotation.y < -1.5, "geri çağrılınca kapak kapalı kaldı")
	door.come_out()
	door.go_home()
	door.go_home()
	check(await until(func() -> bool: return not findik.visible, 2.0), "ikinci kez içeri girmedi")


func test_he_peeks_at_a_cat_nearby() -> void:
	await open_house()
	var door := house.mouse_doors[&"salon"]
	var findik := door.findik
	await stand(_before(door, 2.2, 0.2), door.global_position)
	await wait(0.8)
	equal(door.state, MouseDoor.State.HOME, "uzaktaki kediyle durum")
	check(not findik.visible and not findik.is_processing(), "içerideki Fındık işlem harcıyor")

	await stand(_before(door, 0.9, 0.35), door.global_position)
	check(await until(func() -> bool: return door.state == MouseDoor.State.PEEKING, 1.0), "yaklaşan kediye bakmadı")
	await wait(1.2)
	check(findik.visible and findik.pose == &"peek", "başını uzatmadı")
	check(_part(door, "kapak").rotation.y < -0.9, "kapak aralanmadı")
	between(door.to_local(findik.global_position).z, 0.06, 0.08, "bakarkenki yeri")
	var to_cat := (cat.eye_position() - _part(findik, "bas").global_position).normalized()
	check(_part(findik, "bas").global_basis.z.normalized().dot(to_cat) > 0.88, "kediye bakmıyor")

	await stand(_before(door, 2.2, 0.2), door.global_position)
	check(await until(func() -> bool: return not findik.visible, 3.0), "kedi gidince içeri girmedi")
	equal(door.state, MouseDoor.State.HOME, "kedi gidince durum")
	await wait(1.5)
	check(not findik.is_processing(), "girdikten sonra da işlem harcıyor")

	# Duvarın öbür yanındaki kediyi görmez, hiç uyanmaz.
	await wait(MouseDoor.REST)
	await stand(_before(door, -0.75, 0.30), door.global_position)
	equal(house.room_at(cat.global_position), &"hol", "kedinin odası")
	await wait(1.0)
	equal(door.state, MouseDoor.State.HOME, "duvarın ardındaki kediyle durum")
	check(not door.is_processing(), "kedi başka odadayken kapı işlem harcıyor")


func test_the_balloon_calls_the_cat() -> void:
	await open_house([&"mutfak"])
	var door := house.mouse_doors[&"mutfak"]
	var balloon := _part(door, "balon")
	check(not balloon.visible, "söyleyeceği yokken balon görünüyor")
	door.alert = true
	await wait(1.5)
	check(balloon.visible, "balon belirmedi")
	check(not door.is_processing(), "kedi başka odadayken balon işlem harcıyor")
	await stand(_before(door, 1.8), door.global_position)
	await wait(0.4)
	check(door.is_processing(), "kedi odadayken balon zıplamıyor")
	var heights: Array[float] = []
	for i in 80:
		heights.append(balloon.position.y)
		await tree.physics_frame
	between(heights.max() - heights.min(), 0.015, 0.05, "balonun zıplayışı")
	door.come_out()
	await wait(1.2)
	check(not balloon.visible, "Fındık çıkınca balon kalkmadı")
	door.go_home()
	door.alert = false
	await wait(2.5)
	check(not balloon.visible, "söyleyeceği bitince balon kalkmadı")


func test_the_door_is_kind_to_the_cat() -> void:
	await open_house()
	var door := house.mouse_doors[&"salon"]
	# Dibindeki kediyi itmeden eşikte durur, kedi çekilince paspasa çıkar.
	await stand(_before(door, 0.22), _before(door, 0.0, 0.0, 0.1))
	var before := cat.global_position
	door.come_out()
	await wait(1.6)
	check(cat.global_position.distance_to(before) < 0.02, "çıkarken kediyi itti: %s" % (cat.global_position - before))
	check(door.to_local(door.findik.global_position).z < 0.11, "kedinin içine çıktı")
	await stand(_before(door, 0.8), _before(door, 0.0, 0.0, 0.1))
	await wait(1.6)
	between(door.to_local(door.findik.global_position).z, 0.13, 0.16, "kedi çekilince yeri")
	door.go_home()
	await wait(1.5)
	# Çatısına düşen kedi takılı kalmaz, önüne kayar.
	for aside: float in [-0.08, 0.0, 0.08]:
		cat.place(_before(door, 0.06, aside, 0.55))
		await wait(2.0)
		check(cat.global_position.y < 0.04, "kedi kapının çatısında kaldı: %s" % door.to_local(cat.global_position))


func test_every_pose_plays() -> void:
	var findik := Findik.new()
	world.add_child(findik)
	await wait(0.4)
	var hand := _part(findik, "kol_sag")
	var raised := {}
	for pose in Findik.POSES:
		findik.play(pose)
		findik.talking = pose == &"talk"
		await wait(1.0)
		equal(findik.pose, pose, "duruş")
		raised[pose] = -hand.global_basis.y.normalized().y
		for part: Node3D in findik.find_children("*", "Node3D", true, false):
			check(part.global_transform.is_finite(), "%s: %s bozuldu" % [pose, part.name])
			check(part.global_position.length() < 0.20, "%s: %s yerinden koptu" % [pose, part.name])
	check(raised[&"wave"] > 0.0 and raised[&"cheer"] > 0.0 and raised[&"idle"] < -0.4, "elleri kalkmıyor: %s" % raised)
	findik.play(&"wave", 0.4)
	await wait(0.6)
	equal(findik.pose, &"idle", "süresi dolunca duruş")

	var head := _part(findik, "bas")
	for at: Vector3 in [Vector3(-1.0, 0.3, 0.2), Vector3(0.6, 0.0, -1.0), Vector3(0.1, 0.5, 1.0)]:
		# Ara sıra defterine de bakar; o yüzden beklenir.
		findik.look_to(at)
		check(await until(func() -> bool: return head.global_basis.z.normalized().dot((at - head.global_position).normalized()) > 0.94, 4.0), "%s noktasına bakmıyor" % at)
		findik.point_to(at)
		check(await until(func() -> bool: return (-hand.global_basis.y).normalized().dot((at - hand.global_position).normalized()) > 0.94, 3.0), "%s noktasını göstermiyor" % at)
		findik.play(&"idle")
	findik.look_ahead()
	check(await until(func() -> bool: return head.global_basis.z.normalized().z > 0.96, 4.0), "önüne dönmedi")

	# Konuşma ekranı oyunu durdurur; Fındık yine canlıdır.
	findik.process_mode = Node.PROCESS_MODE_ALWAYS
	findik.talking = true
	tree.paused = true
	var before := head.global_transform
	for i in 40:
		await tree.process_frame
	check(not head.global_transform.is_equal_approx(before), "oyun dururken dondu")
	tree.paused = false


func test_models_are_light_and_painted() -> void:
	for job: Array in [
			[["res://assets/house/findik.glb"], 14000, 7, ["govde", "bas", "kulak_sag", "kulak_sol", "kapak_sag", "kapak_sol", "agiz", "kol_sag", "kol_sol", "ayak_sag", "ayak_sol", "kuyruk", "defter"]],
			[["res://assets/props/findik_kapisi.glb", "res://assets/house/findik_kapagi.glb"], 6000, 6, ["kapak", "fener", "paspas", "balon"]]]:
		var triangles := 0
		var names := {}
		var paints := {}
		for path: String in job[0]:
			var model := (load(path) as PackedScene).instantiate()
			world.add_child(model)
			for piece: MeshInstance3D in model.find_children("*", "MeshInstance3D", true, false):
				names[String(piece.name)] = true
				for i in piece.mesh.get_surface_count():
					triangles += (piece.mesh.surface_get_arrays(i)[Mesh.ARRAY_INDEX] as PackedInt32Array).size() / 3
					var paint := piece.mesh.surface_get_material(i) as BaseMaterial3D
					paints[paint.resource_name] = true
					# Renkler köşelerdedir; işareti düşen malzeme bembeyaz kalır.
					check(paint.vertex_color_use_as_albedo or paint.resource_name == "pirinc", "%s: %s köşe rengini kullanmıyor" % [path.get_file(), paint.resource_name])
		check(triangles <= int(job[1]), "%s: %d üçgen" % [job[0], triangles])
		check(paints.size() <= int(job[2]), "%s: %d malzeme" % [job[0], paints.size()])
		for name: String in job[3]:
			check(names.has(name), "%s: %s düğümü yok" % [job[0], name])


# --- Kıyafetleri ---

## Her düğüm adını taşıdığı parçaya takılır; renkler köşelerdedir, modeller hafiftir.
func test_every_outfit_fits_him() -> void:
	var findik := Findik.new()
	findik.follows_save = false
	world.add_child(findik)
	await wait(0.1)
	var ids: Array[StringName] = FindikLook.OUTFITS.keys()
	check(ids.size() >= 12, "yalnız %d kıyafeti var" % ids.size())
	for outfit in ids:
		var model := (load(FindikLook.MODEL % outfit) as PackedScene).instantiate()
		var triangles := 0
		var paints := {}
		for part in model.get_children():
			check(_part(findik, part.name) != null, "%s: farede %s diye bir parça yok" % [outfit, part.name])
		for piece: MeshInstance3D in model.find_children("*", "MeshInstance3D", true, false):
			for i in piece.mesh.get_surface_count():
				triangles += (piece.mesh.surface_get_arrays(i)[Mesh.ARRAY_INDEX] as PackedInt32Array).size() / 3
				var paint := piece.mesh.surface_get_material(i) as BaseMaterial3D
				paints[paint.resource_name] = true
				check(paint.vertex_color_use_as_albedo, "%s: %s köşe rengini kullanmıyor" % [outfit, paint.resource_name])
		check(triangles > 1000 and triangles <= 16000, "%s: %d üçgen" % [outfit, triangles])
		check(paints.size() <= 3, "%s: %d malzeme" % [outfit, paints.size()])
		model.free()


## Giyinince eskisinden hiçbir şey kalmaz; her duruşta hiçbir parça savrulmaz.
func test_he_changes_clothes_cleanly() -> void:
	var findik := Findik.new()
	findik.follows_save = false
	world.add_child(findik)
	await wait(0.1)
	var bare := findik.find_children("*", "", true, false).size()
	var first := 0
	for outfit: StringName in FindikLook.OUTFITS.keys() + [FindikLook.first_outfit()]:
		findik.wear(outfit)
		equal(findik.outfit, outfit, "giydiği")
		var now := findik.find_children("*", "", true, false).size()
		check(now > bare, "%s giyilmedi" % outfit)
		if first == 0:
			first = now
		elif outfit == FindikLook.first_outfit():
			equal(now, first, "aynı kıyafete dönünce parça sayısı")
		for pose in Findik.POSES:
			findik.play(pose)
			await wait(0.12)
		for piece: Node3D in findik.find_children("*", "VisualInstance3D", true, false):
			check(piece.global_transform.is_finite() and piece.global_position.distance_to(findik.global_position) < 0.35, "%s: %s savruldu, %s" % [outfit, piece.name, piece.global_position])


## Boya yalnız tüyünü değiştirir; kıyafetin tüylü yerleri aynı kalır.
func test_dye_colours_only_his_fur() -> void:
	var findik := Findik.new()
	findik.follows_save = false
	world.add_child(findik)
	await wait(0.1)
	findik.wear(&"ari")
	var furs := findik.find_children("*", "MultiMeshInstance3D", true, false)
	for coat in FindikLook.COATS:
		findik.dye(coat)
		var dyed := furs.filter(func(fur: MultiMeshInstance3D) -> bool: return fur.material_override != null)
		if coat == FindikLook.first_coat():
			equal(dyed.size(), 0, "kendi renginde boyalı parça")
			continue
		check(dyed.size() >= 3, "%s: yalnız %d parçası boyandı" % [coat, dyed.size()])
		check(dyed.size() < furs.size(), "%s: kıyafetinin tüyü de boyandı" % coat)
		for fur: MultiMeshInstance3D in dyed:
			equal((fur.material_override as ShaderMaterial).get_shader_parameter(&"dye"), FindikLook.COATS[coat][1], "%s boyası" % coat)
