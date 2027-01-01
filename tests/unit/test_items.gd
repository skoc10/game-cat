extends TestCase
## Eşyalar: hepsi doğru kurulmuş mu, ne zaman kırılır, parçalar ne olur?

const FOLDER := "res://assets/props/"
## Yerde kendi ekseninde dönebilen yatık eşyalar ile yuvarlanabilen patlamış mısır.
const LYING: Array[String] = ["havuc", "sise_gemi", "oklava", "limon", "muz", "salatalik", "oyuncak_balik", "semsiye_acik", "misir"]
## Görevlerin havada, oyuncakların duvarda gösterdiği parçalar; bir yere konmazlar, bu yüzden dik durmaları beklenmez.
const AIRBORNE: Array[String] = ["balon", "madalya", "yildiz_para", "cilek_yari", "elma_yari", "karpuz_yari", "limon_yari", "portakal_yari",
		"ugur_bocegi", "ugur_kanadi", "guguk_kapagi", "guguk_kusu", "guguk_sarkaci"]


func _names() -> PackedStringArray:
	var names: PackedStringArray = []
	for file in ResourceLoader.list_directory(FOLDER):
		if file.ends_with(".glb") and not file.contains("_parcalar"):
			names.append(file.get_basename())
	return names


func test_every_prop_has_shape_and_sounds() -> void:
	for name in _names():
		var node := prop(name, Vector3.UP * 5.0)
		check(node is PhysicsBody3D, "%s: fizik nesnesi değil" % name)
		check(not node.find_children("Shape*", "CollisionShape3D").is_empty(), "%s: çarpışma biçimi yok" % name)
		var stuff: StringName = node.get_meta("stuff", &"")
		check(Sfx.has(stuff + "_vur"), "%s: '%s' malzemesinin çarpma sesi yok" % [name, stuff])
		if node is Item and node.break_speed > 0.0:
			check(Sfx.has(stuff + "_kir"), "%s: kırılma sesi yok" % name)
			check(ResourceLoader.exists(node.pieces_path), "%s: parça dosyası yok" % name)
		node.free()


func test_items_stand_still_where_they_are_put() -> void:
	floor_plane()
	var items: Array[Item] = []
	for name in _names():
		var node := prop(name, Vector3(items.size() % 12 * 1.1 - 6.0, 0.001, items.size() / 12 * 1.1 - 6.0))
		if node is Item and not node.hung and node.kind not in AIRBORNE:
			items.append(node)
		else:
			node.free()
	check(items.size() > 70, "yalnızca %d hareketli eşya denendi" % items.size())
	await wait(2.5)
	for item in items:
		check(item.global_basis.y.y > 0.995 or item.kind in LYING, "%s kendiliğinden devrildi" % item.name)
		check(absf(item.global_position.y) < 0.013, "%s yere oturmuyor: %.3f" % [item.name, item.global_position.y])
		check(item.sleeping, "%s iki saniye sonra hâlâ kımıldıyor" % item.name)


## Eşya bu yükseklikten bırakılınca kırılıyor mu?
func _breaks(name: String, height: float, onto := "") -> bool:
	floor_plane()
	var top := 0.0
	if onto:
		var under := prop(onto, Vector3.ZERO)
		top = under.box.end.y if under is Item else 0.01
		await wait(0.2)
	var item: Item = prop(name, Vector3(0.05, top + height, 0.0))
	var broken := [false]
	item.broken.connect(func(_item: Item) -> void: broken[0] = true)
	await wait(1.2)
	for child in world.get_children():
		child.queue_free()
	await wait(0.02)
	return broken[0]


func test_fragile_things_break_from_table_height() -> void:
	for name: String in ["bardak", "kupa", "tabak", "kase", "vazo_uzun", "vazo_yuvarlak", "sise", "saksi"]:
		check(await _breaks(name, 0.75), "%s masadan düşünce kırılmadı" % name)


func test_fragile_things_survive_a_small_drop() -> void:
	for name: String in ["bardak", "kupa", "tabak", "kase", "vazo_uzun", "vazo_yuvarlak", "sise", "saksi"]:
		check(not await _breaks(name, 0.12), "%s kedinin ağzından düşünce kırıldı" % name)


func test_soft_landing_protects() -> void:
	check(not await _breaks("bardak", 0.75, "minder"), "bardak mindere düştü ama kırıldı")
	check(not await _breaks("kupa", 0.45, "hali"), "kupa sandalyeden halıya düştü ama kırıldı")


func test_toppling_on_a_table_does_not_break() -> void:
	floor_plane()
	var glass: Item = prop("bardak", Vector3.ZERO)
	await wait(0.1)
	glass.angular_velocity = Vector3(12, 0, 0)
	glass.linear_velocity = Vector3(0, 0, 0.7)
	await wait(1.0)
	check(is_instance_valid(glass), "olduğu yerde devrilen bardak kırıldı")
	if is_instance_valid(glass):
		check(glass.global_basis.y.y < 0.5, "bardak devrilmedi, test bir şey denemiyor")


func test_a_book_dropped_on_a_glass_breaks_it() -> void:
	floor_plane()
	var glass: Item = prop("bardak", Vector3.ZERO)
	var broken := [false]
	glass.broken.connect(func(_item: Item) -> void: broken[0] = true)
	await wait(0.1)
	prop("kitap_kalin", Vector3(0.0, 0.8, 0.0))
	await wait(0.8)
	check(broken[0], "üstüne kitap düşen bardak kırılmadı")


func test_pieces_fall_and_settle() -> void:
	floor_plane()
	Debris.clear()
	prop("vazo_uzun", Vector3.UP * 0.8)
	await wait(0.6)
	check(Debris.count() >= 12, "vazodan %d parça çıktı" % Debris.count())
	await wait(3.0)
	for piece in Debris._alive:
		between(piece.global_position.y, -0.01, 0.12, "yerdeki parçanın yüksekliği")
		check(piece.global_position.length() < 2.5, "parça çok uzağa saçıldı: %.1f m" % piece.global_position.length())


func test_debris_is_limited() -> void:
	floor_plane()
	Debris.clear()
	for i in 14:
		prop("vazo_uzun", Vector3(i * 0.4 - 2.8, 0.8, 0.0))
	await wait(1.5)
	between(Debris.count(), 60, Debris.LIMIT, "ortadaki kırık parça sayısı")


func test_colour_varieties_do_not_affect_each_other() -> void:
	var red: Item = (load(FOLDER + "kupa.glb") as PackedScene).instantiate()
	var blue: Item = (load(FOLDER + "kupa.glb") as PackedScene).instantiate()
	red.tint = Color.RED
	blue.tint = Color.BLUE
	world.add_child(red)
	world.add_child(blue)
	check(_tint_of(red).is_equal_approx(Color.RED), "kırmızı kupa kırmızı değil")
	check(_tint_of(blue).is_equal_approx(Color.BLUE), "mavi kupa mavi değil")


func _tint_of(item: Item) -> Color:
	var mesh: MeshInstance3D = item.find_children("*", "MeshInstance3D", true, false)[0]
	for i in mesh.mesh.get_surface_count():
		var used := mesh.get_surface_override_material(i) as StandardMaterial3D
		if used:
			return used.albedo_color
	return Color.BLACK
