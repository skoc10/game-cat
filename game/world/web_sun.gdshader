shader_type spatial;
render_mode unshaded, depth_test_disabled, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;
// Güneşin gözünden çizilen görüntünün derinliğini renge yazar (WebSun). Her kanal altı bit taşır; değerler
// yüksek kodlara üçer aralıkla dağıtılır, motorun yaklaşık sRGB dönüşümünde bozulmaz.

uniform sampler2D depth : hint_depth_texture, filter_nearest;

void vertex() {
	POSITION = vec4(VERTEX.xy, 0.0, 1.0);
}

void fragment() {
	float near = floor(clamp(texelFetch(depth, ivec2(FRAGCOORD.xy), 0).r, 0.0, 1.0) * 262143.0 + 0.5);
	float high = floor(near / 4096.0);
	float middle = floor((near - high * 4096.0) / 64.0);
	ALBEDO = (62.0 + 3.0 * vec3(high, middle, near - high * 4096.0 - middle * 64.0)) / 255.0;
	ALPHA = 1.0;
}
