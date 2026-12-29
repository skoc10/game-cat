class_name SpringBed
extends Trampoline
## Yatak odasının yaylı yatağı: üstünde zıplayan kediyi tavana doğru atar. Tavandan sarkan yıldızlar kedinin başı ya da
## patisi değince yanar, çalar ve sallanır.

## Bir yıldız yandı; lit o anda yanan yıldızların sayısı.
signal star_lit(which: int, lit: int)

const HALF := Vector2(0.76, 0.98)
const TOP := 0.585
## Kedinin gözü yıldıza bu kadar yaklaşınca değmiş sayılır; pati de bu uzaklıktan yetişir (metre, derece).
const TOUCH := 0.27
const PAW := 0.74
const PAW_ANGLE := 21.0
## Yanan yıldız, görev istemedikçe bu kadar sonra söner (saniye).
const GLOW := 9.0
const NOTES: Array[int] = [0, 2, 4, 7, 9, 12]
const WARM := Color(1.0, 0.86, 0.46)


class Star:
	var piece: Fixture
	var home: Transform3D
	var halo: Sprite3D
	var left := 0.0
	var swing: Tween


var stars: Array[Star] = []
## Görev sürerken yanan yıldız sönmez.
var stay_lit := false


func fit() -> void:
	surface = TOP
	keep = 0.28
	keep_on_time = 0.80
	kick = 2.2
	fastest = 6.2
	softness = 0.18
	for piece: Fixture in house.rooms[&"yatak"].get_node("Yildizlar").get_children():
		var star := Star.new()
		star.piece = piece
		star.home = piece.global_transform
		# Kedinin başı yıldıza çarpıp durmasın; değmeyi uzaklıktan anlarız.
		piece.collision_layer = 0
		star.halo = _make_halo(piece)
		stars.append(star)
	bounced.connect(func(height: float, _on_time: bool) -> void: _toss(height))


func meet() -> void:
	cat.paws.swung.connect(func() -> void:
		var from := cat.eye_position()
		for i in stars.size():
			var way := stars[i].home.origin - from
			if way.length() < PAW and cat.look_direction().angle_to(way) < deg_to_rad(PAW_ANGLE):
				touch(i))


func _make_halo(piece: Fixture) -> Sprite3D:
	var halo := Sprite3D.new()
	halo.texture = load(Effects.FOLDER % "nokta")
	halo.pixel_size = 0.46 / halo.texture.get_width()
	halo.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	halo.shaded = false
	halo.modulate = Color(WARM, 0.0)
	halo.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	halo.hide()
	piece.add_child(halo)
	return halo


func _is_over() -> bool:
	var at := feet()
	return cat.holder == null and absf(at.x) < HALF.x and absf(at.z) < HALF.y


func _physics_process(delta: float) -> void:
	super(delta)
	if cat == null:
		return
	for star in stars:
		if star.left > 0.0 and not stay_lit:
			star.left -= delta
			if star.left <= 0.0:
				_put_out(star)
	if house.room_at(cat.global_position) != &"yatak" or cat.global_position.y < 1.0:
		return
	for i in stars.size():
		if cat.eye_position().distance_to(stars[i].home.origin) < TOUCH:
			touch(i)


func lit() -> int:
	return stars.filter(func(star: Star) -> bool: return star.left > 0.0).size()


## Yıldıza değildi: sallanır; sönükse yanar ve sıradaki notayı çalar.
func touch(which: int) -> void:
	var star := stars[which]
	if star.swing == null or not star.swing.is_running():
		_swing(star)
	if star.left > 0.0:
		return
	star.left = GLOW
	var now := lit()
	var at := star.home.origin
	Sfx.play(&"can", at, -3.0, pow(2.0, NOTES[(now - 1) % NOTES.size()] / 12.0))
	Effects.burst(house, at, &"yildiz", {count = 9, seconds = 0.9, size = 0.055, speed = 1.0, spread = 180.0, gravity = 0.8, color = WARM, bright = true})
	star.halo.show()
	var tween := star.halo.create_tween()
	tween.tween_property(star.halo, "modulate:a", 0.75, 0.18).from(0.0)
	tween.parallel().tween_property(star.piece.get_node("Model"), "scale", Vector3.ONE * 1.28, 0.30).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	star_lit.emit(which, now)


func _put_out(star: Star) -> void:
	star.left = 0.0
	var tween := star.halo.create_tween()
	tween.tween_property(star.halo, "modulate:a", 0.0, 0.5)
	tween.parallel().tween_property(star.piece.get_node("Model"), "scale", Vector3.ONE, 0.5)
	tween.tween_callback(star.halo.hide)


## Bütün yıldızları söndürür.
func darken() -> void:
	for star in stars:
		if star.left > 0.0:
			_put_out(star)


## Hepsi birden sırayla parlar.
func twinkle() -> void:
	for i in stars.size():
		var star := stars[i]
		star.left = GLOW
		var tween := star.halo.create_tween()
		tween.tween_interval(0.11 * i)
		tween.tween_callback(func() -> void:
			star.halo.show()
			_swing(star)
			Sfx.play(&"can", star.home.origin, -5.0, pow(2.0, (12 + NOTES[i % NOTES.size()]) / 12.0))
			Effects.burst(house, star.home.origin, &"parilti", {count = 8, seconds = 1.2, size = 0.06, speed = 0.5, spread = 180.0, gravity = 0.3, color = WARM, bright = true}))
		tween.tween_property(star.halo, "modulate:a", 1.0, 0.12)
		tween.tween_property(star.halo, "modulate:a", 0.75, 0.4)


## İpinin ucunda, tavandaki çengelinin çevresinde sallanır.
func _swing(star: Star) -> void:
	var hook := Vector3(star.home.origin.x, Plan.HEIGHT, star.home.origin.z)
	var away := (star.home.origin - cat.eye_position()).slide(Vector3.UP)
	var axis := Vector3.UP.cross(away.normalized() if away.length() > 0.01 else Vector3.RIGHT).normalized()
	star.swing = create_tween().set_process_mode(Tween.TWEEN_PROCESS_PHYSICS)
	star.swing.tween_method(func(t: float) -> void:
		var turn := Basis(axis, deg_to_rad(-17.0) * sin(t * 6.4) * exp(-1.1 * t))
		star.piece.global_transform = Transform3D(turn * star.home.basis, hook + turn * (star.home.origin - hook)), 0.0, 3.2, 3.2)


## Kedi yaylandıkça yatağın üstündeki yastıklar da hoplar.
func _toss(height: float) -> void:
	for item in house.items(&"yatak"):
		var at := base.global_transform.affine_inverse() * item.global_position
		if item.held or item.freeze or absf(at.x) > HALF.x or absf(at.z) > HALF.y or absf(at.y - TOP) > 0.12:
			continue
		var close := clampf(1.3 - item.global_position.distance_to(cat.global_position), 0.2, 1.0)
		item.touch()
		item.sleeping = false
		item.apply_central_impulse(Vector3.UP * item.mass * close * (0.5 + height * 0.7))
		item.apply_torque_impulse(Vector3(randf_range(-1.0, 1.0), 0.0, randf_range(-1.0, 1.0)) * item.mass * 0.012 * close)
