// 地底的水面：几乎全黑，只剩倒影。两种用法：
//   mirror = 真的把岸上的东西在水底下再画一遍（stage.gd 的倒影镜头），这里按水的起伏抖开；
//   needle = 不画第二遍，只算那根白针映在水里的一道碎光（针尖栈道的镜头总往下看，别的倒影看不出来）。
shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled, ambient_light_disabled, fog_disabled;
#include "common.gdshaderinc"
uniform sampler2D wave : filter_linear_mipmap_anisotropic, repeat_enable; // RG 细波往哪边歪，BA 宽波
uniform sampler2D puff : filter_linear_mipmap, repeat_enable; // 雾的花
uniform sampler2D shore : filter_linear_mipmap, repeat_disable, hint_default_black; // 离岸多远：0.5 是岸线
uniform vec3 chart = vec3(0.0, 0.0, 1.0); // 岸线图盖住哪一块：左、近边（Godot 的 z）、边长
uniform vec3 deep = vec3(0.003, 0.004, 0.006); // 水自己的颜色
uniform vec3 low = vec3(0.010, 0.013, 0.018); // 平着反射出去看到的（远处的雾、崖）
uniform vec3 high = vec3(0.004, 0.005, 0.007); // 往上反射看到的
uniform vec3 foam = vec3(0.05, 0.058, 0.068); // 岸边那圈白沫
uniform float needle = 0.0;
uniform vec3 needle_col = vec3(0.62, 0.64, 0.67);
uniform vec2 puff_mid = vec2(0.0); // 雾的花最浓的地方，对着针尖
uniform float rough = 0.055; // 波有多陡
uniform float glint = 0.36; // 白针的倒影碎得多开
uniform float slow = 0.02; // 水动得多快
uniform bool use_mirror = false;
uniform sampler2D mirror : filter_linear, repeat_disable, hint_default_black;
uniform mat4 mirror_view;
uniform float mirror_gain = 1.0;
uniform float clock = -1.0;
uniform float range = 1.0;
uniform float water = 0.0;
varying vec3 world;

void vertex() {
	world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

vec3 bend(vec2 p, float t, float far) {
	vec4 a = texture(wave, p / 4.1 + vec2(0.13, 0.31) * t);
	vec4 b = texture(wave, p.yx / 9.7 + vec2(-0.21, 0.09) * t);
	vec2 s = (a.rg + b.rg - 1.0) * 1.0 + (a.ba + b.ba - 1.0) * 1.2;
	s *= rough * (0.55 + 0.45 * exp(-far / 60.0));
	return normalize(vec3(s.x, 1.0, s.y));
}

float girth(float h) { // 白针在 h 米高的地方多粗
	float z = max(h - 0.95, 0.0);
	return 0.086 * z * (1.0 + 0.10 * exp(-z / 6.0));
}

void fragment() {
	vec3 eye = CAMERA_POSITION_WORLD;
	vec3 v = world - eye;
	float far = length(v);
	v /= far;
	float t = (clock < 0.0 ? TIME : clock) * slow;
	vec3 n = bend(world.xz, t, far);
	vec3 r = reflect(v, n);
	r.y = abs(r.y);
	float f = 0.02 + 0.98 * pow(1.0 - max(dot(-v, n), 0.0), 5.0);
	vec3 seen = mix(low, high, smoothstep(0.0, 0.7, r.y));
	if (use_mirror) {
		vec3 flat_ = reflect(v, vec3(0.0, 1.0, 0.0));
		vec4 q = mirror_view * vec4(world + mix(flat_, r, 1.0) * 60.0 , 1.0);
		vec2 uv = q.xy / q.w * 0.5 + 0.5;
		seen = to_linear(texture(mirror, clamp(uv, vec2(0.002), vec2(0.998))).rgb) * mirror_gain;
	}
	vec3 c = deep + seen * f * (use_mirror ? 1.0 : 6.0);

	if (needle > 0.0) { // 那根白针的倒影：波一歪，碎成一点一点的亮
		float hit = 0.0;
		for (int i = 0; i < 9; i++) {
			vec2 o = (vec2(float(i % 3), float(i / 3)) - 1.0) * vec2(0.05, 0.07);
			vec2 p = world.xz + o;
			vec4 w = texture(wave, p / 2.6 + t * vec2(0.9, 0.5)) + texture(wave, p.yx / 1.1 - t * vec2(0.4, 0.8));
			vec3 m = normalize(vec3((w.rg - 1.0) * glint + (w.ba - 1.0) * glint * 0.5, 1.0).xzy);
			vec3 e = reflect(v, m);
			e.y = abs(e.y);
			vec2 h = normalize(e.xz);
			float k = max(-dot(world.xz, h), 0.0);
			float side = length(world.xz + h * k);
			float up = k / max(length(e.xz), 0.02) * e.y;
			hit += smoothstep(0.10, -0.10, side - girth(up)) * step(0.95, up) * step(0.5, k);
		}
		c += needle_col * needle * (f * 1.5 + 0.015) * pow(hit / 9.0, 2.2) * 2.6;
	}

	// 岸边一圈白沫
	vec2 u = vec2((world.x - chart.x) / chart.z, 1.0 + (world.z - chart.y) / chart.z);
	if (u.x > 0.0 && u.x < 1.0 && u.y > 0.0 && u.y < 1.0) {
		float d = (0.5 - texture(shore, u).r) * 12.0; // 离岸几米，水里是正的
		float w = texture(puff, world.xz / 7.0 + t * 0.4).r + 0.5 * texture(puff, world.zx / 2.3).r - 0.75;
		float band = exp(-pow((d - 0.35 - w * 1.3) / 0.28, 2.0)) + 0.35 * exp(-pow((d - 1.6 - w * 2.2) / 0.5, 2.0));
		c += foam * band * smoothstep(-0.5, 0.5, w + 0.25);
	}

	// 针尖底下那一圈贴着水的雾：一团团的，慢慢转
	if (needle > 0.0) {
		vec2 p = world.xz;
		float a = length(p);
		float turn = 0.9 * log(a + 1.0) - t * 1.5;
		mat2 m = mat2(vec2(cos(turn), sin(turn)), vec2(-sin(turn), cos(turn)));
		vec2 q = m * p;
		float s = texture(puff, q / 15.0 + puff_mid).r * 0.6 + texture(puff, q.yx / 5.6 + 0.4).r * 0.28 + texture(puff, q / 2.3).r * 0.12;
		float ring = exp(-pow((a - 2.9) / 3.1, 2.0));
		c = mix(c, vec3(0.115, 0.121, 0.130), clamp(ring * smoothstep(0.32, 0.85, s) * 0.95, 0.0, 0.8));
	}
	ALBEDO = finish(airy(c, world, eye) * dim, OUTPUT_IS_SRGB, FRAGCOORD.xy);
}
