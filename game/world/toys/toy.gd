class_name Toy
extends Node3D
## Evdeki oyuncakların ortak yanı. Ev her birini bir mobilyanın üstüne kurar (House._furnish), kediyi sonra verir.
## Oyuncaklar görev olmadan da çalışır; görevler yalnızca onların duyurularını dinler.

var house: House
## Oyuncağın üstüne kurulduğu mobilya.
var base: Fixture
var cat: Cat


## Mobilya yerindeyken bir kez çağrılır.
func fit() -> void:
	pass


## Kedi belli olunca bir kez çağrılır.
func meet() -> void:
	pass


## Kedinin ayaklarının oyuncağa göre yeri.
func feet() -> Vector3:
	return base.global_transform.affine_inverse() * cat.global_position


## Kedi, ortası verilen yerde olan şu kadarlık çemberin içinde mi (yükseklik sayılmaz)?
func is_near(reach: float, middle := Vector3.ZERO) -> bool:
	var at := feet() - middle
	return cat.holder == null and Vector2(at.x, at.z).length() < reach


## Modelin yalnızca görünen kısmı; çarpışması yerinde kalır.
func skin() -> Node3D:
	return base.get_node("Model")
