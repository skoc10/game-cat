class_name Door
extends Node3D
## Menteşesinden dönen kapı ya da duvarın içine kalkan kedi geçidi.
##
## Düğüm menteşededir. Kapalıyken kanat yerel +X yönünde uzanır.

signal opened
signal closed

## Açılınca kaç derece döner? İşareti yönünü belirler. 0 ise dönmez, yukarı kalkar.
@export var open_angle := 165.0
@export var rise := 0.0
@export var seconds := 1.0
## Üstünde "Kedi giremez" yazan levhanın boyunca yazılacak yazı (çeviri anahtarı).
@export var sign_text := ""

var is_open := false

var _closed_basis: Basis
var _closed_height := 0.0
var _tween: Tween


func _ready() -> void:
	_closed_basis = basis
	_closed_height = position.y
	if sign_text:
		_write_sign()


func open(instantly := false) -> void:
	_turn_to(true, instantly)


func close(instantly := false) -> void:
	_turn_to(false, instantly)


## Nine geçerken aralanır, arkasından kapanır.
func let_through(hold := 2.6) -> void:
	if is_open:
		return
	open()
	create_tween().tween_callback(close).set_delay(hold)


func _turn_to(wanted: bool, instantly: bool) -> void:
	if is_open == wanted:
		return
	is_open = wanted
	if _tween:
		_tween.kill()
	if instantly:
		_place(1.0 if wanted else 0.0)
	else:
		if rise == 0.0:
			Sfx.play(&"kapi_ac" if wanted else &"kapi_kapan", global_position + Vector3.UP, -2.0)
		else:
			Sfx.play(&"ahsap_vur", global_position, -6.0)
		_tween = create_tween().set_process_mode(Tween.TWEEN_PROCESS_PHYSICS)
		_tween.set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_IN_OUT)
		_tween.tween_method(_place, 0.0 if wanted else 1.0, 1.0 if wanted else 0.0, seconds)
	if wanted:
		opened.emit()
	else:
		closed.emit()


## amount 0 kapalı, 1 açık.
func _place(amount: float) -> void:
	basis = _closed_basis * Basis(Vector3.UP, deg_to_rad(open_angle * amount))
	position.y = _closed_height + rise * amount


func _write_sign() -> void:
	var label := Label3D.new()
	label.text = sign_text
	label.font = Ui.TITLE_FONT
	label.pixel_size = 0.0009
	label.font_size = 96
	label.outline_size = 0
	label.modulate = Color(0.55, 0.10, 0.09)
	label.line_spacing = -28.0
	label.shaded = true
	label.position = Vector3(0.412, 1.560, 0.020 + 0.020)
	get_child(0).add_child(label)
