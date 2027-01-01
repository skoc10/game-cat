class_name UiStyle
## Menülerin biçimi: yuvarlak kutular, kabarık şeker düğmeler, kedi kulakları. Renkler Ui'dadır.

## Dolabın her bölümünün kendi şekeri.
const TINTS: Dictionary[StringName, Color] = {
	&"coat": Color(1.0, 0.73, 0.55), &"eyes": Color(0.52, 0.80, 1.0), &"hat": Color(1.0, 0.82, 0.42), &"neck": Color(1.0, 0.56, 0.68), &"clothes": Color(0.77, 0.68, 0.99),
	&"glasses": Color(0.52, 0.86, 0.73), &"back": Color(0.62, 0.78, 1.0), &"tail": Color(0.96, 0.70, 0.93), &"paws": Color(1.0, 0.62, 0.72),
}


static func box(color: Color, radius: int, border := 0, edge := Ui.MILK, margin := 0.0) -> StyleBoxFlat:
	var made := StyleBoxFlat.new()
	made.bg_color = color
	made.set_corner_radius_all(radius)
	made.corner_detail = 12
	made.set_border_width_all(border)
	made.border_color = edge
	made.set_content_margin_all(margin)
	return made


static func shaded(made: StyleBoxFlat, strength := 0.16, size := 14, drop := 6.0) -> StyleBoxFlat:
	made.shadow_color = Color(0.55, 0.20, 0.34, strength)
	made.shadow_size = size
	made.shadow_offset = Vector2(0.0, drop)
	return made


## Alt kenarı kalın, basınca çöken düğme.
static func candy(button: Button, color: Color, ink := Ui.MILK, radius := 20, margin := Vector2(18.0, 8.0)) -> void:
	for state: String in ["normal", "hover", "pressed", "hover_pressed"]:
		var down := state.contains("pressed")
		var made := box(color.lightened(0.14) if state == "hover" else color, radius, 0, color.darkened(0.17).lerp(Ui.ROSE, 0.12))
		made.border_width_bottom = 2 if down else 5
		made.expand_margin_top = -3.0 if down else 0.0
		made.content_margin_left = margin.x
		made.content_margin_right = margin.x
		made.content_margin_top = margin.y + (3.0 if down else 0.0)
		made.content_margin_bottom = margin.y + (2.0 if down else 5.0)
		button.add_theme_stylebox_override(state, made)
	button.add_theme_stylebox_override("focus", ring(radius + 3))
	for state: String in ["font_color", "font_hover_color", "font_focus_color", "font_pressed_color", "font_hover_pressed_color"]:
		button.add_theme_color_override(state, ink)


## Seçili düğmenin çevresindeki altın halka.
static func ring(radius: int, width := 4) -> StyleBoxFlat:
	var made := box(Color.WHITE, radius, width, Ui.GOLD)
	made.draw_center = false
	made.set_expand_margin_all(3.0)
	return made


## Kutunun üst kenarına iki kedi kulağı takar; kutunun arkasında dururlar, rengi değişince birlikte değişirler.
static func ears(owner: Control, size: float, inner := Ui.PINK) -> Control:
	var made := Control.new()
	made.show_behind_parent = true
	made.mouse_filter = Control.MOUSE_FILTER_IGNORE
	owner.add_child(made)
	owner.resized.connect(made.queue_redraw)
	made.draw.connect(func() -> void:
		var card := owner.get_theme_stylebox(&"panel") as StyleBoxFlat
		var middle := owner.size.x / 2.0 - made.position.x
		var away := minf(owner.size.x / 2.0 - size * 0.95, size * 5.2)
		var parts := []
		for side: float in [-1.0, 1.0]:
			var foot := Vector2(middle + away * side, size * 0.34 - made.position.y)
			var corners := PackedVector2Array([Vector2(-0.62, 0.0), Vector2(0.20 * side, -1.0), Vector2(0.62, 0.0)])
			for layer: Array in [[1.0, card.border_color], [1.0 - 2.4 * card.border_width_top / size, Color(card.bg_color, 1.0)], [0.50, inner]]:
				var shape := UiIcon.soft(corners, 0.34)
				for i in shape.size():
					shape[i] = foot + (shape[i] * layer[0] + Vector2(0.0, -0.34 * (1.0 - layer[0]))) * size
				parts.append([shape, layer[1]])
		UiIcon.paint_shapes(made, parts))
	return made


