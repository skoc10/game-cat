extends TestCase
## Kıyafet dolabı: parçalar, kilitler, birlikte takılamayanlar, takım yerleri ve dolap ekranı.

## Eski kayıtlardaki parçalar. Tablolara yalnız sona ekleme yapılır; bunların sırası ve adı değişmez.
const OLD: Dictionary[StringName, Array] = {
	&"coat": [&"gri_tekir", &"smokin", &"uc_renkli", &"krem", &"sarman", &"siyah", &"beyaz", &"duman", &"siyam", &"benekli", &"lila", &"nane"],
	&"eyes": [&"yesil", &"kehribar", &"mavi", &"bakir", &"su_yesili", &"gumus", &"mor", &"cift_renk"],
	&"hat": [&"yok", &"orgu_bere", &"hasir_sapka", &"parti_kulahi", &"cicek_taci", &"denizci_kepi", &"asci_sapkasi", &"fotr", &"tac"],
	&"neck": [&"yok", &"kirmizi_tasma", &"mavi_tasma", &"papyon", &"fular", &"atki", &"inci_kolye"],
	&"clothes": [&"yok", &"kirmizi_kazak", &"cizgili_tisort", &"lacivert_kazak", &"yagmurluk", &"yelek", &"pelerin"],
	&"glasses": [&"yok", &"yuvarlak_gozluk", &"gunes_gozlugu", &"kalpli_gozluk"],
}
const FREE_PART := 0.60
const MOST_TRIANGLES := 5000
const MOST_BYTES := 250 * 1024


func _look(parts: Dictionary) -> CatLook:
	var look := CatLook.new()
	for slot: StringName in parts:
		look.pick(slot, parts[slot])
	return look


func _progress(buttons: int, missions: int) -> void:
	Save.buttons.assign(range(buttons).map(func(i: int) -> String: return "deneme/%d" % i))
	Save.done.assign(range(missions).map(func(i: int) -> StringName: return StringName("deneme_%d" % i)))


func _all() -> Array[Array]:
	var pairs: Array[Array] = []
	for slot in CatLook.SLOTS:
		for id in CatLook.options(slot):
			if id != CatLook.NONE:
				pairs.append([slot, id])
	return pairs


func _is_new(slot: StringName, id: StringName) -> bool:
	return id not in OLD.get(slot, [])


func _menu() -> ClosetMenu:
	var closet := ClosetMenu.new()
	world.add_child(closet)
	return closet


func _card(closet: ClosetMenu, id: StringName) -> Button:
	for card: Button in closet._grid.get_children():
		if card.get_meta(&"id") == id and not card.is_queued_for_deletion():
			return card
	return null


# --- Parçalar ---

func test_there_are_lots_of_things_to_wear() -> void:
	check(_all().size() >= 110, "dolapta yalnız %d parça var" % _all().size())
	for slot: StringName in OLD:
		equal(CatLook.options(slot).slice(0, OLD[slot].size()), OLD[slot], "%s bölümünde eski parçaların sırası" % slot)


func test_every_part_goes_on_and_comes_off() -> void:
	var body: CatBody = (load("res://game/player/cat_body.tscn") as PackedScene).instantiate()
	world.add_child(body)
	var bare := body.find_children("*", "MeshInstance3D", true, false).size()
	for pair in _all():
		if pair[0] in [&"coat", &"eyes"]:
			continue
		body.wear(_look({pair[0]: pair[1]}))
		var costume := body.skeleton.get_node_or_null(String(pair[0]).to_pascal_case()) as MeshInstance3D
		check(costume != null, "%s takılmadı" % pair[1])
		if costume:
			var triangles := 0
			for i in costume.mesh.get_surface_count():
				triangles += (costume.mesh as ArrayMesh).surface_get_array_index_len(i) / 3
			check(triangles <= MOST_TRIANGLES or not _is_new(pair[0], pair[1]), "%s: %d üçgen" % [pair[1], triangles])
		body.wear(CatLook.new())
		equal(body.find_children("*", "MeshInstance3D", true, false).size(), bare, "%s çıkınca kalan parça" % pair[1])


func test_costume_files_stay_small() -> void:
	for pair in _all():
		if _is_new(pair[0], pair[1]) and pair[0] not in [&"coat", &"eyes"]:
			for tail: String in ["", "_pati"] if pair[0] == &"paws" else [""]:
				var bytes := FileAccess.get_file_as_bytes("res://assets/cat/kostum_%s%s.glb" % [CatLook.entry(pair[0], pair[1]).model, tail]).size()
				check(bytes > 0 and bytes <= MOST_BYTES, "%s%s: %d KB" % [pair[1], tail, bytes / 1024])


