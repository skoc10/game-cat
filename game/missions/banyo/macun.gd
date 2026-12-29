extends Mission
## Macun Topu: yerdeki dev diş macununun karnına üç kere zıpla; macun fışkırsın.

const NEAR := 0.19
const FASTEST_REST := 0.35
const MINT := Color(0.80, 0.98, 0.93)

var _tube: Fixture
var _fall := 0.0
var _rest := 0.0


func begin() -> void:
	goal = 3
	_tube = house.fixture(&"banyo", "DisMacunu")


func _physics_process(delta: float) -> void:
	if is_done:
		return
	_rest -= delta
	if not cat.is_on_floor():
		_fall = maxf(0.0, -cat.velocity.y)
		return
	var at := cat.global_position - _tube.global_position
	if _fall > 1.0 and _rest <= 0.0 and Vector2(at.x, at.z).length() < NEAR and at.y < 0.12:
		_rest = FASTEST_REST
		_squirt(clampf(_fall / 4.0, 0.4, 1.0))
	_fall = 0.0


## Macun tüpün ağzından kıvrıla kıvrıla fırlar, yere öbek öbek düşer.
func _squirt(power: float) -> void:
	var way := -_tube.global_basis.x.slide(Vector3.UP).normalized()
	var from := _tube.global_position + way * 0.11 + Vector3.UP * 0.035
	Sfx.play(&"macun", from, 0.0, 0.95 + 0.08 * count)
	Effects.burst(house, from, &"nokta", {
		count = 46, seconds = 0.9, size = 0.055, speed = 2.6 * power, up = (way + Vector3.UP * 0.35).normalized(), spread = 13.0, gravity = 4.5,
		colors = [Color.WHITE, MINT, Color(1.0, 0.80, 0.86)], delay = 0.35})
	for i in 3:
		var far := (0.28 + 0.24 * i + 0.10 * count) * (0.6 + 0.5 * power)
		var side := way.cross(Vector3.UP) * randf_range(-0.10, 0.10)
		var spot := from + way * far + side
		after(0.10 + 0.09 * i, func() -> void:
			if house.room_at(spot) == &"banyo":
				Marks.stamp(&"leke", house, Vector3(spot.x, 0.002, spot.z), Vector3.UP, way, randf_range(0.17, 0.26), Color(0.90, 1.0, 0.97), 0.05))
	# Tüp yassılıp yeniden kabarır.
	var model := _tube.get_node("Model") as Node3D
	var press := model.create_tween()
	press.tween_property(model, "scale", Vector3(1.12, 0.55, 1.18), 0.06)
	press.tween_property(model, "scale", Vector3.ONE, 0.45).set_trans(Tween.TRANS_ELASTIC).set_ease(Tween.EASE_OUT)
	Mischief.report(&"spilled", _tube, from, 0.2, true)
	add()


func focus() -> Vector3:
	return _tube.global_position + Vector3.UP * 0.08
