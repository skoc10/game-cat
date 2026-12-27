// Tarayıcıdaki çizim motorunun eksiklerini kapatır. Mac sürümünde hiçbir şey değiştirmez.
//
// 1. Seken ışık: duvarlardan dönen ışığı hesaplayamaz; ışık Mac sürümünde ölçülmüş kayıttan okunur (RoomLight).
// 2. Güneş: gölgeli güneşi ekran rengiyle toplar, güneş vuran yer bembeyaz olur. Güneş burada hesaplanır,
//    gölgesi WebSun'ın çizdiği haritadan okunur.
// 3. Renk uzayı: gölgelendiricinin verdiği rengi ekran rengi (sRGB) sayar. Renk hesabı ışık değerleriyle
//    (doğrusal) yapılsın diye gelen renkler to_light ile açılır, sonuç to_paint ile geri çevrilir.
// 4. Saydamlık: ekran renkleriyle karıştırır; see_through payı buna göre düzeltir.

#if CURRENT_RENDERER == RENDERER_COMPATIBILITY
#define ROOM_LIGHT
// Bir malzeme en çok beş doku kullanabilir: motor pencerelerin yumuşak ışığını hesapladığı iki tabloyu altıncı ve
// yedinci yuvada tutar, fazla doku onların yerine geçer ve parlaklıklar bozulur. Buradakiler dördünü doldurur; dolap
// önizlemesinde hiç görünmeyen yüzeyler lambayı WITHOUT_LAMP ile dışarıda bırakıp birini geri alır.

global uniform sampler3D room_light;
/** Saat değişirken gelen yeni ışık ve payı */
global uniform sampler3D room_light_next;
global uniform float room_light_turn;
/** Bahçenin gökten aldığı ışık: yukarıdan, yandan, aşağıdan */
global uniform vec3 garden_light_up;
global uniform vec3 garden_light_side;
global uniform vec3 garden_light_down;

/** Güneşten görülen uzaklık, üç kanala altışar bit dağıtılmış (web_sun.gdshader) */
global uniform sampler2D sun_map : filter_nearest, repeat_disable;
/** Dünyadan haritaya: xy haritadaki yer (0-1), z güneşe yakınlık (1 en yakın) */
global uniform mat4 sun_view;
/** Güneşe bakan yön; w yarım açısının tanjantı: gölgenin kenarı engelden uzaklaştıkça bu payla yumuşar */
global uniform vec4 sun_way;
global uniform vec3 sun_light;
/** Haritanın boyu (piksel), bir pikselin eni (metre), haritanın derinliği (metre) */
global uniform vec4 sun_scale;

#ifndef WITHOUT_LAMP
/** Kıyafet dolabındaki önizlemenin gölge düşüren lambası; güneşle aynı düzende */
global uniform sampler2D lamp_map : filter_nearest, repeat_disable;
global uniform mat4 lamp_view;
global uniform vec4 lamp_way;
global uniform vec3 lamp_light;
global uniform vec4 lamp_scale;
#endif

const vec3 ROOM_FROM = vec3(-3.0, 0.0, -6.5);
const vec3 ROOM_CELL = vec3(0.25, 0.26, 0.25);
const vec3 ROOM_GRID = vec3(48.0, 10.0, 36.0);
/** Kıyafet dolabındaki önizlemenin kendi ortam ışığı (ClosetMenu) */
const vec3 STUDIO_LIGHT = vec3(0.75, 0.638, 0.520);
/** Evi çizen kameraların hepsinde açık, önizlemeninkilerde kapalı katman (RoomLight.HOUSE_LAYER) */
const uint HOUSE_LAYER = 131072u;

vec3 to_light(vec3 paint) {
	return mix(pow((paint + 0.055) / 1.055, vec3(2.4)), paint / 12.92, lessThanEqual(paint, vec3(0.04045)));
}

