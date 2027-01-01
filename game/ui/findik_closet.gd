class_name FindikCloset
extends CanvasLayer
## Fındık'ın dolabı: solda makarasının üstünde kendisi, balonda söyledikleri, altında tüyünün renkleri; sağda kıyafetleri.
##
## Kedinin dolabıyla aynı panodadır, üstteki iki düğmeyle birinden öbürüne geçilir. Kıyafetlerin yarısı baştan açıktır,
## ötekiler görev bitirdikçe açılır (FindikLook). Ekran kapanınca evdeki bütün Fındık'lar giyinir. Fareyle, dokunarak,
## klavyeyle (Q/E tüyünün rengini değiştirir) ve gamepad'le (LB/RB) gezilir.

signal closed
## Kedinin dolabına geçiliyor.
signal cat_requested

const COLUMNS := 4
const CARD := Vector2(181, 154)
const STAGE := Vector2(372, 460)
const COAT_COLUMNS := 4
const COAT := Vector2(87, 58)
## Balonun yazısının en geniş hâli ve balonun altının önizlemedeki yeri; söz uzadıkça balon yukarı büyür.
const BUBBLE_WIDE := 292.0
const BUBBLE_FOOT := 84.0
## Önizlemenin kamerası: yeri, baktığı yer, görüş açısı (derece).
const SHOT: Array = [Vector3(0.0, 0.150, -0.66), Vector3(0.0, 0.0655, 0.0), 21.0]
## Yeni kıyafetini giyince duruşunu bu kadar korur (saniye).
const PROUD := 1.5
const COAT_LINES := 3

var outfit := FindikLook.first_outfit()
var coat := FindikLook.first_coat()

var _halves: HBoxContainer
var _stage: FindikStage
var _photos: FindikPhotos
var _sky: Control
var _view: TextureRect
var _sparkles: UiSparkles
var _bubble: PanelContainer
var _line: SpokenLine
var _counter: PanelContainer
var _shelf: PanelContainer
var _grid: GridContainer
var _coats: GridContainer
var _shuffle: Button
var _done: Button
## Oyuncunun makarayı çevirdiği açı, makaranın yavaşça dönen yönü ve sevinince attığı tur (radyan).
var _spin := 0.0
var _facing := 0.0
var _whirl := 0.0
var _idle := 0.0
var _dragging := false
var _coats_tried := 0
var _was_paused := false


func _ready() -> void:
	layer = 9
	process_mode = Node.PROCESS_MODE_ALWAYS
	hide()


# --- Kurulum ---

## Ekran ilk açılışta kurulur.
func _build() -> void:
	if _halves:
		return
	_stage = FindikStage.new(Vector2i(STAGE))
	_stage.findik.follows_save = false
	# Gövdesi makarada durur, yalnız başıyla bakar.
	_stage.findik.head_only = true
	add_child(_stage)
	_stage.aim(SHOT[0], SHOT[1], SHOT[2])
	var around: Node3D = (load(FindikLook.MODEL % "sahne") as PackedScene).instantiate()
	_stage.table.get_parent().add_child(around)
	around.rotation.y = PI
	around.get_node(^"makara").reparent(_stage.table)
	_photos = FindikPhotos.new()
	add_child(_photos)
	_halves = ClosetParts.board(self)
	_halves.add_child(_build_left())
	_halves.add_child(_build_right())


func _build_left() -> Control:
	var left := Ui.column(8)
	var box := Control.new()
	box.custom_minimum_size = STAGE
	left.add_child(box)
	_sky = Control.new()
	_sky.draw.connect(func() -> void: ClosetParts.paint_sky(_sky, FindikLook.OUTFITS[outfit][1]))
	_view = TextureRect.new()
	_view.texture = _stage.texture()
	_view.gui_input.connect(_on_stage_input)
	_sparkles = UiSparkles.new()
	ClosetParts.window(box, _sky, _view, _sparkles)
	_bubble = _build_bubble()
	UiStyle.pin(box, _bubble, 0.0, BUBBLE_FOOT)
	_bubble.grow_vertical = Control.GROW_DIRECTION_BEGIN
	var head := Ui.row(7)
	head.alignment = BoxContainer.ALIGNMENT_CENTER
	head.add_child(UiIcon.make(&"findik", 27.0, FindikMenu.TINT))
	head.add_child(Ui.label("FINDIK_CLOSET_COAT", 17, Ui.INK, true))
	left.add_child(head)
	_coats = GridContainer.new()
	_coats.columns = COAT_COLUMNS
	_coats.add_theme_constant_override("h_separation", 8)
	_coats.add_theme_constant_override("v_separation", 6)
	left.add_child(_coats)
	for id in FindikLook.COATS:
		_coats.add_child(_coat_button(id))
	return left


