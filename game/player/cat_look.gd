class_name CatLook
extends RefCounted
## Oyuncunun seçtiği görünüş: tüy, gözler ve kostümler. Dolaptaki bütün seçenekler buradaki tablolardadır.
##
## Tüylerin değerleri coat.gdshader'ın, kumaşların değerleri cloth.gdshader'ın ayarlarıdır. Kostümlerin biçimi
## assets/cat/kostum_*.glb dosyalarındadır; aynı model farklı renklerle birden çok seçenek olabilir.

signal changed

const SLOTS: Array[StringName] = [&"coat", &"eyes", &"hat", &"neck", &"clothes", &"glasses"]
## Şapka, boyunluk, kıyafet ve gözlük yuvalarında "takma" seçeneği.
const NONE := &"yok"
## Burun ve pati yastıklarının olağan rengi.
const PINK := Color(0.90, 0.52, 0.52)

const _PREFIX := {&"coat": "TUY_", &"eyes": "GOZ_"}
const _WHITE := Color(0.97, 0.95, 0.92)
const _BLACK := Color(0.135, 0.122, 0.135)
const _CREAM := Color(0.97, 0.92, 0.82)

## price: evde bulunması gereken düğme sayısı. nose: burun ve pati yastıkları. Geri kalanı coat.gdshader ayarı.
const COATS: Dictionary[StringName, Dictionary] = {
	&"gri_tekir": {"price": 0, "base_color": Color(0.56, 0.55, 0.54), "stripe_color": Color(0.20, 0.19, 0.19), "white_color": _WHITE,
		"tabby": 0.92, "white": 1.0},
	&"smokin": {"price": 0, "base_color": _BLACK, "white_color": _WHITE, "white": 1.0, "white_grow": 0.004, "sock_height": 0.052,
		"blaze_width": 0.75, "tip_light": 1.15, "sheen": Color(0.30, 0.30, 0.36)},
	&"uc_renkli": {"price": 0, "base_color": _WHITE, "patch_color": Color(0.84, 0.43, 0.14), "patch_dark_color": Color(0.12, 0.10, 0.10), "patches": 1.0},
	&"krem": {"price": 0, "base_color": Color(0.90, 0.74, 0.53), "stripe_color": Color(0.80, 0.57, 0.35), "white_color": Color(0.99, 0.95, 0.88),
		"tabby": 0.50, "white": 1.0},
	&"sarman": {"price": 0, "base_color": Color(0.88, 0.53, 0.20), "stripe_color": Color(0.68, 0.29, 0.08), "white_color": Color(0.99, 0.94, 0.86),
		"tabby": 0.95, "white": 1.0, "blaze_width": 0.6, "sock_height": 0.040},
	&"siyah": {"price": 0, "base_color": _BLACK, "tip_light": 1.15, "sheen": Color(0.34, 0.34, 0.42), "nose": Color(0.30, 0.20, 0.21),
		"skin_color": Color(0.62, 0.42, 0.43)},
	&"beyaz": {"price": 3, "base_color": Color(0.97, 0.96, 0.93)},
	&"duman": {"price": 5, "base_color": Color(0.42, 0.48, 0.58), "tip_light": 1.14, "fur_scale": 1.12, "nose": Color(0.48, 0.38, 0.42),
		"skin_color": Color(0.70, 0.56, 0.60)},
	&"siyam": {"price": 8, "base_color": Color(0.93, 0.85, 0.73), "point_color": Color(0.27, 0.17, 0.13), "points": 1.0, "nose": Color(0.36, 0.22, 0.20),
		"skin_color": Color(0.66, 0.46, 0.44)},
	&"benekli": {"price": 12, "base_color": Color(0.87, 0.62, 0.31), "stripe_color": Color(0.18, 0.11, 0.07), "white_color": Color(0.99, 0.94, 0.85),
		"spots": 1.0, "white": 1.0, "blaze_width": 0.0, "sock_height": -1.0},
	&"lila": {"price": 16, "base_color": Color(0.69, 0.56, 0.85), "stripe_color": Color(0.54, 0.39, 0.74), "white_color": Color(0.98, 0.95, 0.99),
		"tabby": 0.75, "white": 1.0},
	&"nane": {"price": 20, "base_color": Color(0.51, 0.81, 0.69), "stripe_color": Color(0.29, 0.63, 0.53), "white_color": Color(0.97, 0.99, 0.95),
		"tabby": 0.75, "white": 1.0},
}

