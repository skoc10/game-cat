class_name BallPool
extends Toy
## Top havuzu: yüzlerce renkli top. Toplar kedinin çevresinde aralanır, yüksekten atlanınca havaya saçılır.
##
## Topların hepsi tek çizimdir (MultiMesh); aralanmayı ve sıçramayı ball_pool.gdshader hesaplar, işlemciye iş düşmez.

## Kedi havuza düştü; height düştüğü yükseklik (metre).
signal dived(height: float)

const INSIDE := 0.50
const FLOOR := 0.02
const RIM := 0.34
const BALL := 0.0370
## Her katın yüksekliği ve top sayısı. En alttakiler, kedi topları araladığında görünür.
const LAYERS_OF_BALLS := [[0.095, 105], [0.160, 118], [0.224, 118], [0.284, 13]]
const COLORS: Array[Color] = [Color(1.0, 0.66, 0.76), Color(1.0, 0.87, 0.55), Color(0.64, 0.90, 0.76), Color(0.62, 0.82, 1.0), Color(0.82, 0.72, 0.98), Color(1.0, 0.97, 0.93)]
## Bundan alçaktan inen kedi topları sıçratmaz.
const SPLASH_FROM := 0.5

var _paint := ShaderMaterial.new()
var _peak := 0.0
var _splash_time := 9.0
var _is_in := false
var _rustle := 0.0


func fit() -> void:
	var balls := MultiMesh.new()
	balls.transform_format = MultiMesh.TRANSFORM_3D
	balls.use_colors = true
	balls.use_custom_data = true
	var ball := SphereMesh.new()
	ball.radius = BALL
	ball.height = BALL * 2.0
	ball.radial_segments = 16
	ball.rings = 8
	balls.mesh = ball
	var luck := RandomNumberGenerator.new()
	luck.seed = 11
	var places: Array[Vector3] = []
	for layer: Array in LAYERS_OF_BALLS:
		var start := luck.randf() * TAU
		for i: int in layer[1]:
			var away := (INSIDE - BALL * 1.05) * sqrt((i + 0.5) / layer[1])
			var turn := start + i * 2.399963
			places.append(Vector3(cos(turn) * away, layer[0] + luck.randf_range(-0.012, 0.012), sin(turn) * away))
	balls.instance_count = places.size()
	for i in places.size():
		balls.set_instance_transform(i, Transform3D(Basis.IDENTITY, base.global_transform * places[i]))
		balls.set_instance_color(i, COLORS[luck.randi() % COLORS.size()].srgb_to_linear())
		balls.set_instance_custom_data(i, Color(luck.randf(), luck.randf(), luck.randf(), 0.0))
	balls.custom_aabb = base.global_transform * AABB(Vector3(-0.9, 0.0, -0.9), Vector3(1.8, 1.6, 1.8))
	var cloud := MultiMeshInstance3D.new()
	cloud.multimesh = balls
	_paint.shader = preload("res://game/world/toys/ball_pool.gdshader")
	cloud.material_override = _paint
	# Topların yeri dünya eksenlerindedir: gölgelendirici kaydırırken dönüş hesabı yapmaz.
	cloud.top_level = true
	add_child(cloud)
	cloud.global_transform = Transform3D.IDENTITY


func is_cat_in() -> bool:
	return _is_in


func _physics_process(delta: float) -> void:
	if cat == null:
		return
	if _splash_time < 3.0:
		_splash_time += delta
		_paint.set_shader_parameter("splash_time", _splash_time)
	var near := is_near(1.6)
	var inside := is_near(INSIDE) and feet().y < RIM
	if near:
		_paint.set_shader_parameter("cat_at", cat.global_position)
		_paint.set_shader_parameter("cat_back", cat.body.global_position)
	elif _is_in:
		_paint.set_shader_parameter("cat_at", Vector3(0.0, -9.0, 0.0))
		_paint.set_shader_parameter("cat_back", Vector3(0.0, -9.0, 0.0))
	if cat.is_on_floor():
		var height := _peak - cat.global_position.y
		if inside and height > SPLASH_FROM:
			_splash(height)
		_peak = cat.global_position.y
	else:
		_peak = maxf(_peak, cat.global_position.y)
	if inside:
		_rustle -= delta * clampf(cat.ground_speed(), 0.0, 2.0)
		if _rustle <= 0.0:
			_rustle = 0.34
			Sfx.play(&"top_havuzu", cat.global_position, -9.0, 1.1)
	_is_in = inside


func _splash(height: float) -> void:
	_splash_time = 0.0
	_paint.set_shader_parameter("splash_at", cat.global_position)
	_paint.set_shader_parameter("splash_time", 0.0)
	_paint.set_shader_parameter("force", clampf(sqrt(height) * 2.1, 1.2, 3.6))
	Sfx.play(&"top_havuzu", cat.global_position, 2.0, 0.85)
	for color in COLORS.slice(0, 5):
		var some := CPUParticles3D.new()
		var ball := SphereMesh.new()
		ball.radius = BALL
		ball.height = BALL * 2.0
		ball.radial_segments = 10
		ball.rings = 5
		var paint := StandardMaterial3D.new()
		paint.albedo_color = color
		paint.roughness = 0.35
		ball.material = paint
		some.mesh = ball
		some.amount = clampi(roundi(height * 3.0), 2, 7)
		some.one_shot = true
		some.explosiveness = 1.0
		some.lifetime = 1.15
		some.direction = Vector3.UP
		some.spread = 42.0
		some.initial_velocity_min = 2.0 + height * 0.5
		some.initial_velocity_max = 3.2 + height * 0.9
		some.gravity = Vector3(0.0, -9.8, 0.0)
		var shrink := Curve.new()
		shrink.add_point(Vector2(0.0, 1.0))
		shrink.add_point(Vector2(0.8, 1.0))
		shrink.add_point(Vector2(1.0, 0.0))
		some.scale_amount_curve = shrink
		house.add_child(some)
		some.global_position = Vector3(cat.global_position.x, base.global_position.y + 0.26, cat.global_position.z)
		some.restart()
		some.finished.connect(some.queue_free)
	dived.emit(height)
