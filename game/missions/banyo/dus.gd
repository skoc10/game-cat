extends Mission
## Soğuk Duş: Nine küveti silerken musluğu aç.


func begin() -> void:
	house.tub.turn(false)
	house.tub.turned.connect(_on_tap)
	call_nine("Wipe")


func _on_tap(on: bool) -> void:
	if not on or nine.activity() != &"wipe":
		return
	var at := nine.global_position + Vector3.UP * 0.95 + nine._facing * 0.35
	Effects.splash(house, at, 60)
	Sfx.play(&"su_sicra", at, 2.0)
	nine.startle("N_COLD")
	finish()


func hint() -> String:
	return key("_HINT")


func focus() -> Vector3:
	return nine.global_position + Vector3.UP * 0.9


func where() -> Array[Vector3]:
	return [house.tub.handle_at()]
