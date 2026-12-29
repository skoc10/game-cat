class_name Nine
extends CharacterBody3D
## Evdeki insan: Pamuk Nine (tatlı, dalgın, unutkan) ya da oyuncu onu seçtiyse Mina (neşeli, dağınık).
##
## Sakinken evin duraklarını (Spot) dolaşır. Ses duyarsa biraz geç fark edip bakmaya gelir. Kediyi üst üste iş
## üstünde görürse süpürgeyi kapar ve kovalar; gözden kaybederse ne yaptığını unutur. Yakalarsa taşıma kutusuna koyar.
## Görünüşü ve hareketleri NineBody'dedir, burada yalnızca ne yapacağına karar verilir. İki kişi de aynı davranır;
## bedeni, sesi (NineLook.voice) ve sözleri (NineLook.speak_as) ayrıdır.

signal state_changed(state: StringName)
## Bir durağa vardı ve oradaki işe başladı.
signal settled(spot: Spot)
signal startled
signal woke
signal caught(cat: Cat)

const CALM := &"calm"
const CURIOUS := &"curious"
const ANGRY := &"angry"
const FORGOT := &"forgot"
const CARRYING := &"carrying"
const BUSY := &"busy"

const WALK := 0.85
const HURRY := 1.35
const CHASE := 2.35
const TURN_SPEED := 7.0
## Görüş: uzaklık (metre) ve bakış yönünden sapma (derece).
const SIGHT := 7.0
const SIGHT_BLURRY := 2.6
const SIGHT_ANGLE := 64.0
const EYE := 1.36
## Bundan yüksekteki kediye eli yetişmez, süpürgeyle dürter (metre).
const REACH_HEIGHT := 1.05
const GRAB_DISTANCE := 0.62
## Kediyi bu kadar süre göremezse unutur; bu kadar kovaladıktan sonra da yorulur (saniye).
const LOSE_SECONDS := 5.0
const CHASE_SECONDS := 24.0
## Gönlü alınınca bu kadar süre yaramazlığı görmezden gelir (saniye).
const SOFT_SECONDS := 60.0
## Bölüm ilerledikçe daha çabuk fark eder ve kızar.
const NOTICE_AFTER: Array[float] = [2.4, 2.0, 1.6, 1.3, 1.3]
const TEMPER: Array[float] = [0.75, 0.95, 1.10, 1.25, 1.0]
const ANGER := {&"broken": 0.36, &"scratched": 0.16, &"tilted": 0.15, &"bitten": 0.30, &"spilled": 0.34, &"stolen": 0.30, &"bumped": 0.10, &"feathers": 0.34}

## Kızınca süpürge yerine yanlışlıkla tahta kaşığı kapma olasılığı.
static var spoon_chance := 0.25
## Banyo açıksa yakaladığı kediyi taşıma kutusu yerine çamaşır sepetine koyma olasılığı.
static var hamper_chance := 0.5

var house: House
var cat: Cat
var talk: Talk
var chapter := 0

var state: StringName = CALM
## 0 sakin, 1 kovalamaya başlar.
var anger := 0.0
var glasses := true:
	set(value):
		glasses = value
		if body:
			body.wear_glasses(value)

## Kovalamasın diye testler ve bazı sahneler kapatır.
var can_get_angry := true

var body: NineBody

