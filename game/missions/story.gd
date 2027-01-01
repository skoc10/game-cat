class_name Story
extends Node
## Hikâyenin akışı: bölümler, görevler, anahtarlar ve açılan kapılar.
##
## Oyuncunun önünde hep tek bir görev durur (tracked). Bitene ya da oyuncu görevler ekranından veya Fındık'tan
## başkasını seçene kadar değişmez; sıradaki ancak ondan sonra gelir. Yarım bırakılan görev sayısını saklar.
## Bir bölümün görevlerinden KEY_AFTER tanesi bitince sıra anahtar görevine gelir; anahtar sıradaki odayı açar.
## Kalan görevler kaybolmaz: görevler ekranında durur, sonraki bölümlerde araya girer. Her birkaç görevde bir mini oyun gelir.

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
## Yarım bırakılanlarla birlikte aynı anda en çok bu kadar görev açık durur; en eskisi baştan başlamak üzere kapanır.
const MAX_ACTIVE := 3
const FIRST_AFTER := 4.0
## Biten görevden sonra yenisi bu kadar sonra gelir (saniye).
const NEXT_AFTER := 5.0
const KEY_AFTER := 8
## Oyuncuya önerilen görev sayısı.
const OFFERS := 3
## Bu kadar görev bitince sıradaki mini oyun gelir.
const MINI_EVERY := 4

const CHAPTERS := [
	{room = &"salon", time = &"sabah", missions = [&"sangir", &"tirmik", &"kutu", &"bocek", &"galeri", &"havuz", &"kucak", &"piyano", &"kadife", &"zirve", &"supurge", &"satranc", &"domino", &"yumak", &"balon", &"vazo", &"balikekran", &"sarkac"], key = &"soba", minis = [&"lav", &"teker", &"miyavoke"]},
	{room = &"mutfak", time = &"ogle", missions = [&"pasta", &"misir", &"ziyafet", &"buzdolabi", &"un", &"kurabiye", &"sut", &"hapsu", &"kapak", &"posta", &"smoothie", &"kasik", &"kruvasan", &"recel"], key = &"raf", minis = [&"bowling", &"ninja", &"parkur"]},
	{room = &"banyo", time = &"ikindi", missions = [&"ordek", &"macun", &"kurutma", &"bugu", &"baskul", &"kopuk", &"camasir", &"gozluk", &"terlik", &"havlu", &"semsiye", &"kagit", &"oje", &"dus"], key = &"lavabo", minis = [&"pist", &"saklambac", &"balonpatlat"]},
	{room = &"yatak", time = &"aksam", missions = [&"tuy", &"yildiz", &"defile", &"sapka", &"klavye", &"oteki", &"guguk", &"pelus", &"ressam", &"alarm", &"kale", &"dolap", &"muzik", &"bavul", &"battaniye"], key = &"yastik", minis = [&"isik", &"pence", &"trambolin"]},
	{room = &"gizli", time = &"gece", missions = [], key = &"final", minis = []},
]

var house: House
var cat: Cat
var nine: Nine

## Başlamış ama bitmemiş görevler; en son izlenen sondadır.
var active: Array[Mission] = []
## Üstteki kutuda duran görev.
var tracked: Mission
var chapter := 0
var running := false
## Final oynanırken yeni görev gelmez.
var resting := false

var _next_in := INF
## Kayıttan devam edilince geri gelecek görev: oyuncu en son bununla uğraşıyordu.
var _left: StringName
## Finalden sonra yeniden gelen son mini oyunun sırası.
var _encore := -1
## Fındık "başka görev" denince sıradaki önerilere geçer.
var _offered := 0


## Bütün görevlerin adları (mini oyunlar hariç).
static func all_missions() -> Array[StringName]:
	var found: Array[StringName] = []
	for one: Dictionary in CHAPTERS:
		found.append_array(one.missions)
		found.append(one.key)
	return found


static func chapter_of(id: StringName) -> int:
	for i in CHAPTERS.size():
		if id in CHAPTERS[i].missions or id == CHAPTERS[i].key or id in CHAPTERS[i].minis:
			return i
	return -1


static func room_of(id: StringName) -> StringName:
	var index := chapter_of(id)
	return CHAPTERS[index].room if index >= 0 else &""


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


static func is_key(id: StringName) -> bool:
	return CHAPTERS.any(func(one: Dictionary) -> bool: return one.key == id)


static func is_mini(id: StringName) -> bool:
	return CHAPTERS.any(func(one: Dictionary) -> bool: return id in one.minis)


## Görevin görevler ekranındaki yeri: "now" kutuda duran, "started" yarım kalan, "open" seçilebilen, "done" biten,
## "waiting" daha sırası gelmeyen anahtar, "locked" odası kapalı olan.
func state_of(id: StringName) -> StringName:
	if tracked and tracked.id == id:
		return &"now"
	if _is_active(id):
		return &"started"
	if Save.is_done(id):
		return &"done"
	if chapter_of(id) < 0 or chapter_of(id) > chapter:
		return &"locked"
	if is_key(id) and not is_key_ready():
		return &"waiting"
	return &"open"


## Biten görev de yeniden oynanır; anahtarlar bir kez bulunur.
func can_choose(id: StringName) -> bool:
	var state := state_of(id)
	return state in [&"now", &"started", &"open"] or state == &"done" and not is_key(id)


## Anahtar görevinin gelmesi için bu bölümde bitmesi gereken görev sayısı.
func missions_to_key() -> int:
	var now: Dictionary = CHAPTERS[chapter]
	return maxi(0, mini(KEY_AFTER, now.missions.size()) - now.missions.filter(Save.is_done).size())


