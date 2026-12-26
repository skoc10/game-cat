extends Node
## Müzik: evin sakin ezgisi, kovalamaca, gece, mini oyun... Parçalar birbirine yumuşakça geçer.

const FOLDER := "res://assets/music/%s.ogg"
## Döngülerin başladığı an; make_music.py yazar.
const LOOPS := "res://assets/music/dongu.json"
## Parçaların ses düzeyi (dB). Dosyaların hepsi aynı yükseklikte (-19,7 LUFS); sahneye göre burada ayarlanır.
## Evdeki müzik arkada kalır, menü ve kovalamaca müziği öne çıkar.
const LEVELS := {&"ev": -2.5, &"kovalama": 3.0, &"gece": -3.5, &"menu": 3.5, &"final": 4.5, &"mini": 1.5, &"opening": 1.5}
const SILENT := -60.0

var current := &""

var _streams := {}
var _players: Array[AudioStreamPlayer] = []
var _tweens: Array[Tween] = [null, null]
var _active := 0


func _ready() -> void:
	# Menü açılınca oyun durur ama müzik sürer.
	process_mode = Node.PROCESS_MODE_ALWAYS
	for i in 2:
		var player := AudioStreamPlayer.new()
		player.bus = &"Muzik"
		player.volume_db = SILENT
		add_child(player)
		_players.append(player)
	var loops: Dictionary = (load(LOOPS) as JSON).data
	for name: String in loops:
		var stream := load(FOLDER % name) as AudioStreamOggVorbis
		stream.loop = loops[name].dongu
		stream.loop_offset = loops[name].bas
		_streams[StringName(name)] = stream


func play(name: StringName, fade := 1.6) -> void:
	if name == current:
		return
	current = name
	_fade(_active, SILENT, fade)
	if name == &"":
		return
	_active = 1 - _active
	var player := _players[_active]
	if _tweens[_active]:
		_tweens[_active].kill()
	player.stream = _streams[name]
	player.volume_db = SILENT
	player.play()
	_fade(_active, LEVELS[name], fade)


func stop(fade := 1.2) -> void:
	play(&"", fade)


## Parçanın kendisi; radyo ve gramofon odadaki yerinden çalar.
func track(name: StringName) -> AudioStream:
	return _streams[name]


func has(name: StringName) -> bool:
	return _streams.has(name)


func _fade(index: int, to: float, seconds: float) -> void:
	var player := _players[index]
	if _tweens[index]:
		_tweens[index].kill()
	if not player.playing:
		return
	var tween := create_tween()
	_tweens[index] = tween
	# Ses düzeyi kulağa göre değişsin diye desibel değil güç üstünden geçilir.
	tween.tween_method(func(power: float) -> void: player.volume_db = linear_to_db(maxf(power, 0.001)), db_to_linear(player.volume_db), db_to_linear(to), maxf(seconds, 0.02))
	if to <= SILENT:
		tween.tween_callback(player.stop)


## Uygulama kapanırken çalan parça sızıntı uyarısı verdirmesin.
func silence() -> void:
	for tween in _tweens:
		if tween:
			tween.kill()
	for player in _players:
		player.stop()
	current = &""
