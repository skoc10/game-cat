class_name NineBody
extends Node3D
## Evdeki kişinin (Pamuk Nine ya da Mina) bedeni: hareketleri, yüzü, bakışı, kıyafeti ve ellerindeki takma yerleri.
##
## Her hareket, saniyeye bakıp bir duruş (Pose) kuran küçük bir işlevdir. Eller ve ayaklar gidecekleri yere konur,
## kol ve bacak açıları oradan hesaplanır. Duruşlar arasında dörtgensel (slerp) yumuşatmayla geçilir.
## Model -Z yönüne bakar; kökü iki ayağın arasında zemindedir. Otururken kök kalçanın altındaki zemindir,
## sleep hareketinde ise yatağın üstündeki orta noktadır (baş +Z, ayak -Z).
## İki model aynı kemikleri taşır. Hareketler Nine'nin ölçülerine göre yazılmıştır; PEOPLE bunları kişiye uydurur.

signal stepped
signal finished(action: StringName)

## Süregelen hareketler; değeri oturarak yapılıp yapılmadığıdır.
const LOOPS: Dictionary[StringName, bool] = {
	&"idle": false, &"walk": false, &"run": false, &"chase": false, &"knit": true, &"doze": true, &"think": true,
	&"cook": false, &"wipe": false, &"sweep": false, &"sleep": false, &"carry": false, &"look_around": false, &"phone": false,
}
## speed ile adım atılan hareketler.
const MOVING: Array[StringName] = [&"walk", &"run", &"chase", &"carry"]
## Tek seferlik hareketler ve süreleri (saniye).
const ONCES: Dictionary[StringName, float] = {
	&"startled": 1.15, &"grab": 1.5, &"swing": 0.95, &"poke": 1.4, &"pet": 2.6, &"scratch_head": 2.4, &"wave": 1.9, &"stomp": 1.1, &"clap": 1.7,
}
## Hareketin kendi yüzü; yazılmayanlarda mood geçerlidir.
const ACTION_MOODS: Dictionary[StringName, StringName] = {
	&"doze": &"asleep", &"sleep": &"asleep", &"startled": &"surprised", &"scratch_head": &"confused", &"wave": &"happy", &"clap": &"happy",
	&"pet": &"loving", &"grab": &"loving", &"stomp": &"angry", &"swing": &"angry", &"poke": &"angry",
}
## Yüz ayarları: ağız biçimleri, kaşların yüksekliği (m), iç uçlarının inmesi (derece), farkı ve üst kapağın inmesi (derece).
const MOODS: Dictionary[StringName, Dictionary] = {
	&"calm": {"smile": 0.60, "lid": 7.0},
	&"happy": {"smile": 1.0, "open": 0.24, "brow": 0.004, "tilt": -3.0, "lid": 9.0},
	&"curious": {"smile": 0.15, "round": 0.25, "brow": 0.007, "tilt": -4.0, "skew": 0.45, "lid": -3.0},
	&"angry": {"frown": 1.0, "brow": -0.010, "tilt": 36.0, "lid": 10.0},
	&"surprised": {"round": 1.0, "brow": 0.013, "tilt": -5.0, "lid": -14.0},
	&"sleepy": {"smile": 0.15, "brow": 0.003, "tilt": -7.0, "lid": 42.0},
	&"asleep": {"smile": 0.35, "brow": -0.001, "tilt": -6.0, "lid": 90.0},
	&"loving": {"smile": 1.0, "open": 0.18, "brow": 0.006, "tilt": -6.0, "lid": -5.0},
	&"confused": {"frown": 0.35, "round": 0.10, "brow": 0.004, "tilt": -3.0, "skew": 1.0, "lid": 3.0},
	&"laughing": {"smile": 1.0, "open": 0.62, "brow": 0.007, "tilt": -5.0, "lid": 90.0, "joy": 1.0},
}
const MOUTH: Array[StringName] = [&"smile", &"open", &"round", &"frown"]

## Kemikler; _r ile biten çiftin solu bir sonrakidir.
enum { ROOT, HIPS, SKIRT, SPINE, CHEST, NECK, HEAD, SHOULDER, ARM = 9, FORE = 11, HAND = 13, FINGERS = 15, TIPS = 17, THUMB = 19,
	INDEX = 21, INDEX_TIP = 23, THIGH = 25, SHIN = 27, FOOT = 29, EYE = 31, LID = 33, BROW = 35 }
const BONES: Array[StringName] = [
	&"root", &"hips", &"skirt", &"spine", &"chest", &"neck", &"head", &"shoulder_r", &"shoulder_l", &"upper_arm_r", &"upper_arm_l",
	&"forearm_r", &"forearm_l", &"hand_r", &"hand_l", &"fingers_r", &"fingers_l", &"tips_r", &"tips_l", &"thumb_r", &"thumb_l",
	&"index_r", &"index_l", &"index_tip_r", &"index_tip_l",
	&"thigh_r", &"thigh_l", &"shin_r", &"shin_l", &"foot_r", &"foot_l", &"eye_r", &"eye_l", &"lid_r", &"lid_l", &"brow_r", &"brow_l",
]

const FABRIC := preload("res://game/nine/dress.gdshader")
const EYE_PAINT := preload("res://game/nine/eye.gdshader")
## Geçişin süresi (saniye); oturup kalkmak ve yatmak biraz uzun sürer.
const BLEND := 0.25
const BLEND_SEAT := 0.45
## Süpürgenin boyu ve sağ elin sapın ucuna uzaklığı; süpürge ele bu payla takılır.
const BROOM_LONG := 1.300
const BROOM_GRIP := 0.270
const FORWARD := Vector3.FORWARD
## Bileğin tabandan yüksekliği, parmak ucunun ve topuğun bileğe uzaklığı.
const ANKLE := 0.085
const TOE := 0.155
const HEEL := 0.075
## Otururken kalça ekleminin oturulan yerden yüksekliği.
const SEAT_TO_HIP := 0.100
## Avuçta tutulan şeyin bileğe göre yeri: parmaklara doğru, avuç içine doğru.
const GRIP := Vector2(0.062, 0.031)
## Kişiye göre değişenler:
## eyes: iki gözün ortasının baş kemiğine göre yeri.
## lid_axis, lid_closed: üst kapağın menteşesi (sağ göz) ve kapanma açısı; modeli üreten betikteki LID_* ile aynıdır.
## lid_smile: gülünce kapanma açısından eksilen; lid: MOODS'taki kapak açılarının çarpanı ve her zaman eklenen pay (derece).
## hair: saçın en koyu köşe rengi (dress.gdshader).
## bed: yatakta gövdenin ortasına gelen yükseklik; bed_hip: yatarken kalça ekleminin yataktan yüksekliği.
## slim: karnın Nine'ninkinden ne kadar içeride olduğu (m); göbeğin önünde kavuşan eller bu kadar yaklaşır.
## from, to: ellerin gideceği yerler Nine'nin gövdesine göre yazılıdır; başkasında bu yükseklikler kendi eklemlerine taşınır.
## young: genç duruşun payı. 0 iken hafif kambur ve ağır, 1 iken dik, yaylı ve kıpır kıpır.
const PEOPLE: Dictionary[StringName, Dictionary] = {
	&"nine": {
		model = "res://assets/nine/nine.glb", eyes = Vector3(0.0, 0.151, -0.110), bed = 0.75, bed_hip = 0.118, slim = 0.0, young = 0.0,
		lid_axis = Vector3(0.936, -0.082, -0.342), lid_closed = 81.0, lid_smile = 13.0, lid = Vector2(1.0, 0.0), hair = Vector3(0.58, 0.546, 0.58),
	},
	&"mina": {
		model = "res://assets/nine/kiz.glb", eyes = Vector3(0.0, 0.1115, -0.119), bed = 0.785, bed_hip = 0.066, slim = 0.034, young = 1.0,
		lid_axis = Vector3(0.9986, -0.0523, 0.0), lid_closed = 54.0, lid_smile = 0.0, lid = Vector2(0.76, 4.5), hair = Vector3(0.31, 0.09, 0.137),
		from = [0.0, 0.392, 0.700, 0.785, 0.885, 0.968, 1.083, 1.234, 1.500], to = [0.0, 0.447, 0.798, 0.893, 1.005, 1.098, 1.200, 1.312, 1.570],
	},
}
## Tek seferlik harekette Mina'nın yüzü; gözleri gülünce kapanır.
const YOUNG_MOODS: Dictionary[StringName, StringName] = {&"clap": &"laughing", &"wave": &"laughing"}
## Kapak açıkken üst kirpik çizgisinin göz ortasından yüksekliği (derece) ve kapağın yarıçapı; eye.gdshader gölgeyi buna göre indirir.
const LASH_ANGLE := 32.7
const LASH_RADIUS := 0.0631
## Mina'nın pantolonunda yan dikişin yeri (kumaş boyunca, m), paça dikişinin yüksekliği ve dikişin görünürlüğü.
const SEAM := Vector3(0.2127, -0.700, 1.0)


## Bir an için bütün bedenin durumu.
class Pose:
	var turns: Array[Quaternion] = []
	var hips := Vector3.ZERO
	var feet: Array[Vector3] = [Vector3.ZERO, Vector3.ZERO]
	var soles: Array[Quaternion] = [Quaternion.IDENTITY, Quaternion.IDENTITY]
	var knees: Array[Vector3] = [Vector3.FORWARD, Vector3.FORWARD]
	var grips: Array[float] = [0.25, 0.25]
	## Sağ işaret parmağının, el yumukken bile düz kalma payı.
	var point := 0.0
	var sit := 0.0
	var lift := 0.0
	var lie := 0.0
	## Bakışın look_target'a uyma payı.
	var gaze := 1.0

	func _init() -> void:
		turns.resize(BONES.size())
		clear()

	func clear() -> void:
		turns.fill(Quaternion.IDENTITY)
		hips = Vector3.ZERO
		for i in 2:
			soles[i] = Quaternion.IDENTITY
			knees[i] = Vector3.FORWARD
			grips[i] = 0.25
		point = 0.0
		sit = 0.0
		lift = 0.0
		lie = 0.0
		gaze = 1.0

	func blend(a: Pose, b: Pose, k: float) -> void:
		for i in turns.size():
			turns[i] = a.turns[i].slerp(b.turns[i], k)
		hips = a.hips.lerp(b.hips, k)
		for i in 2:
			feet[i] = a.feet[i].lerp(b.feet[i], k)
			soles[i] = a.soles[i].slerp(b.soles[i], k)
			knees[i] = a.knees[i].slerp(b.knees[i], k)
			grips[i] = lerpf(a.grips[i], b.grips[i], k)
		point = lerpf(a.point, b.point, k)
		sit = lerpf(a.sit, b.sit, k)
		lift = lerpf(a.lift, b.lift, k)
		lie = lerpf(a.lie, b.lie, k)
		gaze = lerpf(a.gaze, b.gaze, k)


## Kim olduğu (NineLook.WHO). Değişince beden yeniden kurulur; ellerdeki eşya yeni ellere geçer.
var who: StringName = &"nine":
	set(value):
		if value == who:
			return
		who = value
		if _skeleton:
			_build()
## Kıyafetin NineLook.OUTFITS içindeki sırası.
var outfit := 0:
	set(value):
		outfit = value
		if _skeleton:
			NineLook.dress(self, outfit, _lying)