func is_key_ready() -> bool:
	return missions_to_key() == 0


## Anahtar görevi hazır ama oyuncu başka bir işle uğraşıyor.
func is_key_waiting() -> bool:
	var key: StringName = CHAPTERS[chapter].key
	return is_key_ready() and not Save.is_done(key) and not _is_active(key)


## Fındık'ın önerdiği görevler: önce anahtar, sonra yarım kalanlar, sonra sıradakiler. Her çağrıda sonrakiler gelir.
func offers() -> Array[StringName]:
	var first: Array[StringName] = []
	if is_key_waiting():
		first.append(StringName(CHAPTERS[chapter].key))
	for mission in active:
		if mission != tracked:
			first.append(mission.id)
	var rest: Array[StringName] = []
	for index in range(chapter, -1, -1):
		for id: StringName in CHAPTERS[index].missions:
			if state_of(id) == &"open":
				rest.append(id)
	var games: Array[StringName] = []
	for index in chapter + 1:
		for id: StringName in CHAPTERS[index].minis:
			if state_of(id) == &"open" or rest.is_empty() and state_of(id) == &"done":
				games.append(id)
	# Üç öneriden biri mini oyun olsun.
	for i in games.size():
		rest.insert(mini(i * OFFERS + OFFERS - 1, rest.size()), games[i])
	first = first.slice(0, OFFERS)
	for i in mini(OFFERS - first.size(), rest.size()):
		first.append(rest[(_offered + i) % rest.size()])
	_offered += OFFERS
	return first


## Kayıttaki yerden başlar.
func start() -> void:
	running = true
	chapter = Save.chapter
	for i in range(1, chapter + 1):
		if i < 4:
			house.open_room(CHAPTERS[i].room, true)
	if Save.finished:
		house.open_room(&"gizli", true)
	_left = Save.last_mission if state_of(Save.last_mission) == &"open" else &""
	_enter_chapter(true)


func _enter_chapter(instantly: bool) -> void:
	house.daylight.set_time(CHAPTERS[chapter].time, 0.0 if instantly else 6.0)
	# Oyuncunun bıraktığı görev beklemeden geri gelir.
	_next_in = 0.0 if _left else FIRST_AFTER
	chapter_started.emit(chapter)


## Sırada bekleyen görev; şimdi verilecek bir şey yoksa boş.
func next_mission() -> StringName:
	if is_key_waiting():
		return CHAPTERS[chapter].key
	if active:
		return active[-1].id
	var game := _next_mini()
	if game != &"" and _is_time_to_play():
		return game
	# Önce bu bölümün görevleri, sonra eskilerden kalanlar.
	for index in range(chapter, -1, -1):
		for id: StringName in CHAPTERS[index].missions:
			if not Save.is_done(id) and not _is_active(id):
				return id
	if game == &"" and Save.finished:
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


## Biten her birkaç göreve bir mini oyun düşer.
func _is_time_to_play() -> bool:
	var worked := 0
	for one: Dictionary in CHAPTERS:
		worked += one.missions.filter(Save.is_done).size()
	return worked / MINI_EVERY > all_minis().filter(Save.is_done).size()


func _is_active(id: StringName) -> bool:
	return active.any(func(mission: Mission) -> bool: return mission.id == id)


## Yeni görev ancak oyuncunun önü boşken gelir.
func _physics_process(delta: float) -> void:
	if not running or resting or tracked:
		return
	_next_in -= delta
	if _next_in > 0.0:
		return
	_next_in = NEXT_AFTER
	if _left:
		give(_left, &"back")
	else:
		var id := next_mission()
		if id:
			give(id)


## Oyuncu görevler ekranından ya da Fındık'ın önerdiklerinden birini seçti.
func choose(id: StringName) -> Mission:
	return give(id, &"chosen") if can_choose(id) else null


## Görevi başlatır ve kutuya koyar; başlamışsa yalnızca kutuya döner.
## why, görevin nereden geldiğidir: boşsa sırası gelmiştir, "chosen" oyuncu seçmiştir, "back" kayıttan devam ediyordur.
func give(id: StringName, why := &"") -> Mission:
	_left = &""
	for mission in active:
		if mission.id == id:
			track(mission)
			return mission
	while active.size() >= MAX_ACTIVE:
		put_away(active[0] if active[0] != tracked else active[1])
	var folder := room_of(id)
	var mission: Mission = (load(FOLDER % [folder, id]) as GDScript).new()
	mission.id = id
	mission.why = why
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
	if tracked == mission:
		return
	var before := tracked
	tracked = mission
	if mission:
		active.erase(mission)
		active.append(mission)
		nine.prefer(mission)
	# Daha hiçbir şey yapılmamış görev açık kalmaz; yarım kalan sayısını saklar.
	if before and not before.is_done and not before.is_halfway():
		put_away(before)
	Save.last_mission = mission.id if mission else &""
	if running:
		Save.store()
	tracked_changed.emit(mission)


## Görevi bitmeden kapatır; görevler ekranında baştan başlamak üzere durur.
func put_away(mission: Mission) -> void:
	active.erase(mission)
	mission.end()
	mission.queue_free()


func retry(mission: Mission) -> void:
	mission_retried.emit(mission)


func _on_completed(mission: Mission) -> void:
	active.erase(mission)
	var before := Closet.progress()
	Save.finish(mission.id)
	mission_completed.emit(mission)
	for gift: String in [CatLook.news(before, Closet.progress()), FindikLook.news(before.y, Closet.progress().y)]:
		if gift:
			unlocked.emit(gift)
	mission.end()
	mission.queue_free()
	if tracked == mission:
		track(null)
		_next_in = NEXT_AFTER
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
