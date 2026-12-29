shader_type spatial;
// Kazı kazan: üstte parlak folyo, altında resim. İkisi tek dokudadır; mask kazınan yerleri (1) tutar.

#define WITHOUT_LAMP
#include "res://game/world/room_light.gdshaderinc"

uniform sampler2D card : source_color, filter_linear_mipmap_anisotropic;
uniform sampler2D mask : filter_linear, repeat_disable;
/** Kalan folyonun dökülmesi: 0 yerinde, 1 hepsi gitti */
uniform float fall : hint_range(0.0, 1.0) = 0.0;

/** Dokudaki bir resmin eni ve boyu */
const vec2 PART = vec2(1.10 / 1.52, 0.5);

float grain(vec2 p) {
	return fract(sin(dot(floor(p), vec2(12.9898, 78.233))) * 43758.5453);
}

void fragment() {
	// Tırnağın kenarı pürüzlü yırtar.
	float torn = texture(mask, UV).r + (grain(UV * vec2(300.0, 207.0)) - 0.5) * 0.30;
	float open = smoothstep(0.40, 0.60, torn);
	float line = UV.y * 0.85 + 0.07 * sin(UV.x * 23.0) + 0.04 * sin(UV.x * 57.0 + 1.3);
	open = max(open, 1.0 - smoothstep(-0.02, 0.02, line - fall * 1.15 + 0.13));
	float rim = open * (1.0 - open) * 4.0;
	vec2 at = clamp(UV, 0.004, 0.996) * PART;
	vec3 shiny = to_light(texture(card, at + vec2(0.0, 0.5)).rgb);
	// Folyodaki sim bakış yönü değiştikçe yer yer çakar.
	float glitter = step(0.985, grain(UV * vec2(520.0, 360.0) + floor(dot(VIEW, vec3(37.0, 61.0, 13.0)))));
	shiny += glitter * 0.5;
	vec3 color = mix(shiny, to_light(texture(card, at).rgb), open);
	ALBEDO = to_paint(mix(color, vec3(0.95), rim * 0.7));
	METALLIC = 0.35 * (1.0 - open);
	ROUGHNESS = mix(0.34, 0.70, open);
	TAKE_ROOM_LIGHT(VERTEX, NORMAL, VIEW)
}