## right ve left sağ ve sol gözün rengi.
const EYES: Dictionary[StringName, Dictionary] = {
	&"yesil": {"price": 0, "right": Color(0.45, 0.66, 0.25)},
	&"kehribar": {"price": 0, "right": Color(0.95, 0.66, 0.12)},
	&"mavi": {"price": 0, "right": Color(0.25, 0.56, 0.90)},
	&"bakir": {"price": 0, "right": Color(0.80, 0.36, 0.12)},
	&"su_yesili": {"price": 4, "right": Color(0.16, 0.72, 0.64)},
	&"gumus": {"price": 9, "right": Color(0.66, 0.71, 0.76)},
	&"mor": {"price": 14, "right": Color(0.58, 0.36, 0.86)},
	&"cift_renk": {"price": 18, "right": Color(0.25, 0.56, 0.90), "left": Color(0.45, 0.66, 0.25)},
}

const _KNIT := {"knit": 1.0, "stitch": 0.0062, "fuzz": 0.45}
const _SATIN := {"rough": 0.45, "gloss": 0.15, "fuzz": 0.3}

## model: kostum_<model>.glb. paint: malzemenin adı -> renk ya da kumaş ayarları. sleeve: patilere inen kolun rengi.
const HATS: Dictionary[StringName, Dictionary] = {
	&"orgu_bere": {"price": 0, "model": "bere", "paint": {
		"dokuma_1": {"base": _KNIT, "main_color": Color(0.86, 0.56, 0.17), "second_color": _CREAM, "stitch": 0.0056, "ribbed": 0.012, "pattern": 1,
			"start": 0.0134, "period": 0.0224, "share": 0.4},
		"ponpon": _CREAM}},
	&"hasir_sapka": {"price": 0, "model": "hasir", "paint": {
		"dokuma_1": {"main_color": Color(0.91, 0.73, 0.42), "knit": 1.0, "braided": true, "stitch": 0.0046, "fuzz": 0.1},
		"dokuma_2": {"base": _SATIN, "main_color": Color(0.78, 0.18, 0.18)}}},
	&"parti_kulahi": {"price": 2, "model": "parti", "paint": {
		"dokuma_1": {"main_color": Color(0.22, 0.58, 0.82), "second_color": Color(1.0, 0.84, 0.30), "pattern": 4, "period": 0.0160, "share": 0.58, "rough": 0.5,
			"gloss": 0.3, "fuzz": 0.0},
		"ponpon": Color(0.96, 0.42, 0.52)}},
	&"cicek_taci": {"price": 6, "model": "cicek"},
	&"denizci_kepi": {"price": 11, "model": "denizci", "paint": {
		"dokuma_1": {"main_color": Color(0.97, 0.96, 0.93), "fuzz": 0.1}, "dokuma_2": {"main_color": Color(0.07, 0.12, 0.30)}}},
	&"asci_sapkasi": {"price": 15, "model": "asci", "paint": {"dokuma_1": {"main_color": Color(0.98, 0.97, 0.95), "fuzz": 0.1}}},
	&"fotr": {"price": 22, "model": "fotr", "paint": {
		"dokuma_1": {"main_color": Color(0.47, 0.32, 0.21), "fuzz": 0.6}, "dokuma_2": {"base": _SATIN, "main_color": Color(0.15, 0.10, 0.10)}}},
	&"tac": {"price": 36, "model": "tac", "paint": {"dokuma_1": {"main_color": Color(0.58, 0.05, 0.13), "fuzz": 1.6}}},
}
const NECKWEAR: Dictionary[StringName, Dictionary] = {
	&"kirmizi_tasma": {"price": 0, "model": "tasma", "paint": {"renkli_mat": Color(0.70, 0.06, 0.08)}},
	&"mavi_tasma": {"price": 0, "model": "tasma", "paint": {"renkli_mat": Color(0.13, 0.36, 0.72)}},
	&"papyon": {"price": 4, "model": "papyon", "paint": {
		"dokuma_1": {"base": _SATIN, "main_color": Color(0.20, 0.22, 0.52), "second_color": _CREAM, "pattern": 4, "period": 0.0072, "share": 0.44}}},
	&"fular": {"price": 7, "model": "fular", "paint": {
		"dokuma_1": {"main_color": Color(0.74, 0.12, 0.11), "second_color": _CREAM, "pattern": 4, "period": 0.0115, "share": 0.40, "trim": 0.0024}}},
	&"atki": {"price": 13, "model": "atki", "paint": {
		"dokuma_1": {"base": _KNIT, "main_color": Color(0.16, 0.42, 0.41), "second_color": _CREAM, "pattern": 1, "period": 0.0496, "share": 0.30}}},
	&"inci_kolye": {"price": 28, "model": "inci"},
}
const CLOTHES: Dictionary[StringName, Dictionary] = {
	&"kirmizi_kazak": {"price": 0, "model": "kazak", "sleeve": Color(0.68, 0.10, 0.11), "paint": {
		"dokuma_1": {"base": _KNIT, "main_color": Color(0.68, 0.10, 0.11), "second_color": _CREAM, "ribbed": 0.0105, "pattern": 2, "start": 0.0130,
			"period": 0.0230}}},
	&"cizgili_tisort": {"price": 0, "model": "tisort", "paint": {
		"dokuma_1": {"main_color": Color(0.97, 0.95, 0.91), "second_color": Color(0.13, 0.26, 0.49), "pattern": 1, "period": 0.0135, "share": 0.42, "trim": 0.0030}}},
	&"lacivert_kazak": {"price": 5, "model": "kazak", "sleeve": Color(0.15, 0.24, 0.43), "paint": {
		"dokuma_1": {"base": _KNIT, "main_color": Color(0.15, 0.24, 0.43), "second_color": Color(0.92, 0.66, 0.24), "ribbed": 0.0105, "pattern": 1,
			"start": 0.0198, "period": 0.0397, "share": 0.375}}},
	&"yagmurluk": {"price": 10, "model": "yagmurluk", "sleeve": Color(1.0, 0.71, 0.03), "paint": {
		"dokuma_1": {"main_color": Color(1.0, 0.71, 0.03), "rough": 0.38, "gloss": 0.8, "fuzz": 0.0}}},
	&"yelek": {"price": 17, "model": "yelek", "paint": {
		"dokuma_1": {"main_color": Color(0.23, 0.35, 0.27), "second_color": Color(0.70, 0.60, 0.36), "pattern": 3, "period": 0.0255, "share": 0.30, "trim": 0.0032}}},
	&"pelerin": {"price": 30, "model": "pelerin", "paint": {
		"dokuma_1": {"main_color": Color(0.68, 0.06, 0.12), "second_color": Color(0.93, 0.70, 0.30), "rough": 0.7, "fuzz": 0.9, "trim": 0.0034},
		"dokuma_2": {"main_color": Color(0.68, 0.06, 0.12), "rough": 0.7, "fuzz": 0.9}}},
}
const GLASSES: Dictionary[StringName, Dictionary] = {
	&"yuvarlak_gozluk": {"price": 0, "model": "yuvarlak"},
	&"gunes_gozlugu": {"price": 0, "model": "gunes"},
	&"kalpli_gozluk": {"price": 24, "model": "kalp"},
}

