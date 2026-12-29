class_name Closet
## Kedinin kıyafet dolabının kuralları: hangi parça kaç parlak düğmeyle ya da kaç görevle açılır, rastgele kılık nasıl
## seçilir, takım yerleri nasıl okunur.

## Rastgele kılıkta yuvanın boş kalma payı. Her yere bir şey takılınca kedi görünmez olur.
const BARE := {&"hat": 0.25, &"neck": 0.45, &"clothes": 0.30, &"glasses": 0.60, &"back": 0.50, &"tail": 0.55, &"paws": 0.45}

static var _prizes: Array[Dictionary] = []


## Düğme isteyen parçalar, ucuzdan pahalıya: {slot, id, price}.
static func prizes() -> Array[Dictionary]:
	if _prizes.is_empty():
		for slot in CatLook.SLOTS:
			for id in CatLook.options(slot):
				var price := CatLook.price(slot, id)
				if price > 0:
					_prizes.append({slot = slot, id = id, price = price})
		_prizes.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return a.price < b.price)
	return _prizes


## Oyuncunun ilerlemesi: (bulunan düğme, biten görev). CatLook.news iki ilerleme arasında açılanları söyler.
static func progress() -> Vector2i:
	return Vector2i(Save.buttons.size(), Save.done.size())


static func is_unlocked(slot: StringName, id: StringName) -> bool:
	return CatLook.is_open(slot, id, progress())


static func title(slot: StringName, id: StringName) -> String:
	return TranslationServer.translate(CatLook.title_key(slot, id))


## Kilitli parçanın altına yazılacak koşul: "12 düğme" ya da "5 görev".
static func condition(slot: StringName, id: StringName) -> String:
	var missions := CatLook.after(slot, id)
	return counted(&"CLOSET_MISSIONS", missions) if missions > Save.done.size() else counted(&"CLOSET_PRICE", CatLook.price(slot, id))


## Sayılı söz; İngilizcede tekilin yazılışı ayrıdır ("1 button").
static func counted(key: StringName, n: int) -> String:
	return TranslationServer.translate(key + "_ONE" if n == 1 else String(key)).format({n = n})


## count. düğme bulununca söylenecek söz: ya yeni açılan parça ya da kaç düğme kaldığı.
static func news(count: int) -> String:
	var fresh: PackedStringArray = []
	var left := 0
	for prize in prizes():
		if prize.price == count:
			fresh.append(title(prize.slot, prize.id))
		elif prize.price > count and left == 0:
			left = prize.price - count
	if fresh:
		return TranslationServer.translate(&"BUTTON_UNLOCKED").format({what = ", ".join(fresh)})
	if left > 0:
		return TranslationServer.translate(&"BUTTON_NEXT").format({n = left})
	return TranslationServer.translate(&"BUTTON_ALL") if count >= House.button_total() else TranslationServer.translate(&"BUTTON_KEEP")


## Açık parçalardan, birbiriyle takılabilen rastgele bir kılık.
static func shuffle(look: CatLook) -> void:
	for slot: StringName in BARE:
		look.pick(slot, CatLook.NONE)
	for slot in CatLook.SLOTS:
		var choices := CatLook.options(slot).filter(func(id: StringName) -> bool:
			return id != CatLook.NONE and is_unlocked(slot, id) and not _clashes(look, slot, id))
		if choices and randf() >= BARE.get(slot, 0.0):
			look.pick(slot, choices.pick_random())


static func _clashes(look: CatLook, slot: StringName, id: StringName) -> bool:
	return CatLook.SLOTS.any(func(other: StringName) -> bool: return CatLook.clash(slot, id, other, look.picked(other)))


# --- Takım yerleri ---

static func has_outfit(place: int) -> bool:
	return place >= 0 and place < Save.outfits.size() and not Save.outfits[place].is_empty()


static func keep_outfit(place: int, look: CatLook) -> void:
	Save.outfits[place] = look.to_dict()
	Save.store()


## Yerdeki takımı giydirir. Kilitli parça (baştan başlanan oyunda olabilir) takılmaz.
static func wear_outfit(place: int, look: CatLook) -> void:
	var kept := CatLook.new()
	kept.from_dict(Save.outfits[place])
	var clean := CatLook.new().to_dict()
	for slot in CatLook.SLOTS:
		if is_unlocked(slot, kept.picked(slot)):
			clean[String(slot)] = String(kept.picked(slot))
	look.from_dict(clean)
