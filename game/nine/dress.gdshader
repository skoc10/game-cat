shader_type spatial;
// Nine ile Mina'nın kumaşları ve saçları: boya kapları, serpme desenler, örgü, dikiş, kıvrım, saç telleri.
// Köşe renginde kumaşın gölgesi durur; asıl renk köşenin UV2.x'inin gösterdiği boya kabındandır (NineLook doldurur).
// UV2.y cilasıdır: 1 mat kumaş, 2 ıslak gibi parlayan bal, krema ve kiraz.
// Desen UV'ye bağlıdır (UV metre cinsindendir) ve modelle birlikte hareket eder. UV'si PLAIN'den büyük yerler desensizdir.
render_mode cull_disabled;

#include "res://game/world/room_light.gdshaderinc"
#include "res://game/nine/motifs.gdshaderinc"

const float PLAIN = 4.0;

// NineLook içindeki sırayla aynıdır.
// 0: düz, 1: örgü, 2: saç telleri, 3: kalp, 4: çilek, 5: yıldız ve ay, 6: bulut, 7: pati, 8: papatya, 9: çizgi, 10: puantiye,
// 11: havuç, 12: arı, 13: lale, 14: fincan kek, 15: yıldız ve kalp, 16: petek, 17: pötikare, 18: kot, 19: kapitone,
// 20: iki renk çizgili örgü, 21: gökkuşağı örgü, 22: kar taneli örgü
uniform int pattern : hint_range(0, 22) = 0;
// Motiflerin aralığı ve yarıçapı (metre); örgüde ilmeğin eni ve şeridin boyu (kar tanesinde yarıçapı).
uniform float spacing = 0.056;
uniform float size = 0.012;
uniform vec3 motif_1 : source_color = vec3(1.0);
uniform vec3 motif_2 : source_color = vec3(1.0, 0.85, 0.48);
uniform vec3 motif_3 : source_color = vec3(1.0, 0.95, 0.80);
// Boya kapları. 0 numaralı kap yoktur: orada köşenin kendi rengi görünür.
uniform vec3 dye_1 : source_color = vec3(1.0);
uniform vec3 dye_2 : source_color = vec3(1.0);
uniform vec3 dye_3 : source_color = vec3(1.0);
uniform vec3 dye_4 : source_color = vec3(1.0);
// Yakından seçilen hav: 0 ince pamuklu, 1 peluş.
uniform float nap : hint_range(0.0, 1.0) = 0.2;
// Mina'nın pantolonunda diz ve paça kıvrımlarının derinliği (0: yok).
uniform float creases : hint_range(0.0, 1.0) = 0.0;
// Pantolonun yan dikişinin yeri (ön ortadan yay uzaklığı, m), paça dikişinin yüksekliği (m) ve dikişlerin görünürlüğü.
uniform vec3 seam = vec3(0.0);
// Yan dikişin üstündeki şeridin yarı eni (m); 0: şerit yok.
uniform float band = 0.0;
// Boyalı kumaşın ya da saçın en koyu köşe rengi (ışık değeri).
uniform vec3 darkest = vec3(0.32);
// Loş köşede de seçilsin diye çok hafif bir iç ışık.
uniform float glow : hint_range(0.0, 0.3) = 0.07;

varying vec3 tone;

void vertex() {
	float pot = UV2.x;
	tone = pot < 0.5 ? vec3(1.0) : pot < 1.5 ? to_light(dye_1) : pot < 2.5 ? to_light(dye_2) : pot < 3.5 ? to_light(dye_3) : to_light(dye_4);
}

vec4 random(vec2 cell) {
	vec4 p = fract(cell.xyxy * vec4(0.1031, 0.1030, 0.0973, 0.1099));
	p += dot(p, p.wzxy + 33.33);
	return fract((p.xxyz + p.yzzw) * p.zywx);
}

float noise(vec2 at) {
	vec2 cell = floor(at), k = fract(at);
	k = k * k * (3.0 - 2.0 * k);
	return mix(mix(random(cell).x, random(cell + vec2(1.0, 0.0)).x, k.x), mix(random(cell + vec2(0.0, 1.0)).x, random(cell + vec2(1.0, 1.0)).x, k.x), k.y);
}