## [isteyen, durak] çiftleri; sonuncusu geçerlidir.
var _requests: Array[Array] = []
var _spot: Spot
var _at_spot := false
var _stay := 0.0
var _asked := false
var _seated := false
## Yakaladığı kediyi götürdüğü yer: Carrier ya da Hamper.
var _jail: Node3D
var _path := PackedVector3Array()
var _path_age := 0.0
var _goal := Vector3.ZERO
var _goal_waits := false
var _speed := WALK
var _stuck := 0.0
var _facing := Vector3.FORWARD
var _soft := 0.0
var _notice := -1.0
var _noise_at := Vector3.ZERO
var _look := 0.0
var _warned := false
var _unseen := 0.0
var _chase := 0.0
var _confused := 0.0
var _swing := 0.0
var _pokes := 0
var _wake := 0.0
var _awake := 0.0
var _pause := 0.0
var _last_words := -100.0
var _busy_until := 0.0
## Yakalanan kedi durduğu yerden Nine'nin ellerine yumuşakça geçer.
var _held_from := Vector3.ZERO
var _held_share := 1.0
## Sandalyeye yerleşme hareketi; yarıda kalkarsa kesilir.
var _sitting: Tween
## Şu an çıkardığı uzun ses: horlama ya da ezgi.
var _murmuring := &""
## Yer değiştirince eşyaları iten gövde bu kadar adım çekilir.
var _pusher_rest := 0

@onready var _shape: CollisionShape3D = $Shape
@onready var _pusher: CollisionShape3D = $Pusher/Shape
@onready var _lap: StaticBody3D = $Lap
@onready var _sign: Sprite3D = $Sign
@onready var _murmur: AudioStreamPlayer3D = $Murmur
@onready var _broom: Node3D = $Broom
@onready var _spoon: Node3D = $Spoon
@onready var _handset: Node3D = $Handset


func _ready() -> void:
	body = (load("res://game/nine/nine_body.tscn") as PackedScene).instantiate()
	# Kimin yaşadığı baştan verilir; öbürünün modeli boşuna yüklenmesin.
	body.who = Save.who
	body.outfit = Save.outfit
	add_child(body)
	body.finished.connect(func(_action: StringName) -> void: _busy_until = 0.0)
	body.stepped.connect(func() -> void: Sfx.play(voice(&"nine_adim"), global_position, -14.0 if _speed < CHASE else -6.0))
	Mischief.happened.connect(_on_mischief)
	_lap.process_mode = Node.PROCESS_MODE_DISABLED
	_set_lap(false)
	_sign.hide()
	_broom.hide()
	_spoon.hide()
	_handset.hide()
	_facing = -global_basis.z


## Evde kimin yaşadığı ve ne giydiği; oyun sürerken de değişebilir.
func become(person: StringName, outfit: int) -> void:
	body.who = person
	body.outfit = outfit
	NineLook.speak_as(person)


## Nine'nin sesinin (nine_gul) evdeki kişiye göre karşılığı.
func voice(sound: StringName) -> StringName:
	return NineLook.voice(body.who, sound)


# --- Görevlerin ve evin istekleri ---

## Bir görev onu bir durakta tutuyor mu?
func is_busy() -> bool:
	return _asked


## Verilen durağa gidip oradaki işi yapmasını ister; release() deyince kendi işine döner.
## Birden çok görev isterse sonuncusu, oyuncu bir görevi öne alırsa onunki geçerli olur.
func ask(who: Object, room: StringName, spot_name: String, hurry := false) -> void:
	release(who)
	_requests.append([who, house.spot(room, spot_name)])
	_obey()
	if hurry:
		_speed = HURRY


func release(who: Object) -> void:
	var before := _requests.size()
	_requests = _requests.filter(func(one: Array) -> bool: return is_instance_valid(one[0]) and one[0] != who)
	if _requests.size() < before:
		_obey()


## Oyuncunun izlediği görevin isteği öne geçer.
func prefer(who: Object) -> void:
	for one: Array in _requests:
		if one[0] == who:
			_requests.erase(one)
			_requests.append(one)
			_obey()
			return


## Yürümeden verilen durakta belirir (açılış, final, kayıttan devam).
func appear(room_name: StringName, spot_name: String) -> void:
	_stand_up()
	_spot = house.spot(room_name, spot_name)
	_path.clear()
	_goal_waits = false
	_rest_pusher()
	global_position = _spot.global_position
	velocity = Vector3.ZERO
	_facing = _flat(_spot.facing())
	rotation.y = atan2(-_facing.x, -_facing.z)
	reset_physics_interpolation()
	_set_state(CALM)
	_arrive()


