class_name NineLook
extends RefCounted
## Evde kiminle yaşandığı (Pamuk Nine ya da Mina) ve kıyafetleri.
##
## Takımlar yeni model değildir: aynı gövdenin kumaşları boyanır (dress.gdshader'ın boya kapları ve desenleri),
## fiyonk, şal, kapüşon gibi parçalar da ayrı düğüm olarak açılıp kapanır. Parçaları ve kapların sırasını
## tools/blender/make_nine.py ile make_girl.py belirler.

const WHO: Array[StringName] = [&"nine", &"mina"]
const NAMES: Dictionary[StringName, String] = {&"nine": "WHO_NINE", &"mina": "WHO_MINA"}

## Desenler; dress.gdshader'daki numaralarla aynı sıradadır.
enum {
	PLAIN, KNIT, HAIR, HEART, BERRY, STAR, CLOUD, PAW, DAISY, STRIPE, DOT,
	CARROT, BEE, TULIP, CUPCAKE, SPARKLE, HONEYCOMB, GINGHAM, DENIM, QUILT, BANDS, RAINBOW, SNOW,
}

const WHITE := Color(1.0, 0.985, 0.975)
const YOLK := Color(1.0, 0.82, 0.40)
const RED := Color(0.94, 0.34, 0.42)
const LEAF := Color(0.46, 0.72, 0.44)
const CARROT_ORANGE := Color(1.0, 0.610, 0.330)
const HONEY := Color(1.0, 0.800, 0.360)
const COCOA := Color(0.500, 0.345, 0.275)

## Yastığa sığmayan şapkalar. Yatınca çıkar, altından topuz görünür; takke, taçlar ve kulaklar yumuşar, başta kalır.
const OFF_IN_BED: PackedStringArray = ["hasir_sapka", "asci_sapka", "bere"]

