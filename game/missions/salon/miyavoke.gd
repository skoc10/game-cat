extends Arcade
## Miyavoke (mini oyun): kedi sahnede şarkı söyler. Kalp çizgiye gelince miyavlar, pati çizgiye gelince pati atar.
## Şarkı tools/blender/make_karaoke.py ile yazıldı; notaların anları karaoke.json dosyasındadır.

const SONG := "res://assets/music/karaoke.ogg"
const CHART := "res://assets/music/karaoke.json"
const SCREEN_SIZE := Vector2(0.44, 0.30)
## Makinenin camı: ortası ve arkaya yatıklığı (8 derece).
const SCREEN := Transform3D(Vector3.RIGHT, Vector3(0.0, 0.9903, -0.1392), Vector3(0.0, 0.1392, 0.9903), Vector3(0.0, 0.4235, 0.1645))
## Nota ekranın tepesinden çizgiye bu sürede iner (saniye).
const AHEAD := 1.9
const LINE := -0.095
const LANE := 0.095
const PERFECT := 0.075
const CLOSE := 0.18
## Notaların bu kadarı tutturulursa gösteri başarılıdır.
const PASS := 0.5
const LOOKS := {&"miyav": [&"kalp", Color(1.0, 0.45, 0.60)], &"pati": [&"pati_izi", Color(0.50, 0.72, 1.0)]}
const LIGHTS: Array[Color] = [Color(1.0, 0.45, 0.70), Color(0.50, 0.70, 1.0), Color(1.0, 0.82, 0.40), Color(0.55, 0.95, 0.75)]


class Note:
	var at: float
	var kind: StringName
	var pitch: float
	var sheet: MeshInstance3D
	var done := false


var hits := 0

var _notes: Array[Note] = []
var _beat := 0.5
var _player: AudioStreamPlayer
var _screen: Node3D
var _lamps: Array[OmniLight3D] = []
var _pads := {}
var _time := 0.0
var _last_beat := -1
var _combo: Label3D
var _voice: AudioStreamPlayer


func _init() -> void:
	super()
	room = &"kedi"
	own_music = true


func begin() -> void:
	var chart: Dictionary = (load(CHART) as JSON).data
	_beat = 60.0 / float(chart.vurus)
	for one: Dictionary in chart.notalar:
		var note_ := Note.new()
		note_.at = one.an
		note_.kind = StringName(one.tur)
		note_.pitch = pow(2.0, (float(one.get("nota", 69)) - 69.0) / 12.0)
		_notes.append(note_)
	_player = AudioStreamPlayer.new()
	_player.stream = load(SONG)
	_player.bus = &"Radyo"
	add_child(_player)
	_voice = AudioStreamPlayer.new()
	_voice.stream = Sfx.stream(&"miyav_nota")
	_voice.bus = &"Efekt"
	add_child(_voice)
	_build_screen()
	cat.meowed.connect(_on_sung.bind(&"miyav"))


## Kedi sahnede, mikrofonun önünde mi?
func _on_stage() -> bool:
	var stage := house.fixture(&"kedi", "Sahne")
	var at := stage.global_transform.affine_inverse() * cat.global_position
	return cat.holder == null and absf(at.x) < 0.60 and absf(at.z) < 0.42 and at.y > 0.10 and at.y < 0.60


func _build_screen() -> void:
	var machine := house.fixture(&"kedi", "Karaoke")
	_screen = Node3D.new()
	_screen.name = "Oyun"
	machine.add_child(_screen)
	_screen.transform = SCREEN
	_sheet(SCREEN_SIZE, Vector3.ZERO, Color(0.30, 0.20, 0.42), null, 0)
	for kind: StringName in LOOKS:
		var x := -LANE if kind == &"miyav" else LANE
		_sheet(Vector2(0.15, SCREEN_SIZE.y - 0.02), Vector3(x, 0.0, 0.0012), Color(LOOKS[kind][1], 0.22), null, 1)
		_pads[kind] = _sheet(Vector2(0.085, 0.085), Vector3(x, LINE, 0.0024), Color(1.0, 1.0, 1.0, 0.40), LOOKS[kind][0], 2)
	_sheet(Vector2(SCREEN_SIZE.x - 0.05, 0.005), Vector3(0.0, LINE, 0.0020), Color(1.0, 1.0, 1.0, 0.85), null, 2)
	_combo = Label3D.new()
	_combo.font = Ui.TITLE_FONT
	_combo.font_size = 64
	_combo.outline_size = 16
	_combo.pixel_size = 0.0007
	_combo.position = Vector3(0.0, 0.10, 0.006)
	_combo.render_priority = 5
	_combo.outline_render_priority = 4
	_combo.modulate = Color(1.0, 0.88, 0.50)
	_screen.add_child(_combo)


