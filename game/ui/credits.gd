class_name Credits
extends CanvasLayer
## Kapanış yazıları: sağda ağır ağır yukarı akar; finalde oyuncu bu sırada evde gezebilir.

signal finished

const SPEED := 46.0
## Satır başı: * başlık, + ad, boş satır ara. Kaynakların tamamı assets/KAYNAKLAR.csv dosyasındadır.
const LINES: Array[String] = [
	"*GAME_TITLE", "", "",
	"-CREDIT_MADE", "+CREDIT_MADE_BY", "",
	"-CREDIT_MODELS", "+CREDIT_OWN_MODELS", "",
	"-CREDIT_MUSIC", "+CREDIT_OWN_MUSIC", "",
	"-CREDIT_SOUNDS", "+CREDIT_OWN_SOUNDS", "+CREDIT_SARDIN", "",
	"-CREDIT_TEXTURES", "+CREDIT_TEXTURES_BY", "",
	"-CREDIT_ENGINE", "+Godot Engine", "+Jolt Physics", "+Blender", "",
	"-CREDIT_CAST", "+NAME_NINE", "+NAME_LOKMA", "+$name", "", "",
]

var _root: Control
var _column: VBoxContainer
var _skip: Label
var _running := false


func _ready() -> void:
	layer = 7
	process_mode = Node.PROCESS_MODE_ALWAYS
	_root = Control.new()
	_root.set_anchors_preset(Control.PRESET_FULL_RECT)
	_root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_root)
	var shade := Ui.cover(Color(0.11, 0.07, 0.06, 0.62))
	shade.anchor_left = 0.60
	shade.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_root.add_child(shade)
	_column = Ui.column(6)
	_column.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_root.add_child(_column)
	_skip = Ui.shadow(Ui.label("CREDIT_SKIP", 15, Color(1.0, 0.95, 0.88, 0.8)))
	_skip.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_LEFT, Control.PRESET_MODE_MINSIZE, 22)
	_skip.grow_vertical = Control.GROW_DIRECTION_BEGIN
	_root.add_child(_skip)
	hide()


## stats, finalde en alta yazılan sonuçlar: ["Kırılan eşya: 47", ...]
func roll(stats: Array[String] = []) -> void:
	Ui.clear(_column)
	for line in LINES:
		_write(line)
	if stats:
		_write("-CREDIT_STATS")
		for line in stats:
			_write("=" + line)
		_write("")
		_write("")
	_write("*CREDIT_THANKS")
	show()
	_running = true
	_column.custom_minimum_size.x = _root.size.x * 0.40 - 48.0
	_column.reset_size()
	_column.position = Vector2(_root.size.x * 0.60 + 24.0, _root.size.y)


func is_rolling() -> bool:
	return _running


func _write(line: String) -> void:
	if line == "":
		var gap := Control.new()
		gap.custom_minimum_size.y = 26.0
		_column.add_child(gap)
		return
	var label: Label
	match line[0]:
		"*": label = Ui.label(line.substr(1), 40, Color(1.0, 0.94, 0.84), true)
		"-": label = Ui.label(line.substr(1), 17, Color(1.0, 0.80, 0.50))
		_: label = Ui.label(line.substr(1), 23, Color(1.0, 0.97, 0.92))
	if line[0] == "=" or line == "+$name":
		label.auto_translate_mode = Node.AUTO_TRANSLATE_MODE_DISABLED
	if line == "+$name":
		label.text = Save.cat_name if Save.cat_name else tr("CAT_NO_NAME")
	label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_column.add_child(label)


func _process(delta: float) -> void:
	if not _running:
		return
	_column.position.y -= SPEED * delta
	# Son satır ekranın ortasına gelince biraz durur, sonra kapanır.
	if _column.position.y + _column.size.y < _root.size.y * 0.35:
		stop()


func stop() -> void:
	if not _running:
		return
	_running = false
	hide()
	finished.emit()


func _input(event: InputEvent) -> void:
	if visible and event.is_action_pressed("pause"):
		get_viewport().set_input_as_handled()
		stop()
