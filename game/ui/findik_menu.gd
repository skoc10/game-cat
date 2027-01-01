class_name FindikMenu
extends CanvasLayer
## Duvardaki fare Fındık'la konuşma: altta açılan kartta solda kendisi, sağda söyledikleri.
##
## Oyuncunun görevi varsa nasıl yapılacağını adım adım anlatır ve istenirse yerini gösterir; görevi yoksa üç görev önerir.
## Kapısına pati atınca ya da köşedeki düğmeyle her yerden açılır. İlk karşılaşmada kendini tanıtır.

signal closed
## Önerilen görevlerden biri seçildi.
signal chosen(id: StringName)
signal way_requested(id: StringName)
signal list_requested

const WIDE := 1096.0
const PORTRAIT := Vector2(226, 268)
const TEXT_WIDE := 566.0
const PICTURE := Vector2(224, 150)
const OFFER := Vector2(266, 150)
const TINT := Color(1.0, 0.80, 0.56)
## Tanışırken kartta yalnız sözü vardır, iri yazılır.
const LINE_SIZE := 21
const HELLO_SIZE := 27
const HELLO_BUTTON := 300.0
const LETTERS_PER_SECOND := 46.0
const SYLLABLE := 0.12
const HELLO: Array[String] = ["FINDIK_HELLO1", "FINDIK_HELLO2"]
## Aynı sözü art arda söylemesin diye sırayla kullanılır.
const HOWS := 3
const PICKS := 3

var story: Story

var _root: Control
var _studio: MissionStudio
var _stage: SubViewport
var _camera: Camera3D
var _lamp: WebSun
var _findik: Findik
var _line: Label
var _body: Control
var _buttons: HBoxContainer
var _main: Button
var _typed := 0.0
var _syllable := 0.0
var _hello := -1
var _said := 0
var _shown: StringName
var _was_paused := false
var _on_gamepad := false


func _ready() -> void:
	layer = 9
	process_mode = Node.PROCESS_MODE_ALWAYS
	hide()


# --- Kurulum ---

func _build() -> void:
	if _root:
		return
	_studio = MissionStudio.new()
	add_child(_studio)
	_build_stage()
	_root = Control.new()
	_root.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(_root)
	_root.add_child(Ui.cover(Color(Ui.PLUM, 0.26)))
	var card := Ui.panel(20)
	card.custom_minimum_size.x = WIDE
	card.set_anchors_preset(Control.PRESET_CENTER_BOTTOM)
	card.grow_horizontal = Control.GROW_DIRECTION_BOTH
	card.grow_vertical = Control.GROW_DIRECTION_BEGIN
	card.offset_bottom = -26.0
	_root.add_child(card)
	var halves := Ui.row(22)
	card.add_child(halves)
	halves.add_child(_build_portrait())
	var right := Ui.column(10)
	right.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	halves.add_child(right)
	_line = Ui.label("", LINE_SIZE)
	_line.auto_translate_mode = Node.AUTO_TRANSLATE_MODE_DISABLED
	_line.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_line.custom_minimum_size = Vector2(WIDE - PORTRAIT.x - 72.0, 32.0)
	right.add_child(_line)
	_body = Ui.column(6)
	_body.size_flags_vertical = Control.SIZE_EXPAND_FILL
	right.add_child(_body)
	_buttons = Ui.row(10)
	right.add_child(_buttons)