## Takımlar. parts: görünen ek parçalar. cloths: malzeme adı -> dyes (boya kapları), print (desen), step ve size
## (motiflerin aralığı ve yarıçapı, metre), inks (motiflerin renkleri), nap (hav; 1 peluş). card: kartın rengi.
const OUTFITS: Dictionary[StringName, Array] = {
	&"nine": [
		{
			id = &"cilek", title = "KIYAFET_CILEK", card = Color(1.0, 0.80, 0.86),
			parts = ["topuz", "ust", "gogusluk", "askilar", "kedi", "boyun", "cilekler", "cep"],
			cloths = {
				"nine_elbise": {dyes = [Color(1.0, 0.765, 0.835), Color(0.965, 0.545, 0.650)], print = DOT, step = 0.044, size = 0.0052, inks = [WHITE]},
				"nine_ust": {dyes = [Color(1.0, 0.765, 0.835), WHITE], print = DOT, step = 0.044, size = 0.0052, inks = [WHITE]},
				"nine_onluk": {dyes = [Color(1.0, 0.965, 0.925), Color(1.0, 0.690, 0.765), WHITE, Color(0.945, 0.390, 0.480)], print = BERRY, step = 0.074, size = 0.0145, inks = [RED, LEAF, Color(1.0, 0.95, 0.75)]},
				"nine_sal": {dyes = [WHITE, WHITE, Color(0.945, 0.390, 0.480)]},
				"nine_kumas": {dyes = [WHITE, Color(0.955, 0.470, 0.560), WHITE, Color(0.945, 0.360, 0.450)]},
			},
		},
		{
			id = &"lavanta", title = "KIYAFET_LAVANTA", card = Color(0.86, 0.80, 0.99),
			parts = ["topuz", "ust", "hirka", "boyun", "fiyonk", "cep"],
			cloths = {
				"nine_elbise": {dyes = [Color(0.985, 0.950, 1.0), Color(0.760, 0.660, 0.950)], print = STAR, step = 0.070, size = 0.0095, inks = [Color(0.800, 0.710, 0.970), Color(1.0, 0.840, 0.500), Color(0.900, 0.840, 1.0)]},
				"nine_ust": {dyes = [Color(0.770, 0.690, 0.950), Color(0.900, 0.850, 1.0)], print = KNIT, step = 0.0120, nap = 0.5},
				"nine_onluk": {dyes = [Color(0.745, 0.870, 1.0), Color(0.965, 0.950, 1.0), WHITE, Color(0.700, 0.590, 0.930)], print = CLOUD, step = 0.096, size = 0.0205, inks = [WHITE, Color(1.0, 0.890, 0.540), Color(0.50, 0.50, 0.74)]},
				"nine_sal": {dyes = [WHITE, WHITE, Color(0.700, 0.590, 0.930)]},
				"nine_kumas": {dyes = [WHITE, Color(0.760, 0.680, 0.950), WHITE, Color(0.805, 0.610, 0.945)]},
			},
		},
		{
			id = &"papatya", title = "KIYAFET_PAPATYA", card = Color(0.76, 0.94, 0.86),
			parts = ["topuz", "ust", "gogusluk", "askilar", "tac", "cep"],
			cloths = {
				"nine_elbise": {dyes = [Color(0.640, 0.885, 0.780), Color(0.400, 0.740, 0.630)], print = STRIPE, step = 0.026, size = 0.0040, inks = [Color(0.800, 0.965, 0.895)]},
				"nine_ust": {dyes = [Color(0.640, 0.885, 0.780), WHITE], print = STRIPE, step = 0.026, size = 0.0040, inks = [Color(0.800, 0.965, 0.895)]},
				"nine_onluk": {dyes = [Color(1.0, 0.905, 0.640), WHITE, WHITE, Color(0.420, 0.750, 0.640)], print = DAISY, step = 0.074, size = 0.0165, inks = [WHITE, Color(1.0, 0.690, 0.270), Color(1.0, 0.660, 0.720)]},
				"nine_sal": {dyes = [WHITE, WHITE, Color(0.420, 0.750, 0.640)]},
				"nine_kumas": {dyes = [WHITE, Color(1.0, 0.790, 0.420), WHITE, Color(0.420, 0.750, 0.640)]},
			},
		},
		{
			id = &"kedi_nine", title = "KIYAFET_KEDI_NINE", card = Color(1.0, 0.92, 0.82),
			parts = ["topuz", "gogusluk", "sal", "kulaklar", "cep"],
			cloths = {
				"nine_elbise": {dyes = [Color(1.0, 0.935, 0.840), Color(0.975, 0.660, 0.700)], print = HEART, step = 0.056, size = 0.0085, inks = [Color(1.0, 0.640, 0.710), Color(1.0, 0.780, 0.800)]},
				"nine_ust": {dyes = [Color(1.0, 0.935, 0.840), WHITE], print = HEART, step = 0.056, size = 0.0085, inks = [Color(1.0, 0.640, 0.710), Color(1.0, 0.780, 0.800)]},
				"nine_onluk": {dyes = [Color(1.0, 0.850, 0.850), WHITE, WHITE, Color(0.960, 0.520, 0.600)], print = STRIPE, step = 0.030, size = 0.0065, inks = [WHITE]},
				"nine_sal": {dyes = [Color(1.0, 0.640, 0.740), WHITE, Color(0.960, 0.480, 0.580)], print = PAW, step = 0.060, size = 0.0150, inks = [WHITE, Color(1.0, 0.880, 0.900)], nap = 0.7},
				"nine_kumas": {dyes = [WHITE, Color(0.970, 0.570, 0.650), WHITE, Color(0.975, 0.560, 0.660)]},
			},
		},
		{
			id = &"tavsan_nine", title = "KIYAFET_TAVSAN_NINE", card = Color(1.0, 0.880, 0.800),
			parts = ["topuz", "ust", "gogusluk", "askilar", "boyun", "tavsan_kulak", "tavsan_yuz", "cep"],
			cloths = {
				"nine_elbise": {dyes = [Color(1.0, 0.960, 0.890), Color(1.0, 0.720, 0.520)], print = CARROT, step = 0.082, size = 0.0190, inks = [CARROT_ORANGE, Color(0.560, 0.800, 0.500), Color(0.900, 0.440, 0.230)]},
				"nine_ust": {dyes = [Color(1.0, 0.960, 0.890), WHITE], print = CARROT, step = 0.082, size = 0.0190, inks = [CARROT_ORANGE, Color(0.560, 0.800, 0.500), Color(0.900, 0.440, 0.230)]},
				"nine_onluk": {dyes = [Color(1.0, 0.800, 0.780), WHITE, WHITE, Color(1.0, 0.620, 0.600)], print = DOT, step = 0.036, size = 0.0042, inks = [WHITE]},
				"nine_sal": {dyes = [WHITE, WHITE, Color(1.0, 0.620, 0.600)]},
				"nine_kumas": {dyes = [WHITE, Color(1.0, 0.700, 0.660), WHITE, Color(1.0, 0.650, 0.660)], nap = 1.0},
			},
		},
		{
			id = &"ari_nine", title = "KIYAFET_ARI_NINE", card = Color(1.0, 0.905, 0.600),
			parts = ["topuz", "ust", "gogusluk", "askilar", "anten", "ari_yuz", "bal", "bal_kupu"],
			cloths = {
				"nine_elbise": {dyes = [Color(1.0, 0.850, 0.460), Color(0.700, 0.490, 0.360)], print = HONEYCOMB, step = 0.032, size = 0.0145, inks = [Color(1.0, 0.950, 0.750), Color(1.0, 0.745, 0.300)]},
				"nine_ust": {dyes = [Color(1.0, 0.850, 0.460), WHITE], print = HONEYCOMB, step = 0.032, size = 0.0145, inks = [Color(1.0, 0.950, 0.750), Color(1.0, 0.745, 0.300)]},
				"nine_onluk": {dyes = [Color(1.0, 0.985, 0.945), Color(1.0, 0.875, 0.560), WHITE, Color(0.700, 0.490, 0.360)], print = BEE, step = 0.080, size = 0.0190, inks = [Color(1.0, 0.770, 0.270), COCOA, Color(0.760, 0.890, 1.0)]},
				"nine_sal": {dyes = [WHITE, WHITE, Color(1.0, 0.780, 0.340)]},
				"nine_kumas": {dyes = [WHITE, Color(1.0, 0.780, 0.340), WHITE, Color(1.0, 0.780, 0.340)], nap = 0.8},
			},
		},
		{
			id = &"bahce", title = "KIYAFET_BAHCE", card = Color(0.800, 0.940, 0.760),
			parts = ["ust", "gogusluk", "askilar", "hasir_sapka", "lale_cep", "cep"],
			cloths = {
				"nine_elbise": {dyes = [Color(0.960, 0.995, 0.935), Color(0.470, 0.735, 0.480)], print = GINGHAM, step = 0.036, size = 0.0090, inks = [Color(0.450, 0.760, 0.470)]},
				"nine_ust": {dyes = [Color(0.960, 0.995, 0.935), WHITE], print = GINGHAM, step = 0.036, size = 0.0090, inks = [Color(0.450, 0.760, 0.470)]},
				"nine_onluk": {dyes = [Color(1.0, 0.970, 0.880), Color(1.0, 0.740, 0.790), WHITE, Color(0.470, 0.735, 0.480)], print = TULIP, step = 0.082, size = 0.0180, inks = [Color(1.0, 0.590, 0.680), Color(1.0, 0.790, 0.380), Color(0.520, 0.770, 0.480)]},
				"nine_sal": {dyes = [Color(0.990, 0.875, 0.600), Color(0.930, 0.760, 0.460), Color(1.0, 0.600, 0.690)], print = KNIT, step = 0.0105},
				"nine_kumas": {dyes = [WHITE, Color(0.560, 0.780, 0.550), WHITE, Color(1.0, 0.620, 0.700)]},
			},
		},
		{
			id = &"pastaci", title = "KIYAFET_PASTACI", card = Color(1.0, 0.850, 0.910),
			parts = ["ust", "gogusluk", "askilar", "boyun", "asci_sapka", "krema", "cep"],
			cloths = {
				"nine_elbise": {dyes = [Color(1.0, 0.965, 0.970), Color(0.965, 0.560, 0.670)], print = STRIPE, step = 0.034, size = 0.0085, inks = [Color(1.0, 0.720, 0.795)]},
				"nine_ust": {dyes = [Color(1.0, 0.965, 0.970), WHITE], print = STRIPE, step = 0.034, size = 0.0085, inks = [Color(1.0, 0.720, 0.795)]},
				"nine_onluk": {dyes = [Color(0.900, 0.980, 0.955), Color(0.660, 0.900, 0.835), WHITE, Color(0.480, 0.800, 0.725)], print = CUPCAKE, step = 0.086, size = 0.0195, inks = [Color(1.0, 0.640, 0.740), Color(1.0, 0.880, 0.560), Color(0.930, 0.300, 0.390)]},
				"nine_sal": {dyes = [Color(1.0, 0.900, 0.930), Color(0.660, 0.900, 0.835), Color(0.965, 0.560, 0.670)], nap = 0.4},
				"nine_kumas": {dyes = [WHITE, Color(0.965, 0.600, 0.700), WHITE, Color(0.480, 0.800, 0.725)]},
			},
		},
		{
			id = &"kar_nine", title = "KIYAFET_KAR_NINE", card = Color(0.840, 0.925, 1.0),
			parts = ["gogusluk", "bere", "kar_sal", "cep"],
			cloths = {
				"nine_elbise": {dyes = [Color(0.720, 0.860, 1.0), Color(0.520, 0.710, 0.950)], print = DOT, step = 0.044, size = 0.0056, inks = [WHITE]},
				"nine_ust": {dyes = [Color(0.720, 0.860, 1.0), WHITE], print = DOT, step = 0.044, size = 0.0056, inks = [WHITE]},
				"nine_onluk": {dyes = [Color(0.975, 0.985, 1.0), Color(0.735, 0.870, 0.995), WHITE, Color(0.580, 0.750, 0.960)], print = QUILT, step = 0.074, inks = [Color(0.720, 0.850, 0.985)]},
				"nine_sal": {dyes = [Color(0.590, 0.775, 0.970), WHITE, Color(0.580, 0.750, 0.960)], print = SNOW, step = 0.0115, size = 0.0290, inks = [WHITE, WHITE], nap = 0.5},
				"nine_kumas": {dyes = [WHITE, Color(0.620, 0.790, 0.970), WHITE, Color(0.580, 0.750, 0.960)], nap = 1.0},
			},
		},
		{
			id = &"gece", title = "KIYAFET_GECE", card = Color(0.800, 0.840, 0.990),
			parts = ["ust", "takke", "sabahlik"],
			cloths = {
				"nine_elbise": {dyes = [Color(1.0, 0.975, 0.895), Color(1.0, 0.860, 0.540)], print = STAR, step = 0.074, size = 0.0120, inks = [Color(1.0, 0.800, 0.380), Color(0.600, 0.670, 0.950), Color(0.780, 0.830, 0.990)]},
				"nine_ust": {dyes = [Color(0.600, 0.670, 0.950), WHITE], print = QUILT, step = 0.070, inks = [Color(0.780, 0.830, 0.995)], nap = 0.4},
				"nine_onluk": {dyes = [Color(1.0, 0.975, 0.895), WHITE, WHITE, Color(0.500, 0.570, 0.890)], print = STAR, step = 0.074, size = 0.0120, inks = [Color(1.0, 0.800, 0.380), Color(0.600, 0.670, 0.950), Color(0.780, 0.830, 0.990)]},
				"nine_sal": {dyes = [Color(0.600, 0.670, 0.950), WHITE, Color(0.500, 0.570, 0.890)], print = STAR, step = 0.070, size = 0.0120, inks = [Color(1.0, 0.860, 0.480), Color(1.0, 0.925, 0.680), Color(0.800, 0.850, 1.0)]},
				"nine_kumas": {dyes = [WHITE, Color(0.600, 0.670, 0.950), WHITE, Color(0.500, 0.570, 0.890)], nap = 1.0},
			},
		},
	],
	&"mina": [
		{
			id = &"kedi", title = "KIYAFET_KEDI", card = Color(1.0, 0.79, 0.87),
			parts = ["asi_tel", "tokalar", "kapuson", "kedi", "salopet", "pati_cep", "kedi_yama", "cepler"],
			cloths = {
				"kiz_kapuson": {dyes = [Color(1.0, 0.700, 0.795), Color(1.0, 0.945, 0.940), WHITE, Color(0.800, 0.720, 0.970)], nap = 0.45},
				"kiz_salopet": {dyes = [Color(0.780, 0.705, 0.965), Color(0.700, 0.620, 0.920), Color(0.955, 0.920, 1.0), Color(1.0, 0.800, 0.870)], print = PAW, step = 0.088, size = 0.0125, inks = [Color(0.905, 0.860, 1.0), Color(1.0, 0.805, 0.880)]},
				"kiz_corap": {dyes = [WHITE, Color(1.0, 0.700, 0.795), Color(0.780, 0.705, 0.965)]},
				"kiz_terlik": {dyes = [WHITE, Color(1.0, 0.690, 0.780)]},
				"kiz_ic": {dyes = [WHITE, WHITE, WHITE, WHITE]},
			},
		},
		{
			id = &"uykucu", title = "KIYAFET_UYKUCU", card = Color(0.78, 0.81, 1.0),
			parts = ["asi_tel", "uyku_bandi", "yaka", "dugme", "pijama"],
			cloths = {
				"kiz_kapuson": {dyes = [Color(0.640, 0.680, 0.960), WHITE, Color(1.0, 0.930, 0.720), Color(0.900, 0.910, 1.0)], print = STAR, step = 0.072, size = 0.0130, inks = [Color(1.0, 0.905, 0.560), WHITE, Color(0.860, 0.880, 1.0)]},
				"kiz_salopet": {dyes = [Color(0.640, 0.680, 0.960), Color(0.560, 0.600, 0.900), Color(1.0, 0.930, 0.720), Color(0.900, 0.910, 1.0)], print = STAR, step = 0.072, size = 0.0130, inks = [Color(1.0, 0.905, 0.560), WHITE, Color(0.860, 0.880, 1.0)]},
				"kiz_corap": {dyes = [WHITE, Color(1.0, 0.905, 0.600), Color(0.640, 0.680, 0.960)]},
				"kiz_terlik": {dyes = [Color(0.930, 0.930, 1.0), Color(1.0, 0.760, 0.830)]},
				"kiz_ic": {dyes = [WHITE, Color(1.0, 0.905, 0.600), Color(0.560, 0.530, 0.870), Color(1.0, 0.930, 0.700)]},
			},
		},
		{
			id = &"cilek", title = "KIYAFET_CILEK", card = Color(1.0, 0.84, 0.82),
			parts = ["asi_tel", "cilekler", "yaka", "dugme", "salopet", "pati_cep", "kedi_yama", "cepler"],
			cloths = {
				"kiz_kapuson": {dyes = [Color(1.0, 0.950, 0.870), Color(1.0, 0.900, 0.800), Color(0.950, 0.440, 0.520), WHITE], print = KNIT, step = 0.0135, nap = 0.5},
				"kiz_salopet": {dyes = [Color(1.0, 0.770, 0.810), Color(0.950, 0.440, 0.520), WHITE, Color(0.950, 0.440, 0.520)], print = BERRY, step = 0.076, size = 0.0150, inks = [RED, LEAF, Color(1.0, 0.95, 0.75)]},
				"kiz_corap": {dyes = [WHITE, Color(0.950, 0.440, 0.520), Color(1.0, 0.770, 0.810)]},
				"kiz_terlik": {dyes = [WHITE, Color(0.955, 0.500, 0.580)]},
				"kiz_ic": {dyes = [WHITE, Color(0.950, 0.440, 0.520), WHITE, WHITE]},
			},
		},
		{
			id = &"ayicik", title = "KIYAFET_AYICIK", card = Color(0.93, 0.83, 0.72),
			parts = ["asi_tel", "kapuson", "ayi", "cepler"],
			cloths = {
				"kiz_kapuson": {dyes = [Color(0.790, 0.590, 0.440), Color(1.0, 0.920, 0.800), Color(1.0, 0.920, 0.800), Color(0.680, 0.480, 0.350)], nap = 1.0},
				"kiz_salopet": {dyes = [Color(0.640, 0.890, 0.800), Color(0.540, 0.810, 0.710), WHITE, WHITE], band = 0.0095, nap = 0.35},
				"kiz_corap": {dyes = [WHITE, Color(0.640, 0.890, 0.800), Color(0.790, 0.590, 0.440)]},
				"kiz_terlik": {dyes = [Color(1.0, 0.930, 0.820), Color(0.860, 0.660, 0.500)]},
				"kiz_ic": {dyes = [WHITE, WHITE, WHITE, WHITE]},
			},
		},
		{
			id = &"tavsan", title = "KIYAFET_TAVSAN", card = Color(1.0, 0.900, 0.790),
			parts = ["asi_tel", "tavsan_kulak", "yaka", "dugme", "salopet", "havuc_cep", "cepler"],
			cloths = {
				"kiz_kapuson": {dyes = [Color(1.0, 0.760, 0.810), WHITE, Color(1.0, 0.930, 0.900), WHITE], print = KNIT, step = 0.0135, nap = 0.5},
				"kiz_salopet": {dyes = [Color(1.0, 0.965, 0.915), Color(1.0, 0.720, 0.780), Color(1.0, 0.840, 0.870), Color(1.0, 0.755, 0.805)], print = CARROT, step = 0.086, size = 0.0190, inks = [CARROT_ORANGE, Color(0.560, 0.800, 0.500), Color(0.900, 0.440, 0.230)]},
				"kiz_corap": {dyes = [WHITE, Color(1.0, 0.720, 0.500), Color(0.640, 0.850, 0.580)]},
				"kiz_terlik": {dyes = [WHITE, Color(1.0, 0.690, 0.760)]},
				"kiz_ic": {dyes = [WHITE, Color(1.0, 0.720, 0.780), WHITE, Color(1.0, 0.690, 0.760)], nap = 1.0},
			},
		},
		{
			id = &"kurbaga", title = "KIYAFET_KURBAGA", card = Color(0.800, 0.945, 0.740),
			parts = ["kurbaga_baslik", "yaka", "dugme", "salopet", "nilufer_cep", "cepler"],
			cloths = {
				"kiz_kapuson": {dyes = [Color(0.690, 0.890, 0.600), WHITE, Color(0.930, 0.990, 0.850), Color(1.0, 0.960, 0.800)], print = KNIT, step = 0.0135, nap = 0.5},
				"kiz_salopet": {dyes = [Color(0.640, 0.785, 0.955), Color(0.545, 0.705, 0.905), Color(0.860, 0.930, 1.0), Color(1.0, 0.915, 0.700)], print = DENIM, step = 0.0042, inks = [Color(0.800, 0.890, 1.0)]},
				"kiz_corap": {dyes = [WHITE, Color(0.620, 0.850, 0.540), Color(1.0, 0.740, 0.790)]},
				"kiz_terlik": {dyes = [WHITE, Color(0.620, 0.850, 0.540)]},
				"kiz_ic": {dyes = [WHITE, Color(1.0, 0.740, 0.790), Color(0.600, 0.850, 0.510), Color(0.920, 0.985, 0.820)], nap = 1.0},
			},
		},
		{
			id = &"ari", title = "KIYAFET_ARI", card = Color(1.0, 0.905, 0.620),
			parts = ["asi_tel", "anten", "yaka", "kanat", "cepler"],
			cloths = {
				"kiz_kapuson": {dyes = [HONEY, WHITE, Color(1.0, 0.955, 0.830), COCOA], print = BANDS, step = 0.01257, size = 0.0380, inks = [COCOA], nap = 0.5},
				"kiz_salopet": {dyes = [Color(1.0, 0.955, 0.850), HONEY, Color(1.0, 0.850, 0.470), COCOA], print = BEE, step = 0.088, size = 0.0200, inks = [Color(1.0, 0.770, 0.270), COCOA, Color(0.760, 0.890, 1.0)]},
				"kiz_corap": {dyes = [WHITE, HONEY, COCOA]},
				"kiz_terlik": {dyes = [Color(1.0, 0.970, 0.900), HONEY]},
				"kiz_ic": {dyes = [WHITE, HONEY, HONEY, COCOA]},
			},
		},
		{
			id = &"gokkusagi", title = "KIYAFET_GOKKUSAGI", card = Color(0.840, 0.940, 1.0),
			parts = ["asi_tel", "gokkusagi_tac", "yaka", "dugme", "salopet", "bulut_cep", "cepler"],
			cloths = {
				"kiz_kapuson": {dyes = [WHITE, WHITE, WHITE, Color(1.0, 0.700, 0.790)], print = RAINBOW, step = 0.01257, size = 0.0285, nap = 0.5},
				"kiz_salopet": {dyes = [Color(0.730, 0.850, 0.990), Color(0.640, 0.780, 0.960), Color(1.0, 0.800, 0.860), WHITE], print = DENIM, step = 0.0042, inks = [WHITE]},
				"kiz_corap": {dyes = [WHITE, Color(1.0, 0.760, 0.620), Color(0.680, 0.850, 1.0)]},
				"kiz_terlik": {dyes = [WHITE, Color(1.0, 0.720, 0.800)]},
				"kiz_ic": {dyes = [WHITE, Color(1.0, 0.720, 0.800), WHITE, Color(1.0, 0.720, 0.800)]},
			},
		},
		{
			id = &"tekboynuz", title = "KIYAFET_TEKBOYNUZ", card = Color(0.940, 0.860, 1.0),
			parts = ["boynuz", "kapuson", "tekboynuz_yuz", "cepler"],
			cloths = {
				"kiz_kapuson": {dyes = [WHITE, Color(0.900, 0.830, 1.0), Color(1.0, 0.800, 0.880), Color(0.780, 0.900, 1.0)], nap = 1.0},
				"kiz_salopet": {dyes = [Color(0.800, 0.735, 0.980), Color(0.715, 0.640, 0.940), Color(1.0, 0.840, 0.910), WHITE], print = SPARKLE, step = 0.078, size = 0.0130, inks = [Color(1.0, 0.900, 0.580), Color(1.0, 0.760, 0.850), WHITE]},
				"kiz_corap": {dyes = [WHITE, Color(1.0, 0.760, 0.850), Color(0.800, 0.735, 0.980)]},
				"kiz_terlik": {dyes = [WHITE, Color(0.800, 0.735, 0.980)]},
				"kiz_ic": {dyes = [Color(1.0, 0.870, 0.600), WHITE, WHITE, WHITE]},
			},
		},
		{
			id = &"kar", title = "KIYAFET_KAR", card = Color(0.820, 0.925, 1.0),
			parts = ["asi_tel", "kulaklik", "atki", "cepler"],
			cloths = {
				"kiz_kapuson": {dyes = [Color(0.650, 0.830, 0.985), WHITE, WHITE, Color(0.500, 0.710, 0.940)], print = SNOW, step = 0.01146, size = 0.02987, inks = [WHITE, WHITE], nap = 0.5},
				"kiz_salopet": {dyes = [Color(0.950, 0.970, 1.0), Color(0.620, 0.800, 0.975), Color(0.780, 0.895, 1.0), Color(0.620, 0.800, 0.975)], print = QUILT, step = 0.085, inks = [Color(0.700, 0.845, 0.985)]},
				"kiz_corap": {dyes = [WHITE, Color(0.650, 0.830, 0.985), Color(0.790, 0.740, 0.985)]},
				"kiz_terlik": {dyes = [WHITE, Color(0.650, 0.830, 0.985)], nap = 1.0},
				"kiz_ic": {dyes = [WHITE, Color(0.650, 0.830, 0.985), WHITE, Color(0.560, 0.770, 0.970)], print = KNIT, step = 0.0125},
			},
		},
	],
}

