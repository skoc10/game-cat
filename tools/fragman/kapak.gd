extends "res://tools/fragman/cekim.gd"
## Oyunun kapağını oyunun içinden çizer: önde fiyonklu kedi, arkasında onu kovalayan Pamuk Nine ile Mina.
## Oyunda ikisinden biri seçilir; kapakta tanışmak için yan yana dururlar.
##
## Kullanım: DIL=tr godot --path . --windowed --resolution 1260x1000 --fixed-fps 60 \
##               --script res://tools/fragman/kapak.gd -- kapak <mutlak yol>.png
##   kapak: 1260x1000, altında oyunun adı (tanıtım yazıları için, iki dilde)
##   sayfa: 2560x1440, yazısız ve kişiler sağda (tarayıcı sayfasının zemini; solunu sayfa kendi rengiyle örter)
## Oyunun sınıf adları burada yazılmaz: betik, oyunun ortak düğümlerinden önce derlenir.
const LOOK := {"coat": "gri_tekir", "eyes": "altin", "hat": "kocaman_fiyonk", "neck": "cingirakli_kurdele"}


func kapak() -> void:
	await _pose(Vector2i(1260, 1000), Vector3(-6.57, 0.02, 0.50), Vector3(-6.60, 0.34, 1.20), Vector3(-6.55, 0.215, -0.60), 64.0,
		Vector3(-5.80, 0.0, -1.36), Vector3(-7.22, 0.0, -1.16))
	_title()
	await _picture()


func sayfa() -> void:
	await _pose(Vector2i(2560, 1440), Vector3(-7.52, 0.02, -0.23), Vector3(-7.95, 0.33, 0.42), Vector3(-7.10, 0.655, -1.40), 59.0,
		Vector3(-6.30, 0.0, -0.74), Vector3(-6.80, 0.0, -1.20))
	await _picture()


## Kedi yerinde oturur, kişiler ona doğru koşar; kamera hepsine alçaktan bakar.
func _pose(size: Vector2i, cat: Vector3, eye: Vector3, aim_at: Vector3, fov: float, nine: Vector3, mina: Vector3) -> void:
	root.mode = Window.MODE_WINDOWED
	root.size = size
	await open(0, &"ogle", LOOK)
	nine_at(&"hol", "Door")
	main.nine.hide()
	main.cat.place(cat, eye - cat)
	main.cat.forced_pose = &"sit"
	var people := [_person(&"nine", nine, cat, &"chase", &"angry"), _person(&"mina", mina, cat, &"run", &"happy")]
	film.fov = fov
	film.make_current()
	film.look_at_from_position(eye, aim_at)
	# Seken ışık ancak birkaç saniyede oturur.
	await go(4.6)
	for body: Node3D in people:
		body._blink_in = 9.0
	main.cat.body._blink_wait = 9.0
	await go(0.4 + (OS.get_environment("KARE").to_float() if OS.has_environment("KARE") else 0.0) / 60.0)


func _person(who: StringName, at: Vector3, to: Vector3, action: StringName, mood: StringName) -> Node3D:
	var body: Node3D = load("res://game/nine/nine_body.tscn").instantiate()
	body.who = who
	main.add_child(body)
	body.position = at
	body.rotation.y = atan2(at.x - to.x, at.z - to.z)
	body.play(action)
	body.speed = 2.6
	body.mood = mood
	body.look_target = to + Vector3.UP * 0.2
	return body


func _picture() -> void:
	await go(0.05)
	await RenderingServer.frame_post_draw
	root.get_texture().get_image().save_png(OS.get_cmdline_user_args()[1])


## Ana menüdeki yazının aynısı, altındaki yumuşak pembe geçişle.
func _title() -> void:
	var layer := CanvasLayer.new()
	layer.layer = 20
	root.add_child(layer)
	var ui: GDScript = load("res://game/ui/ui.gd")
	var size := root.get_visible_rect().size
	var shade := TextureRect.new()
	var gradient := GradientTexture2D.new()
	gradient.gradient = Gradient.new()
	gradient.gradient.set_color(0, Color(1.0, 0.85, 0.91, 0.0))
	gradient.gradient.set_color(1, Color(1.0, 0.85, 0.91, 0.96))
	gradient.fill_from = Vector2(0, 0)
	gradient.fill_to = Vector2(0, 0.62)
	shade.texture = gradient
	shade.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	shade.position = Vector2(0, size.y * 0.56)
	shade.size = Vector2(size.x, size.y * 0.44)
	layer.add_child(shade)
	var label: Label = ui.label("GAME_TITLE_LINES", roundi(size.y * 0.140), ui.ROSE, true)
	label.add_theme_constant_override("line_spacing", roundi(size.y * -0.050))
	label.add_theme_color_override("font_outline_color", Color.WHITE)
	label.add_theme_constant_override("outline_size", roundi(size.y * 0.050))
	label.add_theme_color_override("font_shadow_color", Color(ui.PLUM, 0.24))
	label.add_theme_constant_override("shadow_offset_x", 0)
	label.add_theme_constant_override("shadow_offset_y", roundi(size.y * 0.012))
	label.add_theme_constant_override("shadow_outline_size", roundi(size.y * 0.056))
	label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	label.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	layer.add_child(label)
	label.position = Vector2(0, size.y * 0.612)
	label.size = Vector2(size.x, size.y * 0.36)
