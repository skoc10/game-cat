class_name TaskBox
extends Control
## Ekranın üst ortasındaki görev kutusu ve altından çıkan haber şeridi.
##
## Kutuda hep oyuncunun görevi durur (Şangır Şungur 2/5); görev bitene ya da oyuncu başkasını seçene kadar kaybolmaz.
## Görev gelirken "5 eşya kırma görevi geldi", biterken "Görev tamam!" der. Görevle ilgisi olmayan haberler (açılan oda,
## bulunan düğme, dolaba gelen parça) altındaki şeritte sırayla görünür, görevin üstünü örtmez.

## Kutuya tıklandı ya da dokunuldu.
signal pressed

const NEWS_SECONDS := 4.2
const TOAST_SECONDS := 2.6
## Kutunun ekranın üst kenarından uzaklığı; kulaklar bu boşluğa sığar.
const TOP := 24.0
const GAP := 9.0


class Card extends PanelContainer:
	## Rozet, başlık, yazı, ilerleme çubuğu ve sayı.
	var words: Label
	var _style: StyleBoxFlat
	var _badge_style: StyleBoxFlat
	var _badge: Label
	var _head: Label
	var _score: Label
	var _bar: ProgressBar
	var _ears: Control

	func _init(size: int, with_ears: bool) -> void:
		_style = UiStyle.shaded(UiStyle.box(Color(Ui.PAPER, 0.97), roundi(size * 1.05), 4 if with_ears else 3, Ui.EDGE), 0.28, 10, 4.0)
		_style.content_margin_left = size * 0.8
		_style.content_margin_right = size * 1.05
		_style.content_margin_top = size * 0.4
		_style.content_margin_bottom = size * 0.5
		add_theme_stylebox_override("panel", _style)
		mouse_filter = MOUSE_FILTER_IGNORE
		if with_ears:
			_ears = UiStyle.ears(self, size * 1.17)
		var row := HBoxContainer.new()
		row.mouse_filter = MOUSE_FILTER_IGNORE
		row.add_theme_constant_override("separation", roundi(size * 0.6))
		add_child(row)
		var side := size * 1.82
		_badge = _label(row, roundi(size * 1.08), Ui.MILK)
		_badge.size_flags_vertical = SIZE_SHRINK_CENTER
		_badge.custom_minimum_size = Vector2(side, side)
		_badge.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		_badge.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
		_badge_style = UiStyle.box(Ui.ROSE, roundi(side / 2.0))
		_badge.add_theme_stylebox_override("normal", _badge_style)
		var column := VBoxContainer.new()
		column.mouse_filter = MOUSE_FILTER_IGNORE
		column.add_theme_constant_override("separation", 1)
		row.add_child(column)
		_head = _label(column, roundi(size * 0.66), Ui.INK)
		words = _label(column, size, Ui.INK)
		_bar = ProgressBar.new()
		_bar.show_percentage = false
		_bar.mouse_filter = MOUSE_FILTER_IGNORE
		_bar.custom_minimum_size = Vector2(0, 9)
		_bar.add_theme_stylebox_override("background", UiStyle.box(Ui.PINK.lerp(Ui.MILK, 0.35), 5))
		_bar.add_theme_stylebox_override("fill", UiStyle.box(Ui.ROSE, 5))
		column.add_child(_bar)
		_score = _label(row, roundi(size * 1.18), Ui.INK)
		_score.size_flags_vertical = SIZE_SHRINK_CENTER
		hide()

	func _label(parent: Node, size: int, color: Color) -> Label:
		var label := Label.new()
		label.auto_translate_mode = Node.AUTO_TRANSLATE_MODE_DISABLED
		label.add_theme_font_size_override("font_size", size)
		label.add_theme_color_override("font_color", color)
		label.mouse_filter = MOUSE_FILTER_IGNORE
		parent.add_child(label)
		return label

	## share, çubuğun dolu kısmıdır (0-1); eksiyse çubuk çıkmaz.
	func fill(head: String, text: String, badge: String, color: Color, score := "", share := -1.0) -> void:
		_head.text = head
		# Pastel renk küçük yazıda okunmaz; mürekkebe karışır.
		_head.add_theme_color_override("font_color", color.lerp(Ui.INK, 0.62))
		words.text = text
		_badge.text = badge
		_badge.visible = badge != ""
		_badge_style.bg_color = color
		_style.border_color = color.lerp(Ui.MILK, 0.15)
		if _ears:
			_ears.queue_redraw()
		_score.text = score
		_score.visible = score != ""
		_bar.visible = share >= 0.0
		_bar.value = share * 100.0
		center()
		center.call_deferred()

	func center() -> void:
		reset_size()
		position.x = (get_parent_control().size.x - size.x) / 2.0
		pivot_offset = size / 2.0


## Oyuncunun görevi.
var mission: Mission

## Görev gelirken ve biterken kutunun kısa süre söylediği.
var _moment := {}
## Görev yokken kutuda duran yönlendirme ("Fındık'ın kapısına pati at").
var _tip := {}
var _ending: Tween
var _box: Card
var _slide: Tween

var _news: Array[Dictionary] = []
var _telling := {}
var _toast: Card
var _telling_ends: Tween