## Şu an konuşan kişi; speak_as değiştirir.
static var speaker: StringName = &"nine"


## Bilinmeyen bir ad (eski ya da bozuk kayıt) Nine sayılır.
static func known(who: Variant) -> StringName:
	return StringName(str(who)) if StringName(str(who)) in WHO else WHO[0]


static func outfit(who: StringName, number: int) -> Dictionary:
	return OUTFITS[who][clampi(number, 0, OUTFITS[who].size() - 1)]


## Kıyafetle açılıp kapanan bütün parçalar.
static func parts(who: StringName) -> PackedStringArray:
	var names: PackedStringArray = []
	for one: Dictionary in OUTFITS[who]:
		for name: String in one.parts:
			if name not in names:
				names.append(name)
	return names


## Takımın parçalarını gösterir, gerisini gizler.
static func put_on(body: NineBody, number: int, lying := false) -> void:
	var worn: Array = outfit(body.who, number).parts
	var bare := lying and worn.any(func(name: String) -> bool: return name in OFF_IN_BED)
	for name in parts(body.who):
		body.part(name).visible = (name in worn and not (bare and name in OFF_IN_BED)) or (bare and name == "topuz")


## Bedene kendi kişisinin outfit numaralı takımını giydirir.
static func dress(body: NineBody, number: int, lying := false) -> void:
	put_on(body, number, lying)
	var worn := outfit(body.who, number)
	for name: String in worn.cloths:
		var cloth: Dictionary = worn.cloths[name]
		var paint := body.cloth(name)
		for i in (cloth.dyes as Array).size():
			paint.set_shader_parameter("dye_%d" % (i + 1), cloth.dyes[i])
		var inks: Array = cloth.get("inks", [])
		for i in inks.size():
			paint.set_shader_parameter("motif_%d" % (i + 1), inks[i])
		paint.set_shader_parameter(&"pattern", cloth.get("print", PLAIN))
		paint.set_shader_parameter(&"spacing", cloth.get("step", 0.05))
		paint.set_shader_parameter(&"size", cloth.get("size", 0.01))
		paint.set_shader_parameter(&"nap", cloth.get("nap", 0.2))
		paint.set_shader_parameter(&"band", cloth.get("band", 0.0))


