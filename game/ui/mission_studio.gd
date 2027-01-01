class_name MissionStudio
extends Node
## Görev kartlarının resimleri: görevde aranan eşya, kendi ışığı olan küçük bir sahnede durur. Oyuncunun bitirdiği
## görevde, varsa kendi çektiği fotoğraf kullanılır.
##
## Resimler birer birer çekilir ve oyun kapanana kadar saklanır.

const STILL := preload("res://game/world/still.gd")
const SCRATCH := preload("res://game/missions/salon/tirmik.gd")
## Kazı kazan panosunun folyosu; modelde yoktur, görev başlayınca takılır.
const FOIL := "folyo"
## Kendi betiği olanlar. Fındık: [MOUSE, yer, dönüş, kıyafet, duruş]; uğur böceği: [BUG, yer, dönüş].
const MOUSE := "fındık"
const BUG := "uğur böceği"
## Görevin eşyası: modeli (yoksa boş), rengi, dönüşü (derece). Sonrakiler yanına konan parçalardır: [model, yer, dönüş, renk].
const ART: Dictionary[StringName, Array] = {
	&"sangir": ["props/vazo_yuvarlak", Color(0.96, 0.62, 0.70), 0.0, ["props/vazo_yuvarlak_parcalar", Vector3(0.20, 0.0, -0.10), 0.0, Color(0.96, 0.62, 0.70)]],
	&"tirmik": ["props/kazi_kazan", Color(1.0, 0.72, 0.80), 0.0, [FOIL, Vector3.ZERO, 0.0, Color.WHITE]],
	&"kutu": ["props/karton_orta", Color(0.90, 0.72, 0.52), 28.0],
	&"bocek": ["", Color.WHITE, 0.0, [BUG, Vector3(-0.030, 0.0, 0.05), 34.0], [BUG, Vector3(0.065, 0.0, -0.09), -28.0]],
	&"galeri": ["props/tablo_manzara", Color(1.0, 0.80, 0.86), -14.0],
	&"havuz": ["props/top_havuzu", Color(0.62, 0.86, 0.95), 20.0],
	&"kucak": ["props/orgu", Color(0.96, 0.56, 0.66), 20.0],
	&"piyano": ["props/piyano", Color(1.0, 0.72, 0.80), 28.0],
	&"kadife": ["props/koltuk", Color(0.80, 0.70, 0.96), 30.0],
	&"zirve": ["props/kedi_cani", Color(1.0, 0.80, 0.36), 0.0],
	&"supurge": ["props/robot_supurge", Color(0.70, 0.86, 0.98), 25.0, ["props/toz_tavsani", Vector3(0.32, 0.0, -0.18), -30.0, Color.WHITE]],
	&"satranc": ["props/vezir", Color(0.98, 0.94, 0.86), 0.0, ["props/at", Vector3(0.05, 0.0, -0.03), 40.0, Color(0.42, 0.26, 0.34)]],
	&"domino": ["props/domino", Color(1.0, 0.72, 0.52), 28.0, ["props/domino", Vector3(0.09, 0.0, 0.0), 28.0, Color(0.55, 0.80, 0.96)], ["props/domino", Vector3(-0.09, 0.0, 0.0), 28.0, Color(0.74, 0.66, 0.96)]],
	&"yumak": ["props/yumak", Color(0.94, 0.30, 0.38), 0.0],
	&"balon": ["props/balon", Color(1.0, 0.52, 0.62), 0.0, ["props/balon", Vector3(0.24, 0.06, 0.06), 20.0, Color(0.50, 0.74, 1.0)]],
	&"vazo": ["props/vazo_uzun", Color(0.62, 0.82, 0.98), 0.0, ["props/vazo_yuvarlak", Vector3(0.14, 0.0, -0.05), 0.0, Color(1.0, 0.80, 0.52)]],
	&"balikekran": ["props/televizyon", Color(0.96, 0.62, 0.70), 16.0],
	&"sarkac": ["props/ayakli_saat", Color(0.80, 0.56, 0.42), 20.0],
	&"soba": ["house/anahtar", Color(0.86, 0.26, 0.22), 30.0],
	&"lav": ["props/kanepe", Color(0.98, 0.52, 0.36), 24.0],
	&"teker": ["props/kedi_tekeri", Color(0.62, 0.84, 0.96), 30.0, ["props/kedi_tekeri_cark", CatWheel.AXLE, 30.0, Color(0.62, 0.84, 0.96)]],
	&"miyavoke": ["props/mikrofon", Color(1.0, 0.62, 0.76), 10.0],
	&"pasta": ["props/pasta", Color(0.90, 0.66, 0.40), 25.0],
	&"misir": ["props/misir_makinesi", Color(0.96, 0.42, 0.44), 22.0],
	&"ziyafet": ["props/peynir", Color(1.0, 0.80, 0.34), 30.0, [MOUSE, Vector3(-0.035, 0.0, -0.105), 12.0, &"asci", &"cheer"]],
	&"buzdolabi": ["props/buzdolabi", Color(0.98, 0.78, 0.86), 24.0],
	&"un": ["props/un_cuvali", Color(0.98, 0.94, 0.86), 15.0],
	&"kurabiye": ["props/kurabiye_kedi", Color(0.90, 0.68, 0.42), 0.0],
	&"sut": ["props/surahi", Color(0.96, 0.97, 1.0), 20.0],
	&"hapsu": ["props/karabiber", Color(0.40, 0.30, 0.28), 0.0],
	&"kapak": ["props/tava", Color(0.96, 0.52, 0.52), 20.0],
	&"posta": ["props/mektup", Color(1.0, 0.94, 0.86), 20.0],
	&"smoothie": ["props/blender_makinesi", Color(1.0, 0.62, 0.72), 20.0],
	&"kasik": ["props/tahta_kasik", Color(0.86, 0.64, 0.42), 35.0],
	&"kruvasan": ["props/kruvasan", Color(0.95, 0.70, 0.38), 15.0],
	&"recel": ["props/kavanoz", Color(0.82, 0.14, 0.20), 0.0],
	&"raf": ["house/anahtar", Color(0.95, 0.70, 0.22), 30.0],
	&"bowling": ["props/lobut", Color(0.80, 0.30, 0.26), 0.0, ["props/elma", Vector3(0.16, 0.0, -0.06), 0.0, Color(0.90, 0.26, 0.28)]],
	&"ninja": ["props/karpuz_yari", Color(0.94, 0.36, 0.42), 0.0],
	&"parkur": ["props/bayrak", Color(1.0, 0.45, 0.60), 25.0],
	&"ordek": ["props/ordek", Color(1.0, 0.84, 0.30), 20.0],
	&"macun": ["props/dis_macunu", Color(0.80, 0.94, 1.0), 25.0],
	&"kurutma": ["props/fon_makinesi", Color(1.0, 0.68, 0.78), 25.0],
	&"bugu": ["props/ayna", Color(1.0, 0.74, 0.82), 10.0],
	&"baskul": ["props/baskul", Color(0.98, 0.82, 0.88), 20.0],
	&"kopuk": ["props/sampuan", Color(0.62, 0.86, 0.78), 15.0],
	&"camasir": ["props/camasir_makinesi", Color(0.98, 0.92, 0.96), 24.0],
	&"gozluk": ["props/gozluk", Color(0.98, 0.78, 0.30), 20.0],
	&"terlik": ["props/terlik", Color(1.0, 0.62, 0.74), 25.0, ["props/terlik", Vector3(0.12, 0.0, 0.0), 25.0, Color(1.0, 0.62, 0.74)]],
	&"havlu": ["props/havlu", Color(0.98, 0.70, 0.80), 20.0],
	&"semsiye": ["props/semsiye_acik", Color(1.0, 0.60, 0.72), 20.0],
	&"kagit": ["props/tuvalet_kagidi", Color(0.99, 0.97, 0.95), 25.0],
	&"oje": ["props/oje", Color(1.0, 0.36, 0.58), 0.0, ["props/oje", Vector3(0.06, 0.0, 0.0), 20.0, Color(0.24, 0.76, 0.86)], ["props/oje", Vector3(-0.06, 0.0, 0.0), -20.0, Color(1.0, 0.78, 0.24)]],
	&"dus": ["props/kuvet", Color(0.98, 0.94, 0.98), 28.0],
	&"lavabo": ["house/anahtar", Color(0.28, 0.58, 0.82), 30.0],
	&"pist": ["props/sabun", Color(0.98, 0.72, 0.84), 25.0],
	&"saklambac": ["props/findik_kapisi", Color(1.0, 0.72, 0.80), 12.0, [MOUSE, Vector3(0.060, 0.0, 0.16), -14.0, &"dedektif", &"think"]],
	&"balonpatlat": ["props/balon_makinesi", Color(0.56, 0.78, 0.98), 20.0],
	&"tuy": ["props/yastik", Color(0.98, 0.70, 0.80), 20.0],
	&"yildiz": ["props/yildiz_para", Color(1.0, 0.84, 0.40), 12.0],
	&"defile": ["", Color.WHITE, 0.0, [MOUSE, Vector3(0.0, 0.0, 0.05), 8.0, &"super", &"cheer"], [MOUSE, Vector3(-0.135, 0.0, -0.03), 26.0, &"cilek", &"wave"], [MOUSE, Vector3(0.135, 0.0, -0.03), -20.0, &"korsan", &"point"]],
	&"sapka": ["props/sapka", Color(0.98, 0.62, 0.52), 15.0],
	&"klavye": ["props/laptop", Color(0.80, 0.84, 0.96), 20.0],
	&"oteki": ["props/makyaj_masasi", Color(1.0, 0.78, 0.86), 18.0],
	&"guguk": ["props/guguklu_saat", Color(0.66, 0.90, 0.79), 16.0],
	&"pelus": ["props/pelus_tavsan", Color(0.98, 0.72, 0.80), 10.0],
	&"ressam": ["props/boya_kabi", Color(0.98, 0.42, 0.60), 0.0, ["props/boya_kabi", Vector3(0.20, 0.0, 0.0), 0.0, Color(0.30, 0.68, 0.94)], ["props/boya_kabi", Vector3(-0.20, 0.0, 0.0), 0.0, Color(1.0, 0.76, 0.22)]],
	&"alarm": ["props/calar_saat", Color(0.96, 0.42, 0.48), 12.0],
	&"kale": ["props/cadir", Color(0.98, 0.72, 0.80), 18.0],
	&"dolap": ["props/sapka_kutusu", Color(0.78, 0.70, 0.98), 15.0],
	&"muzik": ["props/muzik_kutusu", Color(1.0, 0.72, 0.80), 25.0],
	&"bavul": ["props/bavul_acik", Color(0.62, 0.82, 0.78), 22.0],
	&"battaniye": ["props/battaniye", Color(0.98, 0.74, 0.78), 18.0],
	&"yastik": ["house/anahtar", Color(0.62, 0.42, 0.78), 30.0],
	&"isik": ["props/ay_lamba", Color(1.0, 0.86, 0.46), 0.0],
	&"pence": ["props/pence_makinesi", Color(1.0, 0.62, 0.74), 24.0],
	&"trambolin": ["props/trambolin", Color(0.62, 0.84, 0.98), 20.0, ["props/yildiz_para", Vector3(0.0, 0.62, 0.0), 12.0, Color(1.0, 0.84, 0.40)]],
	&"final": ["house/asma_kilit", Color(0.90, 0.34, 0.40), 0.0],
}
## Yassı eşyaların görevleri: önden bakınca yalnız kenarı görünür, resmi tepeden çekilir.
const FLAT: Array[StringName] = [&"kurabiye", &"posta", &"kapak", &"kucak", &"tuy", &"baskul", &"ressam", &"havlu", &"soba", &"raf", &"lavabo", &"yastik", &"kasik"]
## Karttaki ve sağdaki büyük resmin boyu (piksel).
const PICTURE := Vector2i(400, 288)
const BIG := Vector2i(720, 324)
const FOV := 20.0
## Kameranın eşyaya yukarıdan bakışı (derece; yassı eşyada ikincisi) ve kenarda kalan boşluk.
const DOWN := 16.0
const DOWN_FLAT := 50.0
const ROOM := 1.16
const SHOT_FRAMES := 2
## Küçük resimde renkler solmasın diye: parlaklık, kontrast, doygunluk.
const VIVID := Vector3(0.97, 1.12, 1.55)
const COVER := AABB(Vector3(-0.9, -0.1, -0.9), Vector3(1.8, 2.1, 1.8))

