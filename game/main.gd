extends Node3D
## Oyunun giriş sahnesi: ana menü, açılış, oyun ve final arasındaki geçişler burada yapılır; evi, kediyi,
## Nine'yi, hikâyeyi ve ekrandaki yazıları birbirine bağlar.

## Kaldığı yerden sürdürürken kedinin uyandığı minder.
const BED := "salon/KediMinderi"
## Dolabın ve Fındık'ın kapısının önünde ipucunun göründüğü uzaklık (metre).
const CLOSET_NEAR := 1.0
const FINDIK_NEAR := 0.8
## Kapısı çalınan Fındık'ın dışarı çıkması ve konuşmadan sonra dışarıda kalması (saniye).
const GREET_SECONDS := 0.7
const FAREWELL_SECONDS := 4.0

@onready var house: House = $House
@onready var cat: Cat = $Cat
@onready var nine: Nine = $Nine
@onready var story: Story = $Story
@onready var narrator: Narrator = $Narrator
@onready var photos: PhotoBooth = $PhotoBooth
@onready var gadgets: Gadgets = $Gadgets
@onready var guide: Guide = $Guide
@onready var hud: Hud = $Hud
@onready var menu: PauseMenu = $PauseMenu
@onready var title: TitleMenu = $TitleMenu
@onready var closet: ClosetMenu = $ClosetMenu
@onready var findik_closet: FindikCloset = $FindikCloset
@onready var missions: MissionsMenu = $MissionsMenu
@onready var findik_menu: FindikMenu = $FindikMenu
@onready var who_menu: WhoMenu = $WhoMenu
@onready var credits: Credits = $Credits
@onready var opening: Opening = $Opening
@onready var ending: Ending = $Ending
@onready var sharpness: Sharpness = $Sharpness

var playing := false

## Fındık'ın kapısından çıkmasını bekleyen ve konuşmadan sonra onu eve yollayan sayaçlar.
var _greeting: Tween
var _farewell: Tween
## Ekranda duran "pati at" yazısı; boşsa kedinin önünde çağrılacak bir şey yoktur.
var _prompted := ""

## Sahne yeniden kurulunca menü yerine doğrudan açılış başlasın mı?
static var _begin_new := false
## Ev arkadaşı seçilince ne olacağı: açılış sahnesi, kayıttan devam ya da ana menü.
var _after_mate: Callable = show_title
## Dolap Fındık'la konuşurken açıldı; kapanınca konuşma sürer.
var _dressing_findik := false


func _ready() -> void:
	hud.watch(cat)
	nine.house = house
	nine.cat = cat
	nine.talk = hud.talk
	photos.cat = cat
	story.house = house
	story.cat = cat
	story.nine = nine
	narrator.story = story
	narrator.house = house
	narrator.cat = cat
	narrator.nine = nine
	narrator.hud = hud
	narrator.photos = photos
	narrator.gadgets = gadgets
	narrator.guide = guide
	narrator.begin()
	guide.house = house
	guide.cat = cat
	hud.guide = guide
	missions.story = story
	findik_menu.story = story
	gadgets.house = house
	gadgets.cat = cat
	gadgets.nine = nine
	gadgets.begin()
	opening.house = house
	opening.cat = cat
	opening.nine = nine
	opening.hud = hud
	opening.closet = closet
	ending.house = house
	ending.cat = cat
	ending.nine = nine
	ending.hud = hud
	ending.credits = credits
	credits.hud = hud
	house.housemate = nine
	house.lokma.watch(cat)
	house.show_mirrors_to(cat)
	house.play_with(cat)
	house.place_buttons(cat, narrator.found_button)
	house.doors[&"Salon"].open(true)
	if Save.finished:
		ending.furnish()
	else:
		house.hang_locks()
	cat.camera.cull_mask &= ~Cat.BODY_LAYER
	_dress_cat()
	_dress_mate()
	_connect_menus()
	if Browser.is_here():
		_watch_browser()
	_begin()


