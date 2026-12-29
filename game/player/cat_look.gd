class_name CatLook
extends RefCounted
## Oyuncunun seçtiği görünüş: tüy, gözler ve kostümler. Dolaptaki bütün seçenekler buradaki tablolardadır.
##
## Tüylerin değerleri coat.gdshader'ın, kumaşların değerleri cloth.gdshader'ın ayarlarıdır. Kostümlerin biçimi
## assets/cat/kostum_*.glb dosyalarındadır; aynı model farklı renklerle birden çok seçenek olabilir.

signal changed

const SLOTS: Array[StringName] = [&"coat", &"eyes", &"hat", &"neck", &"clothes", &"glasses", &"back", &"tail", &"paws"]
## Tüy ve göz dışındaki yuvalarda "takma" seçeneği.
const NONE := &"yok"
## Burun ve pati yastıklarının olağan rengi.
const PINK := Color(0.90, 0.52, 0.52)

const _PREFIX := {&"coat": "TUY_", &"eyes": "GOZ_"}
const _WHITE := Color(0.97, 0.95, 0.92)
const _BLACK := Color(0.135, 0.122, 0.135)
const _CREAM := Color(0.97, 0.92, 0.82)
const _MILK := Color(1.0, 0.97, 0.95)
const _SUGAR := Color(0.98, 0.52, 0.68)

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
	&"pembe_seker": {"base_color": Color(1.0, 0.56, 0.70), "dye": 6, "dye_a": Color(1.0, 0.56, 0.70), "white_color": Color(1.0, 0.94, 0.95), "white": 1.0,
		"blush": 0.6, "nose": Color(0.96, 0.40, 0.52)},
	&"gokkusagi": {"price": 34, "base_color": Color(1.0, 0.70, 0.75), "dye": 1, "white_color": Color(1.0, 0.98, 0.98), "white": 1.0, "blush": 0.5},
	&"galaksi": {"after": 25, "base_color": Color(0.26, 0.20, 0.52), "dye": 2, "dye_a": Color(0.24, 0.18, 0.50), "dye_b": Color(0.72, 0.34, 0.78), "dye_c": Color(0.28, 0.46, 0.90),
		"white_color": Color(0.80, 0.72, 0.98), "white": 1.0, "white_grow": -0.004, "sock_height": 0.036, "nose": Color(0.86, 0.50, 0.78),
		"skin_color": Color(0.80, 0.56, 0.86), "tip_light": 1.14},
	&"cilekli_sut": {"base_color": Color(1.0, 0.93, 0.91), "point_color": Color(0.99, 0.55, 0.68), "points": 1.0, "blush": 0.5, "nose": Color(0.94, 0.38, 0.48)},
	&"panda": {"base_color": Color(0.98, 0.97, 0.95), "dye": 3, "dye_a": Color(0.98, 0.97, 0.95), "dye_b": Color(0.20, 0.16, 0.20),
		"nose": Color(0.26, 0.18, 0.21), "skin_color": Color(0.46, 0.34, 0.38)},
	&"kaplan_yavrusu": {"base_color": Color(1.0, 0.60, 0.20), "stripe_color": Color(0.22, 0.12, 0.09), "white_color": Color(1.0, 0.96, 0.89), "tabby": 1.0,
		"tabby_wide": 0.55, "tabby_rest": 0.006, "white": 1.0, "white_grow": 0.005, "sock_height": 0.030, "nose": Color(0.93, 0.50, 0.46), "stripe_share": 1.0},
	&"inek": {"base_color": Color(0.99, 0.97, 0.95), "dye": 4, "dye_a": Color(0.99, 0.97, 0.95), "dye_b": Color(0.24, 0.17, 0.17), "white_color": Color(0.99, 0.97, 0.95),
		"white": 1.0, "blush": 0.6, "nose": Color(0.98, 0.58, 0.62)},
	&"matcha": {"base_color": Color(0.68, 0.80, 0.42), "dye": 8, "dye_a": Color(0.62, 0.76, 0.36), "dye_b": Color(1.0, 0.97, 0.85), "dye_c": Color(0.82, 0.88, 0.58),
		"white_color": Color(1.0, 0.97, 0.87), "white": 1.0, "blush": 0.4, "nose": Color(0.93, 0.58, 0.52)},
	&"bulut": {"base_color": Color(0.56, 0.78, 0.98), "dye": 5, "dye_a": Color(0.50, 0.75, 0.99), "dye_b": Color(1.0, 0.99, 0.98), "dye_c": Color(0.76, 0.89, 1.0),
		"white_color": Color(1.0, 0.99, 0.98), "white": 1.0, "blush": 0.6},
	&"lavanta": {"base_color": Color(0.70, 0.60, 0.94), "dye": 8, "dye_a": Color(0.66, 0.55, 0.93), "dye_b": Color(1.0, 0.86, 0.93), "dye_c": Color(0.84, 0.76, 0.98),
		"white_color": Color(1.0, 0.95, 0.98), "white": 1.0, "blush": 0.5},
	&"seftali": {"base_color": Color(1.0, 0.68, 0.50), "dye": 8, "dye_a": Color(1.0, 0.62, 0.42), "dye_b": Color(1.0, 0.62, 0.68), "dye_c": Color(1.0, 0.76, 0.58),
		"white_color": Color(1.0, 0.96, 0.90), "white": 1.0, "sock_height": -1.0, "blush": 0.9},
	&"kurabiye": {"price": 23, "base_color": Color(0.90, 0.68, 0.42), "dye": 7, "dye_a": Color(0.92, 0.70, 0.44), "dye_b": Color(0.34, 0.19, 0.13), "dye_c": Color(0.83, 0.56, 0.32),
		"white_color": Color(1.0, 0.95, 0.86), "white": 1.0, "white_grow": -0.004, "sock_height": -1.0, "blush": 0.6, "nose": Color(0.60, 0.34, 0.28)},
}