## Fındık'ın sözü; kuyruğu aşağıya, ona uzanır.
func _build_bubble() -> PanelContainer:
	var made := PanelContainer.new()
	var shape := UiStyle.shaded(UiStyle.box(Ui.MILK, 22, 3, Ui.PINK), 0.14, 8, 4.0)
	shape.content_margin_left = 18.0
	shape.content_margin_right = 18.0
	shape.content_margin_top = 8.0
	shape.content_margin_bottom = 9.0
	made.add_theme_stylebox_override("panel", shape)
	made.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var tail := Control.new()
	tail.mouse_filter = Control.MOUSE_FILTER_IGNORE
	tail.draw.connect(func() -> void:
		var foot := Vector2(tail.size.x * 0.5, tail.size.y + 9.0)
		for layer: Array in [[0.0, Ui.PINK], [-4.5, Ui.MILK]]:
			tail.draw_colored_polygon(UiIcon.soft([foot + Vector2(-15.0 - layer[0], layer[0] - 1.0), foot + Vector2(15.0 + layer[0], layer[0] - 1.0), foot + Vector2(3.0, 15.0 + layer[0])], 4.0), layer[1]))
	made.add_child(tail)
	_line = SpokenLine.new()
	_line.speaker = _stage.findik
	_line.add_theme_font_size_override("font_size", 18)
	_line.add_theme_constant_override("line_spacing", -2)
	_line.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	made.add_child(_line)
	return made


## Balon söze göre daralıp genişler.
func _say(words: String) -> void:
	_line.say(words)
	_line.custom_minimum_size.x = _line.snug(BUBBLE_WIDE)


func _coat_button(id: StringName) -> Button:
	var made := Button.new()
	made.custom_minimum_size = COAT
	made.set_meta(&"id", id)
	made.pressed.connect(_dye.bind(id))
	made.focus_entered.connect(func() -> void: Sfx.ui(&"menu_gez", -8.0))
	UiStyle.bounce(made)
	var inside := Ui.column(1)
	inside.alignment = BoxContainer.ALIGNMENT_CENTER
	inside.mouse_filter = Control.MOUSE_FILTER_IGNORE
	UiStyle.fill(made, inside)
	var puff := Control.new()
	puff.custom_minimum_size = Vector2(28, 28)
	puff.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	puff.mouse_filter = Control.MOUSE_FILTER_IGNORE
	puff.draw.connect(_draw_puff.bind(puff, FindikLook.COATS[id][1]))
	inside.add_child(puff)
	var words := Ui.label(FindikLook.COATS[id][0], 13, Ui.INK)
	words.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	inside.add_child(words)
	return made


## Rengin tüyden ponponu
func _draw_puff(canvas: Control, color: Color) -> void:
	var middle := canvas.size / 2.0
	var big := canvas.size.x / 2.0
	for layer: Array in [[0.30, color.lerp(Ui.INK, 0.55)], [0.20, color]]:
		for i in 11:
			canvas.draw_circle(middle + Vector2.from_angle(TAU * i / 11) * big * 0.68, big * layer[0], layer[1], true, -1.0, true)
		canvas.draw_circle(middle, big * 0.74, layer[1], true, -1.0, true)
	canvas.draw_circle(middle + Vector2(-0.24, -0.28) * big, big * 0.24, Color(1.0, 1.0, 1.0, 0.45), true, -1.0, true)


func _build_right() -> Control:
	var right := Ui.column(9)
	right.custom_minimum_size = ClosetParts.RIGHT
	_counter = UiStyle.pill(&"star", Ui.MINT, 16)
	right.add_child(ClosetParts.head(Ui.label("FINDIK_CLOSET_TITLE", 27, Ui.ROSE.darkened(0.12), true), ClosetParts.doors(true, _visit_cat), _counter))
	_shelf = PanelContainer.new()
	_shelf.size_flags_vertical = Control.SIZE_EXPAND_FILL
	right.add_child(_shelf)
	var middle := CenterContainer.new()
	_shelf.add_child(middle)
	_grid = GridContainer.new()
	_grid.columns = COLUMNS
	_grid.add_theme_constant_override("h_separation", ClosetParts.GAP)
	_grid.add_theme_constant_override("v_separation", ClosetParts.GAP)
	middle.add_child(_grid)
	_shuffle = UiStyle.button("CLOSET_RANDOM", &"dice", dress_randomly, Ui.LILAC.darkened(0.10), 210.0)
	_done = UiStyle.button("MENU_OK", &"check", _finish, Ui.ROSE, 210.0)
	right.add_child(ClosetParts.foot(_shuffle, _done))
	return right


