class_name Talk
extends Control
## Alt yazılar: Lokma ile Nine anlamsız hecelerle konuşur, ne dedikleri burada yazar.

signal finished

const COLORS := {&"NAME_LOKMA": Color(0.24, 0.50, 0.78), &"NAME_NINE": Color(0.70, 0.34, 0.42)}
const VOICES := {&"NAME_LOKMA": &"lokma_konus", &"NAME_NINE": &"nine_konus"}
const LETTERS_PER_SECOND := 34.0
const SYLLABLE := 0.13

var _queue: Array[Dictionary] = []
var _line := {}
var _shown := 0.0
var _hold := 0.0
var _syllable := 0.0

var _panel: PanelContainer
var _name: Label
var _text: Label


func _ready() -> void:
	set_anchors_and_offsets_preset(PRESET_BOTTOM_WIDE)
	mouse_filter = MOUSE_FILTER_IGNORE
	_panel = PanelContainer.new()
	var style := StyleBoxFlat.new()
	style.bg_color = Color(0.17, 0.11, 0.09, 0.80)
	style.set_corner_radius_all(16)
	style.content_margin_left = 24
	style.content_margin_right = 24
	style.content_margin_top = 10
	style.content_margin_bottom = 14
	_panel.add_theme_stylebox_override("panel", style)
	_panel.mouse_filter = MOUSE_FILTER_IGNORE
	add_child(_panel)
	var column := VBoxContainer.new()
	column.add_theme_constant_override("separation", 0)
	_panel.add_child(column)
	_name = Label.new()
	_name.add_theme_font_size_override("font_size", 16)
	column.add_child(_name)
	_text = Label.new()
	_text.auto_translate_mode = Node.AUTO_TRANSLATE_MODE_DISABLED
	_text.add_theme_font_size_override("font_size", 22)
	_text.add_theme_color_override("font_color", Color(1.0, 0.97, 0.92))
	_text.custom_minimum_size.x = 640
	_text.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_text.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_name.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	column.add_child(_text)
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
	_name.add_theme_color_override("font_color", COLORS.get(_line.who, Color.WHITE).lightened(0.45))
	_text.text = _line.text
	_text.visible_characters = 0
	_panel.show()
	_place.call_deferred()


func _place() -> void:
	_panel.reset_size()
	_panel.position = Vector2((size.x - _panel.size.x) / 2.0, -_panel.size.y - 34.0)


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
				Sfx.play(VOICES[_line.who], speaker.global_position + Vector3.UP * (1.25 if _line.who == &"NAME_NINE" else 0.15), -5.0)
		return
	_hold -= delta
	if _hold <= 0.0:
		_next()
