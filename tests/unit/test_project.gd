extends TestCase
## Plandaki temel kararların proje ayarlarında gerçekten durduğunu denetler.

const KEYBOARD_AND_PAD: Array[String] = [
	"move_forward", "move_back", "move_left", "move_right",
	"run", "sneak", "jump", "paw", "bite", "meow", "task_list", "pause",
]


const TEXTS: Array[String] = ["res://game/ui/ceviri.csv", "res://game/missions/gorevler.csv"]


func test_engine_choices() -> void:
	equal(ProjectSettings.get_setting("physics/3d/physics_engine"), "Jolt Physics", "fizik motoru")
	equal(ProjectSettings.get_setting("rendering/renderer/rendering_method"), "forward_plus", "görüntüleme")


func test_every_action_works_on_keyboard_and_gamepad() -> void:
	for action in KEYBOARD_AND_PAD:
		check(InputMap.has_action(action), "%s tanımlı değil" % action)
		if not InputMap.has_action(action):
			continue
		var events := InputMap.action_get_events(action)
		check(events.any(func(e: InputEvent) -> bool: return e is InputEventKey),
				"%s için klavye tuşu yok" % action)
		check(events.any(func(e: InputEvent) -> bool:
				return e is InputEventJoypadButton or e is InputEventJoypadMotion),
				"%s için gamepad tuşu yok" % action)


## macOS, Ctrl + sol tıkı sağ tık olarak bildirir; Ctrl kullanılırsa pati yerine ısırma çalışır.
func test_control_key_is_not_used() -> void:
	for action in InputMap.get_actions():
		if action.begins_with("ui_"):
			continue
		for event in InputMap.action_get_events(action):
			var key := event as InputEventKey
			check(key == null or key.physical_keycode != KEY_CTRL, "%s Ctrl kullanıyor" % action)


func test_every_text_has_both_languages() -> void:
	var texts := {}
	var before := TranslationServer.get_locale()
	var place := RegEx.create_from_string("\\{(\\w+)\\}")
	for path: String in TEXTS:
		var file := FileAccess.open(path, FileAccess.READ)
		equal(Array(file.get_csv_line()), ["keys", "tr", "en"], "%s başlık satırı" % path)
		while not file.eof_reached():
			var row := file.get_csv_line()
			if row.size() == 1 and row[0].is_empty():
				continue
			check(row.size() == 3 and not row[1].is_empty() and not row[2].is_empty(), "eksik çeviri: %s" % row[0])
			check(not texts.has(row[0]), "iki kez yazılmış: %s" % row[0])
			texts[row[0]] = row
			for locale: String in ["tr", "en"]:
				TranslationServer.set_locale(locale)
				check(TranslationServer.translate(row[0]) != row[0], "%s oyunda %s diline yüklenmemiş" % [row[0], locale])
			var places := [1, 2].map(func(i: int) -> Array:
				var found := place.search_all(row[i]).map(func(one: RegExMatch) -> String: return one.get_string(1))
				found.sort()
				return found)
			equal(places[1], places[0], "%s içine konan değerler" % row[0])
	TranslationServer.set_locale(before)
	check(texts.size() > 300, "yazıların çoğu okunamadı: %d" % texts.size())

	# Kodda adı tam yazılan her metin tabloda olmalı; yoksa ekranda kodu görünür.
	var name := RegEx.create_from_string("\"((?:[NLMS]|HINT|TITLE|MENU|SET|CREDIT|CHAPTER|ROOM|STAT|CLOSET|OPENING|END)_[A-Z0-9_]*[A-Z0-9])\"")
	for path in _files_in("res://game"):
		if path.get_extension() == "gd":
			for found in name.search_all(FileAccess.get_file_as_string(path)):
				check(texts.has(found.get_string(1)), "%s: tabloda olmayan yazı %s" % [path, found.get_string(1)])


## Oyunun henüz kullanmadığı bir betik ya da sahne bozulsa bile sürüm çıkmadan yakalanır.
func test_every_script_and_scene_opens() -> void:
	var paths := _files_in("res://game") + _files_in("res://addons") + _files_in("res://tools")
	var count := 0
	for path in paths:
		if path.get_extension() in ["gd", "gdshader", "tres", "tscn"]:
			count += 1
			check(load(path) != null, "%s açılamadı" % path)
	check(count > 0, "hiç dosya bulunamadı")


func _files_in(folder: String) -> PackedStringArray:
	var paths: PackedStringArray = []
	for file in DirAccess.get_files_at(folder):
		paths.append(folder.path_join(file))
	for child in DirAccess.get_directories_at(folder):
		paths.append_array(_files_in(folder.path_join(child)))
	return paths
