class_name Effects
## Kısa süren görüntüler: toz, tüy, konfeti, kalp, su. Hepsi işi bitince kendini siler.

const FOLDER := "res://assets/textures/%s.png"

## Odanın aydınlığı (Daylight ayarlar). Parçacıklar ışık hesabına girmez, bu renge boyanır; yoksa pencereye karşı
## beyaz tüy ve un kapkara görünür.
static var air := Color.WHITE


## Bir noktadan saçılan küçük resimler. options: count, seconds, size, speed, spread (derece), up, gravity, color,
## colors (Array[Color]), box (saçıldığı kutunun yarısı), damping, spin, delay (parçacıkların arasındaki süre payı).
static func burst(parent: Node, at: Vector3, picture: StringName, options := {}) -> CPUParticles3D:
	var cloud := _make(picture, options)
	cloud.one_shot = true
	cloud.explosiveness = 1.0 - options.get("delay", 0.0)
	_put(cloud, parent, at)
	cloud.emitting = true
	cloud.create_tween().tween_callback(cloud.queue_free).set_delay(cloud.lifetime * 2.0 + 0.5)
	return cloud


## Havada belirip yükselen kısa yazı ("+10", "Süper!"). tall harflerin boyudur (metre).
static func words(parent: Node, at: Vector3, text: String, color := Color(1.0, 0.72, 0.30), tall := 0.075, seconds := 0.9) -> Label3D:
	var label := Label3D.new()
	label.text = text
	label.font = preload("res://game/ui/title_font.tres")
	label.font_size = 80
	label.outline_size = 26
	label.pixel_size = tall / 80.0
	label.modulate = color
	label.outline_modulate = Color(1.0, 1.0, 1.0, 0.95)
	label.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	label.no_depth_test = true
	label.render_priority = 3
	label.outline_render_priority = 2
	parent.add_child(label)
	label.global_position = at
	label.scale = Vector3.ONE * 0.3
	label.reset_physics_interpolation()
	var tween := label.create_tween()
	tween.tween_property(label, "scale", Vector3.ONE, 0.22).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	tween.parallel().tween_property(label, "global_position", at + Vector3.UP * tall * 2.4, seconds).set_ease(Tween.EASE_OUT)
	tween.parallel().tween_property(label, "modulate:a", 0.0, seconds * 0.35).set_delay(seconds * 0.65)
	tween.parallel().tween_property(label, "outline_modulate:a", 0.0, seconds * 0.35).set_delay(seconds * 0.65)
	tween.tween_callback(label.queue_free)
	return label


## Sürekli çıkan parçacık (buhar, akan su); durdurmak çağıranın işidir.
static func stream(parent: Node, at: Vector3, picture: StringName, options := {}) -> CPUParticles3D:
	var cloud := _make(picture, options)
	cloud.emitting = true
	_put(cloud, parent, at)
	return cloud


## Yeri ağaca girmeden bellidir; sonradan konursa ilk parçacıklar eski yerle yeni yer arasında, evin ortasında doğar.
static func _put(cloud: CPUParticles3D, parent: Node, at: Vector3) -> void:
	cloud.position = (parent as Node3D).global_transform.affine_inverse() * at if parent is Node3D else at
	parent.add_child(cloud)
	cloud.reset_physics_interpolation()


