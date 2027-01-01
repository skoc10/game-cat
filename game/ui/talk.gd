class_name Talk
extends Control
## Alt yazılar: Lokma ile Nine anlamsız hecelerle konuşur, ne dedikleri burada yazar.

signal finished

const COLORS := {&"NAME_LOKMA": Color(0.36, 0.62, 0.90), &"NAME_NINE": Color(0.93, 0.42, 0.56)}
const VOICES := {&"NAME_LOKMA": &"lokma_konus", &"NAME_NINE": &"nine_konus"}
const LETTERS_PER_SECOND := 34.0
const SYLLABLE := 0.13

var _queue: Array[Dictionary] = []
var _line := {}
var _shown := 0.0
var _hold := 0.0
var _syllable := 0.0

var _panel: PanelContainer
var _bubble: StyleBoxFlat
## Konuşanın adı, balonun üst kenarına takılı etikette
var _name: Label
var _tag: StyleBoxFlat
var _text: Label


func _ready() -> void:
	set_anchors_and_offsets_preset(PRESET_BOTTOM_WIDE)
	mouse_filter = MOUSE_FILTER_IGNORE
	_panel = PanelContainer.new()
	_bubble = UiStyle.shaded(UiStyle.box(Color(Ui.PAPER, 0.96), 24, 3, Ui.EDGE), 0.28, 10, 4.0)
	_bubble.content_margin_left = 28
	_bubble.content_margin_right = 28
	_bubble.content_margin_top = 18
	_bubble.content_margin_bottom = 14
	_panel.add_theme_stylebox_override("panel", _bubble)
	_panel.mouse_filter = MOUSE_FILTER_IGNORE
	add_child(_panel)
	_tag = UiStyle.box(Ui.ROSE, 13, 2, Ui.MILK)
	_tag.content_margin_left = 14
	_tag.content_margin_right = 14
	_tag.content_margin_top = 2
	_tag.content_margin_bottom = 3
	_name = Label.new()
	_name.add_theme_font_size_override("font_size", 16)
	_name.add_theme_color_override("font_color", Ui.MILK)
	_name.add_theme_stylebox_override("normal", _tag)
	_name.mouse_filter = MOUSE_FILTER_IGNORE
	add_child(_name)
	_text = Label.new()
	_text.auto_translate_mode = Node.AUTO_TRANSLATE_MODE_DISABLED
	_text.add_theme_font_size_override("font_size", 22)
	_text.add_theme_color_override("font_color", Ui.INK)
	_text.custom_minimum_size.x = 640
	_text.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_text.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_panel.add_child(_text)
	_panel.visibility_changed.connect(func() -> void: _name.visible = _panel.visible)
	_panel.hide()


## who NAME_LOKMA ya da NAME_NINE; speaker sesin geldiği yer. urgent verilirse sıradakileri siler.
func say(who: StringName, text: String, speaker: Node3D = null, urgent := false) -> void:
	if urgent:
		_queue.clear()
		_line = {}
	_queue.append({who = who, text = text, speaker = speaker})
	if _line.is_empty():
		_next()


func is_talking() -> bool:
	return not _line.is_empty()


func speaker() -> StringName:
	return _line.get("who", &"")


func shown_text() -> String:
	return _line.get("text", "")


func hush() -> void:
	_queue.clear()
	_line = {}
	_panel.hide()


## Söylenmesine gerek kalmayan sözü sıradan çıkarır; o an söyleniyorsa sıradakine geçer.
func forget(text: String) -> void:
	_queue.assign(_queue.filter(func(line: Dictionary) -> bool: return line.text != text))
	if shown_text() == text:
		_next()


func _next() -> void:
	if _queue.is_empty():
		_line = {}
		_panel.hide()
		finished.emit()
		return
	_line = _queue.pop_front()
	_shown = 0.0
	_syllable = 0.0
	_hold = 1.3 + _line.text.length() * 0.028
	_name.text = _line.who
	_tag.bg_color = COLORS.get(_line.who, Ui.ROSE)
	_bubble.border_color = _tag.bg_color.lerp(Ui.MILK, 0.40)
	_text.text = _line.text
	_text.visible_characters = 0
	_panel.show()
	_place.call_deferred()


func _place() -> void:
	_panel.reset_size()
	_panel.position = Vector2((size.x - _panel.size.x) / 2.0, -_panel.size.y - 34.0)
	_name.reset_size()
	_name.position = Vector2((size.x - _name.size.x) / 2.0, _panel.position.y - _name.size.y * 0.55)


func _process(delta: float) -> void:
	if _line.is_empty():
		return
	var total: int = _line.text.length()
	if _shown < total:
		_shown += delta * LETTERS_PER_SECOND
		_text.visible_characters = mini(roundi(_shown), total)
		_syllable -= delta
		if _syllable <= 0.0:
			_syllable = SYLLABLE * randf_range(0.8, 1.5)
			var speaker: Variant = _line.speaker
			if is_instance_valid(speaker) and speaker.is_inside_tree():
				var sound: StringName = VOICES[_line.who]
				Sfx.play(NineLook.voice(NineLook.speaker, sound), speaker.global_position + Vector3.UP * (1.25 if _line.who == &"NAME_NINE" else 0.15), -5.0, NineLook.pitch(NineLook.speaker, sound))
		return
	_hold -= delta
	if _hold <= 0.0:
		_next()
