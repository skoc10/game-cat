class_name Painting
extends Node3D
## Kedinin tablosu: yerde duran tuvale pati izleri basılır, bitince yatak odasının duvarına asılır.
## Resim kayıtla birlikte saklanır; oyun yeniden açılınca duvardaki yerindedir.

## Resmin boyu (metre) ve nokta sayısı.
const SIZE := Vector2(1.00, 0.70)
const DOTS := Vector2i(800, 560)
const PAPER := Color(1.0, 0.985, 0.965)
const FACE := 0.0175
## Çadırın üstünde, doğuya bakan duvardaki yeri.
const WALL := Vector3(5.823, 2.03, 1.95)
## İzin resmi bu kadar noktaya küçültülür ve bu kadar yöne çevrilmiş hali saklanır.
const STAMP := 128
const TURNS := 24

static var _source: Image
static var _masks := {}

var _image: Image
var _texture: ImageTexture
var _frame: Node3D
## Resme iz eklendi ama ekrandaki doku daha yenilenmedi.
var _is_stale := false


static func _on_wall() -> Transform3D:
	return Transform3D(Basis(Vector3.UP, PI / 2.0) * Basis(Vector3.RIGHT, PI / 2.0), WALL)


## Daha önce yapılmış tabloyu duvara asar.
static func hang_saved(house: Node3D) -> void:
	if not FileAccess.file_exists(Save.painting):
		return
	var picture := Image.load_from_file(Save.painting)
	if picture == null or picture.is_empty():
		return
	var made := Painting.new()
	made.name = "Tablo"
	house.add_child(made)
	made.start(picture)
	made.transform = _on_wall()


## Boş tuvali ya da verilen resmi gösterir.
func start(picture: Image = null) -> void:
	_image = picture if picture else Image.create_empty(DOTS.x, DOTS.y, false, Image.FORMAT_RGBA8)
	if picture == null:
		_image.fill(PAPER)
	elif _image.get_format() != Image.FORMAT_RGBA8:
		_image.convert(Image.FORMAT_RGBA8)
	if picture:
		_image.generate_mipmaps()
	_texture = ImageTexture.create_from_image(_image)
	_frame = Node3D.new()
	_frame.set_script(load("res://game/world/still.gd"))
	add_child(_frame)
	_frame.show_model(load("res://assets/props/tuval.glb"))
	var paint := StandardMaterial3D.new()
	paint.albedo_texture = _texture
	paint.roughness = 0.85
	paint.metallic_specular = 0.25
	var sheet := PlaneMesh.new()
	sheet.size = SIZE
	sheet.material = RoomLight.adapt(paint)
	var face := MeshInstance3D.new()
	face.mesh = sheet
	face.position = Vector3.UP * FACE
	face.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_frame.add_child(face)


## Dünyadaki bu noktaya bir pati izi basar. Tuvalin dışındaysa false.
func stamp(at: Vector3, forward: Vector3, size: float, color: Color, strength: float) -> bool:
	var spot := to_local(at)
	if absf(spot.x) > SIZE.x * 0.5 - size * 0.25 or absf(spot.z) > SIZE.y * 0.5 - size * 0.25:
		return false
	var way := global_basis.inverse() * forward
	var dots := int(size / SIZE.x * DOTS.x)
	var middle := Vector2((spot.x / SIZE.x + 0.5) * DOTS.x, (spot.z / SIZE.y + 0.5) * DOTS.y)
	_image.blend_rect(_paw(dots, atan2(way.x, -way.z), color, strength), Rect2i(0, 0, dots, dots), Vector2i(middle) - Vector2i.ONE * (dots / 2))
	_is_stale = true
	return true


func _process(_delta: float) -> void:
	if _is_stale:
		_is_stale = false
		_texture.update(_image)


