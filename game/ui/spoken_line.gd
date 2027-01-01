class_name SpokenLine
extends Label
## Fındık'ın sözü: harf harf yazılır; yazılırken ağzı oynar, hece hece sesi çıkar.

const LETTERS_PER_SECOND := 46.0
const SYLLABLE := 0.12
## Sözün bu kadar harfi yazıldıktan sonra basılan düğme yarım kalan sözü tamamlar; öncesi bir önceki basıştan kalmadır.
const BEGUN := 4.0

## Sözü söyleyen
var speaker: Findik

var _typed := 0.0
var _syllable := 0.0


func _init() -> void:
	auto_translate_mode = Node.AUTO_TRANSLATE_MODE_DISABLED
	autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	# Satırlar bütün söze göre bölünür; yazılan sözcük alt satıra atlamaz, balon büyümez.
	visible_characters_behavior = TextServer.VC_CHARS_AFTER_SHAPING
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_theme_color_override("font_color", Ui.INK)
	set_process(false)


func say(words: String) -> void:
	text = words
	visible_characters = 0
	_typed = 0.0
	_syllable = 0.0
	speaker.talking = true
	set_process(true)


## Yazılmakta olan sözün kalanını hemen gösterir.
func finish() -> void:
	visible_characters = -1
	speaker.talking = false
	set_process(false)


## Sözün satır sayısı artmadan sığdığı en dar en. Balona sarılınca son satırda tek sözcük kalmaz.
func snug(widest: float) -> float:
	var narrow := widest
	while narrow > 40.0 and _tall(narrow - 3.0) <= _tall(widest):
		narrow -= 3.0
	return narrow


func _tall(wide: float) -> float:
	return get_theme_font(&"font").get_multiline_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, wide, get_theme_font_size(&"font_size")).y


func is_half_said() -> bool:
	return visible_characters >= 0 and _typed > BEGUN


func _process(delta: float) -> void:
	_typed += delta * LETTERS_PER_SECOND
	if _typed >= text.length():
		finish()
		return
	visible_characters = int(_typed)
	_syllable -= delta
	if _syllable <= 0.0:
		_syllable = SYLLABLE * randf_range(0.8, 1.5)
		Sfx.ui(&"findik_konus", -9.0)
