shader_type spatial;
render_mode blend_mix, depth_draw_never, depth_test_disabled, cull_disabled, shadows_disabled, specular_disabled, fog_disabled, skip_vertex_transform;
// Ekrandaki her küçük kare evin içindeki bir noktaya, bir yönden gelen seken ışığı gösterir (tools/web_isik.gd).
// Saydam çizilir: Godot saydam yüzeylerde seken ışığı ekrandan değil, doğrudan verilen noktadan okur.

uniform vec3 from;
uniform vec3 cell;
uniform ivec3 grid;
uniform vec2 screen;
uniform float side;
/** Kayıttan önceki sınama: ışık yerine noktanın yeri yazılır */
uniform bool testing = false;

varying flat vec3 way;
varying flat vec3 mark;

void vertex() {
	int spot = INSTANCE_ID / 6;
	int turn = INSTANCE_ID - spot * 6;
	vec3 at = from + (vec3(float(spot % grid.x), float(spot / grid.x % grid.y), float(spot / (grid.x * grid.y))) + 0.5) * cell;
	way = vec3(0.0);
	way[turn / 2] = turn % 2 == 0 ? 1.0 : -1.0;
	int columns = int(screen.x / side);
	vec2 corner = (vec2(float(INSTANCE_ID % columns), float(INSTANCE_ID / columns)) + VERTEX.xy + 0.5) * side / screen;
	// Bu motorda ekranın üstü eksidir.
	POSITION = vec4(corner * 2.0 - 1.0, 0.5, 1.0);
	mark = vec3(float(spot % grid.x), float(spot / grid.x % grid.y), float(spot / (grid.x * grid.y))) / 128.0 + float(turn) / 1024.0;
	VERTEX = (VIEW_MATRIX * vec4(at, 1.0)).xyz;
	NORMAL = normalize((VIEW_MATRIX * vec4(way, 0.0)).xyz);
}

void fragment() {
	NORMAL = normalize((VIEW_MATRIX * vec4(way, 0.0)).xyz);
	ALBEDO = vec3(testing ? 0.0 : 1.0);
	EMISSION = testing ? mark : vec3(0.0);
	ALPHA = 1.0;
	ROUGHNESS = 1.0;
	SPECULAR = 0.0;
}