static var _pictures: Dictionary[String, Texture2D] = {}

var _studio: SubViewport
var _camera: Camera3D
var _stand: Node3D
var _lamp: WebSun
## Resmi çekilecekler ve çekilmekte olan: [görev, kart, büyük mü].
var _queue: Array[Array] = []
var _shooting := []
var _wait := 0


## Görevin resmini isteyen karta koyar; saklanan varsa hemen, yoksa sırası gelince.
func portray(id: StringName, picture: ClosetPhoto, big := false) -> void:
	var key := _key(id, big)
	if _pictures.has(key):
		picture.texture = _pictures[key]
		return
	# Sağdaki resim öne geçer: oyuncu ona bakıyor.
	if big:
		_queue.push_front([id, picture, big])
	else:
		_queue.append([id, picture, big])
	set_process(true)


## Bekleyen resimlerden vazgeçilir; çekilmekte olan biter.
func forget() -> void:
	_queue.clear()


func is_drawing() -> bool:
	return not _queue.is_empty() or not _shooting.is_empty()


## Oyuncunun fotoğrafı varsa resim odur.
static func _key(id: StringName, big: bool) -> String:
	return ("foto/" if _has_photo(id) else "eşya/") + id + ("/büyük" if big else "")


static func _has_photo(id: StringName) -> bool:
	return Save.is_done(id) and FileAccess.file_exists(PhotoBooth.path_of(id))


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	set_process(false)


