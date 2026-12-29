class_name TitleMenu
extends CanvasLayer
## Ana menü: arkada evin kendisi yaşar, kamera salonda ağır ağır gezinir.

signal continue_requested
signal new_requested
signal closet_requested
## Ev arkadaşını (Nine ya da Mina) ve kıyafetini değiştirme.
signal mate_requested
signal credits_requested

const WIDTH := 330.0
## Kameranın gezindiği yerler: [nereden, nereye bakar]. Yer değiştirirken ekran kısa bir an kararır.
const VIEWS := [
	[Vector3(-1.36, 0.47, 0.10), Vector3(-0.16, 0.43, 1.86), Vector3(-1.20, 0.52, 0.28), Vector3(-0.14, 0.42, 1.90)],
	[Vector3(-4.50, 1.45, 2.70), Vector3(-6.60, 0.75, -0.90), Vector3(-4.75, 1.30, 2.20), Vector3(-6.60, 0.72, -0.90)],
	[Vector3(2.90, 1.62, 2.30), Vector3(-0.90, 0.50, -0.70), Vector3(2.50, 1.50, 1.90), Vector3(-0.90, 0.50, -0.75)],
	[Vector3(-3.90, 0.90, 0.50), Vector3(-6.50, 0.62, -0.35), Vector3(-4.10, 0.98, 0.85), Vector3(-6.50, 0.60, -0.45)],
]
const VIEW_SECONDS := 16.0

var camera := Camera3D.new()

var _root: Control
var _buttons: VBoxContainer
var _page: CenterContainer
var _fade: ColorRect
var _first: Button
var _time := 0.0
var _view := 0


func _ready() -> void:
	layer = 6
	process_mode = Node.PROCESS_MODE_ALWAYS
	camera.fov = 46.0
	camera.near = 0.03
	camera.cull_mask &= ~Cat.PAWS_LAYER
	add_child(camera)
	_root = Control.new()
	_root.set_anchors_preset(Control.PRESET_FULL_RECT)
	_root.theme = Ui.THEME
	add_child(_root)
	_fade = Ui.cover(Ui.BLUSH)
	_fade.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_root.add_child(_fade)
	# Yazıların arkasında soldan sağa eriyen şeker pembesi
	var shade := TextureRect.new()
	var gradient := GradientTexture2D.new()
	gradient.gradient = Gradient.new()
	gradient.gradient.set_color(0, Color(1.0, 0.86, 0.92, 0.97))
	gradient.gradient.set_color(1, Color(0.90, 0.86, 0.99, 0.0))
	gradient.gradient.add_point(0.52, Color(1.0, 0.89, 0.94, 0.88))
	shade.texture = gradient
	shade.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	shade.set_anchors_preset(Control.PRESET_FULL_RECT)
	shade.anchor_right = 0.62
	shade.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_root.add_child(shade)
	var floaters := UiFloaters.new()
	floaters.set_anchors_preset(Control.PRESET_FULL_RECT)
	floaters.anchor_right = shade.anchor_right
	_root.add_child(floaters)
	var left := Ui.column(12)
	left.set_anchors_preset(Control.PRESET_LEFT_WIDE)
	left.offset_left = 84.0
	left.offset_bottom = -40.0
	left.alignment = BoxContainer.ALIGNMENT_CENTER
	_root.add_child(left)
	var logo := Ui.label("GAME_TITLE_LINES", 76, Ui.ROSE, true)
	logo.add_theme_constant_override("line_spacing", -18)
	logo.add_theme_color_override("font_outline_color", Color.WHITE)
	logo.add_theme_constant_override("outline_size", 26)
	logo.add_theme_color_override("font_shadow_color", Color(Ui.PLUM, 0.22))
	logo.add_theme_constant_override("shadow_offset_x", 0)
	logo.add_theme_constant_override("shadow_offset_y", 7)
	logo.add_theme_constant_override("shadow_outline_size", 28)
	left.add_child(logo)
	left.add_child(Ui.label("GAME_SUBTITLE", 20))
	var gap := Control.new()
	gap.custom_minimum_size.y = 6.0
	left.add_child(gap)
	_buttons = Ui.column(5)
	left.add_child(_buttons)
	_page = CenterContainer.new()
	_page.set_anchors_preset(Control.PRESET_FULL_RECT)
	_page.hide()
	var veil := Ui.cover(Color(Ui.PLUM, 0.35))
	veil.hide()
	_page.visibility_changed.connect(func() -> void: veil.visible = _page.visible)
	_root.add_child(veil)
	_root.add_child(_page)
	var version := Ui.label("", 14, Ui.PLUM)
	version.add_theme_color_override("font_outline_color", Ui.MILK)
	version.add_theme_constant_override("outline_size", 5)
	version.auto_translate_mode = Node.AUTO_TRANSLATE_MODE_DISABLED
	version.text = tr("HUD_VERSION").format({"version": ProjectSettings.get_setting("application/config/version")})
	version.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_RIGHT, Control.PRESET_MODE_MINSIZE, 18)
	version.grow_horizontal = Control.GROW_DIRECTION_BEGIN
	version.grow_vertical = Control.GROW_DIRECTION_BEGIN
	_root.add_child(version)
	hide()


