extends Node
## Sesleri ada göre çalar. "cam_vur" denince assets/audio içindeki cam_vur_1, cam_vur_2... arasından seçer.

const FOLDER := "res://assets/audio/"
const VOICES := 24

var _streams := {}
var _last := {}
var _voices: Array[AudioStreamPlayer3D] = []
var _ui: AudioStreamPlayer
var _next := 0


func _ready() -> void:
	for file in ResourceLoader.list_directory(FOLDER):
		if file.get_extension() in ["wav", "ogg"]:
			var key := file.get_basename().rstrip("0123456789").trim_suffix("_")
			var made: AudioStream = load(FOLDER + file)
			# Dosyada döngü işareti olan ses play() ile çalınınca hiç susmazdı; döngüyü yalnız looped() açar.
			if made is AudioStreamWAV:
				made.loop_mode = AudioStreamWAV.LOOP_DISABLED
			_streams.get_or_add(key, []).append(made)
	_ui = AudioStreamPlayer.new()
	_ui.bus = &"Efekt"
	_ui.process_mode = Node.PROCESS_MODE_ALWAYS
	add_child(_ui)
	for i in VOICES:
		var voice := AudioStreamPlayer3D.new()
		voice.bus = &"Oda"
		voice.unit_size = 2.5
		voice.max_db = 3.0
		voice.attenuation_filter_cutoff_hz = 20500.0
		add_child(voice)
		_voices.append(voice)


## Menü sesi: yeri yoktur, oyun dururken de çalar.
func ui(sound: StringName, volume_db := 0.0) -> void:
	_ui.stream = stream(sound)
	_ui.volume_db = volume_db
	_ui.play()


## Sesi verilen noktada çalar. Aynı kayıt üst üste gelmez, perde her seferinde biraz değişir.
func play(sound: StringName, at: Vector3, volume_db := 0.0, pitch := 1.0) -> void:
	var options: Array = _streams.get(String(sound), [])
	if options.is_empty():
		push_error("Ses bulunamadı: %s" % sound)
		return
	var pick := randi() % options.size()
	if options.size() > 1 and pick == _last.get(sound, -1):
		pick = (pick + 1) % options.size()
	_last[sound] = pick
	var voice := _voices[_next]
	_next = (_next + 1) % VOICES
	voice.stream = options[pick]
	voice.global_position = at
	voice.volume_db = volume_db
	voice.pitch_scale = pitch * randf_range(0.94, 1.07)
	voice.play()


## Çalan her şeyi susturur.
func silence() -> void:
	for voice in _voices:
		voice.stop()
	_ui.stop()


func stream(sound: StringName) -> AudioStream:
	return _streams[String(sound)][0]


## Sesin durmadan çalan kopyası.
func looped(sound: StringName) -> AudioStream:
	if not has(sound):
		push_error("Ses bulunamadı: %s" % sound)
		return null
	var copy: AudioStream = stream(sound).duplicate()
	if copy is AudioStreamWAV:
		copy.loop_mode = AudioStreamWAV.LOOP_FORWARD
		copy.loop_end = roundi(copy.get_length() * copy.mix_rate)
	elif copy is AudioStreamOggVorbis:
		copy.loop = true
	return copy


func has(sound: StringName) -> bool:
	return _streams.has(String(sound))
