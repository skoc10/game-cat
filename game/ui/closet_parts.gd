class_name ClosetParts
## Kedinin dolabıyla Fındık'ınkinin ortak parçaları: kalpli pano, çerçeveli önizleme, ikisi arasında geçilen düğmeler,
## kartların boyası. İki ekran aynı dolabın iki kapağı gibi görünür.

const GAP := 9
const RIGHT := Vector2(792, 624)
## Başlığın payı: iki ekranda da geçiş düğmeleri aynı yerde durur.
const TITLE_WIDE := 198.0
const DOOR := Vector2(112, 42)


## Ekranı örter, ortasına panoyu kurar. Dönen sıraya soldaki ve sağdaki yarısı konur.
static func board(menu: CanvasLayer) -> HBoxContainer:
	var cover := Ui.cover(Color(0.52, 0.24, 0.36, 0.58))
	cover.draw.connect(func() -> void: UiStyle.sprinkle(cover, Color(1.0, 0.86, 0.92, 0.16), 120.0, 20.0))
	menu.add_child(cover)
	var center := CenterContainer.new()
	center.set_anchors_preset(Control.PRESET_FULL_RECT)
	menu.add_child(center)
	var panel := PanelContainer.new()
	panel.theme = Ui.THEME
	panel.add_theme_stylebox_override("panel", UiStyle.shaded(UiStyle.box(Ui.BLUSH, 40, 6, Ui.MILK, 24.0), 0.34, 26, 10.0))
	center.add_child(panel)
	var pattern := Control.new()
	pattern.mouse_filter = Control.MOUSE_FILTER_IGNORE
	pattern.draw.connect(func() -> void: UiStyle.sprinkle(pattern, Color(Ui.PINK, 0.38)))
	panel.add_child(pattern)
	var halves := Ui.row(24)
	panel.add_child(halves)
	return halves


## Önizlemenin penceresi: arkada gökyüzü, önünde sahne, en önde saçılan kalpler ve beyaz çerçeve.
static func window(box: Control, sky: Control, stage: TextureRect, sparkles: UiSparkles) -> void:
	var frame := PanelContainer.new()
	frame.add_theme_stylebox_override("panel", UiStyle.box(Ui.PINK, 30))
	frame.clip_children = CanvasItem.CLIP_CHILDREN_AND_DRAW
	UiStyle.fill(box, frame)
	sky.mouse_filter = Control.MOUSE_FILTER_IGNORE
	stage.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	stage.mouse_filter = Control.MOUSE_FILTER_STOP
	stage.mouse_default_cursor_shape = Control.CURSOR_DRAG
	for part: Control in [sky, stage, sparkles]:
		frame.add_child(part)
	var edge := Panel.new()
	var line := UiStyle.box(Color.WHITE, 30, 5)
	line.draw_center = false
	edge.add_theme_stylebox_override("panel", line)
	edge.mouse_filter = Control.MOUSE_FILTER_IGNORE
	UiStyle.fill(box, edge)


## Verilen renkte açılan gökyüzü, tombul bulutlar, birkaç kalp ve yıldız. canvas'ın draw olayında çağrılır.
static func paint_sky(canvas: Control, tint: Color) -> void:
	var size := canvas.size
	var top := tint.lerp(Ui.MILK, 0.42)
	var low := Ui.PINK.lerp(Ui.MILK, 0.62)
	canvas.draw_polygon([Vector2.ZERO, Vector2(size.x, 0.0), size, Vector2(0.0, size.y)], [top, top, low, low])
	for ring: float in [0.62, 0.47, 0.32]:
		canvas.draw_circle(Vector2(size.x * 0.5, size.y * 0.46), size.x * ring, Color(1.0, 1.0, 1.0, 0.13), true, -1.0, true)
	for one: Array in [[&"heart", 0.13, 0.13, 11.0], [&"star", 0.85, 0.11, 12.0], [&"heart", 0.90, 0.40, 8.0], [&"star", 0.09, 0.46, 8.0], [&"star", 0.30, 0.07, 6.0], [&"heart", 0.68, 0.06, 7.0], [&"heart", 0.07, 0.66, 6.0], [&"star", 0.94, 0.64, 7.0]]:
		UiIcon.paint(canvas, one[0], Vector2(one[1], one[2]) * size, one[3], Color(1.0, 1.0, 1.0, 0.85), Color.TRANSPARENT)
	for puff: Array in [[0.00, 0.90, 0.17], [0.17, 0.97, 0.13], [0.34, 1.02, 0.12], [0.66, 1.02, 0.12], [0.83, 0.96, 0.13], [1.0, 0.88, 0.17]]:
		canvas.draw_circle(Vector2(puff[0], puff[1]) * size, puff[2] * size.x, Color(1.0, 1.0, 1.0, 0.80), true, -1.0, true)


## Sağ yarının üst sırası: başlık, iki dolap arasındaki geçiş, sayaçlar.
static func head(title: Label, doors: Control, counters: Control) -> HBoxContainer:
	var row := Ui.row(9)
	row.add_child(UiIcon.make(&"heart", 30.0, Ui.ROSE))
	title.custom_minimum_size.x = TITLE_WIDE
	row.add_child(title)
	row.add_child(doors)
	var gap := Control.new()
	gap.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	row.add_child(gap)
	counters.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	row.add_child(counters)
	return row


