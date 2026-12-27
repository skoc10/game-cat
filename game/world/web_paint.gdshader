shader_type spatial;
render_mode cull_disabled;
// Tarayıcı sürümünde evin düz renkli bütün parçaları (addons/web_surumu). Renk, pürüz ve metal payı köşelerde
// taşınır; böylece on beş renkli bir eşya on beş değil bir kerede çizilir.
// COLOR.a sekiz bittir: beşi pürüz, ikisi metal payı, biri "bu köşenin rengi eşyadan gelir" (web_export.gd, _kind).

#define WITHOUT_LAMP
#include "res://game/world/room_light.gdshaderinc"

/** "renkli" malzemelerin bu eşyadaki rengi (Tint); a sıfırsa modelin kendi rengi kalır */
uniform vec4 tint : source_color = vec4(0.0);

const float METAL[4] = { 0.0, 0.75, 0.9, 1.0 };

// Bir üçgenin üç köşesi hep aynı malzemedendir; değerler arada değişmez.
varying vec3 kind;

void vertex() {
	int bits = int(COLOR.a * 255.0 + 0.5);
	kind = vec3(float(bits & 31) / 31.0, METAL[(bits >> 5) & 3], float(bits >> 7));
}

void fragment() {
	ALBEDO = mix(COLOR.rgb, tint.rgb, step(0.5, kind.z) * tint.a);
	ROUGHNESS = kind.x;
	METALLIC = kind.y;
	TAKE_ROOM_LIGHT(VERTEX, NORMAL, VIEW)
}
