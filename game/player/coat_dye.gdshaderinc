// Kawaii tüylerin boyası: gökkuşağı, galaksi, panda, inek, bulut, şeker, kurabiye, iki renk geçiş.
//
// Aynadaki gövde (coat.gdshader) ile oyuncunun önündeki pati (fur.gdshader) aynı işlevi çağırır, renkleri hiç ayrılmaz.
// Desen, noktanın gövdenin dinlenme duruşundaki yerinden hesaplanır; pati kendini sağ ya da sol ön ayağın yerine koyar.

/** 0 yok, 1 gökkuşağı, 2 galaksi, 3 panda, 4 inek, 5 bulut, 6 şeker serpme, 7 kurabiye, 8 iki renk geçiş */
uniform int dye = 0;
uniform vec3 dye_a : source_color = vec3(1.0);
uniform vec3 dye_b : source_color = vec3(1.0);
uniform vec3 dye_c : source_color = vec3(1.0);

// Gürültünün ızgarası gövdenin eksenleriyle çakışırsa lekelerin kenarı cetvelle çizilmiş gibi durur; ızgara eğik tutulur.
const mat3 TILT = mat3(vec3(0.00, 0.80, 0.60), vec3(-0.80, 0.36, -0.48), vec3(-0.60, -0.48, 0.64));

vec3 hash3(vec3 p) {
	p = fract(p * vec3(0.1031, 0.1030, 0.0973));
	p += dot(p, p.yxz + 33.33);
	return fract((p.xxy + p.yxx) * p.zyx);
}

float value_noise(vec3 p) {
	vec3 cell = floor(p);
	vec3 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	float low = mix(mix(hash3(cell).x, hash3(cell + vec3(1, 0, 0)).x, f.x),
			mix(hash3(cell + vec3(0, 1, 0)).x, hash3(cell + vec3(1, 1, 0)).x, f.x), f.y);
	float high = mix(mix(hash3(cell + vec3(0, 0, 1)).x, hash3(cell + vec3(1, 0, 1)).x, f.x),
			mix(hash3(cell + vec3(0, 1, 1)).x, hash3(cell + vec3(1, 1, 1)).x, f.x), f.y);
	return mix(low, high, f.z);
}

/** Şeker renkleri sırayla: pembe, şeftali, limon, nane, gök, lavanta. Renkler ışık değeridir. */
vec3 candy(float at) {
	const vec3 COLORS[6] = {vec3(1.00, 0.27, 0.43), vec3(1.00, 0.47, 0.22), vec3(1.00, 0.76, 0.22), vec3(0.32, 0.76, 0.46), vec3(0.24, 0.58, 0.98), vec3(0.52, 0.36, 0.94)};
	at = mod(at, 6.0);
	int i = int(at);
	return mix(COLORS[i], COLORS[(i + 1) % 6], smoothstep(0.30, 0.70, fract(at)));
}

/** Uzaya serpilmiş yuvarlak lekeler: (içinde kalma payı, lekenin rastgele sayısı). size gözün payı olarak yarıçap. */
vec2 scattered(vec3 at, float size, float soft) {
	vec3 corner = floor(at - 0.5);
	vec2 best = vec2(0.0);
	for (int i = 0; i < 8; i++) {
		vec3 cell = corner + vec3(float(i & 1), float((i >> 1) & 1), float(i >> 2));
		vec3 random = hash3(cell + 17.0);
		vec3 more = hash3(cell + 71.0);
		float far = length(at - (cell + 0.5 + (random - 0.5) * 0.5)) / (size * mix(0.65, 1.0, more.x));
		float share = smoothstep(1.0 + soft, 1.0 - soft, far);
		best = share > best.x ? vec2(share, more.y) : best;
	}
	return best;
}

/**
 * Boyalı tüyün rengi (rgb) ve kendi ışığı (a). at dinlenme yeri; head, ear, tail bölge payları; ragged kıl kıl kenar
 * payı (-0.5..0.5). color boyasız renk.
 */
