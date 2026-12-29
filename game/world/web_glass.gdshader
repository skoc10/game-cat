shader_type spatial;
render_mode blend_premul_alpha, cull_disabled;
// Tarayıcı sürümünde cam, su ve gözlük: motorun hazır saydam malzemesinin güneşi, seken ışığı ve saydamlık farkını
// hesaba katan eşi (RoomLight.adapt).

#include "res://game/world/room_light.gdshaderinc"

uniform vec4 albedo : source_color = vec4(1.0);
uniform float roughness = 1.0;
uniform float metallic = 0.0;
uniform bool one_sided = false;
/** Pencerelerden cama düşen ışığın seken ışığa oranı; pencerenin kendi camında sıfır, orada lamba da yansımaz */
uniform float windows = 1.0;

void fragment() {
	if (one_sided && !FRONT_FACING) {
		discard;
	}
	ALBEDO = albedo.rgb;
	ROUGHNESS = roughness;
	METALLIC = metallic;
	TAKE_ROOM_LIGHT_IN_GLASS(albedo.a, windows)
	if (windows == 0.0) {
		SPECULAR = 0.0;
	}
}
