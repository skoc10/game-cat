shader_type spatial;
render_mode unshaded, shadows_disabled;
// Pencerelerden görünen gök: pastel geçiş, yumuşak güneş, sabahları gökkuşağı, geceleri parıldayan yıldızlar ve ay.
// Yalnızca görüntüdür; evi aydınlatan gök Daylight'ın ortamındadır.

#define WITHOUT_LAMP
#include "res://game/world/room_light.gdshaderinc"

uniform vec3 top = vec3(0.5, 0.8, 1.6);
uniform vec3 low = vec3(1.6, 1.4, 1.5);
/** Güneşin (geceleri ayın) yönü, rengi, çevresindeki parıltı ve görünürlüğü */
uniform vec3 disc_way = vec3(0.0, 0.0, 1.0);
uniform vec3 disc = vec3(6.0, 5.0, 3.0);
uniform vec3 glow = vec3(1.0);
uniform float shown : hint_range(0.0, 1.0) = 1.0;
/** Gülen güneş 0, uyuyan ay 1 */
uniform float asleep : hint_range(0.0, 1.0) = 0.0;
uniform float night : hint_range(0.0, 1.0) = 0.0;
uniform float rainbow : hint_range(0.0, 1.0) = 0.0;

/** Gökkuşağının ortası: güney pencerelerinden görünür */
const vec3 BOW = vec3(0.292, -0.060, 0.955);

varying vec3 way;

void vertex() {
	way = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz - CAMERA_POSITION_WORLD;
}

float spot(vec2 p, vec2 size) {
	return 1.0 - smoothstep(0.88, 1.12, length(p / size));
}

/** Kıvrık çizgi: gülen ağız, kapalı göz */
float smile(vec2 p, float r) {
	return (1.0 - smoothstep(0.022, 0.050, abs(length(p) - r))) * (1.0 - smoothstep(-0.25 * r, 0.05 * r, p.y));
}

vec2 scatter(vec2 cell) {
	return fract(sin(vec2(dot(cell, vec2(127.1, 311.7)), dot(cell, vec2(269.5, 183.3)))) * 43758.5453);
}

void fragment() {
	vec3 d = normalize(way);
	float high = clamp(d.y, 0.0, 1.0);
	vec3 light = mix(low, top, pow(smoothstep(-0.02, 0.62, high), 0.8));

	// Gökkuşağı: altı pastel şerit, uçlarına doğru solar.
	if (rainbow > 0.0) {
		float across = (degrees(acos(clamp(dot(d, BOW), -1.0, 1.0))) - 17.5) / 6.5;
		float stripe = clamp(across * 6.0, 0.0, 5.999);
		vec3 tint = 0.62 + 0.38 * cos(TAU * (floor(stripe) / 6.0 * 0.80 + vec3(0.14, 0.46, 0.86)));
		float edge = smoothstep(0.0, 0.05, across) * smoothstep(1.0, 0.95, across);
		light = mix(light, tint * tint * 3.2, rainbow * edge * 0.62 * smoothstep(0.02, 0.20, high));
	}

	// Yıldızlar: gök küçük gözlere bölünür, her gözde dört kollu bir parıltı durur.
	if (night > 0.0) {
		vec2 cell = vec2(atan(d.x, d.z), asin(d.y)) * 11.0;
		vec2 seed = scatter(floor(cell));
		vec2 p = abs(fract(cell) - 0.5 - (seed - 0.5) * 0.6) * vec2(max(cos(asin(d.y)), 0.2), 1.0);
		float size = 0.05 + 0.13 * seed.x * seed.x;
		float spark = smoothstep(1.0, 0.35, (sqrt(p.x) + sqrt(p.y)) / sqrt(size * 1.6)) + smoothstep(1.0, 0.0, length(p) / (size * 0.55));
		float blink = 0.65 + 0.35 * sin(TIME * (0.8 + seed.y) + seed.x * 40.0);
		light += night * spark * blink * mix(vec3(1.0, 0.86, 0.62), vec3(0.80, 0.86, 1.0), seed.y) * 1.3 * smoothstep(0.02, 0.2, high);
	}

	// Güneş kocaman ve güler yüzlüdür; gece yerinde uyuyan bir ay durur.
	float turn = degrees(acos(clamp(dot(d, disc_way), -1.0, 1.0)));
	light += shown * glow * (exp(-turn * 0.16) + 0.35 * exp(-turn * 0.05));
	if (turn < 5.0) {
		vec3 side = normalize(cross(vec3(0.0, 1.0, 0.0), disc_way));
		vec2 p = vec2(-dot(d, side), dot(d, cross(disc_way, side))) / 0.0698;
		float r = length(p);
		vec3 ball = disc * (1.0 - 0.22 * smoothstep(0.55, 1.0, r));
		vec2 twin = vec2(abs(p.x), p.y);
		ball = mix(ball, ball * vec3(1.0, 0.52, 0.55), 0.75 * spot(twin - vec2(0.56, -0.14), vec2(0.17, 0.11)));
		float open_eye = spot(twin - vec2(0.36, 0.08), vec2(0.095, 0.130));
		float ink = max(mix(open_eye, smile(twin - vec2(0.38, 0.10), 0.13), asleep), smile(p - vec2(0.0, -0.10), mix(0.15, 0.09, asleep)));
		ball = mix(ball, disc * vec3(0.10, 0.03, 0.04), ink * 0.92);
		ball = mix(ball, disc * 1.2, (1.0 - asleep) * spot(twin - vec2(0.36, 0.13), vec2(0.034, 0.040)));
		light = mix(light, ball, shown * (1.0 - smoothstep(0.97, 1.03, r)));
	}
	ALBEDO = to_paint(light);
}