static func _make(picture: StringName, options: Dictionary) -> CPUParticles3D:
	var cloud := CPUParticles3D.new()
	var size: float = options.get("size", 0.05)
	var mesh := QuadMesh.new()
	mesh.size = Vector2(size, size)
	var material := StandardMaterial3D.new()
	material.albedo_texture = load(FOLDER % picture)
	material.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	material.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES
	# Sırası gelmemiş parçacığın boyu sıfırdır; bu kapalıyken tam boy ve siyah çizilir.
	material.billboard_keep_scale = true
	material.vertex_color_use_as_albedo = true
	material.vertex_color_is_srgb = true
	material.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	material.albedo_color = Color.WHITE if options.get("bright", false) else air
	material.cull_mode = BaseMaterial3D.CULL_DISABLED
	mesh.material = RoomLight.adapt(material)
	cloud.mesh = mesh
	cloud.amount = options.get("count", 24)
	cloud.lifetime = options.get("seconds", 1.2)
	cloud.lifetime_randomness = 0.35
	cloud.direction = options.get("up", Vector3.UP)
	cloud.spread = options.get("spread", 60.0)
	var speed: float = options.get("speed", 1.0)
	cloud.initial_velocity_min = speed * 0.35
	cloud.initial_velocity_max = speed
	cloud.gravity = Vector3.DOWN * options.get("gravity", 2.0)
	cloud.damping_min = options.get("damping", 0.0)
	cloud.damping_max = cloud.damping_min * 1.4
	cloud.scale_amount_min = 0.6
	cloud.scale_amount_max = 1.35
	cloud.angle_min = -180.0
	cloud.angle_max = 180.0
	var spin: float = options.get("spin", 0.0)
	cloud.angular_velocity_min = -spin
	cloud.angular_velocity_max = spin
	if options.has("box"):
		cloud.emission_shape = CPUParticles3D.EMISSION_SHAPE_BOX
		cloud.emission_box_extents = options.box
	cloud.color = options.get("color", Color.WHITE)
	if options.has("colors"):
		var ramp := Gradient.new()
		var colors: Array = options.colors
		ramp.offsets = PackedFloat32Array(range(colors.size()).map(func(i: int) -> float: return float(i) / maxi(colors.size() - 1, 1)))
		ramp.colors = PackedColorArray(colors)
		cloud.color_initial_ramp = ramp
	var fade := Gradient.new()
	fade.offsets = PackedFloat32Array([0.0, 0.08, 0.65, 1.0])
	fade.colors = PackedColorArray([Color(1, 1, 1, 0), Color.WHITE, Color.WHITE, Color(1, 1, 1, 0)])
	cloud.color_ramp = fade
	cloud.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return cloud


static func confetti(parent: Node, at: Vector3, count := 90) -> void:
	Sfx.play(&"konfeti", at, -5.0)
	burst(parent, at, &"yildiz", {count = count, seconds = 2.6, size = 0.030, speed = 2.6, spread = 70.0, gravity = 2.4, damping = 0.9, spin = 260.0, bright = true,
		colors = [Color(0.95, 0.42, 0.36), Color(0.98, 0.78, 0.30), Color(0.40, 0.72, 0.62), Color(0.45, 0.62, 0.90), Color(0.85, 0.55, 0.80)]})


static func hearts(parent: Node, at: Vector3, count := 7) -> void:
	burst(parent, at, &"kalp", {count = count, seconds = 1.8, size = 0.060, speed = 0.55, spread = 35.0, gravity = -0.25, color = Color(0.94, 0.40, 0.48), bright = true, delay = 0.7})


static func flour(parent: Node, at: Vector3, count := 70) -> void:
	burst(parent, at, &"nokta", {count = count, seconds = 2.4, size = 0.30, speed = 1.5, spread = 85.0, gravity = 0.35, damping = 1.6, color = Color(1.0, 0.98, 0.94, 0.55)})


static func feathers(parent: Node, at: Vector3, count := 40) -> void:
	burst(parent, at, &"tuy", {count = count, seconds = 5.0, size = 0.075, speed = 2.0, spread = 80.0, gravity = 0.45, damping = 1.5, spin = 90.0})


static func splash(parent: Node, at: Vector3, count := 26, color := Color(0.80, 0.92, 1.0, 0.8)) -> void:
	burst(parent, at, &"nokta", {count = count, seconds = 0.7, size = 0.035, speed = 1.9, spread = 55.0, gravity = 7.0, color = color})