func test_paws_wear_the_same_socks_in_first_person() -> void:
	var arm := (load("res://assets/cat/pati.glb") as PackedScene).instantiate() as Node3D
	world.add_child(arm)
	var fur := Fur.grow(arm.find_child("kurk"))
	var coat := PawCoat.new(arm, fur, 1)
	var bare := _shown(arm)
	var look := CatLook.new()
	var socks := CatLook.options(&"paws").filter(func(id: StringName) -> bool: return id != CatLook.NONE)
	for id: StringName in socks + [CatLook.NONE]:
		look.pick(&"paws", id)
		coat.wear(look)
		var paint := fur.material_override as ShaderMaterial
		var covered: bool = paint.get_shader_parameter("cover_to") > paint.get_shader_parameter("cover_from")
		equal(covered, id != CatLook.NONE, "%s: altındaki tüy gizleniyor mu" % id)
		var pads := 0 if id == CatLook.NONE or id == &"eldiven" else 1
		equal(_shown(arm), bare + int(covered) - pads, "%s: görünen parça" % id)


## Kazağın kolu da patiye iner; altındaki tüy kumaşın kıvrımlarından çıkmaz.
func test_sleeves_hide_the_fur_of_the_arm() -> void:
	var arm := (load("res://assets/cat/pati.glb") as PackedScene).instantiate() as Node3D
	world.add_child(arm)
	var fur := Fur.grow(arm.find_child("kurk"))
	var coat := PawCoat.new(arm, fur, 1)
	var look := CatLook.new()
	coat.wear(look)
	var bare := _shown(arm)
	look.pick(&"clothes", &"kalpli_kazak")
	coat.wear(look)
	equal(_shown(arm), bare + 1, "kazağın kolu görünmüyor")
	between(fur.material_override.get_shader_parameter("cuff"), 0.05, 0.10, "tüyün bittiği yer")
	look.pick(&"clothes", CatLook.NONE)
	coat.wear(look)
	equal(_shown(arm), bare, "kazağın kolu çıkmadı")
	check(fur.material_override.get_shader_parameter("cuff") >= 1.0, "kolun tüyü geri gelmedi")


## Kolun üstünde görünen örgü sayısı.
func _shown(arm: Node3D) -> int:
	return arm.find_children("*", "MeshInstance3D", true, false).filter(func(part: MeshInstance3D) -> bool: return part.is_visible_in_tree()).size()


# --- Kilitler ---

func test_most_parts_are_open_from_the_start() -> void:
	var open := _all().filter(func(pair: Array) -> bool: return CatLook.is_open(pair[0], pair[1], Vector2i.ZERO)).size()
	check(open >= _all().size() * FREE_PART, "%d parçadan yalnız %d tanesi baştan açık" % [_all().size(), open])


func test_locks_open_exactly_when_promised() -> void:
	var missions := Story.all_missions().size()
	for pair in _all():
		var price := CatLook.price(pair[0], pair[1])
		var after := CatLook.after(pair[0], pair[1])
		check(price == 0 or after == 0, "%s hem düğme hem görev istiyor" % pair[1])
		check(after < missions, "%s için %d görev gerekiyor" % [pair[1], after])
		if price:
			check(not CatLook.is_open(pair[0], pair[1], Vector2i(price - 1, 99)), "%s erken açıldı" % pair[1])
			check(CatLook.is_open(pair[0], pair[1], Vector2i(price, 0)), "%s açılmadı" % pair[1])
		if after:
			check(not CatLook.is_open(pair[0], pair[1], Vector2i(99, after - 1)), "%s erken açıldı" % pair[1])
			check(CatLook.is_open(pair[0], pair[1], Vector2i(0, after)), "%s açılmadı" % pair[1])


func test_the_condition_is_written_under_the_locked_part() -> void:
	Save.wipe()
	TranslationServer.set_locale("tr")
	equal(Closet.condition(&"hat", &"tac"), "36 düğme", "tacın koşulu")
	equal(Closet.condition(&"clothes", &"astronot"), "22 görev", "astronotun koşulu")
	TranslationServer.set_locale("en")
	equal(Closet.condition(&"hat", &"civciv"), "1 mission", "civcivin İngilizce koşulu")
	equal(Closet.condition(&"tail", &"kuyruk_cingiragi"), "1 button", "çıngırağın İngilizce koşulu")
	equal(Closet.condition(&"hat", &"tac"), "36 buttons", "tacın İngilizce koşulu")
	TranslationServer.set_locale("tr")


