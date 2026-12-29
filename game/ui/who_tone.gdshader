shader_type canvas_item;
// Sahnenin çekilmiş resmini canlandırır: AgX ton eğrisi pastelleri soldurur, doygunluk burada geri verilir.
// Environment'ın renk düzeltmesi kullanılmaz: tarayıcının çizicisi o açıkken 1'den parlak her yeri griye kırpar.

uniform float saturation = 1.30;

void fragment() {
	COLOR.rgb = max(mix(vec3(dot(COLOR.rgb, vec3(1.0 / 3.0))), COLOR.rgb, saturation), vec3(0.0));
}
