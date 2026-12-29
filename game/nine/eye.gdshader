shader_type spatial;
// Mina'nın gözü: iris (part 1) ve göz akı (part 0). Renkler köşelerde değil burada çizilir; böylece kirpiğin gölgesi kapakla
// birlikte iner, göz yarı kapalıyken de irisin üstü koyu, altı doygun kalır.
// UV gözün düzlemindeki yerdir: dışa ve yukarı, metre (make_girl.py). İriste ortası irisin ortasıdır.

#include "res://game/world/room_light.gdshaderinc"

uniform int part : hint_range(0, 1) = 0;
// İrisin yarı eni ve yarı boyu.
uniform vec2 size = vec2(0.02396, 0.02883);
// Üst kirpik çizgisi: ortadaki yüksekliği (m) ve yanlara doğru düşüşü (1/m). NineBody her karede yazar.
uniform vec2 lash = vec2(0.034, 23.0);
uniform vec3 dark : source_color = vec3(0.180, 0.085, 0.330);
uniform vec3 middle : source_color = vec3(0.500, 0.300, 0.840);
uniform vec3 light : source_color = vec3(0.930, 0.690, 1.000);
uniform float glow : hint_range(0.0, 0.6) = 0.26;

void fragment() {
	vec2 at = vec2(UV.x, 1.0 - UV.y);
	float under = lash.x - lash.y * at.x * at.x - at.y;
	float shade = 1.0 - smoothstep(0.001, 0.014, under);
	vec3 color;
	if (part == 1) {
		vec2 q = at / size;
		float r = length(q);
		float edge = fwidth(r);
		// Renk geçişi görünen yere sığar: kapak inince koyu üst de onunla iner.
		float top = clamp((lash.x - lash.y * at.x * at.x) / size.y, -0.75, 0.96);
		float high = (q.y + 1.0) / (top + 1.0) * 2.0 - 1.0;
		// Kapak yarıya inince alttaki ışık da kısılır, renk solmaz.
		float open = smoothstep(-0.30, 0.90, top);
		color = mix(to_light(middle), to_light(light), smoothstep(0.10, -1.0, high) * mix(0.45, 1.0, open));
		color = mix(color, to_light(dark), 0.94 * smoothstep(-0.10, 0.85, high));
		color *= 1.0 + 0.16 * cos(13.0 * atan(q.y, q.x)) * smoothstep(0.38, 0.60, r) * smoothstep(0.96, 0.78, r);
		color = mix(color, to_light(dark), 0.96 * (1.0 - smoothstep(0.375 - edge, 0.405 + edge, r)));
		color = mix(color, to_light(dark), 0.86 * smoothstep(0.865 - edge, 0.930 + edge, r));
		color *= mix(vec3(1.0), vec3(0.46, 0.34, 0.60), shade);
		ROUGHNESS = 0.90;
	} else {
		color = to_light(vec3(1.0, 0.985, 0.990)) * mix(vec3(1.0), vec3(0.50, 0.40, 0.66), shade);
		ROUGHNESS = 0.60;
	}
	SPECULAR = 0.2;
	ALBEDO = to_paint(color);
	EMISSION = to_paint(color * glow);
	TAKE_ROOM_LIGHT(VERTEX, NORMAL, VIEW)
}
