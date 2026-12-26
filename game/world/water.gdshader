shader_type spatial;
render_mode cull_disabled, depth_draw_always, shadows_disabled;
// Küvet, lavabo ve su birikintisinin yüzeyi: hafif dalgalı, camgöbeği.

uniform vec4 tint : source_color = vec4(0.62, 0.86, 0.92, 0.42);
uniform float waves = 1.0;

varying vec3 place;

void vertex() {
	place = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec2 p = place.xz * 22.0;
	vec2 slope = vec2(cos(p.x * 1.3 + TIME * 2.1) + 0.6 * cos(p.x * 2.7 + p.y * 1.9 - TIME * 2.9),
			cos(p.y * 1.7 - TIME * 1.8) + 0.6 * cos(p.y * 3.1 - p.x * 1.4 + TIME * 2.4));
	NORMAL = normalize((VIEW_MATRIX * vec4(normalize(vec3(slope.x * 0.050 * waves, 1.0, slope.y * 0.050 * waves)), 0.0)).xyz);
	ALBEDO = tint.rgb;
	ALPHA = tint.a;
	ROUGHNESS = 0.06;
	SPECULAR = 0.7;
}
