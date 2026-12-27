class_name WebStage
extends SubViewport
## Tarayıcı sürümünde 3B sahne ayrı bir görüntüye çizilir ve yazıların altına, ekran boyuna büyütülerek serilir.
##
## Motorun kendi ölçeklemesi tarayıcıda kullanılamaz: açıkken parlak yerler tek renge kesilir. Böylece hem ışık
## doğru kalır hem ev düşük, yazılar tam çözünürlükte çizilebilir. Köşe gölgesi de burada eklenir (web_shade.gdshader).

## Köşe gölgesini çizen levhanın katmanı. Yalnızca buraya bağlanan kamera görür; aynalar ve güneşin haritası görmez.
const SHADE_LAYER := 1 << 21
## Kaliteye göre piksel başına örnek; 0 gölgesiz.
const SHADE_TAPS: Array[int] = [0, 8, 12]
## Kaliteye göre kenar yumuşatma. Evi çizen bütün görüntüler (ayna, fotoğraf) buna uyar: ekran kartı her
## malzemeyi her örnek sayısı için baştan hazırlar.
const SMOOTH: Array[Viewport.MSAA] = [Viewport.MSAA_DISABLED, Viewport.MSAA_2X, Viewport.MSAA_4X]

var _screen := TextureRect.new()
var _paint := ShaderMaterial.new()
var _shade := MeshInstance3D.new()
var _camera: Camera3D


func _ready() -> void:
	# Kamera, oyundaki bütün düğümler yerini aldıktan sonra seçilir.
	process_priority = 100
	render_target_update_mode = SubViewport.UPDATE_ALWAYS
	positional_shadow_atlas_size = 0
	mesh_lod_threshold = get_window().mesh_lod_threshold
	# Köşe gölgesi saydamlık kanalında taşınır; olağan görüntüde o kanal iki bittir.
	use_hdr_2d = true
	var layer := CanvasLayer.new()
	layer.layer = -100
	add_sibling.call_deferred(layer)
	_paint.shader = preload("res://game/ui/web_stage.gdshader")
	_screen.material = _paint
	_screen.texture = get_texture()
	_screen.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR
	_screen.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	_screen.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_screen.set_anchors_preset(Control.PRESET_FULL_RECT)
	layer.add_child(_screen)
	get_window().disable_3d = true
	_add_shade()


func _add_shade() -> void:
	var quad := QuadMesh.new()
	quad.size = Vector2(2.0, 2.0)
	_shade.mesh = quad
	_shade.layers = SHADE_LAYER
	_shade.extra_cull_margin = 1000.0
	var paint := ShaderMaterial.new()
	paint.shader = preload("res://game/world/web_shade.gdshader")
	# Saydam şeylerin en önünde çizilir: cam, tüy ve toz kararmaz.
	paint.render_priority = Material.RENDER_PRIORITY_MIN
	_shade.material_override = paint
	add_child(_shade)


## share: ekranın yüksekliğine oranı. blurred: menü arkasında bulanık dursun.
func fit(share: float, blurred: bool, quality: int) -> void:
	size = Vector2i((Vector2(get_window().size) * share).max(Vector2(16.0, 16.0)))
	msaa_3d = SMOOTH[quality]
	_shade.visible = SHADE_TAPS[quality] > 0
	(_shade.material_override as ShaderMaterial).set_shader_parameter(&"taps", SHADE_TAPS[quality])
	_paint.set_shader_parameter(&"shaded", _shade.visible)
	_paint.set_shader_parameter(&"sharp", 0.0 if blurred or share > 0.99 else 0.8)


func _process(_delta: float) -> void:
	var now := get_window().get_camera_3d()
	if now != _camera and now:
		_camera = now
		now.cull_mask |= SHADE_LAYER
		RenderingServer.viewport_attach_camera(get_viewport_rid(), now.get_camera_rid())
