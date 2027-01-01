class_name CatBody
extends Node3D
## Oyuncunun kedisinin tam gövdesi: dolaptaki önizlemede, aynada, gölgede ve fotoğraflarda görünür.
##
## Bütün hareket burada hesaplanır, hazır animasyon yoktur. Her duruş gövdenin, başın ve patilerin nerede durduğunu
## söyler; bacaklar patiye kendiliğinden uzanır. Böylece bir duruştan ötekine geçerken ayaklar yerden kopmaz.
## Kedi -Z'ye bakar, kökü zeminde ve ön/arka patilerin ortasındadır.

const LAYERS := 14
const COAT := preload("res://game/player/coat.gdshader")
const CLOTH := preload("res://game/player/cloth.gdshader")
const EYE := preload("res://game/player/cat_eye.gdshader")
## Bütün süslerin ve zar kanatların ortak malzemesi: renkleri modelin köşelerindedir.
const CHARM := preload("res://game/player/charm.tres")
const WING := preload("res://game/player/wing.tres")
const COSTUME := "res://assets/cat/kostum_%s.glb"
const COSTUME_SLOTS: Array[StringName] = [&"hat", &"neck", &"clothes", &"glasses", &"back", &"tail", &"paws"]
const STRAW_HAT := &"hasir_sapka"
## coat.gdshader'ın aynı anda bastırabildiği dilim sayısı.
const PRESSES := 8
## Kostümlerin verdiği, tüyün rengiyle ilgisi olmayan ayarların başları.
const COVERS: Array[String] = ["hat_", "neck_", "cloth", "press_"]

