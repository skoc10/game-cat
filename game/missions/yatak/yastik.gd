extends Mission
## Yastık Altı (anahtar): Nine uyanmadan yastığının altından anahtarı al.

const HIDING := Transform3D(Basis(Vector3.UP, 0.25), Vector3(6.80, 0.590, 2.07))
const HEARS := 3.4
const WALK_NOISE := 0.030
const RUN_NOISE := 0.10

var _key: Key


func begin() -> void:
	prepare(["yatak/NineYastigi"])
	call_nine("Sleep")
	_key = Key.place(house, 3, HIDING)
	_key.item.freeze = true
	_key.taken.connect(_on_taken)
	_key.watch(cat)
	cat.stepped.connect(func(speed: float) -> void:
		if speed > 0.95 and _is_near():
			nine.disturb(RUN_NOISE if speed > 2.2 else WALK_NOISE))
	cat.landed.connect(func(speed: float) -> void:
		if _is_near():
			nine.disturb(speed * 0.045))
	cat.meowed.connect(func() -> void:
		if _is_near():
			nine.disturb(0.5))
	nine.woke.connect(func() -> void: story.retry(self))


func _is_near() -> bool:
	return cat.global_position.distance_to(nine.global_position) < HEARS


func _on_taken() -> void:
	if nine.is_asleep() or not nine.is_settled():
		finish()
		return
	# Uyanıkken elini uzatanı görür; anahtar yastığın altına geri girer.
	(func() -> void:
		cat.mouth.drop()
		_key.item.freeze = true
		_key.item.global_transform = HIDING
		nine.say("N_WARN2")
		story.retry(self)).call_deferred()


func end() -> void:
	_key.vanish()


func hint() -> String:
	return key("_HINT")


func focus() -> Vector3:
	return HIDING.origin