## right ve left sağ ve sol gözün rengi; ötekiler cat_eye.gdshader ayarı.
const EYES: Dictionary[StringName, Dictionary] = {
	&"yesil": {"price": 0, "right": Color(0.45, 0.66, 0.25)},
	&"kehribar": {"price": 0, "right": Color(0.95, 0.66, 0.12)},
	&"mavi": {"price": 0, "right": Color(0.25, 0.56, 0.90)},
	&"bakir": {"price": 0, "right": Color(0.80, 0.36, 0.12)},
	&"su_yesili": {"price": 4, "right": Color(0.16, 0.72, 0.64)},
	&"gumus": {"price": 9, "right": Color(0.66, 0.71, 0.76)},
	&"mor": {"price": 14, "right": Color(0.58, 0.36, 0.86)},
	&"cift_renk": {"price": 18, "right": Color(0.25, 0.56, 0.90), "left": Color(0.45, 0.66, 0.25)},
	&"pembe": {"right": Color(0.98, 0.34, 0.56), "iris_low": Color(1.0, 0.76, 0.84), "iris_blend": 0.9},
	&"lila": {"right": Color(0.62, 0.46, 0.96), "iris_low": Color(0.96, 0.80, 1.0), "iris_blend": 0.9},
	&"altin": {"right": Color(1.0, 0.62, 0.05), "iris_low": Color(1.0, 0.95, 0.50), "iris_blend": 1.0},
	&"buz_mavisi": {"right": Color(0.40, 0.78, 1.0), "iris_low": Color(0.92, 1.0, 1.0), "iris_blend": 0.9},
	&"gokkusagi": {"price": 27, "right": Color(0.98, 0.60, 0.80), "rainbow": 1.0},
	&"yildizli": {"after": 16, "right": Color(0.24, 0.26, 0.78), "iris_low": Color(0.98, 0.62, 0.86), "iris_blend": 0.8, "starry": 1.0},
}

const _KNIT := {"knit": 1.0, "stitch": 0.0062, "fuzz": 0.45}
const _SATIN := {"rough": 0.45, "gloss": 0.15, "fuzz": 0.3}