## Süregelen hareket. Değiştirmek için play() kullanılır.
var action: StringName = &"idle"
## Yerdeki hız (m/s). Yürüyüş ve koşunun adımları bununla eşleşir.
var speed := 0.0
var mood: StringName = &"calm"
## Bakılacak yer (dünya konumu, Vector3) ya da null.
var look_target = null
var seat_height := 0.46
## grab sırasında ellerin uzandığı yerin yerden yüksekliği (kedinin bastığı yer). Ne kadar yüksekse o kadar az eğilir.
var reach_height := 0.0
## Gözlük kaçırılırsa kapatılır. Mina'da aynı işi kâkülünü tutan yıldız toka görür: düşünce kâkülü gözünün önüne iner.
var glasses := true:
	set(value):
		glasses = value
		if _skeleton:
			part("gozluk").visible = value
## knit hareketinde elde görünenler: Nine'nin şişleriyle örgüsü, Mina'nın el konsolu. Oyun kendi eşyasını takacaksa kapatılır.
var needles := true

var _index: PackedInt32Array = []
## Eklemlerin üst kemiğe göre ve kök uzayındaki durağan yerleri.
var _rest: PackedVector3Array = []
var _at: PackedVector3Array = []
## Kol ve bacak kemiklerinin durağan yön çerçevelerinin tersi.
var _limb_rest: Array[Basis] = []
var _hand_rest: Array[Basis] = []
var _grip_rest: PackedVector3Array = []
var _long: PackedFloat32Array = []

var _goal := Pose.new()
var _extra := Pose.new()
var _from := Pose.new()
var _shown := Pose.new()
var _blend := 1.0
var _blend_time := BLEND
var _clock := 0.0
var _time := 0.0
var _stride := 0.0
var _once: StringName = &""
var _once_time := 0.0
var _stomped := false
var _empty_handed := false
## Başı yastıkta; büyük şapkalar bu sırada başta durmaz.
var _lying := false
## Kucakta kedi olma payı; göğüs soketi bununla avuçların arasına geçer.
var _held := 0.0
## Süregelen hareketin bir anlığına yüzüne verdiği hâl; boşsa ACTION_MOODS ya da mood geçerlidir.
var _feeling: StringName = &""

var _face: Dictionary[String, float] = {"smile": 0.35, "open": 0.0, "round": 0.0, "frown": 0.0, "brow": 0.0, "tilt": 0.0, "skew": 0.0, "lid": 7.0, "joy": 0.0}
var _talk_left := 0.0
var _blink_in := 2.0
var _blink := 0.0
## Yumuşatılmış bakış yönü (kök uzayı) ve başın buna uyma payı. Yön köke göre tutulur: eğilirken başı geride kalmaz.
var _gaze := FORWARD
var _look_share := 0.0
var _eyes := Vector2.ZERO
var _glance := Vector2.ZERO
var _glance_in := 1.0

## PEOPLE içindeki kendi satırı ve genç duruşun payı.
var _me: Dictionary = PEOPLE[&"nine"]
var _young := 0.0
var _model: Node3D
var _skeleton: Skeleton3D
## Modelin düğümleri ve boyanan kumaşları, adlarıyla.
var _parts: Dictionary[String, MeshInstance3D] = {}
var _cloths: Dictionary[String, ShaderMaterial] = {}
## knit hareketinde elde duranlar.
var _knitting: Array[MeshInstance3D] = []
var _shapes: Array[Array] = []
var _sockets: Dictionary[StringName, Node3D] = {}
## Mina'nın sallanan saç tutamları: kemikleri, açıları (öne, yana) ve hızları.
var _locks: PackedInt32Array = []
var _lock_turns: Array[Vector2] = []
var _lock_speeds: Array[Vector2] = []
var _head_was := Vector3.ZERO
var _head_speed := Vector3.ZERO


func _ready() -> void:
	_blink_in = randf_range(1.0, 4.0)
	_clock = randf() * 20.0
	_build()


## Kişinin modelini kurar. Takma yerleri kişi değişince de aynı düğümlerdir, içindekilerle birlikte yeni ellere geçer.
func _build() -> void:
	for spot: Node3D in _sockets.values():
		spot.reparent(self, false)
	for thing in _knitting:
		thing.free()
	_knitting.clear()
	if _model:
		_model.free()
	_me = PEOPLE[who]
	_young = _me.young
	_model = (load(_me.model) as PackedScene).instantiate()
	_model.name = "Model"
	add_child(_model)
	_skeleton = _model.find_children("*", "Skeleton3D", true, false)[0]
	_read_skeleton()
	_paint_model()
	_make_sockets()
	_hand_out_knitting()
	NineLook.dress(self, outfit, _lying)
	glasses = glasses
	_eval(_goal)
	_shown.blend(_goal, _goal, 1.0)
	_from.blend(_goal, _goal, 1.0)
	_apply(0.0)


func _process(delta: float) -> void:
	_advance(delta)


# --- Dışarıdan kullanılanlar ---

## Süregelen harekete geçer. Tek seferlik bir hareket sürüyorsa o bitince görünür.
func play(name: StringName) -> void:
	if not LOOPS.has(name):
		push_error("NineBody: '%s' diye bir hareket yok" % name)
		return
	if name == action:
		return
	var far := LOOPS[name] != LOOPS[action] or &"sleep" in [name, action]
	action = name
	_time = 0.0
	_start_blend(BLEND_SEAT if far else BLEND)


## Tek seferlik hareket. Bitince önceki harekete döner ve finished yayar; yarıda kesilen hareket finished yaymaz.
func once(name: StringName) -> void:
	if not ONCES.has(name):
		push_error("NineBody: '%s' diye tek seferlik bir hareket yok" % name)
		return
	_once = name
	_once_time = 0.0
	_stomped = false
	_start_blend(0.14)


## Modelin bir düğümü: "gozluk", "sal", "kapuson"...
func part(name: String) -> MeshInstance3D:
	return _parts[name]


## Kıyafetin boyadığı kumaş; aynı kumaştan bütün parçalar tek malzemeyi paylaşır.
func cloth(name: String) -> ShaderMaterial:
	return _cloths[name]


## Gözlük kaçırılınca ya da geri verilince.
func wear_glasses(on: bool) -> void:
	glasses = on


## Ağız verilen süre boyunca mırıldanır.
func talk(seconds: float) -> void:
	_talk_left = maxf(_talk_left, seconds)


## Resim çektirir: verilen süreyi bir anda geçirir, o arada göz kırpmaz.
func pose_for_picture(seconds := 0.7) -> void:
	for i in ceili(seconds / 0.05):
		_blink_in = 9.0
		_advance(0.05)


## Eşya takılacak düğüm: right_hand, left_hand, lap, chest, head.
##
## El düğümlerinin başlangıcı avucun içidir; -Y başparmak yanı, yani tutulan aletin iş gören ucudur, -Z parmakların yönüdür.
## Süpürge Vector3(0, BROOM_GRIP, 0) kaydırılarak, tahta kaşık X ekseninde -90 derece döndürülerek takılır.
## lap ve chest bedene göre dik durur (Y yukarı, -Z ileri), head iki gözün ortasıdır.
## carry ve grab sırasında chest, kucaktaki kedinin göz hizasıdır: yerden ellerle birlikte kalkar, Nine'nin yüzüne hiç girmez.
func socket(name: StringName) -> Node3D:
	return _sockets[name]


# --- Kurulum ---

func _read_skeleton() -> void:
	for list: Variant in [_index, _rest, _at, _hand_rest, _grip_rest, _shapes, _locks, _lock_turns, _lock_speeds]:
		list.clear()
	for name in BONES:
		var bone := _skeleton.find_bone(name)
		assert(bone >= 0, "%s modelinde %s kemiği yok" % [who, name])
		_index.append(bone)
		_rest.append(_skeleton.get_bone_rest(bone).origin)
		_at.append(_skeleton.get_bone_global_rest(bone).origin)
	_limb_rest.resize(BONES.size())
	_long.resize(BONES.size())
	for side in 2:
		for limb: Array in [[ARM, FORE, HAND], [THIGH, SHIN, FOOT]]:
			var first := _at[limb[1] + side] - _at[limb[0] + side]
			var second := _at[limb[2] + side] - _at[limb[1] + side]
			var normal := first.cross(second).normalized()
			_long[limb[0] + side] = first.length()
			_long[limb[1] + side] = second.length()
			_limb_rest[limb[0] + side] = _frame(first.normalized(), normal).transposed()
			_limb_rest[limb[1] + side] = _frame(second.normalized(), normal).transposed()
		var fingers := (_at[FINGERS + side] - _at[HAND + side]).normalized()
		var thumb := (FORWARD - fingers * FORWARD.dot(fingers)).normalized()
		_hand_rest.append(_frame(fingers, thumb))
		_grip_rest.append(fingers * GRIP.x + _palm(side, fingers, thumb) * GRIP.y)
	for mesh: MeshInstance3D in _skeleton.find_children("*", "MeshInstance3D", true, false):
		mesh.gi_mode = GeometryInstance3D.GI_MODE_DYNAMIC
		# Kol kaldırınca ya da oturunca gövde, modelin durağan kutusundan taşar.
		mesh.extra_cull_margin = 0.6
		for i in mesh.get_blend_shape_count():
			_shapes.append([mesh, i, StringName(mesh.mesh.get_blend_shape_name(i))])
	for name: String in ["lock_r", "lock_l", "lock_b"]:
		var lock := _skeleton.find_bone(name)
		if lock >= 0:
			_locks.append(lock)
			_lock_turns.append(Vector2.ZERO)
			_lock_speeds.append(Vector2.ZERO)


## Köşe renkli düz malzemelerin yerine kumaş ve göz gölgelendiricileri; göz ışıltısı gölgede de parlar.
func _paint_model() -> void:
	_parts.clear()
	_cloths.clear()
	for mesh: MeshInstance3D in _model.find_children("*", "MeshInstance3D", true, false):
		_parts[String(mesh.name)] = mesh
		for surface in mesh.mesh.get_surface_count():
			var paint: BaseMaterial3D = mesh.mesh.surface_get_material(surface)
			paint.vertex_color_use_as_albedo = true
			match paint.resource_name:
				"nine_elbise", "nine_ust", "nine_onluk", "nine_sal", "nine_sac", "nine_kumas", "nine_orgu", "kiz_kapuson", "kiz_salopet", "kiz_corap", "kiz_terlik", "kiz_ic":
					mesh.set_surface_override_material(surface, _fabric(paint.resource_name))
				"kiz_iris", "kiz_goz":
					mesh.set_surface_override_material(surface, _eye(paint.resource_name))
				"nine_cam":
					# Camın kendi rengi yok, yalnızca yansıması görünür; gözler bulanmaz.
					var lens: BaseMaterial3D = paint.duplicate()
					lens.vertex_color_use_as_albedo = false
					lens.albedo_color = Color.BLACK
					lens.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
					lens.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
					lens.metallic_specular = 0.05
					mesh.set_surface_override_material(surface, lens)
				"nine_inci":
					var pearl: BaseMaterial3D = paint.duplicate()
					pearl.emission_enabled = true
					pearl.emission = Color(0.42, 0.41, 0.40)
					mesh.set_surface_override_material(surface, RoomLight.adapt(pearl))
				"nine_ten":
					var skin: BaseMaterial3D = paint.duplicate()
					# Loş köşede de sıcak ve güler yüzlü kalsın.
					skin.emission_enabled = true
					skin.emission = Color(0.95, 0.72, 0.60)
					skin.emission_energy_multiplier = 0.20
					skin.metallic_specular = 0.25
					mesh.set_surface_override_material(surface, RoomLight.adapt(skin))
				_:
					if RoomLight.is_needed():
						mesh.set_surface_override_material(surface, RoomLight.adapt(paint))


