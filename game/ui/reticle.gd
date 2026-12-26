class_name Reticle
extends Control
## Ekranın ortasındaki küçük nokta. Yetişilen bir eşyaya bakınca halkaya döner.

## 0 nokta, 1 halka
var _open := 0.0

var active := false:
	set(value):
		active = value
		set_process(true)


func _process(delta: float) -> void:
	_open = move_toward(_open, 1.0 if active else 0.0, delta * 8.0)
	queue_redraw()
	if _open == (1.0 if active else 0.0):
		set_process(false)


func _draw() -> void:
	var middle := size / 2.0
	var shade := Color(0.1, 0.06, 0.05, 0.35)
	draw_circle(middle, 3.4, shade, true, -1.0, true)
	draw_circle(middle, 2.2, Color(1, 1, 1, 0.75), true, -1.0, true)
	if _open > 0.0:
		var radius := lerpf(3.0, 10.0, _open)
		draw_circle(middle, radius, Color(shade, shade.a * _open), false, 4.0, true)
		draw_circle(middle, radius, Color(1, 1, 1, 0.85 * _open), false, 1.8, true)