func _obey() -> void:
	_asked = not _requests.is_empty()
	if not _asked:
		_stay = minf(_stay, 4.0)
	elif state in [CALM, CURIOUS]:
		_go_to_spot(_requests[-1][1])


## Durağına vardı ve işini yapıyor mu?
func is_settled() -> bool:
	return state == CALM and _at_spot


## Şu an yaptığı iş (duraktaysa); yoldaysa boş.
func activity() -> StringName:
	return _spot.action if is_settled() else &""


func is_asleep() -> bool:
	return is_settled() and _awake <= 0.0 and _spot.action in [&"sleep", &"doze"]


func is_upset() -> bool:
	return state == ANGRY or state == CARRYING


func is_soft() -> bool:
	return _soft > 0.0


func room() -> StringName:
	return house.room_at(global_position)


## Kedi kucağında mı?
func has_in_lap(who: Cat) -> bool:
	if not _seated or not who.is_on_floor():
		return false
	var away := who.global_position - _lap.global_position
	return Vector2(away.x, away.z).length() < 0.30 and absf(away.y) < 0.14


## Gönlü alındı: sevinir, siniri geçer, bir süre yaramazlığı görmezden gelir.
func please(words := "N_SOFT1") -> void:
	anger = 0.0
	_warned = false
	_soft = SOFT_SECONDS
	if state != CALM and state != CARRYING:
		_calm_down()
	body.mood = &"happy"
	Effects.hearts(get_parent(), _head() + Vector3.UP * 0.18)
	Sfx.play(voice(&"nine_gul"), _head(), -3.0)
	say(words)


## Kucağındaki kediyi okşar.
func pet() -> void:
	body.mood = &"happy"
	_once(&"pet")
	Effects.hearts(get_parent(), _lap.global_position + Vector3.UP * 0.30, 3)


## Ödü kopar; kızmaz, bir an donakalır.
func startle(words := "N_BOO2") -> void:
	if state == CARRYING:
		return
	if state == ANGRY:
		_calm_down()
	_notice = -1.0
	body.mood = &"surprised"
	_once(&"startled")
	Sfx.play(voice(&"nine_sasir"), _head(), 0.0)
	say(words)
	_pause = 2.2
	startled.emit()
	Mischief.report(&"startled", self, _head(), 0.0, true)


## Burnuna biber kaçtı: kocaman hapşırır. Kedinin yaptığını anlamaz.
func sneeze(words := "N_ACHOO1") -> void:
	_notice = -1.0
	_pause = 2.6
	body.mood = &"surprised"
	_once(&"startled")
	Sfx.play(voice(&"nine_hapsu"), _head(), 2.0, NineLook.pitch(body.who, &"nine_hapsu"))
	say(words)


func say(words: String) -> void:
	if talk == null:
		return
	_last_words = Mischief.now
	talk.say(&"NAME_NINE", tr(words).format({name = Save.cat_name if Save.cat_name else tr("CAT_NO_NAME")}), self)
	body.talk(1.6)


## Uyuyorsa gürültüyle dolan sayaç; 1'de uyanır.
func disturb(amount: float) -> void:
	if not is_asleep():
		return
	_wake += amount
	if _wake >= 1.0:
		_wake = 0.0
		_awake = 7.0
		body.mood = &"confused"
		body.play(&"look_around" if _spot.action == &"doze" else &"idle")
		say("N_WAKE")
		woke.emit()


## Uykusunun ne kadar bölündüğü (0-1).
func wakefulness() -> float:
	return _wake if _awake <= 0.0 else 1.0


## Kedi bacağına pati attı: gıdıklanır, kediyi sever.
func take_swat(_at: Vector3, _direction: Vector3) -> void:
	if state == CALM and _pause <= 0.0 and _soft <= 0.0 and not _seated:
		_pause = 1.4
		_once(&"poke")
		say("N_WARN1")
		_facing = _flat(cat.global_position - global_position)
		anger += 0.05