// Motorun sRGB'den ışığa çeviren yaklaşık formülünün tam tersi (iki Newton adımı): koyu renkler de kaybolmaz,
// 1'den parlak değerler de bozulmadan geçer.
vec3 to_paint(vec3 light) {
	light = max(light, vec3(0.0));
	vec3 x = sqrt(light);
	for (int i = 0; i < 2; i++) {
		x -= (x * (x * (x * 0.305306011 + 0.682171111) + 0.012522878) - light) / (x * (x * 0.915918033 + 1.364342222) + 0.012522878);
	}
	return max(x, vec3(0.0));
}

// Noktanın içinde bulunduğu odanın göz sınırları (x, z). Işık duvarın öte yanına bulaşmasın diye okuma odada kalır.
vec4 room_cells(vec2 at) {
	if (at.x < 3.0) {
		return at.y < -2.5 ? vec4(0.0, 0.0, 24.0, 16.0) : vec4(0.0, 16.0, 24.0, 36.0);
	}
	if (at.x < 5.0) {
		return vec4(24.0, 0.0, 32.0, 36.0);
	}
	return at.y < -4.0 ? vec4(32.0, 0.0, 48.0, 10.0) : (at.y < -1.5 ? vec4(32.0, 10.0, 48.0, 20.0) : vec4(32.0, 20.0, 48.0, 36.0));
}

// Bir noktada, yüzeyin baktığı yönden gelen seken ışık. İkisi de dünya eksenlerindedir.
vec3 bounced_light(vec3 at, vec3 way) {
	vec4 room = room_cells(at.xz + way.xz * 0.03);
	vec3 share = way * way;
	// Pencere çerçevesinin içeri bakan yüzü odanın, dışarı bakan yüzü bahçenin ışığını alır.
	vec2 faced = at.xz + way.xz * 0.2;
	if (any(lessThan(faced, vec2(-3.12, -6.62))) || any(greaterThan(faced, vec2(9.12, 2.62)))) {
		return garden_light_side * (share.x + share.z) + (way.y > 0.0 ? garden_light_up : garden_light_down) * share.y;
	}
	vec3 cell = (at + way * 0.10 - ROOM_FROM) / ROOM_CELL;
	cell = clamp(cell, vec3(room.x, 0.0, room.y) + 0.5, vec3(room.z, ROOM_GRID.y, room.w) - 0.5);
	vec3 spot = cell / (ROOM_GRID * vec3(1.0, 6.0, 1.0));
	vec3 turn = (vec3(0.0, 2.0, 4.0) + vec3(lessThan(way, vec3(0.0)))) / 6.0;
	vec3 light = share.x * textureLod(room_light, spot + vec3(0.0, turn.x, 0.0), 0.0).rgb
			+ share.y * textureLod(room_light, spot + vec3(0.0, turn.y, 0.0), 0.0).rgb
			+ share.z * textureLod(room_light, spot + vec3(0.0, turn.z, 0.0), 0.0).rgb;
	if (room_light_turn > 0.0) {
		vec3 next = share.x * textureLod(room_light_next, spot + vec3(0.0, turn.x, 0.0), 0.0).rgb
				+ share.y * textureLod(room_light_next, spot + vec3(0.0, turn.y, 0.0), 0.0).rgb
				+ share.z * textureLod(room_light_next, spot + vec3(0.0, turn.z, 0.0), 0.0).rgb;
		light = mix(light, next, room_light_turn);
	}
	// Yere değen eşyanın altına ışık sızmaz; kaydın en alt gözü yerden 13 cm yukarıdadır.
	return light * (1.0 - 0.5 * (1.0 - smoothstep(0.08, 0.26, at.y)) * smoothstep(0.0, 0.4, -way.y));
}

float nearness(sampler2D map, vec2 spot) {
	vec3 digits = floor((texelFetch(map, ivec2(spot), 0).rgb * 255.0 - 62.0) / 3.0 + 0.5);
	return dot(digits, vec3(4096.0, 64.0, 1.0)) / 262143.0;
}

