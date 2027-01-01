class_name Narrator
extends Node
## Hikâyeyi oyuncuya anlatır: görev gelince önce koldaki saat titrer ve "dıt" der, sonra üstteki kutu iner.
##
## Lokma'nın sözleri, bölüm kartları, biten görevin sesi ve fotoğrafı da buradan yönetilir. İlk sabah Lokma oyuncuyu
## duvardaki fare Fındık'a yollar; görevlerin nasıl yapılacağını ve yerlerini o söyler.

## Saat göründükten sonra kutunun inmesine kadar geçen süre (saniye).
const BOX_AFTER := 2.2
## İlk sabah Fındık'a uğramayan oyuncuya görev yine de bu kadar sonra gelir (saniye).
const FINDIK_PATIENCE := 14.0
## Bu kadar süre ilerleme olmazsa Fındık düğmesi hoplar (saniye).
const STUCK_AFTER := 50.0
## Duyuruların rengi
const COLORS := {"TASK_NEW": Ui.ROSE, "TASK_MINI": Ui.LILAC, "TASK_KEY": Ui.GOLD, "TASK_BACK": Ui.MINT}
## Lokma'nın ilk sabahki sözleri; sonuncusu Fındık'a yollar.
const HELLO: Array[String] = ["L_HELLO1", "L_HELLO2", "L_HELLO3", "L_HELLO4"]
const WELCOME := {&"mutfak": ["L_MUTFAK1", "L_MUTFAK2"], &"banyo": ["L_BANYO1", "L_BANYO2"], &"yatak": ["L_YATAK1", "L_YATAK2"], &"gizli": ["L_FINAL1"]}
## Bölümün saat başlangıcı; koldaki saat bundan ileri sayar (dakika).
const CLOCK := [8 * 60 + 10, 12 * 60 + 20, 15 * 60 + 40, 19 * 60 + 15, 23 * 60 + 30]

var story: Story
var house: House
var cat: Cat
var nine: Nine
var hud: Hud
var gadgets: Gadgets
var photos: PhotoBooth
var guide: Guide

## Saatte görünen, kutusu henüz inmemiş görev; o arada bitmiş ya da değiştirilmiş olabilir.
var _coming: Mission
## Son ilerlemeden beri geçen süre.
var _idle := 0.0
var _welcomed := {}
var _played := 0.0
var _panics := 0
## Kovalamaca müziği, Nine sakinleştikten sonra bu kadar daha sürer (saniye).
const CHASE_TAIL := 3.0
var _chase_music := 0.0


func begin() -> void:
	story.mission_arrived.connect(_on_arrived)
	story.mission_progressed.connect(_on_progressed)
	story.mission_completed.connect(_on_completed)
	story.mission_retried.connect(_on_retried)
	story.tracked_changed.connect(_on_tracked)
	story.chapter_started.connect(_on_chapter)
	story.shouted.connect(hud.shout)
	story.remarked.connect(lokma_says)
	story.unlocked.connect(func(text: String) -> void: hud.tasks.toast(tr("CLOSET_GIFT"), text, "★", Ui.GOLD, 3.4))
	story.noted.connect(func(text: String) -> void:
		if text:
			hud.notice(text)
		else:
			hud.hide_notice())
	house.lokma.poked.connect(ask_for_hint)
	house.room_opened.connect(_on_room_opened)
	house.carrier.shut.connect(hud.notice.bind("ESCAPE_HINT"))
	house.carrier.escaped.connect(hud.hide_notice)
	house.hamper.shut.connect(hud.notice.bind("ESCAPE_HINT_BASKET"))
	house.hamper.escaped.connect(hud.hide_notice)


## Yeni oyunda Lokma kendini tanıtır ve oyuncuyu Fındık'a yollar. Kayıttan devam edilince doğrudan görevler başlar.
func start() -> void:
	if Save.done.is_empty() and Save.chapter == 0 and not Save.met_findik:
		_welcomed[&"salon"] = true
		hud.show_card(tr("CHAPTER_CARD").format({n = 1}), "ROOM_SALON")
		_later(1.5, func() -> void:
			for line in HELLO:
				lokma_says(line)
			hud.talk.finished.connect(_send_to_findik, CONNECT_ONE_SHOT))
	else:
		story.start()


