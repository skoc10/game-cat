class_name UiIcon
extends Control
## Menülerin elle çizilmiş küçük resimleri: dolabın bölümleri, kilit, düğme, zar, askı, kalp, pati, yıldız, ev, çiçek…
##
## Hepsi yumuşak köşeli çokgenlerden oluşur; önce koyu kenarları, sonra içleri boyanır. Resim dosyası gerekmez, her
## boyda keskin durur. Ölçüler -1 ile 1 arasındadır, +y aşağıdır.
##
## Bir resmin bütün çokgenleri tek ağda birleşir ve saklanır: menüler yüzlerce resim gösterir, her parçayı her karede ayrı
## ayrı çizmek tarayıcıyı ve telefonu yorar.

const INK := Color(0.42, 0.25, 0.33)
const PINK := Color(1.0, 0.62, 0.73)
const MILK := Color(1.0, 0.985, 0.97)
const GOLD := Color(1.0, 0.80, 0.38)
const LILAC := Color(0.78, 0.70, 0.98)

## Kenarlar pürüzsüz dursun diye dışarı doğru saydamlaşan ince geçiş (piksel); ince çizgide enine göre daralır.
const FEATHER := 1.25

static var _textures: Dictionary[String, Texture2D] = {}
static var _meshes: Dictionary[String, ArrayMesh] = {}

var kind: StringName = &"heart":
	set(value):
		kind = value
		queue_redraw()
var tint := PINK:
	set(value):
		tint = value
		queue_redraw()


static func make(what: StringName, size: float, color := PINK) -> UiIcon:
	var made := UiIcon.new()
	made.kind = what
	made.tint = color
	made.custom_minimum_size = Vector2(size, size)
	made.mouse_filter = Control.MOUSE_FILTER_IGNORE
	made.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	made.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	return made


func _draw() -> void:
	paint(self, kind, size / 2.0, minf(size.x, size.y) / 2.0, tint)


## Aynı resim, düğmelerin ve kaydırma çubuklarının isteyebileceği bir doku olarak; her ekran sıklığında keskindir.
static func texture(what: StringName, size: float, color := PINK) -> Texture2D:
	var key := "%s %d %s" % [what, roundi(size), color.to_html()]
	if not _textures.has(key):
		_textures[key] = DPITexture.create_from_string(_svg(what, size, color))
	return _textures[key]


static func _svg(what: StringName, size: float, color: Color) -> String:
	var radius := size / 2.0 * 0.90
	var body := ""
	for layer: Array in _layers(what, color):
		for outlined: bool in [true, false] if layer[0] else [false]:
			for part: Array in layer[1]:
				var points: PackedStringArray = []
				for point: Vector2 in part[0]:
					points.append("%.2f,%.2f" % [size / 2.0 + point.x * radius, size / 2.0 + point.y * radius])
				var paint := 'fill="none" stroke="#%s" stroke-width="%.2f" stroke-linejoin="round"' % [INK.to_html(false), maxf(radius * 0.20, 1.5)] if outlined else 'fill="#%s"' % (part[1] as Color).to_html(false)
				body += '<polygon points="%s" %s/>' % [" ".join(points), paint]
	return '<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d">%s</svg>' % [roundi(size), roundi(size), body]


## Resmi verilen yere çizer; canvas'ın _draw'ı içinden çağrılır. Kenar çizgisi olmayan sade biçim için ink saydam verilir.
## fade bütün resmin saydamlığıdır.
static func paint(canvas: CanvasItem, what: StringName, center: Vector2, radius: float, color := PINK, ink := INK, fade := 1.0) -> void:
	# Yeri daha belli olmamış simge.
	if radius <= 0.0:
		return
	# Ağlar tam sayı boylarda saklanır, aradaki boylar küçültülerek çizilir.
	var place := Transform2D(0.0, Vector2.ONE * radius / ceilf(radius), 0.0, center)
	canvas.draw_mesh(_mesh(what, ceilf(radius), color, ink), null, place, Color(1.0, 1.0, 1.0, fade))


## Sade biçimlerden bir desen: kaç tane olursa olsun tek çizim. places her biçimin yerleridir.
##
## draw_multimesh burada kullanılmaz: tarayıcı sürümünün çizim motoru ondan sonra bazı 3B eşyaları çizmiyor (Godot 4.7).
static func scatter(canvas: CanvasItem, places: Dictionary[StringName, PackedVector2Array], radius: float, color: Color) -> void:
	var points := PackedVector2Array()
	var colors := PackedColorArray()
	for what in places:
		var one := _cut(_layers(what, color), radius, Color.TRANSPARENT)
		for at in places[what]:
			points.append_array(Transform2D(0.0, at) * (one[0] as PackedVector2Array))
			colors.append_array(one[1])
	_paint_own(canvas, points, colors)