// Noktanın ışığı ne kadar gördüğü (0-1). pixel: ekrandaki piksel; örnekler ona göre döndürülür, kenar basamaklanmaz.
float seen_share(sampler2D map, mat4 to_map, vec4 scale, float softness, vec3 at, vec3 normal, vec2 pixel) {
	vec3 p = (to_map * vec4(at + normal * scale.z * 1.5, 1.0)).xyz;
	if (any(lessThan(p, vec3(0.002))) || any(greaterThan(p, vec3(0.998)))) {
		return 1.0;
	}
	vec2 spot = p.xy * scale.xy;
	float turn = fract(52.9829189 * fract(dot(pixel, vec2(0.06711056, 0.00583715)))) * TAU;
	float limit = p.z + 0.006 / scale.w;
	// Önce çevrede engel aranır; hepsi açık ya da hepsi kapalıysa iş biter.
	float blockers = 0.0;
	float near = 0.0;
	float reach = 0.045 / scale.z;
	for (int i = 0; i < 8; i++) {
		float a = float(i) * 2.399963 + turn;
		float d = nearness(map, spot + vec2(cos(a), sin(a)) * sqrt((float(i) + 0.5) / 8.0) * reach);
		if (d > limit) {
			blockers += 1.0;
			near += d;
		}
	}
	if (blockers < 0.5) {
		return 1.0;
	}
	float away = (near / blockers - p.z) * scale.w;
	if (blockers > 7.5 && away * softness < 0.045) {
		return 0.0;
	}
	float radius = clamp(away * softness / scale.z, 1.0, reach * 1.6);
	float seen = 0.0;
	for (int i = 0; i < 16; i++) {
		float a = float(i) * 2.399963 + turn;
		seen += step(nearness(map, spot + vec2(cos(a), sin(a)) * sqrt((float(i) + 0.5) / 16.0) * radius), limit);
	}
	return seen / 16.0;
}

// Yüzeyden dönen güneş ya da lamba ışığı: mat yüzey + parlaklık (motorun kendi formülü).
vec3 shine(vec3 way, vec3 light, vec3 normal, vec3 view, vec3 paint, float roughness, float metallic, float specular) {
	float facing = dot(normal, way);
	vec3 half_way = normalize(view + way);
	float nv = max(dot(normal, view), 1e-4);
	float nh = clamp(dot(normal, half_way), 0.0, 1.0);
	float lh = clamp(dot(way, half_way), 0.0, 1.0);
	float a = max(roughness * roughness, 0.002);
	float k = a / (1.0 - nh * nh + nh * nh * a * a);
	float spread = k * k / PI;
	float hidden = 0.5 / mix(2.0 * facing * nv, facing + nv, a);
	vec3 f0 = mix(vec3(0.16 * specular * specular), paint, metallic);
	float edge = pow(1.0 - lh, 5.0);
	vec3 gloss = (f0 + (clamp(50.0 * f0.g, metallic, 1.0) - f0) * edge) * min(spread * hidden * PI, 40.0);
	return light * facing * (paint * (1.0 - metallic) + gloss);
}

// Tüyden dönen ışık arkadan da süzülür (motorun sarılı mat formülü ve arka ışığı).
vec3 fur_shine(vec3 way, vec3 light, vec3 normal, vec3 paint, vec3 through) {
	float wrapped = (dot(normal, way) + 1.0) * 0.25;
	return light * paint * (vec3(wrapped) + (1.0 - wrapped) * through);
}

vec3 sunshine(vec3 at, vec3 normal, vec3 view, vec2 pixel, vec3 paint, float roughness, float metallic, float specular) {
	if (dot(normal, sun_way.xyz) <= 0.0) {
		return vec3(0.0);
	}
	float seen = seen_share(sun_map, sun_view, sun_scale, sun_way.w, at, normal, pixel);
	return seen > 0.0 ? seen * shine(sun_way.xyz, sun_light, normal, view, paint, roughness, metallic, specular) : vec3(0.0);
}

