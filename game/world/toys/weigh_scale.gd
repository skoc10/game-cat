class_name WeighScale
extends Toy
## Kedi başlı terazi: üstüne ne konursa ağırlığını yazar. Kedi çıkınca sayı yerine "MİYAV" der.

## Üstündeki eşyaların sayısı değişti.
signal loaded(things: int)

const SURFACE := 0.045
const HALF := 0.165

## Şu anda üstünde duran eşyalar.
var load_: Array[Item] = []

var _face: Label3D
var _shown := 0.0
var _has_cat := false


func fit() -> void:
	_face = Label3D.new()
	_face.font = preload("res://game/ui/title_font.tres")
	_face.font_size = 64
	_face.pixel_size = 0.00048
	_face.outline_size = 0
	_face.modulate = Color(0.62, 1.0, 0.86)
	_face.no_depth_test = false
	_face.shaded = false
	# Gösterge üst yüzdedir; öne doğru okunur.
	_face.transform = Transform3D(Basis(Vector3.RIGHT, -PI / 2.0), Vector3(0.0, 0.0515, 0.105))
	add_child(_face)
	var watch := Timer.new()
	watch.wait_time = 0.1
	watch.process_callback = Timer.TIMER_PROCESS_PHYSICS
	watch.timeout.connect(_weigh)
	add_child(watch)
	watch.start()


func _weigh() -> void:
	if cat == null or cat.global_position.distance_to(base.global_position) > 5.0:
		return
	var now: Array[Item] = []
	var kilos := 0.0
	for item in house.items(house.room_at(base.global_position)):
		var at := base.global_transform.affine_inverse() * item.center()
		if not item.held and absf(at.x) < HALF and absf(at.z) < HALF and at.y > 0.03 and at.y < 0.60 and item.linear_velocity.length() < 0.6:
			now.append(item)
			kilos += item.mass
	var paws := feet()
	var has_cat := cat.is_on_floor() and absf(paws.x) < HALF + 0.03 and absf(paws.z) < HALF + 0.03 and absf(paws.y - SURFACE) < 0.05
	if has_cat != _has_cat:
		_has_cat = has_cat
		if has_cat:
			Sfx.play(&"terazi", base.center(), -4.0)
	# Sayı gerçek terazideki gibi biraz sallanarak durulur.
	_shown = move_toward(_shown, kilos, maxf(0.02, absf(kilos - _shown) * 0.45))
	_face.text = tr("SCALE_CAT") if has_cat else "%.1f" % _shown
	if now.size() != load_.size():
		var more := now.size() > load_.size()
		load_ = now
		if more:
			Sfx.play(&"terazi", base.center(), -3.0, 0.9 + 0.1 * now.size())
		loaded.emit(now.size())
	load_ = now
