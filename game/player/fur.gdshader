shader_type spatial;
render_mode cull_back, specular_disabled, diffuse_lambert_wrap;

// Kısa tüy: aynı yüzey, her biri biraz daha dışarıda duran ince katmanlar halinde çizilir.
// Her katmanda yalnızca o boya ulaşan kılların noktaları kalır; üst üste binince tüy gibi görünür.

#include "res://game/world/room_light.gdshaderinc"

uniform float layers = 18.0;
/** Kıl boyu (metre) */
uniform float fur_length = 0.0065;
/** Parmaklardaki kıl boyunun koldakine oranı */
uniform float toe_fur = 0.30;
/** Metre başına kıl sayısı */
uniform float density = 1050.0;
/** Kılların yattığı yön (modelin kendi ekseninde) */
uniform vec3 comb = vec3(0.0, -0.15, -1.0);

uniform vec3 base_color : source_color = vec3(0.60, 0.59, 0.58);
uniform vec3 stripe_color : source_color = vec3(0.27, 0.26, 0.26);
uniform vec3 sock_color : source_color = vec3(0.96, 0.94, 0.91);
/** Beyaz çorabın bittiği yer (metre, pati ortasından geriye) */
uniform float sock_end = 0.030;
/** Metre başına çizgi sayısı */
uniform float stripes = 27.0;

varying vec3 skin;
varying float shell;

vec3 hash3(vec3 p) {
	p = fract(p * vec3(0.1031, 0.1030, 0.0973));
	p += dot(p, p.yxz + 33.33);
	return fract((p.xxy + p.yxx) * p.zyx);
}

float value_noise(vec3 p) {
	vec3 cell = floor(p);
	vec3 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	float low = mix(mix(hash3(cell).x, hash3(cell + vec3(1, 0, 0)).x, f.x),
			mix(hash3(cell + vec3(0, 1, 0)).x, hash3(cell + vec3(1, 1, 0)).x, f.x), f.y);
	float high = mix(mix(hash3(cell + vec3(0, 0, 1)).x, hash3(cell + vec3(1, 0, 1)).x, f.x),
			mix(hash3(cell + vec3(0, 1, 1)).x, hash3(cell + vec3(1, 1, 1)).x, f.x), f.y);
	return mix(low, high, f.z);
}

// Una bulanma payı: 0 temiz, 1 bembeyaz.
uniform float flour : hint_range(0.0, 1.0) = 0.0;

void vertex() {
	skin = VERTEX;
	shell = float(INSTANCE_ID) / layers;
	vec3 lean = normalize(NORMAL + normalize(comb) * (0.35 + 1.1 * shell));
	// Parmakların tüyü kısadır, yoksa parmaklar seçilmez.
	VERTEX += lean * fur_length * mix(toe_fur, 1.0, smoothstep(-0.018, 0.030, VERTEX.z)) * shell;
}

void fragment() {
	vec3 grid = skin * density + 200.0;
	vec3 cell = floor(grid);
	vec3 random = hash3(cell);
	if (shell > 0.0) {
		float tall = 0.45 + 0.55 * random.x;
		float away = length(fract(grid) - 0.5 - (random.zyx - 0.5) * 0.4);
		// Kıl uca doğru incelir.
		if (shell > tall || away > mix(0.80, 0.16, shell / tall)) {
			discard;
		}
	}

	float ragged = value_noise(skin * 150.0) - 0.5;
	float bands = sin((skin.z * stripes + ragged * 0.55 + abs(skin.x) * 9.0) * 6.2832);
	vec3 color = mix(to_light(base_color), to_light(stripe_color), smoothstep(0.15, 0.55, bands + ragged * 0.5) * 0.85);
	color = mix(to_light(sock_color), color, smoothstep(sock_end - 0.004, sock_end + 0.006, skin.z + ragged * 0.018));
	// Parmak aralarındaki gölge.
	float between = min(abs(skin.x), abs(abs(skin.x) - 0.0096));
	color *= 1.0 - 0.45 * (1.0 - smoothstep(0.0004, 0.0024, between)) * (1.0 - smoothstep(-0.0165, -0.0075, skin.z));
	color *= 0.86 + 0.24 * random.y;
	float dusty = flour * smoothstep(0.15, 0.55, value_noise(skin * 90.0) * 0.5 + flour * 0.45);
	color = mix(color, vec3(0.96, 0.94, 0.90), dusty * 0.92);

	vec3 through = color * 0.22;
	color *= mix(0.50, 1.06, shell);
	ALBEDO = to_paint(color);
	ROUGHNESS = 1.0;
	AO = mix(0.55, 1.0, shell);
	// Işığı arkadan alan tüylerin kenarı parlar.
	BACKLIGHT = through;
	TAKE_ROOM_LIGHT_IN_FUR(VERTEX, NORMAL, color, through)
}