func _process(_delta: float) -> void:
	if DisplayServer.get_name() == "headless":
		_queue.clear()
	if _shooting:
		_wait -= 1
		if _wait > 0:
			return
		var shot := _studio.get_texture().get_image()
		shot.adjust_bcs(VIVID.x, VIVID.y, VIVID.z)
		_keep(_shooting, ImageTexture.create_from_image(shot))
		_shooting = []
	while not _queue.is_empty():
		var next: Array = _queue.pop_front()
		if not is_instance_valid(next[1]):
			continue
		var key := _key(next[0], next[2])
		if _pictures.has(key):
			_keep(next, _pictures[key])
			continue
		if _has_photo(next[0]):
			var photo := Image.load_from_file(PhotoBooth.path_of(next[0]))
			if photo:
				_keep(next, ImageTexture.create_from_image(photo))
				return
		_shoot(next)
		return
	_sleep()


func _keep(shot: Array, made: Texture2D) -> void:
	_pictures[_key(shot[0], shot[2])] = made
	if is_instance_valid(shot[1]):
		(shot[1] as ClosetPhoto).texture = made


func _sleep() -> void:
	set_process(false)
	if _studio:
		_studio.render_target_update_mode = SubViewport.UPDATE_DISABLED
		if _lamp:
			_lamp.run(false)
		Ui.clear(_stand)


