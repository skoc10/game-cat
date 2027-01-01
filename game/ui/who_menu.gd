class_name WhoMenu
extends CanvasLayer
## Ev arkadaşı seçimi, iki ekran: "Evde kiminle yaşayacaksın?" ve "Ne giysin?".
##
## Nine ile Mina kilimin üstünde canlı durur (WhoStage); burada kartlar, yazılar ve seçimin kendisi vardır. Yeni
## oyunda açılıştan önce, sonradan ana menüden açılır. Seçim ancak ikinci ekranda "Devam" denince kayda geçer
## (Save.who, Save.outfit). Ekran her açılışta kurulur, kapanınca atılır; iki model boşuna bellekte durmaz.
## Kıyafetlerin on kartı altta tek sıradadır ve hep görünür: kaydırmadan, tek dokunuşla ya da oklarla hepsine ulaşılır.

## Seçim kaydedildi.
signal chosen
## İlk ekrandan geri dönüldü, hiçbir şey değişmedi.
signal closed

## Seçili kartın kenarı.
const CHOSEN := Color("c9b6f2")
## Tasarımın yüksekliği ve en az eni; ekran buna göre ölçeklenir.
const TALL := 720.0
const WIDE := 1000.0
const PERSON_CARD := Vector2(392, 540)
const PERSON_CARD_TOP := 88.0
const PLATE_TOP := 545.0
## Kıyafet kartının en az ve en çok eni. En azı en dar ekranda (4:3) parmakla rahat basılan boydur; en çoğunda sıra,
## geniş telefonların çentiğine girmez.
const CARD_WIDE := Vector2(88.0, 120.0)
const CARD_GAP := 8.0
## Kart sırasının ekranın yanlarına ve altına uzaklığı, resmin kartın kenarına uzaklığı, altında ada kalan yer.
const STRIP_SIDE := 20.0
const STRIP_BOTTOM := 14.0
const PICTURE_SIDE := 5.0
const NAME_ROOM := 28.0
const NAME_SIZE := 17
## Parmakla basılan bir düğmenin en az boyu.
const TOUCH := 88.0
## Kendiliğinden bir şey söylemeden önce geçen süre ve konuşma balonunun ekranda kalma süresi (saniye).
const CHAT_AFTER := 7.0
const BUBBLE_TIME := 4.6
## Balonun kişinin başına uzaklığı.
const BUBBLE_AWAY := 78.0
## Kişi başına selam cümlesi sayısı (WHO_NINE_HI1...).
const HELLOS := 3

var who: StringName = &"nine"
## Seçili kişinin takımı.
var outfit: int:
	get:
		return _worn[who]
## İkinci ekranda mı?
var dressing := false

## Kişilerin takımları; öbürüne bakıp dönünce seçilen kıyafet kaybolmaz.
var _worn: Dictionary[StringName, int] = {&"nine": 0, &"mina": 0}
var _root: Control
var _sky: ShaderMaterial
var _page: Control
var _picture: TextureRect
var _stage: WhoStage
## Birinci ekran: kişi kartları sahnenin arkasında, adları ve düğmeler önündedir.
var _back_layer: Control
var _front_layer: Control
var _people: Dictionary[StringName, Button] = {}
var _plates: Dictionary[StringName, PanelContainer] = {}
var _go_on: Button
## İkinci ekran.
var _wardrobe: Control
var _outfits: Array[Button] = []
var _back: Button
var _done: Button
## Kıyafet ekranının en son dizildiği sayfa boyu.
var _arranged := Vector2.ZERO
var _hint: Label
var _title: Label
var _bubble: Bubble
var _bubble_left := 0.0
var _chat_in := CHAT_AFTER
var _hello := 0
var _dragging := false
## Son kullanılan alet oyun kolu mu?
var _on_gamepad := false
var _was_paused := false


func _ready() -> void:
	layer = 9
	process_mode = Node.PROCESS_MODE_ALWAYS
	hide()


# --- Açma ve kapama ---

