shader_type spatial;
render_mode cull_back;

// Kedinin gözü: iris küre yüzeyinin biraz gerisinde durur, yandan bakınca kayar; göz böyle derin görünür.
// UV gözün önden görünüşündeki yer (-1..1), UV2.x hangi göz (sağ 1, sol -1), UV2.y bakış eksenindeki derinlik,
// TANGENT gözün yana bakan ekseni.

#include "res://game/world/room_light.gdshaderinc"
#include "res://game/player/lay.gdshaderinc"

uniform vec3 iris_right : source_color = vec3(0.45, 0.66, 0.25);
uniform vec3 iris_left : source_color = vec3(0.45, 0.66, 0.25);
/** İrisin altında açılan ikinci renk ve payı */
uniform vec3 iris_low : source_color = vec3(1.0);
uniform float iris_blend : hint_range(0, 1) = 0.0;
/** İris çepeçevre şeker renklerinde döner */
uniform float rainbow : hint_range(0, 1) = 0.0;
/** Işık yansımaları yıldız biçimlidir, bebeğin içinde de yıldızlar parlar */
uniform float starry : hint_range(0, 1) = 0.0;
/** Göz bebeğinin büyüklüğü: 0 ince, 1 kocaman */
uniform float pupil = 0.75;

const float IRIS = 0.80;

varying float side;
varying vec3 across;
varying vec3 up;
varying vec3 gaze;

float hash(float p) {
	p = fract(p * 0.1031);
	p *= p + 33.33;
	return fract(p * (p + p));
}

float noise(float p) {
	float f = fract(p);
	return mix(hash(floor(p)), hash(floor(p) + 1.0), f * f * (3.0 - 2.0 * f));
}

/** Tombul beş köşeli yıldız; kenarında 1. */
float star_shape(vec2 p) {
	float point = 0.5 + 0.5 * cos(atan(p.x, p.y) * 5.0);
	return length(p) / mix(0.50, 1.0, pow(point, 1.4));
}

/** Şeker renkleri çepeçevre (ışık değeri). */
vec3 wheel(float turn) {
	return 0.50 + 0.46 * cos(TAU * (turn + vec3(0.0, 0.36, 0.66)));
}

void vertex() {
	side = UV2.x;
	// Bakış ekseni ve yukarı yön, köşenin normalinden geri hesaplanır.
	vec3 beside = LAY;
	vec3 rest_of = NORMAL - UV.x * beside;
	vec3 turned = cross(beside, rest_of);
	float size = max(UV.y * UV.y + UV2.y * UV2.y, 0.0001);
	across = (MODELVIEW_MATRIX * vec4(beside, 0.0)).xyz;
	gaze = (MODELVIEW_MATRIX * vec4((UV2.y * rest_of - UV.y * turned) / size, 0.0)).xyz;
	up = (MODELVIEW_MATRIX * vec4((UV.y * rest_of + UV2.y * turned) / size, 0.0)).xyz;
}

void fragment() {
	NORMAL = normalize(UV.x * across + UV.y * up + UV2.y * gaze);
	vec3 inward = refract(-VIEW, NORMAL, 1.0 / 1.33);
	float travel = (0.52 - dot(NORMAL, gaze)) / min(dot(inward, gaze), -0.15);
	vec3 hit = NORMAL + inward * max(travel, 0.0);
	vec2 at = vec2(dot(hit, across), dot(hit, up)) / IRIS;
	float r = length(at);

	vec3 iris = to_light(side > 0.0 ? iris_right : iris_left);
	iris = mix(iris, to_light(iris_low), smoothstep(0.45, -0.65, at.y) * iris_blend);
	float angle = atan(at.y, at.x);
	iris = mix(iris, wheel(angle / TAU + 0.02), rainbow);
	float fibre = noise((angle + 4.0) * 14.0) * 0.6 + noise((angle + 4.0) * 37.0 + r * 3.0) * 0.4;
	vec3 color = iris * mix(1.25, 0.70, smoothstep(0.30, 0.95, r)) * (0.80 + 0.40 * fibre);
	color = mix(color, iris * vec3(1.35, 1.25, 0.9) + 0.06, smoothstep(0.62, 0.35, r) * 0.6);
	// Işık alttan vuruyormuş gibi irisin alt yanı aydınlanır.
	color *= 1.0 + 0.75 * smoothstep(0.1, -0.9, at.y) * smoothstep(1.0, 0.6, r);
	color = mix(color, iris * 0.12, smoothstep(0.80, 0.98, r));
	vec2 opening = vec2(mix(0.10, 0.74, pupil), mix(0.66, 0.78, pupil));
	color = mix(vec3(0.012, 0.010, 0.012), color, smoothstep(0.92, 1.06, length(at / opening)));
	color = mix(color, vec3(0.86, 0.84, 0.80), smoothstep(1.02, 1.10, r));
	// Üst kapağın gölgesi.
	color *= mix(1.0, 0.42, smoothstep(0.25, 0.80, UV.y));

	// Pencere ışığının gözdeki yansıması. Bakışı izler; iki gözde de göz bebeğinin aynı yanında durur.
	vec2 spot = NORMAL.xy - gaze.xy * 0.85;
	float key = smoothstep(0.155, 0.135, length((spot - vec2(-0.20, 0.27)) * vec2(1.0, 0.92)));
	float fill = smoothstep(0.075, 0.055, length(spot - vec2(0.24, -0.27)));
	if (starry > 0.0) {
		key = mix(key, smoothstep(1.06, 0.94, star_shape((spot - vec2(-0.17, 0.23)) / 0.235)), starry);
		fill = mix(fill, smoothstep(1.10, 0.90, star_shape((spot - vec2(0.23, -0.25)) / 0.135)), starry);
		fill = max(fill, 0.8 * smoothstep(1.15, 0.85, star_shape((spot - vec2(-0.27, -0.30)) / 0.080)) * starry);
	}

	ALBEDO = to_paint(color);
	EMISSION = to_paint(color * 0.10 + vec3(1.0, 0.98, 0.94) * (key * 2.6 + fill * 0.7));
	ROUGHNESS = 0.06;
	SPECULAR = 0.5;
	TAKE_ROOM_LIGHT(VERTEX, NORMAL, VIEW)
}
