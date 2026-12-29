// Evin ölçüleri. Elle değiştirilmez: tools/ev_sahne.py bu dosyayı tools/blender/house_plan.py'den yazar.

const vec3 ROOM_FROM = vec3(-9.25, 0.0, -8.0);
const vec3 ROOM_CELL = vec3(0.25, 0.28, 0.25);
const vec3 ROOM_GRID = vec3(81.0, 10.0, 44.0);
// Kaydın bahçe bölümü.
const vec3 YARD_FROM = vec3(-16.0, -0.35, -17.0);
const vec3 YARD_CELL = vec3(0.4321, 1.65, 0.7045);
const vec3 YARD_GRID = vec3(81.0, 4.0, 44.0);

// Noktanın içinde bulunduğu odanın göz sınırları (x, z). Işık duvarın öte yanına bulaşmasın diye okuma odada kalır.
vec4 room_cells(vec2 at) {
	if (at.x < -4.0 && at.y > -2.37) {
		return vec4(0.0, 23.0, 21.0, 44.0); // kedi
	}
	if (at.x < 3.5) {
		if (at.y < -2.75) {
			return vec4(21.0, 0.0, 51.0, 21.0); // mutfak
		}
		return vec4(21.0, 21.0, 51.0, 44.0); // salon
	}
	if (at.x < 5.75) {
		return vec4(51.0, 0.0, 60.0, 44.0); // hol
	}
	if (at.y < -5.25) {
		return vec4(60.0, 0.0, 81.0, 11.0); // gizli
	}
	if (at.y < -2.0) {
		return vec4(60.0, 11.0, 81.0, 24.0); // banyo
	}
	return vec4(60.0, 24.0, 81.0, 44.0); // yatak
}

// Nokta evin dışında mı? Duvarın yarı kalınlığı içeriden sayılır.
bool is_garden(vec2 at) {
	return !((at.x > -9.37 && at.x < -3.88 && at.y > -2.37 && at.y < 3.12)
			|| (at.x > -4.12 && at.x < 11.12 && at.y > -8.12 && at.y < 3.12));
}
