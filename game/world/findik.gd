class_name Findik
extends Node3D
## Fare Fındık'ın kendisi: modeli ve kodla canlandırılan hareketleri. Kapıyı ve görevleri bilmez.
##
## Modeli tools/blender/make_findik.py üretir; oynayan her parça eklem yerinden döner. Duruşlar yalnızca hedefi söyler,
## parçalar yaylarla oraya hafifçe taşarak varır. Oyun dururken de oynasın istenirse process_mode'u ALWAYS yapmak yeter.
## Kıyafetleri ayrı modellerdir (FindikLook): her düğümü, adını taşıdığı parçaya takılır ve onunla birlikte oynar.

const MODEL := "res://assets/house/findik.glb"
## "peek" kapının aralığından bakarkenki duruşudur; öbürleri konuşma ekranınındır.
const POSES: Array[StringName] = [&"idle", &"talk", &"point", &"cheer", &"wave", &"think", &"read", &"peek"]
## Modelde köşe rengi tüyün rengi, saydamlığı tüyün boyu olan malzeme
const FUR := &"findik_tuy"
const FUR_SHADER := preload("res://game/world/findik_fur.gdshader")
const FUR_LAYERS := 9
## Kapaklar modelde kapalıdır; açıkken bu kadar geriye, başın içine döner.
const LID_OPEN := deg_to_rad(-128.0)
## Gözünün yerden yüksekliği
const EYES := 0.086
## Baş gövdeye göre en çok bu kadar döner; gerisini gövde tamamlar.
const NECK := 1.0
const NECK_TILT := 0.55
## Kıyafeti kayıttan değişince giyinenler (Findik.dress)
const GROUP := &"findik"


static var _dyes: Dictionary[StringName, ShaderMaterial] = {}


## Yaylı değer: hedefine hafifçe taşarak varır.
class Spring:
	var at := 0.0
	var speed := 0.0
	var _pull: float
	var _brake: float

	func _init(pull: float, brake: float) -> void:
		_pull = pull
		_brake = brake

	func follow(goal: float, delta: float) -> float:
		speed += ((goal - at) * _pull - speed * _brake) * delta
		at += speed * delta
		return at


## Kolun baktığı yön; Spring'in üç boyutlusu.
class Swing:
	var at := Vector3.DOWN
	var speed := Vector3.ZERO

	func follow(goal: Vector3, delta: float) -> Vector3:
		speed += ((goal - at) * 95.0 - speed * 12.0) * delta
		at += speed * delta
		return at.normalized()


## Kıyafetin sallanan parçası (ponpon, anten, pelerin): üstünde durduğu parça kımıldayınca geriden gelir.
class Dangle:
	var part: Node3D
	var rest: Transform3D
	var front := Spring.new(85.0, 5.0)
	var side := Spring.new(85.0, 5.0)

	func _init(piece: Node3D) -> void:
		part = piece
		rest = piece.transform

	func follow(ahead: float, across: float, delta: float) -> void:
		var turn := Vector3(front.follow(ahead, delta), 0.0, side.follow(across, delta))
		part.transform = Transform3D(rest.basis * Basis.from_euler(turn), rest.origin)


## Kayıttaki kıyafeti giyer. Menülerdeki önizlemede yanlıştır; ne giyeceğini menü söyler.
var follows_save := true
## Konuşurken ağzı ve başı kıpırdar, elleriyle anlatır.
var talking := false
## Yalnızca başı döner, gövdesi yerinde kalır (kapının aralığından bakarken).
var head_only := false
var pose: StringName = &"idle"
## Üstündeki kıyafet ve tüyünün rengi (FindikLook)
var outfit: StringName
var coat: StringName

var _model: Node3D
var _parts := {}
## Parçaların modeldeki duruşu
var _rest := {}
var _dice := RandomNumberGenerator.new()
## Gövdenin tüyü (boyanabilir), üstündeki kıyafetin parçaları, onların sallananları ve çırpılan kanatları
var _furs: Array[MultiMeshInstance3D] = []
var _worn: Array[Node3D] = []
var _dangling: Array[Dangle] = []
var _wings: Array[Dangle] = []

