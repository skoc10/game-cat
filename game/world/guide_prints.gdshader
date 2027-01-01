shader_type spatial;
// Yol gösteren pati izleri: ışıksız, yerde yatar; parlaklık kediden hedefe doğru dalga dalga akar.
render_mode unshaded, cull_disabled, shadows_disabled, depth_draw_never;

uniform sampler2D picture : source_color, filter_linear_mipmap, repeat_disable;
uniform vec3 color : source_color = vec3(1.0, 0.13, 0.42);
uniform vec3 bright : source_color = vec3(1.0, 0.74, 0.10);

/** Pati, karenin ortasında bu kadar küçük durur; çevresine beyaz hare sığar. */
const float SPREAD = 1.45;

/** x: izin yol boyunca uzaklığı (metre), y: iki uçta sönen örtücülük, z: dalganın o andaki parlaklığı */
varying vec3 place;

void vertex() {
	float wave = pow(0.5 + 0.5 * sin(INSTANCE_CUSTOM.x * 3.4 - TIME * 5.0), 4.0);
	place = vec3(INSTANCE_CUSTOM.xy, wave);
	VERTEX.xz *= 1.0 + 0.22 * wave;
}

void fragment() {
	vec2 at = (UV - 0.5) * SPREAD + 0.5;
	float paw = texture(picture, at).a;
	// Süt beyazı hare: izler hem parkede hem desenli halıda seçilir.
	float halo = smoothstep(0.04, 0.34, textureLod(picture, at, 4.2).a);
	ALBEDO = mix(vec3(1.0, 0.98, 0.96), mix(color, bright, place.z), paw);
	ALPHA = max(paw, halo * 0.85) * place.y;
}