func open() -> void:
	if visible:
		return
	who = Save.who
	_worn = {&"nine": 0, &"mina": 0}
	_worn[who] = Save.outfit
	dressing = false
	_bubble_left = 0.0
	_build()
	_was_paused = get_tree().paused
	get_tree().paused = true
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	show()
	_fit()
	_people[who].grab_focus()
	# İkinci ekrana geçilene kadar kartların resimleri hazır olur; önce şimdiki kişininkiler çekilir.
	_stage.shoot([who, NineLook.WHO[1 - NineLook.WHO.find(who)]])


func _shut() -> void:
	hide()
	get_tree().paused = _was_paused
	remove_child(_root)
	_root.queue_free()
	_root = null
	_stage = null
	_people.clear()
	_plates.clear()
	_outfits.clear()
	_arranged = Vector2.ZERO


## Kişinin üstüne gelindi ya da seçildi.
func pick(person: StringName) -> void:
	if dressing:
		return
	var same := person == who and _bubble_left > 0.0
	who = person
	_stage.turn_to(who)
	_mark()
	if not same:
		_greet()


## İkinci ekrana geçer; oradaysa seçimi kaydedip kapatır.
func go_on() -> void:
	if not visible:
		return
	if not dressing:
		_show_wardrobe()
		return
	Save.who = who
	Save.outfit = outfit
	Save.mate_chosen = true
	Save.store()
	_shut()
	chosen.emit()


## İkinci ekrandan birinciye, birinciden menüye döner.
func go_back() -> void:
	if not visible:
		return
	if dressing:
		_show_people()
		return
	_shut()
	closed.emit()


## Takımı değiştirir: kişi kendi çevresinde bir döner, sırtı dönükken üstü değişir.
func wear(number: int) -> void:
	if not dressing:
		return
	_worn[who] = number
	_stage.twirl(who, number)
	_mark()
	Sfx.ui(&"giy", -4.0)
	_say("WHO_%s_%s" % [String(who).to_upper(), String(NineLook.outfit(who, number).id).to_upper()], 0.45)


func _show_wardrobe() -> void:
	dressing = true
	_title.text = "WHO_WEAR"
	_fade(_back_layer, false)
	_fade(_front_layer, false)
	_fill_wardrobe()
	_fade(_wardrobe, true)
	_picture.mouse_filter = Control.MOUSE_FILTER_STOP
	_stage.leave_only(who)
	_stage.turn_to(who)
	_mark()
	_say("WHO_%s_WHAT" % String(who).to_upper(), 0.7)
	_outfits[outfit].grab_focus()


func _show_people() -> void:
	dressing = false
	_title.text = "WHO_TITLE"
	_fade(_wardrobe, false)
	_fade(_back_layer, true)
	_fade(_front_layer, true)
	_picture.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_stage.gather()
	_stage.turn_to(who)
	_bubble_left = 0.0
	_people[who].grab_focus()


# --- Konuşma ---

## Öne çıkan kişi el sallar ve sıradaki selamını söyler.
func _greet() -> void:
	_hello = _hello % HELLOS + 1
	_stage.greet(who, &"wave" if _hello < HELLOS else &"clap")
	Sfx.ui(NineLook.voice(who, &"nine_gul"), -5.0)
	_say("WHO_%s_HI%d" % [String(who).to_upper(), _hello])


func _say(text: String, after := 0.0) -> void:
	_chat_in = CHAT_AFTER + after
	_bubble_left = BUBBLE_TIME + after
	# Dar ekranda sağda az yer kalır: balon başın üstüne kaymasın diye yazı erkenden bölünür.
	_bubble.fit(tr(text), _page.size.x - _stage.head(who).x * _page.size.x - BUBBLE_AWAY - 12.0)
	_bubble.scale = Vector2.ZERO
	var tween := _bubble.create_tween()
	tween.tween_interval(maxf(after, 0.001))
	tween.tween_property(_bubble, "scale", Vector2.ONE, 0.30).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)


