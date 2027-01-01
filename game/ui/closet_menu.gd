class_name ClosetMenu
extends CanvasLayer
## Kedinin kıyafet dolabı: solda minderinde kedinin kendisi ve takım yerleri, sağda bölümler ve parçaların kartları.
## Üstteki düğmeyle Fındık'ın dolabına (FindikCloset) geçilir.
##
## Aynı ekran açılışta ad koymak için de kullanılır; o zaman yalnızca ad ve baştan açık tüyler görünür. Fareyle,
## klavyeyle (oklar, Q/E ya da Page Up/Down bölüm değiştirir) ve gamepad'le (LB/RB bölüm değiştirir) gezilir.

## Oyuncu bir şey değiştirdi; kedi hemen giyer.
signal look_changed(look: CatLook)
signal closed
## Fındık'ın dolabına geçiliyor.
signal findik_requested
## Açılışta ad ve tüy seçildi.
signal chosen

const TABS: Dictionary[StringName, String] = {
	&"coat": "CLOSET_COAT", &"eyes": "CLOSET_EYES", &"hat": "CLOSET_HAT", &"neck": "CLOSET_NECK", &"clothes": "CLOSET_CLOTHES", &"glasses": "CLOSET_GLASSES",
	&"back": "CLOSET_BACK", &"tail": "CLOSET_TAIL", &"paws": "CLOSET_PAWS",
}
const COLUMNS := 5
const CARD := Vector2(142, 131)
## Parçası az olan bölümde kartlar büyür.
const FEW := 8
const FEW_COLUMNS := 4
const FEW_CARD := Vector2(179, 201)
const STAGE := Vector2(372, 414)
const STAGE_NAMING := Vector2(372, 540)
const PLACE := Vector2(118, 82)
const NAME_LENGTH := 14
## Önizlemenin üstünde çıkan kısa haberin ekranda kaldığı süre (saniye).
const TOAST_SECONDS := 2.6

var look := CatLook.new()

var _naming := false
var _tab: StringName = &"coat"
var _card_size := CARD
var _halves: HBoxContainer
var _studio: ClosetStudio
var _title: Label
var _doors: HBoxContainer
var _counters: HBoxContainer
var _tabs: HBoxContainer
var _shelf: PanelContainer
## Parçası az olan bölümde boş kalan yerin deseni.
var _shelf_pattern: Control
var _scroll: ScrollContainer
var _grid: GridContainer
var _name: LineEdit
var _suggestions: GridContainer
var _done: Button
var _shuffle: Button
var _stage_box: Control
var _backdrop: Control
var _stage: TextureRect
var _sparkles: UiSparkles
var _worn: PanelContainer
var _toast: PanelContainer
var _toast_fade: Tween
var _outfits: VBoxContainer
var _places: Array[Button] = []
var _dragging := false
var _was_paused := false


func _ready() -> void:
	layer = 9
	process_mode = Node.PROCESS_MODE_ALWAYS
	hide()


# --- Kurulum ---

## Ekran ilk açılışta kurulur; oyun başlarken iki ayrı kedi daha yüklenmesin.
func _build() -> void:
	if _halves:
		return
	_studio = ClosetStudio.new()
	add_child(_studio)
	_halves = ClosetParts.board(self)
	_halves.add_child(_build_left())
	_halves.add_child(_build_right())


func _build_left() -> Control:
	var left := Ui.column(10)
	left.add_child(_build_stage())
	var name_row := Ui.row(8)
	left.add_child(name_row)
	name_row.add_child(UiIcon.make(&"paw", 32.0, UiStyle.TINTS[&"paws"]))
	_name = LineEdit.new()
	_name.max_length = NAME_LENGTH
	_name.alignment = HORIZONTAL_ALIGNMENT_CENTER
	_name.placeholder_text = "OPEN_NAME_HINT"
	_name.context_menu_enabled = false
	_name.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_name.add_theme_font_override("font", Ui.TITLE_FONT)
	_name.add_theme_font_size_override("font_size", 23)
	_name.add_theme_color_override("font_color", Ui.INK)
	_name.add_theme_color_override("font_placeholder_color", Color(Ui.INK, 0.45))
	_name.add_theme_color_override("caret_color", Ui.ROSE)
	_name.add_theme_stylebox_override("normal", UiStyle.box(Ui.MILK, 20, 3, Ui.PINK, 6.0))
	_name.add_theme_stylebox_override("focus", UiStyle.box(Color.WHITE, 20, 3, Ui.GOLD, 6.0))
	_name.text_changed.connect(func(_text: String) -> void: Sfx.ui(&"menu_gez", -10.0))
	_name.text_submitted.connect(func(_text: String) -> void: _finish())
	name_row.add_child(_name)
	name_row.add_child(UiIcon.make(&"heart", 26.0, Ui.ROSE))
	left.add_child(_build_outfits())
	return left


