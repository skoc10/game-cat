class_name ClosetMenu
extends CanvasLayer
## Kedinin kıyafet dolabı: solda kedinin kendisi, sağda tüy, göz, şapka, boyunluk, kıyafet ve gözlükler.
##
## Aynı ekran açılışta ad koymak için de kullanılır; o zaman yalnızca ad ve dört beş başlangıç tüyü görünür.

## Oyuncu bir şey değiştirdi; kedi hemen giyer.
signal look_changed(look: CatLook)
signal closed
## Açılışta ad ve tüy seçildi.
signal chosen

const TABS := {&"coat": "CLOSET_COAT", &"eyes": "CLOSET_EYES", &"hat": "CLOSET_HAT", &"neck": "CLOSET_NECK", &"clothes": "CLOSET_CLOTHES", &"glasses": "CLOSET_GLASSES"}
const COLUMNS := 4
const CARD := Vector2(150, 142)
const PICTURE := Vector2i(280, 200)
## Önizlemedeki kedinin ilk duruşu (radyan): gövdesi hafifçe sola, başı sağdaki kartlara bakar.
const FACING := -0.30
const STAGE := Vector2(400, 470)
const NAME_LENGTH := 14
## Önizlemede gölgenin düştüğü yer.
const STAGE_COVER := AABB(Vector3(-0.7, -0.04, -0.4), Vector3(1.1, 0.52, 1.4))
const TONED_WALL := Color(0.812, 0.753, 0.678)
## Kart resimlerinde kameranın yeri, baktığı yer ve görüş açısı.
const SHOTS := {
	&"coat": [Vector3(0.56, 0.34, -0.72), Vector3(0.0, 0.180, 0.0), 27.0],
	&"eyes": [Vector3(0.10, 0.30, -0.80), Vector3(0.0, 0.278, -0.09), 14.0],
	&"hat": [Vector3(0.24, 0.36, -0.80), Vector3(0.0, 0.330, -0.07), 19.0],
	&"neck": [Vector3(0.22, 0.25, -0.76), Vector3(0.0, 0.205, -0.07), 17.0],
	&"clothes": [Vector3(0.56, 0.30, -0.66), Vector3(0.0, 0.140, 0.0), 24.0],
	&"glasses": [Vector3(0.16, 0.30, -0.80), Vector3(0.0, 0.278, -0.09), 16.0],
}
## Kart resmi çekilen kedinin yeri: önizlemedekinin gölge haritasının dışında (WebSun).
const STUDIO := Vector3(5.0, 0.0, 0.0)
## Bir kart resminin çizilmesi için beklenen kare.
const SHOT_FRAMES := 2

var look := CatLook.new()

var _naming := false
var _tab: StringName = &"coat"
var _center: CenterContainer
var _title: Label
var _buttons_found: Label
var _tabs: HBoxContainer
var _grid: GridContainer
var _right: VBoxContainer
var _name: LineEdit
var _suggestions: GridContainer
var _done: Button
var _shuffle: Button
var _stage: TextureRect
var _stage_view: SubViewport
var _stage_camera: Camera3D
## Tarayıcı sürümünde lambanın gölgesi (WebSun) ve boyanmış zeminin eşi (RoomLight.adapt).
var _stage_lamp: WebSun
var _doll: CatBody
var _table: Node3D
var _studio: SubViewport
var _studio_camera: Camera3D
var _model: CatBody
## Resmi çekilecek kartlar ve çekilmekte olan.
var _queue: Array[Dictionary] = []
var _shooting := {}
var _shot_wait := 0
var _spin := FACING
var _dragging := false
var _idle := 0.0
var _was_paused := false


func _ready() -> void:
	layer = 9
	process_mode = Node.PROCESS_MODE_ALWAYS
	hide()


