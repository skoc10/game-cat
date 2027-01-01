class_name FindikLook
## Fındık'ın kıyafetleri ve tüy renkleri: adları, kartlarının rengi, hangisinin kaç görevden sonra açıldığı.
##
## Kıyafetlerin modellerini tools/blender/findik_wear.py üretir; giydiren Findik.wear, tüyünü boyayan Findik.dye'dır.

const MODEL := "res://assets/house/findik/%s.glb"
## Ad -> [adının anahtarı, kartının rengi, açılması için bitmesi gereken görev sayısı, giyince aldığı duruş]. Giyince
## söyledikleri adının anahtarına "_SAY" eklenerek bulunur. Kedinin parçaları başka sayılarda açılır (CatLook "after"),
## iki hediye aynı göreve denk gelmez.
const OUTFITS: Dictionary[StringName, Array] = {
	&"postaci": ["FINDIK_POSTACI", Color(0.52, 0.74, 0.96), 0, &"wave"],
	&"pijama": ["FINDIK_PIJAMA", Color(0.72, 0.68, 0.98), 0, &"think"],
	&"ari": ["FINDIK_ARI", Color(1.0, 0.82, 0.42), 0, &"cheer"],
	&"asci": ["FINDIK_ASCI", Color(1.0, 0.64, 0.62), 0, &"point"],
	&"yagmur": ["FINDIK_YAGMUR", Color(0.52, 0.80, 0.98), 0, &"cheer"],
	&"cilek": ["FINDIK_CILEK", Color(1.0, 0.60, 0.68), 0, &"cheer"],
	&"kurbaga": ["FINDIK_KURBAGA", Color(0.64, 0.86, 0.52), 2, &"cheer"],
	&"kis": ["FINDIK_KIS", Color(0.50, 0.84, 0.80), 6, &"wave"],
	&"dedektif": ["FINDIK_DEDEKTIF", Color(0.90, 0.72, 0.52), 10, &"point"],
	&"korsan": ["FINDIK_KORSAN", Color(0.56, 0.62, 0.90), 15, &"point"],
	&"sihirbaz": ["FINDIK_SIHIRBAZ", Color(0.77, 0.66, 0.99), 19, &"wave"],
	&"super": ["FINDIK_SUPER", Color(0.98, 0.58, 0.58), 24, &"cheer"],
}
## Ad -> [adının anahtarı, rengi]. İlki modelin kendi rengidir.
const COATS: Dictionary[StringName, Array] = {
	&"findik": ["FINDIK_TUY_FINDIK", Color(0.80, 0.565, 0.41)],
	&"kar": ["FINDIK_TUY_KAR", Color(0.97, 0.945, 0.925)],
	&"duman": ["FINDIK_TUY_DUMAN", Color(0.63, 0.63, 0.70)],
	&"kakao": ["FINDIK_TUY_KAKAO", Color(0.50, 0.325, 0.265)],
	&"bal": ["FINDIK_TUY_BAL", Color(0.98, 0.76, 0.40)],
	&"seker": ["FINDIK_TUY_SEKER", Color(1.00, 0.68, 0.79)],
	&"leylak": ["FINDIK_TUY_LEYLAK", Color(0.76, 0.69, 0.96)],
	&"gok": ["FINDIK_TUY_GOK", Color(0.60, 0.80, 0.97)],
}


static func first_outfit() -> StringName:
	return OUTFITS.keys()[0]


static func first_coat() -> StringName:
	return COATS.keys()[0]


## Kayıttan gelen ad: tanınmıyorsa ilki.
static func known_outfit(id: Variant) -> StringName:
	var name := StringName(str(id))
	return name if OUTFITS.has(name) else first_outfit()


static func known_coat(id: Variant) -> StringName:
	var name := StringName(str(id))
	return name if COATS.has(name) else first_coat()


static func title(outfit: StringName) -> String:
	return TranslationServer.translate(OUTFITS[outfit][0])


## Açılması için bitmesi gereken görev sayısı.
static func price(outfit: StringName) -> int:
	return OUTFITS[outfit][2]


static func is_open(outfit: StringName, finished: int) -> bool:
	return price(outfit) <= finished


## Biten görev sayısı before'dan now'a gelince açılan kıyafetin haberi; açılan yoksa boş.
static func news(before: int, now: int) -> String:
	var fresh: PackedStringArray = []
	for outfit in OUTFITS:
		if is_open(outfit, now) and not is_open(outfit, before):
			fresh.append(title(outfit))
	return TranslationServer.translate(&"FINDIK_CLOSET_NEW").format({what = ", ".join(fresh)}) if fresh else ""
