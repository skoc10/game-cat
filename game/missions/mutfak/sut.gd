extends Mission
## Süt Şelalesi: süt sürahisini masadan, tam altındaki kâsenin üstüne it.

const JUG := "mutfak/SutSurahisi"
const BOWL := "mutfak/SutKasesi"
## Süt bu kadar yakına dökülürse kâse dolar (metre).
const NEAR := 0.42

var _busy := false


func begin() -> void:
	prepare([JUG, BOWL])
	every(0.05, _watch)


func _watch() -> void:
	if _busy:
		return
	var jug := house.item(JUG)
	if jug == null:
		# Masanın üstünde ya da uzakta kırıldı.
		_again()
	elif not jug.held and jug.center().y < 0.40:
		_spill(jug)


func _spill(jug: Item) -> void:
	_busy = true
	var at := jug.center()
	var bowl := house.item(BOWL)
	var floor_at := Vector3(at.x, 0.002, at.z)
	Effects.splash(house, at, 34, Color(1.0, 0.99, 0.96))
	Sfx.play(&"su_sicra", at)
	Mischief.report(&"spilled", jug, at, 0.35, true)
	if bowl and Vector2(bowl.center().x - at.x, bowl.center().z - at.z).length() < NEAR:
		Marks.stamp(&"leke", house, floor_at, Vector3.UP, Vector3.FORWARD, 0.34, Color(0.98, 0.97, 0.94), 0.06)
		_fill(bowl)
		after(0.5, finish)
	else:
		Marks.stamp(&"leke", house, floor_at, Vector3.UP, Vector3.FORWARD, 0.62, Color(0.98, 0.97, 0.94), 0.06)
		_again()


## Kâsenin içindeki süt.
func _fill(bowl: Item) -> void:
	var milk := MeshInstance3D.new()
	var disc := CylinderMesh.new()
	disc.top_radius = 0.062
	disc.bottom_radius = 0.040
	disc.height = 0.016
	disc.rings = 1
	var white := StandardMaterial3D.new()
	white.albedo_color = Color(0.99, 0.98, 0.95)
	white.roughness = 0.25
	disc.material = RoomLight.adapt(white)
	milk.mesh = disc
	milk.position.y = 0.040
	bowl.add_child(milk)


func _again() -> void:
	_busy = true
	story.retry(self)
	after(2.4, func() -> void:
		house.renew(JUG)
		house.restore(BOWL)
		_busy = false)


func focus() -> Vector3:
	return house.home_of(BOWL).origin + Vector3.UP * 0.1


func where() -> Array[Vector3]:
	return spots([JUG]) if house.item(JUG) else [focus()]