## Verilen noktayı görüyor mu? Gözlüksüzken yakını bile zor seçer.
func sees(point: Vector3) -> bool:
	if is_asleep() or state == FORGOT:
		return false
	var eye := _head()
	var away := point - eye
	if away.length() > (SIGHT if glasses else SIGHT_BLURRY):
		return false
	if rad_to_deg(_flat(away).angle_to(_facing)) > SIGHT_ANGLE and away.length() > 0.8:
		return false
	var query := PhysicsRayQueryParameters3D.create(eye, point, Layers.HOUSE | Layers.FURNITURE, [_lap.get_rid()])
	return get_world_3d().direct_space_state.intersect_ray(query).is_empty()


## Önünde miyavlayan ya da zıplayan kediyi, arkası dönük değilse, gözlüksüz de fark eder.
func can_notice(point: Vector3) -> bool:
	var away := point - _head()
	return _flat(away).dot(_facing) > -0.25 or Vector2(away.x, away.z).length() < 0.9


## Kediyi suçüstü yakalayıp azarlar.
func scold(words: String) -> void:
	if is_upset():
		return
	say(words)
	_warned = true
	anger = minf(anger + 0.25, 0.9)
	_show_sign(&"unlem", 1.6)
	if not _seated:
		_pause = 1.4
		_facing = _flat(cat.global_position - global_position)
		_once(&"poke")


func sees_cat() -> bool:
	return not cat.is_hidden() and (sees(cat.eye_position()) or sees(cat.global_position + Vector3.UP * 0.1))


# --- Duyular ---

func _on_mischief(deed: Mischief.Deed) -> void:
	if house == null or deed.what == self or state == CARRYING:
		return
	var distance := _head().distance_to(deed.at)
	var loudness := deed.noise / (1.0 + distance * 0.22) * (1.0 if house.room_at(deed.at) == room() else 0.6)
	disturb(loudness * 1.1)
	if is_asleep() or state == ANGRY or state == FORGOT:
		return
	if deed.by_cat and ANGER.has(deed.kind) and deed.noise >= 0.12 and (sees_cat() or sees(deed.at) and distance < 2.5):
		_blame(ANGER[deed.kind])
	elif loudness > 0.16 and _soft <= 0.0 and _notice < 0.0 and state == CALM and _pause <= 0.0 and not _asked:
		_notice = NOTICE_AFTER[chapter]
		_noise_at = deed.at


## Kediyi iş üstünde gördü. Kızmadan önce mutlaka bir kez uyarır.
func _blame(amount: float) -> void:
	if _soft > 0.0:
		return
	anger += amount * TEMPER[chapter]
	if anger >= 1.0 and _warned and can_get_angry:
		_start_chase()
		return
	anger = minf(anger, 0.99 if not _warned else 1.0)
	_facing = _flat(cat.global_position - global_position) if not _seated else _facing
	if anger > 0.45 and not _warned:
		_warned = true
		_show_sign(&"unlem", 2.0)
		body.mood = &"angry"
		Sfx.play(voice(&"nine_kizgin"), _head(), -5.0)
		say(["N_WARN1", "N_WARN2"].pick_random())
		if not _seated:
			_pause = 1.6
			_once(&"poke")
	elif _can_mutter():
		_show_sign(&"soru", 1.4)
		Sfx.play(voice(&"nine_hmm"), _head(), -6.0)


func _can_mutter() -> bool:
	return Mischief.now - _last_words > 9.0


# --- Karar ---

