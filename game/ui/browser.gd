class_name Browser
extends CanvasLayer
## Tarayıcı sürümünde oyunun içinde durduğu sayfayla konuşur (web/sayfa.html).
##
## Tarayıcı fareyi ancak oyuncu tıklayınca ya da bir tuşa basınca kilitler; Esc'e basılınca da oyuna haber vermeden
## bırakır. Oyun kilidi istediğini sayfaya söyler, sayfa ilk tıklamada kilitler. Kilit kaçarsa oyun durur.

## Oyuncu Esc'e bastı ya da başka bir sekmeye geçti.
signal mouse_lost

## Fare bu kadar süre kilitlenemezse ne yapılacağı yazar (saniye).
const PATIENCE := 0.8

## Oyun şu an fareyi istiyor mu?
var needs_mouse: Callable
## Oyuncu oyun kolunu mu kullanıyor? O zaman tıklaması istenmez.
var on_gamepad: Callable

var _wanted := false
var _held := false
var _waited := 0.0
var _hint := Ui.label("WEB_CLICK", 25)


static func is_here() -> bool:
	return OS.has_feature("web")


## Sayfanın bildiği bir değer; sayfa oyunun kendi sayfası değilse otherwise.
static func ask(what: String, otherwise: Variant) -> Variant:
	var said: Variant = JavaScriptBridge.eval("window.kedi ? window.kedi.%s : null" % what, true)
	return otherwise if said == null else said


func _ready() -> void:
	process_mode = PROCESS_MODE_ALWAYS
	layer = 50
	_hint.add_theme_stylebox_override("normal", UiStyle.pill_box(22.0, 6.0))
	_hint.set_anchors_and_offsets_preset(Control.PRESET_CENTER)
	_hint.anchor_top = 0.63
	_hint.anchor_bottom = 0.63
	_hint.grow_horizontal = Control.GROW_DIRECTION_BOTH
	_hint.grow_vertical = Control.GROW_DIRECTION_BOTH
	_hint.hide()
	add_child(_hint)


func _process(delta: float) -> void:
	var wanted: bool = needs_mouse.call()
	if wanted != _wanted:
		_wanted = wanted
		_waited = 0.0
		JavaScriptBridge.eval("if (window.kedi) window.kedi.wanted = %s" % ("true" if wanted else "false"), true)
	var held := Input.mouse_mode == Input.MOUSE_MODE_CAPTURED
	if _held and not held and wanted:
		_held = false
		mouse_lost.emit()
		return
	_held = held
	_waited = _waited + delta if wanted and not held else 0.0
	_hint.visible = _waited > PATIENCE and not on_gamepad.call()
