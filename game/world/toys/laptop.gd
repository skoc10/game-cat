class_name Laptop
extends Toy
## Çalışma masasındaki dizüstü bilgisayar: klavyenin üstünde gezen kedi ekrana bir sürü harf döker.

## Kedi klavyedeyken geçen her an; seconds bu duyurudan beri geçen süre.
signal typed(seconds: float)

## Camın ortası ve arkaya yatıklığı (15 derece); camın ölçüsü.
const SCREEN := Transform3D(Vector3.RIGHT, Vector3(0.0, 0.9659, -0.2588), Vector3(0.0, 0.2588, 0.9659), Vector3(0.0, 0.1296, -0.0930))
const GLASS := Vector2(0.286, 0.176)
const COLUMNS := 21
const LINES := 6
const LETTERS := "asdfghjklqwertyuopzxcvbnm,.;?!0123456789"
const PAPER := Color(0.93, 0.90, 0.96)
const MINT := Color(0.72, 0.93, 0.84)
const INK := Color(0.42, 0.28, 0.40)
const BAR := Color(0.95, 0.56, 0.69)
## Kedi gidince yazdıkları bu kadar sonra silinir (saniye).
const FORGET := 20.0

var _text := ""
var _page: StandardMaterial3D
var _words: Label3D
var _next := 0.0
var _idle := 0.0
var _busy := 0.0
var _last := "a"


func fit() -> void:
	var screen := Node3D.new()
	screen.transform = SCREEN
	add_child(screen)
	_page = _sheet(screen, GLASS, Vector3.ZERO, PAPER)
	_sheet(screen, Vector2(GLASS.x, 0.020), Vector3(0.0, GLASS.y * 0.5 - 0.010, 0.0006), BAR)
	for i in 3:
		_sheet(screen, Vector2(0.008, 0.008), Vector3(0.112 + i * 0.012, GLASS.y * 0.5 - 0.010, 0.0010), Color(1.0, 0.94, 0.96))
	_words = Label3D.new()
	_words.font = preload("res://game/ui/title_font.tres")
	_words.pixel_size = 0.00046
	_words.outline_size = 0
	_words.shaded = false
	_words.modulate = INK
	_words.horizontal_alignment = HORIZONTAL_ALIGNMENT_LEFT
	_words.vertical_alignment = VERTICAL_ALIGNMENT_TOP
	_words.width = GLASS.x / _words.pixel_size
	screen.add_child(_words)
	show_recipe()


func _sheet(parent: Node3D, size: Vector2, at: Vector3, color: Color) -> StandardMaterial3D:
	var paint := StandardMaterial3D.new()
	paint.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	paint.albedo_color = color
	var quad := QuadMesh.new()
	quad.size = size
	quad.material = paint
	var sheet := MeshInstance3D.new()
	sheet.mesh = quad
	sheet.position = at
	sheet.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	sheet.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
	parent.add_child(sheet)
	return paint


## Boştayken ekranda yarım kalmış bir tarif durur.
func show_recipe() -> void:
	_text = ""
	_print("LAPTOP_IDLE", 38, PAPER)


## Kedinin yazdıkları bir sipariş oldu.
func show_order() -> void:
	_text = ""
	_busy = 14.0
	_print("LAPTOP_ORDER", 50, MINT)
	_words.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_words.position.x = 0.0
	Sfx.play(&"bildirim", base.to_global(SCREEN.origin), 1.0)


func _print(text: String, size: int, paper: Color) -> void:
	_page.albedo_color = paper
	_words.text = text
	_words.font_size = size
	_words.horizontal_alignment = HORIZONTAL_ALIGNMENT_LEFT
	_words.position = Vector3(-GLASS.x * 0.5 + 0.012, GLASS.y * 0.5 - 0.028, 0.0008)


func is_typing() -> bool:
	if cat == null or cat.holder or not cat.is_on_floor():
		return false
	var at := feet()
	return absf(at.x) < 0.20 and at.z > -0.10 and at.z < 0.17 and at.y > 0.0 and at.y < 0.06


func _physics_process(delta: float) -> void:
	_busy -= delta
	if _busy > 0.0:
		return
	if not is_typing():
		_idle += delta
		if _idle > FORGET and (_text or _page.albedo_color == MINT):
			show_recipe()
		return
	_idle = 0.0
	typed.emit(delta)
	# Gezinen kedi hızlı, duran kedi ağır ağır yazar.
	_next -= delta * (1.0 if cat.ground_speed() > 0.12 else 0.55)
	if _next <= 0.0:
		_next = randf_range(0.05, 0.13)
		_type()


func _type() -> void:
	var luck := randf()
	if luck > 0.985:
		_last = tr("SCALE_CAT") + "!"
	elif luck > 0.45:
		_last = LETTERS[randi() % LETTERS.length()]
	elif _last.length() > 1:
		_last = " "
	var was := _text
	_text += _last
	if _text.split("\n")[-1].length() >= COLUMNS:
		_text += "\n"
	var lines := _text.split("\n")
	if lines.size() > LINES:
		_text = "\n".join(lines.slice(lines.size() - LINES))
	if was == "":
		_print("", 40, PAPER)
	_words.text = _text
	var paw := base.to_global(Vector3(randf_range(-0.14, 0.14), 0.03, randf_range(-0.05, 0.10)))
	Sfx.play(&"klavye", paw, -4.0)
	if randf() < 0.45:
		Effects.words(house, paw + Vector3.UP * 0.04, _last, [Color(0.96, 0.48, 0.63), Color(0.58, 0.52, 0.93), Color(0.26, 0.72, 0.66)].pick_random(), 0.032, 0.7)