func open() -> void:
	show()
	_page.hide()
	Ui.clear(_buttons)
	_first = null
	if Save.has_game():
		_add("TITLE_CONTINUE", func() -> void: continue_requested.emit(), &"play")
		_add("TITLE_NEW", _ask_new, &"heart", Ui.ROSE)
		_add("MENU_CLOSET", func() -> void: closet_requested.emit(), &"hanger", Ui.LILAC)
		_add("MENU_MATE", func() -> void: mate_requested.emit(), &"friends", Ui.MINT)
	else:
		_add("TITLE_START", func() -> void: new_requested.emit(), &"play")
	_add("MENU_SETTINGS", _show_settings, &"flower", Ui.EDGE)
	_add("TITLE_CREDITS", func() -> void: credits_requested.emit(), &"note", Ui.GOLD)
	if not Browser.is_here():
		_add("MENU_QUIT", PauseMenu.quit, &"moon", Ui.LILAC)
	camera.make_current()
	_time = 0.0
	_view = 0
	_first.grab_focus()
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE


func close() -> void:
	hide()
	Settings.save()


## Listenin ilk düğmesi asıl düğmedir, pembe olur.
func _add(text: String, what: Callable, icon: StringName, tint := Ui.ROSE) -> void:
	var button := Ui.main_button(text, what, WIDTH, 24, icon) if _first == null else Ui.button(text, what, WIDTH, 24, icon, tint)
	_buttons.add_child(button)
	if _first == null:
		_first = button


## Kayıt silinmeden önce sorar.
func _ask_new() -> void:
	var box := _open_page()
	box.add_child(Ui.label("TITLE_NEW_ASK", 24, Ui.INK, true))
	var why := Ui.label("TITLE_NEW_WHY", 18)
	why.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	why.custom_minimum_size.x = 460.0
	box.add_child(why)
	var row := Ui.row()
	box.add_child(row)
	var back := Ui.button("MENU_BACK", _close_page, 200.0)
	row.add_child(back)
	row.add_child(Ui.main_button("TITLE_NEW_YES", func() -> void: new_requested.emit(), 240.0))
	back.grab_focus()


func _show_settings() -> void:
	var box := _open_page()
	box.add_child(Ui.label("MENU_SETTINGS", 26, Ui.INK, true))
	box.add_child(SettingsPanel.new())
	var back := Ui.button("MENU_BACK", _close_page, 200.0)
	box.add_child(back)
	back.grab_focus()


func _open_page() -> VBoxContainer:
	Ui.clear(_page)
	var panel := Ui.panel(34)
	_page.add_child(panel)
	var box := Ui.column(18)
	panel.add_child(box)
	_page.show()
	_buttons.process_mode = Node.PROCESS_MODE_DISABLED
	return box


func _close_page() -> void:
	_page.hide()
	_buttons.process_mode = Node.PROCESS_MODE_INHERIT
	Settings.save()
	_first.grab_focus()


func is_page_open() -> bool:
	return _page.visible


func _input(event: InputEvent) -> void:
	if visible and Ui.is_back(event):
		get_viewport().set_input_as_handled()
		if _page.visible:
			_close_page()


func _process(delta: float) -> void:
	if not visible:
		return
	_time += delta
	if _time > VIEW_SECONDS:
		_time -= VIEW_SECONDS
		_view = (_view + 1) % VIEWS.size()
	var share := smoothstep(0.0, 1.0, _time / VIEW_SECONDS)
	var view: Array = VIEWS[_view]
	camera.look_at_from_position(view[0].lerp(view[2], share), view[1].lerp(view[3], share))
	_fade.color.a = maxf(1.0 - _time / 1.1, 1.0 - (VIEW_SECONDS - _time) / 0.9)
