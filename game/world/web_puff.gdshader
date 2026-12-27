shader_type spatial;
render_mode unshaded, blend_mix, depth_draw_never, cull_disabled, shadows_disabled;
// Tarayıcı sürümünde toz, un, tüy ve buhar: her parçacık kameraya döner. Motorun hazır parçacık malzemesinden farkı
// saydamlık düzeltmesidir (RoomLight.adapt).

#define WITHOUT_LAMP
#include "res://game/world/room_light.gdshaderinc"

uniform vec4 albedo : source_color = vec4(1.0);
uniform sampler2D picture : source_color, hint_default_white, filter_linear_mipmap, repeat_disable;

void vertex() {
	float turn = INSTANCE_CUSTOM.x;
	mat4 facing = mat4(normalize(INV_VIEW_MATRIX[0]), normalize(INV_VIEW_MATRIX[1]), normalize(INV_VIEW_MATRIX[2]), MODEL_MATRIX[3]);
	facing *= mat4(vec4(cos(turn), -sin(turn), 0.0, 0.0), vec4(sin(turn), cos(turn), 0.0, 0.0), vec4(0.0, 0.0, 1.0, 0.0), vec4(0.0, 0.0, 0.0, 1.0));
	facing *= mat4(vec4(length(MODEL_MATRIX[0].xyz), 0.0, 0.0, 0.0), vec4(0.0, length(MODEL_MATRIX[1].xyz), 0.0, 0.0),
			vec4(0.0, 0.0, length(MODEL_MATRIX[2].xyz), 0.0), vec4(0.0, 0.0, 0.0, 1.0));
	MODELVIEW_MATRIX = VIEW_MATRIX * facing;
}

void fragment() {
	vec4 paint = albedo * COLOR * texture(picture, UV);
	ALBEDO = paint.rgb;
	// Bulutun parçaları üst üste biner; fark her katta büyüdüğü için biraz daha örtücüdür.
	ALPHA = pow(see_through(paint.a, paint.rgb), 0.9);
}