const _TABLES := {&"coat": COATS, &"eyes": EYES, &"hat": HATS, &"neck": NECKWEAR, &"clothes": CLOTHES, &"glasses": GLASSES}

var _picked: Dictionary[StringName, StringName] = {}


func _init() -> void:
	for slot in SLOTS:
		_picked[slot] = _default(slot)


func pick(slot: StringName, id: StringName) -> void:
	if slot not in SLOTS or id not in options(slot):
		push_warning("Bilinmeyen görünüş: %s / %s" % [slot, id])
		return
	if _picked[slot] != id:
		_picked[slot] = id
		changed.emit()


func picked(slot: StringName) -> StringName:
	return _picked.get(slot, NONE)


func to_dict() -> Dictionary:
	var data := {}
	for slot in SLOTS:
		data[String(slot)] = String(_picked[slot])
	return data


## Kayıttan okur; bozuk ya da bilinmeyen değerler varsayılana döner.
func from_dict(data: Dictionary) -> void:
	for slot in SLOTS:
		var value: Variant = data.get(String(slot), data.get(slot))
		var id := StringName(value) if value is String or value is StringName else &""
		_picked[slot] = id if id in options(slot) else _default(slot)
	changed.emit()


## Yuvadaki bütün seçenekler, dolapta görünecekleri sırayla.
static func options(slot: StringName) -> Array[StringName]:
	var ids: Array[StringName] = []
	if _has_none(slot):
		ids.append(NONE)
	ids.append_array(_TABLES.get(slot, {}).keys())
	return ids