func test_news_tells_what_has_just_opened() -> void:
	TranslationServer.set_locale("tr")
	equal(CatLook.news(Vector2i(3, 3), Vector2i(3, 3)), "", "ilerleme yokken haber")
	equal(CatLook.news(Vector2i(0, 21), Vector2i(0, 22)), "Dolapta yeni: Astronot", "22. görevin haberi")
	var seen := {}
	for i in 40:
		for pair: Array in [[Vector2i(i, 0), Vector2i(i + 1, 0)], [Vector2i(0, i), Vector2i(0, i + 1)]]:
			for part in CatLook.opened(pair[0], pair[1]):
				var key := "%s/%s" % [part.slot, part.id]
				check(not seen.has(key), "%s iki kez açıldı" % key)
				seen[key] = true
	var locked := _all().filter(func(pair: Array) -> bool: return not CatLook.is_open(pair[0], pair[1], Vector2i.ZERO)).size()
	equal(seen.size(), locked, "oyun boyunca haberi verilen parça")


# --- Birlikte takılamayanlar ---

func test_parts_that_do_not_go_together_push_each_other_off() -> void:
	var rules := 0
	for pair in _all():
		for other: StringName in CatLook.entry(pair[0], pair[1]).get("not_with", {}):
			var ids: Array = CatLook.entry(pair[0], pair[1]).not_with[other]
			for id: StringName in ids if ids else CatLook.options(other):
				if id == CatLook.NONE:
					continue
				check(id in CatLook.options(other), "%s kuralında bilinmeyen parça: %s" % [pair[1], id])
				rules += 1
				var look := _look({pair[0]: pair[1]})
				var gone := look.pick(other, id)
				equal(gone, [{slot = pair[0], id = pair[1]}] as Array[Dictionary], "%s takılınca çıkan" % id)
				equal(look.picked(pair[0]), CatLook.NONE, "%s ile %s birlikte kaldı" % [pair[1], id])
				look = _look({other: id})
				look.pick(pair[0], pair[1])
				equal(look.picked(other), CatLook.NONE, "%s ile %s birlikte kaldı" % [id, pair[1]])
				var loaded := CatLook.new()
				loaded.from_dict({String(pair[0]): String(pair[1]), String(other): String(id)})
				check(loaded.picked(pair[0]) == CatLook.NONE or loaded.picked(other) == CatLook.NONE, "kayıttan %s ile %s birlikte geldi" % [pair[1], id])
	check(rules > 20, "yalnız %d kural denendi" % rules)


func test_surprise_outfits_are_open_and_fit_together() -> void:
	Save.wipe()
	_progress(6, 8)
	var look := CatLook.new()
	var worn := {}
	for i in 300:
		Closet.shuffle(look)
		for slot in CatLook.SLOTS:
			var id := look.picked(slot)
			check(Closet.is_unlocked(slot, id), "kilitli %s giyildi" % id)
			worn["%s/%s" % [slot, id]] = true
			for other in CatLook.SLOTS:
				check(not CatLook.clash(slot, id, other, look.picked(other)), "%s ile %s birlikte" % [id, look.picked(other)])
	check(worn.size() > 60, "üç yüz kılıkta yalnız %d parça" % worn.size())
	Save.wipe()


# --- Kayıt ---

func test_an_old_save_still_opens() -> void:
	var look := CatLook.new()
	look.from_dict({"coat": "sarman", "eyes": "mavi", "hat": "tac", "neck": "papyon", "clothes": "pelerin", "glasses": "yok"})
	equal(look.picked(&"hat"), &"tac", "eski kayıttaki şapka")
	equal(look.picked(&"clothes"), &"pelerin", "eski kayıttaki kıyafet")
	for slot: StringName in [&"back", &"tail", &"paws"]:
		equal(look.picked(slot), CatLook.NONE, "eski kayıtta %s" % slot)
	Save.wipe()
	var file := FileAccess.open(Save.path, FileAccess.WRITE)
	file.store_string(JSON.stringify({version = 1, cat_name = "Duman", look = {"coat": "duman"}, done = ["sangir"], buttons = ["salon/1"], opening_seen = true}))
	file.close()
	Save.load_game()
	equal(Save.cat_name, "Duman", "eski kayıttaki ad")
	equal(Save.outfits.size(), Save.OUTFITS, "takım yeri")
	check(not Closet.has_outfit(0), "eski kayıtta dolu takım yeri")
	Save.wipe()


