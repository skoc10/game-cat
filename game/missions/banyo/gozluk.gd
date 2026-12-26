extends Delivery
## Gözlük Servisi (gönül alma): Nine gözlüğünü düşürdü; bulana kadar burnunun ucunu göremez.


func begin() -> void:
	hide_item("gozluk", Transform3D(Basis(Vector3.UP, -0.5), Vector3(6.40, 0.004, -3.72)), "N_BLIND")
	nine.glasses = false
	# Gözlüksüz bir yere gidemez, olduğu yerde bakınır.
	call_nine("Look")


func end() -> void:
	super()
	nine.glasses = true
	if is_done:
		nine.please("N_GLASSES")
