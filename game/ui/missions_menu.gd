class_name MissionsMenu
extends CanvasLayer
## Görevler ekranı: evin bütün görevleri oda oda, resimli kartlar halinde dizilir.
##
## Karta basınca sağda ne yapılacağı ve nasıl yapılacağı yazar; görev oradan başlatılır ya da yeri gösterilir. Fareyle ve
## dokunarak, klavyeyle (oklar, Q/E ya da Page Up/Down oda değiştirir) ve gamepad'le (LB/RB) gezilir.

signal closed
## Oyuncu bu görevi yapmak istiyor.
signal chosen(id: StringName)
## Oyuncu bu görevin yerini görmek istiyor.
signal way_requested(id: StringName)

## Bölümler: adı, simgesi, simgenin rengi, bölümün rengi.
const TABS: Dictionary[StringName, Array] = {
	&"salon": ["ROOM_SALON", &"sofa", Color(1.0, 0.56, 0.68), Color(1.0, 0.66, 0.76)],
	&"mutfak": ["ROOM_MUTFAK", &"cake", Color(1.0, 0.60, 0.72), Color(1.0, 0.76, 0.48)],
	&"banyo": ["ROOM_BANYO", &"duck", Color(1.0, 0.84, 0.36), Color(0.50, 0.80, 1.0)],
	&"yatak": ["ROOM_YATAK", &"moon", Color(0.74, 0.66, 0.98), Color(0.76, 0.68, 0.99)],
	&"gizli": ["ROOM_GIZLI", &"key", Color(1.0, 0.76, 0.32), Color(0.98, 0.56, 0.58)],
	&"mini": ["MISSIONS_MINI", &"trophy", Color(1.0, 0.78, 0.34), Color(0.52, 0.86, 0.73)],
}
const INNER := Vector2(1180, 632)
const DETAILS := 384.0
const COLUMNS := 4
const CARD := Vector2(175, 156)
const GAP := 10
const PICTURE_TALL := 158.0

var story: Story

var _tab: StringName = &"salon"
var _picked: StringName
var _studio: MissionStudio
var _tabs: HBoxContainer
var _counts: HBoxContainer
var _shelf: PanelContainer
var _scroll: ScrollContainer
var _grid: GridContainer
var _side: PanelContainer
var _details: VBoxContainer
var _main: Button
var _was_paused := false
var _on_gamepad := false
## Son dokunuş fareyle ya da parmakla mıydı? Tuşla basılan karttan sonra seçim asıl düğmeye geçer.
var _by_pointer := false


func _ready() -> void:
	layer = 9
	process_mode = Node.PROCESS_MODE_ALWAYS
	hide()


# --- Kurulum ---

## Ekran ilk açılışta kurulur.
func _build() -> void:
	if _studio:
		return
	_studio = MissionStudio.new()
	add_child(_studio)
	var cover := Ui.cover(Color(0.52, 0.24, 0.36, 0.58))
	cover.draw.connect(func() -> void: UiStyle.sprinkle(cover, Color(1.0, 0.86, 0.92, 0.16), 120.0, 20.0))
	add_child(cover)
	var center := CenterContainer.new()
	center.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(center)
	var panel := PanelContainer.new()
	panel.theme = Ui.THEME
	panel.add_theme_stylebox_override("panel", UiStyle.shaded(UiStyle.box(Ui.BLUSH, 40, 6, Ui.MILK, 22.0), 0.34, 26, 10.0))
	center.add_child(panel)
	var pattern := Control.new()
	pattern.mouse_filter = Control.MOUSE_FILTER_IGNORE
	pattern.draw.connect(func() -> void: UiStyle.sprinkle(pattern, Color(Ui.PINK, 0.38)))
	panel.add_child(pattern)
	var page := Ui.column(10)
	page.custom_minimum_size = INNER
	panel.add_child(page)
	page.add_child(_build_head())
	var halves := Ui.row(18)
	halves.size_flags_vertical = Control.SIZE_EXPAND_FILL
	page.add_child(halves)
	halves.add_child(_build_left())
	halves.add_child(_build_side())


