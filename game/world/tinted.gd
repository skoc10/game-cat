extends Node3D
## Süslerin rengi (perde, avize). Çarpışmaları yoktur; yalnızca perdeye tırmanılır.

## Perdelerin kumaşı: ortası ve boyu (metre, modelin kendi ekseninde; korniş 0'da).
const CLOTHS := {
	"perde": [AABB(Vector3(-0.97, -1.63, -0.02), Vector3(0.53, 1.60, 0.04)), AABB(Vector3(0.44, -1.63, -0.02), Vector3(0.53, 1.60, 0.04))],
	"perde_kisa": [AABB(Vector3(-0.58, -0.45, -0.02), Vector3(0.37, 0.43, 0.04)), AABB(Vector3(0.21, -0.45, -0.02), Vector3(0.37, 0.43, 0.04))],
	"perde_kapali": [AABB(Vector3(-0.86, -1.63, -0.02), Vector3(1.72, 1.60, 0.04))],
}

@export var tint := Color(0.80, 0.33, 0.27)

var _swaying: Tween


func _ready() -> void:
	Tint.apply(self, tint)
	var cloths: Array = CLOTHS.get(scene_file_path.get_file().get_basename(), [])
	if cloths:
		_hang(cloths)


## Kedi kumaşın içinden geçer; tırnaklarını geçirince tutunur (Climb).
func _hang(cloths: Array) -> void:
	var body := StaticBody3D.new()
	body.name = "Cloth"
	body.collision_layer = Layers.CLOTH
	body.collision_mask = 0
	body.set_meta(&"stuff", &"yumusak")
	body.set_meta(&"cloth", true)
	for cloth: AABB in cloths:
		var shape := CollisionShape3D.new()
		var box := BoxShape3D.new()
		# Ölçeklenmiş çarpışma kutusu olmaz; boyu burada büyütülür.
		box.size = cloth.size * scale
		shape.shape = box
		shape.position = cloth.get_center() * scale
		body.add_child(shape)
	add_child(body)
	body.global_transform = global_transform.orthonormalized()


## Kedi asılınca perde kornişinden hafifçe sallanır.
func sway() -> void:
	if _swaying:
		_swaying.kill()
	var rest := rotation.x
	if has_meta(&"rest"):
		rest = get_meta(&"rest")
	set_meta(&"rest", rest)
	_swaying = create_tween()
	for swing: float in [1.6, -1.1, 0.6, -0.3, 0.0]:
		_swaying.tween_property(self, "rotation:x", rest + deg_to_rad(swing), 0.24).set_trans(Tween.TRANS_SINE)
