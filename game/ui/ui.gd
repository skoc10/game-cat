class_name Ui
## Menülerin ortak parçaları: aynı pastel renkler, aynı şeker düğmeler, aynı sesler. Kutuların biçimi UiStyle'dadır.

## Yazılar
const INK := Color(0.42, 0.25, 0.33)
const MILK := Color(1.0, 0.985, 0.97)
const BLUSH := Color(1.0, 0.925, 0.95)
const PINK := Color(1.0, 0.80, 0.87)
const ROSE := Color(0.96, 0.44, 0.60)
const GOLD := Color(1.0, 0.76, 0.32)
const MINT := Color(0.60, 0.88, 0.76)
const LILAC := Color(0.78, 0.70, 0.98)
const BERRY := Color(0.88, 0.33, 0.44)
## Kartların zemini ve kenarı
const PAPER := Color(1.0, 0.965, 0.973)
const EDGE := Color(0.97, 0.71, 0.79)
## Evin üstüne düşen yazıların gölgesi, menülerin arkasındaki örtü
const PLUM := Color(0.36, 0.15, 0.28)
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
	return made


## Metnin arkası hareketli bir görüntüyse okunması için koyu bir gölge.
static func shadow(made: Label, strength := 0.55) -> Label:
	made.add_theme_color_override("font_shadow_color", Color(PLUM, strength))
	made.add_theme_constant_override("shadow_offset_x", 0)
	made.add_theme_constant_override("shadow_offset_y", 3)
	made.add_theme_constant_override("shadow_outline_size", 12)
	return made


## icon verilirse yazının önünde UiIcon resmi durur ve yazı sola dayanır.
static func button(text: String, what: Callable, width := 0.0, size := 20, icon := &"", tint := ROSE) -> Button:
	var made := Button.new()
	made.text = text
	if icon:
		made.icon = UiIcon.texture(icon, size * 1.4, tint)
		made.alignment = HORIZONTAL_ALIGNMENT_LEFT
	made.custom_minimum_size.x = width
	made.add_theme_font_override("font", TITLE_FONT)
	made.add_theme_font_size_override("font_size", size)
	made.pressed.connect(func() -> void: Sfx.ui(&"menu_sec"))
	made.pressed.connect(what)
	made.focus_entered.connect(func() -> void: Sfx.ui(&"menu_gez", -6.0))
	made.mouse_entered.connect(func() -> void:
		if not made.has_focus():
			made.grab_focus())
	return made


## Sayfanın asıl düğmesi: beyaz yazılı pembe şeker.
static func main_button(text: String, what: Callable, width := 0.0, size := 20, icon := &"") -> Button:
	var made := button(text, what, width, size, icon, MILK.lerp(ROSE, 0.12))
	UiStyle.candy(made, ROSE)
	return made


## Kedi kulaklı kart.
static func panel(padding := 30) -> PanelContainer:
	var made := PanelContainer.new()
	made.theme = THEME
	made.add_theme_stylebox_override("panel", UiStyle.shaded(UiStyle.box(PAPER, 30, 4, EDGE, padding), 0.30, 22, 8.0))
	UiStyle.ears(made, 46.0)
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


## Bölüm değiştiren tuşlar: LB/RB, Page Up/Down ve letters açıksa Q/E. Bir adım geri -1, ileri 1.
static func tab_step(event: InputEvent, letters := true) -> int:
	if not event.is_pressed() or event.is_echo():
		return 0
	if event is InputEventJoypadButton:
		return int(event.button_index == JOY_BUTTON_RIGHT_SHOULDER) - int(event.button_index == JOY_BUTTON_LEFT_SHOULDER)
	if event is InputEventKey:
		if event.keycode in [KEY_PAGEUP, KEY_PAGEDOWN]:
			return 1 if event.keycode == KEY_PAGEDOWN else -1
		if letters:
			return int(event.physical_keycode == KEY_E) - int(event.physical_keycode == KEY_Q)
	return 0


static func clear(parent: Node) -> void:
	for child in parent.get_children():
		parent.remove_child(child)
		child.queue_free()