func _connect_menus() -> void:
	menu.reset_requested.connect(tidy)
	menu.closet_requested.connect(open_closet)
	menu.title_requested.connect(_restart)
	menu.missions_requested.connect(open_missions)
	menu.closed.connect(grab_mouse)
	hud.missions_requested.connect(open_missions)
	hud.findik_requested.connect(ask_findik)
	for room in house.mouse_doors:
		house.mouse_doors[room].poked.connect(_on_poked.bind(room))
	for screen: CanvasLayer in [missions, findik_menu]:
		screen.closed.connect(_back_to_game)
		screen.chosen.connect(story.choose)
		screen.way_requested.connect(show_way)
		screen.visibility_changed.connect(func() -> void: sharpness.blurred = screen.visible)
	findik_menu.list_requested.connect(open_missions)
	findik_menu.closet_requested.connect(_dress_findik)
	findik_menu.closed.connect(_leave_findik)
	closet.look_changed.connect(cat.wear)
	closet.findik_requested.connect(findik_closet.open)
	findik_closet.cat_requested.connect(closet.open)
	for screen: CanvasLayer in [closet, findik_closet]:
		screen.closed.connect(_leave_closet)
		screen.visibility_changed.connect(func() -> void: sharpness.blurred = screen.visible)
	title.continue_requested.connect(_continue)
	title.new_requested.connect(_new_game)
	title.closet_requested.connect(open_closet)
	title.credits_requested.connect(func() -> void:
		title.close()
		credits.finished.connect(title.open, CONNECT_ONE_SHOT)
		credits.roll())
	title.mate_requested.connect(func() -> void: _choose_mate(show_title))
	who_menu.chosen.connect(_on_mate_chosen)
	who_menu.closed.connect(show_title)
	who_menu.visibility_changed.connect(func() -> void: sharpness.blurred = who_menu.visible)
	opening.finished.connect(_start_story)
	story.mission_completed.connect(func(mission: Mission) -> void:
		if mission.id == &"final":
			story.resting = true
			ending.begin())
	ending.finished.connect(func() -> void: story.resting = false)
	cat.paws.struck.connect(_on_struck)
	cat.paws.swung.connect(_on_swung)
	cat.meowed.connect(func() -> void: Save.count(&"meows"))
	nine.caught.connect(func(_cat: Cat) -> void: Save.count(&"caught"))
	Mischief.happened.connect(_count_mischief)


func _watch_browser() -> void:
	var browser := Browser.new()
	browser.needs_mouse = func() -> bool: return playing and not get_tree().paused
	browser.on_gamepad = hud.is_on_gamepad
	browser.mouse_lost.connect(func() -> void:
		# Sekme her an kapatılabilir.
		Save.store()
		pause())
	add_child(browser)


func _count_mischief(deed: Mischief.Deed) -> void:
	if playing and deed.kind == &"broken":
		Save.count(&"broken")


## Sahne kurulunca: ana menü ya da yeni oyun.
func _begin() -> void:
	show_title()
	if _begin_new:
		_begin_new = false
		_open_new_game()


func show_title() -> void:
	playing = false
	hud.hide()
	cat.frozen = true
	cat.forced_pose = &"sleep"
	cat.place(_bed().origin + Vector3.UP * 0.10, Vector3(0.6, 0.0, -1.0))
	nine.appear(&"salon", "Knit")
	nine.ask(self, &"salon", "Knit")
	house.daylight.set_time(Story.CHAPTERS[Save.chapter].time)
	house.light_for(cat.global_position)
	title.open()
	Music.play(&"menu", 0.8)


## İlk sürümden kalan kayıtta ev arkadaşı hiç seçilmemiştir; önce o sorulur.
func _continue() -> void:
	if Save.mate_chosen:
		play()
	else:
		_choose_mate(play)


## Oyunu kaldığı yerden sürdürür.
func play() -> void:
	if playing:
		return
	title.close()
	cat.place(_bed().origin + Vector3.UP * 0.10, Vector3(0.35, 0.0, -1.0))
	_start_story()


func _start_story() -> void:
	wake_up()
	narrator.start()


## Menüden ya da sahneden çıkılır: kedi uyanır, kamera ve fare oyuncunun olur.
func wake_up() -> void:
	playing = true
	title.close()
	nine.release(self)
	cat.forced_pose = &""
	cat.frozen = false
	cat.camera.make_current()
	hud.show()
	grab_mouse()


func _bed() -> Transform3D:
	return house.home_of(BED)


## Yeni oyun: eski kayıt silinir, ev baştan kurulur.
func _new_game() -> void:
	if Save.has_game():
		Save.wipe()
		_begin_new = true
		_restart()
	else:
		_open_new_game()


