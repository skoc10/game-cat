extends Node
## Evdeki her yaramazlık tek bir yerden duyurulur. Görevler, Nine'nin kulakları ve fotoğraf makinesi aynı
## olayı dinler; hiçbiri ötekini tanımaz.

signal happened(deed: Deed)

## Yeni kurulan odada eşyalar yerine otururken çıkan sesler sayılmaz (saniye).
const QUIET_START := 1.0


class Deed:
	## broken, tilted, bumped, scratched, spilled, meowed, stolen, startled...
	var kind: StringName
	## Yaramazlığın yapıldığı eşya; olmayabilir.
	var what: Node3D
	var at: Vector3
	## Sesin şiddeti: 0 sessiz, 1 cam kırılması.
	var noise: float
	## Kedinin yaptığı belli mi? Kendiliğinden düşen eşya için Nine kediyi suçlamaz.
	var by_cat: bool


## Oyun saati (saniye); oyun dururken ilerlemez.
var now := 0.0

var _quiet_until := 0.0


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_PAUSABLE
	process_physics_priority = -100


func _physics_process(delta: float) -> void:
	now += delta


func report(kind: StringName, what: Node3D, at: Vector3, noise: float, by_cat := false) -> void:
	if now < _quiet_until:
		return
	var deed := Deed.new()
	deed.kind = kind
	deed.what = what
	deed.at = at
	deed.noise = noise
	deed.by_cat = by_cat or (what is Item and now - what.touched_at < 12.0)
	happened.emit(deed)


## Oda kurulurken ya da toplanırken bir süre hiçbir şey duyurulmaz.
func hush(seconds := QUIET_START) -> void:
	_quiet_until = maxf(_quiet_until, now + seconds)