## model: kostum_<model>.glb. paint: malzemenin adı -> renk ya da kumaş ayarları. sleeve: patilere inen kolun rengi.
## price: evde bulunması gereken düğme, after: bitmesi gereken görev sayısı; ikisi de yoksa parça baştan açıktır.
## not_with: birlikte takılamayanlar, yuva -> adlar (boş liste: o yuvadaki her şey). thick: kumaşın kalınlığı
## (yeni modellerde dosyanın içindedir). wing_ahead: kanatlar bu kıyafetin üstünde ne kadar öne kayar (metre).
const HATS: Dictionary[StringName, Dictionary] = {
	&"orgu_bere": {"price": 0, "model": "bere", "paint": {
		"dokuma_1": {"base": _KNIT, "main_color": Color(1.0, 0.68, 0.28), "second_color": _MILK, "stitch": 0.0056, "ribbed": 0.012, "pattern": 1,
			"start": 0.0134, "period": 0.0224, "share": 0.4},
		"ponpon": _MILK}},
	&"hasir_sapka": {"price": 0, "model": "hasir", "paint": {
		"dokuma_1": {"main_color": Color(0.98, 0.80, 0.50), "knit": 1.0, "braided": true, "stitch": 0.0046, "fuzz": 0.1},
		"dokuma_2": {"base": _SATIN, "main_color": Color(0.97, 0.36, 0.48)}}},
	&"parti_kulahi": {"price": 2, "model": "parti", "paint": {
		"dokuma_1": {"main_color": Color(0.38, 0.72, 0.98), "second_color": Color(1.0, 0.90, 0.48), "pattern": 4, "period": 0.0160, "share": 0.58, "rough": 0.5,
			"gloss": 0.3, "fuzz": 0.0},
		"ponpon": Color(1.0, 0.48, 0.64)}},
	&"cicek_taci": {"price": 6, "model": "cicek"},
	&"denizci_kepi": {"price": 11, "model": "denizci", "paint": {
		"dokuma_1": {"main_color": Color(0.97, 0.96, 0.93), "fuzz": 0.1}, "dokuma_2": {"main_color": Color(0.24, 0.40, 0.82)}}},
	&"asci_sapkasi": {"price": 15, "model": "asci", "paint": {"dokuma_1": {"main_color": Color(0.98, 0.97, 0.95), "fuzz": 0.1}}},
	&"fotr": {"price": 22, "model": "fotr", "paint": {
		"dokuma_1": {"main_color": Color(0.80, 0.54, 0.37), "fuzz": 0.6}, "dokuma_2": {"base": _SATIN, "main_color": Color(0.97, 0.45, 0.58)}}},
	&"tac": {"price": 36, "model": "tac", "paint": {
		"dokuma_1": {"main_color": Color(0.93, 0.22, 0.42), "fuzz": 1.6}, "yakut": Color(0.98, 0.30, 0.48), "safir": Color(0.36, 0.64, 1.0)}},
	&"tavsan_bere": {"model": "tavsan_bere", "paint": {
		"dokuma_1": {"base": _KNIT, "main_color": _SUGAR, "stitch": 0.0052}, "dokuma_2": {"base": _KNIT, "main_color": _MILK, "stitch": 0.0052, "ribbed": 0.012}}},
	&"ayicik_baslik": {"model": "ayicik_baslik"},
	&"cilek_sapka": {"model": "cilek_sapka"},
	&"kurbaga_sapka": {"model": "kurbaga_sapka"},
	&"mantar_sapka": {"model": "mantar_sapka"},
	&"melek_halesi": {"price": 25, "model": "melek_halesi"},
	&"tek_boynuz": {"after": 9, "model": "tek_boynuz"},
	&"ari_anteni": {"model": "ari_anteni", "paint": {
		"dokuma_1": {"main_color": Color(1.0, 0.85, 0.42), "second_color": Color(0.52, 0.35, 0.30), "pattern": 1, "period": 0.0130, "share": 0.42}}},
	&"cadi_sapkasi": {"after": 5, "model": "cadi_sapkasi", "paint": {
		"dokuma_1": {"main_color": Color(0.72, 0.62, 0.92), "fuzz": 0.6}}},
	&"kocaman_fiyonk": {"model": "kocaman_fiyonk", "paint": {
		"dokuma_1": {"base": _SATIN, "main_color": _SUGAR, "second_color": _MILK, "pattern": 4, "period": 0.0130, "share": 0.46}}},
	&"kedi_kulaklik": {"model": "kedi_kulaklik"},
	&"civciv": {"after": 1, "model": "civciv"},
	&"mandalina": {"model": "mandalina"},
	&"uyku_basligi": {"model": "uyku_basligi", "paint": {
		"dokuma_1": {"main_color": Color(0.66, 0.72, 0.96), "fuzz": 0.5}}},
	&"deniz_taci": {"model": "deniz_taci"},
}
const NECKWEAR: Dictionary[StringName, Dictionary] = {
	&"kirmizi_tasma": {"price": 0, "model": "tasma", "paint": {"renkli_mat": Color(0.90, 0.10, 0.18)}},
	&"mavi_tasma": {"price": 0, "model": "tasma", "paint": {"renkli_mat": Color(0.28, 0.58, 0.96)}},
	&"papyon": {"price": 4, "model": "papyon", "paint": {
		"dokuma_1": {"base": _SATIN, "main_color": Color(0.44, 0.44, 0.92), "second_color": _MILK, "pattern": 4, "period": 0.0072, "share": 0.44}}},
	&"fular": {"price": 7, "model": "fular", "paint": {
		"dokuma_1": {"main_color": Color(0.93, 0.16, 0.26), "second_color": _MILK, "pattern": 4, "period": 0.0115, "share": 0.40, "trim": 0.0024}}},
	&"atki": {"price": 13, "model": "atki", "paint": {
		"dokuma_1": {"base": _KNIT, "main_color": Color(0.26, 0.74, 0.66), "second_color": _MILK, "pattern": 1, "period": 0.0496, "share": 0.30}}},
	&"inci_kolye": {"price": 28, "model": "inci"},
	&"cingirakli_kurdele": {"model": "cingirakli_kurdele", "paint": {"dokuma_1": {"base": _SATIN, "main_color": Color(0.95, 0.36, 0.46), "gloss": 0.35}}},
	&"bulut_yaka": {"model": "bulut_yaka"},
	&"dantel_yaka": {"model": "dantel_yaka", "paint": {
		"dokuma_1": {"main_color": _MILK, "second_color": Color(0.93, 0.62, 0.72), "pattern": 10, "period": 0.0052, "fuzz": 0.2}}},
	&"kalp_madalyon": {"price": 19, "model": "kalp_madalyon"},
	&"cicek_kolye": {"model": "cicek_kolye"},
	&"balik_kunye": {"model": "balik_kunye", "paint": {"dokuma_1": {"main_color": Color(0.42, 0.82, 0.70), "rough": 0.6, "fuzz": 0.2}}},
	&"ponpon_atki": {"model": "ponpon_atki", "paint": {"dokuma_1": {"base": _KNIT, "main_color": Color(0.70, 0.58, 0.93), "stitch": 0.0074}}},
	&"cilek_mendil": {"model": "cilek_mendil", "paint": {
		"dokuma_1": {"main_color": _MILK, "second_color": Color(0.98, 0.60, 0.70), "pattern": 9, "period": 0.0100, "share": 0.5}}},
}
## Sırtında kendi kanadı ya da çantası olan kıyafetle takılamayanlar.
const _ON_THE_BACK: Array[StringName] = [&"melek_kanadi", &"peri_kanadi", &"yarasa_kanadi", &"sirt_cantasi", &"roket"]
const CLOTHES: Dictionary[StringName, Dictionary] = {
	&"kirmizi_kazak": {"price": 0, "model": "kazak", "thick": 0.0100, "sleeve": Color(0.90, 0.13, 0.20), "paint": {
		"dokuma_1": {"base": _KNIT, "main_color": Color(0.90, 0.13, 0.20), "second_color": _MILK, "ribbed": 0.0105, "pattern": 2, "start": 0.0130,
			"period": 0.0230}}},
	&"cizgili_tisort": {"price": 0, "model": "tisort", "thick": 0.0060, "paint": {
		"dokuma_1": {"main_color": _MILK, "second_color": Color(0.34, 0.58, 0.95), "pattern": 1, "period": 0.0135, "share": 0.42, "trim": 0.0030}}},
	&"lacivert_kazak": {"price": 5, "model": "kazak", "thick": 0.0100, "sleeve": Color(0.26, 0.36, 0.76), "paint": {
		"dokuma_1": {"base": _KNIT, "main_color": Color(0.26, 0.36, 0.76), "second_color": Color(1.0, 0.84, 0.44), "ribbed": 0.0105, "pattern": 1,
			"start": 0.0198, "period": 0.0397, "share": 0.375}}},
	&"yagmurluk": {"price": 10, "model": "yagmurluk", "thick": 0.0110, "wing_ahead": -0.012, "sleeve": Color(1.0, 0.76, 0.10), "paint": {
		"dokuma_1": {"main_color": Color(1.0, 0.76, 0.10), "rough": 0.38, "gloss": 0.8, "fuzz": 0.0}, "dugme": Color(0.98, 0.45, 0.57)}},
	&"yelek": {"price": 17, "model": "yelek", "thick": 0.0062, "paint": {
		"dokuma_1": {"main_color": Color(0.44, 0.78, 0.60), "second_color": Color(1.0, 0.90, 0.62), "pattern": 3, "period": 0.0255, "share": 0.30, "trim": 0.0032}}},
	&"pelerin": {"price": 30, "model": "pelerin", "not_with": {&"back": [], &"neck": [&"cilek_mendil"]}, "paint": {
		"dokuma_1": {"main_color": Color(0.91, 0.11, 0.24), "second_color": Color(1.0, 0.84, 0.48), "rough": 0.7, "fuzz": 0.9, "trim": 0.0034},
		"dokuma_2": {"main_color": Color(0.91, 0.11, 0.24), "rough": 0.7, "fuzz": 0.9}}},
	&"ari_kostumu": {"model": "ari_kostumu", "not_with": {&"back": _ON_THE_BACK}, "sleeve": Color(1.0, 0.78, 0.28), "paint": {
		"dokuma_1": {"main_color": Color(1.0, 0.78, 0.28), "second_color": Color(0.46, 0.30, 0.25), "pattern": 1, "period": 0.0400, "start": 0.0300, "share": 0.44, "fuzz": 0.9}}},
	&"cilek_tulumu": {"model": "cilek_tulumu", "sleeve": Color(0.95, 0.34, 0.44), "paint": {
		"dokuma_1": {"main_color": Color(0.95, 0.34, 0.44), "second_color": Color(1.0, 0.93, 0.66), "pattern": 7, "fuzz": 0.6}}},
	&"tavsan_hoodie": {"model": "tavsan_hoodie", "sleeve": Color(0.76, 0.66, 0.96), "paint": {
		"dokuma_1": {"main_color": Color(0.76, 0.66, 0.96), "ribbed": 0.0095, "fuzz": 0.8}}},
	&"dinozor": {"after": 7, "model": "dinozor", "not_with": {&"tail": []}, "sleeve": Color(0.46, 0.84, 0.66), "paint": {"dokuma_1": {"main_color": Color(0.46, 0.84, 0.66), "fuzz": 0.8}}},
	&"yildizli_pijama": {"model": "yildizli_pijama", "sleeve": Color(0.52, 0.62, 0.92), "paint": {
		"dokuma_1": {"main_color": Color(0.52, 0.62, 0.92), "second_color": Color(1.0, 0.92, 0.62), "pattern": 6, "fuzz": 0.4}}},
	&"denizci_ustlugu": {"model": "denizci_ustlugu", "paint": {
		"dokuma_1": {"main_color": _MILK, "second_color": Color(0.40, 0.58, 0.90), "pattern": 11, "period": 0.0050, "start": 0.0050, "share": 0.44, "fuzz": 0.2},
		"dokuma_2": {"main_color": Color(0.40, 0.58, 0.90), "second_color": _MILK, "pattern": 11, "period": 0.0038, "start": 0.0040, "share": 0.36, "fuzz": 0.2}}},
	&"kalpli_kazak": {"model": "kalpli_kazak", "sleeve": _CREAM, "paint": {
		"dokuma_1": {"base": _KNIT, "main_color": _MILK, "second_color": Color(0.97, 0.45, 0.58), "ribbed": 0.0110, "pattern": 5}}},
	&"gokkusagi_kazak": {"model": "gokkusagi_kazak", "sleeve": Color(0.98, 0.66, 0.74), "paint": {
		"dokuma_1": {"base": _KNIT, "main_color": _MILK, "second_color": _MILK, "ribbed": 0.0110, "trim": 0.0112, "pattern": 8, "period": 0.0149}}},
	&"tutu": {"model": "tutu", "thick": 0.0090, "wing_ahead": 0.022, "paint": {"dokuma_1": {"base": _SATIN, "main_color": Color(0.98, 0.55, 0.70), "gloss": 0.0, "rough": 0.6}}},
	&"panda_tulumu": {"model": "panda_tulumu", "not_with": {&"back": [&"sirt_cantasi", &"roket"]}, "wing_ahead": -0.016, "sleeve": Color(0.26, 0.21, 0.26), "paint": {
		"dokuma_1": {"main_color": _MILK, "fuzz": 0.8}, "dokuma_2": {"main_color": Color(0.26, 0.21, 0.26), "fuzz": 0.9}}},
	&"astronot": {"after": 22, "model": "astronot", "not_with": {&"back": _ON_THE_BACK, &"neck": [&"fular", &"cilek_mendil"]}, "sleeve": _MILK, "paint": {
		"dokuma_1": {"main_color": Color(0.90, 0.92, 1.0), "second_color": Color(0.72, 0.66, 0.96), "pattern": 1, "period": 0.030, "start": -0.015, "share": 0.10, "rough": 0.7, "fuzz": 0.2}}},
	&"kelebek_yelek": {"price": 21, "model": "kelebek_yelek", "paint": {
		"dokuma_1": {"main_color": Color(0.76, 0.66, 0.96), "second_color": Color(0.58, 0.45, 0.84), "pattern": 12, "period": 0.0290, "rough": 0.55, "gloss": 0.2, "fuzz": 0.2}}},
	&"yagmur_bulutu": {"price": 32, "model": "yagmur_bulutu", "not_with": {&"neck": [], &"back": [&"sirt_cantasi", &"cilek_canta", &"roket"]}, "wing_ahead": -0.030},
}
const GLASSES: Dictionary[StringName, Dictionary] = {
	&"yuvarlak_gozluk": {"price": 0, "model": "yuvarlak"},
	&"gunes_gozlugu": {"price": 0, "model": "gunes", "paint": {"plastik_siyah": Color(0.99, 0.60, 0.72), "gunes_cami": Color(0.26, 0.15, 0.32, 0.88)}},
	&"kalpli_gozluk": {"price": 24, "model": "kalp", "paint": {"plastik_kirmizi": Color(0.94, 0.16, 0.32)}},
	&"tombul_kalp_gozluk": {"model": "tombul_kalp_gozluk"},
	&"yildiz_gozluk": {"model": "yildiz_gozluk"},
	&"cicek_gozluk": {"model": "cicek_gozluk"},
	&"kedi_gozu_gozluk": {"model": "kedi_gozu_gozluk"},
	&"pembe_yuvarlak_gozluk": {"model": "pembe_yuvarlak_gozluk"},
	&"piksel_gozluk": {"after": 12, "model": "piksel_gozluk"},
}
const BACKS: Dictionary[StringName, Dictionary] = {
	&"melek_kanadi": {"after": 18, "model": "melek_kanadi", "wing": true},
	&"peri_kanadi": {"model": "peri_kanadi", "wing": true},
	&"yarasa_kanadi": {"after": 14, "model": "yarasa_kanadi", "wing": true},
	&"sirt_cantasi": {"model": "sirt_cantasi"},
	&"cilek_canta": {"model": "cilek_canta"},
	&"roket": {"after": 20, "model": "roket"},
}
const TAILS: Dictionary[StringName, Dictionary] = {
	&"kuyruk_fiyongu": {"model": "kuyruk_fiyongu"},
	&"kuyruk_cingiragi": {"price": 1, "model": "kuyruk_cingiragi"},
	&"kuyruk_cicegi": {"model": "kuyruk_cicegi"},
	&"yildiz_halka": {"model": "yildiz_halka"},
}
## Dört ayağa giyilir; birinci şahıstaki eşinin modeli kostum_<model>_pati.glb.
const SOCKS: Dictionary[StringName, Dictionary] = {
	&"cizgili_corap": {"model": "cizgili_corap", "paint": {
		"dokuma_1": {"base": _KNIT, "main_color": _SUGAR, "second_color": _MILK, "stitch": 0.0040, "pattern": 1, "period": 0.0160, "start": 0.0, "share": 0.5}}},
	&"pembe_patik": {"model": "pembe_patik"},
	&"ay_yildiz_corap": {"model": "ay_yildiz_corap", "paint": {
		"dokuma_1": {"main_color": Color(0.38, 0.40, 0.80), "second_color": Color(0.86, 0.90, 1.0), "pattern": 6, "fuzz": 0.5}}},
	&"yagmur_botu": {"after": 3, "model": "yagmur_botu"},
	&"eldiven": {"model": "eldiven", "paint": {
		"dokuma_1": {"base": _KNIT, "main_color": Color(0.72, 0.60, 0.96), "stitch": 0.0044}}},
}

