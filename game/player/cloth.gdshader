shader_type spatial;
render_mode cull_back;

// Kedinin kumaş kostümleri: örgü, dokuma, muşamba, hasır. İlmekler ve desenler kumaşın kendi üzerinde ölçülür,
// kedi kıvrılınca kumaşla birlikte kıvrılır. Modelin köşelerindeki bilgiler (tools/blender/make_cat_body.py):
//   CUSTOM0  dinlenme konumu, en yakın kenara uzaklık (metre)
//   CUSTOM1  parçanın çevresindeki yön (iki sayı), boyunca yeri (metre), çevrenin yarıçapı (metre)
//   CUSTOM2  girintilerin gölgesi (kumaşın iç yüzünde 2), astar
//   UV       serpilmiş kalbin, yıldızın, çekirdeğin üstündeki yer (cat_wear.py, sprinkle)

#include "res://game/world/room_light.gdshaderinc"

uniform vec3 main_color : source_color = vec3(0.75, 0.25, 0.22);
uniform vec3 second_color : source_color = vec3(0.95, 0.90, 0.80);
/** 0 düz kumaş, 1 örgü */
uniform float knit : hint_range(0, 1) = 0.0;
/** İlmeğin eni (metre) */
uniform float stitch = 0.0062;
/** İlmek sıraları çevre boyunca dizilir (hasır) */
uniform bool braided = false;
/** 0 düz, 1 enine çizgi, 2 kenarları izleyen nakışlı bant, 3 ekose, 4 puan, 5 kalp, 6 yıldız, 7 çilek çekirdeği,
	8 gökkuşağı çizgileri, 9 pötikare, 10 dantel gözleri, 11 kenarı izleyen iki çizgi, 12 kapitone (dikiş ikinci renk) */
uniform int pattern = 0;
/** Desenin bir tekrarı (metre) */
uniform float period = 0.022;
/** İkinci rengin payı */
uniform float share : hint_range(0, 1) = 0.5;
/** Bantlı desenin başladığı yer (metre) */
uniform float start = 0.020;
/** İkinci renkli kenarın eni (metre) */
uniform float trim = 0.0;
/** Kenarların dikine fitilli örgüsü (metre) */
uniform float ribbed = 0.0;
uniform float rough : hint_range(0, 1) = 0.95;
uniform float gloss : hint_range(0, 1) = 0.0;
/** Işığa eğik bakan yerlerdeki tüylenme */
uniform float fuzz = 0.35;

varying vec4 chart;
varying vec3 rest;
varying float edge;
varying vec2 more;

float hash(vec3 p) {
	p = fract(p * vec3(0.1031, 0.1030, 0.0973));
	p += dot(p, p.yxz + 33.33);
	return fract((p.x + p.y) * p.z);
}

float noise(vec3 p) {
	vec3 cell = floor(p);
	vec3 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	float low = mix(mix(hash(cell), hash(cell + vec3(1, 0, 0)), f.x), mix(hash(cell + vec3(0, 1, 0)), hash(cell + vec3(1, 1, 0)), f.x), f.y);
	float high = mix(mix(hash(cell + vec3(0, 0, 1)), hash(cell + vec3(1, 0, 1)), f.x),
			mix(hash(cell + vec3(0, 1, 1)), hash(cell + vec3(1, 1, 1)), f.x), f.y);
	return mix(low, high, f.z);
}

/** Bir ilmek, tepeleri aşağıda buluşan iki eğik damladır. */
float stitch_height(vec2 at) {
	float side = abs(fract(at.x) - 0.5);
	float row = fract(at.y + side * 1.1) - 0.5;
	vec2 q = vec2((side - 0.25) / 0.255, row / 0.60);
	return sqrt(max(0.0, 1.0 - dot(q, q)));
}

float rib_height(vec2 at) {
	return sqrt(abs(sin(at.x * PI)));
}

float height(vec2 at, float ribs) {
	return mix(stitch_height(at), rib_height(at), ribs);
}

/** Kalbin dış hattına uzaklık; kutunun yarı eni 1, yukarısı +y. */
float heart_far(vec2 p) {
	p = vec2(abs(p.x), p.y * 0.95 + 0.62) / 1.18;
	if (p.y + p.x > 1.0) {
		return (length(p - vec2(0.25, 0.75)) - 0.35355) * 1.18;
	}
	float a = dot(p - vec2(0.0, 1.0), p - vec2(0.0, 1.0));
	vec2 q = p - 0.5 * max(p.x + p.y, 0.0);
	return sqrt(min(a, dot(q, q))) * sign(p.x - p.y) * 1.18;
}

/** Tombul beş köşeli yıldız. */
float star_far(vec2 p) {
	float turn = atan(p.x, p.y);
	float point = 0.5 + 0.5 * cos(turn * 5.0);
	return length(p) - mix(0.50, 0.98, pow(point, 1.35));
}

/** Damla: ucu yukarıda. */
float seed_far(vec2 p) {
	return length(vec2(p.x * (1.9 + 0.9 * p.y), p.y)) - 0.80;
}