## Duruşlar. Konumlar metre, açılar derece; +x sağ, +y yukarı, -z ileri. Dönüşler (yukarı, sola, yana yatış).
## front/back: patinin yere bastığı nokta (sağ pati; sol pati aynalanır), *_turn: patinin dönüşü,
## heel: 0 topuk havada, 1 topuk yerde. tail: kuyruk kökünün yönü (yukarı, sola), curl/tip: kuyruğun ilk ve ikinci
## yarısında boğum başına dönüş. ground: kuyruk yere değince yatsın mı. lid: göz kapağı (0 açık, 1 kapalı).
## ears: (geriye, yana). breath: soluğun derinliği.
const POSES := {
	&"stand": {
		"hips": Vector3(0, 0.170, 0.122), "hips_turn": Vector3.ZERO, "chest": Vector3(0, 0.170, -0.056), "chest_turn": Vector3.ZERO,
		"neck": Vector3.ZERO, "head": Vector3.ZERO,
		"front": Vector3(0.0405, 0, -0.1065), "front_turn": Vector3.ZERO, "back": Vector3(0.0435, 0, 0.100), "back_turn": Vector3.ZERO,
		"heel": 0.0, "elbow": 8.0, "knee": 10.0,
		"tail": Vector2(62, 0), "curl": Vector2(7, 0), "tip": Vector2(-24, 0), "ground": 1.0, "ears": Vector2.ZERO, "lid": 0.10, "breath": 1.0,
	},
	&"sit": {
		"hips": Vector3(0, 0.058, 0.079), "hips_turn": Vector3(58, 0, 0), "chest": Vector3(0, 0.148, -0.021), "chest_turn": Vector3(33, 0, 0),
		"neck": Vector3(-11, 0, 0), "head": Vector3.ZERO,
		"front": Vector3(0.0255, 0, -0.086), "front_turn": Vector3.ZERO, "back": Vector3(0.056, 0, -0.010), "back_turn": Vector3(0, -10, 0),
		"heel": 1.0, "elbow": 4.0, "knee": 10.0,
		"tail": Vector2(-12, 40), "curl": Vector2(2, 25), "tip": Vector2(0, 18), "ground": 1.0, "ears": Vector2.ZERO, "lid": 0.12, "breath": 1.0,
	},
	&"loaf": {
		"hips": Vector3(0, 0.078, 0.082), "hips_turn": Vector3(14, 0, 0), "chest": Vector3(0, 0.098, -0.044), "chest_turn": Vector3(22, 0, 0),
		"neck": Vector3(-10, 0, 0), "head": Vector3.ZERO,
		"front": Vector3(0.022, 0.004, -0.074), "front_turn": Vector3(0, 30, 0), "back": Vector3(0.050, 0, 0.010), "back_turn": Vector3(0, -8, 0),
		"heel": 1.0, "elbow": 0.0, "knee": 12.0,
		"tail": Vector2(-16, 42), "curl": Vector2(3, 30), "tip": Vector2(0, 14), "ground": 1.0, "ears": Vector2.ZERO, "lid": 0.30, "breath": 1.2,
	},
	&"sleep": {
		"hips": Vector3(-0.060, 0.074, 0.006), "hips_turn": Vector3(0, -160, 0), "chest": Vector3(0.062, 0.070, 0.022), "chest_turn": Vector3(0, -30, 0),
		"neck": Vector3(-14, 30, 0), "head": Vector3(-6, 28, 14),
		"front": Vector3(0.030, 0.0, -0.070), "front_turn": Vector3(0, 40, 0), "back": Vector3(0.0, 0, -0.030), "back_turn": Vector3(0, -120, 0),
		"heel": 1.0, "elbow": 20.0, "knee": 20.0,
		"tail": Vector2(-14, 212), "curl": Vector2(3, -24), "tip": Vector2(0, -24), "ground": 1.0, "ears": Vector2(8, 6), "lid": 1.0, "breath": 1.8,
	},
	&"leap": {
		"hips": Vector3(0, 0.168, 0.128), "hips_turn": Vector3(-6, 0, 0), "chest": Vector3(0, 0.186, -0.074), "chest_turn": Vector3(12, 0, 0),
		"neck": Vector3(-8, 0, 0), "head": Vector3(4, 0, 0),
		"front": Vector3(0.036, 0.120, -0.215), "front_turn": Vector3(-24, 0, 0), "back": Vector3(0.040, 0.070, 0.262), "back_turn": Vector3(-70, 0, 0),
		"heel": -0.4, "elbow": 6.0, "knee": 14.0,
		"tail": Vector2(24, 0), "curl": Vector2(-4, 0), "tip": Vector2(6, 0), "ground": 0.0, "ears": Vector2(22, 4), "lid": 0.0, "breath": 0.4,
	},
	&"held": {
		"hips": Vector3(0, 0.182, 0.022), "hips_turn": Vector3(104, 0, 0), "chest": Vector3(0, 0.338, 0.010), "chest_turn": Vector3(74, 0, 0),
		"neck": Vector3(-26, 0, 0), "head": Vector3(-4, 0, 0),
		"front": Vector3(0.040, 0.267, -0.112), "front_turn": Vector3(-52, 0, 0), "back": Vector3(0.042, 0.132, -0.092), "back_turn": Vector3(16, 0, 0),
		"heel": 0.1, "elbow": 14.0, "knee": 22.0,
		"tail": Vector2(-104, 0), "curl": Vector2(-14, 0), "tip": Vector2(-26, 0), "ground": 0.0, "ears": Vector2(26, 10), "lid": 0.0, "breath": 0.7,
	},
	# Duvara tırmanırken gövde diktir, dört pati de yüzeye basar: duvar 11 santim öndedir (Cat.RADIUS + Climb.GAP).
	&"climb": {
		"hips": Vector3(0, 0.092, 0.004), "hips_turn": Vector3(86, 0, 0), "chest": Vector3(0, 0.252, -0.012), "chest_turn": Vector3(76, 0, 0),
		"neck": Vector3(-6, 0, 0), "head": Vector3(20, 0, 0),
		"front": Vector3(0.052, 0.330, -0.106), "front_turn": Vector3(80, 0, 0), "back": Vector3(0.056, 0.052, -0.104), "back_turn": Vector3(66, -8, 0),
		"heel": 0.25, "elbow": 26.0, "knee": 34.0,
		"tail": Vector2(-48, 0), "curl": Vector2(5, 6), "tip": Vector2(17, 5), "ground": 0.0, "ears": Vector2(12, 4), "lid": 0.0, "breath": 1.1,
	},
	&"stretch": {
		"hips": Vector3(0, 0.186, 0.108), "hips_turn": Vector3(-16, 0, 0), "chest": Vector3(0, 0.098, -0.052), "chest_turn": Vector3(-14, 0, 0),
		"neck": Vector3(26, 0, 0), "head": Vector3(8, 0, 0),
		"front": Vector3(0.042, 0, -0.205), "front_turn": Vector3.ZERO, "back": Vector3(0.046, 0, 0.104), "back_turn": Vector3.ZERO,
		"heel": 0.0, "elbow": 6.0, "knee": 8.0,
		"tail": Vector2(74, 0), "curl": Vector2(8, 0), "tip": Vector2(-20, 0), "ground": 1.0, "ears": Vector2(10, 6), "lid": 1.0, "breath": 0.8,
	},
}
## Duruşa geçiş hızı (1/saniye).
const POSE_SPEED := 7.0
## Tırmanırken bir tam adımda alınan yol ve patinin duvardan kalkışı (metre).
const CLIMB_STRIDE := 0.21
const CLIMB_LIFT := 0.026
const RUN_SPEED := 2.2
## Başın modeldeki boyuna oranı: iri baş kediyi yavru gibi gösterir.
const HEAD_SIZE := 1.12
const TAIL_BONES := 8
const TAIL_RADIUS := 0.020
## Dinlenirken omurganın yerden yüksekliği ve sırtın ona uzaklığı (metre).
const SPINE_HEIGHT := 0.150
const BACK_RADIUS := 0.076
## Boyunluğun ortası, boynun ve gerdanın yönü (make_cat_body.py: NECK) ve göğüste kumaşın başladığı derinlik.
const NECK_AT := Vector3(0, 0.196, -0.127)
const NECK_WAY := Vector3(0, 0.64698, -0.76251)
const THROAT := Vector3(0, -0.76251, -0.64698)
const BIB := 0.030

@export var pose: StringName = &"stand"
## Yürüyüş ya da tırmanış hızı (metre/saniye); yalnızca ayaktayken ve duvardayken işler.
@export var speed := 0.0
## Baktığı yer: Vector3 (dünya) ya da null.
var look_target: Variant = null

var _now := {}
var _rest: Dictionary[StringName, Vector3] = {}
var _bone: Dictionary[StringName, int] = {}
var _placed: Dictionary[StringName, Transform3D] = {}
var _shells: Array[ShaderMaterial] = []
var _eye_paint := ShaderMaterial.new()
var _shadow_paint := StandardMaterial3D.new()
var _shadow: MeshInstance3D
var _worn: Dictionary[StringName, StringName] = {}
var _costumes: Dictionary[StringName, MeshInstance3D] = {}
var _costume_shadows: Dictionary[StringName, MeshInstance3D] = {}
## Dolaptan seçili şapka ve onun yerine görevde takılan bir şapka var mı?
var _own_hat := CatLook.NONE
var _borrowed := false
## Şapkanın kulakları ittiği yer: (geriye, yana, dışa kayma) ve kulağın kalan boyu (başlığın içinde 0'a yakın).
var _ear_push := Vector3.ZERO
var _ear_size := 1.0
var _layers := 1
var _hidden := false
var _time := 0.0
var _phase := 0.0
var _gait := 0.0
var _gallop := 0.0
var _scramble := 0.0
var _look := Vector2.ZERO
var _blink_wait := 2.0
var _blink_time := -1.0
var _flick: Array[float] = [0.0, 0.0]
var _flick_wait := 3.0
var _tail_sway := 0.0
## Tarayıcı sürümünde kemiklerin dönüşü gölgelendiricilere bu dokuyla gider (lay.gdshaderinc).
var _turns: ImageTexture
var _turn_order: Array[StringName] = []
var _turn_data: PackedFloat32Array = []