func _build_head() -> Control:
	var head := Ui.row(10)
	head.add_child(UiIcon.make(&"list", 36.0, Ui.ROSE))
	var title := Ui.label("MENU_MISSIONS", 28, Ui.ROSE.darkened(0.12), true)
	title.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	head.add_child(title)
	_counts = Ui.row(8)
	_counts.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	_counts.add_child(UiStyle.pill(&"check", Ui.ROSE, 17))
	_counts.add_child(UiStyle.pill(&"key", Ui.GOLD, 17))
	head.add_child(_counts)
	var gap := Control.new()
	gap.custom_minimum_size.x = 10.0
	head.add_child(gap)
	var shut := Button.new()
	shut.custom_minimum_size = Vector2(48, 44)
	shut.focus_mode = Control.FOCUS_NONE
	UiStyle.candy(shut, Ui.ROSE, Ui.MILK, 18, Vector2(8, 4))
	var cross := UiIcon.make(&"cross", 24.0, Ui.MILK)
	UiStyle.fill(shut, cross)
	cross.offset_bottom = -5.0
	shut.pressed.connect(func() -> void:
		Sfx.ui(&"menu_sec")
		close())
	head.add_child(shut)
	return head


func _build_left() -> Control:
	var left := Ui.column(9)
	left.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_tabs = Ui.row(6)
	left.add_child(_tabs)
	for key in TABS:
		var tab := UiStyle.tab(TABS[key][1], TABS[key][0], TABS[key][2], 86.0)
		tab.set_meta(&"key", key)
		tab.pressed.connect(_show_tab.bind(key))
		var count := Ui.label("", 13, Color(Ui.INK, 0.8))
		count.auto_translate_mode = Node.AUTO_TRANSLATE_MODE_DISABLED
		count.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		(tab.get_meta(&"inside") as Control).add_child(count)
		(tab.get_meta(&"inside") as Control).add_theme_constant_override("separation", -1)
		tab.set_meta(&"count", count)
		_tabs.add_child(tab)
	_shelf = PanelContainer.new()
	_shelf.size_flags_vertical = Control.SIZE_EXPAND_FILL
	left.add_child(_shelf)
	_scroll = UiStyle.scroll()
	_shelf.add_child(_scroll)
	var margin := MarginContainer.new()
	margin.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	for side: String in ["margin_left", "margin_top", "margin_right", "margin_bottom"]:
		margin.add_theme_constant_override(side, 8)
	_scroll.add_child(margin)
	_grid = GridContainer.new()
	_grid.columns = COLUMNS
	_grid.add_theme_constant_override("h_separation", GAP)
	_grid.add_theme_constant_override("v_separation", GAP)
	margin.add_child(_grid)
	return left


func _build_side() -> Control:
	_side = PanelContainer.new()
	_side.custom_minimum_size.x = DETAILS
	_details = Ui.column(7)
	_side.add_child(_details)
	return _side


# --- Açma ve kapama ---

## Oyuncunun görevini açar; görevi yoksa sıradaki seçilebilir olanı.
func open(on_gamepad := false) -> void:
	_on_gamepad = on_gamepad
	_build()
	_was_paused = get_tree().paused
	get_tree().paused = true
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	show()
	_picked = story.tracked.id if story.tracked else _suggested()
	_count()
	_show_tab(&"mini" if Story.is_mini(_picked) else Story.room_of(_picked))
	_focus_picked()


func close() -> void:
	if not visible:
		return
	hide()
	_studio.forget()
	get_tree().paused = _was_paused
	closed.emit()


func _suggested() -> StringName:
	for index in range(story.chapter, -1, -1):
		var all: Array = [Story.CHAPTERS[index].key] + Story.CHAPTERS[index].missions
		for id: StringName in all:
			if story.state_of(id) in [&"open", &"started"]:
				return id
	return Story.all_minis()[0]


## Resimler çekiliyor mu? (Görüntü testleri bekler.)
func is_drawing() -> bool:
	return _studio != null and _studio.is_drawing()


func shown_tab() -> StringName:
	return _tab


func picked() -> StringName:
	return _picked