## Verilen [çokgen, renk] parçalarını sırayla, tek çizimde boyar.
static func paint_shapes(canvas: CanvasItem, parts: Array) -> void:
	var made := _cut([[false, parts]], 1.0, Color.TRANSPARENT)
	_paint_own(canvas, made[0], made[1])


## Bir kez kurulan, yalnız bu canvas'a ait ağ. Çizim komutu ağı ayakta tutmaz, canvas tutar.
static func _paint_own(canvas: CanvasItem, points: PackedVector2Array, colors: PackedColorArray) -> void:
	if points.is_empty():
		return
	var made := _weld(points, colors)
	canvas.set_meta(&"painted", made)
	canvas.draw_mesh(made, null)


static func _mesh(what: StringName, radius: float, color: Color, ink: Color) -> ArrayMesh:
	var key := "%s %d %s %s" % [what, roundi(radius), color.to_html(), ink.to_html()]
	if not _meshes.has(key):
		var made := _cut(_layers(what, color), radius, ink)
		_meshes[key] = _weld(made[0], made[1])
	return _meshes[key]


static func _weld(points: PackedVector2Array, colors: PackedColorArray) -> ArrayMesh:
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = points
	arrays[Mesh.ARRAY_COLOR] = colors
	var made := ArrayMesh.new()
	made.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	return made


## Katmanları üçgenlere böler: kenarlı katmanda önce bütün parçaların genişletilmiş koyu hâli, sonra içleri.
## [köşeler, renkleri]; her üç köşe bir üçgendir.
static func _cut(layers: Array, radius: float, ink: Color) -> Array:
	var points := PackedVector2Array()
	var colors := PackedColorArray()
	for layer: Array in layers:
		if layer[0] and ink.a > 0.0:
			for part: Array in layer[1]:
				points.append_array(_triangles(part[0], radius, maxf(radius * 0.20, 1.5), ink, colors))
		for part: Array in layer[1]:
			points.append_array(_triangles(part[0], radius, 1.0, part[1], colors))
	return [points, colors]


## Bir çokgenin üçgenleri; renkleri colors'a eklenir. Çokgen, çevresinde width kalınlığında bir çizgi varmış gibi genişler.
static func _triangles(shape: PackedVector2Array, radius: float, width: float, color: Color, colors: PackedColorArray) -> PackedVector2Array:
	var line: PackedVector2Array = []
	for point in shape:
		# Üst üste binen noktalar kenarda diken çıkarır.
		if line.is_empty() or line[-1].distance_to(point * radius) > radius * 0.02:
			line.append(point * radius)
	if line[-1].distance_to(line[0]) <= radius * 0.02:
		line.remove_at(line.size() - 1)
	var feather := minf(FEATHER, width * 0.625)
	var grow := (width - feather) / 2.0 + 0.06
	var outward := -1.0 if Geometry2D.is_polygon_clockwise(line) else 1.0
	var solid: PackedVector2Array = []
	var edge: PackedVector2Array = []
	for i in line.size():
		var before := (line[i] - line[i - 1]).normalized().orthogonal() * outward
		var after := (line[(i + 1) % line.size()] - line[i]).normalized().orthogonal() * outward
		var away := (before + after).normalized()
		# Sivri köşede uzayan uç sınırlanır.
		away /= maxf(away.dot(before), 0.6)
		solid.append(line[i] + away * grow)
		edge.append(line[i] + away * (grow + feather))
	var made: PackedVector2Array = []
	for i in Geometry2D.triangulate_polygon(line):
		made.append(solid[i])
		colors.append(color)
	var clear := Color(color, 0.0)
	for i in line.size():
		var next := (i + 1) % line.size()
		made.append_array([solid[i], edge[i], solid[next], solid[next], edge[i], edge[next]])
		colors.append_array([color, clear, color, color, clear, clear])
	return made


# --- Biçimler ---

static func oval(at: Vector2, radii: Vector2, turn := 0.0, points := 22) -> PackedVector2Array:
	var line: PackedVector2Array = []
	for i in points:
		line.append(at + (Vector2.from_angle(TAU * i / points) * radii).rotated(turn))
	return line


