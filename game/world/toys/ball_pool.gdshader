shader_type spatial;
// Top havuzunun topları. Çoklu çizim dünya eksenlerinde durur: kaydırma doğrudan VERTEX'e eklenir.
//   COLOR            topun rengi (doğrusal)
//   INSTANCE_CUSTOM  topun şansı: sıçrayış hızı, gecikmesi, parlaklığı

#include "res://game/world/room_light.gdshaderinc"

/** Kedinin ayakları ve gövdesinin ortası; toplar ikisinden de kaçar */
uniform vec3 cat_at = vec3(0.0, -9.0, 0.0);
uniform vec3 cat_back = vec3(0.0, -9.0, 0.0);
uniform vec3 splash_at = vec3(0.0, -9.0, 0.0);
uniform float splash_time = 9.0;
/** Sıçrayan en hızlı topun hızı (metre/saniye) */
uniform float force = 0.0;

varying vec3 tone;

/** Kedinin gövdesinin açtığı yer: yakındaki top dışarı ve biraz yukarı gider. */
vec3 make_way(vec3 ball, vec3 body, float wide) {
	vec2 away = ball.xz - body.xz;
	float d = length(away);
	float near = (1.0 - smoothstep(0.0, wide, d)) * step(abs(ball.y - body.y - 0.15), 0.30);
	vec2 way = d > 0.001 ? away / d : vec2(1.0, 0.0);
	return vec3(way.x * near * wide * 0.62, near * 0.045, way.y * near * wide * 0.62);
}

void vertex() {
	vec3 home = (MODEL_MATRIX * vec4(0.0, 0.0, 0.0, 1.0)).xyz;
	vec3 move = make_way(home, cat_at, 0.25);
	move += make_way(home + move, cat_back, 0.21);
	vec2 away = home.xz - splash_at.xz;
	float d = length(away);
	float t = splash_time - d * 0.30 - INSTANCE_CUSTOM.y * 0.06;
	float up = force * exp(-d * 2.6) * (0.45 + 0.75 * INSTANCE_CUSTOM.x);
	float flight = 2.0 * up / 9.8;
	if (t > 0.0 && t < flight) {
		move.y += up * t - 4.9 * t * t;
		move.xz += (d > 0.001 ? away / d : vec2(0.0)) * sin(PI * t / flight) * up * 0.045;
	} else if (t >= flight) {
		// Yerine düşen top iki kez daha zıplar.
		float rest = t - flight;
		move.y += abs(sin(rest * 14.0)) * up * 0.020 * exp(-rest * 6.0);
	}
	VERTEX += move;
	tone = COLOR.rgb * (0.94 + 0.12 * INSTANCE_CUSTOM.z);
}

void fragment() {
	ALBEDO = to_paint(tone);
	// İnce plastik ışığı içine alır; gölgede de şeker rengi kalır.
	EMISSION = to_paint(tone * 0.10);
	ROUGHNESS = 0.38;
	SPECULAR = 0.5;
	// Alttaki toplar üsttekilerin gölgesinde kalır.
	AO = 1.0;
	TAKE_ROOM_LIGHT(VERTEX, NORMAL, VIEW)
}