## Verilen yöne bakan, bu renge boyanmış pati izi.
static func _paw(dots: int, turn: float, color: Color, strength: float) -> Image:
	var mask := _mask(dots, posmod(roundi(turn / TAU * TURNS), TURNS))
	var paint := PackedByteArray()
	paint.resize(dots * dots * 4)
	var places: PackedInt32Array = mask[0]
	var covers: PackedFloat32Array = mask[1]
	var full := strength * 255.0
	for i in places.size():
		var place := places[i]
		paint[place] = color.r8
		paint[place + 1] = color.g8
		paint[place + 2] = color.b8
		paint[place + 3] = int(covers[i] * full)
	return Image.create_from_data(dots, dots, false, Image.FORMAT_RGBA8, paint)


## İzin çevrilmiş halinin boyalı noktaları: verideki yerleri ve örtücülükleri. Bir kez hesaplanır.
static func _mask(dots: int, step: int) -> Array:
	var key := Vector2i(dots, step)
	if _masks.has(key):
		return _masks[key]
	if _source == null:
		_source = (load("res://assets/textures/pati_izi.png") as Texture2D).get_image()
		if _source.is_compressed():
			_source.decompress()
		_source.convert(Image.FORMAT_RGBA8)
		_source.resize(STAMP, STAMP, Image.INTERPOLATE_LANCZOS)
	var turn := TAU * step / TURNS
	var right := Vector2(cos(turn), sin(turn)) * STAMP / dots
	var down := Vector2(-sin(turn), cos(turn)) * STAMP / dots
	var places := PackedInt32Array()
	var covers := PackedFloat32Array()
	var half := dots * 0.5
	var middle := Vector2.ONE * STAMP * 0.5
	for y in dots:
		for x in dots:
			var way := Vector2(x + 0.5 - half, y + 0.5 - half)
			# Resmin yukarısı kedinin baktığı yöne gelir.
			var from := middle + Vector2(way.dot(right), way.dot(down))
			var cover := 0.0
			for shift: Vector2 in [Vector2(-0.5, -0.5), Vector2(0.5, 0.5)]:
				var dot := Vector2i(from + shift)
				if dot.x >= 0 and dot.y >= 0 and dot.x < STAMP and dot.y < STAMP:
					cover += _source.get_pixelv(dot).a * 0.5
			if cover > 0.02:
				places.append((y * dots + x) * 4)
				covers.append(cover)
	_masks[key] = [places, covers]
	return _masks[key]


## Resmi kaydın yanına yazar; bundan sonra uzaktan da bakılacağı için küçük boyları da üretilir.
func store() -> void:
	_image.save_png(Save.painting)
	_is_stale = false
	_image.generate_mipmaps()
	_texture.set_image(_image)


## Tuval yerden havalanır, döne döne duvardaki yerine asılır.
func fly_to_wall() -> void:
	for old in get_parent().get_children():
		if old is Painting and old != self:
			old.queue_free()
	var from := global_transform
	var to := _on_wall()
	var glitter := Effects.stream(self, global_position, &"parilti", {
		count = 26, seconds = 1.2, size = 0.06, speed = 0.3, spread = 180.0, gravity = 0.15, box = Vector3(0.5, 0.02, 0.35), color = Color(1.0, 0.86, 0.5), bright = true})
	glitter.local_coords = false
	var tween := create_tween().set_process_mode(Tween.TWEEN_PROCESS_PHYSICS)
	tween.tween_interval(1.6)
	tween.tween_method(func(t: float) -> void:
		var share := smoothstep(0.0, 1.0, t)
		var at := from.origin.lerp(to.origin, share) + Vector3(0.35 * sin(PI * share), 0.35 * sin(PI * share), 0.0)
		var turn := Quaternion(from.basis.orthonormalized()).slerp(Quaternion(to.basis.orthonormalized()), smoothstep(0.15, 0.85, t))
		global_transform = Transform3D(Basis(turn), at), 0.0, 1.0, 2.4)
	tween.tween_callback(func() -> void:
		global_transform = to
		glitter.emitting = false
		Sfx.play(&"ahsap_vur", to.origin, -4.0)
		Effects.hearts(get_parent(), to.origin + Vector3(0.15, -0.2, 0.0), 8))
	tween.tween_interval(2.0)
	tween.tween_callback(glitter.queue_free)
