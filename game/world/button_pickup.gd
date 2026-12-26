class_name ButtonPickup
extends Node3D
## Evde saklı parlak düğme. Kedi yanından geçince toplar.

signal found(id: String)

const NEAR := 0.24

var id := ""
var cat: Cat

var _model: Node3D
var _glow: CPUParticles3D


func _ready() -> void:
	_model = (load("res://assets/house/dugme.glb") as PackedScene).instantiate()
	add_child(_model)
	_glow = Effects.stream(self, global_position + Vector3.UP * 0.03, &"parilti", {
		count = 3, seconds = 1.3, size = 0.035, speed = 0.05, spread = 90.0, gravity = -0.03, box = Vector3.ONE * 0.025, color = Color(1.0, 0.88, 0.5), bright = true})


func _process(delta: float) -> void:
	_model.rotation.y += delta * 2.2


func _physics_process(_delta: float) -> void:
	if cat == null or Engine.get_physics_frames() % 6 != 0:
		return
	var away := cat.global_position + Vector3.UP * 0.10 - global_position
	if Vector2(away.x, away.z).length() < NEAR and absf(away.y) < 0.28:
		_take()


func _take() -> void:
	set_physics_process(false)
	Sfx.play(&"dugme", global_position)
	Effects.burst(get_parent(), global_position + Vector3.UP * 0.04, &"parilti", {count = 16, seconds = 0.8, size = 0.05, speed = 0.8, spread = 180.0, gravity = 0.5, color = Color(1.0, 0.88, 0.45), bright = true})
	found.emit(id)
	queue_free()