var _time := 0.0
var _pose_time := 0.0
var _left := 0.0
var _target := Vector3.INF
## Gösterdiği dünya noktası; söylenmediyse sol önünde bir yeri gösterir.
var _spot := Vector3.INF
## Gövdenin dönmek istediği yön
var _heading := 0.0
var _blink := 2.0
var _blinking := -1.0
var _twitch := 1.5
var _twitching := 0.0
var _flick := 3.0
var _glance := 7.0
var _glancing := 0.0
var _beaming := false

# Duruşun istediği; her karede _strike doldurur.
var _lean := 0.0
var _roll := 0.0
var _crouch := 0.0
var _nod := 0.0
var _tilt := 0.0
var _gaze := 1.0
var _right := Vector3.DOWN
var _left_arm := Vector3.DOWN
var _stretch := 1.0
var _book := 0.0
var _ears := 0.0
var _lids := 0.0
var _mouth := 0.0
var _beam := false
var _hop := 0.0

var _yaw := Spring.new(34.0, 9.5)
var _body_lean := Spring.new(90.0, 11.0)
var _body_roll := Spring.new(80.0, 10.0)
var _squash := Spring.new(260.0, 13.0)
var _head_nod := Spring.new(110.0, 14.0)
var _head_turn := Spring.new(90.0, 13.0)
var _head_tilt := Spring.new(80.0, 11.0)
var _ear_right := Spring.new(150.0, 9.0)
var _ear_left := Spring.new(140.0, 9.0)
var _tail := Spring.new(30.0, 4.0)
var _tail_tip := Spring.new(24.0, 3.2)
var _page := Spring.new(100.0, 13.0)
var _reach := Spring.new(120.0, 14.0)
var _lip := Spring.new(420.0, 30.0)
var _arm_right := Swing.new()
var _arm_left := Swing.new()


func _init() -> void:
	# Her karede _process'te oynar; fizik kareleri arasında yumuşatılırsa titrer.
	physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	_dice.seed = get_instance_id()


func _ready() -> void:
	_model = (load(MODEL) as PackedScene).instantiate()
	add_child(_model)
	for part: MeshInstance3D in _model.find_children("*", "MeshInstance3D", true, false):
		_parts[StringName(part.name)] = part
		_rest[StringName(part.name)] = part.transform
		part.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
	for part: MeshInstance3D in _parts.values():
		var fur := _grow_fur(part)
		if fur:
			_furs.append(fur)
	if follows_save:
		add_to_group(GROUP)
		dress()
	_parts[&"gulus_sag"].hide()
	_parts[&"gulus_sol"].hide()
	_strike(pose, 0.0)
	_settle()
	set_process(is_visible_in_tree())


func _notification(what: int) -> void:
	if what == NOTIFICATION_VISIBILITY_CHANGED and _model:
		set_process(is_visible_in_tree())


# --- Dışarıdan söylenenler ---

## Duruşa yumuşakça geçer; seconds sıfırdan büyükse o kadar sonra &"idle"a döner.
func play(next: StringName, seconds := 0.0) -> void:
	assert(next in POSES, "Fındık'ın böyle bir duruşu yok: %s" % next)
	if next != pose or seconds > 0.0:
		_pose_time = 0.0
	pose = next
	_left = seconds
	_glancing = 0.0


## Başını ve gövdesini yumuşakça o dünya noktasına çevirir. Nokta kımıldıyorsa her karede yeniden söylenebilir.
func look_to(point: Vector3) -> void:
	_target = point


func look_ahead() -> void:
	_target = Vector3.INF


## Kolunu o dünya noktasına uzatır; bir ona, bir baktığı yere bakar.
func point_to(point: Vector3) -> void:
	_spot = point
	play(&"point")


## Kısa bir "cik": şaşırınca, selam verince. Konuşma ekranı da hece hece aynı sesi çalar.
func squeak(volume := -8.0) -> void:
	Sfx.play(&"findik_konus", global_position + Vector3.UP * EYES, volume, _dice.randf_range(0.97, 1.06))
	_lip.speed += 9.0