@onready var skeleton: Skeleton3D = $Model/Skeleton3D
@onready var fur: MeshInstance3D = $Model/Skeleton3D/fur
@onready var eyes: MeshInstance3D = $Model/Skeleton3D/eyes
@onready var trim: MeshInstance3D = $Model/Skeleton3D/trim


func _ready() -> void:
	for i in skeleton.get_bone_count():
		var bone_name := StringName(skeleton.get_bone_name(i))
		_bone[bone_name] = i
		_rest[bone_name] = skeleton.get_bone_global_rest(i).origin
	_grow_fur()
	wear(CatLook.new())
	settle()


## Kürk, aynı yüzeyin üst üste çizilen katmanlarıdır: her katman bir öncekinin next_pass'i olan ayrı bir malzemedir.
## Böylece iskelet hesabı bir kez yapılır. Gölgeyi kürk değil, aynı örgünün tek katmanlı eşi düşürür.
func _grow_fur() -> void:
	for i in LAYERS:
		var shell := ShaderMaterial.new()
		shell.shader = COAT
		shell.set_shader_parameter("shell", float(i) / (LAYERS - 1))
		if _shells:
			_shells.back().next_pass = shell
		_shells.append(shell)
	fur.material_override = _shells[0]
	fur.extra_cull_margin = 0.04
	_eye_paint.shader = EYE
	eyes.material_override = _eye_paint
	_shadow = _add_shadow(fur, "Shadow")
	_shadow.material_override = _shadow_paint
	_shadow_paint.grow = true
	for part: MeshInstance3D in [fur, eyes, trim]:
		_make_movable(part)
	for part: MeshInstance3D in [fur, eyes, trim]:
		part.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	only_shadow(false)
	if RoomLight.is_needed():
		_share_turns()


func _share_turns() -> void:
	for i in fur.skin.get_bind_count():
		_turn_order.append(fur.skin.get_bind_name(i))
	_turn_data.resize(_turn_order.size() * 4)
	_turns = ImageTexture.create_from_image(_turn_picture())
	_set_fur("bone_turns", _turns)
	_eye_paint.set_shader_parameter("bone_turns", _turns)


func _turn_picture() -> Image:
	return Image.create_from_data(_turn_order.size(), 1, false, Image.FORMAT_RGBAF, _turn_data.to_byte_array())


## Kedi odanın dolaylı ışığını alır ama ona katılmaz; yoksa geçtiği yerde karanlık bir iz bırakır.
func _make_movable(part: MeshInstance3D) -> void:
	part.gi_mode = GeometryInstance3D.GI_MODE_DYNAMIC


# --- Görünüş ---

func wear(look: CatLook) -> void:
	_paint_coat(CatLook.entry(&"coat", look.picked(&"coat")))
	var iris := CatLook.entry(&"eyes", look.picked(&"eyes"))
	_eye_paint.set_shader_parameter("iris_right", iris.right)
	_eye_paint.set_shader_parameter("iris_left", iris.get("left", iris.right))
	for extra: String in ["iris_low", "iris_blend", "rainbow", "starry"]:
		# Tabloda olmayan ayar gölgelendiricinin kendi değerine döner.
		_eye_paint.set_shader_parameter(extra, iris.get(extra))
	_own_hat = look.picked(&"hat")
	for slot in COSTUME_SLOTS:
		# Görevde takılan şapka çıkana kadar dolaptaki şapka bekler.
		if _worn.get(slot) != look.picked(slot) and not (slot == &"hat" and _borrowed):
			_put_on(slot, look.picked(slot))
	_press_fur()
	_lift_over_clothes()
	_hide_pads()


## Yatak odasındaki hasır şapkalardan birini takar (kurdelesi ribbon renginde) ya da çıkarıp kendininkini geri takar.
func borrow_hat(on: bool, ribbon := Color.WHITE) -> void:
	_borrowed = on
	_put_on(&"hat", STRAW_HAT if on else _own_hat)
	if on:
		var hat := _costumes[&"hat"]
		for i in hat.mesh.get_surface_count():
			if hat.mesh.surface_get_material(i).resource_name == "dokuma_2":
				(hat.get_surface_override_material(i) as ShaderMaterial).set_shader_parameter("main_color", ribbon)
	_press_fur()


## Bütün parçaların görünürlük katmanı (VisualInstance3D.layers). Gölgeler hep birinci katmandadır: oyuncu kendi
## gövdesini görmez ama güneşte yere düşen gölgesini görür.
func set_layers(bits: int) -> void:
	_layers = bits
	for part: MeshInstance3D in [fur, eyes, trim] + _costumes.values():
		part.layers = bits


## Açıkken kedi görünmez, yalnızca gölgesi düşer.
func only_shadow(on: bool) -> void:
	_hidden = on
	for part: MeshInstance3D in [fur, eyes, trim] + _costumes.values():
		part.visible = not on
	# Tek başınayken tüyün kalınlığı kadar şişer; tüyün altındayken tüyü karartmasın diye deride kalır.
	_shadow_paint.grow_amount = 0.005 if on else 0.0