// Kenarı ekranda tam bir piksel yumuşayan boya; d metre.
float ink(float d, float pixel) {
	return clamp(0.5 - d / pixel, 0.0, 1.0);
}

void lay(inout vec4 under, vec3 color, float cover) {
	under = vec4(mix(under.rgb, color, cover), max(under.a, cover));
}

// Şaşırtmalı dizilmiş motifler: rgb renk, a örtme payı.
vec4 motifs(vec2 at, float pixel) {
	vec2 grid = at / vec2(spacing, spacing * 0.84);
	float row = floor(grid.y);
	grid.x += 0.5 * mod(row, 2.0);
	vec2 id = vec2(floor(grid.x), row);
	vec2 q = (fract(grid) - 0.5) * vec2(spacing, spacing * 0.84) / size;
	float other = mod(id.x + floor(row * 0.5), 2.0);
	float lean = (other - 0.5) * 0.5;
	if (pattern == 10) {
		return vec4(to_light(motif_1), ink((length(q) - 1.0) * size, pixel));
	}
	q = mat2(vec2(cos(lean), -sin(lean)), vec2(sin(lean), cos(lean))) * q;
	vec4 made = vec4(to_light(motif_1), 0.0);
	// Aralara serpilen minik noktaya uzaklık (motif yarıçapı cinsinden).
	float speck = length((fract(grid + vec2(0.5, 0.0)) - 0.5) * vec2(spacing, spacing * 0.84)) / size;
	if (pattern == 3) {
		vec3 color = other > 0.5 ? to_light(motif_2) : to_light(motif_1);
		float scale = other > 0.5 ? 0.72 : 1.0;
		made = vec4(color, ink(heart(q / scale) * scale * size, pixel));
	} else if (pattern == 4) {
		lay(made, to_light(motif_1), ink(berry(q) * size, pixel));
		// Çekirdekler.
		vec2 seed = (q + vec2(0.0, 0.10)) / vec2(0.44, 0.36);
		seed.x += 0.5 * mod(floor(seed.y), 2.0);
		vec2 off = (fract(seed) - 0.5) * vec2(0.44, 0.36) / vec2(0.8, 1.2);
		made.rgb = mix(made.rgb, to_light(motif_3), ink((length(off) - 0.060) * size, pixel) * ink((berry(q) + 0.16) * size, pixel) * step(q.y, 0.42));
		lay(made, to_light(motif_2), ink(star((q - vec2(0.0, 0.66)) * vec2(1.45, 2.3), 0.42) * 0.45 * size, pixel));
		lay(made, to_light(motif_2), ink(max(abs(q.x) - 0.055, abs(q.y - 0.88) - 0.16) * size, pixel));
	} else if (pattern == 5) {
		if (other > 0.5) {
			float moon = max(length(q) - 0.88, 0.76 - length(q - vec2(0.42, 0.16)));
			made = vec4(to_light(motif_2), ink(moon * size, pixel));
		} else {
			made = vec4(to_light(motif_1), ink(star(q, 0.50) * size, pixel));
		}
		// Aralarda iğne ucu yıldızlar.
		lay(made, to_light(motif_3), ink((speck - 0.17) * size, pixel));
	} else if (pattern == 6) {
		if (other > 0.5) {
			made = vec4(to_light(motif_2), ink(star(q / 0.52, 0.50) * 0.52 * size, pixel));
		} else {
			made = vec4(to_light(motif_1), ink(cloud(q) * size, pixel));
			// Uyuyan yüz.
			vec2 face = vec2(abs(q.x + 0.02) - 0.24, q.y + 0.10);
			float eye = max(abs(length(face) - 0.10) - 0.026, face.y);
			made.rgb = mix(made.rgb, to_light(motif_3), ink(eye * size, pixel));
		}
	} else if (pattern == 7) {
		made = vec4(other > 0.5 ? to_light(motif_2) : to_light(motif_1), ink(paw(q) * size, pixel));
	} else if (pattern == 8) {
		lay(made, to_light(motif_1), ink(petals(q) * size, pixel));
		lay(made, to_light(motif_2), ink((length(q) - 0.29) * size, pixel));
		lay(made, to_light(motif_3), ink((speck - 0.20) * size, pixel));
	} else if (pattern == 11) {
		lay(made, to_light(motif_2), ink(carrot_top(q) * size, pixel));
		lay(made, to_light(motif_1), ink(carrot(q) * size, pixel));
		// Üstündeki kısa çizgiler.
		float ticks = min(line(q, vec2(-0.32, 0.12), vec2(-0.12, 0.12)), min(line(q, vec2(0.10, -0.12), vec2(0.28, -0.12)), line(q, vec2(-0.18, -0.36), vec2(-0.04, -0.36))));
		made.rgb = mix(made.rgb, to_light(motif_3), ink((ticks - 0.045) * size, pixel));
		lay(made, to_light(motif_1), ink((speck - 0.13) * size, pixel));
	} else if (pattern == 12) {
		// Bir sağa, bir sola uçan tombul arı.
		q.x *= other > 0.5 ? -1.0 : 1.0;
		lay(made, to_light(motif_3), ink(min(length((q - vec2(-0.20, 0.52)) / vec2(0.78, 1.0)) - 0.36, length((q - vec2(0.22, 0.56)) / vec2(0.78, 1.0)) - 0.30) * size, pixel));
		float body = line(q, vec2(-0.30, -0.10), vec2(0.30, -0.10)) - 0.46;
		lay(made, to_light(motif_1), ink(body * size, pixel));
		float dark = min(abs(q.x + 0.42), abs(q.x + 0.06)) - 0.10;
		dark = min(dark, length(q - vec2(0.44, 0.00)) - 0.085);
		made.rgb = mix(made.rgb, to_light(motif_2), ink(max(dark, body) * size, pixel));
		lay(made, to_light(motif_2), ink((line(q, vec2(-0.80, -0.12), vec2(-0.92, -0.12)) - 0.06) * size, pixel));
		lay(made, to_light(motif_1), ink((speck - 0.13) * size, pixel));
	} else if (pattern == 13) {
		lay(made, to_light(motif_3), ink(tulip_leaf(q) * size, pixel));
		lay(made, other > 0.5 ? to_light(motif_2) : to_light(motif_1), ink(tulip(q) * size, pixel));
	} else if (pattern == 14) {
		vec3 paper = other > 0.5 ? to_light(motif_2) : to_light(motif_1);
		lay(made, paper * (0.90 + 0.10 * step(0.5, fract(q.x * 4.2))), ink(cake_cup(q) * size, pixel));
		lay(made, other > 0.5 ? to_light(motif_1) : to_light(motif_2), ink(cake_cream(q) * size, pixel));
		lay(made, to_light(motif_3), ink((length(q - vec2(0.02, 0.84)) - 0.15) * size, pixel));
		lay(made, to_light(motif_3), ink((speck - 0.13) * size, pixel));
	} else if (pattern == 15) {
		made = other > 0.5 ? vec4(to_light(motif_2), ink(heart(q / 0.78) * 0.78 * size, pixel)) : vec4(to_light(motif_1), ink(star(q, 0.50) * size, pixel));
		lay(made, to_light(motif_3), ink((speck - 0.17) * size, pixel));
	}
	return made;
}