## Ekran ilk açılışta kurulur; oyun başlarken iki ayrı kedi daha yüklenmesin.
func _build() -> void:
	if _center:
		return
	add_child(Ui.cover(Color(0.13, 0.08, 0.07, 0.62)))
	_center = CenterContainer.new()
	_center.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(_center)
	var panel := Ui.panel(26)
	_center.add_child(panel)
	var halves := Ui.row(28)
	panel.add_child(halves)
	var left := Ui.column(12)
	halves.add_child(left)
	left.add_child(_build_stage())
	_name = LineEdit.new()
	_name.max_length = NAME_LENGTH
	_name.alignment = HORIZONTAL_ALIGNMENT_CENTER
	_name.placeholder_text = "OPEN_NAME_HINT"
	_name.context_menu_enabled = false
	_name.add_theme_font_override("font", Ui.TITLE_FONT)
	_name.add_theme_font_size_override("font_size", 24)
	_name.add_theme_color_override("font_color", Ui.INK)
	_name.add_theme_color_override("font_placeholder_color", Color(Ui.INK, 0.4))
	_name.add_theme_color_override("caret_color", Ui.TEAL)
	for part: Array in [["normal", Color(1, 1, 1, 0.75), Color(0.80, 0.72, 0.62)], ["focus", Color.WHITE, Ui.GOLD]]:
		var box := StyleBoxFlat.new()
		box.bg_color = part[1]
		box.border_color = part[2]
		box.set_border_width_all(2)
		box.set_corner_radius_all(14)
		box.set_content_margin_all(8)
		_name.add_theme_stylebox_override(part[0], box)
	_name.text_changed.connect(_on_name_changed)
	_name.text_submitted.connect(func(_text: String) -> void: _finish())
	left.add_child(_name)
	_right = Ui.column(12)
	_right.custom_minimum_size = Vector2(COLUMNS * CARD.x + (COLUMNS - 1) * 10, 612)
	halves.add_child(_right)
	var head := Ui.row()
	_right.add_child(head)
	_title = Ui.label("", 27, Ui.TEAL, true)
	_title.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	head.add_child(_title)
	_buttons_found = Ui.label("", 17, Color(Ui.INK, 0.75))
	_buttons_found.auto_translate_mode = Node.AUTO_TRANSLATE_MODE_DISABLED
	head.add_child(_buttons_found)
	_tabs = Ui.row(8)
	_right.add_child(_tabs)
	for slot: StringName in TABS:
		var tab := Ui.button(TABS[slot], _show_tab.bind(slot), 0.0, 17)
		tab.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		tab.set_meta(&"slot", slot)
		_tabs.add_child(tab)
	_suggestions = GridContainer.new()
	_suggestions.columns = COLUMNS
	_suggestions.add_theme_constant_override("h_separation", 10)
	_suggestions.add_theme_constant_override("v_separation", 10)
	_right.add_child(_suggestions)
	_grid = GridContainer.new()
	_grid.columns = COLUMNS
	_grid.add_theme_constant_override("h_separation", 10)
	_grid.add_theme_constant_override("v_separation", 10)
	_grid.size_flags_vertical = Control.SIZE_EXPAND_FILL
	_right.add_child(_grid)
	var bottom := Ui.row()
	bottom.alignment = BoxContainer.ALIGNMENT_END
	_right.add_child(bottom)
	_shuffle = Ui.button("CLOSET_RANDOM", dress_randomly, 190.0)
	bottom.add_child(_shuffle)
	_done = Ui.button("MENU_OK", _finish, 190.0)
	bottom.add_child(_done)
	_build_studio()


# --- Önizleme ---

## Kendi ışığı ve zemini olan küçük bir sahne.
func _world(size: Vector2i, clear: bool) -> SubViewport:
	var view := SubViewport.new()
	view.size = size
	view.own_world_3d = true
	view.transparent_bg = clear
	view.msaa_3d = Viewport.MSAA_4X
	view.render_target_update_mode = SubViewport.UPDATE_DISABLED
	add_child(view)
	var world := WorldEnvironment.new()
	var air := Environment.new()
	air.background_mode = Environment.BG_COLOR
	air.background_color = Color(0.93, 0.80, 0.64)
	air.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	air.ambient_light_color = Color(1.0, 0.93, 0.85)
	air.ambient_light_energy = 0.75
	air.tonemap_mode = Environment.TONE_MAPPER_AGX
	air.tonemap_exposure = 1.30
	world.environment = air
	view.add_child(world)
	for one: Array in [[Vector3(-38, 152, 0), Color(1.0, 0.92, 0.80), 2.1, true], [Vector3(-18, -120, 0), Color(0.72, 0.84, 1.0), 0.7, false], [Vector3(-30, 20, 0), Color(1.0, 0.80, 0.62), 0.9, false]]:
		var lamp := DirectionalLight3D.new()
		lamp.rotation_degrees = one[0]
		lamp.light_color = one[1]
		lamp.light_energy = one[2]
		lamp.shadow_enabled = one[3]
		lamp.light_angular_distance = 2.0
		lamp.directional_shadow_mode = DirectionalLight3D.SHADOW_ORTHOGONAL
		lamp.directional_shadow_max_distance = 3.0
		view.add_child(lamp)
		if RoomLight.is_needed() and one[3]:
			# Gölgeli lambayı gölgelendiriciler hesaplar (WebSun).
			lamp.visible = false
			view.set_meta(&"lamp", lamp)
	if RoomLight.is_needed():
		# Tarayıcıda arka planın rengi ton ayarından geçmez; geçmişi buraya yazılır.
		air.background_color = TONED_WALL
	return view


