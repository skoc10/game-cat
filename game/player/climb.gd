class_name Climb
extends RefCounted
## Tırmanma: duvara, dolaba, perdeye doğru zıplayan kedi tırnaklarını geçirir ve oyuncu bırakana kadar tutunur.
##
## Önce her zamanki gibi zıplar; yükseliş biterken önünde dik bir yüzey varsa tutunur, hiçbir tuş basılı kalmasa da orada
## durur. Duvara doğru basınca çıkar, geri basınca iner, yana basınca yana gider, direğin çevresinde döner. İlk zıplayışın
## tuşu hâlâ basılıysa yön tuşu olmadan da çıkar. Zıplama tuşuna yeniden basınca yukarı sıçrar; sırtı duvara dönükse baktığı
## yöne atlar, karşıdaki duvara da tutunur. Çömelme tuşu bırakır. Üste varınca kendini çeker (Cat._grab_ledge); başının
## üstüne raf ya da dolap gelirse önünden dolanıp üstüne çıkar.

signal gripped
## Bıraktı; leaped, atlayarak mı ayrıldığı.
signal released(leaped: bool)
## Bir ön pati duvardaki yeni yerine bastı. side: 1 sağ, -1 sol.
signal pawed(side: int)

const SPEED := 0.95
const HURRY := 1.4
## Zıplama tuşuna basılınca duvarda yukarı sıçrayışın hızı ve süresi.
const HOP := 2.3
const HOP_SECONDS := 0.16
## Gövdenin kenarı yüzeye bundan yakınsa tutunur; tutununca bu kadar açıkta durur (metre).
const REACH := 0.10
const GAP := 0.012
## Karşısındaki yüzey gövdenin kenarına bundan yakınsa havada ona doğru süzülür: ivmesi, hızı.
const DRAW := 0.26
const DRAW_PULL := 14.0
const DRAW_SPEED := 1.5
## Süzülme yükseliş bu hıza inince başlar (metre/saniye).
const DRAW_BELOW := 1.6
## Yükseliş hızı bunun altına inmeden tutunmaz; masaya çıkmak eskisi gibi kalır (metre/saniye).
const RISE_ENDS := 0.5
## Yürüdüğü yönle duvar arasındaki en küçük uyum: tuş basılıyken ve dokunup bırakınca. Yanından koşarken yapışmaz.
const AGREE := 0.4
const AGREE_ON_TAP := 0.6
## Yerinde zıplayıp tuşu bırakan kedi ancak burnunun dibindeki, tam karşısına aldığı duvara tutunur.
const AGREE_STILL := 0.85
const TOUCH := 0.05
## Ayağının bu kadar altında, kalktığı yerden bu kadar yüksekte basacak yer varsa tutunmaz, oraya konar (metre): makinenin
## rafına, tezgâha zıplayan kedi arkadaki duvara yapışıp tepeye çıkmasın.
const LANDING := 0.70
const LANDING_RISE := 0.12
## Bastığı yerle tavanın arasında tırmanacak bu kadar yer yoksa tutunmaz (metre): yatağın altı, karton şatonun içi.
const ROOM := 0.45
## Tavan duvardan bu kadar uzakta da sürüyorsa yer kapalıdır; yalnızca duvarın önündeyse raf ya da asılı bir şeydir.
const ROOM_DEEP := 0.30
## Yüzey yatayla en çok bu kadar eğik olabilir (normal.y).
const STEEP := 0.42
## Yüzeyi yoklayan ışınların ayaktan yüksekliği: göğüs, karın.
const CHEST := 0.21
const BELLY := 0.09
## Bıraktıktan sonra bu kadar yeniden tutunamaz (saniye).
const REST := 0.22
## Duvardan atlayışın hızı: ileri, yukarı (metre/saniye).
const LEAP := Vector2(2.9, 2.7)
## İnce direk kaçmasın diye baktığı yönün çevresi de yoklanır: iki yana bu kadar ışın, ışınlar arası (derece).
const FAN := 9
const FAN_STEP := 4.0
## Her karede yönün eskisinden kalan payı; köşelerde ve kavisli yüzeylerde kedi yumuşakça döner.
const KEEP := 0.7
## Yüzeyin iki yana sürüp sürmediğine bakılan yer: patinin basacağı ve gövdenin sığacağı uzaklık (metre).
const WIDE := 0.070
const EDGE := 0.045
## Yön tuşu duvara bundan az eğikse düz çıkar ya da düz yana gider.
const STRAIGHT := 0.3
## Perde kediyi durdurmaz: gövdesi kumaşın içindeyken de tutunabilsin diye bu kadar geriden bakılır (metre).
const CLOTH_BEHIND := 0.24