func _fabric(name: String) -> ShaderMaterial:
	if _cloths.has(name):
		return _cloths[name]
	var fabric := ShaderMaterial.new()
	fabric.resource_name = name
	fabric.shader = FABRIC
	match name:
		"nine_sac":
			fabric.set_shader_parameter(&"pattern", NineLook.HAIR)
			fabric.set_shader_parameter(&"darkest", _me.hair)
		"nine_orgu":
			fabric.set_shader_parameter(&"pattern", NineLook.KNIT)
			fabric.set_shader_parameter(&"spacing", 0.0105)
		"kiz_salopet":
			fabric.set_shader_parameter(&"creases", 1.0)
			fabric.set_shader_parameter(&"seam", SEAM)
	_cloths[name] = fabric
	return fabric


## Mina'nın irisi ve göz akı; kirpiğin gölgesi kapakla birlikte iner (_make_face).
func _eye(name: String) -> ShaderMaterial:
	if not _cloths.has(name):
		var made := ShaderMaterial.new()
		made.resource_name = name
		made.shader = EYE_PAINT
		made.set_shader_parameter(&"part", 1 if name == "kiz_iris" else 0)
		_cloths[name] = made
	return _cloths[name]


func _make_sockets() -> void:
	for side in 2:
		var fingers := _hand_rest[side].x
		var thumb := _hand_rest[side].y
		var frame := Basis(fingers.cross(thumb) * -1.0, -thumb, -fingers)
		frame.x = frame.y.cross(frame.z)
		_add_socket([&"right_hand", &"left_hand"][side], HAND + side, Transform3D(frame, _grip_rest[side]))
	_add_socket(&"lap", HIPS, Transform3D(Basis.IDENTITY, Vector3(0.0, 0.050, -0.190)))
	if not _sockets.has(&"chest"):
		var chest := Node3D.new()
		chest.name = "Chest"
		chest.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
		add_child(chest)
		_sockets[&"chest"] = chest
	_add_socket(&"head", HEAD, Transform3D(Basis.IDENTITY, _me.eyes))


func _add_socket(name: StringName, bone: int, place: Transform3D) -> void:
	var holder := BoneAttachment3D.new()
	holder.name = String(name).to_pascal_case()
	holder.bone_name = BONES[bone]
	# Kemikler ekran karesinde oynar; fizik ara değerlemesi eşyayı elin gerisinde bırakırdı.
	holder.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	_skeleton.add_child(holder)
	if _sockets.has(name):
		_sockets[name].reparent(holder, false)
	else:
		_sockets[name] = Node3D.new()
		_sockets[name].name = "Spot"
		holder.add_child(_sockets[name])
	_sockets[name].transform = place


## Nine'nin şişlerini ellerine verir; örgü sol şişten sarkar ama dik durur, bu yüzden her karede yerine konur. Mina'nın
## konsolu da iki avucun arasında durduğu için her karede yerleşir.
func _hand_out_knitting() -> void:
	if who == &"mina":
		_knitting = [part("konsol")]
	else:
		_knitting = [part("sis"), part("sis").duplicate(), part("orgu")]
		_knitting[0].reparent(_sockets[&"right_hand"], false)
		_sockets[&"left_hand"].add_child(_knitting[1])
	_knitting[-1].reparent(self, false)
	for mesh in _knitting:
		mesh.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
		mesh.gi_mode = GeometryInstance3D.GI_MODE_DYNAMIC
		mesh.visible = false


## Göğüs soketi kemiğe değil ellere bağlıdır: kedi önce ellerin uzandığı yerde durur, sonra avuçlarla birlikte kalkar.
func _move_chest_socket(delta: float) -> void:
	var grabs := _once == &"grab"
	_held = 1.0 if grabs else move_toward(_held, 1.0 if action == &"carry" else 0.0, delta * 3.0)
	var front := _place(_shown, CHEST) * Transform3D(Basis.IDENTITY, Vector3(0.0, 0.030, -0.275))
	if _held > 0.0:
		var eye := Vector3(0.0, 0.085, -0.060)
		for side in 2:
			eye += _skeleton.get_bone_global_pose(_index[HAND + side]) * _grip_rest[side] * 0.5
		if grabs:
			eye = Vector3(0.0, 0.220 + reach_height, -0.400).lerp(eye, smoothstep(0.42, 0.60, _once_time))
		front = front.interpolate_with(Transform3D(Basis.IDENTITY, eye), smoothstep(0.0, 1.0, _held))
	_sockets[&"chest"].transform = front


func _show_knitting() -> void:
	var shown := needles and action == &"knit" and _once.is_empty() and _blend > 0.6
	for mesh in _knitting:
		mesh.visible = shown
	if not shown:
		return
	var right := _skeleton.get_bone_global_pose(_index[HAND]) * _grip_rest[0]
	var left := _skeleton.get_bone_global_pose(_index[HAND + 1]) * _grip_rest[1]
	if who == &"nine":
		_knitting[-1].position = left
		return
	# Konsolun ekranı yüzüne dönüktür.
	var middle := (right + left) / 2.0
	var across := (right - left).normalized()
	var facing := (_place(_shown, HEAD) * (_me.eyes as Vector3) - middle).normalized()
	facing = (facing - across * facing.dot(across)).normalized()
	_knitting[-1].transform = Transform3D(Basis(across, facing.cross(across), facing), middle)


# --- Kare kare ---

func _start_blend(seconds: float) -> void:
	_from.blend(_shown, _shown, 1.0)
	_blend = 0.0
	_blend_time = seconds


func _advance(delta: float) -> void:
	_clock += delta
	_time += delta
	_walk_on(delta)
	if not _once.is_empty():
		if _once_time == 0.0:
			_empty_handed = not _sockets[&"right_hand"].get_children().any(_is_held)
		_once_time += delta
		if _once_time >= ONCES[_once]:
			var done := _once
			_once = &""
			_start_blend(BLEND)
			_eval(_goal)
			_mix(delta)
			_apply(delta)
			finished.emit(done)
			return
	_eval(_goal)
	_mix(delta)
	_apply(delta)


## Elin altındaki düğüm, oyunun eline verdiği ve görünen bir eşya mı?
func _is_held(thing: Node) -> bool:
	return thing is Node3D and thing.visible and not thing.is_queued_for_deletion() and not (thing is MeshInstance3D and thing in _knitting)


func _mix(delta: float) -> void:
	_blend = minf(1.0, _blend + delta / _blend_time)
	_shown.blend(_from, _goal, smoothstep(0.0, 1.0, _blend))


func _eval(p: Pose) -> void:
	p.clear()
	_feeling = &""
	if _once.is_empty():
		call("_" + action, p, _time)
		return
	if LOOPS[action]:
		_seat(p)
	elif action == &"sleep":
		_sleep(p, _time)
	else:
		_idle(p, _clock)
	call("_" + _once, p, _once_time)
	if action in MOVING and speed > 0.05:
		# Yürürken yapılan harekette bacaklar yürümeyi sürdürür.
		var k := smoothstep(0.05, 0.35, speed)
		_extra.clear()
		(_run_cycle if _runs() else _walk_cycle).call(_extra)
		for side in 2:
			p.feet[side] = p.feet[side].lerp(_extra.feet[side], k)
			p.soles[side] = p.soles[side].slerp(_extra.soles[side], k)


## Adım döngüsünü alınan yola göre ilerletir ve ayak yere değince haber verir.
func _walk_on(delta: float) -> void:
	if action not in MOVING:
		return
	var before := _stride
	_stride += speed * delta / _stride_length()
	if floori(_stride * 2.0) != floori(before * 2.0):
		stepped.emit()
	_stride = fposmod(_stride, 1.0)


func _runs() -> bool:
	return action == &"run" or action == &"chase"


## Bir tam döngüde (iki adım) alınan yol.
func _stride_length() -> float:
	if _runs():
		return clampf(0.46 + 0.20 * speed, 0.60, 1.00)
	return clampf(0.32 + 0.32 * speed, 0.40, 0.95)


# --- Duruş kurma yardımcıları ---

## Derece cinsinden: öne eğilme, sola yatma, sola dönme.
static func _tilt(forward: float, left := 0.0, turn := 0.0) -> Quaternion:
	return Quaternion.from_euler(Vector3(-forward, turn, left) * PI / 180.0)


static func _frame(a: Vector3, b: Vector3) -> Basis:
	return Basis(a, b, a.cross(b))


static func _side(side: int) -> float:
	return 1.0 - 2.0 * side


## Elin avuç içinin baktığı yön.
static func _palm(side: int, fingers: Vector3, thumb: Vector3) -> Vector3:
	return thumb.cross(fingers) * _side(side)


## a ile b arasında yükselen, c ile d arasında inen eğri.
static func _hold(t: float, a: float, b: float, c: float, d: float) -> float:
	return smoothstep(a, b, t) * (1.0 - smoothstep(c, d, t))


## Kemiğin bu duruşta kök uzayındaki yeri (yalnızca gövde kemikleri).
func _place(p: Pose, bone: int) -> Transform3D:
	if bone == ROOT:
		return Transform3D.IDENTITY
	if bone == HIPS:
		return Transform3D(Basis(p.turns[HIPS]), _at[HIPS] + p.hips)
	var parent := SPINE
	match bone:
		SPINE, SKIRT:
			parent = HIPS
		NECK, SHOULDER, SHOULDER + 1:
			parent = CHEST
		HEAD:
			parent = NECK
	return _place(p, parent) * Transform3D(Basis(p.turns[bone]), _rest[bone])


## Durağan modelde point olan yerin, kemikle birlikte gittiği yer.
func _on(p: Pose, bone: int, point: Vector3) -> Vector3:
	return _place(p, bone) * (_fit(point) - _at[bone])


## Nine'nin durağan modelinde point olan yer bu kişinin modelinde neresi? Yükseklik eklemden ekleme oranlanır.
func _fit(point: Vector3) -> Vector3:
	if not _me.has("from"):
		return point
	var from: Array = _me.from
	var i := 1
	while i < from.size() - 1 and point.y > from[i]:
		i += 1
	return Vector3(point.x * 0.96, remap(point.y, from[i - 1], from[i], _me.to[i - 1], _me.to[i]), point.z * 0.96)


## Ayakları zemine koyar. pitch artıysa topuk, eksiyse parmak ucu kalkar; tabanın en alçak yeri height olur.
func _foot(p: Pose, side: int, ahead: float, height := 0.0, pitch := 0.0, wide := 0.084, out := 7.0) -> void:
	var a := deg_to_rad(absf(pitch))
	var reach := TOE if pitch > 0.0 else -HEEL
	var forward := ahead + reach - reach * cos(a) + ANKLE * sin(a) * signf(pitch)
	var up := height + ANKLE * cos(a) + absf(reach) * sin(a)
	p.feet[side] = Vector3(_side(side) * wide, up, -forward)
	p.soles[side] = _tilt(pitch, 0.0, -out * _side(side))
	p.knees[side] = Vector3(0.12 * _side(side), 0.0, -1.0).normalized()


func _stand(p: Pose) -> void:
	for side in 2:
		_foot(p, side, 0.0)