func _input(event: InputEvent) -> void:
	if not visible:
		return
	if event is InputEventMouseButton or event is InputEventScreenTouch:
		_by_pointer = true
	elif event is InputEventKey or event is InputEventJoypadButton or event is InputEventJoypadMotion and absf(event.axis_value) > 0.5:
		_by_pointer = false
		var pad := not event is InputEventKey
		if pad != _on_gamepad:
			_on_gamepad = pad
			_fill_details()
	if Ui.is_back(event) or event.is_action_pressed("missions"):
		get_viewport().set_input_as_handled()
		close()
		return
	var step := Ui.tab_step(event)
	if step:
		get_viewport().set_input_as_handled()
		Sfx.ui(&"menu_sec")
		var keys := TABS.keys()
		_show_tab(keys[posmod(keys.find(_tab) + step, keys.size())])
		_focus_picked()


# --- Bölümler ve kartlar ---

static func missions_in(tab: StringName) -> Array[StringName]:
	var found: Array[StringName] = []
	if tab == &"mini":
		return Story.all_minis()
	for one: Dictionary in Story.CHAPTERS:
		# Kırmızı kapının sayfasında onu açan dört anahtar da durur.
		if one.room == tab:
			found.append_array(one.missions)
		if one.room == tab or tab == &"gizli":
			found.append(one.key)
	return found


func _count() -> void:
	var all := Story.all_missions() + Story.all_minis()
	_write(_counts.get_child(0), all)
	_write(_counts.get_child(1), all.filter(func(id: StringName) -> bool: return Story.is_key(id) and id != &"final"))
	for tab: Button in _tabs.get_children():
		var ids := missions_in(tab.get_meta(&"key"))
		(tab.get_meta(&"count") as Label).text = "%d/%d" % [ids.filter(Save.is_done).size(), ids.size()]


func _write(pill: Control, ids: Array) -> void:
	(pill.get_meta(&"words") as Label).text = "%d/%d" % [ids.filter(Save.is_done).size(), ids.size()]


func _show_tab(key: StringName) -> void:
	_tab = key
	var tint: Color = TABS[key][3]
	for tab: Button in _tabs.get_children():
		var own: StringName = tab.get_meta(&"key")
		UiStyle.paint_tab(tab, TABS[own][3], own == key)
	_shelf.add_theme_stylebox_override("panel", UiStyle.box(tint.lerp(Ui.MILK, 0.72), 26, 4, tint.lerp(Ui.MILK, 0.25), 6.0))
	_side.add_theme_stylebox_override("panel", UiStyle.box(Ui.MILK, 26, 4, tint.lerp(Ui.MILK, 0.25), 15.0))
	_studio.forget()
	Ui.clear(_grid)
	var ids := missions_in(key)
	if not _picked in ids:
		_picked = ids[0]
	for id in ids:
		_grid.add_child(_card(id))
	_scroll.scroll_vertical = 0
	_pick(_picked)
	_reveal_picked()


## Seçili kart aşağıda kalıyorsa ona kadar kaydırır; kartların yeri bir kare sonra bellidir.
func _reveal_picked() -> void:
	await get_tree().process_frame
	var card := _picked_card()
	if card and visible:
		_scroll.ensure_control_visible(card)


func _picked_card() -> Button:
	for card: Button in _grid.get_children():
		if card.get_meta(&"id") == _picked:
			return card
	return null


func _focus_picked() -> void:
	var card := _picked_card()
	if card:
		card.grab_focus()


func _card(id: StringName) -> Button:
	var state := story.state_of(id)
	var shut := state in [&"locked", &"waiting"]
	var tint: Color = TABS[_tab][3]
	var card := Button.new()
	card.custom_minimum_size = CARD
	card.set_meta(&"id", id)
	card.pressed.connect(_press.bind(id))
	card.focus_entered.connect(func() -> void:
		Sfx.ui(&"menu_gez", -8.0)
		_pick(id))
	card.gui_input.connect(func(event: InputEvent) -> void:
		if event is InputEventMouseButton and event.double_click and event.button_index == MOUSE_BUTTON_LEFT and _main:
			_main.pressed.emit())
	UiStyle.bounce(card)
	var inside := Ui.column(3)
	inside.mouse_filter = Control.MOUSE_FILTER_IGNORE
	inside.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT, Control.PRESET_MODE_MINSIZE, 7)
	card.add_child(inside)
	var picture := ClosetPhoto.new()
	picture.size_flags_vertical = Control.SIZE_EXPAND_FILL
	picture.tint = tint
	picture.faded = shut
	inside.add_child(picture)
	_studio.portray(id, picture)
	var words := Ui.label(Mission.title_of(id), 15, Color(Ui.INK, 0.62) if shut else Ui.INK, true)
	words.auto_translate_mode = Node.AUTO_TRANSLATE_MODE_DISABLED
	words.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	words.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
	inside.add_child(words)
	if Story.is_key(id):
		_corner(card, &"key", 6.0, Ui.GOLD)
	match state:
		&"locked", &"waiting":
			_corner(card, &"lock", CARD.x - 38.0, Ui.LILAC)
		&"done":
			_corner(card, &"check", CARD.x - 38.0, Ui.ROSE)
		&"now", &"started":
			var pill := UiStyle.pill(&"paw", Ui.ROSE if state == &"now" else Ui.LILAC, 14)
			var score := _score(id)
			(pill.get_meta(&"words") as Label).text = score if score else tr("MISSIONS_NOW_SHORT" if state == &"now" else "MISSIONS_STARTED_SHORT")
			UiStyle.pin_corner(picture, pill, 1.0, Vector2(2.0, -4.0))
	return card