func _build_stage() -> Control:
	_stage_box = Control.new()
	_stage_box.custom_minimum_size = STAGE
	_backdrop = Control.new()
	_backdrop.draw.connect(func() -> void: ClosetParts.paint_sky(_backdrop, UiStyle.TINTS[_tab]))
	_stage = TextureRect.new()
	_stage.texture = _studio.stage_texture()
	_stage.gui_input.connect(_on_stage_input)
	_sparkles = UiSparkles.new()
	ClosetParts.window(_stage_box, _backdrop, _stage, _sparkles)
	_worn = UiStyle.pill(&"heart", Ui.ROSE, 16)
	UiStyle.pin(_stage_box, _worn, 1.0, -14.0)
	_toast = UiStyle.pill(&"star", Ui.GOLD, 15)
	(_toast.get_meta(&"words") as Label).autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	(_toast.get_meta(&"words") as Label).horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	UiStyle.pin(_stage_box, _toast, 0.0, 14.0)
	_toast.modulate.a = 0.0
	return _stage_box


func _build_outfits() -> Control:
	_outfits = Ui.column(5)
	var head := Ui.row(6)
	head.alignment = BoxContainer.ALIGNMENT_CENTER
	head.add_child(UiIcon.make(&"hanger", 24.0, Ui.LILAC))
	head.add_child(Ui.label("CLOSET_OUTFITS", 17, Ui.INK, true))
	_outfits.add_child(head)
	var row := Ui.row(9)
	_outfits.add_child(row)
	for i in Save.OUTFITS:
		var column := Ui.column(4)
		row.add_child(column)
		var place := Button.new()
		place.custom_minimum_size = PLACE
		place.clip_contents = true
		place.pressed.connect(_press_place.bind(i))
		place.focus_entered.connect(func() -> void: Sfx.ui(&"menu_gez", -8.0))
		UiStyle.bounce(place)
		column.add_child(place)
		_places.append(place)
		var keep := Ui.button("CLOSET_KEEP", _keep_place.bind(i), PLACE.x, 13)
		UiStyle.candy(keep, Ui.LILAC, Ui.INK, 12, Vector2(6.0, 1.0))
		column.add_child(keep)
	return _outfits


func _build_right() -> Control:
	var right := Ui.column(9)
	right.custom_minimum_size = ClosetParts.RIGHT
	_title = Ui.label("", 27, Ui.ROSE.darkened(0.12), true)
	_doors = ClosetParts.doors(false, _visit_findik)
	_counters = Ui.row(8)
	_counters.add_child(UiStyle.pill(&"button", Ui.GOLD, 16))
	_counters.add_child(UiStyle.pill(&"star", Ui.MINT, 16))
	right.add_child(ClosetParts.head(_title, _doors, _counters))
	_tabs = Ui.row(6)
	right.add_child(_tabs)
	for slot in TABS:
		_tabs.add_child(_build_tab(slot))
	_suggestions = GridContainer.new()
	_suggestions.columns = 4
	_suggestions.add_theme_constant_override("h_separation", ClosetParts.GAP)
	_suggestions.add_theme_constant_override("v_separation", 7)
	right.add_child(_suggestions)
	_shelf = PanelContainer.new()
	_shelf.size_flags_vertical = Control.SIZE_EXPAND_FILL
	right.add_child(_shelf)
	_scroll = UiStyle.scroll()
	_shelf_pattern = Control.new()
	_shelf_pattern.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_shelf_pattern.clip_contents = true
	_shelf_pattern.draw.connect(func() -> void: UiStyle.sprinkle(_shelf_pattern, Color(1.0, 1.0, 1.0, 0.50), 92.0, 15.0))
	_shelf.add_child(_shelf_pattern)
	_shelf.add_child(_scroll)
	var margin := MarginContainer.new()
	margin.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	for side: String in ["margin_left", "margin_top", "margin_right", "margin_bottom"]:
		margin.add_theme_constant_override(side, 8)
	_scroll.add_child(margin)
	_grid = GridContainer.new()
	_grid.columns = COLUMNS
	_grid.add_theme_constant_override("h_separation", ClosetParts.GAP)
	_grid.add_theme_constant_override("v_separation", ClosetParts.GAP)
	margin.add_child(_grid)
	_shuffle = UiStyle.button("CLOSET_RANDOM", &"dice", dress_randomly, Ui.LILAC.darkened(0.10), 210.0)
	_done = UiStyle.button("MENU_OK", &"check", _finish, Ui.ROSE, 210.0)
	right.add_child(ClosetParts.foot(_shuffle, _done))
	return right