## Başının üstündeki rafı dolanması: rafın en çok bu kadar çıkıntısı ve kalınlığı olabilir (metre).
const SHELF_DEEP := 0.62
const SHELF_THICK := 0.95
## Üste çıkınca kenardan bu kadar içeri basar; ilkinde basacak yer yoksa sıradakine bakılır.
const SHELF_INSIDE: Array[float] = [0.20, 0.28, 0.36]
const SWING_SPEED := 1.5
## Yolda bu kadar takılırsa bırakır (saniye).
const SWING_PATIENCE := 0.35

## Ön patilerin duvardaki yeri: iki yana, göz hizasından aşağı (metre); bir adımın süresi ve kalkışı.
const PAW_APART := 0.075
const PAW_APART_AT_EDGE := 0.034
const PAW_DROP := 0.050
const PAW_SECONDS := 0.12
const PAW_LIFT := 0.034
## Duran kedi patisini bundan çok kaymadıkça kaldırmaz (metre).
const PAW_SLACK := 0.045

var on := false
## Tutunulan yüzeyin dışarı bakan yönü ve kendisi.
var normal := Vector3.BACK
var surface: Node3D
## Ön patilerin dünyadaki yeri: sağ, sol.
var paws: Array[Vector3] = [Vector3.ZERO, Vector3.ZERO]

var _cat: Cat
var _rest := 0.0
## En son bastığı yerin yüksekliği.
var _took_off := 0.0
## Tutunduğundan beri zıplama tuşu hiç bırakılmadı mı?
var _held := false
## Yukarı sıçrayışın kalan süresi.
var _hop := 0.0
## Yüzey sağında ve solunda sürüyor mu? İkisi de sürmüyorsa ince bir direktir.
var _wide: Array[bool] = [true, true]
var _near_cloth := false
var _reach_ball := SphereShape3D.new()
## Rafı dolanırken izlediği yolun kalan noktaları (ayakların yeri).
var _swing: Array[Vector3] = []
## Son denemede üste yol bulunamayan yer; kedi oradan ayrılmadıkça yeniden aranmaz.
var _no_way := Vector3.INF
var _stuck := 0.0
var _from: Array[Vector3] = [Vector3.ZERO, Vector3.ZERO]
var _to: Array[Vector3] = [Vector3.ZERO, Vector3.ZERO]
## Patinin adımının neresinde olduğu; basıyorsa -1.
var _step: Array[float] = [-1.0, -1.0]


func _init(cat: Cat) -> void:
	_cat = cat
	_reach_ball.radius = Cat.RADIUS + DRAW


## Kedi bu karede duvarda mı? Tutunabiliyorsa tutunur, oyuncu bıraktırdıysa bırakır.
func holds(wish: Vector3, delta: float) -> bool:
	_rest = maxf(0.0, _rest - delta)
	if _cat.is_on_floor():
		_took_off = _cat.global_position.y
	var may := not _cat.frozen and not _cat.riding and _cat.holder == null
	var pressed := Input.is_action_pressed("jump")
	if on:
		if _swing and may:
			return true
		_look_for_cloth()
		_held = _held and pressed
		if not may or Input.is_action_pressed("sneak"):
			_cat.sprung = false
			let_go()
		elif _cat.is_on_floor() and not wants_up(wish) and wish.dot(-normal) <= 0.0:
			let_go()
		elif _cat.take_jump():
			_spring(wish)
	elif may and _rest <= 0.0 and not _cat.sneaking and not _cat.is_on_floor() and _cat.velocity.y < DRAW_BELOW \
			and (pressed or _cat.sprung):
		_look_for_cloth()
		_try(wish, delta, pressed)
	return on


