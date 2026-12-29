extends Delivery
## Gözlük Servisi (gönül alma): Nine gözlüğünü düşürdü; bulana kadar burnunun ucunu göremez.


func begin() -> void:
	# Çamaşır makinesiyle rafın arasında, kovanın arkasında.
	var place := house.fixture(&"banyo", "CamasirMakinesi").global_transform * Transform3D(Basis(Vector3.UP, -0.5), Vector3(0.80, 0.004, -0.08))
	# Mina'nın kaybettiği, gözlük değil saç tokasıdır.
	var clip := nine.body.who == &"mina"
	hide_item("toka" if clip else "gozluk", place, "N_BLIND", Color(0.98, 0.78, 0.30), "nine" if clip else "props")
	nine.glasses = false
	# Gözlüksüz bir yere gidemez, olduğu yerde bakınır.
	call_nine("Look")


func end() -> void:
	super()
	nine.glasses = true
	if is_done:
		nine.please("N_GLASSES")