func _build_tab(slot: StringName) -> Button:
	var tab := UiStyle.tab(slot, TABS[slot], UiStyle.TINTS[slot])
	tab.set_meta(&"slot", slot)
	tab.pressed.connect(_show_tab.bind(slot))
	return tab


# --- Önizleme ---

func _on_stage_input(event: InputEvent) -> void:
	if event is InputEventMouseButton and event.button_index == MOUSE_BUTTON_LEFT:
		_dragging = event.pressed
	elif event is InputEventMouseMotion and _dragging:
		_studio.spin += event.relative.x * 0.011
		_studio.touch()


func _process(delta: float) -> void:
	if not visible or _halves == null:
		return
	var stick := Input.get_axis("look_left", "look_right")
	if absf(stick) > 0.2:
		_studio.spin += stick * 2.6 * delta
		_studio.touch()
	_studio.mouse = (_stage.get_local_mouse_position() / _stage.size - Vector2(0.5, 0.5)).clampf(-0.8, 0.8)


## Kart ve takım resimleri çekiliyor mu?
func is_drawing() -> bool:
	return _studio != null and _studio.is_drawing()


# --- Açma ve kapama ---

## Dolabı açar; oyun durur.
func open(tab := &"coat") -> void:
	_naming = false
	_prepare("CLOSET_TITLE")
	_show_tab(tab, true)
	for i in _places.size():
		_paint_place(i)
	_was_paused = get_tree().paused
	get_tree().paused = true
	_done.grab_focus()


## Açılış: kedinin adı ve başlangıç tüyü.
func open_for_naming() -> void:
	_naming = true
	_prepare("OPEN_NAME")
	Ui.clear(_suggestions)
	var names: Array = Array(tr("CAT_NAMES").split("|"))
	names.shuffle()
	for one: String in names.slice(0, 8):
		var button := Ui.button(one, _suggest.bind(one), 10.0, 18)
		UiStyle.candy(button, Ui.LILAC.lerp(Ui.MILK, 0.25), Ui.INK, 16, Vector2(8.0, 3.0))
		button.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		button.auto_translate_mode = Node.AUTO_TRANSLATE_MODE_DISABLED
		_suggestions.add_child(button)
	_name.placeholder_text = names[8]
	_show_tab(&"coat", true)
	_name.grab_focus()


func _prepare(title: String) -> void:
	_build()
	_title.text = title
	for part: Control in [_tabs, _doors, _counters, _outfits, _shuffle]:
		part.visible = not _naming
	_suggestions.visible = _naming
	for i in 2:
		var words: Label = _counters.get_child(i).get_meta(&"words")
		words.text = Closet.counted(&"CLOSET_PRICE" if i == 0 else &"CLOSET_MISSIONS", Closet.progress()[i])
	look.from_dict(Save.look)
	_name.text = Save.cat_name
	_name.placeholder_text = "OPEN_NAME_HINT"
	_stage_box.custom_minimum_size = STAGE_NAMING if _naming else STAGE
	# Retina ekranda önizleme bulanık olmasın.
	var sharp := clampf(get_window().size.y / get_viewport().get_visible_rect().size.y, 1.0, 2.0)
	_studio.start(Vector2i(_stage_box.custom_minimum_size * sharp))
	_studio.dress(look)
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	show()


func _finish() -> void:
	if not visible:
		return
	_leave()
	if _naming:
		chosen.emit()
	else:
		closed.emit()


func _visit_findik() -> void:
	_leave()
	findik_requested.emit()


## Yazılan ad ve seçilen parçalar kaydedilir.
func _leave() -> void:
	var typed := _name.text.strip_edges()
	if typed == "" and _naming:
		typed = _name.placeholder_text
	if typed:
		Save.cat_name = typed
	Save.look = look.to_dict()
	Save.store()
	look_changed.emit(look)
	hide()
	_studio.stop()
	if not _naming:
		get_tree().paused = _was_paused


func _suggest(one: String) -> void:
	_name.text = one
	_done.grab_focus()