func _build_portrait() -> Control:
	var box := Control.new()
	box.custom_minimum_size = PORTRAIT
	box.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	var frame := PanelContainer.new()
	frame.add_theme_stylebox_override("panel", UiStyle.box(TINT.lerp(Ui.MILK, 0.45), 30))
	frame.clip_children = CanvasItem.CLIP_CHILDREN_AND_DRAW
	UiStyle.fill(box, frame)
	var back := Control.new()
	back.mouse_filter = Control.MOUSE_FILTER_IGNORE
	back.draw.connect(func() -> void:
		# Duvarın içindeki evi: tepeden vuran kandil ışığı, birkaç kalp ve fındık yıldızı
		for ring: float in [0.72, 0.54, 0.36]:
			back.draw_circle(Vector2(back.size.x * 0.5, back.size.y * 0.42), back.size.x * ring, Color(1.0, 0.97, 0.84, 0.26), true, -1.0, true)
		UiStyle.sprinkle(back, Color(1.0, 1.0, 1.0, 0.45), 84.0, 10.0))
	frame.add_child(back)
	var picture := TextureRect.new()
	picture.texture = _stage.get_texture()
	picture.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	picture.mouse_filter = Control.MOUSE_FILTER_IGNORE
	frame.add_child(picture)
	var edge := Panel.new()
	var line := UiStyle.box(Color.WHITE, 30, 5)
	line.draw_center = false
	edge.add_theme_stylebox_override("panel", line)
	edge.mouse_filter = Control.MOUSE_FILTER_IGNORE
	UiStyle.fill(box, edge)
	var tag := Ui.label("NAME_FINDIK", 18, Ui.MILK, true)
	var shape := UiStyle.box(Color(0.80, 0.53, 0.34), 14, 3, Ui.MILK)
	shape.content_margin_left = 16.0
	shape.content_margin_right = 16.0
	shape.content_margin_top = 2.0
	shape.content_margin_bottom = 3.0
	tag.add_theme_stylebox_override("normal", shape)
	UiStyle.pin(box, tag, 1.0, 10.0)
	return box


func _build_stage() -> void:
	_stage = ClosetStudio.world(Vector2i(PORTRAIT * 2.0))
	add_child(_stage)
	_findik = Findik.new()
	# Kamera içeriye -z yönünden bakar.
	_findik.rotation.y = PI
	_stage.add_child(_findik)
	_camera = Camera3D.new()
	_camera.fov = 18.0
	_camera.near = 0.02
	_camera.cull_mask &= ~RoomLight.HOUSE_LAYER
	_stage.add_child(_camera)
	_camera.look_at_from_position(Vector3(0.06, 0.12, -0.62), Vector3(0.0, 0.075, 0.0))
	if RoomLight.is_needed():
		_lamp = WebSun.over_stage(_stage.get_meta(&"lamp"), AABB(Vector3(-0.3, -0.05, -0.3), Vector3(0.6, 0.6, 0.6)))
		_stage.add_child(_lamp)


# --- Açma ve kapama ---

## first, ilk karşılaşma mı: önce kendini tanıtır.
func open(first := false, on_gamepad := false) -> void:
	_on_gamepad = on_gamepad
	_build()
	_was_paused = get_tree().paused
	get_tree().paused = true
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	show()
	_stage.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	if _lamp:
		_lamp.run(true)
	_hello = 0 if first else -1
	if first:
		_greet()
	elif story.tracked:
		_explain(story.tracked.id)
	else:
		_offer()


func close() -> void:
	if not visible:
		return
	hide()
	_studio.forget()
	_findik.talking = false
	_stage.render_target_update_mode = SubViewport.UPDATE_DISABLED
	if _lamp:
		_lamp.run(false)
	get_tree().paused = _was_paused
	closed.emit()


func is_drawing() -> bool:
	return _studio != null and _studio.is_drawing()


## Şu an anlatılan görev; öneriler ya da tanışma varken boş.
func shown() -> StringName:
	return _shown


func line_text() -> String:
	return _line.text if visible else ""


func _input(event: InputEvent) -> void:
	if not visible:
		return
	if event is InputEventKey or event is InputEventJoypadButton:
		var pad := event is InputEventJoypadButton
		if pad != _on_gamepad:
			_on_gamepad = pad
			if _shown:
				_write_how(_shown)
	if Ui.is_back(event) or event.is_action_pressed("findik"):
		get_viewport().set_input_as_handled()
		close()
	elif event.is_action_pressed("missions"):
		get_viewport().set_input_as_handled()
		_leave_for_list()