## Alt sıra: rastgele giydiren düğme solda, bitiren sağda.
static func foot(shuffle: Button, done: Button) -> HBoxContainer:
	var row := Ui.row(14)
	row.add_child(shuffle)
	var gap := Control.new()
	gap.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	row.add_child(gap)
	row.add_child(done)
	lead(shuffle, SIDE_RIGHT, done)
	lead(done, SIDE_LEFT, shuffle)
	return row


## Okla o yana basılınca hangi düğmeye gidileceği; söylenmezse motor en yakınını seçer.
static func lead(from: Control, side: Side, to: Control) -> void:
	from.set_focus_neighbor(side, from.get_path_to(to))


## "Kedi" ve "Fındık" düğmeleri; açık olanınki doludur, öbürüne basınca other çağrılır.
static func doors(on_findik: bool, other: Callable) -> HBoxContainer:
	var row := Ui.row(7)
	row.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	for one: Array in [[&"coat", "CLOSET_CAT", UiStyle.TINTS[&"coat"], false], [&"findik", "NAME_FINDIK", FindikMenu.TINT, true]]:
		var on: bool = one[3] == on_findik
		var door := Button.new()
		door.custom_minimum_size = DOOR
		var inside := Ui.row(6)
		inside.alignment = BoxContainer.ALIGNMENT_CENTER
		inside.mouse_filter = Control.MOUSE_FILTER_IGNORE
		UiStyle.fill(door, inside)
		inside.add_child(UiIcon.make(one[0], 30.0, one[2]))
		inside.add_child(Ui.label(one[1], 17, Ui.INK, true))
		UiStyle.paint_tab(door, one[2], on)
		if on:
			door.focus_mode = Control.FOCUS_NONE
			door.mouse_filter = Control.MOUSE_FILTER_IGNORE
		else:
			UiStyle.bounce(door)
			door.focus_entered.connect(func() -> void: Sfx.ui(&"menu_gez", -6.0))
			door.pressed.connect(func() -> void: Sfx.ui(&"menu_sec"))
			door.pressed.connect(other)
		row.add_child(door)
	return row


## Resmin altında adı yazan boş kart; resmi dönen ClosetPhoto'ya konur.
static func card(size: Vector2, tint: Color, title: String, font_size: int, what: Callable) -> Button:
	var made := Button.new()
	made.custom_minimum_size = size
	made.pressed.connect(what)
	made.focus_entered.connect(func() -> void: Sfx.ui(&"menu_gez", -8.0))
	UiStyle.bounce(made)
	var inside := Ui.column(2)
	inside.mouse_filter = Control.MOUSE_FILTER_IGNORE
	inside.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT, Control.PRESET_MODE_MINSIZE, 7)
	made.add_child(inside)
	var picture := ClosetPhoto.new()
	picture.size_flags_vertical = Control.SIZE_EXPAND_FILL
	picture.tint = tint
	inside.add_child(picture)
	made.set_meta(&"photo", picture)
	var words := Ui.label(title, font_size, Ui.INK)
	words.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	words.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
	inside.add_child(words)
	return made


## Kilitli kartın resmi soluktur; neyle açılacağı resmin alt kenarında yazar, köşesinde kilit durur.
static func lock(made: Button, icon: StringName, color: Color, condition: String, big: bool) -> void:
	var picture: ClosetPhoto = made.get_meta(&"photo")
	picture.faded = true
	var price := UiStyle.pill(icon, color, 14 if big else 12)
	(price.get_meta(&"words") as Label).text = condition
	UiStyle.pin(picture, price, 1.0, -3.0)
	corner(made, &"lock", 34.0 if big else 28.0, Ui.LILAC)


## Kartın sağ üst köşesine küçük bir rozet.
static func corner(made: Button, kind: StringName, size: float, color: Color) -> UiIcon:
	var badge := UiIcon.make(kind, size, color)
	badge.position = Vector2(made.custom_minimum_size.x - size - 6.0, 6.0)
	badge.size = Vector2(size, size)
	made.add_child(badge)
	return badge


## Giyilen parçanın kartı beyazlar, kenarı kalınlaşır, köşesine işaret konur.
static func mark(made: Button, tint: Color, on: bool) -> void:
	for state: String in ["normal", "hover", "pressed"]:
		var box := UiStyle.box(Color.WHITE if on or state == "hover" else Ui.MILK.lerp(tint, 0.10), 22, 4 if on else 2, Ui.ROSE.lerp(Ui.PINK, 0.25) if on else tint.lerp(Ui.MILK, 0.55))
		made.add_theme_stylebox_override(state, UiStyle.shaded(box, 0.10, 4, 3.0))
	made.add_theme_stylebox_override("focus", UiStyle.ring(24))
	if made.has_meta(&"badge"):
		(made.get_meta(&"badge") as Node).queue_free()
		made.remove_meta(&"badge")
	if on:
		made.set_meta(&"badge", corner(made, &"check", 28.0, Ui.ROSE))