/** Şeker gökkuşağı: altı renk, sırayla döner. */
vec3 rainbow(float at) {
	int i = int(mod(floor(at), 6.0));
	return i == 0 ? vec3(1.00, 0.60, 0.68) : i == 1 ? vec3(1.00, 0.77, 0.56) : i == 2 ? vec3(1.00, 0.91, 0.58)
			: i == 3 ? vec3(0.68, 0.90, 0.72) : i == 4 ? vec3(0.62, 0.82, 0.98) : vec3(0.78, 0.68, 0.96);
}

/** Ekran renginden ışığa; to_light bunu yalnızca tarayıcıda yapar. */
vec3 dyed(vec3 paint) {
	return pow((paint + 0.055) / 1.055, vec3(2.4));
}

/** Kapitone: baklavanın ortası kabarık, dikişi çökük. Dönen: dikişe uzaklık (0-1). */
float quilt_height(vec2 at) {
	vec2 slant = abs(fract(vec2(at.x + at.y, at.x - at.y)) - 0.5) * 2.0;
	return sqrt(1.0 - max(slant.x, slant.y));
}

/** 0-1 arası testere dişinin payından küçük olduğu yer; uzakta titremesin diye yumuşak. */
float stripe(float at, float part, float blur) {
	float away = abs(fract(at) - 0.5);
	return smoothstep(part * 0.5 + blur, part * 0.5 - blur, away);
}

void vertex() {
	rest = CUSTOM0.xyz;
	edge = CUSTOM0.w;
	chart = CUSTOM1;
	more = CUSTOM2.xy;
}

