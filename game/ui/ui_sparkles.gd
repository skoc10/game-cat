class_name UiSparkles
extends Control
## Dolapta bir parça takılınca kedinin çevresinden saçılan kalpler, yıldızlar ve patiler. Arayüz simgeleriyle çizilir.

const KINDS: Array[StringName] = [&"heart", &"star", &"heart", &"paw", &"star"]
const GRAVITY := 190.0

## Uçanlar: {kind, color, at, speed, size, turn, spin, age, life}
var _flying: Array[Dictionary] = []


func _init() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	clip_contents = true


## at: çıktıkları yer (bu alanın içinde, 0 ile 1 arası).
func burst(at: Vector2, count: int, strength := 1.0) -> void:
	for i in count:
		var way := Vector2.from_angle(-PI / 2.0 + randf_range(-1.25, 1.25))
		_flying.append({
			kind = KINDS[i % KINDS.size()], color = [Ui.ROSE, Ui.GOLD, Ui.PINK, Ui.LILAC, Ui.MINT][i % 5],
			at = at * size + way * 40.0, speed = way * randf_range(130.0, 290.0) * strength, size = randf_range(7.0, 14.0),
			turn = randf_range(-0.4, 0.4), spin = randf_range(-2.4, 2.4), age = -0.05 * randf() * strength, life = randf_range(0.8, 1.4),
		})
	queue_redraw()


func _process(delta: float) -> void:
	if _flying.is_empty():
		return
	for one in _flying:
		one.age += delta
		one.speed += Vector2.DOWN * GRAVITY * delta
		one.at += one.speed * delta
		one.turn += one.spin * delta
	_flying = _flying.filter(func(one: Dictionary) -> bool: return one.age < one.life)
	queue_redraw()


func _draw() -> void:
	for one in _flying:
		if one.age < 0.0:
			continue
		var part: float = one.age / one.life
		# Küçükten şişerek çıkar, sonunda söner.
		var big: float = one.size * minf(part * 7.0, 1.0)
		if big < 1.0:
			continue
		var ink := Color(1.0, 1.0, 1.0, 0.95)
		var tint: Color = one.color
		var fade := clampf((1.0 - part) * 3.0, 0.0, 1.0)
		draw_set_transform(one.at, one.turn)
		UiIcon.paint(self, one.kind, Vector2.ZERO, big, Color(tint, fade), Color(ink, ink.a * fade))
	draw_set_transform(Vector2.ZERO)
