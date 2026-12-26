extends Delivery
## Kaşık Servisi (gönül alma): masanın altına düşen tahta kaşığı Nine'ye götür.


func begin() -> void:
	hide_item("tahta_kasik", Transform3D(Basis(Vector3.UP, 0.6), Vector3(-0.72, 0.004, -4.30)), "N_LOSTSPOON")
	call_nine("Cook")


func end() -> void:
	super()
	if is_done:
		nine.please("N_SPOON")
