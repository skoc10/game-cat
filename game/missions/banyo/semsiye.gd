extends Mission
## Uçan Şemsiye: holdeki açık şemsiyeyi ağzına al, yüksek bir yerden atla, tüy gibi süzül.

const UMBRELLA := "hol/SemsiyeAcik"
const LONG := 0.75

var _wind: AudioStreamPlayer


func begin() -> void:
	goal = 3
	prepare([UMBRELLA])
	cat.glided.connect(func(seconds: float) -> void:
		if seconds < LONG:
			return
		Sfx.play(&"yildiz", cat.eye_position(), -5.0, 0.9 + 0.1 * count)
		Effects.words(house, cat.eye_position() + cat.look_direction() * 0.6, "%d/%d" % [count + 1, goal], Arcade.GREAT, 0.09)
		add())
	_wind = AudioStreamPlayer.new()
	_wind.stream = Sfx.looped(&"ruzgar")
	_wind.bus = &"Efekt"
	_wind.volume_db = -50.0
	add_child(_wind)
	_wind.play()


func _process(delta: float) -> void:
	var gliding := cat._glide > 0.0
	_wind.volume_db = move_toward(_wind.volume_db, -8.0 if gliding else -50.0, delta * 90.0)


func hint() -> String:
	return key("_HINT") if cat.mouth.item == null or cat.mouth.item != house.item(UMBRELLA) else key("_HINT2")


func focus() -> Vector3:
	var umbrella := house.item(UMBRELLA)
	return umbrella.center() if umbrella else cat.eye_position()


## Önce şemsiye, ağızdayken atlanacak konsol.
func where() -> Array[Vector3]:
	return [house.fixture(&"hol", "Konsol1").global_position + Vector3.UP * 0.9] if carries([UMBRELLA]) else spots([UMBRELLA])