## Yere konunca yaylanır; force zıplayışın gücü (1 sıradan bir hoplama).
func land(force := 1.0) -> void:
	_squash.speed += 3.4 * force
	_ear_right.speed -= 7.0 * force
	_ear_left.speed -= 7.5 * force


## Bütün yayları olduğu yere oturtur: ekrana ilk çıkışında duruşuna sıçramaz.
func _settle() -> void:
	_arm_right.at = _right
	_arm_left.at = _left_arm
	_yaw.at = _heading
	_animate(0.0)


# --- Kıyafet ---

## Kayıttaki kıyafetini giyer, tüyünü kayıttaki renge boyar.
func dress() -> void:
	wear(Save.findik_outfit)
	dye(Save.findik_coat)


func wear(id: StringName) -> void:
	if id != outfit:
		outfit = id
		put_on((load(FindikLook.MODEL % id) as PackedScene).instantiate())


## Kıyafetin modelini üstüne geçirir, eskisini çıkarır. Modelin düğümlerinin eklemi, takıldıkları parçanınkiyle aynıdır.
func put_on(clothes: Node) -> void:
	for piece in _worn:
		piece.free()
	_worn.clear()
	_dangling.clear()
	_wings.clear()
	for piece: Node3D in clothes.get_children():
		clothes.remove_child(piece)
		piece.owner = null
		piece.transform = Transform3D.IDENTITY
		(_parts[StringName(piece.name)] as Node3D).add_child(piece)
		piece.name = "Giysi"
		_worn.append(piece)
		# Tüyü takılınca altına yeni düğümler girer; sallananlar ondan önce toplanır.
		var loose := piece.find_children("*", "MeshInstance3D", true, false)
		_sew(piece)
		for part: MeshInstance3D in loose:
			if part.name.begins_with("salla_"):
				_dangling.append(Dangle.new(part))
			elif part.name.begins_with("kanat_"):
				_wings.append(Dangle.new(part))
			_sew(part)
	clothes.free()


func _sew(piece: MeshInstance3D) -> void:
	piece.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
	_grow_fur(piece)


## Kahverengi tüyünü boyar; göbeği, yanağı ve kıyafetin ponponu aynı kalır.
func dye(id: StringName) -> void:
	coat = id
	for fur in _furs:
		fur.material_override = _dyed(id)


# --- Canlandırma ---

func _process(delta: float) -> void:
	delta = minf(delta, 0.05)
	_time += delta
	_pose_time += delta
	if _left > 0.0:
		_left -= delta
		if _left <= 0.0:
			play(&"idle")
	_live(delta)
	_strike(&"read" if pose == &"idle" and _glancing > 0.0 else pose, _pose_time)
	if talking:
		_chat()
	# Sert yaylar uzun karede dağılmasın.
	var steps := ceili(delta / 0.012)
	for i in steps:
		_animate(delta / steps)


## Durduğu yerde de canlıdır: göz kırpar, burnu titrer, kulağı oynar, ara sıra defterine bakar.
func _live(delta: float) -> void:
	_blink -= delta
	if _blink <= 0.0:
		_blinking = 0.0
		_blink = 0.22 if _dice.randf() < 0.22 else _dice.randf_range(1.8, 4.6)
	if _blinking >= 0.0:
		_blinking += delta
		if _blinking > 0.20:
			_blinking = -1.0
	_twitch -= delta
	if _twitch <= 0.0:
		_twitching = 0.42
		_twitch = _dice.randf_range(1.2, 3.8)
	_twitching = maxf(0.0, _twitching - delta)
	_flick -= delta
	if _flick <= 0.0:
		(_ear_right if _dice.randf() < 0.5 else _ear_left).speed += _dice.randf_range(5.0, 8.0) * (1.0 if _dice.randf() < 0.7 else -1.0)
		_flick = _dice.randf_range(1.6, 4.5)
	if pose == &"idle" and not talking:
		_glancing = maxf(0.0, _glancing - delta)
		_glance -= delta
		if _glance <= 0.0:
			_glancing = 1.7
			_glance = _dice.randf_range(7.0, 13.0)


