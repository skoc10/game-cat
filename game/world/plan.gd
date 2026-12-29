class_name Plan
## Evin ölçüleri. Elle değiştirilmez: tools/ev_sahne.py bu dosyayı tools/blender/house_plan.py'den yazar.

const HEIGHT := 2.8
## Kayıtlardaki ve görünürlük katmanlarındaki sırayla; yeni oda sona eklenir.
const ROOMS: Array[StringName] = [&"salon", &"mutfak", &"hol", &"banyo", &"yatak", &"gizli", &"kedi"]
## Odaların yatay sınırları (x, z).
const AREAS := {
	&"salon": Rect2(-4, -2.75, 7.5, 5.75),
	&"mutfak": Rect2(-4, -8, 7.5, 5.25),
	&"hol": Rect2(3.5, -8, 2.25, 11),
	&"banyo": Rect2(5.75, -5.25, 5.25, 3.25),
	&"yatak": Rect2(5.75, -2, 5.25, 5),
	&"gizli": Rect2(5.75, -8, 5.25, 2.75),
	&"kedi": Rect2(-9.25, -2.25, 5.25, 5.25),
}
## Kapı boşluklarının ortası; kapı holdedir.
const DOORWAYS := {
	&"salon": Vector3(3.5, 0, 0.25),
	&"mutfak": Vector3(3.5, 0, -5.25),
	&"banyo": Vector3(5.75, 0, -3.5),
	&"yatak": Vector3(5.75, 0, 0.75),
	&"gizli": Vector3(5.75, 0, -6.625),
}
const FRONT_DOOR := Vector3(4.625, 0, 3)
## Yerdeki kedi geçitleri: hangi odaya açıldığı ve yeri.
const PASSAGES := {
	&"mutfak": [&"salon", Vector3(-2, 0, -2.75)],
	&"salon": [&"mutfak", Vector3(-2, 0, -2.75)],
	&"banyo": [&"yatak", Vector3(9.75, 0, -2)],
	&"yatak": [&"banyo", Vector3(9.75, 0, -2)],
}
## Kapısız kemerler: hangi odaya açıldığı ve yeri.
const ARCHES := {
	&"kedi": [&"salon", Vector3(-4, 0, 0.5)],
	&"salon": [&"kedi", Vector3(-4, 0, 0.5)],
}
## Kedi raflarının ucundaki yuvarlak delik.
const PORTHOLE := Vector3(-4, 1.82, -1.45)
## oda: [yön, cam merkezi, içeri bakan yön, ölçü]
const WINDOWS := [
	[&"salon", Vector3(-2.3, 1.475, 3), Vector3.FORWARD, Vector2(1.6, 1.45)],
	[&"salon", Vector3(1.3, 1.475, 3), Vector3.FORWARD, Vector2(1.6, 1.45)],
	[&"mutfak", Vector3(-0.5, 1.63, -8), Vector3.BACK, Vector2(1.6, 1.1)],
	[&"mutfak", Vector3(-4, 1.55, -5.4), Vector3.RIGHT, Vector2(1.4, 1.3)],
	[&"hol", Vector3(4.625, 1.55, -8), Vector3.BACK, Vector2(1, 1.2)],
	[&"banyo", Vector3(11, 1.65, -3.6), Vector3.LEFT, Vector2(1.1, 0.9)],
	[&"yatak", Vector3(11, 1.5, 0.5), Vector3.LEFT, Vector2(1.5, 1.4)],
	[&"yatak", Vector3(8.4, 1.675, 3), Vector3.FORWARD, Vector2(1.7, 1.05)],
	[&"kedi", Vector3(-6.6, 1.4, 3), Vector3.FORWARD, Vector2(2.2, 1.6)],
	[&"kedi", Vector3(-9.25, 1.5, 0.4), Vector3.RIGHT, Vector2(1.5, 1.4)],
]
## Bütün odaları çevreleyen kutu (duvar çizgileri arası).
const EXTENT := AABB(Vector3(-9.25, 0, -8), Vector3(20.25, 2.8, 11))
## Tarayıcı sürümündeki seken ışık kaydının köşesi, göz boyu ve göz sayısı.
const LIGHT_FROM := Vector3(-9.25, 0, -8)
const LIGHT_CELL := Vector3(0.25, 0.28, 0.25)
const LIGHT_GRID := Vector3i(81, 10, 44)
## Aynı kaydın bahçe bölümü.
const YARD_FROM := Vector3(-16, -0.35, -17)
const YARD_CELL := Vector3(0.4321, 1.65, 0.7045)
const YARD_GRID := Vector3i(81, 4, 44)


## Nokta evin içinde ya da duvarların kalınlığında mı?
static func is_inside(at: Vector3, margin := 0.35) -> bool:
	if at.y < -0.05 or at.y > HEIGHT:
		return false
	for area: Rect2 in AREAS.values():
		if area.grow(margin).has_point(Vector2(at.x, at.z)):
			return true
	return false
