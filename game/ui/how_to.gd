class_name HowTo
extends VBoxContainer
## Bir işin nasıl yapılacağı: numaralı adımlar, basılacak tuş da adımın sonunda tuş biçiminde durur.
##
## Yazılar nasil.csv dosyasındadır (M_<AD>_1, M_<AD>_2...). Adımın sonundaki {paw}, {bite} gibi işaretler oyuncunun
## elindeki alete göre "sol tık" ya da "RT" olur.

const COLORS: Array[Color] = [Ui.ROSE, Color(1.0, 0.62, 0.32), Color(0.36, 0.74, 0.62), Color(0.56, 0.50, 0.94), Color(0.32, 0.64, 0.92)]


## wide, adımların sığacağı genişlik.
static func make(id: StringName, on_gamepad: bool, wide: float, size := 17) -> HowTo:
	var made := HowTo.new()
	made.add_theme_constant_override("separation", roundi(size * 0.42))
	var number := 0
	for step in Mission.steps_of(id):
		made.add_child(_row(step, COLORS[number % COLORS.size()], number + 1, on_gamepad, wide, size))
		number += 1
	return made


## Adımın düz yazısı ve sonundaki tuşun adı (yoksa boş).
static func split(step: String, on_gamepad: bool) -> PackedStringArray:
	var at := step.rfind("{")
	if at < 0:
		return [step, ""]
	var what := step.substr(at + 1, step.rfind("}") - at - 1).to_upper()
	return [step.left(at).strip_edges(), TranslationServer.translate("HOW_%s_%s" % ["PAD" if on_gamepad else "KEY", what])]


static func _row(step: String, color: Color, number: int, on_gamepad: bool, wide: float, size: int) -> Control:
	var parts := split(step, on_gamepad)
	var row := Ui.row(9)
	row.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var side := size * 1.62
	var badge := Ui.label(str(number), size, Ui.MILK, true)
	badge.auto_translate_mode = Node.AUTO_TRANSLATE_MODE_DISABLED
	badge.custom_minimum_size = Vector2(side, side)
	badge.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	badge.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	badge.size_flags_vertical = Control.SIZE_SHRINK_BEGIN
	badge.add_theme_stylebox_override("normal", UiStyle.box(color, roundi(side / 2.0)))
	row.add_child(badge)
	var words := Ui.label(parts[0], size)
	words.auto_translate_mode = Node.AUTO_TRANSLATE_MODE_DISABLED
	words.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	words.add_theme_constant_override("line_spacing", -1)
	words.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	words.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	var room := wide - side - 9.0
	if parts[1]:
		var key := UiStyle.keycap(parts[1], roundi(size * 0.88))
		room -= key.get_theme_font(&"font").get_string_size(parts[1], HORIZONTAL_ALIGNMENT_LEFT, -1, roundi(size * 0.88)).x + 18.0 + 9.0
		words.custom_minimum_size.x = room
		row.add_child(words)
		row.add_child(key)
	else:
		words.custom_minimum_size.x = room
		row.add_child(words)
	return row
