class_name Daylight
extends Node3D
## Günün saati: güneş, gökyüzü, pencerelerden gelen ışık ve tavan lambaları.
##
## Her odanın pencere ışığı yalnızca kendi duvarlarını aydınlatır; gölgesiz ışık duvardan geçtiği için
## öteki odaların kabuğu ayrı görünürlük katmanındadır.

## Oda kabuklarının ilk katmanı. Eşyalar 1. katmandadır.
const SHELL_LAYER := 10

## air: seken ışığın hesaplandığı alanın (12,8 m) dışında kalan odaya verilen ortalama ışık, doğrusal. Salonun ucundan
## bakınca kedi odası orada kalır; gökyüzünden alsaydı lacivert görünürdü.
const TIMES := {
	&"sabah": {
		sun = Vector2(33, 36), sun_color = Color(1.0, 0.89, 0.72), sun_energy = 7.0, window = 4.0, window_color = Color(0.82, 0.90, 1.0), lamps = 0.0,
		top = Color(0.42, 0.66, 0.90), horizon = Color(0.86, 0.91, 0.94), ambient = 0.60, air = Color(0.64, 0.41, 0.35), exposure = 1.12,
		dome_top = Color(0.50, 0.75, 1.0), dome_low = Color(1.0, 0.90, 0.93), dome = 2.0, night = 0.0, rainbow = 1.0,
	},
	&"ogle": {
		sun = Vector2(36, 64), sun_color = Color(1.0, 0.94, 0.82), sun_energy = 7.5, window = 4.6, window_color = Color(0.86, 0.93, 1.0), lamps = 0.0,
		top = Color(0.36, 0.62, 0.92), horizon = Color(0.84, 0.91, 0.96), ambient = 0.64, air = Color(0.60, 0.45, 0.39), exposure = 1.05,
		dome_top = Color(0.42, 0.72, 1.0), dome_low = Color(0.93, 0.96, 1.0), dome = 2.3, night = 0.0, rainbow = 0.0,
	},
	&"ikindi": {
		sun = Vector2(30, -62), sun_color = Color(1.0, 0.82, 0.58), sun_energy = 7.0, window = 4.0, window_color = Color(0.95, 0.90, 0.84), lamps = 0.0,
		top = Color(0.46, 0.64, 0.84), horizon = Color(0.96, 0.88, 0.76), ambient = 0.60, air = Color(0.60, 0.34, 0.24), exposure = 1.12,
		dome_top = Color(0.58, 0.76, 1.0), dome_low = Color(1.0, 0.89, 0.80), dome = 2.0, night = 0.0, rainbow = 0.0,
	},
	&"aksam": {
		sun = Vector2(17, -30), sun_color = Color(1.0, 0.68, 0.46), sun_energy = 6.0, window = 2.6, window_color = Color(1.0, 0.79, 0.74), lamps = 0.75,
		top = Color(0.36, 0.42, 0.66), horizon = Color(0.98, 0.70, 0.50), ambient = 0.52, air = Color(0.64, 0.27, 0.20), exposure = 1.16,
		dome_top = Color(0.58, 0.52, 0.90), dome_low = Color(1.0, 0.70, 0.62), dome = 1.3, night = 0.25, rainbow = 0.0,
	},
	&"yagmur": {
		sun = Vector2(32, 62), sun_color = Color(0.50, 0.62, 0.92), sun_energy = 0.22, window = 0.30, window_color = Color(0.45, 0.58, 0.95), lamps = 1.0,
		top = Color(0.02, 0.03, 0.07), horizon = Color(0.05, 0.07, 0.13), ambient = 0.26, air = Color(0.38, 0.18, 0.14), exposure = 1.36,
		dome_top = Color(0.17, 0.21, 0.46), dome_low = Color(0.36, 0.39, 0.66), dome = 0.62, night = 0.0, rainbow = 0.0,
	},
	&"gece": {
		sun = Vector2(32, 40), sun_color = Color(0.55, 0.68, 1.0), sun_energy = 0.85, window = 0.55, window_color = Color(0.45, 0.58, 0.95), lamps = 1.0,
		top = Color(0.03, 0.05, 0.14), horizon = Color(0.10, 0.14, 0.28), ambient = 0.30, air = Color(0.39, 0.20, 0.17), exposure = 1.28,
		dome_top = Color(0.13, 0.15, 0.42), dome_low = Color(0.42, 0.38, 0.72), dome = 0.55, night = 1.0, rainbow = 0.0,
	},
}

