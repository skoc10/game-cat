// web_body.gdshader ile web_body_open.gdshader'ın ortak gövdesi.

#include "res://game/world/room_light.gdshaderinc"

uniform vec3 albedo : source_color = vec3(1.0);
uniform sampler2D picture : source_color, hint_default_white, filter_linear_mipmap_anisotropic, repeat_enable;
/** Renk köşelerden gelir */
uniform bool painted = false;
uniform float roughness = 1.0;
uniform float metallic = 0.0;
uniform float specular = 0.5;
uniform vec3 glow : source_color = vec3(0.0);
/** Resmin kendi ışıması (duvardaki fotoğraflar) */
uniform float picture_glow = 0.0;
uniform float glow_power = 1.0;

void fragment() {
	ALBEDO = albedo * texture(picture, UV).rgb * (painted ? to_paint(COLOR.rgb) : vec3(1.0));
	ROUGHNESS = roughness;
	METALLIC = metallic;
	SPECULAR = specular;
	EMISSION = to_paint(to_light(glow) * glow_power + to_light(texture(picture, UV).rgb) * picture_glow);
	TAKE_ROOM_LIGHT(VERTEX, NORMAL, VIEW)
}
