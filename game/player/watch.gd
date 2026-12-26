class_name Watch
extends Node3D
## Sol koldaki görev saati. Görev gelince titreşir, "dıt" der ve ekranında görevi gösterir.
##
## Kolu kaldırıp göze yaklaştırma işini Paws yapar; bu düğüm saatin kendisi ve ekranıdır.

const SCREEN := Vector2i(300, 246)
## Ekranın saat üstündeki yeri ve ölçüsü (metre).
const PLACE := Vector3(0.0, 0.0353, 0.045)
const SIZE := Vector2(0.0358, 0.0294)

var _view: SubViewport
var _title: Label
var _task: Label
var _score: Label
var _bar: ProgressBar
var _clock: Label
var _pages: Label
var _back: ColorRect
var _model: Node3D
var _buzz := 0.0
var _beep_in := 0.0


func _ready() -> void:
	_model = (load("res://assets/house/kol_saati.glb") as PackedScene).instantiate()
	add_child(_model)
	_build_screen()
	var quad := MeshInstance3D.new()
	var mesh := QuadMesh.new()
	mesh.size = SIZE
	quad.mesh = mesh
	# Yazının sağı patiye doğru (-Z), yukarısı kolun soluna (-X) bakar.
	quad.transform = Transform3D(Basis(Vector3.FORWARD, Vector3.LEFT, Vector3.UP), PLACE)
	var glass := StandardMaterial3D.new()
	glass.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	glass.albedo_texture = _view.get_texture()
	glass.albedo_color = Color(0.92, 0.92, 0.92)
	glass.disable_fog = true
	quad.material_override = glass
	quad.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	# Titrerken saatle birlikte oynar; ayrı dursaydı camın altında kalıp kararırdı.
	_model.add_child(quad)
	show_mission(null, 0, 0)


func set_strap(color: Color) -> void:
	Tint.apply(_model, color)


func _build_screen() -> void:
	_view = SubViewport.new()
	_view.size = SCREEN
	_view.disable_3d = true
	_view.render_target_update_mode = SubViewport.UPDATE_ONCE
	add_child(_view)
	_back = ColorRect.new()
	_back.color = Color(0.10, 0.17, 0.18)
	_back.size = SCREEN
	_view.add_child(_back)
	_clock = _label(Vector2(14, 6), 26, Color(0.65, 0.80, 0.78), 160)
	_pages = _label(Vector2(150, 6), 26, Color(0.65, 0.80, 0.78), 136)
	_pages.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	_title = _label(Vector2(12, 38), 27, Color(0.98, 0.80, 0.40), 276)
	_task = _label(Vector2(12, 72), 31, Color(1.0, 0.98, 0.93), 276)
	_task.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_task.size.y = 122
	_task.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	_task.add_theme_constant_override("line_spacing", -4)
	_score = _label(Vector2(12, 196), 36, Color(1.0, 0.98, 0.93), 276)
	_bar = ProgressBar.new()
	_bar.show_percentage = false
	_bar.position = Vector2(106, 212)
	_bar.size = Vector2(178, 18)
	for part: Array in [["background", Color(0.25, 0.36, 0.37)], ["fill", Color(0.98, 0.75, 0.32)]]:
		var style := StyleBoxFlat.new()
		style.bg_color = part[1]
		style.set_corner_radius_all(9)
		_bar.add_theme_stylebox_override(part[0], style)
	_view.add_child(_bar)


func _label(at: Vector2, size: int, color: Color, wide: float) -> Label:
	var label := Label.new()
	label.auto_translate_mode = Node.AUTO_TRANSLATE_MODE_DISABLED
	label.position = at
	label.size = Vector2(wide, size * 1.4)
	label.clip_text = false
	label.add_theme_font_size_override("font_size", size)
	label.add_theme_color_override("font_color", color)
	_view.add_child(label)
	return label


## Ekranda bu görev yazar; index ve total kaçıncı görev olduğudur.
func show_mission(mission: Mission, index: int, total: int) -> void:
	_title.text = mission.title() if mission else ""
	_task.text = mission.task() if mission else tr("TASK_NONE")
	_score.text = mission.score() if mission else ""
	# Çubuk sayının bittiği yerde başlar: "0.0/2 m" gibi uzun yazıda kısalır, sığmazsa hiç çıkmaz.
	var from := _score.position.x + _score.get_theme_font(&"font").get_string_size(_score.text, HORIZONTAL_ALIGNMENT_LEFT, -1, 36).x + 16.0
	_bar.position.x = from
	_bar.size.x = 284.0 - from
	_bar.visible = mission != null and mission.goal > 1 and _bar.size.x > 50.0
	_bar.value = 100.0 * mission.count / mission.goal if mission else 0.0
	_pages.text = "%d/%d" % [index + 1, total] if total > 1 else ""
	_redraw()


func set_clock(text: String) -> void:
	if _clock.text != text:
		_clock.text = text
		_redraw()


func shown_text() -> String:
	return _task.text


## Yeni görev: titreşim ve "dıt dıt".
func buzz() -> void:
	_buzz = 1.0
	_beep_in = 0.10
	Sfx.play(&"saat_titre", global_position, -4.0)


func is_buzzing() -> bool:
	return _buzz > 0.0


func _redraw() -> void:
	_view.render_target_update_mode = SubViewport.UPDATE_ONCE


func _process(delta: float) -> void:
	if _buzz <= 0.0:
		return
	_buzz = maxf(0.0, _buzz - delta)
	if _beep_in > 0.0:
		_beep_in -= delta
		if _beep_in <= 0.0:
			Sfx.play(&"saat_dit", global_position, -2.0)
	# Titreşim saatte görülür, elde hissedilir.
	var shake := 0.0011 * _buzz
	_model.position = Vector3(randf_range(-shake, shake), randf_range(0.0, shake), randf_range(-shake, shake))
	_back.color = Color(0.10, 0.17, 0.18).lerp(Color(0.26, 0.52, 0.52), 0.5 + 0.5 * sin(_buzz * 40.0)) if _buzz > 0.0 else Color(0.10, 0.17, 0.18)
	_redraw()