var time: StringName = &""

## Işığın duvarlardan sekmesi hesaplanmıyorsa ortam ışığı gökten değil, ahşap ve duvar kâğıdından dönmüş
## gibi sıcak bir renkten gelir; yoksa oda mavileşir.
const WARM_AIR := Color(0.94, 0.76, 0.58)
## Seken ışık hesaplanmadığında ortam ışığının payı.
const PLAIN_AIR := 0.62
const LAMP_AIR := 0.24
## Bahçenin ötesi ve pencerelerden görünen gök; evi aydınlatmaz, yalnızca görünür.
const FAR_LAND: ShaderMaterial = preload("res://game/world/surfaces/ufuk.tres")
const SKY_DOME: ShaderMaterial = preload("res://game/world/surfaces/gokkubbe.tres")
## Ay, ışığının geldiği yerde değil, güney pencerelerinden görünen bir yerde durur.
const MOON := Vector3(0.219, 0.423, 0.879)

## Odası görünmeyen ışık bu sürede söner, görünen bu sürede yanar (saniye).
const FADE := 0.35

var _windows: Array[AreaLight3D] = []
var _lamps: Array[Light3D] = []
var _all: Array[Light3D] = []
var _now := {}
var _turn: Tween
## Işığı açık odalar (bit başına bir oda).
var _seen := ~0
## Tarayıcı sürümünde o saatin seken ışığı.
var _record: RoomLight
var _recorded := RoomLight.is_needed()
var _web_sun: WebSun

@onready var _sun: DirectionalLight3D = $Sun
@onready var _environment: Environment = $WorldEnvironment.environment


func _ready() -> void:
	Settings.quality_changed.connect(_match_quality)
	_match_quality()


## Düşük kalitede duvarlardan seken ışık hesaplanmaz; onun yerini biraz daha güçlü ortam ışığı tutar.
func _match_quality() -> void:
	var quality := Settings.quality
	if _recorded:
		_match_recorded(quality)
		return
	_environment.sdfgi_enabled = quality > Settings.QUALITY_LOW
	RenderingServer.environment_set_ssao_quality(RenderingServer.ENV_SSAO_QUALITY_VERY_LOW if quality == Settings.QUALITY_LOW else RenderingServer.ENV_SSAO_QUALITY_MEDIUM, true, 0.5, 2, 50.0, 300.0)
	_environment.ambient_light_color = WARM_AIR
	_environment.ambient_light_sky_contribution = 0.12 if quality == Settings.QUALITY_LOW else 0.0
	# Yarım çözünürlük kareyi 1,5 ms kısaltır ama ince kenarlarda hafif bir tırtık bırakır.
	RenderingServer.gi_set_use_half_resolution(quality == Settings.QUALITY_MEDIUM)
	get_viewport().msaa_3d = Viewport.MSAA_DISABLED if quality == Settings.QUALITY_LOW else Viewport.MSAA_2X
	get_viewport().screen_space_aa = Viewport.SCREEN_SPACE_AA_FXAA if quality == Settings.QUALITY_LOW else Viewport.SCREEN_SPACE_AA_DISABLED
	if not _now.is_empty():
		_show(_now)


## Tarayıcı sürümü: seken ışık kayıttan gelir, düşük kalitede de aynıdır.
func _match_recorded(quality: int) -> void:
	_environment.sdfgi_enabled = false
	_environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	# Köşe gölgesi açıkken motor 1'den parlak her yeri tek renge keser.
	_environment.ssao_enabled = false
	if _web_sun == null:
		_web_sun = WebSun.over_house(_sun, _windows)
		add_child(_web_sun)
		# Motorun güneşi yalnızca gökte durur; eve düşen güneşi gölgelendiriciler hesaplar.
		_sun.sky_mode = DirectionalLight3D.SKY_MODE_SKY_ONLY
		_sun.shadow_enabled = false
	_web_sun.match_quality(quality)
	if not _now.is_empty():
		_show(_now)


