// 雨里的石板路：湿石头，加上一面会照东西的水膜。低的地方积成水洼，雨点砸出一圈圈；高的地方只剩一层湿光，映出来的东西竖着拖开、糊掉。
// 点上带的和 stone 一样。倒影是 stage.gd 从街面底下照上来的一张（房间 json 的 mirror）。
shader_type spatial;
render_mode unshaded, cull_back, shadows_disabled, ambient_light_disabled, fog_disabled;
#include "common.gdshaderinc"
#include "wet.gdshaderinc"
#include "blade.gdshaderinc"
uniform sampler2D tex : filter_linear_mipmap_anisotropic, repeat_enable, hint_default_black; // 纹_湿石
uniform sampler2D puff : filter_linear_mipmap, repeat_enable; // 大块的高低
uniform vec3 body = vec3(0.012, 0.0115, 0.0115);
uniform float tile = 2.0;
uniform float wide = 6.0;
uniform float bump = 0.35;
uniform float bump_wide = 0.35;
uniform float gain = 1.0;
uniform float film = 1.0;
uniform float lamp_film = 1.0;
uniform float ground = 0.0; // 这一层路面多高
uniform float level = -0.004; // 积水面多高（对着石板的平均高低）
uniform float uneven = 0.030; // 路面大块起伏几米
uniform float mirror_gain = 1.0;
uniform float mirror_on = 1.0;
uniform vec3 tint = vec3(0.90, 0.97, 1.05);
uniform sampler2D mirror : filter_linear, repeat_disable, hint_default_black;
uniform mat4 mirror_view;
uniform float rain = 1.0; // 雨多密
uniform vec4 drops[6]; // 人踩出来的水圈：x、z、过了几秒、多强
uniform float clock = -1.0;
uniform float range = 6.0;
uniform float water = -1000.0;
varying vec3 world;
varying vec3 facing;
varying vec4 lit;
varying vec4 from;
varying vec4 sort;

void vertex() {
	world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	facing = mat3(MODEL_MATRIX) * NORMAL;
	lit = vec4(COLOR.rgb * COLOR.rgb * range, COLOR.a);
	from = unpack(CUSTOM0.x) * 2.0 - vec4(1.0, 1.0, 1.0, 0.0);
	sort = unpack(CUSTOM1.x);
}

vec3 dice(vec2 p) {
	vec3 q = fract(vec3(p.xyx) * vec3(0.1031, 0.1030, 0.0973));
	q += dot(q, q.yxz + 33.33);
	return fract((q.xxy + q.yzz) * q.zyx);
}

// 雨点：每格里隔一会儿落一滴，圈往外散。xy 是水面往哪边歪，z 是刚砸下去溅起的那一点亮
vec3 rings(vec2 p, float t) {
	vec3 sum = vec3(0.0);
	for (int i = 0; i < 2; i++) {
		vec2 q = p / 0.34 + float(i) * vec2(0.37, 0.71);
		vec2 c = floor(q);
		vec3 h = dice(c + float(i) * 57.0);
		float beat = t * (1.1 + 0.7 * h.x) + h.y * 7.0;
		float u = fract(beat);
		vec3 w = dice(c + floor(beat) * 13.7);
		if (w.z > 0.62 * rain) {
			continue;
		}
		vec2 o = q - c - (0.30 + 0.40 * w.xy);
		float r = length(o);
		float e = r - u * 0.30;
		float k = exp(-e * e * 700.0) * (1.0 - u) * (1.0 - u);
		sum.xy += o / max(r, 0.02) * k * sin(e * 75.0 + 1.0);
		sum.z += smoothstep(0.045, 0.0, r) * smoothstep(0.10, 0.0, u);
	}
	return sum;
}

