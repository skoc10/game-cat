extends Mission
## Fındık'ın Defilesi: Fındık kapısından her seferinde başka kıyafetle çıkar, döner, poz verir. Başının üstünde kalp
## yanınca miyavlayan kedi onu alkışlamış olur; miyavlamazsa küsüp aynı kıyafetle yeniden çıkar.

enum Scene {EMPTY, DRESSING, ENTERING, TURNING, WAITING, CLAPPED, SULKING}

## Kedi bu kadar yakındayken çıkar, bu kadar uzaklaşınca defile durur (metre).
const NEAR := 1.7
const AWAY := 2.6
## Sahnelerin süresi (saniye)
const DRESS := 1.1
const TURN := 0.95
const WAIT := 4.0
const CLAP := 1.7
const SULK := 1.5
const HEART := 0.085
const PINK := Color(1.0, 0.36, 0.56)

var _door: MouseDoor
var _outfits: Array[StringName] = []
var _scene := Scene.EMPTY
var _left := 0.0
var _heart: Sprite3D
var _time := 0.0


func begin() -> void:
	goal = 5
	_door = house.mouse_doors[&"yatak"]
	_outfits = _line_up()
	_heart = Sprite3D.new()
	_heart.texture = load(Effects.FOLDER % "kalp")
	_heart.pixel_size = HEART / _heart.texture.get_width()
	_heart.modulate = PINK
	_heart.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	_heart.shaded = false
	_heart.render_priority = 3
	_heart.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	_heart.hide()
	_door.add_child(_heart)
	cat.meowed.connect(_on_meowed)


## Önce oyuncunun daha açamadığı kıyafetler gelir: ne kazanacağını görsün. Üstündeki kıyafet sahneye çıkmaz.
func _line_up() -> Array[StringName]:
	var finished := Closet.progress().y
	var fresh: Array[StringName] = []
	var known: Array[StringName] = []
	for id in FindikLook.OUTFITS:
		if id != Save.findik_outfit:
			(known if FindikLook.is_open(id, finished) else fresh).append(id)
	fresh.shuffle()
	known.shuffle()
	var chosen := (fresh.slice(0, goal - 1) + known).slice(0, goal)
	chosen.shuffle()
	return chosen


func _physics_process(delta: float) -> void:
	if is_done:
		return
	_time += delta
	_left -= delta
	var far := cat.global_position.distance_to(_door.global_position)
	match _scene:
		Scene.EMPTY:
			if far < NEAR and _left <= 0.0 and _door.state == MouseDoor.State.HOME and not _door.findik.visible and _door.direct(self):
				_start(Scene.DRESSING, DRESS)
				note("SHOW_DRESSING")
				Sfx.play(&"giy", _door.global_position + Vector3.UP * 0.1, 2.0)
				_door.rattle()
			elif far > AWAY:
				note()
			elif _door.state == MouseDoor.State.PEEKING and not _door.is_directed():
				# Aralıktan bakıyordu; giyinmeye girer.
				_door.go_home()
		Scene.DRESSING:
			if _left <= 0.0:
				_enter()
		Scene.ENTERING:
			if _door.is_standing():
				_start(Scene.TURNING, TURN)
				Sfx.play(&"findik_sevin", _door.findik.global_position, -4.0)
			elif _left <= 0.0:
				_leave(0.5)
		Scene.TURNING:
			_spin(1.0 - clampf(_left / TURN, 0.0, 1.0))
			if _left <= 0.0:
				_ask()
		Scene.WAITING:
			_heart.scale = Vector3.ONE * (1.0 + 0.16 * sin(_time * 8.0))
			if _left <= 0.0 or far > AWAY:
				_sulk()
		Scene.CLAPPED:
			if _left <= 0.0:
				add()
				_leave(0.9)
		Scene.SULKING:
			if _left <= 0.0:
				_leave(1.0)


func _start(scene: Scene, seconds: float) -> void:
	_scene = scene
	_left = seconds


func _enter() -> void:
	var outfit := _outfits[count]
	_door.findik.wear(outfit)
	_door.follows_cat = false
	_door.come_out()
	_start(Scene.ENTERING, 3.0)
	note(tr("SHOW_ENTER").format({what = FindikLook.title(outfit)}))


## Kendi çevresinde bir tur döner; share turun ne kadarı bitti.
func _spin(share: float) -> void:
	var findik := _door.findik
	var turn := smoothstep(0.0, 1.0, share) * TAU
	findik.look_to(findik.global_position + _door.global_basis * Vector3(sin(turn), 0.10, cos(turn)))


func _ask() -> void:
	var findik := _door.findik
	_door.follows_cat = true
	findik.play(FindikLook.OUTFITS[_outfits[count]][3])
	_heart.position = findik.position + Vector3.UP * 0.235
	_heart.scale = Vector3.ONE * 0.2
	_heart.show()
	Sfx.play(&"dogru", _heart.global_position, -7.0)
	_start(Scene.WAITING, WAIT)
	note("SHOW_MEOW")


func _on_meowed() -> void:
	if _scene != Scene.WAITING:
		return
	_start(Scene.CLAPPED, CLAP)
	_heart.hide()
	note()
	var at := _door.findik.global_position + Vector3.UP * 0.16
	_door.findik.play(&"cheer")
	Sfx.play(&"alkis", at, -3.0, 1.05)
	Effects.words(house, at, tr("SHOW_BRAVO"), Arcade.GREAT, 0.055, 1.3)
	Effects.hearts(house, at, 8)
	if count + 1 >= goal:
		Effects.confetti(house, at, 70)
		Sfx.play(&"konfeti", at, -3.0)


func _sulk() -> void:
	_start(Scene.SULKING, SULK)
	_heart.hide()
	note("SHOW_MISSED")
	_door.findik.play(&"think")
	Sfx.play(&"findik_konus", _door.findik.global_position, -2.0, 0.82)


func _leave(pause: float) -> void:
	note()
	_door.follows_cat = true
	_door.undirect(self)
	_door.go_home()
	_start(Scene.EMPTY, pause)


## Fındık sahnedeyken kapıya denk gelen pati konuşma açmaz.
func has_paws() -> bool:
	return _scene != Scene.EMPTY


func end() -> void:
	_heart.queue_free()
	if _scene != Scene.EMPTY:
		_leave(0.0)
	# İçeri girip kapısı kapanınca kendi kıyafetine döner.
	_door.create_tween().tween_callback(_door.findik.dress).set_delay(1.2)


func focus() -> Vector3:
	return _door.to_global(Vector3(0.0, 0.10, 0.14))


func where() -> Array[Vector3]:
	return [_door.to_global(Vector3(0.0, 0.10, 0.14))]
