class_name ClosetPhoto
extends Control
## Dolap kartındaki küçük fotoğraf: köşeleri yuvarlak, zemini bölümün renginde. Resmi ClosetStudio çeker ve buraya koyar;
## gelene kadar yalnız zemini görünür.

const CORNER_STEPS := 6

var texture: Texture2D:
	set(value):
		texture = value
		queue_redraw()
var tint := Ui.PINK
var radius := 15.0
## Kilitli parçanın resmi soluk durur.
var faded := false


func _init() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE


func _draw() -> void:
	var points := _outline()
	var top := tint.lerp(Ui.MILK, 0.45)
	var low := tint.lerp(Ui.MILK, 0.80)
	var colors := PackedColorArray()
	for point in points:
		colors.append(top.lerp(low, point.y / size.y))
	draw_polygon(points, colors)
	if texture:
		# Resim alanı doldurur, taşan kenarı kesilir.
		var whole := texture.get_size()
		var shown := size * minf(whole.x / size.x, whole.y / size.y)
		var places := PackedVector2Array()
		for point in points:
			places.append(((whole - shown) / 2.0 + point / size * shown) / whole)
		draw_polygon(points, [Color(1.0, 1.0, 1.0, 0.45 if faded else 1.0)], places, texture)
	points.append(points[0])
	draw_polyline(points, Color.WHITE, 2.0, true)


func _outline() -> PackedVector2Array:
	var points := PackedVector2Array()
	for corner: Array in [[size.x - radius, size.y - radius, 0.0], [radius, size.y - radius, 0.5], [radius, radius, 1.0], [size.x - radius, radius, 1.5]]:
		for i in CORNER_STEPS + 1:
			points.append(Vector2(corner[0], corner[1]) + Vector2.from_angle(PI * (corner[2] + 0.5 * i / CORNER_STEPS)) * radius)
	return points