void fragment() {
	vec3 eye = CAMERA_POSITION_WORLD;
	if (eye.y < water && world.y < water) {
		discard;
	}
	float t = clock < 0.0 ? TIME : clock;
	vec3 shone = max(lit.rgb, vec3(0.0));
	shone.g = clamp(shone.g, min(shone.r, shone.b), max(shone.r, shone.b));
	vec3 n = normalize(facing);
	vec3 v = normalize(eye - world);
	float far = length(eye - world);
	vec2 a, b;
	vec3 s = dress(tex, world, n, tile, 0.0, a) * bump + dress(tex, world, n, wide, 0.37, b) * bump_wide;
	vec3 m = normalize(n + s - n * dot(s, n));

	// 哪儿积着水
	float low = world.y - ground + (a.x - 0.5) * 0.020 + (texture(puff, world.xz / vec2(11.0, 6.0) + 0.13).r - 0.5) * uneven;
	float pud = smoothstep(0.0035, -0.0035, low - level) * smoothstep(0.7, 0.95, n.y);
	vec3 rip = rain > 0.0 ? rings(world.xz, t) * smoothstep(22.0, 9.0, far) : vec3(0.0);
	for (int i = 0; i < 6; i++) {
		if (drops[i].w > 0.0) {
			vec2 o = world.xz - drops[i].xy;
			float l = length(o);
			float e = l - drops[i].z * 0.95;
			rip.xy += o / max(l, 0.02) * drops[i].w * exp(-drops[i].z * 2.2) * exp(-e * e * 40.0) * cos(e * 26.0) * 0.8;
		}
	}
	m = normalize(mix(m, vec3(rip.x * 0.16, 1.0, rip.y * 0.16), pud));

	vec3 mx = dFdx(m), my = dFdy(m);
	float busy = min(dot(mx, mx) + dot(my, my), 1.0);
	float dry = clamp(0.50 + 0.5 * a.y - 0.25 * b.y, 0.0, 1.0) * (1.0 - pud);
	float rough = clamp(sqrt(dry * dry * 0.45 + 0.35 * busy) + 0.05, 0.0, 1.0);
	float nv = max(dot(m, v), 0.0);
	float f = 0.022 + (0.978 - 0.45 * rough) * pow(1.0 - nv, 5.0);

	// 底子
	float k = min(length(from.xyz), 1.0);
	vec3 d = from.xyz / max(k, 0.001);
	float bent = max(dot(m, d), 0.0) / max(dot(n, d), 0.25);
	vec3 skin = body * (0.35 + 1.1 * a.x) * (0.55 + 0.9 * b.x) * from.a * mix(1.0, 0.35, pud);
	float open = lit.a * max(1.0 + 3.6 * min(sort.a - 0.5, 0.0), 0.0);
	vec3 c = skin * shone * gain * ((1.0 - k) + k * min(bent, 2.0));

	// 映出来的
	vec3 seen = mist_seen * 0.35;
	if (mirror_on > 0.0 && abs(water - ground) < 0.05) { // 倒影一回只照一层路，照的是哪层看 water
		vec4 q = mirror_view * vec4(world.x, water, world.z, 1.0);
		vec2 uv = q.xy / q.w * 0.5 + 0.5 + (m.xz - n.xz * (1.0 - pud)) * vec2(0.16, 0.34) * (1.0 - 0.4 * pud);
		float jit = fract(52.9829189 * fract(dot(FRAGCOORD.xy, vec2(0.06711056, 0.00583715))));
		vec3 sum = vec3(0.0);
		for (int i = 0; i < 8; i++) {
			float o = (float(i) + jit) / 8.0 - 0.5;
			vec2 w = clamp(uv + vec2(0.020 * sin(o * 19.0), 0.20 * o) * rough, vec2(0.003), vec2(0.997));
			sum += min(to_linear(texture(mirror, vec2(w.x, 1.0 - w.y)).rgb), vec3(1.0));
		}
		seen = mix(seen, sum / 8.0 * mirror_gain, mirror_on * smoothstep(0.55, 0.9, n.y));
	}
	c += seen * tint * f * film * mix(1.0, open, 0.8) * (1.0 - 0.35 * dry);
	float g = mix(140.0, 8.0, sqrt(rough));
	c += shone * k * lamp_film * pow(max(dot(m, normalize(d + v)), 0.0), g) * (g + 2.0) * 0.125 * (0.03 + 0.6 * pow(1.0 - nv, 5.0)) * (1.0 - 0.5 * dry);
	c += blade_on(world, n, m, v, skin * gain * 1.6, rough, film, 0.0);
	c += rip.z * (0.05 + 0.5 * (shone + blade_a_col * in_a(world, 0.0) * 0.5 + blade_b_col * in_b(world, 0.0) * 0.5)) * 0.35;
	ALBEDO = finish(airy(c, world, eye) * dim, OUTPUT_IS_SRGB, FRAGCOORD.xy);
}