func _physics_process(delta: float) -> void:
	if house == null or cat == null or not house.is_ready_to_walk():
		return
	if _goal_waits:
		_walk_to(_goal)
	if _pusher_rest > 0:
		_pusher_rest -= 1
		_pusher.disabled = _pusher_rest > 0 or _seated
	_murmur_along()
	_soft = maxf(0.0, _soft - delta)
	_pause = maxf(0.0, _pause - delta)
	_wake = maxf(0.0, _wake - delta * 0.10)
	if state != ANGRY:
		anger = maxf(0.0, anger - delta * 0.018)
		if anger < 0.2:
			_warned = false
	body.look_target = cat.eye_position() if state in [ANGRY, CALM] and not is_asleep() and not cat.is_hidden() and _head().distance_to(cat.eye_position()) < 2.6 and sees_cat() else null
	match state:
		CALM: _calm(delta)
		CURIOUS: _curious(delta)
		ANGRY: _angry(delta)
		FORGOT: _forgot(delta)
		CARRYING: _carrying(delta)
	_turn_body(delta)


func _set_state(now: StringName) -> void:
	state = now
	state_changed.emit(now)


func _calm(delta: float) -> void:
	if _awake > 0.0:
		_awake -= delta
		if sees_cat() and _head().distance_to(cat.eye_position()) < 2.2 and anger < 0.5 and _soft <= 0.0:
			_blame(0.5)
		if _awake <= 0.0:
			_perform()
		return
	if _notice >= 0.0:
		_notice -= delta
		if _notice < 0.0:
			_go_look()
			return
	if _pause > 0.0:
		_halt(delta)
		return
	if _spot == null:
		_choose_spot()
	if not _at_spot:
		if _walk(delta):
			_arrive()
		return
	_stay -= delta
	if _stay <= 0.0 and not _asked and not has_in_lap(cat):
		_choose_spot()


func _curious(delta: float) -> void:
	if _look > 0.0:
		_halt(delta)
		_look -= delta
		if _look <= 0.0:
			_hide_sign()
			body.mood = &"calm"
			_set_state(CALM)
			_go_to_spot(_requests[-1][1] if _asked else _pick_spot())
		return
	if _walk(delta) or global_position.distance_to(_goal) < 1.0:
		_look = 3.4
		body.play(&"look_around")
		if _can_mutter():
			say(["N_LOOK1", "N_LOOK2", "N_LOOK3"].pick_random())


func _go_look() -> void:
	_stand_up()
	_set_state(CURIOUS)
	_show_sign(&"soru", 3.0)
	body.mood = &"curious"
	_at_spot = false
	_look = 0.0
	_speed = WALK * 1.15
	if _can_mutter():
		say(["N_CURIOUS1", "N_CURIOUS2", "N_CURIOUS3"].pick_random())
	Sfx.play(voice(&"nine_hmm"), _head(), -5.0)
	_walk_to(_noise_at if _is_open(house.room_at(_noise_at)) else global_position)


## Durak seçer: çoğunlukla bölümün odasında, arada holde ve açık öteki odalarda.
func _choose_spot() -> void:
	_go_to_spot(_pick_spot())


func _pick_spot() -> Spot:
	var here: StringName = Story.CHAPTERS[chapter].room
	var choices: Array[Spot] = []
	for name: StringName in House.NAMES:
		if not _is_open(name) or name == &"gizli":
			continue
		for spot: Spot in house.rooms[name].get_node("Spots").get_children():
			if spot != _spot and spot.action not in [&"sleep"]:
				for i in (4 if name == here else 1):
					choices.append(spot)
	return choices.pick_random()


func _is_open(name: StringName) -> bool:
	return name != &"" and house.is_open(name)


func _go_to_spot(spot: Spot) -> void:
	if spot == _spot and _at_spot:
		return
	_stand_up()
	_spot = spot
	_at_spot = false
	_speed = WALK
	if state != CALM and state != CARRYING:
		_calm_down()
	if state == CALM:
		_hold_broom(spot.action == &"sweep")
	_walk_to(spot.global_position)


