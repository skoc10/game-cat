class_name FindikStage
extends Node
## Fındık'ın kendi ışığı olan küçük sahnesi: konuşma ekranındaki portresi, dolabının önizlemesi ve kart resimleri.
##
## Kamera içeriye -z yönünden bakar; Fındık ona dönük durur.

## Tarayıcı sürümünde lambanın gölgesinin düştüğü yer (WebSun).
const COVER := AABB(Vector3(-0.3, -0.10, -0.3), Vector3(0.6, 0.6, 0.6))

var findik := Findik.new()
var camera := Camera3D.new()
## Fındık'ı ve üstünde durduğu şeyi birlikte döndüren düğüm
var table := Node3D.new()

var _view: SubViewport
var _lamp: WebSun


## shaded yanlışsa lambanın gölgesi hesaplanmaz; o değerler aynı anda tek bir sahnenin olabilir (WebSun).
func _init(size: Vector2i, shaded := true) -> void:
	_view = ClosetStudio.world(size)
	add_child(_view)
	table.rotation.y = PI
	_view.add_child(table)
	table.add_child(findik)
	camera.near = 0.02
	camera.cull_mask &= ~RoomLight.HOUSE_LAYER
	_view.add_child(camera)
	if shaded and RoomLight.is_needed():
		_lamp = WebSun.over_stage(_view.get_meta(&"lamp"), COVER)
		_view.add_child(_lamp)


func aim(from: Vector3, toward: Vector3, fov: float) -> void:
	camera.fov = fov
	camera.look_at_from_position(from, toward)


func texture() -> ViewportTexture:
	return _view.get_texture()


func resize(pixels: Vector2i) -> void:
	_view.size = pixels


## Ekran kapalıyken arkada hiçbir şey çizilmez.
func run(on: bool) -> void:
	_view.render_target_update_mode = SubViewport.UPDATE_ALWAYS if on else SubViewport.UPDATE_DISABLED
	findik.visible = on
	if _lamp:
		_lamp.run(on)