func _corner(card: Button, kind: StringName, x: float, color: Color) -> void:
	var badge := UiIcon.make(kind, 32.0, color)
	badge.position = Vector2(x, 6.0)
	badge.size = Vector2(32.0, 32.0)
	card.add_child(badge)


func _score(id: StringName) -> String:
	for mission in story.active:
		if mission.id == id:
			return mission.score()
	return ""


## Karta basıldı. Tuşla basınca seçim sağdaki düğmeye geçer; bir kez daha basınca görev başlar.
func _press(id: StringName) -> void:
	_pick(id)
	if not _by_pointer and _main:
		_main.grab_focus()


func _pick(id: StringName) -> void:
	_picked = id
	for card: Button in _grid.get_children():
		_paint_card(card, card.get_meta(&"id") == id)
	_fill_details()


func _paint_card(card: Button, on: bool) -> void:
	var tint: Color = TABS[_tab][3]
	var now := story.state_of(card.get_meta(&"id")) == &"now"
	var edge := Ui.ROSE.lerp(Ui.PINK, 0.25) if on else Ui.GOLD if now else tint.lerp(Ui.MILK, 0.55)
	for state: String in ["normal", "hover", "pressed"]:
		var box := UiStyle.box(Color.WHITE if on or now or state == "hover" else Ui.MILK.lerp(tint, 0.10), 22, 4 if on or now else 2, edge)
		card.add_theme_stylebox_override(state, UiStyle.shaded(box, 0.10, 4, 3.0))
	card.add_theme_stylebox_override("focus", UiStyle.ring(24))


# --- Sağdaki sayfa ---

func _fill_details() -> void:
	var had_focus := _main != null and _main.has_focus()
	Ui.clear(_details)
	_main = null
	var id := _picked
	var state := story.state_of(id)
	var shut := state in [&"locked", &"waiting"]
	var wide := DETAILS - 30.0
	var picture := ClosetPhoto.new()
	picture.custom_minimum_size.y = PICTURE_TALL
	picture.radius = 20.0
	picture.tint = TABS[_tab][3]
	picture.faded = shut
	_details.add_child(picture)
	_studio.portray(id, picture, true)
	_say_state(picture, id, state)
	var title := Ui.label(Mission.title_of(id), 25, Ui.ROSE.darkened(0.12), true)
	title.auto_translate_mode = Node.AUTO_TRANSLATE_MODE_DISABLED
	title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	title.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
	_details.add_child(title)
	var task := Ui.label(Mission.task_of(id), 18)
	task.auto_translate_mode = Node.AUTO_TRANSLATE_MODE_DISABLED
	task.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	task.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	task.custom_minimum_size.x = wide
	task.add_theme_constant_override("line_spacing", -2)
	_details.add_child(task)
	if shut:
		_details.add_child(_reason(id, state, wide))
	else:
		var head := Ui.label("HOW_TITLE", 17, Ui.ROSE.lerp(Ui.INK, 0.35), true)
		_details.add_child(head)
		_details.add_child(HowTo.make(id, _on_gamepad, wide, 16))
	var gap := Control.new()
	gap.size_flags_vertical = Control.SIZE_EXPAND_FILL
	_details.add_child(gap)
	_add_buttons(id, state)
	if had_focus and _main:
		_main.grab_focus()