const _TABLES := {&"coat": COATS, &"eyes": EYES, &"hat": HATS, &"neck": NECKWEAR, &"clothes": CLOTHES, &"glasses": GLASSES,
	&"back": BACKS, &"tail": TAILS, &"paws": SOCKS}

var _picked: Dictionary[StringName, StringName] = {}


func _init() -> void:
	for slot in SLOTS:
		_picked[slot] = _default(slot)


## Parçayı takar, onunla birlikte takılamayanları çıkarır; çıkanları döner: {slot, id}.
func pick(slot: StringName, id: StringName) -> Array[Dictionary]:
	var gone: Array[Dictionary] = []
	if slot not in SLOTS or id not in options(slot):
		push_warning("Bilinmeyen görünüş: %s / %s" % [slot, id])
		return gone
	if _picked[slot] != id:
		_picked[slot] = id
		for other in SLOTS:
			if clash(slot, id, other, _picked[other]):
				gone.append({slot = other, id = _picked[other]})
				_picked[other] = NONE
		changed.emit()
	return gone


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
	# Kural kayıttan sonra konmuş olabilir: kıyafet kalır, onunla takılamayan çıkar.
	for slot in SLOTS:
		if clash(&"clothes", _picked[&"clothes"], slot, _picked[slot]):
			_picked[slot] = NONE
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