## Eli kavradığı yere götürür; space bu yerin hangi kemikle birlikte gittiğidir (ROOT: odadaki yeri, kişiye göre değişmez). fingers parmakların, thumb başparmağın,
## elbow dirseğin baktığı yöndür. Yumruk sıkılıyken (grip 0.7'den büyük) aletin yönü olan thumb, yoksa fingers aynen tutulur.
func _reach(p: Pose, side: int, space: int, point: Vector3, fingers: Vector3, thumb: Vector3, elbow: Vector3, grip := 0.25) -> void:
	var s := _side(side)
	var where := _place(p, space)
	var goal := where * ((point if space == ROOT else _fit(point)) - _at[space])
	var f := (where.basis * fingers).normalized()
	var t := (where.basis * thumb).normalized()
	if grip > 0.7:
		f = (f - t * f.dot(t)).normalized()
	else:
		t = (t - f * t.dot(f)).normalized()
	var hand := _frame(f, t) * _hand_rest[side].transposed()
	var wrist := goal - hand * _grip_rest[side]
	p.grips[side] = grip

	# Kol yukarı uzanırken omuz da kalkar.
	var chest := _place(p, CHEST)
	var from_shoulder := (chest * (_at[ARM + side] - _at[CHEST])).direction_to(wrist)
	var raised := clampf((chest.basis.inverse() * from_shoulder).y + 0.25, 0.0, 1.0)
	p.turns[SHOULDER + side] = p.turns[SHOULDER + side] * Quaternion(Vector3.BACK, s * raised * 0.46)
	var shoulder := chest * Transform3D(Basis(p.turns[SHOULDER + side]), _rest[SHOULDER + side])
	var start := shoulder * _rest[ARM + side]
	var frames := _bend(start, wrist, ARM + side, FORE + side, where.basis * elbow)
	var upper := frames[0]
	var fore := frames[1]
	# Bileğin dönüşü ön kolla paylaşılır, bilek burulmaz.
	var extra := (hand * fore.transposed()).get_rotation_quaternion()
	var along := (wrist - _elbow).normalized()
	var twist := 2.0 * atan2(Vector3(extra.x, extra.y, extra.z).dot(along), extra.w)
	fore = Basis(along, wrapf(twist, -PI, PI) * 0.55) * fore
	p.turns[ARM + side] = (shoulder.basis.transposed() * upper).get_rotation_quaternion()
	p.turns[FORE + side] = (upper.transposed() * fore).get_rotation_quaternion()
	p.turns[HAND + side] = (fore.transposed() * hand).get_rotation_quaternion()


var _elbow := Vector3.ZERO


## İki kemiği start'tan goal'a uzatır, orta eklem pole yönüne çıkar. Kemiklerin kök uzayındaki dönüşlerini verir.
func _bend(start: Vector3, goal: Vector3, first: int, second: int, pole: Vector3) -> Array[Basis]:
	var line := goal - start
	var far := clampf(line.length(), absf(_long[first] - _long[second]) + 0.01, (_long[first] + _long[second]) * 0.9995)
	var along := line.normalized()
	var aside := (pole - along * pole.dot(along)).normalized()
	var a := (_long[first] ** 2 - _long[second] ** 2 + far * far) / (2.0 * far)
	_elbow = start + along * a + aside * sqrt(maxf(_long[first] ** 2 - a * a, 0.0))
	var end := start + along * far
	var normal := -along.cross(aside)
	return [_frame((_elbow - start).normalized(), normal) * _limb_rest[first], _frame((end - _elbow).normalized(), normal) * _limb_rest[second]]


# --- Süregelen hareketler ---

func _idle(p: Pose, t: float) -> void:
	_stand(p)
	if _young > 0.5:
		_lounge(p, t)
		return
	var sway := sin(t * 0.85)
	p.hips = Vector3(0.012 * sway, -0.004 - 0.003 * sway * sway, 0.0)
	p.turns[HIPS] = _tilt(0.0, 1.4 * sway, 1.6 * sin(t * 0.37))
	p.turns[SPINE] = _tilt(1.0, -1.2 * sway)
	p.turns[CHEST] = _tilt(2.0, -0.8 * sway)
	p.turns[SKIRT] = _tilt(0.0, -1.6 * sin(t * 0.85 - 0.6))
	p.turns[NECK] = _tilt(1.0)
	p.turns[HEAD] = _tilt(2.0 + 1.5 * sin(t * 0.53), 2.5 * sin(t * 0.41), 3.0 * sin(t * 0.29))
	_fold_hands(p, SPINE, Vector3(0.0, 0.745, -0.212))


## Mina'nın boş duruşu: dimdik, ağırlığı bir o ayağında bir bu ayağında, başı yana eğik; arada parmak uçlarında yaylanır.
func _lounge(p: Pose, t: float) -> void:
	var side_step := smoothstep(-0.6, 0.6, sin(t * 0.62)) * 2.0 - 1.0
	var hop := _hold(fposmod(t, 12.0), 7.0, 7.3, 8.9, 9.2) * (0.5 - 0.5 * cos(t * TAU * 1.5))
	for side in 2:
		_foot(p, side, 0.0, 0.0, 15.0 * hop)
	p.hips = Vector3(0.015 * side_step, -0.005 - 0.004 * side_step * side_step + 0.020 * hop, 0.0)
	p.turns[HIPS] = _tilt(0.0, 1.8 * side_step, 2.0 * sin(t * 0.37))
	p.turns[SPINE] = _tilt(-1.0, -1.6 * side_step)
	p.turns[CHEST] = _tilt(-1.0, -1.0 * side_step)
	p.turns[NECK] = _tilt(0.5, 1.5 * side_step)
	p.turns[HEAD] = _tilt(1.0 + 1.5 * sin(t * 0.53), 3.5 * side_step + 1.5 * sin(t * 0.41), 4.0 * sin(t * 0.29))
	for side in 2:
		var s := _side(side)
		_reach(p, side, CHEST, Vector3(s * (0.218 + 0.050 * hop), 0.638 + 0.055 * hop, -0.050 + 0.012 * sin(t * 0.9 + 1.5 * side)),
				Vector3(s * (0.16 + 0.80 * hop), -1.0, -0.20), Vector3(-s * 0.25, 0.1, -1.0), Vector3(s * 0.30, 0.0, 1.0), 0.18)


## Eller göbeğin önünde kavuşur.
func _fold_hands(p: Pose, space: int, at: Vector3) -> void:
	at.z += _me.slim
	_reach(p, 1, space, at + Vector3(-0.010, -0.018, 0.014), Vector3(1.0, -0.12, -0.25), Vector3(0.0, 1.0, -0.35), Vector3(-1.0, -0.35, 0.45), 0.35)
	_reach(p, 0, space, at + Vector3(0.012, 0.006, -0.012), Vector3(-1.0, -0.20, -0.22), Vector3(0.0, 1.0, -0.35), Vector3(1.0, -0.35, 0.45), 0.45)


## Bir ayağın döngüdeki yeri. phase 0 ayağın yere değdiği andır; stance yerde geçen pay.
func _step(p: Pose, side: int, phase: float, stance: float, length: float, height: float, toe_off: float, wide: float) -> void:
	if phase < stance:
		var u := phase / stance
		_foot(p, side, length * (0.5 - u), 0.0, lerpf(-7.0, 0.0, smoothstep(0.0, 0.16, u)) + toe_off * smoothstep(0.68, 1.0, u), wide)
	else:
		var u := (phase - stance) / (1.0 - stance)
		var pitch := lerpf(toe_off, -7.0, smoothstep(0.05, 0.85, u))
		_foot(p, side, length * (smoothstep(0.0, 1.0, u) - 0.5), height * sin(PI * u) ** 1.3, pitch, wide)


## Duruşun üstüne k payı kadar başka bir döngü karıştırır.
func _mix_in(p: Pose, cycle: Callable, k: float) -> void:
	if k <= 0.0:
		return
	_extra.clear()
	cycle.call(_extra)
	p.blend(p, _extra, k)


func _walk(p: Pose, _t: float) -> void:
	_idle(p, _clock)
	_mix_in(p, _walk_cycle, smoothstep(0.03, 0.30, speed))


func _walk_cycle(p: Pose) -> void:
	var stance := 0.62
	var length := _stride_length() * stance
	for side in 2:
		_step(p, side, fposmod(_stride + 0.5 * side, 1.0), stance, length, 0.030 + 0.016 * speed + 0.014 * _young, 17.0 + 6.0 * speed + 5.0 * _young, 0.078)
	# Gövde basan ayağın üstüne yaylanır; genç olan daha çok seker, başı da adımla iki yana yatar.
	var lean := sin((_stride - 0.06) * TAU)
	var bob := cos((_stride - 0.06) * TAU * 2.0)
	p.hips = Vector3(lerpf(0.020, 0.013, _young) * lean, -0.016 - lerpf(0.009, 0.015, _young) * bob, 0.0)
	p.turns[HIPS] = _tilt(1.0 - _young, lerpf(-3.4, -2.2, _young) * lean, 5.0 * cos(_stride * TAU))
	p.turns[SPINE] = _tilt(2.0 - 3.0 * _young, lerpf(2.0, 1.2, _young) * lean, -4.0 * cos(_stride * TAU))
	p.turns[CHEST] = _tilt((2.0 + speed) * (1.0 - 0.7 * _young), lerpf(2.2, 1.4, _young) * lean, -4.5 * cos(_stride * TAU))
	p.turns[NECK] = _tilt(0.0, lerpf(0.6, 1.5, _young) * lean, 2.0 * cos(_stride * TAU))
	p.turns[HEAD] = _tilt(1.0 - 1.2 * bob, lerpf(1.2, 3.6, _young) * lean, 1.5 * cos(_stride * TAU))
	p.turns[SKIRT] = _tilt(1.5 + 0.8 * speed, 3.4 * sin((_stride - 0.16) * TAU), -3.0 * cos((_stride - 0.1) * TAU))
	for side in 2:
		var s := _side(side)
		# Kollar ayaklara ters sallanır.
		var swing := -cos((_stride + 0.5 * side) * TAU) * clampf(0.5 + 0.45 * speed, 0.5, 1.1)
		_reach(p, side, CHEST, Vector3(s * (0.258 - 0.014 * absf(swing) - 0.014 * _young), 0.622 + (0.030 + 0.020 * _young) * absf(swing) + 0.014 * maxf(swing, 0.0) + 0.016 * _young, -0.030 - lerpf(0.120, 0.150, _young) * swing),
				Vector3(s * lerpf(0.12, 0.40, _young), -1.0, -0.25 - 0.40 * swing), Vector3(-s * 0.25, 0.1, -1.0), Vector3(s * 0.45, 0.0, 1.0), 0.30)


func _run(p: Pose, _t: float) -> void:
	_idle(p, _clock)
	_mix_in(p, _run_cycle, smoothstep(0.05, 0.50, speed))
	for side in 2:
		_run_arm(p, side)


## Koşan kol: Nine eteğini tutar, Mina yumruklarını sıkıp kollarını sallar.
func _run_arm(p: Pose, side: int) -> void:
	var s := _side(side)
	if _young > 0.5:
		var swing := -cos((_stride + 0.5 * side) * TAU)
		_reach(p, side, CHEST, Vector3(s * (0.205 - 0.030 * swing), 0.800 + 0.085 * swing, -0.105 - 0.125 * swing), Vector3(-s * 0.20, 0.30 + 0.45 * swing, -1.0),
				Vector3(-s * 0.10, 1.0, 0.30), Vector3(s * 0.55, -0.35, 1.0), 0.95)
		return
	_reach(p, side, HIPS, Vector3(s * 0.250, 0.640 + 0.010 * sin(_stride * TAU * 2.0), -0.060), Vector3(-s * 0.30, -1.0, -0.15), Vector3(0.0, -0.1, -1.0),
			Vector3(s * 1.0, 0.0, 0.75), 0.85)


