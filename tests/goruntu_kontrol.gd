extends SceneTree
## Her odanın resmini çekip saklanan örneğiyle karşılaştırır; yanlışlıkla değişen oda hemen belli olur.
##
## Kullanım: tools/goruntu_kontrol.sh           karşılaştırır
##           tools/goruntu_kontrol.sh yenile    örnekleri yeniler (görünüm bilerek değiştiyse)

const FOLDER := "res://tests/goruntu"
const SIZE := Vector2i(640, 360)
## Karşılaştırma bu kadar küçültülmüş resimde yapılır; tek tük piksel farkı sayılmaz.
const GRID := Vector2i(64, 36)
## Izgaranın en çok değişen yirmide birinin ortalama farkı bunu geçerse oda değişmiş sayılır.
const LIMIT := 0.055
## ad: [saat, kedinin yeri, baktığı yer]
const VIEWS := {
	"salon": [&"sabah", Vector3(3.0, 0.02, 0.4), Vector3(-2.0, 0.7, 0.2)],
	"salon_kose": [&"aksam", Vector3(-3.2, 0.02, 0.5), Vector3(2.6, 0.8, -0.4)],
	"mutfak": [&"ogle", Vector3(3.0, 0.02, -5.2), Vector3(-2.0, 0.9, -6.6)],
	"hol": [&"ogle", Vector3(4.6, 0.02, 2.4), Vector3(4.4, 0.7, -6.0)],
	"banyo": [&"ikindi", Vector3(6.2, 0.02, -2.8), Vector3(10.0, 0.7, -4.4)],
	"yatak": [&"aksam", Vector3(6.2, 0.02, 0.6), Vector3(10.0, 0.9, 1.0)],
	"gizli": [&"gece", Vector3(6.2, 0.02, -6.4), Vector3(10.0, 0.8, -6.8)],
	"kedi": [&"sabah", Vector3(-4.6, 0.02, 0.6), Vector3(-8.8, 0.8, 0.6)],
}

var main: Node


func _initialize() -> void:
	DisplayServer.window_set_flag(DisplayServer.WINDOW_FLAG_NO_FOCUS, true)
	DisplayServer.window_set_mode(DisplayServer.WINDOW_MODE_WINDOWED)
	DisplayServer.window_set_size(SIZE)
	AudioServer.set_bus_mute(0, true)
	seed(7)
	_run.call_deferred()


func _run() -> void:
	var renew := OS.get_cmdline_user_args().has("yenile")
	var save := root.get_node("Save")
	save.use("user://goruntu_kontrol")
	save.wipe()
	save.opening_seen = true
	save.chapter = 4
	var settings := root.get_node("Settings")
	settings.use_file("user://goruntu_kontrol/ayar.cfg")
	settings.quality = 2
	main = load("res://game/main.tscn").instantiate()
	root.add_child(main)
	await _frames(30)
	main.wake_up()
	main.hud.hide()
	main.nine.hide()
	for room: StringName in [&"mutfak", &"banyo", &"yatak", &"gizli"]:
		main.house.open_room(room, true)
	await _frames(60)
	var changed := 0
	for name: String in VIEWS:
		var picture: Image = await _shoot(VIEWS[name])
		var path := FOLDER.path_join(name + ".png")
		if renew:
			DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(FOLDER))
			picture.save_png(path)
			print("  yazıldı  %s" % name)
			continue
		if not FileAccess.file_exists(path):
			print("  ÖRNEK YOK  %s" % name)
			changed += 1
			continue
		var difference := _difference(picture, Image.load_from_file(ProjectSettings.globalize_path(path)))
		if difference > LIMIT:
			changed += 1
			picture.save_png("user://goruntu_kontrol/%s.png" % name)
			print("  DEĞİŞMİŞ  %s (fark %.3f), yeni hâli: %s" % [name, difference, ProjectSettings.globalize_path("user://goruntu_kontrol/%s.png" % name)])
		else:
			print("  aynı  %s (fark %.3f)" % [name, difference])
	print("%d oda görüntüsü, %d değişiklik" % [VIEWS.size(), changed])
	save.wipe()
	quit(1 if changed else 0)


func _shoot(view: Array) -> Image:
	main.house.daylight.set_time(view[0])
	main.cat.place(view[1], view[2] - view[1])
	await _frames(4)
	var way: Vector3 = view[2] - main.cat.camera.global_position
	main.cat.head.rotation.y = atan2(-way.x, -way.z)
	main.cat.camera.rotation.x = atan2(way.y, Vector2(way.x, way.z).length())
	# Duvarlardan seken ışık birkaç karede yerine oturur.
	await _frames(70)
	return root.get_texture().get_image()


func _frames(count: int) -> void:
	for i in count:
		await process_frame
		RenderingServer.force_draw(false)


func _difference(a: Image, b: Image) -> float:
	var parts: Array[float] = []
	# Kopyalar küçülür; değişen odanın resmi tam boy saklanabilsin.
	a = a.duplicate()
	b = b.duplicate()
	for picture: Image in [a, b]:
		picture.convert(Image.FORMAT_RGB8)
		picture.resize(GRID.x, GRID.y, Image.INTERPOLATE_TRILINEAR)
	for y in GRID.y:
		for x in GRID.x:
			var one := a.get_pixel(x, y)
			var other := b.get_pixel(x, y)
			parts.append((absf(one.r - other.r) + absf(one.g - other.g) + absf(one.b - other.b)) / 3.0)
	parts.sort()
	var worst := parts.slice(parts.size() * 19 / 20)
	return worst.reduce(func(sum: float, part: float) -> float: return sum + part, 0.0) / worst.size()