func _arrive() -> void:
	_at_spot = true
	_stay = randf_range(16.0, 34.0)
	_facing = _flat(_spot.facing())
	velocity = Vector3.ZERO
	if _spot.seat_height > 0.0 or _spot.action == &"sleep":
		_sit_down()
	_perform()
	settled.emit(_spot)


func _perform() -> void:
	_hold_broom(_spot.action == &"sweep")
	body.speed = 0.0
	body.mood = &"asleep" if _spot.action == &"sleep" else (&"sleepy" if _spot.action == &"doze" else &"calm")
	body.play(_spot.action)


# --- Oturma ---

func _sit_down() -> void:
	_seated = true
	_shape.disabled = true
	_pusher.disabled = true
	body.seat_height = _spot.seat_height
	_sitting = create_tween().set_process_mode(Tween.TWEEN_PROCESS_PHYSICS).set_trans(Tween.TRANS_SINE)
	_sitting.tween_property(self, "global_position", _spot.global_position, 0.7)
	if _spot.seat_height > 0.0:
		_sitting.tween_callback(_set_lap.bind(true))


func _stand_up() -> void:
	if not _seated:
		return
	_sitting.kill()
	_seated = false
	_set_lap(false)
	body.seat_height = 0.0
	body.play(&"idle")
	global_position = house.closest_floor(_spot.global_position + _spot.facing() * 0.35)
	_shape.disabled = false
	_rest_pusher()
	reset_physics_interpolation()


## Bir anda başka yere geçerken değdiği eşyayı fırlatmasın.
func _rest_pusher() -> void:
	_pusher.disabled = true
	_pusher_rest = 2


func _set_lap(on: bool) -> void:
	_lap.collision_layer = Layers.HOUSE if on else 0
	_lap.position = Vector3(0.0, (_spot.seat_height if _spot else 0.45) + 0.115, -0.25)


# --- Kovalamaca ---

func _start_chase() -> void:
	_stand_up()
	_set_state(ANGRY)
	_notice = -1.0
	_at_spot = false
	_unseen = 0.0
	_chase = 0.0
	_pokes = 0
	_swing = 1.1
	_speed = CHASE
	_pause = 0.9
	_show_sign(&"unlem", 2.5)
	body.mood = &"angry"
	var mistaken := randf() < spoon_chance
	_hold_broom(true, mistaken)
	Sfx.play(voice(&"nine_kizgin"), _head())
	say("N_SPOON_CHASE" if mistaken else ["N_ANGRY1", "N_ANGRY2", "N_ANGRY3"].pick_random())
	_once(&"stomp")


func _angry(delta: float) -> void:
	_chase += delta
	_swing -= delta
	var visible := sees_cat()
	_unseen = 0.0 if visible else _unseen + delta
	if _unseen > LOSE_SECONDS or _chase > CHASE_SECONDS:
		_forget()
		return
	if _pause > 0.0:
		_pause -= delta
		_halt(delta)
		return
	var away := cat.global_position - global_position
	var flat := Vector2(away.x, away.z).length()
	if visible or _unseen < 1.2:
		_path_age -= delta
		if _path_age <= 0.0 or _path.is_empty():
			_path_age = 0.30
			_walk_to(cat.global_position)
	if away.y > REACH_HEIGHT and flat < 1.5:
		_poke_up(delta)
		return
	if flat < GRAB_DISTANCE and visible and _swing <= 0.0:
		_grab()
		return
	if _walk(delta) and flat > GRAB_DISTANCE:
		_path.clear()


## Dolabın tepesindeki kediyi süpürgeyle dürter; üçüncüde kedi yerinden olur.
func _poke_up(delta: float) -> void:
	_halt(delta)
	_facing = _flat(cat.global_position - global_position)
	if _swing > 0.0:
		return
	_swing = 1.5
	_pokes += 1
	# Kaşıkla yukarıya yetişemez; süpürgesini alır.
	_hold_broom(true)
	_once(&"poke")
	Sfx.play(&"pati_savur", _head(), 0.0, 0.7)
	if _pokes >= 3:
		_pokes = 0
		var push := _flat(global_position - cat.global_position)
		cat.velocity += push * 2.6 + Vector3.UP * 1.2