# --- Kare kare ---

func _process(delta: float) -> void:
	if _root == null:
		return
	_fit()
	var mouse := _root.get_local_mouse_position() / _root.size * 2.0 - Vector2.ONE
	_stage.pointer = _stage.pointer.lerp(Vector2.ZERO, 0.1) if _on_gamepad else mouse.clampf(-1.0, 1.0)
	if dressing:
		var stick := Input.get_axis("look_left", "look_right")
		if absf(stick) > 0.2:
			_turn(stick * 2.8 * delta)
	_bubble_left -= delta
	if _bubble_left <= 0.0 and _bubble.scale.x > 0.0:
		_bubble.scale = (_bubble.scale - Vector2.ONE * delta * 6.0).max(Vector2.ZERO)
	_bubble.visible = _bubble.scale.x > 0.01
	# Balon başın sağında durur, ucu ağza bakar.
	var head := _stage.head(who) * _page.size
	_bubble.position = Vector2(minf(head.x + BUBBLE_AWAY, _page.size.x - _bubble.size.x - 12.0), head.y - _bubble.size.y / 2.0 - 8.0)
	_chat_in -= delta
	if _chat_in <= 0.0:
		if dressing:
			_chat_in = CHAT_AFTER
			_stage.greet(who, &"clap")
		else:
			_greet()


## Tasarımı pencereye, sahnenin çözünürlüğünü görüntü kalitesine uydurur.
func _fit() -> void:
	var share := minf(_root.size.y / TALL, _root.size.x / WIDE)
	_page.scale = Vector2(share, share)
	_page.size = _root.size / share
	var tall := clampf(_root.size.y * get_viewport().get_final_transform().get_scale().y, TALL, Sharpness.STEPS[Settings.quality][0])
	var sharp := Vector2i(_root.size * tall / _root.size.y)
	if _stage.size != sharp:
		_stage.size = sharp
	_sky.set_shader_parameter(&"area", _page.size)
	for person in NineLook.WHO:
		var feet := _stage.on_screen(WhoStage.SPOTS[person]) * _page.size
		_people[person].position = Vector2(feet.x - PERSON_CARD.x / 2.0, PERSON_CARD_TOP)
		_plates[person].position = Vector2(feet.x - _plates[person].size.x / 2.0, PLATE_TOP)
	if _page.size != _arranged:
		_arrange()


func _turn(by: float) -> void:
	_stage.spin(who, by)
	if _hint.modulate.a == 1.0:
		_hint.create_tween().tween_property(_hint, "modulate:a", 0.0, 0.5)


func _on_picture_input(event: InputEvent) -> void:
	if event is InputEventMouseButton and event.button_index == MOUSE_BUTTON_LEFT:
		_dragging = event.pressed
	elif event is InputEventMouseMotion and _dragging:
		_turn(event.relative.x * 0.011)


func _input(event: InputEvent) -> void:
	if not visible:
		return
	if event is InputEventJoypadButton or (event is InputEventJoypadMotion and absf(event.axis_value) > 0.5):
		_on_gamepad = true
	elif event is InputEventMouse or event is InputEventKey:
		_on_gamepad = false
	_hint.text = "WHO_TURN_PAD" if _on_gamepad else "WHO_TURN"
	if Ui.is_back(event):
		get_viewport().set_input_as_handled()
		Sfx.ui(&"menu_sec")
		go_back()


# --- Kuruluş ---