## Giyilen tüyün kendi kıl boyu çarpanı.
var _fur_scale := 1.0


func _set_fur(parameter: String, value: Variant) -> void:
	for shell in _shells:
		shell.set_shader_parameter(parameter, value)


## Una bulanma payı (0-1); yarım saniyede değişir.
func set_flour(amount: float) -> void:
	create_tween().tween_method(func(value: float) -> void: _set_fur("flour", value), 1.0 - amount, amount, 0.5)


## Tüylerin kabarma payı (0-1).
func set_fluff(amount: float) -> void:
	_set_fur("fur_scale", _fur_scale * (1.0 + 1.3 * amount))


func _paint_coat(coat: Dictionary) -> void:
	_fur_scale = coat.get("fur_scale", 1.0)
	for uniform: Dictionary in COAT.get_shader_uniform_list():
		# Tabloda olmayan ayar gölgelendiricinin kendi değerine döner.
		var known: String = uniform.name
		if known not in ["shell", "flour", "bone_turns"] and not COVERS.any(func(start: String) -> bool: return known.begins_with(start)):
			_set_fur(known, coat.get(known))
	var nose: Color = coat.get("nose", CatLook.PINK)
	dye(trim, {"burun": nose, "yastik": nose.lerp(CatLook.PINK, 0.35)})


func _put_on(slot: StringName, id: StringName) -> void:
	_worn[slot] = id
	if _costumes.has(slot):
		# Önce boyası çıkar; çizim sunucusu silinmiş malzemeyi aramasın.
		var old: MeshInstance3D = _costumes[slot]
		for i in old.get_surface_override_material_count():
			old.set_surface_override_material(i, null)
		old.free()
		_costumes.erase(slot)
		_costume_shadows[slot].free()
		_costume_shadows.erase(slot)
	if id == CatLook.NONE:
		return
	var option := CatLook.entry(slot, id)
	var model := (load(COSTUME % option.model) as PackedScene).instantiate()
	var part: MeshInstance3D = model.find_children("*", "MeshInstance3D", true, false)[0]
	part.owner = null
	part.get_parent().remove_child(part)
	model.free()
	part.name = String(slot).to_pascal_case()
	skeleton.add_child(part)
	part.skeleton = NodePath("..")
	part.layers = _layers
	part.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	part.visible = not _hidden
	part.extra_cull_margin = 0.02
	_make_movable(part)
	dye(part, option.get("paint", {}))
	_costumes[slot] = part
	_costume_shadows[slot] = _add_shadow(part, slot + "Shadow")


## Parçanın yalnızca gölge düşüren eşi.
func _add_shadow(part: MeshInstance3D, shadow_name: String) -> MeshInstance3D:
	var shadow := MeshInstance3D.new()
	shadow.name = shadow_name.to_pascal_case()
	shadow.mesh = part.mesh
	shadow.skin = part.skin
	if RoomLight.is_needed():
		# Tarayıcıda gölgeyi güneşin kamerası çizer; bu katmanı yalnızca o görür.
		shadow.layers = WebSun.LIT_LAYER
	else:
		shadow.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
	skeleton.add_child(shadow)
	shadow.skeleton = NodePath("..")
	_make_movable(shadow)
	return shadow


## Malzemeleri adına göre boyar: değer renkse yalnızca rengi değişir, sözlükse kumaş gölgelendiricisi kullanılır.
## "boya" ve "zar" yüzeylerinin rengi köşelerindedir (charm.gdshader, wing.gdshader).
static func dye(part: MeshInstance3D, colors: Dictionary) -> void:
	for i in part.mesh.get_surface_count():
		var original := part.mesh.surface_get_material(i)
		var paint: Variant = colors.get(original.resource_name)
		if original.resource_name == "boya":
			part.set_surface_override_material(i, CHARM)
		elif original.resource_name == "zar":
			part.set_surface_override_material(i, WING)
		elif paint is Color:
			var tinted: BaseMaterial3D = original.duplicate()
			tinted.albedo_color = paint
			part.set_surface_override_material(i, RoomLight.adapt(tinted))
		elif paint is Dictionary:
			var cloth := ShaderMaterial.new()
			cloth.shader = CLOTH
			var settings: Dictionary = paint.get("base", {}).merged(paint, true)
			for key: String in settings:
				if key != "base":
					cloth.set_shader_parameter(key, settings[key])
			part.set_surface_override_material(i, cloth)
		elif RoomLight.is_needed():
			part.set_surface_override_material(i, RoomLight.adapt(original))


## Kıyafetin üstüne takılanlar kumaşın kalınlığı kadar dışarı alınır, yoksa içinde kalırlar: sırttakiler omurganın
## çevresinde genişler, boyundan göğse sarkanlar aşağı indikçe öne açılır.
func _lift_over_clothes() -> void:
	var clothes := CatLook.entry(&"clothes", _worn.get(&"clothes", CatLook.NONE))
	var thick := 0.0
	if _costumes.has(&"clothes"):
		thick = clothes.get("thick", (_costumes[&"clothes"].get_meta("extras", {}) as Dictionary).get("thick", 0.0))
	var wide := 1.0 + thick / BACK_RADIUS
	# Kanatlar bir de kıyafetin sırtındaki fiyonga, kapüşona yer açar.
	var ahead: float = clothes.get("wing_ahead", 0.0) if CatLook.entry(&"back", _worn.get(&"back", CatLook.NONE)).get("wing", false) else 0.0
	_reshape(&"back", Transform3D(Basis.from_scale(Vector3(wide, wide, 1.0)), Vector3(0, SPINE_HEIGHT * (1.0 - wide), -ahead)))
	var open := THROAT * thick / BIB
	_reshape(&"neck", Transform3D(Basis(Vector3.RIGHT, Vector3.UP - open * NECK_WAY.y, Vector3.BACK - open * NECK_WAY.z), open * NECK_AT.dot(NECK_WAY)))


