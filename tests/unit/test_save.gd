extends HouseCase
## Kayıt: yazılan aynen okunur, bozuk kayıt oyunu çökertmez.


func _write(text: String) -> void:
	var file := FileAccess.open(Save.path, FileAccess.WRITE)
	file.store_string(text)
	file.close()


## Kaydı bellekten silip diskten yeniden okur.
func _reload() -> void:
	var text := FileAccess.get_file_as_string(Save.path)
	Save.wipe()
	_write(text)
	Save.load_game()


func test_everything_comes_back() -> void:
	Save.wipe()
	Save.opening_seen = true
	Save.cat_name = "Şşş \"Tırmık\""
	Save.look = {"coat": "sarman"}
	Save.who = &"mina"
	Save.outfit = 3
	Save.mate_chosen = true
	Save.findik_outfit = &"cilek"
	Save.findik_coat = &"bal"
	Save.chapter = 2
	Save.count(&"broken", 47)
	Save.finish(&"sangir")
	Save.add_button("salon/3")
	check(Save.beat(&"lav", 940.0), "ilk sonuç rekor sayılmadı")
	check(not Save.beat(&"lav", 900.0), "daha kötü sonuç rekor sayıldı")
	_reload()
	equal(Save.cat_name, "Şşş \"Tırmık\"", "ad")
	equal(Save.look, {"coat": "sarman"}, "kıyafet")
	equal([Save.who, Save.outfit], [&"mina", 3], "ev arkadaşı ve kıyafeti")
	equal([Save.findik_outfit, Save.findik_coat], [&"cilek", &"bal"], "Fındık'ın kıyafeti ve tüyü")
	equal(Save.chapter, 2, "bölüm")
	equal(Save.done, [&"sangir"] as Array[StringName], "biten görevler")
	equal(Save.buttons, ["salon/3"] as Array[String], "düğmeler")
	equal(Save.stat(&"broken"), 47.0, "kırılan eşya")
	equal(float(Save.records.lav), 940.0, "rekor")
	check(Save.opening_seen and not Save.finished, "açılış ve final işaretleri")
	Save.wipe()


## Ev arkadaşı seçilmeden önceki kayıtlar Pamuk Nine ile açılır; bozuk değerler oyunu durdurmaz.
func test_saves_without_a_mate_belong_to_nine() -> void:
	for pair: Array in [["{\"chapter\": 2, \"opening_seen\": true}", [&"nine", 0]], ["{\"who\": \"mina\", \"outfit\": 2}", [&"mina", 2]],
			["{\"who\": \"mina\", \"outfit\": 99}", [&"mina", 9]], ["{\"who\": \"mina\", \"outfit\": \"iki\"}", [&"mina", 0]],
			["{\"who\": \"dede\", \"outfit\": -4}", [&"nine", 0]], ["{\"who\": null, \"outfit\": null}", [&"nine", 0]], ["{\"who\": [5], \"outfit\": {}}", [&"nine", 0]]]:
		Save.wipe()
		_write(pair[0])
		Save.load_game()
		equal([Save.who, Save.outfit], pair[1], "%s kaydındaki ev arkadaşı" % pair[0])
	Save.wipe()


## Fındık'ın kıyafeti olmayan eski kayıtlarda ve bozuk değerlerde ilk kıyafetiyle durur.
func test_findik_is_never_undressed() -> void:
	for text: String in ["{\"chapter\": 1}", "{\"findik_outfit\": \"palto\", \"findik_coat\": 7}", "{\"findik_outfit\": null, \"findik_coat\": [\"bal\"]}"]:
		Save.wipe()
		_write(text)
		Save.load_game()
		equal([Save.findik_outfit, Save.findik_coat], [FindikLook.first_outfit(), FindikLook.first_coat()], "%s kaydındaki Fındık" % text)
	Save.wipe()


func test_a_damaged_save_never_stops_the_game() -> void:
	var broken: Array[String] = [
		"", "{", "[1, 2, 3]", "null", "kedi",
		"{\"chapter\": 99, \"done\": [\"yok_boyle_gorev\", 5, null], \"buttons\": {\"a\": 1}, \"opening_seen\": true}",
		"{\"chapter\": \"iki\", \"look\": [], \"records\": {\"lav\": \"çok\"}, \"stats\": 7, \"opening_seen\": \"evet\", \"finished\": 1}",
		"{\"chapter\": -4, \"cat_name\": null, \"look\": {\"coat\": \"mor\", \"hat\": 3}, \"done\": \"hepsi\", \"opening_seen\": true}",
	]
	for text in broken:
		Save.wipe()
		_write(text)
		Save.load_game()
		between(float(Save.chapter), 0.0, 4.0, "%s bölümü" % text)
		open_menu()
		await wait(0.1)
		check(main.title.visible, "%s ile ana menü açılmadı" % text)
		if Save.has_game():
			main.play()
			await wait(0.3)
			check(main.playing, "%s ile oyun başlamadı" % text)
		main.queue_free()
		await wait(0.05)
	Save.wipe()


func test_an_unreadable_save_is_kept_aside() -> void:
	Save.wipe()
	_write("{\"chapter\": 3, \"done\": [\"sang")
	Save.load_game()
	equal(Save.chapter, 0, "okunamayan kayıttan sonra bölüm")
	equal(FileAccess.get_file_as_string(Save.path + ".bozuk"), "{\"chapter\": 3, \"done\": [\"sang", "yana konan kayıt")
	DirAccess.remove_absolute(Save.path + ".bozuk")
	Save.wipe()
