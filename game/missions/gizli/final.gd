extends Mission
## Kedi Giremez (final): dört anahtarla kırmızı kapının dört kilidini aç.

## Son kilit düştükten sonra kapının açılmasına kadar geçen süre (saniye).
const PAUSE := 1.1

var _open := 0


func begin() -> void:
	goal = 4
	for lock in house.locks:
		if is_instance_valid(lock):
			lock.grip = 0
			lock.unhooked.connect(_on_unlocked)


func _on_unlocked(lock: Item) -> void:
	_open += 1
	Sfx.play(&"kilit", lock.center())
	Effects.burst(house, lock.center(), &"parilti", {
		count = 16, seconds = 0.8, size = 0.05, speed = 0.9, spread = 90.0, gravity = 1.0, color = lock.tint.lightened(0.35), bright = true})
	if _open < goal:
		set_count(_open)
		return
	count = goal
	progressed.emit(self)
	after(PAUSE, finish)


func hint() -> String:
	return key("_HINT")


func focus() -> Vector3:
	return Plan.DOORWAYS[&"gizli"] + Vector3(-0.05, 0.7, 0.0)


func where() -> Array[Vector3]:
	var found: Array[Vector3] = []
	for lock in house.locks:
		if is_instance_valid(lock) and lock.hung:
			found.append(lock.center())
	return found