func _run_cycle(p: Pose) -> void:
	var stance := 0.46
	var length := _stride_length() * stance
	for side in 2:
		_step(p, side, fposmod(_stride + 0.5 * side, 1.0), stance, length, 0.085, 34.0, 0.070)
	var lean := sin((_stride - 0.02) * TAU)
	var bounce := absf(sin((_stride + 0.02) * TAU))
	p.hips = Vector3(0.016 * lean, -0.058 + (0.034 + 0.010 * _young) * bounce, 0.015)
	p.turns[HIPS] = _tilt(7.0 - 2.0 * _young, -3.5 * lean, 7.0 * cos(_stride * TAU))
	p.turns[SPINE] = _tilt(4.0 - 2.0 * _young, 2.0 * lean, -5.0 * cos(_stride * TAU))
	p.turns[CHEST] = _tilt(3.0, 2.0 * lean, -5.0 * cos(_stride * TAU))
	p.turns[NECK] = _tilt(-4.0, 0.0, 2.0 * cos(_stride * TAU))
	p.turns[HEAD] = _tilt(-5.0 + 4.0 * bounce, 2.5 * lean, 1.0 * cos(_stride * TAU))
	p.turns[SKIRT] = _tilt(-3.0 + 3.0 * bounce, 4.0 * sin((_stride - 0.15) * TAU))
	p.lift = 1.0


func _chase(p: Pose, _t: float) -> void:
	_idle(p, _clock)
	_mix_in(p, _run_cycle, smoothstep(0.05, 0.50, speed))
	_run_arm(p, 1)
	# Sağ elde kaldırılmış süpürge; fırça önde ve yukarıda sallanır.
	var shake := sin(_stride * TAU * 2.0)
	_reach(p, 0, CHEST, Vector3(0.250, 1.060 + 0.020 * shake, -0.170), Vector3(-0.75, 0.20, -0.35), Vector3(0.10, 0.92, -0.34 + 0.16 * shake), Vector3(1.0, -0.70, 0.35), 1.0)


## Oturuş: kalça seat_height'ın üstünde, ayak uçları yerde.
func _seat(p: Pose) -> void:
	p.sit = 1.0
	p.hips = Vector3(0.0, seat_height + SEAT_TO_HIP - _at[HIPS].y, 0.0)
	# Nine'nin ancak parmak uçları yere değer; Mina'nın bacakları uzundur, tabanını basar.
	for side in 2:
		_foot(p, side, lerpf(0.300, 0.350, _young), 0.0, lerpf(22.0, 6.0, _young), 0.086, 6.0)
	p.turns[SPINE] = _tilt(-2.0)
	p.turns[CHEST] = _tilt(1.0)
	for side in 2:
		var s := _side(side)
		_reach(p, side, HIPS, Vector3(s * 0.075, 0.765, -0.225), Vector3(-s * 0.55, -0.25, -0.80), Vector3(-s * 0.7, 0.55, -0.1), Vector3(s, -0.3, 0.3), 0.20)


func _knit(p: Pose, t: float) -> void:
	_seat(p)
	if _young > 0.5:
		_game(p, t)
		return
	var beat := t * TAU * 1.15
	var rock := sin(t * 1.5)
	p.turns[HIPS] = _tilt(0.8 * rock)
	p.turns[SPINE] = _tilt(-2.0 + 0.6 * rock)
	p.turns[CHEST] = _tilt(4.0)
	p.turns[NECK] = _tilt(7.0, 1.5 * sin(t * 0.7))
	p.turns[HEAD] = _tilt(9.0 + 1.2 * sin(beat * 0.5), 2.5 * sin(t * 0.7), 1.5 * sin(t * 0.43))
	for side in 2:
		var s := _side(side)
		# Şişi sağ el işler, sol el ilmekleri taşır.
		var busy := 1.0 if side == 0 else 0.35
		var turn := beat + side * PI
		var at := Vector3(s * (0.072 + 0.006 * busy * cos(turn)), 0.835 + 0.007 * busy * sin(turn), -0.262 + 0.006 * busy * sin(turn * 0.5))
		_reach(p, side, HIPS, at, Vector3(-s * 0.42, 0.10 + 0.10 * busy * sin(turn), -0.85), Vector3(-s * 0.80, 0.40 + 0.06 * busy * sin(turn), -0.32 + 0.12 * busy * cos(turn)), Vector3(s, -0.55, 0.25), 0.85)


## Mina örgü örmez, el konsoluyla oynar: ayaklarını sırayla sallar, oyunla birlikte sağa sola kaykılır, arada kazanıp sevinir.
func _game(p: Pose, t: float) -> void:
	var won := _hold(fposmod(t, 13.0), 9.2, 9.45, 11.2, 11.6)
	var dodge := sin(t * 1.9) * sin(t * 0.63 + 0.4) * (1.0 - won)
	var cheer := absf(sin(t * TAU * 1.25)) * won
	for side in 2:
		# Bir ayağı hep yerdedir.
		var kick := maxf(0.0, sin(t * 2.6 + side * PI)) * (1.0 - won)
		_foot(p, side, 0.350 + 0.070 * kick, 0.045 * kick, 6.0 - 24.0 * kick, 0.086, 6.0)
	p.turns[HIPS] = _tilt(0.0, 1.5 * dodge)
	p.turns[SPINE] = _tilt(2.0 - 6.0 * won, 3.0 * dodge)
	p.turns[CHEST] = _tilt(5.0 - 9.0 * won, 3.5 * dodge)
	p.turns[NECK] = _tilt(9.0 - 9.0 * won, 2.0 * dodge)
	p.turns[HEAD] = _tilt(11.0 - 13.0 * won + 1.2 * sin(t * 2.3), 5.0 * dodge + 6.0 * won * sin(t * TAU * 0.62), 0.0)
	var middle := Vector3(-0.022 * dodge, 0.842 + 0.004 * sin(t * 3.7), -0.238).lerp(Vector3(0.0, 1.050 + 0.045 * cheer, -0.255), won)
	for side in 2:
		var s := _side(side)
		var press := maxf(0.0, sin(t * 9.0 + 2.0 * side)) * (1.0 - won)
		_reach(p, side, HIPS, middle + Vector3(s * 0.092, 0.020 * s * dodge, 0.0), Vector3(-s * 0.35, 0.42, -0.85), Vector3(-s * 0.60, 0.75, 0.25), Vector3(s, -0.60, 0.25), 0.52 + 0.08 * press)
	if won > 0.4:
		_feeling = &"laughing"


func _doze(p: Pose, t: float) -> void:
	_seat(p)
	p.gaze = 0.0
	var breath := sin(t * TAU * 0.19)
	# Baş yavaş yavaş düşer, arada silkinip doğrulur.
	var cycle := fposmod(t, 9.0) / 9.0
	var drop := smoothstep(0.0, 0.55, cycle) - 0.75 * _hold(cycle, 0.90, 0.925, 0.96, 1.0) - smoothstep(0.96, 1.0, cycle) * 0.25
	drop = lerpf(0.55, 1.0, clampf(drop, 0.0, 1.0))
	p.turns[SPINE] = _tilt(3.0 + 1.2 * breath)
	p.turns[CHEST] = _tilt(7.0 * drop - 1.5 * breath, 2.0)
	p.turns[NECK] = _tilt(15.0 * drop, 4.0)
	p.turns[HEAD] = _tilt(17.0 * drop - 1.5 * breath, 7.0 + 5.0 * _young)
	for side in 2:
		p.turns[SHOULDER + side] = _tilt(0.0, _side(side) * (3.0 + 4.0 * breath))
	_fold_hands(p, HIPS, Vector3(0.0, 0.778, -0.205))


func _think(p: Pose, t: float) -> void:
	_seat(p)
	var hum := sin(t * 0.8)
	p.turns[SPINE] = _tilt(7.0)
	p.turns[CHEST] = _tilt(8.0, -2.0, -3.0)
	p.turns[NECK] = _tilt(5.0, -3.0)
	p.turns[HEAD] = _tilt(6.0 + 2.0 * hum, -7.0 - 1.5 * hum, 3.0 * sin(t * 0.47))
	# Sol kol göbeğin önünde, sağ dirsek onun üstünde, çene sağ yumruğa yaslı. Arada parmaklar yanağa vurur.
	_reach(p, 1, HIPS, Vector3(0.050, 0.800, -0.215), Vector3(1.0, 0.05, -0.20), Vector3(0.0, 1.0, -0.25), Vector3(-1.0, -0.3, 0.3), 0.45)
	var tap := maxf(0.0, sin(t * 7.0)) * _hold(fposmod(t, 6.0), 2.4, 2.6, 4.2, 4.4)
	_reach(p, 0, HEAD, Vector3(0.036, 1.068, -0.128), Vector3(-0.12, 0.97, 0.10), Vector3(-0.45, 0.05, 0.85), Vector3(0.35, -1.0, -0.20), 0.80 - 0.35 * tap)


func _cook(p: Pose, t: float) -> void:
	# Tezgâh Nine'ye yüksek gelir; tencerenin içini görmek için parmak uçlarında yükselir.
	for side in 2:
		_foot(p, side, 0.020, 0.0, 13.0 * (1.0 - _young))
	var stir := t * TAU * 0.75
	p.hips = Vector3(0.008 * sin(stir), lerpf(0.018, -0.010, _young), -0.030 + 0.030 * _young)
	p.turns[HIPS] = _tilt(4.0, 1.0 * sin(stir), 1.5 * cos(stir))
	p.turns[SPINE] = _tilt(5.0)
	p.turns[CHEST] = _tilt(5.0, 0.0, 2.0 * cos(stir))
	p.turns[NECK] = _tilt(8.0)
	p.turns[HEAD] = _tilt(9.0, 3.0 * sin(t * 0.6), 2.0 * sin(t * 0.37))
	p.turns[SKIRT] = _tilt(-2.0, 0.8 * sin(stir - 0.5))
	var ring := Vector3(cos(stir) * 0.036, 0.0, sin(stir) * 0.036)
	_reach(p, 0, ROOT, Vector3(0.150, 1.060, -0.420) + ring, Vector3(-0.10, 0.28, -0.95), Vector3(-0.80 - ring.x * 3.0, -0.58, -0.25 - ring.z * 3.0), Vector3(1.0, -0.35, 0.30), 0.90)
	_reach(p, 1, ROOT, Vector3(-0.200, 0.888, -0.385), Vector3(0.25, -0.02, -1.0), Vector3(1.0, 0.0, 0.25), Vector3(-0.9, -0.6, 0.2), 0.12)


func _wipe(p: Pose, t: float) -> void:
	_stand(p)
	var scrub := t * TAU * 1.0
	p.hips = Vector3(0.010 * sin(scrub), -0.030 - 0.110 * _young, 0.105 + 0.030 * _young)
	p.turns[HIPS] = _tilt(27.0, 0.0, 2.0 * sin(scrub))
	p.turns[SPINE] = _tilt(11.0, 0.0, 3.0 * sin(scrub))
	p.turns[CHEST] = _tilt(8.0, 0.0, 3.0 * sin(scrub))
	p.turns[NECK] = _tilt(-6.0)
	p.turns[HEAD] = _tilt(-4.0, 3.0 * sin(t * 0.8))
	p.turns[SKIRT] = _tilt(-24.0)
	# Sağ el kenarı ovar, sol el kenara dayanır.
	_reach(p, 0, ROOT, Vector3(0.115 + 0.100 * sin(scrub), 0.622, -0.395 - 0.035 * cos(scrub * 2.0)), Vector3(-0.30, -0.14, -1.0), Vector3(-1.0, 0.0, 0.3), Vector3(1.0, 0.25, 0.5), 0.08)
	_reach(p, 1, ROOT, Vector3(-0.200, 0.598, -0.340), Vector3(0.12, -0.10, -1.0), Vector3(1.0, 0.0, 0.1), Vector3(-1.0, 0.1, 0.5), 0.35)