func test_outfits_are_kept_and_worn() -> void:
	Save.wipe()
	_progress(40, 30)
	var look := _look({&"coat": &"galaksi", &"hat": &"tac", &"clothes": &"tutu", &"paws": &"pembe_patik", &"back": &"peri_kanadi"})
	var kept := look.to_dict()
	Closet.keep_outfit(1, look)
	look.pick(&"hat", CatLook.NONE)
	Save.load_game()
	check(Closet.has_outfit(1) and not Closet.has_outfit(0) and not Closet.has_outfit(2) and not Closet.has_outfit(7), "dolu takım yerleri")
	Closet.wear_outfit(1, look)
	equal(look.to_dict(), kept, "giyilen takım")
	_progress(0, 0)
	Closet.wear_outfit(1, look)
	equal(look.picked(&"coat"), CatLook.new().picked(&"coat"), "kilitli tüy")
	equal(look.picked(&"hat"), CatLook.NONE, "kilitli şapka")
	equal(look.picked(&"clothes"), &"tutu", "açık kıyafet")
	Save.wipe()
	check(not Closet.has_outfit(1), "baştan başlayınca takım yeri boşalmadı")
	for broken: Variant in [null, 5, [1, "a", null, {}], [{"coat": 3}, {"hat": "yok_boyle"}, []]]:
		var file := FileAccess.open(Save.path, FileAccess.WRITE)
		file.store_string(JSON.stringify({outfits = broken}))
		file.close()
		Save.load_game()
		equal(Save.outfits.size(), Save.OUTFITS, "bozuk kayıtta takım yeri")
		for i in Save.OUTFITS:
			if Closet.has_outfit(i):
				Closet.wear_outfit(i, look)
	Save.wipe()


# --- Ekran ---

func test_every_part_has_a_card() -> void:
	Save.wipe()
	var closet := _menu()
	closet.open(&"hat")
	equal(closet.shown_tab(), &"hat", "açılan bölüm")
	equal(ClosetMenu.TABS.keys(), CatLook.SLOTS as Array, "bölümler")
	for slot in CatLook.SLOTS:
		closet._show_tab(slot)
		await tree.process_frame
		for id in CatLook.options(slot):
			check(_card(closet, id) != null, "%s / %s kartı yok" % [slot, id])
		for child: Control in closet._grid.get_children():
			between(child.size.x, 100.0, 200.0, "%s kartının eni" % slot)
	closet._finish()
	check(not tree.paused and not closet.visible, "dolap kapanmadı")


func test_names_fit_on_the_cards() -> void:
	var words := Ui.label("", 13)
	world.add_child(words)
	var font := words.get_theme_font(&"font")
	for locale: String in ["tr", "en"]:
		TranslationServer.set_locale(locale)
		for pair in _all():
			var big := CatLook.options(pair[0]).size() <= ClosetMenu.FEW
			var width := font.get_string_size(Closet.title(pair[0], pair[1]), HORIZONTAL_ALIGNMENT_LEFT, -1, 15 if big else 13).x
			check(width <= (ClosetMenu.FEW_CARD if big else ClosetMenu.CARD).x - 14.0, "%s karta sığmıyor (%s, %.0f)" % [pair[1], locale, width])
	TranslationServer.set_locale("tr")


func test_choosing_a_part_tells_the_game_and_toggles() -> void:
	Save.wipe()
	var closet := _menu()
	var heard: Array[Dictionary] = []
	closet.look_changed.connect(func(look: CatLook) -> void: heard.append(look.to_dict()))
	closet.open(&"clothes")
	closet._choose(&"back", &"peri_kanadi")
	closet._choose(&"clothes", &"ari_kostumu")
	equal(closet.look.picked(&"back"), CatLook.NONE, "arı kostümünün üstünde peri kanadı")
	check(closet._toast.get_meta(&"words").text.contains(Closet.title(&"back", &"peri_kanadi")), "çıkan parça söylenmedi: %s" % closet._toast.get_meta(&"words").text)
	equal(heard.size(), 2, "oyuna verilen haber")
	closet._choose(&"clothes", &"astronot")
	equal(closet.look.picked(&"clothes"), &"ari_kostumu", "kilitli kıyafet")
	equal(heard.size(), 2, "kilitli parça giyilmiş gibi haber verildi")
	closet._choose(&"clothes", &"ari_kostumu")
	equal(closet.look.picked(&"clothes"), CatLook.NONE, "yeniden basınca çıkmadı")
	closet._choose(&"coat", closet.look.picked(&"coat"))
	check(closet.look.picked(&"coat") != CatLook.NONE, "kedi tüysüz kaldı")
	closet._finish()
	equal(Save.look, closet.look.to_dict(), "kaydedilen kılık")
	Save.wipe()


