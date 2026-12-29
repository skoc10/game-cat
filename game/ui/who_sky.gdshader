shader_type canvas_item;
// Ev arkadaşı seçiminin fonu: pastel geçiş, silik puantiye, ağır ağır süzülen kalp, yıldız ve bulutlar.
// İkinci ekranda seçilen kişinin arkasında, takımının renginde, kenarı tırtıklı bir rozet döner.

#include "res://game/nine/motifs.gdshaderinc"

// Tasarımın ölçüsü (piksel): yükseklik 720, en pencereye göre.
uniform vec2 area = vec2(1280.0, 720.0);
uniform vec3 top : source_color = vec3(1.0, 0.890, 0.925);
uniform vec3 bottom : source_color = vec3(0.902, 0.863, 0.984);
// Rozetin ortası, yarıçapı ve görünürlüğü.
uniform vec4 badge = vec4(640.0, 300.0, 236.0, 0.0);
uniform vec3 badge_color : source_color = vec3(1.0, 0.8, 0.86);

vec4 random(vec2 cell) {
	vec4 p = fract(cell.xyxy * vec4(0.1031, 0.1030, 0.0973, 0.1099));
	p += dot(p, p.wzxy + 33.33);
	return fract((p.xxyz + p.yzzw) * p.zywx);
}

float ink(float d, float soft) {
	return clamp(0.5 - d / soft, 0.0, 1.0);
}

// Yukarı süzülen bir kat: her gözde bir kalp, yıldız ya da bulut; bazı gözler boştur.
vec4 drift(vec2 at, float cell, float speed, vec2 radius, float cover, float seed) {
	at.y += TIME * speed;
	vec2 grid = at / cell;
	vec4 chance = random(floor(grid) + seed);
	vec4 more = random(floor(grid) + seed + 71.0);
	if (chance.x > 0.62) {
		return vec4(0.0);
	}
	float size = mix(radius.x, radius.y, chance.y);
	vec2 room = vec2(0.5 - size / cell * 1.5);
	vec2 q = (fract(grid) - 0.5 - (vec2(chance.z, chance.w) - 0.5) * 2.0 * room * 0.8) * cell;
	q.x += sin(TIME * (0.4 + more.x * 0.5) + more.y * TAU) * size * 0.35;
	// Ekranda aşağısı +y; biçimler yukarısı +y diye yazılıdır.
	q.y = -q.y;
	float lean = sin(TIME * (0.5 + more.z * 0.6) + more.w * TAU) * 0.28;
	q = mat2(vec2(cos(lean), -sin(lean)), vec2(sin(lean), cos(lean))) * q / size;
	float d;
	vec3 color;
	if (more.x < 0.42) {
		d = heart(q);
		color = more.y < 0.5 ? vec3(1.0, 0.690, 0.790) : vec3(1.0, 1.0, 1.0);
	} else if (more.x < 0.74) {
		d = star(q, 0.52);
		color = more.y < 0.6 ? vec3(1.0, 0.902, 0.600) : vec3(1.0, 1.0, 1.0);
	} else {
		d = cloud(q / 1.35) * 1.35;
		color = vec3(1.0);
	}
	return vec4(color, ink(d * size, 1.6) * cover);
}

void fragment() {
	vec2 at = UV * area;
	vec3 color = mix(top, bottom, smoothstep(0.0, 1.0, UV.y * 0.85 + UV.x * 0.15));
	// Duvar kâğıdı gibi silik puantiye.
	vec2 dots = at / 46.0;
	dots.x += 0.5 * mod(floor(dots.y), 2.0);
	color = mix(color, vec3(1.0), ink((length(fract(dots) - 0.5) - 0.085) * 46.0, 1.4) * 0.45);
	vec4 far = drift(at, 150.0, 9.0, vec2(9.0, 15.0), 0.55, 3.0);
	color = mix(color, far.rgb, far.a);
	vec4 near = drift(at + vec2(70.0, 0.0), 236.0, 17.0, vec2(17.0, 30.0), 0.80, 19.0);
	color = mix(color, near.rgb, near.a);
	if (badge.w > 0.0) {
		vec2 off = at - badge.xy;
		float turn = atan(off.y, off.x) + TIME * 0.12;
		float edge = badge.z * (1.0 + 0.030 * cos(turn * 18.0));
		float away = length(off);
		float share = badge.w;
		color = mix(color, vec3(0.42, 0.29, 0.37), (1.0 - smoothstep(edge - 6.0, edge + 26.0, away - 4.0)) * 0.10 * share);
		color = mix(color, vec3(1.0, 0.985, 0.990), ink(away - edge, 1.6) * share);
		vec3 face = mix(badge_color, vec3(1.0), 0.30);
		color = mix(color, face, ink(away - edge * 0.925, 1.6) * share);
		color = mix(color, vec3(1.0), ink(abs(away - edge * 0.875) - 1.1, 1.6) * step(0.5, fract(turn / TAU * 60.0)) * 0.8 * share);
	}
	COLOR = vec4(color, 1.0);
}
