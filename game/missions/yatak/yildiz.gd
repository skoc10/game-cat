extends Mission
## Yıldızlara Zıpla: yaylı yatakta zıplayarak tavandan sarkan altı yıldızı yak.

var _bed: SpringBed
var _bounces := 0


func begin() -> void:
	_bed = house.bed
	_bed.darken()
	_bed.stay_lit = true
	goal = _bed.stars.size()
	_bed.star_lit.connect(func(_which: int, lit: int) -> void: set_count(lit))
	_bed.bounced.connect(_on_bounce)


func _on_bounce(_height: float, on_time: bool) -> void:
	_bounces += 1
	if on_time and _bounces < 12 and count < goal:
		shout("GAME_NICE", Arcade.GOOD)
	if _bounces == 6:
		nine.say("N_BED")


func end() -> void:
	_bed.stay_lit = false
	if is_done:
		_bed.twinkle()
		story.remarked.emit("L_STARS")


func focus() -> Vector3:
	return _bed.base.global_position + Vector3.UP * 1.9


## Önce yatak, üstündeyken sönük yıldızlar.
func where() -> Array[Vector3]:
	var middle := _bed.base.global_position
	if Vector2(cat.global_position.x - middle.x, cat.global_position.z - middle.z).length() > 1.1 or cat.global_position.y < 0.45:
		return [middle + Vector3.UP * 0.6]
	var found: Array[Vector3] = []
	for star in _bed.stars:
		if star.left <= 0.0:
			found.append(star.home.origin)
	return found