// Bal peteği: gözlerin arasındaki mum duvar, gözlerin bir kısmı balla dolu. size gözün yarı enidir.
vec4 comb(vec2 at, float pixel) {
	const vec2 step_one = vec2(1.0, 1.7320508);
	vec2 p = at / spacing;
	vec2 one = floor(p / step_one) + 0.5, two = floor((p - step_one * 0.5) / step_one) + 1.0;
	vec2 a = p - one * step_one, b = p - two * step_one;
	bool first = dot(a, a) < dot(b, b);
	float cell = hexagon((first ? a : b) * spacing, size * 0.80) - size * 0.20;
	float full = random(first ? one : two + 0.37).x;
	vec4 made = vec4(to_light(motif_1), ink(-cell, pixel));
	lay(made, to_light(motif_2), ink(cell, pixel) * step(0.66, full));
	return made;
}

// Pötikare: enine ve boyuna iki saydam şerit, kesiştikleri yerde koyulaşır.
float gingham(vec2 at, float pixel) {
	vec2 far = (abs(fract(at / spacing) - 0.5) - 0.25) * spacing;
	return 0.46 * (ink(far.x, pixel) + ink(far.y, pixel));
}

// Kapitone: baklava dilimli dikiş, dilimlerin içi yastık gibi kabarır. x kabarıklık, y dikiş ipi.
vec2 padded(vec2 at, float pixel) {
	vec2 cell = abs(fract(vec2(at.x + at.y, at.x - at.y) / spacing) - 0.5);
	float far = (0.5 - max(cell.x, cell.y)) * spacing * 0.7071;
	float along = min(cell.x, cell.y) * spacing * 0.7071;
	float dash = (abs(fract(along / 0.0085) - 0.5) - 0.30) * 0.0085;
	return vec2(sqrt(clamp(far / (0.35 * spacing), 0.0, 1.0)), ink(max(far - 0.0009, dash), pixel));
}

