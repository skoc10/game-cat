extends Mission
## Fındık'ın Ziyafeti: mutfağa dağılmış üç peyniri Fındık'ın kalpli kapısına taşı; kokusunu alınca kendi çıkar, yer.

const CHEESE := "res://assets/props/peynir.glb"
const TINT := Color(1.0, 0.80, 0.34)
## Yerde, alçak dolabın üstünde, tezgâhta.
const PLACES: Array[Vector3] = [Vector3(1.30, 0.03, -4.72), Vector3(-0.05, 0.49, -3.15), Vector3(-2.25, 0.91, -7.46)]
## Peynir kapıya bu kadar yaklaşınca Fındık dışarı çıkar, bu kadar yaklaşınca alır (metre).
const SMELL := 1.5
const TAKE := 0.40
## Bir ısırığın süresi ve ısırıklardan sonra peynirin kalanı.
const BITE := 0.42
const LEFT: Array[float] = [0.74, 0.46, 0.0]

var _cheeses: Array[Item] = []
## Evin kendi peynirlerinin yolları; Fındık onları da yer, ev toplanırken yerlerine yenisi gelir.
var _pantry: Array[String] = []
var _door: MouseDoor
## Yemeğinin ve sevincinin kalan süresi.
var _busy := 0.0
var _alone := 0.0


func begin() -> void:
	goal = PLACES.size()
	_door = house.mouse_doors[&"mutfak"]
	for i in PLACES.size():
		_cheeses.append(_serve(i))
	for path in house.paths_in("mutfak"):
		var item := house.item(path)
		if item and item.kind == &"peynir":
			_pantry.append(path)
	every(0.1, _watch)


func _serve(number: int) -> Item:
	return house.spawn("peynir", Transform3D(Basis(Vector3.UP, 0.7 + number * 1.9), PLACES[number]), TINT)


func _watch() -> void:
	for i in _cheeses.size():
		# Eve sığmayan bir yere kaçan peynir yerine döner.
		if is_instance_valid(_cheeses[i]) and not _cheeses[i].held and not Plan.is_inside(_cheeses[i].global_position):
			_cheeses[i].queue_free()
			_cheeses[i] = _serve(i)
	if _busy > 0.0:
		_busy -= 0.1
		if _busy <= 0.0:
			add()
		return
	var near := _nearest()
	var far := near.center().distance_to(_plate()) if near else INF
	if _door.state != MouseDoor.State.OUT:
		if far < SMELL and _door.direct(self):
			_door.come_out()
			_alone = 0.0
		return
	_alone = 0.0 if far < SMELL + 0.5 else _alone + 0.1
	if _alone > 2.0:
		_door.undirect(self)
		_door.go_home()
	elif _door.is_standing() and far < TAKE and _door.direct(self):
		_feed(near)


## Fındık'ın önü: peynir buraya konur.
func _plate() -> Vector3:
	return _door.to_global(Vector3(0.0, 0.03, 0.215))


func _nearest() -> Item:
	var all: Array[Item] = []
	all.assign(_cheeses.filter(func(one: Variant) -> bool: return is_instance_valid(one)))
	for path in _pantry:
		if house.item(path):
			all.append(house.item(path))
	var best: Item = null
	for cheese in all:
		if best == null or cheese.center().distance_to(_plate()) < best.center().distance_to(_plate()):
			best = cheese
	return best


## Peyniri kedinin ağzından ya da yerden alır, üç ısırıkta bitirir.
func _feed(cheese: Item) -> void:
	var from := cheese.global_transform
	if cheese.held:
		cat.mouth.drop()
	if cheese in _cheeses:
		_cheeses[_cheeses.find(cheese)] = null
	cheese.queue_free()
	_busy = 0.35 + BITE * LEFT.size() + 1.2
	var bait: Node3D = preload("res://game/world/still.gd").new()
	house.add_child(bait)
	bait.show_model(load(CHEESE), TINT)
	bait.global_transform = from.orthonormalized()
	bait.reset_physics_interpolation()
	Sfx.play(&"findik_sevin", _plate(), -3.0)
	_door.findik.play(&"point", 0.5)
	_door.findik.point_to(from.origin)
	var place := _plate() + Vector3.DOWN * 0.025
	var ground := house
	var eater := _door.findik
	var full := count + 1 >= goal
	if full:
		story.remarked.emit("L_CHEESE")
	var meal := bait.create_tween().set_process_mode(Tween.TWEEN_PROCESS_PHYSICS)
	meal.tween_property(bait, "global_position", place, 0.35).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	for share in LEFT:
		meal.tween_callback(_bite.bind(house, _door.findik, place))
		meal.tween_property(bait, "scale", Vector3.ONE * maxf(share, 0.01), 0.10)
		meal.tween_interval(BITE - 0.10)
	meal.tween_callback(func() -> void:
		eater.play(&"cheer", 1.3)
		Sfx.play(&"findik_sevin", place, 0.0)
		Effects.words(ground, place + Vector3.UP * 0.16, eater.tr("FEAST_FULL" if full else "FEAST_YUM"), Arcade.GREAT, 0.045, 1.4)
		Effects.hearts(ground, place + Vector3.UP * 0.16, 7 if full else 4))
	meal.tween_callback(bait.queue_free)


## Görevden uzun yaşayan canlandırma çağırır; bu yüzden görevin değişkenlerine dokunmaz.
static func _bite(ground: Node, eater: Findik, at: Vector3) -> void:
	Sfx.play(&"isir", at, -3.0, 1.35)
	eater.land(0.9)
	Effects.burst(ground, at + Vector3.UP * 0.05, &"nokta", {
		count = 9, seconds = 0.7, size = 0.016, speed = 0.7, spread = 80.0, gravity = 2.6, color = Color(1.0, 0.84, 0.42)})


## Peynir ağızdayken ya da Fındık yerken kapıya denk gelen pati konuşma açmaz.
func has_paws() -> bool:
	return _busy > 0.0 or _holds_cheese()


func _holds_cheese() -> bool:
	return cat.mouth.item != null and cat.mouth.item.kind == &"peynir"


func end() -> void:
	for cheese in _cheeses:
		if is_instance_valid(cheese):
			if cheese.held:
				cat.mouth.drop()
			cheese.queue_free()
	_cheeses.clear()
	_door.undirect(self)
	_door.go_home()


func focus() -> Vector3:
	return _plate() + Vector3.UP * 0.05


func where() -> Array[Vector3]:
	if _holds_cheese() or _busy > 0.0:
		return [focus()]
	var found: Array[Vector3] = []
	for cheese in _cheeses:
		if is_instance_valid(cheese):
			found.append(cheese.center())
	return found if found else [focus()]