func _sweep(p: Pose, t: float) -> void:
	_stand(p)
	var beat := t * TAU * 0.62
	var stroke := sin(beat)
	p.hips = Vector3(0.014 * stroke, -0.012, 0.030)
	# Sağ omuz önde durur, süpürgeyi asıl o yürütür.
	p.turns[HIPS] = _tilt(7.0 - 3.0 * _young, 1.5 * stroke, 5.0 - 2.0 * stroke)
	p.turns[SPINE] = _tilt(10.0 - 6.0 * _young, 0.0, 4.0 - 1.5 * stroke)
	p.turns[CHEST] = _tilt(9.0 - 5.0 * _young, 0.0, 4.0 - 1.5 * stroke)
	p.turns[NECK] = _tilt(0.0, 0.0, -5.0)
	p.turns[HEAD] = _tilt(4.0, 1.5 * stroke, -5.0 - 4.0 * stroke)
	p.turns[SKIRT] = _tilt(-2.0, 2.0 * sin(beat - 0.6))
	# Sapın ucu göğsün önünde, fırça onun BROOM_LONG ötesinde yerde; dönüşte yerden hafifçe kalkar.
	var end := Vector3(0.020 - 0.020 * stroke, 0.965 + 0.055 * _young, -0.215 + 0.010 * _young)
	var aside := 0.050 + 0.240 * stroke
	var drop := end.y - 0.012 - 0.045 * maxf(0.0, cos(beat))
	var down := Vector3(aside, -drop, -sqrt(BROOM_LONG ** 2 - drop * drop - aside * aside)) / BROOM_LONG
	_reach(p, 0, ROOT, end + down * BROOM_GRIP, Vector3(-1.0, 0.0, -0.10), down, Vector3(0.9, -0.75, 0.55), 1.0)
	_reach(p, 1, ROOT, end + down * 0.055, Vector3(1.0, 0.0, -0.30), -down, Vector3(-1.0, -0.30, 0.35), 1.0)


func _sleep(p: Pose, t: float) -> void:
	p.lie = 1.0
	p.gaze = 0.0
	var breath := sin(t * TAU * 0.17)
	p.turns[HIPS] = Quaternion(Vector3.RIGHT, PI / 2.0)
	p.hips = Vector3(0.0, _me.bed_hip, _at[HIPS].y - _me.bed) - _at[HIPS]
	if _young > 0.5:
		_sprawl(p, t, breath)
		return
	p.turns[SPINE] = _tilt(1.0 - 0.8 * breath)
	p.turns[CHEST] = _tilt(4.0 - 1.4 * breath)
	p.turns[NECK] = _tilt(9.0, 0.0, 3.0)
	p.turns[HEAD] = _tilt(5.0 + 0.8 * breath, 3.0, 9.0)
	for side in 2:
		var s := _side(side)
		p.turns[SHOULDER + side] = _tilt(0.0, s * (2.0 + 2.5 * breath))
		p.feet[side] = Vector3(s * 0.070, 0.092, ANKLE - _me.bed)
		p.soles[side] = Quaternion(Vector3.RIGHT, PI / 2.0) * _tilt(16.0, 0.0, -14.0 * s)
		p.knees[side] = Vector3(s * 0.25, 1.0, 0.0).normalized()
	_fold_hands(p, SPINE, Vector3(0.0, 0.800, -0.200 - 0.004 * breath))


## Mina dağınık uyur: bir kolu yastıkta başının yanında, öbür eli karnında, bir dizi yana açık. Arada ayağını oynatır.
func _sprawl(p: Pose, t: float, breath: float) -> void:
	var stir := _hold(fposmod(t, 13.0), 8.0, 8.4, 9.6, 10.4)
	p.turns[SPINE] = _tilt(1.0 - 0.8 * breath)
	p.turns[CHEST] = _tilt(5.0 - 1.4 * breath, -2.0)
	p.turns[NECK] = _tilt(17.0, -2.0, 6.0)
	p.turns[HEAD] = _tilt(3.0 + 0.8 * breath, -4.0 - 2.0 * stir, 13.0 + 3.0 * stir)
	var down: float = ANKLE - _me.bed
	p.feet[0] = Vector3(0.085, 0.060, down + 0.085)
	p.soles[0] = Quaternion(Vector3.RIGHT, PI / 2.0) * _tilt(20.0, 0.0, -48.0)
	p.knees[0] = Vector3(1.0, 0.22, 0.0).normalized()
	p.feet[1] = Vector3(-0.075, 0.058, down)
	p.soles[1] = Quaternion(Vector3.RIGHT, PI / 2.0) * _tilt(18.0 + 7.0 * stir * sin(t * 9.0), 0.0, 20.0)
	p.knees[1] = Vector3(-0.25, 1.0, 0.0).normalized()
	_reach(p, 0, ROOT, Vector3(0.290, 0.052, _at[HEAD].y - _me.bed + 0.075), Vector3(-0.25, 0.10, 1.0), Vector3(-0.90, 0.30, -0.20), Vector3(1.0, -0.15, -0.35), 0.35)
	_reach(p, 1, SPINE, Vector3(0.010, 0.805, -0.138 - 0.004 * breath), Vector3(1.0, 0.10, -0.06), Vector3(0.0, 1.0, -0.30), Vector3(-1.0, -0.30, 0.55), 0.22)


func _carry(p: Pose, t: float) -> void:
	_idle(p, _clock)
	p.turns[SPINE] = _tilt(-3.0, -1.0 * sin(_clock * 0.85))
	p.turns[CHEST] = _tilt(-2.0)
	_mix_in(p, _walk_cycle, smoothstep(0.03, 0.30, speed))
	# Kucağındakine bakar.
	p.turns[NECK] = p.turns[NECK] * _tilt(6.0)
	p.turns[HEAD] = p.turns[HEAD] * _tilt(6.0, 3.0 * sin(t * 0.6))
	for side in 2:
		_cradle(p, side, 0.003 * sin(t * 1.7))


## Avuçlar yukarı ve içe bakar: kucağa alınmış kedi.
func _cradle(p: Pose, side: int, lift := 0.0) -> void:
	var s := _side(side)
	_reach(p, side, CHEST, Vector3(s * 0.072, 0.858 + lift + 0.010 * side, -0.280), Vector3(-s * 0.62, 0.10, -0.75), Vector3(s * 0.58, 0.60, -0.40), Vector3(s, -0.80, 0.40), 0.30)


func _look_around(p: Pose, t: float) -> void:
	_stand(p)
	var turn := sin(t * 1.05) + 0.25 * sin(t * 2.7)
	p.hips = Vector3(0.012 * turn, -0.006, 0.010)
	p.turns[HIPS] = _tilt(3.0, 1.5 * turn, 6.0 * turn)
	p.turns[SPINE] = _tilt(5.0, 0.0, 7.0 * turn)
	p.turns[CHEST] = _tilt(5.0, 0.0, 8.0 * turn)
	p.turns[NECK] = _tilt(2.0, 0.0, 14.0 * turn)
	p.turns[HEAD] = _tilt(5.0 + 5.0 * sin(t * 1.9), 3.0 * sin(t * 1.3), 20.0 * turn)
	p.turns[SKIRT] = _tilt(0.0, 0.0, -4.0 * turn)
	p.gaze = 0.55
	for side in 2:
		_on_hip(p, side)


## Telefonda konuşur: ahize sağ kulağında, sol eli belinde; dinlerken başını sallar.
func _phone(p: Pose, t: float) -> void:
	_idle(p, _clock)
	var nod := maxf(0.0, sin(t * 2.3)) * smoothstep(0.2, 0.9, sin(t * 0.7))
	p.turns[NECK] = _tilt(4.0 + 3.0 * nod, 5.0)
	p.turns[HEAD] = _tilt(3.0 + 6.0 * nod, 8.0 + 2.0 * sin(t * 0.9), 5.0 * sin(t * 0.5))
	p.gaze = 0.4
	_on_hip(p, 1)
	_reach(p, 0, HEAD, Vector3(0.176, 1.205, -0.070), Vector3(-0.25, 0.30, -0.90), Vector3(0.10, 0.85, 0.50), Vector3(1.0, -0.85, 0.10), 0.85)


## El belde.
func _on_hip(p: Pose, side: int) -> void:
	var s := _side(side)
	_reach(p, side, SPINE, Vector3(s * 0.182, 0.765, -0.035), Vector3(-s * 0.45, -0.60, -0.62), Vector3(s * 0.10, -0.55, 0.80), Vector3(s, 0.05, 0.42), 0.55)


# --- Tek seferlik hareketler ---

func _startled(p: Pose, t: float) -> void:
	var hop := sin(PI * clampf((t - 0.14) / 0.26, 0.0, 1.0))
	var crouch := _hold(t, 0.0, 0.10, 0.12, 0.20) + 0.7 * _hold(t, 0.38, 0.44, 0.46, 0.62)
	var up := _hold(t, 0.05, 0.22, 0.90, 1.15)
	var shiver := sin(t * 46.0) * _hold(t, 0.40, 0.50, 0.75, 0.90)
	if p.lie == 0.0:
		p.hips.y += 0.070 * hop - 0.045 * crouch * (1.0 - p.sit)
		for side in 2:
			p.feet[side].y += 0.060 * hop
	p.hips.x += 0.002 * shiver
	p.turns[SPINE] = p.turns[SPINE] * _tilt(-4.0 * up)
	p.turns[CHEST] = p.turns[CHEST] * _tilt(-5.0 * up)
	p.turns[HEAD] = p.turns[HEAD] * _tilt(-4.0 * up, 1.5 * shiver)
	p.turns[SKIRT] = p.turns[SKIRT] * _tilt(0.0, 1.0 * shiver)
	for side in 2:
		var s := _side(side)
		_reach(p, side, HEAD, Vector3(s * 0.142, 1.175, -0.112), Vector3(-s * 0.10, 1.0, 0.18), Vector3(-s * 0.35, 0.10, 1.0) * -1.0, Vector3(s, -0.85, -0.25), 0.10)


func _grab(p: Pose, t: float) -> void:
	var down := _hold(t, 0.0, 0.45, 0.65, 1.15)
	var hug := smoothstep(0.60, 1.10, t)
	_bow(p, down, clampf(1.0 - reach_height / 0.80, 0.0, 1.0))
	for side in 2:
		var s := _side(side)
		var low := Vector3(s * lerpf(0.150, 0.078, smoothstep(0.42, 0.58, t)), 0.130 + reach_height, -0.345)
		var high := _on(p, CHEST, Vector3(s * 0.072, 0.858 + 0.010 * side, -0.280))
		var ready := _on(p, SPINE, Vector3(s * 0.160, 0.780, -0.240))
		var at := ready.lerp(low, smoothstep(0.14, 0.50, t)).lerp(high, hug)
		_reach(p, side, ROOT, at, Vector3(-s * 0.45, lerpf(-0.75, 0.10, hug), -0.60), Vector3(s * lerpf(-0.10, 0.58, hug), lerpf(0.30, 0.60, hug), -0.45), Vector3(s, -0.45, 0.35), lerpf(0.10, 0.30, hug))