func _open_new_game() -> void:
	_choose_mate(_begin_opening)


## Evde kiminle yaşanacağı ve ne giyeceği; yeni oyunda açılıştan önce, sonradan ana menüden.
func _choose_mate(next: Callable) -> void:
	_after_mate = next
	title.hide()
	who_menu.open()


func _on_mate_chosen() -> void:
	_dress_mate()
	_after_mate.call()


func _begin_opening() -> void:
	title.close()
	cat.forced_pose = &""
	cat.camera.make_current()
	opening.begin()


func _dress_mate() -> void:
	nine.become(Save.who, Save.outfit)


## Bütün sahneyi baştan kurar; ana menüye böyle dönülür.
func _restart() -> void:
	Save.store()
	Mischief.hush(2.0)
	Marks.clear()
	Debris.clear()
	get_tree().paused = false
	get_tree().reload_current_scene.call_deferred()


func _dress_cat() -> void:
	var look := CatLook.new()
	look.from_dict(Save.look)
	cat.wear(look)


func open_closet() -> void:
	cat.cancel_actions()
	title.hide()
	hud.hide()
	closet.open()


## Konuşurken "Beni giydir" denince.
func _dress_findik() -> void:
	hud.hide()
	_dressing_findik = true
	findik_closet.open()


## İki dolabın hangisinden çıkılırsa çıkılsın açıldığı yere dönülür: konuşmaya, oyuna ya da ana menüye.
func _leave_closet() -> void:
	if _dressing_findik:
		_dressing_findik = false
		ask_findik()
	elif playing:
		_back_to_game()
	else:
		title.open()


## Bütün görevlerin dizildiği ekran.
func open_missions() -> void:
	if not _can_open():
		return
	hud.hide()
	missions.open(hud.is_on_gamepad())


## Fındık'ı çağırır. room, kapısına pati atılan odadır; o zaman önce Fındık'ın çıkması beklenir. Köşedeki düğmeyle
## kedinin bulunduğu odadaki kapısından çıkar.
func ask_findik(room := &"") -> void:
	if not _can_open() or _greeting and _greeting.is_running():
		return
	if _farewell:
		_farewell.kill()
	house.greet_findik(room if room else house.room_at(cat.global_position))
	if room == &"":
		_talk_to_findik()
		return
	_greeting = create_tween().set_process_mode(Tween.TWEEN_PROCESS_PHYSICS)
	_greeting.tween_callback(_talk_to_findik).set_delay(GREET_SECONDS)


func _talk_to_findik() -> void:
	if not _can_open():
		return
	var first := not Save.met_findik
	Save.met_findik = true
	narrator.meet_findik()
	if first and story.tracked == null and story.running:
		# Tanışmada ilk görevi o verir.
		story.give(story.next_mission(), &"chosen")
	hud.hide()
	findik_menu.open(first, hud.is_on_gamepad())


## Konuşma bitince Fındık biraz daha bakar, sonra evine girer.
func _leave_findik() -> void:
	_farewell = create_tween().set_process_mode(Tween.TWEEN_PROCESS_PHYSICS)
	_farewell.tween_callback(house.greet_findik.bind(&"")).set_delay(FAREWELL_SECONDS)


func _can_open() -> bool:
	if not playing or get_tree().paused or ending.is_partying():
		return false
	cat.cancel_actions()
	return true


func _back_to_game() -> void:
	hud.show()
	grab_mouse()


## Görevi seçer ve yerini gösterir: aranan şeyin üstünde işaret, oraya giden pati izleri.
func show_way(id: StringName) -> void:
	story.choose(id)
	if story.tracked:
		guide.follow(story.tracked)
		house.point_findik(guide.target())


## Oyun penceresi odaktayken fareyi yakalar. Odak almayan pencerede (sınama görüntüleri) fareye dokunmaz.
func grab_mouse() -> void:
	if DisplayServer.get_name() == "headless" or not DisplayServer.window_get_flag(DisplayServer.WINDOW_FLAG_NO_FOCUS):
		Input.mouse_mode = Input.MOUSE_MODE_CAPTURED


## Mini oyunda savrulan pati, denk geldiği kapının ekranını açmaz.
func _is_paw_busy() -> bool:
	return story.tracked != null and story.tracked.has_paws()


func _on_poked(room: StringName) -> void:
	if not _is_paw_busy():
		ask_findik(room)