# --- Açma ve kapama ---

func open() -> void:
	_build()
	outfit = Save.findik_outfit
	coat = Save.findik_coat
	(_counter.get_meta(&"words") as Label).text = Closet.counted(&"CLOSET_MISSIONS", Save.done.size())
	# Kaç görevin bittiğine göre yeni açılanlar olabilir.
	Ui.clear(_grid)
	for id in FindikLook.OUTFITS:
		_grid.add_child(_card(id))
	_guide_arrows()
	_was_paused = get_tree().paused
	get_tree().paused = true
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	show()
	# Retina ekranda önizleme bulanık olmasın.
	var sharp := clampf(get_window().size.y / get_viewport().get_visible_rect().size.y, 1.0, 2.0)
	_stage.resize(Vector2i(STAGE * sharp))
	_stage.run(true)
	_spin = 0.0
	_facing = 0.0
	_dress()
	_take_pictures()
	_stage.findik.play(&"wave", PROUD)
	_say(tr("FINDIK_CLOSET_HELLO"))
	_picked_card().grab_focus()


func _finish() -> void:
	if visible:
		_leave()
		closed.emit()


func _visit_cat() -> void:
	_leave()
	cat_requested.emit()


## Seçilenler kaydedilir, evdeki Fındık'lar giyinir.
func _leave() -> void:
	Save.findik_outfit = outfit
	Save.findik_coat = coat
	Save.store()
	get_tree().call_group(Findik.GROUP, &"dress")
	_line.finish()
	_photos.forget()
	_stage.run(false)
	_dragging = false
	hide()
	get_tree().paused = _was_paused


func is_drawing() -> bool:
	return _photos != null and _photos.is_drawing()


func _input(event: InputEvent) -> void:
	if not visible:
		return
	if Ui.is_back(event):
		get_viewport().set_input_as_handled()
		_finish()
		return
	var step := Ui.tab_step(event)
	if step:
		get_viewport().set_input_as_handled()
		var all := FindikLook.COATS.keys()
		_dye(all[posmod(all.find(coat) + step, all.size())])


# --- Önizleme ---

func _on_stage_input(event: InputEvent) -> void:
	if event is InputEventMouseButton and event.button_index == MOUSE_BUTTON_LEFT:
		_dragging = event.pressed
	elif event is InputEventMouseMotion and _dragging:
		_turn(event.relative.x * 0.011)


func _turn(by: float) -> void:
	_spin += by
	_idle = 0.0


func _process(delta: float) -> void:
	if not visible:
		return
	var stick := Input.get_axis("look_left", "look_right")
	if absf(stick) > 0.2:
		_turn(stick * 2.6 * delta)
	_idle += delta
	_facing = lerp_angle(_facing, _spin + (0.16 * sin(_idle * 0.5) if _idle > 1.0 else 0.0), 1.0 - exp(-6.0 * delta))
	_stage.table.rotation.y = PI + _facing + _whirl
	# Farenin imlecine bakar; sırtı dönükken önüne.
	if absf(angle_difference(_facing, 0.0)) > 1.3:
		_stage.findik.look_ahead()
	else:
		var mouse := (_view.get_local_mouse_position() / _view.size - Vector2(0.5, 0.4)).clampf(-0.8, 0.8)
		_stage.findik.look_to(_stage.camera.global_transform * Vector3(mouse.x * 0.42, -mouse.y * 0.30, -0.36))


## Giyince hoplar, bir de kendi çevresinde döner ki arkası da görünsün.
func _cheer(how: StringName, sparks: int) -> void:
	_stage.findik.play(how, PROUD)
	_stage.findik.land(1.3)
	_whirl = TAU
	create_tween().tween_property(self, "_whirl", 0.0, 0.9).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	_sparkles.burst(Vector2(0.5, 0.55), sparks, 1.1)