## Kutuda "Fındık'ın kapısına pati at" yazar, pati izleri kapıya uzanır. Oyuncu gitmezse görevler yine de başlar.
func _send_to_findik() -> void:
	if Save.met_findik or story.running:
		return
	hud.tasks.guide(tr("FINDIK_MEET"), tr("FINDIK_MEET_DO"))
	house.call_findik(&"salon", true)
	guide.lead_to(func() -> Array[Vector3]: return [house.findik_at(&"salon")])
	hud.findik_button.calling = true
	_later(FINDIK_PATIENCE, meet_findik)


## Tanışma bitti; bundan sonrası görevlerin kendi akışıdır.
func meet_findik() -> void:
	if story.running:
		return
	hud.tasks.guide()
	# Oyuncu Lokma'yı sonuna kadar dinlemeden gittiyse "git, tanışın" sözü havada kalmasın.
	hud.talk.forget(tr(HELLO[-1]))
	house.call_findik(&"salon", false)
	guide.stop()
	hud.findik_button.calling = false
	story.start()


## Sahne kapanırsa bekleyen iş de kaybolur; oyun dururken süre işlemez.
func _later(seconds: float, what: Callable) -> void:
	create_tween().tween_callback(what).set_delay(seconds)


func _process(delta: float) -> void:
	_played += delta
	var minutes: int = CLOCK[story.chapter] + int(_played / 60.0)
	cat.paws.watch.set_clock("%02d:%02d" % [minutes / 60 % 24, minutes % 60])


## Müzik olana göre değişir: kovalamaca, mini oyun, akşam ve gece, ya da evin sakin ezgisi.
func _choose_music() -> void:
	if nine.state == Nine.ANGRY:
		_chase_music = CHASE_TAIL
	if _chase_music > 0.0:
		Music.play(&"kovalama", 0.35)
	elif story.tracked and story.tracked.own_music:
		Music.play(&"", 0.4)
	elif story.tracked and Story.is_mini(story.tracked.id) and house.room_at(cat.global_position) == story.tracked.room:
		Music.play(&"mini", 0.8)
	elif gadgets.is_music_near() or nine.has_in_lap(cat):
		Music.play(&"", 1.0)
	elif Music.current != &"final" or not story.active.is_empty():
		Music.play(&"gece" if story.chapter >= 3 else &"ev", 2.0)


func _physics_process(delta: float) -> void:
	_chase_music = maxf(0.0, _chase_music - delta)
	if not story.running:
		return
	# Uzun süre ilerleyemeyen oyuncuya köşedeki Fındık el eder.
	_idle = _idle + delta if story.tracked and not guide.is_on() else 0.0
	hud.findik_button.calling = _idle > STUCK_AFTER
	if Engine.get_physics_frames() % 30 != 0:
		return
	_choose_music()
	# Bölümün odasına ilk girişte kart ve Lokma'nın sözleri.
	var room: StringName = Story.CHAPTERS[story.chapter].room
	if not _welcomed.has(room) and story.chapter > 0 and (house.room_at(cat.global_position) == room or room == &"gizli"):
		_welcomed[room] = true
		hud.show_card(tr("CHAPTER_CARD").format({n = story.chapter + 1}), "ROOM_" + String(room).to_upper())
		for line: String in WELCOME.get(room, []):
			lokma_says(line)


func lokma_says(line: String, urgent := false) -> void:
	hud.talk.say(&"NAME_LOKMA", tr(line), house.lokma, urgent)


## Fanusa pati atılınca ya da ipucu istenince.
func ask_for_hint() -> void:
	_panics = _panics % 3 + 1
	var mission := story.tracked
	lokma_says("L_PANIC%d" % _panics if mission else ("L_FREE" if Save.finished else "L_IDLE"), true)
	if mission:
		lokma_says(mission.hint())


# --- Görev duyuruları ---

## Sırası gelen görev önce saatte görünür, sonra kutu iner. Oyuncunun seçtiği ya da kayıttan sürdürdüğü görevde beklenmez.
func _on_arrived(mission: Mission) -> void:
	_coming = mission
	_show_on_watch(mission)
	cat.paws.watch.buzz()
	Input.start_joy_vibration(0, 0.4, 0.2, 0.35)
	if mission.why:
		_drop_box()
		return
	cat.paws.show_watch(BOX_AFTER + 1.2)
	var which := mission.get_instance_id()
	_later(BOX_AFTER, func() -> void:
		if is_instance_valid(_coming) and _coming.get_instance_id() == which:
			_drop_box())