# --- Konuşma ---

func _say(text: String, font_size := LINE_SIZE) -> void:
	_line.text = tr(text)
	_line.add_theme_font_size_override("font_size", font_size)
	_line.visible_characters = 0
	_typed = 0.0
	_syllable = 0.0
	_findik.talking = true


func _process(delta: float) -> void:
	if not visible or _line.visible_characters < 0:
		return
	_typed += delta * LETTERS_PER_SECOND
	if _typed >= _line.text.length():
		_line.visible_characters = -1
		_findik.talking = false
		return
	_line.visible_characters = int(_typed)
	_syllable -= delta
	if _syllable <= 0.0:
		_syllable = SYLLABLE * randf_range(0.8, 1.5)
		Sfx.ui(&"findik_konus", -9.0)


## Kalıbın sıradaki sözü: "FINDIK_HOW1", "FINDIK_HOW2"...
func _one_of(line: String, many: int) -> String:
	_said += 1
	return line % (_said % many + 1)


# --- Tanışma ---

func _greet() -> void:
	_shown = &""
	_say(HELLO[_hello], HELLO_SIZE)
	_findik.play(&"wave" if _hello == 0 else &"read", 1.6)
	Ui.clear(_body)
	Ui.clear(_buttons)
	var next := _button("FINDIK_NEXT", &"paw", _next_hello, true)
	next.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN
	next.custom_minimum_size.x = HELLO_BUTTON


## İlk basış yarım kalan sözü tamamlar.
func _next_hello() -> void:
	if _line.visible_characters >= 0 and _typed > 4.0:
		_typed = INF
		return
	_hello += 1
	if _hello < HELLO.size():
		_greet()
		return
	_hello = -1
	if story.tracked:
		_explain(story.tracked.id, "FINDIK_HELLO3")
	else:
		_offer()


# --- Görevi anlatma ---

func _explain(id: StringName, line := "") -> void:
	_say(line if line else _one_of("FINDIK_HOW%d", HOWS))
	_findik.play(&"point" if line else &"read", 1.4)
	_write_how(id)
	Ui.clear(_buttons)
	_button("MISSIONS_WAY", &"pin", _show_way.bind(id), true)
	_button("FINDIK_OTHER", &"dice", _offer)
	_button("FINDIK_ALL", &"list", _leave_for_list)
	_button("FINDIK_OK", &"check", close)


func _write_how(id: StringName) -> void:
	_shown = id
	Ui.clear(_body)
	var row := Ui.row(16)
	_body.add_child(row)
	var words := Ui.column(4)
	words.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	row.add_child(words)
	var title := Ui.label(Mission.title_of(id), 24, Ui.ROSE.darkened(0.12), true)
	title.auto_translate_mode = Node.AUTO_TRANSLATE_MODE_DISABLED
	words.add_child(title)
	var task := Ui.label(_task_of(id), 17, Color(Ui.INK, 0.85))
	task.auto_translate_mode = Node.AUTO_TRANSLATE_MODE_DISABLED
	task.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	task.custom_minimum_size.x = TEXT_WIDE
	words.add_child(task)
	words.add_child(HowTo.make(id, _on_gamepad, TEXT_WIDE, 17))
	var picture := ClosetPhoto.new()
	picture.custom_minimum_size = PICTURE
	picture.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	picture.tint = MissionsMenu.TABS[Story.room_of(id)][3]
	picture.radius = 20.0
	row.add_child(picture)
	_studio.portray(id, picture)


## Yapılacak iş ve ne kadarının bittiği.
func _task_of(id: StringName) -> String:
	for mission in story.active:
		if mission.id == id and mission.count > 0 and mission.score():
			return "%s   (%s)" % [mission.task(), mission.score()]
	return Mission.task_of(id)


# --- Öneriler ---

