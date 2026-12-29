shader_type spatial;
render_mode cull_back;

// Kostümlerin boyalı süsleri: peluş kulak, ponpon, çiçek, inci, toka... Bir kostümün bütün süsleri tek yüzeydir;
// her köşe kendi rengini ve malzemesini taşır (tools/blender/cat_wear.py):
//   COLOR    boya (ekran rengi, sRGB) ve pürüzlülük
//   UV       metal payı, kendi ışığı
//   UV2      peluş payı, simli parıltı
//   CUSTOM0  dinlenme konumu + 0.5 (metre)

#include "res://game/world/room_light.gdshaderinc"

varying vec3 rest;

/** Köşe rengi motorda dönüştürülmez; ışık değerine iki çizicide de burada çevrilir. */
vec3 dyed(vec3 paint) {
	return mix(pow((paint + 0.055) / 1.055, vec3(2.4)), paint / 12.92, lessThanEqual(paint, vec3(0.04045)));
}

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

void vertex() {
	rest = CUSTOM0.xyz - 0.5;
}

void fragment() {
	float metal = UV.x;
	float plush = UV2.x;
	vec3 color = dyed(COLOR.rgb);

	// Peluşun havı: yakından tane tane, uzaktan düz.
	const float PILE = 950.0;
	float near = smoothstep(1.1, 0.35, length(fwidth(rest)) * PILE) * plush;
	if (near > 0.0) {
		vec3 at = rest * PILE + 300.0;
		float tuft = noise(at) * 0.65 + noise(at * 2.1) * 0.35;
		color *= mix(1.0, 0.80 + 0.36 * tuft, near);
		vec3 push = vec3(noise(at + 17.0), noise(at + 41.0), noise(at + 71.0)) - 0.5;
		NORMAL = normalize(NORMAL + (VIEW_MATRIX * vec4(push, 0.0)).xyz * near * 0.40);
	}
	color *= 1.0 - plush * 0.10 * (noise(rest * 85.0 + 40.0) - 0.4);

	float grazing = pow(1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0), 3.0);
	// Simli yüzey: bakış değiştikçe yanıp sönen küçük noktalar.
	float spark = 0.0;
	if (UV2.y > 0.0) {
		vec3 grain = floor(rest * 1500.0 + 500.0);
		vec3 way = normalize(vec3(hash(grain), hash(grain + 5.0), hash(grain + 9.0)) - 0.5);
		spark = smoothstep(0.93, 1.0, abs(dot(way, normalize(NORMAL + VIEW)))) * UV2.y;
	}
	vec3 own = color * UV.y * 1.7 + vec3(1.0, 0.97, 0.92) * spark * 0.55;

	ALBEDO = to_paint(color * (1.0 + grazing * mix(0.12, 0.55, plush)));
	// Aşağı bakan yer kürk gibi (coat.gdshader) yerden yansıyan ışığı biraz alır.
	float down = clamp(-(INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).y, 0.0, 1.0);
	NORMAL = normalize(NORMAL + VIEW * down * 0.6);
	// Peluş parlamaz; yoksa havın her tanesi beyaz bir nokta olur.
	float rough = mix(COLOR.a, 1.0, plush);
	ROUGHNESS = rough;
	METALLIC = metal;
	SPECULAR = mix(0.5, 0.08, plush);
	CLEARCOAT = smoothstep(0.40, 0.20, rough) * (1.0 - metal) * 0.6;
	CLEARCOAT_ROUGHNESS = 0.14;
	EMISSION = to_paint(own);
	TAKE_ROOM_LIGHT(VERTEX, NORMAL, VIEW)
}
