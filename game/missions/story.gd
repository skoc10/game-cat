class_name Story
extends Node
## Hikâyenin akışı: bölümler, sırayla gelen görevler, anahtarlar ve açılan kapılar.
##
## Bir bölümün görevlerinden KEY_AFTER tanesi bitince anahtar görevi gelir; anahtar sıradaki odayı açar.
## Kalan görevler kaybolmaz, sonraki bölümlerde araya girer. Her birkaç görevde bir mini oyun gelir.

signal mission_arrived(mission: Mission)
signal mission_progressed(mission: Mission)
signal mission_completed(mission: Mission)
## Üstteki kutuda ve saatte gösterilen görev değişti; null olabilir.
signal tracked_changed(mission: Mission)
signal chapter_started(index: int)
## Bir deneme boşa gitti, görev baştan kuruldu.
signal mission_retried(mission: Mission)
## Görev ekranda bir şey göstermek istiyor: ortada bir an beliren iri yazı, ya da altta duran açıklama (boşsa kalkar).
signal shouted(text: String, color: Color)
signal noted(text: String)
## Lokma'nın görev sırasında araya girdiği söz.
signal remarked(line: String)
## Biten görev dolapta yeni parça açtı; text ekranda gösterilecek haberdir.
signal unlocked(text: String)

const FOLDER := "res://game/missions/%s/%s.gd"
const MAX_ACTIVE := 3
const FIRST_AFTER := 4.0
## Biten görevden sonra yenisi bu kadar sonra gelir; takılan oyuncuya da bir süre sonra başka bir iş çıkar (saniye).
const NEXT_AFTER := 5.0
const NEXT_ANYWAY := 75.0
const KEY_AFTER := 8
## Bu kadar görev bitince sıradaki mini oyun gelir.
const MINI_EVERY := 4

const CHAPTERS := [
	{room = &"salon", time = &"sabah", missions = [&"sangir", &"tirmik", &"kutu", &"galeri", &"havuz", &"kucak", &"piyano", &"kadife", &"zirve", &"supurge", &"satranc", &"domino", &"yumak", &"balon", &"vazo", &"balikekran", &"sarkac"], key = &"soba", minis = [&"lav", &"teker", &"miyavoke"]},
	{room = &"mutfak", time = &"ogle", missions = [&"pasta", &"misir", &"buzdolabi", &"un", &"kurabiye", &"sut", &"hapsu", &"kapak", &"posta", &"smoothie", &"kasik", &"kruvasan", &"recel"], key = &"raf", minis = [&"bowling", &"ninja", &"parkur"]},
	{room = &"banyo", time = &"ikindi", missions = [&"ordek", &"macun", &"kurutma", &"bugu", &"baskul", &"kopuk", &"camasir", &"gozluk", &"terlik", &"havlu", &"semsiye", &"kagit", &"oje", &"dus"], key = &"lavabo", minis = [&"pist", &"balonpatlat"]},
	{room = &"yatak", time = &"aksam", missions = [&"tuy", &"yildiz", &"sapka", &"klavye", &"oteki", &"pelus", &"ressam", &"alarm", &"kale", &"dolap", &"muzik", &"bavul", &"battaniye"], key = &"yastik", minis = [&"isik", &"pence", &"trambolin"]},
	{room = &"gizli", time = &"gece", missions = [], key = &"final", minis = []},
]

var house: House
var cat: Cat
var nine: Nine

## Gelen ama bitmeyen görevler.
var active: Array[Mission] = []
var tracked: Mission
var chapter := 0
var running := false
## Final oynanırken yeni görev gelmez.
var resting := false

var _next_in := INF
## Finalden sonra yeniden gelen son mini oyunun sırası.
var _encore := -1


## Bütün görevlerin adları (mini oyunlar hariç).
static func all_missions() -> Array[StringName]:
	var found: Array[StringName] = []
	for one: Dictionary in CHAPTERS:
		found.append_array(one.missions)
		found.append(one.key)
	return found


static func room_of(id: StringName) -> StringName:
	for one: Dictionary in CHAPTERS:
		if id in one.missions or id == one.key or id in one.minis:
			return one.room
	return &""


## Bütün mini oyunlar, bölüm sırasıyla.
static func all_minis() -> Array[StringName]:
	var found: Array[StringName] = []
	for one: Dictionary in CHAPTERS:
		found.append_array(one.minis)
	return found


## Mini oyun rekorunun yazılışı. Kayıtta büyük sayı hep daha iyidir; az olması iyi olan süre ve atış ters yazılır.
static func record_text(id: StringName, record: float) -> String:
	var kind: String = {
		&"bowling": "THROWS", &"pist": "METERS", &"teker": "WHOLE_METERS",
		&"miyavoke": "POINTS", &"ninja": "POINTS", &"balonpatlat": "POINTS", &"pence": "PRIZES", &"trambolin": "POINTS",
	}.get(id, "SECONDS")
	var n: Variant = roundi(record)
	match kind:
		"THROWS": n = roundi(20.0 - record)
		"METERS": n = "%.1f" % record
		"SECONDS": n = roundi(1000.0 - record)
	return TranslationServer.translate("RECORD_METERS" if kind == "WHOLE_METERS" else "RECORD_" + kind).format({n = n})


func is_key(id: StringName) -> bool:
	return CHAPTERS.any(func(one: Dictionary) -> bool: return one.key == id)


