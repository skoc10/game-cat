class_name ChapterCard
extends Control
## Bölüm başlarken ekranın ortasında beliren yazı: "2. Bölüm / Mutfak".

## Yazının ekrandaki yeri: ortası bu payın yarısındadır.
const MIDDLE := 0.72
const TOP := 0.34

var _column: VBoxContainer
var _small: Label
var _big: Label
var _tween: Tween


func _ready() -> void:
	set_anchors_and_offsets_preset(PRESET_FULL_RECT)
	mouse_filter = MOUSE_FILTER_IGNORE
	modulate.a = 0.0
	var column := VBoxContainer.new()
	_column = column
	column.set_anchors_preset(PRESET_FULL_RECT)
	column.anchor_bottom = MIDDLE
	column.alignment = BoxContainer.ALIGNMENT_CENTER
	column.mouse_filter = MOUSE_FILTER_IGNORE
	column.add_theme_constant_override("separation", -6)
	add_child(column)
	_small = _label(column, 26, Color(1.0, 0.88, 0.62))
	_big = _label(column, 68, Color(1.0, 0.97, 0.92))
	_big.add_theme_font_override("font", Ui.TITLE_FONT)


func _label(parent: Node, size: int, color: Color) -> Label:
	var label := Label.new()
	label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	label.add_theme_font_size_override("font_size", size)
	label.add_theme_color_override("font_color", color)
	label.add_theme_color_override("font_shadow_color", Color(0.12, 0.06, 0.04, 0.55))
	label.add_theme_constant_override("shadow_offset_x", 0)
	label.add_theme_constant_override("shadow_offset_y", 3)
	label.add_theme_constant_override("shadow_outline_size", 12)
	parent.add_child(label)
	return label


## at_top: yazı ortadakini kapatmasın diye üste çıkar.
func display(small: String, big: String, at_top := false, seconds := 2.8) -> void:
	_column.anchor_bottom = TOP if at_top else MIDDLE
	_small.text = small
	_big.text = big
	if _tween:
		_tween.kill()
	_tween = create_tween()
	_tween.tween_property(self, "modulate:a", 1.0, 0.6)
	_tween.tween_interval(seconds)
	_tween.tween_property(self, "modulate:a", 0.0, 0.9)


func is_shown() -> bool:
	return modulate.a > 0.5