func _build_stage() -> Control:
	var frame := PanelContainer.new()
	var style := StyleBoxFlat.new()
	style.bg_color = Color(0.95, 0.83, 0.68)
	style.set_corner_radius_all(18)
	frame.add_theme_stylebox_override("panel", style)
	frame.clip_children = CanvasItem.CLIP_CHILDREN_AND_DRAW
	frame.custom_minimum_size = STAGE
	_stage_view = _world(Vector2i(STAGE), false)
	_table = Node3D.new()
	_stage_view.add_child(_table)
	var rug := MeshInstance3D.new()
	var disc := CylinderMesh.new()
	disc.top_radius = 0.30
	disc.bottom_radius = 0.31
	disc.height = 0.03
	disc.radial_segments = 64
	var felt := StandardMaterial3D.new()
	felt.albedo_color = Color(0.42, 0.62, 0.60)
	felt.roughness = 1.0
	disc.material = RoomLight.adapt(felt)
	rug.mesh = disc
	rug.position.y = -0.015
	_table.add_child(rug)
	var ground := MeshInstance3D.new()
	var plane := PlaneMesh.new()
	plane.size = Vector2(8, 8)
	var wood := StandardMaterial3D.new()
	wood.albedo_color = Color(0.86, 0.68, 0.50)
	wood.roughness = 0.9
	plane.material = RoomLight.adapt(wood)
	ground.mesh = plane
	ground.position.y = -0.030
	_stage_view.add_child(ground)
	_doll = preload("res://game/player/cat_body.tscn").instantiate()
	_doll.pose = &"sit"
	_table.add_child(_doll)
	_stage_camera = Camera3D.new()
	_stage_camera.fov = 30.0
	_stage_camera.near = 0.05
	_stage_camera.cull_mask &= ~RoomLight.HOUSE_LAYER
	_stage_view.add_child(_stage_camera)
	_stage_camera.look_at_from_position(Vector3(0.0, 0.36, -1.06), Vector3(0.0, 0.200, 0.0))
	if RoomLight.is_needed():
		# Gölgeyi kürk değil, tek katmanlı eşi düşürsün (WebSun).
		_doll.set_layers(Cat.BODY_LAYER)
		_stage_lamp = WebSun.over_stage(_stage_view.get_meta(&"lamp"), STAGE_COVER)
		_stage_view.add_child(_stage_lamp)
	_stage = TextureRect.new()
	_stage.texture = _stage_view.get_texture()
	_stage.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	_stage.mouse_filter = Control.MOUSE_FILTER_STOP
	_stage.mouse_default_cursor_shape = Control.CURSOR_DRAG
	_stage.gui_input.connect(_on_stage_input)
	frame.add_child(_stage)
	return frame


func _build_studio() -> void:
	_studio = _world(PICTURE, true)
	_model = preload("res://game/player/cat_body.tscn").instantiate()
	_model.pose = &"sit"
	_model.position = STUDIO
	_studio.add_child(_model)
	# Kart resminde göz kırpmasın, soluk almasın.
	_model.set_process(false)
	_studio_camera = Camera3D.new()
	_studio_camera.near = 0.05
	_studio_camera.cull_mask &= ~RoomLight.HOUSE_LAYER
	_studio.add_child(_studio_camera)


func _on_stage_input(event: InputEvent) -> void:
	if event is InputEventMouseButton and event.button_index == MOUSE_BUTTON_LEFT:
		_dragging = event.pressed
	elif event is InputEventMouseMotion and _dragging:
		_spin += event.relative.x * 0.011
		_idle = 0.0


func _process(delta: float) -> void:
	if not visible or _center == null:
		return
	_idle += delta
	var stick := Input.get_axis("look_left", "look_right")
	if absf(stick) > 0.2:
		_spin += stick * 2.6 * delta
		_idle = 0.0
	_table.rotation.y = lerp_angle(_table.rotation.y, _spin + (0.30 * sin(_idle * 0.5) if _idle > 1.0 else 0.0), 1.0 - exp(-9.0 * delta))
	# Kedi fare imlecine bakar; kartlara bakarken de yüzü görünsün diye başını çok çevirmez.
	var mouse := (_stage.get_local_mouse_position() / STAGE - Vector2(0.5, 0.5)).clampf(-0.8, 0.8)
	_doll.look_target = _stage_camera.global_position + Vector3(-mouse.x * 0.9, 0.10 - mouse.y * 0.7, 0.35)
	if _idle > 4.0 and _doll.pose == &"stand":
		_doll.pose = &"sit"
	_take_pictures()


