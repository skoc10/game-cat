class_name RoomLight
extends Resource
## Evdeki ve bahçedeki seken ışığın kaydı: her noktada altı yönden gelen ışık.
##
## Tarayıcıdaki çizim motoru duvarlardan seken ışığı hesaplayamaz. tools/web_isik.gd onu Mac sürümünde ölçer,
## tarayıcı sürümü bu kayıttan okur (room_light.gdshaderinc).

## Izgaranın köşesi, göz boyu ve göz sayısı. Göz ortaları duvarlardan yarım göz içeridedir.
const FROM := Plan.LIGHT_FROM
const CELL := Plan.LIGHT_CELL
const GRID := Plan.LIGHT_GRID
## Bahçenin seyrek ızgarası: aynı dokuda evinkinin altındaki satırlarda durur, sütunu ve dilimi evinkiler kadardır.
const YARD_FROM := Plan.YARD_FROM
const YARD_CELL := Plan.YARD_CELL
const YARD_GRID := Plan.YARD_GRID
## Dokudaki sıra: +x, -x, +y, -y, +z, -z.
const WAYS: Array[Vector3] = [Vector3.RIGHT, Vector3.LEFT, Vector3.UP, Vector3.DOWN, Vector3.BACK, Vector3.FORWARD]
const FORMAT := Image.FORMAT_RGBE9995
const FILE := "res://assets/web/isik_%s.res"
## Tarayıcı sürümünde birleşmiş yüzeylerin malzemesi.
const PAINT := preload("res://game/world/web_paint.tres")
const BODY := preload("res://game/world/web_body.gdshader")
const OPEN_BODY := preload("res://game/world/web_body_open.gdshader")
const GLASS := preload("res://game/world/web_glass.gdshader")
const PUFF := preload("res://game/world/web_puff.gdshader")
## Evi çizen bütün kameralarda açık katman. Dolaptaki önizlemenin kameralarında kapalıdır; oraya odanın ışığı düşmez.
const HOUSE_LAYER := 1 << 17

## Bir dilimdeki satırlar.
const ROWS := (GRID.y + YARD_GRID.y) * 6

## Dilimler z boyunca; her dilim x kadar sütun, altı yön için alt alta 6 kat y kadar satır: önce ev, sonra bahçe.
@export var data: PackedByteArray


var _slices: Array[Image] = []
var _texture: ImageTexture3D


## Oyun seken ışığı kayıttan mı okuyor?
static func is_needed() -> bool:
	return RenderingServer.get_current_rendering_method() == "gl_compatibility"


## Motorun hazır malzemesinin tarayıcı sürümündeki eşi. Mac sürümünde malzemenin kendisi döner.
static func adapt(paint: BaseMaterial3D) -> Material:
	return twin(paint) if is_needed() else paint


## Malzemenin kaydı okuyan, saydamsa ekran renginde doğru karışan eşi. Karşılığı olmayan malzeme olduğu gibi döner.
static func twin(paint: BaseMaterial3D) -> Material:
	var bare := paint.shading_mode == BaseMaterial3D.SHADING_MODE_UNSHADED
	if paint.transparency == BaseMaterial3D.TRANSPARENCY_ALPHA and paint.blend_mode == BaseMaterial3D.BLEND_MODE_MIX:
		return _puff(paint) if bare else _glass(paint)
	if bare or paint.transparency != BaseMaterial3D.TRANSPARENCY_DISABLED:
		return paint
	var made := _made(BODY if paint.cull_mode == BaseMaterial3D.CULL_BACK else OPEN_BODY, paint)
	made.set_shader_parameter(&"specular", paint.metallic_specular)
	made.set_shader_parameter(&"picture", paint.albedo_texture)
	made.set_shader_parameter(&"painted", paint.vertex_color_use_as_albedo)
	if paint.emission_enabled:
		made.set_shader_parameter(&"glow", paint.emission)
		if paint.emission_texture:
			made.set_shader_parameter(&"picture_glow", paint.emission_energy_multiplier)
		made.set_shader_parameter(&"glow_power", paint.emission_energy_multiplier)
	return made


static func _glass(paint: BaseMaterial3D) -> ShaderMaterial:
	var made := _made(GLASS, paint)
	made.set_shader_parameter(&"one_sided", paint.cull_mode == BaseMaterial3D.CULL_BACK)
	return made


## Kameraya dönmeyen ışıksız saydam şeyde (yağmur çizgisi) yalnızca örtücülük değişir.
static func _puff(paint: BaseMaterial3D) -> Material:
	if paint.billboard_mode != BaseMaterial3D.BILLBOARD_PARTICLES:
		var same: BaseMaterial3D = paint.duplicate()
		same.albedo_color.a = cover(paint.albedo_color.a)
		return same
	var made := ShaderMaterial.new()
	made.shader = PUFF
	made.set_shader_parameter(&"albedo", paint.albedo_color)
	made.set_shader_parameter(&"picture", paint.albedo_texture)
	return made


static func _made(shader: Shader, paint: BaseMaterial3D) -> ShaderMaterial:
	var made := ShaderMaterial.new()
	made.resource_name = paint.resource_name
	made.shader = shader
	made.set_shader_parameter(&"albedo", paint.albedo_color)
	made.set_shader_parameter(&"roughness", paint.roughness)
	made.set_shader_parameter(&"metallic", paint.metallic)
	return made


## Açık renkli saydam bir şeyin tarayıcıda aynı görünen örtücülüğü (see_through); Mac sürümünde sayının kendisi.
static func cover(share: float) -> float:
	return pow(share, 0.67) if is_needed() else share


func texture() -> ImageTexture3D:
	if _texture == null:
		_texture = ImageTexture3D.new()
		_texture.create(FORMAT, GRID.x, ROWS, GRID.z, false, _images())
	return _texture


## Bir noktaya bütün yönlerden gelen ışığın ortalaması.
func around(at: Vector3) -> Color:
	var cell := Vector3i(((at - FROM) / CELL).floor()).clamp(Vector3i.ZERO, GRID - Vector3i.ONE)
	var sum := Color(0, 0, 0)
	for way in WAYS.size():
		sum += _images()[cell.z].get_pixel(cell.x, cell.y + way * GRID.y)
	return sum / WAYS.size()


func _images() -> Array[Image]:
	if _slices.is_empty():
		var size := GRID.x * ROWS * 4
		for z in GRID.z:
			_slices.append(Image.create_from_data(GRID.x, ROWS, false, FORMAT, data.slice(z * size, (z + 1) * size)))
	return _slices


static func place(cell: Vector3i) -> Vector3:
	return FROM + (Vector3(cell) + Vector3.ONE * 0.5) * CELL