vec4 dyed_coat(vec3 color, vec3 at, float head, float ear, float tail, float ragged) {
	if (dye == 1) {
		return vec4(candy(at.z * 16.0 + (0.30 - at.y) * 11.0 + ragged * 0.5 + 33.3), 0.0);
	}
	if (dye == 2) {
		vec3 tilted = TILT * at;
		float cloud = value_noise(tilted * 21.0 + 5.0) * 0.65 + value_noise(tilted * 47.0) * 0.35;
		float mist = value_noise(tilted * 15.0 + 40.0);
		color = mix(to_light(dye_a), to_light(dye_b), smoothstep(0.42, 0.72, cloud + ragged * 0.10));
		color = mix(color, to_light(dye_c), smoothstep(0.50, 0.80, mist + ragged * 0.10) * 0.8);
		vec2 star = scattered(at * 78.0, 0.20, 0.20);
		star.x *= step(0.42, star.y);
		float dust = step(0.985, hash3(floor(at * 620.0)).y);
		float blink = 0.72 + 0.28 * sin(TIME * (1.0 + star.y * 1.6) + star.y * 40.0);
		return vec4(mix(color, vec3(1.0, 0.90, 0.72), max(star.x, dust * 0.7)), star.x * blink * 0.55 + dust * 0.16);
	}
	if (dye == 3) {
		vec3 h = at - vec3(0.0, 0.256, -0.190);
		vec2 patch_at = vec2(abs(h.x) - 0.0345, h.y + 0.0108);
		patch_at = vec2(patch_at.x * 0.90 + patch_at.y * 0.44, patch_at.y * 0.90 - patch_at.x * 0.44);
		float dark = h.z < 0.0 ? (1.0 - length(patch_at / vec2(0.0218, 0.0292))) * 0.020 : -0.02;
		dark = mix(-0.02, dark, head);
		dark = max(dark, (ear - 0.55) * 0.05);
		// Omuzları saran kuşak ön bacaklara iner, dirseğin arkasında karna taşmaz; arka bacaklar kalçaya kadar koyudur.
		float band = 0.030 - abs(at.z + 0.088 + max(at.y - 0.12, 0.0) * 0.22);
		float legs = max(min((at.z < -0.088 ? 0.118 : 0.090) - at.y, -0.030 - at.z), min(0.104 - at.y, at.z - 0.050));
		dark = max(dark, mix(max(band, legs), -0.02, max(smoothstep(0.15, 0.45, head), tail)));
		return vec4(mix(to_light(dye_a), to_light(dye_b), smoothstep(-0.0015, 0.0015, dark + ragged * 0.006)), 0.0);
	}
	if (dye == 4) {
		// Sağla sol ayrıdır, lekeler iri ve yuvarlaktır; kaydırma sayıları sol gözün çevresine bir leke düşürür.
		vec3 tilted = TILT * at;
		float blot = value_noise(tilted * 17.0 + vec3(55.0, 2.0, 27.0)) + (value_noise(tilted * 46.0) - 0.5) * 0.12;
		return vec4(mix(to_light(dye_a), to_light(dye_b), smoothstep(0.565, 0.605, blot + ragged * 0.05)), 0.0);
	}
	if (dye == 5) {
		// Bulutun içi doludur, kenarı yuvarlak topaklardan oluşur; topaklar dışa doğru küçülüp yok olur, gökyüzü görünür.
		vec3 tilted = TILT * at;
		float crowd = value_noise(tilted * 17.0 + 4.0);
		float puff = max(scattered(tilted * 40.0, 0.05 + 0.65 * smoothstep(0.40, 0.56, crowd), 0.25).x, smoothstep(0.52, 0.60, crowd)) + ragged * 0.12;
		color = mix(to_light(dye_a), to_light(dye_c), smoothstep(0.02, 0.30, puff) * 0.7);
		return vec4(mix(color, to_light(dye_b), smoothstep(0.42, 0.58, puff)), 0.0);
	}
	if (dye == 6) {
		vec2 sweet = scattered(at * 62.0, 0.31, 0.12);
		// Pembenin üstünde pembe serpme seçilmez; sıra limondan lavantaya gider, arada beyaz da vardır.
		return vec4(mix(to_light(dye_a), sweet.y < 0.3 ? vec3(1.0) : candy(1.5 + sweet.y * 4.0), sweet.x), 0.0);
	}
	if (dye == 7) {
		vec2 chip = scattered(at * 44.0, 0.34, 0.07);
		float toasted = value_noise(at * 34.0);
		color = mix(to_light(dye_a), to_light(dye_c), smoothstep(0.35, 0.80, toasted) * 0.7);
		return vec4(mix(color, to_light(dye_b), chip.x), 0.0);
	}
	if (dye == 8) {
		// Sırtta bir renk, aşağıya ve kuyruğun ucuna doğru öteki.
		float low = smoothstep(0.150, 0.055, at.y + ragged * 0.018 + (value_noise(at * 38.0) - 0.5) * 0.022);
		low = mix(low, smoothstep(0.290, 0.390, at.z + ragged * 0.02), tail);
		low = mix(low, smoothstep(0.020, 0.075, at.y - 0.256) * ear, head);
		color = mix(to_light(dye_a), to_light(dye_c), smoothstep(0.0, 0.55, low));
		return vec4(mix(color, to_light(dye_b), smoothstep(0.45, 1.0, low)), 0.0);
	}
	return vec4(color, 0.0);
}
