extends SceneTree
## Tanıtım videosunun yazılarını oyunun kendi yazı tipiyle saydam resimlere çizer; tools/fragman/kur.sh çağırır.
##
## Kullanım: godot --path . --script res://tools/fragman/yazilar.gd -- <mutlak klasör>

const SIZE := Vector2i(1920, 1080)
const CREAM := Color(0.99, 0.96, 0.90)
const INK := Color(0.16, 0.09, 0.07)

## ad: [türkçe, ingilizce, boy, dikey yer (0 üst, 1 alt)]
const TEXTS := {
	"yagmur": ["Yağmurlu bir gece, kapıda bir kedi…", "One rainy night, a cat at the door…", 68, 0.87],
	"sabah": ["Pamuk Nine onu içeri aldı.", "Nana Cotton let it in.", 68, 0.87],
	"fincan": ["Keşke almasaydı.", "She really shouldn't have.", 84, 0.87],
	"ev": ["Koca bir ev, yüzlerce eşya", "A whole house full of things to knock over", 68, 0.87],
	"lokma": ["Suç ortağın: Balık Lokma", "Your partner in crime: Morsel the fish", 68, 0.87],
	"gorev": ["Görevler kol saatine gelir", "Missions arrive on your watch", 68, 0.87],
	"mini": ["Mini oyunlar", "Mini games", 78, 0.87],
	"kovala": ["Yakalanırsan…", "Get caught…", 78, 0.87],
	"sepet": ["…doğru çamaşır sepetine!", "…and it's the laundry basket!", 78, 0.87],
	"kucak": ["Neyse ki seni çok seviyor.", "Luckily, she adores you.", 68, 0.87],
	"dolap": ["Kedini giydir", "Dress up your cat", 78, 0.87],
	"kapi": ["Peki bu kapının ardında ne var?", "But what is behind this door?", 68, 0.87],
	"son": ["Tamamen ücretsiz  ·  Reklam yok  ·  Mac", "Completely free  ·  No ads  ·  Mac", 46, 0.90],
}


func _initialize() -> void:
	DisplayServer.window_set_flag(DisplayServer.WINDOW_FLAG_NO_FOCUS, true)
	_run.call_deferred()


func _run() -> void:
	var folder: String = OS.get_cmdline_user_args()[0]
	DirAccess.make_dir_recursive_absolute(folder)
	var font: Font = load("res://game/ui/title_font.tres")
	for name: String in TEXTS:
		var line: Array = TEXTS[name]
		for language in 2:
			var view := SubViewport.new()
			view.size = SIZE
			view.transparent_bg = true
			view.disable_3d = true
			view.render_target_update_mode = SubViewport.UPDATE_ALWAYS
			root.add_child(view)
			var label := Label.new()
			label.text = line[language]
			label.add_theme_font_override("font", font)
			label.add_theme_font_size_override("font_size", line[2])
			label.add_theme_color_override("font_color", CREAM)
			label.add_theme_color_override("font_outline_color", INK)
			label.add_theme_constant_override("outline_size", 16)
			label.add_theme_color_override("font_shadow_color", Color(INK, 0.45))
			label.add_theme_constant_override("shadow_offset_x", 0)
			label.add_theme_constant_override("shadow_offset_y", 6)
			label.add_theme_constant_override("shadow_outline_size", 26)
			label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
			label.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
			label.size = Vector2(SIZE.x, 160)
			label.position = Vector2(0, SIZE.y * float(line[3]) - 80)
			view.add_child(label)
			for i in 3:
				await process_frame
			RenderingServer.force_draw(false)
			var width := font.get_string_size(line[language], HORIZONTAL_ALIGNMENT_LEFT, -1, line[2]).x
			if width > SIZE.x - 160:
				printerr("SIĞMIYOR: %s (%d piksel)" % [line[language], width])
			view.get_texture().get_image().save_png("%s/%s_%s.png" % [folder, name, ["tr", "en"][language]])
			view.queue_free()
	print("yazılar hazır: ", TEXTS.size() * 2)
	quit()
