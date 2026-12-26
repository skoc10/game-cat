class_name TaskBox
extends Control
## Ekranın üst ortasındaki görev kutusu.
##
## Görev gelince "5 eşya kırma görevi geldi" diye iner, sonra küçülüp ilerlemeyi gösterir (Şangır Şungur 2/5).

const CREAM := Color(0.98, 0.95, 0.89, 0.96)
const INK := Color(0.24, 0.17, 0.14)
const TEAL := Color(0.29, 0.47, 0.46)
const GOLD := Color(0.88, 0.63, 0.24)
const NEWS_SECONDS := 4.2

var mission: Mission

var _news: Array[Dictionary] = []
var _busy := false
var _tween: Tween

var _panel: PanelContainer
var _style: StyleBoxFlat
var _badge: Label
var _head: Label
var _text: Label
var _score: Label
var _bar: ProgressBar


func _ready() -> void:
	set_anchors_and_offsets_preset(PRESET_TOP_WIDE)
	mouse_filter = MOUSE_FILTER_IGNORE
	_style = StyleBoxFlat.new()
	_style.bg_color = CREAM
	_style.set_corner_radius_all(20)
	_style.set_border_width_all(3)
	_style.border_color = TEAL
	_style.content_margin_left = 20
	_style.content_margin_right = 24
	_style.content_margin_top = 10
	_style.content_margin_bottom = 12
	_style.shadow_color = Color(0.15, 0.09, 0.07, 0.35)
	_style.shadow_size = 10
	_panel = PanelContainer.new()
	_panel.add_theme_stylebox_override("panel", _style)
	_panel.mouse_filter = MOUSE_FILTER_IGNORE
	add_child(_panel)
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 14)
	_panel.add_child(row)
	_badge = _label(row, 30, TEAL)
	_badge.size_flags_vertical = SIZE_SHRINK_CENTER
	var column := VBoxContainer.new()
	column.add_theme_constant_override("separation", 1)
	row.add_child(column)
	_head = _label(column, 15, TEAL)
	_text = _label(column, 23, INK)
	_bar = ProgressBar.new()
	_bar.show_percentage = false
	_bar.custom_minimum_size = Vector2(0, 7)
	var back := StyleBoxFlat.new()
	back.bg_color = Color(0.84, 0.78, 0.69)
	back.set_corner_radius_all(4)
	var fill := StyleBoxFlat.new()
	fill.bg_color = GOLD
	fill.set_corner_radius_all(4)
	_bar.add_theme_stylebox_override("background", back)
	_bar.add_theme_stylebox_override("fill", fill)
	column.add_child(_bar)
	_score = _label(row, 27, INK)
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
func announce(head: String, text: String, badge := "!", color := TEAL, seconds := NEWS_SECONDS) -> void:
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
	_fill(mission.title(), mission.task(), "", TEAL, mission.score(), float(mission.count) / mission.goal if mission.goal > 1 else -1.0)
	if fresh:
		_drop_in()
	elif pulse:
		_pulse()


func _fill(head: String, text: String, badge: String, color: Color, score: String, share: float) -> void:
	_head.text = head
	_head.add_theme_color_override("font_color", color)
	_text.text = text
	_badge.text = badge
	_badge.visible = badge != ""
	_badge.add_theme_color_override("font_color", color)
	_style.border_color = color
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
	_tween.tween_property(_panel, "position:y", 18.0, 0.55).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)


func _slide_out() -> void:
	_restart()
	_tween.tween_property(_panel, "position:y", -120.0, 0.35).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_IN)
	_tween.tween_callback(_panel.hide)


func _pulse() -> void:
	_restart()
	_panel.position.y = 18.0
	_panel.scale = Vector2.ONE * 1.10
	_tween.tween_property(_panel, "scale", Vector2.ONE, 0.30).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)


func _restart() -> void:
	if _tween:
		_tween.kill()
	_tween = create_tween().set_process_mode(Tween.TWEEN_PROCESS_IDLE)