func _grab() -> void:
	_facing = _flat(cat.global_position - global_position)
	_set_state(CARRYING)
	_hold_broom(false)
	_hide_sign()
	body.mood = &"happy"
	_held_from = cat.eye_position()
	_held_share = 0.0
	body.reach_height = clampf(cat.global_position.y, 0.0, 0.95)
	_once(&"grab")
	Sfx.play(voice(&"nine_gul"), _head(), -4.0)
	_jail = house.hamper if house.is_open(&"banyo") and randf() < hamper_chance else house.carrier
	say(["N_CAUGHT1", "N_CAUGHT3" if _jail == house.hamper else "N_CAUGHT2"].pick_random())
	cat.be_held(self)
	caught.emit(cat)
	_pause = 1.2
	_speed = HURRY
	_walk_to(_jail.front())


func _carrying(delta: float) -> void:
	if _pause > 0.0:
		_pause -= delta
		_halt(delta)
		return
	body.play(&"carry") if body.speed < 0.1 else null
	if _walk(delta) or global_position.distance_to(_jail.front()) < 0.35:
		_facing = _flat(_jail.global_position - global_position)
		_jail.lock_in(cat)
		_calm_down()
		_soft = 14.0
		_pause = 1.0


## Taşırken kedinin durduğu yer.
func hold_point() -> Vector3:
	var at := body.socket(&"chest").global_position
	_held_share = minf(1.0, _held_share + get_physics_process_delta_time() / 0.40)
	return _held_from.lerp(at, smoothstep(0.0, 1.0, _held_share))


func _forget() -> void:
	_set_state(FORGOT)
	_confused = 4.2
	anger = 0.0
	_warned = false
	_hide_sign()
	_show_sign(&"soru", 3.0)
	body.mood = &"confused"
	body.play(&"idle")
	_once(&"scratch_head")
	Sfx.play(voice(&"nine_hmm"), _head(), -2.0)
	say(["N_FORGOT1", "N_FORGOT2", "N_FORGOT3"].pick_random())


func _forgot(delta: float) -> void:
	_halt(delta)
	_confused -= delta
	if _confused <= 0.0:
		_calm_down()


func _calm_down() -> void:
	anger = 0.0
	_warned = false
	_hold_broom(false)
	_hide_sign()
	body.mood = &"calm"
	_at_spot = false
	_speed = WALK
	_path.clear()
	_set_state(CALM)
	if _asked:
		_spot = _requests[-1][1]
	if _spot:
		_walk_to(_spot.global_position)


func _hold_broom(on: bool, spoon := false) -> void:
	_broom.visible = on and not spoon
	_spoon.visible = on and spoon
	if on:
		_put_in_hand(_broom, Transform3D(Basis.IDENTITY, Vector3(0, NineBody.BROOM_GRIP, 0)))
		_put_in_hand(_spoon, Transform3D(Basis(Vector3.RIGHT, -PI / 2.0), Vector3.ZERO))


## Telefonun ahizesini kulağına götürür ya da bırakır.
func hold_handset(on: bool, color := Color.WHITE) -> void:
	_handset.visible = on
	if on:
		Tint.apply(_handset, color)
		_put_in_hand(_handset, Transform3D(Basis(Vector3.BACK, PI / 2.0), Vector3(0.035, 0.0, 0.0)))


func _put_in_hand(tool: Node3D, place: Transform3D) -> void:
	var hand := body.socket(&"right_hand")
	if tool.get_parent() != hand:
		tool.reparent(hand, false)
		tool.transform = place


# --- Yürüme ---

