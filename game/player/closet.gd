class_name Closet
## Kedinin kıyafet dolabının kuralları: hangi parça kaç parlak düğmeyle açılır.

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


static func is_unlocked(slot: StringName, id: StringName) -> bool:
	return CatLook.price(slot, id) <= Save.buttons.size()


static func title(slot: StringName, id: StringName) -> String:
	return TranslationServer.translate(CatLook.title_key(slot, id))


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