func is_mini(id: StringName) -> bool:
	return CHAPTERS.any(func(one: Dictionary) -> bool: return id in one.minis)


## Kayıttaki yerden başlar.
func start() -> void:
	running = true
	chapter = Save.chapter
	for i in range(1, chapter + 1):
		if i < 4:
			house.open_room(CHAPTERS[i].room, true)
	if Save.finished:
		house.open_room(&"gizli", true)
	_enter_chapter(true)


func _enter_chapter(instantly: bool) -> void:
	house.daylight.set_time(CHAPTERS[chapter].time, 0.0 if instantly else 6.0)
	_next_in = FIRST_AFTER
	chapter_started.emit(chapter)


## Sırada bekleyen görev; şimdi verilecek bir şey yoksa boş.
func next_mission() -> StringName:
	var now: Dictionary = CHAPTERS[chapter]
	if _is_key_ready() and not _is_active(now.key) and not Save.is_done(now.key):
		return now.key
	var game := _next_mini()
	if game != &"" and _is_time_to_play():
		return game
	# Önce bu bölümün görevleri, sonra eskilerden kalanlar.
	for index in range(chapter, -1, -1):
		for id: StringName in CHAPTERS[index].missions:
			if not Save.is_done(id) and not _is_active(id):
				return id
	if game == &"" and Save.finished and active.is_empty():
		# Her şey bitince mini oyunlar sırayla yeniden gelir; rekor kırmanın sonu yoktur.
		_encore = (_encore + 1) % all_minis().size()
		return all_minis()[_encore]
	return game


## Odası açılmış, henüz oynanmamış ilk mini oyun.
func _next_mini() -> StringName:
	for index in chapter + 1:
		for id: StringName in CHAPTERS[index].minis:
			if not Save.is_done(id) and not _is_active(id):
				return id
	return &""


## Biten her birkaç göreve bir mini oyun düşer; aynı anda yalnızca biri bekler.
func _is_time_to_play() -> bool:
	if active.any(func(mission: Mission) -> bool: return is_mini(mission.id)):
		return false
	var worked := 0
	for one: Dictionary in CHAPTERS:
		worked += one.missions.filter(Save.is_done).size()
	return worked / MINI_EVERY > all_minis().filter(Save.is_done).size()


func _is_key_ready() -> bool:
	var now: Dictionary = CHAPTERS[chapter]
	var finished: int = now.missions.filter(Save.is_done).size()
	return finished >= mini(KEY_AFTER, now.missions.size())


func _is_active(id: StringName) -> bool:
	return active.any(func(mission: Mission) -> bool: return mission.id == id)


func _physics_process(delta: float) -> void:
	if not running or resting:
		return
	_next_in -= delta
	if _next_in > 0.0:
		return
	_next_in = NEXT_ANYWAY
	var id := next_mission()
	if id == &"":
		return
	# Anahtar görevi sıra beklemez.
	if active.size() < MAX_ACTIVE or is_key(id):
		give(id)


## Görevi başlatır. Testler ve menü istediği görevi böyle çağırır.
func give(id: StringName) -> Mission:
	for mission in active:
		if mission.id == id:
			track(mission)
			return mission
	var folder := room_of(id)
	var mission: Mission = (load(FOLDER % [folder, id]) as GDScript).new()
	mission.id = id
	# Bölümün odasından başka yerde geçen görev kendi odasını kurulurken söyler.
	if mission.room == &"":
		mission.room = folder
	mission.name = String(id).to_pascal_case()
	mission.story = self
	mission.house = house
	mission.cat = cat
	mission.nine = nine
	active.append(mission)
	add_child(mission)
	mission.progressed.connect(func(one: Mission) -> void: mission_progressed.emit(one))
	mission.completed.connect(_on_completed)
	mission.begin()
	mission_arrived.emit(mission)
	if not mission.is_done:
		track(mission)
	return mission


func track(mission: Mission) -> void:
	if tracked != mission:
		tracked = mission
		if mission:
			nine.prefer(mission)
		tracked_changed.emit(mission)


## Saat açıkken Tab öteki göreve geçer.
func track_next() -> void:
	if active.size() > 1:
		track(active[(active.find(tracked) + 1) % active.size()])


func retry(mission: Mission) -> void:
	mission_retried.emit(mission)


func _on_completed(mission: Mission) -> void:
	active.erase(mission)
	var before := Closet.progress()
	Save.finish(mission.id)
	mission_completed.emit(mission)
	var gift := CatLook.news(before, Closet.progress())
	if gift:
		unlocked.emit(gift)
	mission.end()
	mission.queue_free()
	if tracked == mission:
		tracked = null
		tracked_changed.emit(null)
		if active:
			track(active[-1])
	_next_in = minf(_next_in, NEXT_AFTER)
	if mission.id == CHAPTERS[chapter].key:
		if chapter < 4:
			chapter += 1
			Save.chapter = chapter
			Save.store()
			if chapter < 4:
				house.open_room(CHAPTERS[chapter].room)
			_enter_chapter(false)
		else:
			Save.finished = true
			Save.store()


## Çalışan bütün görevleri bitirmeden kapatır.
func stop() -> void:
	running = false
	for mission in active:
		mission.end()
		mission.queue_free()
	active.clear()
	tracked = null
