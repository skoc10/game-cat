extends Node3D
## Çarpışması olmayan süslerin rengi (perde, avize).

@export var tint := Color(0.80, 0.33, 0.27)


func _ready() -> void:
	Tint.apply(self, tint)
