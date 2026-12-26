shader_type spatial;
// Geçici ahşap zemin. Faz 2'de gerçek dokularla değişecek.

uniform vec3 wood_dark : source_color = vec3(0.47, 0.29, 0.17);
uniform vec3 wood_light : source_color = vec3(0.71, 0.49, 0.31);
uniform float plank_width = 0.14;
uniform float plank_length = 1.6;

varying vec3 world_pos;

float hash(vec2 p) {
	return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453);
}

float noise(vec2 p) {
	vec2 cell = floor(p);
	vec2 f = smoothstep(0.0, 1.0, fract(p));
	return mix(
		mix(hash(cell), hash(cell + vec2(1.0, 0.0)), f.x),
		mix(hash(cell + vec2(0.0, 1.0)), hash(cell + vec2(1.0, 1.0)), f.x),
		f.y);
}

void vertex() {
	world_pos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	float row = floor(world_pos.x / plank_width);
	float along = world_pos.z + hash(vec2(row, 3.0)) * plank_length;
	float column = floor(along / plank_length);

	float tone = hash(vec2(row, column));
	float grain = noise(vec2(world_pos.x * 80.0, world_pos.z * 3.5 + tone * 20.0));

	// Tahtaların arasındaki ince boşluk; uzakta titremesin diye piksel boyuna göre yumuşar.
	float across_edge = abs(fract(world_pos.x / plank_width - 0.5) - 0.5) * plank_width;
	float along_edge = abs(fract(along / plank_length - 0.5) - 0.5) * plank_length;
	float pixel = max(fwidth(world_pos.x), fwidth(world_pos.z));
	float gap = smoothstep(0.0, 0.0025 + pixel, min(across_edge, along_edge));

	ALBEDO = mix(wood_dark, wood_light, 0.3 + 0.45 * tone + 0.25 * grain) * mix(0.45, 1.0, gap);
	ROUGHNESS = 0.55 + 0.2 * grain;
}