func _build() -> void:
	_studio = ClosetStudio.world(PICTURE)
	add_child(_studio)
	_stand = Node3D.new()
	_studio.add_child(_stand)
	_camera = Camera3D.new()
	_camera.fov = FOV
	_camera.near = 0.02
	_camera.cull_mask &= ~RoomLight.HOUSE_LAYER
	_studio.add_child(_camera)
	if RoomLight.is_needed():
		_lamp = WebSun.over_stage(_studio.get_meta(&"lamp"), COVER)
		_studio.add_child(_lamp)


func _shoot(next: Array) -> void:
	if _studio == null:
		_build()
	_shooting = next
	_wait = SHOT_FRAMES
	_studio.size = BIG if next[2] else PICTURE
	Ui.clear(_stand)
	_show(ART.get(next[0], ["props/yildiz_para", Color(1.0, 0.84, 0.40), 0.0]))
	_frame(deg_to_rad(DOWN_FLAT if next[0] in FLAT else DOWN))
	if _lamp:
		_lamp.run(true)
	_studio.render_target_update_mode = SubViewport.UPDATE_ALWAYS


func _show(art: Array) -> void:
	if art[0]:
		_put(art[0], Vector3.ZERO, art[2], art[1])
	for piece: Array in art.slice(3):
		match piece[0]:
			FOIL:
				_put_foil()
			MOUSE:
				_stand.add_child(_posing(piece[3], piece[4]))
				_turn(_stand.get_child(-1), piece[1], piece[2])
			BUG:
				var bug := Ladybird.new()
				bug.process_mode = Node.PROCESS_MODE_DISABLED
				_stand.add_child(bug)
				_turn(bug, piece[1], piece[2])
			_:
				_put(piece[0], piece[1], piece[2], piece[3])