## Kayıttaki ışığı gölgelendiricilere verir; seconds sürerse iki saat arasında yavaşça geçilir.
func _show_record(name: StringName, seconds: float) -> void:
	var next: RoomLight = load(RoomLight.FILE % name)
	if seconds <= 0.0 or _record == null:
		_record = next
		RenderingServer.global_shader_parameter_set(&"room_light", next.texture())
		RenderingServer.global_shader_parameter_set(&"room_light_turn", 0.0)
		return
	RenderingServer.global_shader_parameter_set(&"room_light_next", next.texture())
	var turn := create_tween().set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN_OUT)
	turn.tween_method(func(t: float) -> void: RenderingServer.global_shader_parameter_set(&"room_light_turn", t), 0.0, 1.0, seconds)
	turn.tween_callback(_show_record.bind(name, 0.0))


## Kaydı okumayan ufak tefek (toz, cam, notalar) kedinin çevresindeki ortalama ışığı alır.
func _match_air(eye: Vector3) -> void:
	_set_air(_record.around(eye))


## Ortam ışığı; light doğrusal ışık değeridir.
func _set_air(light: Color) -> void:
	var power := maxf(maxf(light.r, light.g), maxf(light.b, 0.01))
	_environment.ambient_light_color = (light / power).linear_to_srgb()
	_environment.ambient_light_energy = power


## Aynalar için havanın renk ayarsız eşi: aynı gök ve ortam ışığı, ama ham ışık değerleriyle.
## Seken ışık burada hesaplanmaz: her görüntü kendi haritasını kurar, ayna açılırken oyun 40 ms takılırdı.
func plain_air() -> Environment:
	var air: Environment = _environment.duplicate()
	air.tonemap_mode = Environment.TONE_MAPPER_LINEAR
	air.tonemap_exposure = 1.0
	air.adjustment_enabled = false
	air.glow_enabled = false
	air.ssao_enabled = false
	air.ssil_enabled = false
	air.ssr_enabled = false
	air.sdfgi_enabled = false
	air.ambient_light_color = WARM_AIR.lerp(Color.WHITE, 0.45)
	air.ambient_light_sky_contribution = 0.12
	# Lambaların duvarlardan seken payı da ortam ışığına eklenir.
	air.ambient_light_energy = _now.ambient * PLAIN_AIR + _now.lamps * LAMP_AIR
	return air


## Şimşek: gökyüzü iki kez parlayıp söner.
func flash() -> void:
	var calm := _sun.light_energy
	var tween := create_tween()
	for power: float in [3.4, 0.3, 2.2]:
		tween.tween_property(_sun, "light_energy", power, 0.05)
	tween.tween_property(_sun, "light_energy", calm, 0.5)


## Evin kabuğu ve bahçe; tarayıcı sürümünde güneşin haritası bunları hep çizer.
func set_shell(shell: Node) -> void:
	if _web_sun:
		_web_sun.shell = shell


## Pencerenin içine, odaya bakan ışık koyar. at camın ortası, inward odanın içi.
func add_window(room: int, at: Vector3, inward: Vector3, size: Vector2) -> void:
	var light := AreaLight3D.new()
	light.area_size = size * 0.92
	light.area_range = 6.0
	light.light_cull_mask = _mask(room)
	light.transform = Transform3D(Basis.looking_at(inward), at + inward * 0.06)
	light.set_meta(&"room", room)
	add_child(light)
	_windows.append(light)
	_all.append(light)


## always: gündüz de yanar (holün güneyi pencereden uzaktır).
func add_lamp(room: int, at: Vector3, always := false) -> void:
	var light := OmniLight3D.new()
	light.omni_range = 5.0
	light.omni_attenuation = 1.1
	light.light_color = Color(1.0, 0.90, 0.80)
	light.light_cull_mask = _mask(room)
	light.light_size = 0.06
	light.position = at
	light.set_meta(&"always", always)
	light.set_meta(&"room", room)
	add_child(light)
	_lamps.append(light)
	_all.append(light)


func _mask(room: int) -> int:
	return 1 | 1 << (SHELL_LAYER + room) | Cat.PAWS_LAYER | Cat.BODY_LAYER


## Saati değiştirir; seconds verilirse ışık yavaşça döner.
func set_time(name: StringName, seconds := 0.0) -> void:
	time = name
	if _recorded:
		_show_record(name, seconds)
	var goal: Dictionary = TIMES[name]
	if _turn:
		_turn.kill()
	if seconds <= 0.0 or _now.is_empty():
		_show(goal)
		return
	var start := _now.duplicate()
	_turn = create_tween().set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN_OUT)
	_turn.tween_method(func(t: float) -> void:
		var between := {}
		for key: String in goal:
			between[key] = lerp(start[key], goal[key], t)
		_show(between), 0.0, 1.0, seconds)


