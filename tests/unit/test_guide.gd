extends HouseCase
## Yol gösterici: aranan şeyin üstündeki işaret, oraya giden pati izleri ve ekranın kenarındaki ok.


func _prints() -> int:
	return main.guide._prints.multimesh.visible_instance_count


func test_the_guide_leads_to_the_mission() -> void:
	await open_house([&"mutfak"])
	story.running = true
	story.chapter = 1
	await stand(Vector3(2.6, 0.0, 2.0), Vector3(2.6, 0.3, 0.0))
	check(not main.guide.is_on() and _prints() == 0, "istenmeden yol gösterildi")
	main.show_way(&"buzdolabi")
	equal(story.tracked.id, &"buzdolabi", "yeri sorulan görev seçilmedi")
	await wait(0.4)
	check(main.guide.is_on() and main.guide._pin.visible, "işaret çıkmadı")
	check(main.guide.target().distance_to(house.fixture(&"mutfak", "Buzdolabi").global_position) < 2.0, "işaret buzdolabında değil: %s" % main.guide.target())
	check(_prints() > 12, "pati izleri az: %d" % _prints())
	var ahead: Vector3 = main.guide._heading - cat.global_position
	between(Vector2(ahead.x, ahead.z).length(), 0.3, Guide.HEADING + 0.3, "yolun gösterilen ilerisi")
	# Hedefe varınca yalnızca işaret kalır; görev değişince o da gider.
	var goal: Vector3 = main.guide.target()
	cat.place(Vector3(goal.x, 0.02, goal.z + 0.6))
	await wait(0.4)
	equal(_prints(), 0, "hedefin önünde kalan izler")
	check(main.guide._pin.visible, "hedefin önünde işaret kayboldu")
	story.choose(&"sangir")
	await wait(0.2)
	check(not main.guide.is_on() and not main.guide._pin.visible, "görev değişince eski yol gösterilmeye devam etti")


func test_the_edge_arrow_says_which_way_to_turn() -> void:
	await open_house()
	story.running = true
	# İlk üçünde hedef batıda; kedi kuzeye, güneye ve batıya bakar. Sonra tam tepesinde, sonra ayağının dibinde.
	var far := Vector3(-2.5, 0.2, 1.0)
	var above := Vector3(-0.35, 1.5, 1.0)
	var below := Vector3(-0.45, 0.05, 1.0)
	for case: Array in [
			[far, Vector3(0.0, 0.25, -2.0), Vector2.LEFT], [far, Vector3(0.0, 0.25, 4.0), Vector2.RIGHT], [far, Vector3(-3.0, 0.25, 1.0), Vector2.ZERO],
			[above, Vector3(-3.0, 0.25, 1.0), Vector2.UP], [above, above, Vector2.ZERO],
			[below, Vector3(-1.0, 1.6, 1.0), Vector2.DOWN], [below, below, Vector2.ZERO]]:
		main.guide.lead_to(func() -> Array[Vector3]: return [case[0]])
		await stand(Vector3(0.0, 0.0, 1.0), case[1])
		await wait(0.4)
		await tree.process_frame
		await tree.process_frame
		equal(main.guide.turn(), case[2], "hedef %s, bakılan %s: okun yönü" % [case[0], case[1]])
		equal(main.hud._way.visible, case[2] != Vector2.ZERO, "hedef %s, bakılan %s: ok" % [case[0], case[1]])
	main.guide.stop()
	await tree.process_frame
	await tree.process_frame
	check(not main.hud._way.visible, "yol kapanınca ok kaldı")


## Görev ilerledikçe işaret sıradaki işe geçer: önce taşınacak şey, ağza alınınca götürüleceği yer.
func test_the_pin_follows_what_comes_next() -> void:
	await open_house([&"mutfak", &"banyo"])
	story.running = true
	story.chapter = 2
	main.show_way(&"ordek")
	await wait(0.4)
	var before: Vector3 = main.guide.target()
	var duck: Item = null
	for item in house.items(&"banyo"):
		if "ordek" in String(item.kind) and item.carriable:
			duck = item
	check(duck != null, "banyoda taşınan ördek yok")
	if duck == null:
		return
	await stand(Vector3(8.4, 0.0, -3.4), Vector3(8.4, 0.25, -5.0))
	await take(duck)
	check(cat.mouth.item == duck, "ördek ağza alınamadı")
	await wait(0.4)
	var after: Vector3 = main.guide.target()
	check(after.is_finite() and after.distance_to(duck.center()) > 0.3, "ağızdaki ördek hâlâ gösteriliyor: %s" % after)
	check(before.is_finite(), "başta gösterilen yer yok")
