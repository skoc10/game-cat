extends TestCase
## Kısa süren görüntüler: toz, tüy, kalp.

const PLACE := Vector3(7.5, 0.7, -3.0)


func _burst(options := {}) -> CPUParticles3D:
	var made := {count = 30, seconds = 2.0, speed = 0.5}
	made.merge(options, true)
	return Effects.burst(world, PLACE, &"tuy", made)


## Bir anda patlayan tüyler evin ortasında değil, patladıkları yerde doğar.
func test_a_burst_is_born_where_it_happens() -> void:
	var born: Array[Vector3] = []
	world.child_entered_tree.connect(func(node: Node) -> void: born.append((node as Node3D).global_position))
	_burst()
	equal(born.size(), 1, "sahneye giren bulut")
	check(born[0].is_equal_approx(PLACE), "bulut sahneye %s noktasında girdi" % born[0])


## Sırası gelmemiş parçacığın boyu sıfırdır; malzeme bunu yok sayarsa ortada siyah bir leke durur.
func test_unborn_particles_are_not_drawn() -> void:
	var cloud := _burst({delay = 0.7})
	var paint := (cloud.mesh as QuadMesh).material as StandardMaterial3D
	check(paint.billboard_keep_scale, "parçacığın boyu çizimde yok sayılıyor")