## Ekrandaki düz parça; kendi ışığıyla parlar.
func _sheet(size: Vector2, at: Vector3, color: Color, picture: Variant, order: int) -> MeshInstance3D:
	var sheet := MeshInstance3D.new()
	var quad := QuadMesh.new()
	quad.size = size
	var paint := StandardMaterial3D.new()
	paint.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	paint.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	paint.albedo_color = color
	paint.render_priority = order
	if picture:
		paint.albedo_texture = load(Effects.FOLDER % picture)
	quad.material = paint
	sheet.mesh = quad
	sheet.position = at
	sheet.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	sheet.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
	_screen.add_child(sheet)
	return sheet


func _start() -> void:
	points = 0
	streak = 0
	hits = 0
	_time = 0.0
	_last_beat = -1
	for one in _notes:
		one.done = false
	playing = true
	cat.singing = true
	_player.play()
	for i in 2:
		var lamp := OmniLight3D.new()
		lamp.omni_range = 1.8
		lamp.light_energy = 0.9
		lamp.light_specular = 0.2
		_screen.get_parent().add_child(lamp)
		lamp.position = Vector3(-0.7 + 1.4 * i, 0.95, 0.75)
		_lamps.append(lamp)
	note("MIYAVOKE_KEYS")
	shout("GAME_GO", GOOD)
	progressed.emit(self)


func _process(delta: float) -> void:
	if is_done:
		return
	if not playing:
		if _on_stage():
			_start()
		return
	# Hoparlörden duyulan an: çalarınki kademe kademe ilerler, araları kare süresi doldurur.
	_time += delta
	# Ekransız denemede oyun gerçek zamandan hızlı akar; orada yalnız oyunun saati geçerlidir.
	if _player.playing and DisplayServer.get_name() != "headless":
		var heard := _player.get_playback_position() + AudioServer.get_time_since_last_mix() - AudioServer.get_output_latency()
		_time = heard if absf(heard - _time) > 0.06 else lerpf(_time, heard, 0.1)
	for one in _notes:
		_show(one)
		if not one.done and _time > one.at + CLOSE:
			one.done = true
			_miss()
	_dance()
	if not _on_stage():
		_finale(false)
	elif _notes.all(func(one: Note) -> bool: return one.done) and _time > _notes[-1].at + 1.6:
		_finale(true)


func _show(one: Note) -> void:
	var left_ := one.at - _time
	if one.done or left_ > AHEAD or left_ < -CLOSE:
		if one.sheet:
			one.sheet.queue_free()
			one.sheet = null
		return
	var x := -LANE if one.kind == &"miyav" else LANE
	if one.sheet == null:
		one.sheet = _sheet(Vector2(0.075, 0.075), Vector3.ZERO, LOOKS[one.kind][1], LOOKS[one.kind][0], 3)
	var high := SCREEN_SIZE.y * 0.5 - 0.035
	one.sheet.position = Vector3(x, minf(high, lerpf(LINE, high, left_ / AHEAD)), 0.0036)
	var grow := smoothstep(AHEAD, AHEAD - 0.25, left_)
	one.sheet.scale = Vector3.ONE * (0.2 + 0.8 * grow)


