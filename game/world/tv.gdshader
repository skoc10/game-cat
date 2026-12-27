shader_type spatial;
render_mode unshaded, shadows_disabled;
// Eski televizyonda yüzen balık: baloncuklar, tarama çizgileri, yuvarlak köşeli cam.

#define WITHOUT_LAMP
#include "res://game/world/room_light.gdshaderinc"

uniform float power : hint_range(0.0, 1.0) = 0.0;

float disc(vec2 p, float r) {
	return 1.0 - smoothstep(r - 0.02, r + 0.02, length(p));
}

void fragment() {
	vec2 face = UV * 2.0 - 1.0;
	// Köşeler yuvarlak; açılırken görüntü ortadaki çizgiden büyür.
	if (pow(abs(face.x), 5.0) + pow(abs(face.y), 5.0) > 1.0 || abs(face.y) > max(0.03, power)) {
		discard;
	}
	vec2 p = vec2(face.x * 1.26, -face.y);
	vec3 color = mix(vec3(0.02, 0.17, 0.28), vec3(0.07, 0.42, 0.50), p.y * 0.5 + 0.5);
	// Kum ve yosun.
	float sand = -0.72 + 0.05 * sin(p.x * 4.0);
	color = mix(color, vec3(0.62, 0.46, 0.22), 1.0 - smoothstep(sand - 0.02, sand + 0.02, p.y));
	for (int i = 0; i < 3; i++) {
		float x = -0.95 + 0.85 * float(i) + 0.05 * sin(TIME * 1.3 + p.y * 4.0 + float(i));
		float blade = (1.0 - smoothstep(0.030, 0.055, abs(p.x - x))) * step(sand, p.y) * step(p.y, -0.10 - 0.18 * float(i % 2));
		color = mix(color, vec3(0.05, 0.36, 0.14), blade);
	}
	// Balık sağdan sola yüzer, sonra öteki yandan yeniden girer.
	vec2 at = vec2(1.75 - mod(TIME * 0.42, 3.5), 0.10 + 0.14 * sin(TIME * 0.9));
	vec2 q = p - at;
	float wag = sin(TIME * 7.0) * 0.10;
	vec2 tail = q - vec2(0.36, 0.0);
	float fan = step(-0.02, tail.x) * step(tail.x, 0.20) * (1.0 - smoothstep(0.0, 0.03, abs(tail.y - wag * tail.x * 4.0) - (0.04 + tail.x * 0.85)));
	color = mix(color, vec3(0.90, 0.24, 0.04), fan);
	float body = 1.0 - smoothstep(0.94, 1.02, length(q / vec2(0.37, 0.24)));
	vec3 scales = mix(vec3(1.0, 0.36, 0.05), vec3(1.0, 0.72, 0.30), smoothstep(0.05, -0.20, q.y));
	scales = mix(scales, vec3(1.0, 0.94, 0.84), (1.0 - smoothstep(0.035, 0.050, abs(q.x - 0.06))) + (1.0 - smoothstep(0.030, 0.045, abs(q.x + 0.14))));
	color = mix(color, scales, body);
	color = mix(color, vec3(1.0), disc(q - vec2(-0.24, 0.06), 0.055));
	color = mix(color, vec3(0.02), disc(q - vec2(-0.255, 0.06), 0.028));
	for (int i = 0; i < 4; i++) {
		float n = float(i);
		vec2 bubble = p - vec2(-0.9 + 0.62 * n + 0.05 * sin(TIME * 2.0 + n), -0.9 + mod(TIME * (0.30 + 0.07 * n) + n * 0.5, 2.0));
		float r = 0.035 + 0.012 * n;
		color += vec3(0.35, 0.55, 0.60) * (disc(bubble, r) - 0.75 * disc(bubble, r * 0.72));
	}
	color *= 0.86 + 0.14 * sin(UV.y * 260.0);
	color *= 0.97 + 0.03 * sin(TIME * 43.0);
	color *= 1.0 - 0.45 * dot(face, face) * 0.5;
	ALBEDO = to_paint(mix(vec3(0.85, 0.95, 1.0), color * 1.35, smoothstep(0.2, 1.0, power)));
}