## Duruşun hedefleri. Yönler gövdenin eksenlerinde: x kendi soluna, y yukarı, z öne.
func _strike(which: StringName, t: float) -> void:
	_lean = 0.0
	_roll = sin(_time * 0.9) * 0.018
	_crouch = 0.0
	_nod = 0.0
	_tilt = sin(_time * 0.7 + 1.0) * 0.035
	_gaze = 1.0
	_hop = 0.0
	# Bir eli çantasında, öbüründe defteri
	_right = Vector3(-0.28, -0.76, 0.58)
	_left_arm = Vector3(0.12, -0.46 + 0.03 * sin(_time * 1.7), 0.88)
	_stretch = 1.0
	_book = 0.0
	_ears = 0.0
	_lids = 0.0
	_mouth = 0.0
	_beam = false
	match which:
		&"talk":
			_lean = 0.05
			_right = Vector3(-0.62 + 0.14 * sin(t * 3.1), -0.12 + 0.30 * sin(t * 4.7), 0.78)
			_left_arm = Vector3(0.30, -0.40 + 0.10 * sin(t * 3.9 + 1.0), 0.86)
			_tilt += 0.07 * sin(t * 1.9)
		&"point":
			_right = _toward_spot()
			_stretch = 1.32
			_lean = 0.07
			_ears = -0.12
			_left_arm = Vector3(0.42, -0.62, 0.66)
		&"cheer":
			# Hopladıkça kolları havada, gözleri kısık, ağzı açık
			var beat := t * TAU * 1.9
			_hop = maxf(0.0, sin(beat)) * 0.017
			_crouch = -0.05 if _hop > 0.0 else 0.10 * -sin(beat)
			_right = Vector3(-0.92, 0.40 + 0.22 * sin(beat), 0.42)
			_left_arm = Vector3(0.92, 0.40 + 0.22 * sin(beat), 0.42)
			_stretch = 1.40
			_book = 0.5
			_roll += 0.05 * sin(beat * 0.5)
			_ears = 0.22 * cos(beat)
			_mouth = 0.95
			_beam = true
			_gaze = 0.6
		&"wave":
			# Eli yanağının yanında, başının dışında sallanır.
			_right = Vector3(-0.92, 0.42 + 0.34 * sin(t * 11.0), 0.52)
			_stretch = 1.48
			_roll += 0.06
			_tilt += 0.14
			_mouth = 0.75 if t < 1.5 else 0.0
			_ears = 0.10
		&"think":
			# Eli çenesinde
			_right = Vector3(0.28, 0.33 + 0.03 * sin(t * 5.0), 0.90)
			_stretch = 1.34
			_left_arm = Vector3(-0.16, -0.62, 0.77)
			_tilt += 0.17
			_nod = -0.16
			_ears = 0.18
			_gaze = 0.35
			_roll += 0.03 * sin(t * 1.3)
		&"read":
			_left_arm = Vector3(-0.14, -0.16, 0.98)
			_book = 1.25
			_right = Vector3(0.20, -0.42, 0.89)
			_nod = 0.30
			_tilt = 0.06 * sin(t * 2.4)
			_lids = 0.06
			_gaze = 0.12
		&"peek":
			_lean = 0.34 + 0.03 * sin(t * 1.6)
			_roll = -0.16 + 0.02 * sin(t * 1.1)
			_tilt = 0.20 + 0.06 * sin(t * 0.8)
			_right = Vector3(-0.72, -0.20, 0.66)
			_ears = -0.10


