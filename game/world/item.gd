class_name Item
extends RigidBody3D
## Evdeki hareketli eşya. Vurulur, itilir, ağızda taşınır; yeterince sert çarparsa kırılır.
##
## Modeller Blender'da üretilir, bu düğümü game/world/item_import.gd kurar.

signal broken(item: Item)
signal bumped(item: Item, speed: float)
## Duvarda asılıyken yamuldu.
signal tilted(item: Item)
## Asılı olduğu yerden düştü.
signal unhooked(item: Item)

## Bundan yavaş çarpmalar ses çıkarmaz (metre/saniye).
const QUIET_SPEED := 0.35
## Yumuşak bir yere düşen eşya daha geç kırılır.
const SOFT_FLOOR := 1.6
const SOFT_ITEM := 2.0
const SOUND_GAP := 0.07

## Neyden yapıldığı: cam, seramik, ahsap, yumusak, metal, kagit, plastik. Sesi ve sürtünmeyi belirler.
@export var stuff: StringName = &"ahsap"
## Modelin adı: bardak, yumak... Görevler ve oda betikleri eşyayı bununla tanır.
@export var kind: StringName = &""
## Oyundaki özel işi: ordek, saat, telefon... Boşsa sıradan bir eşyadır.
@export var role: StringName = &""
## Bu hızla çarpınca kırılır (metre/saniye). 0 ise hiç kırılmaz.
@export var break_speed := 0.0
## Kedi ağzına alabilir mi?
@export var carriable := false
## Modelin kapladığı kutu (kendi eksenlerinde).
@export var box := AABB(Vector3(-0.05, 0.0, -0.05), Vector3.ONE * 0.1)
@export_file("*.glb") var pieces_path := ""
## "renkli" malzemelerin bu eşyadaki rengi.
@export var tint := Color(0.80, 0.33, 0.27)
@export var scratchable := false
@export var edible := false
## Duvarda ya da kancada asılı durur; vurulunca düşer.
@export var hung := false
## Asılı eşya düşmeden önce kaç vuruşta yalnızca yamulur?
@export var grip := 0

## Ağızdayken çarpma sayılmaz.
var held := false
## Kedi bu eşyaya en son ne zaman dokundu (saniye); Nine suçluyu bundan anlar.
var touched_at := -100.0

var _pieces: PackedScene
var _last_velocity := Vector3.ZERO
var _ignored_ticks := 2
var _sound_wait := 0.0
var _is_broken := false


func _ready() -> void:
	Tint.apply(self, tint)
	if hung:
		freeze_mode = RigidBody3D.FREEZE_MODE_STATIC
		freeze = true
	if break_speed > 0.0 and pieces_path:
		_pieces = load(pieces_path)


## Çarpmayı hızdaki ani değişimden anlarız; yer çekiminin payı düşülür.
func _integrate_forces(state: PhysicsDirectBodyState3D) -> void:
	var before := _last_velocity
	var change := (state.linear_velocity - before - state.total_gravity * state.step).length()
	_last_velocity = state.linear_velocity
	_sound_wait = maxf(0.0, _sound_wait - state.step)
	if _ignored_ticks > 0:
		_ignored_ticks -= 1
		return
	if held or _is_broken or change < QUIET_SPEED:
		return

	var normal := Vector3.UP
	var toughness := 1.0
	var pushed_by_cat := false
	for i in state.get_contact_count():
		var other := state.get_contact_collider_object(i) as CollisionObject3D
		if other == null:
			continue
		pushed_by_cat = pushed_by_cat or other.collision_layer & Layers.CAT_PUSH
		normal = state.get_contact_local_normal(i)
		if other is Item:
			if other.stuff == &"yumusak":
				toughness = maxf(toughness, SOFT_ITEM)
			# Kedinin devirdiği eşyanın çarptığı da kedinin işidir.
			other.touched_at = maxf(other.touched_at, touched_at)
			# Üstüne ağır bir şey düşen bardak da kırılır.
			other.strike.call_deferred(change * minf(mass / other.mass, 1.5), before)
		elif other.get_meta(&"stuff", &"") == &"yumusak":
			toughness = maxf(toughness, SOFT_FLOOR)
	if not pushed_by_cat and break_speed > 0.0 and change >= break_speed * toughness:
		_shatter.call_deferred(before, normal)
	else:
		_bump(change)


