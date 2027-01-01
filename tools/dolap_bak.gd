extends SceneTree
## Kıyafet dolabının ekranına bakmak için: kedinin ya da Fındık'ın dolabını oyunsuz açar, sırayla verilen işleri yapar,
## resmini çeker.
##
## Kullanım: godot --path . --windowed --resolution 64x64 --script res://tools/dolap_bak.gd -- <iş> ...
##   dugme:5  gorev:3        ilerleme (bulunan düğme, biten görev)
##   ac  ac:hat  ad          dolabı açar; "ad" açılıştaki ad ekranıdır
##   bolum:neck  sec:hat.tac bölüm değiştirir, parça seçer
##   findik  kiyafet:ari  tuy:seker   Fındık'ın dolabını açar; kıyafetini, tüyünün rengini seçer
##   rastgele  yer:0  sakla:0  kaydir:300  odak:3 (kart)  bekle:40 (kare)  boy:1280x800  dil:en  isim:Pamuk
##   fare:900x300            farenin ekrandaki yeri (kedi ona bakar); tikla:900x300 basar
##   resim:/tam/yol.png
## Pencere küçüktür, odağı ve fareyi almaz. Oyuncunun kaydına dokunmaz (Save.use).

const FOLDER := "user://dolap_bak"

var _view: SubViewport
## Türü yazılmadı: yazılsa oyun betikleri Settings hazır olmadan derlenir ve bozuk kalır.
var _closet: Variant
var _closets: Array = []
var _save: Node


func _initialize() -> void:
	DisplayServer.window_set_flag(DisplayServer.WINDOW_FLAG_NO_FOCUS, true)
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	AudioServer.set_bus_mute(0, true)
	seed(5)
	_run.call_deferred()


func _run() -> void:
	_save = root.get_node("Save")
	_save.use(FOLDER)
	_save.wipe()
	_view = SubViewport.new()
	_view.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	_view.size_2d_override_stretch = true
	_size(Vector2i(1280, 720))
	root.add_child(_view)
	for one: String in ["closet_menu", "findik_closet"]:
		_closets.append(load("res://game/ui/%s.gd" % one).new())
		_view.add_child(_closets.back())
	_closet = _closets[0]
	for job in OS.get_cmdline_user_args():
		await _do(job.get_slice(":", 0), job.substr(job.find(":") + 1) if job.contains(":") else "")
	# Denemelik kayıt oyuncunun klasöründe kalmaz.
	for file in DirAccess.get_files_at(FOLDER):
		DirAccess.remove_absolute(FOLDER.path_join(file))
	DirAccess.remove_absolute(FOLDER)
	quit()


func _size(points: Vector2i) -> void:
	_view.size = points * 2
	_view.size_2d_override = points


func _do(what: String, value: String) -> void:
	match what:
		"dugme":
			_save.buttons.assign(range(int(value)).map(func(i: int) -> String: return "deneme/%d" % i))
		"gorev":
			_save.done.assign(range(int(value)).map(func(i: int) -> StringName: return StringName("deneme_%d" % i)))
		"ac":
			_closet.open(StringName(value) if value else &"coat")
		"ad":
			_closet.open_for_naming()
		"findik":
			_closet = _closets[1]
			_closet.open()
		"kiyafet":
			_closet._choose(StringName(value))
		"tuy":
			_closet._dye(StringName(value))
		"bolum":
			_closet._show_tab(StringName(value))
		"sec":
			_closet._choose(StringName(value.get_slice(".", 0)), StringName(value.get_slice(".", 1)))
		"rastgele":
			_closet.dress_randomly()
		"yer":
			_closet._press_place(int(value))
		"sakla":
			_closet._keep_place(int(value))
		"kaydir":
			_closet._scroll.scroll_vertical = int(value)
		"odak":
			_closet._grid.get_child(int(value)).grab_focus()
		"boy":
			_size(Vector2i(int(value.get_slice("x", 0)), int(value.get_slice("x", 1))))
		"dil":
			TranslationServer.set_locale(value)
		"bekle":
			await _frames(int(value))
		"isim":
			_save.cat_name = value
		"fare", "tikla":
			var motion := InputEventMouseMotion.new()
			motion.position = Vector2(int(value.get_slice("x", 0)), int(value.get_slice("x", 1))) * 2.0
			_view.push_input(motion)
			for pressed in ([true, false] if what == "tikla" else []):
				var click := InputEventMouseButton.new()
				click.button_index = MOUSE_BUTTON_LEFT
				click.position = motion.position
				click.pressed = pressed
				_view.push_input(click)
		"simdi":
			_view.get_texture().get_image().save_png(value)
			print("RESIM ", value)
		"resim":
			await _frames(12)
			while _closets.any(func(one: Variant) -> bool: return one.is_drawing()):
				await _frames(1)
			await _frames(50)
			print("RESIM ", value, " ", error_string(_view.get_texture().get_image().save_png(value)))


func _frames(count: int) -> void:
	for i in count:
		await process_frame
		RenderingServer.force_draw(false)