## Kıpırdamadan duran Fındık; duruşu ağaca girmeden söylenir ki oraya yavaş yavaş varmasın.
func _posing(outfit: StringName, pose: StringName) -> Findik:
	var findik := Findik.new()
	findik.follows_save = false
	findik.process_mode = Node.PROCESS_MODE_DISABLED
	findik.pose = pose
	findik.ready.connect(findik.wear.bind(outfit))
	return findik


## Birkaç yerinden kazınmış folyo.
func _put_foil() -> void:
	var mask := Image.create_empty(SCRATCH.WIDE, SCRATCH.TALL, false, Image.FORMAT_R8)
	for claw in 9:
		var x := 22 + claw * 13 + 26 * (claw / 5)
		for y in range(26 + claw % 5 * 5, 122 - claw % 3 * 9):
			mask.fill_rect(Rect2i(x + y / 3, y, 7, 1), Color.WHITE)
	var paint := ShaderMaterial.new()
	paint.shader = load("res://game/world/toys/scratch_card.gdshader")
	paint.set_shader_parameter("card", load("res://assets/textures/kazi_kazan.jpg"))
	paint.set_shader_parameter("mask", ImageTexture.create_from_image(mask))
	var sheet := QuadMesh.new()
	sheet.size = SCRATCH.SIZE
	sheet.material = paint
	var foil := MeshInstance3D.new()
	foil.mesh = sheet
	foil.position = SCRATCH.MIDDLE
	var frame := Node3D.new()
	frame.rotation.y = PI
	frame.add_child(foil)
	_stand.add_child(frame)


## Modeller öne (+z) bakar, kamera ise -z yönündedir.
func _put(model: String, at: Vector3, yaw: float, tint: Color) -> void:
	var piece: Node3D = STILL.new()
	_stand.add_child(piece)
	piece.show_model(load("res://assets/%s.glb" % model), tint)
	_dull(piece)
	_turn(piece, at, yaw)


func _turn(piece: Node3D, at: Vector3, yaw: float) -> void:
	piece.transform = Transform3D(Basis(Vector3.UP, PI + deg_to_rad(yaw)), at.rotated(Vector3.UP, PI))


## Stüdyoda yansıyacak bir oda yok: anahtar, ayna gibi madeni yüzler kapkara çıkmasın diye boyaya döner.
func _dull(piece: Node3D) -> void:
	for mesh: MeshInstance3D in piece.find_children("*", "MeshInstance3D", true, false):
		for i in mesh.mesh.get_surface_count():
			var paint := mesh.get_active_material(i) as BaseMaterial3D
			if paint and paint.metallic > 0.4:
				paint = paint.duplicate()
				paint.metallic = 0.15
				paint.roughness = maxf(paint.roughness, 0.35)
				mesh.set_surface_override_material(i, paint)


## Kamera, parçaların köşelerini tam içine alacak kadar geri çekilir.
func _frame(down: float) -> void:
	var points: PackedVector3Array = []
	for mesh: MeshInstance3D in _stand.find_children("*", "MeshInstance3D", true, false):
		if mesh.mesh == null or not mesh.is_visible_in_tree():
			continue
		var place := mesh.global_transform
		for i in 8:
			points.append(place * mesh.mesh.get_aabb().get_endpoint(i))
	if points.is_empty():
		return
	var look := Basis.looking_at(Vector3(0.0, -sin(down), cos(down)))
	var low := Vector3.INF
	var high := -Vector3.INF
	for point in points:
		var seen := point * look
		low = low.min(seen)
		high = high.max(seen)
	var half := (high - low) * 0.5
	var slope := tan(deg_to_rad(FOV) * 0.5)
	var wide := slope * _studio.size.x / _studio.size.y
	var far := maxf(half.y / slope, half.x / wide) * ROOM + half.z
	_camera.global_transform = Transform3D(look, look * ((low + high) * 0.5) + look.z * far)