## Çokgenin köşelerini yuvarlatır.
static func soft(corners: PackedVector2Array, round_by: float) -> PackedVector2Array:
	var line: PackedVector2Array = []
	for i in corners.size():
		var corner := corners[i]
		var before := corners[i - 1] - corner
		var ahead := corners[(i + 1) % corners.size()] - corner
		before = before.limit_length(minf(round_by, before.length() * 0.5))
		ahead = ahead.limit_length(minf(round_by, ahead.length() * 0.5))
		for k in 6:
			var t := k / 5.0
			line.append(corner + before * (1.0 - t) * (1.0 - t) + ahead * t * t)
	return line


static func box(at: Vector2, half: Vector2, round_by: float) -> PackedVector2Array:
	return soft([at - half, at + Vector2(half.x, -half.y), at + half, at + Vector2(-half.x, half.y)], round_by)


## Alt ucu da yuvarlak, tombul kalp.
static func heart(at := Vector2.ZERO, size := 1.0, points := 32) -> PackedVector2Array:
	var line: PackedVector2Array = []
	for i in points:
		var t := TAU * i / points
		line.append(Vector2(16.0 * pow(sin(t), 3.0), 1.0 - (12.5 * cos(t) - 5.0 * cos(2.0 * t) - 2.0 * cos(3.0 * t) - 0.6 * cos(4.0 * t))))
	line = Geometry2D.offset_polygon(Geometry2D.offset_polygon(line, -3.6, Geometry2D.JOIN_ROUND)[0], 3.6, Geometry2D.JOIN_ROUND)[0]
	for i in line.size():
		line[i] = at + line[i] * size / 16.0
	return line


static func star(at := Vector2.ZERO, size := 1.0, turn := 0.0) -> PackedVector2Array:
	var corners: PackedVector2Array = []
	for i in 10:
		corners.append(at + Vector2.from_angle(-PI / 2.0 + turn + PI * i / 5.0) * size * (1.0 if i % 2 == 0 else 0.56))
	return soft(corners, size * 0.34)


## Uçları yuvarlak kalın çizgi.
static func rope(path: PackedVector2Array, half: float) -> PackedVector2Array:
	# Yuvarlak uçların sıklığı birime göre seçilir; küçük ölçüde köşeli kalmasınlar diye büyütülüp küçültülür.
	var line := Geometry2D.offset_polyline(Transform2D.IDENTITY.scaled(Vector2(60, 60)) * path, half * 60.0, Geometry2D.JOIN_ROUND, Geometry2D.END_ROUND)[0]
	return Transform2D.IDENTITY.scaled(Vector2.ONE / 60.0) * line


## İki düğümü (-1, 1) olan yumuşak fiyonk ve ortasındaki düğüm.
static func _bow(at: Vector2, size: float, color: Color) -> Array:
	var parts := []
	for side: float in [-1.0, 1.0]:
		var loop := PackedVector2Array([Vector2(0.0, 0.0), Vector2(0.95 * side, -0.62), Vector2(1.0 * side, 0.62)])
		for i in 3:
			loop[i] = at + loop[i] * size
		if side < 0.0:
			loop.reverse()
		parts.append([soft(loop, size * 0.42), color])
	parts.append([oval(at, Vector2(0.24, 0.27) * size), color.lightened(0.25)])
	return parts


