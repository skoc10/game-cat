extends SceneTree
## tests/unit içindeki her dosyada adı test_ ile başlayan işlevleri çalıştırır.
## Kullanım: godot --headless --fixed-fps 120 --path . --script res://tests/run_tests.gd [-- test_kedi[/test_adi] [2/5]]
## Sondaki 2/5, testleri beş parçaya bölüp ikincisini koşar; hepsini birden koşmak için tools/testler.sh.
## --fixed-fps oyun saatini gerçek saatten ayırır; saniyelerce süren hareketler anında denenir.

const UNIT_DIR := "res://tests/unit"


## GDScript'te yarıda kalan bir işlev istisna fırlatmaz. Motorun bildirdiği hataları da
## yakalamazsak çöken bir test başarılı görünür.
class ErrorCatcher extends Logger:
	var caught: PackedStringArray = []
	var _lock := Mutex.new()

	func _log_error(_function: String, file: String, line: int, code: String, rationale: String,
			_editor_notify: bool, error_type: int, _backtraces: Array[ScriptBacktrace]) -> void:
		if error_type == ERROR_TYPE_WARNING:
			return
		_lock.lock()
		caught.append("%s (%s:%d)" % [rationale if rationale else code, file, line])
		_lock.unlock()


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	var catcher := ErrorCatcher.new()
	OS.add_logger(catcher)
	# Oyuncunun kayıtlı ayarları testleri etkilemesin, testler de onları değiştirmesin.
	var settings := root.get_node("Settings")
	settings.use_file("user://test_ayarlari_%d.cfg" % OS.get_process_id())
	var save := root.get_node("Save")
	var save_folder := "user://test_kayit_%d" % OS.get_process_id()
	save.use(save_folder)
	save.wipe()
	var only := ""
	var part := 0
	var parts := 1
	for argument in OS.get_cmdline_user_args():
		var share := argument.split("/")
		if share.size() == 2 and share[0].is_valid_int() and share[1].is_valid_int():
			part = share[0].to_int() - 1
			parts = share[1].to_int()
		else:
			only = argument
	var index := -1
	var total := 0
	var failed := 0

	for file in DirAccess.get_files_at(UNIT_DIR):
		if not file.ends_with(".gd") or not file.begins_with(only.get_slice("/", 0)):
			continue
		var script := load(UNIT_DIR.path_join(file)) as GDScript
		if script == null or not script.can_instantiate():
			failed += 1
			print("  HATA  %s yüklenemedi" % file)
			continue
		# Türü yazılmadı: yazılsa oyun betikleri Settings hazır olmadan derlenir ve bozuk kalır.
		var suite: Variant = script.new()
		suite.tree = self
		for method in script.get_script_method_list():
			var name: String = method.name
			if not name.begins_with("test_") or not name.begins_with(only.get_slice("/", 1) if only.contains("/") else ""):
				continue
			index += 1
			if index % parts != part:
				continue
			total += 1
			# Her koşuda aynı rastgelelik; sonuç koşudan koşuya değişmesin.
			seed(hash(name))
			suite.errors.clear()
			catcher.caught.clear()
			suite.world = Node3D.new()
			root.add_child(suite.world)
			await suite.call(name)
			suite.release_all()
			if paused:
				# Durmuş kalan oyun sonraki testleri de bozar.
				suite.errors.append("test bitince oyun durmuş kaldı")
				paused = false
			suite.world.queue_free()
			await process_frame
			var problems: PackedStringArray = suite.errors + catcher.caught
			print("  %s  %s/%s" % ["tamam" if problems.is_empty() else "HATA ", file.get_basename(), name])
			for problem in problems:
				print("         - ", problem)
			failed += 0 if problems.is_empty() else 1

	if total == 0 and parts == 1:
		failed += 1
		print("  HATA  hiç test bulunamadı")
	print("%d test, %d hata" % [total, failed])
	OS.remove_logger(catcher)
	DirAccess.remove_absolute(settings.path)
	for file in DirAccess.get_files_at(save_folder):
		DirAccess.remove_absolute(save_folder.path_join(file))
	DirAccess.remove_absolute(save_folder)
	# Çalmakta olan sesler kapanışta sızıntı uyarısı verdirir.
	root.get_node("Sfx").silence()
	OS.delay_msec(120)
	await process_frame
	quit(1 if failed else 0)