## Yukarı mı çıkmak istiyor? Duvara doğru basıyordur, sıçramıştır ya da ilk zıplayışın tuşunu hiç bırakmamıştır.
func wants_up(wish: Vector3) -> bool:
	return wish.dot(-normal) > 0.3 or _hop > 0.0 or _held and wish.length() < 0.1


func _try(wish: Vector3, delta: float, pressed: bool) -> void:
	var look := _cat.look_direction()
	var walking := wish.length() > 0.3
	var toward := wish if walking else Vector3(look.x, 0.0, look.z)
	if toward.length() < 0.1:
		return
	toward = toward.normalized()
	if _about_to_land():
		return
	var hit := _aim(toward, Cat.RADIUS + DRAW)
	if hit.is_empty() or toward.dot(hit.way) < (AGREE if pressed else AGREE_ON_TAP if walking else AGREE_STILL):
		return
	# Raf kenarı gibi ince bir şeye değil, patilerin sığacağı bir yüzeye tutunur.
	var away: float = hit.away
	if not pressed and not walking and away > Cat.RADIUS + TOUCH:
		return
	if _feel(BELLY, hit.way, away + 0.05).is_empty():
		return
	if away > Cat.RADIUS + REACH + 0.01:
		var speed: float = _cat.velocity.dot(hit.way)
		_cat.velocity += hit.way * clampf(DRAW_SPEED - speed, 0.0, DRAW_PULL * delta)
		return
	if _cat.velocity.y >= RISE_ENDS or _is_boxed_in(-hit.way):
		return
	on = true
	_held = pressed
	_hop = 0.0
	normal = -hit.way
	surface = hit.collider as Node3D
	_measure()
	_cat.velocity = Vector3.ZERO
	if surface.has_meta(&"cloth"):
		surface.get_parent().sway()
	for i in 2:
		_step[i] = -1.0
		paws[i] = _paw_place(i)
	Sfx.play(&"tirmala", paws[0], -9.0, 1.15)
	gripped.emit()


func _about_to_land() -> bool:
	var feet := _cat.global_position
	var ground := _cat.get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(
			feet + Vector3.UP * 0.05, feet + Vector3.DOWN * LANDING, Layers.HOUSE, [_cat.get_rid()]))
	return not ground.is_empty() and ground.normal.y > 0.7 and ground.position.y > _took_off + LANDING_RISE


## Başının üstü kapalı mı? Önünden dolanıp üstüne çıkabileceği raf, yanından geçebileceği asılı bir şey engel sayılmaz.
func _is_boxed_in(out: Vector3) -> bool:
	var feet := _cat.global_position + Vector3.UP * 0.05
	var rise := Vector3.UP * (_took_off + ROOM + Cat.STAND_HEIGHT - feet.y)
	if rise.y <= 0.0:
		return false
	var ceiling := _cat._ray(feet, feet + rise)
	if ceiling.is_empty() or _cat._ray(feet + out * ROOM_DEEP, feet + out * ROOM_DEEP + rise).is_empty():
		return false
	return _way_over(out, ceiling.position.y).is_empty()


## Bu yöndeki dik yüzeye nişan alır: duvarda tam karşısına, ince direkte ortasına yönelir (way). Bulamazsa boş döner.
func _aim(toward: Vector3, reach: float) -> Dictionary:
	var fan := _spread(toward, reach)
	if fan.is_empty():
		return {}
	var hit: Dictionary = fan.nearest
	# Duvarda yüzeyin tam karşısına geçer; yandan gelen ışın uzaktan değdiği için birkaç kez yoklanır.
	var way := -_flat(hit.normal)
	var straight := _feel(CHEST, way, reach)
	if straight.is_empty() or not fan.flat:
		way = fan.middle
		straight = _feel(CHEST, way, reach)
	if straight.is_empty():
		return {}
	straight.way = way
	return straight