## [kenarlı mı, [[çokgen, renk], ...]] katmanları.
static func _layers(what: StringName, color: Color) -> Array:
	var pale := color.lerp(MILK, 0.60)
	match what:
		&"coat":
			var ears := [soft([Vector2(-0.80, -0.10), Vector2(-0.74, -0.98), Vector2(-0.10, -0.58)], 0.22), soft([Vector2(0.10, -0.58), Vector2(0.74, -0.98), Vector2(0.80, -0.10)], 0.22)]
			return [
				[true, [[ears[0], color], [ears[1], color], [oval(Vector2(0.0, 0.14), Vector2(0.88, 0.70)), color]]],
				[false, [[oval(Vector2(0.0, 0.42), Vector2(0.42, 0.30)), MILK], [oval(Vector2(-0.38, 0.10), Vector2(0.11, 0.15)), INK], [oval(Vector2(0.38, 0.10), Vector2(0.11, 0.15)), INK],
					[oval(Vector2(-0.35, 0.05), Vector2(0.04, 0.05)), MILK], [oval(Vector2(0.41, 0.05), Vector2(0.04, 0.05)), MILK], [oval(Vector2(0.0, 0.29), Vector2(0.09, 0.06)), PINK.darkened(0.12)],
					[rope([Vector2(-0.20, 0.43), Vector2(-0.15, 0.50), Vector2(-0.07, 0.51), Vector2(0.0, 0.43), Vector2(0.07, 0.51), Vector2(0.15, 0.50), Vector2(0.20, 0.43)], 0.035), INK],
					[oval(Vector2(-0.62, 0.34), Vector2(0.13, 0.09)), PINK], [oval(Vector2(0.62, 0.34), Vector2(0.13, 0.09)), PINK]]],
			]
		&"eyes":
			return [
				[true, [[oval(Vector2(0.0, 0.10), Vector2(0.90, 0.78)), MILK]]],
				[false, [[oval(Vector2(0.0, 0.14), Vector2(0.60, 0.66)), color], [oval(Vector2(0.0, 0.42), Vector2(0.42, 0.32)), color.lightened(0.45)], [oval(Vector2(0.0, 0.10), Vector2(0.34, 0.42)), INK],
					[oval(Vector2(0.16, -0.12), Vector2(0.17, 0.19)), Color.WHITE], [oval(Vector2(-0.16, 0.34), Vector2(0.09, 0.10)), Color.WHITE],
					[rope([Vector2(-0.86, -0.30), Vector2(-0.98, -0.56)], 0.055), INK], [rope([Vector2(-0.50, -0.58), Vector2(-0.56, -0.88)], 0.055), INK],
					[rope([Vector2(0.86, -0.30), Vector2(0.98, -0.56)], 0.055), INK], [rope([Vector2(0.50, -0.58), Vector2(0.56, -0.88)], 0.055), INK]]],
			]
		&"hat":
			return [
				[true, [[soft([Vector2(-0.80, 0.46), Vector2(-0.80, -0.30), Vector2(-0.34, -0.62), Vector2(0.34, -0.62), Vector2(0.80, -0.30), Vector2(0.80, 0.46)], 0.42), color],
					[box(Vector2(0.0, 0.54), Vector2(0.94, 0.27), 0.25), pale], [oval(Vector2(0.0, -0.70), Vector2(0.30, 0.28)), MILK]]],
				[false, [[heart(Vector2(0.0, -0.02), 0.26), MILK], [rope([Vector2(-0.48, 0.44), Vector2(-0.48, 0.64)], 0.035), color], [rope([Vector2(-0.16, 0.44), Vector2(-0.16, 0.64)], 0.035), color],
					[rope([Vector2(0.16, 0.44), Vector2(0.16, 0.64)], 0.035), color], [rope([Vector2(0.48, 0.44), Vector2(0.48, 0.64)], 0.035), color]]],
			]
		&"neck":
			return [
				[true, [[oval(Vector2(0.0, 0.50), Vector2(0.38, 0.38)), GOLD]]],
				[false, [[oval(Vector2(0.0, 0.60), Vector2(0.09, 0.09)), INK], [rope([Vector2(0.0, 0.62), Vector2(0.0, 0.84)], 0.035), INK], [oval(Vector2(-0.14, 0.40), Vector2(0.08, 0.06), -0.6), MILK]]],
				[true, _bow(Vector2(0.0, -0.22), 0.96, color)],
			]
		&"clothes":
			return [
				[true, [[soft([Vector2(-0.32, -0.74), Vector2(0.32, -0.74), Vector2(0.96, -0.34), Vector2(0.74, 0.12), Vector2(0.50, 0.02), Vector2(0.50, 0.82), Vector2(-0.50, 0.82), Vector2(-0.50, 0.02),
					Vector2(-0.74, 0.12), Vector2(-0.96, -0.34)], 0.18), color]]],
				[false, [[oval(Vector2(0.0, -0.74), Vector2(0.27, 0.17)), pale], [heart(Vector2(0.0, 0.18), 0.32), MILK]]],
			]
		&"glasses":
			return [
				[true, [[rope([Vector2(-0.96, -0.24), Vector2(-0.80, -0.06)], 0.07), color], [rope([Vector2(0.96, -0.24), Vector2(0.80, -0.06)], 0.07), color],
					[rope([Vector2(-0.16, -0.02), Vector2(0.0, -0.10), Vector2(0.16, -0.02)], 0.07), color], [heart(Vector2(-0.49, 0.08), 0.50), color], [heart(Vector2(0.49, 0.08), 0.50), color]]],
				[false, [[heart(Vector2(-0.49, 0.06), 0.33), pale], [heart(Vector2(0.49, 0.06), 0.33), pale], [oval(Vector2(-0.62, -0.04), Vector2(0.08, 0.05), -0.7), Color.WHITE],
					[oval(Vector2(0.36, -0.04), Vector2(0.08, 0.05), -0.7), Color.WHITE]]],
			]
		&"back":
			var feathers := []
			for side: float in [-1.0, 1.0]:
				feathers.append([oval(Vector2(0.36 * side, 0.36), Vector2(0.32, 0.17), 0.35 * side), pale])
				feathers.append([oval(Vector2(0.48 * side, 0.04), Vector2(0.44, 0.20), -0.12 * side), pale.lerp(MILK, 0.5)])
				feathers.append([oval(Vector2(0.52 * side, -0.32), Vector2(0.50, 0.24), -0.55 * side), MILK])
			return [[true, feathers], [true, [[heart(Vector2(0.0, 0.12), 0.24), color]]]]
		&"tail":
			# Ucu kıvrılan "S" biçiminde bir kuyruk
			var path := Curve2D.new()
			for bend: Array in [[-0.62, 0.70, 0.0, 0.0], [0.10, 0.46, 0.34, -0.16], [0.10, -0.24, -0.10, -0.26], [0.34, -0.72, 0.24, -0.02], [0.66, -0.42, 0.02, 0.16]]:
				path.add_point(Vector2(bend[0], bend[1]), -Vector2(bend[2], bend[3]), Vector2(bend[2], bend[3]))
			var line := path.tessellate(4, 3.0)
			return [[true, [[rope(line, 0.20), color]]], [false, [[rope(line.slice(line.size() * 3 / 4), 0.20), MILK]]], [true, _bow(Vector2(0.14, 0.06), 0.44, PINK.darkened(0.06))]]
		&"paws", &"paw":
			var pads := [[soft([Vector2(-0.62, 0.84), Vector2(-0.34, 0.02), Vector2(0.34, 0.02), Vector2(0.62, 0.84), Vector2(0.0, 0.70)], 0.36), color]]
			for toe: Array in [[-0.70, -0.06, -0.35], [-0.27, -0.56, -0.12], [0.27, -0.56, 0.12], [0.70, -0.06, 0.35]]:
				pads.append([oval(Vector2(toe[0], toe[1]), Vector2(0.20, 0.26), toe[2]), color])
			return [[true, pads]]
		&"star":
			return [[true, [[star(Vector2(0.0, 0.06), 0.98), color]]]]
		&"lock":
			var arch: PackedVector2Array = []
			for i in 13:
				arch.append(Vector2(0.0, -0.18) + Vector2.from_angle(PI + PI * i / 12.0) * Vector2(0.42, 0.50))
			arch.insert(0, Vector2(-0.42, 0.10))
			arch.append(Vector2(0.42, 0.10))
			return [[true, [[rope(arch, 0.12), pale]]], [true, [[box(Vector2(0.0, 0.38), Vector2(0.72, 0.52), 0.28), color]]], [false, [[heart(Vector2(0.0, 0.36), 0.27), INK]]]]
		&"button":
			var holes := []
			for at: Vector2 in [Vector2(-0.22, -0.22), Vector2(0.22, -0.22), Vector2(-0.22, 0.22), Vector2(0.22, 0.22)]:
				holes.append([oval(at, Vector2(0.11, 0.11), 0.0, 12), INK])
			return [[true, [[oval(Vector2.ZERO, Vector2(0.88, 0.88), 0.0, 30), color]]], [false, [[oval(Vector2.ZERO, Vector2(0.62, 0.62), 0.0, 26), color.lightened(0.35)]] + holes]]
		&"dice":
			var turn := 0.20
			var side: PackedVector2Array = []
			for point in box(Vector2.ZERO, Vector2(0.72, 0.72), 0.32):
				side.append(point.rotated(turn))
			var dots := []
			for at: Vector2 in [Vector2(-0.34, -0.34), Vector2(0.34, 0.34), Vector2(0.34, -0.34), Vector2(-0.34, 0.34), Vector2.ZERO]:
				dots.append([heart(at.rotated(turn), 0.17, 16), color])
			return [[true, [[side, MILK]]], [false, dots]]
		&"hanger":
			var hook: PackedVector2Array = [Vector2(-0.18, -0.62)]
			for i in 9:
				hook.append(Vector2(0.0, -0.62) + Vector2.from_angle(PI + 1.25 * PI * i / 8.0) * 0.20)
			hook.append(Vector2(0.0, -0.18))
			return [[true, [[rope(hook, 0.07), color], [rope([Vector2(-0.86, 0.46), Vector2(0.0, -0.10), Vector2(0.86, 0.46), Vector2(-0.86, 0.46)], 0.10), color]]]]
		&"play":
			return [[true, [[soft([Vector2(-0.56, -0.80), Vector2(0.92, 0.0), Vector2(-0.56, 0.80)], 0.46), color]]], [false, [[oval(Vector2(-0.30, -0.30), Vector2(0.09, 0.17), 0.3), MILK]]]]
		&"home":
			return [
				[true, [[box(Vector2(0.0, 0.36), Vector2(0.64, 0.50), 0.18), MILK], [soft([Vector2(-1.02, 0.08), Vector2(0.0, -0.98), Vector2(1.02, 0.08)], 0.26), color]]],
				[false, [[heart(Vector2(0.0, 0.46), 0.30), color]]],
			]
		&"flower":
			var petals := []
			for i in 6:
				petals.append([oval(Vector2.from_angle(TAU * i / 6.0 - PI / 2.0) * 0.56, Vector2(0.38, 0.38)), color])
			return [[true, petals], [false, [[oval(Vector2.ZERO, Vector2(0.44, 0.44)), color], [oval(Vector2.ZERO, Vector2(0.30, 0.30)), GOLD]]]]
		&"broom":
			var straws := []
			for x: float in [-0.30, 0.0, 0.30]:
				straws.append([rope([Vector2(-0.30 + x * 0.45, 0.34 + x * 0.1), Vector2(-0.36 + x * 0.9, 0.76)], 0.03), INK])
			return [[true, [[rope([Vector2(-0.18, 0.02), Vector2(0.66, -0.86)], 0.09), pale], [soft([Vector2(-0.34, -0.16), Vector2(0.10, 0.20), Vector2(0.10, 0.92), Vector2(-0.94, 0.86)], 0.24), color]]], [false, straws]]
		&"moon":
			# İki çemberin kesiştiği yerde biter; taşan uç kendini keser ve boyanmaz.
			var arc: PackedVector2Array = []
			for i in 25:
				arc.append(Vector2.from_angle(0.285 * PI + 1.43 * PI * i / 24.0) * 0.92)
			for i in 19:
				arc.append(Vector2(0.44, 0.0) + Vector2.from_angle(1.555 * PI - 1.11 * PI * i / 18.0) * 0.72)
			return [[true, [[arc, color]]], [false, [[star(Vector2(0.52, -0.06), 0.30), GOLD]]]]
		&"note":
			return [[true, [[rope([Vector2(-0.34, 0.56), Vector2(-0.34, -0.66), Vector2(0.56, -0.84), Vector2(0.56, 0.36)], 0.09), color], [oval(Vector2(-0.54, 0.58), Vector2(0.30, 0.23), -0.3), color],
				[oval(Vector2(0.36, 0.38), Vector2(0.30, 0.23), -0.3), color]]]]
		&"friends":
			var heads := []
			for side: float in [-1.0, 1.0]:
				heads.append([oval(Vector2(0.46 * side, 0.72), Vector2(0.46, 0.30)), color if side < 0.0 else LILAC])
				heads.append([oval(Vector2(0.46 * side, -0.02), Vector2(0.40, 0.42)), Color(1.0, 0.89, 0.80)])
			return [[true, heads], [false, [[heart(Vector2(0.0, -0.66), 0.28), color], [oval(Vector2(-0.58, 0.0), Vector2(0.05, 0.07), 0.0, 10), INK], [oval(Vector2(-0.32, 0.0), Vector2(0.05, 0.07), 0.0, 10), INK],
				[oval(Vector2(0.32, 0.0), Vector2(0.05, 0.07), 0.0, 10), INK], [oval(Vector2(0.58, 0.0), Vector2(0.05, 0.07), 0.0, 10), INK]]]]
		&"plus":
			return [[false, [[rope([Vector2(-0.56, 0.0), Vector2(0.56, 0.0)], 0.17), color], [rope([Vector2(0.0, -0.56), Vector2(0.0, 0.56)], 0.17), color]]]]
		&"check":
			return [[true, [[heart(Vector2(0.0, 0.0), 0.98), color]]], [false, [[rope([Vector2(-0.34, 0.02), Vector2(-0.08, 0.28), Vector2(0.38, -0.24)], 0.10), MILK]]]]
		&"list":
			# Kalpli görev defteri
			var rows := []
			for y: float in [-0.20, 0.16, 0.52]:
				rows.append([heart(Vector2(-0.31, y), 0.12, 14), color])
				rows.append([rope([Vector2(-0.06, y), Vector2(0.36, y)], 0.055), INK.lerp(MILK, 0.35)])
			return [[true, [[box(Vector2(0.0, 0.08), Vector2(0.74, 0.86), 0.26), color]]], [false, [[box(Vector2(0.0, 0.14), Vector2(0.56, 0.66), 0.16), MILK]] + rows], [true, [[box(Vector2(0.0, -0.78), Vector2(0.34, 0.16), 0.14), GOLD]]]]
		&"findik":
			# Fare Fındık: iri kulaklar, ak yanaklar, başında yapraklı bir fındık
			var round_ears := []
			var inner := []
			var cheeks := [[oval(Vector2(0.0, 0.10), Vector2(0.13, 0.36)), MILK], [oval(Vector2(0.0, 0.70), Vector2(0.34, 0.17)), MILK]]
			var eyes := []
			for side: float in [-1.0, 1.0]:
				round_ears.append([oval(Vector2(0.64 * side, -0.42), Vector2(0.35, 0.36)), color])
				inner.append([oval(Vector2(0.65 * side, -0.41), Vector2(0.22, 0.23)), PINK])
				cheeks.append([oval(Vector2(0.31 * side, 0.60), Vector2(0.42, 0.27), -0.18 * side), MILK])
				eyes.append([oval(Vector2(0.35 * side, 0.18), Vector2(0.16, 0.21)), INK.darkened(0.35)])
				eyes.append([oval(Vector2(0.35 * side - 0.05, 0.10), Vector2(0.065, 0.08), 0.0, 12), MILK])
				eyes.append([oval(Vector2(0.62 * side, 0.46), Vector2(0.12, 0.08)), PINK])
			var leaves := Color(0.66, 0.85, 0.55)
			return [
				[true, round_ears], [false, inner], [true, [[oval(Vector2(0.0, 0.27), Vector2(0.82, 0.64)), color]]], [false, cheeks + eyes],
				[true, [[oval(Vector2(0.0, -0.64), Vector2(0.25, 0.27)), Color(0.80, 0.47, 0.25)]]], [false, [[oval(Vector2(-0.08, -0.74), Vector2(0.06, 0.07), 0.0, 12), Color(1.0, 0.86, 0.70)]]],
				[true, [[soft([Vector2(-0.58, -0.24), Vector2(-0.30, -0.50), Vector2(0.0, -0.44), Vector2(0.30, -0.50), Vector2(0.58, -0.24), Vector2(0.46, -0.10), Vector2(0.27, -0.27), Vector2(0.12, -0.10), Vector2(0.0, -0.26), Vector2(-0.12, -0.10), Vector2(-0.27, -0.27), Vector2(-0.46, -0.10)], 0.10), leaves]]],
				[false, [[oval(Vector2(0.0, 0.41), Vector2(0.10, 0.075)), PINK.darkened(0.16)],
					[rope([Vector2(-0.16, 0.56), Vector2(-0.08, 0.62), Vector2(0.0, 0.54), Vector2(0.08, 0.62), Vector2(0.16, 0.56)], 0.032), INK]]],
			]
		&"pin":
			var drop: PackedVector2Array = []
			for i in 25:
				drop.append(Vector2(0.0, -0.24) + Vector2.from_angle(0.84 * PI + 1.32 * PI * i / 24.0) * 0.70)
			drop.append(Vector2(0.10, 0.84))
			drop.append(Vector2(-0.10, 0.84))
			return [[true, [[drop, color]]], [false, [[heart(Vector2(0.0, -0.26), 0.40), MILK]]]]
		&"sofa":
			var arms := []
			for side: float in [-1.0, 1.0]:
				arms.append([box(Vector2(0.72 * side, 0.26), Vector2(0.24, 0.40), 0.20), color.lightened(0.16)])
			return [
				[true, [[box(Vector2(-0.46, 0.80), Vector2(0.10, 0.12), 0.05), GOLD], [box(Vector2(0.46, 0.80), Vector2(0.10, 0.12), 0.05), GOLD], [box(Vector2(0.0, -0.10), Vector2(0.72, 0.60), 0.40), color]]],
				[true, [[box(Vector2(0.0, 0.42), Vector2(0.58, 0.26), 0.14), pale]] + arms], [false, [[heart(Vector2(0.0, -0.24), 0.26), MILK]]],
			]
		&"cake":
			return [
				[true, [[soft([Vector2(-0.58, 0.10), Vector2(0.58, 0.10), Vector2(0.42, 0.90), Vector2(-0.42, 0.90)], 0.18), GOLD]]],
				[true, [[oval(Vector2(0.0, 0.02), Vector2(0.80, 0.34)), color], [oval(Vector2(0.0, -0.30), Vector2(0.56, 0.32)), color], [oval(Vector2(0.0, -0.58), Vector2(0.30, 0.24)), color]]],
				[false, [[oval(Vector2(-0.34, -0.08), Vector2(0.14, 0.08), -0.4), MILK], [oval(Vector2(-0.16, -0.42), Vector2(0.10, 0.06), -0.4), MILK]]],
				[true, [[oval(Vector2(0.06, -0.80), Vector2(0.17, 0.17)), Color(0.92, 0.30, 0.38)]]],
			]
		&"duck":
			return [
				[true, [[soft([Vector2(0.48, 0.20), Vector2(1.0, -0.26), Vector2(0.88, 0.50)], 0.20), color], [oval(Vector2(0.06, 0.38), Vector2(0.80, 0.50)), color], [oval(Vector2(-0.28, -0.34), Vector2(0.48, 0.46)), color]]],
				[true, [[oval(Vector2(-0.80, -0.22), Vector2(0.22, 0.13)), Color(1.0, 0.60, 0.30)]]],
				[false, [[oval(Vector2(-0.44, -0.42), Vector2(0.07, 0.10)), INK], [oval(Vector2(-0.18, -0.16), Vector2(0.12, 0.08)), PINK], [oval(Vector2(0.24, 0.36), Vector2(0.38, 0.22), -0.25), color.lightened(0.45)]]],
			]
		&"key":
			return [
				[true, [[rope([Vector2(0.0, 0.0), Vector2(0.0, 0.84)], 0.13), color], [rope([Vector2(0.0, 0.50), Vector2(0.32, 0.50)], 0.11), color], [rope([Vector2(0.0, 0.82), Vector2(0.26, 0.82)], 0.11), color], [heart(Vector2(0.0, -0.40), 0.60), color]]],
				[false, [[heart(Vector2(0.0, -0.42), 0.28), INK.lerp(color, 0.25)]]],
			]
		&"trophy":
			var handles := []
			for side: float in [-1.0, 1.0]:
				handles.append([rope([Vector2(0.50 * side, -0.62), Vector2(0.86 * side, -0.56), Vector2(0.78 * side, -0.16), Vector2(0.40 * side, -0.02)], 0.08), color])
			return [
				[true, handles + [[box(Vector2(0.0, 0.40), Vector2(0.13, 0.30), 0.06), color]]], [true, [[box(Vector2(0.0, 0.76), Vector2(0.50, 0.17), 0.13), pale]]],
				[true, [[soft([Vector2(-0.60, -0.88), Vector2(0.60, -0.88), Vector2(0.48, -0.06), Vector2(0.14, 0.24), Vector2(-0.14, 0.24), Vector2(-0.48, -0.06)], 0.26), color]]],
				[false, [[star(Vector2(0.0, -0.40), 0.32), MILK]]],
			]
		&"cross":
			return [[false, [[rope([Vector2(-0.48, -0.48), Vector2(0.48, 0.48)], 0.17), color], [rope([Vector2(0.48, -0.48), Vector2(-0.48, 0.48)], 0.17), color]]]]
		&"pad_up", &"pad_down":
			# Oyun kolunun yön tuşu; basılacak ucu boyalı
			var tip := -1.0 if what == &"pad_up" else 1.0
			return [[true, [[box(Vector2.ZERO, Vector2(0.86, 0.32), 0.16), MILK], [box(Vector2.ZERO, Vector2(0.32, 0.86), 0.16), MILK]]], [false, [[box(Vector2(0.0, 0.56 * tip), Vector2(0.24, 0.24), 0.12), color]]]]
		&"none":
			return [[true, [[oval(Vector2.ZERO, Vector2(0.82, 0.82), 0.0, 30), MILK]]], [false, [[rope([Vector2(-0.50, 0.50), Vector2(0.50, -0.50)], 0.09), color]]]]
	return [[true, [[heart(), color]]]]
