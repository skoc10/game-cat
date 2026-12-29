shader_type spatial;
render_mode cull_back, specular_disabled, diffuse_lambert_wrap;

// Kedinin gövdesindeki kürk. Aynı yüzey, her biri biraz daha dışarıda duran ince katmanlar halinde çizilir;
// her katman kendi shell değerini taşıyan ayrı bir malzemedir. Desenler modelin dinlenme konumundan hesaplanır,
// bu yüzden kedi hangi duruşta olursa olsun tüylerin ve çizgilerin yeri değişmez.
//
// Modelin köşelerindeki bilgiler (tools/blender/make_cat_body.py):
//   CUSTOM0  dinlenme konumu (Godot eksenleri), kıl boyu
//   CUSTOM1  tekir çizgilerinin evresi, beyaz bölge, sırt şeridi, koyu uçlar
//   CUSTOM2  turuncu leke, siyah leke, baş payı, kuyruk payı
//   UV       ön bacak payı, kulak payı
//   UV2      fuların ve atkının göğüste örttüğü yer
//   COLOR    kulak içi, göz çevresi, girintilerin gölgesi
//   TANGENT  kılların yattığı yön
// Bölge değerleri metre cinsinden kenara uzaklıktır; artı değer bölgenin içidir.

#include "res://game/world/room_light.gdshaderinc"
#include "res://game/player/lay.gdshaderinc"
#include "res://game/player/coat_dye.gdshaderinc"

/** 0 deri, 1 kılların ucu */
uniform float shell = 0.0;
/** Metre başına kıl sayısı */
uniform float density = 820.0;
uniform float fur_scale = 1.0;

group_uniforms Renkler;
uniform vec3 base_color : source_color = vec3(0.64, 0.63, 0.62);
uniform vec3 stripe_color : source_color = vec3(0.27, 0.26, 0.26);
uniform vec3 white_color : source_color = vec3(0.97, 0.95, 0.92);
uniform vec3 point_color : source_color = vec3(0.24, 0.16, 0.13);
uniform vec3 patch_color : source_color = vec3(0.88, 0.50, 0.20);
uniform vec3 patch_dark_color : source_color = vec3(0.13, 0.11, 0.11);
uniform vec3 skin_color : source_color = vec3(0.93, 0.62, 0.60);
/** Una bulanma payı: 0 temiz, 1 bembeyaz */
uniform float flour : hint_range(0, 1) = 0.0;

group_uniforms Desen;
/** Tekir çizgilerinin koyuluğu */
uniform float tabby : hint_range(0, 1) = 0.0;
/** Tekir çizgilerini kalınlaştırır */
uniform float tabby_wide : hint_range(0, 1) = 0.0;
/** Çizgiler beyaz çoraba bu kadar kala biter (metre); 0 ise çorabın kılları arasına karışır */
uniform float tabby_rest = 0.0;
/** Yanaklardaki pembelik */
uniform float blush : hint_range(0, 1) = 0.0;
/** Beyaz ya da açık renk karın, göğüs ve ağız çevresi */
uniform float white : hint_range(0, 1) = 0.0;
/** Beyaz bölgeyi genişletir (metre) */
uniform float white_grow = 0.0;
/** Alna çıkan akıtmanın genişliği */
uniform float blaze_width : hint_range(0, 1.5) = 1.0;
/** Beyaz çorabın yerden yüksekliği (metre); 0 altı çorapsız */
uniform float sock_height = 0.045;
/** Yüzde, kulakta, patide ve kuyrukta koyu uçlar */
uniform float points : hint_range(0, 1) = 0.0;
/** Üç renkli kedinin lekeleri */
uniform float patches : hint_range(0, 1) = 0.0;
/** Benekler */
uniform float spots : hint_range(0, 1) = 0.0;
/** Kıl uçlarının açılması ya da koyulması */
uniform float tip_light = 1.06;
uniform float root_light = 0.58;
/** Koyu tüyün kenarlarındaki parıltı */
uniform vec3 sheen : source_color = vec3(0.0);

