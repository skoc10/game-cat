extends Node3D
## Oyunun giriş sahnesi: ana menü, açılış, oyun ve final arasındaki geçişler burada yapılır; evi, kediyi,
## Nine'yi, hikâyeyi ve ekrandaki yazıları birbirine bağlar.

## Kaldığı yerden sürdürürken kedinin uyandığı minder.
const BED := "salon/KediMinderi"
## Dolabın önünde ipucunun göründüğü uzaklık (metre).
const CLOSET_NEAR := 1.0

@onready var house: House = $House
@onready var cat: Cat = $Cat
@onready var nine: Nine = $Nine
@onready var story: Story = $Story
@onready var narrator: Narrator = $Narrator
@onready var photos: PhotoBooth = $PhotoBooth
@onready var gadgets: Gadgets = $Gadgets
@onready var hud: Hud = $Hud
@onready var menu: PauseMenu = $PauseMenu
@onready var title: TitleMenu = $TitleMenu
@onready var closet: ClosetMenu = $ClosetMenu
@onready var who_menu: WhoMenu = $WhoMenu
@onready var credits: Credits = $Credits
@onready var opening: Opening = $Opening
@onready var ending: Ending = $Ending
@onready var sharpness: Sharpness = $Sharpness

var playing := false

## Sahne yeniden kurulunca menü yerine doğrudan açılış başlasın mı?
static var _begin_new := false
## Ev arkadaşı seçilince ne olacağı: açılış sahnesi, kayıttan devam ya da ana menü.
var _after_mate: Callable = show_title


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
	narrator.begin()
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
	menu.game_requested.connect(func(id: StringName) -> void: story.give(id))
	menu.closed.connect(grab_mouse)
	closet.look_changed.connect(cat.wear)
	closet.visibility_changed.connect(func() -> void: sharpness.blurred = closet.visible)
	closet.closed.connect(func() -> void:
		if playing:
			hud.show()
			grab_mouse()
		else:
			title.open())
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
	cat.meowed.connect(func() -> void: Save.count(&"meows"))
	nine.caught.connect(func(_cat: Cat) -> void: Save.count(&"caught"))
	Mischief.happened.connect(_count_mischief)


func _watch_browser() -> void:
	var browser := Browser.new()
	browser.needs_mouse = func() -> bool: return playing and not get_tree().paused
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


## Oyun penceresi odaktayken fareyi yakalar. Odak almayan pencerede (sınama görüntüleri) fareye dokunmaz.
func grab_mouse() -> void:
	if DisplayServer.get_name() == "headless" or not DisplayServer.window_get_flag(DisplayServer.WINDOW_FLAG_NO_FOCUS):
		Input.mouse_mode = Input.MOUSE_MODE_CAPTURED


## Kedi dolabına pati atınca kapağı açılır.
func _on_struck(body: CollisionObject3D, _at: Vector3, _normal: Vector3) -> void:
	if playing and body == house.fixture(&"salon", "KediDolabi") and not nine.is_upset():
		Sfx.play(&"gicirda", body.global_position + Vector3.UP * 0.3, -4.0, 1.3)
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


## Dolaba yaklaşınca nasıl açılacağı yazar.
func _prompt() -> void:
	if not playing:
		return
	var wardrobe := house.fixture(&"salon", "KediDolabi")
	var away := wardrobe.global_position + Vector3.UP * 0.3 - cat.eye_position()
	hud.prompt("CLOSET_PROMPT" if away.length() < CLOSET_NEAR and away.normalized().dot(cat.look_direction()) > 0.75 else "")


func _unhandled_input(event: InputEvent) -> void:
	if not playing:
		return
	if event.is_action_pressed("pause"):
		pause()
	elif event.is_action_pressed("reset_room"):
		tidy()
	elif event.is_action_pressed("task_list"):
		look_at_watch()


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


## Saati göz önüne kaldırır; zaten kalkıksa sıradaki görevi gösterir.
func look_at_watch() -> void:
	hud.done(&"HINT_WATCH")
	if cat.paws.is_watch_up():
		story.track_next()
	cat.paws.show_watch(3.5)
	Sfx.play(&"menu_gez", cat.eye_position(), -14.0)


## Dağılan eşyaları toplar. Görevlerin eşyasına dokunmaz.
func tidy() -> void:
	house.reset()
	hud.done(&"HINT_MENU")
