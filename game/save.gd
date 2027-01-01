extends Node
## Oyunun kaydı. Her görevden, bulunan her düğmeden ve kıyafet değişikliğinden sonra diske yazılır.

signal buttons_changed

const VERSION := 1
## Dolaptaki takım yerlerinin sayısı.
const OUTFITS := 3

var path := "user://kayit.json"
## Görev fotoğraflarının klasörü.
var photo_folder := "user://foto"
## Kedinin yaptığı tablo (Painting).
var painting := "user://tablo.png"

var cat_name := ""
## Giyilenler (CatLook.to_dict).
var look := {}
## Dolapta saklanan takımlar (CatLook.to_dict); boş yer boş sözlüktür.
var outfits: Array[Dictionary] = [{}, {}, {}]
## Evde kiminle yaşandığı (NineLook.WHO) ve kıyafetinin sırası.
var who := &"nine"
var outfit := 0
## Seçim yapıldı mı? İlk sürümün kaydında böyle bir seçim yoktur; oyuncu devam etmeden önce sorulur.
var mate_chosen := false
var chapter := 0
## Oyuncunun en son uğraştığı görev; oyun yeniden açılınca kutuda yine o durur.
var last_mission: StringName
## Yapacağı işi fare Fındık'tan öğrendi mi? İlk seferde Lokma onu Fındık'ın kapısına yollar.
var met_findik := false
## Fındık'ın kıyafeti ve tüyünün rengi (FindikLook).
var findik_outfit := FindikLook.first_outfit()
var findik_coat := FindikLook.first_coat()
## Biten görevlerin adları, bitiş sırasıyla.
var done: Array[StringName] = []
## Bulunan düğmeler: "salon/3".
var buttons: Array[String] = []
## Mini oyunların en iyi sonuçları.
var records := {}
## Finaldeki karne: kırılan eşya, miyavlama, yakalanma, oynanan saniye.
var stats := {}
var opening_seen := false
var finished := false


func _ready() -> void:
	load_game()


func has_game() -> bool:
	return opening_seen


func wipe() -> void:
	cat_name = ""
	look = {}
	outfits = _outfits([])
	who = &"nine"
	outfit = 0
	mate_chosen = false
	chapter = 0
	last_mission = &""
	met_findik = false
	findik_outfit = FindikLook.first_outfit()
	findik_coat = FindikLook.first_coat()
	done.clear()
	buttons.clear()
	records = {}
	stats = {}
	opening_seen = false
	finished = false
	for file in DirAccess.get_files_at(photo_folder) if DirAccess.dir_exists_absolute(photo_folder) else PackedStringArray():
		DirAccess.remove_absolute(photo_folder.path_join(file))
	if FileAccess.file_exists(painting):
		DirAccess.remove_absolute(painting)
	store()


func is_done(mission: StringName) -> bool:
	return done.has(mission)


func finish(mission: StringName) -> void:
	if not done.has(mission):
		done.append(mission)
		store()


func has_button(id: String) -> bool:
	return buttons.has(id)


func add_button(id: String) -> void:
	if not buttons.has(id):
		buttons.append(id)
		buttons_changed.emit()
		store()


## Mini oyun sonucunu yazar; yeni rekorsa true döner.
func beat(game: StringName, score: float) -> bool:
	var key := String(game)
	if score <= float(records.get(key, 0.0)):
		return false
	records[key] = score
	store()
	return true


## Sayaçlar her görevde kayıtla birlikte yazılır, her artışta ayrıca yazılmaz.
func count(what: StringName, amount := 1.0) -> void:
	stats[String(what)] = stat(what) + amount


func stat(what: StringName) -> float:
	return float(stats.get(String(what), 0.0))


func store() -> void:
	var data := {
		version = VERSION, cat_name = cat_name, look = look, outfits = outfits, chapter = chapter, done = done.map(func(id: StringName) -> String: return String(id)),
		buttons = buttons, records = records, stats = stats, opening_seen = opening_seen, finished = finished,
		last_mission = String(last_mission), met_findik = met_findik, findik_outfit = String(findik_outfit), findik_coat = String(findik_coat),
	}
	if mate_chosen:
		data.who = String(who)
		data.outfit = outfit
	# Önce yan dosyaya yazılır; tam o sırada elektrik giderse eski kayıt sağlam kalır.
	var file := FileAccess.open(path + ".yeni", FileAccess.WRITE)
	if file == null:
		push_error("Kayıt yazılamadı: %s" % error_string(FileAccess.get_open_error()))
		return
	file.store_string(JSON.stringify(data, "\t"))
	file.close()
	DirAccess.rename_absolute(path + ".yeni", path)


## Kaydı okur. Bozuk ya da eksik kayıt oyunu çökertmez, eksik yerler başlangıç değerinde kalır.
func load_game() -> void:
	if not FileAccess.file_exists(path):
		return
	var json := JSON.new()
	var data: Variant = json.data if json.parse(FileAccess.get_file_as_string(path)) == OK else null
	if not data is Dictionary:
		# Okunamayan kayıt silinmez, yanına ".bozuk" adıyla konur; oyun baştan başlar.
		push_warning("Kayıt okunamadı, baştan başlanıyor.")
		DirAccess.rename_absolute(path, path + ".bozuk")
		return
	cat_name = str(data.get("cat_name", ""))
	look = data.get("look", {}) if data.get("look") is Dictionary else {}
	outfits = _outfits(_list(data, "outfits"))
	mate_chosen = data.has("who")
	who = NineLook.known(data.get("who"))
	outfit = clampi(int(_number(data, "outfit")), 0, NineLook.OUTFITS[who].size() - 1)
	chapter = clampi(int(_number(data, "chapter")), 0, 4)
	last_mission = StringName(str(data.get("last_mission", "")))
	met_findik = data.get("met_findik") is bool and data.met_findik
	findik_outfit = FindikLook.known_outfit(data.get("findik_outfit"))
	findik_coat = FindikLook.known_coat(data.get("findik_coat"))
	done.clear()
	for id in _list(data, "done"):
		done.append(StringName(str(id)))
	buttons.clear()
	for id in _list(data, "buttons"):
		buttons.append(str(id))
	records = _numbers(data, "records")
	stats = _numbers(data, "stats")
	opening_seen = data.get("opening_seen") is bool and data.opening_seen
	finished = data.get("finished") is bool and data.finished


## Takım yerleri her zaman üç tanedir; eski kayıtta yoklarsa ya da bozuklarsa boş gelirler.
func _outfits(saved: Array) -> Array[Dictionary]:
	var places: Array[Dictionary] = []
	for i in OUTFITS:
		places.append(saved[i] if i < saved.size() and saved[i] is Dictionary else {})
	return places


func _list(data: Dictionary, key: String) -> Array:
	return data[key] if data.get(key) is Array else []


func _number(data: Dictionary, key: String) -> float:
	return data[key] if data.get(key) is float or data.get(key) is int else 0.0


## Ad -> sayı tablosu; sayı olmayan satırlar atlanır.
func _numbers(data: Dictionary, key: String) -> Dictionary:
	var clean := {}
	if data.get(key) is Dictionary:
		for name: Variant in data[key]:
			if data[key][name] is float or data[key][name] is int:
				clean[str(name)] = data[key][name]
	return clean


## Testler oyuncunun kaydına dokunmaz.
func use(folder: String) -> void:
	DirAccess.make_dir_recursive_absolute(folder)
	path = folder.path_join("kayit.json")
	photo_folder = folder.path_join("foto")
	painting = folder.path_join("tablo.png")
