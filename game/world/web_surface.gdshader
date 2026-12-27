shader_type spatial;
render_mode cull_back;
// Tarayıcı sürümünde dokulu yüzeyler: duvar kâğıdı, parke, fayans, sıva (addons/web_surumu).

#define WITHOUT_LAMP
#include "res://game/world/room_light.gdshaderinc"

uniform vec3 albedo : source_color = vec3(1.0);
uniform sampler2D albedo_texture : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D normal_texture : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform float roughness = 0.9;
uniform vec2 uv_scale = vec2(1.0);
uniform vec2 uv_offset = vec2(0.0);
/** Çim: doku yere yukarıdan serilir */
uniform bool lawn = false;

void vertex() {
	UV = (lawn ? (MODEL_MATRIX * vec4(VERTEX, 1.0)).xz : UV) * uv_scale + uv_offset;
}

void fragment() {
	ALBEDO = albedo * texture(albedo_texture, UV).rgb;
	vec3 relief = texture(normal_texture, UV).rgb;
	NORMAL_MAP = relief;
	ROUGHNESS = roughness;
	// Kabartma seken ışıkta da görünür.
	relief.xy = relief.xy * 2.0 - 1.0;
	relief.z = sqrt(max(0.0, 1.0 - dot(relief.xy, relief.xy)));
	vec3 bumped = normalize(TANGENT * relief.x + BINORMAL * relief.y + NORMAL * relief.z);
	TAKE_ROOM_LIGHT(VERTEX, bumped, VIEW)
}