// Kostümün altında kalan tüy kısalır ya da gizlenir. Yerler dinlenme konumunda verilir; sayılar kostüm modelinin
// içinde yazılıdır (CatBody.wear).
group_uniforms Kostum;
uniform vec3 hat_at = vec3(0.0);
uniform vec3 hat_way = vec3(0.0, 1.0, 0.0);
/** 0 şapkasız */
uniform float hat_radius = 0.0;
/** 1 kulak şapkanın dışında, 0 içinde kalır */
uniform float hat_ears = 1.0;
/** Ensede biten başlığın alt düzlemi: yukarı bakan yön, uzaklık */
uniform vec4 hat_floor = vec4(0.0, 0.0, 0.0, 1.0);
uniform vec3 neck_at = vec3(0.0);
uniform vec3 neck_way = vec3(0.0, 1.0, 0.0);
/** Boyunluğun yarı eni; 0 boyunluksuz */
uniform float neck_half = 0.0;
uniform float neck_fur = 1.0;
/** Göğse inen parça: fular, atkı */
uniform vec2 neck_bib = vec2(0.0);
uniform bool clothed = false;
/** Kıyafetin kenar düzlemleri: içeri bakan yön, uzaklık */
uniform vec4 cloth_a = vec4(0.0, 0.0, 0.0, 1.0);
uniform vec4 cloth_b = vec4(0.0, 0.0, 0.0, 1.0);
uniform vec4 cloth_c = vec4(0.0, 0.0, 0.0, 1.0);
/** Kol evinin yarıçapı, V yakanın dibinin yüksekliği */
uniform float cloth_hole = 0.0;
uniform float cloth_vee = 0.0;
/** Kıyafetin altında kalan tüyün boyu; 0 ise altı hiç çizilmez */
uniform float cloth_fur = 0.0;
/** Tam tulumda kuyruk da örtülü mü? */
uniform bool cloth_tail = false;
/** Bant, askı, çorap ve kuyruk halkasının altındaki dilimler: (orta, yarı en), (yön, yarıçap), kalan kıl boyu */
uniform int press_count = 0;
uniform vec4 press_at[8];
uniform vec4 press_way[8];
uniform float press_fur[8];

varying vec3 rest;
varying float covered;
varying vec4 marks;
varying vec4 region;
varying float grown;
varying float ear;

// Başın ortasından ölçülen konum: x yana, y yukarı, z geriye. make_cat_body.py içindeki HEAD ile aynı.
const vec3 HEAD = vec3(0.0, 0.256, -0.190);

/** Alındaki M ve yanak çizgileri. */
float face_lines(vec3 h) {
	float x = abs(h.x);
	float ahead = -h.z;
	float over = atan(h.y + 0.004, ahead);
	float grow = smoothstep(0.36, 0.80, over) * smoothstep(2.90, 2.40, over);
	float inner = 0.0034 * grow - abs(x - mix(0.0060, 0.0085, smoothstep(0.4, 1.0, over)));
	float outer = 0.0038 * grow - abs(x - mix(0.0150, 0.0235, smoothstep(0.35, 0.95, over)));
	float side = step(0.030, x);
	float upper = 0.0030 * smoothstep(0.034, 0.010, ahead) * side - abs(h.y + 0.004 - (ahead - 0.030) * 0.22);
	float lower = 0.0030 * smoothstep(0.040, 0.014, ahead) * side - abs(h.y + 0.021 - (ahead - 0.030) * 0.24);
	return max(max(inner, outer), max(upper, lower)) - 0.0004;
}

/** Burnun üstünden alna çıkan akıtma. */
float blaze(vec3 h) {
	float width = mix(0.0125, 0.0015, smoothstep(-0.014, 0.030, h.y)) * blaze_width;
	return min(width - abs(h.x), min(0.030 - h.y, -h.z - 0.030));
}

