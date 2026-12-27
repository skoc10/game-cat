shader_type canvas_item;
render_mode unshaded, blend_disabled;
// Güneşin haritasını olduğu gibi ikinci bir görüntüye geçirir (WebSun). Tarayıcı, bir resme çizerken aynı resmi
// okuyan malzemeyi hiç çizmez; evin malzemeleri bu yüzden haritanın kendisini değil kopyasını okur.

void fragment() {
	COLOR = texelFetch(TEXTURE, ivec2(FRAGCOORD.xy), 0);
}