## Parçanın dinlenme biçimini değiştirir; kemiklere bağlılığı bozulmaz.
func _reshape(slot: StringName, change: Transform3D) -> void:
	var part: MeshInstance3D = _costumes.get(slot)
	if not part:
		return
	var skin: Skin = part.get_meta("own_skin", part.skin)
	part.set_meta("own_skin", skin)
	if change != Transform3D.IDENTITY:
		skin = skin.duplicate()
		for i in skin.get_bind_count():
			skin.set_bind_pose(i, skin.get_bind_pose(i) * change)
	part.skin = skin
	_costume_shadows[slot].skin = skin


## Çorabın, çizmenin içinde kalan pati yastıkları çizilmez; yoksa tabanından dışarı çıkar.
func _hide_pads() -> void:
	var socks: MeshInstance3D = _costumes.get(&"paws")
	if not socks or not (socks.get_meta("extras", {}) as Dictionary).get("sole", false):
		return
	for i in trim.mesh.get_surface_count():
		if trim.mesh.surface_get_material(i).resource_name == "yastik":
			var clear := StandardMaterial3D.new()
			clear.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA_SCISSOR
			clear.albedo_color = Color(1, 1, 1, 0)
			trim.set_surface_override_material(i, clear)


## Kostümlerin altındaki tüyü kısaltır. Nerelerin örtüldüğü modellerin içinde yazılıdır (make_cat_body.py, cat_wear.py).
func _press_fur() -> void:
	var data := {}
	var strips: Array = []
	for part in _costumes.values():
		var extras: Dictionary = part.get_meta("extras", {})
		strips.append_array(extras.get("press", []))
		data.merge(extras)
	var hat: Array = data.get("hat", [0, 0, 0, 0, 1, 0, 0])
	_set_fur("hat_at", Vector3(hat[0], hat[1], hat[2]))
	_set_fur("hat_way", Vector3(hat[3], hat[4], hat[5]))
	_set_fur("hat_radius", hat[6])
	_set_fur("hat_floor", Vector4(hat[7], hat[8], hat[9], hat[10]) if hat.size() > 7 else Vector4(0, 0, 0, 1))
	var ears: Array = data.get("ears", [0, 0, 0])
	_ear_push = Vector3(ears[0], ears[1], ears[2])
	_ear_size = ears[3] if ears.size() > 3 else 1.0
	_set_fur("hat_ears", minf(_ear_size, 1.0))
	var neck: Array = data.get("neck", [0, 0, 0, 0, 1, 0, 0, 1, 0, 0])
	_set_fur("neck_at", Vector3(neck[0], neck[1], neck[2]))
	_set_fur("neck_way", Vector3(neck[3], neck[4], neck[5]))
	_set_fur("neck_half", neck[6])
	_set_fur("neck_fur", neck[7])
	_set_fur("neck_bib", Vector2(neck[8], neck[9]))
	var clothes: Dictionary = data.get("clothes", {})
	_set_fur("clothed", not clothes.is_empty())
	if clothes:
		for i in 3:
			var plane: Array = clothes.planes[i]
			_set_fur(["cloth_a", "cloth_b", "cloth_c"][i], Vector4(plane[0], plane[1], plane[2], plane[3]))
		_set_fur("cloth_hole", clothes.hole)
		_set_fur("cloth_vee", clothes.vee)
		_set_fur("cloth_fur", clothes.fur)
		_set_fur("cloth_tail", clothes.get("tail", false))
	var at: Array[Vector4] = []
	var way: Array[Vector4] = []
	var left: PackedFloat32Array = []
	for i in PRESSES:
		var strip: Array = strips[i] if i < strips.size() else [0, 0, 0, 0, 1, 0, 0, 0, 1]
		at.append(Vector4(strip[0], strip[1], strip[2], strip[6]))
		way.append(Vector4(strip[3], strip[4], strip[5], strip[7]))
		left.append(strip[8])
	_set_fur("press_at", at)
	_set_fur("press_way", way)
	_set_fur("press_fur", left)
	_set_fur("press_count", mini(strips.size(), PRESSES))


func _process(delta: float) -> void:
	if is_visible_in_tree():
		_animate(delta)


## Seçili duruşa beklemeden geçer.
func settle() -> void:
	_now = POSES.get(pose, POSES[&"stand"]).duplicate()
	_animate(0.0)


## Ensesinin dünyadaki yeri; tutulurken el buraya gelir.
func scruff() -> Vector3:
	return skeleton.global_transform * (_placed[&"neck"] * Vector3(0.0, 0.040, 0.012))


# --- Hareket ---

