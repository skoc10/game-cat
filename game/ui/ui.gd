class_name Ui
## Menülerin ortak parçaları: aynı renkler, aynı düğmeler, aynı sesler.

const INK := Color(0.24, 0.17, 0.14)
const CREAM := Color(0.98, 0.95, 0.89)
const TEAL := Color(0.29, 0.47, 0.46)
const GOLD := Color(0.88, 0.63, 0.24)
const RED := Color(0.76, 0.28, 0.24)
const TITLE_FONT := preload("res://game/ui/title_font.tres")
const THEME := preload("res://game/ui/theme.tres")


static func label(text: String, size := 18, color := INK, title := false) -> Label:
	var made := Label.new()
	made.text = text
	made.add_theme_font_size_override("font_size", size)
	made.add_theme_color_override("font_color", color)
	made.mouse_filter = Control.MOUSE_FILTER_IGNORE
	if title:
		made.add_theme_font_override("font", TITLE_FONT)
		_round(made, size, color)
	return made


## Tarayıcı bilgisayardaki el yazısı fontuna ulaşamaz. Yerine gelen düz fontun harfleri kendi renginde bir çizgiyle
## kalınlaşır, köşeleri yuvarlanır.
static func _round(made: Control, size: int, color: Color) -> void:
	if OS.has_feature("web"):
		made.add_theme_constant_override("outline_size", maxi(2, roundi(size * 0.09)))
		made.add_theme_color_override("font_outline_color", color)


## Metnin arkası hareketli bir görüntüyse okunması için koyu bir gölge.
static func shadow(made: Label, strength := 0.55) -> Label:
	made.add_theme_color_override("font_shadow_color", Color(0.12, 0.06, 0.04, strength))
	made.add_theme_constant_override("shadow_offset_x", 0)
	made.add_theme_constant_override("shadow_offset_y", 3)
	made.add_theme_constant_override("shadow_outline_size", 12)
	return made


static func button(text: String, what: Callable, width := 0.0, size := 20) -> Button:
	var made := Button.new()
	made.text = text
	made.custom_minimum_size.x = width
	made.add_theme_font_override("font", TITLE_FONT)
	made.add_theme_font_size_override("font_size", size)
	_round(made, size, THEME.get_color("font_color", "Button"))
	made.pressed.connect(func() -> void: Sfx.ui(&"menu_sec"))
	made.pressed.connect(what)
	made.focus_entered.connect(func() -> void: Sfx.ui(&"menu_gez", -6.0))
	made.mouse_entered.connect(func() -> void:
		if not made.has_focus():
			made.grab_focus())
	return made


static func panel(padding := 30) -> PanelContainer:
	var made := PanelContainer.new()
	made.theme = THEME
	var style := StyleBoxFlat.new()
	style.bg_color = Color(CREAM, 0.97)
	style.set_corner_radius_all(24)
	style.set_content_margin_all(padding)
	style.shadow_color = Color(0.15, 0.09, 0.07, 0.35)
	style.shadow_size = 18
	made.add_theme_stylebox_override("panel", style)
	return made


static func column(separation := 10) -> VBoxContainer:
	var made := VBoxContainer.new()
	made.add_theme_constant_override("separation", separation)
	return made


static func row(separation := 12) -> HBoxContainer:
	var made := HBoxContainer.new()
	made.add_theme_constant_override("separation", separation)
	return made


## Bütün ekranı kaplayan, tıklamayı geçirmeyen örtü.
static func cover(color: Color) -> ColorRect:
	var made := ColorRect.new()
	made.color = color
	made.set_anchors_preset(Control.PRESET_FULL_RECT)
	return made


## Menüden geri çıkma: Esc, gamepad'de Menu ya da B.
static func is_back(event: InputEvent) -> bool:
	return event.is_action_pressed("pause") or event.is_action_pressed("ui_cancel")


static func clear(parent: Node) -> void:
	for child in parent.get_children():
		parent.remove_child(child)
		child.queue_free()
