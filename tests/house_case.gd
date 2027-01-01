class_name HouseCase
extends TestCase
## Bütün evle yapılan testlerin temeli: oyunu açar, kediyi istenen yere koyar, tuşlarla oynatır.
## Evde Pamuk Nine yaşar; bütün testleri Mina ile koşmak için: EV_ARKADASI=mina tools/testler.sh

var main: Node3D
var house: House
var cat: Cat
var nine: Nine
var story: Story
## Evde kimin yaşadığı.
var mate: StringName = NineLook.known(OS.get_environment("EV_ARKADASI"))


## Bölümün anahtar görevi gelsin diye bitmiş sayılacak görevler.
static func ready_for_key(chapter: int) -> Array[StringName]:
	var done := Story.all_minis()
	for i in chapter:
		done.append_array(Story.CHAPTERS[i].missions)
		done.append(Story.CHAPTERS[i].key)
	done.append_array(Story.CHAPTERS[chapter].missions.slice(0, Story.KEY_AFTER))
	return done


## Oyunu ana menüde açar; kayıt önceden hazırlanmış olmalıdır.
func open_menu() -> void:
	# Kaşık şakası şansa bağlıdır; testler süpürgeyi bekler.
	Nine.spoon_chance = 0.0
	Nine.hamper_chance = 0.0
	main = (load("res://game/main.tscn") as PackedScene).instantiate()
	world.add_child(main)
	house = main.house
	cat = main.cat
	nine = main.nine
	story = main.story


## Oyunu açar. rooms: kapısı açık odalar.
func open_house(rooms: Array[StringName] = [], done: Array[StringName] = []) -> void:
	Save.wipe()
	Save.who = mate
	Save.done.assign(done)
	open_menu()
	# Ana menü geçilir; görevler kendiliğinden gelmez, test istediğini verir.
	main.wake_up()
	for room in rooms:
		house.open_room(room, true)
	# Nine dolaşırken ayağıyla kediyi itmesin; görev isterse yine oraya gider.
	nine.ask(self, &"salon", "Knit")
	# Eşyalar yerine otururken çıkan sesler sayılmaz.
	await wait(1.1)


## Bir mobilyanın yanındaki nokta (metre, dünya eksenlerinde).
func near(room: StringName, piece: String, away: Vector3) -> Vector3:
	return house.fixture(room, piece).global_position + away


## Kediyi bir yere koyar ve verilen noktaya baktırır.
func stand(at: Vector3, look: Vector3) -> void:
	cat.place(at + Vector3.UP * 0.01)
	aim(look)
	await wait(0.12)
	aim(look)
	await wait(0.03)


func aim(at: Vector3) -> void:
	var way := at - (cat.global_position + Vector3.UP * (Cat.SNEAK_EYE if cat.sneaking else Cat.STAND_EYE))
	cat.head.rotation.y = atan2(-way.x, -way.z)
	cat.camera.rotation.x = atan2(way.y, Vector2(way.x, way.z).length())


## Eşyayı nerede olursa olsun kedinin ağzına verir.
func take(item: Item) -> void:
	item.global_position = cat.eye_position() + cat.look_direction() * 0.15 + Vector3.DOWN * 0.08
	cat.mouth.grab(item)
	await wait(0.25)


func swat(at: Vector3) -> void:
	aim(at)
	await wait(0.04)
	await tap("paw", 0.05)
	await wait(0.36)


## Verilen noktaya doğru yürür; vardıysa true.
func walk_to(at: Vector3, limit := 6.0, action := &"") -> bool:
	if action:
		send(action, true)
	send("move_forward", true)
	var arrived := false
	for i in roundi(limit * 120.0):
		var way := at - cat.global_position
		if Vector2(way.x, way.z).length() < 0.10:
			arrived = true
			break
		cat.head.rotation.y = atan2(-way.x, -way.z)
		await tree.physics_frame
	send("move_forward", false)
	if action:
		send(action, false)
	await wait(0.1)
	return arrived


## Koşul doğru olana kadar bekler; süre dolarsa false.
func until(condition: Callable, limit := 10.0) -> bool:
	for i in roundi(limit * 120.0):
		if condition.call():
			return true
		await tree.physics_frame
	return false


## Nine yerine geçip işine başlayana kadar bekler.
func nine_settles(limit := 30.0) -> void:
	check(await until(func() -> bool: return nine.is_settled(), limit), "Nine %.0f saniyede yerine varamadı" % limit)
	await wait(0.9)


func ended(id: StringName) -> bool:
	return Save.is_done(id)


## Görev bitene ya da sayacı bu sayıya varana kadar bekler. Biten görev silindiği için koşulun içine alınmaz.
func counted(id: StringName, number: int, limit := 5.0) -> bool:
	return await until(func() -> bool:
		return ended(id) or story.active.any(func(mission: Mission) -> bool: return mission.id == id and mission.count >= number), limit)