// Düz örgü: her ilmek iki yatık bacaktan oluşan bir "V". x yükseklik, y ilmek sırasının yeri (metre); renkler sırayı izler.
vec2 knit(vec2 at) {
	vec2 grid = at / (spacing * vec2(1.0, 0.76));
	float side = abs(fract(grid.x) - 0.5) * 2.0;
	float along = grid.y - side * 0.75;
	return vec2(smoothstep(0.0, 0.75, sin(3.1416 * side)) * smoothstep(0.0, 0.70, sin(3.1416 * fract(along))), along * spacing * 0.76);
}

// Örgüye işlenen renk: iki renk şerit, altı renk gökkuşağı ya da kar taneleri. at.y ilmek sırasının yeridir.
vec4 knitted(vec2 at, float pixel) {
	if (pattern == 20) {
		return vec4(to_light(motif_1), ink((abs(fract(at.y / size * 0.5) - 0.5) - 0.25) * 2.0 * size, pixel));
	}
	if (pattern == 21) {
		// Işık değerleridir (doğrusal); to_light yalnızca malzemeden gelen renkler içindir.
		const vec3 bow[6] = { vec3(1.000, 0.367, 0.477), vec3(1.000, 0.562, 0.330), vec3(1.000, 0.828, 0.330), vec3(0.393, 0.817, 0.499), vec3(0.367, 0.665, 1.000), vec3(0.595, 0.470, 0.966) };
		float turn = -at.y / size - 0.5;
		int now = int(mod(floor(turn), 6.0));
		return vec4(mix(bow[now], bow[(now + 1) % 6], clamp((fract(turn) - 0.5) * size / pixel + 0.5, 0.0, 1.0)), 1.0);
	}
	// Şaşırtmalı iri kar taneleri, aralarında tek ilmeklik kar.
	vec2 room = vec2(size * 2.9, size * 2.55);
	vec2 grid = at / room;
	grid.x += 0.5 * mod(floor(grid.y), 2.0);
	vec4 made = vec4(to_light(motif_1), ink(flake((fract(grid) - 0.5) * room / size) * size, pixel));
	lay(made, to_light(motif_2), ink(length((fract(grid + vec2(0.5, 0.0)) - 0.5) * room) - size * 0.17, pixel));
	return made;
}

// Taranmış teller: x tellere dik, y tel boyunca.
float strands(vec2 at) {
	at.x += 0.0012 * sin(at.y * 60.0 + at.x * 35.0);
	return 0.62 * noise(at / vec2(0.0042, 0.110)) + 0.38 * noise(at / vec2(0.0016, 0.060) + 7.0);
}