/** Bir düzlem üzerinde aralıklı benekler: (koyuluk, halkanın içi). solid 1 ise halka değil dolu benek. */
vec2 spotted(vec2 at, float solid) {
	vec2 corner = floor(at - 0.5);
	vec2 best = vec2(0.0);
	for (int i = 0; i < 4; i++) {
		vec2 cell = corner + vec2(float(i & 1), float(i >> 1));
		vec3 random = hash3(vec3(cell, 7.0));
		vec2 away = at - (cell + 0.5 + (random.xy - 0.5) * 0.36);
		// Her benek biraz uzun ve biraz çarpık.
		float turn = random.z * TAU;
		away = vec2(away.x * cos(turn) - away.y * sin(turn), (away.x * sin(turn) + away.y * cos(turn)) * 1.22);
		float r = length(away) + (value_noise(vec3(away * 5.0, random.x * 9.0)) - 0.5) * 0.16;
		float size = mix(0.33, 0.42, random.y) * mix(1.0, 0.72, solid);
		// Halka tam kapanmaz.
		float gap = smoothstep(-0.55, -0.15, sin(atan(away.y, away.x) * 2.0 + random.x * 6.0) + 0.35);
		float inside = smoothstep(size * 0.50, size * 0.62, r);
		best = max(best, vec2(smoothstep(size, size - 0.05, r) * mix(inside * gap, 1.0, solid),
				smoothstep(size * 0.70, size * 0.56, r) * (1.0 - solid)));
	}
	return best;
}

/** Beneklerin yeri: gövde silindir gibi, bacaklar ve baş kendi eksenleri çevresinde açılır. */
vec2 leopard(vec3 p) {
	float head = step(0.5, region.z);
	float leg = step(p.y, 0.100) * (1.0 - head);
	vec2 trunk = vec2(atan(p.x, p.y - 0.150) * 0.062, p.z) / 0.0300;
	vec2 limb = vec2(atan(abs(p.x) - 0.042, p.z - (p.z < 0.0 ? -0.086 : 0.112)) * 0.021, p.y) / 0.0165;
	vec2 skull = vec2(p.x, atan(p.y - 0.250, -(p.z + 0.190)) * 0.052) / 0.0150;
	vec2 at = mix(mix(trunk, limb, leg), skull, head);
	return spotted(at + 30.0, max(leg, head));
}