func test_outfit_places_on_the_screen() -> void:
	Save.wipe()
	var closet := _menu()
	closet.open()
	closet._choose(&"hat", &"cilek_sapka")
	closet._press_place(2)
	check(Closet.has_outfit(2), "boş yere basınca takım saklanmadı")
	closet._choose(&"hat", &"kurbaga_sapka")
	closet._press_place(2)
	equal(closet.look.picked(&"hat"), &"cilek_sapka", "dolu yere basınca giyilen şapka")
	closet._choose(&"hat", &"mantar_sapka")
	closet._keep_place(2)
	closet._choose(&"hat", CatLook.NONE)
	closet._press_place(2)
	equal(closet.look.picked(&"hat"), &"mantar_sapka", "üstüne saklanan takım")
	closet._finish()
	Save.wipe()


func test_outfit_picture_waits_its_turn_when_the_section_changes() -> void:
	Save.wipe()
	var closet := _menu()
	closet.open(&"hat")
	var waiting := func() -> Array: return closet._studio._queue.map(func(job: Dictionary) -> Array: return job.shot)
	check(closet._studio._queue.size() > 5, "kartların resmi istenmedi")
	closet._press_place(0)
	equal(waiting.call().front(), ClosetStudio.PORTRAIT, "saklanan takımın resmi sıranın başında değil")
	closet._show_tab(&"neck")
	closet._choose(&"coat", &"sarman")
	equal(waiting.call().count(ClosetStudio.PORTRAIT), 1, "bölüm ve tüy değişince sırada kalan takım resmi")
	equal(waiting.call().count(ClosetStudio.SHOTS[&"hat"]), 0, "eski bölümden kalan kart resmi")
	closet._finish()
	Save.wipe()


func test_nothing_is_drawn_behind_a_closed_closet() -> void:
	Save.wipe()
	var closet := _menu()
	closet.open()
	var views := closet.find_children("*", "SubViewport", true, false)
	equal(views.size(), 2, "dolabın sahneleri")
	# Son resim çekilirken kapatılmış gibi
	views.back().render_target_update_mode = SubViewport.UPDATE_ALWAYS
	closet._finish()
	check(not closet.is_drawing(), "kapalı dolap resim çekiyor")
	for view: SubViewport in views:
		equal(view.render_target_update_mode, SubViewport.UPDATE_DISABLED, "kapalı dolapta çizilen sahne")
	check(not closet._studio.doll.is_processing(), "kapalı dolapta kedi kımıldıyor")
	closet.open()
	check(closet._studio.doll.is_processing(), "yeniden açılınca kedi kımıldamıyor")
	closet._finish()
	Save.wipe()


func _press(closet: ClosetMenu, event: InputEvent) -> void:
	event.pressed = true
	closet._input(event)


func test_keys_and_shoulder_buttons_change_the_section() -> void:
	Save.wipe()
	var closet := _menu()
	closet.open()
	var right := InputEventJoypadButton.new()
	right.button_index = JOY_BUTTON_RIGHT_SHOULDER
	_press(closet, right)
	equal(closet.shown_tab(), &"eyes", "RB")
	var left := InputEventJoypadButton.new()
	left.button_index = JOY_BUTTON_LEFT_SHOULDER
	_press(closet, left)
	_press(closet, left)
	equal(closet.shown_tab(), &"paws", "LB baştan sona döner")
	var key := InputEventKey.new()
	key.physical_keycode = KEY_E
	_press(closet, key)
	equal(closet.shown_tab(), &"coat", "E")
	check(closet.get_viewport().gui_get_focus_owner() == _card(closet, closet.look.picked(&"coat")), "bölüm değişince giyilen parça seçilmedi")
	closet._name.grab_focus()
	_press(closet, key)
	equal(closet.shown_tab(), &"coat", "ad yazarken E bölüm değiştirdi")
	closet._finish()


func test_naming_shows_only_open_coats() -> void:
	Save.wipe()
	_progress(40, 30)
	var closet := _menu()
	closet.open_for_naming()
	check(closet._grid.get_child_count() >= 6, "seçilecek tüy az")
	for card: Button in closet._grid.get_children():
		check(CatLook.is_open(&"coat", card.get_meta(&"id"), Vector2i.ZERO), "%s baştan açık değil" % card.get_meta(&"id"))
	check(not closet._tabs.visible and not closet._outfits.visible and closet._suggestions.visible, "ad ekranında dolabın düğmeleri görünüyor")
	closet._finish()
	check(Save.cat_name != "", "kediye ad verilmedi")
	Save.wipe()