func _input(event: InputEvent) -> void:
	if not visible:
		return
	if Ui.is_back(event):
		get_viewport().set_input_as_handled()
		if not _naming:
			_finish()
		return
	var step := Ui.tab_step(event, not _name.has_focus())
	if step and not _naming:
		get_viewport().set_input_as_handled()
		Sfx.ui(&"menu_sec")
		var slots := TABS.keys()
		_show_tab(slots[posmod(slots.find(_tab) + step, slots.size())])
		_focus_picked()
	elif event is InputEventJoypadButton and event.is_action_pressed(&"ui_accept") and _name.has_focus():
		# Gamepad'le yazı yazılmaz; ad olduğu gibi kalır.
		get_viewport().set_input_as_handled()
		_done.grab_focus()
	elif event.is_action_pressed(&"ui_up", true) and get_viewport().gui_get_focus_owner() in [_done, _shuffle]:
		get_viewport().set_input_as_handled()
		_focus_lowest_card(get_viewport().gui_get_focus_owner())


# --- Kartlar ---

func shown_tab() -> StringName:
	return _tab


func _show_tab(slot: StringName, at_once := false) -> void:
	_tab = slot
	var tint: Color = UiStyle.TINTS[slot]
	for tab: Button in _tabs.get_children():
		var own: StringName = tab.get_meta(&"slot")
		UiStyle.paint_tab(tab, UiStyle.TINTS[own], own == slot)
	_shelf.add_theme_stylebox_override("panel", UiStyle.box(tint.lerp(Ui.MILK, 0.72), 26, 4, tint.lerp(Ui.MILK, 0.25), 6.0))
	_studio.forget_cards()
	Ui.clear(_grid)
	var shown := CatLook.options(slot).filter(func(id: StringName) -> bool: return not _naming or CatLook.is_open(slot, id, Vector2i.ZERO))
	_card_size = FEW_CARD if shown.size() <= FEW else CARD
	_grid.columns = FEW_COLUMNS if shown.size() <= FEW else COLUMNS
	_shelf_pattern.visible = shown.size() <= FEW
	for id: StringName in shown:
		_grid.add_child(_card(slot, id))
	_scroll.scroll_vertical = 0
	_backdrop.queue_redraw()
	_studio.show_part(slot, at_once)
	_mark_picked()
	_reveal_picked()


## Giyilen parçanın kartı aşağıda kalıyorsa ona kadar kaydırır; kartların yeri bir kare sonra bellidir.
func _reveal_picked() -> void:
	await get_tree().process_frame
	var card := _picked_card()
	if card and visible:
		_scroll.ensure_control_visible(card)


func _picked_card() -> Button:
	for card: Button in _grid.get_children():
		if card.get_meta(&"id") == look.picked(_tab):
			return card
	return null


func _card(slot: StringName, id: StringName) -> Button:
	var big := _card_size == FEW_CARD
	var card := ClosetParts.card(_card_size, UiStyle.TINTS[slot], CatLook.title_key(slot, id), 15 if big else 13, _choose.bind(slot, id))
	card.set_meta(&"id", id)
	var picture: ClosetPhoto = card.get_meta(&"photo")
	if id == CatLook.NONE:
		var middle := CenterContainer.new()
		middle.mouse_filter = Control.MOUSE_FILTER_IGNORE
		middle.add_child(UiIcon.make(&"none", 74.0 if big else 54.0, UiStyle.TINTS[slot]))
		UiStyle.fill(picture, middle)
	else:
		card.set_meta(&"picture", picture)
		_studio.portray(slot, id, look, picture, big)
	if not Closet.is_unlocked(slot, id):
		var needs_missions := CatLook.after(slot, id) > Save.done.size()
		ClosetParts.lock(card, &"star" if needs_missions else &"button", Ui.MINT if needs_missions else Ui.GOLD, Closet.condition(slot, id), big)
	return card


func _mark_picked() -> void:
	for card: Button in _grid.get_children():
		ClosetParts.mark(card, UiStyle.TINTS[_tab], card.get_meta(&"id") == look.picked(_tab))
	_worn.visible = look.picked(_tab) != CatLook.NONE and not _naming
	(_worn.get_meta(&"words") as Label).text = tr(CatLook.title_key(_tab, look.picked(_tab)))


## Klavye ve gamepad için seçimi bu bölümde giyilen parçaya taşır.
func _focus_picked() -> void:
	var card := _picked_card()
	if card:
		card.grab_focus()


## Alttaki düğmelerden yukarı çıkınca görünen en alt sıraya gelinir, kaydırılınca çıkacak sıralara atlanmaz.
func _focus_lowest_card(from: Control) -> void:
	var window := _scroll.get_global_rect().grow(1.0)
	var best: Control = null
	var least := INF
	for card: Control in _grid.get_children():
		var at := card.get_global_rect()
		if not window.encloses(at):
			continue
		var far := (window.end.y - at.end.y) * 100.0 + absf(at.get_center().x - from.get_global_rect().get_center().x)
		if far < least:
			least = far
			best = card
	if best:
		best.grab_focus()