## Verilen yönün çevresindeki ışınlar: en yakın değen (nearest), değenlerin ortası (middle), yüzey düz mü (flat).
func _spread(toward: Vector3, reach: float) -> Dictionary:
	var first := FAN + 1
	var last := -FAN - 1
	var nearest := {}
	var normals: Array[Vector3] = []
	for step in range(-FAN, FAN + 1):
		var hit := _feel(CHEST, toward.rotated(Vector3.UP, deg_to_rad(step * FAN_STEP)), reach)
		if hit.is_empty():
			continue
		first = mini(first, step)
		last = maxi(last, step)
		normals.append(_flat(hit.normal))
		if nearest.is_empty() or hit.away < nearest.away:
			nearest = hit
	if nearest.is_empty():
		return {}
	return {nearest = nearest, middle = toward.rotated(Vector3.UP, deg_to_rad((first + last) * 0.5 * FAN_STEP)),
			flat = first == -FAN or last == FAN or normals[0].dot(normals[-1]) > 0.94}


## Kedinin duvardaki hızı. wish tuşların gösterdiği yöndür (Cat._wish_direction).
func velocity(wish: Vector3, delta: float) -> Vector3:
	if _swing:
		return _swing_on(delta)
	var reach := Cat.RADIUS + REACH + 0.05
	var hit := _feel(CHEST, -normal, reach)
	var at_top := hit.is_empty()
	if at_top:
		hit = _feel(BELLY, -normal, reach)
	if hit.is_empty():
		let_go()
		return _cat.velocity
	surface = hit.collider as Node3D
	var toward := _flat(hit.normal)
	if _is_thin():
		var fan := _spread(-normal, reach)
		if fan and not fan.flat:
			toward = -fan.middle
	normal = (normal * KEEP + toward * (1.0 - KEEP)).normalized()
	_measure()
	var up := Vector3.UP.slide(hit.normal).normalized()
	var along := normal.cross(Vector3.UP)
	var rise := _straighten(wish.dot(-normal))
	var side := _straighten(wish.dot(along))
	if _is_thin() and absf(wish.dot(along)) < wish.dot(-normal):
		# Direkte çıkarken baktığı yöne geri ortalanır.
		side = -wish.dot(along) * 0.6
	var pace := HURRY if Input.is_action_pressed("run") else SPEED
	if _hop > 0.0:
		_hop -= delta
		pace = HOP
		rise = 1.0
	elif wants_up(wish):
		rise = maxf(rise, 1.0 if wish.length() < 0.1 else 0.0)
	if rise > 0.5 and _find_way_over():
		return _swing_on(delta)
	if at_top or rise > 0.0 and _feel(CHEST + 0.03, -normal, reach).is_empty():
		rise = minf(rise, 0.0)
	if absf(side) > 0.05:
		var way := along * signf(side)
		if not _turn_corner(way, side, rise) and not _is_thin() and _feel(CHEST, -normal, reach, way * EDGE).is_empty():
			# Yüzey burada bitiyor.
			side = 0.0
	var gap: float = hit.away - Cat.RADIUS - GAP
	_walk_paws((up * rise + along * side) * pace, delta)
	return (up * rise + along * side) * pace - normal * clampf(gap * 14.0, -1.0, 1.2)


static func _straighten(amount: float) -> float:
	return signf(amount) * maxf(0.0, absf(amount) - STRAIGHT) / (1.0 - STRAIGHT)


## İç köşede yandaki duvara geçer; tuş ona daha çok bastırıyorsa.
func _turn_corner(way: Vector3, side: float, rise: float) -> bool:
	var hit := _feel(CHEST, way, Cat.RADIUS + 0.04)
	if hit.is_empty() or absf(side) < rise + 0.25:
		return false
	normal = _flat(hit.normal)
	surface = hit.collider as Node3D
	return true


func _measure() -> void:
	for i in 2:
		_wide[i] = not _feel(CHEST, -normal, Cat.RADIUS + REACH + 0.05, right() * WIDE * (1 - 2 * i)).is_empty()


func _is_thin() -> bool:
	return not _wide[0] and not _wide[1]