## Saate bakıldı; şimdi üstteki kutu "5 eşya kırma görevi geldi" der ve görev bitene kadar kalır.
func _drop_box() -> void:
	var mission := _coming
	_coming = null
	if mission.is_done:
		return
	var head := "TASK_KEY" if Story.is_key(mission.id) else "TASK_MINI" if Story.is_mini(mission.id) else "TASK_BACK" if mission.why == &"back" else "TASK_NEW"
	hud.tasks.present(mission, tr(head), COLORS[head])
	Sfx.play(&"gorev_yeni", cat.eye_position(), -8.0)
	hud.learn_watch()


func _show_on_watch(mission: Mission) -> void:
	cat.paws.watch.show_mission(mission)


func _on_progressed(mission: Mission) -> void:
	_idle = 0.0
	if mission == story.tracked:
		_show_on_watch(mission)
		hud.tasks.refresh()
	elif not mission.is_done and mission.count > 0 and mission.ticks:
		# Yarım bırakılan görev arka planda ilerledi; oyuncunun görevi kutuda kalır.
		hud.tasks.toast(mission.title(), mission.score(), "♥", Ui.LILAC, 1.6, mission.id)
	if mission.count > 0 and mission.count < mission.goal and mission.ticks:
		Sfx.play(&"gorev_adim", cat.eye_position(), -9.0, 0.9 + 0.3 * mission.count / mission.goal)


func _on_retried(mission: Mission) -> void:
	hud.tasks.toast(mission.title(), tr("TASK_RETRY"), "↻", Ui.BERRY, 2.4)


func _on_tracked(mission: Mission) -> void:
	_idle = 0.0
	guide.stop()
	_show_on_watch(mission)
	# Yeni gelen görevin kutusu saatten sonra iner.
	if mission == null or mission != _coming:
		hud.tasks.follow(mission)
		hud.tasks.refresh()


func _on_completed(mission: Mission) -> void:
	Sfx.play(&"gorev_bitti", cat.eye_position(), -5.0)
	Effects.confetti(house, cat.eye_position() + cat.look_direction() * 0.75 + Vector3.UP * 0.15, 60)
	photos.snap(mission.id, mission.focus())
	# Kendi görevi bitince kutu söyler; arka planda biten görev şeritte görünür.
	var tell := hud.tasks.celebrate if mission == story.tracked else hud.tasks.toast
	if mission.record() > 0.0:
		var best := Save.beat(mission.id, mission.record())
		tell.call(tr("RECORD_NEW") if best else tr("TASK_DONE"), "%s  %s" % [mission.title(), mission.record_text()], "★", Ui.GOLD, 3.2)
	elif Story.is_key(mission.id) and mission.id != &"final":
		tell.call(tr("TASK_DONE"), tr("TASK_KEY_FOUND"), "✓", Ui.GOLD, 2.6)
	else:
		tell.call(tr("TASK_DONE"), mission.title(), "✓", Ui.MINT, 2.6)
	if not Story.is_key(mission.id) and not hud.talk.is_talking() and cat.global_position.distance_to(house.lokma.global_position) < 6.0 and randf() < 0.5:
		_later(1.4, func() -> void: lokma_says(["L_PRAISE1", "L_PRAISE2", "L_PRAISE3"].pick_random()))
	if mission != story.tracked and story.is_key_waiting():
		hud.tasks.toast(tr("TASK_KEY"), tr("TASK_KEY_WAITING"), "!", Ui.GOLD, 4.0)


# --- Bölümler ---

func _on_chapter(index: int) -> void:
	_played = 0.0
	nine.chapter = index
	if index > 0:
		house.move_lokma(Story.CHAPTERS[index].room)


func _on_room_opened(room: StringName) -> void:
	# Kırmızı kapının arkasında kutu değil sürpriz vardır.
	if room == &"gizli":
		return
	_later(2.8, func() -> void:
		hud.tasks.toast(tr("ROOM_OPENED").format({room = tr("ROOM_" + String(room).to_upper())}), tr("CHAPTER_CARD").format({n = story.chapter + 1}), "", Ui.GOLD, 3.2))


func found_button(id: String) -> void:
	Save.add_button(id)
	hud.tasks.toast(tr("BUTTON_FOUND").format({n = Save.buttons.size(), all = House.button_total()}), Closet.news(Save.buttons.size()), "", Ui.GOLD, 2.6)
