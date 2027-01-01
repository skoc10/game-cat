shader_type canvas_item;
// Sahnenin çekilmiş resmini canlandırır: AgX ton eğrisi pastelleri soldurur, doygunluk burada geri verilir.
// Environment'ın renk düzeltmesi kullanılmaz: tarayıcının çizicisi o açıkken 1'den parlak her yeri griye kırpar.

uniform float saturation = 1.30;
// Resim küçültülerek mi gösteriliyor (kıyafet kartları)? Dokunun küçük katları yoktur; kenarlar tırtıklanmasın diye
// piksele düşen dokuz noktanın ortalaması alınır.
uniform bool small = false;

void fragment() {
	if (small) {
		vec2 right = dFdx(UV) / 3.0, down = dFdy(UV) / 3.0;
		vec4 sum = vec4(0.0);
		for (int y = -1; y <= 1; y++) {
			for (int x = -1; x <= 1; x++) {
				vec4 one = texture(TEXTURE, UV + right * float(x) + down * float(y));
				sum += vec4(one.rgb * one.a, one.a);
			}
		}
		COLOR = vec4(sum.rgb / max(sum.a, 0.001), sum.a / 9.0);
	}
	COLOR.rgb = max(mix(vec3(dot(COLOR.rgb, vec3(1.0 / 3.0))), COLOR.rgb, saturation), vec3(0.0));
}
