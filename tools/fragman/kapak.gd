extends "res://tools/fragman/cekim.gd"
## Mağaza sayfasının kapağını oyunun içinden çizer: önde suçlu kedi, arkada Nine, altta oyunun adı.
##
## Kullanım: DIL=tr godot --path . --windowed --resolution 1260x1000 --fixed-fps 60 \
##               --script res://tools/fragman/kapak.gd -- kapak <mutlak yol>.png
## Deneme: KARE=60,66,72 verilirse her kare ayrı dosyaya yazılır.
const ANGRY := {"smile": 0.0, "open": 0.0, "round": 0.0, "frown": 1.0, "brow": -0.010, "tilt": 36.0, "lid": 10.0}


func kapak() -> void:
	root.mode = Window.MODE_WINDOWED
	root.size = Vector2i(1260, 1000)
	await open(1, &"ogle", {"coat": "gri_tekir", "neck": "kirmizi_tasma"})
	nine_at(&"hol", "Door")
	main.nine.release(main)
	main.nine.global_position = Vector3(3.62, 0.0, 1.95)
	main.nine.reset_physics_interpolation()
	main.cat.place(Vector3(4.10, 0.02, 0.10), Vector3(0, 0, -1))
	film.fov = 50.0
	film.make_current()
	film.look_at_from_position(Vector3(4.12, 0.34, -5.2), Vector3(4.0, 0.62, 0.5))
	await go(0.5)
	main.nine.can_get_angry = true
	main.nine._start_chase()
	_title()
	# Yüze vuran hafif dolgu ışığı.
	var fill := OmniLight3D.new()
	fill.light_color = Color(1.0, 0.93, 0.84)
	fill.light_energy = 0.6
	fill.omni_range = 1.6
	fill.shadow_enabled = false
	film.add_child(fill)
	fill.position = Vector3(-0.18, 0.22, 0.05)
	var world: Environment = film.get_world_3d().environment
	world.tonemap_exposure *= 1.16
	world.adjustment_enabled = true
	world.adjustment_saturation = 1.12
	world.adjustment_contrast = 1.04
	await go(0.38)
	send("run", true)
	send("move_forward", true)
	var frames := (OS.get_environment("KARE") if OS.has_environment("KARE") else "49").split(",")
	for i in int(frames[-1]) + 1:
		main.cat.head.rotation.y = lerp_angle(main.cat.head.rotation.y, 0.0, 0.2)
		var cat: Vector3 = main.cat.global_position
		film.look_at_from_position(Vector3(4.03, 0.31, cat.z - 0.70), Vector3(3.99, 0.29, cat.z + 0.6))
		# Yarı kapalı göz: ne yaptığını bilen bir kedi.
		main.cat.body._blink_wait = 9.0
		main.cat.body._blink_time = 0.0115
		for part: String in ANGRY:
			main.nine.body._face[part] = ANGRY[part]
		await process_frame
		if str(i) in frames:
			await RenderingServer.frame_post_draw
			var path := OS.get_cmdline_user_args()[1]
			root.get_texture().get_image().save_png(path.replace(".png", "_%03d.png" % i) if frames.size() > 1 else path)


func _title() -> void:
	var layer := CanvasLayer.new()
	layer.layer = 20
	root.add_child(layer)
	var size := root.get_visible_rect().size
	var shade := TextureRect.new()
	var gradient := GradientTexture2D.new()
	gradient.gradient = Gradient.new()
	gradient.gradient.set_color(0, Color(0.13, 0.07, 0.05, 0.0))
	gradient.gradient.set_color(1, Color(0.13, 0.07, 0.05, 0.86))
	gradient.fill_from = Vector2(0, 0)
	gradient.fill_to = Vector2(0, 1)
	shade.texture = gradient
	shade.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	shade.position = Vector2(0, size.y * 0.58)
	shade.size = Vector2(size.x, size.y * 0.42)
	layer.add_child(shade)
	var label := Label.new()
	label.text = "GAME_TITLE_LINES"
	label.add_theme_font_override("font", load("res://game/ui/title_font.tres"))
	label.add_theme_font_size_override("font_size", roundi(size.y * 0.150))
	label.add_theme_constant_override("line_spacing", roundi(size.y * -0.055))
	label.add_theme_color_override("font_color", Color(1.0, 0.95, 0.86))
	label.add_theme_color_override("font_outline_color", Color(0.20, 0.10, 0.07))
	label.add_theme_constant_override("outline_size", roundi(size.y * 0.036))
	label.add_theme_color_override("font_shadow_color", Color(0.12, 0.06, 0.04, 0.55))
	label.add_theme_constant_override("shadow_offset_x", 0)
	label.add_theme_constant_override("shadow_offset_y", roundi(size.y * 0.010))
	label.add_theme_constant_override("shadow_outline_size", roundi(size.y * 0.050))
	label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	label.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	label.position = Vector2(0, size.y * 0.622)
	label.size = Vector2(size.x, size.y * 0.36)
	layer.add_child(label)
