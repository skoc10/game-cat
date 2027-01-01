class_name WayArrow
extends Control
## Gösterilen yer ekranın dışında kalınca ne yana bakılacağı: kenarda sallanan kalpli ok.

const RADIUS := 34.0
## Okun yan kenarlara, görev kutusunun altına ve alttaki yazının üstüne kalan uzaklığı; sallanması.
const AWAY := 79.0
const BELOW_TASK := 180.0
const ABOVE_NOTICE := 224.0
const SWAY := 9.0

## Bakılacak yan (Vector2.LEFT, RIGHT, UP, DOWN); sıfırsa aranan şey zaten görünüyor.
var way := Vector2.ZERO:
	set(value):
		if way != value:
			way = value
			_shown = 0.0
			visible = way != Vector2.ZERO

var _time := 0.0
var _shown := 0.0


func _init() -> void:
	set_anchors_preset(PRESET_FULL_RECT)
	mouse_filter = MOUSE_FILTER_IGNORE
	hide()


func _process(delta: float) -> void:
	if not visible:
		return
	_time += delta
	_shown = minf(_shown + delta * 5.0, 1.0)
	queue_redraw()


func _place() -> Vector2:
	if way.y < 0.0:
		return Vector2(size.x / 2.0, BELOW_TASK)
	if way.y > 0.0:
		return Vector2(size.x / 2.0, size.y - ABOVE_NOTICE)
	return Vector2(AWAY if way.x < 0.0 else size.x - AWAY, size.y * 0.52)


func _draw() -> void:
	var at := _place() + way * sin(_time * 6.0) * SWAY
	var big := RADIUS * lerpf(0.5, 1.0, _shown)
	# Damla biçiminde balon: sivri ucu bakılacak yanı gösterir.
	var drop: PackedVector2Array = []
	for i in 25:
		drop.append(Vector2.from_angle(deg_to_rad(52.0) + deg_to_rad(256.0) * i / 24.0) * big)
	drop.append(Vector2(big * 1.52, 0.0))
	draw_set_transform(at + Vector2(0.0, 4.0), way.angle())
	draw_colored_polygon(drop, Color(Ui.PLUM, 0.22 * _shown))
	draw_set_transform(at, way.angle())
	draw_colored_polygon(drop, Color(Ui.ROSE, _shown))
	drop.append(drop[0])
	drop.append(drop[1])
	draw_polyline(drop, Color(Ui.MILK, _shown), 4.0, true)
	draw_set_transform(Vector2.ZERO)
	UiIcon.paint(self, &"heart", at, big * 0.56, Ui.MILK, Color.TRANSPARENT)