## Konuşurken: başıyla söze vurgu yapar, duruşu ellerini zaten kullanmıyorsa elleriyle anlatır.
func _chat() -> void:
	# Heceler: hızlı açılıp kapanan ağız, arada küçük duraklar
	var talk := sin(_time * 21.0) * 0.5 + sin(_time * 13.3 + 0.7) * 0.4
	_mouth = clampf(0.45 + talk, 0.05, 1.0) if sin(_time * 2.3) > -0.82 else 0.0
	_nod += 0.055 * sin(_time * 7.1) + 0.04 * sin(_time * 4.3)
	_tilt += 0.045 * sin(_time * 2.9)
	if pose == &"idle":
		_right = Vector3(-0.60, -0.28 + 0.24 * sin(_time * 4.7), 0.78)
		_left_arm.y += 0.10 * sin(_time * 3.7)


func _toward_spot() -> Vector3:
	var shoulder: Vector3 = _rest[&"kol_sag"].origin
	var way := (_model.global_transform.affine_inverse() * _shown_spot() - shoulder).normalized()
	# Kol başın ve gövdenin içinden geçmez.
	way.x = minf(way.x, 0.35)
	way.z = maxf(way.z, 0.05)
	return way.normalized()


func _shown_spot() -> Vector3:
	return _spot if _spot.is_finite() else to_global(Vector3(0.8, 0.30, 0.8))


## Bakılan yerin yönü (sola +) ve yüksekliği (aşağı +), Fındık'ın kendi eksenlerinde.
func _angles_to(point: Vector3) -> Vector2:
	var way := to_local(point) - Vector3.UP * EYES
	return Vector2(atan2(way.x, way.z), -atan2(way.y, maxf(Vector2(way.x, way.z).length(), 0.02)))


func _animate(delta: float) -> void:
	var look := Vector2(0.0, 0.0) if _target == Vector3.INF else _angles_to(_target)
	if pose == &"point":
		_face_spot(look.x)
		# Bir gösterdiği yere, bir dinleyene bakar.
		if fmod(_pose_time, 2.6) < 1.3:
			look = _angles_to(_shown_spot())
	elif head_only:
		_heading = 0.0
	elif absf(angle_difference(_heading, look.x)) > 0.30:
		_heading = look.x
	# Gövde en kısa yandan döner.
	_yaw.at = _heading - angle_difference(_yaw.at, _heading)
	_yaw.follow(_heading, delta)
	_model.rotation.y = _yaw.at

	var breath := sin(_time * 2.4)
	var lift := _hop
	var flat := _squash.follow(_crouch, delta) - 0.012 * breath
	var body: Node3D = _parts[&"govde"]
	var stance: Transform3D = _rest[&"govde"]
	body.transform = Transform3D(Basis.from_euler(Vector3(_body_lean.follow(_lean, delta), 0.0, _body_roll.follow(_roll, delta))) \
			* Basis.from_scale(Vector3(1.0 + flat * 0.45, 1.0 - flat, 1.0 + flat * 0.45)), stance.origin + Vector3.UP * lift)
	_plant_feet(body.transform, lift)

	var turn := clampf(angle_difference(_yaw.at, look.x), -NECK, NECK) * _gaze
	var nod := clampf(look.y, -NECK_TILT, NECK_TILT) * _gaze + _nod - _body_lean.at * 0.7
	_place(&"bas", Vector3(_head_nod.follow(nod, delta), _head_turn.follow(turn, delta), _head_tilt.follow(_tilt - _body_roll.at * 0.6, delta)),
			Vector3.UP * (0.0006 * breath))
	_move_face(delta)

	var loose := clampf(_squash.speed * 0.05, -0.3, 0.3)
	_place(&"kulak_sag", Vector3(_ear_right.follow(_ears + loose, delta), 0.0, 0.03 * breath))
	_place(&"kulak_sol", Vector3(_ear_left.follow(_ears + loose, delta), 0.0, -0.03 * breath))

	_reach.follow(_stretch - 1.0, delta)
	_aim_arm(&"kol_sag", _arm_right.follow(_right, delta), 1.0 + _reach.at)
	_aim_arm(&"kol_sol", _arm_left.follow(_left_arm, delta), 1.0)
	_place(&"defter", Vector3(_page.follow(_book, delta), 0.0, 0.0))

	# Kuyruğun ucu dibini geriden izler.
	var sway := 0.30 * sin(_time * 1.5) - 0.12 * _yaw.speed + (0.35 * sin(_time * 7.0) if _beam else 0.0)
	_tail.follow(sway, delta)
	_tail_tip.follow(_tail.at * 1.5 + 0.18 * sin(_time * 2.3 + 1.0), delta)
	_place(&"kuyruk", Vector3(0.05 * sin(_time * 1.1), _tail.at, 0.0))
	_place(&"kuyruk_uc", Vector3(0.0, _tail_tip.at * 0.7, _tail_tip.at * 0.5))
	_sway_clothes(delta)


