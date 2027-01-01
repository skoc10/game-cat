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

// Ucu dar, üstü geniş yuvarlak damla: alt daire başlangıçta, üsttekinin ortası tall kadar yukarıda.
float drop(vec2 p, float low, float high, float tall) {
	p.x = abs(p.x);
	float slope = (low - high) / tall;
	float side = sqrt(1.0 - slope * slope);
	float k = dot(p, vec2(-slope, side));
	if (k < 0.0) {
		return length(p) - low;
	}
	return k > side * tall ? length(p - vec2(0.0, tall)) - high : dot(p, vec2(side, slope)) - low;
}

float berry(vec2 p) {
	return drop(p + vec2(0.0, 0.62), 0.28, 0.62, 0.82);
}

// a ile b arasındaki kalın çizginin ortasına uzaklık.
float line(vec2 p, vec2 a, vec2 b) {
	vec2 way = b - a;
	return length(p - a - way * clamp(dot(p - a, way) / dot(way, way), 0.0, 1.0));
}

// Havucun gövdesi ve üç yapraklı tepesi.
float carrot(vec2 p) {
	return drop(p + vec2(0.0, 0.82), 0.10, 0.36, 0.94);
}

float carrot_top(vec2 p) {
	p.x = abs(p.x);
	return min(line(p, vec2(0.0, 0.40), vec2(0.0, 0.92)) - 0.13, line(p, vec2(0.03, 0.42), vec2(0.34, 0.76)) - 0.12);
}

// Lalenin üç uçlu çanağı ve saplı yaprakları.
float tulip(vec2 p) {
	p.x = abs(p.x);
	float d = drop(vec2(p.x, 0.88 - p.y), 0.05, 0.27, 0.56);
	return min(d, drop(mat2(vec2(0.940, 0.342), vec2(-0.342, 0.940)) * vec2(p.x - 0.46, 0.80 - p.y), 0.05, 0.26, 0.50));
}

float tulip_leaf(vec2 p) {
	p.x = abs(p.x);
	return min(line(p, vec2(0.0, 0.05), vec2(0.0, -0.92)) - 0.055, drop(mat2(vec2(0.788, -0.616), vec2(0.616, 0.788)) * vec2(p.x - 0.52, -0.16 - p.y), 0.04, 0.13, 0.52));
}

// Fincan kekin kâğıdı ve üç katlı kreması.
float cake_cup(vec2 p) {
	p.x = abs(p.x);
	return max(max(p.x - 0.50 - 0.16 * p.y, -0.86 - p.y), p.y + 0.12) - 0.04;
}

float cake_cream(vec2 p) {
	float d = line(p, vec2(-0.42, 0.02), vec2(0.42, 0.02)) - 0.25;
	d = min(d, line(p, vec2(-0.20, 0.34), vec2(0.20, 0.34)) - 0.22);
	return min(d, length(p - vec2(0.02, 0.60)) - 0.18);
}

// Altı kollu, uçları yuvarlak kar tanesi.
float flake(vec2 p) {
	float a = abs(fract(atan(p.x, p.y) / TAU * 6.0 + 0.5) - 0.5) * TAU / 6.0;
	p = length(p) * vec2(sin(a), cos(a));
	return min(line(p, vec2(0.0), vec2(0.0, 0.88)) - 0.10, line(p, vec2(0.0, 0.46), vec2(0.25, 0.70)) - 0.09);
}

// Köşeleri yuvarlak altıgen; near kenarın ortaya uzaklığı.
float hexagon(vec2 p, float near) {
	const vec2 k = vec2(-0.8660254, 0.5);
	p = abs(p.yx);
	p -= 2.0 * min(dot(k, p), 0.0) * k;
	p -= vec2(clamp(p.x, -0.57735 * near, 0.57735 * near), near);
	return length(p) * sign(p.y);
}