## Seçeneğin çeviri anahtarı.
static func title_key(slot: StringName, id: StringName) -> String:
	return _PREFIX.get(slot, "KOSTUM_") + String(id).to_upper()


## Açılması için evde bulunması gereken düğme sayısı; 0 ise baştan açıktır.
static func price(slot: StringName, id: StringName) -> int:
	return entry(slot, id).get("price", 0)


## Seçeneğin tablodaki değerleri; "yok" için boş.
static func entry(slot: StringName, id: StringName) -> Dictionary:
	return _TABLES.get(slot, {}).get(id, {})


## Birinci şahısta görünen patinin renkleri: Fur.grow'a verilecek fur.gdshader ayarları. Her tüyde aynı ayarlar
## döner; pati yeniden boyanınca önceki tüyden iz kalmaz.
func paw_colors() -> Dictionary:
	var coat := entry(&"coat", picked(&"coat"))
	var base: Color = coat.base_color
	var colors := {"base_color": base, "stripe_color": base, "sock_color": base, "sock_end": 0.030, "stripes": 27.0}
	if coat.has("tabby"):
		colors.stripe_color = base.lerp(coat.stripe_color, coat.tabby)
	if coat.get("white", 0.0) > 0.0 and coat.get("sock_height", 1.0) > 0.0:
		colors.sock_color = coat.white_color
	if coat.has("points"):
		colors.sock_color = coat.point_color
		colors.sock_end = 0.052
	if coat.has("patches"):
		# Beyaz patinin gerisinde, kolda turuncu leke
		colors.base_color = coat.patch_color
		colors.stripe_color = coat.patch_color
		colors.sock_end = 0.085
	if coat.has("spots"):
		colors.stripe_color = base.lerp(coat.stripe_color, 0.85)
		colors.stripes = 44.0
	return colors


## Kolu patilere kadar inen kıyafette kolun rengi, yoksa null.
func sleeve_color() -> Variant:
	return entry(&"clothes", picked(&"clothes")).get("sleeve")


static func _has_none(slot: StringName) -> bool:
	return slot in SLOTS and slot != &"coat" and slot != &"eyes"


static func _default(slot: StringName) -> StringName:
	return NONE if _has_none(slot) else _TABLES[slot].keys()[0]