// Diz arkasında, paçada ve kalçada birkaç yumuşak kıvrım: (yer, yükseklik, eğim) ve (boy, en, derinlik).
float folds(vec2 at) {
	const vec3 spot[8] = { vec3(0.050, -0.435, 0.30), vec3(0.120, -0.462, -0.26), vec3(0.215, -0.448, 0.16), vec3(0.040, -0.640, 0.34),
			vec3(0.128, -0.668, -0.22), vec3(0.230, -0.650, 0.24), vec3(0.075, -0.235, -0.55), vec3(0.170, -0.560, 0.40) };
	const vec3 form[8] = { vec3(0.042, 0.0080, 1.0), vec3(0.046, 0.0090, 0.9), vec3(0.055, 0.0095, 0.8), vec3(0.036, 0.0080, 0.9),
			vec3(0.045, 0.0090, 1.0), vec3(0.050, 0.0090, 0.8), vec3(0.036, 0.0085, 0.5), vec3(0.030, 0.0080, 0.6) };
	at.x = abs(at.x);
	float deep = 0.0;
	for (int i = 0; i < 8; i++) {
		vec2 q = at - spot[i].xy;
		float across = (q.y - spot[i].z * q.x) / form[i].y;
		float along = q.x / form[i].x;
		deep += form[i].z * exp(-across * across - along * along);
	}
	return deep;
}

// Yükseklik farkından yüzey yönü; kabartıya üçgen harcanmaz.
vec3 emboss(vec3 spot, vec3 normal, float height, float depth) {
	vec3 across = dFdx(spot), down = dFdy(spot);
	vec3 r1 = cross(down, normal), r2 = cross(normal, across);
	float area = dot(across, r1);
	if (abs(area) < 1e-12) {
		return normal;
	}
	vec3 slope = sign(area) * (dFdx(height) * r1 + dFdy(height) * r2) * depth;
	// Üçgenin kıyısına düşen pikselde türev şişer; yüzey en çok 50 derece yatar, yoksa kara benekler oynaşır.
	slope *= min(1.0, 1.2 * abs(area) / max(length(slope), 1e-20));
	return normalize(abs(area) * normal - slope);
}