func _build() -> void:
	_root = Control.new()
	_root.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_root.theme = Ui.THEME
	add_child(_root)
	var sky := Ui.cover(Color.WHITE)
	_sky = ShaderMaterial.new()
	_sky.shader = preload("res://game/ui/who_sky.gdshader")
	sky.material = _sky
	_root.add_child(sky)
	_page = Control.new()
	_page.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_root.add_child(_page)
	_stage = WhoStage.new()
	_root.add_child(_stage)
	for person in NineLook.WHO:
		_stage.dress(person, _worn[person])
	_back_layer = _layer()
	_picture = TextureRect.new()
	_picture.texture = _stage.get_texture()
	_picture.material = WhoStage.tone()
	_picture.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	_picture.set_anchors_preset(Control.PRESET_FULL_RECT)
	_picture.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_picture.mouse_default_cursor_shape = Control.CURSOR_DRAG
	_picture.gui_input.connect(_on_picture_input)
	_page.add_child(_picture)
	_front_layer = _layer()
	_wardrobe = _layer()
	_wardrobe.hide()
	_wardrobe.modulate.a = 0.0
	_build_people()
	_build_wardrobe()
	_title = Ui.label("WHO_TITLE", 42, Ui.INK, true)
	_title.add_theme_constant_override("outline_size", 14)
	_title.add_theme_color_override("font_outline_color", Color.WHITE)
	_title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_title.set_anchors_preset(Control.PRESET_TOP_WIDE)
	_title.offset_top = 6.0
	_page.add_child(_title)
	# İpucu başlığın beyaz kenarının üstünde kalsın.
	_page.move_child(_title, _wardrobe.get_index())
	_bubble = Bubble.new()
	_bubble.scale = Vector2.ZERO
	_page.add_child(_bubble)
	_mark()


func _layer() -> Control:
	var made := Control.new()
	made.set_anchors_preset(Control.PRESET_FULL_RECT)
	made.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_page.add_child(made)
	return made


func _build_people() -> void:
	for person in NineLook.WHO:
		var card := _card(PERSON_CARD, func() -> void:
			pick(person)
			go_on())
		card.focus_entered.connect(pick.bind(person))
		_back_layer.add_child(card)
		_people[person] = card
		var plate := PanelContainer.new()
		plate.mouse_filter = Control.MOUSE_FILTER_IGNORE
		var lines := Ui.column(-2)
		lines.mouse_filter = Control.MOUSE_FILTER_IGNORE
		plate.add_child(lines)
		var name := Ui.label(NineLook.NAMES[person], 28, Ui.INK, true)
		name.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		lines.add_child(name)
		var about := Ui.label("WHO_%s_ABOUT" % String(person).to_upper(), 16, Color(Ui.INK, 0.85))
		about.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		lines.add_child(about)
		_front_layer.add_child(plate)
		_plates[person] = plate
	var row := Ui.row(18)
	row.set_anchors_and_offsets_preset(Control.PRESET_CENTER_BOTTOM, Control.PRESET_MODE_MINSIZE)
	row.grow_horizontal = Control.GROW_DIRECTION_BOTH
	row.grow_vertical = Control.GROW_DIRECTION_BEGIN
	row.offset_bottom = -18.0
	_front_layer.add_child(row)
	var back := Ui.button("MENU_BACK", go_back, 150.0, 23)
	row.add_child(back)
	_go_on = Ui.main_button("WHO_ON", go_on, 150.0, 23)
	row.add_child(_go_on)
	_link([[_people[&"nine"], _people[&"mina"]], [back, _go_on]])


