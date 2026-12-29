extends Mission
## Eski Ninni: müzik kutusunun kolunu art arda çevir; ninni başlayınca Nine'nin yüreği yumuşar.

var _box: MusicBox


func begin() -> void:
	goal = MusicBox.FULL
	_box = house.music_box
	_box.wound.connect(func(turns: int) -> void: set_count(mini(turns, goal - 1)))
	_box.started.connect(finish)
	if _box.is_playing:
		finish()


func end() -> void:
	if is_done:
		nine.please("N_LULLABY")


func focus() -> Vector3:
	return _box.base.center()
