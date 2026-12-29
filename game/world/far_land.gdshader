shader_type spatial;
render_mode unshaded, shadows_disabled;
// Bahçenin ötesi: tepeler, mantar evcikler, bulutlar. Buralar için gölge ve seken ışık hesaplanmaz; ışığın rengi günün
// saatinden gelir (Daylight). Gölgede kalan yüz grileşmesin diye ışık yüzeyi sarar.

#define WITHOUT_LAMP
#include "res://game/world/room_light.gdshaderinc"

/** Güneşe bakan yön, dünya eksenlerinde */
uniform vec3 toward_sun = vec3(0.0, 1.0, 0.0);
/** Güneş gören ve görmeyen yüzün ışığı (doğrusal) */
uniform vec3 sunny = vec3(4.0);
uniform vec3 shady = vec3(1.5);
/** Uzaklaştıkça karışan gök rengi (doğrusal) */
uniform vec3 haze = vec3(1.0);
/** Evciklerin penceresi ne kadar yanıyor */
uniform float lamps = 1.0;

varying vec3 way;
varying float away;

void vertex() {
	way = (MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz;
	away = distance((MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz, CAMERA_POSITION_WORLD);
}

void fragment() {
	// Köşe renginin son kanalı türü söyler: 1 katı şeyler, 0,5 bulut, 0 yanan pencere.
	float cloud = step(0.25, COLOR.a) * step(COLOR.a, 0.75);
	float lit = smoothstep(-0.80, 0.90, dot(normalize(way), toward_sun));
	vec3 light = COLOR.rgb * mix(shady, sunny, mix(lit, 0.45 + 0.55 * lit, cloud));
	light = mix(light, haze, 0.42 * smoothstep(24.0, 48.0, away) * (1.0 - cloud));
	ALBEDO = to_paint(COLOR.a < 0.25 ? COLOR.rgb * lamps : light);
}