## Resmin üstünde görevin durumu: "Şu anki görevin", "Yaptın!", "Rekorun: 23 saniyede".
func _say_state(picture: ClosetPhoto, id: StringName, state: StringName) -> void:
	var text := ""
	var icon := &"paw"
	var color := Ui.ROSE
	match state:
		&"now":
			text = tr("MISSIONS_NOW")
			if _score(id):
				text += "  " + _score(id)
		&"started":
			text = tr("MISSIONS_STARTED").format({score = _score(id)})
			color = Ui.LILAC
		&"open":
			text = tr("MISSIONS_KEY" if Story.is_key(id) else "MISSIONS_OPEN")
			icon = &"key" if Story.is_key(id) else &"heart"
			color = Ui.GOLD if Story.is_key(id) else Ui.PINK
		&"done":
			text = tr("MISSIONS_RECORD").format({what = Story.record_text(id, Save.records[String(id)])}) if Save.records.has(String(id)) else tr("MISSIONS_DONE")
			icon = &"trophy" if Save.records.has(String(id)) else &"check"
			color = Ui.GOLD if Save.records.has(String(id)) else Ui.ROSE
		_:
			text = tr("MISSIONS_LOCKED_NOW")
			icon = &"lock"
			color = Ui.LILAC
	var pill := UiStyle.pill(icon, color, 15)
	(pill.get_meta(&"words") as Label).text = text
	UiStyle.pin_corner(picture, pill, 0.0, Vector2(-5.0, -7.0))


## Kapalı görevin ne zaman açılacağı.
func _reason(id: StringName, state: StringName, wide: float) -> Control:
	var text := tr("MISSIONS_KEY_LEFT").format({n = story.missions_to_key()}) if state == &"waiting" else tr("MISSIONS_FINAL_LOCKED" if id == &"final" else "MISSIONS_LOCKED")
	var box := PanelContainer.new()
	box.add_theme_stylebox_override("panel", UiStyle.box(Ui.LILAC.lerp(Ui.MILK, 0.72), 18, 2, Ui.LILAC.lerp(Ui.MILK, 0.35), 12.0))
	var row := Ui.row(10)
	box.add_child(row)
	row.add_child(UiIcon.make(&"key" if state == &"waiting" else &"lock", 34.0, Ui.GOLD if state == &"waiting" else Ui.LILAC))
	var words := Ui.label(text, 17)
	words.auto_translate_mode = Node.AUTO_TRANSLATE_MODE_DISABLED
	words.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	words.custom_minimum_size.x = wide - 72.0
	words.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	row.add_child(words)
	return box


func _add_buttons(id: StringName, state: StringName) -> void:
	if not story.can_choose(id):
		if state == &"done":
			var done := Ui.label("MISSIONS_KEY_DONE" if id != &"final" else "MISSIONS_DONE", 17, Ui.INK, true)
			done.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
			_details.add_child(done)
		return
	var row := Ui.row(8)
	_details.add_child(row)
	var way := _leave_with.bind(way_requested, id)
	if state == &"now":
		_main = _button(row, "MISSIONS_WAY", &"pin", way, Ui.ROSE)
		_button(row, "MISSIONS_ON", &"play", close, Ui.LILAC.darkened(0.08))
		return
	var words := "MISSIONS_RESUME" if state == &"started" else "MISSIONS_PLAY" if Story.is_mini(id) else "MISSIONS_AGAIN" if state == &"done" else "MISSIONS_START"
	_main = _button(row, words, &"play", _leave_with.bind(chosen, id), Ui.ROSE)
	_button(row, "MISSIONS_WAY", &"pin", way, Ui.LILAC.darkened(0.08))


func _button(row: Control, words: String, icon: StringName, what: Callable, color: Color) -> Button:
	var made := UiStyle.button(words, icon, what, color, 10.0, 17)
	made.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	made.custom_minimum_size.y = 54.0
	row.add_child(made)
	return made


## Önce ekran kapanır, sonra seçim bildirilir; görev kutusu oyuncunun gözünün önünde iner.
func _leave_with(what: Signal, id: StringName) -> void:
	close()
	what.emit(id)
