class_name FindikPhotos
extends FindikStage
## Fındık'ın dolap kartlarındaki resimleri: her kıyafeti kendi tüy rengiyle birer birer çekilir, oyun kapanana kadar
## saklanır.

const PICTURE := Vector2i(376, 260)
## Çekimin yeri: önizlemenin gölge haritasının dışında (WebSun).
const PLACE := Vector3(3.0, 0.0, 0.0)
const SHOT_FRAMES := 2
## Saklanan resim sayısı; aşılınca en eskisi atılır.
const KEPT := 60

static var _pictures: Dictionary[String, Texture2D] = {}

## Resmi çekilecekler ve çekilmekte olan: [kıyafet, tüy, kart].
var _queue: Array[Array] = []
var _shooting := []
var _wait := 0


func _init() -> void:
	super(PICTURE, false)
	table.position = PLACE
	# Kart resminde kımıldamaz; biraz yana dönük durur ki kıyafetin yanı da görünsün.
	findik.follows_save = false
	findik.process_mode = Node.PROCESS_MODE_DISABLED
	table.rotation.y = PI - 0.42
	aim(PLACE + Vector3(0.0, 0.135, -0.62), PLACE + Vector3(-0.004, 0.0765, 0.0), 15.8)
	run(false)


func is_drawing() -> bool:
	return not _queue.is_empty() or not _shooting.is_empty()


## Bekleyen resimlerden vazgeçilir.
func forget() -> void:
	_queue.clear()


## Kartın resmini yerine koyar; saklanan varsa hemen, yoksa sırası gelince.
func portray(outfit: StringName, coat: StringName, picture: ClosetPhoto) -> void:
	var key := "%s/%s" % [outfit, coat]
	if _pictures.has(key):
		picture.texture = _pictures[key]
	else:
		_queue.append([outfit, coat, picture])


func _process(_delta: float) -> void:
	if DisplayServer.get_name() == "headless":
		_queue.clear()
		return
	if _shooting:
		_wait -= 1
		if _wait > 0:
			return
		_keep()
	if _queue.is_empty():
		if findik.visible:
			run(false)
		return
	_shooting = _queue.pop_front()
	_wait = SHOT_FRAMES
	findik.wear(_shooting[0])
	findik.dye(_shooting[1])
	run(true)


func _keep() -> void:
	var made := ImageTexture.create_from_image(texture().get_image())
	if _pictures.size() >= KEPT:
		_pictures.erase(_pictures.keys()[0])
	_pictures["%s/%s" % [_shooting[0], _shooting[1]]] = made
	if is_instance_valid(_shooting[2]):
		_shooting[2].texture = made
	_shooting = []