func _offer() -> void:
	_shown = &""
	var ids := story.offers()
	var all_done := ids.all(func(id: StringName) -> bool: return Save.is_done(id))
	_say("FINDIK_FREE" if all_done else _one_of("FINDIK_PICK%d", PICKS))
	_findik.play(&"think", 1.4)
	Ui.clear(_body)
	var row := Ui.row(12)
	_body.add_child(row)
	for id in ids:
		row.add_child(_offer_card(id))
	Ui.clear(_buttons)
	_button("FINDIK_MORE", &"dice", _offer)
	_button("FINDIK_ALL", &"list", _leave_for_list)
	if story.tracked:
		_button("FINDIK_BACK", &"paw", _explain.bind(story.tracked.id))
	else:
		_button("MISSIONS_ON", &"play", close)
	if row.get_child_count() > 0:
		(row.get_child(0) as Button).grab_focus()


func _offer_card(id: StringName) -> Button:
	var tint: Color = MissionsMenu.TABS[&"mini" if Story.is_mini(id) else Story.room_of(id)][3]
	var card := Button.new()
	card.custom_minimum_size = OFFER
	card.set_meta(&"id", id)
	for state: String in ["normal", "hover", "pressed"]:
		card.add_theme_stylebox_override(state, UiStyle.shaded(UiStyle.box(Color.WHITE if state == "hover" else Ui.MILK.lerp(tint, 0.10), 22, 3, Ui.GOLD if Story.is_key(id) else tint.lerp(Ui.MILK, 0.35)), 0.10, 4, 3.0))
	card.add_theme_stylebox_override("focus", UiStyle.ring(24))
	card.focus_entered.connect(func() -> void: Sfx.ui(&"menu_gez", -6.0))
	card.pressed.connect(func() -> void:
		Sfx.ui(&"menu_sec")
		_accept(id))
	UiStyle.bounce(card, 1.03)
	var inside := Ui.row(9)
	inside.mouse_filter = Control.MOUSE_FILTER_IGNORE
	inside.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT, Control.PRESET_MODE_MINSIZE, 9)
	card.add_child(inside)
	var picture := ClosetPhoto.new()
	picture.custom_minimum_size = Vector2(112, 0)
	picture.tint = tint
	inside.add_child(picture)
	_studio.portray(id, picture)
	var words := Ui.column(1)
	words.mouse_filter = Control.MOUSE_FILTER_IGNORE
	words.alignment = BoxContainer.ALIGNMENT_CENTER
	words.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	inside.add_child(words)
	for part: Array in [[Mission.title_of(id), 17, true], [_task_of(id), 15, false]]:
		var label := Ui.label(part[0], part[1], Ui.INK, part[2])
		label.auto_translate_mode = Node.AUTO_TRANSLATE_MODE_DISABLED
		label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		label.add_theme_constant_override("line_spacing", -3)
		label.max_lines_visible = 2 if part[2] else 4
		words.add_child(label)
	if Story.is_key(id) or Story.is_mini(id):
		var badge := UiIcon.make(&"key" if Story.is_key(id) else &"trophy", 30.0, Ui.GOLD)
		badge.position = Vector2(4.0, 4.0)
		badge.size = Vector2(30.0, 30.0)
		card.add_child(badge)
	return card


## Seçilen görev başlar; Fındık hemen nasıl yapılacağını anlatır.
func _accept(id: StringName) -> void:
	chosen.emit(id)
	if story.tracked == null or story.tracked.id != id:
		close()
		return
	_explain(id)
	_findik.play(&"cheer", 1.2)
	Sfx.ui(&"findik_sevin", -8.0)


# --- Düğmeler ---

func _button(words: String, icon: StringName, what: Callable, main := false) -> Button:
	var made := UiStyle.button(words, icon, what, Ui.ROSE if main else Ui.LILAC.darkened(0.08), 10.0, 18)
	made.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	made.custom_minimum_size.y = 56.0
	_buttons.add_child(made)
	if main:
		_main = made
		made.grab_focus()
	return made


func _show_way(id: StringName) -> void:
	close()
	way_requested.emit(id)


func _leave_for_list() -> void:
	close()
	list_requested.emit()