func _animate(delta: float) -> void:
	_time += delta
	var wanted: Dictionary = POSES.get(pose, POSES[&"stand"])
	var blend := 1.0 - exp(-POSE_SPEED * delta)
	for key: String in _now:
		_now[key] = lerp(_now[key], wanted[key], blend)
	var moving := pose == &"stand" and speed > 0.1
	_gait = move_toward(_gait, 1.0 if moving else 0.0, delta * 6.0)
	_gallop = move_toward(_gallop, 1.0 if moving and speed > RUN_SPEED else 0.0, delta * 5.0)
	var climbing := pose == &"climb" and speed > 0.05
	_scramble = move_toward(_scramble, 1.0 if climbing else 0.0, delta * 6.0)
	var stride := CLIMB_STRIDE if climbing else lerpf(0.26, 0.62, clampf(speed / 3.6, 0.0, 1.0))
	if moving or climbing:
		_phase = fposmod(_phase + speed * delta / stride, 1.0)
	_place_body()
	_place_legs(stride)
	_place_tail(delta)
	_place_face(delta)
	for bone in _placed:
		var parent := skeleton.get_bone_parent(_bone[bone])
		var local := _placed[bone]
		if parent >= 0:
			local = _placed[StringName(skeleton.get_bone_name(parent))].affine_inverse() * local
		skeleton.set_bone_pose(_bone[bone], local)
	if _turns:
		for i in _turn_order.size():
			var turn := _placed[_turn_order[i]].basis.get_rotation_quaternion()
			_turn_data[i * 4] = turn.x
			_turn_data[i * 4 + 1] = turn.y
			_turn_data[i * 4 + 2] = turn.z
			_turn_data[i * 4 + 3] = turn.w
		_turns.update(_turn_picture())


static func _turn(degrees: Vector3) -> Basis:
	return Basis.from_euler(Vector3(deg_to_rad(degrees.x), deg_to_rad(degrees.y), deg_to_rad(degrees.z)))


func _wave(offset: float, times := 1.0) -> float:
	return sin((_phase * times + offset) * TAU)


func _place_body() -> void:
	var breath: float = sin(_time * TAU / lerpf(2.6, 4.2, clampf(_now.breath - 0.8, 0.0, 1.0))) * _now.breath
	var walk := _gait * (1.0 - _gallop)
	var run := _gait * _gallop
	var lift := walk * 0.0035 * _wave(0.10, 2.0) + run * 0.016 * _wave(0.12)
	var reach := run * 0.016 * _wave(0.30)
	var hips_turn: Vector3 = _now.hips_turn + Vector3(run * 11.0 * _wave(0.55), walk * 5.0 * _wave(0.0), walk * 3.0 * _wave(0.25))
	var chest_turn: Vector3 = _now.chest_turn + Vector3(run * 10.0 * _wave(0.0), walk * -4.0 * _wave(0.0), walk * -2.0 * _wave(0.25))
	var hips := Transform3D(_turn(hips_turn), _now.hips + Vector3(0, lift + run * 0.010 * _wave(0.35), reach))
	var chest := Transform3D(_turn(chest_turn).scaled(Vector3.ONE * (1.0 + 0.012 * breath)),
			_now.chest + Vector3(0, lift - run * 0.010 * _wave(0.35) + 0.0012 * breath, -reach))
	_placed[&"root"] = Transform3D.IDENTITY
	_placed[&"hips"] = hips
	_placed[&"chest"] = chest
	# Omurga, kalçadan göğse giden yumuşak bir eğridir.
	var long := hips.origin.distance_to(chest.origin)
	var from := -hips.basis.z * long
	var to := -chest.basis.z.normalized() * long
	var hips_quat := hips.basis.get_rotation_quaternion()
	var chest_quat := chest.basis.get_rotation_quaternion()
	for i in 2:
		var bone: StringName = [&"spine1", &"spine2"][i]
		var t := (i + 1) / 3.0
		var at := hips.origin.bezier_interpolate(hips.origin + from / 3.0, chest.origin - to / 3.0, chest.origin, t)
		var way := hips.origin.bezier_derivative(hips.origin + from / 3.0, chest.origin - to / 3.0, chest.origin, t).normalized()
		var basis := Basis(hips_quat.slerp(chest_quat, t))
		basis = Basis(Quaternion(-basis.z, way)) * basis
		var offset := _rest[bone] - _rest[&"hips"].lerp(_rest[&"chest"], t)
		_placed[bone] = Transform3D(basis.scaled(Vector3.ONE * (1.0 + 0.014 * breath * (0.6 + 0.4 * i))), at + basis * Vector3(0, offset.y, 0))


func _child(parent: StringName, bone: StringName, turned: Basis) -> void:
	var up := _placed[parent]
	_placed[bone] = Transform3D(turned, up * (_rest[bone] - _rest[parent]))


func _place_legs(stride: float) -> void:
	var stance := lerpf(lerpf(0.66, 0.50, smoothstep(0.4, 1.4, speed)) - 0.09 * smoothstep(1.4, RUN_SPEED, speed), 0.34, _gallop)
	var travel := minf(stride * stance, 0.205)
	var trot := smoothstep(0.5, 1.3, speed)
	for side: float in [1.0, -1.0]:
		var tag := "r" if side > 0.0 else "l"
		var mirror := Vector3(side, 1, 1)
		var half := 0.0 if side > 0.0 else 0.5
		# Yürürken patiler sırayla, tırısta çaprazlar birlikte, koşarken önler ve arkalar ikişer ikişer basar.
		var back_step := _step(lerpf(half, 0.09 * float(side < 0.0), _gallop), stance)
		var front_step := _step(lerpf(half + lerpf(0.75, 0.5, trot), 0.52 + 0.09 * float(side > 0.0), _gallop), stance)
		_front_leg(tag, mirror, front_step, travel)
		_back_leg(tag, mirror, back_step, travel)


## Bir patinin adımın neresinde olduğu: (geriye konum -1..1, kalkış 0..1, savrulma payı).
func _step(offset: float, stance: float) -> Vector3:
	var at := fposmod(_phase + offset, 1.0)
	if at < stance:
		return Vector3(at / stance * 2.0 - 1.0, 0.0, 0.0)
	var swing := (at - stance) / (1.0 - stance)
	return Vector3(cos(swing * PI), sin(swing * PI), sin(swing * TAU))


