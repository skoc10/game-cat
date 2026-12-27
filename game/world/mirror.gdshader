shader_type spatial;
render_mode unshaded, cull_back;
// Aynanın camı: yansıma ayrı bir görüntüye çizilir, burada ters çevrilip oval cama oturtulur.

#define WITHOUT_LAMP
#include "res://game/world/room_light.gdshaderinc"

uniform sampler2D view : filter_linear, repeat_disable;
uniform float ready = 0.0;
uniform vec3 idle : source_color = vec3(0.62, 0.68, 0.72);
/** Yansıma görüntüye kaç kat koyu yazıldı? (tarayıcıda parlak yerler taşmasın diye) */
uniform float bright = 1.0;

void fragment() {
	vec2 p = UV * 2.0 - 1.0;
	if (dot(p, p) > 1.0) {
		discard;
	}
	// Camın kenarı hafif koyu, üstünde ince bir parlaklık.
	float rim = smoothstep(0.90, 1.0, length(p));
	vec3 seen = to_light(texture(view, vec2(1.0 - UV.x, UV.y)).rgb) * bright * vec3(0.95, 0.985, 0.98);
	ALBEDO = to_paint(mix(to_light(idle) * (0.35 + 0.25 * UV.y), seen, ready) * (1.0 - 0.45 * rim));
}
