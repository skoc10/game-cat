class_name Spot
extends Marker3D
## Nine'nin bir iş yaptığı yer: örgü koltuğu, ocak başı, küvetin yanı. -Z yönüne bakar.

@export var action: StringName = &"idle"
## Oturulan yerin yüksekliği (metre); 0 ise ayakta durur.
@export var seat_height := 0.0


func facing() -> Vector3:
	return -global_basis.z