func _build_wardrobe() -> void:
	_back = _reachable(Ui.button("MENU_BACK", go_back, 160.0, 25))
	var tone := WhoStage.tone(true)
	for number in NineLook.OUTFITS[NineLook.WHO[0]].size():
		var card := _card(Vector2.ZERO, func() -> void:
			# Üstündeki takıma yeniden basan kararını vermiştir: klavyede ve oyun kolunda sıradaki basış "Devam" olur.
			if number == outfit:
				_done.grab_focus()
			wear(number))
		card.focus_entered.connect(_mark)
		card.focus_exited.connect(_mark.call_deferred)
		var picture := TextureRect.new()
		picture.material = tone
		picture.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		picture.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
		picture.mouse_filter = Control.MOUSE_FILTER_IGNORE
		picture.set_anchors_preset(Control.PRESET_FULL_RECT)
		picture.offset_left = PICTURE_SIDE
		picture.offset_top = PICTURE_SIDE
		picture.offset_right = -PICTURE_SIDE
		picture.offset_bottom = -NAME_ROOM
		card.add_child(picture)
		var words := Ui.label("", NAME_SIZE, Ui.INK, true)
		words.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		words.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
		words.set_anchors_preset(Control.PRESET_BOTTOM_WIDE)
		words.offset_top = -NAME_ROOM
		words.offset_bottom = -5.0
		card.add_child(words)
		var tick := Tick.new()
		card.add_child(tick)
		card.set_meta(&"picture", picture)
		card.set_meta(&"words", words)
		card.set_meta(&"tick", tick)
		_wardrobe.add_child(card)
		_outfits.append(card)
	_done = _reachable(Ui.main_button("WHO_ON", go_on, 160.0, 25))
	_link([[_back, _done], _outfits])
	# Sıranın uçları yandaki düğmeye bağlanır, yukarı ok yakındaki düğmeye çıkar; aşağısı üstündeki takımdır (_mark).
	_outfits[0].focus_neighbor_left = _outfits[0].get_path_to(_back)
	_outfits[-1].focus_neighbor_right = _outfits[-1].get_path_to(_done)
	for number in _outfits.size():
		_outfits[number].focus_neighbor_top = _outfits[number].get_path_to(_back if number < _outfits.size() / 2 else _done)
	_hint = Ui.label("WHO_TURN", 15, Color(Ui.INK, 0.85))
	_hint.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_hint.set_anchors_preset(Control.PRESET_TOP_WIDE)
	_hint.offset_top = 65.0
	_wardrobe.add_child(_hint)


## Düğmeyi kıyafet ekranına koyar ve parmağa göre büyütür: kutusu göründüğü boyda kalır, üstündeki ve altındaki boşluk da
## basılır.
func _reachable(button: Button) -> Button:
	_wardrobe.add_child(button)
	var spare := (TOUCH - button.get_combined_minimum_size().y) / 2.0
	for state: String in ["normal", "hover", "pressed", "hover_pressed", "focus"]:
		var box: StyleBoxFlat = button.get_theme_stylebox(state).duplicate()
		box.expand_margin_top -= spare
		box.expand_margin_bottom -= spare
		button.add_theme_stylebox_override(state, box)
	button.custom_minimum_size.y = TOUCH
	button.size = button.get_combined_minimum_size()
	return button


## Kıyafet ekranını sayfanın enine göre dizer: on kart yan yana sığar, "Geri" ile "Devam" sıranın iki ucunun üstündedir.
func _arrange() -> void:
	_arranged = _page.size
	var count := _outfits.size()
	var wide := clampf((_page.size.x - 2.0 * STRIP_SIDE + CARD_GAP) / count - CARD_GAP, CARD_WIDE.x, CARD_WIDE.y)
	var shape := WhoStage.PICTURE
	var card := Vector2(wide, roundf(PICTURE_SIDE + (wide - 2.0 * PICTURE_SIDE) * shape.y / shape.x + NAME_ROOM))
	var left := (_page.size.x - count * (wide + CARD_GAP) + CARD_GAP) / 2.0
	var top := _page.size.y - STRIP_BOTTOM - card.y
	# Adların hepsi aynı boydadır; en uzunu karta sığmıyorsa hepsi birlikte küçülür.
	var widest := 1.0
	for one in NineLook.OUTFITS[who]:
		widest = maxf(widest, Ui.TITLE_FONT.get_string_size(tr(one.title), HORIZONTAL_ALIGNMENT_LEFT, -1, NAME_SIZE).x)
	var letters := mini(NAME_SIZE, floori(NAME_SIZE * (wide - 12.0) / widest))
	for number in count:
		var one := _outfits[number]
		one.size = card
		one.position = Vector2(left + number * (wide + CARD_GAP), top)
		one.pivot_offset = Vector2(wide / 2.0, card.y)
		(one.get_meta(&"words") as Label).add_theme_font_size_override("font_size", letters)
		(one.get_meta(&"tick") as Tick).position = Vector2(wide - 24.0, -2.0)
	_back.position = Vector2(left, top - _back.size.y)
	_done.position = Vector2(_page.size.x - left - _done.size.x, top - _done.size.y)


