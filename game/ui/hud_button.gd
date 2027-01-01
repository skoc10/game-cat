class_name HudButton
extends Button
## Oyun sırasında köşede duran yuvarlak düğme: resmi, adı ve klavyedeki kısa yolu. Dokunmatik ekranda üstüne basılır;
## fare yakalıyken kısa yolu kullanılır.

const ROUND := 60.0
const WIDTH := 92.0

## Dikkat çekmek için hoplar.
var calling := false:
	set(value):
		if calling != value:
			calling = value
			_hop()

var _face: Panel
var _picture: UiIcon
var _cap: PanelContainer
var _letter: Label
var _arrow: UiIcon
var _pad: StringName
var _hopping: Tween


## picture ve pad UiIcon resimleridir; letter klavyedeki tuş.
static func make(picture: StringName, words: String, letter: String, pad: StringName, color: Color, tint: Color) -> HudButton:
	var made := HudButton.new()
	made._build(picture, words, letter, pad, color, tint)
	return made


func _build(picture: StringName, words: String, letter: String, pad: StringName, color: Color, tint: Color) -> void:
	custom_minimum_size = Vector2(WIDTH, ROUND + 28.0)
	# Boşluk tuşu zıplamaya yarar; düğme klavyeyle seçilip basılmaz.
	focus_mode = Control.FOCUS_NONE
	for state: String in ["normal", "hover", "pressed", "focus", "disabled"]:
		add_theme_stylebox_override(state, StyleBoxEmpty.new())
	_pad = pad
	_face = Panel.new()
	_face.mouse_filter = MOUSE_FILTER_IGNORE
	_face.position = Vector2((WIDTH - ROUND) / 2.0, 0.0)
	_face.size = Vector2(ROUND, ROUND)
	_face.pivot_offset = _face.size / 2.0
	var style := UiStyle.shaded(UiStyle.box(color, roundi(ROUND / 2.0), 3, Ui.MILK), 0.26, 8, 3.0)
	_face.add_theme_stylebox_override("panel", style)
	add_child(_face)
	_picture = UiIcon.make(picture, ROUND * 0.66, tint)
	_picture.position = Vector2.ONE * ROUND * 0.17
	_picture.size = Vector2.ONE * ROUND * 0.66
	_face.add_child(_picture)
	_cap = PanelContainer.new()
	_cap.mouse_filter = MOUSE_FILTER_IGNORE
	var key := UiStyle.box(Ui.MILK, 8, 2, Ui.EDGE)
	key.border_width_bottom = 4
	key.content_margin_left = 6
	key.content_margin_right = 6
	key.content_margin_bottom = 2
	_cap.add_theme_stylebox_override("panel", key)
	_cap.position = Vector2(ROUND - 18.0, ROUND - 25.0)
	_face.add_child(_cap)
	_letter = Ui.label(letter, 15, Ui.INK, true)
	_letter.auto_translate_mode = Node.AUTO_TRANSLATE_MODE_DISABLED
	_cap.add_child(_letter)
	_arrow = UiIcon.make(pad, 22.0, Ui.ROSE)
	_arrow.hide()
	_cap.add_child(_arrow)
	var plate := Ui.label(words, 15, Ui.INK, true)
	plate.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	plate.add_theme_stylebox_override("normal", UiStyle.pill_box(9.0, 0.0))
	plate.size_flags_horizontal = SIZE_SHRINK_CENTER
	var under := CenterContainer.new()
	under.mouse_filter = MOUSE_FILTER_IGNORE
	under.position = Vector2(0.0, ROUND + 3.0)
	under.size = Vector2(WIDTH, 24.0)
	under.add_child(plate)
	add_child(under)


## Kısa yolun resmi: klavyede harf, oyun kolunda yön tuşu.
func show_keys(on_gamepad: bool) -> void:
	_letter.visible = not on_gamepad
	_arrow.visible = on_gamepad


func _hop() -> void:
	if _hopping:
		_hopping.kill()
	_face.position.y = 0.0
	_face.scale = Vector2.ONE
	if not calling:
		return
	_hopping = create_tween().set_loops()
	_hopping.tween_property(_face, "position:y", -9.0, 0.20).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT)
	_hopping.tween_property(_face, "position:y", 0.0, 0.24).set_trans(Tween.TRANS_BOUNCE).set_ease(Tween.EASE_OUT)
	_hopping.tween_interval(0.9)
