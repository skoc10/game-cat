class_name Mission
extends Node
## Bir görev. Her görev game/missions/<oda>/ içinde kendi betiğidir: eşyalarını hazırlar, olanları dinler, sayar.
##
## Yazıları game/missions/gorevler.csv dosyasındadır: M_<AD> (adı), M_<AD>_DO (yapılacak iş),
## M_<AD>_NEW (geldiğinde üstteki kutuda çıkan), M_<AD>_HINT (Lokma'nın ipucu). Nasıl yapılacağı nasil.csv
## dosyasındadır: M_<AD>_1, M_<AD>_2... Fındık ve görevler ekranı bunları adım adım gösterir.

signal progressed(mission: Mission)
signal completed(mission: Mission)

## Yazısında sayı geçen görevlerin sayısı. Daha başlamamış görevin kartı bunu yazar; begin() içindekiyle aynı olmalı.
const GOALS: Dictionary[StringName, int] = {
	&"sangir": 5, &"kutu": 4, &"bocek": 5, &"galeri": 5, &"havuz": 3, &"kucak": 20, &"kadife": 3, &"zirve": 3, &"supurge": 8, &"satranc": 8, &"domino": 26, &"yumak": 3, &"balon": 8, &"vazo": 4, &"balikekran": 10, &"lav": 25,
	&"misir": 10, &"ziyafet": 3, &"buzdolabi": 4, &"kurabiye": 6, &"hapsu": 3, &"kapak": 5, &"posta": 5, &"kruvasan": 3, &"recel": 30, &"bowling": 6, &"parkur": 12,
	&"ordek": 5, &"macun": 3, &"kurutma": 5, &"baskul": 3, &"kopuk": 4, &"camasir": 12, &"terlik": 4, &"semsiye": 3, &"oje": 24, &"pist": 2, &"saklambac": 5,
	&"tuy": 3, &"yildiz": 6, &"defile": 5, &"sapka": 5, &"oteki": 3, &"guguk": 3, &"ressam": 30, &"dolap": 4, &"muzik": 5, &"isik": 8, &"final": 4,
}

## Dosyanın adı: sangir, kadife...
var id: StringName
## İşin geçtiği oda; boş bırakılırsa bölümün odasıdır.
var room: StringName
## Kaç kere yapılacak?
var goal := 1
var count := 0
## Her adımda ses çıkar mı? Saniye sayan görevlerde çıkmaz.
var ticks := true
var is_done := false
## Görev kendi müziğini çalıyor; evin müziği susar.
var own_music := false
## Nereden geldi: sırası gelmiş (boş), oyuncu seçmiş ("chosen"), kayıttan sürüyor ("back").
var why := &""

var _paths: Array[String] = []

var story: Story
var house: House
var cat: Cat
var nine: Nine


## Görev geldiğinde bir kez çağrılır; alt sınıf eşyalarını burada hazırlar.
func begin() -> void:
	pass


## Görev bitince, oyuncu başkasını seçince ya da sahne kapanınca ortalığı bırakır.
func end() -> void:
	pass


## Kedinin şimdi gitmesi gereken yerler (dünya noktaları); işaret ve pati izleri en yakınını gösterir.
## Görev ilerledikçe değişir: önce aranan eşya, o ağızdayken götürüleceği yer.
func where() -> Array[Vector3]:
	return [focus()]


## Patiler şu an görevin işinde mi? Öyleyse Fındık'ın kapısına ya da dolaba denk gelen pati ekran açmaz.
func has_paws() -> bool:
	return false


## Başka göreve geçilince yapılan kadarı saklansın mı?
func is_halfway() -> bool:
	return count > 0


static func title_of(what: StringName) -> String:
	return TranslationServer.translate("M_" + String(what).to_upper())


## Başlamamış görevin yazısı: "5 eşya kır".
static func task_of(what: StringName) -> String:
	return String(TranslationServer.translate("M_%s_DO" % String(what).to_upper())).format({n = GOALS.get(what, 1)})


## Adımların sonundaki {paw} gibi yerlere basılacak tuşun adı gelir (HowTo).
static func steps_of(what: StringName) -> PackedStringArray:
	var found: PackedStringArray = []
	for i in range(1, 6):
		var name := "M_%s_%d" % [String(what).to_upper(), i]
		var words := String(TranslationServer.translate(name))
		if words == name:
			break
		found.append(words)
	return found


## Lokma'nın ipucu; görevin durumuna göre değişebilir.
func hint() -> String:
	return key("_HINT")


func key(suffix := "") -> String:
	return "M_" + String(id).to_upper() + suffix


func title() -> String:
	return tr(key())


## "5 eşya kır"
func task() -> String:
	return tr(key("_DO")).format({n = goal})


## "5 eşya kırma görevi geldi"
func news() -> String:
	return tr(key("_NEW")).format({n = goal})


