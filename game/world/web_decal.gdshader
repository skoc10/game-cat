shader_type spatial;
render_mode blend_mix, depth_test_disabled, depth_draw_never, cull_front, shadows_disabled;
// Yüzeye yansıyan resim (WebDecal): kutunun içine düşen yüzeyin yeri derinlikten bulunur, resim oraya kutunun
// tepesinden bakılarak oturtulur.

#define WITHOUT_LAMP
#include "res://game/world/room_light.gdshaderinc"

uniform sampler2D depth : hint_depth_texture, filter_nearest, repeat_disable;
uniform sampler2D picture : source_color, filter_linear_mipmap, repeat_disable;
uniform vec4 color : source_color = vec4(1.0);
uniform sampler2D glow_picture : source_color, hint_default_black, filter_linear, repeat_disable;
uniform float glow = 0.0;
/** Kutunun eni, kalınlığı, boyu (metre) */
uniform vec3 size = vec3(1.0);
/** 1 tam görünür, 0 silinmiş */
uniform float shown = 1.0;

void fragment() {
	vec4 spot = INV_PROJECTION_MATRIX * vec4(vec3(SCREEN_UV, texture(depth, SCREEN_UV).r) * 2.0 - 1.0, 1.0);
	vec3 at = spot.xyz / spot.w;
	vec3 inside = (inverse(MODEL_MATRIX) * INV_VIEW_MATRIX * vec4(at, 1.0)).xyz / size;
	vec3 up = normalize((VIEW_MATRIX * MODEL_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz);
	vec3 facing = normalize(cross(dFdy(at), dFdx(at)));
	facing *= sign(dot(facing, VIEW));
	// Yan yüzeylere bulaşmaz; kutunun altına ve üstüne doğru silinir.
	float fade = smoothstep(0.4, 1.0, dot(facing, up) * 0.5 + 0.5) * pow(max(1.0 - abs(inside.y) * 2.0, 0.0), 0.02);
	vec4 paint = texture(picture, inside.xz + 0.5) * color;
	float share = paint.a * fade * shown;
	if (any(greaterThan(abs(inside), vec3(0.5))) || share < 0.004) {
		discard;
	}
	ALBEDO = paint.rgb;
	ALPHA = see_through(share, paint.rgb);
	NORMAL = up;
	ROUGHNESS = 0.6;
	EMISSION = to_paint(to_light(texture(glow_picture, inside.xz + 0.5).rgb) * glow);
	TAKE_ROOM_LIGHT(at, up, VIEW)
}