func _show(now: Dictionary) -> void:
	_now = now
	_sun.light_color = now.sun_color
	_sun.light_energy = now.sun_energy
	# x ufuktan yükseklik; y güneyden batıya (eksi ise doğuya) sapma, derece
	_sun.rotation = Vector3(-deg_to_rad(now.sun.x), -deg_to_rad(now.sun.y), 0.0)
	var sky := _environment.sky.sky_material as ProceduralSkyMaterial
	sky.sky_top_color = now.top
	sky.sky_horizon_color = now.horizon
	sky.ground_horizon_color = now.horizon.lerp(Color(0.5, 0.6, 0.4), 0.35)
	sky.ground_bottom_color = Color(0.36, 0.45, 0.28) * clampf(now.ambient * 1.6, 0.1, 1.0)
	if _environment.sdfgi_enabled:
		_set_air(now.air)
	elif not _recorded:
		_environment.ambient_light_energy = now.ambient * PLAIN_AIR
	_environment.tonemap_exposure = now.exposure
	_show_far(now)
	Effects.air = Color(1.05, 1.05, 1.05).lerp(Color(1.08, 1.02, 0.92), now.lamps)
	for light in _windows:
		light.light_color = now.window_color
		light.set_meta(&"power", now.window)
	for light in _lamps:
		light.set_meta(&"power", 1.4 * maxf(now.lamps, 0.85 if light.get_meta(&"always") else 0.0))
	_apply(1.0)


## Uzaktaki tepelerin, bulutların ve göğün renkleri. Hepsi doğrusal ışık değeridir.
func _show_far(now: Dictionary) -> void:
	var toward := _sun.basis.z
	var sun: Color = now.sun_color.srgb_to_linear() * now.sun_energy
	var low: Color = now.dome_low.srgb_to_linear() * now.dome
	var top: Color = now.dome_top.srgb_to_linear() * now.dome
	var shade := low.lerp(top, 0.35) * 0.62 + sun * 0.16
	var night: float = now.night
	FAR_LAND.set_shader_parameter(&"toward_sun", toward)
	FAR_LAND.set_shader_parameter(&"sunny", _light(sun * 0.55 + shade * 0.5))
	FAR_LAND.set_shader_parameter(&"shady", _light(shade))
	FAR_LAND.set_shader_parameter(&"haze", _light(low))
	FAR_LAND.set_shader_parameter(&"lamps", lerpf(1.6, 2.6, now.lamps))
	SKY_DOME.set_shader_parameter(&"top", _light(top))
	SKY_DOME.set_shader_parameter(&"low", _light(low))
	var moon := night > 0.5
	SKY_DOME.set_shader_parameter(&"disc_way", MOON if moon else toward)
	SKY_DOME.set_shader_parameter(&"disc", Vector3(2.6, 2.2, 1.35) if moon else _light(now.sun_color.srgb_to_linear().lerp(Color(1.0, 0.62, 0.12), 0.45)) * 5.0)
	SKY_DOME.set_shader_parameter(&"glow", _light(sun * (0.30 if moon else 0.12)))
	SKY_DOME.set_shader_parameter(&"shown", smoothstep(0.3, 0.8, now.sun_energy))
	SKY_DOME.set_shader_parameter(&"asleep", float(moon))
	SKY_DOME.set_shader_parameter(&"night", night)
	SKY_DOME.set_shader_parameter(&"rainbow", now.rainbow)


static func _light(color: Color) -> Vector3:
	return Vector3(color.r, color.g, color.b)


## Yalnızca bu odaların ışığı açık kalır; ekran kartının yükü böyle yarıya iner.
func show_rooms(rooms: PackedInt32Array) -> void:
	_seen = 0
	for room in rooms:
		_seen |= 1 << room


func _process(delta: float) -> void:
	_apply(delta / FADE)
	if _recorded and _record:
		var camera := get_viewport().get_camera_3d()
		if camera:
			_match_air(camera.global_position)


func _apply(step: float) -> void:
	for light: Light3D in _all:
		var power: float = light.get_meta(&"power", 0.0)
		var wanted: float = power if _seen & 1 << int(light.get_meta(&"room")) else 0.0
		light.light_energy = move_toward(light.light_energy, wanted, maxf(power, 1.0) * step)
		light.visible = light.light_energy > 0.0
