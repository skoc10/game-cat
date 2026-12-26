class_name Mission
extends Node
## Bir görev. Her görev game/missions/<oda>/ içinde kendi betiğidir: eşyalarını hazırlar, olanları dinler, sayar.
##
## Yazıları game/missions/gorevler.csv dosyasındadır: M_<AD> (adı), M_<AD>_DO (yapılacak iş),
## M_<AD>_NEW (geldiğinde üstteki kutuda çıkan), M_<AD>_HINT (Lokma'nın ipucu).

signal progressed(mission: Mission)
signal completed(mission: Mission)

## Dosyanın adı: sangir, kadife...
var id: StringName
var room: StringName
## Kaç kere yapılacak?
var goal := 1
var count := 0
## Her adımda ses çıkar mı? Saniye sayan görevlerde çıkmaz.
var ticks := true
var is_done := false

var _paths: Array[String] = []

var story: Story
var house: House
var cat: Cat
var nine: Nine


## Görev geldiğinde bir kez çağrılır; alt sınıf eşyalarını burada hazırlar.
func begin() -> void:
	pass


## Görev bitince ya da sahne kapanınca ortalığı bırakır.
func end() -> void:
	pass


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


## Yere düşmüş mü? Evin zemini 0 yüksekliğindedir.
static func is_low(item: Item, height := 0.18) -> bool:
	return item.world_box().position.y < height and not item.held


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