# --- Rafın, dolabın önünden dolanıp üstüne çıkma ---

## Başı bir çıkıntıya dayandıysa ve üstünde yer varsa yola çıkar.
func _find_way_over() -> bool:
	var feet := _cat.global_position
	if _cat._fits(feet + Vector3.UP * 0.05, Cat.STAND_HEIGHT) or feet.distance_to(_no_way) < 0.02:
		return false
	_swing = _way_over(normal, feet.y + Cat.STAND_HEIGHT - 0.02)
	_stuck = 0.0
	if _swing.is_empty():
		_no_way = feet
	return not _swing.is_empty()


## Başının üstündeki çıkıntının önünden dolanıp üstüne çıkan yol: dışarı, yukarı, içeri. above yüksekliğinin üstünde
## basacak yer yoksa boş döner. out, duvarın odaya bakan yönüdür.
func _way_over(out: Vector3, above: float) -> Array[Vector3]:
	var feet := _cat.global_position
	var away := 0.03
	while away < SHELF_DEEP:
		var outside := feet + out * away
		var height := 0.0
		while height < SHELF_THICK + Cat.STAND_HEIGHT:
			height += 0.05
			var here := outside + Vector3.UP * height
			if not _cat._fits(here, Cat.SNEAK_HEIGHT):
				break
			var place := _place_inside(here, out)
			if place != Vector3.INF and place.y > above:
				return [outside, here, Vector3(place.x, here.y, place.z), place]
		if height >= SHELF_THICK + Cat.STAND_HEIGHT:
			# Önü açık ama üstünde basacak yer yok; daha uzağa çıkmak bir şey değiştirmez.
			break
		away += 0.04
	return []


## Dışarıda bu yükseklikteyken içeride basılacak yer; yoksa Vector3.INF.
func _place_inside(here: Vector3, out: Vector3) -> Vector3:
	for depth in SHELF_INSIDE:
		var inside := here - out * depth
		if not _cat._fits(here.lerp(inside, 0.5), Cat.SNEAK_HEIGHT) or not _cat._fits(inside, Cat.SNEAK_HEIGHT):
			break
		var ground := _cat._ray(inside + Vector3.UP * 0.08, inside + Vector3.DOWN * 0.14)
		if ground and ground.normal.y > 0.7:
			return ground.position + Vector3.UP * 0.02
	return Vector3.INF


## Yolun sıradaki noktasına götüren hız; yol bitince kediyi rafın üstüne bırakır.
func _swing_on(delta: float) -> Vector3:
	var way := _swing[0] - _cat.global_position
	_stuck = _stuck + delta if _cat.get_real_velocity().length() < 0.15 else 0.0
	if _stuck > SWING_PATIENCE:
		let_go()
		return Vector3.ZERO
	if way.length() < 0.035:
		_swing.remove_at(0)
		if _swing.is_empty():
			let_go()
			return Vector3.ZERO
		way = _swing[0] - _cat.global_position
	_walk_paws(Vector3.ZERO, delta)
	return way.normalized() * minf(SWING_SPEED, way.length() / delta)


func is_swinging() -> bool:
	return not _swing.is_empty()


## Olduğu yerde bırakır.
func let_go(rest := REST) -> void:
	if not on:
		return
	_stop(rest)
	released.emit(false)


## Zıplama tuşuna yeniden basıldı: sırtı dönükse baktığı yöne atlar, geri basıyorsa geriye; yoksa yukarı sıçrar.
func _spring(wish: Vector3) -> void:
	var look := _cat.look_direction()
	var ahead := Vector3(look.x, 0.0, look.z).normalized()
	Sfx.play(&"zipla", _cat.global_position)
	if ahead.dot(normal) > 0.15:
		_stop(REST)
		_cat.velocity = ahead * LEAP.x + Vector3.UP * (LEAP.y + 1.4 * clampf(look.y, -0.6, 0.7))
		released.emit(true)
	elif wish.dot(normal) > 0.5:
		_stop(REST)
		_cat.velocity = normal * 1.5 + Vector3.UP * 1.0
		released.emit(true)
	else:
		_hop = HOP_SECONDS


