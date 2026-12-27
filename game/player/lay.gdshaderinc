// Kedinin köşelerinde TANGENT bir yön taşır: kürkte kılların yattığı yer, gözde yana bakan eksen.
//
// Tarayıcıdaki çizim motoru iskeletli modellerde TANGENT'ı göndermez, her köşeye aynı sayıyı verir. O sürümde
// dinlenme duruşundaki yön CUSTOM3 kanalında gelir (addons/web_surumu); kemiklerin dönüşünü de CatBody her karede
// küçük bir dokuya yazar.

#if CURRENT_RENDERER == RENDERER_COMPATIBILITY
/** Her sütun bir kemik: dönüşü (dördey) */
uniform sampler2D bone_turns : filter_nearest, repeat_disable, hint_default_transparent;

vec3 turned_by_bones(vec3 way, uvec4 bones, vec4 weights) {
	vec3 sum = vec3(0.0);
	for (int i = 0; i < 4; i++) {
		if (weights[i] > 0.0) {
			vec4 turn = texelFetch(bone_turns, ivec2(int(bones[i]), 0), 0);
			sum += weights[i] * (way + 2.0 * cross(turn.xyz, cross(turn.xyz, way) + turn.w * way));
		}
	}
	return normalize(sum);
}
#define LAY turned_by_bones(CUSTOM3.xyz, BONE_INDICES, BONE_WEIGHTS)
#else
#define LAY TANGENT
#endif