## Işıklar ve seyirci oyuncaklar vuruşla birlikte zıplar.
func _dance() -> void:
	var beat := floori(_time / _beat)
	var share := _time / _beat - beat
	for i in _lamps.size():
		_lamps[i].light_energy = 1.3 - 0.7 * share
	_screen.scale = Vector3.ONE * (1.0 + 0.012 * (1.0 - share))
	if beat == _last_beat:
		return
	_last_beat = beat
	for i in _lamps.size():
		_lamps[i].light_color = LIGHTS[(beat + i * 2) % LIGHTS.size()]
	var stage := house.fixture(&"kedi", "Sahne").global_position
	for item in house.items(&"kedi"):
		if item.stuff == &"yumusak" and not item.held and item.global_position.distance_to(stage) < 2.2 and item.global_position.y < 0.5:
			item.apply_central_impulse(Vector3.UP * item.mass * randf_range(0.7, 1.1))


func _unhandled_input(event: InputEvent) -> void:
	if playing and event.is_action_pressed("paw"):
		_on_sung(&"pati")


func _on_sung(kind: StringName) -> void:
	if not playing or is_done:
		return
	var best: Note = null
	for one in _notes:
		if not one.done and one.kind == kind and absf(one.at - _time) < CLOSE and (best == null or absf(one.at - _time) < absf(best.at - _time)):
			best = one
	_flash(kind, best != null)
	if kind == &"miyav":
		# Boşa söylenen miyav biraz detone çıkar.
		_voice.pitch_scale = best.pitch if best else 0.84
		_voice.volume_db = -3.0 if best else -9.0
		_voice.play()
	elif best:
		Sfx.play(&"alkis", cat.eye_position(), -14.0, 1.5)
	if best == null:
		return
	best.done = true
	hits += 1
	var perfect := absf(best.at - _time) < PERFECT
	streak += 1
	points += (100 if perfect else 60) + 5 * mini(streak, 20)
	var x := -LANE if kind == &"miyav" else LANE
	var spot := _screen.global_transform * Vector3(x, LINE, 0.02)
	Effects.burst(house, spot, &"yildiz" if perfect else LOOKS[kind][0], {
		count = 5, seconds = 0.6, size = 0.03, speed = 0.45, spread = 90.0, up = _screen.global_basis.z, gravity = 0.4, color = LOOKS[kind][1].lightened(0.3), bright = true})
	_combo.text = "x%d" % streak if streak > 1 else ""
	if streak in [10, 20, 30, 40]:
		shout(tr("GAME_STREAK").format({n = streak}), GREAT)
	progressed.emit(self)


func _miss() -> void:
	streak = 0
	_combo.text = ""
	progressed.emit(self)


func _flash(kind: StringName, good: bool) -> void:
	var pad: MeshInstance3D = _pads[kind]
	var paint: StandardMaterial3D = pad.mesh.material
	paint.albedo_color = LOOKS[kind][1].lightened(0.4) if good else Color(0.6, 0.6, 0.7, 0.8)
	pad.scale = Vector3.ONE * 1.25
	var tween := pad.create_tween().set_parallel()
	tween.tween_property(pad, "scale", Vector3.ONE, 0.18)
	tween.tween_property(paint, "albedo_color", Color(1.0, 1.0, 1.0, 0.40), 0.22)


## Şarkı bitti ya da kedi sahneden indi.
func _finale(to_the_end: bool) -> void:
	_quiet()
	if to_the_end and hits >= ceili(_notes.size() * PASS):
		var stage := house.fixture(&"kedi", "Sahne").global_position
		Sfx.play(&"alkis", stage, 2.0)
		Effects.confetti(house, stage + Vector3.UP * 0.9, 80)
		finish()
	else:
		story.retry(self)
		Sfx.play(&"yanlis", cat.eye_position(), -5.0)


func _quiet() -> void:
	playing = false
	cat.singing = false
	_player.stop()
	note()
	for one in _notes:
		if one.sheet:
			one.sheet.queue_free()
			one.sheet = null
	for lamp in _lamps:
		lamp.queue_free()
	_lamps.clear()


func score() -> String:
	return tr("RECORD_POINTS").format({n = points}) if playing else ""


func record() -> float:
	return maxf(1.0, points)


func end() -> void:
	_quiet()
	_screen.queue_free()


func focus() -> Vector3:
	return cat.eye_position()


func where() -> Array[Vector3]:
	return [] if playing else [house.fixture(&"kedi", "Sahne").global_position + Vector3.UP * 0.25]