func _choose(slot: StringName, id: StringName) -> void:
	if not Closet.is_unlocked(slot, id):
		Sfx.ui(&"tikirda", -6.0)
		_say(tr("CLOSET_LOCKED").format({what = Closet.condition(slot, id)}), &"lock")
		return
	Sfx.ui(&"giy", -4.0)
	# Giyili parçaya yeniden basınca çıkar.
	var wanted := CatLook.NONE if id == look.picked(slot) and CatLook.NONE in CatLook.options(slot) else id
	var gone := look.pick(slot, wanted)
	if gone:
		_say(tr("CLOSET_SWAPPED").format({what = ", ".join(gone.map(func(one: Dictionary) -> String: return Closet.title(one.slot, one.id)))}), &"hanger")
	_dress()
	_studio.cheer()
	_sparkles.burst(Vector2(0.5, 0.45), 9)


## Açık parçalardan rastgele bir kılık.
func dress_randomly() -> void:
	Closet.shuffle(look)
	Sfx.ui(&"giy", -4.0)
	_dress()
	_studio.cheer(true)
	_sparkles.burst(Vector2(0.5, 0.5), 26, 1.35)


func _dress() -> void:
	_studio.dress(look)
	_mark_picked()
	# Tüy ya da göz değiştiyse kartlardaki kedi de değişir.
	_studio.forget_cards()
	for card: Button in _grid.get_children():
		if card.has_meta(&"picture"):
			_studio.portray(_tab, card.get_meta(&"id"), look, card.get_meta(&"picture"), _card_size == FEW_CARD)
	look_changed.emit(look)


## Önizlemenin üstünde kısa bir haber.
func _say(text: String, icon := &"star") -> void:
	(_toast.get_meta(&"icon") as UiIcon).kind = icon
	var words: Label = _toast.get_meta(&"words")
	words.text = text
	words.custom_minimum_size.x = minf(words.get_theme_font(&"font").get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, words.get_theme_font_size(&"font_size")).x + 2.0, STAGE.x - 110.0)
	if _toast_fade:
		_toast_fade.kill()
	_toast_fade = create_tween()
	_toast_fade.tween_property(_toast, "modulate:a", 1.0, 0.15)
	_toast_fade.tween_interval(TOAST_SECONDS)
	_toast_fade.tween_property(_toast, "modulate:a", 0.0, 0.4)


# --- Takımlar ---

func _press_place(index: int) -> void:
	if not Closet.has_outfit(index):
		_keep_place(index)
		return
	Closet.wear_outfit(index, look)
	Sfx.ui(&"giy", -4.0)
	_dress()
	_studio.cheer(true)
	_sparkles.burst(Vector2(0.5, 0.5), 26, 1.35)


func _keep_place(index: int) -> void:
	Closet.keep_outfit(index, look)
	_paint_place(index)
	_say(tr("CLOSET_KEPT").format({n = index + 1}))


func _paint_place(index: int) -> void:
	var place := _places[index]
	var full := Closet.has_outfit(index)
	Ui.clear(place)
	for state: String in ["normal", "hover", "pressed"]:
		var tint := Ui.LILAC.lerp(Ui.MILK, (0.45 if full else 0.75) - (0.2 if state == "hover" else 0.0))
		place.add_theme_stylebox_override(state, UiStyle.box(tint, 18, 3, Ui.LILAC.lerp(Ui.MILK, 0.0 if full else 0.4)))
	place.add_theme_stylebox_override("focus", UiStyle.ring(20))
	if full:
		var picture := ClosetPhoto.new()
		picture.tint = Ui.LILAC
		UiStyle.fill(place, picture)
		picture.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT, Control.PRESET_MODE_MINSIZE, 5)
		var kept := CatLook.new()
		Closet.wear_outfit(index, kept)
		_studio.portray_outfit(kept, picture)
	else:
		var inside := Ui.column(0)
		inside.alignment = BoxContainer.ALIGNMENT_CENTER
		inside.mouse_filter = Control.MOUSE_FILTER_IGNORE
		UiStyle.fill(place, inside)
		inside.add_child(UiIcon.make(&"plus", 30.0, Ui.LILAC))
		var words := Ui.label("CLOSET_EMPTY", 13, Color(Ui.INK, 0.75))
		words.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		inside.add_child(words)