void fragment() {
	// Çevrede ve boyunca kaç metre; ikisinin ekrandaki değişimi.
	float count = max(1.0, round(TAU * chart.w / stitch));
	float around = atan(chart.x, chart.y);
	vec2 spin = vec2(chart.y, -chart.x) / max(dot(chart.xy, chart.xy), 1e-9);
	vec2 scale = vec2(count / TAU, 1.0 / (stitch * 0.80));
	vec2 at = vec2(around, chart.z) * scale;
	vec2 dx = vec2(dot(spin, dFdx(chart.xy)), dFdx(chart.z)) * scale;
	vec2 dy = vec2(dot(spin, dFdy(chart.xy)), dFdy(chart.z)) * scale;
	if (braided) {
		at = vec2(chart.z / stitch, around * chart.w / (stitch * 0.80));
		dx = dx.yx * vec2(0.80, chart.w * TAU / count / (stitch * 0.80));
		dy = dy.yx * vec2(0.80, chart.w * TAU / count / (stitch * 0.80));
	}
	float blur = max(length(vec2(dx.x, dy.x)), length(vec2(dx.y, dy.y)));
	float ribs = step(edge, ribbed);
	float loops = knit * smoothstep(0.85, 0.35, blur);

	// Örgüde renk ilmek ilmek değişir, dokumada düz çizgiyle.
	float side = abs(fract(at.x) - 0.5);
	vec2 cell = vec2(floor(at.x), floor(at.y + side * 1.1));
	float along = mix(chart.z, (cell.y + 0.5) * stitch * 0.80, step(0.5, knit) * (braided ? 0.0 : 1.0));
	float soft = max(length(vec2(dFdx(chart.z), dFdy(chart.z))) / period, 0.004);
	float second = 0.0;
	if (pattern == 1) {
		second = knit > 0.5 ? step(fract((along - start) / period), share) : stripe((along - start) / period, share, soft);
	} else if (pattern == 2) {
		// İki çizgi, aralarında bir sıra baklava.
		float far = (edge - start) / period + side * 0.10;
		float middle = abs(far - 0.5);
		float diamond = middle * 3.2 + abs(fract(at.x / 6.0) - 0.5) * 2.0;
		second = max(step(0.36, middle) * step(middle, 0.50), step(diamond, 0.72));
	} else if (pattern == 3) {
		float wide = around * chart.w / period;
		float turns = round(TAU * chart.w / period);
		wide = around / TAU * turns;
		second = 0.5 * stripe((along - start) / period, share, soft) + 0.5 * stripe(wide, share, soft);
		second = max(second, 0.8 * max(stripe((along - start) / period + 0.5, 0.06, soft), stripe(wide + 0.5, 0.06, soft)));
	} else if (pattern == 4) {
		vec2 dot_at = vec2(around / TAU * round(TAU * chart.w / period), (along - start) / period * 1.15);
		dot_at.x += 0.5 * step(0.5, fract(dot_at.y * 0.5));
		second = smoothstep(share * 0.5 + soft, share * 0.5 - soft, length((fract(dot_at) - 0.5) * vec2(1.0, 0.87)));
	} else if (pattern >= 5 && pattern <= 7) {
		// Desenin yarıçapı 1, yukarısı +y; UV'ye 18 kat küçültülüp ortalanarak yazılmıştır.
		vec2 spot = (UV - 0.5) * 18.0;
		float far = pattern == 5 ? heart_far(spot) : pattern == 6 ? star_far(spot) : seed_far(spot);
		float thin = max(max(length(dFdx(spot)), length(dFdy(spot))), 0.02);
		second = smoothstep(thin, -thin, far);
	} else if (pattern == 10) {
		// Kenarı izleyen iki sıra göz: önce minik delikler, içeride beş yapraklı çiçekler.
		float turns = round(TAU * chart.w / period);
		float at_edge = around / TAU * turns;
		vec2 eye = vec2((fract(at_edge) - 0.5) * period, edge - 0.0040);
		vec2 bloom = vec2((fract(at_edge * 0.5 + 0.25) - 0.5) * period * 2.0, edge - 0.0100);
		float petal = 0.0016 + 0.0009 * abs(cos(atan(bloom.x, bloom.y) * 2.5));
		float far = min(length(eye) - 0.0010, max(length(bloom) - petal, 0.0006 - length(bloom)));
		second = smoothstep(soft * period, -soft * period, far);
	} else if (pattern == 11) {
		float far = (edge - start) / period;
		float thin = soft * 0.5 + 0.02;
		second = smoothstep(share * 0.5 + thin, share * 0.5 - thin, abs(far)) + smoothstep(share * 0.5 + thin, share * 0.5 - thin, abs(far - 1.0));
	} else if (pattern == 12) {
		second = smoothstep(0.30, 0.12, quilt_height(vec2(around / TAU * round(TAU * chart.w / period), chart.z / period))) * 0.7;
	} else if (pattern == 9) {
		float turns = round(TAU * chart.w / period);
		second = 0.5 * stripe((along - start) / period, share, soft) + 0.5 * stripe(around / TAU * turns, share, soft);
	}
	second = mix(second, 1.0, smoothstep(trim + 0.0002, trim - 0.0002, edge) * step(0.0001, trim));
	vec3 ground = pattern == 8 ? dyed(rainbow((along - start) / period)) : to_light(main_color);
	vec3 color = mix(ground, to_light(second_color), second);
	color = mix(color, to_light(second_color), step(0.5, more.y));

	// İlmeklerin kabarıklığı: yükseklik, ekrandaki değişiminden yüzey normaline çevrilir.
	float here = height(at, ribs);
	const float STEP = 0.05;
	vec2 slope = vec2(height(at + vec2(STEP, 0.0), ribs) - here, height(at + vec2(0.0, STEP), ribs) - here) / STEP;
	slope = clamp(slope, -5.0, 5.0);
	float weave = (noise(rest * 900.0) - 0.5) * (1.0 - knit) * (1.0 - gloss);
	vec3 px = dFdx(VERTEX);
	vec3 py = dFdy(VERTEX);
	vec3 r1 = cross(py, NORMAL);
	vec3 r2 = cross(NORMAL, px);
	float area = dot(px, r1);
	vec3 push = sign(area) * (dot(slope, dx) * r1 + dot(slope, dy) * r2);
	NORMAL = normalize(abs(area) * NORMAL - push * stitch * 0.20 * loops);
	if (pattern == 12) {
		vec2 grid = vec2(round(TAU * chart.w / period) / TAU, 1.0 / period);
		vec2 pad = vec2(around, chart.z) * grid;
		vec2 pad_dx = vec2(dot(spin, dFdx(chart.xy)), dFdx(chart.z)) * grid;
		vec2 pad_dy = vec2(dot(spin, dFdy(chart.xy)), dFdy(chart.z)) * grid;
		float mound = quilt_height(pad);
		vec2 lean = vec2(quilt_height(pad + vec2(0.03, 0.0)) - mound, quilt_height(pad + vec2(0.0, 0.03)) - mound) / 0.03;
		lean = clamp(lean, -2.6, 2.6);
		vec3 swell = sign(area) * (dot(lean, pad_dx) * r1 + dot(lean, pad_dy) * r2);
		NORMAL = normalize(abs(area) * NORMAL - swell * period * 0.16);
		color *= 0.86 + 0.16 * mound;
	}

	color *= mix(1.0, 0.62 + 0.42 * here, loops);
	color *= 1.0 + weave * 0.22;
	color *= 0.94 + 0.12 * noise(rest * 60.0);
	color *= 1.0 - 0.45 * smoothstep(0.10, 0.95, more.x) - 0.10 * smoothstep(1.1, 1.9, more.x);
	float grazing = pow(1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0), 3.0);
	ALBEDO = to_paint(color * (1.0 + fuzz * grazing));
	// Aşağı bakan kumaş kürk gibi (coat.gdshader) yerden yansıyan ışığı biraz alır.
	float down = clamp(-(INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).y, 0.0, 1.0);
	NORMAL = normalize(NORMAL + VIEW * down * 0.6);
	ROUGHNESS = rough;
	SPECULAR = mix(0.25, 0.5, gloss);
	CLEARCOAT = gloss;
	CLEARCOAT_ROUGHNESS = 0.18;
	TAKE_ROOM_LIGHT(VERTEX, NORMAL, VIEW)
}
