extends Mission
## Kâğıt Maratonu: tuvalet kâğıdını salona kadar aç. Şerit rulonun geçtiği yolda kalır.

const ROLL := "banyo/Rulo"
const ENOUGH := 5.0

var _paper: Thread3D
var _squeak := 0.0


func begin() -> void:
	prepare([ROLL])
	house.renew(ROLL)
	_paper = Thread3D.new()
	_paper.flat = true
	_paper.width = 0.096
	_paper.height = 0.004
	_paper.step = 0.07
	_paper.color = Color(0.98, 0.97, 0.94)
	house.add_child(_paper)
	every(0.05, _follow)


func _follow() -> void:
	var roll := house.item(ROLL)
	if roll == null:
		return
	var before := _paper.length
	_paper.reach_to(roll.center())
	_squeak += _paper.length - before
	if _squeak > 0.7:
		_squeak = 0.0
		Sfx.play(&"kagit_ac", roll.center(), -8.0)
		progressed.emit(self)
	if house.room_at(roll.global_position) == &"salon" and _paper.length > ENOUGH:
		finish()


func score() -> String:
	return tr("RECORD_METERS").format({n = "%.1f" % _paper.length}) if _paper and _paper.length > 0.3 else ""


func end() -> void:
	_paper.create_tween().tween_callback(_paper.queue_free).set_delay(60.0 if is_done else 0.1)


func focus() -> Vector3:
	return cat.global_position + Vector3.UP * 0.05


func where() -> Array[Vector3]:
	return [Plan.DOORWAYS[&"salon"] + Vector3(-1.4, 0.3, 0.0)] if carries([ROLL]) else spots([ROLL])
