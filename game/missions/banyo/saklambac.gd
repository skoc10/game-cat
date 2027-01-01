extends Arcade
## Saklambaç (mini oyun): Fındık açık odalardaki kalpli kapılardan birinin ardına saklanır. Cik ciklerini dinle, yazıdan
## ısınıp ısınmadığına bak, doğru kapıya pati at.

## Oyunun başladığı yer: banyodaki kapının önü.
const START := Vector3(10.05, 0.0, -4.16)
const HOST := &"banyo"
## Yolun uzunluğuna göre "sıcaklık": bundan yakınsa [yanıyor, ısınıyor, serin], daha uzaksa buz gibi (metre).
const HEAT: Array[float] = [2.6, 5.0, 8.5]
const WORDS: Array[String] = ["SEEK_HOT", "SEEK_WARM", "SEEK_COOL", "SEEK_COLD"]
## Ciklemeleri arasındaki süre; her kaçıncısında kapıyı aralayıp baktığı.
const SQUEAK := Vector2(2.2, 3.4)
const PEEK_EVERY := 3
## Kapıya pati bu kadar uzaktan sayılır (metre, derece).
const REACH := 0.80
const ANGLE := 24.0
const CHEER := 1.5

var _doors: Dictionary[StringName, MouseDoor] = {}
## Fındık'ın saklandığı oda ve bu turda daha bakılmamış kapılar.
var _hidden := &""
var _unseen: Array[StringName] = []
var _time := 0.0
var _squeak_in := 0.0
var _squeaks := 0
var _party := 0.0
var _poked_at := -1.0
var _heat := -1


func begin() -> void:
	goal = 5
	for room: StringName in house.mouse_doors:
		if house.is_open(room):
			_doors[room] = house.mouse_doors[room]
			_doors[room].poked.connect(_try.bind(room))
	cat.paws.swung.connect(_on_swung)
	wait_at(START, func() -> void:
		for door: MouseDoor in _doors.values():
			door.direct(self)
		_doors[HOST].findik.play(&"cheer", 0.8)
		Sfx.play(&"findik_sevin", _doors[HOST].global_position, 0.0)
		after(0.8, _clear_the_doors)
		count_in(_hide))


func _clear_the_doors() -> void:
	for door: MouseDoor in _doors.values():
		door.go_home()


func _physics_process(delta: float) -> void:
	if is_done:
		return
	if not has_paws():
		# Yıldıza dokunulana kadar Fındık kapısının önünde bekler.
		var host := _doors[HOST]
		if host.state != MouseDoor.State.OUT and cat.global_position.distance_to(host.global_position) < 2.6:
			host.come_out()
		return
	if not playing:
		return
	if _party > 0.0:
		_party -= delta
		if _party <= 0.0:
			_doors[_hidden].go_home()
			add()
			if not is_done:
				_hide()
		return
	_time += delta
	_squeak_in -= delta
	if _squeak_in <= 0.0:
		_call()
	_feel()


func _hide() -> void:
	var rooms := _doors.keys()
	rooms.erase(_hidden)
	# Kedinin önünde durduğu kapıya da saklanmaz.
	rooms = rooms.filter(func(room: StringName) -> bool: return cat.global_position.distance_to(_doors[room].global_position) > 1.6)
	_hidden = rooms.pick_random()
	_unseen.assign(_doors.keys())
	_squeak_in = 0.7
	_squeaks = 0
	_heat = -1
	progressed.emit(self)


## Fındık ciklerken kapağı titrer; ara sıra dayanamaz, aralayıp bakar.
func _call() -> void:
	var door := _doors[_hidden]
	_squeak_in = randf_range(SQUEAK.x, SQUEAK.y)
	_squeaks += 1
	Sfx.play(&"findik_konus", door.global_position + Vector3.UP * 0.1, 7.0, randf_range(1.0, 1.15))
	if _squeaks % PEEK_EVERY == 0:
		door.peek(0.9)
	else:
		door.rattle()


## "Isınıyorsun!": yol, kapılardan geçerek ölçülür; duvarın ardındaki yakın sayılmaz.
func _feel() -> void:
	var left := _way_to(_doors[_hidden].to_global(Vector3(0.0, 0.0, 0.3)))
	var now := HEAT.size()
	for i in HEAT.size():
		if left < HEAT[i] - (0.3 if i < _heat else 0.0):
			now = i
			break
	if now != _heat:
		if now < _heat:
			Sfx.play(&"dogru", cat.eye_position(), -12.0, 1.2 - 0.1 * now)
		_heat = now
		note(WORDS[now])


func _way_to(at: Vector3) -> float:
	var path := house.path_between(cat.global_position, at)
	var long := 0.0
	for i in range(1, path.size()):
		long += path[i - 1].distance_to(path[i])
	return maxf(long, cat.global_position.distance_to(at))


## Kapağa yetişmeyen ama ona doğru atılan pati de sayılır.
func _on_swung() -> void:
	for room: StringName in _doors:
		if under_paw([_doors[room].findik], REACH, ANGLE):
			_try(room)
			return


func _try(room: StringName) -> void:
	if not playing or is_done or _party > 0.0 or _time - _poked_at < 0.4:
		return
	_poked_at = _time
	var door := _doors[room]
	var at := door.to_global(Vector3(0.0, 0.17, 0.16))
	_unseen.erase(room)
	if room != _hidden:
		door.rattle()
		Sfx.play(&"yanlis", at, -10.0)
		Effects.words(house, at, tr("SEEK_WRONG"), BAD, 0.05)
		return
	_party = CHEER
	_heat = -1
	note()
	door.come_out()
	door.findik.play(&"cheer", CHEER)
	Sfx.play(&"findik_sevin", at, 0.0)
	Sfx.play(&"dogru", at, -4.0, 1.0 + 0.06 * count)
	Effects.words(house, at, "%s %d/%d" % [tr("SEEK_FOUND"), count + 1, goal], GREAT, 0.05, 1.4)
	Effects.hearts(house, at, 6)


func score() -> String:
	return "%d/%d" % [count, goal]


func record() -> float:
	return maxf(1.0, 1000.0 - _time)


func end() -> void:
	for door: MouseDoor in _doors.values():
		door.undirect(self)
		door.go_home()


func focus() -> Vector3:
	return house.findik_at(_hidden if _hidden else HOST)


func where() -> Array[Vector3]:
	if not playing:
		return [START + Vector3.UP * 0.24]
	var found: Array[Vector3] = []
	for room in _unseen:
		found.append(house.findik_at(room))
	return found if found else [focus()]