## Açılması için bitmesi gereken görev sayısı; 0 ise görev istemez.
static func after(slot: StringName, id: StringName) -> int:
	return entry(slot, id).get("after", 0)


## İki parça birlikte takılamaz mı? Kural hangisinin tablosunda yazılı olursa olsun iki yönlüdür.
static func clash(slot: StringName, id: StringName, other: StringName, other_id: StringName) -> bool:
	return slot != other and NONE not in [id, other_id] and (_refuses(slot, id, other, other_id) or _refuses(other, other_id, slot, id))


static func _refuses(slot: StringName, id: StringName, other: StringName, other_id: StringName) -> bool:
	var rules: Dictionary = entry(slot, id).get("not_with", {})
	return rules.has(other) and (rules[other].is_empty() or other_id in rules[other])


## Verilen (düğme, görev) sayısıyla parça açık mı?
static func is_open(slot: StringName, id: StringName, progress: Vector2i) -> bool:
	return price(slot, id) <= progress.x and after(slot, id) <= progress.y


## İlerleme before'dan now'a gelince açılan parçalar: {slot, id}. İkisi de (düğme, görev) sayısıdır (Closet.progress).
static func opened(before: Vector2i, now: Vector2i) -> Array[Dictionary]:
	var fresh: Array[Dictionary] = []
	for slot in SLOTS:
		for id in options(slot):
			if is_open(slot, id, now) and not is_open(slot, id, before):
				fresh.append({slot = slot, id = id})
	return fresh


