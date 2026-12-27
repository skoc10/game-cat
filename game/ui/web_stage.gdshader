shader_type canvas_item;
render_mode unshaded, blend_disabled;
// Küçük çizilen 3B görüntüyü ekrana büyütür, kenarları keskinleştirir, köşeleri gölgeler (WebStage).

/** 0 yumuşak, 1 en keskin */
uniform float sharp : hint_range(0.0, 1.0) = 0.0;
/** Köşe gölgesi saydamlık kanalında bekliyor (web_shade.gdshader) */
uniform bool shaded = false;
/** Gölgenin karartma üssü: koyu ve parlak yerde. Parlak yeri doğrudan ışık aydınlatır, orası az kararır. */
uniform vec2 shade_power = vec2(0.22, 0.02);

void fragment() {
	vec3 here = texture(TEXTURE, UV).rgb;
	if (sharp > 0.0) {
		vec3 up = texture(TEXTURE, UV - vec2(0.0, TEXTURE_PIXEL_SIZE.y)).rgb;
		vec3 down = texture(TEXTURE, UV + vec2(0.0, TEXTURE_PIXEL_SIZE.y)).rgb;
		vec3 left = texture(TEXTURE, UV - vec2(TEXTURE_PIXEL_SIZE.x, 0.0)).rgb;
		vec3 right = texture(TEXTURE, UV + vec2(TEXTURE_PIXEL_SIZE.x, 0.0)).rgb;
		vec3 low = min(here, min(min(up, down), min(left, right)));
		vec3 high = max(here, max(max(up, down), max(left, right)));
		// Zaten sert olan kenarda az, yumuşak yerde çok keskinleştirir; komşuların dışına taşmaz.
		vec3 room = clamp(min(low, 1.0 - high) / max(high, vec3(0.001)), 0.0, 1.0);
		vec3 weight = -sqrt(room) * mix(0.0, 0.2, sharp);
		here = clamp((here + (up + down + left + right) * weight) / (1.0 + 4.0 * weight), low, high);
	}
	if (shaded) {
		// Gölgenin dört piksellik deseni burada düzleşir.
		vec2 a = TEXTURE_PIXEL_SIZE * -0.5;
		vec2 b = TEXTURE_PIXEL_SIZE * 1.5;
		float open = (texture(TEXTURE, UV + a).a + texture(TEXTURE, UV + b).a + texture(TEXTURE, UV + vec2(a.x, b.y)).a
				+ texture(TEXTURE, UV + vec2(b.x, a.y)).a) * 0.25;
		float light = dot(here, vec3(0.2126, 0.7152, 0.0722));
		here *= pow(clamp(open, 0.02, 1.0), mix(shade_power.x, shade_power.y, clamp(light, 0.0, 1.0)));
	}
	COLOR = vec4(here, 1.0);
}
