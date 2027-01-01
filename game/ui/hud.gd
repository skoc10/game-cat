class_name Hud
extends CanvasLayer
## Oyun sırasında ekranda duranlar: orta nokta, üstte görev kutusu, sağ üstte Fındık ve görevler düğmeleri, altta
## konuşmalar ve solda kısa ipuçları. Her ipucu yapılınca kaybolur.

## Görev kutusuna ya da görevler düğmesine basıldı.
signal missions_requested
## Fındık düğmesine basıldı.
signal findik_requested

const HINTS: Array[StringName] = [
	&"HINT_MOVE", &"HINT_JUMP", &"HINT_SWAT", &"HINT_CLIMB", &"HINT_PUSH", &"HINT_BITE", &"HINT_THROW", &"HINT_RUN", &"HINT_MEOW", &"HINT_WATCH", &"HINT_MENU",
]
## Ekranda aynı anda en çok bu kadar ipucu durur; biri öğrenilince sıradaki gelir.
const AT_ONCE := 4
## Yürüme ipucunun kapanması için gidilen yol (metre).
const WALKED_ENOUGH := 1.5
## Tırmanma ipucunun kapanması için tutunduğu yerden bu kadar yükselmesi gerekir; duvara değmek yetmez (metre).
const CLIMBED_ENOUGH := 0.5
## Duvardaki kediye hangi tuşun ne yaptığı, duvarda toplam bu kadar kalana kadar yazar (saniye).
const CLIMB_LESSON := 14.0

## Yol gösterici; yol ekranın dışındaysa kenarda ok çıkar.
var guide: Guide

## Son kullanılan alet: gamepad ise ipuçları onun tuşlarını yazar.
var _on_gamepad := false
var _labels := {}
var _cat: Cat
var _start := Vector3.ZERO
## Duvara tutunduğu yükseklik ve duvarda geçirdiği toplam süre.
var _gripped_at := 0.0
var _on_wall := 0.0

var tasks := TaskBox.new()
var talk := Talk.new()
var findik_button := HudButton.make(&"findik", "NAME_FINDIK", "H", &"pad_down", Color(1.0, 0.86, 0.62), Color(0.80, 0.59, 0.44))
var missions_button := HudButton.make(&"list", "MENU_MISSIONS", "G", &"pad_up", Color(1.0, 0.74, 0.83), Ui.ROSE)

var _corner := Ui.row(2)
var _way := WayArrow.new()
var _card := ChapterCard.new()
var _notice := Label.new()
## Baktığı şeyle ne yapabileceği ("Dolabını aç: pati at"). notice() varken görünmez.
var _prompt := ""
var _noticing := false
## Mini oyunların iri yazısı: "3, 2, 1, Başla!".
var _shout := Label.new()
var _shouting: Tween

@onready var _reticle: Reticle = %Reticle
@onready var _list: VBoxContainer = %Hints


func _ready() -> void:
	for hint in HINTS:
		var label := Label.new()
		label.label_settings = preload("res://game/ui/hint_style.tres")
		label.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN
		label.add_theme_stylebox_override("normal", UiStyle.pill_box(12.0, 3.0))
		_list.add_child(label)
		_labels[hint] = label
	_write()
	_show_first()
	for part: Control in [_way, _card, tasks, talk, _corner]:
		add_child(part)
	_corner.add_child(findik_button)
	_corner.add_child(missions_button)
	_corner.set_anchors_and_offsets_preset(Control.PRESET_TOP_RIGHT, Control.PRESET_MODE_MINSIZE, 20)
	_corner.grow_horizontal = Control.GROW_DIRECTION_BEGIN
	findik_button.pressed.connect(findik_requested.emit)
	missions_button.pressed.connect(missions_requested.emit)
	tasks.pressed.connect(missions_requested.emit)
	var low := CenterContainer.new()
	low.set_anchors_preset(Control.PRESET_FULL_RECT)
	low.anchor_top = 0.75
	low.anchor_bottom = 0.75
	low.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(low)
	_notice.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_notice.add_theme_font_size_override("font_size", 25)
	_notice.add_theme_color_override("font_color", Ui.INK)
	_notice.add_theme_stylebox_override("normal", UiStyle.pill_box(22.0, 6.0))
	_notice.hide()
	low.add_child(_notice)
	_shout.set_anchors_preset(Control.PRESET_FULL_RECT)
	_shout.anchor_bottom = 0.72
	_shout.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_shout.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	_shout.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_shout.add_theme_font_override("font", Ui.TITLE_FONT)
	_shout.add_theme_font_size_override("font_size", 92)
	_shout.add_theme_color_override("font_outline_color", Color(1.0, 1.0, 1.0, 0.96))
	_shout.add_theme_constant_override("outline_size", 26)
	_shout.add_theme_color_override("font_shadow_color", Color(Ui.PLUM, 0.35))
	_shout.add_theme_constant_override("shadow_offset_x", 0)
	_shout.add_theme_constant_override("shadow_offset_y", 6)
	_shout.add_theme_constant_override("shadow_outline_size", 30)
	_shout.hide()
	add_child(_shout)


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


## Ekranın ortasında zıplayarak beliren, kısa süre kalan iri yazı.
func shout(text: String, color := Ui.ROSE, seconds := 0.75) -> void:
	if _shouting:
		_shouting.kill()
	_shout.text = text
	_shout.add_theme_color_override("font_color", color)
	_shout.pivot_offset = Vector2(_shout.size.x * 0.5, _shout.size.y * 0.5)
	_shout.scale = Vector2.ONE * 0.4
	_shout.modulate.a = 1.0
	_shout.show()
	_shouting = _shout.create_tween()
	_shouting.tween_property(_shout, "scale", Vector2.ONE, 0.22).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	_shouting.tween_property(_shout, "modulate:a", 0.0, 0.25).set_delay(maxf(0.05, seconds - 0.45))
	_shouting.tween_callback(_shout.hide)


func shout_text() -> String:
	return _shout.text if _shout.visible else ""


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
	for part: Control in [_reticle, _list, tasks, _notice, _shout, _corner, _way]:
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
	cat.climb.gripped.connect(func() -> void: _gripped_at = cat.global_position.y)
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


## Duvardaki kedinin tuşları: yukarı, sıçra, bırak. Öğrendiyse ya da duvarda değilse boş.
func climb_lesson() -> String:
	if not _cat.climb.on or _on_wall > CLIMB_LESSON:
		return ""
	return "CLIMB_LESSON_PAD" if _on_gamepad else "CLIMB_LESSON"


func _process(delta: float) -> void:
	if _cat == null:
		return
	if _cat.climb.on:
		_on_wall += delta
		if _cat.global_position.y > _gripped_at + CLIMBED_ENOUGH:
			done(&"HINT_CLIMB")
	_way.way = guide.turn() if guide else Vector2.ZERO
	_reticle.visible = not _cat.paws.reaching
	var near := _prompt != "" or _cat.reach.is_useful()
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
	findik_button.show_keys(_on_gamepad)
	missions_button.show_keys(_on_gamepad)


## Oyuncu gamepad mi kullanıyor? Menüler tuş adlarını buna göre yazar.
func is_on_gamepad() -> bool:
	return _on_gamepad