func _sway_clothes(delta: float) -> void:
	var ahead := clampf(-0.055 * (_head_nod.speed + _body_lean.speed - _squash.speed), -0.55, 0.55)
	var across := clampf(-0.060 * (_head_tilt.speed + _body_roll.speed) - 0.030 * (_head_turn.speed + _yaw.speed), -0.55, 0.55)
	for i in _dangling.size():
		_dangling[i].follow(ahead + 0.030 * sin(_time * 1.7 + i), across + 0.035 * sin(_time * 1.3 + i * 2.0), delta)
	# Kanatlar sevinirken hızlı hızlı, durduğu yerde ara sıra çırpılır.
	var beat := sin(_time * 38.0) * (1.0 if _beam or _hop > 0.0 else smoothstep(0.80, 0.95, sin(_time * 0.9)))
	for i in _wings.size():
		_wings[i].part.transform = _wings[i].rest * Transform3D(Basis(Vector3.UP, (0.10 + 0.45 * beat) * (1.0 if i % 2 == 0 else -1.0)), Vector3.ZERO)


## Gösterirken gövdesini, nokta sağ kolunun önünde kalacak kadar çevirir; dinleyene de büsbütün sırtını dönmez.
func _face_spot(listener: float) -> void:
	var way := _angles_to(_shown_spot()).x
	_heading = way + clampf(angle_difference(way, listener), 0.30, 1.20)


## Gövde eğilse de ayakları yerdedir; dönerken minik adımlar atar, zıplarken gövdeyle kalkar.
func _plant_feet(body: Transform3D, lift: float) -> void:
	var stepping := clampf(absf(_yaw.speed) - 0.25, 0.0, 1.0)
	var number := 0
	for name: StringName in [&"ayak_sag", &"ayak_sol"]:
		var foot: Transform3D = _rest[&"govde"] * (_rest[name] as Transform3D)
		var step := maxf(0.0, sin(_time * 17.0 + number * PI)) * stepping
		foot.origin.y += lift + step * 0.0045
		foot.basis = foot.basis * Basis(Vector3.RIGHT, step * 0.25 + minf(lift * 22.0, 0.45))
		_parts[name].transform = body.affine_inverse() * foot
		number += 1


func _move_face(delta: float) -> void:
	var closed := _lids
	if _blinking >= 0.0:
		closed = maxf(closed, sin(clampf(_blinking / 0.20, 0.0, 1.0) * PI))
	# Kısık gözler ancak kapaklar inince görünür; geçiş göz kırpma gibi olur.
	if _beam != _beaming and _blinking < 0.0:
		_blinking = 0.0
	if _beam != _beaming and _blinking >= 0.09:
		_beaming = _beam
	for side: String in ["sag", "sol"]:
		var lid: Node3D = _parts[StringName("kapak_" + side)]
		lid.basis = (_rest[StringName("kapak_" + side)] as Transform3D).basis * Basis(Vector3.RIGHT, LID_OPEN * (1.0 - closed))
		lid.visible = not _beaming
		_parts[StringName("gulus_" + side)].visible = _beaming
	var wiggle := sin(_time * 46.0) * minf(_twitching * 5.0, 1.0)
	_place(&"burun", Vector3(0.05 * wiggle, 0.0, 0.045 * sin(_time * 39.0) * minf(_twitching * 5.0, 1.0)), Vector3.UP * (0.0004 * absf(wiggle)))
	var open := clampf(_lip.follow(_mouth, delta), 0.0, 1.15)
	var mouth: Node3D = _parts[&"agiz"]
	mouth.visible = open > 0.07
	mouth.scale = Vector3(lerpf(0.72, 1.0, open), maxf(open, 0.05), maxf(open, 0.05))