func _fill_wardrobe() -> void:
	for number in _outfits.size():
		var card := _outfits[number]
		card.get_meta(&"words").text = NineLook.outfit(who, number).title
		card.get_meta(&"picture").texture = _stage.picture(who, number)
	_arrange()


## Yön tuşları ve oyun kolu satır satır gezer; satır ucunda durur.
func _link(rows: Array) -> void:
	for y in rows.size():
		for x: int in rows[y].size():
			var one: Button = rows[y][x]
			var left: Button = rows[y][maxi(x - 1, 0)]
			var right: Button = rows[y][mini(x + 1, rows[y].size() - 1)]
			var up: Button = rows[maxi(y - 1, 0)][mini(x, rows[maxi(y - 1, 0)].size() - 1)]
			var down: Button = rows[mini(y + 1, rows.size() - 1)][-1]
			one.focus_neighbor_left = one.get_path_to(left)
			one.focus_neighbor_right = one.get_path_to(right)
			one.focus_neighbor_top = one.get_path_to(up if y > 0 else one)
			one.focus_neighbor_bottom = one.get_path_to(down if y < rows.size() - 1 else one)


## Solmakta olan ekranın düğmeleri tıklanmaz; "Devam"a çift tıklayan ikinci ekranı atlamasın.
func _fade(layer: Control, on: bool) -> void:
	layer.mouse_behavior_recursive = Control.MOUSE_BEHAVIOR_ENABLED if on else Control.MOUSE_BEHAVIOR_DISABLED
	layer.focus_behavior_recursive = Control.FOCUS_BEHAVIOR_ENABLED if on else Control.FOCUS_BEHAVIOR_DISABLED
	var tween := layer.create_tween()
	if on:
		layer.show()
	tween.tween_property(layer, "modulate:a", 1.0 if on else 0.0, 0.22)
	if not on:
		tween.tween_callback(layer.hide)


# --- Görünüş ---

func _card(size: Vector2, what: Callable) -> Button:
	var card := Button.new()
	card.custom_minimum_size = size
	card.size = size
	card.pivot_offset = size / 2.0
	card.pressed.connect(what)
	card.focus_entered.connect(func() -> void: Sfx.ui(&"menu_gez", -8.0))
	card.mouse_entered.connect(func() -> void:
		if card.is_visible_in_tree() and dressing == (card in _outfits) and not card.has_focus():
			card.grab_focus())
	return card


## Seçilen kart lila kenarlı ve biraz büyük durur; üstünde gezilen kıyafet kartı pembe kenarlıdır.
func _mark() -> void:
	if _root == null:
		return
	var share := 1.0 if dressing else 0.0
	_root.create_tween().tween_method(func(k: float) -> void: _sky.set_shader_parameter(&"badge", Vector4(_page.size.x / 2.0, 322.0, 230.0, k)), 1.0 - share, share, 0.35)
	_sky.set_shader_parameter(&"badge_color", NineLook.outfit(who, outfit).card)
	for person in NineLook.WHO:
		var on := person == who
		_paint(_people[person], CHOSEN if on else Ui.EDGE, 7 if on else 3, 1.025 if on else 1.0)
		var paper := _box(Color(Ui.PAPER, 0.96), CHOSEN if on else Ui.EDGE, 4 if on else 3, 20)
		paper.content_margin_left = 20.0
		paper.content_margin_right = 20.0
		paper.content_margin_top = 4.0
		paper.content_margin_bottom = 8.0
		_plates[person].add_theme_stylebox_override("panel", paper)
	for number in _outfits.size():
		var card := _outfits[number]
		var on := number == outfit
		_paint(card, CHOSEN if on else Ui.ROSE if card.has_focus() else Ui.EDGE, 6 if on or card.has_focus() else 3, 1.05 if on or card.has_focus() else 1.0)
		(card.get_meta(&"tick") as Tick).visible = on
	for button: Button in [_back, _done]:
		button.focus_neighbor_bottom = button.get_path_to(_outfits[outfit])