## Yeni açılan parçaların ekranda gösterilecek haberi; açılan yoksa boş.
static func news(before: Vector2i, now: Vector2i) -> String:
	var names: PackedStringArray = []
	for one in opened(before, now):
		names.append(TranslationServer.translate(title_key(one.slot, one.id)))
	return TranslationServer.translate(&"CLOSET_NEW").format({what = ", ".join(names)}) if names else ""


## Seçeneğin tablodaki değerleri; "yok" için boş.
static func entry(slot: StringName, id: StringName) -> Dictionary:
	return _TABLES.get(slot, {}).get(id, {})


## Birinci şahısta görünen patinin renkleri: Fur.grow'a verilecek fur.gdshader ayarları. Her tüyde aynı ayarlar
## döner; pati yeniden boyanınca önceki tüyden iz kalmaz.
func paw_colors() -> Dictionary:
	var coat := entry(&"coat", picked(&"coat"))
	var base: Color = coat.base_color
	var colors := {"base_color": base, "stripe_color": base, "sock_color": base, "sock_end": 0.030, "stripes": 27.0, "stripe_share": coat.get("stripe_share", 0.85),
		"dye": coat.get("dye", 0), "dye_a": coat.get("dye_a", base), "dye_b": coat.get("dye_b", base), "dye_c": coat.get("dye_c", base)}
	if coat.has("tabby"):
		colors.stripe_color = base.lerp(coat.stripe_color, coat.tabby)
	if coat.get("white", 0.0) > 0.0 and coat.get("sock_height", 1.0) > 0.0:
		colors.sock_color = coat.white_color
	elif coat.has("dye"):
		# Boyalı pati parmak ucuna kadar boyanır.
		colors.sock_end = -1.0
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
