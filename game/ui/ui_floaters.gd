class_name UiFloaters
extends Control
## Menünün arkasında ağır ağır yükselen kalpler, yıldızlar ve patiler.

const KINDS: Array[StringName] = [&"heart", &"star", &"paw", &"heart", &"star"]
const COLORS: Array[Color] = [Ui.PINK, Ui.GOLD, Ui.LILAC, Ui.ROSE, Ui.MILK]

var count := 16

var _time := 0.0
## {kind, color, x, speed, size, sway, turn, start}
var _flying: Array[Dictionary] = []


func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	clip_contents = true
	# Kendi zarı: süs, oyunun rastgeleliğinin sırasını değiştirmesin.
	var dice := RandomNumberGenerator.new()
	dice.randomize()
	for i in count:
		# Komşu iki şekil aynı anda yan yana yükselmesin diye yerler atlayarak dağıtılır.
		_flying.append({
			kind = KINDS[i % KINDS.size()], color = COLORS[(i * 2 + 1) % COLORS.size()], x = ((i * 7) % count + dice.randf_range(0.2, 0.8)) / count,
			speed = dice.randf_range(0.022, 0.045), size = dice.randf_range(9.0, 20.0), sway = dice.randf_range(8.0, 22.0), turn = dice.randf_range(0.0, TAU), start = dice.randf(),
		})


func _process(delta: float) -> void:
	if is_visible_in_tree():
		_time += delta
		queue_redraw()


func _draw() -> void:
	for one in _flying:
		var way := fposmod(one.start + _time * one.speed, 1.0)
		var at := Vector2(size.x * one.x + sin(_time * 0.5 + one.turn) * one.sway, size.y * (1.06 - 1.12 * way))
		# Sola yakın olanlar belirgindir; sağa, evin üstüne doğru solarlar.
		var fade := clampf(minf(way, 1.0 - way) * 8.0, 0.0, 1.0) * (1.0 - 0.75 * at.x / size.x) * 0.75
		draw_set_transform(at, 0.35 * sin(_time * 0.7 + one.turn))
		UiIcon.paint(self, one.kind, Vector2.ZERO, one.size, Color(one.color, fade), Color(1.0, 1.0, 1.0, fade * 0.9))
	draw_set_transform(Vector2.ZERO)
