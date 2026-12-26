// 湿黑石：自己几乎不发亮，亮的全是水膜上映出来的。大的面映远处的雾和头顶的冷光，挨着灯的面映灯。
// 没有发白的棱、没有划痕。点上带的和 solid 一样：COLOR 光 + 敞不敞亮；CUSTOM0 光从哪边来 + 深浅；CUSTOM1 湿、（空）、（空）、棱和缝。
shader_type spatial;
render_mode unshaded, cull_back, shadows_disabled, ambient_light_disabled, fog_disabled;
#include "common.gdshaderinc"
#include "wet.gdshaderinc"
#include "blade.gdshaderinc"
uniform sampler2D tex : filter_linear_mipmap_anisotropic, repeat_enable, hint_default_black; // 纹_湿石：RG 朝向，B 深浅，A 干不干
uniform vec3 body = vec3(0.0060, 0.0059, 0.0063);
uniform float tile = 2.6;
uniform float wide = 8.5;
uniform vec4 fibre = vec4(0.0, 1.0, 0.0, 1.0); // 细纹顺着哪个方向拉长几倍
uniform float bump = 1.0;
uniform float bump_wide = 1.0;
uniform float wet = 1.0; // 水膜：0 干的，1 湿透
uniform float film = 1.0; // 映出来的整个乘几倍
uniform float lamp_film = 1.0; // 灯映在湿面上乘几倍
uniform float ridge = 0.0; // 棱上磨得更滑，多映一点光
uniform float gain = 1.0;
uniform vec3 moss = vec3(0.010, 0.016, 0.008); // 点上“暖”的地方长苔
uniform float swing = 0.0; // 挂着的布：摆多大。UV 里存着离挂的地方多远、各自的拍子
uniform float slack = 0.0; // 光刀往前让几米：薄布自己挡不住自己
uniform float clock = -1.0;
uniform float range = 6.0;
uniform float water = -1000.0;
varying vec3 world;
varying vec3 facing;
varying vec4 lit;
varying vec4 from;
varying vec4 sort;

void vertex() {
	if (swing > 0.0) { // 动 VERTEX，不写 POSITION：一写 POSITION，不晃的东西也得自己算
		float t = clock < 0.0 ? TIME : clock;
		float a = swing * (sin(t * 1.15 + UV.y * 6.283 - UV.x * 1.4) + 0.5 * sin(t * 2.1 + UV.y * 17.0 - UV.x * 2.6));
		VERTEX += vec3(a * 0.6, 0.0, a) * UV.x;
	}
	world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	facing = mat3(MODEL_MATRIX) * NORMAL;
	lit = vec4(COLOR.rgb * COLOR.rgb * range, COLOR.a);
	from = unpack(CUSTOM0.x) * 2.0 - vec4(1.0, 1.0, 1.0, 0.0);
	sort = unpack(CUSTOM1.x);
}

void fragment() {
	vec3 eye = CAMERA_POSITION_WORLD;
	if (eye.y < water && world.y < water) {
		discard;
	}
	vec3 shone = max(lit.rgb, vec3(0.0));
	shone.g = clamp(shone.g, min(shone.r, shone.b), max(shone.r, shone.b)); // 去锯齿时三角面的角上会推过头，冒出绿点紫点
	vec3 n = normalize(facing);
	vec3 v = normalize(eye - world);
	vec2 a, b;
	vec3 at = world - fibre.xyz * (dot(world, fibre.xyz) * (1.0 - 1.0 / fibre.w));
	vec3 s = dress(tex, at, n, tile, 0.0, a) * bump + dress(tex, at, n, wide, 0.37, b) * bump_wide;
	vec3 m = normalize(n + s - n * dot(s, n));

	// 底子：黑
	float k = min(length(from.xyz), 1.0);
	vec3 d = from.xyz / max(k, 0.001);
	float bent = max(dot(m, d), 0.0) / max(dot(n, d), 0.25);
	vec3 light = shone * gain * ((1.0 - k) + k * min(bent, 2.0));
	float edge_ = sort.a - 0.5; // 棱 +，缝 -
	float open = lit.a * max(1.0 + 1.8 * min(edge_, 0.0), 0.0);
	vec3 skin = mix(body, moss, sort.b * smoothstep(0.30, 0.62, b.x + 0.3 * sort.b)) * (0.35 + 1.1 * a.x) * (0.55 + 0.9 * b.x) * from.a * (1.0 + ridge * 1.5 * smoothstep(0.03, 0.30, edge_));
	vec3 c = skin * light;

	// 水膜
	vec3 mx = dFdx(m), my = dFdy(m);
	float busy = min(dot(mx, mx) + dot(my, my), 1.0); // 一个像素里朝向变得太快：映出来的跟着糊开，走动才不闪
	float dry = clamp(1.0 - wet * (0.35 + 0.65 * sort.r) * (1.15 - 0.75 * a.y - 0.45 * b.y), 0.0, 1.0);
	float rough = clamp(sqrt(dry * dry * 0.8 + 0.6 * busy) + 0.06, 0.0, 1.0);
	float nv = max(dot(m, v), 0.0);
	float f = 0.045 + (0.955 - 0.75 * rough) * pow(1.0 - nv, 5.0);
	vec3 r = reflect(-v, m);
	float down = smoothstep(-0.45, 0.05, r.y); // 往下反射看到的是别的石头，黑
	c += mirrored(r, rough) * f * film * down * open * (1.0 - 0.55 * dry) * (1.0 + ridge * 6.0 * smoothstep(0.03, 0.30, edge_));
	float g = mix(120.0, 7.0, sqrt(rough));
	c += shone * k * lamp_film * pow(max(dot(m, normalize(d + v)), 0.0), g) * (g + 2.0) * 0.125 * (0.045 + 0.5 * pow(1.0 - nv, 5.0)) * (1.0 - 0.6 * dry);
	c += blade_on(world, n, m, v, skin * gain, rough, film * (1.0 - 0.55 * dry) * (1.0 + ridge * 2.0 * smoothstep(0.03, 0.30, edge_)), slack);
	ALBEDO = finish(airy(c, world, eye) * dim, OUTPUT_IS_SRGB, FRAGCOORD.xy);
}