func _dress() -> void:
	_stage.findik.wear(outfit)
	_stage.findik.dye(coat)
	var tint: Color = FindikLook.OUTFITS[outfit][1]
	_sky.queue_redraw()
	_shelf.add_theme_stylebox_override("panel", UiStyle.box(tint.lerp(Ui.MILK, 0.72), 26, 4, tint.lerp(Ui.MILK, 0.25), 4.0))
	for card: Button in _grid.get_children():
		ClosetParts.mark(card, FindikLook.OUTFITS[card.get_meta(&"id")][1], card.get_meta(&"id") == outfit)
	for button: Button in _coats.get_children():
		var on: bool = button.get_meta(&"id") == coat
		var fur: Color = FindikLook.COATS[button.get_meta(&"id")][1]
		for state: String in ["normal", "hover", "pressed"]:
			button.add_theme_stylebox_override(state, UiStyle.box(Color.WHITE if on or state == "hover" else Ui.MILK.lerp(fur, 0.16), 17, 4 if on else 2, Ui.ROSE.lerp(Ui.PINK, 0.25) if on else fur.lerp(Ui.MILK, 0.35)))
		button.add_theme_stylebox_override("focus", UiStyle.ring(19))


# --- Seçme ---

func _card(id: StringName) -> Button:
	var made := ClosetParts.card(CARD, FindikLook.OUTFITS[id][1], FindikLook.OUTFITS[id][0], 15, _choose.bind(id))
	made.set_meta(&"id", id)
	if not FindikLook.is_open(id, Save.done.size()):
		ClosetParts.lock(made, &"star", Ui.MINT, Closet.counted(&"CLOSET_MISSIONS", FindikLook.price(id)), true)
	return made


## Okla gezinirken tüy renklerinden kartlara, kartlardan alttaki düğmelere sırayla geçilir.
func _guide_arrows() -> void:
	var cards := _grid.get_children()
	var lowest := cards.size() - COLUMNS
	var coats := _coats.get_children()
	for i in range(0, cards.size(), COLUMNS):
		ClosetParts.lead(cards[i], SIDE_LEFT, coats[COAT_COLUMNS - 1])
	for i in COLUMNS:
		ClosetParts.lead(cards[lowest + i], SIDE_BOTTOM, _shuffle if i * 2 < COLUMNS else _done)
	ClosetParts.lead(coats[COAT_COLUMNS - 1], SIDE_RIGHT, cards[lowest])
	ClosetParts.lead(coats[-1], SIDE_RIGHT, _shuffle)
	ClosetParts.lead(_shuffle, SIDE_TOP, cards[lowest])
	ClosetParts.lead(_done, SIDE_TOP, cards[-1])


func _picked_card() -> Button:
	return _grid.get_child(FindikLook.OUTFITS.keys().find(outfit))


func _take_pictures() -> void:
	_photos.forget()
	for card: Button in _grid.get_children():
		_photos.portray(card.get_meta(&"id"), coat, card.get_meta(&"photo"))


func _choose(id: StringName) -> void:
	if not FindikLook.is_open(id, Save.done.size()):
		Sfx.ui(&"tikirda", -6.0)
		_stage.findik.play(&"think", PROUD)
		_say(tr("FINDIK_CLOSET_LOCKED").format({what = Closet.counted(&"CLOSET_MISSIONS", FindikLook.price(id) - Save.done.size())}))
		return
	_put_on(id)


func _put_on(id: StringName) -> void:
	outfit = id
	Sfx.ui(&"giy", -4.0)
	_dress()
	_cheer(FindikLook.OUTFITS[id][3], 14)
	_say(tr(FindikLook.OUTFITS[id][0] + "_SAY"))


func _dye(id: StringName) -> void:
	if id == coat:
		return
	coat = id
	Sfx.ui(&"giy", -4.0)
	_dress()
	_cheer(&"cheer", 9)
	# Kartlardaki Fındık'ın tüyü de değişir.
	_take_pictures()
	_say(tr("FINDIK_CLOSET_COAT%d" % (_coats_tried % COAT_LINES + 1)))
	_coats_tried += 1


## Açık kıyafetlerden, üstündekinden başka biri ve rastgele bir tüy.
func dress_randomly() -> void:
	coat = FindikLook.COATS.keys().pick_random()
	_take_pictures()
	_put_on(FindikLook.OUTFITS.keys().filter(func(id: StringName) -> bool: return id != outfit and FindikLook.is_open(id, Save.done.size())).pick_random())
	_sparkles.burst(Vector2(0.5, 0.55), 14, 1.35)