## Kartların resimleri birer birer çekilir: kedi giyinir, iki kare sonra resmi alınır.
func _take_pictures() -> void:
	if DisplayServer.get_name() == "headless":
		_queue.clear()
		return
	if _shooting:
		_shot_wait -= 1
		if _shot_wait > 0:
			return
		if is_instance_valid(_shooting.picture):
			_shooting.picture.texture = ImageTexture.create_from_image(_studio.get_texture().get_image())
		_shooting = {}
	if _queue.is_empty():
		_studio.render_target_update_mode = SubViewport.UPDATE_DISABLED
		return
	_shot_wait = SHOT_FRAMES
	_shooting = _queue.pop_front()
	var worn := CatLook.new()
	worn.from_dict(look.to_dict())
	if _shooting.slot != &"hat" and _shooting.slot in [&"eyes", &"glasses"]:
		worn.pick(&"hat", CatLook.NONE)
	if _shooting.slot == &"eyes":
		worn.pick(&"glasses", CatLook.NONE)
	if _shooting.slot == &"coat":
		for slot: StringName in CatBody.COSTUME_SLOTS:
			worn.pick(slot, CatLook.NONE)
	worn.pick(_shooting.slot, _shooting.id)
	_model.wear(worn)
	_model.settle()
	var shot: Array = SHOTS[_shooting.slot]
	_studio_camera.look_at_from_position(STUDIO + shot[0], STUDIO + shot[1])
	_studio_camera.fov = shot[2]
	_studio.render_target_update_mode = SubViewport.UPDATE_ALWAYS


# --- Açma ve kapama ---

## Dolabı açar; oyun durur.
func open(tab := &"coat") -> void:
	_naming = false
	_prepare("CLOSET_TITLE")
	_tabs.show()
	_suggestions.hide()
	_shuffle.show()
	_show_tab(tab)
	_was_paused = get_tree().paused
	get_tree().paused = true
	_done.grab_focus()


## Açılış: kedinin adı ve başlangıç tüyü.
func open_for_naming() -> void:
	_naming = true
	_prepare("OPEN_NAME")
	_tabs.hide()
	_shuffle.hide()
	_suggestions.show()
	Ui.clear(_suggestions)
	var names: Array = Array(tr("CAT_NAMES").split("|"))
	names.shuffle()
	for one: String in names.slice(0, COLUMNS * 2):
		var button := Ui.button(one, _suggest.bind(one), CARD.x, 18)
		button.auto_translate_mode = Node.AUTO_TRANSLATE_MODE_DISABLED
		_suggestions.add_child(button)
	_name.placeholder_text = names[COLUMNS * 2]
	_show_tab(&"coat")
	_name.grab_focus()


func _prepare(title: String) -> void:
	_build()
	_title.text = title
	_buttons_found.visible = not _naming
	_buttons_found.text = tr("STAT_BUTTONS").format({n = Save.buttons.size(), all = House.button_total()})
	look.from_dict(Save.look)
	_name.text = Save.cat_name
	_name.placeholder_text = "OPEN_NAME_HINT"
	_doll.wear(look)
	_doll.settle()
	_spin = FACING
	_idle = 0.0
	# Retina ekranda önizleme bulanık olmasın.
	var sharp := clampf(get_window().size.y / get_viewport().get_visible_rect().size.y, 1.0, 2.0)
	_stage_view.size = Vector2i(STAGE * sharp)
	_stage_view.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	if _stage_lamp:
		_stage_lamp.run(true)
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	show()


func _finish() -> void:
	if not visible:
		return
	var typed := _name.text.strip_edges()
	if typed == "" and _naming:
		typed = _name.placeholder_text
	if typed:
		Save.cat_name = typed
	Save.look = look.to_dict()
	Save.store()
	look_changed.emit(look)
	hide()
	_queue.clear()
	_stage_view.render_target_update_mode = SubViewport.UPDATE_DISABLED
	if _stage_lamp:
		_stage_lamp.run(false)
	if _naming:
		chosen.emit()
	else:
		get_tree().paused = _was_paused
		closed.emit()