func _ready() -> void:
	set_anchors_and_offsets_preset(PRESET_TOP_WIDE)
	mouse_filter = MOUSE_FILTER_IGNORE
	_toast = Card.new(18, false)
	add_child(_toast)
	_box = Card.new(23, true)
	# Farenin yakalı olmadığı yerde (dokunmatik ekran) kutunun kendisi düğmedir.
	_box.mouse_filter = MOUSE_FILTER_STOP
	_box.gui_input.connect(func(event: InputEvent) -> void:
		if event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_LEFT:
			_box.accept_event()
			pressed.emit())
	add_child(_box)


# --- Görev kutusu ---

## Yeni görev: kutu iner, önce duyurusunu söyler, sonra görevin kendisi kalır.
func present(now: Mission, head: String, color := Ui.ROSE) -> void:
	mission = now
	_tip = {}
	_say({head = head, text = now.news(), badge = "!", color = color}, NEWS_SECONDS)
	_drop_in()


## Oyuncunun görevi bitti; kutu gitmeden önce söyler.
func celebrate(head: String, text: String, badge := "✓", color := Ui.MINT, seconds := TOAST_SECONDS) -> void:
	var fresh := not _box.visible
	_say({head = head, text = text, badge = badge, color = color}, seconds)
	if fresh:
		_drop_in()
	else:
		_pulse()


## Kutuda bundan sonra bu görev durur; null ise kutu kalkar.
func follow(now: Mission) -> void:
	mission = now
	if now:
		_tip = {}
	if _moment.is_empty():
		_show_mission()


## Görev yokken kutuda duran yönlendirme; boş metin kaldırır.
func guide(head := "", text := "") -> void:
	_tip = {head = head, text = text} if text else {}
	if _moment.is_empty():
		_show_mission()


func refresh() -> void:
	if _moment.is_empty():
		_show_mission(true)


## Şu an kutuda duran yazı (testler okur).
func shown_text() -> String:
	return _box.words.text if _box.visible else ""


func _say(moment: Dictionary, seconds: float) -> void:
	_moment = moment
	_box.fill(moment.head, moment.text, moment.badge, moment.color)
	if _ending:
		_ending.kill()
	_ending = create_tween()
	_ending.tween_callback(func() -> void:
		_moment = {}
		_show_mission()).set_delay(seconds)


func _show_mission(pulse := false) -> void:
	var fresh := not _box.visible
	if is_instance_valid(mission) and not mission.is_done:
		_box.fill(mission.title(), mission.task(), "", Ui.EDGE, mission.score(), float(mission.count) / mission.goal if mission.goal > 1 else -1.0)
	elif _tip:
		_box.fill(_tip.head, _tip.text, "", Ui.GOLD)
	else:
		if not fresh:
			_slide_out()
		return
	if fresh:
		_drop_in()
	elif pulse:
		_pulse()
	elif _slide == null or not _slide.is_running():
		_box.position.y = TOP


func _drop_in() -> void:
	_box.show()
	_restart()
	_box.position.y = -110.0
	_box.scale = Vector2.ONE
	_slide.tween_property(_box, "position:y", TOP, 0.55).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)


func _slide_out() -> void:
	_restart()
	_slide.tween_property(_box, "position:y", -130.0, 0.35).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_IN)
	_slide.tween_callback(_box.hide)


func _pulse() -> void:
	_restart()
	_box.position.y = TOP
	_box.scale = Vector2.ONE * 1.10
	_slide.tween_property(_box, "scale", Vector2.ONE, 0.30).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)


func _restart() -> void:
	if _slide:
		_slide.kill()
	_slide = create_tween().set_process_mode(Tween.TWEEN_PROCESS_IDLE)


# --- Haber şeridi ---

## Haberler birbirini bekler. key verilirse aynı adlı eski haberin yerine geçer (sayısı artan görev).
func toast(head: String, text: String, badge := "!", color := Ui.ROSE, seconds := TOAST_SECONDS, key := "") -> void:
	var news := {head = head, text = text, badge = badge, color = color, seconds = seconds, key = key}
	if key:
		if _telling.get("key", "") == key:
			_tell(news)
			return
		for i in _news.size():
			if _news[i].key == key:
				_news[i] = news
				return
	_news.append(news)
	if _telling.is_empty():
		_next_news()


func toast_text() -> String:
	return _toast.words.text if _toast.visible else ""


func _next_news() -> void:
	if _news.is_empty():
		_telling = {}
		return
	_tell(_news.pop_front())
	_toast.position.y = _toast_place() - 26.0


func _tell(news: Dictionary) -> void:
	_telling = news
	_toast.fill(news.head, news.text, news.badge, news.color)
	_toast.show()
	if _telling_ends:
		_telling_ends.kill()
	_telling_ends = create_tween()
	_telling_ends.tween_property(_toast, "modulate:a", 1.0, 0.18)
	_telling_ends.tween_property(_toast, "modulate:a", 0.0, 0.22).set_delay(news.seconds)
	_telling_ends.tween_callback(_toast.hide)
	_telling_ends.tween_callback(_next_news)


## Şerit kutunun altında durur; kutu yokken onun yerine geçer.
func _toast_place() -> float:
	return maxf(TOP - 6.0, _box.position.y + _box.size.y + GAP) if _box.visible else TOP - 6.0


func _process(delta: float) -> void:
	if _toast.visible:
		_toast.position.y = lerpf(_toast.position.y, _toast_place(), 1.0 - exp(-14.0 * delta))


func _notification(what: int) -> void:
	if what == NOTIFICATION_RESIZED and _box:
		_box.center()
		_toast.center()
