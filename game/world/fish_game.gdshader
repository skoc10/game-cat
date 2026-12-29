shader_type spatial;
render_mode unshaded, shadows_disabled;
// Televizyondaki balık yakalama oyunu: üç balık yüzer, pati değen balon içinde yukarı gider. Balıkların yerini
// game/missions/salon/balikekran.gd verir. Ekranın ekseni: x -1.26 ile 1.26, y -1 ile 1 arası.

#define WITHOUT_LAMP
#include "res://game/world/room_light.gdshaderinc"

const int FISH = 3;
/** x, y yeri; z baktığı yön (-1 sol, 1 sağ); w yakalanma payı (0 yüzüyor, 1 gitti) */
uniform vec4 fish[FISH];
uniform vec4 tones[FISH] : source_color;
/** Patinin değdiği yer ve üstünden geçen süre (saniye) */
uniform vec3 ripple = vec3(0.0, 0.0, 9.0);
/** Ekranda yanan küçük kalpler: kaç balık kaldı */
uniform float power : hint_range(0.0, 1.0) = 0.0;

float disc(vec2 p, float r) {
	return 1.0 - smoothstep(r - 0.018, r + 0.018, length(p));
}

float soft(float d, float e) {
	return 1.0 - smoothstep(-e, e, d);
}

void fragment() {
	vec2 face = UV * 2.0 - 1.0;
	if (pow(abs(face.x), 5.0) + pow(abs(face.y), 5.0) > 1.0 || abs(face.y) > max(0.03, power)) {
		discard;
	}
	vec2 p = vec2(face.x * 1.26, -face.y);
	float since = ripple.z;
	float ring = length(p - ripple.xy);
	p += normalize(p - ripple.xy + 0.0001) * sin(ring * 26.0 - since * 20.0) * 0.020 * exp(-since * 3.0) * exp(-ring * 1.6);
	// Şeker renkli deniz: ışık demetleri, kum tepeleri, mercan ve baloncuklar.
	vec3 color = mix(vec3(0.16, 0.42, 0.66), vec3(0.34, 0.76, 0.86), p.y * 0.5 + 0.5);
	color += vec3(0.10, 0.12, 0.10) * smoothstep(0.75, 1.0, sin((p.x + p.y * 0.45) * 5.0 + TIME * 0.25)) * smoothstep(-0.6, 0.9, p.y);
	float dune = -0.74 + 0.07 * sin(p.x * 3.0 + 0.8);
	color = mix(color, vec3(0.98, 0.80, 0.62), soft(p.y - dune, 0.02));
	for (int i = 0; i < 4; i++) {
		float n = float(i);
		float x = -1.02 + 0.68 * n + 0.04 * sin(TIME * 1.2 + p.y * 4.0 + n);
		float high = -0.36 + 0.14 * sin(n * 2.4);
		float blade = soft(abs(p.x - x) - 0.050 * smoothstep(high, high - 0.4, p.y) - 0.012, 0.014) * step(p.y, high) * step(dune - 0.05, p.y);
		color = mix(color, i % 2 == 0 ? vec3(0.96, 0.50, 0.62) : vec3(0.30, 0.68, 0.50), blade);
	}
	for (int i = 0; i < 5; i++) {
		float n = float(i);
		vec2 bubble = p - vec2(-1.0 + 0.5 * n + 0.05 * sin(TIME * 2.0 + n), -1.0 + mod(TIME * (0.26 + 0.06 * n) + n * 0.5, 2.1));
		float r = 0.030 + 0.012 * n;
		color += vec3(0.30, 0.36, 0.36) * (disc(bubble, r) - 0.75 * disc(bubble, r * 0.72));
	}
	for (int i = 0; i < FISH; i++) {
		vec2 q = p - fish[i].xy;
		float gone = fish[i].w;
		if (gone >= 1.0) {
			continue;
		}
		float side = fish[i].z >= 0.0 ? -1.0 : 1.0;
		q.x *= side;
		q /= 1.0 + 0.25 * sin(gone * PI);
		vec3 skin = to_light(tones[i].rgb);
		float wag = sin(TIME * (8.0 + 2.0 * float(i))) * 0.10 * (1.0 - gone);
		vec2 tail = q - vec2(0.30, 0.0);
		float fan = step(-0.02, tail.x) * soft(tail.x - 0.20, 0.02) * soft(abs(tail.y - wag * tail.x * 4.0) - (0.05 + tail.x * 0.80), 0.02);
		color = mix(color, skin * vec3(0.95, 0.62, 0.55), fan);
		float top = soft(length((q - vec2(-0.02, 0.20)) / vec2(0.15, 0.13)) - 1.0, 0.10);
		color = mix(color, skin * vec3(0.95, 0.62, 0.55), top);
		float body = soft(length(q / vec2(0.34, 0.235)) - 1.0, 0.05);
		vec3 scales = mix(skin, vec3(1.0, 0.97, 0.90), smoothstep(-0.02, -0.18, q.y) * 0.75);
		color = mix(color, scales, body);
		// Yüz: iri göz, parıltı, yanak, gülümseme. Yakalanınca gözü şaşkınlıktan büyür.
		float eye = 0.062 * (1.0 + 0.5 * step(0.001, gone));
		color = mix(color, vec3(0.10, 0.06, 0.10), disc(q - vec2(-0.17, 0.045), eye));
		color = mix(color, vec3(1.0), disc(q - vec2(-0.19, 0.068), eye * 0.40));
		color = mix(color, vec3(1.0, 0.45, 0.50), 0.8 * disc((q - vec2(-0.10, -0.055)) * vec2(1.0, 1.5), 0.040));
		// Yakalanan balığı bir balon sarar ve yukarı götürür.
		float shell = length(q) - 0.44;
		float inside = step(0.001, gone);
		color = mix(color, color + vec3(0.14, 0.18, 0.20), inside * soft(shell, 0.02));
		color = mix(color, vec3(0.92, 0.98, 1.0), inside * soft(abs(shell) - 0.012, 0.012));
		color = mix(color, vec3(1.0), inside * 0.8 * disc(q - vec2(-0.20, 0.24), 0.045));
	}
	color += vec3(0.5) * exp(-since * 5.0) * soft(abs(ring - since * 1.4) - 0.015, 0.02);
	color *= 0.93 + 0.07 * sin(UV.y * 260.0);
	color *= 1.0 - 0.12 * dot(face, face);
	ALBEDO = to_paint(mix(vec3(0.85, 0.95, 1.0), color * 1.2, smoothstep(0.2, 1.0, power)));
}
