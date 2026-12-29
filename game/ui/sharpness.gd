class_name Sharpness
extends Node
## 3B görüntünün kaç piksel yüksekliğinde çizileceğini seçer. Yazılar etkilenmez, hep tam çözünürlüktedir.
##
## Retina ekranın tamamını çizmek kare hızını yarıya indiriyor. Bilgisayar yine de yetişemezse (ağır bir
## köşe ya da arkada çalışan başka bir uygulama) yükseklik kademe kademe iner; akıcılık keskinlikten önemlidir.

const STEPS := {
	Settings.QUALITY_LOW: [900, 760, 640, 540],
	Settings.QUALITY_MEDIUM: [1100, 980, 870, 770, 660],
	Settings.QUALITY_HIGH: [1200, 1080, 970, 870, 780],
}
## Bundan uzun süren kare geç kalmıştır (saniyede 60 karenin payı 16,7 ms).
const LATE := 0.0197
## Kareler bu uzunlukta dilimlerle değerlendirilir (saniye).
const SLICE := 0.5
## Bir dilimde karelerin bu kadarı geç kaldıysa hemen bir kademe inilir. Tek tük takılma sayılmaz.
const TOO_MANY := 0.2
const FEW := 0.05
## Bu kadar süre akıcı giderse bir üst kademe yeniden denenir (saniye); her başarısız denemede iki katına çıkar.
const RETRY_AFTER := 20.0

## Dolap gibi bütün ekranı kaplayan bir menü açıkken arkadaki ev bulanık çizilir; hem öne çıkan menü
## okunur hem ekran kartı dinlenir.
const BLUR := 0.16

var step := 0
var blurred := false:
	set(value):
		if blurred != value:
			blurred = value
			apply()

## Tarayıcı sürümünde evin çizildiği ayrı görüntü.
var _stage: WebStage

var _last := 0
var _time := 0.0
var _frames := 0
var _late := 0
var _good_time := 0.0
var _retry_after := RETRY_AFTER
var _since_raise := INF


func _ready() -> void:
	if RoomLight.is_needed():
		_stage = WebStage.new()
		add_child(_stage)
	get_window().size_changed.connect(apply)
	Settings.quality_changed.connect(func() -> void:
		step = 0
		_retry_after = RETRY_AFTER
		apply())
	apply()
	# Penceresiz çalışırken kare süresi görüntüyle ilgili bir şey anlatmaz.
	set_process(DisplayServer.get_name() != "headless")


func apply() -> void:
	var view := get_viewport()
	var share := minf(1.0, float(STEPS[Settings.quality][step]) / get_window().size.y) * (BLUR if blurred else 1.0)
	if _stage:
		_stage.fit(share, blurred, Settings.quality)
	else:
		view.scaling_3d_mode = Viewport.SCALING_3D_MODE_BILINEAR if blurred else Viewport.SCALING_3D_MODE_FSR
		view.scaling_3d_scale = share
		# Motor uzaktaki modelin inceliğini ekranın pikseline göre seçer; ev daha az pikselle çizilirken o kadarı görünmez.
		view.mesh_lod_threshold = clampf(1.0 / share, 1.0, 2.5)
	_start_slice()


func _start_slice() -> void:
	_time = 0.0
	_frames = 0
	_late = 0


func _process(_delta: float) -> void:
	# Godot'nun verdiği süre yumuşatılmıştır; geciken kareyi görmek için gerçek saate bakılır.
	var now := Time.get_ticks_usec()
	var took := (now - _last) / 1000000.0
	_last = now
	# Yükleme ve pencere değişimi gibi tek seferlik takılmalar sayılmaz.
	if took > 0.25 or blurred:
		_start_slice()
		return
	_time += took
	_frames += 1
	if took > LATE:
		_late += 1
	if _time >= SLICE:
		judge(float(_late) / _frames)
		_start_slice()


## Son dilimde geç kalan karelerin oranına göre kademeyi ayarlar.
func judge(late: float) -> void:
	_since_raise += SLICE
	if late > TOO_MANY:
		_good_time = 0.0
		if step < STEPS[Settings.quality].size() - 1:
			if _since_raise < 6.0:
				_retry_after *= 2.0
				_since_raise = INF
			step += 1
			apply()
		return
	_good_time = _good_time + SLICE if late <= FEW else 0.0
	if step > 0 and _good_time >= _retry_after:
		step -= 1
		_good_time = 0.0
		_since_raise = 0.0
		apply()