/** Tüyün rengi (rgb) ve kendi ışığı (a). */
vec4 coat(float ragged) {
	vec3 h = rest - HEAD;
	float head = region.z;
	float drift = value_noise(rest * 24.0 + 80.0) - 0.5;
	vec4 paint = dyed_coat(to_light(base_color), rest, head, clamp(ear, 0.0, 1.0), region.w, ragged);
	vec3 color = paint.rgb;
	if (tabby > 0.0) {
		// Boyun çizgileri çeneye taşmaz; başın kendi çizgileri vardır.
		float bands = sin((marks.x + drift * 0.55) * TAU) - smoothstep(0.03, 0.40, head) * 2.0;
		float stripe = smoothstep(0.24, 0.60, bands + ragged * 0.5 + tabby_wide * 0.55);
		stripe = max(stripe, smoothstep(-0.0010, 0.0010, marks.z + ragged * 0.004));
		stripe = max(stripe, smoothstep(-0.0006, 0.0008, face_lines(h) + ragged * 0.003) * head);
		if (tabby_rest > 0.0) {
			stripe *= max(head, smoothstep(0.004, 0.004 + tabby_rest, rest.y - sock_height));
		}
		// Kuyruğun ucu koyudur.
		stripe = max(stripe, region.w * smoothstep(0.395, 0.415, rest.z + ragged * 0.01));
		color = mix(color, to_light(stripe_color), stripe * tabby);
	}
	if (spots > 0.0) {
		// Karna ve boğaza doğru renk açılır.
		color = mix(color, to_light(white_color), 0.45 * smoothstep(-0.030, 0.0, marks.y));
		vec2 mark = leopard(rest + drift * 0.003) * (1.0 - region.w) * (1.0 - clamp(ear, 0.0, 1.0));
		color = mix(color, color * vec3(0.82, 0.66, 0.46), mark.y * spots);
		color = mix(color, to_light(stripe_color), mark.x * spots);
		color = mix(color, to_light(stripe_color), smoothstep(-0.0006, 0.0008, face_lines(h) + ragged * 0.003) * head * spots);
		color = mix(color, to_light(stripe_color), region.w * smoothstep(0.1, 0.5, sin(marks.x * TAU) + ragged) * spots);
	}
	if (points > 0.0) {
		float deep = smoothstep(0.10, 0.95, marks.w + ragged * 0.10);
		color = mix(color, mix(color, to_light(point_color), 0.55) * vec3(1.04, 0.98, 0.92), smoothstep(0.0, 0.45, deep) * points);
		color = mix(color, to_light(point_color), smoothstep(0.35, 1.0, deep) * points);
	}
	float light = smoothstep(-0.0025, 0.0025, marks.y + white_grow + ragged * 0.012);
	light = max(light, smoothstep(0.003, -0.003, rest.y - sock_height + ragged * 0.014) * (1.0 - head));
	light = max(light, smoothstep(-0.0008, 0.0008, blaze(h) + ragged * 0.004) * head);
	color = mix(color, to_light(white_color), light * white);
	paint.a *= 1.0 - light * white;
	if (blush > 0.0) {
		vec2 cheek = vec2(abs(h.x) - 0.0445, h.y + 0.0300) / vec2(0.0150, 0.0105);
		color = mix(color, to_light(vec3(1.0, 0.42, 0.50)), smoothstep(1.15, 0.25, length(cheek)) * step(h.z, 0.0) * head * blush);
	}
	if (patches > 0.0) {
		float wide = (value_noise(rest * 60.0 + 20.0) - 0.5) * 0.016 + ragged * 0.006;
		color = mix(color, to_light(patch_color), smoothstep(-0.0010, 0.0010, region.x + wide) * patches);
		color = mix(color, to_light(patch_dark_color), smoothstep(-0.0010, 0.0010, region.y + wide) * patches);
	}
	return vec4(color, paint.a);
}

/** Kıyafetin kenarına uzaklık; altında kalan yerde artı. tail kuyruğun payı: kuyruk tulumdan dışarı çıkar. */
float cloth_cover(vec3 p, float tail) {
	float inside = min(min(dot(cloth_a.xyz, p) + cloth_a.w, dot(cloth_b.xyz, p) + cloth_b.w), dot(cloth_c.xyz, p) + cloth_c.w);
	if (cloth_hole > 0.0) {
		inside = min(inside, length(vec3(abs(p.x) - 0.056, p.z + 0.086, max(p.y - 0.108, 0.0))) - cloth_hole);
	}
	// V yaka yalnızca boynun önündedir.
	if (cloth_vee > 0.0 && dot(p - vec3(0.0, 0.196, -0.127), vec3(0.0, -0.7625, -0.647)) > 0.0) {
		inside = min(inside, abs(p.x) * 0.86 - min(p.y - cloth_vee, 0.045) * 0.51);
	}
	return cloth_tail ? inside : min(inside, (0.5 - tail) * 0.05);
}

/** Kostümlerin altındaki kılın boyuna oranı. bib göğse inen parçanın, cover kıyafetin kenarına uzaklık. */
float pressed(float bib, float cover) {
	float left = 1.0;
	if (hat_radius > 0.0) {
		vec3 away = rest - hat_at;
		float tall = dot(away, hat_way);
		float inside = min(hat_radius - length(away - hat_way * tall), tall) - ear * hat_ears * 0.3;
		inside = min(inside, dot(hat_floor.xyz, rest) + hat_floor.w);
		left *= smoothstep(0.0015, -0.0110, inside);
	}
	if (neck_half > 0.0) {
		vec3 away = rest - neck_at;
		float beside = abs(dot(away, neck_way)) - neck_half;
		left *= mix(1.0, neck_fur, smoothstep(0.0080, 0.0, beside) * step(length(away), 0.080));
		if (neck_bib.x + neck_bib.y > 0.0) {
			left *= 1.0 - 0.92 * smoothstep(-0.0060, 0.0, bib);
		}
	}
	for (int i = 0; i < press_count; i++) {
		vec3 away = rest - press_at[i].xyz;
		float beside = abs(dot(away, press_way[i].xyz)) - press_at[i].w;
		left *= mix(1.0, press_fur[i], smoothstep(0.0050, 0.0, beside) * step(length(away), press_way[i].w));
	}
	if (clothed) {
		left *= mix(1.0, cloth_fur, smoothstep(-0.0010, 0.0030, cover)) * (1.0 - 0.5 * smoothstep(-0.0150, -0.0010, cover));
	}
	return left;
}