vec3 fur_sunshine(vec3 at, vec3 normal, vec2 pixel, vec3 paint, vec3 through) {
	return seen_share(sun_map, sun_view, sun_scale, sun_way.w, at, sun_way.xyz, pixel) * fur_shine(sun_way.xyz, sun_light, normal, paint, through);
}

#ifndef WITHOUT_LAMP
vec3 lamplight(vec3 at, vec3 normal, vec3 view, vec2 pixel, vec3 paint, float roughness, float metallic, float specular) {
	if (dot(normal, lamp_way.xyz) <= 0.0) {
		return vec3(0.0);
	}
	float seen = seen_share(lamp_map, lamp_view, lamp_scale, lamp_way.w, at, normal, pixel);
	return seen * shine(lamp_way.xyz, lamp_light, normal, view, paint, roughness, metallic, specular);
}

vec3 fur_lamplight(vec3 at, vec3 normal, vec2 pixel, vec3 paint, vec3 through) {
	return seen_share(lamp_map, lamp_view, lamp_scale, lamp_way.w, at, lamp_way.xyz, pixel) * fur_shine(lamp_way.xyz, lamp_light, normal, paint, through);
}
#else
#define lamplight(at, normal, view, pixel, paint, roughness, metallic, specular) vec3(0.0)
#define fur_lamplight(at, normal, pixel, paint, through) vec3(0.0)
#endif

// Saydam şeyler Mac'te ışık değerleriyle, tarayıcıda ekran renkleriyle karışır. Aynı görünsünler diye koyu olan biraz
// daha saydam, açık olan biraz daha örtücü olur.
float see_through(float share, vec3 paint) {
	float pale = smoothstep(0.10, 0.50, dot(to_light(paint), vec3(0.2126, 0.7152, 0.0722)));
	return mix(1.0 - pow(1.0 - min(share, 1.0), 0.45), pow(max(share, 0.0), 0.67), pale);
}

// Işığın ekrandaki parlaklığı (0-1): motorun ton eğrisinin yaklaşığı ve tersi.
vec3 on_screen(vec3 light) {
	return pow(light / (light + 0.5), vec3(0.566));
}

vec3 from_screen(vec3 shown) {
	vec3 u = pow(clamp(shown, vec3(0.0), vec3(0.98)), vec3(1.767));
	return 0.5 * u / (1.0 - u);
}

// Camın ekrana ekleyeceği ışık (rgb) ve arkasını ne kadar kısacağı (a). added: camın kendi ışığı, share: örtücülüğü.
// Mac'te ikisi ışık değerleriyle toplanır; koyu ve parlak bir arka planın ikisi de burada aynı görünsün diye seçilir.
vec4 glass_on_screen(vec3 added, float share) {
	const vec3 BEHIND = vec3(0.05, 1.0, 0.5);
	vec3 behind = on_screen(BEHIND);
	vec3 seen = on_screen(vec3(dot(added, vec3(0.2126, 0.7152, 0.0722))) + BEHIND * (1.0 - share));
	float kept = clamp((seen.y - seen.x) / (behind.y - behind.x), 0.0, 1.0);
	return vec4(from_screen(on_screen(added + BEHIND.z * (1.0 - share)) - behind.z * kept), 1.0 - kept);
}

