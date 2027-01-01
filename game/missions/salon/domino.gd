extends Mission
## Domino Yılanı: kıvrılan yirmi altı domino taşını tek patiyle, hiç durmadan devir. Zincir koparsa taşlar yeniden dizilir.

const STONES := 26
const GAP := 0.120
## Zincir bu kadar beklerse kopmuş sayılır (saniye).
const PATIENCE := 1.0
const COLORS: Array[Color] = [Color(0.98, 0.56, 0.62), Color(1.0, 0.72, 0.52), Color(1.0, 0.86, 0.48), Color(0.62, 0.86, 0.62), Color(0.55, 0.80, 0.96), Color(0.74, 0.66, 0.96)]

var _stones: Array[Item] = []
var _places: Array[Transform3D] = []
var _down := 0
var _still := 0.0
## Yeniden dizilecek; kedi yoldan çekilene kadar bekler.
var _broken := false


func _init() -> void:
	room = &"kedi"


func begin() -> void:
	goal = STONES
	ticks = false
	# Nine odadan geçerken taşları devirmesin.
	call_nine("Knit", &"salon")
	_places = _snake()
	for i in STONES:
		var stone := house.spawn("domino", _places[i], COLORS[i % COLORS.size()])
		stone.settle_quietly()
		_stones.append(stone)
	every(0.05, _watch)


## İki sıra ve aralarında yarım çember: taşların yeri ve yönü.
static func _snake() -> Array[Transform3D]:
	var path := Curve2D.new()
	path.bake_interval = 0.01
	path.add_point(Vector2(-8.10, -0.92))
	path.add_point(Vector2(-6.62, -0.92))
	for i in range(1, 12):
		var turn := PI * i / 12.0
		path.add_point(Vector2(-6.62 + sin(turn) * 0.26, -1.18 + cos(turn) * 0.26))
	path.add_point(Vector2(-6.62, -1.44))
	path.add_point(Vector2(-7.90, -1.44))
	var found: Array[Transform3D] = []
	for i in STONES:
		var at := path.sample_baked(i * GAP)
		var way := (path.sample_baked(i * GAP + 0.02) - path.sample_baked(maxf(0.0, i * GAP - 0.02))).normalized()
		# Taşın geniş yüzü yola bakar.
		found.append(Transform3D(Basis(Vector3.UP, atan2(way.x, way.y)), Vector3(at.x, 0.001, at.y)))
	return found


func _watch() -> void:
	if _broken:
		_line_up()
		return
	var down := _stones.filter(func(stone: Item) -> bool: return not is_instance_valid(stone) or stone.global_basis.y.y < 0.75).size()
	if down > _down:
		var last := _stones[mini(down, STONES) - 1]
		Sfx.play(&"domino", last.global_position if is_instance_valid(last) else cat.global_position, -2.0, 0.8 + 0.7 * down / STONES)
		_down = down
		_still = 0.0
		if down == STONES:
			_celebrate()
		set_count(down)
	elif _down > 0:
		_still += 0.05
		if _still > PATIENCE:
			_broken = true
			_still = 0.0
			story.retry(self)
			Sfx.play(&"yanlis", cat.eye_position(), -5.0)


## Kedi taşların arasından çıkınca hepsi yeniden ayağa kalkar.
func _line_up() -> void:
	_still += 0.05
	if _still < 0.9:
		return
	for place in _places:
		var away := cat.global_position - place.origin
		if Vector2(away.x, away.z).length() < 0.20:
			note("DOMINO_AWAY")
			return
	note()
	for i in STONES:
		if not is_instance_valid(_stones[i]):
			_stones[i] = house.spawn("domino", _places[i], COLORS[i % COLORS.size()])
			continue
		var stone := _stones[i]
		if stone.held:
			cat.mouth.drop()
		stone.global_transform = _places[i]
		stone.linear_velocity = Vector3.ZERO
		stone.angular_velocity = Vector3.ZERO
		stone.reset_physics_interpolation()
		stone.settle_quietly()
	Sfx.play(&"dogru", _places[STONES / 2].origin, -6.0)
	_broken = false
	_down = 0
	count = 0
	progressed.emit(self)


func _celebrate() -> void:
	var at := _places[-1].origin + Vector3.UP * 0.35
	Sfx.play(&"can", at, 0.0)
	Effects.confetti(house, at, 90)


func end() -> void:
	for stone in _stones:
		if is_instance_valid(stone):
			stone.create_tween().tween_callback(stone.queue_free).set_delay(14.0 if is_done else 0.01)


func focus() -> Vector3:
	return _places[STONES / 2].origin + Vector3.UP * 0.1


## Zincir ilk taştan başlar.
func where() -> Array[Vector3]:
	return [_places[0].origin + Vector3.UP * 0.08]
