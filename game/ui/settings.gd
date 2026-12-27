extends Node
## Oyuncunun seçtiği ayarlar. user://ayarlar.cfg dosyasında durur.

signal changed
signal quality_changed

const FILE := "user://ayarlar.cfg"
const SECTION := "oyuncu"
const LANGUAGES: Array[String] = ["", "tr", "en"]
## Görüntü kalitesi: zayıf bilgisayarda ışık hesabı hafifler, görüntü daha küçük çizilir.
enum {QUALITY_LOW, QUALITY_MEDIUM, QUALITY_HIGH}

## Bakış hızı çarpanı.
var look_speed := 1.0
## Dikey görüş açısı (derece).
var fov := 65.0
## Yürürken ve inerken kamera hareket etsin mi? Bazı oyuncularda mide bulantısı yapar.
var camera_motion := true
## Ses düzeyleri, 0 ile 1 arasında.
var master_volume := 0.9:
	set(value):
		master_volume = value
		_set_bus(&"Master", value)
var music_volume := 0.7:
	set(value):
		music_volume = value
		_set_bus(&"Muzik", value)
var sound_volume := 1.0:
	set(value):
		sound_volume = value
		_set_bus(&"Efekt", value)
## Boşsa bilgisayarın dili.
var language := "":
	set(value):
		language = value
		apply_language()
var fullscreen := false:
	set(value):
		if fullscreen != value:
			fullscreen = value
			_set_window()

var quality := QUALITY_HIGH:
	set(value):
		if quality != value:
			quality = value
			quality_changed.emit()

var path := FILE


func _ready() -> void:
	# Ayar menüsü açıkken de kare sınırı ekranla birlikte değişebilsin.
	process_mode = Node.PROCESS_MODE_ALWAYS
	get_window().size_changed.connect(_match_screen)
	_match_screen()
	use_file(FILE)


## Dosyada olmayan ayar varsayılan değerini alır. Testler oyuncunun dosyası yerine kendi dosyasını verir.
func use_file(new_path: String) -> void:
	path = new_path
	var file := ConfigFile.new()
	file.load(path)
	look_speed = clampf(file.get_value(SECTION, "look_speed", 1.0), 0.2, 3.0)
	fov = clampf(file.get_value(SECTION, "fov", 65.0), 50.0, 90.0)
	camera_motion = bool(file.get_value(SECTION, "camera_motion", true))
	master_volume = clampf(file.get_value(SECTION, "master_volume", 0.9), 0.0, 1.0)
	music_volume = clampf(file.get_value(SECTION, "music_volume", 0.7), 0.0, 1.0)
	sound_volume = clampf(file.get_value(SECTION, "sound_volume", 1.0), 0.0, 1.0)
	var wanted := str(file.get_value(SECTION, "language", ""))
	language = wanted if LANGUAGES.has(wanted) else ""
	# Tarayıcı, sayfa kendiliğinden tam ekran olsun istemez; oyuncu her seferinde kendi açar.
	fullscreen = bool(file.get_value(SECTION, "fullscreen", false)) and not Browser.is_here()
	var card: String = Browser.ask("card", "") if Browser.is_here() else RenderingServer.get_video_adapter_name()
	quality = clampi(int(file.get_value(SECTION, "quality", quality_for(card))), QUALITY_LOW, QUALITY_HIGH)


func save() -> void:
	var file := ConfigFile.new()
	for name: String in ["look_speed", "fov", "camera_motion", "master_volume", "music_volume", "sound_volume", "language", "fullscreen", "quality"]:
		file.set_value(SECTION, name, get(name))
	file.save(path)
	changed.emit()


func apply_language() -> void:
	var own: String = Browser.ask("lang", OS.get_locale()) if Browser.is_here() else OS.get_locale()
	TranslationServer.set_locale(language if language else pick_locale(own))


## Bilgisayarı İngilizce kullanan ama Türkiye'de olan oyuncu da oyunu Türkçe görür ("en_TR").
static func pick_locale(os_locale: String) -> String:
	var parts := os_locale.replace("-", "_").split("_")
	return "tr" if parts[0] == "tr" or parts.has("TR") else "en"


## Oyun ilk açıldığında ekran kartının adına göre seçilen kalite. Pro, Max ve Ultra çiplerin ekran kartı
## düz çiptekinin yaklaşık iki katıdır; Intel Mac'lerin tümleşik kartı ise çok daha yavaştır.
static func quality_for(card: String) -> int:
	if card.contains("Intel") or card.contains("Radeon(TM) Graphics"):
		return QUALITY_LOW
	if card.begins_with("Apple"):
		for strong: String in ["Pro", "Max", "Ultra"]:
			if card.contains(strong):
				return QUALITY_HIGH
		return QUALITY_MEDIUM
	return QUALITY_HIGH


## 120 Hz ekranda oyun saniyede 60 karede sabitlenir. 70 kare daha çok görünse de ekrana tam bölünmez;
## kimi kare bir, kimi iki tur ekranda kalınca hareket titrer. Bilgisayar da boşuna ısınmaz.
static func frame_limit(refresh: float) -> int:
	return roundi(refresh / floorf((refresh + 2.0) / 60.0)) if refresh >= 118.0 else 0


func _match_screen() -> void:
	if Browser.is_here():
		# Kare sınırını sayfa koyar. Oyuncu tam ekrandan Esc ile de çıkabilir.
		fullscreen = DisplayServer.window_get_mode() == DisplayServer.WINDOW_MODE_FULLSCREEN
	elif DisplayServer.get_name() != "headless":
		Engine.max_fps = frame_limit(DisplayServer.screen_get_refresh_rate(get_window().current_screen))


func _set_bus(bus: StringName, share: float) -> void:
	var index := AudioServer.get_bus_index(bus)
	# Kulak ses düzeyini doğrusal duymaz; karesi alınınca çubuğun ortası "yarı ses" gibi gelir.
	AudioServer.set_bus_volume_db(index, linear_to_db(maxf(share * share, 0.0001)))
	AudioServer.set_bus_mute(index, share <= 0.0)


func _set_window() -> void:
	if DisplayServer.get_name() != "headless":
		var plain := DisplayServer.WINDOW_MODE_WINDOWED if Browser.is_here() else DisplayServer.WINDOW_MODE_MAXIMIZED
		DisplayServer.window_set_mode(DisplayServer.WINDOW_MODE_FULLSCREEN if fullscreen else plain)
