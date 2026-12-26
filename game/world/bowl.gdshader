// Fanusun camı ve suyu: ortası berrak, kenarları belirgin. Böylece hem cam hem içindeki balık seçilir.
shader_type spatial;
render_mode blend_mix, depth_draw_never, cull_back, shadows_disabled;

uniform vec4 tint : source_color = vec4(0.80, 0.92, 0.96, 1.0);
// Tam karşıdan ve kenardan bakınca örtücülük.
uniform float middle = 0.05;
uniform float edge = 0.60;
uniform float sharpness = 2.6;

void fragment() {
	float slant = 1.0 - clamp(dot(normalize(NORMAL), normalize(VIEW)), 0.0, 1.0);
	ALBEDO = tint.rgb;
	ROUGHNESS = 0.05;
	SPECULAR = 0.6;
	ALPHA = mix(middle, edge, pow(slant, sharpness));
}
