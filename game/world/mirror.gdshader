shader_type spatial;
render_mode unshaded, cull_back;
// Aynanın camı: yansıma ayrı bir görüntüye çizilir, burada ters çevrilip oval cama oturtulur.

uniform sampler2D view : filter_linear, repeat_disable;
uniform float ready = 0.0;
uniform vec3 idle : source_color = vec3(0.62, 0.68, 0.72);

void fragment() {
	vec2 p = UV * 2.0 - 1.0;
	if (dot(p, p) > 1.0) {
		discard;
	}
	// Camın kenarı hafif koyu, üstünde ince bir parlaklık.
	float rim = smoothstep(0.90, 1.0, length(p));
	vec3 seen = texture(view, vec2(1.0 - UV.x, UV.y)).rgb * vec3(0.95, 0.985, 0.98);
	ALBEDO = mix(idle * (0.35 + 0.25 * UV.y), seen, ready) * (1.0 - 0.45 * rim);
}
