class_name PauseMenu
extends CanvasLayer
## Esc menüsü: oyun durur; solda işler, sağda tuşlar, ayarlar ya da mini oyunlar.

signal reset_requested
signal closet_requested
signal title_requested
## Oyuncu bir mini oyunu yeniden oynamak istedi.
signal game_requested(id: StringName)
signal closed

const CONTROLS := ["TITLE", "LOOK", "MOVE", "RUN", "SNEAK", "JUMP", "SWAT", "PUSH", "BITE", "THROW", "MEOW", "WATCH", "RESET", "PAUSE"]
const WIDTH := 250.0

var _resume: Button
var _games: Button
var _page: VBoxContainer
var _shown := &""


func _ready() -> void:
	hide()
	add_child(Ui.cover(Color(Ui.PLUM, 0.45)))
	var center := CenterContainer.new()
	center.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(center)
	var panel := Ui.panel()
	center.add_child(panel)
	var halves := Ui.row(34)
	panel.add_child(halves)
	var left := Ui.column(9)
	halves.add_child(left)
	left.add_child(Ui.label("GAME_TITLE", 27, Ui.ROSE, true))
	_resume = Ui.main_button("MENU_RESUME", close, WIDTH, 20, &"play")
	left.add_child(_resume)
	left.add_child(Ui.button("MENU_CLOSET", _leave_for.bind(closet_requested), WIDTH, 20, &"hanger", Ui.LILAC))
	_games = Ui.button("MENU_GAMES", _show_page.bind(&"games"), WIDTH, 20, &"star", Ui.GOLD)
	left.add_child(_games)
	left.add_child(Ui.button("MENU_KEYS", _show_page.bind(&"keys"), WIDTH, 20, &"paw", Ui.EDGE))
	left.add_child(Ui.button("MENU_SETTINGS", _show_page.bind(&"settings"), WIDTH, 20, &"flower", Ui.EDGE))
	left.add_child(Ui.button("MENU_RESET", _leave_for.bind(reset_requested), WIDTH, 20, &"broom", Ui.GOLD))
	left.add_child(Ui.button("MENU_TITLE", _leave_for.bind(title_requested), WIDTH, 20, &"home", Ui.EDGE))
	if not Browser.is_here():
		left.add_child(Ui.button("MENU_QUIT", quit, WIDTH, 20, &"moon", Ui.LILAC))
	var version := Ui.label("", 13, Color(Ui.INK, 0.6))
	version.auto_translate_mode = Node.AUTO_TRANSLATE_MODE_DISABLED
	version.text = tr("HUD_VERSION").format({"version": ProjectSettings.get_setting("application/config/version")})
	left.add_child(version)
	halves.add_child(VSeparator.new())
	_page = Ui.column(12)
	_page.custom_minimum_size = Vector2(640, 440)
	halves.add_child(_page)


func open(page := &"keys") -> void:
	show()
	_games.visible = not Save.records.is_empty()
	_show_page(page)
	get_tree().paused = true
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	_resume.grab_focus()


func close() -> void:
	if not visible:
		return
	hide()
	Settings.save()
	get_tree().paused = false
	closed.emit()


func _leave_for(what: Signal) -> void:
	close()
	what.emit()


func _show_page(page: StringName) -> void:
	_shown = page
	Ui.clear(_page)
	match page:
		&"keys": _write_keys()
		&"settings":
			_page.add_child(Ui.label("MENU_SETTINGS", 24, Ui.INK, true))
			_page.add_child(SettingsPanel.new())
		&"games": _write_games()


func shown_page() -> StringName:
	return _shown


func _write_keys() -> void:
	_page.add_child(Ui.label("MENU_KEYS", 24, Ui.INK, true))
	var table := GridContainer.new()
	table.columns = 3
	table.add_theme_constant_override("h_separation", 22)
	table.add_theme_constant_override("v_separation", 4)
	_page.add_child(table)
	for control: String in CONTROLS:
		for column in ["CTRL_", "KEY_", "PAD_"]:
			var label := Ui.label(column + control, 16)
			if control == "TITLE":
				label.modulate.a = 0.6
			elif column != "CTRL_":
				# Tuşlar klavyedeki gibi kabarık durur.
				var key := UiStyle.box(Ui.MILK, 9, 2, Ui.EDGE)
				key.border_width_bottom = 4
				key.content_margin_left = 10
				key.content_margin_right = 10
				key.content_margin_top = 1
				key.content_margin_bottom = 4
				label.add_theme_stylebox_override("normal", key)
				label.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN
			table.add_child(label)


## Bitirilmiş mini oyunlar rekorlarıyla; yeniden oynanabilir.
func _write_games() -> void:
	_page.add_child(Ui.label("MENU_GAMES", 24, Ui.INK, true))
	for id in Story.all_minis():
		if not Save.records.has(String(id)):
			continue
		var line := Ui.row(18)
		_page.add_child(line)
		var words := Ui.column(0)
		words.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		line.add_child(words)
		words.add_child(Ui.label("M_" + String(id).to_upper(), 20))
		var record := Ui.label("", 15, Color(Ui.INK, 0.7))
		record.auto_translate_mode = Node.AUTO_TRANSLATE_MODE_DISABLED
		record.text = tr("RECORD_BEST").format({what = Story.record_text(id, Save.records[String(id)])})
		words.add_child(record)
		line.add_child(Ui.main_button("MENU_PLAY", func() -> void:
			close()
			game_requested.emit(id), 130.0, 18, &"play"))


func _input(event: InputEvent) -> void:
	if visible and Ui.is_back(event):
		get_viewport().set_input_as_handled()
		close()


static func quit() -> void:
	Settings.save()
	Save.store()
	Sfx.silence()
	Music.silence()
	(Engine.get_main_loop() as SceneTree).quit()
