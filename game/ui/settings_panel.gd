class_name SettingsPanel
extends GridContainer
## Ayarlar: ses, bakış, görüntü ve dil. Hem ana menüde hem oyun içi menüde aynısı görünür.


func _ready() -> void:
	columns = 2
	add_theme_constant_override("h_separation", 34)
	add_theme_constant_override("v_separation", 12)
	_slider("SETTING_MASTER", "master_volume", 0.0, 1.0, 0.05)
	_slider("SETTING_MUSIC", "music_volume", 0.0, 1.0, 0.05)
	_slider("SETTING_SOUNDS", "sound_volume", 0.0, 1.0, 0.05)
	_slider("SETTING_LOOK_SPEED", "look_speed", 0.3, 2.5, 0.05)
	_slider("SETTING_FOV", "fov", 50.0, 90.0, 1.0)
	_check("SETTING_CAMERA_MOTION", "camera_motion")
	_check("SETTING_FULLSCREEN", "fullscreen")
	_choice("SETTING_QUALITY", "quality", ["QUALITY_LOW", "QUALITY_MEDIUM", "QUALITY_HIGH"], Settings.quality,
		func(index: int) -> void: Settings.quality = index)
	_choice("SETTING_LANGUAGE", "language", ["LANGUAGE_AUTO", "Türkçe", "English"], Settings.LANGUAGES.find(Settings.language),
		func(index: int) -> void: Settings.language = Settings.LANGUAGES[index])


func _name(text: String) -> void:
	add_child(Ui.label(text, 18))


func _slider(text: String, setting: String, low: float, high: float, step: float) -> void:
	_name(text)
	var slider := HSlider.new()
	slider.name = setting
	slider.custom_minimum_size.x = 320.0
	slider.size_flags_vertical = SIZE_SHRINK_CENTER
	slider.min_value = low
	slider.max_value = high
	slider.step = step
	slider.value = Settings.get(setting)
	slider.value_changed.connect(func(value: float) -> void:
		Settings.set(setting, value)
		if setting == "sound_volume":
			Sfx.ui(&"menu_sec"))
	add_child(slider)


func _check(text: String, setting: String) -> void:
	_name(text)
	var check := CheckButton.new()
	check.name = setting
	check.size_flags_horizontal = 0
	check.button_pressed = Settings.get(setting)
	check.toggled.connect(func(on: bool) -> void:
		Settings.set(setting, on)
		Sfx.ui(&"menu_sec"))
	add_child(check)


func _choice(text: String, setting: String, options: Array[String], now: int, pick: Callable) -> void:
	_name(text)
	var choice := OptionButton.new()
	choice.name = setting
	choice.size_flags_horizontal = 0
	for option in options:
		choice.add_item(option)
	choice.selected = now
	choice.item_selected.connect(func(index: int) -> void:
		pick.call(index)
		Sfx.ui(&"menu_sec"))
	add_child(choice)