## Yere eğiliş; k 1 iken eller yerdeki kedinin gövdesine yetişir. Nine belinden eğilir, Mina dizlerini büküp çömelir.
func _bow(p: Pose, k: float, depth := 1.0) -> void:
	p.hips = p.hips.lerp(Vector3(0.0, -lerpf(0.290, 0.430, _young) * depth, 0.105 * depth), k)
	p.turns[HIPS] = p.turns[HIPS].slerp(_tilt(lerpf(47.0, 38.0, _young) * depth), k)
	p.turns[SPINE] = p.turns[SPINE].slerp(_tilt(22.0 * depth), k)
	p.turns[CHEST] = p.turns[CHEST].slerp(_tilt(16.0 * depth), k)
	p.turns[NECK] = p.turns[NECK].slerp(_tilt(-14.0 * depth), k)
	p.turns[HEAD] = p.turns[HEAD].slerp(_tilt(-12.0 * depth), k)
	p.turns[SKIRT] = p.turns[SKIRT].slerp(_tilt(-34.0 * depth), k)
	p.sit = maxf(p.sit, 0.55 * k * depth)
	for side in 2:
		p.knees[side] = p.knees[side].slerp(Vector3((0.30 + 0.25 * _young) * _side(side), 0.0, -1.0).normalized(), k)


func _swing(p: Pose, t: float) -> void:
	var back := _hold(t, 0.0, 0.28, 0.32, 0.44)
	var hit := smoothstep(0.32, 0.46, t)
	var home := smoothstep(0.66, 0.95, t)
	var gone := hit * (1.0 - home)
	var turn := -26.0 * back + 24.0 * gone
	p.hips += Vector3(0.0, -0.020 * gone, -0.020 * gone)
	p.turns[HIPS] = _tilt(6.0 * gone, 0.0, turn * 0.35)
	p.turns[SPINE] = _tilt(-4.0 * back + 9.0 * gone, 0.0, turn * 0.5)
	p.turns[CHEST] = _tilt(-4.0 * back + 9.0 * gone, 0.0, turn * 0.6)
	p.turns[HEAD] = _tilt(2.0, 0.0, -turn * 0.8)
	p.turns[SKIRT] = _tilt(0.0, 0.0, -turn * 0.4)
	var stride := _hold(t, 0.05, 0.30, 0.70, 0.95)
	_foot(p, 1, 0.060 * stride, 0.0)
	_foot(p, 0, -0.050 * stride, 0.0, 10.0 * stride)
	# Süpürge sağ omzun arkasından önce yukarı, sonra sol öne iner; sapın ucu hep gövdenin sağından geçer.
	var ready := [Vector3(0.200, 0.985, -0.250), Vector3(-0.10, 0.86, -0.50)]
	var wound := [Vector3(0.265, 1.080, -0.050), Vector3(0.30, 0.85, 0.42)]
	var struck := [Vector3(0.165, 0.800, -0.345), Vector3(-0.42, -0.52, -0.74)]
	var at: Vector3 = ready[0].lerp(wound[0], back).lerp(struck[0], hit).lerp(ready[0], home)
	var way: Vector3 = ready[1].normalized().slerp(wound[1].normalized(), back).slerp(struck[1].normalized(), hit).slerp(ready[1].normalized(), home)
	_reach(p, 0, CHEST, at, Vector3(-1.0, 0.25, -0.35), way, Vector3(1.0, -0.70, 0.35), 1.0)
	_reach(p, 1, CHEST, at - way * 0.150, Vector3(1.0, 0.05, -0.45), way, Vector3(-1.0, -0.70, 0.35), 1.0)


func _poke(p: Pose, t: float) -> void:
	if _empty_handed:
		_wag(p, t)
		return
	var ready := _hold(t, 0.0, 0.25, 1.15, 1.40)
	var jab := _hold(t, 0.28, 0.40, 0.46, 0.60) + _hold(t, 0.66, 0.78, 0.86, 1.05)
	p.hips += Vector3(0.0, 0.020 * jab - 0.020 * ready, 0.0)
	for side in 2:
		_foot(p, side, 0.0, 0.0, 16.0 * jab)
	p.turns[SPINE] = _tilt(-5.0 * ready)
	p.turns[CHEST] = _tilt(-7.0 * ready)
	p.turns[NECK] = _tilt(-9.0 * ready)
	p.turns[HEAD] = _tilt(-12.0 * ready)
	var way := Vector3(-0.04, 1.0, -0.30)
	var at := Vector3(0.070, lerpf(0.900, 1.090, clampf(jab, 0.0, 1.0)) + 0.110 * _young, -0.275 - 0.040 * jab)
	_reach(p, 0, ROOT, at + Vector3(0.0, p.hips.y, 0.0), Vector3(-1.0, -0.10, -0.35), way, Vector3(1.0, -0.6, 0.3), 1.0)
	_reach(p, 1, ROOT, at + Vector3(0.0, p.hips.y, 0.0) - way.normalized() * 0.190, Vector3(1.0, 0.05, -0.35), way, Vector3(-1.0, -0.6, 0.3), 1.0)


## Elinde süpürge yoksa dürtemez: bir eli belinde, işaret parmağını sallar ("yapma bakayım!").
func _wag(p: Pose, t: float) -> void:
	var k := _hold(t, 0.0, 0.25, 1.15, 1.40)
	var wag := sin((t - 0.22) * TAU * 3.2) * _hold(t, 0.18, 0.30, 1.08, 1.22)
	p.turns[SPINE] = p.turns[SPINE] * _tilt(5.0 * k)
	p.turns[CHEST] = p.turns[CHEST] * _tilt(4.0 * k, -2.0 * k)
	p.turns[HEAD] = p.turns[HEAD] * _tilt(4.0 * k, 4.0 * wag)
	_on_hip(p, 1)
	_reach(p, 0, CHEST, Vector3(0.160 + 0.020 * wag, 1.035, -0.265), Vector3(0.36 * wag, 1.0, -0.28), Vector3(-1.0, 0.1, 0.10), Vector3(1.0, -0.85, 0.05), 0.6)
	p.grips[0] = 0.95
	p.point = 1.0


func _pet(p: Pose, t: float) -> void:
	var k := _hold(t, 0.0, 0.45, 2.10, 2.60)
	var stroke := sin((t - 0.45) * TAU * 0.95)
	if p.sit > 0.5:
		# Kedi kucaktayken eğilmez, yalnızca eli gezer.
		p.turns[CHEST] = p.turns[CHEST] * _tilt(4.0 * k)
		p.turns[HEAD] = p.turns[HEAD] * _tilt(12.0 * k, 4.0 * k)
		var lap := Vector3(0.040, 0.900, -0.235 - 0.070 * stroke)
		_reach(p, 0, HIPS, Vector3(0.075, 0.765, -0.225).lerp(lap, k), Vector3(-0.40, -0.12, -0.90), Vector3(-0.9, 0.15, 0.3), Vector3(1.0, 0.1, 0.3), 0.15)
		return
	_bow(p, k, 0.80)
	p.turns[HEAD] = p.turns[HEAD] * _tilt(0.0, 6.0 * k)
	var hand := Vector3(0.040, 0.300 - 0.018 * absf(stroke), -0.390 - 0.065 * stroke)
	_reach(p, 0, ROOT, _on(p, SPINE, Vector3(0.10, 0.80, -0.22)).lerp(hand, smoothstep(0.1, 0.45, t) * (1.0 - smoothstep(2.1, 2.5, t))), Vector3(-0.15, -0.30, -1.0), Vector3(-1.0, 0.05, 0.1), Vector3(1.0, 0.1, 0.4), 0.12)
	# Sol el dizine dayanır.
	var knee := Vector3(-0.115, 0.455, -0.215)
	if _young > 0.5:
		var hips := _place(p, HIPS)
		_bend(hips * _rest[THIGH + 1], p.feet[1], THIGH + 1, SHIN + 1, p.knees[1])
		knee = _elbow + Vector3(0.0, 0.085, 0.010)
	_reach(p, 1, ROOT, _on(p, SPINE, Vector3(-0.10, 0.78, -0.22)).lerp(knee, k), Vector3(0.25, -0.65, -0.70), Vector3(1.0, 0.1, -0.1), Vector3(-1.0, 0.1, 0.4), 0.20)


func _scratch_head(p: Pose, t: float) -> void:
	var k := _hold(t, 0.0, 0.35, 2.0, 2.4)
	var rub := sin(t * 21.0) * _hold(t, 0.35, 0.45, 0.95, 1.05) + sin(t * 21.0) * _hold(t, 1.25, 1.35, 1.80, 1.95)
	p.turns[CHEST] = p.turns[CHEST] * _tilt(0.0, -2.0 * k)
	p.turns[NECK] = p.turns[NECK] * _tilt(2.0 * k, 5.0 * k)
	p.turns[HEAD] = p.turns[HEAD] * _tilt(3.0 * k, 9.0 * k + 0.8 * rub, 7.0 * k * sin(t * 1.4))
	_reach(p, 0, HEAD, Vector3(0.166 + 0.003 * rub, 1.268 + 0.016 * rub, -0.040), Vector3(-0.30, 0.95, 0.12), Vector3(-0.10, -0.10, 1.0), Vector3(1.0, -0.15, -0.15), 0.42 + 0.14 * rub)


func _wave(p: Pose, t: float) -> void:
	var k := _hold(t, 0.0, 0.32, 1.55, 1.90)
	var swing := sin((t - 0.2) * TAU * 2.0)
	p.turns[CHEST] = p.turns[CHEST] * _tilt(-1.0 * k, 2.0 * k)
	p.turns[HEAD] = p.turns[HEAD] * _tilt(0.0, -5.0 * k + 1.5 * swing * k)
	_reach(p, 0, CHEST, Vector3(0.262 + 0.045 * swing, 1.175 - 0.008 * absf(swing), -0.120), Vector3(0.10 + 0.42 * swing, 1.0, -0.10), Vector3(-1.0, 0.1, 0.15), Vector3(1.0, -0.75, 0.10), 0.0)


func _stomp(p: Pose, t: float) -> void:
	var raise := _hold(t, 0.0, 0.26, 0.30, 0.42)
	var shock := _hold(t, 0.38, 0.43, 0.46, 0.75)
	var tense := _hold(t, 0.0, 0.15, 0.80, 1.10)
	if p.sit < 0.5 and p.lie < 0.5:
		_foot(p, 0, 0.060 * raise + 0.030 * smoothstep(0.30, 0.42, t) * (1.0 - smoothstep(0.8, 1.1, t)), 0.150 * raise, -10.0 * raise)
		p.hips += Vector3(-0.028 * raise, 0.006 * raise - 0.022 * shock, 0.0)
		p.turns[HIPS] = _tilt(0.0, 4.0 * raise)
	else:
		p.feet[0].y += 0.050 * raise
	p.turns[SPINE] = p.turns[SPINE] * _tilt(4.0 * shock - 2.0 * raise)
	p.turns[CHEST] = p.turns[CHEST] * _tilt(5.0 * shock)
	p.turns[HEAD] = p.turns[HEAD] * _tilt(7.0 * shock - 3.0 * raise)
	p.turns[SKIRT] = _tilt(-2.0 * raise, 2.0 * sin(t * 26.0) * shock)
	for side in 2:
		var s := _side(side)
		_reach(p, side, CHEST, Vector3(s * 0.275, 0.665 + 0.045 * raise - 0.020 * shock, -0.020), Vector3(s * 0.05, -1.0, -0.20), Vector3(-s * 0.1, 0.0, -1.0), Vector3(s, 0.2, 0.7), lerpf(0.3, 1.0, tense))
	if not _stomped and t >= 0.42:
		_stomped = true
		stepped.emit()