func _walk_to(to: Vector3) -> void:
	if not house.is_ready_to_walk():
		# Ev daha yeni kuruldu; yol haritası çıkınca yola koyulur.
		_goal = to
		_goal_waits = true
		return
	_goal_waits = false
	_goal = house.closest_floor(to)
	_path = house.path_between(global_position, _goal)
	_stuck = 0.0


## Yolda ilerler; vardıysa true.
func _walk(delta: float) -> bool:
	if _busy_until > 0.0:
		_busy_until -= delta
		_halt(delta)
		return false
	while _path and Vector2(_path[0].x - global_position.x, _path[0].z - global_position.z).length() < 0.10:
		_path.remove_at(0)
	if _path.is_empty():
		_halt(delta)
		return true
	var way := _flat(_path[0] - global_position)
	_facing = _facing.slerp(way, 1.0 - exp(-9.0 * delta)).normalized() if _facing.dot(way) > -0.98 else way
	# Köşelerde yavaşlar.
	var pace := _speed * clampf(_facing.dot(way), 0.25, 1.0)
	velocity = velocity.move_toward(way * pace, 6.0 * delta)
	velocity.y = 0.0
	var before := global_position
	move_and_slide()
	global_position.y = 0.0
	var gone := Vector2(global_position.x - before.x, global_position.z - before.z).length()
	_stuck = _stuck + delta if gone < pace * delta * 0.2 else 0.0
	if _stuck > 1.0:
		# Bir şeye takıldı: en yakın yürünebilir yere geçip yeniden yol arar.
		global_position = house.closest_floor(global_position + Vector3(randf_range(-0.3, 0.3), 0, randf_range(-0.3, 0.3)))
		reset_physics_interpolation()
		_walk_to(_goal)
	body.play(&"chase" if state == ANGRY else (&"carry" if state == CARRYING else (&"run" if _speed > 1.8 else &"walk")))
	body.speed = Vector2(velocity.x, velocity.z).length()
	return false


func _halt(delta: float) -> void:
	velocity = velocity.move_toward(Vector3.ZERO, 8.0 * delta)
	body.speed = Vector2(velocity.x, velocity.z).length()
	if body.speed < 0.05 and body.action in [&"walk", &"run", &"chase"]:
		body.play(&"idle")


func _turn_body(delta: float) -> void:
	var wanted := atan2(-_facing.x, -_facing.z)
	rotation.y = lerp_angle(rotation.y, wanted, 1.0 - exp(-TURN_SPEED * delta))


func _once(action: StringName) -> void:
	body.once(action)


## Uyurken horlar, kucağına kedi yatınca ona ezgi mırıldanır.
func _murmur_along() -> void:
	var sound := &""
	if is_asleep():
		sound = &"nine_horla"
	elif has_in_lap(cat) and not talk.is_talking():
		sound = &"nine_mirilda"
	if sound == _murmuring:
		return
	_murmuring = sound
	_murmur.stop()
	if sound:
		_murmur.stream = Sfx.looped(voice(sound))
		_murmur.play()


func _head() -> Vector3:
	return global_position + Vector3.UP * (EYE if not _seated else _spot.seat_height + 0.72)


static func _flat(v: Vector3) -> Vector3:
	var flat := Vector3(v.x, 0.0, v.z)
	return flat.normalized() if flat.length() > 0.001 else Vector3.FORWARD


# --- Başının üstündeki işaret ---

func _show_sign(picture: StringName, seconds: float) -> void:
	_sign.texture = load("res://assets/textures/%s.png" % picture)
	_sign.position.y = _head().y - global_position.y + 0.42
	_sign.show()
	_sign.scale = Vector3.ONE * 0.2
	var tween := create_tween()
	tween.tween_property(_sign, "scale", Vector3.ONE, 0.35).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	tween.tween_interval(seconds)
	tween.tween_callback(_hide_sign)


func _hide_sign() -> void:
	_sign.hide()


## Üstünde bir işaret duruyor mu? (testler okur)
func sign_shown() -> bool:
	return _sign.visible
