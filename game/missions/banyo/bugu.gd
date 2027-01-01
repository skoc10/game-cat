extends Mission
## Buğulu İmza: sıcak suyu aç, ayna buğulansın, üstüne pati izi bırak.

const FOG_SECONDS := 5.0

var _mirror: Fixture
var _fog: MeshInstance3D
var _paint := StandardMaterial3D.new()
var _amount := 0.0
var _steam: CPUParticles3D


func begin() -> void:
	_mirror = house.fixture(&"banyo", "Ayna")
	_fog = MeshInstance3D.new()
	var disc := CylinderMesh.new()
	disc.top_radius = 0.262
	disc.bottom_radius = 0.262
	disc.height = 0.001
	disc.radial_segments = 48
	disc.rings = 1
	_paint.albedo_color = Color(0.93, 0.96, 0.97, 0.0)
	_paint.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	_paint.roughness = 1.0
	disc.material = _paint
	_fog.mesh = disc
	_fog.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_mirror.add_child(_fog)
	_fog.transform = Transform3D(Basis(Vector3.RIGHT, PI / 2.0), Vector3(0.0, 0.0, 0.016))
	_mirror.swatted.connect(_on_swat)
	_steam = Effects.stream(house, house.sink.to_global(Vector3(0.0, 0.90, -0.05)), &"nokta", {
		count = 26, seconds = 2.6, size = 0.26, speed = 0.45, spread = 22.0, gravity = -0.12, damping = 0.2, color = Color(1.0, 1.0, 1.0, 0.16)})
	_steam.emitting = false
	every(0.1, _breathe)


func _breathe() -> void:
	var hot := house.sink.is_on
	if _steam.emitting != hot:
		_steam.emitting = hot
	_amount = clampf(_amount + (0.1 / FOG_SECONDS if hot else -0.1 / 40.0), 0.0, 1.0)
	_paint.albedo_color.a = RoomLight.cover(smoothstep(0.0, 1.0, _amount) * 0.80)


func is_foggy() -> bool:
	return _amount > 0.75


func _on_swat(at: Vector3, normal: Vector3, _direction: Vector3) -> void:
	if not is_foggy():
		return
	var print_mark := Sprite3D.new()
	print_mark.texture = load("res://assets/textures/pati_izi.png")
	print_mark.pixel_size = 0.085 / 256.0
	print_mark.modulate = Color(0.36, 0.46, 0.50, 0.95)
	print_mark.shaded = true
	_mirror.add_child(print_mark)
	print_mark.global_transform = Transform3D(Basis.looking_at(-normal), at + normal * 0.004)
	finish()


func end() -> void:
	_steam.emitting = false
	_steam.create_tween().tween_callback(_steam.queue_free).set_delay(4.0)
	# Buğu ve iz ağır ağır kaybolur.
	var fog := _fog
	var tween := fog.create_tween()
	tween.tween_interval(30.0 if is_done else 0.1)
	tween.tween_property(_paint, "albedo_color:a", 0.0, 8.0)
	tween.tween_callback(fog.queue_free)


func hint() -> String:
	return key("_HINT")


func focus() -> Vector3:
	return _mirror.global_position


func where() -> Array[Vector3]:
	return [focus()] if is_foggy() else [house.sink.handle_at()]