func _stop(rest: float) -> void:
	on = false
	_held = false
	_hop = 0.0
	surface = null
	_swing.clear()
	_no_way = Vector3.INF
	_rest = rest


static func _flat(way: Vector3) -> Vector3:
	return Vector3(way.x, 0.0, way.z).normalized()


## Gövdenin ortasından, ayaktan height kadar yukarıda, dik bir yüzey arar; yoksa boş döner. away: yüzeye uzaklık.
func _feel(height: float, toward: Vector3, reach: float, shift := Vector3.ZERO) -> Dictionary:
	var from := _cat.global_position + Vector3.UP * height + shift
	var space := _cat.get_world_3d().direct_space_state
	if _near_cloth:
		var cloth := space.intersect_ray(PhysicsRayQueryParameters3D.create(from - toward * CLOTH_BEHIND, from + toward * reach, Layers.CLOTH))
		# Kumaşın yalnızca odaya bakan yüzüne tutunulur; arkasında duran kediye engel olmaz.
		if cloth and cloth.normal.dot(cloth.collider.global_basis.z) > 0.7:
			cloth.away = (cloth.position - from).dot(toward)
			return cloth
	var hit := space.intersect_ray(PhysicsRayQueryParameters3D.create(from, from + toward * reach, Layers.HOUSE, [_cat.get_rid()]))
	if hit.is_empty() or absf(hit.normal.y) >= STEEP:
		return {}
	hit.away = from.distance_to(hit.position)
	return hit


## Yakında perde var mı? Yoksa kumaş ayrıca yoklanmaz.
func _look_for_cloth() -> void:
	var query := PhysicsShapeQueryParameters3D.new()
	query.shape = _reach_ball
	query.transform.origin = _cat.global_position + Vector3.UP * CHEST
	query.collision_mask = Layers.CLOTH
	_near_cloth = not _cat.get_world_3d().direct_space_state.intersect_shape(query, 1).is_empty()


# --- Ön patiler ---

func right() -> Vector3:
	return (-normal).cross(Vector3.UP)


## Patinin gövdeye göre olağan yeri. Yukarı bakarken daha yukarıya uzanır.
func _paw_place(index: int) -> Vector3:
	var height := Cat.STAND_EYE - PAW_DROP
	if _cat.look_direction().dot(-normal) > 0.25:
		height += clampf(tan(_cat.camera.rotation.x) * 0.20, -0.05, 0.12)
	var wall := _cat.global_position + Vector3.UP * height - normal * (Cat.RADIUS + GAP)
	return wall + right() * (PAW_APART if _wide[index] else PAW_APART_AT_EDGE) * (1 - 2 * index)


## Patiler sırayla basar: geride kalan kalkar, gövdenin birazdan varacağı yerin az ötesine tutunur.
func _walk_paws(moving: Vector3, delta: float) -> void:
	var half := moving * PAW_SECONDS * 0.5
	for i in 2:
		if _step[i] < 0.0:
			var behind := paws[i].distance_to(_paw_place(i) + half)
			if _step[1 - i] < 0.0 and behind > maxf(PAW_SLACK, half.length() * 1.8):
				_step[i] = 0.0
				_from[i] = paws[i]
				_to[i] = _paw_place(i) + half * 3.0
			continue
		_step[i] += delta / PAW_SECONDS
		if _step[i] >= 1.0:
			_step[i] = -1.0
			paws[i] = _to[i]
			_land(i)
		else:
			paws[i] = _from[i].lerp(_to[i], smoothstep(0.0, 1.0, _step[i])) + normal * sin(_step[i] * PI) * PAW_LIFT


func _land(index: int) -> void:
	Sfx.play(&"adim_yumusak", paws[index], -7.0, 1.25)
	pawed.emit(1 - 2 * index)


## Şu an havada olan pati: 1 sağ, -1 sol, 0 ikisi de duvarda.
func lifted() -> int:
	return 1 if _step[0] >= 0.0 else -1 if _step[1] >= 0.0 else 0