func _paint(card: Button, edge: Color, wide: int, grown: float) -> void:
	for state: String in ["normal", "hover", "pressed", "hover_pressed", "focus"]:
		var box := _box(Color(Ui.PAPER, 0.96), edge, wide, 22)
		if state == "focus":
			box.draw_center = false
			box.shadow_size = 0
		card.add_theme_stylebox_override(state, box)
	if card.is_inside_tree():
		card.create_tween().tween_property(card, "scale", Vector2(grown, grown), 0.16).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)


static func _box(fill: Color, edge: Color, wide: int, round: int) -> StyleBoxFlat:
	var box := StyleBoxFlat.new()
	box.bg_color = fill
	box.border_color = edge
	box.set_border_width_all(wide)
	box.set_corner_radius_all(round)
	box.shadow_color = Color(0.62, 0.42, 0.58, 0.16)
	box.shadow_size = 12
	box.shadow_offset = Vector2(0.0, 5.0)
	return box


## Konuşma balonu; ucu solda, konuşanın ağzına bakar.
class Bubble extends PanelContainer:
	## Tek satırlık yazının en çok eni ve yazının iki yanındaki boşluk.
	const MOST := 226.0
	const SIDES := 36.0

	var words := Ui.label("", 19, Ui.INK, true)

	func _init() -> void:
		mouse_filter = Control.MOUSE_FILTER_IGNORE
		var box := WhoMenu._box(Color.WHITE, Ui.EDGE, 3, 20)
		box.content_margin_left = SIDES / 2.0
		box.content_margin_right = SIDES / 2.0
		box.content_margin_top = 10.0
		box.content_margin_bottom = 12.0
		add_theme_stylebox_override("panel", box)
		words.auto_translate_mode = Node.AUTO_TRANSLATE_MODE_DISABLED
		words.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		words.add_theme_constant_override("line_spacing", -4)
		add_child(words)

	## Balon yazıya göre daralır; uzun cümle, iki satırı en denk olacak yerden bölünür.
	func fit(text: String, room := INF) -> void:
		words.text = text
		if _wide(text) > minf(MOST, room - SIDES):
			var best := INF
			for i in text.length():
				if text[i] != " ":
					continue
				var longer := maxf(_wide(text.left(i)), _wide(text.substr(i + 1)))
				if longer < best:
					best = longer
					words.text = text.left(i) + "\n" + text.substr(i + 1)
		reset_size()
		pivot_offset = Vector2(-20.0, size.y / 2.0 + 15.0)
		queue_redraw()

	func _wide(text: String) -> float:
		return words.get_theme_font("font").get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, words.get_theme_font_size("font_size")).x

	func _draw() -> void:
		var middle := size.y / 2.0
		var tip := Vector2(-20.0, middle + 15.0)
		draw_colored_polygon(PackedVector2Array([Vector2(4.0, middle - 9.0), tip, Vector2(4.0, middle + 9.0)]), Color.WHITE)
		draw_polyline(PackedVector2Array([Vector2(1.6, middle - 9.0), tip, Vector2(1.6, middle + 9.0)]), Ui.EDGE, 3.0, true)


## Seçili takımın köşesindeki nane yeşili onay.
class Tick extends Control:
	func _init() -> void:
		size = Vector2(26, 26)
		mouse_filter = Control.MOUSE_FILTER_IGNORE

	func _draw() -> void:
		draw_circle(Vector2(13, 13), 15.0, Color.WHITE, true, -1.0, true)
		draw_circle(Vector2(13, 13), 12.5, Ui.MINT, true, -1.0, true)
		draw_polyline(PackedVector2Array([Vector2(7.5, 13.5), Vector2(11.5, 17.5), Vector2(19.0, 9.0)]), Color.WHITE, 3.4, true)
