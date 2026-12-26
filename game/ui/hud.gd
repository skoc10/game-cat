class_name Hud
extends CanvasLayer
## Oyun sırasında ekranda duranlar: orta nokta, üstte görev kutusu, altta konuşmalar ve solda kısa ipuçları.
## Her ipucu yapılınca kaybolur.

const HINTS: Array[StringName] = [
	&"HINT_MOVE", &"HINT_JUMP", &"HINT_SWAT", &"HINT_PUSH", &"HINT_BITE", &"HINT_THROW", &"HINT_RUN", &"HINT_MEOW", &"HINT_WATCH", &"HINT_MENU",
]
## Ekranda aynı anda en çok bu kadar ipucu durur; biri öğrenilince sıradaki gelir.
const AT_ONCE := 4
## Yürüme ipucunun kapanması için gidilen yol (metre).
const WALKED_ENOUGH := 1.5

## Son kullanılan alet: gamepad ise ipuçları onun tuşlarını yazar.
var _on_gamepad := false
var _labels := {}
var _cat: Cat
var _start := Vector3.ZERO

var tasks := TaskBox.new()
var talk := Talk.new()

var _card := ChapterCard.new()
var _notice := Label.new()
## Baktığı şeyle ne yapabileceği ("Dolabını aç: pati at"). notice() varken görünmez.
var _prompt := ""
var _noticing := false

@onready var _reticle: Reticle = %Reticle
@onready var _list: VBoxContainer = %Hints


func _ready() -> void:
	for hint in HINTS:
		var label := Label.new()
		label.label_settings = preload("res://game/ui/hint_style.tres")
		_list.add_child(label)
		_labels[hint] = label
	_write()
	_show_first()
	for part: Control in [_card, tasks, talk]:
		add_child(part)
	_notice.set_anchors_preset(Control.PRESET_FULL_RECT)
	_notice.anchor_top = 0.62
	_notice.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_notice.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_notice.add_theme_font_size_override("font_size", 30)
	_notice.add_theme_color_override("font_color", Color(1.0, 0.95, 0.86))
	_notice.add_theme_color_override("font_outline_color", Color(0.20, 0.11, 0.08, 0.9))
	_notice.add_theme_constant_override("outline_size", 9)
	_notice.hide()
	add_child(_notice)


## Ekranın ortasının altında, iş bitene kadar duran yazı ("Pati at, kapağı aç!").
func notice(text: String) -> void:
	_noticing = true
	_notice.text = text
	_notice.show()


## Ekranın ortasında yazan ipucu; yoksa boş.
func notice_text() -> String:
	return _notice.tr(_notice.text) if _notice.visible else ""


func hide_notice() -> void:
	_noticing = false
	_notice.text = _prompt
	_notice.visible = _prompt != ""


## Baktığı şeyin kısa ipucu; boş metin kaldırır.
func prompt(text: String) -> void:
	if text == _prompt:
		return
	_prompt = text
	if not _noticing:
		hide_notice()


## Sahne oynanırken yalnızca konuşmalar görünür; ipuçları, görev kutusu ve orta nokta saklanır.
func cinema(on: bool) -> void:
	show()
	for part: Control in [_reticle, _list, tasks, _notice]:
		part.modulate.a = 0.0 if on else 1.0


func show_card(small: String, big: String, at_top := false) -> void:
	_card.display(small, big, at_top)


## Kırmızı saatin tuşu ilk görev gelince öğretilir.
func learn_watch() -> void:
	if _labels.has(&"HINT_WATCH"):
		_list.move_child(_labels[&"HINT_WATCH"], 0)
		_show_first()


func _show_first() -> void:
	var shown := 0
	for label: Label in _list.get_children():
		if label.has_meta(&"done"):
			continue
		label.visible = shown < AT_ONCE
		shown += 1


func watch(cat: Cat) -> void:
	_cat = cat
	_start = cat.global_position
	cat.leaped.connect(done.bind(&"HINT_JUMP"))
	cat.meowed.connect(done.bind(&"HINT_MEOW"))
	cat.paws.swatted.connect(func(_body: RigidBody3D) -> void: done(&"HINT_SWAT"))
	cat.paws.pushed.connect(done.bind(&"HINT_PUSH"))
	cat.mouth.released.connect(func(_item: Item, thrown: bool) -> void: done(&"HINT_THROW" if thrown else &"HINT_BITE"))


## İpucunu kapatır; oyuncu artık biliyor.
func done(hint: StringName) -> void:
	if not _labels.has(hint):
		return
	var label: Label = _labels[hint]
	_labels.erase(hint)
	label.set_meta(&"done", true)
	var tween := label.create_tween()
	tween.tween_property(label, "modulate:a", 0.0, 0.6)
	tween.tween_callback(label.queue_free)
	_show_first()


func remaining() -> int:
	return _labels.size()


func _process(_delta: float) -> void:
	if _cat == null:
		return
	_reticle.visible = not _cat.paws.reaching
	var near := _cat.reach.is_useful()
	if near != _reticle.active:
		_reticle.active = near
	if _cat.global_position.distance_to(_start) > WALKED_ENOUGH:
		done(&"HINT_MOVE")
	if _cat.ground_speed() > _cat.walk_speed * 1.6:
		done(&"HINT_RUN")


func _input(event: InputEvent) -> void:
	var gamepad := event is InputEventJoypadButton or (event is InputEventJoypadMotion and absf(event.axis_value) > 0.5)
	var desk := event is InputEventKey or event is InputEventMouseButton
	if (gamepad and not _on_gamepad) or (desk and _on_gamepad):
		_on_gamepad = gamepad
		_write()


func _write() -> void:
	for hint: StringName in _labels:
		_labels[hint].text = String(hint) + ("_PAD" if _on_gamepad else "")