func _front_leg(tag: String, mirror: Vector3, step: Vector3, travel: float) -> void:
	var arm := StringName("arm_" + tag)
	var fore := StringName("fore_" + tag)
	var paw := StringName("paw_" + tag)
	var sole: Vector3 = _now.front * mirror
	var turn: Vector3 = _now.front_turn
	sole += Vector3(0, step.y * lerpf(0.026, 0.040, _gallop), step.x * travel * 0.5) * _gait
	# Duvarda patiler yukarıya uzanır, gövde onlara doğru çekilir.
	sole += Vector3(0, -step.x * CLIMB_STRIDE * 0.25, step.y * CLIMB_LIFT) * _scramble
	turn.x -= (step.y * 34.0 + maxf(step.x, 0.0) * 10.0) * _gait
	var paw_basis := _turn(turn * Vector3(1, mirror.x, mirror.x))
	var wrist := sole + paw_basis * (_rest[paw] - Vector3(_rest[paw].x, 0, _rest[paw].z - 0.0125))
	var chest := _placed[&"chest"].orthonormalized()
	var shoulder := chest * (_rest[arm] - _rest[&"chest"])
	var out := Vector3(sin(deg_to_rad(_now.elbow)) * mirror.x, 0.0, 1.0)
	_limb(arm, fore, paw, shoulder, wrist, chest.basis * out + Vector3(0, 0, 0.6), 1.0)
	_placed[paw] = Transform3D(paw_basis, wrist)


func _back_leg(tag: String, mirror: Vector3, step: Vector3, travel: float) -> void:
	var thigh := StringName("thigh_" + tag)
	var shin := StringName("shin_" + tag)
	var foot := StringName("foot_" + tag)
	var toe := StringName("toe_" + tag)
	var sole: Vector3 = _now.back * mirror
	var turn: Vector3 = _now.back_turn
	sole += Vector3(0, step.y * lerpf(0.022, 0.038, _gallop), step.x * travel * 0.5) * _gait
	sole += Vector3(0, -step.x * CLIMB_STRIDE * 0.20, step.y * CLIMB_LIFT) * _scramble
	turn.x -= (step.y * 26.0 + maxf(step.x, 0.0) * 18.0) * _gait
	var toe_basis := _turn(turn * Vector3(1, mirror.x, mirror.x))
	var toe_at := sole + toe_basis * (_rest[toe] - Vector3(_rest[toe].x, 0, _rest[toe].z - 0.014))
	# Topuk yere inerken tarak kemiği parmak ekleminin çevresinde geriye yatar.
	var heel: float = 48.0 * _now.heel - (step.y * 6.0 + maxf(step.x, 0.0) * 10.0) * _gait
	var foot_basis := toe_basis * Basis(Vector3.RIGHT, deg_to_rad(heel))
	var hock := toe_at + foot_basis * (_rest[foot] - _rest[toe])
	var hips := _placed[&"hips"].orthonormalized()
	var hip := hips * (_rest[thigh] - _rest[&"hips"])
	var out := Vector3(sin(deg_to_rad(_now.knee)) * mirror.x, 0.0, -1.0)
	_limb(thigh, shin, foot, hip, hock, toe_basis * out + hips.basis * out, -1.0)
	_placed[foot] = Transform3D(foot_basis, hock)
	_placed[toe] = Transform3D(toe_basis, toe_at)


## İki kemikli bacak: pole dizin ya da dirseğin gösterdiği yön, sign dizin öne mi arkaya mı büküldüğü.
func _limb(upper: StringName, lower: StringName, end: StringName, from: Vector3, to: Vector3, pole: Vector3, sign: float) -> void:
	var a := _rest[upper].distance_to(_rest[lower])
	var b := _rest[lower].distance_to(_rest[end])
	var gap := to - from
	var long := maxf(gap.length(), 0.001)
	# Yetişemeyen bacak biraz uzar.
	var grow := maxf(1.0, long / ((a + b) * 0.995))
	a *= grow
	b *= grow
	long = maxf(long, absf(a - b) * 1.02)
	var way := gap.normalized()
	var along := (a * a - b * b + long * long) / (2.0 * long)
	var bend := (pole - way * pole.dot(way)).normalized()
	var middle := from + way * along + bend * sqrt(maxf(a * a - along * along, 0.0))
	var side := bend.cross(way) * sign
	_placed[upper] = Transform3D(_aim(_rest[lower] - _rest[upper], middle - from, side), from)
	_placed[lower] = Transform3D(_aim(_rest[end] - _rest[lower], to - middle, side), middle)


## Dinlenirken rest yönünde duran kemiği way yönüne çevirir; side kemiğin yanı (dinlenirken +X).
static func _aim(rest: Vector3, way: Vector3, side: Vector3) -> Basis:
	return _axes(way, side) * _axes(rest, Vector3.RIGHT).transposed()


static func _axes(way: Vector3, side: Vector3) -> Basis:
	var y := way.normalized()
	var x := (side - y * side.dot(y)).normalized()
	return Basis(x, y, x.cross(y))


