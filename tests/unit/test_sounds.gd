extends TestCase
## Ses dosyaları: kodda adı geçen her ses var mı, üretilip unutulan ses kaldı mı, biçimleri ve döngüleri doğru mu?

const MATERIALS: Array[String] = ["ahsap", "cam", "kagit", "metal", "plastik", "seramik", "yumusak"]


func _code(folder := "res://game") -> String:
	var text := ""
	for file in DirAccess.get_files_at(folder):
		if file.get_extension() == "gd":
			text += FileAccess.get_file_as_string(folder.path_join(file))
	for inner in DirAccess.get_directories_at(folder):
		text += _code(folder.path_join(inner))
	return text


func test_every_sound_is_used_and_every_used_sound_exists() -> void:
	var code := _code()
	var called := RegEx.create_from_string("Sfx\\.(?:play|ui|looped|stream)\\(&\"(\\w+)\"")
	for found in called.search_all(code):
		check(Sfx.has(found.get_string(1)), "kodda çalınan ses yok: %s" % found.get_string(1))
	for name: String in Sfx._streams:
		var by_material := name.get_slice("_", 0) in MATERIALS and (name.ends_with("_vur") or name.ends_with("_kir"))
		# Mina'nın sesleri kodda Nine'ninkinin adıyla geçer; hangisinin çalacağını NineLook.voice seçer.
		check(by_material or code.contains("\"%s\"" % name.replace("mina_", "nine_")), "hiçbir yerde çalınmayan ses: %s" % name)
	for stuff in MATERIALS:
		check(Sfx.has(stuff + "_vur"), "%s vuruşunun sesi yok" % stuff)


func test_sounds_are_short_and_mono() -> void:
	for name: String in Sfx._streams:
		for stream: AudioStreamWAV in Sfx._streams[name]:
			check(not stream.stereo, "%s iki kanallı; yeri duyulmaz" % name)
			# Müzik kutusu kısa bir ninniyi baştan sona çalar.
			between(stream.get_length(), 0.04, 18.0 if name == "muzik_kutusu" else 12.0, "%s uzunluğu" % name)
			equal(stream.loop_mode, AudioStreamWAV.LOOP_DISABLED, "%s kendiliğinden döngüde" % name)


func test_looped_copies_do_not_change_the_original() -> void:
	var copy := Sfx.looped(&"tiktak") as AudioStreamWAV
	equal(copy.loop_mode, AudioStreamWAV.LOOP_FORWARD, "kopyanın döngüsü")
	between(float(copy.loop_end) / copy.mix_rate, copy.get_length() - 0.001, copy.get_length() + 0.001, "döngünün sonu")
	equal((Sfx.stream(&"tiktak") as AudioStreamWAV).loop_mode, AudioStreamWAV.LOOP_DISABLED, "aslının döngüsü")


func test_music_turns_back_inside_the_track() -> void:
	var points: Dictionary = (load(Music.LOOPS) as JSON).data
	equal(points.size(), Music.LEVELS.size(), "müzik sayısı")
	for name: String in points:
		var stream := Music.track(name) as AudioStreamOggVorbis
		between(stream.get_length(), points[name].son - 0.001, points[name].son + 0.001, "%s uzunluğu" % name)
		equal(stream.loop, points[name].dongu, "%s döngüsü" % name)
		check(stream.loop_offset < stream.get_length() * 0.5, "%s döngüsü parçanın yarısından sonra başlıyor" % name)