func _suggest(one: String) -> void:
	_name.text = one
	_done.grab_focus()


func _on_name_changed(_text: String) -> void:
	Sfx.ui(&"menu_gez", -10.0)


func _input(event: InputEvent) -> void:
	if visible and Ui.is_back(event):
		get_viewport().set_input_as_handled()
		if not _naming:
			_finish()


# --- Seçenekler ---

func shown_tab() -> StringName:
	return _tab


func _show_tab(slot: StringName) -> void:
	_tab = slot
	for tab: Button in _tabs.get_children():
		_paint_tab(tab, tab.get_meta(&"slot") == slot)
	Ui.clear(_grid)
	_queue.clear()
	_shooting = {}
	for id in CatLook.options(slot):
		if _naming and CatLook.price(slot, id) > 0:
			continue
		_grid.add_child(_card(slot, id))
	_mark_picked()


func _paint_tab(tab: Button, on: bool) -> void:
	for state: String in ["normal", "hover", "pressed"]:
		var box := StyleBoxFlat.new()
		box.bg_color = Ui.TEAL if on else Color(0.90, 0.83, 0.73) if state == "normal" else Color(0.96, 0.91, 0.83)
		box.set_corner_radius_all(12)
		box.content_margin_top = 8.0
		box.content_margin_bottom = 8.0
		tab.add_theme_stylebox_override(state, box)
	for state: String in ["font_color", "font_hover_color", "font_focus_color", "font_pressed_color"]:
		tab.add_theme_color_override(state, Ui.CREAM if on else Ui.INK)


func _card(slot: StringName, id: StringName) -> Button:
	var card := Button.new()
	var open := Closet.is_unlocked(slot, id)
	card.custom_minimum_size = CARD
	card.set_meta(&"id", id)
	card.pressed.connect(_choose.bind(slot, id))
	card.focus_entered.connect(func() -> void: Sfx.ui(&"menu_gez", -8.0))
	var inside := Ui.column(0)
	inside.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT, Control.PRESET_MODE_MINSIZE, 6)
	inside.mouse_filter = Control.MOUSE_FILTER_IGNORE
	card.add_child(inside)
	var picture := TextureRect.new()
	picture.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	picture.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	picture.size_flags_vertical = Control.SIZE_EXPAND_FILL
	picture.mouse_filter = Control.MOUSE_FILTER_IGNORE
	picture.modulate = Color.WHITE if open else Color(0.45, 0.38, 0.36, 0.55)
	inside.add_child(picture)
	var words := Ui.label(CatLook.title_key(slot, id) if open else "", 14)
	words.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	words.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
	if not open:
		words.auto_translate_mode = Node.AUTO_TRANSLATE_MODE_DISABLED
		words.text = tr("CLOSET_PRICE").format({n = CatLook.price(slot, id)})
		words.add_theme_color_override("font_color", Color(0.62, 0.40, 0.10))
	inside.add_child(words)
	_queue.append({slot = slot, id = id, picture = picture})
	return card


func _mark_picked() -> void:
	for card: Button in _grid.get_children():
		var on: bool = card.get_meta(&"id") == look.picked(_tab)
		for state: String in ["normal", "hover", "pressed", "focus"]:
			var box := StyleBoxFlat.new()
			box.bg_color = Color(1.0, 0.99, 0.96) if on else Color(0.94, 0.88, 0.79)
			box.set_corner_radius_all(14)
			box.set_border_width_all(4 if on else 0)
			box.border_color = Ui.TEAL
			if state == "hover":
				box.bg_color = box.bg_color.lightened(0.35)
			elif state == "focus":
				box.draw_center = false
				box.set_border_width_all(4)
				box.border_color = Ui.GOLD
			card.add_theme_stylebox_override(state, box)


func _choose(slot: StringName, id: StringName) -> void:
	if not Closet.is_unlocked(slot, id):
		Sfx.ui(&"tikirda", -6.0)
		return
	Sfx.ui(&"giy", -4.0)
	look.pick(slot, id)
	_dress()
	_mark_picked()


## Açık parçalardan rastgele bir kılık.
func dress_randomly() -> void:
	for slot in CatLook.SLOTS:
		var choices := CatLook.options(slot).filter(func(id: StringName) -> bool: return Closet.is_unlocked(slot, id))
		look.pick(slot, choices.pick_random())
	_dress()
	_show_tab(_tab)


func _dress() -> void:
	_doll.wear(look)
	_doll.pose = &"stand" if randf() < 0.4 else &"sit"
	_idle = 0.0
	look_changed.emit(look)