func _place_tail(delta: float) -> void:
	var walk := _gait * (1.0 - _gallop)
	var run := _gait * _gallop
	_tail_sway += delta * lerpf(1.0, 2.2, _gait)
	var asleep: float = clampf((_now.lid - 0.7) * 4.0, 0.0, 1.0)
	var angle: Vector2 = _now.tail
	angle = angle.lerp(Vector2(20.0, 0.0), run) + Vector2(3.0 * walk * _wave(0.2, 2.0), 4.0 * walk * _wave(0.1))
	var curl: Vector2 = _now.curl
	var tip: Vector2 = _now.tip
	curl = curl.lerp(Vector2(-3.0, 0.0), run)
	tip = tip.lerp(Vector2(5.0, 0.0), run)
	var at := _placed[&"hips"].orthonormalized() * (_rest[&"tail1"] - _rest[&"hips"])
	var long := _rest[&"tail1"].distance_to(_rest[&"tail2"])
	var rest_way := (_rest[&"tail2"] - _rest[&"tail1"]).normalized()
	for i in TAIL_BONES:
		var far := float(i) / (TAIL_BONES - 1)
		var part := tip if i >= TAIL_BONES / 2 else curl
		angle += part
		# Kuyruk hiç durmaz: ucuna doğru büyüyen yavaş bir salınım.
		var sway := sin(_tail_sway * 1.7 - far * 2.2) * far * lerpf(9.0, 14.0, run) * (1.0 - 0.85 * asleep)
		var pitch := deg_to_rad(angle.x + run * 10.0 * sin(_phase * TAU - far * 2.4))
		var yaw := deg_to_rad(angle.y + sway)
		var way := Vector3(sin(yaw) * cos(pitch), sin(pitch), cos(yaw) * cos(pitch))
		# Yere değen kuyruk yere yatar.
		var low := TAIL_RADIUS - (at.y + way.y * long)
		if low > 0.0:
			way.y = clampf(way.y + low / long * _now.ground, -1.0, 1.0)
			way = way.normalized()
		_placed[StringName("tail%d" % (i + 1))] = Transform3D(_aim(rest_way, way, Vector3(cos(yaw), 0, -sin(yaw))), at)
		at += way * long


func _place_face(delta: float) -> void:
	var chest := _placed[&"chest"].orthonormalized()
	var walk := _gait * (1.0 - _gallop)
	var run := _gait * _gallop
	var idle := Vector2(sin(_time * 0.43) * 2.0 + sin(_time * 1.07 + 1.0), sin(_time * 0.61 + 2.0) * 1.5) * (0.0 if pose == &"sleep" else 1.0)
	_look = _look.lerp(_wanted_look(), 1.0 - exp(-8.0 * delta)) if delta > 0.0 else _wanted_look()
	var neck_basis := chest.basis * _turn(_now.neck + Vector3(_look.x * 0.25, _look.y * 0.35, 0))
	_placed[&"neck"] = Transform3D(neck_basis, chest * (_rest[&"neck"] - _rest[&"chest"]))
	var head_turn: Vector3 = _now.head + Vector3(_look.x + idle.y + run * 3.0 * _wave(0.6), _look.y + idle.x, -_look.y * 0.08)
	var head_at: Vector3 = _placed[&"neck"] * (_rest[&"head"] - _rest[&"neck"])
	head_at.y -= walk * 0.002 * _wave(0.10, 2.0)
	_placed[&"head"] = Transform3D(_turn(head_turn).scaled(Vector3.ONE * HEAD_SIZE), head_at)

	_flick_wait -= delta
	if _flick_wait <= 0.0:
		_flick_wait = randf_range(1.2, 5.0)
		_flick[randi() % 2] = 1.0
	for i in 2:
		var side := 1.0 - 2.0 * i
		var tag := "r" if i == 0 else "l"
		_flick[i] = maxf(0.0, _flick[i] - delta * 3.6)
		var twitch := sin(_flick[i] * PI * 2.0) * _flick[i]
		var ears: Vector2 = _now.ears
		var ear := _turn(Vector3(ears.x + _ear_push.x + twitch * 9.0, side * -(ears.y + twitch * 16.0), side * -(ears.y * 0.8 + _ear_push.y)))
		var ear_name := StringName("ear_" + tag)
		_child(&"head", ear_name, _placed[&"head"].basis * ear.scaled(Vector3.ONE * _ear_size))
		_placed[ear_name].origin += _placed[&"head"].basis.x * side * _ear_push.z
		_child(&"head", StringName("eye_" + tag), _placed[&"head"].basis * _turn(Vector3(clampf(_look.x * 0.35, -9, 9), clampf(_look.y * 0.35 + idle.x * 0.8, -14, 14), 0)))
	_blink(delta)


## Bakılacak yerin başa göre açısı (yukarı, sola; derece).
func _wanted_look() -> Vector2:
	if not look_target is Vector3 or pose == &"sleep":
		return Vector2.ZERO
	var way: Vector3 = to_local(look_target) - (_placed[&"chest"] * Vector3(0, 0.09, -0.08))
	if way.length() < 0.02:
		return Vector2.ZERO
	var yaw := rad_to_deg(atan2(-way.x, -way.z))
	var pitch := rad_to_deg(atan2(way.y, Vector2(way.x, way.z).length()))
	# Arkasındaki şeye boynunu koparmadan bakar.
	if absf(yaw) > 120.0:
		yaw = signf(yaw) * maxf(0.0, 180.0 - absf(yaw))
	return Vector2(clampf(pitch, -38.0, 42.0), clampf(yaw, -72.0, 72.0))


func _blink(delta: float) -> void:
	_blink_wait -= delta
	if _blink_wait <= 0.0:
		_blink_time = 0.0
		_blink_wait = 0.24 if randf() < 0.18 else randf_range(1.8, 5.5)
	var shut: float = _now.lid
	if _blink_time >= 0.0:
		_blink_time += delta
		var t := _blink_time / 0.20
		shut = maxf(shut, sin(clampf(t, 0.0, 1.0) * PI))
		if t >= 1.0:
			_blink_time = -1.0
	fur.set("blend_shapes/half", 1.0 - absf(shut * 2.0 - 1.0))
	fur.set("blend_shapes/shut", maxf(0.0, shut * 2.0 - 1.0))
