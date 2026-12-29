shader_type spatial;
#if CURRENT_RENDERER == RENDERER_COMPATIBILITY
render_mode blend_premul_alpha, cull_disabled;
#else
render_mode blend_mix, cull_disabled;
#endif

// Peri ve arı kanadının zarı: rengi ve örtücülüğü köşelerindedir (tools/blender/cat_wear.py). Eğik bakınca sedef gibi
// renk oynatır, kenarı yoğunlaşır. Ekran ya da derinlik dokusu kullanmaz; tarayıcıda cam gibi karışır.

#include "res://game/world/room_light.gdshaderinc"

varying vec3 rest;

vec3 dyed(vec3 paint) {
	return mix(pow((paint + 0.055) / 1.055, vec3(2.4)), paint / 12.92, lessThanEqual(paint, vec3(0.04045)));
}

void vertex() {
	rest = CUSTOM0.xyz - 0.5;
}

void fragment() {
	if (!FRONT_FACING) {
		NORMAL = -NORMAL;
	}
	float grazing = pow(1.0 - clamp(abs(dot(NORMAL, VIEW)), 0.0, 1.0), 1.6);
	vec3 pearl = 0.5 + 0.5 * cos(TAU * (grazing * 0.8 + rest.x * 5.0 + rest.y * 7.0 + vec3(0.0, 0.33, 0.67)));
	vec3 color = dyed(COLOR.rgb);
	color *= mix(vec3(1.0), 0.55 + 0.9 * pearl, 0.35);
	ALBEDO = to_paint(color);
	ROUGHNESS = 0.18;
	SPECULAR = 0.5;
	EMISSION = to_paint(color * 0.10);
	TAKE_ROOM_LIGHT_IN_GLASS(mix(COLOR.a, 0.92, grazing), 0.6)
}