void vertex() {
	rest = CUSTOM0.xyz;
	ear = UV.y;
	covered = clothed ? cloth_cover(rest, CUSTOM2.w) : -1.0;
	// Uzun ya da kabarmış tüy, kostümün bastırdığı yerde uzamaz; yoksa tasmanın ve kayışın üstüne taşardı.
	float free = pressed(dot(UV2, neck_bib), covered);
	grown = CUSTOM0.w * free * min(fur_scale, mix(1.0, fur_scale, free));
	marks = CUSTOM1;
	region = CUSTOM2;
	vec3 lean = normalize(NORMAL + LAY * (0.35 + 1.1 * shell));
	VERTEX += lean * grown * shell;
}

void fragment() {
	if (covered > 0.0090 && cloth_fur < 0.01) {
		discard;
	}
	float ragged = value_noise(rest * 150.0 + 50.0) - 0.5;
	// Kısa tüylü yerlerde (burun çevresi, patiler) kıllar da incedir.
	float fine = step(grown + ragged * 0.0016, 0.0040);
	vec3 grid = rest * density * mix(1.0, 1.7, fine) + 200.0;
	vec3 random = hash3(floor(grid));
	if (shell > 0.0) {
		float tall = (0.45 + 0.55 * random.x) * (0.82 + 0.36 * (ragged + 0.5));
		float away = length(fract(grid) - 0.5 - (random.zyx - 0.5) * 0.4);
		// Kıl uca doğru incelir.
		if (grown < 0.0004 || shell > tall || away > mix(0.82, 0.18, shell / tall)) {
			discard;
		}
	}

	vec4 paint = coat(ragged);
	vec3 color = paint.rgb;
	color = mix(color, to_light(skin_color), COLOR.r);
	color *= mix(0.90 + 0.20 * random.y, 0.96 + 0.08 * random.y, fine);
	if (flour > 0.0) {
		float dusty = flour * smoothstep(0.15, 0.55, value_noise(rest * 90.0) * 0.5 + flour * 0.45);
		color = mix(color, vec3(0.96, 0.94, 0.90), dusty * 0.90);
	}
	color = mix(color, vec3(0.045, 0.028, 0.024), COLOR.g);
	color *= 1.0 - mix(0.55, 0.30, region.z) * smoothstep(0.05, 0.9, COLOR.b);

	float grazing = pow(1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0), 2.5);
	// Yerden yansıyan ışık yetersiz kalınca çene altı simsiyah olur; aşağı bakan tüyler ışığı yandan almış sayılır.
	float down = clamp(-(INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).y, 0.0, 1.0);
	NORMAL = normalize(NORMAL + VIEW * down * 0.9);
	vec3 through = color * 0.22;
	color = color * mix(root_light, tip_light, shell) + to_light(sheen) * grazing * shell;
	ALBEDO = to_paint(color);
	ROUGHNESS = 1.0;
	AO = mix(0.60, 1.0, shell);
	// Işığı arkadan alan tüylerin kenarı parlar.
	BACKLIGHT = through;
	TAKE_ROOM_LIGHT_IN_FUR(VERTEX, NORMAL, color, through)
	EMISSION += to_paint(vec3(1.0, 0.92, 0.80) * paint.a * (1.0 - flour) * (1.0 - COLOR.r) * (1.0 - COLOR.g));
}