## Üstüne gelinen ya da seçili olan kart hafifçe büyür.
static func bounce(card: Button, by := 1.045) -> void:
	var grow := func(on: bool) -> void:
		card.pivot_offset = card.size / 2.0
		card.z_index = int(on)
		if card.is_inside_tree():
			card.create_tween().tween_property(card, "scale", Vector2.ONE * (by if on else 1.0), 0.16).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	card.mouse_entered.connect(grow.bind(true))
	card.focus_entered.connect(grow.bind(true))
	card.mouse_exited.connect(func() -> void: grow.call(card.has_focus()))
	card.focus_exited.connect(func() -> void: grow.call(card.is_hovered()))


static func fill(parent: Control, child: Control) -> void:
	child.set_anchors_preset(Control.PRESET_FULL_RECT)
	parent.add_child(child)


## Bir alanın üst (side 0) ya da alt (1) kenarının ortasına iliştirir.
static func pin(parent: Control, child: Control, side: float, away: float) -> void:
	child.anchor_left = 0.5
	child.anchor_right = 0.5
	child.anchor_top = side
	child.anchor_bottom = side
	child.offset_top = away
	child.offset_bottom = away
	child.grow_horizontal = Control.GROW_DIRECTION_BOTH
	child.grow_vertical = Control.GROW_DIRECTION_BEGIN if side > 0.5 else Control.GROW_DIRECTION_END
	parent.add_child(child)


## Bir alanın sol (corner 0) ya da sağ (1) üst köşesine iliştirir; ortadaki resmi örtmez.
static func pin_corner(parent: Control, child: Control, corner: float, away: Vector2) -> void:
	child.anchor_left = corner
	child.anchor_right = corner
	child.offset_left = away.x
	child.offset_right = away.x
	child.offset_top = away.y
	child.offset_bottom = away.y
	child.grow_horizontal = Control.GROW_DIRECTION_BEGIN if corner > 0.5 else Control.GROW_DIRECTION_END
	parent.add_child(child)


## Şeker renkli kaydırma çubuğu olan, yalnız aşağı yukarı kayan alan.
static func scroll() -> ScrollContainer:
	var made := ScrollContainer.new()
	made.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	made.follow_focus = true
	var bar := made.get_v_scroll_bar()
	bar.custom_minimum_size.x = 12.0
	bar.add_theme_stylebox_override("scroll", box(Color(1.0, 1.0, 1.0, 0.8), 6, 0, Ui.MILK, 6.0))
	for state: String in ["grabber", "grabber_highlight", "grabber_pressed"]:
		bar.add_theme_stylebox_override(state, box(Ui.ROSE if state == "grabber_pressed" else Ui.PINK.darkened(0.06), 6))
	return made


## Bir ekranın üstteki bölüm düğmesi: resmi ve adı. Rengini paint_tab verir.
static func tab(icon: StringName, title: String, tint: Color, tall := 68.0) -> Button:
	var made := Button.new()
	made.custom_minimum_size.y = tall
	made.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	made.pressed.connect(func() -> void: Sfx.ui(&"menu_sec"))
	made.focus_entered.connect(func() -> void: Sfx.ui(&"menu_gez", -6.0))
	var inside := Ui.column(1)
	inside.alignment = BoxContainer.ALIGNMENT_CENTER
	inside.mouse_filter = Control.MOUSE_FILTER_IGNORE
	fill(made, inside)
	inside.add_child(UiIcon.make(icon, 34.0, tint))
	var words := Ui.label(title, 14, Ui.INK, true)
	words.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	inside.add_child(words)
	made.set_meta(&"inside", inside)
	return made