func _place(name: StringName, turn: Vector3, shift := Vector3.ZERO) -> void:
	var rest: Transform3D = _rest[name]
	(_parts[name] as Node3D).transform = Transform3D(rest.basis * Basis.from_euler(turn), rest.origin + shift)


## Kol modelde düz aşağı sarkar.
func _aim_arm(name: StringName, way: Vector3, long: float) -> void:
	var turn := Basis(Quaternion(Vector3.DOWN, way)) if way.y < 0.999 else Basis(Vector3.RIGHT, PI)
	(_parts[name] as Node3D).transform = Transform3D(turn * Basis.from_scale(Vector3(1.0, long, 1.0)), (_rest[name] as Transform3D).origin)


# --- Tüy ---

## Parçanın tüylü yüzeyini katman katman çizilen kopyasıyla değiştirir (kedinin patisindeki Fur gibi). Tüyü yoksa null.
func _grow_fur(part: MeshInstance3D) -> MultiMeshInstance3D:
	var split := _split(part.mesh as ArrayMesh)
	if split.is_empty():
		return null
	part.mesh = split[0]
	var fur := MultiMeshInstance3D.new()
	fur.multimesh = split[1]
	fur.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	fur.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
	fur.extra_cull_margin = 0.01
	part.add_child(fur)
	# Gölgeyi bütün katmanlar değil, yalnızca derisi düşürür.
	var shade := MeshInstance3D.new()
	shade.mesh = fur.multimesh.mesh
	shade.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
	shade.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
	part.add_child(shade)
	return fur


## Tüyün o renkteki malzemesi; kendi renginde modelinki kalır. Aynı renkteki bütün Fındık'lar aynısını kullanır.
static func _dyed(id: StringName) -> ShaderMaterial:
	if id == FindikLook.first_coat():
		return null
	if not _dyes.has(id):
		var paint := ShaderMaterial.new()
		paint.shader = FUR_SHADER
		paint.set_shader_parameter(&"layers", float(FUR_LAYERS))
		paint.set_shader_parameter(&"dye", FindikLook.COATS[id][1])
		paint.set_shader_parameter(&"dyed", 1.0)
		_dyes[id] = paint
	return _dyes[id]


## Modeli tüylü yüzeyinden ayırır: [geri kalanı ya da null, tüyün katmanları]. Tüyü yoksa boş. Evdeki bütün Fındık'lar aynı
## kopyayı kullanır; kopya modelin kendisinde saklanır.
static func _split(mesh: ArrayMesh) -> Array:
	if mesh.has_meta(&"fur"):
		return mesh.get_meta(&"fur")
	var place := -1
	for i in mesh.get_surface_count():
		if mesh.surface_get_name(i) == FUR or mesh.surface_get_material(i).resource_name == FUR:
			place = i
	if place < 0:
		return []
	var rest: ArrayMesh = mesh.duplicate()
	rest.shadow_mesh = null
	rest.surface_remove(place)
	var skin: ArrayMesh = mesh.duplicate()
	skin.shadow_mesh = null
	for i in range(skin.get_surface_count() - 1, -1, -1):
		if i != place:
			skin.surface_remove(i)
	var paint := ShaderMaterial.new()
	paint.shader = FUR_SHADER
	paint.set_shader_parameter(&"layers", float(FUR_LAYERS))
	skin.surface_set_material(0, paint)
	var layers := MultiMesh.new()
	layers.transform_format = MultiMesh.TRANSFORM_3D
	layers.mesh = skin
	layers.instance_count = FUR_LAYERS + 1
	for i in layers.instance_count:
		layers.set_instance_transform(i, Transform3D.IDENTITY)
	var made := [rest if rest.get_surface_count() > 0 else null, layers]
	mesh.set_meta(&"fur", made)
	return made