## Kedinin vuruşu: hızı verilen kadar değiştirir. Vuruşun kendisi eşyayı kırmaz.
func shove(change: Vector3, at: Vector3) -> void:
	touch()
	if hung:
		if grip > 0:
			_tilt(change, at)
			return
		unhook()
	_ignored_ticks = 2
	apply_impulse(change * mass, at - global_position)


## Kedi dokundu.
func touch() -> void:
	touched_at = Mischief.now


## Yerine yeni konan eşya oturana kadar ses çıkarmaz, çarpmış da sayılmaz.
func settle_quietly() -> void:
	_ignored_ticks = 48


## Asılı eşyayı serbest bırakır.
func unhook() -> void:
	if not hung:
		return
	hung = false
	freeze = false
	sleeping = false
	unhooked.emit(self)


## Çivisinin çevresinde sallanıp yamuk kalır.
func _tilt(change: Vector3, at: Vector3) -> void:
	grip -= 1
	var nail := global_transform * Vector3(box.get_center().x, box.end.y, 0.0)
	var facing := global_basis.z.normalized()
	var push := facing.cross(at - nail).dot(change)
	var angle := deg_to_rad(randf_range(13.0, 19.0)) * (signf(push) if absf(push) > 0.02 else (1.0 if randf() < 0.5 else -1.0))
	var start := global_transform
	var swing := func(t: float) -> void:
		var turn := Basis(facing, angle * (1.0 - exp(-4.0 * t) * cos(9.0 * t)))
		global_transform = Transform3D(turn * start.basis, nail + turn * (start.origin - nail))
	create_tween().tween_method(swing, 0.0, 1.6, 1.6)
	tilted.emit(self)
	Mischief.report(&"tilted", self, center(), 0.25)


## Ağızdan bırakıldı ya da fırlatıldı.
func release(velocity: Vector3) -> void:
	_ignored_ticks = 2
	linear_velocity = velocity
	sleeping = false


## Başka bir eşya bu hızla çarptı.
func strike(speed: float, direction: Vector3) -> void:
	if hung:
		if grip == 0 and speed > 1.0:
			unhook()
		return
	if break_speed > 0.0 and speed >= break_speed and not held:
		_shatter(direction * 0.3, Vector3.UP)


## Eşyanın şu anki duruşuyla kapladığı kutu (dünya eksenlerinde).
func world_box() -> AABB:
	return global_transform * box


func center() -> Vector3:
	return global_transform * box.get_center()


func _bump(speed: float) -> void:
	bumped.emit(self, speed)
	if _sound_wait > 0.0:
		return
	_sound_wait = SOUND_GAP
	var loudness := clampf(speed / 3.5, 0.04, 1.0)
	Sfx.play(stuff + "_vur", center(), linear_to_db(loudness))
	if role == &"ordek" and loudness > 0.35:
		Sfx.play(&"ordek", center(), linear_to_db(loudness) - 5.0)
	if loudness > 0.25:
		Mischief.report(&"bumped", self, center(), loudness * (0.15 if stuff == &"yumusak" else 0.55))


func _shatter(velocity: Vector3, normal: Vector3) -> void:
	if _is_broken:
		return
	_is_broken = true
	Sfx.play(stuff + "_kir", center())
	Debris.scatter(self, _pieces, velocity, normal)
	broken.emit(self)
	Mischief.report(&"broken", self, center(), 1.0)
	queue_free()
