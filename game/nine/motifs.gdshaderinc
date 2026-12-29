// Sevimli desenler: 1 yarıçaplı biçimin kenarına uzaklık, içerisi eksi, yukarısı +y.
// Kumaşlarda (dress.gdshader) ve ev arkadaşı seçiminin göğünde (who_sky.gdshader) kullanılır.

float star(vec2 p, float inner) {
	const vec2 k1 = vec2(0.809017, -0.587785), k2 = vec2(-0.809017, -0.587785);
	p.x = abs(p.x);
	p -= 2.0 * max(dot(k1, p), 0.0) * k1;
	p -= 2.0 * max(dot(k2, p), 0.0) * k2;
	p.x = abs(p.x);
	p.y -= 0.84;
	vec2 side = inner * vec2(0.587785, 0.809017) - vec2(0.0, 1.0);
	float along = clamp(dot(p, side) / dot(side, side), 0.0, 0.84);
	return length(p - side * along) * sign(p.y * side.x - p.x * side.y) - 0.14;
}

float heart(vec2 p) {
	p = vec2(abs(p.x), p.y + 0.86) * 0.62;
	if (p.y + p.x > 1.0) {
		return (length(p - vec2(0.25, 0.75)) - 0.3536) / 0.62 - 0.06;
	}
	vec2 a = p - vec2(0.0, 1.0), b = p - 0.5 * max(p.x + p.y, 0.0);
	return sqrt(min(dot(a, a), dot(b, b))) * sign(p.x - p.y) / 0.62 - 0.06;
}

float cloud(vec2 p) {
	float d = min(length(p - vec2(-0.62, -0.14)) - 0.38, length(p - vec2(-0.10, 0.10)) - 0.54);
	d = min(d, length(p - vec2(0.52, -0.06)) - 0.46);
	vec2 box = abs(p - vec2(-0.04, -0.34)) - vec2(0.62, 0.18);
	d = min(d, length(max(box, 0.0)) + min(max(box.x, box.y), 0.0));
	return max(d, -p.y - 0.50);
}

float paw(vec2 p) {
	p.x = abs(p.x);
	float d = min(length(p - vec2(0.0, -0.26)) - 0.44, length(p - vec2(0.27, -0.46)) - 0.28);
	d = min(d, (length((p - vec2(0.30, 0.62)) / vec2(0.82, 1.15)) - 0.24) * 0.9);
	return min(d, (length((p - vec2(0.76, 0.14)) / vec2(0.82, 1.15)) - 0.22) * 0.9);
}

float petals(vec2 p) {
	float turn = atan(p.y, p.x) / TAU * 8.0;
	float a = (fract(turn) - 0.5) * TAU / 8.0;
	vec2 q = length(p) * vec2(cos(a), sin(a));
	return (length((q - vec2(0.60, 0.0)) / vec2(0.40, 0.24)) - 1.0) * 0.24;
}

float berry(vec2 p) {
	// Altı dar, üstü geniş yumurta.
	p.x = abs(p.x);
	p.y += 0.62;
	const float slope = -0.4146;
	float side = sqrt(1.0 - slope * slope);
	float k = dot(p, vec2(-slope, side));
	if (k < 0.0) {
		return length(p) - 0.28;
	}
	return k > side * 0.82 ? length(p - vec2(0.0, 0.82)) - 0.62 : dot(p, vec2(side, slope)) - 0.28;
}
