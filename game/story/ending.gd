class_name Ending
extends Node
## Final: kırmızı kapı açılır, içeride balık biçimli pasta, Nine'nin sürprizi ve oyuncunun fotoğrafları vardır.

signal finished

## Kedi odaya girmezse sürpriz yine de bu kadar sonra başlar (saniye).
const PATIENCE := 14.0
## Konfetilerin patladığı yerler, pasta masasına göre.
const CONFETTI: Array[Vector3] = [Vector3(-0.4, 1.3, -0.15), Vector3(0.5, 1.6, -0.05), Vector3(0.0, 1.7, 0.65), Vector3(-0.5, 1.4, 0.95), Vector3(0.7, 1.5, 0.85)]

var house: House
var cat: Cat
var nine: Nine
var hud: Hud
var credits: Credits

var _wait := -1.0
var _partying := false


## Biten oyunda oda hazır durur: fotoğraflar duvarda, pastanın üstünde kedinin adı.
func furnish() -> void:
	var room: Node3D = house.rooms[&"gizli"]
	var wall: PhotoWall = room.get_node_or_null("PhotoWall")
	if wall == null:
		wall = PhotoWall.new()
		wall.name = "PhotoWall"
		# Güney duvarı; fotoğraflar odanın içine (kuzeye) bakar.
		var area: Rect2 = Plan.AREAS[&"gizli"]
		wall.transform = Transform3D(Basis(Vector3.UP, PI), Vector3(area.get_center().x, 0.0, area.end.y - 0.082))
		room.add_child(wall)
	var photos: Array[StringName] = Save.done.filter(func(id: StringName) -> bool: return id != &"final")
	wall.fill(photos)
	# Pastanın önündeki çikolata plaka ve kedi evinin kapısının üstü.
	_write_name(room, "CakeName", "BalikPasta", Transform3D(Basis(Vector3.RIGHT, deg_to_rad(-20.0)), Vector3(0.0, 0.047, 0.2925)), 0.0009, Color(0.99, 0.95, 0.86))
	_write_name(room, "HouseName", "KediEvi", Transform3D(Basis.IDENTITY, Vector3(-0.150, 0.402, 0.264)), 0.00055, Color(0.98, 0.93, 0.82))


## Kedinin adını verilen mobilyanın üstüne yazar; at mobilyanın kendi eksenlerindedir.
func _write_name(room: Node3D, node_name: String, on: String, at: Transform3D, size: float, color: Color) -> void:
	var label: Label3D = room.get_node_or_null(node_name)
	if label == null:
		label = Label3D.new()
		label.name = node_name
		label.font = Ui.TITLE_FONT
		label.font_size = 72
		label.outline_size = 0
		label.shaded = true
		label.auto_translate_mode = Node.AUTO_TRANSLATE_MODE_DISABLED
		room.add_child(label)
	label.text = Save.cat_name if Save.cat_name else tr("CAT_NO_NAME")
	label.pixel_size = size
	label.modulate = color
	label.transform = room.global_transform.affine_inverse() * house.fixture(&"gizli", on).global_transform * at


## Son kilit de açıldı.
func begin() -> void:
	furnish()
	nine.can_get_angry = false
	nine.ask(self, &"gizli", "Party")
	nine.appear(&"gizli", "Party")
	house.open_room(&"gizli")
	Music.play(&"final", 1.2)
	_wait = PATIENCE


func is_partying() -> bool:
	return _partying


func _physics_process(delta: float) -> void:
	if _wait < 0.0 or _partying:
		return
	_wait -= delta
	if _wait < PATIENCE - 1.6 and (house.room_at(cat.global_position) == &"gizli" or _wait <= 0.0):
		_party()


func _party() -> void:
	_partying = true
	hud.cinema(true)
	for i in CONFETTI.size():
		_later(0.12 * i, func() -> void: Effects.confetti(house, house.fixture(&"gizli", "PastaMasasi").global_position + CONFETTI[i], 110))
	Sfx.play(&"alkis", nine.global_position + Vector3.UP, 0.0)
	nine.body.mood = &"happy"
	nine.body.once(&"clap")
	Effects.hearts(house, nine.global_position + Vector3.UP * 1.6, 10)
	hud.show_card("CARD_PARTY1", "CARD_PARTY2", true)
	_later(1.0, func() -> void:
		for line: String in ["N_PARTY1", "N_PARTY2", "N_PARTY3"]:
			nine.say(line)
		hud.talk.finished.connect(_fish_talks, CONNECT_ONE_SHOT))


func _fish_talks() -> void:
	for line: String in ["L_PARTY1", "L_PARTY2"]:
		hud.talk.say(&"NAME_LOKMA", tr(line), house.lokma)
	Sfx.play(&"alkis", nine.global_position + Vector3.UP, -3.0)
	nine.body.once(&"clap")
	hud.talk.finished.connect(func() -> void: _later(5.0, _roll), CONNECT_ONE_SHOT)


func _roll() -> void:
	credits.finished.connect(_free, CONNECT_ONE_SHOT)
	credits.roll(stats())


## Oyuncunun bir yıllık karnesi.
static func stats() -> Array[String]:
	var tr := func(key: String) -> String: return TranslationServer.translate(key)
	var minutes := int(Save.stat(&"seconds") / 60.0)
	return [
		tr.call("STAT_BROKEN").format({n = int(Save.stat(&"broken"))}),
		tr.call("STAT_CAUGHT").format({n = int(Save.stat(&"caught"))}),
		tr.call("STAT_MEOWS").format({n = int(Save.stat(&"meows"))}),
		tr.call("STAT_BUTTONS").format({n = Save.buttons.size(), all = House.button_total()}),
		tr.call("STAT_TIME").format({h = minutes / 60, m = minutes % 60}),
	]


func _free() -> void:
	_wait = -1.0
	_partying = false
	hud.cinema(false)
	nine.can_get_angry = true
	nine.release(self)
	hud.talk.say(&"NAME_LOKMA", tr("L_FREE"), house.lokma)
	finished.emit()


func _later(seconds: float, what: Callable) -> void:
	create_tween().tween_callback(what).set_delay(seconds)
