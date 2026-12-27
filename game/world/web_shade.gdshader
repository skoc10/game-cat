shader_type spatial;
render_mode unshaded, blend_sub, depth_test_disabled, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;
// Tarayıcı sürümünde köşe gölgesi: birbirine yakın yüzeylerin arası kararır, eşyalar yere oturur.
//
// Görüntünün renklerine dokunmaz; gölgeyi saydamlık kanalına yazar (1 açık, 0 kapalı). Ekrana serilirken
// yumuşatılıp renge uygulanır (web_stage.gdshader). Motorun tarayıcıdaki köşe gölgesi yalnızca kenarlara çizgi çeker.

uniform sampler2D depth : hint_depth_texture, filter_nearest, repeat_disable;
/** Gölgenin uzandığı yer (metre) */
uniform float reach = 0.6;
uniform float strength = 2.5;
uniform float softness = 1.5;
uniform int taps = 12;

void vertex() {
	POSITION = vec4(VERTEX.xy, 0.0, 1.0);
}

vec3 place(vec2 at, mat4 back) {
	vec4 spot = back * vec4(vec3(at, textureLod(depth, at, 0.0).r) * 2.0 - 1.0, 1.0);
	return spot.xyz / spot.w;
}

void fragment() {
	vec2 pixel = 1.0 / VIEWPORT_SIZE;
	vec3 here = place(SCREEN_UV, INV_PROJECTION_MATRIX);
	// Yüzeyin yönü: iki yandaki noktadan yakın olanı alınır, kenarda komşu eşyaya bulaşmaz.
	vec3 right = place(SCREEN_UV + vec2(pixel.x, 0.0), INV_PROJECTION_MATRIX) - here;
	vec3 left = here - place(SCREEN_UV - vec2(pixel.x, 0.0), INV_PROJECTION_MATRIX);
	vec3 up = place(SCREEN_UV + vec2(0.0, pixel.y), INV_PROJECTION_MATRIX) - here;
	vec3 down = here - place(SCREEN_UV - vec2(0.0, pixel.y), INV_PROJECTION_MATRIX);
	vec3 facing = normalize(cross(abs(right.z) < abs(left.z) ? right : left, abs(up.z) < abs(down.z) ? up : down));
	facing *= -sign(dot(facing, here));

	float tall = reach * PROJECTION_MATRIX[1][1] * 0.5 / max(-here.z, 0.05);
	tall = min(tall, 0.30);
	vec2 span = vec2(tall * VIEWPORT_SIZE.y / VIEWPORT_SIZE.x, tall);
	// Örnekler dört piksellik bir desende döner; ekrana serilirken aynı boyda yumuşatılır.
	vec2 cell = mod(FRAGCOORD.xy, 4.0);
	float turn = (floor(cell.x) * 4.0 + floor(cell.y)) * 7.0;
	turn = mod(turn, 16.0) / 16.0;
	float hidden = 0.0;
	for (int i = 0; i < taps; i++) {
		float far = (float(i) + fract(turn * 5.0 + 0.5 * float(i))) / float(taps);
		float angle = (float(i) * 2.399963) + turn * TAU;
		vec3 away = place(SCREEN_UV + vec2(cos(angle), sin(angle)) * span * max(far, 0.02), INV_PROJECTION_MATRIX) - here;
		float square = dot(away, away);
		hidden += max(0.0, dot(facing, away) / sqrt(max(square, 1e-6)) - 0.06) * max(0.0, 1.0 - square / (reach * reach));
	}
	float open = pow(1.0 - min(hidden / float(taps) * strength, 0.98), softness);
	// Gökyüzü ve çok uzak yerler açıktır.
	open = mix(open, 1.0, smoothstep(12.0, 16.0, -here.z));
	ALBEDO = vec3(0.0);
	ALPHA = sqrt(1.0 - open);
}