## Açık bölümün düğmesi dolu, ötekiler soluk durur.
static func paint_tab(made: Button, tint: Color, on: bool) -> void:
	for state: String in ["normal", "hover", "pressed"]:
		var shape := box(tint.lerp(Ui.MILK, 0.35 if on else 0.90 if state == "normal" else 0.70), 20, 3, tint if on else tint.lerp(Ui.MILK, 0.55))
		if on:
			shaded(shape, 0.14, 5, 3.0)
		made.add_theme_stylebox_override(state, shape)
	made.add_theme_stylebox_override("focus", ring(22))


## Klavyedeki gibi kabarık duran tuş adı.
static func keycap(words: String, size := 15) -> Label:
	var made := Ui.label(words, size, Ui.INK, true)
	made.auto_translate_mode = Node.AUTO_TRANSLATE_MODE_DISABLED
	var shape := box(Ui.MILK, 9, 2, Ui.EDGE)
	shape.border_width_bottom = 4
	shape.content_margin_left = 9
	shape.content_margin_right = 9
	shape.content_margin_top = 0
	shape.content_margin_bottom = 3
	made.add_theme_stylebox_override("normal", shape)
	made.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN
	made.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	return made


## İkonlu düğme: resim solda, yazı sağda.
static func button(text: String, icon: StringName, what: Callable, color := Ui.ROSE, width := 0.0, size := 20) -> Button:
	var made := Ui.button("", what, width, size)
	candy(made, color)
	var inside := Ui.row(7)
	inside.alignment = BoxContainer.ALIGNMENT_CENTER
	inside.mouse_filter = Control.MOUSE_FILTER_IGNORE
	inside.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	inside.offset_bottom = -5.0
	if icon:
		inside.add_child(UiIcon.make(icon, size * 1.35, color.lerp(Ui.MILK, 0.35)))
	inside.add_child(Ui.label(text, size, Ui.MILK, true))
	made.add_child(inside)
	made.custom_minimum_size.y = size * 1.35 + 21.0
	return made


## Evin üstünde okunan kısa yazıların açık renkli zemini.
static func pill_box(side: float, top: float) -> StyleBoxFlat:
	var made := box(Color(Ui.PAPER, 0.90), 18, 2, Ui.EDGE)
	made.content_margin_left = side
	made.content_margin_right = side
	made.content_margin_top = top
	made.content_margin_bottom = top + 1.0
	return made


## İçinde ikon ve yazı olan küçük hap.
static func pill(icon: StringName, color: Color, size := 15) -> PanelContainer:
	var made := PanelContainer.new()
	var shape := box(Ui.MILK, 16, 2, color.lerp(Ui.MILK, 0.35))
	shape.content_margin_left = 9.0
	shape.content_margin_right = 12.0
	shape.content_margin_top = 3.0
	shape.content_margin_bottom = 3.0
	made.add_theme_stylebox_override("panel", shape)
	made.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var inside := Ui.row(5)
	made.add_child(inside)
	var sign := UiIcon.make(icon, size * 1.35, color)
	inside.add_child(sign)
	made.set_meta(&"icon", sign)
	var words := Ui.label("", size, Ui.INK)
	words.auto_translate_mode = Node.AUTO_TRANSLATE_MODE_DISABLED
	inside.add_child(words)
	made.set_meta(&"words", words)
	return made


## Pembe zeminde çapraz dizilmiş soluk kalpler ve patiler. canvas'ın draw olayında çağrılır.
static func sprinkle(canvas: Control, color: Color, step := 74.0, radius := 11.0) -> void:
	var places: Dictionary[StringName, PackedVector2Array] = {&"heart": [], &"paw": [], &"star": []}
	var row := 0
	var y := step * 0.35
	while y < canvas.size.y:
		var x := step * (0.30 if row % 2 == 0 else 0.80)
		var column := 0
		while x < canvas.size.x:
			var kind: StringName = [&"heart", &"paw", &"heart", &"star"][(column + row * 2) % 4]
			places[kind].append(Vector2(x, y))
			x += step
			column += 1
		y += step * 0.62
		row += 1
	UiIcon.scatter(canvas, places, radius, color)