## Pamuk Nine'nin sesinin (nine_gul) bu kişideki karşılığı (mina_gul); kaydı yoksa Nine'ninki çalar.
static func voice(who: StringName, sound: StringName) -> StringName:
	var own := StringName(String(sound).replace("nine_", who + "_"))
	return own if Sfx.has(own) else sound


## Mina'nın kendi kaydı yoksa Nine'nin sesi biraz ince çalınır, babaanne gibi çıkmasın.
static func pitch(who: StringName, sound: StringName) -> float:
	return 1.35 if who == &"mina" and sound.begins_with("nine_") and voice(who, sound) == sound else 1.0


## Bütün yazıları bu kişiye göre söyletir: Mina'nın çevirisi (mina.csv) asıl çevirilerin önüne geçer.
## Motor bir anahtarı ilk eklenen çeviriden okur; bu yüzden asıl olanlar çıkarılıp sona eklenir.
static func speak_as(who: StringName) -> void:
	if who == speaker:
		return
	speaker = who
	var own: Array[Translation] = []
	var shared: Array[Translation] = []
	for path: String in ProjectSettings.get_setting("internationalization/locale/translations"):
		shared.append(load(path))
	for locale: String in ["tr", "en"]:
		own.append(load("res://game/nine/mina.%s.translation" % locale))
	for one in own:
		TranslationServer.remove_translation(one)
	if who == &"mina":
		for one in shared:
			TranslationServer.remove_translation(one)
		for one in own + shared:
			TranslationServer.add_translation(one)
	var tree := Engine.get_main_loop() as SceneTree
	if tree:
		tree.root.propagate_notification(Node.NOTIFICATION_TRANSLATION_CHANGED)