## "2/5"; tek seferlik işlerde boş.
func score() -> String:
	return "%d/%d" % [count, goal] if goal > 1 else ""


func add(amount := 1) -> void:
	set_count(count + amount)


func set_count(value: int) -> void:
	if is_done or value == count:
		return
	count = clampi(value, 0, goal)
	progressed.emit(self)
	if count >= goal:
		finish()


## Mini oyunların sonucu: büyük olan iyidir. Öteki görevlerde rekor tutulmaz.
func record() -> float:
	return 0.0


## Rekorun ekrana yazılışı.
func record_text() -> String:
	return Story.record_text(id, record())


## Ekranın ortasında bir an beliren iri yazı: "3", "Süper!".
func shout(text: String, color := Color(1.0, 0.76, 0.36)) -> void:
	story.shouted.emit(tr(text), color)


## Ekranın altında duran kısa açıklama; boş metin kaldırır. Görev kapanınca kendiliğinden kalkar.
func note(text := "") -> void:
	if text and not tree_exiting.is_connected(note):
		tree_exiting.connect(note)
	story.noted.emit(tr(text) if text else "")


func finish() -> void:
	if is_done:
		return
	is_done = true
	count = goal
	completed.emit(self)


## Bu görevde işe yarayan ne varsa ortasını verir; fotoğraf makinesi oraya bakar.
func focus() -> Vector3:
	return cat.eye_position()


# --- Alt sınıfların sık kullandıkları ---

## Verilen eşyalar kırıldıysa ya da kaybolduysa yerine koyar; görev bitene kadar ev onları toplamaz.
func prepare(paths: Array) -> void:
	house.keep(paths, true)
	if _paths.is_empty():
		tree_exiting.connect(func() -> void: house.keep(_paths, false))
	for path: String in paths:
		if not _paths.has(path):
			_paths.append(path)
		house.restore(path)


## Bu eşyaların ortaları; kırılmış ya da ağızda olan sayılmaz.
func spots(paths: Array) -> Array[Vector3]:
	var found: Array[Vector3] = []
	for path: String in paths:
		var item := house.item(path)
		if item and not item.held:
			found.append(item.center())
	return found


## Kedinin ağzında bunlardan biri mi var?
func carries(paths: Array) -> bool:
	return cat.mouth.item != null and paths.any(func(path: String) -> bool: return house.item(path) == cat.mouth.item)


## Yere düşmüş mü? Evin zemini 0 yüksekliğindedir.
static func is_low(item: Item, height := 0.18) -> bool:
	return item.world_box().position.y < height and not item.held


## Patinin yetiştiği parçalar, bakılan yöne en yakın olan başta. Uçan küçük şeylerde vuruş geniş sayılır:
## angle, bakılan yönden ne kadar uzağının da tutulmuş sayılacağıdır (derece).
func under_paw(things: Array, reach := 0.72, angle := 19.0) -> Array:
	var from := cat.eye_position()
	var look := cat.look_direction()
	var found: Array[Array] = []
	for thing: Variant in things:
		if not is_instance_valid(thing):
			continue
		var way: Vector3 = (thing.center() if thing is Item else thing.global_position) - from
		var far := maxf(way.length(), 0.01)
		# Burnunun dibindeki şey yandan da vurulur.
		var off := look.angle_to(way) - asin(minf(1.0, 0.07 / far))
		if far < reach and off < deg_to_rad(angle):
			found.append([off, thing])
	found.sort_custom(func(a: Array, b: Array) -> bool: return a[0] < b[0])
	return found.map(func(one: Array) -> Variant: return one[1])


## Nine'yi görevin durağına çağırır; görev bitince kendi işine döner.
func call_nine(spot_name: String, where := room) -> void:
	nine.ask(self, where, spot_name)
	var let_go := func() -> void:
		if is_instance_valid(nine):
			nine.release(self)
	if not tree_exiting.is_connected(let_go):
		tree_exiting.connect(let_go, CONNECT_ONE_SHOT)


## Yaramazlık olduğunda çağrılır; görev kapanınca dinlemeyi bırakır.
func listen(to: Callable) -> void:
	Mischief.happened.connect(to)
	tree_exiting.connect(func() -> void:
		if Mischief.happened.is_connected(to):
			Mischief.happened.disconnect(to))


func every(seconds: float, what: Callable) -> Timer:
	var timer := Timer.new()
	timer.wait_time = seconds
	timer.process_callback = Timer.TIMER_PROCESS_PHYSICS
	timer.timeout.connect(what)
	add_child(timer)
	timer.start()
	return timer


func after(seconds: float, what: Callable) -> void:
	var wait := create_tween().set_process_mode(Tween.TWEEN_PROCESS_PHYSICS)
	wait.tween_callback(func() -> void:
		if not is_done:
			what.call()).set_delay(seconds)
