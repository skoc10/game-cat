extends TestCase
## Plandaki temel kararların proje ayarlarında gerçekten durduğunu denetler.

const KEYBOARD_AND_PAD: Array[String] = [
	"move_forward", "move_back", "move_left", "move_right",
	"run", "sneak", "jump", "paw", "bite", "meow", "task_list", "missions", "findik", "pause",
]


const TEXTS: Array[String] = ["res://game/ui/ceviri.csv", "res://game/ui/dolap.csv", "res://game/missions/gorevler.csv", "res://game/missions/nasil.csv"]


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
	var name := RegEx.create_from_string("\"((?:[NLMS]|HINT|TITLE|MENU|SET|CREDIT|CHAPTER|ROOM|STAT|CLOSET|OPENING|END|TASK|NAME|FINDIK|MISSIONS|HOW)_[A-Z0-9_]*[A-Z0-9])\"")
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


## Başka bir nesnede çalışan canlandırma görevden uzun yaşar. İçinden görevin değişkenine dokunulursa
## silinmiş görev aranır; çıkarılan sürümde oyun çöker. Gereken değer önce yerel bir değişkene alınmalı.
func test_animations_do_not_touch_a_finished_mission() -> void:
	var foreign := RegEx.create_from_string("(?:var (\\w+) := )?[\\w)\\]]\\.create_tween\\(\\)")
	var named := RegEx.create_from_string("var (\\w+) := [\\w.()\\[\\]\"&]+\\.create_tween\\(\\)")
	var uses := RegEx.create_from_string("(?<![\\w.\"&])(_[a-z]\\w*|cat|house|nine|story|count|goal|is_done|add|finish)\\b")
	var fixed := RegEx.create_from_string("static func (\\w+)")
	for path in _files_in("res://game/missions"):
		if not path.ends_with(".gd"):
			continue
		var text := FileAccess.get_file_as_string(path)
		var statics := fixed.search_all(text).map(func(one: RegExMatch) -> String: return one.get_string(1))
		var lines := text.split("\n")
		var tweens: Array[String] = []
		for i in lines.size():
			var line := lines[i]
			if line.begins_with("func ") or line.begins_with("static func "):
				tweens.clear()
			var one := named.search(line)
			if one:
				tweens.append(one.get_string(1))
			var on_other := foreign.search(line) != null or tweens.any(func(name: String) -> bool: return line.strip_edges().begins_with(name + ".tween_"))
			if not on_other or not "func(" in line:
				continue
			var body := line.get_slice("func(", 1).get_slice(").set_delay(", 0)
			var depth := line.length() - line.lstrip("\t").length()
			for k in range(i + 1, lines.size()):
				if lines[k].length() - lines[k].lstrip("\t").length() <= depth:
					break
				# Gecikme canlandırma kurulurken hesaplanır, sonra değil.
				body += "\n" + lines[k].get_slice(").set_delay(", 0)
			for use in uses.search_all(body):
				check(use.get_string(1) in statics, "%s, %d. satır: canlandırma görevin %s değişkenine dokunuyor" % [path.get_file(), i + 1, use.get_string(1)])


func _files_in(folder: String) -> PackedStringArray:
	var paths: PackedStringArray = []
	for file in DirAccess.get_files_at(folder):
		paths.append(folder.path_join(file))
	for child in DirAccess.get_directories_at(folder):
		paths.append_array(_files_in(folder.path_join(child)))
	return paths


## Kendini kesen çokgen üçgenlere bölünemez, simgenin o parçası hiç boyanmaz.
func test_every_icon_is_painted_whole() -> void:
	var names: Array[StringName] = []
	for line in FileAccess.get_file_as_string("res://game/ui/ui_icon.gd").split("\n"):
		if line.begins_with("\t\t&\"") and line.ends_with(":"):
			for one in line.trim_suffix(":").split(","):
				names.append(StringName(one.strip_edges().trim_prefix("&").replace("\"", "")))
	check(names.size() > 30, "simge adları okunamadı")
	for what in names:
		for layer: Array in UiIcon._layers(what, Ui.PINK):
			for part: Array in layer[1]:
				check(not Geometry2D.triangulate_polygon(part[0]).is_empty(), "%s simgesinin bir parçası boyanmıyor" % what)
		for radius: float in [9.0, 34.0]:
			equal(UiIcon._mesh(what, radius, Ui.PINK, Ui.INK).get_surface_count(), 1, "%s simgesinin ağı" % what)


## Tarayıcı sürümünün çizim motoru bundan sonra bazı 3B eşyaları çizmiyor; ayrıntısı UiIcon.scatter'da.
func test_menus_do_not_draw_multimeshes() -> void:
	for path in _files_in("res://game"):
		if path.ends_with(".gd"):
			check(not ".draw_multimesh(" in FileAccess.get_file_as_string(path), "%s 2B'de draw_multimesh kullanıyor" % path)


## Tarayıcıda source_color bir renk ekran rengi olarak gelir; ışık hesabına to_light ile girmezse soluk görünür. Mac'te
## fark etmez, o yüzden gözden kaçar. web_ ile başlayanlar yalnızca tarayıcıda çalışır, rengi ekran renginde işler.
func test_colors_are_turned_into_light_in_the_browser() -> void:
	var named := RegEx.create_from_string("uniform\\s+vec[34]\\s+(\\w+)[^;]*:\\s*source_color")
	var count := 0
	for path in _files_in("res://game"):
		if path.get_extension() != "gdshader" or path.get_file().begins_with("web_"):
			continue
		var text := FileAccess.get_file_as_string(path)
		if not "to_paint(" in text:
			continue
		for color in named.search_all(text):
			var uses := RegEx.create_from_string("\\b%s\\b" % color.get_string(1))
			for line in text.split("\n"):
				var code := line.get_slice("//", 0).strip_edges()
				if code.begins_with("uniform") or not uses.search(code):
					continue
				count += 1
				check("to_light(" in code, "%s: %s rengi to_light'sız kullanılıyor: %s" % [path.get_file(), color.get_string(1), code])
	check(count > 20, "gölgelendiricilerin renkleri okunamadı")
