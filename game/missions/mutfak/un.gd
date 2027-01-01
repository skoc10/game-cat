extends Mission
## Un Hayaleti: un çuvalını devir, bembeyaz ol, Nine'nin önünde miyavla.

const SACK := "mutfak/UnCuvali"
const CLOUD := 1.7
const SCARE := 1.9

var _burst := false


func begin() -> void:
	prepare([SACK])
	every(0.05, _watch)
	cat.meowed.connect(_boo)
	cat.leaped.connect(_boo)


func _watch() -> void:
	var sack := house.item(SACK)
	if not _burst:
		if sack and sack.center().y < 0.45:
			_burst = true
			Effects.flour(house, sack.center(), 90)
			Marks.stamp(&"leke", house, Vector3(sack.center().x, 0.002, sack.center().z), Vector3.UP, Vector3.FORWARD, 1.0, Color(0.99, 0.97, 0.93), 0.06)
			Sfx.play(&"un", sack.center(), 2.0)
			Mischief.report(&"spilled", sack, sack.center(), 0.30, true)
	elif sack and sack.linear_velocity.length() > 0.5 and cat.global_position.distance_to(sack.global_position) < 0.8 and not cat.is_floury():
		# Devrilmiş çuvala dokunmak da un kaldırır.
		Effects.flour(house, sack.center(), 40)
	if _burst and sack and not cat.is_floury() and cat.global_position.distance_to(sack.center()) < (CLOUD if count == 0 else 0.45):
		count = 1
		cat.cover_in_flour()


func _boo() -> void:
	if cat.is_floury() and nine.global_position.distance_to(cat.global_position) < SCARE and not nine.is_asleep() and nine.can_notice(cat.eye_position()):
		nine.startle("N_BOO1")
		cat.shake_off()
		finish()


func hint() -> String:
	return key("_HINT")


func focus() -> Vector3:
	return nine.global_position + Vector3.UP * 1.1


## Önce çuval, una bulanınca Nine.
func where() -> Array[Vector3]:
	if cat.is_floury():
		return [nine.global_position + Vector3.UP * 0.6]
	return spots([SACK]) if house.item(SACK) else [house.home_of(SACK).origin]
