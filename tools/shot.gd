extends SceneTree
## Bir sahnenin ekran görüntüsünü alır. Işık dolaylı aydınlatmayla oturana kadar bekler.
## Kullanım: godot --path . --windowed --resolution 1600x900 --script res://tools/shot.gd -- <sahne> <çıktı.png>

const SETTLE_FRAMES := 90


func _initialize() -> void:
	_shoot.call_deferred()


func _shoot() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size() != 2:
		printerr("Kullanım: ... --script res://tools/shot.gd -- <sahne> <çıktı.png>")
		quit(1)
		return
	var scene := load(args[0]) as PackedScene
	if scene == null:
		printerr("Sahne açılamadı: ", args[0])
		quit(1)
		return
	root.add_child(scene.instantiate())
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	for i in SETTLE_FRAMES:
		await process_frame
	await RenderingServer.frame_post_draw
	var result := root.get_texture().get_image().save_png(args[1])
	print("görüntü: ", args[1], " (", error_string(result), ")")
	quit(0 if result == OK else 1)
