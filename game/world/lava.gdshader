shader_type spatial;
// Işık almaz, kendi parlar: güneş vuran yerde solup pembeleşmesin.
render_mode cull_back, unshaded, shadows_disabled;
// "Yer lav" oyununda zemini kaplayan lav: ağır ağır yüzen koyu levhalar, aralarında parlayan çatlaklar.

#define WITHOUT_LAMP
#include "res://game/world/room_light.gdshaderinc"

uniform float amount = 1.0;

varying vec2 place;

vec2 spread(vec2 p) {
	return fract(sin(vec2(dot(p, vec2(127.1, 311.7)), dot(p, vec2(269.5, 183.3)))) * 43758.5453);
}

float noise(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(spread(i).x, spread(i + vec2(1.0, 0.0)).x, f.x), mix(spread(i + vec2(0.0, 1.0)).x, spread(i + vec2(1.0, 1.0)).x, f.x), f.y);
}

// En yakın iki levhanın uzaklık farkı: çatlakta 0, levhanın ortasında büyük. y levhanın kimliği.
vec2 plates(vec2 p) {
	vec2 cell = floor(p);
	float nearest = 8.0;
	float second = 8.0;
	float who = 0.0;
	for (int y = -1; y <= 1; y++) {
		for (int x = -1; x <= 1; x++) {
			vec2 other = cell + vec2(float(x), float(y));
			vec2 seed = spread(other);
			vec2 middle = other + 0.5 + 0.36 * sin(TIME * (0.16 + 0.12 * seed.yx) + 6.2831 * seed);
			float away = distance(p, middle);
			if (away < nearest) {
				second = nearest;
				nearest = away;
				who = seed.x;
			} else if (away < second) {
				second = away;
			}
		}
	}
	return vec2(second - nearest, who);
}

void vertex() {
	vec3 world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	place = world.xz;
	VERTEX.y += sin(world.x * 3.0 + TIME * 1.3) * cos(world.z * 2.6 - TIME) * 0.004;
}

void fragment() {
	// Kenarlar düz çizgi olmasın diye zemin önce hafifçe eğilip bükülür.
	vec2 p = place * 2.7;
	p += 0.55 * vec2(noise(p * 1.3 + TIME * 0.08), noise(p * 1.3 + 9.0 - TIME * 0.07));
	p += 0.16 * vec2(noise(p * 3.9 + 4.0), noise(p * 3.9 + 17.0));
	vec2 plate = plates(p);
	float rough = noise(p * 5.0) * 0.6 + noise(p * 11.0) * 0.4;
	float edge = plate.x + (rough - 0.5) * 0.10;
	float beat = 0.85 + 0.15 * sin(TIME * 1.1 + plate.y * 20.0);
	vec3 crust = mix(vec3(0.050, 0.007, 0.004), vec3(0.150, 0.016, 0.006), rough) * (0.7 + 0.6 * plate.y);
	// Kimi yerde ince bir çatlak, kimi yerde küçük bir lav gölü.
	float pool = 0.05 + 0.34 * smoothstep(0.35, 0.80, noise(p * 0.62 + TIME * 0.05));
	vec3 hot = mix(vec3(1.55, 0.46, 0.022), vec3(0.95, 0.105, 0.004), smoothstep(0.0, pool, edge + (rough - 0.5) * 0.12));
	ALBEDO = to_paint(mix(hot * beat, crust, smoothstep(pool, pool + 0.13, edge)));
	ALPHA = clamp(amount, 0.0, 1.0);
}
