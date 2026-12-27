shader_type spatial;
// Nine'nin kumaşları ve saçı: elbisenin serpme çiçekleri, şalın örgüsü, saçın telleri.
// Renk köşelerden gelir, desen UV'ye bağlıdır (UV metre cinsindendir) ve modelle birlikte hareket eder.
// UV'si PLAIN'den büyük yerler (etek bandı, şalın kenarı) düz boyanır.
render_mode cull_disabled;

#define WITHOUT_LAMP
#include "res://game/world/room_light.gdshaderinc"

const float PLAIN = 4.0;

// 0: çiçekli basma, 1: örgü, 2: saç telleri, 3: düz kumaş
uniform int pattern : hint_range(0, 3) = 0;
uniform vec3 petal_color : source_color = vec3(0.99, 0.95, 0.90);
uniform vec3 rose_color : source_color = vec3(0.90, 0.56, 0.64);
uniform vec3 heart_color : source_color = vec3(0.95, 0.76, 0.32);
uniform vec3 leaf_color : source_color = vec3(0.40, 0.44, 0.66);
// Loş köşede de seçilsin diye çok hafif bir iç ışık.
uniform float glow : hint_range(0.0, 0.3) = 0.07;

vec4 random(vec2 cell) {
	vec4 p = fract(cell.xyxy * vec4(0.1031, 0.1030, 0.0973, 0.1099));
	p += dot(p, p.wzxy + 33.33);
	return fract((p.xxyz + p.yzzw) * p.zywx);
}

// Bir katman serpme çiçek: rgb renk, a örtme payı.
vec4 flowers(vec2 at, float cell, float size, float blur, float seed) {
	vec4 made = vec4(0.0);
	vec2 grid = at / cell;
	grid.x += 0.5 * mod(floor(grid.y), 2.0);
	vec2 home = floor(grid);
	for (int y = -1; y <= 1; y++) {
		for (int x = -1; x <= 1; x++) {
			vec2 id = home + vec2(float(x), float(y));
			// Şaşırtmalı sıralarda komşu satır yarım hücre kayar.
			float slide = 0.5 * (mod(id.y, 2.0) - mod(home.y, 2.0));
			vec4 dice = random(id + seed);
			vec2 away = (grid - id - 0.5 + vec2(slide, 0.0) - (dice.xy - 0.5) * 0.34) * cell;
			float turn = atan(away.y, away.x) + dice.z * 6.2832;
			float far = length(away);
			float scale = size * (0.88 + 0.24 * dice.w);
			float leaf = far - scale * (0.72 + 0.62 * pow(abs(cos(turn * 1.5 + 0.6)), 6.0));
			float petal = far - scale * (0.70 + 0.30 * abs(cos(turn * 2.5)));
			float heart = far - scale * 0.27;
			vec3 color = mix(to_light(petal_color), to_light(rose_color), step(0.62, dice.w) + 0.55 * smoothstep(0.62, 0.20, far / scale) * step(dice.w, 0.62));
			vec4 here = vec4(to_light(leaf_color), 1.0 - smoothstep(-blur, blur, leaf));
			here = mix(here, vec4(color, 1.0), 1.0 - smoothstep(-blur, blur, petal));
			here = mix(here, vec4(to_light(heart_color), 1.0), 1.0 - smoothstep(-blur, blur, heart));
			made = mix(made, here, here.a);
		}
	}
	return made;
}

// Düz örgü: her ilmek iki yatık bacaktan oluşan bir "V". Yüksekliği verir.
float knit(vec2 at) {
	vec2 grid = at / vec2(0.0165, 0.0125);
	float side = abs(fract(grid.x) - 0.5) * 2.0;
	float along = fract(grid.y - side * 0.75);
	return smoothstep(0.0, 0.75, sin(3.1416 * side)) * smoothstep(0.0, 0.70, sin(3.1416 * along));
}

float noise(vec2 at) {
	vec2 cell = floor(at), k = fract(at);
	k = k * k * (3.0 - 2.0 * k);
	return mix(mix(random(cell).x, random(cell + vec2(1.0, 0.0)).x, k.x), mix(random(cell + vec2(0.0, 1.0)).x, random(cell + vec2(1.0, 1.0)).x, k.x), k.y);
}

// Taranmış teller: x tellere dik, y tel boyunca.
float strands(vec2 at) {
	at.x += 0.0012 * sin(at.y * 60.0 + at.x * 35.0);
	return 0.62 * noise(at / vec2(0.0042, 0.110)) + 0.38 * noise(at / vec2(0.0016, 0.060) + 7.0);
}

// Yükseklik farkından yüzey yönü; kabartıya üçgen harcanmaz.
vec3 emboss(vec3 spot, vec3 normal, float height, float depth) {
	vec3 across = dFdx(spot), down = dFdy(spot);
	vec3 r1 = cross(down, normal), r2 = cross(normal, across);
	float size = dot(across, r1);
	if (abs(size) < 1e-12) {
		return normal;
	}
	vec3 slope = sign(size) * (dFdx(height) * r1 + dFdy(height) * r2);
	return normalize(abs(size) * normal - slope * depth);
}

void fragment() {
	vec3 color = COLOR.rgb;
	// Kumaş kendi üstüne katlanınca ters dönen minik yüzler koyu leke gibi durmasın; ışığı köşelerin yönünden alsın.
	if (!FRONT_FACING && dot(NORMAL, VIEW) < 0.0) {
		NORMAL = -NORMAL;
	}
	ROUGHNESS = 0.95;
	SPECULAR = 0.25;
	if (UV.x < PLAIN) {
		vec2 step_x = dFdx(UV), step_y = dFdy(UV);
		float pixel = sqrt(max(dot(step_x, step_x), dot(step_y, step_y)));
		if (pattern == 0) {
			float blur = max(pixel * 0.75, 0.0004);
			vec4 big = flowers(UV, 0.062, 0.0125, blur, 0.0);
			vec4 small = flowers(UV + 0.031, 0.062, 0.0048, blur, 17.0);
			// Uzakta çiçekler titreşmesin diye desen zemine karışır.
			float near = 1.0 - smoothstep(0.004, 0.014, pixel);
			color = mix(color, small.rgb, small.a * 0.85 * near);
			color = mix(color, big.rgb, big.a * near);
		} else if (pattern == 1) {
			float near = 1.0 - smoothstep(0.0012, 0.0050, pixel);
			float height = knit(UV);
			color *= mix(0.92, mix(0.70, 1.06, height), near);
			NORMAL = emboss(VERTEX, NORMAL, height, 0.0013 * near);
		} else if (pattern == 2) {
			float near = 1.0 - smoothstep(0.0005, 0.0022, pixel);
			float height = strands(UV);
			color *= mix(1.0, mix(0.80, 1.10, height), near);
			NORMAL = emboss(VERTEX, NORMAL, height, 0.0016 * near);
			ROUGHNESS = 0.72;
			SPECULAR = 0.35;
		}
	}
	ALBEDO = to_paint(color);
	EMISSION = to_paint(color * glow);
	TAKE_ROOM_LIGHT(VERTEX, NORMAL, VIEW)
}