func _clap(p: Pose, t: float) -> void:
	var k := _hold(t, 0.0, 0.22, 1.45, 1.70)
	var gap := 0.5 + 0.5 * cos(clampf(t - 0.22, 0.0, 1.2) * TAU * 3.33)
	p.hips.y += 0.006 * (1.0 - gap) * k * (1.0 - p.sit)
	p.turns[HEAD] = p.turns[HEAD] * _tilt(-2.0 * k, 4.0 * sin(t * 5.0) * k)
	for side in 2:
		var s := _side(side)
		_reach(p, side, CHEST, Vector3(s * (0.026 + 0.075 * gap), 0.945 + 0.012 * s, -0.270), Vector3(-s * 0.22, 0.72, -0.65), Vector3(-s * 0.05, 0.65, 0.75), Vector3(s, -0.6, 0.35), 0.0)


# --- Bitirişler: bakış, yüz, nefes ve kemiklere yazma ---

func _apply(delta: float) -> void:
	var p := _shown
	_breathe(p)
	_look_at_target(p, delta)
	for side in 2:
		_solve_leg(p, side)
		_curl_fingers(p, side)
	_make_face(p, delta)
	if _lying != (p.lie > 0.5):
		_lying = not _lying
		NineLook.put_on(self, outfit, _lying)
	for i in BONES.size():
		_skeleton.set_bone_pose_rotation(_index[i], p.turns[i])
	_skeleton.set_bone_pose_position(_index[HIPS], _at[HIPS] + p.hips)
	_swing_locks(delta)
	_show_knitting()
	_move_chest_socket(delta)


## Mina'nın saç tutamları başın gerisinde kalıp yaylanır, baş eğilince yere doğru sarkar.
func _swing_locks(delta: float) -> void:
	if _locks.is_empty() or delta <= 0.0:
		return
	var head := global_transform * _place(_shown, HEAD)
	var speed_now := (head.origin - _head_was) / delta
	var push := (speed_now - _head_speed) / delta
	_head_was = head.origin
	_head_speed = speed_now
	# Işınlanınca (kapıdan geçme, sahne kurma) saçlar savrulmaz.
	var pull := head.basis.inverse() * (Vector3.DOWN * 9.8 - push.limit_length(7.0))
	var way := pull.normalized()
	var rest := Vector2(-way.z, way.x).limit_length(1.0) * 0.55
	for i in _locks.size():
		_lock_speeds[i] += ((rest - _lock_turns[i]) * 130.0 - _lock_speeds[i] * 9.0) * minf(delta, 0.05)
		_lock_turns[i] = (_lock_turns[i] + _lock_speeds[i] * minf(delta, 0.05)).limit_length(0.42)
		_skeleton.set_bone_pose_rotation(_locks[i], Quaternion.from_euler(Vector3(_lock_turns[i].x, 0.0, _lock_turns[i].y)))


func _breathe(p: Pose) -> void:
	var breath := sin(_clock * TAU * 0.24)
	p.turns[CHEST] = p.turns[CHEST] * _tilt(-0.7 * breath)
	for side in 2:
		p.turns[SHOULDER + side] = p.turns[SHOULDER + side] * _tilt(0.0, _side(side) * (0.6 + 1.0 * breath))


func _look_at_target(p: Pose, delta: float) -> void:
	var chest := _place(p, CHEST).basis.inverse()
	var share := 0.0
	var eyes := _glance
	var spot := Vector3.ZERO
	if look_target != null and p.gaze > 0.0:
		spot = global_transform.affine_inverse() * (look_target as Vector3)
		var head := _place(p, HEAD)
		var way := (head * (_me.eyes as Vector3)).direction_to(spot)
		if _look_share < 0.02:
			_gaze = -head.basis.z
		_gaze = _gaze.slerp(way, 1.0 - exp(-7.0 * delta)).normalized()
		# Arkasında kalana bakmaya çalışmaz.
		way = chest * way
		share = p.gaze * (1.0 - smoothstep(1.9, 2.5, absf(atan2(-way.x, -way.z))))
	_look_share = lerpf(_look_share, share, 1.0 - exp(-5.0 * delta))
	if _look_share > 0.001:
		var own := p.turns[NECK] * p.turns[HEAD]
		var way := chest * _gaze
		var yaw := clampf(atan2(-way.x, -way.z), -1.05, 1.05)
		var pitch := clampf(atan2(way.y, Vector2(way.x, way.z).length()), -0.78, 0.62)
		var both := own.slerp(Quaternion.from_euler(Vector3(pitch * 0.86, yaw * 0.86, -yaw * 0.10)), _look_share)
		p.turns[NECK] = Quaternion.IDENTITY.slerp(both, 0.42)
		p.turns[HEAD] = p.turns[NECK].inverse() * both

	# Bakılacak yer yoksa gözler arada başka yere kayar.
	_glance_in -= delta
	if _glance_in <= 0.0:
		_glance_in = randf_range(0.9, 3.2)
		_glance = Vector2(randf_range(-0.16, 0.16), randf_range(-0.09, 0.06)) if randf() < 0.65 else Vector2.ZERO
	var head := _place(p, HEAD)
	if share > 0.0:
		var way := head.basis.inverse() * (spot - head * (_me.eyes as Vector3))
		eyes = _glance * 0.25 + Vector2(clampf(atan2(-way.x, -way.z), -0.42, 0.42), clampf(atan2(way.y, Vector2(way.x, way.z).length()), -0.40, 0.26)) * share
	_eyes = _eyes.lerp(eyes, 1.0 - exp(-22.0 * delta))
	# Yakına bakarken gözler hafifçe birbirine yaklaşır; boştayken biraz dışa bakar.
	var near := 0.045
	if share > 0.5:
		near = 0.03 - 0.5 * atan2(0.054, maxf((spot - head.origin).length(), 0.25))
	for side in 2:
		p.turns[EYE + side] = Quaternion.from_euler(Vector3(_eyes.y, _eyes.x - near * _side(side), 0.0))


func _solve_leg(p: Pose, side: int) -> void:
	var hips := _place(p, HIPS)
	var frames := _bend(hips * _rest[THIGH + side], p.feet[side], THIGH + side, SHIN + side, p.knees[side])
	p.turns[THIGH + side] = (hips.basis.transposed() * frames[0]).get_rotation_quaternion()
	p.turns[SHIN + side] = (frames[0].transposed() * frames[1]).get_rotation_quaternion()
	p.turns[FOOT + side] = frames[1].get_rotation_quaternion().inverse() * p.soles[side]


func _curl_fingers(p: Pose, side: int) -> void:
	var fingers := _hand_rest[side].x
	var thumb := _hand_rest[side].y
	var palm := _palm(side, fingers, thumb)
	var grip := p.grips[side]
	var hinge := fingers.cross(palm).normalized()
	p.turns[FINGERS + side] = Quaternion(hinge, grip * 1.30)
	p.turns[TIPS + side] = Quaternion(hinge, grip * 1.55)
	var first := grip * (1.0 - p.point * (1.0 - side))
	p.turns[INDEX + side] = Quaternion(hinge, first * 1.30)
	p.turns[INDEX_TIP + side] = Quaternion(hinge, first * 1.55)
	p.turns[THUMB + side] = Quaternion(thumb.cross(palm).normalized(), grip * 0.95) * Quaternion(palm, _side(side) * grip * -0.25)


func _make_face(p: Pose, delta: float) -> void:
	var shown: StringName = mood
	if ACTION_MOODS.has(_once):
		shown = ACTION_MOODS[_once]
	elif _once.is_empty() and ACTION_MOODS.has(action):
		shown = ACTION_MOODS[action]
	if _young > 0.5 and YOUNG_MOODS.has(_once):
		shown = YOUNG_MOODS[_once]
	elif _feeling:
		shown = _feeling
	var wanted: Dictionary = MOODS.get(shown, MOODS[&"calm"])
	var rate := 1.0 - exp(-(16.0 if shown == &"surprised" else 9.0) * delta) if delta > 0.0 else 1.0
	for key in _face:
		_face[key] = lerpf(_face[key], wanted.get(key, 0.0), rate)

	var mouth := {&"smile": _face.smile, &"open": _face.open, &"round": _face.round, &"frown": _face.frown}
	_talk_left = maxf(0.0, _talk_left - delta)
	if _talk_left > 0.0:
		var beat := _clock * 13.0
		var syllable := clampf(0.55 + 0.45 * sin(beat) + 0.35 * sin(beat * 0.61 + 1.0), 0.0, 1.0) * minf(1.0, _talk_left * 6.0)
		mouth.open = maxf(mouth.open, 0.62 * syllable)
		mouth.round = maxf(mouth.round, 0.45 * syllable * (0.5 + 0.5 * sin(beat * 0.37)))
		mouth.frown *= 0.6
	elif shown == &"asleep":
		mouth.round = 0.32 * smoothstep(-0.2, 0.9, sin(_time * TAU * 0.18))
	# Göz kırpma.
	_blink_in -= delta
	if _blink_in <= 0.0:
		_blink_in = randf_range(2.2, 5.0) if randf() > 0.15 else 0.28
		_blink = 0.20
	_blink = maxf(0.0, _blink - delta)
	var closing := sin(PI * clampf(_blink / 0.20, 0.0, 1.0)) ** 0.7
	var closed: float = _me.lid_closed - _me.lid_smile * _face.smile
	var lid: float = minf(_face.lid * _me.lid.x + _me.lid.y - rad_to_deg(minf(_eyes.y, 0.0)) * 0.55 - rad_to_deg(maxf(_eyes.y, 0.0)) * 0.3, closed)
	if _young > 0.5:
		# Büyük gözlü yüzde kapak daha yukarı kalkarsa alnın içine girer.
		lid = maxf(lid, -3.0)
	lid = lerpf(lid, closed, closing)
	# Kapanan gözün kirpikleri aşağı döner; gülerek kapanan göz yukarı kavislenir.
	var shut := smoothstep(0.78, 1.0, lid / closed)
	for entry in _shapes:
		var key: StringName = entry[2]
		var value: float = mouth.get(key, 0.0)
		match key:
			&"sit": value = p.sit * (1.0 - p.lie)
			&"lift": value = p.lift
			&"lie": value = p.lie
			&"shut": value = shut
			&"joy": value = _face.joy * shut
			&"fallen": value = 0.0 if glasses else 1.0
		(entry[0] as MeshInstance3D).set_blend_shape_value(entry[1], value)
	for name: String in ["kiz_iris", "kiz_goz"]:
		if _cloths.has(name):
			var turned := rad_to_deg(_eyes.y) if name == "kiz_iris" else 0.0
			_cloths[name].set_shader_parameter(&"lash", Vector2(LASH_RADIUS * sin(deg_to_rad(LASH_ANGLE - lid - turned)), lerpf(23.0, -18.0, clampf(lid / closed, 0.0, 1.0))))
	for side in 2:
		var s := _side(side)
		p.turns[LID + side] = Quaternion((_me.lid_axis as Vector3) * Vector3(1.0, s, s), -deg_to_rad(lid))
		p.turns[BROW + side] = Quaternion(Vector3.BACK, deg_to_rad(_face.tilt + 5.0 * _face.skew * (1.0 if side == 0 else -0.4)) * s)
		_skeleton.set_bone_pose_position(_index[BROW + side], _rest[BROW + side] + Vector3(0.0, _face.brow + _face.skew * (0.008 if side == 0 else -0.004), -0.4 * maxf(_face.brow, 0.0)))