void fragment() {
	// Üçgenin kıyısındaki pikselde köşe rengi dışarı taşıp kararır, kara benek olur; en koyu gölgede durdurulur.
	// Gözler gibi kendi rengindeki küçük parçalara dokunulmaz.
	vec3 shade = UV2.x > 0.5 || pattern == 2 ? max(COLOR.rgb, darkest) : COLOR.rgb;
	vec3 color = shade * tone;
	// Kumaş kendi üstüne katlanınca ters dönen minik yüzler koyu leke gibi durmasın; ışığı köşelerin yönünden alsın.
	if (!FRONT_FACING && dot(NORMAL, VIEW) < 0.0) {
		NORMAL = -NORMAL;
	}
	float gloss = clamp(UV2.y - 1.0, 0.0, 1.0);
	ROUGHNESS = mix(0.95, 0.20, gloss);
	SPECULAR = mix(0.25, 0.55, gloss);
	if (UV.x < PLAIN) {
		// Aktarırken v ters döner; burada yukarısı yeniden artıdır.
		vec2 at = vec2(UV.x, 1.0 - UV.y);
		vec2 step_x = dFdx(UV), step_y = dFdy(UV);
		float pixel = max(sqrt(max(dot(step_x, step_x), dot(step_y, step_y))), 1e-6);
		float height = 0.0;
		if (pattern == 1 || pattern > 19) {
			float near = 1.0 - smoothstep(spacing * 0.075, spacing * 0.30, pixel);
			vec2 loop = knit(at);
			if (pattern > 19) {
				vec4 worked = knitted(vec2(at.x, mix(at.y - spacing * 0.28, loop.y, near)), pixel);
				color = mix(color, shade * worked.rgb, worked.a);
			}
			color *= mix(0.92, mix(0.72, 1.05, loop.x), near);
			height = 0.080 * spacing * near * loop.x;
		} else if (pattern == 2) {
			float near = 1.0 - smoothstep(0.0005, 0.0022, pixel);
			height = strands(at);
			color *= mix(1.0, mix(0.80, 1.10, height), near);
			height *= 0.0016 * near;
			ROUGHNESS = 0.72;
			SPECULAR = 0.35;
		} else {
			if (creases > 0.0) {
				float deep = folds(at) * creases;
				color *= 1.0 - 0.10 * deep;
				height -= 0.0042 * deep;
			}
			// Uzakta motifler titreşmesin diye desen zemine karışır.
			float seen = 1.0 - smoothstep(size * 0.45, size * 1.6, pixel);
			if (pattern == 9) {
				float line = abs(fract(at.x / spacing) - 0.5) * spacing;
				color = mix(color, shade * to_light(motif_1), mix(2.0 * size / spacing, ink(line - size, pixel), seen));
			} else if (pattern == 16) {
				vec4 print = comb(at, pixel);
				color = mix(color, shade * print.rgb, print.a * seen);
			} else if (pattern == 17) {
				color = mix(color, shade * to_light(motif_1), mix(0.46, gingham(at, pixel), seen));
			} else if (pattern == 18) {
				// Kot: ince çapraz dokuma ve yıkanmış, yer yer açılmış renk.
				float twill = abs(fract((at.x + at.y) / spacing) - 0.5) * 2.0;
				float close = 1.0 - smoothstep(spacing * 0.18, spacing * 0.55, pixel);
				color = mix(color, shade * to_light(motif_1), clamp(0.42 * noise(at / 0.045) + 0.30 * noise(at / 0.013) - 0.20, 0.0, 1.0) + 0.24 * (twill - 0.5) * close);
				height += 0.10 * spacing * twill * close;
			} else if (pattern == 19) {
				vec2 pad = padded(at, pixel);
				float close = 1.0 - smoothstep(spacing * 0.10, spacing * 0.35, pixel);
				color *= mix(0.93, mix(0.80, 1.03, pad.x), close);
				color = mix(color, shade * to_light(motif_1), pad.y * (1.0 - smoothstep(0.0010, 0.0040, pixel)));
				height += 0.055 * spacing * pad.x * close;
			} else if (pattern > 2) {
				vec4 print = motifs(at, pixel);
				color = mix(color, shade * print.rgb, print.a * mix(0.35, 1.0, seen));
			}
			if (seam.z > 0.0) {
				float beside = abs(at.x) - seam.x;
				color = mix(color, shade * to_light(dye_4), ink(abs(beside) - band, pixel) * step(0.0005, band));
				// Dikişler: yan çizginin iki yanında ve paçanın üstünde.
				float line = abs(abs(beside) - band - 0.0045) - 0.00085;
				float dash = (abs(fract(at.y / 0.0118) - 0.5) - 0.28) * 0.0118;
				float hem = abs(at.y - seam.y) - 0.00085;
				float dash_hem = (abs(fract(at.x / 0.0118) - 0.5) - 0.28) * 0.0118;
				float thread = max(ink(max(line, dash), pixel), ink(max(hem, dash_hem), pixel)) * (1.0 - smoothstep(0.0010, 0.0040, pixel));
				color = mix(color, shade * to_light(dye_4), thread * seam.z);
				height += 0.0004 * thread * seam.z;
			}
			// Hav: ince pamukluda belli belirsiz, peluşta tutam tutam.
			float grain = mix(0.0024, 0.0060, nap);
			float fuzz = noise(at / grain) * 0.6 + noise(at / grain * 2.3 + 5.0) * 0.4;
			float close = 1.0 - smoothstep(grain * 0.25, grain * 0.9, pixel);
			color *= 1.0 + (fuzz - 0.5) * mix(0.07, 0.22, nap) * close;
			height += fuzz * mix(0.00016, 0.0011, nap) * close;
		}
		NORMAL = emboss(VERTEX, NORMAL, height, 1.0);
	}
	ALBEDO = to_paint(color);
	EMISSION = to_paint(color * glow);
	TAKE_ROOM_LIGHT(VERTEX, NORMAL, VIEW)
}
