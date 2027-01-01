shader_type spatial;
render_mode cull_back, specular_disabled, diffuse_lambert_wrap;

// Fındık'ın peluş gibi kısa tüyü. Kedinin patisindeki gibi (game/player/fur.gdshader) aynı yüzey, her biri biraz daha
// dışarıda duran ince katmanlar halinde çizilir; her katmanda yalnızca o boya ulaşan kılların noktaları kalır.
// Rengi ve kıl boyu köşelerden gelir (tools/blender/make_findik.py): COLOR.rgb renk, COLOR.a boy payı, UV.x boyanabilen
// pay: kahverengi tüy dye rengine boyanır, krem göbek, pembe yanak ve kıyafetlerin ponponu olduğu gibi kalır.

#include "res://game/world/room_light.gdshaderinc"

uniform float layers = 9.0;
/** En uzun kıl (metre) */
uniform float fur_length = 0.0030;
/** Metre başına kıl sayısı */
uniform float density = 1500.0;
/** Tüyün rengi (game/world/findik_look.gd); dyed sıfırken modelin kendi kahverengisi görünür. */
uniform vec3 dye : source_color = vec3(1.0);
uniform float dyed = 0.0;

// Köşelerdeki kahverenginin (0.80, 0.565, 0.41) doğrusal parlaklığı: açığı ve koyusu yeni renkte de korunur.
const float BROWN = 1.0224;

// Kılların ızgarası yüzeyin eksenleriyle çakışırsa yuvarlak yerlerde halka halka iz bırakır; ızgara eğik tutulur.
const mat3 TILT = mat3(vec3(0.00, 0.80, 0.60), vec3(-0.80, 0.36, -0.48), vec3(-0.60, -0.48, 0.64));

varying vec3 skin;
varying float shell;
varying float grown;

vec3 hash3(vec3 p) {
	p = fract(p * vec3(0.1031, 0.1030, 0.0973));
	p += dot(p, p.yxz + 33.33);
	return fract((p.xxy + p.yxx) * p.zyx);
}

void vertex() {
	skin = TILT * VERTEX;
	shell = float(INSTANCE_ID) / layers;
	grown = COLOR.a;
	// Kıllar aşağı ve biraz geriye yatar, uçları kıvrılır.
	vec3 lean = normalize(NORMAL + vec3(0.0, -0.75, -0.25) * shell);
	VERTEX += lean * fur_length * grown * shell;
}

void fragment() {
	vec3 grid = skin * density + 200.0;
	vec3 random = hash3(floor(grid));
	// Tutamlar: yan yana kılların boyu birlikte değişir.
	vec3 tuft = hash3(floor(skin * density * 0.22 + 60.0));
	if (shell > 0.0) {
		float tall = 0.40 + 0.38 * random.x + 0.22 * tuft.x;
		float away = length(fract(grid) - 0.5 - (random.zyx - 0.5) * 0.4);
		// Kıl uca doğru incelir.
		if (grown < 0.05 || shell > tall || away > mix(0.86, 0.22, shell / tall)) {
			discard;
		}
	}
	float shade = mix(1.0, dot(COLOR.rgb, vec3(1.0)) / BROWN, 0.75);
	vec3 color = mix(COLOR.rgb, min(to_light(dye) * shade, 1.0), UV.x * dyed) * (0.93 + 0.14 * random.y);
	vec3 through = color * 0.24;
	// Dibi gölgeli, ucu aydınlık: yumuşaklığı bu verir.
	color *= mix(mix(1.0, 0.70, clamp(grown * 2.0, 0.0, 1.0)), 1.10, shell);
	ALBEDO = to_paint(color);
	ROUGHNESS = 1.0;
	AO = mix(0.80, 1.0, shell);
	// Işığı arkadan alan kılların kenarı parlar.
	BACKLIGHT = through;
	TAKE_ROOM_LIGHT_IN_FUR(VERTEX, NORMAL, color, through)
}
