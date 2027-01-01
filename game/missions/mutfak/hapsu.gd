extends Mission
## Hapşu: Nine ocak başındayken karabiberliğe pati at; biber burnuna kaçsın, üç kere hapşırsın.
## Her hapşırık öncekinden büyüktür, tezgâhın üstündekiler uçuşur.

const PEPPER := "mutfak/Karabiber"
const NEAR := 1.55
const POWER: Array[float] = [1.1, 1.9, 3.0]

var _busy := false


func begin() -> void:
	goal = 3
	prepare([PEPPER])
	call_nine("Cook")
	cat.paws.swatted.connect(func(body: RigidBody3D) -> void:
		if body == house.item(PEPPER):
			_puff(body))


func _puff(pepper: Item) -> void:
	var at := pepper.center()
	Effects.burst(house, at + Vector3.UP * 0.06, &"nokta", {
		count = 46, seconds = 1.8, size = 0.055, speed = 0.55, spread = 75.0, gravity = -0.05, damping = 0.5, color = Color(0.40, 0.33, 0.30, 0.55)})
	Sfx.play(&"un", at, -8.0, 1.5)
	var away := nine.global_position - at
	if _busy or is_done or not nine.is_settled() or Vector2(away.x, away.z).length() > NEAR:
		return
	_busy = true
	after(0.55, _sneeze)


func _sneeze() -> void:
	nine.sneeze("N_ACHOO%d" % (count + 1))
	var power := POWER[count]
	# "Ha… haa…" uzun, "şuu!" kısa sürer.
	after(0.78, func() -> void:
		_blow(power)
		add())
	after(3.0, func() -> void:
		_busy = false
		if house.item(PEPPER) == null or not house.is_home(PEPPER, 0.6):
			house.restore(PEPPER))


## Hapşırığın rüzgârı önündeki hafif eşyaları savurur.
func _blow(power: float) -> void:
	var from := nine.global_position + Vector3.UP * 1.12
	var ahead := (house.spot(&"mutfak", "Cook").facing() as Vector3).slide(Vector3.UP).normalized()
	Effects.burst(house, from + ahead * 0.22, &"nokta", {
		count = 40, seconds = 0.8, size = 0.05, speed = 2.4, up = ahead, spread = 24.0, gravity = 0.6, damping = 1.2, color = Color(1.0, 1.0, 1.0, 0.6)})
	for item in house.items(&"mutfak"):
		var way := item.center() - from
		if item.held or item.hung or way.length() > 1.5 or way.normalized().dot(ahead) < 0.15:
			continue
		var push := (way.slide(Vector3.UP).normalized() + Vector3(randf_range(-0.6, 0.6), 0.55, 0.35)) * power * clampf(sqrt(0.25 / item.mass), 0.35, 1.3)
		item.apply_central_impulse(push * item.mass)


func hint() -> String:
	return key("_HINT") if nine.is_settled() else key("_HINT2")


func focus() -> Vector3:
	return nine.global_position + Vector3.UP * 1.0


func where() -> Array[Vector3]:
	return spots([PEPPER])