// İkisi de fragment() içinde, öteki bütün değerler son halini alınca yazılır; sonlarına noktalı virgül konmaz.
#define TAKE_ROOM_LIGHT(spot, normal, view) { \
	vec3 world_spot = (INV_VIEW_MATRIX * vec4(spot, 1.0)).xyz; \
	vec3 world_way = normalize((INV_VIEW_MATRIX * vec4(normal, 0.0)).xyz); \
	vec3 world_view = normalize((INV_VIEW_MATRIX * vec4(view, 0.0)).xyz); \
	if ((CAMERA_VISIBLE_LAYERS & HOUSE_LAYER) != 0u) { \
		IRRADIANCE = vec4(bounced_light(world_spot, world_way), 1.0); \
		RADIANCE = vec4(bounced_light(world_spot, reflect(-world_view, world_way)), 1.0); \
		EMISSION = to_paint(to_light(EMISSION) + sunshine(world_spot, world_way, world_view, FRAGCOORD.xy, to_light(ALBEDO), ROUGHNESS, METALLIC, SPECULAR)); \
	} else { \
		IRRADIANCE = vec4(STUDIO_LIGHT, 1.0); \
		RADIANCE = vec4(STUDIO_LIGHT, 1.0); \
		EMISSION = to_paint(to_light(EMISSION) + lamplight(world_spot, world_way, world_view, FRAGCOORD.xy, to_light(ALBEDO), ROUGHNESS, METALLIC, SPECULAR)); \
	} \
}

// Cam blend_premul_alpha ile çizilir: kendi ışığı saydamlıkla kısılmadan eklenir. Böylece parlak yansıma Mac'teki gibi
// beyaza doyar. Yansıma da share kadardır (SPECULAR karesiyle değişir); berrak camda biraz daha azdır, yoksa sönük
// yansımalar parlak arka planın önünde fazla seçilir.
// Pencerelerin cama düşen ışığını motor sonradan ekler ve karışımı bozar; o pay burada seken ışığın windows katı olarak
// tahmin edilir, motora parlaklık ve küçük bir artık kalır.
#define TAKE_ROOM_LIGHT_IN_GLASS(share, windows) { \
	float cover = share; \
	ALBEDO = to_paint(to_light(ALBEDO) * cover); \
	SPECULAR = 0.5 * sqrt(cover) * mix(0.4, 1.0, cover); \
	TAKE_ROOM_LIGHT(VERTEX, NORMAL, VIEW) \
	float rim = pow(1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0), 5.0); \
	vec4 pane = glass_on_screen(to_light(ALBEDO) * IRRADIANCE.rgb * (1.0 + windows) + to_light(EMISSION) + RADIANCE.rgb * cover * mix(0.04, 1.0, rim), cover); \
	ALBEDO = to_paint(to_light(ALBEDO) * 0.12); \
	IRRADIANCE = vec4(0.0, 0.0, 0.0, 1.0); \
	RADIANCE = vec4(0.0, 0.0, 0.0, 1.0); \
	EMISSION = to_paint(pane.rgb); \
	ALPHA = pane.a; \
}

#define TAKE_ROOM_LIGHT_IN_FUR(spot, normal, paint, through) { \
	vec3 world_spot = (INV_VIEW_MATRIX * vec4(spot, 1.0)).xyz; \
	vec3 world_way = normalize((INV_VIEW_MATRIX * vec4(normal, 0.0)).xyz); \
	if ((CAMERA_VISIBLE_LAYERS & HOUSE_LAYER) != 0u) { \
		IRRADIANCE = vec4(bounced_light(world_spot, world_way), 1.0); \
		EMISSION = to_paint(fur_sunshine(world_spot, world_way, FRAGCOORD.xy, paint, through)); \
	} else { \
		IRRADIANCE = vec4(STUDIO_LIGHT, 1.0); \
		EMISSION = to_paint(fur_lamplight(world_spot, world_way, FRAGCOORD.xy, paint, through)); \
	} \
}

#else
#define to_light(paint) (paint)
#define to_paint(light) (light)
#define see_through(share, paint) (share)
#define TAKE_ROOM_LIGHT(spot, normal, view)
#define TAKE_ROOM_LIGHT_IN_FUR(spot, normal, paint, through)
#define TAKE_ROOM_LIGHT_IN_GLASS(share, windows) { \
	ALPHA = share; \
}
#endif