## "Pati at" yazısı görünürken atılan pati, kapıya yetişmese de sayılır. Önünde eşya, Nine ya da düğme varsa pati onadır.
func _on_swung() -> void:
	if not playing or _is_paw_busy() or cat.reach.is_useful():
		return
	if _prompted == "CLOSET_PROMPT":
		_open_closet_door()
	elif _prompted == "FINDIK_PROMPT":
		ask_findik(house.room_at(cat.global_position))


func _on_struck(body: CollisionObject3D, _at: Vector3, _normal: Vector3) -> void:
	if playing and not _is_paw_busy() and body == house.fixture(&"salon", "KediDolabi"):
		_open_closet_door()


## Kedi dolabının kapağı gıcırdayarak açılır; ev ayaktayken açılmaz.
func _open_closet_door() -> void:
	if closet.visible or nine.is_upset():
		return
	Sfx.play(&"gicirda", house.fixture(&"salon", "KediDolabi").global_position + Vector3.UP * 0.3, -4.0, 1.3)
	open_closet()


func _physics_process(delta: float) -> void:
	var frame := Engine.get_physics_frames()
	if frame % 20 == 0:
		var eye := title.camera.global_position if title.visible else cat.eye_position()
		house.light_for(eye if house.room_at(eye) else cat.eye_position())
		_prompt()
	if frame % 240 == 0:
		house.rescue()
	if frame % 1200 == 600 and playing:
		house.tidy_unseen(cat)
	if playing:
		Save.count(&"seconds", delta)


## Dolaba ya da Fındık'ın kapısına yaklaşınca, duvara tutununca ne yapılacağı yazar.
func _prompt() -> void:
	_prompted = ""
	if not playing:
		return
	if _is_paw_busy():
		pass
	elif cat.climb.on:
		_prompted = hud.climb_lesson()
	elif _is_facing(house.fixture(&"salon", "KediDolabi").global_position + Vector3.UP * 0.3, CLOSET_NEAR):
		_prompted = "CLOSET_PROMPT"
	elif not _is_seeing_off(house.room_at(cat.global_position)) and _is_facing(house.findik_at(house.room_at(cat.global_position)), FINDIK_NEAR):
		_prompted = "FINDIK_PROMPT"
	hud.prompt(_prompted)


## Konuşma yeni bitti, Fındık kapısının önünde el sallıyor; "pati at" yazısı yüzünü örtmesin.
func _is_seeing_off(room: StringName) -> bool:
	return _farewell != null and _farewell.is_running() and house.mouse_doors.has(room) and house.mouse_doors[room].state == MouseDoor.State.OUT


## Kedi bu noktaya yakın mı ve ona mı bakıyor?
func _is_facing(point: Vector3, reach: float) -> bool:
	if not point.is_finite():
		return false
	var away := point - cat.eye_position()
	return away.length() < reach and away.normalized().dot(cat.look_direction()) > 0.75


func _unhandled_input(event: InputEvent) -> void:
	if not playing:
		return
	if event.is_action_pressed("pause"):
		pause()
	elif event.is_action_pressed("reset_room"):
		tidy()
	elif event.is_action_pressed("task_list"):
		look_at_watch()
	elif event.is_action_pressed("missions"):
		open_missions()
	elif event.is_action_pressed("findik"):
		ask_findik()


func _notification(what: int) -> void:
	# Başka bir uygulamaya geçilince oyun kendini durdurur.
	if what == NOTIFICATION_APPLICATION_FOCUS_OUT and playing and Input.mouse_mode == Input.MOUSE_MODE_CAPTURED:
		pause()
	elif what == NOTIFICATION_WM_CLOSE_REQUEST:
		PauseMenu.quit()


func pause() -> void:
	cat.cancel_actions()
	menu.open()
	hud.done(&"HINT_MENU")


## Saati göz önüne kaldırır; oyuncu zaten saatine bakıyorsa görevler ekranını açar.
func look_at_watch() -> void:
	hud.done(&"HINT_WATCH")
	if cat.paws.is_watch_asked():
		open_missions()
		return
	cat.paws.show_watch(3.5, true)
	Sfx.play(&"menu_gez", cat.eye_position(), -14.0)


## Dağılan eşyaları toplar. Görevlerin eşyasına dokunmaz.
func tidy() -> void:
	house.reset()
	hud.done(&"HINT_MENU")
