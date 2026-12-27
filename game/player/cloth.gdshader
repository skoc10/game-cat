shader_type spatial;
render_mode cull_back;

// Kedinin kumaş kostümleri: örgü, dokuma, muşamba, hasır. İlmekler ve desenler kumaşın kendi üzerinde ölçülür,
// kedi kıvrılınca kumaşla birlikte kıvrılır. Modelin köşelerindeki bilgiler (tools/blender/make_cat_body.py):
//   CUSTOM0  dinlenme konumu, en yakın kenara uzaklık (metre)
//   CUSTOM1  parçanın çevresindeki yön (iki sayı), boyunca yeri (metre), çevrenin yarıçapı (metre)
//   CUSTOM2  girintilerin gölgesi (kumaşın iç yüzünde 2), astar

#include "res://game/world/room_light.gdshaderinc"

uniform vec3 main_color : source_color = vec3(0.75, 0.25, 0.22);
uniform vec3 second_color : source_color = vec3(0.95, 0.90, 0.80);
/** 0 düz kumaş, 1 örgü */
uniform float knit : hint_range(0, 1) = 0.0;
/** İlmeğin eni (metre) */
uniform float stitch = 0.0062;
/** İlmek sıraları çevre boyunca dizilir (hasır) */
uniform bool braided = false;
/** 0 düz, 1 enine çizgi, 2 kenarları izleyen nakışlı bant, 3 ekose, 4 puan */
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
		float turns = round(TAU * chart.w / period);
		vec2 dot_at = vec2(around / TAU * turns, (along - start) / period * 1.15);
		dot_at.x += 0.5 * step(0.5, fract(dot_at.y * 0.5));
		second = smoothstep(share * 0.5 + soft, share * 0.5 - soft, length((fract(dot_at) - 0.5) * vec2(1.0, 0.87)));
	}
	second = mix(second, 1.0, smoothstep(trim + 0.0002, trim - 0.0002, edge) * step(0.0001, trim));
	vec3 color = mix(to_light(main_color), to_light(second_color), second);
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

	color *= mix(1.0, 0.62 + 0.42 * here, loops);
	color *= 1.0 + weave * 0.22;
	color *= 0.94 + 0.12 * noise(rest * 60.0);
	color *= 1.0 - 0.45 * smoothstep(0.10, 0.95, more.x) - 0.35 * smoothstep(1.1, 1.9, more.x);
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
