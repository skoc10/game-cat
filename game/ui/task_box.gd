class_name TaskBox
extends Control
## Ekranın üst ortasındaki görev kutusu.
##
## Görev gelince "5 eşya kırma görevi geldi" diye iner, sonra küçülüp ilerlemeyi gösterir (Şangır Şungur 2/5).

const NEWS_SECONDS := 4.2
## Kutunun ekranın üst kenarından uzaklığı; kulaklar bu boşluğa sığar.
const TOP := 24.0

var mission: Mission

var _news: Array[Dictionary] = []
var _busy := false
var _tween: Tween

var _panel: PanelContainer
var _style: StyleBoxFlat
var _ears: Control
var _badge_style: StyleBoxFlat
var _badge: Label
var _head: Label
var _text: Label
var _score: Label
var _bar: ProgressBar


func _ready() -> void:
	set_anchors_and_offsets_preset(PRESET_TOP_WIDE)
	mouse_filter = MOUSE_FILTER_IGNORE
	_style = UiStyle.shaded(UiStyle.box(Color(Ui.PAPER, 0.97), 24, 4, Ui.EDGE), 0.28, 10, 4.0)
	_style.content_margin_left = 18
	_style.content_margin_right = 24
	_style.content_margin_top = 9
	_style.content_margin_bottom = 12
	_panel = PanelContainer.new()
	_panel.add_theme_stylebox_override("panel", _style)
	_panel.mouse_filter = MOUSE_FILTER_IGNORE
	add_child(_panel)
	_ears = UiStyle.ears(_panel, 27.0)
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 14)
	_panel.add_child(row)
	_badge = _label(row, 25, Ui.MILK)
	_badge.size_flags_vertical = SIZE_SHRINK_CENTER
	_badge.custom_minimum_size = Vector2(42, 42)
	_badge.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_badge.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	_badge_style = UiStyle.box(Ui.ROSE, 21)
	_badge.add_theme_stylebox_override("normal", _badge_style)
	var column := VBoxContainer.new()
	column.add_theme_constant_override("separation", 1)
	row.add_child(column)
	_head = _label(column, 15, Ui.INK)
	_text = _label(column, 23, Ui.INK)
	_bar = ProgressBar.new()
	_bar.show_percentage = false
	_bar.custom_minimum_size = Vector2(0, 9)
	_bar.add_theme_stylebox_override("background", UiStyle.box(Ui.PINK.lerp(Ui.MILK, 0.35), 5))
	_bar.add_theme_stylebox_override("fill", UiStyle.box(Ui.ROSE, 5))
	column.add_child(_bar)
	_score = _label(row, 27, Ui.INK)
	_score.size_flags_vertical = SIZE_SHRINK_CENTER
	_panel.hide()


func _label(parent: Node, size: int, color: Color) -> Label:
	var label := Label.new()
	label.auto_translate_mode = Node.AUTO_TRANSLATE_MODE_DISABLED
	label.add_theme_font_size_override("font_size", size)
	label.add_theme_color_override("font_color", color)
	label.mouse_filter = MOUSE_FILTER_IGNORE
	parent.add_child(label)
	return label


## Kutuda duyuru gösterir. Sıradakiler birbirini bekler.
func announce(head: String, text: String, badge := "!", color := Ui.ROSE, seconds := NEWS_SECONDS) -> void:
	_news.append({head = head, text = text, badge = badge, color = color, seconds = seconds})
	if not _busy:
		_next_news()


## Şu an ekranda duran yazı (testler okur).
func shown_text() -> String:
	return _text.text if _panel.visible else ""


func _next_news() -> void:
	if _news.is_empty():
		_busy = false
		_show_mission()
		return
	_busy = true
	var news: Dictionary = _news.pop_front()
	_fill(news.head, news.text, news.badge, news.color, "", -1.0)
	_drop_in()
	create_tween().tween_callback(_next_news).set_delay(news.seconds)


func follow(now: Mission) -> void:
	mission = now
	if not _busy:
		_show_mission()


func refresh() -> void:
	if not _busy:
		_show_mission(true)


func _show_mission(pulse := false) -> void:
	if mission == null or mission.is_done:
		if _panel.visible:
			_slide_out()
		return
	var fresh := not _panel.visible
	_fill(mission.title(), mission.task(), "", Ui.EDGE, mission.score(), float(mission.count) / mission.goal if mission.goal > 1 else -1.0)
	if fresh:
		_drop_in()
	elif pulse:
		_pulse()


func _fill(head: String, text: String, badge: String, color: Color, score: String, share: float) -> void:
	_head.text = head
	# Pastel renk küçük yazıda okunmaz; mürekkebe karışır.
	_head.add_theme_color_override("font_color", color.lerp(Ui.INK, 0.62))
	_text.text = text
	_badge.text = badge
	_badge.visible = badge != ""
	_badge_style.bg_color = color
	_style.border_color = color.lerp(Ui.MILK, 0.15)
	_ears.queue_redraw()
	_score.text = score
	_score.visible = score != ""
	_bar.visible = share >= 0.0
	_bar.value = share * 100.0
	_panel.reset_size()
	_panel.position.x = (size.x - _panel.size.x) / 2.0
	_center.call_deferred()


func _center() -> void:
	_panel.reset_size()
	_panel.position.x = (size.x - _panel.size.x) / 2.0
	_panel.pivot_offset = _panel.size / 2.0


func _notification(what: int) -> void:
	if what == NOTIFICATION_RESIZED and _panel:
		_center()


func _drop_in() -> void:
	_panel.show()
	_restart()
	_panel.position.y = -110.0
	_panel.scale = Vector2.ONE
	_tween.tween_property(_panel, "position:y", TOP, 0.55).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)


func _slide_out() -> void:
	_restart()
	_tween.tween_property(_panel, "position:y", -120.0, 0.35).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_IN)
	_tween.tween_callback(_panel.hide)


func _pulse() -> void:
	_restart()
	_panel.position.y = TOP
	_panel.scale = Vector2.ONE * 1.10
	_tween.tween_property(_panel, "scale", Vector2.ONE, 0.30).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)


func _restart() -> void:
	if _tween:
		_tween.kill()
	_tween = create_tween().set_process_mode(Tween.TWEEN_PROCESS_IDLE)
